"""Run a `mammoth` CLI command as the caller of the MCP request being served.

The CLI owns how Mammoth is driven: payloads, draft staging, plan limits, read-back
checks and error wording. A tool says which command it needs and reshapes what the
command returns into the result it has always given. What only an MCP server knows
stays here, in front of the CLI: the caller's token, which workspace and projects it
is fenced to, and how long the tool call may still take.

Every command runs in one of a bounded set of worker threads (the CLI is synchronous)
on one shared :class:`~mammoth_cli.embed.EmbedRuntime`, so connections and ETag'd
reads are reused across calls and callers. Each command gets the time the tool call
has left when it starts; a batch stops between commands once that runs out, or once
the call is cancelled.
"""

import asyncio
import contextvars
import functools
import re
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor
from typing import Any

from mammoth_cli.context.resolver import ExplicitLogin
from mammoth_cli.embed import invoke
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
    refusal_hint,
)

#: The CLI's error code for a 404, which a tool may answer in its own words.
NOT_FOUND_CODE = "resource_not_found"

#: The CLI's verdict on a write Mammoth accepted that has not shown up yet.
PENDING = "pending"

#: The CLI envelope version this server reads.
ENVELOPE_VERSION = 1

#: How many CLI commands may run at once in this process; more wait their turn.
CLI_THREADS = 32

#: How long past the call's deadline to wait for a command before answering without it.
#: The command's own job, pipeline and request timeouts end it before then.
OVERRUN_SECONDS = 5.0

#: What a tool says when a command did not answer by the call's deadline.
NO_ANSWER_IN_TIME = (
    "Mammoth did not answer in time, and the change may still have been made. Read what"
    " it was meant to change before you try it again."
)

#: What a batch tool says when the call's time ran out between its commands.
BATCH_STOPPED = (
    "The call ran out of time after {done} of {total} steps, so the rest were not run."
    " Read what it was meant to change before you try the rest again."
)

_executor: ThreadPoolExecutor | None = None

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
    "list_workspaces": ("workspace.get",),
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
    "query_sql": ("sql.query",),
    "get_job": ("job.get",),
    "get_schema": (),
    "whoami": ("workspace.current", "user.get", "billing.subscription.get"),
    "usage_get": ("billing.subscription.get",),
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
    # Reads the project's datasets on the SDK first, so a second call imports nothing.
    "load_sample": ("project.sample-flow",),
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
    # Left on the SDK: the CLI writes a download to a file on its own disk, and only returns a link
    # to a caller it knows is embedded.
    "download_view": (),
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

#: The tool that does what a command a CLI hint names does, for putting the hint in a
#: model's terms. Only commands a tool serves as its own: a command a tool runs on the
#: way to something else (`dataset trash` inside `delete_views`) is not that tool.
TOOL_FOR_COMMAND: dict[str, str] = {
    "workspace.get": "list_workspaces",
    "workspace.list": "list_workspaces",
    "project.list": "list_projects",
    "dataset.list": "list_datasets",
    "dataset.get": "get_dataset",
    "view.list": "list_views",
    "view.get": "get_view",
    "view.data.query": "get_data",
    "view.data.aggregate": "aggregate_data",
    "sql.query": "query_sql",
    "view.pipeline.get": "get_pipeline",
    "view.pipeline.run": "run_pipeline",
    "job.get": "get_job",
    "job.wait": "get_job",
    "automation.list": "list_automations",
    "automation.get": "get_automation",
    "dashboard.list": "list_dashboards",
    "dashboard.get": "get_dashboard",
    "view.export.list": "list_exports",
    "file.list": "list_files",
    "file.get": "get_file",
    "connector.connection.list": "list_connections",
    "trash.list": "list_trash",
    "workflow.list": "list_workflows",
    "workflow.get": "get_workflow",
}

#: The CLI's error codes for a change it holds back until it is confirmed.
CONFIRMATION_CODES = ("confirmation_",)
NOT_DONE = (
    "Not done: it would {action}. Nothing was changed. Change the request, or ask the user"
    " how to go on."
)
# What the change would do, as a confirmation refusal words it: "... to <action>."
_UNCONFIRMED_ACTION = re.compile(r"\bto (.+?)\.?$")
# A `mammoth ...` command in a hint: quoted, with its arguments, or bare words.
_CLI_COMMAND = re.compile(r"`mammoth((?: [a-z][a-z0-9-]*)+)[^`]*`|\bmammoth((?: [a-z][a-z0-9-]*)+)")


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
        ToolError: If the call is outside the caller's scope, the command failed, or it
            did not answer in time.
    """
    login, project_id = _login(workspace_id, project_id)
    envelope = await _invoke_in_time(args, login, project_id)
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

    Each command gets the time the call has left when it starts. No command starts
    once that is gone or the call was cancelled.

    Args:
        commands: Each command line after `mammoth`.
        workspace_id: The workspace the tool call acts in.
        project_id: The project it acts in, or None.
        still_going: What to tell the model when a command's job outlasts the call.
        not_found: What to say when Mammoth answers 404, in place of the CLI's words.

    Returns:
        Each command's `data`, in order: one for every command.

    Raises:
        ToolError: If the call is outside the caller's scope, a command failed, or the
            time ran out before every command ran.
    """
    login, project_id = _login(workspace_id, project_id)
    answers: list[dict[str, JsonValue]] = []
    for args in commands:
        if answers and seconds_left() <= 0:
            raise ToolError(
                f"{API_ERROR_PREFIX}: "
                + BATCH_STOPPED.format(done=len(answers), total=len(commands))
            )
        envelope = await _invoke_in_time(args, login, project_id)
        answers.append(tool_result(envelope, still_going, not_found))
    return answers


async def _invoke_in_time(
    args: Sequence[str], login: ExplicitLogin, project_id: int | None
) -> dict[str, Any]:
    """Run one command on a worker thread with the time the call has left.

    The command's request, job and pipeline waits are all bounded by that time, so it
    ends on its own by then; waiting a little longer is only a backstop. A thread cannot
    be stopped, so a command that overruns still finishes, and the answer says so.

    Args:
        args: The command line after `mammoth`.
        login: The caller's login.
        project_id: The project it acts in, or None.

    Returns:
        The command's envelope.

    Raises:
        ToolError: The command did not answer by the deadline.
    """
    left = max(1.0, seconds_left())
    run = functools.partial(
        invoke,
        list(args),
        login=login,
        project_id=project_id,
        timeout=left,
        job_timeout=left,
        pipeline_timeout=left,
        return_running=True,
        hide_pending=True,
        # A tool answers with the write's own result: the CLI's read-back is never shown.
        read_back=False,
        runtime=shared_pool(),
        schema_version=ENVELOPE_VERSION,
    )
    # The thread sees this call's context, as `asyncio.to_thread` would give it.
    context = contextvars.copy_context()
    loop = asyncio.get_running_loop()
    pending = loop.run_in_executor(_workers(), context.run, run)
    try:
        envelope: dict[str, Any] = await asyncio.wait_for(pending, left + OVERRUN_SECONDS)
    except TimeoutError:
        raise ToolError(f"{API_ERROR_PREFIX}: {NO_ANSWER_IN_TIME}") from None
    return envelope


def _workers() -> ThreadPoolExecutor:
    """The bounded pool CLI commands run on, made on first use."""
    global _executor
    if _executor is None:
        _executor = ThreadPoolExecutor(max_workers=CLI_THREADS, thread_name_prefix="mammoth-cli")
    return _executor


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
    own shape and checks what it needs itself. A `pending` verdict stays: Mammoth
    said it was done, but the change has not shown up yet, and the model must not
    read that as finished.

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
    if isinstance(verify, dict) and "reported_status" in verify and kept.get("status") != PENDING:
        kept["status"] = verify["reported_status"]
    return kept


def tool_error(error: dict[str, Any]) -> ToolError:
    """A CLI error envelope's `error` as the ToolError the model reads.

    The way forward is this server's own hint for Mammoth's error code when it has one,
    else the CLI's hint with each `mammoth ...` command it names put as the tool that
    does the same. A hint naming a command no tool runs is left out: a model cannot
    run a terminal command.

    Args:
        error: The envelope's `error` object.
    """
    said = str(error.get("message") or "").strip() or UNREADABLE_API_ERROR
    if str(error.get("code") or "").startswith(CONFIRMATION_CODES):
        # A guard the CLI lifts with `--yes --confirm`: the tool never passes those for one.
        action = _UNCONFIRMED_ACTION.search(said)
        return ToolError(
            NOT_DONE.format(action=action.group(1) if action else "change more than was asked")
        )
    details = error.get("details")
    code = details.get("backend_code") if isinstance(details, dict) else None
    hint = refusal_hint(code)
    if hint is None:
        hint = as_tool_hint(str(error.get("hint") or "").strip())
    if hint and hint not in said:
        said = f"{said.rstrip('.')}. {hint}"
    return ToolError(f"{API_ERROR_PREFIX}: {said}")


def as_tool_hint(hint: str) -> str:
    """A CLI hint with the `mammoth` commands it names put as MCP tools, or "".

    Args:
        hint: The CLI's hint, e.g. "List the datasets with `mammoth dataset list`."

    Returns:
        The hint naming tools instead ("... with the list_datasets tool."), or "" when
        it names a command no tool runs or a command-line flag.
    """

    def swap(found: re.Match[str]) -> str:
        quoted, bare = found.group(1), found.group(2)
        words = (quoted or bare).split()
        for size in range(len(words), 0, -1):
            tool = TOOL_FOR_COMMAND.get(".".join(words[:size]))
            if tool is not None:
                rest = "" if quoted else "".join(f" {word}" for word in words[size:])
                return f"the {tool} tool{rest}"
        raise LookupError(found.group(0))

    try:
        put = _CLI_COMMAND.sub(swap, hint)
    except LookupError:
        return ""
    # A flag (`--yes`, `--confirm x`) is a terminal user's way forward, not a model's.
    return "" if "--" in put else put


def close_runtime() -> None:
    """Close the worker threads and the shared CLI runtime, when the server shuts down."""
    global _executor
    workers, _executor = _executor, None
    if workers is not None:
        workers.shutdown(wait=False, cancel_futures=True)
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
