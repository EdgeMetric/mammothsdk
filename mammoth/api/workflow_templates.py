"""Workflow template catalog API client: list, rank, fit, preview and build workflow templates."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any
from urllib.parse import quote

from mammoth.exceptions import MammothValidationError

if TYPE_CHECKING:
    from mammoth.client import MammothClient

_list = list  # Alias to avoid shadowing by the `list` method name

ERR_PROJECT_ID_POSITIVE = "`project_id` must be a positive integer, got {0}."
ERR_KEY_EMPTY = "`key` must be a non-empty template key (see `workflow_templates.list`)."
ERR_INPUT_EMPTY = "`input_key` must be a non-empty input key of the template."
ERR_DATASET_IDS = "`dataset_ids` must be 1 to 200 positive dataset ids, got {0!r}."
ERR_INPUTS = "`inputs` must map each input key to a positive dataset id, got {0!r}."
ERR_DESTINATION = "`destination_name` must be 1 to 120 characters."
ERR_FOCUS = "`focus` must be a positive dataset id, got {0!r}."
ERR_SLUG = "`slug` must be a non-empty workflow page slug."
ERR_TEMPLATE_ID = "`template_id` must be a positive integer, got {0!r}."
ERR_WORKFLOW_ID = "`workflow_id` must be a positive integer, got {0!r}."
ERR_NAME = "`name` must be 1 to 200 characters."
ERR_LEVEL = "`level` must be one of project, workspace, public; got {0!r}."
ERR_SETTINGS = "`settings` must be a non-empty dict of setting key to new value, got {0!r}."
ERR_INDEX = "`index` must be an integer >= 0, got {0!r}."
SHARE_LEVELS = ("project", "workspace", "public")
_NAME_MAX = 200
_DATASET_IDS_MAX = 200
_DESTINATION_MAX = 120


class WorkflowTemplatesAPI:
    """Client for the project workflow-template catalog.

    The catalog is the set of ready-made workflows (``GET .../workflow-templates``);
    it is not the workspace templates of ``client.templates`` (the legacy
    ``/workspaces/{ws}/templates`` API) nor ``client.workflows.from_template``, which
    copies one of those. A template names its inputs (tables) and the roles its steps
    read in them (the columns). Use it in order: ``list`` or ``get`` to pick one,
    ``rank`` to find the project tables that fit an input, ``fit`` to match columns to
    roles, ``preview`` to run it on your rows and ``build`` to add it to a workflow.

    Access via ``client.workflow_templates``::

        cards = await client.workflow_templates.list()
        detail = await client.workflow_templates.get(cards[0]["key"])
        fit = await client.workflow_templates.fit(detail["key"], {"main": 4521})
    """

    def __init__(self, client: MammothClient) -> None:
        self._client = client

    def _base(self, project_id: int | None) -> str:
        if project_id is not None and project_id <= 0:
            raise MammothValidationError(ERR_PROJECT_ID_POSITIVE.format(project_id))
        proj = project_id if project_id is not None else getattr(self._client, "project_id", None)
        if proj is None:
            raise ValueError("project_id must be set on the client using client.set_project_id()")
        return f"/workspaces/{self._client.workspace_id}/projects/{proj}/workflow-templates"

    def _template_path(self, key: str, project_id: int | None, tail: str = "") -> str:
        if not isinstance(key, str) or not key.strip():
            raise MammothValidationError(ERR_KEY_EMPTY)
        return f"{self._base(project_id)}/{quote(key.strip(), safe='')}{tail}"

    def _project_path(self, project_id: int | None) -> str:
        if project_id is not None and project_id <= 0:
            raise MammothValidationError(ERR_PROJECT_ID_POSITIVE.format(project_id))
        proj = project_id if project_id is not None else getattr(self._client, "project_id", None)
        if proj is None:
            raise ValueError("project_id must be set on the client using client.set_project_id()")
        return f"/workspaces/{self._client.workspace_id}/projects/{proj}"

    def _workflow_path(self, workflow_id: int, project_id: int | None, tail: str) -> str:
        if isinstance(workflow_id, bool) or not isinstance(workflow_id, int) or workflow_id <= 0:
            raise MammothValidationError(ERR_WORKFLOW_ID.format(workflow_id))
        return f"{self._project_path(project_id)}/workflows/{workflow_id}/{tail}"

    @staticmethod
    def _check_inputs(inputs: dict[str, int]) -> None:
        if not isinstance(inputs, dict) or not inputs:
            raise MammothValidationError(ERR_INPUTS.format(inputs))
        for name, dataset_id in inputs.items():
            bad = not isinstance(dataset_id, int) or isinstance(dataset_id, bool)
            if not isinstance(name, str) or not name or bad or dataset_id <= 0:
                raise MammothValidationError(ERR_INPUTS.format(inputs))

    @staticmethod
    def _use_body(
        inputs: dict[str, int],
        matches: dict[str, dict[str, dict[str, Any]]],
        settings: dict[str, Any] | None,
    ) -> dict[str, Any]:
        WorkflowTemplatesAPI._check_inputs(inputs)
        body: dict[str, Any] = {"inputs": inputs, "matches": matches}
        if settings is not None:
            body["settings"] = settings
        return body

    async def list(self, project_id: int | None = None) -> dict[str, Any]:
        """List the catalog's workflow templates, most searched first within each family.

        Args:
            project_id: Project ID (uses the client default if not provided).

        Returns:
            ``{"templates": [...]}``, one card per template: ``key``, ``name``, ``family``,
            ``sentence``, ``needs``, ``gives``, ``inputs`` (``key``, ``label``), ``output`` and
            ``words`` (what people search it by). The backend answers with a bare JSON array,
            which is wrapped so callers get the usual dict shape.

        Raises:
            MammothValidationError: If *project_id* is not a positive integer.
        """
        cards = await self._client._request_list("GET", self._base(project_id))
        return {"templates": cards}

    async def get(self, key: str, project_id: int | None = None) -> dict[str, Any]:
        """Get a template's inputs, roles and settings.

        Args:
            key: The template's key, from ``list``.
            project_id: Project ID (uses the client default if not provided).

        Returns:
            The card plus ``result_name``, ``main`` (the main input's key), ``inputs`` with
            each input's ``roles`` and ``settings``.

        Raises:
            MammothValidationError: If *key* is empty or *project_id* is not positive.
        """
        return await self._client._request_json("GET", self._template_path(key, project_id))

    async def sample_result(self, key: str, project_id: int | None = None) -> dict[str, Any]:
        """Show a template's result on its own sample rows (computed in memory, nothing imported).

        Args:
            key: The template's key.
            project_id: Project ID (uses the client default if not provided).

        Returns:
            The result's columns and rows with ``input_rows`` and ``steps``.

        Raises:
            MammothValidationError: If *key* is empty or *project_id* is not positive.
        """
        return await self._client._request_json(
            "GET", self._template_path(key, project_id, "/sample-result")
        )

    async def rank(
        self,
        key: str,
        input_key: str,
        dataset_ids: _list[int],
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """Rank project tables by how well they fit one input of a template (columns only).

        Args:
            key: The template's key.
            input_key: The input's key, from the template's ``inputs``.
            dataset_ids: The tables to rank (1 to 200 dataset ids).
            project_id: Project ID (uses the client default if not provided).

        Returns:
            ``{"tables": [...]}``, one ``{dataset_id, found, roles, missing}`` per table that
            could be read: roles found, roles in the input and the required roles missing.
            The backend answers with a bare JSON array, which is wrapped.

        Raises:
            MammothValidationError: If an argument is empty, not positive or too long.
        """
        if not isinstance(input_key, str) or not input_key.strip():
            raise MammothValidationError(ERR_INPUT_EMPTY)
        bad = not isinstance(dataset_ids, list) or not 1 <= len(dataset_ids) <= _DATASET_IDS_MAX
        if bad or any(not isinstance(i, int) or isinstance(i, bool) or i <= 0 for i in dataset_ids):
            raise MammothValidationError(ERR_DATASET_IDS.format(dataset_ids))
        ranked = await self._client._request_list(
            "POST",
            self._template_path(key, project_id, "/rank"),
            json={"input": input_key.strip(), "dataset_ids": dataset_ids},
        )
        return {"tables": ranked}

    async def fit(
        self, key: str, inputs: dict[str, int], project_id: int | None = None
    ) -> dict[str, Any]:
        """Match a template's roles to the columns of the tables you chose.

        Args:
            key: The template's key.
            inputs: Input key -> dataset id.
            project_id: Project ID (uses the client default if not provided).

        Returns:
            Each table's columns and the column proposed for every role.

        Raises:
            MammothValidationError: If *key* is empty or *inputs* is not input key -> dataset id.
        """
        self._check_inputs(inputs)
        return await self._client._request_json(
            "POST", self._template_path(key, project_id, "/fit"), json={"inputs": inputs}
        )

    async def preview(
        self,
        key: str,
        inputs: dict[str, int],
        matches: dict[str, dict[str, dict[str, Any]]],
        settings: dict[str, Any] | None = None,
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """Run a template on the first rows of your tables and run its checks.

        Args:
            key: The template's key.
            inputs: Input key -> dataset id.
            matches: Input key -> role key -> the column(s) playing it, for example
                ``{"main": {"amount": {"column": "Amount"}}}``. A role takes ``column``,
                ``columns``, or ``debit`` and ``credit`` with ``sign``, and ``negate``.
            settings: Setting key -> value; the template's defaults when omitted.
            project_id: Project ID (uses the client default if not provided).

        Returns:
            The template's result on your rows and its checks.

        Raises:
            MammothValidationError: If *key* is empty or *inputs* is not input key -> dataset id.
        """
        return await self._client._request_json(
            "POST",
            self._template_path(key, project_id, "/preview"),
            json=self._use_body(inputs, matches, settings),
        )

    async def import_samples(self, key: str, project_id: int | None = None) -> dict[str, Any]:
        """Import a template's sample tables into the project (once), to try it without data.

        Args:
            key: The template's key.
            project_id: Project ID (uses the client default if not provided).

        Returns:
            Dict with ``inputs``: input key -> the dataset id of its sample table.

        Raises:
            MammothValidationError: If *key* is empty or *project_id* is not positive.
        """
        return await self._client._request_json(
            "POST", self._template_path(key, project_id, "/samples")
        )

    async def build(
        self,
        key: str,
        inputs: dict[str, int],
        matches: dict[str, dict[str, dict[str, Any]]],
        destination_name: str,
        settings: dict[str, Any] | None = None,
        destination_emails: _list[str] | None = None,
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """Add a template's steps to a workflow and start the Save that builds them.

        The server refuses a build whose own preview could not run. It answers 202 while the
        Save runs; follow it with ``client.workflows.get(workflow_id)``.

        Args:
            key: The template's key.
            inputs: Input key -> dataset id.
            matches: Input key -> role key -> the column(s) playing it (see ``preview``).
            destination_name: The result table's name (1 to 120 characters).
            settings: Setting key -> value; the template's defaults when omitted.
            destination_emails: People to email the result to (at most 20).
            project_id: Project ID (uses the client default if not provided).

        Returns:
            Dict with the ``workflow`` whose ``canvas_state.save_run`` is the Save in progress.

        Raises:
            MammothValidationError: If *key*, *inputs* or *destination_name* is invalid.
        """
        name = destination_name.strip() if isinstance(destination_name, str) else ""
        if not 1 <= len(name) <= _DESTINATION_MAX:
            raise MammothValidationError(ERR_DESTINATION)
        body = self._use_body(inputs, matches, settings)
        body["destination"] = {"name": name, "emails": destination_emails or []}
        return await self._client._request_json(
            "POST", self._template_path(key, project_id, "/build"), json=body
        )

    async def fits(
        self,
        dataset_ids: _list[int] | None = None,
        *,
        focus: int | None = None,
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """Find the templates the project's tables already fit (columns only).

        Args:
            dataset_ids: The tables to try (at most 200); the server's choice when
                omitted.
            focus: Only templates that would use this table.
            project_id: Project ID (uses the client default if not provided).

        Returns:
            ``{"fits": [...]}``, one ``{key, sure, tables}`` per template that fits:
            ``tables`` maps each input key to the dataset id that fills it, ``sure`` is
            false when a match is a guess. The backend answers with a bare JSON array,
            which is wrapped.

        Raises:
            MammothValidationError: If an id is not positive or there are too many.
        """
        body: dict[str, Any] = {}
        if dataset_ids is not None:
            bad = not isinstance(dataset_ids, list) or len(dataset_ids) > _DATASET_IDS_MAX
            if bad or any(
                not isinstance(i, int) or isinstance(i, bool) or i <= 0 for i in dataset_ids
            ):
                raise MammothValidationError(ERR_DATASET_IDS.format(dataset_ids))
            body["dataset_ids"] = dataset_ids
        if focus is not None:
            if isinstance(focus, bool) or not isinstance(focus, int) or focus <= 0:
                raise MammothValidationError(ERR_FOCUS.format(focus))
            body["focus"] = focus
        fits = await self._client._request_list("POST", f"{self._base(project_id)}/fits", json=body)
        return {"fits": fits}

    async def start_page(self, slug: str, project_id: int | None = None) -> dict[str, Any]:
        """Open a workflow page's workflow on its sample tables (nothing is built).

        Imports the page's sample exports into the project once and reads the workflow
        back on them, so it can be tried before your own tables are matched.

        Args:
            slug: The workflow page's slug (from its mammoth.io URL).
            project_id: Project ID (uses the client default if not provided).

        Returns:
            The read-back on the samples, as the server describes it.

        Raises:
            MammothValidationError: If *slug* is empty.
        """
        if not isinstance(slug, str) or not slug.strip():
            raise MammothValidationError(ERR_SLUG)
        base = self._base(project_id).removesuffix("/workflow-templates")
        return await self._client._request_json(
            "POST", f"{base}/workflow-pages/{quote(slug.strip(), safe='')}/start"
        )

    async def pack_list(self, project_id: int | None = None) -> _list[dict[str, Any]]:
        """List the workflow packs: bundles of catalog templates for one job.

        Args:
            project_id: Project ID (uses the client default if not provided).

        Returns:
            One dict per pack.

        Raises:
            MammothValidationError: If *project_id* is not positive.
        """
        return await self._client._request_list(
            "GET", f"{self._project_path(project_id)}/workflow-packs"
        )

    async def pack_plan(
        self,
        key: str,
        *,
        answers: dict[str, dict[str, dict[str, str]]] | None = None,
        tables: dict[str, dict[str, int]] | None = None,
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """Plan a pack on this project's tables (nothing is built).

        Args:
            key: The pack's key, from ``pack_list``.
            answers: Template key -> input key -> role key -> column.
            tables: Template key -> input key -> dataset id, where you picked a table; the
                rest get the project's best fit.
            project_id: Project ID (uses the client default if not provided).

        Returns:
            The plan, as the server describes it.

        Raises:
            MammothValidationError: If *key* is empty or *project_id* is not positive.
        """
        if not isinstance(key, str) or not key.strip():
            raise MammothValidationError(ERR_KEY_EMPTY)
        body: dict[str, Any] = {}
        if answers is not None:
            body["answers"] = answers
        if tables is not None:
            body["tables"] = tables
        return await self._client._request_json(
            "POST",
            f"{self._project_path(project_id)}/workflow-packs/{quote(key.strip(), safe='')}/plan",
            json=body,
        )

    async def page_list(self, project_id: int | None = None) -> _list[dict[str, Any]]:
        """List the workflow pages (see ``start_page`` to open one).

        Args:
            project_id: Project ID (uses the client default if not provided).

        Returns:
            One dict per workflow page.

        Raises:
            MammothValidationError: If *project_id* is not positive.
        """
        return await self._client._request_list(
            "GET", f"{self._project_path(project_id)}/workflow-pages"
        )

    async def unshare(self, template_id: int, project_id: int | None = None) -> dict[str, Any]:
        """Remove a shared template.

        Args:
            template_id: ID of the shared template (must be > 0).
            project_id: Project ID (uses the client default if not provided).

        Returns:
            An empty dict (the server answers 204).

        Raises:
            MammothValidationError: If an id is not positive.
        """
        if isinstance(template_id, bool) or not isinstance(template_id, int) or template_id <= 0:
            raise MammothValidationError(ERR_TEMPLATE_ID.format(template_id))
        return await self._client._request_json(
            "DELETE", f"{self._base(project_id)}/shared/{template_id}"
        )

    async def share_check(
        self, workflow_id: int, *, name: str | None = None, project_id: int | None = None
    ) -> dict[str, Any]:
        """Check what a workflow would become as a template, without sharing it.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            name: The name to try for the template.
            project_id: Project ID (uses the client default if not provided).

        Returns:
            The check: what the template would hold, the sample rows it would show and the
            ``samples_token`` that ``share`` needs when it keeps them.

        Raises:
            MammothValidationError: If an id is not positive.
        """
        return await self._client._request_json(
            "GET",
            self._workflow_path(workflow_id, project_id, "share-template"),
            params={"name": name} if name is not None else None,
        )

    async def share(
        self,
        workflow_id: int,
        name: str,
        level: str,
        *,
        with_samples: bool | None = None,
        samples_confirmed: bool | None = None,
        samples_token: str | None = None,
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """Share a workflow as a template.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            name: The template's name (1 to 200 characters).
            level: ``project`` (this project), ``workspace`` (every project of the
                workspace) or ``public`` (submitted for review for the public gallery).
            with_samples: Keep the first rows, made anonymous, as its sample (the server's
                default is true).
            samples_confirmed: You looked over the anonymous rows and let them leave the
                project (needed for ``workspace`` and ``public`` with samples).
            samples_token: The token ``share_check`` gave with the sample rows it showed
                (needed with samples).
            project_id: Project ID (uses the client default if not provided).

        Returns:
            The shared template (the server answers 201).

        Raises:
            MammothValidationError: If an id is not positive, *name* is out of range or
                *level* is not valid.
        """
        if not isinstance(name, str) or not 1 <= len(name.strip()) <= _NAME_MAX:
            raise MammothValidationError(ERR_NAME)
        if level not in SHARE_LEVELS:
            raise MammothValidationError(ERR_LEVEL.format(level))
        body: dict[str, Any] = {"name": name, "level": level}
        if with_samples is not None:
            body["with_samples"] = with_samples
        if samples_confirmed is not None:
            body["samples_confirmed"] = samples_confirmed
        if samples_token is not None:
            body["samples_token"] = samples_token
        return await self._client._request_json(
            "POST", self._workflow_path(workflow_id, project_id, "share-template"), json=body
        )

    async def settings_get(
        self, workflow_id: int, project_id: int | None = None
    ) -> _list[dict[str, Any]]:
        """Read the settings of each catalog template a workflow was built from.

        Each entry has the template's sentence, its settings and the values its steps hold
        now (read back from the steps, so a change made through Ask shows).

        Args:
            workflow_id: ID of the workflow (must be > 0).
            project_id: Project ID (uses the client default if not provided).

        Returns:
            One dict per template, in the order of ``canvas_state.templates``.

        Raises:
            MammothValidationError: If an id is not positive.
        """
        return await self._client._request_list(
            "GET", self._workflow_path(workflow_id, project_id, "template-settings")
        )

    async def settings_change(
        self,
        workflow_id: int,
        index: int,
        settings: dict[str, Any],
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """Propose changes to the steps a template built (no new steps).

        The changes wait as the workflow's unsaved changes; Save builds them.

        Args:
            workflow_id: ID of the workflow (must be > 0).
            index: The template's place in ``canvas_state.templates`` (>= 0).
            settings: Setting key -> its new value (1 to 20 entries).
            project_id: Project ID (uses the client default if not provided).

        Returns:
            The workflow.

        Raises:
            MammothValidationError: If an id is not positive, *index* is negative or
                *settings* is empty.
        """
        if isinstance(index, bool) or not isinstance(index, int) or index < 0:
            raise MammothValidationError(ERR_INDEX.format(index))
        if not isinstance(settings, dict) or not settings:
            raise MammothValidationError(ERR_SETTINGS.format(settings))
        return await self._client._request_json(
            "POST",
            self._workflow_path(workflow_id, project_id, "template-settings"),
            json={"index": index, "settings": settings},
        )
