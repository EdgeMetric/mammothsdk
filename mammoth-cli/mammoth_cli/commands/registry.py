"""The command-handler registry.

Maps a manifest ``command_id`` to a handler callable. A handler receives the
typed :class:`~mammoth_cli.runtime.invocation.Invocation` and returns
``(data, meta_extra)`` where ``data`` is the normalized result payload and
``meta_extra`` is any additional envelope metadata (``profile``,
``workspace_id``, ``project_id``, ``pagination``).

Commands without a registered handler resolve to a stable ``not_implemented``
error envelope so an agent gets a deterministic, discoverable response rather
than a crash. Handlers are added per family as each area is implemented.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Mapping
from typing import TYPE_CHECKING, Any

from mammoth_cli import SCHEMA_VERSION, __version__
from mammoth_cli.commands._lazy import LazyTable
from mammoth_cli.errors.envelope import CODE_MISSING_ARGUMENT, EXIT_USAGE, CliError
from mammoth_cli.manifest.loader import load_commands
from mammoth_cli.runtime import runlog

if TYPE_CHECKING:
    from mammoth_cli.runtime.dispatch import Outcome
    from mammoth_cli.runtime.invocation import Invocation

HandlerResult = tuple[Any, dict[str, Any]]
#: A handler returns ``(data, meta_extra)``, or an ``Outcome`` when it names its own exit
#: status or printed its own envelopes.
type Handler = Callable[[Invocation], HandlerResult | Outcome]


def _require_arg(invocation: Invocation, name: str) -> str:
    bound = invocation.bound_input()
    value = bound.get(name)
    if value is None and invocation.extra_args:
        value = invocation.extra_args[0]
    if value is None:
        raise CliError(
            code=CODE_MISSING_ARGUMENT,
            message=f"This command requires a {name} argument.",
            exit_status=EXIT_USAGE,
            hint=f"Pass the {name} as a positional argument.",
        )
    return str(value)


def _version(_: Invocation) -> HandlerResult:
    return {"version": __version__, "schema_version": SCHEMA_VERSION}, {}


def _capability_list(_: Invocation) -> HandlerResult:
    from mammoth_cli.commands import capability as capability_cmd

    entries = capability_cmd.capability_entries()
    return [entry for entry in entries if not capability_cmd.hidden_from_call(entry)], {}


def _capability_get(invocation: Invocation) -> HandlerResult:
    from mammoth_cli.commands import capability as capability_cmd

    operation_id = _require_arg(invocation, "operation id")
    entry = capability_cmd.get_capability(operation_id)
    if entry is None:
        raise CliError(
            code="capability_not_found",
            message=f"No capability record for operation '{operation_id}'.",
            exit_status=EXIT_USAGE,
            hint="List operations with 'mammoth capability list'.",
        )
    return entry, {}


def _capability_find(invocation: Invocation) -> HandlerResult:
    from mammoth_cli.commands import capability as capability_cmd

    query = _require_arg(invocation, "search query")
    if not query.strip():
        raise CliError(
            code="empty_search_query",
            message="The capability search query must contain at least one word.",
            exit_status=EXIT_USAGE,
            hint="For the complete inventory, use 'mammoth capability list'.",
        )
    return capability_cmd.find_capabilities(query), {}


def _schema_list(invocation: Invocation) -> HandlerResult:
    """Command index by family; ``schema list FAMILY`` for one family; ``full`` for every record."""
    from mammoth_cli.commands import schema as schema_cmd

    bound = invocation.bound_input()
    if bound.get("full"):
        return schema_cmd.schema_entries(), {}
    family = bound.get("family")
    if family is None and invocation.extra_args:
        family = invocation.extra_args[0]
    return schema_cmd.schema_index(str(family) if family else None), {}


#: Same ceiling as ``schema find``: more ids than this in one ``schema get`` is
#: a pasted list, not a lookup.
_MAX_GET_IDS = 12


def _resolve_schema(command_id: str, rest: list[str]) -> dict[str, Any] | None:
    """Look up one schema, also accepting the command as typed.

    ``view transform math`` (quoted or not) and ``mammoth view transform math``
    both mean ``view.transform.math``. Returns the entry (``None`` when nothing
    matched).
    """
    from mammoth_cli.commands import schema as schema_cmd

    entry = schema_cmd.get_schema(command_id)
    if entry is not None:
        return entry
    if rest and rest[0] == command_id:
        rest = rest[1:]
    words = [*command_id.split(), *rest]
    if words and words[0] == "mammoth":
        words = words[1:]
    dotted = ".".join(words)
    if dotted and dotted != command_id:
        return schema_cmd.get_schema(dotted)
    return None


def _schema_not_found(command_id: str) -> CliError:
    return CliError(
        code="schema_not_found",
        message=f"No schema record for command '{command_id}'.",
        exit_status=EXIT_USAGE,
        hint="Use the dotted id (view.transform.math); 'mammoth schema find WORDS' searches.",
    )


def _schema_get(invocation: Invocation) -> HandlerResult:
    """The schemas of one or more command ids, in one shape whatever the count.

    Args:
        invocation: ``schema get A,B``, ``schema get A B`` or ``schema get A``, with ``--full``
            or not.

    Returns:
        ``{requested, schemas, errors}``: the schemas found, and one error per id not found.

    Raises:
        CliError: ``schema_not_found`` when no id resolved; ``too_many_ids`` past the cap.
    """
    from mammoth_cli.commands import schema as schema_cmd
    from mammoth_cli.runtime.strict import COMMAND_FLAGS

    command_id = _require_arg(invocation, "command id")
    flags = COMMAND_FLAGS["schema.get"]
    # A flag quoted into the id ('schema get "dataset.list --full"') is still the flag.
    args = [str(arg) for arg in invocation.extra_args or []]
    full = bool(invocation.bound_input().get("full")) or any(
        word in flags for arg in [command_id, *args] for word in arg.split()
    )
    command_id = " ".join(w for w in command_id.split() if w not in flags) or command_id
    # 'schema get A,B,C' (or 'A;B;C'): several ids in one call, like the
    # ';'-separated goals of 'schema find'. Command ids never contain either.
    unflagged = (" ".join(w for w in arg.split() if w not in flags) for arg in args)
    rest = [arg for arg in unflagged if arg]
    # Dotted ids separated by spaces are several ids too ('view transform math' is one command).
    spaced = (
        [command_id, *rest]
        if rest and all("." in token for token in [command_id, *rest])
        else [command_id]
    )
    ids = list(
        dict.fromkeys(
            part.strip() for token in spaced for part in re.split(r"[,;]", token) if part.strip()
        )
    )
    if len(ids) > _MAX_GET_IDS:
        raise CliError(
            code="too_many_ids",
            message=f"schema get accepts at most {_MAX_GET_IDS} ids per call; got {len(ids)}.",
            exit_status=EXIT_USAGE,
            hint="Split the ids across more than one 'schema get' call.",
        )
    # Only a lone id may be the first word of a command typed with spaces.
    words = rest if len(ids) <= 1 else []
    schemas: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []
    for wanted in ids or [command_id]:
        entry = _resolve_schema(wanted, words)
        if entry is None:
            error = _schema_not_found(wanted)
            errors.append({"command_id": wanted, "code": error.code, "message": error.message})
        else:
            schemas.append(entry if full else schema_cmd.brief_schema(entry))
    if not schemas:
        raise _schema_not_found("', '".join(error["command_id"] for error in errors))
    return {"requested": len(ids) or 1, "schemas": schemas, "errors": errors}, {}


#: Above this many ';'-separated goals in one 'schema find' call, an agent is
#: almost certainly pasting something else (a whole plan, a sentence with
#: semicolons) rather than a real goal list; reject with a clear message
#: instead of silently running dozens of searches.
_MAX_FIND_GOALS = 12

_EMPTY_QUERY_ERROR = CliError(
    code="empty_search_query",
    message="The schema search query must contain at least one word.",
    exit_status=EXIT_USAGE,
    hint="For the complete inventory, use 'mammoth schema list'.",
)


def _cap_inline_detail(result: dict[str, Any], keep: int) -> None:
    """Strip inline ``accepted_fields``/``agent_example`` past the top `keep`."""
    for key in ("matches", "suggestions"):
        for entry in (result.get(key) or [])[keep:]:
            entry.pop("accepted_fields", None)
            entry.pop("agent_example", None)


def _find_output(result: dict[str, Any], invocation: Invocation) -> dict[str, Any]:
    """*result* cut to what picks and calls a command, unless ``--full``."""
    from mammoth_cli.commands.schema.find import trim_find_result

    return result if invocation.full_output else trim_find_result(result)


def _schema_find(invocation: Invocation) -> HandlerResult:
    from mammoth_cli.commands.schema.find import find_schemas
    from mammoth_cli.runtime.compact import FULL_FLAG
    from mammoth_cli.runtime.strict import COMMAND_FLAGS

    flags = COMMAND_FLAGS["schema.find"] - {FULL_FLAG}
    words = [str(invocation.bound_input().get("query") or ""), *map(str, invocation.extra_args)]
    if any(word in flags for word in words):
        # 'schema find --unsupported [WORDS]': what the CLI cannot do yet.
        from mammoth_cli.commands.capabilities import unsupported

        rest = dict.fromkeys(word for word in words if word and word not in flags)
        return unsupported(" ".join(rest)), {}
    query = _require_arg(invocation, "search query")
    if not query.strip():
        raise _EMPTY_QUERY_ERROR
    if ";" not in query:
        return _find_output(find_schemas(query), invocation), {}
    # Several goals in one call ("join customers onto orders; remove
    # duplicate rows; build a dashboard"): run the existing single-goal
    # search per goal instead of round-tripping once per goal.
    goals = [goal.strip() for goal in query.split(";") if goal.strip()]
    if not goals:
        raise _EMPTY_QUERY_ERROR
    if len(goals) > _MAX_FIND_GOALS:
        raise CliError(
            code="too_many_goals",
            message=(
                f"schema find accepts at most {_MAX_FIND_GOALS} ';'-separated goals per "
                f"call; got {len(goals)}."
            ),
            exit_status=EXIT_USAGE,
            hint="Split the goals across more than one 'schema find' call.",
        )
    results = [find_schemas(goal) for goal in goals]
    if len(results) > 1:
        # Cap inline accepted_fields/agent_example to the top match per goal
        # so a multi-goal envelope stays small even when every goal has
        # several candidates.
        for result in results:
            _cap_inline_detail(result, 1)
    results = [_find_output(result, invocation) for result in results]
    return {
        "goals": [{"goal": goal, **result} for goal, result in zip(goals, results, strict=True)]
    }, {}


def _log_path(_: Invocation) -> HandlerResult:
    """Show the run-log directory, today's file, and the days kept."""
    return runlog.log_path(), {}


def _log_tail(invocation: Invocation) -> HandlerResult:
    """Read recent run-log records; filter with 'errors_only', 'command_id', 'run_id', 'days'."""
    document = invocation.bound_input()
    records = runlog.read_records(
        days=int(document.get("days", 1)),
        limit=int(document.get("limit", 50)),
        errors_only=bool(document.get("errors_only", False)),
        command_id=document.get("command_id"),
        run_id=document.get("run_id"),
    )
    return {"records": records, "count": len(records)}, {}


_TARGETS: dict[str, str] = {
    "version": "mammoth_cli.commands.registry:_version",
    "log.path": "mammoth_cli.commands.registry:_log_path",
    "log.tail": "mammoth_cli.commands.registry:_log_tail",
    "history.list": "mammoth_cli.commands.history:history_list",
    "history.show": "mammoth_cli.commands.history:history_show",
    "history.undo": "mammoth_cli.commands.history:history_undo",
    "history.resume": "mammoth_cli.commands.history:history_resume",
    "recipe.list": "mammoth_cli.commands.recipe:recipe_list",
    "recipe.run": "mammoth_cli.commands.recipe:recipe_run",
    "doctor": "mammoth_cli.commands.doctor:doctor",
    "auth.connected-apps.list": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "auth.connected-apps.revoke": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "calc": "mammoth_cli.commands.calc:calc",
    "link": "mammoth_cli.commands.link:link",
    "resolve": "mammoth_cli.commands.resolve:resolve",
    "how": "mammoth_cli.commands.how:how",
    "run": "mammoth_cli.commands.run:run",
    "bench": "mammoth_cli.commands.bench:bench",
    "capabilities": "mammoth_cli.commands.capabilities:capabilities",
    "completion.show": "mammoth_cli.commands.completion:completion_show",
    "completion.install": "mammoth_cli.commands.completion:completion_install",
    "skill.agents-md.install": "mammoth_cli.commands.skill:skill_agents_md_install",
    "skill.install": "mammoth_cli.commands.skill:skill_install",
    "skill.list": "mammoth_cli.commands.skill:skill_list",
    "skill.path": "mammoth_cli.commands.skill:skill_path",
    "skill.show": "mammoth_cli.commands.skill:skill_show",
    "skill.uninstall": "mammoth_cli.commands.skill:skill_uninstall",
    "skill.update": "mammoth_cli.commands.skill:skill_update",
    "capability.list": "mammoth_cli.commands.registry:_capability_list",
    "capability.get": "mammoth_cli.commands.registry:_capability_get",
    "capability.find": "mammoth_cli.commands.registry:_capability_find",
    "schema.list": "mammoth_cli.commands.registry:_schema_list",
    "schema.get": "mammoth_cli.commands.registry:_schema_get",
    "schema.find": "mammoth_cli.commands.registry:_schema_find",
    "project.list": "mammoth_cli.commands.project:project_list",
    "project.get": "mammoth_cli.commands.project:project_get",
    "project.check": "mammoth_cli.commands.project:project_check",
    "project.needs-attention": "mammoth_cli.commands.project:project_needs_attention",
    "project.pending-changes": "mammoth_cli.commands.project:project_pending_changes",
    "project.memory.list": "mammoth_cli.commands.project:project_memory_list",
    "project.memory.add": "mammoth_cli.commands.project:project_memory_add",
    "project.memory.remove": "mammoth_cli.commands.project:project_memory_remove",
    "project.resource-status": "mammoth_cli.commands.project:project_resource_status",
    "project.resource-dependencies": "mammoth_cli.commands.project:project_resource_dependencies",
    "project.resource-dependencies.update": (
        "mammoth_cli.commands.project:project_resource_dependencies_update"
    ),
    "project.publish-credentials": "mammoth_cli.commands.project:project_publish_credentials",
    "project.create": "mammoth_cli.commands.project:project_create",
    "project.copy": "mammoth_cli.commands.project:project_copy",
    "project.ensure": "mammoth_cli.commands.project:project_ensure",
    "project.update": "mammoth_cli.commands.project:project_update",
    "project.delete": "mammoth_cli.commands.project:project_delete",
    "project.bulk-delete": "mammoth_cli.commands.project:project_bulk_delete",
    "project.bulk-update": "mammoth_cli.commands.project:project_bulk_update",
    "project.sample-flow": "mammoth_cli.commands.project:project_sample_flow",
    "project.checkpoint.list": "mammoth_cli.commands.project:project_checkpoint_list",
    "project.data-check.list": "mammoth_cli.commands.project:project_data_check_list",
    "project.user.add": "mammoth_cli.commands.project:project_user_add",
    "project.user.remove": "mammoth_cli.commands.project:project_user_remove",
    "project.user.update": "mammoth_cli.commands.project:project_user_update",
    "folder.find": "mammoth_cli.commands.folder:folder_find",
    "folder.list": "mammoth_cli.commands.folder:folder_list",
    "folder.get": "mammoth_cli.commands.folder:folder_get",
    "folder.root": "mammoth_cli.commands.folder:folder_root",
    "folder.create": "mammoth_cli.commands.folder:folder_create",
    "folder.update": "mammoth_cli.commands.folder:folder_update",
    "folder.move": "mammoth_cli.commands.folder:folder_move",
    "folder.trash": "mammoth_cli.commands.folder:folder_trash",
    "folder.delete": "mammoth_cli.commands.folder:folder_delete",
    "folder.bulk-delete": "mammoth_cli.commands.folder:folder_bulk_delete",
    "workspace.accept-invite": "mammoth_cli.commands.workspace:workspace_accept_invite",
    "workspace.app-usage": "mammoth_cli.commands.workspace:workspace_app_usage",
    "workspace.check-expression": "mammoth_cli.commands.workspace:workspace_check_expression",
    "workspace.create": "mammoth_cli.commands.workspace:workspace_create",
    "workspace.current": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workspace.delete": "mammoth_cli.commands.workspace:workspace_delete",
    "workspace.get": "mammoth_cli.commands.workspace:workspace_get",
    "workspace.home": "mammoth_cli.commands.workspace:workspace_home",
    "workspace.list": "mammoth_cli.commands.workspace:workspace_list",
    "workspace.invite.delete": "mammoth_cli.commands.workspace:workspace_invite_delete",
    "workspace.invite.list": "mammoth_cli.commands.workspace:workspace_invite_list",
    "workspace.invite.resend": "mammoth_cli.commands.workspace:workspace_invite_resend",
    "workspace.invite.revoke": "mammoth_cli.commands.workspace:workspace_invite_revoke",
    "workspace.invite.update-role": "mammoth_cli.commands.workspace:workspace_invite_update_role",
    "workspace.llm-task": "mammoth_cli.commands.workspace:workspace_llm_task",
    "workspace.oauth-client.list": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workspace.oauth-client.create": "mammoth_cli.commands.workspace:workspace_oauth_client_create",
    "workspace.oauth-client.delete": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workspace.oauth-client.revoke-grant": (
        "mammoth_cli.commands.dashboard.generated:generated_dashboard"
    ),
    "workspace.reactivate": "mammoth_cli.commands.workspace:workspace_reactivate",
    "workspace.storage-breakdown": "mammoth_cli.commands.workspace:workspace_storage_breakdown",
    "workspace.update": "mammoth_cli.commands.workspace:workspace_update",
    "workspace.user.add": "mammoth_cli.commands.workspace:workspace_user_add",
    "workspace.user.get": "mammoth_cli.commands.workspace:workspace_user_get",
    "workspace.user.list": "mammoth_cli.commands.workspace:workspace_user_list",
    "workspace.user.remove": "mammoth_cli.commands.workspace:workspace_user_remove",
    "workspace.user.remove-batch": "mammoth_cli.commands.workspace:workspace_user_remove_batch",
    "workspace.user.update": "mammoth_cli.commands.workspace:workspace_user_update",
    "workspace.user.update-batch": "mammoth_cli.commands.workspace:workspace_user_update_batch",
    "dataset.find": "mammoth_cli.commands.dataset.find:dataset_find",
    "dataset.list": "mammoth_cli.commands.dataset:dataset_list",
    "dataset.search": "mammoth_cli.commands.dataset.find:dataset_search",
    "dataset.columns": "mammoth_cli.commands.dataset:dataset_columns",
    "dataset.schema-diff": "mammoth_cli.commands.dataset:dataset_schema_diff",
    "dataset.column-stats": "mammoth_cli.commands.dataset.find:dataset_column_stats",
    "dataset.definition.list": "mammoth_cli.commands.dataset:dataset_definition_list",
    "dataset.definition.add": "mammoth_cli.commands.dataset:dataset_definition_add",
    "dataset.definition.remove": "mammoth_cli.commands.dataset:dataset_definition_remove",
    "dataset.get": "mammoth_cli.commands.dataset:dataset_get",
    "dataset.batch-data": "mammoth_cli.commands.dataset:dataset_batch_data",
    "dataset.data": "mammoth_cli.commands.dataset:dataset_data",
    "dataset.file-settings.get": "mammoth_cli.commands.dataset:dataset_file_settings",
    "dataset.file-settings.update": "mammoth_cli.commands.dataset:dataset_file_settings_update",
    "dataset.file-settings.undo": "mammoth_cli.commands.dataset:dataset_file_settings_undo",
    "dataset.broken-rows.list": "mammoth_cli.commands.dataset:dataset_broken_rows",
    "dataset.broken-rows.resolve": "mammoth_cli.commands.dataset:dataset_broken_rows_resolve",
    "dataset.interpretation.preview": "mammoth_cli.commands.dataset:dataset_interpretation",
    "dataset.interpretation.confirm": "mammoth_cli.commands.dataset:dataset_interpretation",
    "dataset.create": "mammoth_cli.commands.dataset.create:dataset_create",
    "dataset.create-from-pdf": "mammoth_cli.commands.dataset.create:dataset_create_from_pdf",
    "dataset.refresh": "mammoth_cli.commands.dataset:dataset_refresh",
    "dataset.rename": "mammoth_cli.commands.dataset:dataset_rename",
    "dataset.update-method.get": "mammoth_cli.commands.dataset:dataset_update_method_get",
    "dataset.update-method.set": "mammoth_cli.commands.dataset:dataset_update_method_set",
    "dataset.trash": "mammoth_cli.commands.dataset:dataset_trash",
    "dataset.restore": "mammoth_cli.commands.dataset:dataset_restore",
    "dataset.delete": "mammoth_cli.commands.dataset:dataset_delete",
    "dataset.bulk-delete": "mammoth_cli.commands.dataset:dataset_bulk_delete",
    "dataset.bulk-update": "mammoth_cli.commands.dataset:dataset_bulk_update",
    "dataset.update": "mammoth_cli.commands.dataset:dataset_update",
    "file.list": "mammoth_cli.commands.file:file_list",
    "file.get": "mammoth_cli.commands.file:file_get",
    "file.upload": "mammoth_cli.commands.file:file_upload",
    "file.upload-folder": "mammoth_cli.commands.file:file_upload_folder",
    "file.update": "mammoth_cli.commands.file:file_update",
    "file.set-password": "mammoth_cli.commands.file:file_set_password",
    "file.extract-sheets": "mammoth_cli.commands.file:file_extract_sheets",
    "file.multi-sheet-preview": "mammoth_cli.commands.file:file_multi_sheet_preview",
    "file.multi-sheet-extract": "mammoth_cli.commands.file:file_multi_sheet_extract",
    "file.delete": "mammoth_cli.commands.file:file_delete",
    "file.bulk-delete": "mammoth_cli.commands.file:file_bulk_delete",
    "job.get": "mammoth_cli.commands.job:job_get",
    "job.get-many": "mammoth_cli.commands.job:job_get_many",
    "job.wait": "mammoth_cli.commands.job:job_wait",
    "job.wait-many": "mammoth_cli.commands.job:job_wait_many",
    "batch.list": "mammoth_cli.commands.batch:batch_list",
    "batch.get": "mammoth_cli.commands.batch:batch_get",
    "batch.create": "mammoth_cli.commands.batch:batch_create",
    "batch.create-spec": "mammoth_cli.commands.batch:batch_create_spec",
    "batch.update": "mammoth_cli.commands.batch:batch_update",
    "batch.delete": "mammoth_cli.commands.batch:batch_delete",
    "batch.bulk-delete": "mammoth_cli.commands.batch:batch_bulk_delete",
    "browse.folder": "mammoth_cli.commands.browse:browse_folder",
    "browse.ancestors": "mammoth_cli.commands.browse:browse_ancestors",
    "browse.resource": "mammoth_cli.commands.browse:browse_resource",
    "browse.resources": "mammoth_cli.commands.browse:browse_resources",
    "browse.resources.bulk": "mammoth_cli.commands.browse:browse_resources_bulk",
    "browse.search": "mammoth_cli.commands.browse:browse_search",
    "browse.project": "mammoth_cli.commands.browse:browse_project",
    "browse.root": "mammoth_cli.commands.browse:browse_root",
    "browse.workspace": "mammoth_cli.commands.browse:browse_workspace",
    "trash.add": "mammoth_cli.commands.trash:trash_add",
    "trash.list": "mammoth_cli.commands.trash:trash_list",
    "trash.restore": "mammoth_cli.commands.trash:trash_restore",
    "notification.list": "mammoth_cli.commands.notification:notification_list",
    "notification.update": "mammoth_cli.commands.notification:notification_update",
    "notification.update-batch": "mammoth_cli.commands.notification:notification_update_batch",
    "notification.delete": "mammoth_cli.commands.notification:notification_delete",
    "notification.delete-batch": "mammoth_cli.commands.notification:notification_delete_batch",
    "annotation.list": "mammoth_cli.commands.annotation:annotation_list",
    "annotation.create": "mammoth_cli.commands.annotation:annotation_create",
    "annotation.update": "mammoth_cli.commands.annotation:annotation_update",
    "annotation.delete": "mammoth_cli.commands.annotation:annotation_delete",
    "annotation.comment.add": "mammoth_cli.commands.annotation:annotation_comment_add",
    "annotation.comment.edit": "mammoth_cli.commands.annotation:annotation_comment_edit",
    "annotation.comment.delete": "mammoth_cli.commands.annotation:annotation_comment_delete",
    "annotation.access": "mammoth_cli.commands.annotation:annotation_access",
    "connector.active": "mammoth_cli.commands.connector:connector_active",
    "connector.ai.chat": "mammoth_cli.commands.connector:connector_ai_chat",
    "connector.ai.history": "mammoth_cli.commands.connector:connector_ai_history",
    "connector.ai.session.list": "mammoth_cli.commands.connector:connector_ai_session_list",
    "connector.ai.session.messages": "mammoth_cli.commands.connector:connector_ai_session_messages",
    "connector.ai.submit-column-selection": (
        "mammoth_cli.commands.connector:connector_ai_submit_column_selection"
    ),
    "connector.ai.submit-credentials": (
        "mammoth_cli.commands.connector:connector_ai_submit_credentials"
    ),
    "connector.connection.create": "mammoth_cli.commands.connector:connector_connection_create",
    "connector.connection.delete": "mammoth_cli.commands.connector:connector_connection_delete",
    "connector.connection.get": "mammoth_cli.commands.connector:connector_connection_get",
    "connector.connection.list": "mammoth_cli.commands.connector:connector_connection_list",
    "connector.connection.query": "mammoth_cli.commands.connector:connector_connection_query",
    "connector.connection.update": "mammoth_cli.commands.connector:connector_connection_update",
    "connector.ds-config.create": "mammoth_cli.commands.connector:connector_ds_config_create",
    "connector.ds-config.delete": "mammoth_cli.commands.connector:connector_ds_config_delete",
    "connector.ds-config.delete-all": (
        "mammoth_cli.commands.connector:connector_ds_config_delete_all"
    ),
    "connector.ds-config.get": "mammoth_cli.commands.connector:connector_ds_config_get",
    "connector.ds-config.list": "mammoth_cli.commands.connector:connector_ds_config_list",
    "connector.ds-config.update": "mammoth_cli.commands.connector:connector_ds_config_update",
    "connector.get": "mammoth_cli.commands.connector:connector_get",
    "connector.list": "mammoth_cli.commands.connector:connector_list",
    "connector.query.generate": "mammoth_cli.commands.connector:connector_query_generate",
    "connector.query.status": "mammoth_cli.commands.connector:connector_query_status",
    "dashboard.action": "mammoth_cli.commands.dashboard:dashboard_action",
    "dashboard.archive": "mammoth_cli.commands.dashboard:dashboard_archive",
    "dashboard.analytics": "mammoth_cli.commands.dashboard:dashboard_analytics",
    "dashboard.cancel-generation": "mammoth_cli.commands.dashboard:dashboard_cancel_generation",
    "dashboard.create-blank": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dashboard.data.draft": "mammoth_cli.commands.dashboard:dashboard_data_draft",
    "dashboard.data.published": "mammoth_cli.commands.dashboard:dashboard_data_published",
    "dashboard.delete": "mammoth_cli.commands.dashboard:dashboard_delete",
    "dashboard.get": "mammoth_cli.commands.dashboard:dashboard_get",
    "dashboard.generate": "mammoth_cli.commands.dashboard:dashboard_generate",
    "dashboard.filter.add": "mammoth_cli.commands.dashboard:dashboard_filter_add",
    "dashboard.filter.list": "mammoth_cli.commands.dashboard:dashboard_filter_list",
    "dashboard.filter.remove": "mammoth_cli.commands.dashboard:dashboard_filter_remove",
    "dashboard.get-by-url": "mammoth_cli.commands.dashboard:dashboard_get_by_url",
    "dashboard.job-by-url": "mammoth_cli.commands.dashboard:dashboard_job_by_url",
    "dashboard.list": "mammoth_cli.commands.dashboard:dashboard_list",
    "dashboard.tags.list": "mammoth_cli.commands.dashboard:dashboard_tags_list",
    "dashboard.tags.rename": "mammoth_cli.commands.dashboard:dashboard_tags_rename",
    "dashboard.tags.set": "mammoth_cli.commands.dashboard:dashboard_tags_set",
    "dashboard.tags.delete": "mammoth_cli.commands.dashboard:dashboard_tags_delete",
    "dashboard.tags.merge": "mammoth_cli.commands.dashboard:dashboard_tags_merge",
    "dashboard.published-data-by-url": (
        "mammoth_cli.commands.dashboard:dashboard_published_data_by_url"
    ),
    "dashboard.restore": "mammoth_cli.commands.dashboard:dashboard_restore",
    "dashboard.figure.add": "mammoth_cli.commands.dashboard:dashboard_figure_add",
    "dashboard.share": "mammoth_cli.commands.dashboard:dashboard_share",
    "dashboard.source.list": "mammoth_cli.commands.dashboard:dashboard_source_list",
    "dashboard.trash": "mammoth_cli.commands.dashboard:dashboard_trash",
    "dashboard.update": "mammoth_cli.commands.dashboard:dashboard_update",
    "dashboard.widget-data": "mammoth_cli.commands.dashboard:dashboard_widget_data",
    "dashboard.widget-data-by-url": "mammoth_cli.commands.dashboard:dashboard_widget_data_by_url",
    "dashboard.pages.add": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dashboard.context.extract": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dashboard.exemplar.extract": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dashboard.swap-data": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dashboard.swap-fit": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dashboard.audience.get": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dashboard.audience.summary": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dashboard.audience.digest.get": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dashboard.audience.digest.set": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dashboard.columns": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dashboard.context.review": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dashboard.context.apply": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dashboard.qa.insights": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dashboard.templates.pending": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dashboard.templates.use": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dashboard.duplicate": "mammoth_cli.commands.dashboard:dashboard_duplicate",
    "dashboard.pbix-intent": "mammoth_cli.commands.dashboard:dashboard_attachment_read",
    "dashboard.pbix-assess": "mammoth_cli.commands.dashboard:dashboard_attachment_read",
    "dashboard.assess-twb": "mammoth_cli.commands.dashboard.workbook:dashboard_assess_twb",
    "dashboard.assess-pbix": "mammoth_cli.commands.dashboard.workbook:dashboard_assess_pbix",
    "dashboard.attachment-create": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dashboard.import-workbook": (
        "mammoth_cli.commands.dashboard.workbook:dashboard_import_workbook"
    ),
    "dashboard.bi-preflight": "mammoth_cli.commands.dashboard.workbook:dashboard_bi_preflight",
    "dashboard.bi-export": "mammoth_cli.commands.dashboard.workbook:dashboard_bi_export",
    "dashboard.embed.config.get": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dashboard.embed.config.set": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dashboard.embed.key.rotate": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dashboard.embed.usage.get": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dashboard.embed.usage.summary": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dashboard.format-preview": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dashboard.template.thumbnail.get": (
        "mammoth_cli.commands.dashboard.generated:generated_dashboard"
    ),
    "dashboard.template.thumbnail.set": (
        "mammoth_cli.commands.dashboard.generated:generated_dashboard"
    ),
    "dashboard.template.thumbnail.clear": (
        "mammoth_cli.commands.dashboard.generated:generated_dashboard"
    ),
    "dashboard.gallery.list": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dashboard.gallery.get": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dashboard.embed.origin.revoke": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dashboard.embed.preview-token.create": (
        "mammoth_cli.commands.dashboard.generated:generated_dashboard"
    ),
    "dashboard.embed.secret.rotate": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dashboard.embed.lifetime.set": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    # Collections have no handler of their own: the manifest-driven dashboard handler binds the
    # input to the SDK signature, applies the manifest's confirmation and calls the symbol.
    "collection.list": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "collection.get": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "collection.get-by-url": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "collection.create": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "collection.update": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "collection.delete": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "collection.dashboards.add": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "collection.dashboards.remove": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "collection.share": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "collection.members.remove": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "collection.for-dashboard": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "collection.activity": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "collection.pipeline-changes": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "collection.files.upload": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "collection.active-job": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "collection.job": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.archive": "mammoth_cli.commands.workflow:workflow_archive",
    "workflow.attach-dataset": "mammoth_cli.commands.workflow:workflow_attach_dataset",
    "workflow.block.add": "mammoth_cli.commands.workflow:workflow_block_add",
    "workflow.block.auth": "mammoth_cli.commands.workflow:workflow_block_auth",
    "workflow.block.config": "mammoth_cli.commands.workflow:workflow_block_config",
    "workflow.block.type": "mammoth_cli.commands.workflow:workflow_block_type",
    "workflow.canvas": "mammoth_cli.commands.workflow:workflow_canvas",
    "workflow.cleanup": "mammoth_cli.commands.workflow:workflow_cleanup",
    "workflow.create": "mammoth_cli.commands.workflow:workflow_create",
    "workflow.delete": "mammoth_cli.commands.workflow:workflow_delete",
    "workflow.delete-plan": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.from-template": "mammoth_cli.commands.workflow:workflow_from_template",
    "workflow.get": "mammoth_cli.commands.workflow:workflow_get",
    "workflow.graph": "mammoth_cli.commands.workflow:workflow_graph",
    "workflow.list": "mammoth_cli.commands.workflow:workflow_list",
    "workflow.resolve-held": "mammoth_cli.commands.workflow:workflow_resolve_held",
    "workflow.save": "mammoth_cli.commands.workflow:workflow_save",
    "workflow.update": "mammoth_cli.commands.workflow:workflow_update",
    "workflow.workspace-datasets": "mammoth_cli.commands.workflow:workflow_workspace_datasets",
    "workflow.workspace-exports": "mammoth_cli.commands.workflow:workflow_workspace_exports",
    "workflow.workspace-sources": "mammoth_cli.commands.workflow:workflow_workspace_sources",
    "parameter.create": "mammoth_cli.commands.parameter:parameter_create",
    "parameter.delete": "mammoth_cli.commands.parameter:parameter_delete",
    "parameter.dependencies": "mammoth_cli.commands.parameter:parameter_dependencies",
    "parameter.duplicate": "mammoth_cli.commands.parameter:parameter_duplicate",
    "parameter.get": "mammoth_cli.commands.parameter:parameter_get",
    "parameter.group.create": "mammoth_cli.commands.parameter:parameter_group_create",
    "parameter.group.delete": "mammoth_cli.commands.parameter:parameter_group_delete",
    "parameter.group.list": "mammoth_cli.commands.parameter:parameter_group_list",
    "parameter.group.reorder": "mammoth_cli.commands.parameter:parameter_group_reorder",
    "parameter.group.update": "mammoth_cli.commands.parameter:parameter_group_update",
    "parameter.list": "mammoth_cli.commands.parameter:parameter_list",
    "parameter.rerun": "mammoth_cli.commands.parameter:parameter_rerun",
    "parameter.rerun-all-stale": "mammoth_cli.commands.parameter:parameter_rerun_all_stale",
    "parameter.update": "mammoth_cli.commands.parameter:parameter_update",
    "snippet.create": "mammoth_cli.commands.snippet:snippet_create",
    "snippet.delete": "mammoth_cli.commands.snippet:snippet_delete",
    "snippet.dependencies": "mammoth_cli.commands.snippet:snippet_dependencies",
    "snippet.duplicate": "mammoth_cli.commands.snippet:snippet_duplicate",
    "snippet.get": "mammoth_cli.commands.snippet:snippet_get",
    "snippet.list": "mammoth_cli.commands.snippet:snippet_list",
    "snippet.rerun": "mammoth_cli.commands.snippet:snippet_rerun",
    "snippet.update": "mammoth_cli.commands.snippet:snippet_update",
    "user.avatar.delete": "mammoth_cli.commands.user:user_avatar_delete",
    "user.avatar.upload": "mammoth_cli.commands.user:user_avatar_upload",
    "user.delete-account": "mammoth_cli.commands.user:user_delete_account",
    "user.get": "mammoth_cli.commands.user:user_get",
    "user.preference.get": "mammoth_cli.commands.user:user_preference_get",
    "user.preference.update": "mammoth_cli.commands.user:user_preference_update",
    "user.update": "mammoth_cli.commands.user:user_update",
    "automation.list": "mammoth_cli.commands.automation:automation_list",
    "automation.capabilities": "mammoth_cli.commands.automation:automation_capabilities",
    "automation.get": "mammoth_cli.commands.automation:automation_get",
    "automation.trash": "mammoth_cli.commands.automation:automation_trash",
    "automation.restore": "mammoth_cli.commands.automation:automation_restore",
    "automation.delete": "mammoth_cli.commands.automation:automation_delete",
    "automation.create": "mammoth_cli.commands.automation:automation_create",
    "automation.update": "mammoth_cli.commands.automation:automation_update",
    "automation.run": "mammoth_cli.commands.automation:automation_run",
    "webhook.create": "mammoth_cli.commands.webhook:webhook_create",
    "webhook.deliveries": "mammoth_cli.commands.webhook:webhook_deliveries",
    "webhook.delete": "mammoth_cli.commands.webhook:webhook_delete",
    "webhook.get": "mammoth_cli.commands.webhook:webhook_get",
    "webhook.list": "mammoth_cli.commands.webhook:webhook_list",
    "webhook.send": "mammoth_cli.commands.webhook:webhook_send",
    "webhook.send-get": "mammoth_cli.commands.webhook:webhook_send_get",
    "webhook.update": "mammoth_cli.commands.webhook:webhook_update",
    "template.create": "mammoth_cli.commands.template:template_create",
    "template.delete": "mammoth_cli.commands.template:template_delete",
    "template.get": "mammoth_cli.commands.template:template_get",
    "template.list": "mammoth_cli.commands.template:template_list",
    "template.update": "mammoth_cli.commands.template:template_update",
    "schedule.list": "mammoth_cli.commands.schedule:schedule_list",
    "schedule.get": "mammoth_cli.commands.schedule:schedule_get",
    "schedule.create": "mammoth_cli.commands.schedule:schedule_create",
    "schedule.update": "mammoth_cli.commands.schedule:schedule_update",
    "schedule.delete": "mammoth_cli.commands.schedule:schedule_delete",
    "agent.action.delete": "mammoth_cli.commands.agent:agent_action_delete",
    "agent.action.list": "mammoth_cli.commands.agent:agent_action_list",
    "agent.chat": "mammoth_cli.commands.agent:agent_chat",
    "agent.run.extend": "mammoth_cli.commands.agent:agent_run_extend",
    "agent.run.list": "mammoth_cli.commands.agent:agent_run_list",
    "agent.run.pause": "mammoth_cli.commands.agent:agent_run_pause",
    "agent.run.resume": "mammoth_cli.commands.agent:agent_run_resume",
    "agent.run.status": "mammoth_cli.commands.agent:agent_run_status",
    "agent.run.stop": "mammoth_cli.commands.agent:agent_run_stop",
    "agent.run.units.set": "mammoth_cli.commands.agent:agent_run_units_set",
    "agent.run.units.list": "mammoth_cli.commands.agent:agent_run_units_list",
    "agent.run.instance.list": "mammoth_cli.commands.agent:agent_run_instance_list",
    "agent.run.instance.messages": "mammoth_cli.commands.agent:agent_run_instance_messages",
    "agent.run.instance.transcript": "mammoth_cli.commands.agent:agent_run_instance_transcript",
    "agent.run.retry": "mammoth_cli.commands.agent:agent_run_retry",
    "agent.turn.cancel": "mammoth_cli.commands.agent:agent_turn_cancel",
    "agent.message.set-request-kind": "mammoth_cli.commands.agent:agent_message_set_request_kind",
    "agent.plan.approve": "mammoth_cli.commands.agent:agent_plan_approve",
    "agent.plan.discard": "mammoth_cli.commands.agent:agent_plan_discard",
    "agent.plan.skip": "mammoth_cli.commands.agent:agent_plan_skip",
    "agent.plan.edit-proposal": "mammoth_cli.commands.agent:agent_plan_edit_proposal",
    "agent.session.credentials": "mammoth_cli.commands.agent:agent_session_credentials",
    "agent.session.delete": "mammoth_cli.commands.agent:agent_session_delete",
    "agent.session.list": "mammoth_cli.commands.agent:agent_session_list",
    "agent.session.messages": "mammoth_cli.commands.agent:agent_session_messages",
    "agent.session.set-visibility": "mammoth_cli.commands.agent:agent_session_set_visibility",
    "ai.condition.generate": "mammoth_cli.commands.ai:ai_condition_generate",
    "ai.expression.generate": "mammoth_cli.commands.ai:ai_expression_generate",
    "ai.sql.generate": "mammoth_cli.commands.ai:ai_sql_generate",
    "ai.retention.condition": "mammoth_cli.commands.ai:ai_retention_condition",
    "ai.suggestion.list": "mammoth_cli.commands.ai:ai_suggestion_list",
    "addon.connector.add": "mammoth_cli.commands.addon:addon_connector_add",
    "addon.connector.remove": "mammoth_cli.commands.addon:addon_connector_remove",
    "addon.storage.add": "mammoth_cli.commands.addon:addon_storage_add",
    "addon.storage.remove": "mammoth_cli.commands.addon:addon_storage_remove",
    "addon.user.add": "mammoth_cli.commands.addon:addon_user_add",
    "addon.user.remove": "mammoth_cli.commands.addon:addon_user_remove",
    "external-key.create": "mammoth_cli.commands.external_key:external_key_create",
    "external-key.delete": "mammoth_cli.commands.external_key:external_key_delete",
    "external-key.get": "mammoth_cli.commands.external_key:external_key_get",
    "external-key.list": "mammoth_cli.commands.external_key:external_key_list",
    "client-app.create": "mammoth_cli.commands.client_app:client_app_create",
    "client-app.delete": "mammoth_cli.commands.client_app:client_app_delete",
    "client-app.get": "mammoth_cli.commands.client_app:client_app_get",
    "client-app.list": "mammoth_cli.commands.client_app:client_app_list",
    "client-app.update": "mammoth_cli.commands.client_app:client_app_update",
    "token.create": "mammoth_cli.commands.client_app:client_app_create",
    "token.list": "mammoth_cli.commands.client_app:client_app_list",
    "token.revoke": "mammoth_cli.commands.client_app:client_app_delete",
    "report.list": "mammoth_cli.commands.report:report_list",
    "activity.list": "mammoth_cli.commands.activity:activity_list",
    "activity.export": "mammoth_cli.commands.activity:activity_export",
    "billing.chargebee-plan": "mammoth_cli.commands.billing:billing_chargebee_plan",
    "billing.hosted-page": "mammoth_cli.commands.billing:billing_hosted_page",
    "billing.invoice.charge": "mammoth_cli.commands.billing:billing_invoice_charge",
    "billing.invoice.list": "mammoth_cli.commands.billing:billing_invoice_list",
    "billing.stripe.cancel": "mammoth_cli.commands.billing:billing_stripe_cancel",
    "billing.stripe.checkout-url": "mammoth_cli.commands.billing:billing_stripe_checkout_url",
    "billing.stripe.create": "mammoth_cli.commands.billing:billing_stripe_create",
    "billing.stripe.end-trial": "mammoth_cli.commands.billing:billing_stripe_end_trial",
    "billing.stripe.get": "mammoth_cli.commands.billing:billing_stripe_get",
    "billing.stripe.history": "mammoth_cli.commands.billing:billing_stripe_history",
    "billing.stripe.payment-method.delete": (
        "mammoth_cli.commands.billing:billing_stripe_payment_method_delete"
    ),
    "billing.stripe.payment-method.list": (
        "mammoth_cli.commands.billing:billing_stripe_payment_method_list"
    ),
    "billing.stripe.payment-method.set-default": (
        "mammoth_cli.commands.billing:billing_stripe_payment_method_set_default"
    ),
    "billing.stripe.portal-url": "mammoth_cli.commands.billing:billing_stripe_portal_url",
    "billing.stripe.preview-invoice": "mammoth_cli.commands.billing:billing_stripe_preview_invoice",
    "billing.stripe.recheck-limits": "mammoth_cli.commands.billing:billing_stripe_recheck_limits",
    "billing.stripe.resume": "mammoth_cli.commands.billing:billing_stripe_resume",
    "billing.stripe.retry-payment": "mammoth_cli.commands.billing:billing_stripe_retry_payment",
    "billing.stripe.status": "mammoth_cli.commands.billing:billing_stripe_status",
    "billing.stripe.storage.set": "mammoth_cli.commands.billing:billing_stripe_storage_set",
    "billing.stripe.sync": "mammoth_cli.commands.billing:billing_stripe_sync",
    "billing.stripe.upcoming-invoice": (
        "mammoth_cli.commands.billing:billing_stripe_upcoming_invoice"
    ),
    "billing.stripe.usage": "mammoth_cli.commands.billing:billing_stripe_usage",
    "billing.subscription.get": "mammoth_cli.commands.billing:billing_subscription_get",
    "billing.subscription.update": "mammoth_cli.commands.billing:billing_subscription_update",
    "support.connector.create": "mammoth_cli.commands.support:support_connector_create",
    "support.connector.delete": "mammoth_cli.commands.support:support_connector_delete",
    "support.connector.list": "mammoth_cli.commands.support:support_connector_list",
    "support.connector.update": "mammoth_cli.commands.support:support_connector_update",
    "support.connector-profile.add-connector": (
        "mammoth_cli.commands.support:support_connector_profile_add_connector"
    ),
    "support.connector-profile.create": (
        "mammoth_cli.commands.support:support_connector_profile_create"
    ),
    "support.connector-profile.delete": (
        "mammoth_cli.commands.support:support_connector_profile_delete"
    ),
    "support.connector-profile.list": "mammoth_cli.commands.support:support_connector_profile_list",
    "support.connector-profile.update": (
        "mammoth_cli.commands.support:support_connector_profile_update"
    ),
    "support.feature.create": "mammoth_cli.commands.support:support_feature_create",
    "support.feature.delete": "mammoth_cli.commands.support:support_feature_delete",
    "support.feature.list": "mammoth_cli.commands.support:support_feature_list",
    "support.feature.update": "mammoth_cli.commands.support:support_feature_update",
    "support.feature-profile.add-feature": (
        "mammoth_cli.commands.support:support_feature_profile_add_feature"
    ),
    "support.feature-profile.create": "mammoth_cli.commands.support:support_feature_profile_create",
    "support.feature-profile.delete": "mammoth_cli.commands.support:support_feature_profile_delete",
    "support.feature-profile.list": "mammoth_cli.commands.support:support_feature_profile_list",
    "support.feature-profile.update": "mammoth_cli.commands.support:support_feature_profile_update",
    "support.ownership.transfer": "mammoth_cli.commands.support:support_ownership_transfer",
    "support.plan.archive": "mammoth_cli.commands.support:support_plan_archive",
    "support.plan.unarchive": "mammoth_cli.commands.support:support_plan_unarchive",
    "support.plan.storage-option.list": (
        "mammoth_cli.commands.support:support_plan_storage_option_list"
    ),
    "support.plan.storage-option.create": (
        "mammoth_cli.commands.support:support_plan_storage_option_create"
    ),
    "support.plan.storage-option.update": (
        "mammoth_cli.commands.support:support_plan_storage_option_update"
    ),
    "support.plan.storage-option.archive": (
        "mammoth_cli.commands.support:support_plan_storage_option_archive"
    ),
    "support.template.list": "mammoth_cli.commands.support_template:support_template_list",
    "support.template.edit": "mammoth_cli.commands.support_template:support_template_edit",
    "support.template.data-preview": (
        "mammoth_cli.commands.support_template:support_template_data_preview"
    ),
    "support.template.canvas": "mammoth_cli.commands.support_template:support_template_canvas",
    "support.template.publish": "mammoth_cli.commands.support_template:support_template_publish",
    "support.template.unpublish": (
        "mammoth_cli.commands.support_template:support_template_unpublish"
    ),
    "support.template.retire": "mammoth_cli.commands.support_template:support_template_retire",
    "support.template.inspect": "mammoth_cli.commands.support_template:support_template_inspect",
    "support.template.import": "mammoth_cli.commands.support_template:support_template_import",
    "support.template.thumbnail.set": (
        "mammoth_cli.commands.support_template:support_template_thumbnail_set"
    ),
    "support.template.thumbnail.clear": (
        "mammoth_cli.commands.support_template:support_template_thumbnail_clear"
    ),
    "support.template.discard": "mammoth_cli.commands.support_template:support_template_discard",
    "support.template.snapshots": (
        "mammoth_cli.commands.support_template:support_template_snapshots"
    ),
    "support.template.audit": "mammoth_cli.commands.support_template:support_template_audit",
    "support.template.export": "mammoth_cli.commands.support_template:support_template_export",
    "support.template.export-dashboard": (
        "mammoth_cli.commands.support_template:support_template_export_dashboard"
    ),
    "support.plan.chargebee-list": "mammoth_cli.commands.support:support_plan_chargebee_list",
    "support.plan.create": "mammoth_cli.commands.support:support_plan_create",
    "support.plan.delete": "mammoth_cli.commands.support:support_plan_delete",
    "support.plan.get": "mammoth_cli.commands.support:support_plan_get",
    "support.plan.list": "mammoth_cli.commands.support:support_plan_list",
    "support.plan.self-serve-list": "mammoth_cli.commands.support:support_plan_self_serve_list",
    "support.plan.update": "mammoth_cli.commands.support:support_plan_update",
    "support.plan.update-storage-tiers": (
        "mammoth_cli.commands.support:support_plan_update_storage_tiers"
    ),
    "support.subscription.create": "mammoth_cli.commands.support:support_subscription_create",
    "support.subscription.get": "mammoth_cli.commands.support:support_subscription_get",
    "support.subscription.update": "mammoth_cli.commands.support:support_subscription_update",
    "support.user.list-all": "mammoth_cli.commands.support:support_user_list_all",
    "support.user.register": "mammoth_cli.commands.support:support_user_register",
    "support.user.update": "mammoth_cli.commands.support:support_user_update",
    "support.workspace.create": "mammoth_cli.commands.support:support_workspace_create",
    "support.workspace.delete": "mammoth_cli.commands.support:support_workspace_delete",
    "support.workspace.get": "mammoth_cli.commands.support:support_workspace_get",
    "support.workspace.list": "mammoth_cli.commands.support:support_workspace_list",
    "support.workspace.restore-access": (
        "mammoth_cli.commands.support:support_workspace_restore_access"
    ),
    "support.workspace.suspend-access": (
        "mammoth_cli.commands.support:support_workspace_suspend_access"
    ),
    "support.workspace.update": "mammoth_cli.commands.support:support_workspace_update",
    "support.workspace.user.add": "mammoth_cli.commands.support:support_workspace_user_add",
    "support.workspace.user.list": "mammoth_cli.commands.support:support_workspace_user_list",
    "support.workspace.user.remove": "mammoth_cli.commands.support:support_workspace_user_remove",
    "support.workspace.user.transfer": (
        "mammoth_cli.commands.support:support_workspace_user_transfer"
    ),
    "support.billing.cancel-subscription": (
        "mammoth_cli.commands.support:support_billing_cancel_subscription"
    ),
    "support.billing.change-plan": "mammoth_cli.commands.support:support_billing_change_plan",
    "support.billing.end-trial": "mammoth_cli.commands.support:support_billing_end_trial",
    "support.billing.refund": "mammoth_cli.commands.support:support_billing_refund",
    "support.billing.retry-payment": "mammoth_cli.commands.support:support_billing_retry_payment",
    "support.billing.start-trial": "mammoth_cli.commands.support:support_billing_start_trial",
    "support.connector.bucket-impact": (
        "mammoth_cli.commands.support:support_connector_bucket_impact"
    ),
    "support.deal.activity": "mammoth_cli.commands.support:support_deal_activity",
    "support.deal.cancel-move-to-partner": (
        "mammoth_cli.commands.support:support_deal_cancel_move_to_partner"
    ),
    "support.deal.create": "mammoth_cli.commands.support:support_deal_create",
    "support.deal.get": "mammoth_cli.commands.support:support_deal_get",
    "support.deal.list": "mammoth_cli.commands.support:support_deal_list",
    "support.deal.move-to-partner": "mammoth_cli.commands.support:support_deal_move_to_partner",
    "support.deal.opt-in": "mammoth_cli.commands.support:support_deal_opt_in",
    "support.deal.preview-entitlement": (
        "mammoth_cli.commands.support:support_deal_preview_entitlement"
    ),
    "support.deal.update": "mammoth_cli.commands.support:support_deal_update",
    "support.entitlement.registry": "mammoth_cli.commands.support:support_entitlement_registry",
    "support.identity.get": "mammoth_cli.commands.support:support_identity_get",
    "support.identity.list": "mammoth_cli.commands.support:support_identity_list",
    "support.partner.activity": "mammoth_cli.commands.support:support_partner_activity",
    "support.partner.billing": "mammoth_cli.commands.support:support_partner_billing",
    "support.partner.charge-invoices": (
        "mammoth_cli.commands.support:support_partner_charge_invoices"
    ),
    "support.partner.client.cancel-detach": (
        "mammoth_cli.commands.support:support_partner_client_cancel_detach"
    ),
    "support.partner.client.delete": "mammoth_cli.commands.support:support_partner_client_delete",
    "support.partner.client.detach": "mammoth_cli.commands.support:support_partner_client_detach",
    "support.partner.client.list": "mammoth_cli.commands.support:support_partner_client_list",
    "support.partner.create": "mammoth_cli.commands.support:support_partner_create",
    "support.partner.get": "mammoth_cli.commands.support:support_partner_get",
    "support.partner.invoices": "mammoth_cli.commands.support:support_partner_invoices",
    "support.partner.list": "mammoth_cli.commands.support:support_partner_list",
    "support.partner.send-payment-link": (
        "mammoth_cli.commands.support:support_partner_send_payment_link"
    ),
    "support.partner.update": "mammoth_cli.commands.support:support_partner_update",
    "support.plan.catalog": "mammoth_cli.commands.support:support_plan_catalog",
    "support.search": "mammoth_cli.commands.support:support_search",
    "support.triage": "mammoth_cli.commands.support:support_triage",
    "support.usage-tiles": "mammoth_cli.commands.support:support_usage_tiles",
    "support.workspace.activity": "mammoth_cli.commands.support:support_workspace_activity",
    "support.workspace.archive": "mammoth_cli.commands.support:support_workspace_archive",
    "support.workspace.archive-info": "mammoth_cli.commands.support:support_workspace_archive_info",
    "support.workspace.chargebee-cancelled": (
        "mammoth_cli.commands.support:support_workspace_chargebee_cancelled"
    ),
    "support.workspace.deal-seed": "mammoth_cli.commands.support:support_workspace_deal_seed",
    "support.workspace.entitlement": "mammoth_cli.commands.support:support_workspace_entitlement",
    "support.workspace.invite.cancel": (
        "mammoth_cli.commands.support:support_workspace_invite_cancel"
    ),
    "support.workspace.invite.resend": (
        "mammoth_cli.commands.support:support_workspace_invite_resend"
    ),
    "support.workspace.restore-archive": (
        "mammoth_cli.commands.support:support_workspace_restore_archive"
    ),
    "view.list": "mammoth_cli.commands.view.listing:view_list",
    "view.bulk-delete": "mammoth_cli.commands.view.listing:view_bulk_delete",
    "view.active-user.list": "mammoth_cli.commands.view.listing:view_active_user_list",
    "view.active-user.mark": "mammoth_cli.commands.view.listing:view_active_user_mark",
    "view.parameter-context": "mammoth_cli.commands.view.listing:view_parameter_context",
    "view.preview": "mammoth_cli.commands.view.lifecycle:view_preview",
    "view.restore": "mammoth_cli.commands.view.lifecycle:view_restore",
    "view.trash": "mammoth_cli.commands.view.lifecycle:view_trash",
    "view.impact": "mammoth_cli.commands.view.lifecycle:view_impact",
    "view.analyze": "mammoth_cli.commands.view.lifecycle:view_analyze",
    "view.optimize": "mammoth_cli.commands.view.lifecycle:view_optimize",
    "view.compare": "mammoth_cli.commands.view.lifecycle:view_compare",
    "view.update": "mammoth_cli.commands.view.lifecycle:view_update",
    "view.explore-panel.get": "mammoth_cli.commands.view.lifecycle:view_explore_panel_get",
    "view.share": "mammoth_cli.commands.view.share:view_share",
    "view.share.settings.get": "mammoth_cli.commands.view.share:view_share_settings_get",
    "view.share.settings.set": "mammoth_cli.commands.view.share:view_share_settings_set",
    "view.explore-panel.set": "mammoth_cli.commands.view.lifecycle:view_explore_panel_set",
    "view.explore-panel.edit": "mammoth_cli.commands.view_explore:view_explore_panel_edit",
    "view.explore-panel.add-to-dashboard": (
        "mammoth_cli.commands.view_explore:view_explore_panel_add_to_dashboard"
    ),
    "view.explore-panel.export-image": (
        "mammoth_cli.commands.view_explore:view_explore_panel_export_image"
    ),
    "view.data.get": "mammoth_cli.commands.view.data_read:view_data_get",
    "view.data.query": "mammoth_cli.commands.view.data_read:view_data_query",
    "view.data.aggregate": "mammoth_cli.commands.view.aggregate:view_data_aggregate_rounded",
    "view.data.compare": "mammoth_cli.commands.view.aggregate:view_data_compare",
    "view.data.explore": "mammoth_cli.commands.view.explore:view_data_explore",
    "view.data.profile": "mammoth_cli.commands.view_profile:view_data_profile",
    "view.data.drivers": "mammoth_cli.commands.view_drivers:view_data_drivers",
    "view.data.forecast": "mammoth_cli.commands.view_forecast:view_data_forecast",
    "view.exportable-config.get": "mammoth_cli.commands.view.formatting:view_exportable_config_get",
    "view.exportable-config.apply": (
        "mammoth_cli.commands.view.formatting:view_exportable_config_apply"
    ),
    "view.conditional-format.create": (
        "mammoth_cli.commands.view.formatting:view_conditional_format_create"
    ),
    "view.conditional-format.delete-all": (
        "mammoth_cli.commands.view.formatting:view_conditional_format_delete_all"
    ),
    "view.conditional-format.list": (
        "mammoth_cli.commands.view.formatting:view_conditional_format_list"
    ),
    "view.conditional-format.replace": (
        "mammoth_cli.commands.view.formatting:view_conditional_format_replace"
    ),
    "view.conditional-format.update": (
        "mammoth_cli.commands.view.formatting:view_conditional_format_update"
    ),
    "view.checkpoint.create": "mammoth_cli.commands.view.checks:view_checkpoint_create",
    "view.checkpoint.delete": "mammoth_cli.commands.view.checks:view_checkpoint_delete",
    "view.checkpoint.get": "mammoth_cli.commands.view.checks:view_checkpoint_get",
    "view.checkpoint.list": "mammoth_cli.commands.view.checks:view_checkpoint_list",
    "view.checkpoint.update": "mammoth_cli.commands.view.checks:view_checkpoint_update",
    "view.data-check.create": "mammoth_cli.commands.view.checks:view_data_check_create",
    "view.data-check.delete": "mammoth_cli.commands.view.checks:view_data_check_delete",
    "view.data-check.get": "mammoth_cli.commands.view.checks:view_data_check_get",
    "view.data-check.list": "mammoth_cli.commands.view.checks:view_data_check_list",
    "view.data-check.update": "mammoth_cli.commands.view.checks:view_data_check_update",
    "view.derivative.create": "mammoth_cli.commands.view.derivatives:view_derivative_create",
    "view.derivative.data": "mammoth_cli.commands.view.derivatives:view_derivative_data",
    "view.derivative.delete": "mammoth_cli.commands.view.derivatives:view_derivative_delete",
    "view.derivative.list": "mammoth_cli.commands.view.derivatives:view_derivative_list",
    "view.derivative.update": "mammoth_cli.commands.view.derivatives:view_derivative_update",
    "view.version.apply": "mammoth_cli.commands.view.derivatives:view_version_apply",
    "view.version.delete": "mammoth_cli.commands.view.derivatives:view_version_delete",
    "view.version.get": "mammoth_cli.commands.view.derivatives:view_version_get",
    "view.version.list": "mammoth_cli.commands.view.derivatives:view_version_list",
    "view.version.update": "mammoth_cli.commands.view.derivatives:view_version_update",
    "view.ai.generate-data": "mammoth_cli.commands.view.pipeline:view_ai_generate_data",
    "view.ai.generation-info": "mammoth_cli.commands.view.pipeline:view_ai_generation_info",
    "view.ai.profile": "mammoth_cli.commands.view.pipeline:view_ai_profile",
    "view.draft.command": "mammoth_cli.commands.view.pipeline:view_draft_command",
    "view.pipeline.edit": "mammoth_cli.commands.view.pipeline:view_pipeline_edit",
    "view.pipeline.get": "mammoth_cli.commands.view.pipeline:view_pipeline_get",
    "view.pipeline.items": "mammoth_cli.commands.view.pipeline:view_pipeline_items",
    "view.pipeline.items-all": "mammoth_cli.commands.view.pipeline:view_pipeline_items_all",
    "view.pipeline.rerun": "mammoth_cli.commands.view.pipeline:view_pipeline_rerun",
    "view.pipeline.run": "mammoth_cli.commands.view.pipeline:view_pipeline_run",
    "view.pipeline.wait": "mammoth_cli.commands.view.pipeline:view_pipeline_wait",
    "view.task.add": "mammoth_cli.commands.view.pipeline:view_task_add",
    "view.task.delete": "mammoth_cli.commands.view.pipeline:view_task_delete",
    "view.task.get": "mammoth_cli.commands.view.pipeline:view_task_get",
    "view.task.list": "mammoth_cli.commands.view.pipeline:view_task_list",
    "view.task.preview": "mammoth_cli.commands.view.pipeline:view_task_preview",
    "view.task.update": "mammoth_cli.commands.view.pipeline:view_task_update",
    "view.export.create": "mammoth_cli.commands.view.export:view_export_create",
    "view.export.csv": "mammoth_cli.commands.view.export:view_export_csv",
    "view.export.download": "mammoth_cli.commands.view.export:view_export_download",
    "view.export.delete": "mammoth_cli.commands.view.export:view_export_delete",
    "view.export.get": "mammoth_cli.commands.view.export:view_export_get",
    "view.export.list": "mammoth_cli.commands.view.export:view_export_list",
    "view.export.runs": "mammoth_cli.commands.view.export:view_export_runs",
    "view.export.rest-fill": "mammoth_cli.commands.view.export:view_export_rest_fill",
    "view.summary": "mammoth_cli.commands.view.export:view_summary",
    "workspace.export-hosts.get": "mammoth_cli.commands.workspace:workspace_export_hosts_get",
    "workspace.export-hosts.set": "mammoth_cli.commands.workspace:workspace_export_hosts_set",
    "workspace.email-settings.get": "mammoth_cli.commands.workspace:workspace_email_settings_get",
    "workspace.email-settings.kind.set": (
        "mammoth_cli.commands.workspace:workspace_email_settings_kind_set"
    ),
    "workspace.email-settings.setup.set": (
        "mammoth_cli.commands.workspace:workspace_email_settings_setup_set"
    ),
    "workflow.duplicate": "mammoth_cli.commands.workflow:workflow_duplicate",
    "workflow.save-undo": "mammoth_cli.commands.workflow:workflow_save_undo",
    "workflow.save-cancel-step": "mammoth_cli.commands.workflow:workflow_save_cancel_step",
    # The Workflows API: what can run, and how a run went.
    "workflow.runnable": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.run.status": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.run.result": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.verify-callback": "mammoth_cli.commands.workflow_callback:workflow_verify_callback",
    "dashboard.email-updates.list": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dashboard.email-updates.get": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dashboard.email-updates.set": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dashboard.email-updates.me.get": (
        "mammoth_cli.commands.dashboard.generated:generated_dashboard"
    ),
    "dashboard.email-updates.me.set": (
        "mammoth_cli.commands.dashboard.generated:generated_dashboard"
    ),
    "dashboard.email-updates.test": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "collection.email-updates.get": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "collection.email-updates.set": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "collection.email-updates.me.get": (
        "mammoth_cli.commands.dashboard.generated:generated_dashboard"
    ),
    "collection.email-updates.me.set": (
        "mammoth_cli.commands.dashboard.generated:generated_dashboard"
    ),
    "collection.email-updates.test": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dashboard.live-chart.list": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dashboard.live-chart.create": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dashboard.live-chart.get": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dashboard.live-chart.audience": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dashboard.live-chart.usage": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dashboard.live-chart.placement": (
        "mammoth_cli.commands.dashboard.generated:generated_dashboard"
    ),
    "dashboard.oembed": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "view.export.publish-db": "mammoth_cli.commands.view.export:view_export_publish_db",
    "view.export.publish-db-update": (
        "mammoth_cli.commands.view.export:view_export_publish_db_update"
    ),
    "view.export.update": "mammoth_cli.commands.view.export:view_export_update",
    "view.export.dataset": "mammoth_cli.commands.view.export_specialized:view_export_specialized",
    "view.export.managed-s3": (
        "mammoth_cli.commands.view.export_specialized:view_export_specialized"
    ),
    "view.export.live-link": "mammoth_cli.commands.view.export_specialized:view_export_specialized",
    "view.export.azure-blob": (
        "mammoth_cli.commands.view.export_specialized:view_export_specialized"
    ),
    "view.export.bigquery": "mammoth_cli.commands.view.export_specialized:view_export_specialized",
    "view.export.elasticsearch": (
        "mammoth_cli.commands.view.export_specialized:view_export_specialized"
    ),
    "view.export.email": "mammoth_cli.commands.view.export_specialized:view_export_specialized",
    "view.export.ftp": "mammoth_cli.commands.view.export_specialized:view_export_specialized",
    "view.export.mssql": "mammoth_cli.commands.view.export_specialized:view_export_specialized",
    "view.export.mysql": "mammoth_cli.commands.view.export_specialized:view_export_specialized",
    "view.export.onedrive": "mammoth_cli.commands.view.export_specialized:view_export_specialized",
    "view.export.postgres": "mammoth_cli.commands.view.export_specialized:view_export_specialized",
    "view.export.powerbi": "mammoth_cli.commands.view.export_specialized:view_export_specialized",
    "view.export.redshift": "mammoth_cli.commands.view.export_specialized:view_export_specialized",
    "view.export.rest": "mammoth_cli.commands.view.export_specialized:view_export_specialized",
    "view.export.sftp": "mammoth_cli.commands.view.export_specialized:view_export_specialized",
    "view.export.sharepoint": (
        "mammoth_cli.commands.view.export_specialized:view_export_specialized"
    ),
    "view.export.tableau": "mammoth_cli.commands.view.export_specialized:view_export_specialized",
    "view.create": "mammoth_cli.commands.view_ops.crud:view_create",
    "view.variants.create": "mammoth_cli.commands.view_ops.crud:view_variants_create",
    "view.get": "mammoth_cli.commands.view_ops.crud:view_get",
    "view.delete": "mammoth_cli.commands.view_ops.crud:view_delete",
    "view.draft.enter": "mammoth_cli.commands.view_ops.draft:view_draft_enter",
    "view.draft.status": "mammoth_cli.commands.view_ops.draft:view_draft_status",
    "view.draft.submit": "mammoth_cli.commands.view_ops.draft:view_draft_submit",
    "view.draft.discard": "mammoth_cli.commands.view_ops.draft:view_draft_discard",
    "view.draft.auto-run": "mammoth_cli.commands.view_ops.draft:view_draft_auto_run",
    "view.transform.add-column": (
        "mammoth_cli.commands.view_ops.transforms:view_transform_add_column"
    ),
    "view.transform.add-sql": "mammoth_cli.commands.view_ops.transforms:view_transform_add_sql",
    "view.transform.ai": "mammoth_cli.commands.view_ops.transforms:view_transform_ai",
    "view.transform.batch": "mammoth_cli.commands.view_ops.batch:view_transform_batch",
    "view.transform.bulk-replace": (
        "mammoth_cli.commands.view_ops.transforms:view_transform_bulk_replace"
    ),
    "view.transform.combine-columns": (
        "mammoth_cli.commands.view_ops.transforms:view_transform_combine_columns"
    ),
    "view.transform.convert-type": (
        "mammoth_cli.commands.view_ops.transforms:view_transform_convert_type"
    ),
    "view.transform.copy-columns": (
        "mammoth_cli.commands.view_ops.transforms:view_transform_copy_columns"
    ),
    "view.transform.crosstab": "mammoth_cli.commands.view_ops.transforms:view_transform_crosstab",
    "view.transform.date-diff": "mammoth_cli.commands.view_ops.transforms:view_transform_date_diff",
    "view.transform.delete-columns": (
        "mammoth_cli.commands.view_ops.transforms:view_transform_delete_columns"
    ),
    "view.transform.discard-duplicates": (
        "mammoth_cli.commands.view_ops.transforms:view_transform_discard_duplicates"
    ),
    "view.transform.extract-date": (
        "mammoth_cli.commands.view_ops.transforms:view_transform_extract_date"
    ),
    "view.transform.fill-missing": (
        "mammoth_cli.commands.view_ops.transforms:view_transform_fill_missing"
    ),
    "view.transform.filter": "mammoth_cli.commands.view_ops.transforms:view_transform_filter",
    "view.transform.generate-sql": (
        "mammoth_cli.commands.view_ops.transforms:view_transform_generate_sql"
    ),
    "view.transform.increment-date": (
        "mammoth_cli.commands.view_ops.transforms:view_transform_increment_date"
    ),
    "view.transform.join": "mammoth_cli.commands.view_ops.transforms:view_transform_join",
    "view.column.format.set": "mammoth_cli.commands.view_ops.transforms:view_column_format_set",
    "view.transform.json-extract": (
        "mammoth_cli.commands.view_ops.transforms:view_transform_json_extract"
    ),
    "view.transform.limit-rows": (
        "mammoth_cli.commands.view_ops.transforms:view_transform_limit_rows"
    ),
    "view.transform.lookup": "mammoth_cli.commands.view_ops.transforms:view_transform_lookup",
    "view.transform.math": "mammoth_cli.commands.view_ops.transforms:view_transform_math",
    "view.transform.pivot": "mammoth_cli.commands.view_ops.transforms:view_transform_pivot",
    "view.transform.repeat-rows": (
        "mammoth_cli.commands.view_ops.transforms:view_transform_repeat_rows"
    ),
    "view.transform.rename-columns": (
        "mammoth_cli.commands.view_ops.transforms:view_transform_rename_columns"
    ),
    "view.transform.replace": "mammoth_cli.commands.view_ops.transforms:view_transform_replace",
    "view.transform.set-values": (
        "mammoth_cli.commands.view_ops.transforms:view_transform_set_values"
    ),
    "view.transform.small-large": (
        "mammoth_cli.commands.view_ops.transforms:view_transform_small_large"
    ),
    "view.transform.sort": "mammoth_cli.commands.view_ops.transforms:view_transform_sort",
    "view.transform.split": "mammoth_cli.commands.view_ops.transforms:view_transform_split",
    "view.transform.substring": "mammoth_cli.commands.view_ops.transforms:view_transform_substring",
    "view.transform.first-name": (
        "mammoth_cli.commands.view_ops.transforms:view_transform_first_name"
    ),
    "view.transform.update-column": (
        "mammoth_cli.commands.view_ops.transforms:view_transform_update_column"
    ),
    "view.transform.text": "mammoth_cli.commands.view_ops.transforms:view_transform_text",
    "view.transform.unnest": "mammoth_cli.commands.view_ops.transforms:view_transform_unnest",
    "view.transform.window": "mammoth_cli.commands.view_ops.transforms:view_transform_window",
    # Operation-bound commands served by the manifest-driven generic handler.
    "agent.access.me": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workspace.email-group.list": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workspace.email-group.create": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workspace.email-group.update": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workspace.email-group.delete": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workspace.email-group.mark-used": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.draft.list": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.draft.get": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.draft.save": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.draft.delete": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.file-matches": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.health.list": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.health.least": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.people.list": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.audit-csv-all": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.approval.list": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.approval.answer": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.audit": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.audit-csv": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.drop-start.get": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.drop-start.set": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.email.get": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.email.create": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.email.set": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.email.new": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.email.sender-remove": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.email.allow": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.email.leave-out": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.email.use": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.feed-chart.offer": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.feed-chart.point": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.for-each.get": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.for-each.set": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.for-each.delete": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.for-each.run": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.for-each.values": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.name-suggestion.get": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.name-suggestion.dismiss": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.people.get": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.people.owner": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.people.watch": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.people.unwatch": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.production.set": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.promote": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.review.request": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.review.apply": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.review.decline": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.run-now": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.start": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.run-summary.set": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.run-with-file": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.run.compare": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.run.email": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.run.slack": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.send.run-when-clear": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.send.run-when-set": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.slack-me": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.version.list": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.version.diff": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.version.rename": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.version.restore": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.pack.list": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.pack.plan": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.page.list": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.template.unshare": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.template.share-check": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.template.share": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.template.settings": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.template.settings-change": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.describe.kept": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.describe.merge": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.describe.merge-result": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.describe.report-propose": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.describe.report-build": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.describe.sample-from-file": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.files": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.file-columns": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.suggestions": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.block": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.discovery": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.read-too.set": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.split-folders": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.split": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.keep-value": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.duplicate": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.avatar.set": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.topics.set": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.map": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.copies.get": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.copies.update": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.reset-mine": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.join": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.leave": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.table.change": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.table.confirm": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.table.history": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.today.pick": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.test-add-table": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.test-set-questions": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.test-use-table": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.dashboard.candidates": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.dashboard.add": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.dashboard.order": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.dashboard.remove": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.dashboard.to-check": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.dashboard.rooms": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.dashboard.topics": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.rules.groups": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.rules.move": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.rules.set-every": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.builders.get": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.builders.set": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.menu.get": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.menu.set": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.agent-settings.get": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.agent-settings.set": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.asks.count": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.asks.reset": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.invite.get": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.invite.set-mode": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.invite.waiting": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.invite.answer": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.person-alert.list": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.person-alert.set-up": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.person-alert.change": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.person-alert.remove": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.updates.get": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.updates.set": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dashboard.published.explore.get": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dashboard.published.explore.cards": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dashboard.published.explore.data": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dashboard.published.explore.download": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dashboard.published.explore.highlights": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dashboard.published.explore.metrics": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dashboard.published.explore.metric": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dashboard.published.explore.panel.set": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dashboard.published.explore.query": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dashboard.live-chart.saved": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dashboard.live-chart.start-screen.get": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dashboard.live-chart.start-screen.arrange": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dashboard.live-chart.start-screen.add": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dashboard.live-chart.start-screen.remove": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dashboard.own-data.sheet": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dashboard.source-connect.get": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dashboard.source-connect.choose": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dashboard.source-connect.dismiss": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dashboard.source-connect.retry": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dashboard.source-connect.sign-in": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dashboard.text-block.add": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dashboard.view-as.people": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dashboard.writing.start": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.session.connector-handoff.get": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.session.connector-handoff.create": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.session.connector-handoff.cancel": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.session.connector-handoff.continue": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.turn.need": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.session.workflow.list": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.session.workflow.set": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.session.workflow.keep-tables": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.session.workflow.say": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dataset.check.list": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dataset.check.switch-many": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dataset.accounts.get": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dataset.accounts.set": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dataset.check.get": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dataset.check.run": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dataset.check.answer": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dataset.check.rows": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dataset.check.switch": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "view.my-display.update": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "view.step-row-counts": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "view.step-left-out": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "view.rooms-reached": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "view.tally-check": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "view.export.timing": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "view.export.live-link.get": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "view.export.live-link.update": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "view.export.live-link.fetches": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "view.export.live-link.key": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "view.export.live-link.rotate": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "view.export.published-table.list": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "view.export.published-table.drop": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "view.pipeline.trigger.list": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "view.pipeline.trigger.split-columns": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "view.pipeline.trigger.split-column-values": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "view.pipeline.trigger.split": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "view.pipeline.join-key.list": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "view.pipeline.join-key.dismiss": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "view.data-check.failing-condition": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "automation.run-file.check": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "automation.run-file.add-checked": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "automation.run-file.leave-out": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "automation.schedulable-export.list": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "automation.schedulable-export.set-destination": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "automation.receipts.list": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "automation.receipts.summary": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "automation.receipts.email.get": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "automation.receipts.email.make": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "automation.receipts.email.allow": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "automation.receipts.email.leave-out": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "connector.ds-config.augment": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "connector.connection.pick-table": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "connector.draft.source.first-rows": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "connector.draft.source.interpretation-preview": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "connector.draft.source.interpret": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "connector.draft.source.stack.list": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "connector.draft.source.stack.add": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "connector.draft.source.stack.remove": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "connector.draft.script-handoff.create": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "connector.draft.script-handoff.get": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "connector.draft.script-handoff.cancel": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "webhook.test-row": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "file.read-same-way.start": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "file.read-same-way.stop": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "file.apply-formula-drafts": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.ask-data.get": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.ask-data.save": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.ask-data.discovery": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.ask-data.files": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.ask-data.folders": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.ask-data.welcome": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.ask-data.tables": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.ask-data.table-change": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.ask-data.tables-confirm": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.explore.files": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.explore.cards": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.explore.download": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.explore.highlights": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.explore.preview": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.explore.questions": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.explore.display": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.explore-list.get": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.explore-list.save": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.canvas.list": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.canvas.create": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.canvas.addables": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.canvas.stars": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.canvas.get": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.canvas.rename": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.canvas.delete": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.canvas.figure-add": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.canvas.objects-save": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.canvas.snippet-add": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.canvas.star": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.canvas.tile-add": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.chat.chart.list": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.chat.chart.edit": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.chat.chart.undo": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.chat.share.get": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.chat.share.set": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.chat.share.refresh": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.chat.share-people": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.chart-excel": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.alert.list": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.alert.create": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.alert.draft": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.alert.preview": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.alert.update": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.alert.delete": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.alert.pause": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.report.list": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.report.act": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.first-visit.prepare": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.welcome": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.your-data": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.start-over": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.start-screen.chart": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.my-agent.get": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.my-agent.update": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.my-agent.undo": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.my-agent.guess": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.my-agent.prepare": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.my-agent.tile.list": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.my-agent.tile.add-verified": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.my-agent.tile.add": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.offer.next": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.offer.answer": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.pin.list": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.pin.add": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.pin.remove": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.pin.watch": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.pin.unwatch": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.today.ask": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.today.seen": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.today.fact.forget": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.today.block.preview": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.today.block.check": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.today.block.explore": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.today.block.follow-ups": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.today.block.suggest": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.today.asks.get": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.today.asks.save": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.today.asks.about": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.today.asks.ideas": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.today.asks.reset": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.today.asks.skip": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.today.asks.request": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.today.asks.reword": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.today.issue.list": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.today.issue.get": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.menu.get": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.menu.save": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.rules.get": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.rules.save": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workspace.role.list": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workspace.role.create": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workspace.role.update": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workspace.role.delete": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workspace.view-template.list": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workspace.view-template.get": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workspace.view-template.create": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workspace.view-template.delete": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workspace.view-template.check": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workspace.view-template.apply": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workspace.join-request.list": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workspace.join-request.settings.get": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workspace.join-request.settings.set": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workspace.join-request.decide": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workspace.ai.get": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workspace.built-summary": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workspace.own-project": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "user.agent-email.get": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "user.agent-email.set-workspace": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "user.agent-email.ask.get": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "user.agent-email.ask.set": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "user.join-suggestion.get": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "user.join-request.create": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "user.verification-email.send": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "support.beta.list": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "support.beta.feature.set": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "support.beta.workspace.add": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "support.beta.workspace.remove": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "support.workspace.cancel-deletion": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "support.workspace.delete-now": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "support.workspace.user-activity": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "support.workspace.ai.get": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "support.workspace.ai.set": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "support.workspace.ai.report": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "support.notification.list": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "support.notification.editors.set": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "support.notification.route.save": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "support.notification.sends": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "support.notification.test": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "support.notification.tools-key.create": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "support.notification.posthog-key.set": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "support.notification.posthog-key.remove": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "support.notification.slack-token.set": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "support.notification.slack-token.remove": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "support.workflow-template.review-list": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "support.workflow-template.review": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.analytics.get": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.analytics.unanswered.dismiss": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.analytics.unanswered.restore": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.analytics.unanswered.tell-mammoth": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.analytics.unanswered.try": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.analytics.unanswered.try-get": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.analytics.unanswered.wait-for-data": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.asked.get": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.asked.dismiss-proposal": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.asked.verify": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.asked.unverify": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.usage": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.slack.get": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.slack.disconnect": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.slack.link-code": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.slack.resolve-waiting": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.announcement.list": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.announcement.create": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.announcement.change": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.announcement.send": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.announcement.stop": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.announcement.dismiss": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.announcement.reach": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.announcement.auto": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.announcement.mine": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.announcement.dismiss-mine": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.assistant.get": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.assistant.switch": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.assistant.digest": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.assistant.forget-fact": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.assistant.keep-fact": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.assistant.main-room": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.assistant.updates": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.assistant.person.get": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.assistant.person.preview-block": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.assistant.person.brief": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.assistant.person.brief-update": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.assistant.person.undo-change": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.assistant.person.digest": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.assistant.person.main-room": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.assistant.person.move-email": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.assistant.person.cancel-email-move": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.assistant.person.summary-email": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.assistant.person.summary-email-test": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.grant.previous": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.grant.welcome-draft": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.grant.reset-to-preset": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.grant.move-room": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.grant.remove-room": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.grant.send-invite": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.invite-preview": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.main-room.get": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.main-room.pick": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.file-reach": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.room-map": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.room.engagement": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.room.dashboards": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.room.dashboard-hidden": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.room.invite-ask": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.room.invite-cancel": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.room.people": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.room.split.get": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.room.split.set": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.room.split.values": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "topic.draft": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "topic.board-choices": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "topic.history": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "topic.map": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "topic.split": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.today": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.settings.get": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.settings.update": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.grant.list": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.grant.give": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.grant.update": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.grant.revoke": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.people": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.tree": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.askers": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.reach": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.request.list": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.request.mine": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.request.create": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.request.resolve": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.access.request.add-to-context": (
        "mammoth_cli.commands.dashboard.generated:generated_dashboard"
    ),
    "agent.access.chart.save": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.boards": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.create": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.delete": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.get": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.list": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.publish": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.retest": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.suggested-blocks": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.tables": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.test": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.try-block": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.unpublish": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "app.create": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "app.list": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "app.get": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "app.rename": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "app.delete": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "app.push": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "app.pull": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "app.publish": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "app.unpublish": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "app.members.list": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "app.members.add": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "app.members.remove": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "app.open": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "app.build": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "app.templates.list": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "app.templates.use": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "app.env.list": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "app.env.set": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "app.env.unset": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "app.row-rules.get": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "app.row-rules.set": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "app.stop": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "app.resume": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "app.embed-keys.list": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "app.embed-keys.create": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "app.embed-keys.revoke": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "app.embed-session.create": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "app.templates.save": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "app.versions.files": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "topic.list": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "topic.get": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "topic.create": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "topic.update": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "topic.delete": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "topic.tables": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "topic.add-table": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "topic.remove-table": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "topic.confirm": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "topic.add-board": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "topic.remove-board": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "topic.room.add": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "topic.room.remove": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "topic.room.list": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.rules.list": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.rules.add": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.rules.set": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "room.update": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.session.feedback.list": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "agent.turn.rate": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "billing.stripe.held-change.get": "mammoth_cli.commands.billing:billing_stripe_held_change_get",
    "billing.stripe.held-change.cancel": (
        "mammoth_cli.commands.billing:billing_stripe_held_change_cancel"
    ),
    "support.plan.update-entitlements": (
        "mammoth_cli.commands.dashboard.generated:generated_dashboard"
    ),
    "connector.connection.list-all": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "connector.connection.test": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "view.task.preview-cancel": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "view.export.branch-view": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "view.export.branch-view-update": (
        "mammoth_cli.commands.dashboard.generated:generated_dashboard"
    ),
    "view.export.branch-view-preview": (
        "mammoth_cli.commands.dashboard.generated:generated_dashboard"
    ),
    "view.source.get": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "view.source.unlink": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dataset.tool-claim.get": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dataset.tool-claim.redeem": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dashboard.chat.attachment.upload": (
        "mammoth_cli.commands.dashboard.workbook:dashboard_chat_attachment_upload"
    ),
    "dashboard.unpublished": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    # Server-master routes: watched folders and file routing, connector drafts.
    "automation.folders": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "automation.runs": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "automation.route.preview": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "automation.route.order": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "automation.run-file.add-anyway": (
        "mammoth_cli.commands.dashboard.generated:generated_dashboard"
    ),
    "connector.draft.list": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "connector.draft.create": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "connector.draft.known-sources": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "connector.connection.tables": "mammoth_cli.commands.connector:connector_connection_tables",
    "connector.draft.get": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "connector.draft.update": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "connector.draft.discard": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "connector.draft.browse": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "connector.draft.fill": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "connector.draft.open": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "connector.draft.read-tables": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "connector.draft.sample": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "connector.draft.save": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "connector.draft.source.list": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "connector.draft.source.join-candidates": (
        "mammoth_cli.commands.dashboard.generated:generated_dashboard"
    ),
    "connector.draft.source.preview": (
        "mammoth_cli.commands.dashboard.generated:generated_dashboard"
    ),
    # An AI-built connector's spec, secrets left out (mvc-service #7302).
    "connector.draft.spec.get": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "connector.draft.credentials": "mammoth_cli.commands.connector:connector_draft_credentials",
    "connector.version.spec.get": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "connector.version.list": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "connector.version.by-code": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "connector.version.delete": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    # From URL: preview a link, follow or copy a link dataset, list the linked datasets.
    "dataset.from-url.preview": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dataset.from-url.follow": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "dataset.from-url.links": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    # Download several datasets as one file, and what that would hold.
    "dataset.download": "mammoth_cli.commands.dataset.download:dataset_download",
    "dataset.download-plan": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    # Project moves between workspaces (tech admin).
    "support.workspace.project.list": (
        "mammoth_cli.commands.dashboard.generated:generated_dashboard"
    ),
    "support.workspace.project.move-check": (
        "mammoth_cli.commands.dashboard.generated:generated_dashboard"
    ),
    "support.workspace.project.move-start": (
        "mammoth_cli.commands.dashboard.generated:generated_dashboard"
    ),
    "support.project-move.get": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "support.project-move.purge": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    # The project workflow-template catalog (not the legacy workspace `template` group).
    "workflow.template.list": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.template.get": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.template.sample-result": (
        "mammoth_cli.commands.dashboard.generated:generated_dashboard"
    ),
    "workflow.template.rank": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.template.fit": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.template.preview": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.template.samples": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.template.build": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    # Workflow automation: triggers, describe, editing (generic manifest handler).
    "workflow.template.fits": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.page.start": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.run.start": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.run.wait": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.run.list": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.schedule.set": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.after.set": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.after.loops": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.link.create": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.link.remove": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.link.fire": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.schedule.unset": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.after.unset": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.describe.start": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.describe.get": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.describe.wait": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.describe.check": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.describe.build": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.describe.sample": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.describe.fed-by": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.step-lines": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.repeat-counts": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.before-after": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.values": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.held.check": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.sentence.read": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.sentence.dismiss-ask": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.swap.fit": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.swap.apply": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.swap.cancel": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
    "workflow.swap.undo": "mammoth_cli.commands.dashboard.generated:generated_dashboard",
}

# Dashboard operations generated from the reviewed OpenAPI inventory share one
# manifest-driven handler. Existing authored handlers remain authoritative, so
# only the dashboard commands that have none are added. Matching on the SDK
# symbol prefix (rather than importing the generated method list) keeps the
# generated dashboard models off the startup import path.
_DASHBOARD_SDK_PREFIX = "mammoth.api.dashboards.DashboardsAPI."
for _record in load_commands():
    if str(_record.get("sdk_symbol", "")).startswith(_DASHBOARD_SDK_PREFIX):
        _TARGETS.setdefault(
            str(_record["command_id"]),
            "mammoth_cli.commands.dashboard.generated:generated_dashboard",
        )

#: Command id -> handler, imported from its command module on first use.
HANDLERS: Mapping[str, Handler] = LazyTable(_TARGETS)
