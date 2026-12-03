"""Automations API client for managing automations and schedules in Mammoth."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from pydantic import BaseModel, ValidationError

from mammoth.exceptions import MammothValidationError
from mammoth.models.automations import (
    AutomationConditionMode,
    AutomationConditionSpec,
    AutomationConditionType,
    AutomationPatchItem,
    AutomationPatchOp,
    AutomationPatchPath,
    AutomationTaskSpec,
    AutomationTaskType,
    PatchAutomationDetails,
    ScheduleCreateSpec,
    SchedulePatchPath,
    SchedulePatchValue,
    ScheduleStatus,
    TaskDetailsSpec,
)

if TYPE_CHECKING:
    from ..client import MammothClient

_list = list  # Alias to avoid shadowing by method name

# ── Validation error constants ────────────────────────────────────────────────

ERR_AUTOMATION_NAME_EMPTY = "`name` must be a non-empty string."
ERR_AUTOMATION_TASKS_EMPTY = "`tasks` must contain at least one task."
ERR_TASK_DS_DETAILS_REQUIRED = (
    "task_type='run_data_retrieval' requires `details.ds_details` with at least one entry."
)
ERR_TASK_DEST_DATASETS_REQUIRED = (
    "task_type='append_data' requires `details.destination_dataset_ids`."
)
ERR_TASK_RETENTION_FIELDS = (
    "task_type='apply_retention_policy' requires `details.datasource_id` and "
    "`details.rule_type`, plus the fields that rule type needs: `threshold_value` "
    "and `threshold_unit` for time_based, `keep_count` for count_based, "
    "`condition_sql` for condition_based."
)
ERR_TASK_RETENTION_SUSPEND = (
    "A condition_based retention rule must delete the rows it matches, not suspend them."
)
ERR_TASK_APPEND_SOURCE_REQUIRED = (
    "task_type='append_data' requires one of `details.source_folder_resource_id`, "
    "`details.source_dataset_id` or `details.source_top_level: true` (a watch on the "
    "project's top level)."
)
ERR_TASK_APPEND_SOURCE_TOP_LEVEL_ALONE = (
    "task_type='append_data' with `details.source_top_level: true` takes no "
    "`details.source_folder_resource_id` or `details.source_dataset_id`."
)
ERR_TASK_CLOUD_FILES_FIELDS = (
    "task_type='pull_cloud_files' requires `details.connector_key`, "
    "`details.connection_key`, `details.cloud_source_folder_path`, "
    "and `details.destination_folder_resource_id`."
)
ERR_TASK_ALERT_FIELDS = (
    "task_type='send_an_alert' requires `details.alert_type`, "
    "`details.recipients`, and `details.subject`."
)
ERR_TASK_RUN_EXPORTS_FIELDS = (
    "task_type='run_exports' requires a non-empty `details.trigger_ids` (export step ids)."
)
ERR_CONDITION_AT_SPECIFIC_TIME = (
    "condition_type='at_specific_time' requires `details.interval` (> 0) " "and `details.start_at`."
)
ERR_CONDITION_BY_MONTH_DAY = (
    "All `details.by_month_day` values must be 1 to 31, or -1 to -31 counted from the"
    " month's end (-1 is the last day); got {0}."
)
ERR_AUTOMATION_ID_POSITIVE = "`automation_id` must be a positive integer, got {0}."
ERR_AUTOMATION_PATCH_EMPTY = "`patch` must be a non-empty list of patch operations."
ERR_PATCH_COMMAND_PATH = (
    "op='command' requires path='run', 'approve_retention' or 'reject_retention'."
)
ERR_PATCH_STATUS_VALUE = (
    "op='replace', path='status' value must be 'suspend', 'resume' or" " 'restore', got {0!r}."
)
ERR_PATCH_DETAILS_EMPTY = (
    "op='replace', path='details' value must include at least one of: "
    "name, description, tasks, conditions. Any other key (such as ds_details) is ignored, "
    "so the value as sent changes nothing; put a data-refresh task's datasets inside "
    "tasks[].details.ds_details, or use add_datasets / remove_datasets."
)
ERR_PATCH_DETAILS_INVALID = (
    "op='replace', path='details' value is not a valid details object ({0}). Send an "
    "object with name, description, tasks or conditions, and a data-refresh task as "
    '{{"task_type": "run_data_retrieval", "details": {{"ds_details": '
    '[{{"ds_id": N}}]}}}}. To add or remove datasets on a data-refresh automation, '
    "use add_datasets / remove_datasets instead."
)
# The backend's wire vocabulary for `path=status` is "suspend"/"restore"
# (apiv2/apiv2/automations/schema.py AutomationStatusValueEnum, enforced by
# AutomationPatchData.validate_data and executed in
# apiv2/apiv2/automations/utils.py suspend_or_resume_automation). The SDK
# keeps "resume" as its own public value -- matching ScheduleStatus's
# "pause"/"resume" vocabulary for a consistent CLI surface -- and translates
# it to "restore" when building the request body. Sending "resume" verbatim
# is rejected by the backend with invalid_status_to_update (400).
_AUTOMATION_STATUS_WIRE_VALUE = {
    "suspend": "suspend",
    "resume": "restore",
    "restore": "restore",
}

ERR_SCHEDULE_ID_POSITIVE = "`schedule_id` must be a positive integer, got {0}."
ERR_SCHEDULE_PATCH_EMPTY = "`patch` must be a non-empty list of schedule patch operations."
ERR_SCHEDULE_PATCH_OP = "Only op='replace' is implemented for schedule patches, got {0!r}."
ERR_SCHEDULE_PATCH_PATH = "path must be 'rrule' or 'status', got {0!r}."
ERR_SCHEDULE_RRULE_VALUE = (
    "op='replace', path='rrule' requires value with both `rrule` and `work_items`."
)
ERR_SCHEDULE_STATUS_VALUE = (
    "op='replace', path='status' value must be 'pause' or 'resume', got {0!r}."
)
ERR_RRULE_INTERVAL_POSITIVE = "`rrule.interval` must be > 0, got {0}."
ERR_WORK_ITEM_FIELDS = "Each work item must have `name`, `execution_params`, and `args`."


# ── Schedule patch item model (shared with SchedulesAPI) ─────────────────────


class SchedulePatchItem(BaseModel):
    """A single JSON-patch operation for schedule update.

    Attributes:
        op: Must be ``"replace"`` (only implemented op).
        path: ``"rrule"`` or ``"status"``.
        value: For ``path='rrule'``: a
            :class:`~mammoth.models.automations.SchedulePatchValue` with both
            ``rrule`` and ``work_items``.  For ``path='status'``: a
            :class:`~mammoth.models.automations.ScheduleStatus` or the string
            ``"pause"`` / ``"resume"``.
    """

    op: str
    path: SchedulePatchPath
    value: SchedulePatchValue | ScheduleStatus | str


# ── Internal helpers ──────────────────────────────────────────────────────────


def _validate_task(task: AutomationTaskSpec) -> None:
    d = task.details
    tt = task.task_type
    if tt is AutomationTaskType.RUN_DATA_RETRIEVAL:
        if not d or not d.ds_details:
            raise MammothValidationError(ERR_TASK_DS_DETAILS_REQUIRED)
    elif tt is AutomationTaskType.APPEND_DATA:
        # The route asks only that the field be there: an empty list is a
        # destination it will work out for itself.
        if not d or d.destination_dataset_ids is None:
            raise MammothValidationError(ERR_TASK_DEST_DATASETS_REQUIRED)
        if d.source_top_level:
            if d.source_folder_resource_id or d.source_dataset_id:
                raise MammothValidationError(ERR_TASK_APPEND_SOURCE_TOP_LEVEL_ALONE)
        elif not d.source_folder_resource_id and not d.source_dataset_id:
            raise MammothValidationError(ERR_TASK_APPEND_SOURCE_REQUIRED)
    elif tt is AutomationTaskType.PULL_CLOUD_FILES:
        if (
            not d
            or not d.connector_key
            or not d.connection_key
            or not d.cloud_source_folder_path
            or not d.destination_folder_resource_id
        ):
            raise MammothValidationError(ERR_TASK_CLOUD_FILES_FIELDS)
    elif tt is AutomationTaskType.SEND_AN_ALERT and (
        not d or not d.alert_type or not d.recipients or not d.subject
    ):
        raise MammothValidationError(ERR_TASK_ALERT_FIELDS)
    elif tt is AutomationTaskType.APPLY_RETENTION_POLICY:
        _validate_retention_policy(d)
    elif tt is AutomationTaskType.RUN_EXPORTS and (not d or not d.trigger_ids):
        raise MammothValidationError(ERR_TASK_RUN_EXPORTS_FIELDS)


def _validate_retention_policy(d: TaskDetailsSpec | None) -> None:
    """Hold a retention task to what the route asks of its rule type."""
    if d is None or d.datasource_id is None or d.rule_type is None:
        raise MammothValidationError(ERR_TASK_RETENTION_FIELDS)
    missing = {
        "time_based": d.threshold_value is None or d.threshold_unit is None,
        "count_based": d.keep_count is None,
        "condition_based": not d.condition_sql,
    }
    if missing[d.rule_type]:
        raise MammothValidationError(ERR_TASK_RETENTION_FIELDS)
    if d.rule_type == "condition_based" and d.action == "suspend":
        raise MammothValidationError(ERR_TASK_RETENTION_SUSPEND)


def _validate_condition(cond: AutomationConditionSpec) -> None:
    d = cond.details
    if cond.condition_type is AutomationConditionType.AT_SPECIFIC_TIME and (
        not d.interval or d.interval <= 0 or d.start_at is None
    ):
        raise MammothValidationError(ERR_CONDITION_AT_SPECIFIC_TIME)
    if d.by_month_day:
        for v in d.by_month_day:
            if isinstance(v, bool) or not isinstance(v, int) or not 1 <= abs(v) <= 31:
                raise MammothValidationError(ERR_CONDITION_BY_MONTH_DAY.format(v))


def _task_to_dict(task: AutomationTaskSpec) -> dict[str, Any]:
    result: dict[str, Any] = {"task_type": task.task_type.value}
    if task.details is not None:
        result["details"] = task.details.model_dump(mode="json", exclude_unset=True)
    if task.conditions is not None:
        result["conditions"] = task.conditions
    return result


def _condition_to_dict(cond: AutomationConditionSpec) -> dict[str, Any]:
    return {
        "condition_type": cond.condition_type.value,
        "details": cond.details.model_dump(mode="json", exclude_unset=True),
    }


def _rrule_spec_to_dict(spec: ScheduleCreateSpec) -> dict[str, Any]:
    """Serialize a ScheduleCreateSpec to the wire body."""
    rrule: dict[str, Any] = {
        "frequency": spec.rrule.frequency.value,
        "start": spec.rrule.start.isoformat(),
    }
    if spec.rrule.interval is not None:
        rrule["interval"] = spec.rrule.interval
    if spec.rrule.by_week_day is not None:
        rrule["by_week_day"] = spec.rrule.by_week_day
    if spec.rrule.by_month_day is not None:
        rrule["by_month_day"] = spec.rrule.by_month_day
    body: dict[str, Any] = {"rrule": rrule}
    if spec.work_items is not None:
        body["work_items"] = [
            {
                "name": item.name.value,
                "execution_params": item.execution_params.model_dump(mode="json"),
                "args": item.args,
            }
            for item in spec.work_items
        ]
    return body


def _validate_schedule_create(spec: ScheduleCreateSpec) -> None:
    if spec.rrule.interval is not None and spec.rrule.interval <= 0:
        raise MammothValidationError(ERR_RRULE_INTERVAL_POSITIVE.format(spec.rrule.interval))


def _patch_value_to_dict(value: SchedulePatchValue) -> dict[str, Any]:
    """Serialize a SchedulePatchValue to the wire body."""
    rrule: dict[str, Any] = {
        "frequency": value.rrule.frequency.value,
        "start": value.rrule.start.isoformat(),
    }
    if value.rrule.interval is not None:
        rrule["interval"] = value.rrule.interval
    if value.rrule.by_week_day is not None:
        rrule["by_week_day"] = value.rrule.by_week_day
    if value.rrule.by_month_day is not None:
        rrule["by_month_day"] = value.rrule.by_month_day
    return {
        "rrule": rrule,
        "work_items": [
            {
                "name": item.name.value,
                "execution_params": item.execution_params.model_dump(mode="json"),
                "args": item.args,
            }
            for item in value.work_items
        ],
    }


# The three things a command patch can ask for; every other path is a replace.
_COMMAND_PATHS = {
    AutomationPatchPath.RUN,
    AutomationPatchPath.APPROVE_RETENTION,
    AutomationPatchPath.REJECT_RETENTION,
}


def _details_refusal(value: Any) -> str:
    """Say why a ``details`` patch value is not a details object, naming the field.

    Args:
        value: The patch value that did not become a :class:`PatchAutomationDetails`.

    Returns:
        The refusal text: the first field that failed validation, or the fields the
        object must carry when none did.
    """
    if not isinstance(value, dict):
        return ERR_PATCH_DETAILS_INVALID.format(f"got {type(value).__name__}, not an object")
    try:
        PatchAutomationDetails.model_validate(value)
    except ValidationError as error:
        first = error.errors()[0]
        where = ".".join(str(part) for part in first["loc"])
        return ERR_PATCH_DETAILS_INVALID.format(f"{where}: {first['msg']}")
    unknown = ", ".join(sorted(value)) or "no fields"
    return f"{ERR_PATCH_DETAILS_EMPTY} Got: {unknown}."


def _validate_automation_patch_item(item: AutomationPatchItem) -> None:
    if item.op is AutomationPatchOp.COMMAND and item.path not in _COMMAND_PATHS:
        raise MammothValidationError(ERR_PATCH_COMMAND_PATH)
    if (
        item.op is AutomationPatchOp.REPLACE
        and item.path is AutomationPatchPath.STATUS
        and item.value not in set(_AUTOMATION_STATUS_WIRE_VALUE)
    ):
        raise MammothValidationError(ERR_PATCH_STATUS_VALUE.format(item.value))
    if item.op is AutomationPatchOp.REPLACE and item.path is AutomationPatchPath.DETAILS:
        if not isinstance(item.value, PatchAutomationDetails):
            raise MammothValidationError(_details_refusal(item.value))
        v = item.value
        if not any([v.name, v.description, v.tasks, v.conditions]):
            raise MammothValidationError(ERR_PATCH_DETAILS_EMPTY)


def build_automation_create_body(
    name: str,
    description: str,
    tasks: _list[AutomationTaskSpec],
    conditions: _list[AutomationConditionSpec] | None = None,
    condition_mode: AutomationConditionMode = AutomationConditionMode.AND,
) -> dict[str, Any]:
    """Validate an automation and build the body ``AutomationsAPI.create`` posts.

    Shared by AutomationsAPI.create and the CLI's dry run, so a preview refuses what the
    real call refuses and shows the body the server receives.

    Args:
        name: Automation name (non-empty).
        description: Human-readable description (may be empty string).
        tasks: Non-empty list of :class:`AutomationTaskSpec`.
        conditions: Optional list of :class:`AutomationConditionSpec`.
        condition_mode: How multiple conditions are combined.

    Returns:
        The POST body: only the task and condition fields that were set.

    Raises:
        MammothValidationError: If *name* or *tasks* is empty, or a task or condition is
            missing fields its type requires.
    """
    if not name:
        raise MammothValidationError(ERR_AUTOMATION_NAME_EMPTY)
    if not tasks:
        raise MammothValidationError(ERR_AUTOMATION_TASKS_EMPTY)
    for task in tasks:
        _validate_task(task)
    for cond in conditions or []:
        _validate_condition(cond)
    return {
        "name": name,
        "description": description,
        "tasks": [_task_to_dict(t) for t in tasks],
        "conditions": [_condition_to_dict(c) for c in conditions or []],
        "condition_mode": AutomationConditionMode(condition_mode).value,
    }


def build_automation_patch_ops(patch: _list[AutomationPatchItem]) -> _list[dict[str, Any]]:
    """Validate automation patch items and serialize them to wire ops.

    Shared by AutomationsAPI.update and the CLI's dry run.

    Args:
        patch: Non-empty list of :class:`AutomationPatchItem`.

    Returns:
        List of wire-format op dicts for the automation PATCH body.

    Raises:
        MammothValidationError: If *patch* is empty or an op+path+value combination is
            invalid.
    """
    if not patch:
        raise MammothValidationError(ERR_AUTOMATION_PATCH_EMPTY)
    for item in patch:
        _validate_automation_patch_item(item)
    ops: _list[dict[str, Any]] = []
    for item in patch:
        op_dict: dict[str, Any] = {"op": item.op.value, "path": item.path.value}
        if item.op is AutomationPatchOp.COMMAND:
            op_dict["value"] = {}
        elif item.path is AutomationPatchPath.STATUS:
            op_dict["value"] = _AUTOMATION_STATUS_WIRE_VALUE.get(item.value, item.value)
        else:
            assert isinstance(item.value, PatchAutomationDetails)
            op_dict["value"] = item.value.model_dump(mode="json", exclude_unset=True)
        ops.append(op_dict)
    return ops


def build_schedule_patch_ops(patch: _list[SchedulePatchItem]) -> _list[dict[str, Any]]:
    """Validate and serialize a list of SchedulePatchItems to wire ops.

    Shared by AutomationsAPI.update_schedule and SchedulesAPI.update.

    Args:
        patch: Non-empty list of :class:`SchedulePatchItem` to validate and
            serialize.

    Returns:
        List of wire-format op dicts ready for the schedule PATCH body.

    Raises:
        MammothValidationError: If any op is not ``"replace"``, any path is
            not ``"rrule"`` or ``"status"``, a ``rrule`` value is not a
            :class:`~mammoth.models.automations.SchedulePatchValue`, or a
            ``status`` value is not ``"pause"`` or ``"resume"``.
    """
    ops: _list[dict[str, Any]] = []
    for item in patch:
        if item.op != "replace":
            raise MammothValidationError(ERR_SCHEDULE_PATCH_OP.format(item.op))
        if item.path not in {SchedulePatchPath.RRULE, SchedulePatchPath.STATUS}:
            raise MammothValidationError(ERR_SCHEDULE_PATCH_PATH.format(item.path))

        op_dict: dict[str, Any] = {"op": item.op, "path": item.path.value}
        if item.path is SchedulePatchPath.RRULE:
            if not isinstance(item.value, SchedulePatchValue):
                raise MammothValidationError(ERR_SCHEDULE_RRULE_VALUE)
            op_dict["value"] = _patch_value_to_dict(item.value)
        else:
            val = item.value.value if isinstance(item.value, ScheduleStatus) else item.value
            if val not in {ScheduleStatus.PAUSE.value, ScheduleStatus.RESUME.value}:
                raise MammothValidationError(ERR_SCHEDULE_STATUS_VALUE.format(val))
            op_dict["value"] = val
        ops.append(op_dict)
    return ops


class AutomationsAPI:
    """Client for managing automations and schedules.

    Access via ``client.automations``::

        automations = await client.automations.list()
        automation = await client.automations.create(
            name="Nightly refresh",
            description="Pulls cloud data every night",
            tasks=[AutomationTaskSpec(
                task_type=AutomationTaskType.RUN_DATA_RETRIEVAL,
                details=TaskDetailsSpec(ds_details=[DataRefreshConfig(ds_id=42)]),
            )],
        )
        schedules = await client.automations.list_schedules()
    """

    def __init__(self, client: MammothClient) -> None:
        self._client = client

    def _ws(self) -> int:
        return self._client.workspace_id

    def _proj(self) -> int:
        proj = getattr(self._client, "project_id", None)
        if proj is None:
            raise ValueError("project_id must be set on the client using client.set_project_id()")
        return proj

    # ── Automations ──────────────────────────────────────────────

    async def list(self) -> _list[dict[str, Any]]:
        """List all automations.

        Returns:
            List of automation dicts.
        """
        response = await self._client._request_json(
            "GET", f"/workspaces/{self._ws()}/projects/{self._proj()}/automations"
        )
        return response.get("automations", response if isinstance(response, _list) else [])

    async def capabilities(self) -> dict[str, Any]:
        """List everything an automation can be created with.

        The server derives this from the same schemas it validates a create
        with, so it cannot go stale.

        Returns:
            Dict with ``tasks`` (each: ``task_type``, ``summary``,
            ``required_fields``, ``optional_fields``, ``options`` (accepted
            values per field), ``formats_in`` and ``formats_out`` (file formats
            the task reads or writes)) and ``conditions`` (each:
            ``condition_type``, ``summary``, ``fields``, ``options``).
        """
        return await self._client._request_json(
            "GET", f"/workspaces/{self._ws()}/projects/{self._proj()}/automations/capabilities"
        )

    async def create(
        self,
        name: str,
        description: str,
        tasks: _list[AutomationTaskSpec],
        conditions: _list[AutomationConditionSpec] | None = None,
        condition_mode: AutomationConditionMode = AutomationConditionMode.AND,
    ) -> dict[str, Any]:
        """Create a new automation.

        Args:
            name: Automation name (non-empty).
            description: Human-readable description (may be empty string).
            tasks: Non-empty list of :class:`~mammoth.models.automations.AutomationTaskSpec`.
                Each task must supply the fields required by its ``task_type``.
            conditions: Optional list of
                :class:`~mammoth.models.automations.AutomationConditionSpec`.
            condition_mode: How multiple conditions are combined
                (``"and"`` or ``"or"``; default ``"and"``).

        Returns:
            Dict with created automation info.

        Raises:
            MammothValidationError: If *name* is empty, *tasks* is empty,
                a task is missing required fields for its type, or a condition
                is missing required fields for its type.
        """
        body = build_automation_create_body(name, description, tasks, conditions, condition_mode)
        return await self._client._request_json(
            "POST", f"/workspaces/{self._ws()}/projects/{self._proj()}/automations", json=body
        )

    async def get(self, automation_id: int) -> dict[str, Any]:
        """Get automation details.

        Args:
            automation_id: ID of the automation.

        Returns:
            Dict with automation details.
        """
        return await self._client._request_json(
            "GET", f"/workspaces/{self._ws()}/projects/{self._proj()}/automations/{automation_id}"
        )

    async def update(
        self,
        automation_id: int,
        patch: _list[AutomationPatchItem],
    ) -> dict[str, Any]:
        """Update an automation via JSON-patch operations.

        Args:
            automation_id: ID of the automation (must be > 0).
            patch: Non-empty list of :class:`~mammoth.models.automations.AutomationPatchItem`.

                Supported combos:

                * ``op=command, path=run`` — trigger the automation immediately.
                * ``op=replace, path=status`` — suspend or resume; ``value``
                  must be ``"suspend"`` or ``"resume"``. ``"resume"`` is sent
                  to the backend as ``"restore"`` (its actual wire value).
                * ``op=replace, path=details`` — update fields; ``value`` must
                  be a :class:`~mammoth.models.automations.PatchAutomationDetails`
                  with at least one of name/description/tasks/conditions set.

        Returns:
            Dict with updated automation info.

        Raises:
            MammothValidationError: If *automation_id* ≤ 0, *patch* is empty,
                or an op+path+value combination is invalid.
        """
        if automation_id <= 0:
            raise MammothValidationError(ERR_AUTOMATION_ID_POSITIVE.format(automation_id))
        body: dict[str, Any] = {"patch": build_automation_patch_ops(patch)}
        return await self._client._request_json(
            "PATCH",
            f"/workspaces/{self._ws()}/projects/{self._proj()}/automations/{automation_id}",
            json=body,
        )

    async def delete(self, automation_id: int) -> dict[str, Any]:
        """Delete an automation.

        Args:
            automation_id: ID of the automation.

        Returns:
            Dict with deletion result.
        """
        return await self._client._request_json(
            "DELETE",
            f"/workspaces/{self._ws()}/projects/{self._proj()}/automations/{automation_id}",
        )

    async def restore(self, automation_id: int) -> dict[str, Any]:
        """Restore a trashed automation.

        Args:
            automation_id: ID of the automation.

        Returns:
            Dict with the restored automation info.
        """
        return await self._client._request_json(
            "POST",
            f"/workspaces/{self._ws()}/projects/{self._proj()}/automations/{automation_id}/restore",
        )

    async def trash(self, automation_id: int) -> dict[str, Any]:
        """Move an automation to trash.

        Args:
            automation_id: ID of the automation.

        Returns:
            Dict with the trashed automation info.
        """
        return await self._client._request_json(
            "POST",
            f"/workspaces/{self._ws()}/projects/{self._proj()}/automations/{automation_id}/trash",
        )

    # ── Watched folders and file routing ─────────────────────────

    async def watched_folders(self) -> dict[str, Any]:
        """List every folder a consolidation automation watches.

        Returns:
            Dict with ``folders``: each folder's own rules in the order a file
            meets them, when it last sent a file in, the files on their way or
            waiting on a person, and what feeds each destination.
        """
        return await self._client._request_json(
            "GET", f"/workspaces/{self._ws()}/projects/{self._proj()}/automations/folders"
        )

    async def runs(self, automation_id: int, limit: int | None = None) -> dict[str, Any]:
        """List an automation's latest runs, newest first, each with its files.

        Args:
            automation_id: ID of the automation.
            limit: Most runs to return (0-100; the server caps it at 50).

        Returns:
            Dict with ``runs``.
        """
        if automation_id <= 0:
            raise MammothValidationError(ERR_AUTOMATION_ID_POSITIVE.format(automation_id))
        if limit is not None and not 0 <= limit <= 100:
            raise MammothValidationError(f"`limit` must be between 0 and 100, got {limit}.")
        return await self._client._request_json(
            "GET",
            f"/workspaces/{self._ws()}/projects/{self._proj()}/automations/{automation_id}/runs",
            params={"limit": limit} if limit is not None else None,
        )

    async def preview_routes(
        self,
        folder_resource_id: int,
        names: _list[str] | None = None,
        draft: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Show where files dropped in a watched folder would go.

        Args:
            folder_resource_id: Resource id of the watched folder.
            names: File names to route; each answer says which rule takes it.
            draft: An unsaved rule to try (``automation_id``, ``conditions``,
                ``position``); the answer says how many recent files it would take.

        Returns:
            Dict with the folder's rules (its own, then inherited) and where each
            named file would go.
        """
        body: dict[str, Any] = {"folder_resource_id": folder_resource_id}
        if names is not None:
            body["names"] = names
        if draft is not None:
            body["draft"] = draft
        return await self._client._request_json(
            "POST",
            f"/workspaces/{self._ws()}/projects/{self._proj()}/automations/route-preview",
            json=body,
        )

    async def set_route_order(
        self, folder_resource_id: int, automation_ids: _list[int]
    ) -> dict[str, Any]:
        """Set the order a file meets a watched folder's own rules in.

        Args:
            folder_resource_id: Resource id of the watched folder.
            automation_ids: The folder's rule automations, first rule first.

        Returns:
            Dict with ``rules`` in their new order.
        """
        if not automation_ids:
            raise MammothValidationError("`automation_ids` must name at least one automation.")
        return await self._client._request_json(
            "PUT",
            f"/workspaces/{self._ws()}/projects/{self._proj()}/automations/route-order",
            json={"folder_resource_id": folder_resource_id, "automation_ids": automation_ids},
        )

    async def add_run_file_anyway(self, run_file_id: int) -> dict[str, Any]:
        """Append a file a run skipped as a duplicate to its destination after all.

        Args:
            run_file_id: ID of the run file (from :meth:`runs`).

        Returns:
            Dict with ``run_file_id`` and ``rows`` (rows added, when known).
        """
        return await self._client._request_json(
            "POST",
            f"/workspaces/{self._ws()}/projects/{self._proj()}"
            f"/automations/run-files/{run_file_id}/add-anyway",
        )

    # ── Schedules ────────────────────────────────────────────────

    async def list_schedules(self) -> _list[dict[str, Any]]:
        """List all schedules.

        Returns:
            List of schedule dicts.
        """
        response = await self._client._request_json(
            "GET", f"/workspaces/{self._ws()}/projects/{self._proj()}/schedules"
        )
        return response.get("schedules", response if isinstance(response, _list) else [])

    async def create_schedule(self, spec: ScheduleCreateSpec) -> dict[str, Any]:
        """Create a new schedule.

        Args:
            spec: :class:`~mammoth.models.automations.ScheduleCreateSpec` describing
                the recurrence rule and optional work items.

        Returns:
            Dict with created schedule info.

        Raises:
            MammothValidationError: If ``rrule.interval`` ≤ 0.
        """
        _validate_schedule_create(spec)
        body = _rrule_spec_to_dict(spec)
        return await self._client._request_json(
            "POST", f"/workspaces/{self._ws()}/projects/{self._proj()}/schedules", json=body
        )

    async def update_schedule(
        self,
        schedule_id: int,
        patch: _list[SchedulePatchItem],
    ) -> dict[str, Any]:
        """Update a schedule via JSON-patch operations.

        Args:
            schedule_id: ID of the schedule (must be > 0).
            patch: Non-empty list of :class:`SchedulePatchItem`.

                Supported combos:

                * ``op=replace, path=rrule`` — update recurrence rule + work items;
                  ``value`` must be a
                  :class:`~mammoth.models.automations.SchedulePatchValue`.
                * ``op=replace, path=status`` — pause or resume; ``value`` must
                  be ``"pause"`` or ``"resume"``.

        Returns:
            Dict with updated schedule info.

        Raises:
            MammothValidationError: If *schedule_id* ≤ 0, *patch* is empty,
                or an op+path+value combination is invalid.
        """
        if schedule_id <= 0:
            raise MammothValidationError(ERR_SCHEDULE_ID_POSITIVE.format(schedule_id))
        if not patch:
            raise MammothValidationError(ERR_SCHEDULE_PATCH_EMPTY)

        ops = build_schedule_patch_ops(patch)
        body: dict[str, Any] = {"patch": ops}
        return await self._client._request_json(
            "PATCH",
            f"/workspaces/{self._ws()}/projects/{self._proj()}/schedules/{schedule_id}",
            json=body,
        )

    async def delete_schedule(self, schedule_id: int) -> dict[str, Any]:
        """Delete a schedule.

        Args:
            schedule_id: ID of the schedule.

        Returns:
            Dict with deletion result.
        """
        return await self._client._request_json(
            "DELETE", f"/workspaces/{self._ws()}/projects/{self._proj()}/schedules/{schedule_id}"
        )
