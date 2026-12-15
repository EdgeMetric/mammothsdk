"""Workflows API client for managing project workflows in Mammoth."""

from __future__ import annotations

import asyncio
import time
from typing import TYPE_CHECKING, Any
from urllib.parse import quote

from mammoth.exceptions import MammothValidationError

if TYPE_CHECKING:
    from ..client import MammothClient

_list = list  # Alias to avoid shadowing by the `list` method name

ERR_PROJECT_ID_POSITIVE = "`project_id` must be a positive integer, got {0}."
ERR_WORKFLOW_ID_POSITIVE = "`workflow_id` must be a positive integer, got {0}."
ERR_BLOCK_ID_POSITIVE = "`block_id` must be a positive integer, got {0}."
ERR_RUN_ID_EMPTY = (
    "`run_id` must be a non-empty string of letters, digits, `-`, `_`, `.` or `~`, not `.` or `..`."
)
ERR_STEP_NEGATIVE = "`step` must be an integer >= 0, got {0!r}."
ERR_DUPLICATE_NAME = "`name` must be 1 to 255 characters."
ERR_DUPLICATE_DATASETS = "`dataset_ids` must be a non-empty list of positive dataset ids."
ERR_IDS = "`{0}` must be a non-empty list of at most 200 positive ids, got {1!r}."
ERR_TRASH_KEYS = "`trash` must be a list of plan keys such as 'view:12', got {0!r}."
ERR_TEXT_EMPTY = "`{0}` must be a non-empty string."
ERR_ID_POSITIVE = "`{0}` must be a positive integer, got {1!r}."
ERR_TIMEOUT = "`timeout` must be a number of seconds >= 0, got {0!r}."
ERR_TOKEN = (
    "`{0}` must be a non-empty id of letters, digits, `-`, `_`, `.` or `~` (not `.` or `..`), "
    "got {1!r}."
)
ERR_CHOICE = "`{0}` must be one of {1}, got {2!r}."
ERR_STATE = "`state` must be a dict: the New workflow page as it was left."
ERR_PICKS = "`picks` must be a non-empty list: a source id or name for each emailed file."
APPROVAL_DECISIONS = ("approve", "reject")
FOR_EACH_TYPES = ("TEXT", "NUMERIC", "DATE")
RUN_WHEN_OUTCOMES = ("passed", "failed")
_NAME_MAX = 255
_IDS_MAX = 200
#: The ``save_run.status`` of a Save that is still building.
SAVE_RUNNING = "running"
_SAVE_POLL_SECONDS = 2.0


def save_run(workflow: Any) -> dict[str, Any] | None:
    """Read the Save run a workflow record carries.

    Args:
        workflow: A workflow record, as ``WorkflowsAPI.get`` or a build returns it.

    Returns:
        The record's ``canvas_state.save_run``, or None when it carries none.
    """
    state = workflow.get("canvas_state") if isinstance(workflow, dict) else None
    run = state.get("save_run") if isinstance(state, dict) else None
    return run if isinstance(run, dict) else None


def save_is_running(workflow: Any) -> bool:
    """Tell whether a workflow record's Save run is still building.

    Args:
        workflow: A workflow record.

    Returns:
        True when its ``save_run.status`` is ``running``.
    """
    run = save_run(workflow)
    return run is not None and run.get("status") == SAVE_RUNNING


class WorkflowsAPI:
    """Client for managing workflows under projects.

    Access via ``client.workflows``::

        workflows = await client.workflows.list()
        workflow = await client.workflows.create(name="Sales pipeline")
        await client.workflows.block_add(workflow["id"], block_type="source")
        await client.workflows.delete(workflow["id"])
    """

    def __init__(self, client: MammothClient) -> None:
        self._client = client

    def _ws(self) -> int:
        return self._client.workspace_id

    def _proj(self, project_id: int | None = None) -> int:
        if project_id is not None:
            return project_id
        proj = getattr(self._client, "project_id", None)
        if proj is not None:
            return proj
        raise ValueError("project_id must be set on the client using client.set_project_id()")

    @staticmethod
    def _check_project_id(project_id: int | None) -> None:
        if project_id is not None and project_id <= 0:
            raise MammothValidationError(ERR_PROJECT_ID_POSITIVE.format(project_id))

    @staticmethod
    def _check_workflow_id(workflow_id: int) -> None:
        if workflow_id <= 0:
            raise MammothValidationError(ERR_WORKFLOW_ID_POSITIVE.format(workflow_id))

    @staticmethod
    def _check_run_id(run_id: str) -> None:
        if (
            not isinstance(run_id, str)
            or run_id in ("", ".", "..")
            or quote(run_id, safe="") != run_id
        ):
            raise MammothValidationError(ERR_RUN_ID_EMPTY)

    @staticmethod
    def _check_block_id(block_id: int) -> None:
        if block_id <= 0:
            raise MammothValidationError(ERR_BLOCK_ID_POSITIVE.format(block_id))

    async def list(self, project_id: int | None = None) -> _list[dict[str, Any]]:
        """List workflows in a project.

        Args:
            project_id: Project ID (uses client default if not provided; must
                be > 0 if given).

        Returns:
            List of workflow dicts.

        Raises:
            MammothValidationError: If *project_id* <= 0.
        """
        self._check_project_id(project_id)
        ws = self._ws()
        proj = self._proj(project_id)
        return await self._client._request_list(
            "GET", f"/workspaces/{ws}/projects/{proj}/workflows"
        )

    async def create(
        self,
        name: str,
        shape: str = "blank",
        purpose: str | None = None,
        seed_datasource_id: int | None = None,
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """Create a new workflow.

        Args:
            name: Workflow name (max 200 chars).
            shape: Shape template: ``"blank"``, ``"pipeline"``, ``"merge"``,
                ``"split"``, or ``"full"`` (default ``"blank"``).
            purpose: Optional natural-language purpose for the workflow.
            seed_datasource_id: Optional existing datasource ID to anchor the
                workflow to.
            project_id: Project ID (uses client default if not provided; must
                be > 0 if given).

        Returns:
            Dict with created workflow info.

        Raises:
            MammothValidationError: If *project_id* <= 0.
        """
        self._check_project_id(project_id)
        ws = self._ws()
        proj = self._proj(project_id)
        body: dict[str, Any] = {"name": name, "shape": shape}
        if purpose is not None:
            body["purpose"] = purpose
        if seed_datasource_id is not None:
            body["seed_datasource_id"] = seed_datasource_id
        return await self._client._request_json(
            "POST", f"/workspaces/{ws}/projects/{proj}/workflows", json=body
        )

    async def get(self, workflow_id: int, project_id: int | None = None) -> dict[str, Any]:
        """Get workflow details.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            project_id: Project ID (uses client default if not provided; must
                be > 0 if given).

        Returns:
            Dict with workflow details.

        Raises:
            MammothValidationError: If *workflow_id* <= 0 or *project_id* <= 0.
        """
        self._check_workflow_id(workflow_id)
        self._check_project_id(project_id)
        ws = self._ws()
        proj = self._proj(project_id)
        return await self._client._request_json(
            "GET", f"/workspaces/{ws}/projects/{proj}/workflows/{workflow_id}"
        )

    async def wait_for_save(
        self,
        workflow_id: int,
        *,
        workflow: dict[str, Any] | None = None,
        timeout: float = 120.0,
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """Read a workflow until its Save run ends, or *timeout* passes.

        A build, ``save`` and ``undo_save`` answer at once and build in the background;
        the Save run in ``canvas_state.save_run`` is the only proof of what was built.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            workflow: The record the build or save returned; read first when omitted.
                A record whose Save is not running is returned without a read.
            timeout: Seconds to wait; ``0`` returns the first record.
            project_id: Project ID (uses the client default if not provided).

        Returns:
            The latest workflow record; its ``save_run.status`` is still ``running``
            when the wait ended first.

        Raises:
            MammothValidationError: If *workflow_id* or *project_id* <= 0, or *timeout*
                is negative.
        """
        self._check_workflow_id(workflow_id)
        self._check_project_id(project_id)
        check_timeout(timeout)
        deadline = time.monotonic() + timeout
        current = workflow
        if current is None:
            current = await self.get(workflow_id, project_id=project_id)
        while True:
            left = deadline - time.monotonic()
            if not save_is_running(current) or left <= 0:
                return current
            await asyncio.sleep(min(_SAVE_POLL_SECONDS, left))
            current = await self.get(workflow_id, project_id=project_id)

    async def update(
        self,
        workflow_id: int,
        name: str | None = None,
        purpose: str | None = None,
        pipeline_summary: str | None = None,
        notes: str | None = None,
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """Update workflow metadata.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            name: New workflow name (max 200 chars).
            purpose: New natural-language purpose.
            pipeline_summary: New pipeline summary text.
            notes: New free-form notes.
            project_id: Project ID (uses client default if not provided; must
                be > 0 if given).

        Returns:
            Dict with updated workflow info.

        Raises:
            MammothValidationError: If *workflow_id* <= 0 or *project_id* <= 0.
        """
        self._check_workflow_id(workflow_id)
        self._check_project_id(project_id)
        ws = self._ws()
        proj = self._proj(project_id)
        body: dict[str, Any] = {}
        if name is not None:
            body["name"] = name
        if purpose is not None:
            body["purpose"] = purpose
        if pipeline_summary is not None:
            body["pipeline_summary"] = pipeline_summary
        if notes is not None:
            body["notes"] = notes
        return await self._client._request_json(
            "PATCH", f"/workspaces/{ws}/projects/{proj}/workflows/{workflow_id}", json=body
        )

    async def delete(
        self,
        workflow_id: int,
        project_id: int | None = None,
        trash: _list[str] | None = None,
    ) -> dict[str, Any]:
        """Delete a workflow, trashing the items of its delete plan you choose.

        Without *trash* this is the plain ``DELETE``, which removes only the record. A server
        that has the delete plan refuses it (409 ``4WKFL310``) while the workflow's views still
        have steps. With *trash* it posts those plan keys (see :meth:`delete_plan`); one job
        trashes them, then deletes the record.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            project_id: Project ID (uses client default if not provided; must
                be > 0 if given).
            trash: Keys from :meth:`delete_plan` to trash with the workflow (may be empty).
                None sends the plain ``DELETE``.

        Returns:
            Dict with deletion result. With *trash*: ``{workflow_id, trashed, kept_steps,
            job_ids}``.

        Raises:
            MammothValidationError: If *workflow_id* <= 0 or *project_id* <= 0, or *trash* is
                not a list of non-empty strings.
        """
        self._check_workflow_id(workflow_id)
        self._check_project_id(project_id)
        if trash is not None and (
            not isinstance(trash, (list, tuple))
            or any(not isinstance(key, str) or not key for key in trash)
        ):
            raise MammothValidationError(ERR_TRASH_KEYS.format(trash))
        ws = self._ws()
        proj = self._proj(project_id)
        if trash is None:
            return await self._client._request_json(
                "DELETE", f"/workspaces/{ws}/projects/{proj}/workflows/{workflow_id}"
            )
        return await self._client._request_json(
            "POST",
            f"/workspaces/{ws}/projects/{proj}/workflows/{workflow_id}/delete",
            json={"trash": list(trash)},
        )

    async def delete_plan(self, workflow_id: int, project_id: int | None = None) -> dict[str, Any]:
        """Read what deleting a workflow would take with it.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            project_id: Project ID (uses client default if not provided; must
                be > 0 if given).

        Returns:
            ``{workflow_id, name, blocked, items}``. ``blocked`` is None or ``{code, message}``.
            Each item has ``key`` (``view:``/``dataset:``/``dashboard:``/``automation:`` plus
            the id), ``kind`` (steps, result, dashboard, schedule, input), ``name``, ``checked``
            (the default), ``locked_by`` (the other workflow that uses it, or None) and
            ``follows`` (keys of the steps it depends on).

        Raises:
            MammothValidationError: If *workflow_id* or *project_id* <= 0.
        """
        self._check_workflow_id(workflow_id)
        self._check_project_id(project_id)
        ws = self._ws()
        proj = self._proj(project_id)
        return await self._client._request_json(
            "GET", f"/workspaces/{ws}/projects/{proj}/workflows/{workflow_id}/delete-plan"
        )

    async def graph(self, project_id: int | None = None) -> dict[str, Any]:
        """Get the project's workflow graph.

        Args:
            project_id: Project ID (uses client default if not provided; must
                be > 0 if given).

        Returns:
            Dict describing the project workflow graph.

        Raises:
            MammothValidationError: If *project_id* <= 0.
        """
        self._check_project_id(project_id)
        ws = self._ws()
        proj = self._proj(project_id)
        return await self._client._request_json(
            "GET", f"/workspaces/{ws}/projects/{proj}/workflows/graph"
        )

    async def cleanup(self, project_id: int | None = None) -> dict[str, Any]:
        """Clean up ghost (orphaned skeleton) workflows in a project.

        Args:
            project_id: Project ID (uses client default if not provided; must
                be > 0 if given).

        Returns:
            Dict with cleanup result.

        Raises:
            MammothValidationError: If *project_id* <= 0.
        """
        self._check_project_id(project_id)
        ws = self._ws()
        proj = self._proj(project_id)
        return await self._client._request_json(
            "POST", f"/workspaces/{ws}/projects/{proj}/workflows/cleanup"
        )

    async def from_template(
        self,
        template_id: int,
        workflow_name: str,
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """Instantiate a new workflow from a workspace template.

        Args:
            template_id: ID of the workspace template to instantiate.
            workflow_name: Name for the new workflow (max 200 chars).
            project_id: Project ID (uses client default if not provided; must
                be > 0 if given).

        Returns:
            Dict with the newly created workflow info.

        Raises:
            MammothValidationError: If *project_id* <= 0.
        """
        self._check_project_id(project_id)
        ws = self._ws()
        proj = self._proj(project_id)
        body = {"template_id": template_id, "workflow_name": workflow_name}
        return await self._client._request_json(
            "POST", f"/workspaces/{ws}/projects/{proj}/workflows/from-template", json=body
        )

    async def workspace_datasets(self, project_id: int | None = None) -> _list[dict[str, Any]]:
        """List workspace datasets available to workflows in a project.

        Args:
            project_id: Project ID (uses client default if not provided; must
                be > 0 if given).

        Returns:
            List of dataset dicts.

        Raises:
            MammothValidationError: If *project_id* <= 0.
        """
        self._check_project_id(project_id)
        ws = self._ws()
        proj = self._proj(project_id)
        return await self._client._request_list(
            "GET", f"/workspaces/{ws}/projects/{proj}/workflows/workspace-datasets"
        )

    async def workspace_exports(self, project_id: int | None = None) -> _list[dict[str, Any]]:
        """List workspace exports available to workflows in a project.

        Args:
            project_id: Project ID (uses client default if not provided; must
                be > 0 if given).

        Returns:
            List of export dicts.

        Raises:
            MammothValidationError: If *project_id* <= 0.
        """
        self._check_project_id(project_id)
        ws = self._ws()
        proj = self._proj(project_id)
        return await self._client._request_list(
            "GET", f"/workspaces/{ws}/projects/{proj}/workflows/workspace-exports"
        )

    async def workspace_sources(self, project_id: int | None = None) -> _list[dict[str, Any]]:
        """List workspace sources available to workflows in a project.

        Args:
            project_id: Project ID (uses client default if not provided; must
                be > 0 if given).

        Returns:
            List of source dicts.

        Raises:
            MammothValidationError: If *project_id* <= 0.
        """
        self._check_project_id(project_id)
        ws = self._ws()
        proj = self._proj(project_id)
        return await self._client._request_list(
            "GET", f"/workspaces/{ws}/projects/{proj}/workflows/workspace-sources"
        )

    async def block_add(
        self,
        workflow_id: int,
        block_type: str,
        display_name: str | None = None,
        connection_type: str | None = None,
        position_hint: dict[str, Any] | None = None,
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """Add a skeleton block to a workflow.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            block_type: Block type: ``"source"``, ``"dataset"``, or ``"export"``.
            display_name: Optional display name for the block (max 200 chars).
            connection_type: Optional connector or handler type (max 32 chars).
            position_hint: Optional canvas position hint.
            project_id: Project ID (uses client default if not provided; must
                be > 0 if given).

        Returns:
            Dict with the created skeleton block info.

        Raises:
            MammothValidationError: If *workflow_id* <= 0 or *project_id* <= 0.
        """
        self._check_workflow_id(workflow_id)
        self._check_project_id(project_id)
        ws = self._ws()
        proj = self._proj(project_id)
        body: dict[str, Any] = {"block_type": block_type}
        if display_name is not None:
            body["display_name"] = display_name
        if connection_type is not None:
            body["connection_type"] = connection_type
        if position_hint is not None:
            body["position_hint"] = position_hint
        return await self._client._request_json(
            "POST",
            f"/workspaces/{ws}/projects/{proj}/workflows/{workflow_id}/blocks",
            json=body,
        )

    async def block_auth(
        self,
        workflow_id: int,
        block_id: int,
        auth_data: dict[str, Any],
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """Patch a workflow block's auth credentials.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            block_id: ID of the block (must be > 0).
            auth_data: Auth credentials for the block.
            project_id: Project ID (uses client default if not provided; must
                be > 0 if given).

        Returns:
            Dict with the updated block info.

        Raises:
            MammothValidationError: If *workflow_id* <= 0, *block_id* <= 0, or
                *project_id* <= 0.
        """
        self._check_workflow_id(workflow_id)
        self._check_block_id(block_id)
        self._check_project_id(project_id)
        ws = self._ws()
        proj = self._proj(project_id)
        body = {"auth_data": auth_data}
        return await self._client._request_json(
            "PATCH",
            f"/workspaces/{ws}/projects/{proj}/workflows/{workflow_id}/blocks/{block_id}/auth",
            json=body,
        )

    async def block_type(
        self,
        workflow_id: int,
        block_id: int,
        connection_type: str,
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """Patch a workflow block's connector/handler type.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            block_id: ID of the block (must be > 0).
            connection_type: Connector or handler type (max 32 chars).
            project_id: Project ID (uses client default if not provided; must
                be > 0 if given).

        Returns:
            Dict with the updated block info.

        Raises:
            MammothValidationError: If *workflow_id* <= 0, *block_id* <= 0, or
                *project_id* <= 0.
        """
        self._check_workflow_id(workflow_id)
        self._check_block_id(block_id)
        self._check_project_id(project_id)
        ws = self._ws()
        proj = self._proj(project_id)
        body = {"connection_type": connection_type}
        return await self._client._request_json(
            "PATCH",
            f"/workspaces/{ws}/projects/{proj}/workflows/{workflow_id}/blocks/{block_id}/type",
            json=body,
        )

    async def block_config(
        self,
        workflow_id: int,
        block_id: int,
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """Promote a configured skeleton block to a real DB row.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            block_id: ID of the block (must be > 0).
            project_id: Project ID (uses client default if not provided; must
                be > 0 if given).

        Returns:
            Dict with the promoted block/resource info.

        Raises:
            MammothValidationError: If *workflow_id* <= 0, *block_id* <= 0, or
                *project_id* <= 0.
        """
        self._check_workflow_id(workflow_id)
        self._check_block_id(block_id)
        self._check_project_id(project_id)
        ws = self._ws()
        proj = self._proj(project_id)
        return await self._client._request_json(
            "PATCH",
            f"/workspaces/{ws}/projects/{proj}/workflows/{workflow_id}/blocks/{block_id}/config",
        )

    async def canvas(
        self,
        workflow_id: int,
        canvas_state: dict[str, Any],
        project_id: int | None = None,
        expected_version: int | None = None,
    ) -> dict[str, Any]:
        """Update a workflow's canvas state.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            canvas_state: Canvas state JSON payload.
            project_id: Project ID (uses client default if not provided; must
                be > 0 if given).
            expected_version: The canvas version the client last read; the server
                answers 409 if it has moved. Omitted, the write is refused with 409
                while a Save runs or unsaved changes are stored.

        Returns:
            Dict with the updated canvas state.

        Raises:
            MammothValidationError: If *workflow_id* <= 0 or *project_id* <= 0.
        """
        self._check_workflow_id(workflow_id)
        self._check_project_id(project_id)
        ws = self._ws()
        proj = self._proj(project_id)
        body: dict[str, Any] = {"canvas_state": canvas_state}
        if expected_version is not None:
            body["expected_version"] = expected_version
        return await self._client._request_json(
            "PATCH",
            f"/workspaces/{ws}/projects/{proj}/workflows/{workflow_id}/canvas",
            json=body,
        )

    async def save(
        self,
        workflow_id: int,
        keys: _list[str] | None = None,
        expected_version: int | None = None,
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """Save a workflow's unsaved canvas changes.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            keys: Save only these unsaved changes (by key) and what they need; the
                rest stay unsaved. Omitted: save every change.
            expected_version: The canvas version the client last read; the server
                answers 409 if it has moved.
            project_id: Project ID (uses client default if not provided; must
                be > 0 if given).

        Returns:
            Dict with the saved workflow.

        Raises:
            MammothValidationError: If *workflow_id* <= 0 or *project_id* <= 0.
        """
        self._check_workflow_id(workflow_id)
        self._check_project_id(project_id)
        ws = self._ws()
        proj = self._proj(project_id)
        body = {"keys": keys, "expected_version": expected_version}
        return await self._client._request_json(
            "POST",
            f"/workspaces/{ws}/projects/{proj}/workflows/{workflow_id}/save",
            json={name: value for name, value in body.items() if value is not None},
        )

    async def duplicate(
        self,
        name: str,
        dataset_ids: _list[int],
        source_workflow_id: int | None = None,
        wait: bool = True,
        timeout: float | None = None,
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """Duplicate a workflow into the same project as a new workflow.

        Copies the workflow's datasets with their rows, views and steps in one background
        job. Send-tos between the copies are recreated; datasets the workflow only joins
        are shared, not copied; automations and outside exports are not copied.

        Args:
            name: Name of the new workflow (1-255 characters).
            dataset_ids: IDs of the datasets to copy (at least one, each > 0).
            source_workflow_id: ID of the workflow being copied (optional).
            wait: Wait for the job to finish (default True). False returns the queued job.
            timeout: Seconds to wait (uses ``client.job_timeout`` if not provided).
            project_id: Project ID (uses client default if not provided; must
                be > 0 if given).

        Returns:
            The queued job dict (``job_id``) when *wait* is False; the finished job
            otherwise, whose ``response`` carries ``workflow_id``.

        Raises:
            MammothValidationError: If *name* or *dataset_ids* are invalid, or *project_id*
                or *source_workflow_id* <= 0.
            MammothJobFailedError: If the job fails (when *wait* is True).
            MammothJobTimeoutError: If the job does not finish in time (when *wait* is True).
        """
        if not isinstance(name, str) or not 1 <= len(name) <= _NAME_MAX:
            raise MammothValidationError(ERR_DUPLICATE_NAME)
        if not dataset_ids or any(
            isinstance(d, bool) or not isinstance(d, int) or d <= 0 for d in dataset_ids
        ):
            raise MammothValidationError(ERR_DUPLICATE_DATASETS)
        if source_workflow_id is not None:
            self._check_workflow_id(source_workflow_id)
        self._check_project_id(project_id)
        ws = self._ws()
        proj = self._proj(project_id)
        body: dict[str, Any] = {"name": name, "dataset_ids": dataset_ids}
        if source_workflow_id is not None:
            body["source_workflow_id"] = source_workflow_id
        queued = await self._client._request_json(
            "POST", f"/workspaces/{ws}/projects/{proj}/workflows/duplicate", json=body
        )
        job_id = queued.get("job_id")
        if not wait or job_id is None:
            return queued
        return await self._client.jobs.wait_for_job(job_id, timeout=timeout)

    async def undo_save(
        self,
        workflow_id: int,
        run_id: str,
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """Undo a workflow's latest finished Save.

        Puts back what that Save built, newest first, as a run of its own
        (``canvas_state.save_run``, kind ``undo``). Refused while a Save runs, for an older
        Save, or when something was built since on what it made. Unsaved changes stay
        discarded.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            run_id: ID of the Save run to undo.
            project_id: Project ID (uses client default if not provided; must
                be > 0 if given).

        Returns:
            Dict with the workflow and its canvas state.

        Raises:
            MammothValidationError: If *workflow_id* or *project_id* <= 0, or *run_id* is empty.
        """
        self._check_workflow_id(workflow_id)
        self._check_run_id(run_id)
        self._check_project_id(project_id)
        ws = self._ws()
        proj = self._proj(project_id)
        return await self._client._request_json(
            "POST",
            f"/workspaces/{ws}/projects/{proj}/workflows/{workflow_id}/save/{run_id}/undo",
        )

    async def cancel_save_step(
        self,
        workflow_id: int,
        run_id: str,
        step: int,
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """Cancel one step of the workflow's running Save.

        The step ends cancelled and the steps that need it are skipped. Best effort: a
        Mammoth job the step started may still finish, so a step that creates something
        is held for a check.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            run_id: ID of the running Save.
            step: Index of the step to cancel (>= 0).
            project_id: Project ID (uses client default if not provided; must
                be > 0 if given).

        Returns:
            Dict with the workflow and its canvas state.

        Raises:
            MammothValidationError: If *workflow_id* or *project_id* <= 0, *run_id* is
                empty or *step* is negative.
        """
        self._check_workflow_id(workflow_id)
        self._check_run_id(run_id)
        if isinstance(step, bool) or not isinstance(step, int) or step < 0:
            raise MammothValidationError(ERR_STEP_NEGATIVE.format(step))
        self._check_project_id(project_id)
        ws = self._ws()
        proj = self._proj(project_id)
        return await self._client._request_json(
            "POST",
            f"/workspaces/{ws}/projects/{proj}/workflows/{workflow_id}/save/{run_id}"
            f"/steps/{step}/cancel",
        )

    async def set_archived(
        self,
        workflow_id: int,
        archived: bool,
        dataset_ids: _list[int] | None = None,
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """Archive a workflow, or bring it back.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            archived: True to archive, False to bring the workflow back.
            dataset_ids: The workflow's datasets now; it reads as active once it
                has others.
            project_id: Project ID (uses client default if not provided; must
                be > 0 if given).

        Returns:
            Dict with the workflow metadata.

        Raises:
            MammothValidationError: If *workflow_id* <= 0 or *project_id* <= 0.
        """
        self._check_workflow_id(workflow_id)
        self._check_project_id(project_id)
        ws = self._ws()
        proj = self._proj(project_id)
        body: dict[str, Any] = {"archived": archived}
        if dataset_ids is not None:
            body["dataset_ids"] = dataset_ids
        return await self._client._request_json(
            "PUT",
            f"/workspaces/{ws}/projects/{proj}/workflows/{workflow_id}/archived",
            json=body,
        )

    async def attach_dataset(
        self,
        workflow_id: int,
        datasource_id: int,
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """Attach a dataset to a workflow.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            datasource_id: ID of the dataset to attach.
            project_id: Project ID (uses client default if not provided; must
                be > 0 if given).

        Returns:
            Dict with the workflow metadata and its skeleton blocks.

        Raises:
            MammothValidationError: If *workflow_id* <= 0 or *project_id* <= 0.
        """
        self._check_workflow_id(workflow_id)
        self._check_project_id(project_id)
        ws = self._ws()
        proj = self._proj(project_id)
        return await self._client._request_json(
            "POST",
            f"/workspaces/{ws}/projects/{proj}/workflows/{workflow_id}/datasets",
            json={"datasource_id": datasource_id},
        )

    async def resolve_held(
        self,
        workflow_id: int,
        key: str,
        built: bool,
        expected_version: int | None = None,
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """Settle a change that a Save held back.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            key: The held change's key.
            built: True when the change is already in Mammoth (it is not built
                again); False to lift the hold so the next Save builds it.
            expected_version: The canvas version the client last read.
            project_id: Project ID (uses client default if not provided; must
                be > 0 if given).

        Returns:
            Dict with the workflow metadata and its skeleton blocks.

        Raises:
            MammothValidationError: If *workflow_id* <= 0 or *project_id* <= 0.
        """
        self._check_workflow_id(workflow_id)
        self._check_project_id(project_id)
        ws = self._ws()
        proj = self._proj(project_id)
        body: dict[str, Any] = {"key": key, "built": built}
        if expected_version is not None:
            body["expected_version"] = expected_version
        return await self._client._request_json(
            "POST",
            f"/workspaces/{ws}/projects/{proj}/workflows/{workflow_id}/held/resolve",
            json=body,
        )

    def _path(self, workflow_id: int, project_id: int | None, tail: str) -> str:
        return workflow_path(self._client, workflow_id, project_id, tail)

    async def step_lines(
        self,
        workflow_id: int,
        view_ids: _list[int],
        *,
        match_keys: bool = False,
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """Read a workflow's steps in plain words, one line per step, in pipeline order.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            view_ids: The workflow's views to read (1 to 200).
            match_keys: Answer only ``joins``: each join on an email or a name and how
                many rows depend on it ignoring capitals and spaces.
            project_id: Project ID (uses client default if not provided).

        Returns:
            Dict of the lines per view; ``pending`` while the model is still writing
            them and ``repeats`` naming steps that do what an earlier step does.

        Raises:
            MammothValidationError: If an id is not positive or *view_ids* is empty.
        """
        _check_ids("view_ids", view_ids)
        params: dict[str, Any] = {"view_ids": ",".join(str(v) for v in view_ids)}
        if match_keys:
            params["match_keys"] = "true"
        return await self._client._request_json(
            "GET", self._path(workflow_id, project_id, "step-lines"), params=params
        )

    async def repeat_counts(self, project_id: int | None = None) -> dict[str, Any]:
        """Count each workflow's groups of steps that repeat an earlier step's work.

        Args:
            project_id: Project ID (uses client default if not provided).

        Returns:
            Workflow id -> number of repeated-step groups, for the whole project.

        Raises:
            MammothValidationError: If *project_id* <= 0.
        """
        self._check_project_id(project_id)
        return await self._client._request_json(
            "GET",
            f"/workspaces/{self._ws()}/projects/{self._proj(project_id)}/workflows/repeat-counts",
        )

    async def before_after(
        self,
        workflow_id: int,
        keys: _list[str],
        project_id: int | None = None,
        for_save: bool = False,
    ) -> dict[str, Any]:
        """Show the first rows before and after drafted steps, changing nothing.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            keys: Pending change keys whose added steps to try, in order.
            project_id: Project ID (uses client default if not provided).
            for_save: Answer as the Save prompt shows it: at most 3 views, on tables the
                caller can see, without the columns each view hides.

        Returns:
            ``{"views": [...]}``: per touched view, the first 5 rows and the row counts
            before and after, the new and gone columns, and a ``noticed`` sentence when
            the result is surprising.

        Raises:
            MammothValidationError: If *keys* is empty or an id is not positive.
        """
        if not isinstance(keys, list) or not keys or not all(isinstance(k, str) for k in keys):
            raise MammothValidationError(ERR_TEXT_EMPTY.format("keys"))
        return await self._client._request_json(
            "GET",
            self._path(workflow_id, project_id, "before-after"),
            params={"keys": ",".join(keys), **({"for_save": "true"} if for_save else {})},
        )

    async def view_values(
        self,
        workflow_id: int,
        view_id: int,
        column: str,
        text: str,
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """Check a filter value against a column before using it.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            view_id: ID of the view (must be > 0).
            column: The column's display name.
            text: The value to look for.
            project_id: Project ID (uses client default if not provided).

        Returns:
            ``{"exact", "near", "rows", "truncated"}``: rows with exactly *text*, up to
            three near values with their rows, rows read (up to 20,000).

        Raises:
            MammothValidationError: If an id is not positive or *column* is empty.
        """
        check_positive_id("view_id", view_id)
        if not isinstance(column, str) or not column:
            raise MammothValidationError(ERR_TEXT_EMPTY.format("column"))
        return await self._client._request_json(
            "GET",
            self._path(workflow_id, project_id, f"views/{view_id}/values"),
            params={"column": column, "text": text},
        )

    async def holds_check(self, workflow_id: int, project_id: int | None = None) -> dict[str, Any]:
        """Look in Mammoth for what each change a Save held back would make.

        A change already built is settled as built, one not there is released for the
        next Save, and one the look cannot settle stays held.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            project_id: Project ID (uses client default if not provided).

        Returns:
            The workflow.

        Raises:
            MammothValidationError: If an id is not positive.
        """
        return await self._client._request_json(
            "POST", self._path(workflow_id, project_id, "holds/check")
        )

    async def sentence_read(
        self,
        workflow_id: int,
        text: str,
        *,
        answers: _list[dict[str, str]] | None = None,
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """Read the workflow's edited sentence: what it says it does.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            text: The edited sentence (1 to 2000 characters).
            answers: Answers to the questions asked about it so far,
                ``{"question", "answer"}`` each.
            project_id: Project ID (uses client default if not provided).

        Returns:
            ``outcome``: ``same`` (kept as the sentence), ``change`` (steps proposed as
            unsaved changes; a Save builds them), ``ask`` (``asks`` to answer) or
            ``unclear`` (``why``); with ``steps`` and the ``workflow``.

        Raises:
            MammothValidationError: If *text* is empty or an id is not positive.
        """
        if not isinstance(text, str) or not text.strip():
            raise MammothValidationError(ERR_TEXT_EMPTY.format("text"))
        body: dict[str, Any] = {"text": text}
        if answers:
            body["answers"] = answers
        return await self._client._request_json(
            "POST", self._path(workflow_id, project_id, "sentence"), json=body
        )

    async def sentence_ask_dismiss(
        self, workflow_id: int, project_id: int | None = None
    ) -> dict[str, Any]:
        """Dismiss the question the sentence's reading is waiting on.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            project_id: Project ID (uses client default if not provided).

        Returns:
            The workflow.

        Raises:
            MammothValidationError: If an id is not positive.
        """
        return await self._client._request_json(
            "DELETE", self._path(workflow_id, project_id, "sentence/ask")
        )

    async def swap_fit(
        self,
        workflow_id: int,
        view_id: int,
        dataset_ids: _list[int],
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """Check which tables could stand in for the one a view's steps read.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            view_id: The view whose steps read the workflow's table.
            dataset_ids: The tables to check (1 to 200).
            project_id: Project ID (uses client default if not provided).

        Returns:
            ``{"fits": {dataset_id: ...}}``: each table fits, is renamed (columns
            matched under other names), has a column ``to_pick`` or is ``too_different``.

        Raises:
            MammothValidationError: If an id is not positive or *dataset_ids* is empty.
        """
        check_positive_id("view_id", view_id)
        _check_ids("dataset_ids", dataset_ids)
        return await self._client._request_json(
            "POST",
            self._path(workflow_id, project_id, "swap/fit"),
            json={"view_id": view_id, "dataset_ids": dataset_ids},
        )

    async def swap(
        self,
        workflow_id: int,
        view_id: int,
        dataset_id: int,
        *,
        picks: dict[str, str] | None = None,
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """Make the workflow read another table from now on (Use another table).

        Held on the workflow (``canvas_state.swap`` status ``held``) while a column is
        still to pick; else carried out in the background (``running``, then ``done``
        or ``failed``). ``swap_undo`` puts it back.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            view_id: The view whose steps read the workflow's table.
            dataset_id: The table to read instead.
            picks: For a column the steps read that the table lacks: the table's column
                to read instead.
            project_id: Project ID (uses client default if not provided).

        Returns:
            The workflow.

        Raises:
            MammothValidationError: If an id is not positive.
        """
        check_positive_id("view_id", view_id)
        check_positive_id("dataset_id", dataset_id)
        body: dict[str, Any] = {"view_id": view_id, "dataset_id": dataset_id}
        if picks:
            body["picks"] = picks
        return await self._client._request_json(
            "POST", self._path(workflow_id, project_id, "swap"), json=body
        )

    async def swap_cancel(self, workflow_id: int, project_id: int | None = None) -> dict[str, Any]:
        """Cancel a table swap held for a column pick.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            project_id: Project ID (uses client default if not provided).

        Returns:
            The workflow.

        Raises:
            MammothValidationError: If an id is not positive.
        """
        return await self._client._request_json(
            "DELETE", self._path(workflow_id, project_id, "swap")
        )

    async def swap_undo(self, workflow_id: int, project_id: int | None = None) -> dict[str, Any]:
        """Undo the last table swap in the background.

        Puts the steps back on the table read before, moves its sends back and trashes
        the view the swap made.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            project_id: Project ID (uses client default if not provided).

        Returns:
            The workflow.

        Raises:
            MammothValidationError: If an id is not positive.
        """
        return await self._client._request_json(
            "POST", self._path(workflow_id, project_id, "swap/undo")
        )

    # --- Workflows API: what can run, and how a run went ------------------------------------

    async def list_runnable(self, project_id: int | None = None) -> _list[dict[str, Any]]:
        """List the workflows you can run, newest first.

        Only workflows whose every table you can see are listed.

        Args:
            project_id: Project ID (uses client default if not provided; must
                be > 0 if given).

        Returns:
            List of dicts with ``workflow_id``, ``name``, ``purpose``, ``running`` and
            ``last_run`` (a run status, or None if it never ran).

        Raises:
            MammothValidationError: If *project_id* <= 0.
        """
        self._check_project_id(project_id)
        ws = self._ws()
        proj = self._proj(project_id)
        return await self._client._request_list(
            "GET", f"/workspaces/{ws}/projects/{proj}/workflows/runnable"
        )

    async def run_status(
        self,
        workflow_id: int,
        run_id: str,
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """Read a workflow run's status.

        ``status`` is ``running`` until the run settles, then ``success`` or ``failure``
        (with ``reason`` and ``explanation``). A run id just returned by
        ``client.workflow_triggers.run`` can answer 404 for a few seconds, until its run begins.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            run_id: The run's id, from ``client.workflow_triggers.run`` or :meth:`list_runnable`.
            project_id: Project ID (uses client default if not provided; must
                be > 0 if given).

        Returns:
            Dict with ``run_id``, ``workflow_id``, ``trigger``, ``status``, ``started_at``,
            ``finished_at``, ``seconds``, ``reason``, ``explanation``, ``rows_out`` and
            ``summary``.

        Raises:
            MammothValidationError: If *workflow_id* or *project_id* <= 0, or *run_id* is empty.
        """
        self._check_run_id(run_id)
        return await self._client._request_json(
            "GET", self._path(workflow_id, project_id, f"runs/{run_id}")
        )

    async def run_result(
        self,
        workflow_id: int,
        run_id: str,
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """Read a workflow run's result: its status, its report and the tables it ends in.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            run_id: The run's id.
            project_id: Project ID (uses client default if not provided; must
                be > 0 if given).

        Returns:
            The :meth:`run_status` fields plus ``report_lines`` (what the run read, changed and
            produced), ``report`` (its counts) and ``outputs`` (each with ``view_id``,
            ``dataset_id``, ``name``, ``app_url`` and ``data_path``).

        Raises:
            MammothValidationError: If *workflow_id* or *project_id* <= 0, or *run_id* is empty.
        """
        self._check_run_id(run_id)
        return await self._client._request_json(
            "GET", self._path(workflow_id, project_id, f"runs/{run_id}/result")
        )

    # ------------------------------------------------------------------
    # Drafts, file matches, health and people across the project
    # ------------------------------------------------------------------

    async def draft_list(self, project_id: int | None = None) -> _list[dict[str, Any]]:
        """List the project's New workflow drafts.

        Args:
            project_id: Project ID (uses client default if not provided; must be > 0 if given).

        Returns:
            List of draft summaries.

        Raises:
            MammothValidationError: If *project_id* <= 0.
        """
        self._check_project_id(project_id)
        ws = self._ws()
        proj = self._proj(project_id)
        return await self._client._request_list(
            "GET", f"/workspaces/{ws}/projects/{proj}/workflows/drafts"
        )

    async def draft_get(self, draft_id: str, project_id: int | None = None) -> dict[str, Any]:
        """Open a New workflow draft.

        Args:
            draft_id: The draft's id (a UUID).
            project_id: Project ID (uses client default if not provided; must be > 0 if given).

        Returns:
            The draft: its ``state`` and ``version``.

        Raises:
            MammothValidationError: If *draft_id* is empty or *project_id* <= 0.
        """
        _check_token("draft_id", draft_id)
        self._check_project_id(project_id)
        ws = self._ws()
        proj = self._proj(project_id)
        return await self._client._request_json(
            "GET", f"/workspaces/{ws}/projects/{proj}/workflows/drafts/{draft_id}"
        )

    async def draft_save(
        self,
        draft_id: str,
        state: dict[str, Any],
        *,
        expected_version: int | None = None,
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """Save a New workflow draft, creating it when *expected_version* is left out.

        Args:
            draft_id: The draft's id (a UUID you choose when creating it).
            state: The New workflow page as it was left: words, attached tables, the read-back
                and answers.
            expected_version: The version last read. Omit it to create the draft. The save is
                refused (409) when someone else saved since, or when the draft exists and no
                version is given.
            project_id: Project ID (uses client default if not provided; must be > 0 if given).

        Returns:
            The saved draft, with its new ``version``.

        Raises:
            MammothValidationError: If *draft_id* is empty, *state* is not a dict or
                *project_id* <= 0.
        """
        _check_token("draft_id", draft_id)
        if not isinstance(state, dict):
            raise MammothValidationError(ERR_STATE)
        body: dict[str, Any] = {"state": state}
        if expected_version is not None:
            body["expected_version"] = expected_version
        self._check_project_id(project_id)
        ws = self._ws()
        proj = self._proj(project_id)
        return await self._client._request_json(
            "PUT", f"/workspaces/{ws}/projects/{proj}/workflows/drafts/{draft_id}", json=body
        )

    async def draft_delete(self, draft_id: str, project_id: int | None = None) -> dict[str, Any]:
        """Delete a New workflow draft.

        Args:
            draft_id: The draft's id (a UUID).
            project_id: Project ID (uses client default if not provided; must be > 0 if given).

        Returns:
            An empty dict (the server answers 204).

        Raises:
            MammothValidationError: If *draft_id* is empty or *project_id* <= 0.
        """
        _check_token("draft_id", draft_id)
        self._check_project_id(project_id)
        ws = self._ws()
        proj = self._proj(project_id)
        return await self._client._request_json(
            "DELETE", f"/workspaces/{ws}/projects/{proj}/workflows/drafts/{draft_id}"
        )

    async def file_matches(
        self,
        *,
        dataset_id: int | None = None,
        file_object_id: int | None = None,
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """Find the saved workflows a file or table can stand in for, best first.

        Costs no AI and changes nothing.

        Args:
            dataset_id: A table read from a file.
            file_object_id: An uploaded file.
            project_id: Project ID (uses client default if not provided; must be > 0 if given).

        Returns:
            Dict whose ``fits`` can run with it, ``near`` have columns new, renamed or missing,
            and ``read_same_way`` is a PDF an earlier read made tables for.

        Raises:
            MammothValidationError: If *project_id* <= 0.
        """
        body: dict[str, Any] = {}
        if dataset_id is not None:
            body["dataset_id"] = dataset_id
        if file_object_id is not None:
            body["file_object_id"] = file_object_id
        self._check_project_id(project_id)
        ws = self._ws()
        proj = self._proj(project_id)
        return await self._client._request_json(
            "POST", f"/workspaces/{ws}/projects/{proj}/workflows/file-matches", json=body
        )

    async def health_scores(self, project_id: int | None = None) -> dict[str, Any]:
        """Read the health score of each workflow in a project.

        Each workflow has a 0-100 ``score`` and a ``grade`` (good, fair, poor) from three
        parts: ``fresh``, ``reliable`` and ``clean``; ``worst`` names the one that cost most.

        Args:
            project_id: Project ID (uses client default if not provided; must be > 0 if given).

        Returns:
            The scores of the workflows the caller can see.

        Raises:
            MammothValidationError: If *project_id* <= 0.
        """
        self._check_project_id(project_id)
        ws = self._ws()
        proj = self._proj(project_id)
        return await self._client._request_json(
            "GET", f"/workspaces/{ws}/projects/{proj}/workflows/health"
        )

    async def health_least(self, *, limit: int | None = None) -> dict[str, Any]:
        """List the workspace's least healthy workflows, worst first, each with its project.

        Workflows with nothing to score yet, or at full marks, are left out.

        Args:
            limit: How many to return (1 to 50; the server's default is 10).

        Returns:
            Dict with the workflows and ``scored``, how many workflows have a score.
        """
        ws = self._ws()
        return await self._client._request_json(
            "GET", f"/workspaces/{ws}/workflows/health", params=_given({"limit": limit})
        )

    async def people_list(self, project_id: int | None = None) -> dict[str, Any]:
        """Read the owner and watchers of every workflow in a project.

        Args:
            project_id: Project ID (uses client default if not provided; must be > 0 if given).

        Returns:
            Per workflow: ``owner_id`` (null when its owner left), ``watcher_ids`` and
            ``needs_owner``.

        Raises:
            MammothValidationError: If *project_id* <= 0.
        """
        self._check_project_id(project_id)
        ws = self._ws()
        proj = self._proj(project_id)
        return await self._client._request_json(
            "GET", f"/workspaces/{ws}/projects/{proj}/workflows/people"
        )

    async def audit_csv_all(
        self,
        *,
        from_time: str | None = None,
        to_time: str | None = None,
        kinds: str | None = None,
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """Download every workflow's audit trail in a project as one CSV.

        At most 10,000 rows, each with its workflow. History goes back as far as the plan
        keeps the activity log.

        Args:
            from_time: ISO time to start from (sent as ``from``).
            to_time: ISO time to stop before (sent as ``to``; not included).
            kinds: Comma-separated kinds: save, run, approval, swap, schedule, people,
                production, sent_once.
            project_id: Project ID (uses client default if not provided; must be > 0 if given).

        Returns:
            The binary artifact summary (``content_type``, ``size_bytes``, ``sha256`` and
            ``text`` or ``content_base64``).

        Raises:
            MammothValidationError: If *project_id* <= 0.
        """
        params = _given({"from": from_time, "to": to_time, "kinds": kinds})
        self._check_project_id(project_id)
        ws = self._ws()
        proj = self._proj(project_id)
        return await self._client._request_binary(
            "GET", f"/workspaces/{ws}/projects/{proj}/workflows/audit.csv", params=params
        )

    # ------------------------------------------------------------------
    # Approval steps, audit trail, drop-start and email-in
    # ------------------------------------------------------------------

    async def approval_list(
        self, workflow_id: int, project_id: int | None = None
    ) -> dict[str, Any]:
        """List the approval steps waiting in a workflow.

        Each step shows its rows (at most 50, with how many there are), when it started
        waiting, its time limit and whether the caller may answer it (the owner, a project
        admin, or a watcher who can edit the table).

        Args:
            workflow_id: ID of the workflow (must be > 0).
            project_id: Project ID (uses client default if not provided).

        Returns:
            The waiting approval steps.

        Raises:
            MammothValidationError: If an id is not positive.
        """
        return await self._client._request_json(
            "GET", self._path(workflow_id, project_id, "approvals")
        )

    async def approval_answer(
        self,
        workflow_id: int,
        checkpoint_id: int,
        decision: str,
        *,
        note: str | None = None,
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """Answer an approval step: approve lets the run go on, reject ends it as failed.

        Who answered and when is kept on the step and the run. The server refuses (403) anyone
        who may not answer, and (409) when someone answered first.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            checkpoint_id: ID of the approval step (must be > 0).
            decision: ``approve`` or ``reject``.
            note: Why, in a few words (up to 2000 characters); kept with the answer.
            project_id: Project ID (uses client default if not provided).

        Returns:
            The answer, as the server records it.

        Raises:
            MammothValidationError: If an id is not positive or *decision* is not valid.
        """
        check_positive_id("checkpoint_id", checkpoint_id)
        _check_choice("decision", decision, APPROVAL_DECISIONS)
        body: dict[str, Any] = {"decision": decision}
        if note is not None:
            body["note"] = note
        return await self._client._request_json(
            "POST",
            self._path(workflow_id, project_id, f"approvals/{checkpoint_id}"),
            json=body,
        )

    async def audit(
        self,
        workflow_id: int,
        *,
        from_time: str | None = None,
        to_time: str | None = None,
        kinds: str | None = None,
        cursor: str | None = None,
        limit: int | None = None,
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """Read a workflow's audit trail, newest first.

        It shows who saved, ran, swapped a table, changed the schedule or people and answered
        an approval, and when. Nothing names a table the caller cannot see.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            from_time: ISO time to start from (sent as ``from``).
            to_time: ISO time to stop before (sent as ``to``; not included).
            kinds: Comma-separated kinds: save, run, approval, swap, schedule, people,
                production, sent_once.
            cursor: The ``next_cursor`` of the previous page.
            limit: Entries per page (1 to 200; the server's default is 50).
            project_id: Project ID (uses client default if not provided).

        Returns:
            One page of entries and ``next_cursor``.

        Raises:
            MammothValidationError: If an id is not positive.
        """
        params = _given(
            {
                "from": from_time,
                "to": to_time,
                "kinds": kinds,
                "cursor": cursor,
                "limit": limit,
            }
        )
        return await self._client._request_json(
            "GET", self._path(workflow_id, project_id, "audit"), params=params
        )

    async def audit_csv(
        self,
        workflow_id: int,
        *,
        from_time: str | None = None,
        to_time: str | None = None,
        kinds: str | None = None,
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """Download a workflow's audit trail as CSV (at most 10,000 rows).

        Args:
            workflow_id: ID of the workflow (must be > 0).
            from_time: ISO time to start from (sent as ``from``).
            to_time: ISO time to stop before (sent as ``to``; not included).
            kinds: Comma-separated kinds: save, run, approval, swap, schedule, people,
                production, sent_once.
            project_id: Project ID (uses client default if not provided).

        Returns:
            The binary artifact summary (``content_type``, ``size_bytes``, ``sha256`` and
            ``text`` or ``content_base64``).

        Raises:
            MammothValidationError: If an id is not positive.
        """
        params = _given({"from": from_time, "to": to_time, "kinds": kinds})
        return await self._client._request_binary(
            "GET", self._path(workflow_id, project_id, "audit.csv"), params=params
        )

    async def drop_start_get(
        self, workflow_id: int, project_id: int | None = None
    ) -> dict[str, Any]:
        """Read whether a workflow that runs when a file is dropped on it is paused.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            project_id: Project ID (uses client default if not provided).

        Returns:
            Dict with ``paused`` and ``start`` (``drop``, ``email`` or null).

        Raises:
            MammothValidationError: If an id is not positive.
        """
        return await self._client._request_json(
            "GET", self._path(workflow_id, project_id, "drop-start")
        )

    async def drop_start_set(
        self, workflow_id: int, paused: bool, project_id: int | None = None
    ) -> dict[str, Any]:
        """Pause or resume a workflow that runs when a file is dropped on it.

        While paused, no door offers or runs the workflow for a new file, and
        ``run_with_file`` is refused (409). The server answers 409 for a workflow that does
        not start from a dropped file.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            paused: True to pause, False to resume.
            project_id: Project ID (uses client default if not provided).

        Returns:
            Dict with ``paused`` and ``start``.

        Raises:
            MammothValidationError: If an id is not positive.
        """
        return await self._client._request_json(
            "PUT",
            self._path(workflow_id, project_id, "drop-start"),
            json={"paused": bool(paused)},
        )

    async def email_get(self, workflow_id: int, project_id: int | None = None) -> dict[str, Any]:
        """Read a workflow's email-in: its address, allowed senders and held emails.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            project_id: Project ID (uses client default if not provided).

        Returns:
            The email-in spec.

        Raises:
            MammothValidationError: If an id is not positive.
        """
        return await self._client._request_json("GET", self._path(workflow_id, project_id, "email"))

    async def email_create(self, workflow_id: int, project_id: int | None = None) -> dict[str, Any]:
        """Give a workflow an email address, so a mailed file can start it.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            project_id: Project ID (uses client default if not provided).

        Returns:
            The email-in spec, with the new address.

        Raises:
            MammothValidationError: If an id is not positive.
        """
        return await self._client._request_json(
            "POST", self._path(workflow_id, project_id, "email")
        )

    async def email_set(
        self, workflow_id: int, on: bool, project_id: int | None = None
    ) -> dict[str, Any]:
        """Turn a workflow's email-in on or off.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            on: True to take mail, False to stop.
            project_id: Project ID (uses client default if not provided).

        Returns:
            The email-in spec.

        Raises:
            MammothValidationError: If an id is not positive.
        """
        return await self._client._request_json(
            "PUT", self._path(workflow_id, project_id, "email"), json={"on": bool(on)}
        )

    async def email_new(self, workflow_id: int, project_id: int | None = None) -> dict[str, Any]:
        """Give a workflow a new email address.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            project_id: Project ID (uses client default if not provided).

        Returns:
            The email-in spec, with the new address.

        Raises:
            MammothValidationError: If an id is not positive.
        """
        return await self._client._request_json(
            "POST", self._path(workflow_id, project_id, "email/new")
        )

    async def email_sender_remove(
        self, workflow_id: int, sender: str, project_id: int | None = None
    ) -> dict[str, Any]:
        """Stop taking a workflow's email from a sender.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            sender: The sender's email address (3 to 320 characters).
            project_id: Project ID (uses client default if not provided).

        Returns:
            The email-in spec.

        Raises:
            MammothValidationError: If an id is not positive or *sender* is empty.
        """
        if not isinstance(sender, str) or not sender.strip():
            raise MammothValidationError(ERR_TEXT_EMPTY.format("sender"))
        return await self._client._request_json(
            "POST",
            self._path(workflow_id, project_id, "email/senders/remove"),
            json={"sender": sender},
        )

    async def email_allow(
        self, workflow_id: int, email_id: int, project_id: int | None = None
    ) -> dict[str, Any]:
        """Allow the sender of a held email.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            email_id: ID of the held email, from ``email_get`` (must be > 0).
            project_id: Project ID (uses client default if not provided).

        Returns:
            The email-in spec.

        Raises:
            MammothValidationError: If an id is not positive.
        """
        check_positive_id("email_id", email_id)
        return await self._client._request_json(
            "POST", self._path(workflow_id, project_id, f"email/{email_id}/allow")
        )

    async def email_leave_out(
        self, workflow_id: int, email_id: int, project_id: int | None = None
    ) -> dict[str, Any]:
        """Leave a waiting email out, so it never runs the workflow.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            email_id: ID of the waiting email, from ``email_get`` (must be > 0).
            project_id: Project ID (uses client default if not provided).

        Returns:
            The email-in spec.

        Raises:
            MammothValidationError: If an id is not positive.
        """
        check_positive_id("email_id", email_id)
        return await self._client._request_json(
            "POST", self._path(workflow_id, project_id, f"email/{email_id}/leave-out")
        )

    async def email_use(
        self,
        workflow_id: int,
        email_id: int,
        picks: _list[str | int],
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """Say which source each emailed file replaces.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            email_id: ID of the waiting email, from ``email_get`` (must be > 0).
            picks: One pick per emailed file (1 to 20): a source id or a name, as
                ``email_get`` offers it.
            project_id: Project ID (uses client default if not provided).

        Returns:
            The email-in spec.

        Raises:
            MammothValidationError: If an id is not positive or *picks* is empty.
        """
        check_positive_id("email_id", email_id)
        if not isinstance(picks, list) or not picks:
            raise MammothValidationError(ERR_PICKS)
        return await self._client._request_json(
            "POST",
            self._path(workflow_id, project_id, f"email/{email_id}/use"),
            json={"picks": picks},
        )

    # ------------------------------------------------------------------
    # Charts, for-each, name suggestion and people
    # ------------------------------------------------------------------

    async def chart_feed_offer(
        self, workflow_id: int, dashboard_id: int, project_id: int | None = None
    ) -> dict[str, Any]:
        """Check whether a chart of a dashboard may be pointed at this workflow's result.

        The offer is for the dashboard's editors only.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            dashboard_id: ID of the dashboard (must be > 0).
            project_id: Project ID (uses client default if not provided).

        Returns:
            The offer.

        Raises:
            MammothValidationError: If an id is not positive.
        """
        check_positive_id("dashboard_id", dashboard_id)
        return await self._client._request_json(
            "GET",
            self._path(workflow_id, project_id, "feed-chart"),
            params={"dashboard_id": dashboard_id},
        )

    async def chart_feed(
        self,
        workflow_id: int,
        dashboard_id: int,
        figure_id: str,
        view_id: int,
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """Point one chart of a dashboard at a view of this workflow.

        Makes one new board version on the current head, then bakes it. The caller must be
        able to edit the dashboard and see the view.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            dashboard_id: ID of the dashboard (must be > 0).
            figure_id: ID of the chart on the dashboard (1 to 200 characters).
            view_id: ID of the workflow's result view the chart should read (must be > 0).
            project_id: Project ID (uses client default if not provided).

        Returns:
            The result, with the new board version.

        Raises:
            MammothValidationError: If an id is not positive or *figure_id* is empty.
        """
        check_positive_id("dashboard_id", dashboard_id)
        check_positive_id("view_id", view_id)
        if not isinstance(figure_id, str) or not figure_id.strip():
            raise MammothValidationError(ERR_TEXT_EMPTY.format("figure_id"))
        return await self._client._request_json(
            "POST",
            self._path(workflow_id, project_id, "feed-chart"),
            json={"dashboard_id": dashboard_id, "figure_id": figure_id, "view_id": view_id},
        )

    async def for_each_get(self, workflow_id: int, project_id: int | None = None) -> dict[str, Any]:
        """Read the values a workflow runs for, one run each.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            project_id: Project ID (uses client default if not provided).

        Returns:
            The for-each spec.

        Raises:
            MammothValidationError: If an id is not positive.
        """
        return await self._client._request_json(
            "GET", self._path(workflow_id, project_id, "for-each")
        )

    async def for_each_set(
        self,
        workflow_id: int,
        name: str,
        *,
        column: str | None = None,
        on_schedule: bool | None = None,
        param_type: str | None = None,
        send_to: _list[str | _list[int]] | None = None,
        values: _list[str] | None = None,
        view_id: int | None = None,
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """Set the values a workflow runs for (one run per value).

        Args:
            workflow_id: ID of the workflow (must be > 0).
            name: The parameter's name.
            column: Column of *view_id* to take the values from (up to 200 characters).
            on_schedule: True to run for each value when the schedule fires.
            param_type: ``TEXT``, ``NUMERIC`` or ``DATE`` (the server's default is ``TEXT``).
            send_to: Who gets each run's result (up to 50 entries).
            values: The values to run for (up to 100).
            view_id: ID of the view to take *column* from.
            project_id: Project ID (uses client default if not provided).

        Returns:
            The for-each spec.

        Raises:
            MammothValidationError: If an id is not positive, *name* is empty or *param_type*
                is not valid.
        """
        if not isinstance(name, str) or not name.strip():
            raise MammothValidationError(ERR_TEXT_EMPTY.format("name"))
        if param_type is not None:
            _check_choice("param_type", param_type, FOR_EACH_TYPES)
        body: dict[str, Any] = {"name": name}
        optional: dict[str, Any] = {
            "column": column,
            "on_schedule": on_schedule,
            "param_type": param_type,
            "send_to": send_to,
            "values": values,
            "view_id": view_id,
        }
        body.update({key: value for key, value in optional.items() if value is not None})
        return await self._client._request_json(
            "PUT", self._path(workflow_id, project_id, "for-each"), json=body
        )

    async def for_each_delete(
        self, workflow_id: int, project_id: int | None = None
    ) -> dict[str, Any]:
        """Stop running a workflow for each value.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            project_id: Project ID (uses client default if not provided).

        Returns:
            An empty dict (the server answers 204).

        Raises:
            MammothValidationError: If an id is not positive.
        """
        return await self._client._request_json(
            "DELETE", self._path(workflow_id, project_id, "for-each")
        )

    async def for_each_run(self, workflow_id: int, project_id: int | None = None) -> dict[str, Any]:
        """Run a workflow once for each of its for-each values.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            project_id: Project ID (uses client default if not provided).

        Returns:
            Dict with ``run_id`` (the server answers 202).

        Raises:
            MammothValidationError: If an id is not positive.
        """
        return await self._client._request_json(
            "POST", self._path(workflow_id, project_id, "for-each/run")
        )

    async def for_each_values(
        self,
        workflow_id: int,
        view_id: int,
        column: str,
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """List a column's values a workflow could run for.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            view_id: ID of the view that holds the column (must be > 0).
            column: The column's name (1 to 200 characters).
            project_id: Project ID (uses client default if not provided).

        Returns:
            The column's values.

        Raises:
            MammothValidationError: If an id is not positive or *column* is empty.
        """
        check_positive_id("view_id", view_id)
        if not isinstance(column, str) or not column.strip():
            raise MammothValidationError(ERR_TEXT_EMPTY.format("column"))
        return await self._client._request_json(
            "GET",
            self._path(workflow_id, project_id, "for-each/values"),
            params={"view_id": view_id, "column": column},
        )

    async def name_suggestion_get(
        self, workflow_id: int, project_id: int | None = None
    ) -> dict[str, Any]:
        """Read a better name for a workflow that is named after its file.

        ``name`` is null for a name a person typed, after Not now, and when no good name was
        found.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            project_id: Project ID (uses client default if not provided).

        Returns:
            The suggestion.

        Raises:
            MammothValidationError: If an id is not positive.
        """
        return await self._client._request_json(
            "GET", self._path(workflow_id, project_id, "name-suggestion")
        )

    async def name_suggestion_dismiss(
        self, workflow_id: int, project_id: int | None = None
    ) -> dict[str, Any]:
        """Say Not now: stop offering a name for this workflow.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            project_id: Project ID (uses client default if not provided).

        Returns:
            An empty dict (the server answers 204).

        Raises:
            MammothValidationError: If an id is not positive.
        """
        return await self._client._request_json(
            "DELETE", self._path(workflow_id, project_id, "name-suggestion")
        )

    async def people_get(self, workflow_id: int, project_id: int | None = None) -> dict[str, Any]:
        """Read a workflow's owner and watchers.

        Also says whether it needs a new owner, whether the caller may hand it over (its owner
        or a project admin) and the ``members`` who may be picked.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            project_id: Project ID (uses client default if not provided).

        Returns:
            The workflow's people.

        Raises:
            MammothValidationError: If an id is not positive.
        """
        return await self._client._request_json(
            "GET", self._path(workflow_id, project_id, "people")
        )

    async def owner_set(
        self, workflow_id: int, user_id: int, project_id: int | None = None
    ) -> dict[str, Any]:
        """Hand a workflow over to a project member who can see it.

        Only its owner or a project admin may. The server answers 403 for anyone else and 422
        for someone who cannot be picked.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            user_id: ID of the new owner (must be > 0).
            project_id: Project ID (uses client default if not provided).

        Returns:
            The workflow's people.

        Raises:
            MammothValidationError: If an id is not positive.
        """
        check_positive_id("user_id", user_id)
        return await self._client._request_json(
            "PUT", self._path(workflow_id, project_id, "people/owner"), json={"user_id": user_id}
        )

    async def watcher_add(
        self, workflow_id: int, user_id: int, project_id: int | None = None
    ) -> dict[str, Any]:
        """Add a watcher to a workflow (watching twice is watching once).

        Anyone may watch it themselves; its owner or a project admin may add any member who
        can see it.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            user_id: ID of the member who watches (must be > 0).
            project_id: Project ID (uses client default if not provided).

        Returns:
            The workflow's people.

        Raises:
            MammothValidationError: If an id is not positive.
        """
        check_positive_id("user_id", user_id)
        return await self._client._request_json(
            "PUT", self._path(workflow_id, project_id, f"people/watchers/{user_id}")
        )

    async def watcher_remove(
        self, workflow_id: int, user_id: int, project_id: int | None = None
    ) -> dict[str, Any]:
        """Stop a member watching a workflow.

        Anyone may stop watching it themselves; its owner or a project admin may remove any
        watcher.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            user_id: ID of the member who stops watching (must be > 0).
            project_id: Project ID (uses client default if not provided).

        Returns:
            The workflow's people.

        Raises:
            MammothValidationError: If an id is not positive.
        """
        check_positive_id("user_id", user_id)
        return await self._client._request_json(
            "DELETE", self._path(workflow_id, project_id, f"people/watchers/{user_id}")
        )

    # ------------------------------------------------------------------
    # Production, review, promote
    # ------------------------------------------------------------------

    async def production_set(
        self, workflow_id: int, on: bool, project_id: int | None = None
    ) -> dict[str, Any]:
        """Mark a workflow as in production, or take the mark off.

        Only its owner or a project admin may (403 for anyone else). In production, Save,
        undo, a table swap and schedule changes are refused to anyone else, who sends the
        changes for review (``review_request``); the agent's changes always wait for the
        owner.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            on: True so its changes go live only when its owner or a project admin applies
                them; False so anyone who may edit it saves as before.
            project_id: Project ID (uses client default if not provided).

        Returns:
            The workflow.

        Raises:
            MammothValidationError: If an id is not positive.
        """
        return await self._client._request_json(
            "PUT", self._path(workflow_id, project_id, "production"), json={"on": bool(on)}
        )

    async def promote(self, workflow_id: int, project_id: int | None = None) -> dict[str, Any]:
        """Promote a copy made with ``duplicate`` onto its original.

        Stages, on the original workflow, the step changes that give its views the copy's
        steps. Nothing is built until the original is saved; that Save becomes a version of
        the original. The server answers 422 when this workflow is not such a copy, or the
        original already has the copy's steps.

        Args:
            workflow_id: ID of the copy (must be > 0).
            project_id: Project ID (uses client default if not provided).

        Returns:
            Dict with the original's ``workflow_id`` and the staged changes.

        Raises:
            MammothValidationError: If an id is not positive.
        """
        return await self._client._request_json(
            "POST", self._path(workflow_id, project_id, "promote")
        )

    async def review_request(
        self,
        workflow_id: int,
        *,
        keys: _list[str] | None = None,
        note: str | None = None,
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """Send a workflow's unsaved changes to its owner for review.

        The owner and watchers are told. One request is open at a time; a new one also holds
        the open one's changes. The server answers 409 when the workflow is not in production
        and 422 when none of the changes are left.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            keys: The pending change keys to send; all of them when omitted.
            note: What the owner should know (up to 500 characters).
            project_id: Project ID (uses client default if not provided).

        Returns:
            The workflow, with the review in ``canvas_state.review``.

        Raises:
            MammothValidationError: If an id is not positive.
        """
        body: dict[str, Any] = {}
        if keys is not None:
            body["keys"] = keys
        if note is not None:
            body["note"] = note
        return await self._client._request_json(
            "POST", self._path(workflow_id, project_id, "review"), json=body
        )

    async def review_apply(
        self,
        workflow_id: int,
        review_id: str,
        *,
        expected_version: int | None = None,
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """Apply a review request: Save its changes that are still unsaved.

        Only the owner or a project admin may. The Save runs in the background like any Save;
        the version it makes notes who approved it and who asked, and whoever asked is told.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            review_id: ID of the review request, from the workflow's ``canvas_state.review``.
            expected_version: The canvas version the owner last read.
            project_id: Project ID (uses client default if not provided).

        Returns:
            The workflow, with its Save in progress.

        Raises:
            MammothValidationError: If an id is not valid.
        """
        _check_token("review_id", review_id)
        body: dict[str, Any] = {}
        if expected_version is not None:
            body["expected_version"] = expected_version
        return await self._client._request_json(
            "POST", self._path(workflow_id, project_id, f"review/{review_id}/apply"), json=body
        )

    async def review_decline(
        self,
        workflow_id: int,
        review_id: str,
        *,
        note: str | None = None,
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """Decline a review request: its changes leave the unsaved changes.

        Only the owner or a project admin may. Whoever asked is told, with the note.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            review_id: ID of the review request, from the workflow's ``canvas_state.review``.
            note: Why, in a few words (up to 500 characters).
            project_id: Project ID (uses client default if not provided).

        Returns:
            The workflow.

        Raises:
            MammothValidationError: If an id is not valid.
        """
        _check_token("review_id", review_id)
        body: dict[str, Any] = {}
        if note is not None:
            body["note"] = note
        return await self._client._request_json(
            "POST", self._path(workflow_id, project_id, f"review/{review_id}/decline"), json=body
        )

    # ------------------------------------------------------------------
    # Runs: start, summaries, comparison and report delivery
    # ------------------------------------------------------------------

    async def run_now(
        self,
        workflow_id: int,
        project_id: int | None = None,
        *,
        wait: bool = False,
        timeout: float = 600.0,
    ) -> dict[str, Any]:
        """Run a workflow now.

        The server answers as soon as it has started the run; with *wait* this follows
        Recent runs until the run ends, as ``client.workflow_triggers.run`` does.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            project_id: Project ID (uses client default if not provided).
            wait: Poll Recent runs until the run ends or *timeout* passes.
            timeout: Seconds to wait when *wait* is true.

        Returns:
            Dict with ``run_id`` and ``already_running`` (the server answers 202); with
            *wait*, also ``run`` (the Recent runs row, or ``None`` before it shows) and
            ``result``: ``running`` when the wait ended first, else how the run ended.

        Raises:
            MammothValidationError: If an id is not positive or *timeout* is negative.
        """
        if wait:
            return await self._client.workflow_triggers.run(
                workflow_id, wait=True, timeout=timeout, project_id=project_id
            )
        return await self._client._request_json("POST", self._path(workflow_id, project_id, "run"))

    async def start(
        self,
        workflow_id: int,
        *,
        callback_url: str | None = None,
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """Start a workflow run, optionally with a signed callback when it ends.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            callback_url: A public https URL (up to 2000 characters). When the run ends,
                Mammoth POSTs a small signed JSON there; check it with
                :func:`mammoth.verify_callback`. Five seconds a try, two tries, no redirects.
            project_id: Project ID (uses client default if not provided).

        Returns:
            Dict with ``run_id``; with *callback_url*, also ``callback_secret`` (shown only
            here).

        Raises:
            MammothValidationError: If an id is not positive or *callback_url* is empty.
        """
        body: dict[str, Any] = {}
        if callback_url is not None:
            if not isinstance(callback_url, str) or not callback_url.strip():
                raise MammothValidationError(ERR_TEXT_EMPTY.format("callback_url"))
            body["callback_url"] = callback_url
        return await self._client._request_json(
            "POST", self._path(workflow_id, project_id, "start"), json=body
        )

    async def run_summary_set(
        self, workflow_id: int, on: bool, project_id: int | None = None
    ) -> dict[str, Any]:
        """Turn a workflow's run summaries on or off.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            on: True to write a summary after each run.
            project_id: Project ID (uses client default if not provided).

        Returns:
            The run-summary setting.

        Raises:
            MammothValidationError: If an id is not positive.
        """
        return await self._client._request_json(
            "PUT", self._path(workflow_id, project_id, "run-summary"), json={"on": bool(on)}
        )

    async def run_with_file(
        self,
        workflow_id: int,
        source_id: int,
        *,
        dataset_id: int | None = None,
        file_object_id: int | None = None,
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """Run a workflow with a file that is already in Mammoth.

        Puts the file in place of the source's data, keeping its columns, and runs the
        workflow once it is in, as email-in does. A near match is refused (409): open the
        workflow instead. Give *dataset_id* or *file_object_id*; to upload a local file first,
        use ``client.files``.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            source_id: ID of the workflow's uploaded file the new one replaces (must be > 0).
            dataset_id: A table read from a file.
            file_object_id: An uploaded file.
            project_id: Project ID (uses client default if not provided).

        Returns:
            Dict with ``file_id``, ``source_id`` and ``workflow_id`` (the server answers 202).

        Raises:
            MammothValidationError: If an id is not positive.
        """
        check_positive_id("source_id", source_id)
        body: dict[str, Any] = {"source_id": source_id}
        if dataset_id is not None:
            body["dataset_id"] = dataset_id
        if file_object_id is not None:
            body["file_object_id"] = file_object_id
        return await self._client._request_json(
            "POST", self._path(workflow_id, project_id, "run-with-file"), json=body
        )

    async def runs_compare(
        self,
        workflow_id: int,
        a: str,
        *,
        b: str | None = None,
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """Read two runs of a workflow side by side.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            a: The first run: a run id, or a name the server knows such as ``last_week``.
            b: The second run, in the same terms (the server's default is ``last_week``).
            project_id: Project ID (uses client default if not provided).

        Returns:
            The comparison.

        Raises:
            MammothValidationError: If an id is not positive or *a* is empty.
        """
        _check_token("a", a)
        return await self._client._request_json(
            "GET",
            self._path(workflow_id, project_id, "runs/compare"),
            params=_given({"a": a, "b": b}),
        )

    async def run_email(
        self, workflow_id: int, run_id: str, project_id: int | None = None
    ) -> dict[str, Any]:
        """Email the caller a run's report.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            run_id: The run's id.
            project_id: Project ID (uses client default if not provided).

        Returns:
            An empty dict (the server answers 204).

        Raises:
            MammothValidationError: If an id is not valid.
        """
        self._check_run_id(run_id)
        return await self._client._request_json(
            "POST", self._path(workflow_id, project_id, f"runs/{run_id}/email")
        )

    async def run_slack(
        self, workflow_id: int, run_id: str, project_id: int | None = None
    ) -> dict[str, Any]:
        """Slack the caller a run's report (see ``slack_me_get`` for whether it can go).

        Args:
            workflow_id: ID of the workflow (must be > 0).
            run_id: The run's id.
            project_id: Project ID (uses client default if not provided).

        Returns:
            An empty dict (the server answers 204).

        Raises:
            MammothValidationError: If an id is not valid.
        """
        self._check_run_id(run_id)
        return await self._client._request_json(
            "POST", self._path(workflow_id, project_id, f"runs/{run_id}/slack")
        )

    async def slack_me_get(self, workflow_id: int, project_id: int | None = None) -> dict[str, Any]:
        """Read whether a run's report can go to the caller by Slack.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            project_id: Project ID (uses client default if not provided).

        Returns:
            The Slack state.

        Raises:
            MammothValidationError: If an id is not positive.
        """
        return await self._client._request_json(
            "GET", self._path(workflow_id, project_id, "slack-me")
        )

    async def send_run_when_set(
        self,
        workflow_id: int,
        trigger_id: int,
        outcome: str,
        *,
        check_id: int | None = None,
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """Make a send go out only when a data check passed, or only when it failed.

        With no *check_id*, every check on the send's view counts. A send that waits on a
        failure is the alert, and goes out even when that check stopped the run.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            trigger_id: ID of the send (must be > 0).
            outcome: ``passed`` (it goes out only when the check passed) or ``failed`` (only
                when it failed).
            check_id: A data check on the send's own view.
            project_id: Project ID (uses client default if not provided).

        Returns:
            The send's run-when rule.

        Raises:
            MammothValidationError: If an id is not positive or *outcome* is not valid.
        """
        check_positive_id("trigger_id", trigger_id)
        _check_choice("outcome", outcome, RUN_WHEN_OUTCOMES)
        body: dict[str, Any] = {"outcome": outcome}
        if check_id is not None:
            body["check_id"] = check_id
        return await self._client._request_json(
            "PUT",
            self._path(workflow_id, project_id, f"sends/{trigger_id}/run-when"),
            json=body,
        )

    async def send_run_when_clear(
        self, workflow_id: int, trigger_id: int, project_id: int | None = None
    ) -> dict[str, Any]:
        """Make a send go out on every run again.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            trigger_id: ID of the send (must be > 0).
            project_id: Project ID (uses client default if not provided).

        Returns:
            The send's run-when rule, now cleared.

        Raises:
            MammothValidationError: If an id is not positive.
        """
        check_positive_id("trigger_id", trigger_id)
        return await self._client._request_json(
            "DELETE", self._path(workflow_id, project_id, f"sends/{trigger_id}/run-when")
        )

    # ------------------------------------------------------------------
    # Versions
    # ------------------------------------------------------------------

    async def version_list(self, workflow_id: int, project_id: int | None = None) -> dict[str, Any]:
        """List a workflow's versions, newest first.

        Each applied Save is a version with its number, name (a person's, else ``auto_name``),
        ``kind`` (save, undo, restore, promote), who saved it and when. The server answers 503
        while versions are not kept.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            project_id: Project ID (uses client default if not provided).

        Returns:
            The versions.

        Raises:
            MammothValidationError: If an id is not positive.
        """
        return await self._client._request_json(
            "GET", self._path(workflow_id, project_id, "versions")
        )

    async def version_diff(
        self,
        workflow_id: int,
        from_version: int,
        to_version: int,
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """Say in words what two versions of a workflow differ by.

        Lists each table, view, step, send and schedule change (``part``, ``change`` and
        ``text``).

        Args:
            workflow_id: ID of the workflow (must be > 0).
            from_version: Number of the version to start from (sent as ``from``; must be > 0).
            to_version: Number of the version to end at (sent as ``to``; must be > 0).
            project_id: Project ID (uses client default if not provided).

        Returns:
            The changes, and ``trimmed`` when a version was too large to keep whole.

        Raises:
            MammothValidationError: If an id or version number is not positive.
        """
        check_positive_id("from_version", from_version)
        check_positive_id("to_version", to_version)
        return await self._client._request_json(
            "GET",
            self._path(workflow_id, project_id, "versions/diff"),
            params={"from": from_version, "to": to_version},
        )

    async def version_rename(
        self,
        workflow_id: int,
        number: int,
        name: str | None,
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """Rename a workflow version.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            number: The version's number (must be > 0).
            name: The new name (up to 200 characters), or None to clear it.
            project_id: Project ID (uses client default if not provided).

        Returns:
            The version.

        Raises:
            MammothValidationError: If an id or *number* is not positive.
        """
        check_positive_id("number", number)
        return await self._client._request_json(
            "PATCH", self._path(workflow_id, project_id, f"versions/{number}"), json={"name": name}
        )

    async def version_restore(
        self, workflow_id: int, number: int, project_id: int | None = None
    ) -> dict[str, Any]:
        """Stage the changes that take a workflow back to a version.

        They replace any an earlier restore staged and wait as unsaved changes. Nothing is
        built until Save, which shows their impact; that Save becomes a version of its own.
        The server answers 422 when there is nothing to put back.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            number: The version's number (must be > 0).
            project_id: Project ID (uses client default if not provided).

        Returns:
            The staged changes, with ``left`` saying what the restore leaves as it is.

        Raises:
            MammothValidationError: If an id or *number* is not positive.
        """
        check_positive_id("number", number)
        return await self._client._request_json(
            "POST", self._path(workflow_id, project_id, f"versions/{number}/restore")
        )


def check_positive_id(name: str, value: int) -> None:
    """Refuse an id that is not a positive integer (a bool is not an id).

    Args:
        name: The argument's name, for the message.
        value: The id to check.

    Raises:
        MammothValidationError: If *value* is not a positive integer.
    """
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise MammothValidationError(ERR_ID_POSITIVE.format(name, value))


def check_timeout(timeout: float) -> None:
    """Refuse a wait that is not a number of seconds >= 0 (a bool is not a number).

    Args:
        timeout: The wait in seconds.

    Raises:
        MammothValidationError: If *timeout* is not a number >= 0.
    """
    if isinstance(timeout, bool) or not isinstance(timeout, int | float) or timeout < 0:
        raise MammothValidationError(ERR_TIMEOUT.format(timeout))


def workflow_path(
    client: MammothClient, workflow_id: int, project_id: int | None, tail: str
) -> str:
    """Build the path of a route under one workflow.

    Args:
        client: The client whose workspace (and default project) the path uses.
        workflow_id: ID of the workflow (must be > 0).
        project_id: Project ID, or None for the client's default project.
        tail: The route below the workflow, e.g. ``run`` or ``swap/fit``.

    Returns:
        ``/workspaces/{ws}/projects/{proj}/workflows/{workflow_id}/{tail}``.

    Raises:
        MammothValidationError: If *workflow_id* or *project_id* is not a positive integer.
        ValueError: If no project is given and the client has no default project.
    """
    check_positive_id("workflow_id", workflow_id)
    if project_id is not None:
        check_positive_id("project_id", project_id)
    proj = project_id if project_id is not None else getattr(client, "project_id", None)
    if proj is None:
        raise ValueError("project_id must be set on the client using client.set_project_id()")
    return f"/workspaces/{client.workspace_id}/projects/{proj}/workflows/{workflow_id}/{tail}"


def _check_ids(name: str, values: _list[int]) -> None:
    bad = not isinstance(values, list) or not 1 <= len(values) <= _IDS_MAX
    if bad or any(isinstance(v, bool) or not isinstance(v, int) or v <= 0 for v in values):
        raise MammothValidationError(ERR_IDS.format(name, values))


def _check_token(name: str, value: str) -> None:
    """Refuse an id that would not stay one URL path segment as it is.

    Args:
        name: The argument's name, for the error message.
        value: The id, put into the path unquoted.

    Raises:
        MammothValidationError: If it is empty, is ``.`` or ``..`` (collapsed by the HTTP
            client) or holds a character that URL quoting would change (``/``, ``?``, ``#``,
            a space and the like), any of which would send the call to another route.
    """
    if (
        not isinstance(value, str)
        or not value.strip()
        or value in {".", ".."}
        or quote(value, safe="") != value
    ):
        raise MammothValidationError(ERR_TOKEN.format(name, value))


def _check_choice(name: str, value: str, choices: tuple[str, ...]) -> None:
    if value not in choices:
        raise MammothValidationError(ERR_CHOICE.format(name, ", ".join(choices), value))


def _given(values: dict[str, Any]) -> dict[str, Any] | None:
    """Keep the entries of a query that were given; None when none were."""
    kept = {key: value for key, value in values.items() if value is not None}
    return kept or None
