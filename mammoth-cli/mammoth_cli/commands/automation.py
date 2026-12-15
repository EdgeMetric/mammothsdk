"""Handlers for the ``automation`` command family (workspace-scoped).

Automations belong to the authenticated workspace; the SDK client already
carries the workspace (and active project) context, so handlers never
construct or forward those ids explicitly. An automation id always comes from
the first CLI positional argument; structured fields (``tasks``,
``conditions``, ``patch``, etc.) come from the strict ``--input`` document.
Handlers dispatch through the generic
:meth:`~mammoth_cli.services.protocol.MammothService.call` seam to the public
SDK method named by the command's reviewed manifest ``sdk_symbol``.
"""

from __future__ import annotations

from typing import Any

from mammoth_cli.commands import automation_datasets, automation_schedule
from mammoth_cli.commands.registry import HandlerResult
from mammoth_cli.errors.envelope import (
    CODE_INVALID_ARGUMENT,
    CODE_MISSING_ARGUMENT,
    CODE_MISSING_FIELD,
    CODE_SDK_SYMBOL_UNRESOLVED,
    EXIT_USAGE,
    CliError,
)
from mammoth_cli.manifest.loader import command_by_id
from mammoth_cli.runtime.confirm import (
    POLICY_CONFIRM_TARGET,
    POLICY_PROMPT_OR_YES,
    POLICY_YES_ALWAYS,
    enforce_confirmation,
)
from mammoth_cli.runtime.invocation import Invocation
from mammoth_cli.runtime.session import open_service, resolved_project
from mammoth_cli.services import automation_summary
from mammoth_cli.services.command_contract import bind_command_inputs
from mammoth_cli.services.delete_check import ensure_deleted

_AUTOMATION_GET_SYMBOL = "mammoth.api.automations.AutomationsAPI.get"


def _symbol(invocation: Invocation) -> str:
    """Return the reviewed backing SDK symbol for this command.

    Args:
        invocation: The current command's resolved global options.

    Returns:
        The dotted SDK symbol recorded in the reviewed manifest.

    Raises:
        CliError: ``sdk_symbol_unresolved`` when no symbol is recorded.
    """
    record = command_by_id(invocation.command_id)
    if record is None or not record.get("sdk_symbol"):
        raise CliError(
            code=CODE_SDK_SYMBOL_UNRESOLVED,
            message=f"No SDK symbol is recorded for '{invocation.command_id}'.",
            exit_status=EXIT_USAGE,
        )
    return str(record["sdk_symbol"])


def _bound_document(invocation: Invocation) -> dict[str, Any]:
    """Return admitted input after the shared S7 contract binding boundary."""
    return bind_command_inputs(invocation.command_id, invocation.load_input() or {})


def _string_positional(invocation: Invocation) -> str | None:
    """Return the first positional argument, or None if absent.

    Args:
        invocation: The current command's resolved global options.

    Returns:
        The first positional argument, or None when there is none.
    """
    return invocation.extra_args[0] if invocation.extra_args else None


def _require_int_positional(invocation: Invocation, name: str) -> int:
    """Return the first positional argument parsed as a required int.

    Args:
        invocation: The current command's resolved global options.
        name: A human-readable name for the argument, used in error messages.

    Returns:
        The parsed integer id.

    Raises:
        CliError: ``missing_argument`` when no positional was given;
            ``invalid_argument`` when it is not an integer.
    """
    if not invocation.extra_args:
        raise CliError(
            code=CODE_MISSING_ARGUMENT,
            message=f"This command requires a {name} argument.",
            exit_status=EXIT_USAGE,
            hint=f"Pass the {name} as a positional argument.",
        )
    raw = invocation.extra_args[0]
    try:
        return int(raw)
    except ValueError as exc:
        raise CliError(
            code=CODE_INVALID_ARGUMENT,
            message=f"The {name} argument '{raw}' is not an integer.",
            exit_status=EXIT_USAGE,
        ) from exc


def _require_field(document: dict[str, Any] | None, field: str) -> Any:
    """Return a required field from the ``--input`` document, or raise usage.

    Args:
        document: The parsed ``--input`` document, or None when absent.
        field: The required field name.

    Returns:
        The field's value.

    Raises:
        CliError: ``missing_field`` when the document is absent or lacks
            ``field``.
    """
    if document is None or field not in document:
        raise CliError(
            code=CODE_MISSING_FIELD,
            message=f"This command requires the '{field}' input field.",
            exit_status=EXIT_USAGE,
            hint=f"Pass it via --input, for example: --input '{{\"{field}\": ...}}'.",
        )
    return document[field]


def _forward_optional(
    document: dict[str, Any], kwargs: dict[str, Any], fields: tuple[str, ...]
) -> None:
    """Copy every admitted input field into ``kwargs`` unchanged.

    Args:
        document: The parsed ``--input`` document.
        kwargs: The keyword-argument mapping being built for the SDK call.
        fields: The optional field names to forward when present.
    """
    for field, value in document.items():
        if field in kwargs and field not in fields:
            continue
        kwargs[field] = value


def _meta(invocation: Invocation, workspace_id: int, project_id: int | None) -> dict[str, Any]:
    """Build the common envelope metadata for an automation command.

    Args:
        invocation: The current command's resolved global options.
        workspace_id: The authenticated workspace id.
        project_id: The active project id, or None when not resolved.

    Returns:
        The envelope metadata mapping.
    """
    return {
        "profile": invocation.profile,
        "workspace_id": workspace_id,
        "project_id": project_id,
    }


#: ``status`` values that mean the automation is gone, whatever else the row says.
_GONE_STATUSES = frozenset({"deleted", "trashed"})


def _is_gone(record: Any) -> bool:
    """True for a listed automation that was deleted or trashed.

    The server never lists these (a permanent delete removes the row, and the trash
    hook filters ``trashed_at`` out of every list), so this only guards against a
    record that still carries the marker, which would make a deleted automation look
    alive in ``automation list``.
    """
    if not isinstance(record, dict):
        return False
    return record.get("trashed_at") is not None or (
        str(record.get("status", "")).lower() in _GONE_STATUSES
    )


def automation_list(invocation: Invocation) -> HandlerResult:
    """List all automations in the active workspace/project.

    Deleted and trashed automations are left out. Each one carries ``summary``: when it runs
    in words (``weekly on Tue at 07:00``), ``next_run`` (while active), how many ``datasets``
    it refreshes or writes, ``last_run`` and, when the last run failed, ``last_failure``.
    """
    with open_service(invocation) as (service, auth):
        data = service.call(_symbol(invocation))
    if isinstance(data, list):
        data = [
            (
                {**record, "summary": automation_summary.summary(record)}
                if isinstance(record, dict)
                else record
            )
            for record in data
            if not _is_gone(record)
        ]
    return data, _meta(invocation, auth.workspace_id, resolved_project(invocation))


def automation_capabilities(invocation: Invocation) -> HandlerResult:
    """List every task, trigger, option and file format automations support."""
    with open_service(invocation) as (service, auth):
        data = service.call(_symbol(invocation))
    return data, _meta(invocation, auth.workspace_id, resolved_project(invocation))


def automation_get(invocation: Invocation) -> HandlerResult:
    """Get one automation by id. Automation id is positional."""
    automation_id = _require_int_positional(invocation, "automation id")
    with open_service(invocation) as (service, auth):
        data = service.call(_symbol(invocation), automation_id=automation_id)
    return data, _meta(invocation, auth.workspace_id, resolved_project(invocation))


def automation_trash(invocation: Invocation) -> HandlerResult:
    """Move one automation to trash (reversible). Automation id is positional."""
    automation_id = _require_int_positional(invocation, "automation id")
    with open_service(invocation) as (service, auth):
        data = service.call(_symbol(invocation), automation_id=automation_id)
    return data, _meta(invocation, auth.workspace_id, resolved_project(invocation))


def automation_restore(invocation: Invocation) -> HandlerResult:
    """Restore one trashed automation. Automation id is positional."""
    automation_id = _require_int_positional(invocation, "automation id")
    with open_service(invocation) as (service, auth):
        data = service.call(_symbol(invocation), automation_id=automation_id)
    return data, _meta(invocation, auth.workspace_id, resolved_project(invocation))


def automation_delete(invocation: Invocation) -> HandlerResult:
    """Permanently delete one automation by id. Prompt or ``--yes`` required."""
    automation_id = _require_int_positional(invocation, "automation id")
    enforce_confirmation(
        invocation,
        policy=POLICY_PROMPT_OR_YES,
        action=f"delete automation {automation_id}",
    )
    with open_service(invocation) as (service, auth):
        data = service.call(_symbol(invocation), automation_id=automation_id)
        # Read it back: gone (or in the trash) is the verified outcome of a delete.
        ensure_deleted(
            service,
            noun="automation",
            resource_id=automation_id,
            read_symbol="mammoth.api.automations.AutomationsAPI.get",
            read_kwargs={"automation_id": automation_id},
            responses=(data,),
        )
    result = {**data} if isinstance(data, dict) else {}
    return {**result, "automation_id": automation_id, "deleted": [automation_id]}, _meta(
        invocation, auth.workspace_id, resolved_project(invocation)
    )


_RETENTION_TASK = "apply_retention_policy"
_UNATTENDED_DELETE_TARGET = "unattended-delete"


def _is_retention(task: dict[str, Any]) -> bool:
    """Whether *task* is, or may be taken for, a retention task.

    A task with no ``task_type`` whose details carry a retention field (``rule_type`` or
    ``action``) counts too, so the gate fails closed.

    Args:
        task: One task, as sent.

    Returns:
        True for ``apply_retention_policy``, or an untyped task with retention details.
    """
    task_type = task.get("task_type")
    if task_type is not None:
        return bool(task_type == _RETENTION_TASK)
    details = task.get("details")
    return isinstance(details, dict) and bool({"rule_type", "action"} & set(details))


def _default_retention_approval(tasks: list[Any]) -> tuple[list[Any], bool]:
    """Default each retention task to ``require_approval`` and say if one deletes unattended.

    Args:
        tasks: A task list, as ``automation create`` or a ``details`` patch sends it.

    Returns:
        The tasks with an omitted ``require_approval`` set to true, and whether any
        retention task sets it to anything but true with the ``delete`` action (the default).
    """
    guarded: list[Any] = []
    unattended = False
    for task in tasks:
        details = task.get("details") if isinstance(task, dict) else None
        if not (isinstance(task, dict) and isinstance(details, dict) and _is_retention(task)):
            guarded.append(task)
        elif "require_approval" not in details:
            guarded.append({**task, "details": {**details, "require_approval": True}})
        else:
            # Anything but a real true: the route's bool reads "false", 0, "no" and "off" as
            # false, so only ``is False`` would let those through ungated.
            unattended = unattended or (
                details["require_approval"] is not True
                and details.get("action", "delete") == "delete"
            )
            guarded.append(task)
    return guarded, unattended


def _guard_retention_tasks(invocation: Invocation, tasks: Any, name: str) -> Any:
    """Default retention tasks to ``require_approval`` and gate an unattended delete.

    The route defaults ``require_approval`` to false, so a retention task with
    the default ``delete`` action would hard-delete batches on every run with no
    one approving. Here an omitted ``require_approval`` becomes true; an explicit
    false with a delete action needs ``--yes --confirm unattended-delete``, and that
    one ``--confirm`` is all the create asks for (mammothsdk#550: the name check that
    runs before the handler wanted the name too, so no value passed both). With no
    unattended delete, a ``--confirm`` that is not the name is refused as a typo.

    Args:
        invocation: The current command's resolved options.
        tasks: The ``tasks`` input field.
        name: The automation's name.

    Returns:
        The tasks to send.

    Raises:
        CliError: ``confirmation_required`` or ``confirmation_target_mismatch``.
    """
    if not isinstance(tasks, list):
        _refuse_confirm_other_than(invocation, name)
        return tasks
    guarded, unattended = _default_retention_approval(tasks)
    if unattended:
        enforce_confirmation(
            invocation,
            policy=POLICY_CONFIRM_TARGET,
            action=(
                "create a retention policy that DELETES matching batches on every run without "
                "approval (require_approval is false)"
            ),
            target=_UNATTENDED_DELETE_TARGET,
        )
    else:
        _refuse_confirm_other_than(invocation, name)
    return guarded


def _refuse_confirm_other_than(invocation: Invocation, name: str, verb: str = "create") -> None:
    """Refuse a ``--confirm`` that is neither absent nor the automation's name or id.

    Args:
        invocation: The current command's resolved options.
        name: The automation's name (create) or id (update).
        verb: What the command does to the automation, for the hint.

    Raises:
        CliError: ``confirmation_target_mismatch``.
    """
    confirm = invocation.confirm
    if confirm is None or str(confirm).strip() == name.strip():
        return
    raise CliError(
        code="confirmation_target_mismatch",
        message=f"--confirm {confirm} does not match the target ({name}), so nothing was changed.",
        exit_status=EXIT_USAGE,
        hint=(
            f"Drop --confirm: --yes is enough to {verb} an automation. --confirm "
            f"{_UNATTENDED_DELETE_TARGET} is only for a retention task that deletes with "
            "require_approval false."
        ),
    )


def _guard_patch_tasks(patch: Any) -> tuple[Any, bool]:
    """Apply create's retention defaults to the tasks in an automation patch.

    Tasks change only through ``{"op": "replace", "path": "details", "value": {"tasks":
    [...]}}``, and the route defaults ``require_approval`` to false there too, so a patch got
    unattended deletes with ``--yes`` alone, past the gate ``automation create`` has
    (mammothsdk#550 follow-up).

    Args:
        patch: The ``patch`` input field (a list of JSON-patch operations).

    Returns:
        The patch with each retention task's omitted ``require_approval`` set to true, and
        whether a retention task sets it to false with the ``delete`` action.
    """
    if not isinstance(patch, list):
        return patch, False
    guarded: list[Any] = []
    unattended = False
    for op in patch:
        value = op.get("value") if isinstance(op, dict) else None
        if (
            isinstance(op, dict)
            and op.get("path") == "details"
            and isinstance(value, dict)
            and isinstance(value.get("tasks"), list)
        ):
            tasks, deletes = _default_retention_approval(value["tasks"])
            unattended = unattended or deletes
            guarded.append({**op, "value": {**value, "tasks": tasks}})
        else:
            guarded.append(op)
    return guarded, unattended


def automation_create(invocation: Invocation) -> HandlerResult:
    """Create an automation. Name comes from a positional or the ``name`` field.

    ``tasks`` is the only required ``--input`` field; ``description`` defaults to
    an empty string, and ``conditions``/``condition_mode`` are forwarded when
    present. Requires ``--yes``.
    """
    document = _bound_document(invocation)
    name = _string_positional(invocation) or document.get("name")
    if not name:
        raise CliError(
            code=CODE_MISSING_ARGUMENT,
            message="An automation name is required.",
            exit_status=EXIT_USAGE,
            hint="Pass the name as a positional argument or a 'name' input field.",
        )
    description = document.get("description", "")
    tasks = _guard_retention_tasks(invocation, _require_field(document, "tasks"), str(name))
    kwargs: dict[str, Any] = {"name": name, "description": description, "tasks": tasks}
    _forward_optional(document, kwargs, ("conditions", "condition_mode"))
    enforce_confirmation(invocation, policy=POLICY_YES_ALWAYS, action="create an automation")
    with open_service(invocation) as (service, auth):
        data = service.call(_symbol(invocation), **kwargs)
    return data, _meta(invocation, auth.workspace_id, resolved_project(invocation))


def automation_update(invocation: Invocation) -> HandlerResult:
    """Apply JSON-patch operations to one automation, or add or remove its datasets.

    Automation id is positional. ``--input`` is a non-empty ``patch`` list or, for a
    data-refresh automation, ``{"add_datasets": [ids], "remove_datasets": [ids]}``: the
    refreshed datasets are read, changed and written back with the schedule kept; or
    ``{"schedule": {"by_week_day": ["mo"], "start_at": "2026-11-09T07:00:00"}}``: the
    fields given (frequency, interval, by_week_day, by_month_day, start_at, until) replace
    the stored ones and the datasets are kept. Requires ``--yes``.
    """
    automation_id = _require_int_positional(invocation, "automation id")
    raw = invocation.load_input() or {}
    dropped = automation_datasets.dropped_with_patch(raw)
    if dropped:
        raise CliError(
            code=CODE_INVALID_ARGUMENT,
            message=(
                "Give 'patch' or add_datasets/remove_datasets, not both: "
                f"{', '.join(dropped)} would be ignored next to 'patch'."
            ),
            exit_status=EXIT_USAGE,
            hint=(
                "Send the dataset change on its own, then the patch in a second call. "
                "Nothing was changed."
            ),
        )
    if automation_datasets.wants_dataset_change(raw):
        return _automation_update_datasets(invocation, automation_id, raw)
    if automation_schedule.wants_schedule_change(raw):
        return _automation_update_schedule(invocation, automation_id, raw)
    document = _bound_document(invocation)
    if "patch" not in document:
        raise CliError(
            code=CODE_MISSING_FIELD,
            message=(
                "Nothing to change was given: pass 'patch', "
                "'add_datasets'/'remove_datasets', or 'schedule'."
            ),
            exit_status=EXIT_USAGE,
            hint="Pass one via --input, for example: --input '{\"add_datasets\": [42]}'.",
        )
    patch = document["patch"]
    automation_schedule.reject_conditions_without_tasks(patch)
    patch, unattended = _guard_patch_tasks(patch)
    if unattended:
        enforce_confirmation(
            invocation,
            policy=POLICY_CONFIRM_TARGET,
            action=(
                f"change automation {automation_id} so a retention task DELETES matching "
                "batches on every run without approval (require_approval is false)"
            ),
            target=_UNATTENDED_DELETE_TARGET,
        )
    else:
        _refuse_confirm_other_than(invocation, str(automation_id), verb="update")
        enforce_confirmation(
            invocation,
            policy=POLICY_YES_ALWAYS,
            action=f"update automation {automation_id}",
        )
    with open_service(invocation) as (service, auth):
        data = service.call(_symbol(invocation), automation_id=automation_id, patch=patch)
    return data, _meta(invocation, auth.workspace_id, resolved_project(invocation))


def automation_run(invocation: Invocation) -> HandlerResult:
    """Run one automation now, outside its schedule. Automation id is positional.

    Sends the ``run`` command patch. A retention-policy automation answers with a job,
    which the shared service waits for; any other answers with the automation. Prompt
    or ``--yes`` required, because a run does real work (a retention policy may delete
    rows once approved).

    Args:
        invocation: The ``automation run AUTOMATION_ID`` call.

    Returns:
        The finished job or the automation, with the envelope meta.
    """
    automation_id = _require_int_positional(invocation, "automation id")
    enforce_confirmation(
        invocation,
        policy=POLICY_PROMPT_OR_YES,
        action=f"run automation {automation_id} now",
    )
    patch = [{"op": "command", "path": "run", "value": {}}]
    with open_service(invocation) as (service, auth):
        data = service.call(_symbol(invocation), automation_id=automation_id, patch=patch)
    return data, _meta(invocation, auth.workspace_id, resolved_project(invocation))


def _automation_update_schedule(
    invocation: Invocation, automation_id: int, document: dict[str, Any]
) -> HandlerResult:
    """Change a data-refresh automation's schedule (see :func:`automation_update`)."""
    enforce_confirmation(
        invocation,
        policy=POLICY_YES_ALWAYS,
        action=f"change the schedule of automation {automation_id}",
    )
    with open_service(invocation) as (service, auth):
        current = service.call(_AUTOMATION_GET_SYMBOL, automation_id=automation_id)
        patch, schedule = automation_schedule.schedule_patch(
            automation_datasets.automation_record(current), document
        )
        data = service.call(_symbol(invocation), automation_id=automation_id, patch=patch)
    if isinstance(data, dict):
        data = {**data, "schedule": schedule}
    return data, _meta(invocation, auth.workspace_id, resolved_project(invocation))


def _automation_update_datasets(
    invocation: Invocation, automation_id: int, document: dict[str, Any]
) -> HandlerResult:
    """Add or remove datasets on a data-refresh automation (see :func:`automation_update`)."""
    stray = automation_datasets.unknown_dataset_fields(document)
    if stray:
        raise CliError(
            code=CODE_INVALID_ARGUMENT,
            message=f"Give 'patch' or add_datasets/remove_datasets, not both. Got: {stray}.",
            exit_status=EXIT_USAGE,
        )
    add = automation_datasets.requested_ids(document, automation_datasets.ADD_FIELD)
    remove = automation_datasets.requested_ids(document, automation_datasets.REMOVE_FIELD)
    enforce_confirmation(
        invocation,
        policy=POLICY_YES_ALWAYS,
        action=f"change the datasets of automation {automation_id}",
    )
    with open_service(invocation) as (service, auth):
        current = service.call(_AUTOMATION_GET_SYMBOL, automation_id=automation_id)
        patch, datasets = automation_datasets.dataset_patch(
            automation_datasets.automation_record(current), add, remove
        )
        data = service.call(_symbol(invocation), automation_id=automation_id, patch=patch)
    if isinstance(data, dict):
        data = {**data, "datasets": datasets}
    return data, _meta(invocation, auth.workspace_id, resolved_project(invocation))
