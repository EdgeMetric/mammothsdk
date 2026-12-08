"""
Exports API client for managing dataview pipeline exports in Mammoth.
"""

from __future__ import annotations

import errno
import os
import tempfile
from contextlib import suppress
from pathlib import Path
from typing import TYPE_CHECKING, Any, Literal, get_args
from urllib.parse import quote, urlparse

import httpx

if TYPE_CHECKING:
    from ..client import MammothClient

from ..exceptions import MammothAPIError, MammothValidationError
from ..models.exports import (
    AddExportSpec,
    ExportHostPolicy,
    ExportHostPolicyRead,
    ExportRuns,
    ExportStatus,
    HandlerType,
    OdbcType,
    PipelineExportsModificationResp,
    PipelineExportsPaginated,
    TriggerType,
)
from ..models.jobs import JobResponse
from .jobs import JobsAPI

ERR_DATAVIEW_ID_POSITIVE = "`dataview_id` must be a positive integer, got {0}."
ERR_EXPORT_ID_POSITIVE = "`export_id` must be a positive integer, got {0}."
ERR_DATASET_ID_POSITIVE = "`dataset_id` must be a positive integer, got {0}."
ERR_RUNS_LIMIT = "`limit` must be between 1 and 50, got {0}."
ERR_RESOURCE_IDS = "`resource_ids` must hold at least one dataset, view or folder id."
ERR_BULK_FILE_TYPE = "`file_type` must be one of {0}; got {1!r}."
ERR_BULK_NAME = "`name` must be 1 to 200 characters, got {0} characters."
BULK_DOWNLOAD_FILE_TYPES = ("csv", "xlsx")
ERR_DOCS_URL = "`docs_url` must be a non-empty string."
ERR_NOTES_LENGTH = "`notes` must be at most 2000 characters, got {0}."
ERR_HOSTS_COUNT = "`hosts` must hold at most 100 hosts, got {0}."
ERR_HOSTS_ENTRY = "`hosts` entries must be non-empty strings."
ERR_BRANCH_TARGET = "Pass exactly one of `target_dataview_id` or `new_view_name`."
ERR_BRANCH_COLUMNS = "`selected_columns` must be a non-empty list of column names, or None for all."
ERR_NOT_BRANCH_VIEW = "Export {0} is a {1!r} export, not a branch out to a view (internal_view)."
ERR_LIVE_LINK_ACCESS = "`access` must be one of {0}; got {1!r}."
ERR_LIVE_LINK_KEEP_OLD = "`keep_old_for` must be one of {0}; got {1!r}."
ERR_PUBLISHED_TABLE = "`published_table` must be a non-empty table name."
LIVE_LINK_ACCESS = ("open", "key")
LIVE_LINK_KEEP_OLD_FOR = ("none", "day", "week")
#: File formats a dataview can be downloaded in (the web app's download menu).
DownloadFileType = Literal["csv", "xlsx", "json", "ndjson", "xml", "yaml", "parquet"]
DOWNLOAD_FILE_TYPES: tuple[DownloadFileType, ...] = get_args(DownloadFileType)
_RUNS_LIMIT_MAX = 50
_NOTES_MAX = 2000
_HOSTS_MAX = 100

_list = list  # Alias to avoid shadowing by method name


def _branch_columns(columns: _list[str]) -> _list[str]:
    """Return the ``SELECTED_COLUMNS`` of a branch out to a view, blanks taken off.

    Args:
        columns: The internal column names given.

    Returns:
        The names, in order, each once.

    Raises:
        MammothValidationError: The list is empty or holds an empty name.
    """
    names = [str(c).strip() for c in columns]
    if not names or not all(names):
        raise MammothValidationError(ERR_BRANCH_COLUMNS)
    return _list(dict.fromkeys(names))


def _download_file_type(file_type: str) -> DownloadFileType:
    """The lower-cased ``file_type`` when it is a download format, else a validation error."""
    normalized = str(file_type).strip().lower().lstrip(".")
    for allowed in DOWNLOAD_FILE_TYPES:
        if allowed == normalized:
            return allowed
    raise MammothValidationError(
        f"file_type must be one of {', '.join(DOWNLOAD_FILE_TYPES)}; got {file_type!r}.",
        details={"file_type": file_type},
    )


class ExportsAPI:
    """Client for interacting with Mammoth Exports API.

    Access via client.exports:
        exports = client.exports.list(dataview_id=456)
        client.exports.create(dataview_id=456, export_spec=spec, dataset_id=123)
        client.exports.to_csv(dataview_id=456, output_path="output.csv")
    """

    def __init__(self, client: MammothClient) -> None:
        self._client = client
        self._jobs_api = JobsAPI(client)

    async def _find_dataset_for_dataview(self, dataview_id: int) -> int:
        """Find which dataset contains the specified dataview.

        Delegates to the public PipelineAPI.find_dataset_for_dataview to avoid
        duplicating the dataset-scanning logic.
        """
        return await self._client.pipeline.find_dataset_for_dataview(dataview_id)

    async def list(
        self,
        dataview_id: int,
        fields: str | None = None,
        limit: int = 50,
        offset: int = 0,
        sort: str | None = None,
        sequence: int | None = None,
        status: ExportStatus | None = None,
        reordered: bool | None = None,
        handler_type: HandlerType | None = None,
        end_of_pipeline: bool | None = None,
        runnable: bool | None = None,
        dataset_id: int | None = None,
    ) -> PipelineExportsPaginated:
        """Get dataview pipeline exports with optional filtering and pagination.

        Args:
            dataview_id: ID of the dataview.
            fields: Fields to return.
            limit: Maximum number of results (0-100, default 50).
            offset: Number of results to skip (default 0).
            sort: Sort specification.
            sequence: Filter by sequence number.
            status: Filter by export status.
            reordered: Filter by reordered status.
            handler_type: Filter by handler type.
            end_of_pipeline: Filter by end of pipeline status.
            runnable: Filter by runnable status.
            dataset_id: ID of the dataset (auto-detected if not provided).

        Returns:
            PipelineExportsPaginated with paginated list of exports.
        """
        workspace_id = self._client.workspace_id
        project_id = self._require_project_id()

        if dataset_id is not None and dataset_id <= 0:
            raise MammothValidationError(ERR_DATASET_ID_POSITIVE.format(dataset_id))
        if dataset_id is None:
            dataset_id = await self._find_dataset_for_dataview(dataview_id)
        params: dict[str, Any] = {}

        if fields:
            params["fields"] = fields
        if limit != 50:
            params["limit"] = limit
        if offset != 0:
            params["offset"] = offset
        if sort:
            params["sort"] = sort
        if sequence is not None:
            params["sequence"] = sequence
        if status is not None:
            params["status"] = status.value
        if reordered is not None:
            params["reorderd"] = reordered  # Note: API uses "reorderd" (typo in API)
        if handler_type is not None:
            params["handler_type"] = handler_type.value
        if end_of_pipeline is not None:
            params["end_of_pipeline"] = end_of_pipeline
        if runnable is not None:
            params["runnable"] = runnable

        response = await self._client._request_json(
            "GET",
            f"/workspaces/{workspace_id}/projects/{project_id}/datasets/{dataset_id}/dataviews/{dataview_id}/pipeline/exports",
            params=params,
        )
        return PipelineExportsPaginated(**response)

    async def create(
        self,
        dataview_id: int,
        export_spec: AddExportSpec,
        dataset_id: int | None = None,
        project_id: int | None = None,
    ) -> PipelineExportsModificationResp | JobResponse:
        """Add a new export to the dataview pipeline.

        Args:
            dataview_id: ID of the dataview.
            export_spec: Export specification.
            dataset_id: ID of the dataset (required).
            project_id: ID of the project (uses client default if not provided).

        Returns:
            PipelineExportsModificationResp or JobResponse.
        """
        workspace_id = self._client.workspace_id
        if project_id is None:
            project_id = getattr(self._client, "project_id", None)
            if project_id is None:
                raise ValueError(
                    "project_id must be provided either to the method or set on the client"
                )

        if dataset_id is None:
            dataset_id = await self._client.pipeline.find_dataset_for_dataview(dataview_id)

        response = await self._client._request_json(
            "POST",
            f"/workspaces/{workspace_id}/projects/{project_id}/datasets/{dataset_id}/dataviews/{dataview_id}/pipeline/exports",
            json=export_spec.model_dump(),
        )

        if "job" in response:
            return JobResponse(**response)
        return PipelineExportsModificationResp(**response)

    async def get(
        self,
        dataview_id: int,
        export_id: int,
        fields: str | None = None,
        dataset_id: int | None = None,
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """Get a single pipeline export.

        Args:
            dataview_id: ID of the dataview (must be > 0).
            export_id: ID of the export (must be > 0).
            fields: Comma-separated fields to return, or one of the presets
                ``"__full"``, ``"__standard"``, ``"__min"`` (optional).
            dataset_id: ID of the dataset (auto-detected if not provided).
            project_id: ID of the project (uses client default if not provided).

        Returns:
            Dict with export details.

        Raises:
            MammothValidationError: If *dataview_id* or *export_id* ≤ 0.
        """
        if dataview_id <= 0:
            raise MammothValidationError(ERR_DATAVIEW_ID_POSITIVE.format(dataview_id))
        if export_id <= 0:
            raise MammothValidationError(ERR_EXPORT_ID_POSITIVE.format(export_id))

        workspace_id = self._client.workspace_id
        if project_id is None:
            project_id = getattr(self._client, "project_id", None)
            if project_id is None:
                raise ValueError(
                    "project_id must be provided either to the method or set on the client"
                )
        if dataset_id is None:
            dataset_id = await self._find_dataset_for_dataview(dataview_id)

        params: dict[str, Any] = {}
        if fields is not None:
            params["fields"] = fields

        return await self._client._request_json(
            "GET",
            f"/workspaces/{workspace_id}/projects/{project_id}/datasets/{dataset_id}"
            f"/dataviews/{dataview_id}/pipeline/exports/{export_id}",
            params=params or None,
        )

    async def runs(
        self,
        dataview_id: int,
        export_id: int,
        limit: int = 20,
        dataset_id: int | None = None,
        project_id: int | None = None,
    ) -> ExportRuns:
        """Get the run history of a saved export, newest first.

        Each run says when it started, how long it took, how many rows it sent, where
        they went, what triggered it and, if it failed, the error.

        Args:
            dataview_id: ID of the dataview (must be > 0).
            export_id: ID of the export (must be > 0).
            limit: Number of most recent runs to return (1-50, default 20).
            dataset_id: ID of the dataset (auto-detected if not provided).
            project_id: ID of the project (uses client default if not provided).

        Returns:
            ExportRuns with ``export_id`` and ``runs``.

        Raises:
            MammothValidationError: If *dataview_id* or *export_id* <= 0, or *limit*
                is outside 1-50.
        """
        if dataview_id <= 0:
            raise MammothValidationError(ERR_DATAVIEW_ID_POSITIVE.format(dataview_id))
        if export_id <= 0:
            raise MammothValidationError(ERR_EXPORT_ID_POSITIVE.format(export_id))
        if not 1 <= limit <= _RUNS_LIMIT_MAX:
            raise MammothValidationError(ERR_RUNS_LIMIT.format(limit))

        workspace_id = self._client.workspace_id
        if project_id is None:
            project_id = getattr(self._client, "project_id", None)
            if project_id is None:
                raise ValueError(
                    "project_id must be provided either to the method or set on the client"
                )
        if dataset_id is None:
            dataset_id = await self._find_dataset_for_dataview(dataview_id)

        response = await self._client._request_json(
            "GET",
            f"/workspaces/{workspace_id}/projects/{project_id}/datasets/{dataset_id}"
            f"/dataviews/{dataview_id}/pipeline/exports/{export_id}/runs",
            params={"limit": limit},
        )
        return ExportRuns(**response)

    async def rest_fill(
        self,
        dataview_id: int,
        docs_url: str,
        notes: str = "",
        wait: bool = True,
        timeout: float | None = None,
        dataset_id: int | None = None,
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """Propose REST API export settings from an API documentation page.

        The server reads *docs_url* and proposes form values for a REST API export
        (never credentials). Nothing is configured or sent: review the suggestion, then
        create the export yourself. The server fetches *docs_url*, so pass only a
        documentation page you are happy for Mammoth to read.

        Args:
            dataview_id: ID of the dataview (must be > 0).
            docs_url: URL of the API documentation to read.
            notes: Extra guidance for the suggestion (at most 2000 characters).
            wait: Wait for the job to finish (default True). False returns the queued job.
            timeout: Seconds to wait (uses ``client.job_timeout`` if not provided).
            dataset_id: ID of the dataset (auto-detected if not provided).
            project_id: ID of the project (uses client default if not provided).

        Returns:
            The job dict. When finished, ``response["suggestion"]`` holds the proposal.

        Raises:
            MammothValidationError: If *dataview_id* <= 0, *docs_url* is empty or *notes*
                is longer than 2000 characters.
            MammothJobFailedError: If the job fails (when *wait* is True).
            MammothJobTimeoutError: If the job does not finish in time (when *wait* is True).
        """
        if dataview_id <= 0:
            raise MammothValidationError(ERR_DATAVIEW_ID_POSITIVE.format(dataview_id))
        if not isinstance(docs_url, str) or not docs_url.strip():
            raise MammothValidationError(ERR_DOCS_URL)
        if len(notes) > _NOTES_MAX:
            raise MammothValidationError(ERR_NOTES_LENGTH.format(len(notes)))

        workspace_id = self._client.workspace_id
        if project_id is None:
            project_id = getattr(self._client, "project_id", None)
            if project_id is None:
                raise ValueError(
                    "project_id must be provided either to the method or set on the client"
                )
        if dataset_id is None:
            dataset_id = await self._find_dataset_for_dataview(dataview_id)

        job = await self._client._request_json(
            "POST",
            f"/workspaces/{workspace_id}/projects/{project_id}/datasets/{dataset_id}"
            f"/dataviews/{dataview_id}/pipeline/exports/rest-fill",
            json={"docs_url": docs_url, "notes": notes},
        )
        if not wait:
            return job
        return await self._jobs_api.wait_for_job(job["id"], timeout=timeout)

    async def export_hosts(self) -> ExportHostPolicyRead:
        """Get the hosts this workspace's custom export destinations may send to.

        Returns:
            ExportHostPolicyRead: ``restricted`` (True: only ``hosts`` are allowed),
            ``hosts`` and ``in_use`` (hosts saved exports already send to).
        """
        response = await self._client._request_json(
            "GET", f"/workspaces/{self._client.workspace_id}/export-hosts"
        )
        return ExportHostPolicyRead(**response)

    async def set_export_hosts(
        self, restricted: bool, hosts: _list[str] | None = None
    ) -> ExportHostPolicy:
        """Set the hosts this workspace's custom export destinations may send to.

        Replaces the whole policy. Workspace admins only.

        Args:
            restricted: True to allow only *hosts*; False to allow any host.
            hosts: Allowed hosts (at most 100, none empty).

        Returns:
            ExportHostPolicy as saved.

        Raises:
            MammothValidationError: If *hosts* holds more than 100 entries or an empty one.
        """
        hosts = list(hosts or [])
        if len(hosts) > _HOSTS_MAX:
            raise MammothValidationError(ERR_HOSTS_COUNT.format(len(hosts)))
        if any(not isinstance(host, str) or not host.strip() for host in hosts):
            raise MammothValidationError(ERR_HOSTS_ENTRY)
        response = await self._client._request_json(
            "PUT",
            f"/workspaces/{self._client.workspace_id}/export-hosts",
            json={"restricted": restricted, "hosts": hosts},
        )
        return ExportHostPolicy(**response)

    async def update(
        self,
        dataview_id: int,
        export_id: int,
        patches: _list[dict[str, Any]],
        skip_validation: bool | None = None,
        dataset_id: int | None = None,
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """Edit a pipeline export via patch operations.

        Args:
            dataview_id: ID of the dataview (must be > 0).
            export_id: ID of the export (must be > 0).
            patches: List of patch operation dicts, e.g.
                ``[{"op": "command", "path": "suspend", "value": None}]``.
            skip_validation: Skip server-side validation of the patch (optional).
            dataset_id: ID of the dataset (auto-detected if not provided).
            project_id: ID of the project (uses client default if not provided).

        Returns:
            Dict with the updated export, or an empty dict if the server
            returns no content.

        Raises:
            MammothValidationError: If *dataview_id* or *export_id* ≤ 0.
        """
        if dataview_id <= 0:
            raise MammothValidationError(ERR_DATAVIEW_ID_POSITIVE.format(dataview_id))
        if export_id <= 0:
            raise MammothValidationError(ERR_EXPORT_ID_POSITIVE.format(export_id))

        workspace_id = self._client.workspace_id
        if project_id is None:
            project_id = getattr(self._client, "project_id", None)
            if project_id is None:
                raise ValueError(
                    "project_id must be provided either to the method or set on the client"
                )
        if dataset_id is None:
            dataset_id = await self._find_dataset_for_dataview(dataview_id)

        params: dict[str, Any] = {}
        if skip_validation is not None:
            params["skip_validation"] = skip_validation

        return await self._client._request_json(
            "PATCH",
            f"/workspaces/{workspace_id}/projects/{project_id}/datasets/{dataset_id}"
            f"/dataviews/{dataview_id}/pipeline/exports/{export_id}",
            json={"patches": patches},
            params=params or None,
        )

    async def delete(
        self,
        dataview_id: int,
        export_id: int,
        skip_validation: bool | None = None,
        dataset_id: int | None = None,
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """Delete a pipeline export.

        Args:
            dataview_id: ID of the dataview (must be > 0).
            export_id: ID of the export (must be > 0).
            skip_validation: Skip server-side validation of the deletion (optional).
            dataset_id: ID of the dataset (auto-detected if not provided).
            project_id: ID of the project (uses client default if not provided).

        Returns:
            Dict with the deletion result, or an empty dict if the server
            returns no content.

        Raises:
            MammothValidationError: If *dataview_id* or *export_id* ≤ 0.
        """
        if dataview_id <= 0:
            raise MammothValidationError(ERR_DATAVIEW_ID_POSITIVE.format(dataview_id))
        if export_id <= 0:
            raise MammothValidationError(ERR_EXPORT_ID_POSITIVE.format(export_id))

        workspace_id = self._client.workspace_id
        if project_id is None:
            project_id = getattr(self._client, "project_id", None)
            if project_id is None:
                raise ValueError(
                    "project_id must be provided either to the method or set on the client"
                )
        if dataset_id is None:
            dataset_id = await self._find_dataset_for_dataview(dataview_id)

        params: dict[str, Any] = {}
        if skip_validation is not None:
            params["skip_validation"] = skip_validation

        return await self._client._request_json(
            "DELETE",
            f"/workspaces/{workspace_id}/projects/{project_id}/datasets/{dataset_id}"
            f"/dataviews/{dataview_id}/pipeline/exports/{export_id}",
            params=params or None,
        )

    async def publish_db(
        self,
        dataview_id: int,
        odbc_type: OdbcType,
        target_properties: dict[str, Any],
        dataset_id: int | None = None,
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """Create a publish-to-database subscription for a dataview.

        Args:
            dataview_id: ID of the dataview (must be > 0).
            odbc_type: Managed-connection type of the destination database.
            target_properties: Destination properties, e.g. ``{"table": "my_table"}``.
            dataset_id: ID of the dataset (auto-detected if not provided).
            project_id: ID of the project (uses client default if not provided).

        Returns:
            Dict with the created publish-to-db job/result.

        Raises:
            MammothValidationError: If *dataview_id* ≤ 0.
        """
        if dataview_id <= 0:
            raise MammothValidationError(ERR_DATAVIEW_ID_POSITIVE.format(dataview_id))

        workspace_id = self._client.workspace_id
        if project_id is None:
            project_id = getattr(self._client, "project_id", None)
            if project_id is None:
                raise ValueError(
                    "project_id must be provided either to the method or set on the client"
                )
        if dataset_id is None:
            dataset_id = await self._find_dataset_for_dataview(dataview_id)

        body: dict[str, Any] = {
            "odbc_type": odbc_type.value,
            "target_properties": target_properties,
        }
        return await self._client._request_json(
            "POST",
            f"/workspaces/{workspace_id}/projects/{project_id}/datasets/{dataset_id}"
            f"/dataviews/{dataview_id}/publish-to-db",
            json=body,
        )

    async def publish_db_update(
        self,
        dataview_id: int,
        patch: _list[dict[str, Any]],
        dataset_id: int | None = None,
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """Update a dataview's publish-to-database subscription via patch operations.

        Args:
            dataview_id: ID of the dataview (must be > 0).
            patch: List of patch operation dicts, e.g.
                ``[{"op": "replace", "path": "credentials",
                "value": {"odbc_type": "postgres"}}]``.
            dataset_id: ID of the dataset (auto-detected if not provided).
            project_id: ID of the project (uses client default if not provided).

        Returns:
            Dict with the updated publish-to-db job/result.

        Raises:
            MammothValidationError: If *dataview_id* ≤ 0.
        """
        if dataview_id <= 0:
            raise MammothValidationError(ERR_DATAVIEW_ID_POSITIVE.format(dataview_id))

        workspace_id = self._client.workspace_id
        if project_id is None:
            project_id = getattr(self._client, "project_id", None)
            if project_id is None:
                raise ValueError(
                    "project_id must be provided either to the method or set on the client"
                )
        if dataset_id is None:
            dataset_id = await self._find_dataset_for_dataview(dataview_id)

        return await self._client._request_json(
            "PATCH",
            f"/workspaces/{workspace_id}/projects/{project_id}/datasets/{dataset_id}"
            f"/dataviews/{dataview_id}/publish-to-db",
            json={"patch": patch},
        )

    async def to_s3(
        self,
        dataview_id: int,
        file: str | None = None,
        file_type: str = "csv",
        include_hidden: bool = False,
        is_format_set: bool = True,
        use_format: bool = True,
        sequence: int | None = None,
        trigger_id: int | None = None,
        end_of_pipeline: bool = True,
        trigger_type: TriggerType = TriggerType.PIPELINE,
        condition: dict[str, Any] | None = None,
        run_immediately: bool = True,
        validate_only: bool = False,
        additional_properties: dict[str, Any] | None = None,
        dataset_id: int | None = None,
    ) -> PipelineExportsModificationResp | JobResponse | dict[str, Any]:
        """Create an S3 export with simplified parameters.

        Args:
            dataview_id: ID of the dataview.
            file: Output filename (auto-generated if not provided).
            file_type: File format type (default "csv").
            include_hidden: Include hidden columns (default False).
            is_format_set: Format explicitly set (default True).
            use_format: Apply formatting (default True).
            sequence: Position in pipeline.
            trigger_id: Trigger ID for editing existing export.
            end_of_pipeline: Execute at end of pipeline (default True).
            trigger_type: Type of trigger (default PIPELINE).
            condition: Export conditions.
            run_immediately: Execute immediately (default True).
            validate_only: Only validate config (default False).
            additional_properties: Additional configuration.
            dataset_id: ID of the dataset (auto-detected if not provided).

        Returns:
            Dict with URL and trigger_id if job completes.
        """
        from ..models.exports import S3TargetProperties

        project_id = self._require_project_id()

        if dataset_id is None:
            dataset_id = await self._find_dataset_for_dataview(dataview_id)

        if file is None:
            import datetime

            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            file = f"dataview_{dataview_id}_export_{timestamp}.{file_type}"

        target_properties = S3TargetProperties(
            file=file,
            file_type=file_type,
            include_hidden=include_hidden,
            is_format_set=is_format_set,
            use_format=use_format,
        )
        export_spec = AddExportSpec(
            DATAVIEW_ID=dataview_id,
            sequence=sequence,
            TRIGGER_ID=trigger_id,
            end_of_pipeline=end_of_pipeline,
            handler_type=HandlerType.S3,
            trigger_type=trigger_type,
            target_properties=target_properties,
            additional_properties=additional_properties or {},
            condition=condition or {},
            run_immediately=run_immediately,
            validate_only=validate_only,
        )

        export_result = await self.create(dataview_id, export_spec, dataset_id, project_id)

        if isinstance(export_result, JobResponse) and export_result.job and export_result.job.id:
            job_id = export_result.job.id
            completed_job = await self._jobs_api.wait_for_job(job_id, timeout=300)
            if completed_job.get("response", {}).get("url"):
                return {
                    "url": completed_job["response"]["url"],
                    "trigger_id": completed_job["response"].get("trigger_id"),
                }
            return completed_job

        return export_result

    async def to_dataset(
        self,
        dataview_id: int,
        dataset_name: str,
        column_mapping: dict[str, Any] | None = None,
        sequence: int | None = None,
        trigger_id: int | None = None,
        end_of_pipeline: bool = True,
        trigger_type: TriggerType = TriggerType.PIPELINE,
        condition: dict[str, Any] | None = None,
        run_immediately: bool = True,
        validate_only: bool = False,
        additional_properties: dict[str, Any] | None = None,
    ) -> PipelineExportsModificationResp | JobResponse:
        """Create an internal dataset export.

        Args:
            dataview_id: ID of the dataview.
            dataset_name: Name for the created dataset.
            column_mapping: Column mapping configuration.
            sequence: Position in pipeline.
            trigger_id: Trigger ID for editing existing export.
            end_of_pipeline: Execute at end of pipeline (default True).
            trigger_type: Type of trigger (default PIPELINE).
            condition: Export conditions.
            run_immediately: Execute immediately (default True).
            validate_only: Only validate config (default False).
            additional_properties: Additional configuration.

        Returns:
            PipelineExportsModificationResp or JobResponse.
        """
        project_id = self._require_project_id()

        dataset_id = await self._find_dataset_for_dataview(dataview_id)

        target_properties: dict[str, Any] = {"dataset_name": dataset_name}
        if column_mapping:
            target_properties["COLUMN_MAPPING"] = column_mapping

        export_spec = AddExportSpec(
            DATAVIEW_ID=dataview_id,
            sequence=sequence,
            TRIGGER_ID=trigger_id,
            end_of_pipeline=end_of_pipeline,
            handler_type=HandlerType.INTERNAL_DATASET,
            trigger_type=trigger_type,
            target_properties=target_properties,
            additional_properties=additional_properties or {},
            condition=condition or {},
            run_immediately=run_immediately,
            validate_only=validate_only,
        )

        return await self.create(dataview_id, export_spec, dataset_id, project_id)

    def _dataview_path(self, dataview_id: int, dataset_id: int, project_id: int | None) -> str:
        """The route of one dataview, under its dataset and project."""
        project_id = project_id if project_id is not None else self._require_project_id()
        return (
            f"/workspaces/{self._client.workspace_id}/projects/{project_id}"
            f"/datasets/{dataset_id}/dataviews/{dataview_id}"
        )

    async def to_view(
        self,
        dataview_id: int,
        *,
        target_dataview_id: int | None = None,
        new_view_name: str | None = None,
        selected_columns: _list[str] | None = None,
        sequence: int | None = None,
        end_of_pipeline: bool = True,
        condition: dict[str, Any] | None = None,
        run_immediately: bool = True,
        validate_only: bool = False,
        dataset_id: int | None = None,
        project_id: int | None = None,
    ) -> PipelineExportsModificationResp | JobResponse:
        """Branch a view out into another view (an ``internal_view`` action).

        The target view takes this view's rows (at ``sequence``, or at the end of the
        pipeline) as its data, and refreshes when they change. Preview the columns its
        steps would lose with :meth:`branch_view_preview` first.

        Args:
            dataview_id: The source view.
            target_dataview_id: An existing view to branch into; it must not branch out
                from another view already, and the link may not close a loop.
            new_view_name: Create a view by this name, on the source view's dataset, to
                branch into.
            selected_columns: Internal names of the source columns to send (as
                ``view get`` lists them); None sends every column.
            sequence: The step the action follows when ``end_of_pipeline`` is False.
            end_of_pipeline: Run after the last step (default True).
            condition: Rows to send, as an export condition; None sends every row.
            run_immediately: Copy the rows now (default True).
            validate_only: Only check the action.
            dataset_id: The source view's dataset (looked up when omitted).
            project_id: Project ID (the client's when omitted).

        Returns:
            PipelineExportsModificationResp or JobResponse.

        Raises:
            MammothValidationError: Neither or both targets are given, or
                ``selected_columns`` is empty.
        """
        if (target_dataview_id is None) == (not new_view_name):
            raise MammothValidationError(ERR_BRANCH_TARGET)
        target_properties: dict[str, Any] = (
            {"TARGET_DATAVIEW_ID": target_dataview_id}
            if target_dataview_id is not None
            else {"NEW_VIEW_NAME": new_view_name}
        )
        if selected_columns is not None:
            target_properties["SELECTED_COLUMNS"] = _branch_columns(selected_columns)
        project_id = project_id if project_id is not None else self._require_project_id()
        if dataset_id is None:
            dataset_id = await self._find_dataset_for_dataview(dataview_id)
        export_spec = AddExportSpec(
            DATAVIEW_ID=dataview_id,
            sequence=sequence,
            end_of_pipeline=end_of_pipeline,
            handler_type=HandlerType.INTERNAL_VIEW,
            trigger_type=TriggerType.PIPELINE,
            target_properties=target_properties,
            condition=condition or {},
            run_immediately=run_immediately,
            validate_only=validate_only,
        )
        return await self.create(dataview_id, export_spec, dataset_id, project_id)

    async def to_view_update(
        self,
        dataview_id: int,
        export_id: int,
        *,
        selected_columns: _list[str] | None = None,
        dataset_id: int | None = None,
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """Change the columns a branch out to a view sends.

        The target view stays: to branch into another view, delete the action and add
        it again. The action's step, condition and trigger are kept as they are.

        Args:
            dataview_id: The source view.
            export_id: The ``internal_view`` action.
            selected_columns: Internal names of the source columns to send; None sends
                every column.
            dataset_id: The source view's dataset (looked up when omitted).
            project_id: Project ID (the client's when omitted).

        Returns:
            The server's answer to the edit.

        Raises:
            MammothValidationError: The export is not an ``internal_view`` action, or
                ``selected_columns`` is empty.
        """
        columns = _branch_columns(selected_columns) if selected_columns is not None else None
        if dataset_id is None:
            dataset_id = await self._find_dataset_for_dataview(dataview_id)
        export = await self.get(
            dataview_id, export_id, dataset_id=dataset_id, project_id=project_id
        )
        if isinstance(export.get("export"), dict):
            export = export["export"]
        handler = export.get("handler_type")
        if handler != HandlerType.INTERNAL_VIEW.value:
            raise MammothValidationError(ERR_NOT_BRANCH_VIEW.format(export_id, handler))
        target = {
            k: v
            for k, v in (export.get("target_properties") or {}).items()
            if k != "SELECTED_COLUMNS"
        }
        if columns is not None:
            target["SELECTED_COLUMNS"] = columns
        export_spec = AddExportSpec(
            DATAVIEW_ID=dataview_id,
            sequence=export.get("sequence"),
            TRIGGER_ID=export_id,
            end_of_pipeline=bool(export.get("end_of_pipeline", True)),
            handler_type=HandlerType.INTERNAL_VIEW,
            trigger_type=export.get("trigger_type") or TriggerType.PIPELINE,
            target_properties=target,
            additional_properties=export.get("additional_properties") or {},
            condition=export.get("condition") or {},
            run_immediately=False,
        )
        patch = {"op": "replace", "path": "params", "value": export_spec.model_dump(mode="json")}
        return await self.update(
            dataview_id, export_id, [patch], dataset_id=dataset_id, project_id=project_id
        )

    async def branch_view_preview(
        self,
        dataview_id: int,
        target_dataview_id: int,
        *,
        selected_columns: _list[str] | None = None,
        sequence: int | None = None,
        end_of_pipeline: bool = True,
        dataset_id: int | None = None,
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """List the target view's steps that a branch out would leave without a column.

        Args:
            dataview_id: The source view.
            target_dataview_id: The view to branch into.
            selected_columns: Internal names of the source columns to send; None sends
                every column.
            sequence: The step the action would follow when ``end_of_pipeline`` is False.
            end_of_pipeline: Branch out after the last step (default True).
            dataset_id: The source view's dataset (looked up when omitted).
            project_id: Project ID (the client's when omitted).

        Returns:
            Dict with ``target_dataview_id`` and ``steps_with_missing_columns`` (each
            ``task_id``, ``sequence``, ``step_name``, ``missing_columns``); empty when
            every step keeps its columns.

        Raises:
            MammothValidationError: ``selected_columns`` is empty.
        """
        body: dict[str, Any] = {
            "target_dataview_id": target_dataview_id,
            "end_of_pipeline": end_of_pipeline,
        }
        if sequence is not None:
            body["sequence"] = sequence
        if selected_columns is not None:
            body["selected_columns"] = _branch_columns(selected_columns)
        if dataset_id is None:
            dataset_id = await self._find_dataset_for_dataview(dataview_id)
        path = self._dataview_path(dataview_id, dataset_id, project_id)
        return await self._client._request_json(
            "POST", f"{path}/pipeline/exports/branch-view-preview", json=body
        )

    async def view_source(
        self,
        dataview_id: int,
        dataset_id: int | None = None,
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """Read the view this view branches out from, if any.

        Args:
            dataview_id: The target view.
            dataset_id: Its dataset (looked up when omitted).
            project_id: Project ID (the client's when omitted).

        Returns:
            Dict with ``source``: None, or the source's ``dataview_id``,
            ``dataview_name``, ``dataset_id``, ``dataset_name``, ``project_id``,
            ``export_id`` (the action), ``sequence``, ``status`` (``active``,
            ``source_removed`` or ``suspended``), ``last_copied_at`` and ``row_count``.
        """
        if dataset_id is None:
            dataset_id = await self._find_dataset_for_dataview(dataview_id)
        path = self._dataview_path(dataview_id, dataset_id, project_id)
        return await self._client._request_json("GET", f"{path}/source")

    async def view_source_unlink(
        self,
        dataview_id: int,
        dataset_id: int | None = None,
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """Stop a view branching out from its source: deletes the source view's action.

        The view keeps the rows it has and no longer refreshes from the source.

        Args:
            dataview_id: The target view.
            dataset_id: Its dataset (looked up when omitted).
            project_id: Project ID (the client's when omitted).

        Returns:
            The server's answer (a job when the delete runs as one).
        """
        if dataset_id is None:
            dataset_id = await self._find_dataset_for_dataview(dataview_id)
        path = self._dataview_path(dataview_id, dataset_id, project_id)
        return await self._client._request_json("DELETE", f"{path}/source")

    async def to_file_url(
        self,
        dataview_id: int,
        file_type: DownloadFileType = "csv",
        timeout: int = 300,
        dataset_id: int | None = None,
    ) -> dict[str, Any]:
        """Create a file export and return its signed download URL, undownloaded.

        Creates an export job in ``file_type`` and waits for completion, like
        :meth:`to_file`, but never writes a local file -- for a caller (for example a
        host process running the CLI on a user's behalf) that hands the URL to someone
        else instead.

        Args:
            dataview_id: ID of the dataview to export.
            file_type: One of :data:`DOWNLOAD_FILE_TYPES` (default ``"csv"``).
            timeout: Timeout in seconds (default 300).
            dataset_id: ID of the dataset (auto-detected if not provided).

        Returns:
            Dict with ``url`` (the signed download URL), ``trigger_id`` if the
            job reports one, and ``job_id`` of the completed export job.

        Raises:
            MammothValidationError: ``file_type`` is not a download format.
        """
        file_type = _download_file_type(file_type)
        self._require_project_id()

        if dataset_id is None:
            dataset_id = await self._find_dataset_for_dataview(dataview_id)

        export_spec = AddExportSpec(
            DATAVIEW_ID=dataview_id,
            handler_type=HandlerType.S3,
            trigger_type=TriggerType.NONE,
            target_properties={
                "file": f"temp_export_{dataset_id}_{dataview_id}.{file_type}",
                "file_type": file_type,
                "include_hidden": False,
                "is_format_set": True,
                "use_format": True,
            },
            additional_properties={},
            condition={},
            run_immediately=True,
            validate_only=False,
            end_of_pipeline=True,
        )

        export_result = await self.create(dataview_id, export_spec, dataset_id)

        if isinstance(export_result, JobResponse) and export_result.job and export_result.job.id:
            job_id = export_result.job.id
            response = await self._job_download_response(job_id, timeout)
            return {
                "url": response["url"],
                "trigger_id": response.get("trigger_id"),
                "job_id": job_id,
            }
        raise ValueError("No job ID found in export result")

    async def to_csv_url(
        self,
        dataview_id: int,
        timeout: int = 300,
        dataset_id: int | None = None,
    ) -> dict[str, Any]:
        """Create a CSV export and return its signed download URL, undownloaded.

        Same as :meth:`to_file_url` with ``file_type="csv"``.
        """
        return await self.to_file_url(dataview_id, "csv", timeout, dataset_id)

    async def to_file(
        self,
        dataview_id: int,
        output_path: str | Path | None = None,
        file_type: DownloadFileType = "csv",
        timeout: int = 300,
        dataset_id: int | None = None,
    ) -> Path:
        """Download dataview data as a file in ``file_type``.

        Creates an export job, waits for completion, and downloads the result.

        Args:
            dataview_id: ID of the dataview to export.
            output_path: Path for the file (``dataview_<dataset>_<view>_export.<ext>``
                if not provided).
            file_type: One of :data:`DOWNLOAD_FILE_TYPES` (default ``"csv"``).
            timeout: Timeout in seconds (default 300).
            dataset_id: ID of the dataset (auto-detected if not provided).

        Returns:
            Path to the downloaded file.

        Raises:
            MammothValidationError: ``file_type`` is not a download format.
        """
        file_type = _download_file_type(file_type)
        self._require_project_id()

        if dataset_id is None:
            dataset_id = await self._find_dataset_for_dataview(dataview_id)

        if output_path is None:
            output_path = f"dataview_{dataset_id}_{dataview_id}_export.{file_type}"

        result = await self.to_file_url(
            dataview_id, file_type, timeout=timeout, dataset_id=dataset_id
        )
        return await self._download_file(
            result["url"], Path(output_path), job_handle=result["job_id"]
        )

    async def to_csv(
        self,
        dataview_id: int,
        output_path: str | Path | None = None,
        timeout: int = 300,
        dataset_id: int | None = None,
    ) -> Path:
        """Download dataview data as a CSV file.

        Same as :meth:`to_file` with ``file_type="csv"``.
        """
        return await self.to_file(dataview_id, output_path, "csv", timeout, dataset_id)

    async def _job_download_response(self, job_id: int, timeout: int) -> dict[str, Any]:
        """Wait for an export job and return its ``response``; raises if it holds no URL."""
        completed_job = await self._jobs_api.wait_for_job(job_id, timeout)
        response: dict[str, Any] = completed_job.get("response", {})
        if not response.get("url"):
            raise ValueError(f"No download URL found in completed job {job_id}")
        return response

    def _require_project_id(self) -> int:
        """The client's project id; raises if ``client.set_project_id()`` was not called."""
        project_id = self._client.project_id
        if project_id is None:
            raise ValueError("project_id must be set on the client using client.set_project_id()")
        return project_id

    def _downloads_path(self, tail: str = "") -> str:
        """The project's several-datasets download route (``tail`` is ``/plan`` or empty)."""
        project_id = self._require_project_id()
        return f"/workspaces/{self._client.workspace_id}/projects/{project_id}/downloads{tail}"

    @staticmethod
    def _download_selection(
        resource_ids: _list[int], views: dict[int, int] | None
    ) -> dict[str, Any]:
        """The ``resource_ids`` (and ``views``) body both download routes take."""
        if not resource_ids:
            raise MammothValidationError(ERR_RESOURCE_IDS)
        body: dict[str, Any] = {"resource_ids": _list(resource_ids)}
        if views:
            body["views"] = {str(dataset): view for dataset, view in views.items()}
        return body

    async def bulk_download_plan(
        self, resource_ids: _list[int], views: dict[int, int] | None = None
    ) -> dict[str, Any]:
        """Say what downloading several datasets, views and folders would hold.

        Reads headers only; nothing is queued.

        Args:
            resource_ids: The datasets, views and folders, in the order their files should come
                (folders download everything inside them).
            views: For a dataset id, the view to download; a dataset without one downloads
                its first view.

        Returns:
            Dict with ``datasets`` (how many), ``stacked_files`` (files when same-column
            datasets are stacked) and ``skipped`` (selected things with no rows).
        """
        return await self._client._request_json(
            "POST",
            self._downloads_path("/plan"),
            json=self._download_selection(resource_ids, views),
        )

    async def bulk_download_url(
        self,
        resource_ids: _list[int],
        name: str,
        file_type: Literal["csv", "xlsx"] = "csv",
        stack: bool = False,
        numbered: bool = False,
        views: dict[int, int] | None = None,
        timeout: int = 300,
    ) -> dict[str, Any]:
        """Queue one file of several datasets, wait for it and return its signed URL, undownloaded.

        Args:
            resource_ids: The datasets, views and folders, in the order their files should come.
            name: The file's name, without the extension (1 to 200 characters).
            file_type: ``"csv"`` (a zip of CSVs when there are several) or ``"xlsx"`` (one
                workbook, a sheet per dataset).
            stack: Put datasets with the same columns into one file, with a last column naming
                the table each row came from.
            numbered: Start each file's name with its position, so the files sort as given.
            views: For a dataset id, the view to download.
            timeout: Seconds to wait for the job (default 300).

        Returns:
            Dict with ``url`` (the signed download URL) and ``job_id``.

        Raises:
            MammothValidationError: ``resource_ids`` is empty, ``name`` is not 1 to 200
                characters or ``file_type`` is not ``csv`` or ``xlsx``.
        """
        if file_type not in BULK_DOWNLOAD_FILE_TYPES:
            raise MammothValidationError(
                ERR_BULK_FILE_TYPE.format(", ".join(BULK_DOWNLOAD_FILE_TYPES), file_type)
            )
        if not 1 <= len(name) <= 200:
            raise MammothValidationError(ERR_BULK_NAME.format(len(name)))
        body = self._download_selection(resource_ids, views)
        body.update(file_type=file_type, stack=stack, name=name, numbered=numbered)
        queued = await self._client._request_json("POST", self._downloads_path(), json=body)
        job_id = queued["job"]["id"]
        response = await self._job_download_response(job_id, timeout)
        return {"url": response["url"], "job_id": job_id}

    async def bulk_download(
        self,
        resource_ids: _list[int],
        name: str,
        output_path: str | Path | None = None,
        file_type: Literal["csv", "xlsx"] = "csv",
        stack: bool = False,
        numbered: bool = False,
        views: dict[int, int] | None = None,
        timeout: int = 300,
    ) -> Path:
        """Download several datasets, views and folders as one file.

        Same arguments as :meth:`bulk_download_url`, plus ``output_path``: where to write the
        file (``<name>.<extension>`` in the current directory if not given; the extension is
        the one the server's file has, ``.zip`` for several CSVs).

        Returns:
            Path to the downloaded file.
        """
        result = await self.bulk_download_url(
            resource_ids, name, file_type, stack, numbered, views, timeout
        )
        if output_path is None:
            suffix = Path(urlparse(result["url"]).path).suffix or f".{file_type}"
            output_path = f"{name}{suffix}"
        return await self._download_file(
            result["url"], Path(output_path), job_handle=result["job_id"]
        )

    async def _download_file(
        self, url: str, output_path: Path, *, job_handle: int | None = None
    ) -> Path:
        """Download a file from the given URL.

        Args:
            url: URL to download from.
            output_path: Path where to save the file.
            job_handle: Completed remote export job id, retained on a local
                download/write failure so callers can inspect the remote work.

        Returns:
            Path to the downloaded file.
        """
        # Use a same-directory temporary so os.replace is atomic even when the
        # destination is on a different filesystem from the process temp dir.
        # The destination is never opened for writing until the complete stream
        # has been flushed and fsynced.
        temp_path: Path | None = None
        response: httpx.Response | None = None
        published = False
        fd = -1

        def local_delivery_details(state: str) -> dict[str, Any]:
            details: dict[str, Any] = {"local_artifact_state": state}
            if job_handle is not None:
                details.update(
                    {
                        "remote_export_state": "succeeded",
                        "recovery_hint": (
                            "Inspect the completed export job and re-download its artifact; "
                            "do not recreate the export."
                        ),
                    }
                )
            return details

        def response_header(*names: str) -> str | None:
            if response is None:
                return None
            headers = getattr(response, "headers", {})
            for name in names:
                try:
                    value = headers.get(name)
                except (AttributeError, TypeError):
                    value = None
                if value is not None:
                    return str(value)
            try:
                lowered = {str(key).lower(): value for key, value in headers.items()}
            except (AttributeError, TypeError):
                lowered = {}
            for name in names:
                value = lowered.get(name.lower())
                if value is not None:
                    return str(value)
            return None

        def discard_partial() -> str | None:
            if temp_path is None or not temp_path.exists():
                return None
            try:
                temp_path.unlink()
            except OSError:
                # A dot-prefixed .part file is an explicit quarantine rather
                # than an apparently complete artifact at output_path.
                return str(temp_path)
            return None

        try:
            # Never follow/replace a caller-supplied symlink.  Publishing via
            # it could overwrite an unrelated target outside the requested
            # artifact path.
            if output_path.is_symlink():
                raise OSError(errno.ELOOP, "Refusing to replace symbolic-link destination")
            output_path.parent.mkdir(parents=True, exist_ok=True)
            fd, raw_temp_path = tempfile.mkstemp(
                prefix=f".{output_path.name}.", suffix=".part", dir=output_path.parent
            )
            temp_path = Path(raw_temp_path)
            # Signed download URLs deliberately use the unauthenticated
            # session created by MammothClient.  Retain the fallback for
            # lightweight third-party client stubs that predate this seam.
            download_session = getattr(self._client, "download_session", self._client.session)
            request = download_session.build_request("GET", url, timeout=self._client.timeout)
            response = await download_session.send(request, stream=True)
            response.raise_for_status()

            with os.fdopen(fd, "wb") as stream:
                fd = -1
                async for chunk in response.aiter_bytes(chunk_size=8192):
                    if chunk:
                        stream.write(chunk)
                stream.flush()
                os.fsync(stream.fileno())

            os.replace(temp_path, output_path)
            published = True
            return output_path

        except httpx.HTTPError as e:
            quarantined_path = discard_partial()
            status_code = getattr(response, "status_code", None)
            if not isinstance(status_code, int):
                status_code = None
            details = local_delivery_details("failed")
            details["exception_type"] = type(e).__name__
            if quarantined_path is not None:
                details["quarantined_path"] = quarantined_path
            raise MammothAPIError(
                "Failed to download file",
                status_code=status_code,
                details=details,
                method="GET",
                request_id=response_header("X-Request-ID", "X-Correlation-ID", "Request-ID"),
                retry_after=response_header("Retry-After"),
                operation_state="succeeded" if job_handle is not None else "not_started",
                phase="download",
                job_handle=job_handle,
            ) from e
        except KeyboardInterrupt as e:
            quarantined_path = discard_partial()
            details = local_delivery_details("interrupted")
            details["interrupted"] = True
            if quarantined_path is not None:
                details["quarantined_path"] = quarantined_path
            raise MammothAPIError(
                "Download interrupted before the local artifact was published",
                details=details,
                method="GET",
                operation_state="succeeded" if job_handle is not None else "outcome_unknown",
                phase="download",
                job_handle=job_handle,
            ) from e
        except OSError as e:
            quarantined_path = discard_partial()
            details = local_delivery_details("failed")
            details.update(
                {
                    "exception_type": type(e).__name__,
                    "errno": e.errno,
                }
            )
            if quarantined_path is not None:
                details["quarantined_path"] = quarantined_path
            raise MammothAPIError(
                "Failed to save downloaded file",
                details=details,
                method="GET",
                operation_state="succeeded" if job_handle is not None else "not_started",
                phase="download",
                job_handle=job_handle,
            ) from e
        finally:
            if fd != -1:
                with suppress(OSError):
                    os.close(fd)
            if response is not None:
                with suppress(Exception):
                    await response.aclose()
            if not published:
                discard_partial()

    async def _scope(
        self, dataview_id: int, dataset_id: int | None, project_id: int | None
    ) -> tuple[int, int, int]:
        """Return ``(workspace_id, project_id, dataset_id)`` for a dataview's routes."""
        if project_id is None:
            project_id = getattr(self._client, "project_id", None)
            if project_id is None:
                raise ValueError(
                    "project_id must be provided either to the method or set on the client"
                )
        if dataset_id is None:
            dataset_id = await self._find_dataset_for_dataview(dataview_id)
        return self._client.workspace_id, project_id, dataset_id

    async def timing(
        self,
        dataview_id: int,
        dataset_id: int | None = None,
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """Get what sets a view's exports off.

        The answer names the view's data source (a Dataset Refresh automation and its
        clock, or new data arriving). For each export step it lists the Scheduled export
        automations that send it, where a moved schedule went, and an email's send window.

        Args:
            dataview_id: ID of the dataview (must be > 0).
            dataset_id: ID of the dataset (auto-detected if not provided).
            project_id: ID of the project (uses client default if not provided).

        Returns:
            Dict with the data source and an ``exports`` list.

        Raises:
            MammothValidationError: If *dataview_id* is not positive.
        """
        if dataview_id <= 0:
            raise MammothValidationError(ERR_DATAVIEW_ID_POSITIVE.format(dataview_id))
        ws, proj, ds = await self._scope(dataview_id, dataset_id, project_id)
        return await self._client._request_json(
            "GET",
            f"/workspaces/{ws}/projects/{proj}/datasets/{ds}/dataviews/{dataview_id}"
            "/pipeline/exports/timing",
        )

    async def live_link_get(
        self,
        dataview_id: int,
        export_id: int,
        dataset_id: int | None = None,
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """Get a live link's settings.

        The answer has its address, who can open it, its end date, whether it is on, the
        address it had before a rotate, and its recent fetches. An old public file link
        (made before Mammoth addresses) shows its public URL with ``served`` false.
        The key itself is not in it; see :meth:`live_link_key`.

        Args:
            dataview_id: ID of the dataview (must be > 0).
            export_id: ID of the live-link export (must be > 0).
            dataset_id: ID of the dataset (auto-detected if not provided).
            project_id: ID of the project (uses client default if not provided).

        Returns:
            Dict with the live link's settings.

        Raises:
            MammothValidationError: If *dataview_id* or *export_id* is not positive.
        """
        if dataview_id <= 0:
            raise MammothValidationError(ERR_DATAVIEW_ID_POSITIVE.format(dataview_id))
        if export_id <= 0:
            raise MammothValidationError(ERR_EXPORT_ID_POSITIVE.format(export_id))
        ws, proj, ds = await self._scope(dataview_id, dataset_id, project_id)
        return await self._client._request_json(
            "GET",
            f"/workspaces/{ws}/projects/{proj}/datasets/{ds}/dataviews/{dataview_id}"
            f"/pipeline/exports/{export_id}/live-link",
        )

    async def live_link_update(
        self,
        dataview_id: int,
        export_id: int,
        access: str | None = None,
        enabled: bool | None = None,
        expires_at: str | None = None,
        clear_expiry: bool | None = None,
        keep_old_for: str | None = None,
        new_key: bool | None = None,
        dataset_id: int | None = None,
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """Change a live link's settings.

        Sets who can open it (anyone with the address, or only with its key), its end
        date, on or off, and a new key. Changing an old public file link first gives it
        a Mammoth address; its public file keeps working for *keep_old_for*.

        Args:
            dataview_id: ID of the dataview (must be > 0).
            export_id: ID of the live-link export (must be > 0).
            access: ``"open"`` (anyone with the address) or ``"key"`` (only with its key).
            enabled: True to turn the link on, False to turn it off.
            expires_at: End date-time as an ISO 8601 string, e.g. ``"2027-01-31T00:00:00Z"``.
            clear_expiry: True to remove the end date.
            keep_old_for: How long the old address keeps working: ``"none"``, ``"day"``
                or ``"week"``.
            new_key: True to give a key link a new key.
            dataset_id: ID of the dataset (auto-detected if not provided).
            project_id: ID of the project (uses client default if not provided).

        Returns:
            Dict with the live link's settings after the change.

        Raises:
            MammothValidationError: If *dataview_id* or *export_id* is not positive, or
                *access* or *keep_old_for* is not a value the server takes.
        """
        if dataview_id <= 0:
            raise MammothValidationError(ERR_DATAVIEW_ID_POSITIVE.format(dataview_id))
        if export_id <= 0:
            raise MammothValidationError(ERR_EXPORT_ID_POSITIVE.format(export_id))
        if access is not None and access not in LIVE_LINK_ACCESS:
            raise MammothValidationError(ERR_LIVE_LINK_ACCESS.format(LIVE_LINK_ACCESS, access))
        if keep_old_for is not None and keep_old_for not in LIVE_LINK_KEEP_OLD_FOR:
            raise MammothValidationError(
                ERR_LIVE_LINK_KEEP_OLD.format(LIVE_LINK_KEEP_OLD_FOR, keep_old_for)
            )
        fields: dict[str, Any] = {
            "access": access,
            "enabled": enabled,
            "expires_at": expires_at,
            "clear_expiry": clear_expiry,
            "keep_old_for": keep_old_for,
            "new_key": new_key,
        }
        body = {name: value for name, value in fields.items() if value is not None}
        ws, proj, ds = await self._scope(dataview_id, dataset_id, project_id)
        return await self._client._request_json(
            "PATCH",
            f"/workspaces/{ws}/projects/{proj}/datasets/{ds}/dataviews/{dataview_id}"
            f"/pipeline/exports/{export_id}/live-link",
            json=body,
        )

    async def live_link_fetches(
        self,
        dataview_id: int,
        export_id: int,
        dataset_id: int | None = None,
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """List a live link's fetches of the last 30 days, newest first.

        Each fetch says when it happened, what fetched it, from which country when
        known, and whether it was sent or refused.

        Args:
            dataview_id: ID of the dataview (must be > 0).
            export_id: ID of the live-link export (must be > 0).
            dataset_id: ID of the dataset (auto-detected if not provided).
            project_id: ID of the project (uses client default if not provided).

        Returns:
            Dict with ``fetches``.

        Raises:
            MammothValidationError: If *dataview_id* or *export_id* is not positive.
        """
        if dataview_id <= 0:
            raise MammothValidationError(ERR_DATAVIEW_ID_POSITIVE.format(dataview_id))
        if export_id <= 0:
            raise MammothValidationError(ERR_EXPORT_ID_POSITIVE.format(export_id))
        ws, proj, ds = await self._scope(dataview_id, dataset_id, project_id)
        return await self._client._request_json(
            "GET",
            f"/workspaces/{ws}/projects/{proj}/datasets/{ds}/dataviews/{dataview_id}"
            f"/pipeline/exports/{export_id}/live-link/fetches",
        )

    async def live_link_key(
        self,
        dataview_id: int,
        export_id: int,
        dataset_id: int | None = None,
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """Get a live link's full key and the address with the key in it.

        The key is a secret: anyone who holds it can read the exported data. Only people
        who can set up the view's exports may call this. The key is empty for an
        open link.

        Args:
            dataview_id: ID of the dataview (must be > 0).
            export_id: ID of the live-link export (must be > 0).
            dataset_id: ID of the dataset (auto-detected if not provided).
            project_id: ID of the project (uses client default if not provided).

        Returns:
            Dict with ``key`` and ``url_with_key``.

        Raises:
            MammothValidationError: If *dataview_id* or *export_id* is not positive.
        """
        if dataview_id <= 0:
            raise MammothValidationError(ERR_DATAVIEW_ID_POSITIVE.format(dataview_id))
        if export_id <= 0:
            raise MammothValidationError(ERR_EXPORT_ID_POSITIVE.format(export_id))
        ws, proj, ds = await self._scope(dataview_id, dataset_id, project_id)
        return await self._client._request_json(
            "GET",
            f"/workspaces/{ws}/projects/{proj}/datasets/{ds}/dataviews/{dataview_id}"
            f"/pipeline/exports/{export_id}/live-link/key",
        )

    async def live_link_rotate(
        self,
        dataview_id: int,
        export_id: int,
        keep_old_for: str | None = None,
        dataset_id: int | None = None,
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """Give a live link a new address (and a new key, for a key link).

        The old address keeps working for *keep_old_for*, then stops, so every
        reader of the old address must be given the new one.

        Args:
            dataview_id: ID of the dataview (must be > 0).
            export_id: ID of the live-link export (must be > 0).
            keep_old_for: How long the old address keeps working: ``"none"`` (the
                server default), ``"day"`` or ``"week"``.
            dataset_id: ID of the dataset (auto-detected if not provided).
            project_id: ID of the project (uses client default if not provided).

        Returns:
            Dict with the live link's settings after the rotate.

        Raises:
            MammothValidationError: If *dataview_id* or *export_id* is not positive, or
                *keep_old_for* is not a value the server takes.
        """
        if dataview_id <= 0:
            raise MammothValidationError(ERR_DATAVIEW_ID_POSITIVE.format(dataview_id))
        if export_id <= 0:
            raise MammothValidationError(ERR_EXPORT_ID_POSITIVE.format(export_id))
        if keep_old_for is not None and keep_old_for not in LIVE_LINK_KEEP_OLD_FOR:
            raise MammothValidationError(
                ERR_LIVE_LINK_KEEP_OLD.format(LIVE_LINK_KEEP_OLD_FOR, keep_old_for)
            )
        body: dict[str, Any] = {}
        if keep_old_for is not None:
            body["keep_old_for"] = keep_old_for
        ws, proj, ds = await self._scope(dataview_id, dataset_id, project_id)
        return await self._client._request_json(
            "POST",
            f"/workspaces/{ws}/projects/{proj}/datasets/{ds}/dataviews/{dataview_id}"
            f"/pipeline/exports/{export_id}/live-link/rotate",
            json=body,
        )

    async def published_tables_list(
        self,
        dataview_id: int,
        dataset_id: int | None = None,
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """List the tables published to the project's Mammoth-managed Postgres database.

        The project is the one the dataview belongs to.

        Args:
            dataview_id: ID of the dataview (must be > 0).
            dataset_id: ID of the dataset (auto-detected if not provided).
            project_id: ID of the project (uses client default if not provided).

        Returns:
            Dict with ``tables``: the table names.

        Raises:
            MammothValidationError: If *dataview_id* is not positive.
        """
        if dataview_id <= 0:
            raise MammothValidationError(ERR_DATAVIEW_ID_POSITIVE.format(dataview_id))
        ws, proj, ds = await self._scope(dataview_id, dataset_id, project_id)
        return await self._client._request_json(
            "GET",
            f"/workspaces/{ws}/projects/{proj}/datasets/{ds}/dataviews/{dataview_id}"
            "/publish-to-db/tables",
        )

    async def published_table_drop(
        self,
        dataview_id: int,
        published_table: str,
        dataset_id: int | None = None,
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """Drop a table published to the project's Mammoth-managed Postgres database.

        The table and its data are deleted for good. Anything that reads the table
        stops working.

        Args:
            dataview_id: ID of the dataview (must be > 0).
            published_table: Name of the published table (see :meth:`published_tables_list`).
            dataset_id: ID of the dataset (auto-detected if not provided).
            project_id: ID of the project (uses client default if not provided).

        Returns:
            An empty dict (the server answers 204 No Content).

        Raises:
            MammothValidationError: If *dataview_id* is not positive or *published_table*
                is empty.
        """
        if dataview_id <= 0:
            raise MammothValidationError(ERR_DATAVIEW_ID_POSITIVE.format(dataview_id))
        if not published_table:
            raise MammothValidationError(ERR_PUBLISHED_TABLE)
        table = quote(published_table, safe="")
        ws, proj, ds = await self._scope(dataview_id, dataset_id, project_id)
        return await self._client._request_json(
            "DELETE",
            f"/workspaces/{ws}/projects/{proj}/datasets/{ds}/dataviews/{dataview_id}"
            f"/publish-to-db/tables/{table}",
        )
