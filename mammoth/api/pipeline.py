"""
Pipeline tasks HTTP client for managing dataview transformations.

Internal module used by the View object to manage transformation pipeline tasks.
Not intended for direct use — use client.views.get(id) to get a View object instead.
"""

from __future__ import annotations

import asyncio
import copy
import json
import logging
import time
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, Protocol
from urllib.parse import parse_qs, quote, urlparse

from ..exceptions import (
    MammothAPIError,
    MammothPaginationError,
    MammothPipelineTimeoutError,
    MammothTransformError,
    MammothValidationError,
)
from ._pagination import collect_offset_pages

_list = list  # Alias to avoid shadowing by method name

if TYPE_CHECKING:
    from ..client import MammothClient

logger = logging.getLogger(__name__)


def strip_read_only_task_keys(task_spec: Any) -> Any:
    """Drop the server-written keys from a task spec, or from each spec of a list.

    Args:
        task_spec: A task spec dict, a list of them, or anything else (returned as is).

    Returns:
        A copy without the keys in ``READ_ONLY_TASK_KEYS``; other values are untouched.
    """
    if isinstance(task_spec, list):
        return [strip_read_only_task_keys(item) for item in task_spec]
    if isinstance(task_spec, dict):
        return {k: v for k, v in task_spec.items() if k not in READ_ONLY_TASK_KEYS}
    return task_spec


def _task_params_rejection(error: MammothAPIError, task_spec: Any) -> MammothAPIError:
    """Name the keys sent when the server refuses params with its type message.

    Args:
        error: The API error the server returned.
        task_spec: The params that were sent.

    Returns:
        An error that names the keys sent, or ``error`` when it is not that refusal.
    """
    if not isinstance(task_spec, dict) or _TYPE_REFUSAL not in f"{error} {error.response_body}":
        return error
    keys = sorted(set(task_spec) - _TASK_ENVELOPE_KEYS)
    note = ERR_TASK_PARAMS_REJECTED.format(
        envelope=", ".join(sorted(_TASK_ENVELOPE_KEYS - {"task_key"})), keys=keys
    )
    message = f"{error} {note}"
    # A copy keeps the class and every attribute the request layer set
    # (operation_state, phase, job_handle, retry_after, ...); only the text changes.
    rejection = copy.copy(error)
    rejection.message = message
    rejection.args = (message,)
    # ``rejection_note`` lets a caller that rebuilds the text from the response body
    # (the CLI) still name the keys.
    rejection.details = {**error.details, "rejection_note": note, "rejected_task_keys": keys}
    return rejection


class DataviewDatasetStore(Protocol):
    """Where a client keeps dataview -> dataset resolutions between processes.

    A dataview belongs to one dataset for its whole life, so the answer to "which
    dataset holds dataview N" can outlive the client that asked. A caller (the CLI)
    sets ``client.dataview_dataset_store`` to an object with these three methods;
    the SDK reads it before asking the API and writes each answer it learns. Every
    method may raise: the SDK treats a failing store as an empty one.
    """

    def get(self, workspace_id: int, project_id: int, dataview_id: int) -> int | None:
        """The remembered dataset id, or None."""

    def put(self, workspace_id: int, project_id: int, dataview_id: int, dataset_id: int) -> None:
        """Remember a resolution the API just confirmed."""

    def drop(self, workspace_id: int, project_id: int, dataview_id: int) -> None:
        """Forget a resolution the server contradicted."""


PIPELINE_TERMINAL_STATES = frozenset({"ready", "runtime_error", "ref_error"})
# States emitted while a pipeline is settling after a mutation.  Keep this
# allow-list deliberately small: an unrecognised value is not evidence that a
# submit is safe to replay.
PIPELINE_RUNNING_STATES = frozenset({"modifying", "modified", "running"})

ERR_FROM_SEQUENCE_NON_NEGATIVE = "`from_sequence` must be >= 0, got {0}."
ERR_DATAVIEW_ID_POSITIVE = "`dataview_id` must be a positive integer, got {0}."
ERR_TRIGGER_ID_POSITIVE = "`trigger_id` must be a positive integer, got {0}."
ERR_TASK_ID_POSITIVE = "`task_id` must be a positive integer, got {0}."
ERR_SPLIT_COLUMN = "`internal_name` must be a non-empty column name."
ERR_SAMPLE_SIZE_RANGE = "`sample_size` must be an integer from 1 through 500, got {0!r}."
PREVIEW_SAMPLE_SIZE_MAX = 500


def _with_dataview_id(spec: Any, dataview_id: int) -> Any:
    """``spec`` with ``DATAVIEW_ID`` set when the caller left it out (as ``add_task`` does)."""
    if isinstance(spec, dict) and "DATAVIEW_ID" not in spec:
        return {"DATAVIEW_ID": dataview_id, **spec}
    return spec


# Keys the server writes into a task's params; ``list_tasks`` returns them, and an
# older server counts each as a second transform param and refuses the edit. They are
# dropped before any task spec is sent, so a read -> edit -> write round-trips. The
# names are mvc-service ``CommonConstants/CommonConstants/dba_const.py``
# ``KEYWORDS.EXECUTION_TIMESTAMP`` (line 10) and ``KEYWORDS.TASK_NAMESPACE`` (line 37).
READ_ONLY_TASK_KEYS = frozenset({"EXECUTION_TIMESTAMP", "TASK_NAMESPACE"})
# Keys a task spec may carry beside its one transform key. Mirrors mvc-service
# ``apiv2/apiv2/dataview_pipeline/tasks/schema.py``: ``ADD_TASK_SPEC_KEYS`` (line 108) plus
# the ``ignored_keys`` set in ``AddTaskSpec.ensure_task_param`` (line 129). Also mirrored
# from there: the "must be of type" message (``tasks/schema.py:320``, built in
# ``dataview_pipeline/schema.py:375``), which ``_task_params_rejection`` matches because
# the server sends no error code for it. A change on the server is not noticed here.
_TASK_ENVELOPE_KEYS = frozenset(
    {
        "DATAVIEW_ID",
        "SEQUENCE_NUMBER",
        "ORDER_BY",
        "ORDER",
        "CONDITION",
        "VERSION",
        "PRESET",
        "PARAMETER_BINDINGS",
        "SNIPPET_BINDINGS",
        "skip_validation",
        "SUMMARY",
        "task_key",
        "TASK_KEY",
        "IGNORE_COLUMNS",
        "USE_COLUMNS",
    }
)
# The server sends the refusal in the response body (``extra[].message``); the error's own
# text is only "API request failed: Validation error".
_TYPE_REFUSAL = "must be of type"
ERR_TASK_PARAMS_REJECTED = (
    "The task params were rejected. A task spec holds exactly one transform key beside "
    "{envelope}; keys sent beyond those: {keys}."
)
ERR_JOB_ID_POSITIVE = "`job_id` must be a positive integer, got {0!r}."

# Pipeline-item keys used to resolve the latest task sequence. Reads (data,
# metadata) are scoped to a sequence: sequence 0 is the original dataset, and
# each task adds one. Columns produced by a task exist only at that task's
# sequence and later, so reads must target the latest to see them.
_ITEMS_KEY = "items"
_ITEM_TYPE_KEY = "item_type"
_ITEM_TYPE_TASK = "task"
_ITEM_SEQUENCE_KEY = "sequence"
_ITEM_STATUS_KEY = "status"
_ITEM_STATUS_DELETED = "deleted"
_ITEM_STATUS_SUSPENDED = "suspended"
_ITEM_STATUS_SUSPENDING = "suspending"
# Tasks the server does not count toward a view's valid sequence range, which
# is [0, last ACTIVE task] (``Task.get_latest_sequence`` excludes these).
_ITEM_STATUSES_INACTIVE = frozenset(
    {_ITEM_STATUS_DELETED, _ITEM_STATUS_SUSPENDED, _ITEM_STATUS_SUSPENDING}
)
_ITEMS_FIELDS_STANDARD = "__standard"

# OpenAPI `dataview_pipeline_consts_PipelineDraftMode` enum values (pinned in
# `mammoth-cli/spec/openapi/openapi.json`) for which the dataview IS in draft.
# "clean" = draft with no unsaved changes yet; "dirty" = unsaved changes
# pending. "off" (or the field being null/absent) means NOT in draft.
DRAFT_MODE_CLEAN = "clean"
DRAFT_MODE_DIRTY = "dirty"
DRAFT_MODE_ACTIVE_VALUES = frozenset({DRAFT_MODE_CLEAN, DRAFT_MODE_DIRTY})


#: Pipeline waits back off from ``poll_interval`` by this factor up to the maximum.
PIPELINE_POLL_GROWTH = 1.5
PIPELINE_POLL_MAX_SECONDS = 15.0


class PipelineAPI:
    """Low-level HTTP client for pipeline task endpoints.

    Used internally by View objects. Access via client.pipeline.
    """

    def __init__(self, client: MammothClient) -> None:
        self._client = client
        # Cache dataview -> dataset resolutions. A dataview belongs to exactly
        # one dataset for its lifetime, so the mapping is stable and safe to
        # memoize per client (it saves the resolving request on every reuse).
        # Keyed by (workspace_id, project_id, dataview_id) so a client that
        # switches project or workspace never returns a stale dataset.
        self._dataview_dataset_cache: dict[tuple[int, int, int], int] = {}
        # Resolutions this client took from ``client.dataview_dataset_store`` rather than
        # from the API; the ones a 404 may prove stale (see ``forget_dataview_dataset``).
        self._stored_resolutions: set[tuple[int, int, int]] = set()

    async def _resolve_ids(
        self, dataview_id: int, dataset_id: int | None = None
    ) -> tuple[int, int, int, int]:
        """Resolve workspace, project, dataset IDs for a dataview.

        Args:
            dataview_id: ID of the target dataview.
            dataset_id: Dataset ID if known (avoids lookup).

        Returns:
            Tuple of (workspace_id, project_id, dataset_id, dataview_id).
        """
        workspace_id = self._client.workspace_id
        project_id = getattr(self._client, "project_id", None)
        if project_id is None:
            raise ValueError("project_id must be set on the client using client.set_project_id()")

        if dataset_id is None:
            dataset_id = await self._find_dataset_for_dataview(dataview_id)

        return workspace_id, project_id, dataset_id, dataview_id

    async def find_dataset_for_dataview(
        self, dataview_id: int, dataset_id: int | None = None
    ) -> int:
        """Public typed resolver: find the dataset that contains a dataview.

        This is the supported public seam for dataview-to-dataset resolution.
        Callers must not reach into the private ``_find_dataset_for_dataview``
        helper across sub-clients.

        Args:
            dataview_id: ID of the dataview to resolve.
            dataset_id: Known parent dataset ID. This is an identity hint,
                not a request to search: it is returned as-is so callers do
                not probe unrelated datasets.

        Returns:
            The dataset_id that contains this dataview.
        """
        if dataset_id is not None:
            return dataset_id
        return await self._find_dataset_for_dataview(dataview_id)

    async def _find_dataset_for_dataview(self, dataview_id: int) -> int:
        """Find which dataset contains the specified dataview.

        One ``GET .../resources/dataview/{id}`` answers it: the row carries a
        ``dataset`` reference ``{id, name}`` for its parent, so the cost is a
        single request however many datasets the project holds.

        Args:
            dataview_id: ID of the dataview to search for.

        Returns:
            The dataset_id that contains this dataview.

        Raises:
            ValueError: If the dataview does not exist in the project.
            MammothAPIError: On any other failure, or when the route answers
                without a parent dataset reference.
        """
        workspace_id = self._client.workspace_id
        project_id = getattr(self._client, "project_id", None)
        if project_id is None:
            raise ValueError("project_id must be set on the client using client.set_project_id()")

        cache_key = (workspace_id, project_id, dataview_id)
        cached = self._dataview_dataset_cache.get(cache_key)
        if cached is not None:
            return cached
        stored = self._stored_dataset(cache_key)
        if stored is not None:
            self._dataview_dataset_cache[cache_key] = stored
            self._stored_resolutions.add(cache_key)
            return stored

        try:
            body = await self._client.browse.resource_get(
                "dataview", dataview_id, project_id=project_id
            )
        except MammothAPIError as exc:
            if exc.status_code == 404:
                raise ValueError(
                    f"Dataview {dataview_id} not found in any dataset in project {project_id}"
                ) from exc
            raise
        resource = body.get("resource") if isinstance(body, dict) else None
        dataset = resource.get("dataset") if isinstance(resource, dict) else None
        dataset_id = dataset.get("id") if isinstance(dataset, dict) else None
        if not isinstance(dataset_id, int):
            raise MammothAPIError(
                f"Dataview {dataview_id} came back without a parent dataset reference.",
                details={"dataview_id": dataview_id, "project_id": project_id},
            )
        self._dataview_dataset_cache[cache_key] = dataset_id
        store = self._store()
        if store is not None:
            try:
                store.put(*cache_key, dataset_id)
            except Exception:  # noqa: BLE001 -- a store that fails is an empty store
                logger.debug("dataview_dataset_store.put failed", exc_info=True)
        return dataset_id

    def _store(self) -> DataviewDatasetStore | None:
        store: DataviewDatasetStore | None = getattr(self._client, "dataview_dataset_store", None)
        return store

    def _stored_dataset(self, cache_key: tuple[int, int, int]) -> int | None:
        store = self._store()
        if store is None:
            return None
        try:
            found = store.get(*cache_key)
        except Exception:  # noqa: BLE001 -- a store that fails is an empty store
            logger.debug("dataview_dataset_store.get failed", exc_info=True)
            return None
        if isinstance(found, int) and not isinstance(found, bool) and found > 0:
            return found
        return None

    def stored_dataview_resolutions(self) -> frozenset[int]:
        """Dataview ids whose dataset this client took from the store, not from the API."""
        return frozenset(key[2] for key in self._stored_resolutions)

    def forget_dataview_dataset(self, dataview_id: int) -> None:
        """Drop a dataview's remembered dataset here and in the store.

        For a caller that saw the server contradict the answer (a 404 on a request
        addressed with it): the next resolution asks the API again.
        """
        store = self._store()
        for key in [key for key in self._dataview_dataset_cache if key[2] == dataview_id]:
            self._dataview_dataset_cache.pop(key, None)
            self._stored_resolutions.discard(key)
            if store is not None:
                try:
                    store.drop(*key)
                except Exception:  # noqa: BLE001 -- a store that fails is an empty store
                    logger.debug("dataview_dataset_store.drop failed", exc_info=True)

    def _base_url(self, ws_id: int, proj_id: int, ds_id: int, dv_id: int) -> str:
        return f"/workspaces/{ws_id}/projects/{proj_id}/datasets/{ds_id}/dataviews/{dv_id}/pipeline"

    def _dv_url(self, ws_id: int, proj_id: int, ds_id: int, dv_id: int) -> str:
        return f"/workspaces/{ws_id}/projects/{proj_id}/datasets/{ds_id}/dataviews/{dv_id}"

    async def get_pipeline(self, dataview_id: int, dataset_id: int | None = None) -> dict[str, Any]:
        """Get pipeline state for a dataview.

        Args:
            dataview_id: ID of the dataview.
            dataset_id: Dataset ID (auto-detected if not provided).

        Returns:
            Pipeline state dict.
        """
        ws, proj, ds, dv = await self._resolve_ids(dataview_id, dataset_id)
        return await self._client._request_json("GET", self._base_url(ws, proj, ds, dv))

    async def list_tasks(self, dataview_id: int, dataset_id: int | None = None) -> dict[str, Any]:
        """List all pipeline tasks for a dataview.

        Requests ``__full`` fields: the server's default (``__standard``)
        omits ``transform_status`` and ``reference_errors``, so a task that
        failed at run time (a GEN_AI step hitting a workspace AI quota, for
        example) is otherwise invisible -- the pipeline still reads ready.

        Args:
            dataview_id: ID of the dataview.
            dataset_id: Dataset ID (auto-detected if not provided).

        Returns:
            Dict with tasks list.
        """
        ws, proj, ds, dv = await self._resolve_ids(dataview_id, dataset_id)
        return await self._client._request_json(
            "GET", f"{self._base_url(ws, proj, ds, dv)}/tasks", params={"fields": "__full"}
        )

    async def add_task(
        self,
        dataview_id: int,
        task_spec: dict[str, Any] | list[dict[str, Any]],
        dataset_id: int | None = None,
    ) -> dict[str, Any]:
        """Add a new transformation task, or a list of them, to the pipeline.

        A list is sent as one request: the server adds every task with auto-run
        paused and runs the pipeline once, after the last.

        Args:
            dataview_id: ID of the dataview.
            task_spec: Task specification dict (varies by task type), or a list of them.
            dataset_id: Dataset ID (auto-detected if not provided).

        Returns:
            Dict with created task info or job info.
        """
        ws, proj, ds, dv = await self._resolve_ids(dataview_id, dataset_id)
        task_spec = strip_read_only_task_keys(task_spec)
        payload: dict[str, Any] | list[dict[str, Any]] = (
            [{"DATAVIEW_ID": dv, **spec} for spec in task_spec]
            if isinstance(task_spec, list)
            else {"DATAVIEW_ID": dv, **task_spec}
        )
        response = await self._client._request_json(
            "POST", f"{self._base_url(ws, proj, ds, dv)}/tasks", json=payload
        )
        return await self._client._wait_if_job(response)

    async def get_task(
        self, dataview_id: int, task_id: int, dataset_id: int | None = None
    ) -> dict[str, Any]:
        """Get a specific pipeline task.

        Requests ``__full`` fields; see :meth:`list_tasks` for why.

        Args:
            dataview_id: ID of the dataview.
            task_id: ID of the task.
            dataset_id: Dataset ID (auto-detected if not provided).

        Returns:
            Task details dict.
        """
        ws, proj, ds, dv = await self._resolve_ids(dataview_id, dataset_id)
        return await self._client._request_json(
            "GET",
            f"{self._base_url(ws, proj, ds, dv)}/tasks/{task_id}",
            params={"fields": "__full"},
        )

    async def update_task(
        self,
        dataview_id: int,
        task_id: int,
        task_spec: dict[str, Any] | None = None,
        dataset_id: int | None = None,
        patches: list[dict[str, Any]] | None = None,
        skip_validation: bool | None = None,
    ) -> dict[str, Any]:
        """Update an existing pipeline task.

        The route takes ``{"patches": [{"op", "path", "value"}]}`` with ``op``
        ``replace`` or ``command`` and ``path`` one of ``params``,
        ``display_info``, ``suspend``, ``restore``, ``discard``. ``task_spec``
        is the shortcut for ``[{"op": "replace", "path": "params", "value":
        task_spec}]``.

        Args:
            dataview_id: ID of the dataview.
            task_id: ID of the task to update.
            task_spec: New task params (replaces the ``params`` path).
            dataset_id: Exact parent dataset id.
            patches: Explicit patch operations, used instead of ``task_spec``.
            skip_validation: Forwarded as the ``skip_validation`` query flag.

        Returns:
            Updated task dict.
        """
        ws, proj, ds, dv = await self._resolve_ids(dataview_id, dataset_id)
        operations = [
            (
                {
                    **patch,
                    "value": _with_dataview_id(strip_read_only_task_keys(patch.get("value")), dv),
                }
                if patch.get("path") == "params"
                else patch
            )
            for patch in patches or []
        ]
        if task_spec is not None:
            operations.append(
                {
                    "op": "replace",
                    "path": "params",
                    "value": _with_dataview_id(strip_read_only_task_keys(task_spec), dv),
                }
            )
        if not operations:
            raise MammothValidationError("Provide `task_spec` or `patches` to update a task.")
        params = {"skip_validation": skip_validation} if skip_validation is not None else None
        try:
            response = await self._client._request_json(
                "PATCH",
                f"{self._base_url(ws, proj, ds, dv)}/tasks/{task_id}",
                params=params,
                json={"patches": operations},
            )
        except MammothAPIError as exc:
            sent = next((op.get("value") for op in operations if op.get("path") == "params"), None)
            rejection = _task_params_rejection(exc, sent)
            if rejection is exc:
                raise
            raise rejection from exc
        return await self._client._wait_if_job(response)

    async def delete_task(
        self, dataview_id: int, task_id: int, dataset_id: int | None = None
    ) -> dict[str, Any]:
        """Delete a pipeline task.

        Args:
            dataview_id: ID of the dataview.
            task_id: ID of the task to delete.
            dataset_id: Dataset ID (auto-detected if not provided).

        Returns:
            Delete confirmation dict.
        """
        ws, proj, ds, dv = await self._resolve_ids(dataview_id, dataset_id)
        response = await self._client._request_json(
            "DELETE", f"{self._base_url(ws, proj, ds, dv)}/tasks/{task_id}"
        )
        return await self._client._wait_if_job(response)

    async def preview_task(
        self,
        dataview_id: int,
        task_spec: dict[str, Any],
        dataset_id: int | None = None,
        sample_size: int | None = None,
    ) -> dict[str, Any]:
        """Preview task results without adding to pipeline.

        Args:
            dataview_id: ID of the dataview.
            task_spec: Task specification to preview.
            dataset_id: Dataset ID (auto-detected if not provided).
            sample_size: How many rows to sample, 1 through 500; server default if
                omitted.

        Returns:
            Preview result dict with sample data.

        Raises:
            MammothValidationError: If *sample_size* is not an integer from 1 through 500.
        """
        if sample_size is not None and (
            isinstance(sample_size, bool)
            or not isinstance(sample_size, int)
            or not 1 <= sample_size <= PREVIEW_SAMPLE_SIZE_MAX
        ):
            raise MammothValidationError(ERR_SAMPLE_SIZE_RANGE.format(sample_size))
        ws, proj, ds, dv = await self._resolve_ids(dataview_id, dataset_id)
        response = await self._client._request_json(
            "POST",
            f"{self._base_url(ws, proj, ds, dv)}/task_preview",
            json=strip_read_only_task_keys(task_spec),
            params={"sample_size": sample_size} if sample_size is not None else None,
        )
        return await self._client._wait_if_job(response)

    async def preview_cancel(
        self, dataview_id: int, job_id: int, dataset_id: int | None = None
    ) -> dict[str, Any]:
        """Cancel a task preview job that newer settings of the task replaced.

        The job does not start, or its running query stops. Only the user who started the
        job can stop it.

        Args:
            dataview_id: ID of the dataview.
            job_id: ID of the preview job (a job a task preview started).
            dataset_id: Dataset ID (auto-detected if not provided).

        Returns:
            Empty dict (the server answers 204).

        Raises:
            MammothValidationError: If *job_id* is not a positive integer.
        """
        if isinstance(job_id, bool) or not isinstance(job_id, int) or job_id <= 0:
            raise MammothValidationError(ERR_JOB_ID_POSITIVE.format(job_id))
        ws, proj, ds, dv = await self._resolve_ids(dataview_id, dataset_id)
        return await self._client._request_json(
            "DELETE", f"{self._base_url(ws, proj, ds, dv)}/task_preview/{job_id}"
        )

    async def draft_mode(
        self, dataview_id: int, command: str, dataset_id: int | None = None
    ) -> dict[str, Any]:
        """Manage draft mode for a dataview pipeline.

        Args:
            dataview_id: ID of the dataview.
            command: Draft mode command ("enter", "exit", "submit", "discard").
            dataset_id: Dataset ID (auto-detected if not provided).

        Returns:
            Draft mode state dict.
        """
        if command not in {"enter", "exit", "submit", "discard"}:
            raise ValueError("command must be one of: enter, exit, submit, discard")
        ws, proj, ds, dv = await self._resolve_ids(dataview_id, dataset_id)
        response = await self._client._request_json(
            "POST",
            f"{self._dv_url(ws, proj, ds, dv)}/draft-mode",
            json={"draft_operation": command},
        )
        return await self._client._wait_if_job(response)

    async def get_draft_status(
        self, dataview_id: int, dataset_id: int | None = None
    ) -> dict[str, Any]:
        """Read server-backed draft state for a dataview pipeline.

        Draft state must be read from the server so it is consistent across
        separate processes. This reads the current pipeline and reports whether
        the dataview is in draft mode, using the server's own pipeline state
        rather than any process-local flag.

        Args:
            dataview_id: ID of the dataview.
            dataset_id: Dataset ID (auto-detected if not provided).

        Returns:
            A dict with ``dataview_id``, ``is_draft``, and the raw pipeline
            ``draft`` section when the server provides one.
        """
        pipeline = await self.get_pipeline(dataview_id, dataset_id)
        # Some API revisions wrap the pipeline resource in a top-level
        # ``pipeline`` object.  Normalize that shape once and use the same
        # resource for state and draft fields; reading state from the outer
        # envelope while reading draft mode from the nested resource makes a
        # committed draft look unknown and can replay SUBMIT.
        resource: Mapping[str, Any] = pipeline
        nested = pipeline.get("pipeline")
        if isinstance(nested, Mapping):
            resource = nested

        draft_section = resource.get("draft")
        if draft_section is None:
            draft_section = resource.get("draft_mode")
        if draft_section is None and resource is not pipeline:
            # Preserve compatibility with wrappers that keep the draft marker
            # on the envelope while nesting only the state resource.
            draft_section = pipeline.get("draft", pipeline.get("draft_mode"))

        mode: str | None = None
        if isinstance(draft_section, str):
            mode = draft_section.lower()
        elif isinstance(draft_section, dict):
            raw_mode = draft_section.get("mode", draft_section.get("status"))
            if isinstance(raw_mode, str):
                mode = raw_mode.lower()
        draft_flags = (
            resource.get("is_draft"),
            resource.get("in_draft_mode"),
            pipeline.get("is_draft"),
            pipeline.get("in_draft_mode"),
        )
        is_draft = bool(
            (mode in DRAFT_MODE_ACTIVE_VALUES)
            or (isinstance(draft_section, dict) and draft_section.get("active") is True)
            or (isinstance(draft_section, dict) and draft_section.get("is_draft") is True)
            or any(flag is True for flag in draft_flags)
        )
        raw_state = resource.get("state")
        if "state" not in resource and resource is not pipeline:
            raw_state = pipeline.get("state")
        state = raw_state.lower() if isinstance(raw_state, str) else None
        return {
            "dataview_id": dataview_id,
            "is_draft": is_draft,
            "mode": mode,
            "has_pending_changes": mode == DRAFT_MODE_DIRTY,
            "pipeline_state": state,
            "draft": draft_section,
            "pipeline": pipeline,
        }

    async def reconcile_draft_submission(
        self, dataview_id: int, dataset_id: int | None = None
    ) -> dict[str, Any]:
        """Read the server state after an interrupted draft submission.

        This performs no mutation. A caller can safely invoke it from a fresh
        process before deciding whether another SUBMIT is necessary.
        """
        status = await self.get_draft_status(dataview_id, dataset_id)
        state = status.get("pipeline_state")
        mode = status.get("mode")
        is_draft = status.get("is_draft") is True
        if state == "ready":
            if is_draft and mode == DRAFT_MODE_DIRTY:
                outcome = "pending"
            elif (is_draft and mode == DRAFT_MODE_CLEAN) or not is_draft:
                outcome = "succeeded"
            else:
                # A draft flag without a valid mode is not enough evidence to
                # replay a write.
                outcome = "unknown"
        elif state in PIPELINE_TERMINAL_STATES:
            outcome = "failed"
        elif state in PIPELINE_RUNNING_STATES:
            outcome = "running"
        else:
            # Missing, non-string, or newly introduced server states must be
            # reconciled by a caller rather than guessed into a mutation.
            outcome = "unknown"
        result = {**status, "outcome": outcome}
        if outcome == "unknown":
            result.update(
                {
                    "operation_state": "outcome_unknown",
                    "mutation_blocked": True,
                    "recovery_action": "re-read draft status before replaying SUBMIT",
                }
            )
        return result

    async def edit_pipeline(
        self,
        dataview_id: int,
        patches: _list[dict[str, Any]],
        dataset_id: int | None = None,
    ) -> dict[str, Any]:
        """PATCH pipeline with operations (auto_run, run, reset, etc.).

        Args:
            dataview_id: ID of the dataview.
            patches: List of patch operation dicts.
            dataset_id: Dataset ID (auto-detected if not provided).

        Returns:
            Updated pipeline state dict.
        """
        ws, proj, ds, dv = await self._resolve_ids(dataview_id, dataset_id)
        return await self._client._request_json(
            "PATCH", self._base_url(ws, proj, ds, dv), json={"patches": patches}
        )

    async def wait_for_pipeline(
        self,
        dataview_id: int,
        dataset_id: int | None = None,
        timeout: float | None = None,
        poll_interval: float = 0.5,
    ) -> dict[str, Any]:
        """Poll pipeline state until it reaches a terminal state.

        After any pipeline mutation (add_task, delete_task, sql_generation),
        the pipeline transitions through transient states before data is ready:
        ``modifying → modified → running → ready``.

        The awaited call returns only once the pipeline reaches a terminal state
        (``ready``, ``runtime_error``, ``ref_error``).

        Args:
            dataview_id: ID of the dataview.
            dataset_id: Dataset ID (auto-detected if not provided).
            timeout: Max wait time in seconds (default: client.pipeline_timeout).
            poll_interval: Seconds before the second poll (default: 0.5); each wait
                is then 1.5 times the last, up to 15 seconds.

        Returns:
            Final pipeline state dict.

        Raises:
            MammothTransformError: If pipeline reaches ``runtime_error`` or ``ref_error``.
            MammothPipelineTimeoutError: If timeout is exceeded (a
                ``MammothJobTimeoutError`` subclass identifying the view, not a job).
        """
        effective_timeout = (
            timeout if timeout is not None else getattr(self._client, "pipeline_timeout", 3600)
        )

        ws, proj, ds, dv = await self._resolve_ids(dataview_id, dataset_id)
        url = self._base_url(ws, proj, ds, dv)
        deadline = time.monotonic() + effective_timeout
        delay = poll_interval

        while True:
            pipeline = await self._client._request_json("GET", url)
            state = str(pipeline.get("state") or "").lower()

            if state in PIPELINE_TERMINAL_STATES:
                if state in ("runtime_error", "ref_error"):
                    detail = pipeline.get("error", state)
                    raise MammothTransformError(
                        f"Pipeline failed with state '{state}': {detail}",
                        details={"pipeline_state": state, "pipeline": pipeline},
                    )
                logger.debug("Pipeline ready for dataview %d (state=%s)", dataview_id, state)
                return pipeline

            if time.monotonic() >= deadline:
                raise MammothPipelineTimeoutError(
                    dataview_id, effective_timeout, dataset_id=ds, project_id=proj
                )

            logger.debug("Pipeline state for dataview %d: %s — waiting...", dataview_id, state)
            await asyncio.sleep(delay)
            delay = min(PIPELINE_POLL_MAX_SECONDS, delay * PIPELINE_POLL_GROWTH)

    async def command(
        self, dataview_id: int, command: str, dataset_id: int | None = None
    ) -> dict[str, Any]:
        """Execute a draft-mode command on a dataview's pipeline.

        This wraps the OpenAPI ``ExecutePipelineDraftCommand`` operation, which
        is the same ``.../draft-mode`` endpoint used by :meth:`draft_mode`.

        Args:
            dataview_id: ID of the dataview.
            command: Draft mode command ("enter", "exit", "submit", "discard").
            dataset_id: Dataset ID (auto-detected if not provided).

        Returns:
            Draft mode state dict.
        """
        return await self.draft_mode(dataview_id, command, dataset_id)

    async def items(
        self,
        dataview_id: int,
        dataset_id: int | None = None,
        fields: str | None = None,
        limit: int | None = None,
        offset: int | None = None,
        sort: str | None = None,
        sequence: int | None = None,
        status: str | None = None,
    ) -> dict[str, Any]:
        """Get pipeline items (tasks and exports, interleaved) for a dataview.

        Args:
            dataview_id: ID of the dataview.
            dataset_id: Dataset ID (auto-detected if not provided).
            fields: Fields to return (e.g., "__standard", "__full", "__min").
            limit: Maximum number of results.
            offset: Number of results to skip.
            sort: Sort specification.
            sequence: Filter to a specific pipeline task sequence number.
            status: Filter by item status.

        Returns:
            Dict with the pipeline items list.
        """
        ws, proj, ds, dv = await self._resolve_ids(dataview_id, dataset_id)
        params: dict[str, Any] = {}
        if fields is not None:
            params["fields"] = fields
        if limit is not None:
            params["limit"] = limit
        if offset is not None:
            params["offset"] = offset
        if sort is not None:
            params["sort"] = sort
        if sequence is not None:
            params["sequence"] = sequence
        if status is not None:
            params["status"] = status
        return await self._client._request_json(
            "GET", f"{self._base_url(ws, proj, ds, dv)}/items", params=params or None
        )

    async def items_all(
        self,
        dataview_id: int,
        dataset_id: int,
        fields: str | None = None,
        limit: int = 100,
        sort: str | None = None,
        sequence: int | None = None,
        status: str | None = None,
        max_pages: int = 1000,
    ) -> dict[str, Any]:
        """Read the complete bounded pipeline-item listing.

        ``items`` intentionally mirrors the CLI's single-page
        ``view.pipeline.items`` operation.  Use this method when a readback
        needs completeness: every page is requested through :meth:`items`,
        which re-resolves the same workspace/project/dataset/dataview parent,
        while the shared paginator rejects repeated pages, non-advancing
        offsets, empty pages with a continuation, and excessive page counts.
        No mutation or server-provided URL is followed directly.
        """
        if isinstance(dataview_id, bool) or not isinstance(dataview_id, int) or dataview_id <= 0:
            raise MammothValidationError("`dataview_id` must be a positive integer")
        if isinstance(dataset_id, bool) or not isinstance(dataset_id, int) or dataset_id <= 0:
            raise MammothValidationError("`dataset_id` must be a positive integer")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 100:
            raise MammothValidationError("`limit` must be an integer from 1 through 100")
        if (
            isinstance(max_pages, bool)
            or not isinstance(max_pages, int)
            or not 1 <= max_pages <= 1000
        ):
            raise MammothValidationError("`max_pages` must be an integer from 1 through 1000")
        ws, proj, ds, dv = await self._resolve_ids(dataview_id, dataset_id)
        expected_path = f"{self._base_url(ws, proj, ds, dv)}/items"

        async def fetch(offset: int) -> dict[str, Any]:
            page = await self.items(
                dataview_id=dataview_id,
                dataset_id=dataset_id,
                fields=fields,
                limit=limit,
                offset=offset,
                sort=sort,
                sequence=sequence,
                status=status,
            )
            hint = page.get("next")
            if hint:
                parsed = urlparse(str(hint))
                # The paginator uses only the offset from ``next``; still
                # require the server's hint to identify this exact parent
                # route and to carry the documented offset cursor.
                if not parsed.path.endswith(expected_path) or "offset" not in parse_qs(
                    parsed.query
                ):
                    raise MammothPaginationError(
                        "The API returned an unsupported pipeline-items continuation URL.",
                        {"next": str(hint), "expected_path": expected_path},
                    )
            return page

        return await collect_offset_pages(
            fetch,
            item_key=_ITEMS_KEY,
            limit=limit,
            max_pages=max_pages,
        )

    async def latest_task_sequence(self, dataview_id: int, dataset_id: int | None = None) -> int:
        """Return the highest active task sequence in the pipeline.

        Deleted, suspended and suspending tasks are skipped: the server rejects
        a ``sequence`` beyond the last active task (404 4DTVW005).

        Data and metadata reads are scoped to a task *sequence*. Sequence 0 is
        the original dataset; each task adds a sequence, and the columns a task
        produces exist only from its sequence onward. Reading at the latest
        sequence is therefore what surfaces every pipeline-derived column
        (math, add_column, etc.).

        Args:
            dataview_id: ID of the dataview.
            dataset_id: Dataset ID (auto-detected if not provided).

        Returns:
            The highest task sequence, or ``0`` when the view has no tasks.
        """
        page = await self.items(dataview_id, dataset_id, fields=_ITEMS_FIELDS_STANDARD)
        sequences = [
            item.get(_ITEM_SEQUENCE_KEY)
            for item in page.get(_ITEMS_KEY) or []
            if item.get(_ITEM_TYPE_KEY) == _ITEM_TYPE_TASK
            and isinstance(item.get(_ITEM_SEQUENCE_KEY), int)
            and item.get(_ITEM_STATUS_KEY) not in _ITEM_STATUSES_INACTIVE
        ]
        return max(sequences) if sequences else 0

    async def rerun(
        self,
        dataview_id: int,
        from_sequence: int | None = None,
        dataset_id: int | None = None,
    ) -> dict[str, Any]:
        """Rerun the pipeline starting from a specific task sequence.

        Useful for rerunning a stale pipeline from the step where a parameter
        is used, instead of rerunning the whole pipeline from scratch.

        Args:
            dataview_id: ID of the dataview.
            from_sequence: Task sequence number to start the rerun from (>= 0).
                If not provided, the server reruns from step 0 (the full
                pipeline).
            dataset_id: Dataset ID (auto-detected if not provided).

        Returns:
            Dict with the rerun job info.

        Raises:
            MammothValidationError: If from_sequence is negative.
        """
        if from_sequence is not None and from_sequence < 0:
            raise MammothValidationError(ERR_FROM_SEQUENCE_NON_NEGATIVE.format(from_sequence))
        ws, proj, ds, dv = await self._resolve_ids(dataview_id, dataset_id)
        body: dict[str, Any] = {}
        if from_sequence is not None:
            body["from_sequence"] = from_sequence
        response = await self._client._request_json(
            "POST", f"{self._base_url(ws, proj, ds, dv)}/rerun", json=body
        )
        return await self._client._wait_if_job(response)

    @staticmethod
    def _condition_param(condition: str | dict[str, Any] | None) -> str | None:
        """Return a step condition as the JSON text the server reads, or None."""
        if condition is None or isinstance(condition, str):
            return condition
        return json.dumps(condition)

    async def triggers_list(
        self,
        dataview_id: int,
        include_dashboards: bool | None = None,
        include_pipeline_gates: bool | None = None,
        dataset_id: int | None = None,
    ) -> dict[str, Any]:
        """List the action (export) triggers on a dataview's pipeline.

        Args:
            dataview_id: ID of the dataview (must be > 0).
            include_dashboards: Also return the dataview's dashboards.
            include_pipeline_gates: Also return the pipeline gates with the triggers.
            dataset_id: Dataset ID (auto-detected if not provided).

        Returns:
            Dict with ``triggers`` and, when asked for, ``dashboards``.

        Raises:
            MammothValidationError: If *dataview_id* is not positive.
        """
        if dataview_id <= 0:
            raise MammothValidationError(ERR_DATAVIEW_ID_POSITIVE.format(dataview_id))
        ws, proj, ds, dv = await self._resolve_ids(dataview_id, dataset_id)
        params: dict[str, Any] = {}
        if include_dashboards is not None:
            params["include_dashboards"] = include_dashboards
        if include_pipeline_gates is not None:
            params["include_pipeline_gates"] = include_pipeline_gates
        return await self._client._request_json(
            "GET",
            f"/workspaces/{ws}/projects/{proj}/datasets/{ds}/dataviews/{dv}/pipeline/triggers",
            params=params or None,
        )

    async def split_columns(
        self,
        dataview_id: int,
        sequence: int | None = None,
        condition: str | dict[str, Any] | None = None,
        dataset_id: int | None = None,
    ) -> dict[str, Any]:
        """List the columns a "One per value" step could split a view's data by.

        Each column comes with how many distinct values it has and whether a Send to
        Dataset step can make one dataset per value of it.

        Args:
            dataview_id: ID of the dataview (must be > 0).
            sequence: The pipeline step the export sits at (the latest data if left out).
            condition: The step's condition: values are counted only over rows that meet
                it. A dict is sent as JSON.
            dataset_id: Dataset ID (auto-detected if not provided).

        Returns:
            Dict with ``columns`` (``internal_name``, ``display_name``, ``type``,
            ``values``, ``fits``, ``reason``) and ``max``.

        Raises:
            MammothValidationError: If *dataview_id* is not positive.
        """
        if dataview_id <= 0:
            raise MammothValidationError(ERR_DATAVIEW_ID_POSITIVE.format(dataview_id))
        ws, proj, ds, dv = await self._resolve_ids(dataview_id, dataset_id)
        params: dict[str, Any] = {}
        if sequence is not None:
            params["sequence"] = sequence
        cond = self._condition_param(condition)
        if cond is not None:
            params["condition"] = cond
        return await self._client._request_json(
            "GET",
            f"/workspaces/{ws}/projects/{proj}/datasets/{ds}/dataviews/{dv}"
            "/pipeline/triggers/split-columns",
            params=params or None,
        )

    async def split_column_values(
        self,
        dataview_id: int,
        internal_name: str,
        sequence: int | None = None,
        condition: str | dict[str, Any] | None = None,
        dataset_id: int | None = None,
    ) -> dict[str, Any]:
        """List the values of a "One per value" column and how many rows each has.

        Args:
            dataview_id: ID of the dataview (must be > 0).
            internal_name: Internal name of the column (see :meth:`split_columns`).
            sequence: The pipeline step the export sits at (the latest data if left out).
            condition: The step's condition: values are counted only over rows that meet
                it. A dict is sent as JSON.
            dataset_id: Dataset ID (auto-detected if not provided).

        Returns:
            Dict with ``values`` (``value`` and ``rows``), most rows first.

        Raises:
            MammothValidationError: If *dataview_id* is not positive or *internal_name*
                is empty.
        """
        if dataview_id <= 0:
            raise MammothValidationError(ERR_DATAVIEW_ID_POSITIVE.format(dataview_id))
        if not internal_name:
            raise MammothValidationError(ERR_SPLIT_COLUMN)
        ws, proj, ds, dv = await self._resolve_ids(dataview_id, dataset_id)
        column = quote(internal_name, safe="")
        params: dict[str, Any] = {}
        if sequence is not None:
            params["sequence"] = sequence
        cond = self._condition_param(condition)
        if cond is not None:
            params["condition"] = cond
        return await self._client._request_json(
            "GET",
            f"/workspaces/{ws}/projects/{proj}/datasets/{ds}/dataviews/{dv}"
            f"/pipeline/triggers/split-columns/{column}/values",
            params=params or None,
        )

    async def trigger_split(
        self,
        dataview_id: int,
        trigger_id: int,
        dataset_id: int | None = None,
    ) -> dict[str, Any]:
        """Get what a "One per value" step wrote: its column, Location and each value's dataset.

        Args:
            dataview_id: ID of the dataview (must be > 0).
            trigger_id: ID of the trigger (the step; must be > 0).
            dataset_id: Dataset ID (auto-detected if not provided).

        Returns:
            Dict with ``column``, ``column_name``, ``location_folder_id`` and ``values``
            (each value's ``ds_id`` and ``folder_id``).

        Raises:
            MammothValidationError: If *dataview_id* or *trigger_id* is not positive.
        """
        if dataview_id <= 0:
            raise MammothValidationError(ERR_DATAVIEW_ID_POSITIVE.format(dataview_id))
        if trigger_id <= 0:
            raise MammothValidationError(ERR_TRIGGER_ID_POSITIVE.format(trigger_id))
        ws, proj, ds, dv = await self._resolve_ids(dataview_id, dataset_id)
        return await self._client._request_json(
            "GET",
            f"/workspaces/{ws}/projects/{proj}/datasets/{ds}/dataviews/{dv}"
            f"/pipeline/triggers/{trigger_id}/split",
        )

    async def join_keys_list(
        self,
        dataview_id: int,
        dataset_id: int | None = None,
    ) -> dict[str, Any]:
        """List the join steps whose keys newly find no match in the other view.

        For each join step (by task id) it gives the keys of its input that found no
        match since the last refresh, most rows first. It is checked after each run, for a
        view that feeds a published dashboard or an Ask room.

        Args:
            dataview_id: ID of the dataview (must be > 0).
            dataset_id: Dataset ID (auto-detected if not provided).

        Returns:
            Dict with ``steps``: the flagged joins by task id.

        Raises:
            MammothValidationError: If *dataview_id* is not positive.
        """
        if dataview_id <= 0:
            raise MammothValidationError(ERR_DATAVIEW_ID_POSITIVE.format(dataview_id))
        ws, proj, ds, dv = await self._resolve_ids(dataview_id, dataset_id)
        return await self._client._request_json(
            "GET",
            f"/workspaces/{ws}/projects/{proj}/datasets/{ds}/dataviews/{dv}/pipeline/join-keys",
        )

    async def join_keys_dismiss(
        self,
        dataview_id: int,
        task_id: int,
        dataset_id: int | None = None,
    ) -> dict[str, Any]:
        """Put away a join step's flag.

        Its keys stay known: they are not flagged again while they keep missing.

        Args:
            dataview_id: ID of the dataview (must be > 0).
            task_id: ID of the join step's task (must be > 0).
            dataset_id: Dataset ID (auto-detected if not provided).

        Returns:
            Dict with the join step's flag as it now stands.

        Raises:
            MammothValidationError: If *dataview_id* or *task_id* is not positive.
        """
        if dataview_id <= 0:
            raise MammothValidationError(ERR_DATAVIEW_ID_POSITIVE.format(dataview_id))
        if task_id <= 0:
            raise MammothValidationError(ERR_TASK_ID_POSITIVE.format(task_id))
        ws, proj, ds, dv = await self._resolve_ids(dataview_id, dataset_id)
        return await self._client._request_json(
            "POST",
            f"/workspaces/{ws}/projects/{proj}/datasets/{ds}/dataviews/{dv}"
            f"/pipeline/join-keys/{task_id}/dismiss",
        )
