"""Rich View domain object for working with Mammoth dataviews.

The View object is the central interface for data transformations in the
Mammoth SDK. It wraps a single dataview and exposes 25+ transformation
methods, data access, pipeline management, and export helpers.

Get a View via ``client.views.get(view_id)``::

    from mammoth import MammothClient, Condition, Operator, ColumnType, SetValue

    client = MammothClient(api_token="mm_...")
    client.set_project_id(10)

    view = await client.views.get(1039)
    print(view.display_names)     # ["Sales", "Region", ...]
    print(view.columns)           # {"Sales": "column_1", ...}

Transformations are applied in-place and refresh the view metadata::

    await view.filter_rows(Condition("Sales", Operator.GTE, 1000))
    await view.set_values(
        new_column="Risk",
        column_type=ColumnType.TEXT,
        values=[
            SetValue("High", condition=Condition("Sales", Operator.GTE, 10000)),
            SetValue("Low"),
        ],
    )
    await view.math("Price * Quantity", new_column="Total")

Exports are accessed via ``view.export``::

    await view.export.to_csv("output.csv")
    await view.export.to_postgres(host="db.example.com", port=5432, ...)
    await view.branch_out(dataset_name="Sales snapshot")
"""

from __future__ import annotations

import asyncio
import datetime
import random
import re
import string
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from mammoth._mixins import (
    AdvancedOpsMixin,
    AggregateOpsMixin,
    ColumnOpsMixin,
    DateOpsMixin,
    FilterOpsMixin,
    MathOpsMixin,
    RowOpsMixin,
    TextOpsMixin,
)
from mammoth._pure.builders import build_branch_out_params
from mammoth._pure.resolve import _validate_condition_columns
from mammoth.condition import CompoundCondition, Condition, NotCondition
from mammoth.exceptions import (
    MammothAPIError,
    MammothColumnError,
    MammothExportError,
    MammothJobTimeoutError,
    MammothTransformError,
    MammothValidationError,
)
from mammoth.models.exports import (
    AddExportSpec,
    BigQueryExportType,
    ExportResult,
    ExportStatus,
    ExportTargetKey,
    HandlerType,
    HttpMethod,
    OdbcType,
    RestAuthType,
    TriggerType,
)
from mammoth.models.jobs import JobResponse
from mammoth.models.pipeline import (
    DraftCommand,
    ExportFileType,
    SaveAsDatasetMode,
)

_list = list  # Alias to avoid shadowing by method name
_K = ExportTargetKey  # short alias for the export target_properties wire keys

# Raised when a new internal-dataset export never exposes its dataset id in time.
ERR_EXPORT_DATASET_UNRESOLVED = (
    "Export for dataset {name!r} completed but its dataset id did not resolve "
    "before the timeout; the materialisation may still be in progress."
)

# Raised when a read after an accepted internal-dataset export fails: the
# export was written (or is being written), so it must never read as a retry.
ERR_EXPORT_DATASET_READBACK = (
    "Export to dataset {name!r} was submitted, but reading back its result failed; "
    "the dataset may already exist. Do not export again."
)

# Raised when a write into an EXISTING dataset (APPEND_TO_DS/REPLACE_IN_DS)
# never reaches EXECUTED in time.
ERR_EXPORT_DATASET_WRITE_UNRESOLVED = (
    "Export into dataset {dataset_id} was submitted but did not reach EXECUTED "
    "before the timeout; the write may still be in progress."
)

# Export-method argument validation (raised before any API call).
ERR_DATASET_COPY_NOT_RUN = (
    "to_dataset with run_immediately=False would save a step and write no dataset; "
    "omit run_immediately, or use trigger_type='none' for a one-off copy."
)
ERR_DATASET_COPY_TRIGGER = "to_dataset takes trigger_type 'pipeline' or 'none', not {value!r}."
ERR_EMAIL_NO_RECIPIENTS = "to_email requires at least one recipient in `emails`."
ERR_SFTP_KEY_REQUIRED = (
    "to_sftp with ssh_key_authentication=True requires a non-empty `private_key`."
)
ERR_BIGQUERY_UPSERT_KEYS = (
    "to_bigquery with export_type=UPSERT requires at least one entry in `upsert_keys`."
)
ERR_REST_BATCH_SIZE = "to_rest_api `batch_size` must be between 1 and 10000 (got {value})."
ERR_REST_TIMEOUT = "to_rest_api `timeout_seconds` must be between 5 and 300 (got {value})."

# Inclusive bounds the REST-API handler accepts.
_REST_BATCH_SIZE_MIN = 1
_REST_BATCH_SIZE_MAX = 10000
_EXPORT_PAGE_LIMIT = 100  # server cap on /exports page size
_EXPORT_POLL_MAX_SECONDS = 10.0  # export-trigger polls back off from 2s to this
_REST_TIMEOUT_MIN = 5
_REST_TIMEOUT_MAX = 300


def _is_export_dataset_name(name: Any, requested: str) -> bool:
    """Whether *name* is the dataset name an export asked for, as the server gives it.

    The server numbers a repeat name ("Sales", "Sales 2", "Sales 3":
    ``Datasource.get_unique_name`` in mvc-service) and writes the numbered name back
    to the export trigger's ``DS_NAME``.

    Args:
        name: A dataset's or export trigger's name.
        requested: The name the export asked for.

    Returns:
        True for *requested* itself or *requested* followed by a space and a number of
        2 or more.
    """
    if not isinstance(name, str):
        return False
    if name == requested:
        return True
    numbered = re.fullmatch(re.escape(requested) + r" ([0-9]+)", name)
    return numbered is not None and int(numbered.group(1)) >= 2


class _DraftContext:
    """Context manager for View.draft().

    Enters draft mode on entry, submits on clean exit, discards on exception.
    """

    def __init__(self, view: View) -> None:
        self._view = view

    async def __aenter__(self) -> View:
        await self._view.enter_draft_mode()
        return self._view

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: Any,
    ) -> None:
        if exc_type is not None:
            await self._view.discard_draft()
        else:
            await self._view.submit_draft()


class View(
    ColumnOpsMixin,
    FilterOpsMixin,
    MathOpsMixin,
    TextOpsMixin,
    DateOpsMixin,
    AggregateOpsMixin,
    RowOpsMixin,
    AdvancedOpsMixin,
):
    """Rich domain object for a Mammoth dataview.

    Provides access to dataview metadata, data retrieval, pipeline task
    management, and 25+ transformation methods. Created via
    ``client.views.get()`` — not instantiated directly.

    Attributes:
        id: Dataview ID (int).
        dataset_id: Parent dataset ID (int).
        name: Dataview display name.
        columns: Dict mapping display names to internal names.
        display_names: Ordered list of column display names.
        column_types: Dict mapping display names to types.
        raw: Full raw API response dict.
        export: ViewExport helper for export operations.

    Transformation methods (SET, FILTER, MATH, JOIN, PIVOT, WINDOW, etc.)
    send the task to the pipeline API and automatically refresh metadata.
    Each method returns the API response dict.
    """

    def __init__(self, client: Any, dataview_data: dict[str, Any], dataset_id: int) -> None:
        self._client = client
        self.raw = dataview_data
        self.id: int = dataview_data.get("id", 0)
        self.dataset_id = dataset_id
        self.name: str = dataview_data.get("name", "")

        # Column mappings
        self.columns: dict[str, str] = {}
        self.display_names: list[str] = []
        self.column_types: dict[str, str] = {}
        self._internal_names: list[str] = []
        self._ambiguous_columns: set[str] = set()
        self._pipeline_names: dict[str, str] = {}

        self._build_column_maps(dataview_data)

        # Draft mode tracking
        self._draft_mode: bool = False
        self._build_only: bool = False

        # Attach export helper
        self.export = ViewExport(self)

    def _build_column_maps(self, data: dict[str, Any]) -> None:
        """Extract column name mappings from dataview metadata.

        Reads column metadata from the last task in ``taskwise_info``, which
        always reflects the final post-pipeline column list including any columns
        added by transforms (math, set_values, add_column, etc.).  Falls back to
        the top-level ``metadata`` field for views that have no pipeline tasks yet.
        """
        self.columns = {}
        self.display_names = []
        self.column_types = {}
        self._internal_names = []
        self._ambiguous_columns = set()
        self._pipeline_names = {}

        # taskwise_info keys are task sequence numbers (str in JSON).
        # The entry with the highest sequence holds the final column list.
        columns_list: list[dict[str, Any]] = []
        taskwise_info = data.get("taskwise_info") or {}
        if taskwise_info:
            try:
                last_seq = max(int(k) for k in taskwise_info)
                task_info = taskwise_info.get(last_seq) or taskwise_info.get(str(last_seq)) or {}
                columns_list = task_info.get("metadata") or []
            except (ValueError, TypeError):
                pass

        # Fresh view with no tasks yet — taskwise_info is null, fall back to
        # the top-level metadata field which has the original dataset columns.
        if not columns_list:
            columns_list = data.get("metadata") or []
        if not columns_list:
            properties = data.get("properties", {})
            columns_list = properties.get("columns", []) if isinstance(properties, dict) else []

        # A column renamed in the grid (``rename_columns``) keeps its task
        # metadata name; the new name lives in display_properties.COLUMN_NAMES.
        display_props = data.get("display_properties")
        renamed = display_props.get("COLUMN_NAMES") if isinstance(display_props, dict) else None
        if not isinstance(renamed, dict):
            renamed = {}

        for col in columns_list:
            internal = col.get("internal_name") or col.get("name", "")
            pipeline_name = col.get("display_name") or col.get("name", "")
            display = renamed.get(internal) or pipeline_name
            col_type = col.get("type", "TEXT")
            if display and display != pipeline_name:
                # The server's export matches COLUMN_MAPPING keys against the pipeline's
                # names, not the grid rename (see ``ViewExport._wire_column_mapping``).
                self._pipeline_names[display] = pipeline_name

            if display:
                if display in self._ambiguous_columns:
                    # Once a display name has been observed with two
                    # different internal identities it must stay excluded
                    # from every resolver, including when a third duplicate
                    # appears later in the (ordered) metadata.
                    pass
                elif display in self.columns and self.columns[display] != internal:
                    # A display name is not a stable identity when it occurs
                    # more than once. Keep it out of the resolver so an
                    # operation fails before any task is submitted.
                    self._ambiguous_columns.add(display)
                    self.columns.pop(display, None)
                    self.column_types.pop(display, None)
                else:
                    self.columns[display] = internal
                    self.display_names.append(display)
                    self.column_types[display] = col_type
                if internal not in self._internal_names:
                    self._internal_names.append(internal)

    def _resolve_column(self, display_name: str) -> str:
        """Resolve a display name to internal column name.

        Args:
            display_name: Column display name (e.g. "Sales").

        Returns:
            Internal column name (e.g. "column_1").

        Raises:
            MammothColumnError: If column not found.
        """
        if display_name in self._ambiguous_columns:
            raise MammothColumnError(display_name, self.display_names)
        if display_name in self.columns:
            return self.columns[display_name]
        if display_name in self._internal_names:
            return display_name
        raise MammothColumnError(display_name, self.display_names)

    def _resolve_columns(self, names: list[str]) -> list[str]:
        """Resolve multiple display names to internal names."""
        return [self._resolve_column(n) for n in names]

    def _next_internal_name(self) -> str:
        """Generate a unique internal column name."""
        chars = string.ascii_lowercase + string.digits
        return f"column_{''.join(random.choices(chars, k=10))}"

    def _build_as_column(
        self,
        name: str,
        column_type: str = "TEXT",
        internal_name: str | None = None,
    ) -> dict[str, str]:
        """Build an AS (new column) spec."""
        return {
            "COLUMN": name,
            "TYPE": column_type.upper(),
            "INTERNAL_NAME": internal_name or self._next_internal_name(),
        }

    def _build_condition(
        self, condition: Condition | CompoundCondition | NotCondition | dict[str, Any] | None
    ) -> dict[str, Any] | None:
        """Build condition dict from Condition object or raw dict."""
        if condition is None:
            return None
        if isinstance(condition, dict):
            return condition
        _validate_condition_columns(condition, self.columns, self._internal_names)
        return condition.build(self.columns, self.column_types)

    @contextmanager
    def build_only(self) -> Iterator[View]:
        """Build and validate transforms inside the block, sending nothing.

        Within the block a transform method (``math``, ``filter_rows``, ...)
        runs all of its validation and builds its task exactly as a real call
        does, then returns ``{"status": "validated", "task_spec": ...}``
        instead of adding the task, so a caller can check an input, or stop
        before the network (a dry run), without touching the pipeline.

        Example::

            with view.build_only():
                checked = view.math("Price * Quantity", new_column="Total")
        """
        previous = self._build_only
        self._build_only = True
        try:
            yield self
        finally:
            self._build_only = previous

    async def add_tasks(self, task_specs: list[dict[str, Any]]) -> dict[str, Any]:
        """Add several tasks in one request; the pipeline runs once, after the last.

        Each spec is what a transform method builds under :meth:`build_only`
        (its ``task_spec``). The tasks are added in list order. The result is
        the one :meth:`_add_task` gives a single task: outside draft mode the
        pipeline has finished when this returns, and the response names no task
        (list the pipeline's tasks to see them).

        Args:
            task_specs: Task specification dicts, in the order to add them.

        Returns:
            The add-task response, as for a single task.
        """
        return await self._add_task(task_specs)

    async def _add_task(self, task_spec: dict[str, Any] | list[dict[str, Any]]) -> dict[str, Any]:
        """Add a task (or a list) to the pipeline, wait for completion, and refresh metadata.

        In draft mode, skips waiting and metadata refresh — tasks are queued
        and executed when ``submit_draft()`` is called.

        Args:
            task_spec: Task specification dict, or a list of them (one request).

        Returns:
            The add-task response. Outside draft mode the pipeline has finished
            when this returns, so ``status`` is ``"done"`` and
            ``pipeline_state`` carries the final state (``"ready"``); the
            server's submit record said ``"processing"``, which described the
            job at submit time and misled callers into polling it. In draft
            mode the task is only staged, never run, so ``status`` is
            ``"staged"`` and ``message`` names the exact command
            (``submit_draft()`` / ``mammoth view draft submit``) that runs it
            — the server's own ``"processing"`` would otherwise read as if the
            step were already running.
        """
        # The server owns draft state, and one pipeline read after the submit
        # answers both questions: is the view in draft, and has the pipeline
        # settled. That read is also the first poll of the wait. A task with a
        # reference error comes back with ``has_error`` (raised below) and
        # leaves the pipeline in ``ref_error`` with auto-run still on, so it is
        # never mistaken for a staged draft. The local flag is retained only as
        # a compatibility fallback for older injected clients that do not
        # return a status mapping; it is never authoritative for a real transport.
        if self._build_only:
            return {"status": "validated", "task_spec": task_spec}
        result = await self._client.pipeline.add_task(self.id, task_spec, self.dataset_id)
        if isinstance(result, dict) and result.get("has_error") is True:
            # The task was stored but cannot bind to the view (the pipeline is
            # now in ref_error and every read of it fails until the task is
            # removed).  Surface it as the transform failure it is.
            raise MammothTransformError(
                "The task was added but cannot bind to the view's columns "
                "(reference error); remove it with delete_task and fix the input.",
                task_key=(
                    str(task_spec.get("TASK_KEY") or "") or None
                    if isinstance(task_spec, dict)
                    else None
                ),
                details={
                    "dataview_id": self.id,
                    "dataset_id": self.dataset_id,
                    "response": result,
                },
            )
        try:
            status = await self._pipeline_status()
        except Exception as exc:
            raise self._readback_error(result, exc) from exc
        if status is None:
            in_draft, settled = self._draft_mode, None
        else:
            state = status.get("pipeline_state")
            raw = status.get("pipeline") or {}
            nested = raw.get("pipeline")
            auto_run = (nested if isinstance(nested, dict) else raw).get(
                "auto_run", raw.get("auto_run")
            )
            errored = state in ("runtime_error", "ref_error") and auto_run is not False
            in_draft = status.get("is_draft") is True and not errored
            settled = status["pipeline"] if state == "ready" else None
        if not in_draft:
            try:
                pipeline = settled or await self._client.pipeline.wait_for_pipeline(
                    self.id, self.dataset_id
                )
                await self.refresh()
            except Exception as exc:
                raise self._readback_error(result, exc) from exc
            if isinstance(result, dict):
                state = pipeline.get("state") if isinstance(pipeline, dict) else None
                result = {**result, "status": "done", "pipeline_state": state or "ready"}
        elif isinstance(result, dict):
            # Auto-run is off (whether from the workspace's AUTO_RUN flag or an
            # explicit enter_draft_mode()): the server queued the task but will
            # never run it on its own. Name the exact command that will,
            # rather than leaving the server's submit-time "processing" to be
            # misread as "already running".
            result = {
                **result,
                "status": "staged",
                "message": (
                    f"Auto-run is off for view {self.id}; this step is staged, "
                    "not run. Run 'mammoth view draft submit "
                    f"{self.id}' (or call submit_draft()) to run staged steps."
                ),
            }
        return result

    async def _pipeline_status(self) -> dict[str, Any] | None:
        """The server's draft and pipeline state, or ``None`` from a client double without it."""
        getter = getattr(self._client.pipeline, "get_draft_status", None)
        if callable(getter):
            status = await getter(self.id, self.dataset_id)
            if isinstance(status, dict) and "is_draft" in status:
                return status
        return None

    def _readback_error(self, result: Any, exc: Exception) -> MammothAPIError:
        """The error for a submitted task whose pipeline readback did not complete.

        The POST has already returned successfully.  A timeout or failed
        readback must not be reported as a clean retryable read: replaying the
        transform could duplicate the task.
        """
        task_id = result.get("task_id") if isinstance(result, dict) else None
        job_handle = next(
            (
                result.get(key)
                for key in ("job_id", "future_id")
                if isinstance(result, dict) and result.get(key) is not None
            ),
            None,
        )
        readback = getattr(exc, "details", {})
        return MammothAPIError(
            "Task was submitted, but pipeline readback did not complete.",
            details={
                "post_submitted": True,
                "task_handle": task_id,
                "job_handle": job_handle,
                "dataview_id": self.id,
                "dataset_id": self.dataset_id,
                "project_id": getattr(self._client, "project_id", None),
                "readback_error": dict(readback or {}),
            },
            method="POST",
            operation_state="outcome_unknown",
            job_handle=job_handle,
            phase="post_submit_readback",
        )

    async def _run_internal_dataset_export(
        self,
        target_properties: dict[str, Any],
        timeout: int | None = None,
        condition: Condition | CompoundCondition | NotCondition | None = None,
        trigger_type: TriggerType = TriggerType.PIPELINE,
    ) -> int:
        """Submit an internal-dataset export (crosstab / branch-out) and return the id.

        With ``trigger_type`` ``NONE`` the server copies once and saves no trigger,
        so there is no export to poll: the job's completion is the write, and a new
        dataset is found by name and source view in the project it landed in.

        Both crosstab and branch-out materialise a dataset through the same
        ``internal_dataset`` export handler. *condition* is a typed condition
        object (the wire dict is built here, so callers never deal with the raw
        payload).

        The submit job returns with an empty ``response`` immediately, but
        the materialisation is NOT a fire-and-forget downstream action: the
        server runs it synchronously inside that same job (validate, write,
        then flip the trigger to ``EXECUTED``), so the job's own completion
        already implies the write landed --
        ``api/api/dataview/actions/actions_manager.py``'s ``_execute_action``
        (~L1382) sets ``executing`` and calls the handler *before*
        ``_finalize_trigger_run`` (~L1483) sets ``executed`` at L1537, and
        for ``internal_dataset`` the handler
        (``api/api/dataflow/internal_ds.py``'s ``SelfDataDistributary.execute``,
        L55) calls ``DataFlowShepherd.execute`` -> ``DsDataManager
        .execute_table_append`` (``api/api/dataflow/shepherd/shepherd.py``
        ~L279) inline, before returning. This still waits for the export
        trigger to reach ``EXECUTED`` rather than trusting the submit job
        alone: for a new dataset (``DS_NAME``) that also resolves its id;
        for a known existing dataset (``TARGET_DS_ID`` set, e.g.
        ``APPEND_TO_DS``/``REPLACE_IN_DS``) the id is already known, but
        "most recent EXECUTED export to the target" can otherwise match an
        EARLIER append to the same dataset (see
        :meth:`_wait_for_dataset_export_write`), so the id alone is not
        enough to trust the read that follows.

        Returns:
            The id of the dataset the export wrote to (new or existing).

        Raises:
            MammothExportError: If the write does not reach ``EXECUTED``
                within the timeout.
        """
        spec = AddExportSpec(
            DATAVIEW_ID=self.id,
            handler_type=HandlerType.INTERNAL_DATASET,
            trigger_type=trigger_type,
            target_properties=target_properties,
            additional_properties={},
            condition=self._build_condition(condition) or {},
            run_immediately=True,
            validate_only=False,
            end_of_pipeline=True,
        )
        existing_id = target_properties.get("TARGET_DS_ID")
        one_off = trigger_type == TriggerType.NONE
        project_id = target_properties.get("project_id")
        # Snapshot the highest export id that already exists for this
        # dataview BEFORE submitting, so the write-confirmation poll below
        # can tell this call's own export apart from an earlier one already
        # sitting at EXECUTED against the same target -- or, for a new
        # dataset, an earlier export under the same name: the server renames
        # a repeat dataset ("Sales 2") and rewrites the new trigger's DS_NAME
        # to match, so a name-only match finds the EARLIER run's dataset.
        floor = None if one_off else await self._highest_export_id()
        # The datasets earlier exports of this view under this name made, for
        # the dataset-list fallback: an earlier one-off copy saved no trigger,
        # so only a snapshot taken before this submit can rule it out.
        known: set[int] = (
            await self._exported_dataset_ids(target_properties["DS_NAME"], project_id)
            if existing_id is None
            else set()
        )

        result = await self._client.exports.create(self.id, spec, self.dataset_id)
        if isinstance(result, JobResponse):
            await self._client.jobs.wait_for_job(result.job.id, timeout)

        # From here the export is accepted: a failed read says nothing about it.
        try:
            if one_off:
                return await self._resolve_one_off_dataset_id(target_properties, timeout, known)
            if existing_id is not None:
                await self._wait_for_dataset_export_write(int(existing_id), timeout, floor)
                return int(existing_id)
            return await self._resolve_exported_dataset_id(
                target_properties["DS_NAME"], timeout, project_id, floor, known
            )
        except MammothAPIError as exc:
            raise self._export_readback_error(target_properties, exc) from exc

    def _export_readback_error(
        self, target_properties: dict[str, Any], exc: MammothAPIError
    ) -> MammothExportError:
        """The error for an accepted internal-dataset export whose read-back failed.

        The request layer labels a failed GET ``not_started``, which the CLI reports as a
        read to retry that changed nothing. The export was already accepted, so a retry
        writes a second dataset (mammothsdk#488). The error is marked ``export_pending``,
        like a read-back that ran out of time.

        Args:
            target_properties: The export's target properties, as submitted.
            exc: The failed read.

        Returns:
            The error to raise in place of *exc*.
        """
        name = target_properties.get("DS_NAME")
        existing_id = target_properties.get("TARGET_DS_ID")
        details: dict[str, Any] = {
            "dataset_name": name,
            "source_view_id": self.id,
            "export_pending": True,
            "readback_error": {
                **dict(exc.details or {}),
                "message": str(exc),
                "status_code": exc.status_code,
                "method": exc.method,
                "operation_state": exc.operation_state,
            },
        }
        if existing_id is not None:
            details["dataset_id"] = int(existing_id)
        return MammothExportError(
            ERR_EXPORT_DATASET_READBACK.format(name=name if name else existing_id), details
        )

    async def _highest_export_id(self) -> int:
        """The highest existing internal-dataset export id for this dataview.

        The floor a write-confirmation poll uses to tell this call's own
        export apart from an earlier one already at EXECUTED against the
        same target dataset (see :meth:`_wait_for_dataset_export_write`).
        """
        exports = await self._list_internal_dataset_exports()
        return max((export.id or 0 for export in exports), default=0)

    async def _list_internal_dataset_exports(self) -> list[Any]:
        """Every ``internal_dataset`` export trigger of this dataview.

        The export list is paged (server default 50, cap 100), so a dataview
        with more triggers than one page would otherwise hide the newest
        ones from the write-confirmation poll.
        """
        exports: list[Any] = []
        offset = 0
        while True:
            page = await self._client.exports.list(
                self.id,
                handler_type=HandlerType.INTERNAL_DATASET,
                dataset_id=self.dataset_id,
                limit=_EXPORT_PAGE_LIMIT,
                offset=offset,
            )
            exports.extend(page.exports)
            if len(page.exports) < _EXPORT_PAGE_LIMIT:
                return exports
            offset += _EXPORT_PAGE_LIMIT

    async def _poll_internal_dataset_exports(
        self, match: Callable[[Any], bool], timeout: int | None
    ) -> Any:
        """Poll this dataview's ``internal_dataset`` export triggers for the
        most recent one satisfying *match* until it reaches ``EXECUTED``.

        Returns the matched, executed export, or None if the timeout elapsed
        without one.
        """
        deadline = time.monotonic() + (timeout or getattr(self._client, "job_timeout", 60) or 60)
        poll_interval = 2.0
        while time.monotonic() < deadline:
            exports = await self._list_internal_dataset_exports()
            matches = [e for e in exports if match(e)]
            if matches:
                export = max(matches, key=lambda e: e.id or 0)
                if export.status == ExportStatus.EXECUTED:
                    return export
            await asyncio.sleep(poll_interval)
            poll_interval = min(_EXPORT_POLL_MAX_SECONDS, poll_interval * 1.5)
        return None

    async def _resolve_exported_dataset_id(
        self,
        dataset_name: str,
        timeout: int | None = None,
        project_id: int | None = None,
        floor: int | None = None,
        known: set[int] | None = None,
    ) -> int:
        """Resolve the id of the dataset a new internal-dataset export created.

        Polls this dataview's ``internal_dataset`` export triggers for the one
        named *dataset_name* (the most recent, by id) until it reaches
        ``EXECUTED`` and exposes ``TARGET_DS_ID``.

        Args:
            dataset_name: The name the export asked for.
            timeout: Seconds to poll; the client's job timeout when None.
            project_id: The project the dataset lands in, for the fallback lookup.
            floor: The highest export id before this export was submitted. Only a
                later export is this call's, and its name may be the server's
                numbered form of *dataset_name* ("Sales 2").
            known: Datasets earlier exports of this view under *dataset_name* made,
                read before this export was submitted; the fallback lookup never
                returns one of them.

        Returns:
            The new dataset's id.

        Raises:
            MammothExportError: If no dataset id resolves within the timeout.
        """

        def match(export: Any) -> bool:
            if floor is not None and (export.id or 0) <= floor:
                return False
            return _is_export_dataset_name(
                (export.target_properties or {}).get("DS_NAME"), dataset_name
            )

        export = await self._poll_internal_dataset_exports(match, timeout)
        if export is not None:
            target_id = (export.target_properties or {}).get("TARGET_DS_ID")
            if target_id is not None:
                return int(target_id)
        landed = await self._find_exported_dataset(dataset_name, project_id, known)
        if landed is not None:
            return landed
        raise MammothExportError(
            ERR_EXPORT_DATASET_UNRESOLVED.format(name=dataset_name),
            {
                "dataset_name": dataset_name,
                "timeout": timeout,
                "source_view_id": self.id,
                "export_pending": True,
            },
        )

    async def _resolve_one_off_dataset_id(
        self,
        target_properties: dict[str, Any],
        timeout: int | None,
        known: set[int] | None = None,
    ) -> int:
        """The dataset a one-off (``trigger_type`` NONE) copy wrote to.

        Args:
            target_properties: The export's target properties, as submitted.
            timeout: The caller's timeout, reported if the dataset is not found.
            known: Datasets an earlier copy of this view under the same name made,
                read before this copy was submitted; never this copy's.

        Returns:
            The id of the dataset the copy wrote to.

        Raises:
            MammothExportError: If the new dataset is not found.
        """
        existing_id = target_properties.get("TARGET_DS_ID")
        if existing_id is not None:
            return int(existing_id)
        name = target_properties["DS_NAME"]
        landed = await self._find_exported_dataset(
            name, target_properties.get("project_id"), known or set()
        )
        if landed is not None:
            return landed
        raise MammothExportError(
            ERR_EXPORT_DATASET_UNRESOLVED.format(name=name),
            {
                "dataset_name": name,
                "timeout": timeout,
                "source_view_id": self.id,
                "export_pending": True,
            },
        )

    async def _find_exported_dataset(
        self, dataset_name: str, project_id: int | None = None, known: set[int] | None = None
    ) -> int | None:
        """The dataset an export of this view created, found by name and source view.

        An export's dataset records the view it came from (``additional_info
        .DATAVIEW_ID``), so a dataset that landed while the export trigger was
        still not listed as ``EXECUTED`` is found here. The newest match wins.

        Args:
            dataset_name: The name the export asked for; the server's numbered
                form of it ("Sales 2") matches too.
            project_id: The project to list; the client's project when None.
            known: Datasets an earlier export made, which are never this one's.

        Returns:
            The dataset's id, or None if none matches.
        """
        found = await self._exported_dataset_ids(dataset_name, project_id)
        return max(found - (known or set()), default=None)

    async def _exported_dataset_ids(self, dataset_name: str, project_id: int | None) -> set[int]:
        """Ids of the datasets exported from this view under *dataset_name*.

        Args:
            dataset_name: The name the export asked for; the server's numbered
                form of it ("Sales 2") matches too.
            project_id: The project to list; the client's project when None.

        Returns:
            The matching dataset ids.
        """
        listing = await self._client.datasets.list_all(
            project_id=project_id, fields="id,name,additional_info"
        )
        return {
            int(ds["id"])
            for ds in listing.get("datasets", [])
            if isinstance(ds, dict)
            and _is_export_dataset_name(ds.get("name"), dataset_name)
            and isinstance(ds.get("additional_info"), dict)
            and str(ds["additional_info"].get("DATAVIEW_ID")) == str(self.id)
        }

    async def _wait_for_dataset_export_write(
        self, target_ds_id: int, timeout: int | None = None, floor: int | None = None
    ) -> None:
        """Block until THIS call's write into *target_ds_id* reaches ``EXECUTED``.

        Called after submitting an ``APPEND_TO_DS``/``REPLACE_IN_DS`` export,
        so a caller reading the target dataset's row count right after this
        returns sees the write's rows rather than racing it.

        Matches only an export with id greater than *floor* -- the highest
        export id that already existed for this dataview before this call
        submitted (see :meth:`_highest_export_id`). Without it, "the most
        recent EXECUTED export to the target" can match an EARLIER append to
        the same dataset that is already EXECUTED while this call's own
        export has not yet been listed, and return before this call's rows
        have landed. ``TARGET_DS_ID`` is compared as ``int``: the wire value
        can come back as a string, which would otherwise never match.
        """

        def match(export: Any) -> bool:
            target = (export.target_properties or {}).get("TARGET_DS_ID")
            if target is None:
                return False
            try:
                target_matches = int(target) == target_ds_id
            except (TypeError, ValueError):
                target_matches = False
            if not target_matches:
                return False
            return floor is None or (export.id or 0) > floor

        export = await self._poll_internal_dataset_exports(match, timeout)
        if export is None:
            raise MammothExportError(
                ERR_EXPORT_DATASET_WRITE_UNRESOLVED.format(dataset_id=target_ds_id),
                {
                    "dataset_id": target_ds_id,
                    "timeout": timeout,
                    "source_view_id": self.id,
                    "export_pending": True,
                },
            )

    # ── Data Access ─────────────────────────────────────────────

    async def data(
        self,
        limit: int = 400,
        offset: int = 1,
        columns: list[str] | None = None,
        condition: Condition | CompoundCondition | None = None,
        sort: str | None = None,
        sequence: int | None = None,
    ) -> dict[str, Any]:
        """Fetch data rows from the dataview.

        Args:
            limit: Maximum number of rows to return (default 400).
            offset: One-indexed starting row (default 1).
            columns: List of display names to fetch. ``None`` fetches all.
            condition: Filter condition — only matching rows are returned.
            sort: Sort specification string.
            sequence: Pipeline step to read at (default: latest, so rows
                include every pipeline-derived column; pass ``0`` for the
                original dataset).

        Returns:
            Dict with ``data`` (list of row dicts), ``columns``, and
            pagination info (``total``, ``limit``, ``offset``).

        Examples::

            rows = await view.data(limit=10)
            rows = await view.data(columns=["Name", "Sales"], limit=50)
            rows = await view.data(
                condition=Condition("Sales", Operator.GTE, 1000),
                limit=100,
            )
        """
        resolved_cols = self._resolve_columns(columns) if columns else None
        built_condition = self._build_condition(condition)

        return await self._client.dataviews.query_data(
            dataset_id=self.dataset_id,
            dataview_id=self.id,
            sequence=sequence,
            limit=limit,
            offset=offset,
            columns=resolved_cols,
            condition=built_condition,
            sort=sort,
        )

    async def refresh(self) -> View:
        """Re-fetch metadata from the API and update local state.

        Updates ``columns``, ``display_names``, ``column_types``, and ``raw``
        to reflect any changes (e.g. columns added by pipeline tasks).

        .. note::

            Pipeline-derived columns (from add_column, math, etc.) are
            included only when the server response contains ``taskwise_info``.
            If a column is missing after refresh, call ``await view.data(limit=1)``
            to verify the column exists in the output, or re-get the view
            with ``await client.views.get(view.id)``.

        Returns:
            self (for chaining).

        Example::

            await view.refresh()
            print(view.display_names)  # updated column list
        """
        proj = getattr(self._client, "project_id", None)
        if proj is None:
            raise ValueError("project_id must be set on the client using client.set_project_id()")

        data = await self._client.dataviews.get(
            dataset_id=self.dataset_id,
            dataview_id=self.id,
        )
        self.raw = data
        self.name = data.get("name", "")
        self._build_column_maps(data)
        return self

    def get_metadata(self) -> list[dict[str, Any]]:
        """Return current column metadata as a list of dicts.

        Each dict has keys ``display_name``, ``internal_name``, and ``type``.
        Reflects all columns including those added by pipeline transformations.

        Returns:
            List of column metadata dicts.

        Example::

            meta = view.get_metadata()
            for col in meta:
                print(f"{col['display_name']} ({col['type']})")
        """
        return [
            {
                "display_name": name,
                "internal_name": self.columns[name],
                "type": self.column_types[name],
            }
            for name in self.display_names
        ]

    # ── Pipeline Management ─────────────────────────────────────

    async def list_tasks(self) -> list[dict[str, Any]]:
        """List all pipeline tasks on this dataview.

        Returns:
            List of task dicts, each with ``id``, ``sequence``,
            ``task_key``, ``params``, etc.

        Example::

            tasks = await view.list_tasks()
            for t in tasks:
                print(f"#{t['sequence']} {t['task_key']}")
        """
        result = await self._client.pipeline.list_tasks(self.id, self.dataset_id)
        return result.get("tasks", result if isinstance(result, list) else [])

    async def delete_task(self, task_id: int) -> dict[str, Any]:
        """Delete a pipeline task and re-run the pipeline.

        Removes the task, waits for the pipeline to settle, then refreshes
        column metadata.

        Args:
            task_id: ID of the task to remove (from ``list_tasks()``).

        Returns:
            Deletion confirmation dict.

        Example::

            tasks = await view.list_tasks()
            await view.delete_task(tasks[-1]["id"])  # remove last task
        """
        result = await self._client.pipeline.delete_task(self.id, task_id, self.dataset_id)
        await self._client.pipeline.wait_for_pipeline(self.id, self.dataset_id)
        await self.refresh()
        return result

    async def preview_task(self, task_spec: dict[str, Any]) -> dict[str, Any]:
        """Preview the result of a task without applying it to the pipeline.

        Args:
            task_spec: Task specification dict (same format as ``_add_task``
                payloads).

        Returns:
            Preview data dict showing what the data would look like.

        Example::

            preview = await view.preview_task({"DELETE": ["column_abc123"]})
        """
        return await self._client.pipeline.preview_task(self.id, task_spec, self.dataset_id)

    # ── Draft Mode ───────────────────────────────────────────────

    @property
    async def is_draft_mode(self) -> bool:
        """Whether the server says this view is currently in draft mode.

        Every read goes through the pipeline status endpoint, which makes a
        freshly created ``View`` in another process observe existing draft
        state.  ``_draft_mode`` is only a compatibility fallback for test or
        legacy client doubles that do not implement the status seam.
        """
        status = await self._pipeline_status()
        return bool(status["is_draft"]) if status is not None else self._draft_mode

    async def enter_draft_mode(self) -> dict[str, Any]:
        """Enter draft mode — tasks are queued without pipeline execution.

        If already in draft mode, returns immediately without making an API call.

        Returns:
            Draft mode state dict from the API, or a status dict if already in
            draft mode.
        """
        if await self.is_draft_mode:
            return {"status": "already_in_draft_mode"}

        result = await self._client.pipeline.draft_mode(
            self.id, DraftCommand.ENTER, self.dataset_id
        )
        self._draft_mode = True
        return result

    async def submit_draft(self) -> dict[str, Any]:
        """Submit queued draft tasks, run the pipeline, and exit draft mode.

        Executes all queued tasks, refreshes column metadata, then
        exits draft mode.

        Returns:
            Pipeline state dict after execution.
        """
        # Re-read state before mutating.  This is what prevents a new process
        # from replaying SUBMIT after an earlier process committed it but lost
        # its response.
        status = await self._draft_status_for_lifecycle()
        if status is not None:
            # Only a fully verified pending draft (ready + dirty) authorizes
            # SUBMIT.  In particular, an unknown/malformed readback must not
            # fall through to a second write after a lost response.
            if status.get("outcome") == "unknown":
                return {
                    **status,
                    "operation_state": "outcome_unknown",
                    "mutation_blocked": True,
                    "recovery_action": "re-read draft status before replaying SUBMIT",
                }
            if not status.get("is_draft"):
                self._draft_mode = False
                return status.get("pipeline") or status
            state = str(status.get("pipeline_state") or "").lower()
            if status.get("outcome") == "running":
                pipeline = await self._client.pipeline.wait_for_pipeline(self.id, self.dataset_id)
                return await self._complete_draft_after_pipeline(pipeline)
            if status.get("outcome") == "succeeded":
                # The submit already committed; only the explicit supported
                # EXIT transition remains.
                pipeline = status.get("pipeline") or {"state": state}
                return await self._complete_draft_after_pipeline(pipeline)
            # ``pending`` is the only remaining state that can authorize a
            # new SUBMIT.  Failed or otherwise unclassified states are
            # blocked conservatively.
            if status.get("outcome") != "pending":
                return {
                    **status,
                    "outcome": "unknown",
                    "operation_state": "outcome_unknown",
                    "mutation_blocked": True,
                    "recovery_action": "re-read draft status before replaying SUBMIT",
                }

        await self._client.pipeline.draft_mode(self.id, DraftCommand.SUBMIT, self.dataset_id)
        try:
            pipeline = await self._client.pipeline.wait_for_pipeline(self.id, self.dataset_id)
        except (KeyboardInterrupt, MammothJobTimeoutError) as exc:
            # A lost wait response does not prove that SUBMIT failed. Read the
            # server state once and complete only if it is already terminal;
            # otherwise preserve the original interruption/timeout for the
            # caller to resume with a fresh process.
            reconciled = await self._reconcile_draft_submission()
            if reconciled is not None and reconciled.get("outcome") == "succeeded":
                completed = await self._complete_draft_after_pipeline(
                    reconciled.get("pipeline") or {}
                )
                # SIGINT remains an interruption contract even when the
                # reconciliation read proves the remote work had completed;
                # timeout, however, is no longer a failure once readback is
                # terminal and verified.
                if not isinstance(exc, KeyboardInterrupt):
                    return completed
            raise exc
        return await self._complete_draft_after_pipeline(pipeline)

    async def _draft_status_for_lifecycle(self) -> dict[str, Any] | None:
        getter = getattr(self._client.pipeline, "reconcile_draft_submission", None)
        if not callable(getter):
            return None
        status = await getter(self.id, self.dataset_id)
        return status if isinstance(status, dict) else None

    async def _reconcile_draft_submission(self) -> dict[str, Any] | None:
        reconciler = getattr(self._client.pipeline, "reconcile_draft_submission", None)
        if not callable(reconciler):
            return None
        status = await reconciler(self.id, self.dataset_id)
        return status if isinstance(status, dict) else None

    async def _complete_draft_after_pipeline(self, pipeline: dict[str, Any]) -> dict[str, Any]:
        """Refresh and perform the supported explicit draft EXIT transition."""
        await self.refresh()
        await self._client.pipeline.draft_mode(self.id, DraftCommand.EXIT, self.dataset_id)
        self._draft_mode = False
        return pipeline

    async def discard_draft(self) -> dict[str, Any]:
        """Discard queued draft tasks and exit draft mode.

        Reverts all tasks added since ``enter_draft_mode()``, refreshes
        metadata to the pre-draft state.

        Returns:
            Draft mode state dict from the discard call.
        """
        result = await self._client.pipeline.draft_mode(
            self.id, DraftCommand.DISCARD, self.dataset_id
        )
        await self._client.pipeline.draft_mode(self.id, DraftCommand.EXIT, self.dataset_id)
        await self.refresh()
        self._draft_mode = False
        return result

    async def set_auto_run(self, enabled: bool) -> dict[str, Any]:
        """Toggle auto-run on the pipeline.

        When auto-run is enabled (default), each transformation triggers
        immediate pipeline execution. When disabled, the view enters draft
        mode and tasks are queued.

        Args:
            enabled: ``True`` to enable auto-run, ``False`` to disable.

        Returns:
            Updated pipeline state dict.
        """
        result = await self._client.pipeline.edit_pipeline(
            self.id,
            [{"op": "replace", "path": "auto_run", "value": enabled}],
            self.dataset_id,
        )
        self._draft_mode = not enabled
        return result

    def draft(self) -> _DraftContext:
        """Context manager for draft mode.

        Enters draft mode on ``__aenter__``, submits on clean exit,
        discards on exception::

            async with view.draft():
                await view.filter_rows(Condition("Sales", Operator.GTE, 1000))
                await view.math("Price * 2", new_column="Double")
            # Pipeline runs once for both tasks
        """
        return _DraftContext(self)

    def get_column_mapping(self) -> dict[str, str]:
        """Return a copy of the display-name-to-internal-name mapping.

        Returns:
            Dict mapping display names to internal names (e.g.
            ``{"Sales": "column_abc123", ...}``).

        Example::

            mapping = view.get_column_mapping()
            print(mapping)  # {"Sales": "column_abc123", "Region": "column_xyz"}
        """
        return dict(self.columns)

    async def branch_out(
        self,
        dataset_name: str | None = None,
        *,
        target_ds_id: int | None = None,
        save_as_mode: SaveAsDatasetMode = SaveAsDatasetMode.REPLACE,
        column_mapping: dict[str, str] | None = None,
        label_ids: list[int] | None = None,
        condition: Condition | CompoundCondition | NotCondition | None = None,
        timeout: int | None = None,
        target_project_id: int | None = None,
    ) -> int:
        """Branch out — save this view's data as a Mammoth dataset.

        Shortcut for :meth:`ViewExport.to_dataset`. ``target_ds_id`` None
        creates a new dataset named *dataset_name*; an int replaces/appends
        into that existing dataset (per *save_as_mode*).

        Args:
            dataset_name: Name for the new dataset (display name when writing
                into an existing one); omit to use the product default 'Result Dataset'
                (what the app's Branch out form uses).
            target_ds_id: Existing dataset to write into; None creates a new one.
            save_as_mode: Replace or append when writing the output dataset.
            column_mapping: Source -> destination column-name map (empty = all).
            label_ids: Folder/label ids for the new dataset.
            condition: Optional row filter applied before copying.
            timeout: Max seconds to wait for the job.
            target_project_id: Send the dataset into another project (see
                :meth:`ViewExport.to_dataset`).

        Returns:
            The id of the dataset written to (new when ``target_ds_id`` is None,
            otherwise ``target_ds_id``).

        Example::

            new_id = await view.branch_out(dataset_name="Q1 snapshot")
        """
        return await self.export.to_dataset(
            dataset_name,
            target_ds_id=target_ds_id,
            save_as_mode=save_as_mode,
            column_mapping=column_mapping,
            label_ids=label_ids,
            condition=condition,
            timeout=timeout,
            target_project_id=target_project_id,
        )

    def __repr__(self) -> str:
        return f"View(id={self.id}, name={self.name!r}, " f"columns={len(self.display_names)})"


class ViewExport:
    """Export operations for a View. Access via view.export.

    Examples::

        await view.export.to_csv("output.csv")
        await view.export.to_postgres(host="...", database="...", table="...")
        await view.export.list()
    """

    def __init__(self, view: View) -> None:
        self._view = view
        self._client = view._client

    async def _create_export(
        self, handler_type: HandlerType, target_properties: dict[str, Any], **kwargs: Any
    ) -> ExportResult:
        """Internal helper to create an export."""
        spec = AddExportSpec(
            DATAVIEW_ID=self._view.id,
            handler_type=handler_type,
            trigger_type=kwargs.get("trigger_type", TriggerType.PIPELINE),
            target_properties=target_properties,
            additional_properties=kwargs.get("additional_properties", {}),
            condition=kwargs.get("condition", {}),
            run_immediately=kwargs.get("run_immediately", True),
            validate_only=kwargs.get("validate_only", False),
            end_of_pipeline=kwargs.get("end_of_pipeline", True),
        )
        return await self._client.exports.create(
            dataview_id=self._view.id,
            export_spec=spec,
            dataset_id=self._view.dataset_id,
        )

    async def to_postgres(
        self,
        host: str,
        port: int,
        database: str,
        table: str,
        username: str,
        password: str,
        **kwargs: Any,
    ) -> ExportResult:
        """Export to a PostgreSQL database.

        Requires a pre-configured PostgreSQL instance accessible from
        the Mammoth platform.

        Args:
            host: Database host.
            port: Database port.
            database: Database name.
            table: Target table name.
            username: Database username.
            password: Database password.
            **kwargs: Additional export options (``trigger_type``,
                ``run_immediately``, etc.).

        Returns:
            Export result dict.

        Example::

            await view.export.to_postgres(
                host="db.example.com", port=5432,
                database="analytics", table="sales_export",
                username="user", password="pass",
            )
        """
        return await self._create_export(
            HandlerType.POSTGRES,
            {
                _K.HOST: host,
                _K.PORT: port,
                _K.DATABASE: database,
                _K.TABLE: table,
                _K.USERNAME: username,
                _K.PASSWORD: password,
            },
            **kwargs,
        )

    async def to_mysql(
        self,
        host: str,
        port: int,
        database: str,
        table: str,
        username: str,
        password: str,
        **kwargs: Any,
    ) -> ExportResult:
        """Export to MySQL database.

        Args:
            host: Database host.
            port: Database port.
            database: Database name.
            table: Target table name.
            username: Database username.
            password: Database password.
            **kwargs: Additional export options (``trigger_type``,
                ``run_immediately``, ``validate_only``,
                ``end_of_pipeline``, ``additional_properties``,
                ``condition``).

        Returns:
            Export result dict.
        """
        return await self._create_export(
            HandlerType.MYSQL,
            {
                _K.HOST: host,
                _K.PORT: port,
                _K.DATABASE: database,
                _K.TABLE: table,
                _K.USERNAME: username,
                _K.PASSWORD: password,
            },
            **kwargs,
        )

    async def to_s3(
        self,
        file_name: str | None = None,
        file_type: ExportFileType = ExportFileType.CSV,
        include_hidden: bool = False,
        **kwargs: Any,
    ) -> ExportResult:
        """Export to S3 (Mammoth-managed bucket).

        Args:
            file_name: Output filename. Auto-generated with timestamp if
                not provided.
            file_type: File format (default ``ExportFileType.CSV``).
                Supported formats: CSV, JSON, PARQUET.
            include_hidden: Include hidden columns (default False).
            **kwargs: Additional export options.

        Returns:
            Export result dict with download URL.

        Example::

            result = await view.export.to_s3(file_name="report.csv")
            await view.export.to_s3(file_type=ExportFileType.PARQUET)
        """
        if file_name is None:
            ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            file_name = f"view_{self._view.id}_export_{ts}.{file_type.value}"

        return await self._create_export(
            HandlerType.S3,
            {
                _K.FILE: file_name,
                _K.FILE_TYPE: file_type.value,
                _K.INCLUDE_HIDDEN: include_hidden,
                _K.IS_FORMAT_SET: True,
                _K.USE_FORMAT: True,
            },
            **kwargs,
        )

    async def to_live_link(
        self,
        file_name: str | None = None,
        file_type: ExportFileType = ExportFileType.CSV,
        include_hidden: bool = False,
        timeout: int | None = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """Create a live link: a public URL that serves this view's latest data.

        An S3 export (see :meth:`to_s3`) flagged ``liveLink``. The workspace
        plan must include live links; otherwise the API's error is raised.

        Args:
            file_name: Output filename (``<prefix>_<token>.<ext>``; the server
                replaces the token). Auto-generated when omitted.
            file_type: File format (default CSV).
            include_hidden: Include hidden columns (default False).
            timeout: Seconds to wait for the link (default: client job timeout).
            **kwargs: Additional export options, as for :meth:`to_s3`.

        Returns:
            Dict with ``url``, the live link.

        Raises:
            MammothExportError: If the finished export carries no URL.
        """
        additional = {**(kwargs.pop("additional_properties", None) or {}), "liveLink": True}
        created = await self.to_s3(
            file_name,
            file_type,
            include_hidden,
            additional_properties=additional,
            **kwargs,
        )
        if not isinstance(created, JobResponse):
            raise MammothExportError("The live-link export did not return a job to wait on.")
        job = await self._client.jobs.wait_for_job(created.job.id, timeout=timeout)
        response = job.get("response")
        url = response.get("url") if isinstance(response, dict) else None
        if not url:
            raise MammothExportError(f"The live-link export finished without a URL: {response!r}")
        return {"url": url}

    async def to_dataset(
        self,
        dataset_name: str | None = None,
        *,
        target_ds_id: int | None = None,
        save_as_mode: SaveAsDatasetMode = SaveAsDatasetMode.REPLACE,
        column_mapping: dict[str, str] | None = None,
        label_ids: list[int] | None = None,
        condition: Condition | CompoundCondition | NotCondition | None = None,
        timeout: int | None = None,
        target_project_id: int | None = None,
        trigger_type: TriggerType = TriggerType.PIPELINE,
        run_immediately: bool = True,
        columns: list[str] | None = None,
        drop_columns: list[str] | None = None,
    ) -> int:
        """Save this view's data as an internal Mammoth dataset (branch out).

        Runs through the ``internal_dataset`` export handler; the awaited call
        returns only once the dataset is materialised.

        Args:
            dataset_name: Name for the new dataset (display name when writing
                into an existing one); omit to use the product default 'Result Dataset'
                (what the app's Branch out form uses).
            target_ds_id: Existing dataset to write into; None creates a new one.
            save_as_mode: Replace or append when writing the output dataset.
            column_mapping: Source -> destination column-name map (empty = all).
                Renames only: when ``target_ds_id`` is None (a new dataset),
                any view column left out of this map is kept under its
                current name automatically, so a rename-only map (for
                example ``{"petal_width": "width_cm"}``) still copies every
                other column instead of silently dropping them. Writing into
                an EXISTING dataset (``target_ds_id`` set) maps exactly the
                listed columns, as before -- there the caller is matching a
                specific target schema.
                With ``save_as_mode=APPEND_TO_DS`` leave it empty to match every
                column by name: the backend appends only the mapped columns of
                a non-empty map and turns an unknown destination into a new
                column, so a partial map leaves the other target cells NULL.
            label_ids: Folder/label ids for the new dataset.
            condition: Optional row filter applied before copying.
            timeout: Max seconds to wait for the job.
            target_project_id: Project to create (or find ``target_ds_id``) the
                dataset in when it is not this view's project. The export stays
                a pipeline step of this view, so the copy is refreshed whenever
                the pipeline re-runs -- a "parallel send" into another project.
            trigger_type: ``"pipeline"`` (default) keeps the export as a step that
                re-writes the dataset on every pipeline run; ``"none"`` copies once
                and adds no step.
            run_immediately: Must stay True: an export that does not run writes no
                dataset to return.
            columns: Display names of the only view columns to send (in this order);
                every run of the export sends just these. Not with ``drop_columns``.
            drop_columns: Display names of view columns to leave out; every other
                column is sent. Not with ``columns``.

        Returns:
            The id of the dataset written to (new when ``target_ds_id`` is None,
            otherwise ``target_ds_id``).

        Example::

            new_id = await view.export.to_dataset("Sales snapshot")
            sent = await view.export.to_dataset("Sales feed", target_project_id=57)
            once = await view.export.to_dataset("Copy", target_project_id=57, trigger_type="none")
        """
        if not run_immediately:
            raise MammothValidationError(ERR_DATASET_COPY_NOT_RUN)
        try:
            trigger = TriggerType(trigger_type)
        except ValueError:
            trigger = None
        if trigger not in (TriggerType.PIPELINE, TriggerType.NONE):
            raise MammothValidationError(ERR_DATASET_COPY_TRIGGER.format(value=trigger_type))
        cross_project: dict[str, Any] = {}
        if target_project_id is not None:
            profile = await self._client.user_profile.get()
            user = profile.get("user", profile) if isinstance(profile, dict) else {}
            cross_project = {
                "target_project_id": target_project_id,
                "source_project_id": getattr(self._client, "project_id", None),
                "user_id": user.get("id") if isinstance(user, dict) else None,
            }
        if columns is not None or drop_columns is not None:
            column_mapping = self._selected_column_mapping(columns, drop_columns, column_mapping)
        elif column_mapping and target_ds_id is None:
            # A rename-only map (e.g. {"petal_width": "width_cm"}) must not
            # silently drop every other column: the backend treats a
            # non-empty COLUMN_MAPPING as an allow-list, so any view column
            # left out never reaches the new dataset. Fill every other
            # current column in as an identity entry; explicit keys win.
            column_mapping = {
                **{name: name for name in self._view.display_names if name not in column_mapping},
                **column_mapping,
            }
        target_properties = build_branch_out_params(
            dataset_name,
            target_ds_id=target_ds_id,
            save_as_mode=save_as_mode,
            column_mapping=self._wire_column_mapping(column_mapping),
            label_ids=label_ids,
            **cross_project,
        )
        return await self._view._run_internal_dataset_export(
            target_properties, timeout, condition, trigger
        )

    def _wire_column_mapping(self, column_mapping: dict[str, str] | None) -> dict[str, str] | None:
        """``column_mapping`` with each source key as the server's export matches it.

        A column renamed in the grid (``rename_columns``) keeps its pipeline name in the
        view's metadata; the new name is only a display setting. The server's dataset
        export looks each COLUMN_MAPPING key up by the pipeline name, so a key under the
        new name failed the whole export with "column mapping not valid" (F-1206). The
        destination (value) stays as given: the new name is the one the target gets.

        Args:
            column_mapping: Source -> destination display names, as the caller sees them.

        Returns:
            The same map with renamed source keys put back to their pipeline names.
        """
        if not column_mapping:
            return column_mapping
        pipeline_names: dict[str, str] = getattr(self._view, "_pipeline_names", {}) or {}
        return {pipeline_names.get(src, src): dest for src, dest in column_mapping.items()}

    def _selected_column_mapping(
        self,
        columns: list[str] | None,
        drop_columns: list[str] | None,
        column_mapping: dict[str, str] | None,
    ) -> dict[str, str]:
        """The ``COLUMN_MAPPING`` that sends only the selected view columns.

        The backend treats a non-empty ``COLUMN_MAPPING`` as an allow-list, so mapping only
        the kept columns leaves the others out on every run (mammothsdk#404).

        Args:
            columns: The columns to keep, or ``None``.
            drop_columns: The columns to leave out, or ``None``.
            column_mapping: Renames to apply to kept columns.

        Returns:
            A source -> destination map with one entry per kept column.

        Raises:
            MammothValidationError: Both selections given, a selection that keeps nothing,
                or a rename of a column that is not sent.
            MammothColumnError: A named column that is not in the view.
        """
        if columns is not None and drop_columns is not None:
            raise MammothValidationError("Give 'columns' or 'drop_columns', not both.")
        names = list(self._view.display_names)
        named = list(columns if columns is not None else drop_columns or [])
        missing = [name for name in named if name not in names]
        if missing:
            raise MammothColumnError(", ".join(missing), names)
        kept = named if columns is not None else [n for n in names if n not in set(named)]
        if not kept:
            raise MammothValidationError("The column selection leaves no column to send.")
        renames = column_mapping or {}
        unsent = sorted(set(renames) - set(kept))
        if unsent:
            raise MammothValidationError(
                f"column_mapping renames columns that are not sent: {', '.join(unsent)}."
            )
        return {name: renames.get(name, name) for name in kept}

    async def to_csv(self, output_path: str | None = None, timeout: int = 300) -> Path:
        """Download dataview data as a local CSV file.

        Args:
            output_path: Local path for the output file. Auto-generated
                if not provided.
            timeout: Timeout in seconds (default 300).

        Returns:
            :class:`~pathlib.Path` to the downloaded CSV file.

        Example::

            path = await view.export.to_csv("output.csv")
            print(f"Downloaded to {path}")
        """
        return await self._client.exports.to_csv(
            dataview_id=self._view.id,
            output_path=output_path,
            timeout=timeout,
            dataset_id=self._view.dataset_id,
        )

    async def to_ftp(
        self,
        domain: str,
        directory: str,
        file: str,
        username: str,
        password: str,
        port: int = 21,
        **kwargs: Any,
    ) -> ExportResult:
        """Export to an FTP server.

        Args:
            domain: FTP server hostname.
            directory: Remote directory to write into.
            file: Remote filename to write.
            username: FTP username.
            password: FTP password.
            port: FTP port (default 21).
            **kwargs: Additional export options (``trigger_type``,
                ``run_immediately``, ``validate_only``,
                ``end_of_pipeline``, ``additional_properties``,
                ``condition``).

        Returns:
            The created export trigger record or its tracking job.

        Example::

            await view.export.to_ftp(
                domain="ftp.example.com", directory="/exports",
                file="sales.csv", username="user", password="pass",
            )
        """
        return await self._create_export(
            HandlerType.FTP,
            {
                _K.DOMAIN: domain,
                _K.PORT: port,
                _K.DIRECTORY: directory,
                _K.FILE: file,
                _K.USERNAME: username,
                _K.PASSWORD: password,
            },
            **kwargs,
        )

    async def to_sftp(
        self,
        host: str,
        username: str,
        password: str = "",
        directory: str = "",
        file_name: str = "",
        port: int = 22,
        randomize_file_name: bool = False,
        ssh_key_authentication: bool = False,
        private_key: str = "",
        passphrase: str = "",
        **kwargs: Any,
    ) -> ExportResult:
        """Export to an SFTP server.

        Supports both password and private-key authentication. For key auth,
        set *ssh_key_authentication* and provide *private_key* (PEM string)
        plus an optional *passphrase*.

        Args:
            host: SFTP server hostname.
            username: SFTP username.
            password: SFTP password (omit when using key auth).
            directory: Remote directory; defaults server-side to the user home.
            file_name: Output filename; defaults server-side to
                ``{dataset}_{view}.csv``.
            port: SFTP port (default 22).
            randomize_file_name: Append a random suffix to the filename.
            ssh_key_authentication: Authenticate with a private key.
            private_key: PEM-format private key string (key auth).
            passphrase: Passphrase protecting *private_key*, if any.
            **kwargs: Additional export options (``trigger_type``,
                ``run_immediately``, ``validate_only``,
                ``end_of_pipeline``, ``additional_properties``,
                ``condition``).

        Returns:
            The created export trigger record or its tracking job.

        Raises:
            MammothValidationError: If key authentication is requested without a
                ``private_key``.
        """
        if ssh_key_authentication and not private_key:
            raise MammothValidationError(ERR_SFTP_KEY_REQUIRED)
        target: dict[str, Any] = {
            _K.HOST: host,
            _K.PORT: port,
            _K.USERNAME: username,
            _K.DIRECTORY: directory,
            _K.FILE_NAME: file_name,
            _K.RANDOMIZE_FILE_NAME: randomize_file_name,
            _K.SSH_KEY_AUTHENTICATION: ssh_key_authentication,
        }
        if ssh_key_authentication:
            target[_K.PRIVATE_KEY] = private_key
            target[_K.PASSPHRASE] = passphrase
        else:
            target[_K.PASSWORD] = password
        return await self._create_export(HandlerType.SFTP, target, **kwargs)

    async def to_email(
        self,
        emails: list[str],
        subject: str = "",
        message: str = "",
        resource: str = "",
        **kwargs: Any,
    ) -> ExportResult:
        """Export by emailing a download link to recipients.

        Args:
            emails: Recipient email addresses.
            subject: Email subject (defaults server-side).
            message: Body message appended to the email.
            resource: Display name of the exported resource in the email.
            **kwargs: Additional export options (``trigger_type``,
                ``run_immediately``, ``validate_only``,
                ``end_of_pipeline``, ``additional_properties``,
                ``condition``).

        Returns:
            The created export trigger record or its tracking job.

        Example::

            await view.export.to_email(emails=["analyst@example.com"], subject="Q1")

        Raises:
            MammothValidationError: If *emails* is empty.
        """
        if not emails:
            raise MammothValidationError(ERR_EMAIL_NO_RECIPIENTS)
        target: dict[str, Any] = {_K.EMAILS: emails}
        if subject:
            target[_K.SUBJECT] = subject
        if message:
            target[_K.MESSAGE] = message
        if resource:
            target[_K.RESOURCE] = resource
        return await self._create_export(HandlerType.EMAIL, target, **kwargs)

    async def to_mssql(
        self,
        host: str,
        port: int,
        database: str,
        table: str,
        username: str,
        password: str,
        **kwargs: Any,
    ) -> ExportResult:
        """Export to a Microsoft SQL Server database.

        Args:
            host: Database host.
            port: Database port (SQL Server default is 1433).
            database: Database name.
            table: Target table name.
            username: Database username.
            password: Database password.
            **kwargs: Additional export options (``trigger_type``,
                ``run_immediately``, ``validate_only``,
                ``end_of_pipeline``, ``additional_properties``,
                ``condition``).

        Returns:
            The created export trigger record or its tracking job.
        """
        return await self._create_export(
            HandlerType.MSSQL,
            {
                _K.HOST: host,
                _K.PORT: port,
                _K.DATABASE: database,
                _K.TABLE: table,
                _K.USERNAME: username,
                _K.PASSWORD: password,
            },
            **kwargs,
        )

    async def to_redshift(
        self,
        host: str,
        port: int,
        database: str,
        table: str,
        username: str,
        password: str,
        **kwargs: Any,
    ) -> ExportResult:
        """Export to an Amazon Redshift cluster.

        Data is staged through a Mammoth-managed S3 bucket and then
        ``COPY``-ed into the target table.

        Args:
            host: Cluster endpoint host.
            port: Cluster port (Redshift default is 5439).
            database: Database name.
            table: Target table name.
            username: Database username.
            password: Database password.
            **kwargs: Additional export options (``trigger_type``,
                ``run_immediately``, ``validate_only``,
                ``end_of_pipeline``, ``additional_properties``,
                ``condition``).

        Returns:
            The created export trigger record or its tracking job.
        """
        return await self._create_export(
            HandlerType.REDSHIFT,
            {
                _K.HOST: host,
                _K.PORT: port,
                _K.DATABASE: database,
                _K.TABLE: table,
                _K.USERNAME: username,
                _K.PASSWORD: password,
            },
            **kwargs,
        )

    async def to_bigquery(
        self,
        selected_profile: dict[str, Any],
        selected_identity: dict[str, Any],
        table: str,
        export_type: BigQueryExportType = BigQueryExportType.REPLACE,
        upsert_keys: list[dict[str, Any]] | None = None,
        partition: dict[str, Any] | None = None,
        **kwargs: Any,
    ) -> ExportResult:
        """Export to Google BigQuery.

        Uses an existing Mammoth BigQuery integration; *selected_profile*
        and *selected_identity* are obtained from that integration rather
        than passed as raw credentials here.

        Args:
            selected_profile: Project/dataset selection, shaped as
                ``{"name": "<dataset>", "value": [[project_id, dataset_id]]}``.
            selected_identity: Service-account identity config, shaped as
                ``{"identity_config": {...}, "host": "<sa-email>"}``.
            table: Destination table name.
            export_type: Write mode (REPLACE, COMBINE, or UPSERT).
            upsert_keys: Required when *export_type* is UPSERT — a list of
                ``{"column": {"display_name": "<col>"}}`` dicts.
            partition: Optional partitioning spec. For datetime partitioning,
                ``{"FIELD": str, "GRANULARITY": "DAY"|"MONTH"|"YEAR"}``; for
                integer-range partitioning, ``{"FIELD": str, "START": int,
                "END": int, "INTERVAL": int}``.
            **kwargs: Additional export options (``trigger_type``,
                ``run_immediately``, ``validate_only``,
                ``end_of_pipeline``, ``additional_properties``,
                ``condition``).

        Returns:
            The created export trigger record or its tracking job.

        Raises:
            MammothValidationError: If *export_type* is UPSERT but no
                *upsert_keys* are given.
        """
        if export_type is BigQueryExportType.UPSERT and not upsert_keys:
            raise MammothValidationError(ERR_BIGQUERY_UPSERT_KEYS)
        target: dict[str, Any] = {
            _K.SELECTED_PROFILE: selected_profile,
            _K.SELECTED_IDENTITY: selected_identity,
            _K.TABLE: table,
            _K.EXPORT_TYPE: export_type.value,
        }
        if upsert_keys is not None:
            target[_K.UPSERT_KEYS] = upsert_keys
        if partition is not None:
            target[_K.PARTITION] = partition
        return await self._create_export(HandlerType.BIGQUERY, target, **kwargs)

    async def to_elasticsearch(
        self,
        host: str,
        username: str,
        password: str,
        index: str,
        port: int = 9243,
        connection: str = "https",
        chunksize: int = 200,
        **kwargs: Any,
    ) -> ExportResult:
        """Export to an Elasticsearch index.

        Args:
            host: Elasticsearch host.
            username: Auth username.
            password: Auth password.
            index: Destination index name.
            port: Port (default 9243).
            connection: Protocol, ``"http"`` or ``"https"`` (default).
            chunksize: Bulk-insert batch size (default 200).
            **kwargs: Additional export options (``trigger_type``,
                ``run_immediately``, ``validate_only``,
                ``end_of_pipeline``, ``additional_properties``,
                ``condition``).

        Returns:
            The created export trigger record or its tracking job.
        """
        return await self._create_export(
            HandlerType.ELASTICSEARCH,
            {
                _K.HOST: host,
                _K.PORT: port,
                _K.USERNAME: username,
                _K.PASSWORD: password,
                _K.INDEX: index,
                _K.CONNECTION: connection,
                _K.CHUNKSIZE: chunksize,
            },
            **kwargs,
        )

    async def to_azure_blob(
        self,
        storage_account_name: str,
        tenant_id: str,
        client_id: str,
        client_secret: str,
        container_name: str,
        folder_path: str = "",
        file_name: str = "",
        **kwargs: Any,
    ) -> ExportResult:
        """Export to Azure Blob Storage.

        Args:
            storage_account_name: Azure storage account name.
            tenant_id: Azure AD tenant id.
            client_id: App registration client id.
            client_secret: App registration client secret.
            container_name: Target blob container.
            folder_path: Optional subfolder within the container.
            file_name: Optional output filename (no slashes).
            **kwargs: Additional export options (``trigger_type``,
                ``run_immediately``, ``validate_only``,
                ``end_of_pipeline``, ``additional_properties``,
                ``condition``).

        Returns:
            The created export trigger record or its tracking job.
        """
        target: dict[str, Any] = {
            _K.STORAGE_ACCOUNT_NAME: storage_account_name,
            _K.TENANT_ID: tenant_id,
            _K.CLIENT_ID: client_id,
            _K.CLIENT_SECRET: client_secret,
            _K.CONTAINER_NAME: container_name,
        }
        if folder_path:
            target[_K.FOLDER_PATH] = folder_path
        if file_name:
            target[_K.FILE_NAME] = file_name
        return await self._create_export(HandlerType.AZURE_BLOB, target, **kwargs)

    async def to_sharepoint(
        self,
        tenant_id: str,
        client_id: str,
        client_secret: str,
        site_url: str,
        document_library: str = "Documents",
        folder_path: str = "",
        file_name: str = "",
        **kwargs: Any,
    ) -> ExportResult:
        """Export to a SharePoint document library.

        Args:
            tenant_id: Azure AD tenant id.
            client_id: App registration client id.
            client_secret: App registration client secret.
            site_url: Full or partial SharePoint site URL.
            document_library: Target library (default ``"Documents"``).
            folder_path: Optional subfolder path within the library.
            file_name: Optional output filename.
            **kwargs: Additional export options (``trigger_type``,
                ``run_immediately``, ``validate_only``,
                ``end_of_pipeline``, ``additional_properties``,
                ``condition``).

        Returns:
            The created export trigger record or its tracking job.
        """
        target: dict[str, Any] = {
            _K.TENANT_ID: tenant_id,
            _K.CLIENT_ID: client_id,
            _K.CLIENT_SECRET: client_secret,
            _K.SITE_URL: site_url,
            _K.DOCUMENT_LIBRARY: document_library,
        }
        if folder_path:
            target[_K.FOLDER_PATH] = folder_path
        if file_name:
            target[_K.FILE_NAME] = file_name
        return await self._create_export(HandlerType.SHAREPOINT, target, **kwargs)

    async def to_onedrive(
        self,
        tenant_id: str,
        client_id: str,
        client_secret: str,
        user_id: str,
        folder_path: str = "",
        file_name: str = "",
        **kwargs: Any,
    ) -> ExportResult:
        """Export to a user's OneDrive.

        Args:
            tenant_id: Azure AD tenant id.
            client_id: App registration client id.
            client_secret: App registration client secret.
            user_id: Azure AD user object id or UPN whose drive is targeted.
            folder_path: Optional subfolder path.
            file_name: Optional output filename.
            **kwargs: Additional export options (``trigger_type``,
                ``run_immediately``, ``validate_only``,
                ``end_of_pipeline``, ``additional_properties``,
                ``condition``).

        Returns:
            The created export trigger record or its tracking job.
        """
        target: dict[str, Any] = {
            _K.TENANT_ID: tenant_id,
            _K.CLIENT_ID: client_id,
            _K.CLIENT_SECRET: client_secret,
            _K.USER_ID: user_id,
        }
        if folder_path:
            target[_K.FOLDER_PATH] = folder_path
        if file_name:
            target[_K.FILE_NAME] = file_name
        return await self._create_export(HandlerType.ONEDRIVE, target, **kwargs)

    async def to_tableau(
        self,
        server_url: str,
        token_name: str,
        token_secret: str,
        site_name: str = "",
        project_name: str = "Default",
        datasource_name: str = "mammoth_export",
        ca_bundle_path: str = "",
        **kwargs: Any,
    ) -> ExportResult:
        """Publish this view as a Tableau Server datasource.

        Authenticates with a Tableau Personal Access Token (PAT).

        Args:
            server_url: Tableau Server base URL.
            token_name: PAT name.
            token_secret: PAT secret.
            site_name: Tableau site; empty string targets the default site.
            project_name: Destination project (default ``"Default"``).
            datasource_name: Published datasource name
                (default ``"mammoth_export"``).
            ca_bundle_path: Optional CA bundle path for self-signed TLS.
            **kwargs: Additional export options (``trigger_type``,
                ``run_immediately``, ``validate_only``,
                ``end_of_pipeline``, ``additional_properties``,
                ``condition``).

        Returns:
            The created export trigger record or its tracking job.
        """
        target: dict[str, Any] = {
            _K.SERVER_URL: server_url,
            _K.TOKEN_NAME: token_name,
            _K.TOKEN_SECRET: token_secret,
            _K.SITE_NAME: site_name,
            _K.PROJECT_NAME: project_name,
            _K.DATASOURCE_NAME: datasource_name,
        }
        if ca_bundle_path:
            target[_K.CA_BUNDLE_PATH] = ca_bundle_path
        return await self._create_export(HandlerType.TABLEAU_SERVER, target, **kwargs)

    async def to_powerbi(
        self,
        username: str,
        password: str,
        client_id: str,
        dataset: str,
        table: str,
        **kwargs: Any,
    ) -> ExportResult:
        """Push this view into a Power BI dataset table.

        Args:
            username: Power BI account username.
            password: Power BI account password.
            client_id: Azure AD application (client) id.
            dataset: Target Power BI dataset name.
            table: Target table within the dataset.
            **kwargs: Additional export options (``trigger_type``,
                ``run_immediately``, ``validate_only``,
                ``end_of_pipeline``, ``additional_properties``,
                ``condition``).

        Returns:
            The created export trigger record or its tracking job.
        """
        return await self._create_export(
            HandlerType.POWERBI,
            {
                _K.USERNAME: username,
                _K.PASSWORD: password,
                # Backend reads the camelCase key (powerbi.py:82,140).
                _K.CLIENT_ID_CAMEL: client_id,
                _K.DATASET: dataset,
                _K.TABLE: table,
            },
            **kwargs,
        )

    async def to_rest_api(
        self,
        base_url: str,
        endpoint_path: str,
        auth_type: RestAuthType = RestAuthType.NONE,
        http_method: HttpMethod = HttpMethod.POST,
        wrap_path: str = "records",
        batch_size: int = 1000,
        timeout_seconds: int = 30,
        ssl_verify: bool = True,
        auth: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        query_params: dict[str, str] | None = None,
        extra_body_fields: dict[str, Any] | None = None,
        **kwargs: Any,
    ) -> ExportResult:
        """Export rows to a generic REST API endpoint.

        Rows are batched and POSTed (or PUT/PATCHed) to
        ``base_url + endpoint_path``.

        Args:
            base_url: API base URL (http/https).
            endpoint_path: Path appended to *base_url*, e.g. ``"/v1/records"``.
            auth_type: Authentication scheme (:class:`RestAuthType`); defaults to
                ``RestAuthType.NONE``.
            http_method: Request verb (:class:`HttpMethod`); defaults to
                ``HttpMethod.POST``.
            wrap_path: Dot-path under which records are nested in the body
                (default ``"records"``).
            batch_size: Records per request (default 1000, 1-10000).
            timeout_seconds: Per-request timeout, 5-300s (default 30).
            ssl_verify: Verify TLS certificates (default True).
            auth: Auth-type-specific secrets, merged flat into the request.
                ``api_key``: ``{"key_name", "key_value", "key_location"}``.
                ``bearer``: ``{"token"}``. ``basic``: ``{"username", "password"}``.
                ``oauth2_authorization_code``: ``{"token_url", "client_id",
                "client_secret", "refresh_token", ...}``.
            headers: Static headers sent on every request.
            query_params: URL query params appended to every request.
            extra_body_fields: Static fields merged alongside records in body.
            **kwargs: Additional export options (``trigger_type``,
                ``run_immediately``, ``validate_only``,
                ``end_of_pipeline``, ``additional_properties``,
                ``condition``).

        Returns:
            The created export trigger record or its tracking job.

        Raises:
            MammothValidationError: If *batch_size* or *timeout_seconds* is
                outside the accepted range.
        """
        if not _REST_BATCH_SIZE_MIN <= batch_size <= _REST_BATCH_SIZE_MAX:
            raise MammothValidationError(ERR_REST_BATCH_SIZE.format(value=batch_size))
        if not _REST_TIMEOUT_MIN <= timeout_seconds <= _REST_TIMEOUT_MAX:
            raise MammothValidationError(ERR_REST_TIMEOUT.format(value=timeout_seconds))
        target: dict[str, Any] = {
            _K.BASE_URL: base_url,
            _K.ENDPOINT_PATH: endpoint_path,
            _K.AUTH_TYPE: auth_type.value,
            _K.HTTP_METHOD: http_method.value,
            _K.WRAP_PATH: wrap_path,
            _K.BATCH_SIZE: batch_size,
            _K.TIMEOUT_SECONDS: timeout_seconds,
            _K.SSL_VERIFY: ssl_verify,
        }
        if auth:
            target.update(auth)
        if headers is not None:
            target[_K.DEFAULT_HEADERS] = headers
        if query_params is not None:
            target[_K.QUERY_PARAMS] = query_params
        if extra_body_fields is not None:
            target[_K.EXTRA_BODY_FIELDS] = extra_body_fields
        return await self._create_export(HandlerType.GENERIC_REST_API_EXPORT, target, **kwargs)

    async def publish_to_db(
        self, table: str, odbc_type: OdbcType = OdbcType.POSTGRES
    ) -> dict[str, Any]:
        """Publish this view to a Mammoth-managed database for dashboards.

        Unlike the other export helpers, publish-to-db uses
        Mammoth-managed connection credentials (configured once per
        workspace) — you only name the target *table* and connection type.
        It posts to the dedicated ``publish-to-db`` endpoint, not the
        pipeline-exports endpoint.

        Args:
            table: Destination table name.
            odbc_type: Managed connection type (postgres or bigquery).

        Returns:
            Dict with the tracking ``job_id`` for the publish job.

        Example::

            await view.export.publish_to_db(table="sales_dashboard")
        """
        ws = self._client.workspace_id
        proj = getattr(self._client, "project_id", None)
        if proj is None:
            raise ValueError("project_id must be set on the client using client.set_project_id()")

        return await self._client._request_json(
            "POST",
            f"/workspaces/{ws}/projects/{proj}/datasets/{self._view.dataset_id}"
            f"/dataviews/{self._view.id}/publish-to-db",
            json={_K.ODBC_TYPE: odbc_type.value, "target_properties": {_K.TABLE: table}},
        )

    async def list(self) -> _list[dict[str, Any]]:
        """List all exports configured for this dataview.

        Returns:
            List of export dicts, each with ``id``, ``handler_type``,
            ``target_properties``, etc.

        Example::

            exports = await view.export.list()
            for exp in exports:
                print(f"{exp['id']}: {exp['handler_type']}")
        """
        result = await self._client.exports.list(
            dataview_id=self._view.id, dataset_id=self._view.dataset_id
        )
        if hasattr(result, "exports"):
            return result.exports
        return result.get("exports", []) if isinstance(result, dict) else []

    async def delete(self, export_id: int) -> dict[str, Any]:
        """Delete an export configuration.

        Args:
            export_id: ID of the export to delete (from ``list()``).

        Returns:
            Deletion confirmation dict.

        Example::

            exports = await view.export.list()
            await view.export.delete(exports[0]["id"])
        """
        ws = self._client.workspace_id
        proj = getattr(self._client, "project_id", None)
        if proj is None:
            raise ValueError("project_id must be set on the client using client.set_project_id()")

        return await self._client._request_json(
            "DELETE",
            f"/workspaces/{ws}/projects/{proj}/datasets/{self._view.dataset_id}"
            f"/dataviews/{self._view.id}/pipeline/exports/{export_id}",
        )
