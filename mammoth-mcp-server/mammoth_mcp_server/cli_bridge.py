"""Run a `mammoth` CLI command as the caller of the MCP request being served.

The CLI owns how Mammoth is driven: payloads, draft staging, plan limits, read-back
checks and error wording. A tool says which command it needs and reshapes what the
command returns into the result it has always given. What only an MCP server knows
stays here, in front of the CLI: the caller's token, which workspace and projects it
is fenced to, and how long the tool call may still take.

Every call runs in a worker thread (the CLI is synchronous) on one shared
:class:`~mammoth_cli.embed.EmbedRuntime`, so connections and ETag'd reads are reused
across calls and callers.
"""

import asyncio
from collections.abc import Sequence
from typing import Any

from mammoth_cli.context.resolver import ExplicitLogin
from mammoth_cli.embed import invoke, invoke_many
from mammoth_cli.runtime.embed_pool import close_shared_pool, shared_pool
from mcp.server.mcpserver.exceptions import ToolError

from .consts import JobFields
from .deadline import seconds_left
from .sdk import (
    API_ERROR_PREFIX,
    UNREADABLE_API_ERROR,
    USER_AGENT,
    JsonValue,
    api_root,
    api_url,
    checked_caller,
)

#: The CLI's error code for a 404, which a tool may answer in its own words.
NOT_FOUND_CODE = "resource_not_found"

#: The CLI envelope version this server reads.
ENVELOPE_VERSION = 1

#: What a tool says by default when its work outlasts the call.
STILL_GOING = (
    "Mammoth is still running it. Do not start the same work again: call get_job"
    " in a while, and tell the user it is taking a while."
)

#: Each MCP tool and the CLI commands it runs, by command id. An empty tuple is a
#: tool only an MCP server can serve (upload tickets, connection watch, chat apps,
#: its own help and undo). One block per tool family.
TOOL_COMMANDS: dict[str, tuple[str, ...]] = {
    # discovery, data, jobs
    "list_workspaces": ("workspace.list",),
    "list_projects": ("project.list",),
    # Left on the SDK: `dataset list` and `view list` take no `fields`, and these tools list
    # the API's minimal rows; `view data query` and `view data aggregate` take display
    # names and answer in their own shape. `get_schema` reads this server's own schemas.
    "list_datasets": (),
    "get_dataset": ("dataset.get",),
    "list_views": (),
    "get_view": ("view.get",),
    "get_data": (),
    "aggregate_data": (),
    "get_job": ("job.get",),
    "get_schema": (),
    #
    # pipeline
    "get_pipeline": ("view.pipeline.get", "view.task.list", "view.get", "view.version.list"),
    "add_transformations": (
        "view.pipeline.get",
        "view.draft.command",
        "view.get",
        "view.data.aggregate",
        "view.transform.add-column",
        "view.transform.add-sql",
        "view.transform.ai",
        "view.transform.bulk-replace",
        "view.transform.combine-columns",
        "view.transform.convert-type",
        "view.transform.copy-columns",
        "view.transform.date-diff",
        "view.transform.delete-columns",
        "view.transform.discard-duplicates",
        "view.transform.extract-date",
        "view.transform.fill-missing",
        "view.transform.filter",
        "view.transform.generate-sql",
        "view.transform.increment-date",
        "view.transform.join",
        "view.transform.json-extract",
        "view.transform.limit-rows",
        "view.transform.lookup",
        "view.transform.math",
        "view.transform.pivot",
        "view.transform.replace",
        "view.transform.set-values",
        "view.transform.small-large",
        "view.transform.split",
        "view.transform.substring",
        "view.transform.text",
        "view.transform.unnest",
        "view.transform.window",
    ),
    "edit_transformation_step": ("view.pipeline.get", "view.task.list"),
    "delete_transformation_step": ("view.task.delete",),
    "preview_transformation": (),
    "manage_draft": (
        "view.draft.command",
        "view.pipeline.get",
        "view.task.list",
    ),
    "run_pipeline": ("view.pipeline.run", "view.pipeline.get"),
    #
    # views, projects, folders
    "create_view": ("view.create", "view.task.list"),
    "delete_views": ("view.list", "view.impact", "view.trash", "dataset.trash", "job.wait"),
    "create_project": ("project.create",),
    "rename": ("project.update", "dataset.rename", "view.update"),
    # Left on the SDK: `folder create` reports a folder by its resource id alone, so the
    # tool's `folder_id` (the folder's own id) cannot be had from the command.
    "create_folder": (),
    #
    # exports, automations
    "add_export": (
        "view.export.create",
        "view.export.list",
        "view.export.runs",
        "dataset.list",
        "job.get",
    ),
    "list_exports": ("view.export.list",),
    "get_export": ("view.export.get", "view.export.runs"),
    "edit_export": ("view.export.update", "view.export.list", "view.export.runs", "job.get"),
    "delete_export": ("view.export.delete", "view.export.list", "job.get"),
    "create_automation": ("automation.create",),
    "list_automations": ("automation.list",),
    "get_automation": ("automation.get",),
    "update_automation": ("automation.update", "automation.get"),
    "delete_automation": ("automation.trash", "automation.list"),
    #
    # dashboards
    "list_dashboards": ("dashboard.list", "dashboard.tags.list"),
    # create_dashboard stays on the SDK: `dashboard create-blank` is refused to an embedded caller.
    "create_dashboard": (),
    "generate_dashboard": ("dashboard.generate", "job.get"),
    # get_dashboard stays on the SDK: `dashboard get` always works out the numbers and looks up
    # each source's dataset, and reads the draft where this tool reads the published board.
    "get_dashboard": (),
    # The AI chat turn and the embed settings stay on the SDK (see tools/dashboard_edits.py).
    "edit_dashboard": ("dashboard.update", "dashboard.tags.set"),
    "delete_dashboard": ("dashboard.trash",),
    "publish_dashboard": ("dashboard.action", "dashboard.share"),
    #
    # workflows, files, connections, sources
    "find_workflow_template": (),
    "build_workflow": (),
    "run_workflow": ("workflow.run.start",),
    "list_workflows": ("workflow.list",),
    "get_workflow": (),
    "delete_workflow": ("workflow.delete",),
    "propose_workflow_changes": ("workflow.get", "workflow.canvas"),
    "draft_workflow": (),
    "create_workflow": ("workflow.create", "workflow.duplicate"),
    "save_workflow": (),
    "set_workflow_trigger": (),
    "list_files": (),
    "get_file": (),
    "delete_file": (),
    "extract_sheets": ("file.extract-sheets",),
    "unlock_file": ("file.set-password", "file.get"),
    "interpret_file": ("dataset.interpretation.preview", "dataset.interpretation.confirm"),
    "review_unreadable_rows": (
        "dataset.broken-rows.list",
        "dataset.broken-rows.resolve",
        "job.wait",
    ),
    "set_file_settings": ("dataset.file-settings.get", "dataset.file-settings.update"),
    "list_connections": ("connector.connection.list",),
    "list_tables": (),
    "add_dataset_from_connection": ("dataset.create",),
    "list_connectors": (),
    "find_new_datasets": (),
    "preview_query": (),
    #
    # MCP-only
    "upload_file": (),
    "request_upload": (),
    "connect_source": (),
    "check_upload": (),
    "find_new_connection": (),
    "get_help": (),
    "list_trash": (),
    "undo": (),
}


async def run_command(
    args: Sequence[str],
    *,
    workspace_id: int | None,
    project_id: int | None = None,
    still_going: str = STILL_GOING,
    not_found: str | None = None,
) -> dict[str, JsonValue]:
    """Run one CLI command as the caller and return what it found or did.

    Args:
        args: The command line after `mammoth`, for example `["view", "get", "12"]`.
        workspace_id: The workspace the tool call acts in; None before one is known.
        project_id: The project it acts in, or None.
        still_going: What to tell the model when the command's job outlasts the call.
        not_found: What to say when Mammoth answers 404, in place of the CLI's words.

    Returns:
        The command's `data`. A job or pipeline still running when the call's time
        runs out comes back as `job_id` (or `view_id`), `status` and `note`.

    Raises:
        ToolError: If the call is outside the caller's scope, or the command failed.
    """
    login, project_id = _login(workspace_id, project_id)
    envelope = await asyncio.to_thread(
        invoke,
        list(args),
        login=login,
        project_id=project_id,
        job_timeout=max(1.0, seconds_left()),
        pipeline_timeout=max(1.0, seconds_left()),
        return_running=True,
        hide_pending=True,
        runtime=shared_pool(),
        schema_version=ENVELOPE_VERSION,
    )
    return tool_result(envelope, still_going, not_found)


async def run_batch(
    commands: Sequence[Sequence[str]],
    *,
    workspace_id: int | None,
    project_id: int | None = None,
    still_going: str = STILL_GOING,
    not_found: str | None = None,
) -> list[dict[str, JsonValue]]:
    """Run several CLI commands as the caller, in order, stopping at the first failure.

    Args:
        commands: Each command line after `mammoth`.
        workspace_id: The workspace the tool call acts in.
        project_id: The project it acts in, or None.
        still_going: What to tell the model when a command's job outlasts the call.
        not_found: What to say when Mammoth answers 404, in place of the CLI's words.

    Returns:
        Each command's `data`, in order.

    Raises:
        ToolError: If the call is outside the caller's scope, or a command failed.
    """
    login, project_id = _login(workspace_id, project_id)
    envelopes = await asyncio.to_thread(
        invoke_many,
        [list(args) for args in commands],
        login=login,
        project_id=project_id,
        job_timeout=max(1.0, seconds_left()),
        pipeline_timeout=max(1.0, seconds_left()),
        return_running=True,
        hide_pending=True,
        runtime=shared_pool(),
    )
    return [tool_result(envelope, still_going, not_found) for envelope in envelopes]


def tool_result(
    envelope: dict[str, Any], still_going: str = STILL_GOING, not_found: str | None = None
) -> dict[str, JsonValue]:
    """The `data` of a CLI envelope, or the error a model can act on.

    Args:
        envelope: One envelope `mammoth_cli.embed` returned.
        still_going: What to tell the model when the command's job is still running.
        not_found: What to say when Mammoth answered 404, or None for the CLI's words.

    Returns:
        The command's `data`, or the still-running handle.

    Raises:
        ToolError: Carrying the CLI's message and hint, when the command failed.
    """
    error = envelope.get("error")
    if isinstance(error, dict):
        if not_found is not None and error.get("code") == NOT_FOUND_CODE:
            raise ToolError(f"{API_ERROR_PREFIX}: {not_found}")
        raise tool_error(error)
    data = envelope.get("data")
    meta = envelope.get("meta") or {}
    if isinstance(meta, dict) and meta.get("exit"):
        raise ToolError(f"{API_ERROR_PREFIX}: the change did not take effect: {data}")
    if isinstance(data, dict) and data.get("status") == "running":
        return _still_running(data, still_going)
    if not isinstance(data, dict):
        return {"items": data}
    return without_read_back(data)


def without_read_back(data: dict[str, Any]) -> dict[str, JsonValue]:
    """A command's answer as Mammoth gave it, without the CLI's write read-backs.

    The CLI adds `verify` (and `state`, a fresh read of what a write made) to a
    write's answer, and may put its own verdict in `status`; a tool answers in its
    own shape and checks what it needs itself.

    Args:
        data: The command's `data`.

    Returns:
        The same answer, with Mammoth's own `status` and no read-back blocks.
    """
    verify = data.get("verify")
    state = data.get("state")
    kept = {
        key: value
        for key, value in data.items()
        if key != "verify"
        and not (key == "state" and isinstance(state, dict) and "read_by" in state)
    }
    if isinstance(verify, dict) and "reported_status" in verify:
        kept["status"] = verify["reported_status"]
    return kept


def tool_error(error: dict[str, Any]) -> ToolError:
    """A CLI error envelope's `error` as the ToolError the model reads.

    Args:
        error: The envelope's `error` object.
    """
    said = str(error.get("message") or "").strip() or UNREADABLE_API_ERROR
    hint = str(error.get("hint") or "").strip()
    if hint and hint not in said:
        said = f"{said.rstrip('.')}. {hint}"
    return ToolError(f"{API_ERROR_PREFIX}: {said}")


def close_runtime() -> None:
    """Close the shared CLI runtime, when the server shuts down."""
    close_shared_pool()


def _login(workspace_id: int | None, project_id: int | None) -> tuple[ExplicitLogin, int | None]:
    """The CLI login for this tool call, once the call is in the caller's scope."""
    bearer, own_workspace = checked_caller(workspace_id, project_id)
    login = ExplicitLogin(
        api_key=None,
        api_secret=None,
        api_token=bearer,
        workspace_id=own_workspace,
        base_url=api_url(),
        api_root=api_root(),
        headers={"User-Agent": USER_AGENT},
    )
    return login, project_id


def _still_running(data: dict[str, Any], note: str) -> dict[str, JsonValue]:
    """A CLI still-running handle in the shape every tool has given it."""
    if "job_id" in data:
        return {
            JobFields.JOB_ID: data["job_id"],
            JobFields.STATUS: JobFields.PROCESSING,
            JobFields.NOTE: note,
        }
    return {
        "view_id": data.get("dataview_id"),
        JobFields.STATUS: JobFields.PROCESSING,
        JobFields.NOTE: "The view's pipeline is still running. Read it with get_view in a while.",
    }
