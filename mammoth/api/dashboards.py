"""Dashboards API client for managing dashboards in Mammoth."""

from __future__ import annotations

import asyncio
import base64
import builtins
import json
import os
import re
import tempfile
import zipfile
from contextlib import suppress
from pathlib import Path
from typing import TYPE_CHECKING, Any, Literal
from urllib.parse import quote

from pydantic import ValidationError

from mammoth.exceptions import MammothAPIError, MammothValidationError
from mammoth.models.dashboard_generated import DuplicateDashboardResponse
from mammoth.models.dashboards import (
    AddPagesResponse,
    AddPagesSpec,
    ContextExtractResponse,
    ContextExtractSpec,
    CreateBlankParams,
    DashboardActionType,
    DashboardAuthType,
    DashboardPatchItem,
    DashboardPatchOp,
    DashboardPatchPath,
    DashboardPublishRooms,
    DashboardShareUser,
    DashboardTagsParams,
    EmbedConfigParams,
    EmbedConfigResponse,
    EmbedKeyResponse,
    EmbedLifetimeResponse,
    EmbedPreviewTokenResponse,
    EmbedSecretResponse,
    EmbedUsageResponse,
    ExemplarExtractResponse,
    ExemplarExtractSpec,
    GenerateV3Params,
    ImportDatasetResponse,
    PbixAssessResponse,
    PendingTemplateResponse,
    PowerBiPreflightResponse,
    SwapDataSpec,
    TableauPreflightResponse,
    TagMergeParams,
    TagRenameParams,
    TwbAssessResponse,
    UseTemplateSpec,
)
from mammoth.models.jobs import JobResponse, ObjectJobSchema

if TYPE_CHECKING:
    from ..client import MammothClient

_list = list  # Alias to avoid shadowing by method name

# ── Validation error constants ────────────────────────────────────────────────

ERR_DASHBOARD_ID_POSITIVE = "`dashboard_id` must be a positive integer, got {0}."
ERR_CHAT_ATTACHMENT_EMPTY = "The file is empty: {0}"
ERR_CHAT_ATTACHMENT_DOCUMENT_TOO_LARGE = (
    "The PDF or Word file is {0} bytes; the chat reads at most 20 MB of those."
)
ERR_CHAT_ATTACHMENT_TOO_LARGE = (
    "The file is {0} bytes; the most the server takes in one upload is 50 MB."
)
# A PDF or Word file is kept up to 20 MB (backend MAX_DOCUMENT_BYTES); the request body
# limit for anything else (text is cut, a picture is scaled down) is 50 MB.
CHAT_ATTACHMENT_DOCUMENT_MAX_BYTES = 20 * 1024 * 1024
CHAT_ATTACHMENT_MAX_BYTES = 50 * 1024 * 1024
_WORD_BODY_PART = "word/document.xml"


def _is_pdf_or_word(path: Path) -> bool:
    """Whether the server would treat the file as a PDF or Word file (it sniffs the bytes)."""
    try:
        with path.open("rb") as handle:
            head = handle.read(4)
        if head.startswith(b"%PDF"):
            return True
        if head.startswith(b"PK"):
            with zipfile.ZipFile(path) as archive:
                return _WORD_BODY_PART in archive.namelist()
    except (OSError, zipfile.BadZipFile):
        return False
    return False


ERR_DUPLICATE_TITLE = "`title` must be a non-blank string."
ERR_DASHBOARD_IDS_EMPTY = "`dashboard_ids` must be a non-empty list of dashboard ids."
ERR_ATTACHMENT_ID_POSITIVE = "`attachment_id` must be a positive integer, got {0}."
ERR_ATTACHMENT_VIEW_POSITIVE = "`target_dataview_id` must be a positive integer, got {0}."
ERR_FIGURE_DATAVIEW_POSITIVE = "`dataview_id` must be a positive integer, got {0}."
ERR_FIGURE_EMPTY = "`figure` must be a non-empty dict (an AddedFigure without its id)."
ERR_FIGURE_PAGE = "Give `page_id` or `page_new_title`, not both."
ERR_STYLE_EMPTY = "`style` must be a non-empty string."
ERR_TEMPLATE_ID_EMPTY = "`template_id` must be a non-empty template slug."
ERR_SLUG_EMPTY = "`slug` must be a non-empty template slug."
ERR_SWAP_FIT_TARGETS = "`target_dataview_ids` must hold 1 to 60 positive dataview ids."
ERR_SWAP_FIT_SECONDS = "`seconds_budget` must be between 0 and 30, got {0}."
ERR_WINDOW_DAYS = "`days` must be 7, 30 or 90, got {0!r}."
ERR_DIGEST_ENABLED = "`enabled` must be true, false or null, got {0!r}."
ERR_CONTEXT_NOTE_LONG = "`note` must be at most 1000 characters, got {0}."
ERR_REVIEW_ID_EMPTY = "`review_id` must be a non-empty string."
ERR_ENGAGEMENT_VIEWERS = "`viewers` must be one of {valid}, got {0!r}."
ERR_USER_ID_POSITIVE = "`user_id` must be a positive integer, got {0}."
ERR_REMIND_USER_IDS = "`user_ids` must be 1 to 200 positive integers."
ERR_OWN_DATA_SOURCE = "Give exactly one of `ingest_job_id`, `dataset_id` or `dataview_id`."
ERR_OWN_DATA_ID = "`{0}` must be a positive integer, got {1!r}."
ERR_OWN_DATA_CHOICE = "`choice` must be one of {valid}, got {0!r}."
ERR_OWN_DATA_EXCLUDE = "`exclude` must be a list of at most 20 change ids (strings)."
_ENGAGEMENT_VIEWERS = ("all", "named", "anonymous")
_OWN_DATA_CHOICES = ("proposal", "partial", "reshape")
_REMIND_MAX_USERS = 200
_OWN_DATA_MAX_EXCLUDE = 20
_SWAP_FIT_MAX_TARGETS = 60
_SWAP_FIT_MAX_SECONDS = 30
_AUDIENCE_WINDOWS = frozenset({7, 30, 90})
_CONTEXT_NOTE_MAX = 1000
ERR_PATCH_EMPTY = "`patch` must be a non-empty list of patch operations."
ERR_INTENT_VALUE_TOO_SHORT = "Patch value for `intent` must be at least 10 characters, got {0!r}."
ERR_INTENT_VALUE_NOT_STR = "Patch value for `intent` must be a string."
ERR_TITLE_VALUE_NOT_STR = "Patch value for `title` must be a string."
ERR_THEME_VALUE_NOT_STR = "Patch value for `theme` must be a string."
ERR_SHARE_USER_EMAIL_EMPTY = "Each shared user must have a non-empty `email`."
ERR_SHARE_PASSWORD_LENGTH = (
    "The share `password` must be {min} to {max} characters long, got {length}."
)
ERR_SHARE_PASSWORD_AUTH = "A `password` is sent only with type_of_auth `password`, not `{0}`."
SHARE_PASSWORD_MIN_LENGTH = 8
SHARE_PASSWORD_MAX_LENGTH = 128
ERR_AUTO_SYNC_NEEDS_ENABLED = "`auto-sync` action requires `params_enabled` (bool)."
ERR_AUTO_PUBLISH_NEEDS_ENABLED = "`auto-publish` action requires `params_enabled` (bool)."
ERR_DELETE_SOURCE_NEEDS_VIEW_ID = "`delete-source` action requires `params_view_id` (int > 0)."
ERR_VIEW_ID_POSITIVE = "`params_view_id` must be a positive integer, got {0}."
ERR_ROOMS_CHOICE = "`params_rooms` must be 'add' or 'hide', got {0!r}."
ERR_ROOMS_NEEDS_PUBLISH_PRESENTATION = (
    "`params_rooms` goes with the `publish-presentation` action only, not `{0}`."
)
ERR_JOB_ID_POSITIVE = "`job_id` must be a positive integer, got {0}."
ERR_WORKSPACE_ID_POSITIVE = "`workspace_id` must be a positive integer, got {0}."
ERR_EMBED_ORIGIN_EMPTY = "`origin` must be a non-empty string."
ERR_EMBED_TOKEN_TTL_RANGE = "`token_ttl` must be between 60 and 3600 seconds, got {0}."

ERR_EXPLORE_URL_EMPTY = "`url` must be a non-empty published board URL slug."
ERR_EXPLORE_KEY_EMPTY = "`key` must be a non-empty table key."
ERR_EXPLORE_PAGING = "`{0}` must be at least 1, got {1!r}."
ERR_EXPLORE_FORMAT = "`format` must be one of {valid}, got {0!r}."
ERR_EXPLORE_FIELD_EMPTY = "`{0}` must be a non-empty column name."
ERR_EXPLORE_PARAM_EMPTY = "`param` must be a non-empty query (one of PIVOT, METRIC, SELECT, ...)."
ERR_METRIC_ID_POSITIVE = "`metric_id` must be a positive integer, got {0!r}."
ERR_START_SCREEN_IDS = "`dashboard_ids` must be a list of positive dashboard ids."
ERR_SHEET_EMPTY = "`sheet` must be a non-empty sheet name."
ERR_CHOICE_ID_EMPTY = "`choice_id` must be a non-empty choice id."
ERR_TEXT_BLOCK_TILE_EMPTY = "`tile` must be a non-empty tile id."
ERR_TEXT_BLOCK_TEXT = "`text` must be 1 to {0} characters."
ERR_TEXT_BLOCK_KIND = "`kind` must be one of {valid}, got {0!r}."

_INTENT_MIN_LEN = 10
_EXPLORE_DOWNLOAD_FORMATS = ("csv", "xlsx")
_TEXT_BLOCK_KINDS = ("source", "caveat")
_TEXT_BLOCK_MAX = 1000

# Local filename extension for each BI export target's downloaded artifact.
_BI_EXPORT_EXTENSIONS: dict[Literal["powerbi", "tableau"], str] = {
    "powerbi": "zip",
    "tableau": "twbx",
}


_API_VERSION_SUFFIX = re.compile(r"/v\d+$")
_VIEW_LINK_REFUSALS = (
    (
        ("4DASH008", "DASHBOARD_ON_SAMPLE_DATA"),
        "This view reads sample data, so it cannot get a public link. Swap in your own data first.",
    ),
    (
        ("view_link_limit",),
        "This workspace already has 100 view links, the most it may have. Turn one off in the "
        "web app (Share on a view that has a link) before making another.",
    ),
    (
        ("4SUBS105", "WORKSPACE_OVER_PLAN_LIMITS"),
        "This workspace is over its plan's limits, so no new link can be made. Remove items "
        "over the limit or upgrade the plan.",
    ),
)


def view_link_share_url(base_url: str, token: str) -> str:
    """Build the address anyone can open from an API base url and a view link's viewer token.

    Args:
        base_url: The API base url, e.g. ``https://app.mammoth.io/api/v2``.
        token: The ``url`` field of a view link.

    Returns:
        The address the web app's Share dialog shows (always on the v2 API root).
    """
    root = _API_VERSION_SUFFIX.sub("/v2", base_url.rstrip("/"))
    return f"{root}/dashboards/url/{quote(token, safe='')}/share"


def view_link_refusal(exc: MammothAPIError) -> str | None:
    """Say in plain words why the server refused a view link, when it is a known refusal.

    Args:
        exc: The API error from the create call.

    Returns:
        A sentence naming the cause and the next step, or ``None`` for any other error.
    """
    try:
        text = json.dumps(exc.response_body, default=str) + str(exc)
    except (TypeError, ValueError):
        text = str(exc)
    for markers, message in _VIEW_LINK_REFUSALS:
        if any(marker in text for marker in markers):
            return message
    return None


class DashboardsAPI:
    """Client for managing Mammoth dashboards.

    Access via ``client.dashboards``::

        dashboards = await client.dashboards.list()
        dashboard = await client.dashboards.create_blank(
            CreateBlankParams(dataview_id=101, title="Revenue by region"),
        )
        await client.dashboards.share(
            dashboard_id=5,
            type_of_auth=DashboardAuthType.PUBLIC,
        )
        await client.dashboards.delete(dashboard_id=5)
    """

    def __init__(self, client: MammothClient) -> None:
        self._client = client

    async def list(self, project_id: int | None = None) -> _list[dict[str, Any]]:
        """List all dashboards.

        Returns:
            List of dashboard dicts.
        """
        params = {"project_id": project_id} if project_id is not None else None
        response = await self._client._request_json("GET", "/dashboards", params=params)
        return response.get("dashboards", response if isinstance(response, _list) else [])

    async def list_tags(self) -> dict[str, Any]:
        """List the workspace dashboard-tag vocabulary."""
        return await self._client._request_json("GET", "/dashboards/tags")

    async def rename_tag(self, tag_id: int, name: str) -> dict[str, Any]:
        """Rename one workspace dashboard tag using the release request shape."""
        if isinstance(tag_id, bool) or not isinstance(tag_id, int) or tag_id <= 0:
            raise MammothValidationError(f"`tag_id` must be a positive integer, got {tag_id}.")
        try:
            typed = TagRenameParams(name=name)
        except ValidationError as exc:
            raise MammothValidationError(f"Invalid tag rename parameters: {exc}") from exc
        if not typed.name.strip():
            raise MammothValidationError("`name` must be non-blank.")
        return await self._client._request_json(
            "PATCH", f"/dashboards/tags/{tag_id}", json=typed.model_dump(mode="json")
        )

    async def set_tags(self, dashboard_id: int, tags: builtins.list[str]) -> dict[str, Any]:
        """Replace a dashboard's complete tag set using the release request shape."""
        if isinstance(dashboard_id, bool) or not isinstance(dashboard_id, int) or dashboard_id <= 0:
            raise MammothValidationError(
                f"`dashboard_id` must be a positive integer, got {dashboard_id}."
            )
        if not isinstance(tags, list) or any(not isinstance(tag, str) for tag in tags):
            raise MammothValidationError("`tags` must be a list of strings.")
        try:
            typed = DashboardTagsParams(tags=tags)
        except ValidationError as exc:
            raise MammothValidationError(f"Invalid dashboard tags parameters: {exc}") from exc
        return await self._client._request_json(
            "PUT", f"/dashboards/{dashboard_id}/tags", json=typed.model_dump(mode="json")
        )

    async def delete_tag(self, tag_id: int) -> dict[str, Any] | None:
        """Delete a tag from the workspace vocabulary."""
        if isinstance(tag_id, bool) or not isinstance(tag_id, int) or tag_id <= 0:
            raise MammothValidationError(f"`tag_id` must be a positive integer, got {tag_id}.")
        return await self._client._request_json("DELETE", f"/dashboards/tags/{tag_id}")

    async def merge_tag(self, tag_id: int, target_id: int) -> dict[str, Any]:
        """Merge one workspace tag into another using the release request shape."""
        for name, value in (("tag_id", tag_id), ("target_id", target_id)):
            if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
                raise MammothValidationError(f"`{name}` must be a positive integer, got {value}.")
        if tag_id == target_id:
            raise MammothValidationError("`tag_id` and `target_id` must differ.")
        try:
            typed = TagMergeParams(target_id=target_id)
        except ValidationError as exc:
            raise MammothValidationError(f"Invalid tag merge parameters: {exc}") from exc
        return await self._client._request_json(
            "POST", f"/dashboards/tags/{tag_id}/merge", json=typed.model_dump(mode="json")
        )

    async def create_blank(self, params: CreateBlankParams) -> dict[str, Any]:
        """Create an empty v3 dashboard bound to a dataview.

        The release endpoint returns the created dashboard ``id`` and seeded
        canvas ``sequence``. Style is an unrestricted release string with a
        default of ``dashboard``; the server owns any further style policy.
        """
        try:
            typed = (
                params
                if isinstance(params, CreateBlankParams)
                else CreateBlankParams.model_validate(params)
            )
        except ValidationError as exc:
            raise MammothValidationError(f"Invalid blank dashboard parameters: {exc}") from exc
        if typed.dataview_id <= 0:
            raise MammothValidationError(
                f"`dataview_id` must be a positive integer, got {typed.dataview_id}."
            )
        return await self._client._request_json(
            "POST",
            "/dashboards/v3/blank",
            json={"params": typed.model_dump(mode="json", exclude_unset=True)},
        )

    async def generate_v3(self, params: GenerateV3Params | dict[str, Any]) -> dict[str, Any]:
        """Have Mammoth build a v3 dashboard on a dataview from a brief.

        The route answers with the id of the job that builds it.

        Args:
            params: What to build, as
                :class:`~mammoth.models.dashboards.GenerateV3Params` or the
                same fields as a dict. ``format="qa"`` opens a
                question-and-answer notebook, which needs no ``intent``.

        Returns:
            Dict carrying the build job.

        Raises:
            MammothValidationError: If the brief is not one the route takes.
        """
        try:
            typed = (
                params
                if isinstance(params, GenerateV3Params)
                else GenerateV3Params.model_validate(params)
            )
        except ValidationError as exc:
            raise MammothValidationError(f"Invalid dashboard generation parameters: {exc}") from exc
        return await self._client._request_json(
            "POST",
            "/dashboards/v3/generate",
            json={"params": typed.model_dump(mode="json", exclude_unset=True)},
        )

    async def get(self, dashboard_id: int) -> dict[str, Any]:
        """Get dashboard details.

        Args:
            dashboard_id: ID of the dashboard.

        Returns:
            Dict with dashboard details.
        """
        return await self._client._request_json("GET", f"/dashboards/{dashboard_id}")

    async def add_pages(self, dashboard_id: int, body: AddPagesSpec) -> AddPagesResponse:
        """Append structural pages and start the asynchronous dashboard bake."""
        if isinstance(dashboard_id, bool) or not isinstance(dashboard_id, int) or dashboard_id <= 0:
            raise MammothValidationError(ERR_DASHBOARD_ID_POSITIVE.format(dashboard_id))
        try:
            typed = body if isinstance(body, AddPagesSpec) else AddPagesSpec.model_validate(body)
        except ValidationError as exc:
            raise MammothValidationError(f"Invalid add-pages parameters: {exc}") from exc
        response = await self._client._request_json(
            "POST",
            f"/dashboards/{dashboard_id}/pages",
            json=typed.model_dump(mode="json", exclude_none=True),
        )
        try:
            return AddPagesResponse.model_validate(response)
        except ValidationError as exc:
            raise MammothValidationError(f"Invalid add-pages response: {exc}") from exc

    async def extract_context(self, body: ContextExtractSpec) -> dict[str, Any]:
        """Extract a context file into slot suggestions (release route)."""
        try:
            typed = (
                body
                if isinstance(body, ContextExtractSpec)
                else ContextExtractSpec.model_validate(body)
            )
        except ValidationError as exc:
            raise MammothValidationError(f"Invalid context-extract parameters: {exc}") from exc
        response = await self._client._request_json(
            "POST",
            "/dashboards/v3/contexts/extract",
            json=typed.model_dump(mode="json", exclude_none=True),
        )
        try:
            return ContextExtractResponse.model_validate(response).model_dump(mode="json")
        except ValidationError as exc:
            raise MammothValidationError(f"Invalid context-extract response: {exc}") from exc

    async def extract_exemplar(self, body: ExemplarExtractSpec) -> dict[str, Any]:
        """Extract an example report into an editable dashboard spec."""
        try:
            typed = (
                body
                if isinstance(body, ExemplarExtractSpec)
                else ExemplarExtractSpec.model_validate(body)
            )
        except ValidationError as exc:
            raise MammothValidationError(f"Invalid exemplar-extract parameters: {exc}") from exc
        response = await self._client._request_json(
            "POST",
            "/dashboards/v3/exemplar/extract",
            json=typed.model_dump(mode="json", exclude_none=True),
        )
        try:
            return ExemplarExtractResponse.model_validate(response).model_dump(mode="json")
        except ValidationError as exc:
            raise MammothValidationError(f"Invalid exemplar-extract response: {exc}") from exc

    async def swap_data(self, dashboard_id: int, body: SwapDataSpec) -> ObjectJobSchema:
        """Re-point a v3 dashboard at a different dataset."""
        if isinstance(dashboard_id, bool) or not isinstance(dashboard_id, int) or dashboard_id <= 0:
            raise MammothValidationError(ERR_DASHBOARD_ID_POSITIVE.format(dashboard_id))
        try:
            typed = body if isinstance(body, SwapDataSpec) else SwapDataSpec.model_validate(body)
        except ValidationError as exc:
            raise MammothValidationError(f"Invalid swap-data parameters: {exc}") from exc
        response = await self._client._request_json(
            "POST",
            f"/dashboards/v3/{dashboard_id}/swap-data",
            json=typed.model_dump(mode="json", exclude_none=True),
        )
        try:
            return ObjectJobSchema.model_validate(response)
        except ValidationError as exc:
            raise MammothValidationError(f"Invalid swap-data response: {exc}") from exc

    async def take_pending_template(self) -> dict[str, Any]:
        """Claim the pending dashboard template for the workspace."""
        response = await self._client._request_json("POST", "/dashboards/v3/templates/pending")
        try:
            return PendingTemplateResponse.model_validate(response).model_dump(mode="json")
        except ValidationError as exc:
            raise MammothValidationError(f"Invalid pending-template response: {exc}") from exc

    async def use_template(self, slug: str, body: UseTemplateSpec) -> ObjectJobSchema | JobResponse:
        """Instantiate a dashboard template on its sample data."""
        if not isinstance(slug, str) or not slug:
            raise MammothValidationError("`slug` must be a non-empty string.")
        try:
            typed = (
                body if isinstance(body, UseTemplateSpec) else UseTemplateSpec.model_validate(body)
            )
        except ValidationError as exc:
            raise MammothValidationError(f"Invalid use-template parameters: {exc}") from exc
        response = await self._client._request_json(
            "POST",
            f"/dashboards/v3/templates/{quote(slug, safe='')}/use",
            json=typed.model_dump(mode="json", exclude_none=True),
        )
        try:
            if isinstance(response, dict) and "job" in response:
                return JobResponse.model_validate(response)
            return ObjectJobSchema.model_validate(response)
        except ValidationError as exc:
            raise MammothValidationError(f"Invalid use-template response: {exc}") from exc

    async def render_figure_svg(self, spec: dict[str, Any], style_id: str | None = None) -> str:
        """Render one figure to an SVG document, with no board and no write.

        Args:
            spec: The engine figure spec: ``chart`` ("bar" or "table"), ``title`` and
                the data (``data`` of ``label``/``value`` for a bar, ``columns`` and
                ``rows`` of ``cells`` for a table).
            style_id: Optional saved style to render with.

        Returns:
            The SVG document as text.

        Raises:
            MammothValidationError: If ``spec`` is not a dict, or the response holds no SVG.
        """
        if not isinstance(spec, dict) or not spec:
            raise MammothValidationError("`spec` must be a non-empty dict.")
        response = await self._client._request_json(
            "POST",
            "/dashboards/v3/render/svg",
            json={"spec": spec, "style_id": style_id},
        )
        svg = response.get("svg")
        if not isinstance(svg, str) or not svg:
            raise MammothValidationError("Invalid render-svg response: no `svg` string.")
        return svg

    async def assess_twb(self, file: str | Path) -> TwbAssessResponse:
        """Assess a Tableau workbook without importing it."""
        return await self._assess_upload(file, "/dashboards/v3/twb/assess", TwbAssessResponse)

    async def assess_pbix(self, file: str | Path) -> PbixAssessResponse:
        """Assess a Power BI workbook without importing it."""
        return await self._assess_upload(file, "/dashboards/v3/pbix/assess", PbixAssessResponse)

    async def import_workbook(
        self, file: str | Path, project_id: int | None = None
    ) -> ImportDatasetResponse:
        """Import a workbook into a project-scoped dataset."""
        if isinstance(project_id, bool) or (
            project_id is not None and not isinstance(project_id, int)
        ):
            raise MammothValidationError("`project_id` must be an integer or None.")
        try:
            path = Path(file)
        except (TypeError, ValueError) as exc:
            raise MammothValidationError("`file` must be a valid local path.") from exc
        if not path.is_file():
            raise MammothValidationError(f"File not found: {path}")
        try:
            opened = path.open("rb")
        except OSError as exc:
            raise MammothValidationError(f"File cannot be opened: {path}") from exc
        try:
            response = await self._client._request_json(
                "POST",
                "/dashboards/v3/import/dataset",
                data={"project_id": str(project_id)} if project_id is not None else None,
                files=[("file", (os.path.basename(path), opened, "application/octet-stream"))],
            )
        finally:
            opened.close()
        try:
            return ImportDatasetResponse.model_validate(response)
        except ValidationError as exc:
            raise MammothValidationError(f"Invalid workbook import response: {exc}") from exc

    async def attachment_create(self, file: str | Path) -> dict[str, Any]:
        """Attach a local workbook to the chat so the agent can read it.

        Args:
            file: Local workbook (``.pbix``, ``.twb`` or ``.twbx``).

        Returns:
            The created attachment as the server answers it; its id names the attachment
            in :meth:`attachment_intent` and :meth:`attachment_assess`.

        Raises:
            MammothValidationError: If *file* is not a readable local file.
        """
        return await self._post_workbook(file, "/dashboards/v3/attachments")

    async def chat_attachment_upload(self, dashboard_id: int, file: str | Path) -> dict[str, Any]:
        """Keep a file the user attaches in a dashboard's editor chat, to read in a turn.

        One picture (PNG, JPEG, WebP or GIF), PDF or Word file, or a text file, up to 50 MB
        (a PDF or Word file up to 20 MB; text is cut to its first part).
        A picture is scaled to 1500 px and refused when it is still over 2 MB after that;
        a PDF or Word file has its first 50 pages read. It is kept with the board's chat,
        once per content, never on the board itself. A spreadsheet is refused (it belongs
        in the data import), as is a ``.pbix`` or ``.twb`` workbook (use
        :meth:`attachment_create`).

        Args:
            dashboard_id: ID of the dashboard.
            file: Local file to attach.

        Returns:
            Dict with ``ref`` (what a chat turn's ``attachments`` names), ``name``, ``kind``
            (``image``, ``document`` or ``text``), ``media_type``, ``byte_size`` and, for a
            document, ``pages``, ``pages_read``, ``words`` and ``truncated``.

        Raises:
            MammothValidationError: If *dashboard_id* is not positive, *file* is not a
                readable local file, it is empty, over 50 MB, or a PDF or Word file over 20 MB.
        """
        if isinstance(dashboard_id, bool) or not isinstance(dashboard_id, int) or dashboard_id <= 0:
            raise MammothValidationError(ERR_DASHBOARD_ID_POSITIVE.format(dashboard_id))
        try:
            size = Path(file).stat().st_size
        except (TypeError, ValueError, OSError):
            size = None  # `_post_workbook` names the problem (missing or unreadable file)
        if size == 0:
            raise MammothValidationError(ERR_CHAT_ATTACHMENT_EMPTY.format(file))
        if size is not None and size > CHAT_ATTACHMENT_MAX_BYTES:
            raise MammothValidationError(ERR_CHAT_ATTACHMENT_TOO_LARGE.format(size))
        if (
            size is not None
            and size > CHAT_ATTACHMENT_DOCUMENT_MAX_BYTES
            and _is_pdf_or_word(Path(file))
        ):
            raise MammothValidationError(ERR_CHAT_ATTACHMENT_DOCUMENT_TOO_LARGE.format(size))
        return await self._post_workbook(file, f"/dashboards/{dashboard_id}/chat/attachments")

    async def _post_workbook(self, file: str | Path, endpoint: str) -> dict[str, Any]:
        try:
            path = Path(file)
        except (TypeError, ValueError) as exc:
            raise MammothValidationError("`file` must be a valid local path.") from exc
        if not path.is_file():
            raise MammothValidationError(f"File not found: {path}")
        try:
            opened = path.open("rb")
        except OSError as exc:
            raise MammothValidationError(f"File cannot be opened: {path}") from exc
        try:
            return await self._client._request_json(
                "POST",
                endpoint,
                files=[("file", (os.path.basename(path), opened, "application/octet-stream"))],
            )
        finally:
            opened.close()

    async def _assess_upload(self, file: str | Path, endpoint: str, model: Any) -> Any:
        response = await self._post_workbook(file, endpoint)
        try:
            return model.model_validate(response)
        except ValidationError as exc:
            raise MammothValidationError(f"Invalid workbook assessment response: {exc}") from exc

    async def powerbi_preflight(self, dashboard_id: int) -> PowerBiPreflightResponse:
        """What a Power BI export of this dashboard would carry (release route)."""
        if isinstance(dashboard_id, bool) or not isinstance(dashboard_id, int) or dashboard_id <= 0:
            raise MammothValidationError(ERR_DASHBOARD_ID_POSITIVE.format(dashboard_id))
        response = await self._client._request_json("GET", f"/dashboards/{dashboard_id}/powerbi")
        try:
            return PowerBiPreflightResponse.model_validate(response)
        except ValidationError as exc:
            raise MammothValidationError(f"Invalid Power BI preflight response: {exc}") from exc

    async def tableau_preflight(self, dashboard_id: int) -> TableauPreflightResponse:
        """What a Tableau export of this dashboard would carry (release route)."""
        if isinstance(dashboard_id, bool) or not isinstance(dashboard_id, int) or dashboard_id <= 0:
            raise MammothValidationError(ERR_DASHBOARD_ID_POSITIVE.format(dashboard_id))
        response = await self._client._request_json("GET", f"/dashboards/{dashboard_id}/tableau")
        try:
            return TableauPreflightResponse.model_validate(response)
        except ValidationError as exc:
            raise MammothValidationError(f"Invalid Tableau preflight response: {exc}") from exc

    async def powerbi_export_artifact(self, dashboard_id: int) -> dict[str, Any]:
        """Fetch the raw Power BI export artifact (release route).

        SDK-only: :meth:`export_powerbi` decodes ``content_base64`` and writes
        the result to disk; that is the reviewed CLI command.
        """
        if isinstance(dashboard_id, bool) or not isinstance(dashboard_id, int) or dashboard_id <= 0:
            raise MammothValidationError(ERR_DASHBOARD_ID_POSITIVE.format(dashboard_id))
        return await self._client._request_binary(
            "GET", f"/dashboards/{dashboard_id}/powerbi/export"
        )

    async def tableau_export_artifact(self, dashboard_id: int) -> dict[str, Any]:
        """Fetch the raw Tableau export artifact (release route).

        SDK-only: :meth:`export_tableau` decodes ``content_base64`` and writes
        the result to disk; that is the reviewed CLI command.
        """
        if isinstance(dashboard_id, bool) or not isinstance(dashboard_id, int) or dashboard_id <= 0:
            raise MammothValidationError(ERR_DASHBOARD_ID_POSITIVE.format(dashboard_id))
        return await self._client._request_binary(
            "GET", f"/dashboards/{dashboard_id}/tableau/export"
        )

    async def export_powerbi(
        self, dashboard_id: int, output_path: str | Path | None = None
    ) -> Path:
        """Download this dashboard as a Power BI project (.zip) to a local file.

        The zip holds the PBIP project, a CSV snapshot of the data, and a
        readme written for someone who has never seen the Mammoth original.
        See :meth:`powerbi_preflight` for what will convert before committing
        to the download.

        Args:
            dashboard_id: ID of the dashboard (must be > 0).
            output_path: Path for the .zip file (auto-generated if not provided).

        Returns:
            Path to the downloaded file.
        """
        return await self._download_bi_export(dashboard_id, "powerbi", output_path)

    async def export_tableau(
        self, dashboard_id: int, output_path: str | Path | None = None
    ) -> Path:
        """Download this dashboard as a Tableau workbook (.twbx) to a local file.

        One file, no refresh step and no gateway -- a .twbx carries its own
        data. See :meth:`tableau_preflight` for what will convert before
        committing to the download.

        Args:
            dashboard_id: ID of the dashboard (must be > 0).
            output_path: Path for the .twbx file (auto-generated if not provided).

        Returns:
            Path to the downloaded file.
        """
        return await self._download_bi_export(dashboard_id, "tableau", output_path)

    async def _download_bi_export(
        self,
        dashboard_id: int,
        target: Literal["powerbi", "tableau"],
        output_path: str | Path | None,
    ) -> Path:
        if isinstance(dashboard_id, bool) or not isinstance(dashboard_id, int) or dashboard_id <= 0:
            raise MammothValidationError(ERR_DASHBOARD_ID_POSITIVE.format(dashboard_id))
        artifact = (
            await self.powerbi_export_artifact(dashboard_id)
            if target == "powerbi"
            else await self.tableau_export_artifact(dashboard_id)
        )
        try:
            content = base64.b64decode(artifact["content_base64"])
        except (KeyError, ValueError) as exc:
            raise MammothValidationError(f"Invalid {target} export artifact response.") from exc
        path = (
            Path(output_path)
            if output_path
            else Path(f"dashboard_{dashboard_id}_{target}.{_BI_EXPORT_EXTENSIONS[target]}")
        )
        return await asyncio.to_thread(_write_bytes_atomic, content, path)

    async def update(
        self,
        dashboard_id: int,
        patch: _list[DashboardPatchItem],
    ) -> dict[str, Any]:
        """Update a dashboard with patch operations.

        The patch items look like RFC 6902 JSON Patch but ``path`` is a bare
        field name from :class:`~mammoth.models.dashboards.DashboardPatchPath`
        (``"title"``, ``"intent"``, ``"theme"``, ``"pages"``, ``"filters"``),
        not a JSON pointer: ``"/title"`` is rejected.

        Args:
            dashboard_id: ID of the dashboard (must be > 0).
            patch: Non-empty list of :class:`~mammoth.models.dashboards.DashboardPatchItem`
                describing the operations to apply.

                Supported combos:

                * ``op=add, path=intent`` — trigger AI edit; value must be str ≥ 10 chars.
                * ``op=replace, path=title`` — rename dashboard; value must be str.
                * ``op=replace, path=theme`` — change theme; value must be str.

        Returns:
            Dict with updated dashboard info.

        Raises:
            MammothValidationError: If *dashboard_id* ≤ 0, *patch* is empty, or
                an ``intent`` value is too short / a ``title``/``theme`` value is
                not a string.
        """
        if dashboard_id <= 0:
            raise MammothValidationError(ERR_DASHBOARD_ID_POSITIVE.format(dashboard_id))
        if not patch:
            raise MammothValidationError(ERR_PATCH_EMPTY)
        for item in patch:
            _validate_patch_item(item)

        body: dict[str, Any] = {
            "patch": [
                {"op": item.op.value, "path": item.path.value, "value": item.value}
                for item in patch
            ]
        }
        return await self._client._request_json("PATCH", f"/dashboards/{dashboard_id}", json=body)

    async def delete(self, dashboard_id: int) -> dict[str, Any]:
        """Delete a dashboard.

        Args:
            dashboard_id: ID of the dashboard.

        Returns:
            Dict with deletion result.
        """
        return await self._client._request_json("DELETE", f"/dashboards/{dashboard_id}")

    async def archive(self, dashboard_id: int, archived: bool) -> Any:
        """Set whether a dashboard is archived.

        ``archived=True`` archives the dashboard and ``archived=False``
        restores it. The API declares no response body schema and the live
        server answers with a non-object JSON value, so any 2xx JSON body is
        accepted and returned unchanged instead of being rejected as a
        response-contract violation on a write that already committed.
        """
        if isinstance(dashboard_id, bool) or not isinstance(dashboard_id, int) or dashboard_id <= 0:
            raise MammothValidationError(ERR_DASHBOARD_ID_POSITIVE.format(dashboard_id))
        if not isinstance(archived, bool):
            raise MammothValidationError("`archived` must be a boolean.")
        return await self._client._request(
            "POST", f"/dashboards/{dashboard_id}/archive", json={"archived": archived}
        )

    async def get_sources(self) -> _list[dict[str, Any]]:
        """Get available dashboard data sources.

        .. note::

            This endpoint may return HTTP 500 on some server configurations.

        Returns:
            List of source dicts.
        """
        response = await self._client._request_json("GET", "/dashboards/sources")
        return response.get("sources", response if isinstance(response, _list) else [])

    async def get_analytics(self, dashboard_id: int) -> dict[str, Any]:
        """Get dashboard analytics (views, users).

        Args:
            dashboard_id: ID of the dashboard.

        Returns:
            Dict with analytics data.
        """
        return await self._client._request_json("GET", f"/dashboards/{dashboard_id}/analytics")

    async def share(
        self,
        dashboard_id: int,
        type_of_auth: DashboardAuthType,
        users: _list[DashboardShareUser] | None = None,
        password: str | None = None,
    ) -> dict[str, Any]:
        """Share a dashboard.

        Args:
            dashboard_id: ID of the dashboard (must be > 0).
            type_of_auth: Authentication model for the shared link.
            users: Optional list of :class:`~mammoth.models.dashboards.DashboardShareUser`
                granting per-user access.  Only used when *type_of_auth* is
                :attr:`~mammoth.models.dashboards.DashboardAuthType.MAMMOTH`;
                ignored for ``public`` / ``password``.  Each user must have a
                non-empty ``email``.
            password: The password viewers enter to open the link, 8 to 128
                characters.  Only valid with *type_of_auth*
                :attr:`~mammoth.models.dashboards.DashboardAuthType.PASSWORD`.
                Omit it when re-sharing as ``password`` to keep the current one.

        Returns:
            Dict with sharing result.

        Raises:
            MammothValidationError: If *dashboard_id* ≤ 0, any user has an
                empty ``email``, *password* is not 8 to 128 characters, or
                *password* is given with another *type_of_auth*.
        """
        if dashboard_id <= 0:
            raise MammothValidationError(ERR_DASHBOARD_ID_POSITIVE.format(dashboard_id))
        if users is not None:
            for user in users:
                if not user.email:
                    raise MammothValidationError(ERR_SHARE_USER_EMAIL_EMPTY)
        if password is not None:
            if type_of_auth is not DashboardAuthType.PASSWORD:
                raise MammothValidationError(ERR_SHARE_PASSWORD_AUTH.format(type_of_auth.value))
            if not SHARE_PASSWORD_MIN_LENGTH <= len(password) <= SHARE_PASSWORD_MAX_LENGTH:
                raise MammothValidationError(
                    ERR_SHARE_PASSWORD_LENGTH.format(
                        min=SHARE_PASSWORD_MIN_LENGTH,
                        max=SHARE_PASSWORD_MAX_LENGTH,
                        length=len(password),
                    )
                )

        auth_dict: dict[str, Any] = {"type_of_auth": type_of_auth.value}
        if users is not None and type_of_auth is DashboardAuthType.MAMMOTH:
            auth_dict["options"] = {
                "users": [
                    {"email": u.email, "role": u.role.value, "shared": u.shared} for u in users
                ]
            }
        if password is not None:
            auth_dict["options"] = {"password": password}

        body: dict[str, Any] = {"params": {"auth": auth_dict}}
        # Like ``archive``, the share route declares no response body schema;
        # accept whatever JSON the server returns for the committed write.
        return await self._client._request("POST", f"/dashboards/{dashboard_id}/share", json=body)

    async def action(
        self,
        dashboard_id: int,
        action: DashboardActionType,
        params_enabled: bool | None = None,
        params_view_id: int | None = None,
        params_sequence: int | None = None,
        params_filter_column: str | None = None,
        params_rooms: DashboardPublishRooms | None = None,
    ) -> dict[str, Any]:
        """Perform an action on a dashboard.

        Args:
            dashboard_id: ID of the dashboard (must be > 0).
            action: The action to execute.
            params_enabled: Required for ``auto-sync`` and ``auto-publish``;
                enables or disables the behaviour.
            params_view_id: Required (> 0) for ``delete-source``;
                optional for ``sync`` and ``auto-sync`` to scope to one source.
            params_sequence: The version to rewind to; required for ``restore``.
            params_filter_column: The column rows are filtered on; required
                when ``set-rls-config`` turns row-level security on.
            params_rooms: ``publish-presentation`` only: what to do about the Ask rooms
                the new version would hide the board in, after the server refused with
                409 4DASH030. ``add`` adds the tables to each room; ``hide`` publishes
                and leaves the board hidden there. Ask the person which one.

        Returns:
            Dict with action result (with ``rooms`` when *params_rooms* was sent).

        Raises:
            MammothValidationError: If *dashboard_id* ≤ 0, ``auto-sync`` /
                ``auto-publish`` are called without *params_enabled*, or
                ``delete-source`` is called without a positive *params_view_id*,
                or *params_rooms* is not ``add`` / ``hide`` or is sent with an
                action other than ``publish-presentation``.
        """
        if dashboard_id <= 0:
            raise MammothValidationError(ERR_DASHBOARD_ID_POSITIVE.format(dashboard_id))
        if action is DashboardActionType.AUTO_SYNC and params_enabled is None:
            raise MammothValidationError(ERR_AUTO_SYNC_NEEDS_ENABLED)
        if action is DashboardActionType.AUTO_PUBLISH and params_enabled is None:
            raise MammothValidationError(ERR_AUTO_PUBLISH_NEEDS_ENABLED)
        if action is DashboardActionType.DELETE_SOURCE:
            if params_view_id is None:
                raise MammothValidationError(ERR_DELETE_SOURCE_NEEDS_VIEW_ID)
            if params_view_id <= 0:
                raise MammothValidationError(ERR_VIEW_ID_POSITIVE.format(params_view_id))
        if params_view_id is not None and params_view_id <= 0:
            raise MammothValidationError(ERR_VIEW_ID_POSITIVE.format(params_view_id))
        if params_rooms is not None and action is not DashboardActionType.PUBLISH_PRESENTATION:
            raise MammothValidationError(ERR_ROOMS_NEEDS_PUBLISH_PRESENTATION.format(action.value))

        body: dict[str, Any] = {"action": action.value}
        params: dict[str, Any] = {}
        if params_enabled is not None:
            params["enabled"] = params_enabled
        if params_view_id is not None:
            params["view_id"] = params_view_id
        if params_sequence is not None:
            params["sequence"] = params_sequence
        if params_filter_column is not None:
            params["filter_column"] = params_filter_column
        if params_rooms is not None:
            try:
                params["rooms"] = DashboardPublishRooms(params_rooms).value
            except ValueError as exc:
                raise MammothValidationError(ERR_ROOMS_CHOICE.format(params_rooms)) from exc
        if params:
            body["params"] = params

        return await self._client._request_json(
            "POST", f"/dashboards/{dashboard_id}/action", json=body
        )

    async def view_link_get(self, view_id: int) -> dict[str, Any]:
        """Read the public link of a view, if it has one.

        Args:
            view_id: ID of the view (dataview).

        Returns:
            Dict with ``exists``, ``live``, ``sample_data``, ``dashboard_id``, ``url`` (the
            viewer token), ``type_of_auth``, ``downloads``, ``columns`` (``None`` means every
            column) and ``ask_columns``/``never_columns`` (columns that may hold personal
            details). A view with no link answers ``{"exists": false, ...}``.
        """
        return await self._client._request_json("GET", f"/dashboards/v3/view-links/{view_id}")

    async def view_link_create(
        self,
        view_id: int,
        title: str = "",
        columns: builtins.list[str] | None = None,
        project_id: int | None = None,
    ) -> dict[str, Any]:
        """Create the public link of a view, or put an existing one live.

        Idempotent: the first call makes a public one-page Explore board that follows the
        view's refreshes, and every call publishes it once it has baked. ``ready`` false in the
        answer means call again in a moment.

        Args:
            view_id: ID of the view (dataview).
            title: Name of the link's board (the server uses the view's name when empty).
            columns: Display names of the columns readers may see; ``None`` shows every column.
            project_id: Project to file the link's board in (optional).

        Returns:
            The link as :meth:`view_link_get` returns it, plus ``ready``.

        Raises:
            MammothAPIError: With a plain message when the view reads sample data or the
                workspace already has 100 view links; other refusals pass through.
        """
        params: dict[str, Any] = {"title": title, "columns": columns}
        query = {"project_id": project_id} if project_id is not None else None
        try:
            return await self._client._request_json(
                "POST",
                f"/dashboards/v3/view-links/{view_id}",
                json={"params": params},
                params=query,
            )
        except MammothAPIError as exc:
            refusal = view_link_refusal(exc)
            if refusal is None:
                raise
            raise MammothAPIError(
                refusal,
                status_code=exc.status_code,
                response_body=exc.response_body,
                method=exc.method,
                request_id=exc.request_id,
                details=exc.details,
            ) from exc

    async def view_link_settings_set(
        self,
        view_id: int,
        columns: builtins.list[str] | None = None,
        all_columns: bool = False,
        downloads: bool | None = None,
        up_to_date: bool | None = None,
    ) -> dict[str, Any]:
        """Change what the readers of a view's link get.

        A column or download change starts a re-bake that goes live by itself; call
        :meth:`view_link_create` to wait for it.

        Args:
            view_id: ID of the view (dataview).
            columns: Display names of the columns readers may see; ``None`` leaves them as set.
            all_columns: Show every column again (wins over ``columns``).
            downloads: Whether readers may download the data; ``None`` leaves it as set.
            up_to_date: Whether the link follows the view's refreshes; ``None`` leaves it.

        Returns:
            The link as :meth:`view_link_get` returns it.

        Raises:
            MammothValidationError: If nothing is given to change.
        """
        if not all_columns and columns is None and downloads is None and up_to_date is None:
            raise MammothValidationError(
                "Give at least one of columns, all_columns, downloads or up_to_date."
            )
        params: dict[str, Any] = {"all_columns": all_columns}
        for key, value in (
            ("columns", columns),
            ("downloads", downloads),
            ("up_to_date", up_to_date),
        ):
            if value is not None:
                params[key] = value
        return await self._client._request_json(
            "PUT", f"/dashboards/v3/view-links/{view_id}/settings", json={"params": params}
        )

    async def get_by_url(self, url: str) -> dict[str, Any]:
        """Get dashboard by URL slug.

        Args:
            url: Dashboard URL slug.

        Returns:
            Dict with dashboard details.
        """
        return await self._client._request_json("GET", f"/dashboards/url/{url}")

    @staticmethod
    def _widget_data_params(
        widget_id: str,
        global_filters: dict[str, Any] | None,
        drilldown_filters: dict[str, Any] | None,
    ) -> dict[str, Any]:
        if not isinstance(widget_id, str) or not widget_id.strip():
            raise MammothValidationError("`widget_id` must be a non-empty string (widget UUID).")
        params: dict[str, Any] = {"widget_id": widget_id}
        if global_filters is not None:
            params["global_filters"] = global_filters
        if drilldown_filters is not None:
            params["drilldown_filters"] = drilldown_filters
        return params

    async def get_draft_data(
        self,
        dashboard_id: int,
        widget_id: str,
        global_filters: dict[str, Any] | None = None,
        drilldown_filters: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Get one widget's rows from a dashboard's draft (unpublished) state.

        The route is historically named ``GetDraftDataFromSql`` but the API
        contract takes a ``WidgetDataSpec``: ``{"params": {"widget_id", ...}}``.
        A top-level ``sql`` body is rejected with HTTP 400 ``params: Field
        required``.

        Args:
            dashboard_id: ID of the dashboard.
            widget_id: UUID of the widget whose data to fetch.
            global_filters: Sidebar filters, ``{column: value}``.
            drilldown_filters: Chart-click filters, ``{column: value}``
                (always exact match).

        Returns:
            Dict with a ``data`` list of row dicts.
        """
        params = self._widget_data_params(widget_id, global_filters, drilldown_filters)
        return await self._client._request_json(
            "POST", f"/dashboards/{dashboard_id}/getDraftData", json={"params": params}
        )

    async def get_publish_data(
        self,
        dashboard_id: int,
        widget_id: str,
        global_filters: dict[str, Any] | None = None,
        drilldown_filters: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Get one widget's rows from a dashboard's published state.

        Same ``WidgetDataSpec`` contract as :meth:`get_draft_data`.

        Args:
            dashboard_id: ID of the dashboard.
            widget_id: UUID of the widget whose data to fetch.
            global_filters: Sidebar filters, ``{column: value}``.
            drilldown_filters: Chart-click filters, ``{column: value}``.

        Returns:
            Dict with a ``data`` list of row dicts.
        """
        params = self._widget_data_params(widget_id, global_filters, drilldown_filters)
        return await self._client._request_json(
            "POST", f"/dashboards/{dashboard_id}/getPublishData", json={"params": params}
        )

    async def cancel_generation(self, dashboard_id: int) -> dict[str, Any]:
        """Cancel an in-progress AI dashboard generation.

        Args:
            dashboard_id: ID of the dashboard (must be > 0).

        Returns:
            Dict with cancellation result.

        Raises:
            MammothValidationError: If *dashboard_id* ≤ 0.
        """
        if dashboard_id <= 0:
            raise MammothValidationError(ERR_DASHBOARD_ID_POSITIVE.format(dashboard_id))
        return await self._client._request_json(
            "POST", f"/dashboards/{dashboard_id}/cancel-generation"
        )

    async def job_by_url(self, url: str, job_id: int) -> dict[str, Any]:
        """Get the status/result of an async dashboard job, addressed by URL slug.

        Args:
            url: Dashboard URL slug.
            job_id: ID of the job (must be > 0).

        Returns:
            Dict with job status/result.

        Raises:
            MammothValidationError: If *job_id* ≤ 0.
        """
        if job_id <= 0:
            raise MammothValidationError(ERR_JOB_ID_POSITIVE.format(job_id))
        return await self._client._request_json("GET", f"/dashboards/url/{url}/jobs/{job_id}")

    async def wait_for_job_by_url(
        self,
        url: str,
        job_id: int,
        timeout: float | None = None,
        poll_interval: float | None = None,
    ) -> dict[str, Any]:
        """Wait for a published-dashboard job through the URL-scoped job route.

        Jobs dispatched by the ``/dashboards/url/{url}/...`` routes are not
        readable through ``GET /jobs/{id}`` (the server answers ``4PERM002``),
        so poll :meth:`job_by_url` with the same timeout and failure semantics
        as :meth:`~mammoth.api.jobs.JobsAPI.wait_for_job`.
        """
        return await self._client.jobs.wait_for_job(
            job_id,
            timeout=timeout,
            poll_interval=poll_interval,
            fetch=lambda jid, _remaining: self.job_by_url(url, jid),
        )

    # ── Figure drill, rows and recipe; workspace chart types ─────

    def _dashboard_path(self, dashboard_id: int, tail: str) -> str:
        if isinstance(dashboard_id, bool) or not isinstance(dashboard_id, int) or dashboard_id <= 0:
            raise MammothValidationError(ERR_DASHBOARD_ID_POSITIVE.format(dashboard_id))
        return f"/dashboards/{dashboard_id}/{tail}"

    async def figure_drill(self, dashboard_id: int, body: dict[str, Any]) -> dict[str, Any]:
        """Drill one mark of a draft board's figure one level down (editors).

        Args:
            dashboard_id: ID of the dashboard.
            body: ``{"params": {"figure": FIGURE_KEY, "path": [{"key": MARK}, ...]}}``.
                ``FIGURE_KEY`` is the figure's key on the board, ``PAGE:SLOT:ID`` (the
                keys of ``meta.figures`` in the canvas, e.g. ``p1:add:t-Eh6h-ImH``);
                ``path`` holds 1-4 marks from the top level (e.g. a region); ``series``,
                ``filter_state`` and ``rls_preview_value`` are optional. A figure with
                no level below answers 400 ``drill_no_level``.

        Returns:
            Dict with ``job_id`` (the groups land under ``descriptor_id`` when it is
            done), ``level_field``, ``level_label`` and, for a date trend, ``grain``.
        """
        return await self._client._request_json(
            "POST", self._dashboard_path(dashboard_id, "drill"), json=body
        )

    async def published_drill(self, url: str, body: dict[str, Any]) -> dict[str, Any]:
        """Drill one mark of a published board's figure one level down (any viewer).

        Same body and answer as :meth:`figure_drill`; follow the job with
        :meth:`wait_for_job_by_url`. Refused (403 ``drill_disabled``) until the
        figure's reader setting lets readers drill.
        """
        return await self._client._request_json("POST", f"/dashboards/url/{url}/drill", json=body)

    async def figure_rows(self, dashboard_id: int, body: dict[str, Any]) -> dict[str, Any]:
        """Read the records behind one chart mark or KPI card of a draft board (editors).

        Up to 500 rows, their count and, for plain sums, their total, as one job.
        Needs edit rights and access to the dataview the figure reads; it works
        before the figure's reader setting is on.

        Args:
            dashboard_id: ID of the dashboard.
            body: ``{"params": {"figure": FIGURE_KEY, "key": MARK}}``: the figure's
                ``PAGE:SLOT:ID`` key (see :meth:`figure_drill`) and, for a chart, the
                mark's value (a KPI card needs none); ``path`` (drill steps),
                ``series``, ``filter_state`` and ``rls_preview_value`` are optional.

        Returns:
            Dict with ``job_id``, ``descriptor_ids`` (where the rows, count and
            total land), ``columns`` and ``applied_filters``.
        """
        return await self._client._request_json(
            "POST", self._dashboard_path(dashboard_id, "rows"), json=body
        )

    async def published_rows(self, url: str, body: dict[str, Any]) -> dict[str, Any]:
        """Read the records behind a mark of a published board (signed-in readers).

        Same body and answer as :meth:`figure_rows`, under the reader's row-level
        scope and only for a figure whose reader setting is on (403 ``rows_disabled``
        otherwise). Refused on public links and signed embeds.
        """
        return await self._client._request_json("POST", f"/dashboards/url/{url}/rows", json=body)

    async def figure_recipe(self, dashboard_id: int, body: dict[str, Any]) -> dict[str, Any]:
        """Turn a described chart into a figure spec: a library chart, or a custom drawing.

        A library chart that draws the description wins; otherwise the server writes
        a query binding and a drawing recipe over its output columns, and falls back
        to the closest library chart when that cannot be drawn. Nothing is saved:
        add the returned ``added`` spec with :meth:`figure_add`.

        Args:
            dashboard_id: ID of the dashboard (its draft's table is read).
            body: ``{"params": {"describe": TEXT}}`` (up to 500 characters), with
                optional ``page_id`` (that page's table) and ``force_custom`` (draw
                it even when a library chart fits).

        Returns:
            Dict with ``outcome`` (``library``, ``custom``, ``fallback`` or
            ``refused``), ``kind``, ``added`` (the figure spec), ``message``,
            ``actions`` and ``problems``.
        """
        return await self._client._request_json(
            "POST", self._dashboard_path(dashboard_id, "figure-recipe"), json=body
        )

    async def chart_type_list(self) -> dict[str, Any]:
        """List the workspace's saved chart types, newest first.

        Returns:
            Dict with ``chart_types``.
        """
        return await self._client._request_json("GET", "/dashboards/v3/chart-types")

    async def chart_type_create(self, body: dict[str, Any]) -> dict[str, Any]:
        """Save a custom chart as a workspace chart type (owners, admins and members).

        The server keeps its validator's canonical recipe and refuses (400, with the
        reason) a name, needs, recipe or binding template that breaks a rule, or a
        workspace that already keeps 200 chart types.

        Args:
            body: ``{"params": {"name": ..., "recipe": {...}, "needs": [...]}}``, with
                an optional ``binding_template``; take the recipe from a custom
                figure that :meth:`figure_recipe` drew.

        Returns:
            The saved chart type.
        """
        return await self._client._request_json("POST", "/dashboards/v3/chart-types", json=body)

    async def chart_type_delete(self, chart_type_id: str) -> dict[str, Any]:
        """Delete a workspace chart type (workspace owners, admins and members).

        Args:
            chart_type_id: ID of the chart type.
        """
        await self._client._request_json("DELETE", f"/dashboards/v3/chart-types/{chart_type_id}")
        return {"chart_type_id": chart_type_id, "deleted": True}

    async def published_data_by_url(self, url: str, body: dict[str, Any]) -> dict[str, Any]:
        """Get published dashboard widget data via SQL, addressed by URL slug.

        Args:
            url: Dashboard URL slug.
            body: Widget data request payload (``WidgetDataSpec``), e.g.
                ``{"params": {"widget_id": ..., "global_filters": {...},
                "drilldown_filters": {...}}}``.

        Returns:
            Dict with query results (may include a job ID for async execution).
        """
        return await self._client._request_json(
            "POST", f"/dashboards/url/{url}/getPublishData", json=body
        )

    async def restore(self, dashboard_id: int) -> dict[str, Any]:
        """Restore a trashed dashboard.

        Args:
            dashboard_id: ID of the dashboard (must be > 0).

        Returns:
            Dict with restore result.

        Raises:
            MammothValidationError: If *dashboard_id* ≤ 0.
        """
        if dashboard_id <= 0:
            raise MammothValidationError(ERR_DASHBOARD_ID_POSITIVE.format(dashboard_id))
        return await self._client._request_json("POST", f"/dashboards/{dashboard_id}/restore")

    async def trash(self, dashboard_id: int) -> dict[str, Any]:
        """Move a dashboard to trash.

        Args:
            dashboard_id: ID of the dashboard (must be > 0).

        Returns:
            Dict with trash result.

        Raises:
            MammothValidationError: If *dashboard_id* ≤ 0.
        """
        if dashboard_id <= 0:
            raise MammothValidationError(ERR_DASHBOARD_ID_POSITIVE.format(dashboard_id))
        return await self._client._request_json("POST", f"/dashboards/{dashboard_id}/trash")

    async def widget_data(self, dashboard_id: int, body: dict[str, Any]) -> dict[str, Any]:
        """Get data for multiple dashboard widgets in bulk.

        Args:
            dashboard_id: ID of the dashboard (must be > 0).
            body: Bulk widget data request payload (``BulkWidgetDataSpec``).

        Returns:
            Dict with per-widget data results.

        Raises:
            MammothValidationError: If *dashboard_id* ≤ 0.
        """
        if dashboard_id <= 0:
            raise MammothValidationError(ERR_DASHBOARD_ID_POSITIVE.format(dashboard_id))
        return await self._client._request_json(
            "POST", f"/dashboards/{dashboard_id}/widgets/data", json=body
        )

    async def widget_data_by_url(self, url: str, body: dict[str, Any]) -> dict[str, Any]:
        """Get data for multiple dashboard widgets in bulk, addressed by URL slug.

        Args:
            url: Dashboard URL slug.
            body: Bulk widget data request payload (``BulkWidgetDataSpec``).

        Returns:
            Dict with per-widget data results.
        """
        return await self._client._request_json(
            "POST", f"/dashboards/url/{url}/widgets/data", json=body
        )

    # ── embed: config / key / usage / preview-token / workspace secret ──────

    async def embed_config_get(self, dashboard_id: int) -> EmbedConfigResponse:
        """Read a board's embed settings.

        Args:
            dashboard_id: ID of the dashboard (must be > 0).

        Returns:
            The board's embed settings plus the URLs a snippet needs.

        Raises:
            MammothValidationError: If *dashboard_id* ≤ 0.
        """
        if isinstance(dashboard_id, bool) or not isinstance(dashboard_id, int) or dashboard_id <= 0:
            raise MammothValidationError(ERR_DASHBOARD_ID_POSITIVE.format(dashboard_id))
        response = await self._client._request_json(
            "GET", f"/dashboards/{dashboard_id}/embed/config"
        )
        return EmbedConfigResponse.model_validate(response)

    async def embed_config_set(
        self,
        dashboard_id: int,
        mode: Literal["key", "signed"] | None = None,
        allow_any_origin: bool | None = None,
        allowed_origins: _list[str] | None = None,
        appearance: dict[str, Any] | None = None,
        snippet: dict[str, Any] | None = None,
    ) -> EmbedConfigResponse:
        """Save a board's embed settings (mode, origin allowlist, appearance).

        Only the fields you pass are sent, and the server keeps the saved value of
        every field you leave out, so setting the origins never moves a Signed
        board back to Key or clears its appearance.

        Args:
            dashboard_id: ID of the dashboard (must be > 0).
            mode: ``key`` (the board's embed key) or ``signed`` (a host-signed
                token): the tier a board without a public link is on. Saved
                while the board is public, and used once its link is removed.
            allow_any_origin: Any site may frame the board. Set false to
                restrict framing to *allowed_origins*.
            allowed_origins: Origin patterns allowed to frame the board while
                *allow_any_origin* is false. At most 20.
            appearance: The board's saved embed look (theme, filters, tile, ...).
            snippet: How the embed snippet is shaped (``height`` etc.).

        Returns:
            The board's updated embed settings.

        Raises:
            MammothValidationError: If *dashboard_id* ≤ 0 or the parameters
                fail validation (e.g. more than 20 *allowed_origins*).
        """
        if isinstance(dashboard_id, bool) or not isinstance(dashboard_id, int) or dashboard_id <= 0:
            raise MammothValidationError(ERR_DASHBOARD_ID_POSITIVE.format(dashboard_id))
        given = {
            name: value
            for name, value in (
                ("mode", mode),
                ("allow_any_origin", allow_any_origin),
                ("allowed_origins", allowed_origins),
                ("appearance", appearance),
                ("snippet", snippet),
            )
            if value is not None
        }
        try:
            typed = EmbedConfigParams(**given)
        except ValidationError as exc:
            raise MammothValidationError(f"Invalid embed config parameters: {exc}") from exc
        response = await self._client._request_json(
            "PUT",
            f"/dashboards/{dashboard_id}/embed/config",
            json={"params": typed.model_dump(mode="json", exclude_unset=True)},
        )
        return EmbedConfigResponse.model_validate(response)

    async def embed_key_rotate(
        self, dashboard_id: int, keep_previous: bool = True
    ) -> EmbedKeyResponse:
        """Create or rotate a board's embed key (Basic embeds).

        Args:
            dashboard_id: ID of the dashboard (must be > 0).
            keep_previous: Keep the replaced key usable for 24h (the default,
                for a planned rotation). Pass ``False`` to end it at once,
                for a leaked key.

        Returns:
            The board's new embed key (shown once here; readable again via
            :meth:`embed_config_get`).

        Raises:
            MammothValidationError: If *dashboard_id* ≤ 0.
        """
        if isinstance(dashboard_id, bool) or not isinstance(dashboard_id, int) or dashboard_id <= 0:
            raise MammothValidationError(ERR_DASHBOARD_ID_POSITIVE.format(dashboard_id))
        response = await self._client._request_json(
            "POST",
            f"/dashboards/{dashboard_id}/embed/key",
            json={"params": {"keep_previous": keep_previous}},
        )
        return EmbedKeyResponse.model_validate(response)

    async def embed_usage_get(self, dashboard_id: int) -> EmbedUsageResponse:
        """Get one board's embed registry: origins, tiles and render counts.

        Args:
            dashboard_id: ID of the dashboard (must be > 0).

        Returns:
            Per-origin render/health counts and the active-origin total.

        Raises:
            MammothValidationError: If *dashboard_id* ≤ 0.
        """
        if isinstance(dashboard_id, bool) or not isinstance(dashboard_id, int) or dashboard_id <= 0:
            raise MammothValidationError(ERR_DASHBOARD_ID_POSITIVE.format(dashboard_id))
        response = await self._client._request_json(
            "GET", f"/dashboards/{dashboard_id}/embed/usage"
        )
        return EmbedUsageResponse.model_validate(response)

    async def embed_usage_summary(self, dashboard_ids: _list[int]) -> dict[str, Any]:
        """Count the active embed origins of several boards in one call.

        The dashboard library's "embedded on N sites" figure. Boards outside
        the workspace are ignored by the route.

        Args:
            dashboard_ids: Non-empty list of dashboard ids (each > 0).

        Returns:
            Dict with ``counts`` (origins that loaded each board in the last
            90 days) and ``refused`` (origins refused per board).

        Raises:
            MammothValidationError: If *dashboard_ids* is empty or holds an id ≤ 0.
        """
        if not dashboard_ids:
            raise MammothValidationError(ERR_DASHBOARD_IDS_EMPTY)
        for dashboard_id in dashboard_ids:
            if (
                isinstance(dashboard_id, bool)
                or not isinstance(dashboard_id, int)
                or dashboard_id <= 0
            ):
                raise MammothValidationError(ERR_DASHBOARD_ID_POSITIVE.format(dashboard_id))
        return await self._client._request_json(
            "GET",
            f"/workspaces/{self._client.workspace_id}/dashboards/embed-usage",
            params={"ids": ",".join(str(i) for i in dashboard_ids)},
        )

    async def format_preview(self, dashboard_id: int, style: str) -> dict[str, Any]:
        """Dry-run a format switch: what carries over, what is added, what is lost.

        Computed by the server on a copy of the canvas; nothing is persisted.

        Args:
            dashboard_id: ID of the v3 dashboard (must be > 0).
            style: Target format/style name (non-empty), as ``dashboard style
                preset list`` names them.

        Returns:
            Dict with the carried and added counts and the ``not_shown`` ledger.

        Raises:
            MammothValidationError: If *dashboard_id* ≤ 0 or *style* is empty.
        """
        if isinstance(dashboard_id, bool) or not isinstance(dashboard_id, int) or dashboard_id <= 0:
            raise MammothValidationError(ERR_DASHBOARD_ID_POSITIVE.format(dashboard_id))
        if not style:
            raise MammothValidationError(ERR_STYLE_EMPTY)
        return await self._client._request_json(
            "GET", f"/dashboards/{dashboard_id}/format-preview", params={"style": style}
        )

    async def swap_fit(
        self,
        source_dashboard_id: int,
        target_dataview_ids: _list[int],
        include_over_budget: bool = False,
        seconds_budget: float | None = None,
    ) -> dict[str, Any]:
        """Score one board against candidate datasets before ``swap_data`` (no writes).

        Pure computation over dataset profiles: no model call, nothing persisted.

        Args:
            source_dashboard_id: The v3 board that would be re-pointed (must be > 0).
            target_dataview_ids: Candidate dataview ids, 1 to 60, returned in this order.
            include_over_budget: Score even datasets past the cost budget (an explicit
                per-dataset check).
            seconds_budget: Seconds of cold profile building the request may spend
                (0 to 30); the server default when omitted. 0 scores cached datasets only.

        Returns:
            Dict with ``fits`` (one entry per dataview: a grade with matched, total and
            reasons, or a ``skipped`` reason), ``cell_budget``, ``sample_dataview_ids``,
            ``seconds_spent`` and ``seconds_budget``.

        Raises:
            MammothValidationError: If an id is ≤ 0, the list is empty or over 60, or
                *seconds_budget* is outside 0 to 30.
        """
        _require_dashboard_id(source_dashboard_id)
        if not target_dataview_ids or len(target_dataview_ids) > _SWAP_FIT_MAX_TARGETS:
            raise MammothValidationError(ERR_SWAP_FIT_TARGETS)
        for dataview_id in target_dataview_ids:
            if isinstance(dataview_id, bool) or not isinstance(dataview_id, int) or dataview_id < 1:
                raise MammothValidationError(ERR_SWAP_FIT_TARGETS)
        if seconds_budget is not None and not 0 <= seconds_budget <= _SWAP_FIT_MAX_SECONDS:
            raise MammothValidationError(ERR_SWAP_FIT_SECONDS.format(seconds_budget))
        params: dict[str, Any] = {
            "source_dashboard_id": source_dashboard_id,
            "target_dataview_ids": _list(target_dataview_ids),
            "include_over_budget": include_over_budget,
        }
        if seconds_budget is not None:
            params["seconds_budget"] = seconds_budget
        return await self._client._request_json(
            "POST", "/dashboards/v3/swap/fit", json={"params": params}, operation_effect="read"
        )

    async def duplicate(
        self,
        dashboard_id: int,
        project_id: int | None = None,
        target_dataview_id: int | None = None,
        title: str | None = None,
        keep_tags: bool = False,
    ) -> DuplicateDashboardResponse:
        """Duplicate a v3 dashboard, optionally onto another view.

        With *target_dataview_id* the copy is made in that view's project and a data-swap
        job is queued to re-point it; wait for ``swap_job_id`` with ``client.wait_if_job``.
        The server titles the copy "Copy of <title>" and gives it no tags; *title* and
        *keep_tags* set both on the copy in the same call.

        Args:
            dashboard_id: ID of the dashboard to copy (must be > 0).
            project_id: Project to copy into when no target view is given.
            target_dataview_id: View to re-point the copy at (must be > 0 when given).
            title: Title for the copy, e.g. the source's own title (non-blank when given).
            keep_tags: Give the copy the source dashboard's tags.

        Returns:
            The new dashboard's ``id`` and ``swap_job_id`` (set only with a target view),
            plus ``title`` and ``tags`` when they were set.

        Raises:
            MammothValidationError: If an id is not a positive integer or *title* is blank.
        """
        _require_dashboard_id(dashboard_id)
        if target_dataview_id is not None:
            _require_attachment_view_id(target_dataview_id)
        if title is not None and (not isinstance(title, str) or not title.strip()):
            raise MammothValidationError(ERR_DUPLICATE_TITLE)
        source_tags = await self._tags_of(dashboard_id) if keep_tags else None
        params = {
            key: value
            for key, value in {
                "project_id": project_id,
                "target_dataview_id": target_dataview_id,
            }.items()
            if value is not None
        }
        response = await self._client._request_json(
            "POST",
            f"/dashboards/v3/{dashboard_id}/duplicate",
            params=params or None,
        )
        copy = DuplicateDashboardResponse.model_validate(response)
        extra: dict[str, Any] = {}
        if title is not None:
            await self.update(
                copy.id,
                [
                    DashboardPatchItem(
                        op=DashboardPatchOp.REPLACE, path=DashboardPatchPath.TITLE, value=title
                    )
                ],
            )
            extra["title"] = title
        if source_tags:
            await self.set_tags(copy.id, source_tags)
            extra["tags"] = source_tags
        return copy.model_copy(update=extra) if extra else copy

    async def _tags_of(self, dashboard_id: int) -> _list[str]:
        """The tags of one dashboard: only the list route carries them, so list its project."""
        details = await self.get(dashboard_id)
        project_id = details.get("project_id") if isinstance(details, dict) else None
        for board in await self.list(project_id=project_id):
            if isinstance(board, dict) and board.get("id") == dashboard_id:
                tags = board.get("tags") or []
                return [
                    str(tag.get("name", tag)) if isinstance(tag, dict) else str(tag) for tag in tags
                ]
        return []

    async def append_figure(
        self,
        dashboard_id: int,
        dataview_id: int,
        figure: dict[str, Any],
        banded: dict[str, Any] | None = None,
        page_id: str | None = None,
        page_new_title: str | None = None,
    ) -> dict[str, Any]:
        """Add one figure (an explore card) to a dashboard, with no LLM turn.

        The server checks the figure against the board's source and profile before it
        writes, appends it to the current draft and queues the bake.

        Args:
            dashboard_id: ID of the dashboard (must be > 0).
            dataview_id: The figure's source; must be the board's own view (must be > 0).
            figure: The figure as the canvas stores it, without its ``id`` (the server
                mints it): ``kind`` plus its bindings, for example ``measure``, ``dim``,
                ``agg``, ``title``.
            banded: Optional banded dimension, without its id; ``figure["dim"]`` then
                points at it.
            page_id: Land on this existing content page.
            page_new_title: Land on a new page with this title. With neither, the board's
                first content page, else a new "From Explore" page.

        Returns:
            Dict with ``sequence`` (the new draft head), ``bake_job_id`` (the async bake;
            wait with ``client.wait_if_job``), ``page_id``, ``figure_id`` and ``layout_key``.

        Raises:
            MammothValidationError: If an id is not positive, ``figure`` is empty, or both
                a page id and a new page title are given.
        """
        _require_dashboard_id(dashboard_id)
        if isinstance(dataview_id, bool) or not isinstance(dataview_id, int) or dataview_id <= 0:
            raise MammothValidationError(ERR_FIGURE_DATAVIEW_POSITIVE.format(dataview_id))
        if not isinstance(figure, dict) or not figure:
            raise MammothValidationError(ERR_FIGURE_EMPTY)
        if page_id is not None and page_new_title is not None:
            raise MammothValidationError(ERR_FIGURE_PAGE)
        params: dict[str, Any] = {"dataview_id": dataview_id, "figure": figure}
        if banded is not None:
            params["banded"] = banded
        if page_id is not None:
            params["page"] = {"id": page_id}
        if page_new_title is not None:
            params["page"] = {"new_title": page_new_title}
        return await self._client._request_json(
            "POST", f"/dashboards/{dashboard_id}/figures", json={"params": params}
        )

    async def attachment_intent(
        self, attachment_id: int, target_dataview_id: int
    ) -> dict[str, Any]:
        """Queue the read of an attached workbook against one of the caller's views.

        The workbook is attached by the web app; this only reads it. Poll the returned
        job (``client.wait_if_job``) for ``{intent, coverage, unmapped_visuals,
        field_map, target_dataview_id}``, or ``{rejected, source}``.

        Args:
            attachment_id: ID of the attachment (must be > 0).
            target_dataview_id: ID of the view to read the workbook against (must be > 0).

        Returns:
            Dict with ``future_id``, the job to wait for.

        Raises:
            MammothValidationError: If an id is not a positive integer.
        """
        _require_attachment_id(attachment_id)
        _require_attachment_view_id(target_dataview_id)
        return await self._client._request_json(
            "POST",
            f"/dashboards/v3/attachments/{attachment_id}/intent",
            json={"target_dataview_id": target_dataview_id},
        )

    async def attachment_assess(self, attachment_id: int) -> dict[str, Any]:
        """Queue the assessment of an attached workbook (what it holds, no view needed).

        Args:
            attachment_id: ID of the attachment (must be > 0).

        Returns:
            Dict with ``future_id``, the job to wait for.

        Raises:
            MammothValidationError: If *attachment_id* is not a positive integer.
        """
        _require_attachment_id(attachment_id)
        return await self._client._request_json(
            "POST", f"/dashboards/v3/attachments/{attachment_id}/assess"
        )

    async def audience(self, dashboard_id: int, days: int = 7) -> dict[str, Any]:
        """Get who read a board: totals, daily series, viewers, reach and actions.

        Editors only. The route never returns an IP or a city and never counts the
        editors' own visits.

        Args:
            dashboard_id: ID of the dashboard (must be > 0).
            days: Window length: 7, 30 or 90.

        Returns:
            Dict with totals against the window before, a 30-day daily series, named
            workspace viewers, anonymous counts, country / device / viewport coverage,
            people it was shared with who never opened it, page and tile reach, and
            outward actions.

        Raises:
            MammothValidationError: If *dashboard_id* ≤ 0 or *days* is not 7, 30 or 90.
        """
        _require_dashboard_id(dashboard_id)
        _require_window_days(days)
        return await self._client._request_json(
            "GET", f"/dashboards/{dashboard_id}/audience", params={"days": days}
        )

    async def audience_digest_get(self, dashboard_id: int) -> dict[str, Any]:
        """Get the caller's weekly audience email setting for one board.

        Args:
            dashboard_id: ID of the dashboard (must be > 0).

        Returns:
            Dict with ``enabled`` (the effective answer), ``explicit`` (the stored
            choice, null when never chosen) and ``default_on``. Editors only.

        Raises:
            MammothValidationError: If *dashboard_id* ≤ 0.
        """
        _require_dashboard_id(dashboard_id)
        return await self._client._request_json(
            "GET", f"/dashboards/{dashboard_id}/audience/digest"
        )

    async def audience_digest_set(self, dashboard_id: int, enabled: bool | None) -> dict[str, Any]:
        """Store the caller's choice for one board's weekly audience email.

        Args:
            dashboard_id: ID of the dashboard (must be > 0).
            enabled: ``True`` or ``False`` to choose; ``None`` clears the choice, which
                returns to the default (on once the board has more than 5 viewers a week).

        Returns:
            Dict with ``enabled``, ``explicit`` and ``default_on`` after the change.
            Editors only.

        Raises:
            MammothValidationError: If *dashboard_id* ≤ 0 or *enabled* is not a bool or None.
        """
        _require_dashboard_id(dashboard_id)
        if enabled is not None and not isinstance(enabled, bool):
            raise MammothValidationError(ERR_DIGEST_ENABLED.format(enabled))
        return await self._client._request_json(
            "PUT", f"/dashboards/{dashboard_id}/audience/digest", json={"enabled": enabled}
        )

    async def audience_summary(self, dashboard_ids: _list[int]) -> dict[str, Any]:
        """Get views per board for the dashboard library: several boards in one call.

        Args:
            dashboard_ids: Non-empty list of dashboard ids (each > 0, 200 at most are read).

        Returns:
            Dict ``{"items": {dashboard_id: {...}}}`` with views and people over 7 days,
            views over 30 days, the last view and a 14-day daily series. A board never
            viewed is absent; boards outside the workspace or that the caller cannot
            edit are ignored.

        Raises:
            MammothValidationError: If *dashboard_ids* is empty or holds an id ≤ 0.
        """
        if not dashboard_ids:
            raise MammothValidationError(ERR_DASHBOARD_IDS_EMPTY)
        for dashboard_id in dashboard_ids:
            _require_dashboard_id(dashboard_id)
        return await self._client._request_json(
            "GET",
            f"/workspaces/{self._client.workspace_id}/dashboards/audience-summary",
            params={"ids": ",".join(str(i) for i in dashboard_ids)},
        )

    async def engagement(
        self, dashboard_id: int, days: int = 30, viewers: str = "all"
    ) -> dict[str, Any]:
        """Get the engagement report of a board: reach, depth per page and per person.

        Editors only. Reach is counted against the people the board is shared with.

        Args:
            dashboard_id: ID of the dashboard (must be > 0).
            days: Window length: 7, 30 or 90.
            viewers: ``all``, ``named`` or ``anonymous``; filters every block except
                reach and people, which are always named-only.

        Returns:
            Dict with ``reach``, ``totals``, ``daily``, ``pages`` (with tile depth),
            ``people`` (with ``status`` and ``can_remind``), ``hours`` (UTC),
            ``surface``, ``devices``, ``actions`` and board ``events``.

        Raises:
            MammothValidationError: If *dashboard_id* ≤ 0, *days* is not 7, 30 or 90, or
                *viewers* is not one of the three values.
        """
        _require_dashboard_id(dashboard_id)
        _require_window_days(days)
        if viewers not in _ENGAGEMENT_VIEWERS:
            raise MammothValidationError(
                ERR_ENGAGEMENT_VIEWERS.format(viewers, valid=list(_ENGAGEMENT_VIEWERS))
            )
        return await self._client._request_json(
            "GET",
            f"/dashboards/{dashboard_id}/engagement",
            params={"days": days, "viewers": viewers},
        )

    async def engagement_person(
        self, dashboard_id: int, user_id: int, days: int = 30
    ) -> dict[str, Any]:
        """Get one person's visits to a board, newest first (at most 50).

        Args:
            dashboard_id: ID of the dashboard (must be > 0).
            user_id: ID of the person (must be > 0).
            days: Window length: 7, 30 or 90.

        Returns:
            Dict with ``user_id``, ``name`` and ``visits``: each has ``started_at``,
            ``seconds``, ``pages`` (page id, name, seconds), ``device`` and ``surface``.

        Raises:
            MammothValidationError: If an id is ≤ 0 or *days* is not 7, 30 or 90.
        """
        _require_dashboard_id(dashboard_id)
        if isinstance(user_id, bool) or not isinstance(user_id, int) or user_id <= 0:
            raise MammothValidationError(ERR_USER_ID_POSITIVE.format(user_id))
        _require_window_days(days)
        return await self._client._request_json(
            "GET",
            f"/dashboards/{dashboard_id}/engagement/people/{user_id}",
            params={"days": days},
        )

    async def engagement_remind(self, dashboard_id: int, user_ids: _list[int]) -> dict[str, Any]:
        """Email the share link again to people who have not opened a board.

        The server sends at most one reminder per person per board every 7 days.

        Args:
            dashboard_id: ID of the dashboard (must be > 0).
            user_ids: 1 to 200 ids of people the board is shared with.

        Returns:
            Dict with ``sent`` (user ids) and ``skipped`` (user id, ``reason`` and
            ``next_at``).

        Raises:
            MammothValidationError: If *dashboard_id* ≤ 0 or *user_ids* is empty, over 200
                long or holds an id ≤ 0.
        """
        _require_dashboard_id(dashboard_id)
        if (
            not isinstance(user_ids, list)
            or not 1 <= len(user_ids) <= _REMIND_MAX_USERS
            or any(isinstance(i, bool) or not isinstance(i, int) or i <= 0 for i in user_ids)
        ):
            raise MammothValidationError(ERR_REMIND_USER_IDS)
        return await self._client._request_json(
            "POST",
            f"/dashboards/{dashboard_id}/engagement/remind",
            json={"user_ids": user_ids},
        )

    async def own_data_status(self, dashboard_id: int) -> dict[str, Any]:
        """Get the pending "use my data" run of a template board.

        Args:
            dashboard_id: ID of the dashboard (must be > 0).

        Returns:
            Dict with the run's ``status`` and ``stage``, and once fitted the proposal
            (fit grade and what changed). ``{"status": None}`` when nothing is pending.

        Raises:
            MammothValidationError: If *dashboard_id* ≤ 0.
        """
        _require_dashboard_id(dashboard_id)
        return await self._client._request_json("GET", f"/dashboards/v3/{dashboard_id}/own-data")

    async def own_data_start(
        self,
        dashboard_id: int,
        ingest_job_id: int | None = None,
        dataset_id: int | None = None,
        dataview_id: int | None = None,
        file_name: str | None = None,
    ) -> dict[str, Any]:
        """Fit a template board to the user's own data. The board is not changed.

        Replaces any pending run. The server leaves a proposal to review with
        ``own_data_preview`` and ``own_data_accept``.

        Args:
            dashboard_id: ID of the dashboard (must be > 0).
            ingest_job_id: Job of a file just uploaded; the server waits for it.
            dataset_id: A dataset already in the workspace.
            dataview_id: A view already in the workspace.
            file_name: Name shown in the progress strip and the notification (≤ 255).
                Not a source.

        Returns:
            Dict with ``job_id`` (the preparing job; wait with ``client.wait_if_job``)
            and the run's state.

        Raises:
            MammothValidationError: If not exactly one of the three sources is given, an
                id is ≤ 0 or *dashboard_id* ≤ 0.
        """
        _require_dashboard_id(dashboard_id)
        sources = {
            "ingest_job_id": ingest_job_id,
            "dataset_id": dataset_id,
            "dataview_id": dataview_id,
        }
        given = {k: v for k, v in sources.items() if v is not None}
        if len(given) != 1:
            raise MammothValidationError(ERR_OWN_DATA_SOURCE)
        for name, value in given.items():
            if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
                raise MammothValidationError(ERR_OWN_DATA_ID.format(name, value))
        params: dict[str, Any] = dict(given)
        if file_name is not None:
            params["file_name"] = file_name[:255]
        return await self._client._request_json(
            "POST", f"/dashboards/v3/{dashboard_id}/own-data", json={"params": params}
        )

    async def own_data_preview(self, dashboard_id: int) -> dict[str, Any]:
        """Preview the board on the user's data, as proposed (baked, not saved).

        Args:
            dashboard_id: ID of the dashboard (must be > 0).

        Returns:
            Dict with the adapted board, in the shape of a template preview.

        Raises:
            MammothValidationError: If *dashboard_id* ≤ 0.
        """
        _require_dashboard_id(dashboard_id)
        return await self._client._request_json(
            "GET", f"/dashboards/v3/{dashboard_id}/own-data/preview"
        )

    async def own_data_accept(
        self,
        dashboard_id: int,
        choice: str = "proposal",
        exclude: _list[str] | None = None,
    ) -> ObjectJobSchema:
        """Apply the proposed version of the board. This changes the board.

        Args:
            dashboard_id: ID of the dashboard (must be > 0).
            choice: ``proposal``, ``partial`` or ``reshape``.
            exclude: Change ids of added items to leave out (at most 20).

        Returns:
            The applying job; wait with ``client.wait_if_job``.

        Raises:
            MammothValidationError: If *dashboard_id* ≤ 0, *choice* is not one of the
                three or *exclude* is not a list of at most 20 strings.
        """
        _require_dashboard_id(dashboard_id)
        if choice not in _OWN_DATA_CHOICES:
            raise MammothValidationError(
                ERR_OWN_DATA_CHOICE.format(choice, valid=list(_OWN_DATA_CHOICES))
            )
        exclude = [] if exclude is None else exclude
        if (
            not isinstance(exclude, list)
            or len(exclude) > _OWN_DATA_MAX_EXCLUDE
            or any(not isinstance(i, str) for i in exclude)
        ):
            raise MammothValidationError(ERR_OWN_DATA_EXCLUDE)
        response = await self._client._request_json(
            "POST",
            f"/dashboards/v3/{dashboard_id}/own-data/accept",
            json={"params": {"choice": choice, "exclude": exclude}},
        )
        return ObjectJobSchema.model_validate(response)

    async def own_data_dismiss(self, dashboard_id: int) -> dict[str, Any]:
        """Drop the pending "use my data" run. The board is not changed.

        Args:
            dashboard_id: ID of the dashboard (must be > 0).

        Returns:
            The server's acknowledgement.

        Raises:
            MammothValidationError: If *dashboard_id* ≤ 0.
        """
        _require_dashboard_id(dashboard_id)
        return await self._client._request_json(
            "POST", f"/dashboards/v3/{dashboard_id}/own-data/dismiss", json={}
        )

    async def column_roster(self, dashboard_id: int) -> dict[str, Any]:
        """Get every column of a board's source dataset with its profile.

        Served from the cached dataset profile: value samples, measure ranges and
        aggregates, date spans and the profiler's identifier and protected-attribute
        verdicts (the Data panel).

        Args:
            dashboard_id: ID of the dashboard (must be > 0).

        Returns:
            Dict with ``columns``, ``on_board_count``, ``row_count`` and ``signals``.

        Raises:
            MammothValidationError: If *dashboard_id* ≤ 0.
        """
        _require_dashboard_id(dashboard_id)
        return await self._client._request_json("GET", f"/dashboards/{dashboard_id}/columns")

    async def context_review(
        self,
        dashboard_id: int,
        scope: str | None = None,
        note: str | None = None,
        fresh: bool = False,
    ) -> ObjectJobSchema:
        """Dry-run what applying a board's current context would change.

        Nothing is written: not the canvas, not the transcript, not the bake. The
        planner runs under the grounding limit and the candidate is held server side.

        Args:
            dashboard_id: ID of the dashboard (must be > 0).
            scope: How much prose to touch: ``summary`` (default), ``insights`` or ``all``.
            note: Free text to steer the review (1000 characters at most).
            fresh: Work the review out again instead of reusing a pending one.

        Returns:
            The job handle; its result holds the item-level change set and a
            ``review_id`` (null when the context changes nothing).

        Raises:
            MammothValidationError: If *dashboard_id* ≤ 0 or *note* is over 1000 characters.
        """
        _require_dashboard_id(dashboard_id)
        if note is not None and len(note) > _CONTEXT_NOTE_MAX:
            raise MammothValidationError(ERR_CONTEXT_NOTE_LONG.format(len(note)))
        params: dict[str, Any] = {"fresh": fresh}
        if scope is not None:
            params["scope"] = scope
        if note is not None:
            params["note"] = note
        response = await self._client._request_json(
            "POST",
            f"/dashboards/{dashboard_id}/context-review",
            json={"params": params},
            operation_effect="read",
        )
        try:
            return ObjectJobSchema.model_validate(response)
        except ValidationError as exc:
            raise MammothValidationError(f"Invalid context-review response: {exc}") from exc

    async def context_apply(
        self,
        dashboard_id: int,
        review_id: str,
        keep: _list[str] | None = None,
        base_sequence: int | None = None,
    ) -> ObjectJobSchema:
        """Write the candidate a context review proposed, as a new canvas version.

        The change lands like a chat edit, so undo, revert and the version timeline
        reach it. The server rejects it when the candidate expired or was superseded,
        and when the board's head moved since the review.

        Args:
            dashboard_id: ID of the dashboard (must be > 0).
            review_id: ``review_id`` from the ``context_review`` job result (non-empty).
            keep: Roster keys whose hand-typed text to keep over the proposal.
            base_sequence: The head the review was computed against; 409 if it moved.

        Returns:
            The job handle; its result holds ``sequence``, ``canvas``, ``version_before``
            and ``bake_ok``.

        Raises:
            MammothValidationError: If *dashboard_id* ≤ 0 or *review_id* is empty.
        """
        _require_dashboard_id(dashboard_id)
        if not review_id:
            raise MammothValidationError(ERR_REVIEW_ID_EMPTY)
        params: dict[str, Any] = {"keep": _list(keep or [])}
        if base_sequence is not None:
            params["base_sequence"] = base_sequence
        response = await self._client._request_json(
            "POST",
            f"/dashboards/{dashboard_id}/context-review/{quote(review_id, safe='')}/apply",
            json={"params": params},
        )
        try:
            return ObjectJobSchema.model_validate(response)
        except ValidationError as exc:
            raise MammothValidationError(f"Invalid context-apply response: {exc}") from exc

    async def qa_insights(self, dashboard_id: int, days: int = 7) -> dict[str, Any]:
        """Get the questions viewers asked on a board, grouped by their text.

        Editors only. Nobody is named: no user, session or name is returned, and the
        editors' own questions are left out.

        Args:
            dashboard_id: ID of the dashboard (must be > 0).
            days: Window length: 7, 30 or 90.

        Returns:
            Dict with ``groups`` (feedback and unanswered counts, the measure and
            dimension each answer was about), ``feedback``, ``questions_total`` and
            ``range_days``.

        Raises:
            MammothValidationError: If *dashboard_id* ≤ 0 or *days* is not 7, 30 or 90.
        """
        _require_dashboard_id(dashboard_id)
        _require_window_days(days)
        return await self._client._request_json(
            "GET", f"/dashboards/{dashboard_id}/qa/insights", params={"days": days}
        )

    async def template_thumbnail_get(self, template_id: str) -> dict[str, Any]:
        """Download the picture a template's card shows.

        Args:
            template_id: Template slug (non-empty).

        Returns:
            Dict with ``content_type``, ``size_bytes``, ``sha256`` and
            ``content_base64``. The route answers 404 when the template has no
            picture; the card then falls back to its og-card.

        Raises:
            MammothValidationError: If *template_id* is empty.
        """
        return await self._client._request_binary("GET", _thumbnail_path(template_id))

    async def template_thumbnail_set(self, template_id: str, file: str | Path) -> dict[str, Any]:
        """Replace the picture of a saved workspace template.

        Owner or workspace admin only; curated templates are not writable.
        The server accepts PNG, JPEG or WebP (by content) up to 1 MB.

        Args:
            template_id: Template slug (non-empty).
            file: Path to a local image file.

        Returns:
            Dict ``{"ok": True}``.

        Raises:
            MammothValidationError: If *template_id* is empty or *file* is not
                a readable local file.
        """
        endpoint = _thumbnail_path(template_id)
        path = Path(file)
        if not path.is_file():
            raise MammothValidationError(f"File not found: {path}")
        with path.open("rb") as opened:
            return await self._client._request_json(
                "PUT",
                endpoint,
                files=[("data", (path.name, opened, "application/octet-stream"))],
            )

    async def template_thumbnail_clear(self, template_id: str) -> dict[str, Any]:
        """Remove a saved template's picture; its card falls back to the og-card.

        Owner or workspace admin only.

        Args:
            template_id: Template slug (non-empty).

        Returns:
            Dict ``{"ok": bool}``: ``False`` when the template had no picture.

        Raises:
            MammothValidationError: If *template_id* is empty.
        """
        return await self._client._request_json("DELETE", _thumbnail_path(template_id))

    async def gallery_list(
        self, function: str | None = None, industry: str | None = None
    ) -> dict[str, Any]:
        """List the public template gallery: curated, live templates only.

        The anonymous catalog (no internal ids). Each card carries its copy,
        taxonomy labels, ``thumbnail_ref`` and ``viewer_url``.

        Args:
            function: Keep only templates for this business function.
            industry: Keep only templates for this industry.

        Returns:
            Dict with the template cards and the facet lists with counts. The
            route answers 404 for an unknown facet or one with nothing under it.
        """
        params = {
            key: value
            for key, value in (("function", function), ("industry", industry))
            if value is not None
        }
        return await self._client._request_json(
            "GET", "/dashboards/public/templates", params=params or None
        )

    async def gallery_get(self, slug: str) -> dict[str, Any]:
        """Get one template card from the public gallery.

        Args:
            slug: Template slug (non-empty).

        Returns:
            Dict ``{"template": {...}}``. The route answers 404 for an unknown
            slug, a user-saved template, or a curated one that is not live.

        Raises:
            MammothValidationError: If *slug* is empty.
        """
        if not slug:
            raise MammothValidationError(ERR_SLUG_EMPTY)
        return await self._client._request_json(
            "GET", f"/dashboards/public/templates/{quote(slug, safe='')}"
        )

    async def embed_origin_revoke(self, dashboard_id: int, origin: str) -> EmbedConfigResponse:
        """Remove one origin from a board's embed allowlist.

        Args:
            dashboard_id: ID of the dashboard (must be > 0).
            origin: The origin to remove (non-empty).

        Returns:
            The board's embed settings after the origin is removed.

        Raises:
            MammothValidationError: If *dashboard_id* ≤ 0 or *origin* is empty.
        """
        if isinstance(dashboard_id, bool) or not isinstance(dashboard_id, int) or dashboard_id <= 0:
            raise MammothValidationError(ERR_DASHBOARD_ID_POSITIVE.format(dashboard_id))
        if not origin:
            raise MammothValidationError(ERR_EMBED_ORIGIN_EMPTY)
        response = await self._client._request_json(
            "DELETE",
            f"/dashboards/{dashboard_id}/embed/origin",
            json={"params": {"origin": origin}},
        )
        return EmbedConfigResponse.model_validate(response)

    async def embed_preview_token_create(
        self, dashboard_id: int, claims: dict[str, Any] | None = None
    ) -> EmbedPreviewTokenResponse:
        """Mint a preview token for the embed simulator (editor-only).

        Args:
            dashboard_id: ID of the dashboard (must be > 0).
            claims: Row-level-security claims, keyed by the board's RLS
                column name, exactly as a host's token would carry them.

        Returns:
            A short-lived token, its expiry, and the embed URL to use it with.

        Raises:
            MammothValidationError: If *dashboard_id* ≤ 0.
        """
        if isinstance(dashboard_id, bool) or not isinstance(dashboard_id, int) or dashboard_id <= 0:
            raise MammothValidationError(ERR_DASHBOARD_ID_POSITIVE.format(dashboard_id))
        response = await self._client._request_json(
            "POST",
            f"/dashboards/{dashboard_id}/embed/preview-token",
            json={"params": {"claims": claims or {}}},
        )
        return EmbedPreviewTokenResponse.model_validate(response)

    async def embed_secret_rotate(self, workspace_id: int) -> EmbedSecretResponse:
        """Create or rotate the workspace's embed signing secret (owners/admins).

        The plaintext secret is returned once, here, and never by a read route.
        Rotating keeps the previous secret valid for 24 hours.

        Args:
            workspace_id: ID of the workspace (must be > 0).

        Returns:
            The new plaintext secret, its session token TTL, and rotation time.

        Raises:
            MammothValidationError: If *workspace_id* ≤ 0.
        """
        if isinstance(workspace_id, bool) or not isinstance(workspace_id, int) or workspace_id <= 0:
            raise MammothValidationError(ERR_WORKSPACE_ID_POSITIVE.format(workspace_id))
        response = await self._client._request_json(
            "POST", f"/workspaces/{workspace_id}/embed/secret"
        )
        return EmbedSecretResponse.model_validate(response)

    async def embed_lifetime_set(self, workspace_id: int, token_ttl: int) -> EmbedLifetimeResponse:
        """Set how long an embed viewer session lives for a workspace.

        Args:
            workspace_id: ID of the workspace (must be > 0).
            token_ttl: Session lifetime in seconds, 60 to 3600 inclusive.

        Returns:
            The saved session lifetime.

        Raises:
            MammothValidationError: If *workspace_id* ≤ 0 or *token_ttl* is
                outside [60, 3600].
        """
        if isinstance(workspace_id, bool) or not isinstance(workspace_id, int) or workspace_id <= 0:
            raise MammothValidationError(ERR_WORKSPACE_ID_POSITIVE.format(workspace_id))
        check_token_ttl(token_ttl)
        response = await self._client._request_json(
            "PUT",
            f"/workspaces/{workspace_id}/embed/lifetime",
            json={"params": {"token_ttl": token_ttl}},
        )
        return EmbedLifetimeResponse.model_validate(response)

    # -- Explore on a published board ------------------------------------------------------

    async def published_explore_get(self, url: str) -> dict[str, Any]:
        """Read what the Explore page of a published board offers this reader.

        Needs a signed-in reader. Refused (403) on public links, for anonymous callers and
        while the board has row security on; 404 when the board has no Explore page.

        Args:
            url: The board's published URL slug.

        Returns:
            Dict with ``tables`` (the board's tables, each with only the columns the editor
            allows), ``cards``, ``downloads``, ``max_download_rows``, ``page_id`` and the
            reader's own ``panels``.

        Raises:
            MammothValidationError: If *url* is empty.
        """
        url = _require_explore_url(url)
        return await self._client._request_json("GET", f"/dashboards/url/{url}/explore")

    async def published_explore_cards(self, url: str, key: str) -> dict[str, Any]:
        """Pick the Explore cards a table opens with, set up for this reader.

        Chooses up to four columns the reader may explore, from what they told their agent,
        plus two number columns to plot against each other when a pair is worth it. Returns
        no cards when the reader switched card set-up off.

        Args:
            url: The board's published URL slug.
            key: The table's key on the Explore page.

        Returns:
            Dict with ``cards`` (each a ``column`` and a short ``why``) and ``compare``.

        Raises:
            MammothValidationError: If *url* or *key* is empty.
        """
        url, key = _require_explore_target(url, key)
        return await self._client._request_json(
            "POST", f"/dashboards/url/{url}/explore/{key}/cards"
        )

    async def published_explore_data(
        self,
        url: str,
        key: str,
        offset: int | None = None,
        limit: int | None = None,
        columns: _list[str] | None = None,
        condition: dict[str, Any] | None = None,
        sort: str | _list[str] | None = None,
        raw: bool | None = None,
        sequence: int | None = None,
    ) -> dict[str, Any]:
        """Read a page of rows of one Explore table of a published board, as a job.

        Runs on the board's own copy of the table. A column the reader may not explore is
        refused (400). Follow the job with :meth:`wait_for_job_by_url`.

        Args:
            url: The board's published URL slug.
            key: The table's key on the Explore page.
            offset: One-indexed position of the first row (the server default is 1).
            limit: Number of rows to read (at least 1; the server default is 400).
            columns: Names of the columns to read.
            condition: Filter condition, in the shape the data editor uses.
            sort: Sort, e.g. ``"(column_1:asc),(column_2:desc)"`` (at most three).
            raw: When true, values come back unformatted (dates keep their time).
            sequence: Pipeline step to read; ``-1`` is the latest.

        Returns:
            Dict with ``job_id``.

        Raises:
            MammothValidationError: If *url* or *key* is empty, or *offset* or *limit* is
                below 1.
        """
        url, key = _require_explore_target(url, key)
        for name, value in (("offset", offset), ("limit", limit)):
            if value is not None and (isinstance(value, bool) or value < 1):
                raise MammothValidationError(ERR_EXPLORE_PAGING.format(name, value))
        body = _drop_none(
            {
                "offset": offset,
                "limit": limit,
                "columns": columns,
                "condition": condition,
                "sort": sort,
                "raw": raw,
                "sequence": sequence,
            }
        )
        return await self._client._request_json(
            "POST", f"/dashboards/url/{url}/explore/{key}/data", json=body
        )

    async def published_explore_download(
        self,
        url: str,
        key: str,
        format: str | None = None,
        condition: dict[str, Any] | None = None,
        sort: str | None = None,
    ) -> dict[str, Any]:
        """Download the rows a reader filtered on one Explore table, as CSV or Excel.

        Holds every column the reader may explore, at most 500,000 rows. Refused (403) when
        the editor switched downloads off.

        Args:
            url: The board's published URL slug.
            key: The table's key on the Explore page.
            format: ``"csv"`` (the server default) or ``"xlsx"``.
            condition: The explorer's filter condition.
            sort: Sort, as the data editor's rows endpoint takes it.

        Returns:
            The binary artifact: ``content_type``, ``size_bytes``, ``sha256`` and
            ``text`` (CSV) or ``content_base64`` (Excel).

        Raises:
            MammothValidationError: If *url* or *key* is empty or *format* is not
                ``"csv"`` or ``"xlsx"``.
        """
        url, key = _require_explore_target(url, key)
        if format is not None and format not in _EXPLORE_DOWNLOAD_FORMATS:
            raise MammothValidationError(
                ERR_EXPLORE_FORMAT.format(format, valid=list(_EXPLORE_DOWNLOAD_FORMATS))
            )
        body = _drop_none({"format": format, "condition": condition, "sort": sort})
        return await self._client._request_binary(
            "POST", f"/dashboards/url/{url}/explore/{key}/download", json=body
        )

    async def published_explore_highlights(
        self,
        url: str,
        key: str,
        breakdown: str,
        groups: _list[dict[str, Any]],
        number: str,
        months: _list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """Get up to three facts that stand out in the totals of an Explore table.

        Only columns the board lets the reader see (400 otherwise).

        Args:
            url: The board's published URL slug.
            key: The table's key on the Explore page.
            breakdown: Name of the column the totals are grouped by (1 to 200 characters).
            groups: Up to 500 totals, each ``{"key": str, "total": number}``.
            number: Name of the number column that was totalled (1 to 200 characters).
            months: Optional monthly totals, same shape as *groups* (up to 500).

        Returns:
            Dict with ``facts`` (each a label, a hero value and a caption) and ``quiet``.

        Raises:
            MammothValidationError: If *url*, *key*, *breakdown* or *number* is empty.
        """
        url, key = _require_explore_target(url, key)
        for name, value in (("breakdown", breakdown), ("number", number)):
            if not value:
                raise MammothValidationError(ERR_EXPLORE_FIELD_EMPTY.format(name))
        body: dict[str, Any] = {"breakdown": breakdown, "groups": groups, "number": number}
        if months is not None:
            body["months"] = months
        return await self._client._request_json(
            "POST", f"/dashboards/url/{url}/explore/{key}/highlights", json=body
        )

    async def published_explore_metrics(self, url: str, key: str) -> dict[str, Any]:
        """List the saved metrics of an Explore table that read only columns the reader may see.

        Args:
            url: The board's published URL slug.
            key: The table's key on the Explore page.

        Returns:
            Dict with ``metrics`` (each with ``id``, ``param`` and ``display_properties``).

        Raises:
            MammothValidationError: If *url* or *key* is empty.
        """
        url, key = _require_explore_target(url, key)
        return await self._client._request_json(
            "GET", f"/dashboards/url/{url}/explore/{key}/metrics"
        )

    async def published_explore_metric(
        self,
        url: str,
        key: str,
        metric_id: int,
        condition: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Work out one saved metric on an Explore table, as a job.

        Runs on the board's own copy of the table, under the reader's filters unless the
        metric is locked. A metric the reader may not see is 404. Follow the job with
        :meth:`wait_for_job_by_url`.

        Args:
            url: The board's published URL slug.
            key: The table's key on the Explore page.
            metric_id: ID of the metric (from :meth:`published_explore_metrics`).
            condition: The reader's Explore filter condition.

        Returns:
            Dict with ``job_id``.

        Raises:
            MammothValidationError: If *url* or *key* is empty or *metric_id* is not a
                positive integer.
        """
        url, key = _require_explore_target(url, key)
        if isinstance(metric_id, bool) or not isinstance(metric_id, int) or metric_id <= 0:
            raise MammothValidationError(ERR_METRIC_ID_POSITIVE.format(metric_id))
        body = _drop_none({"condition": condition})
        return await self._client._request_json(
            "POST", f"/dashboards/url/{url}/explore/{key}/metrics/{metric_id}", json=body
        )

    async def published_explore_panel_set(
        self,
        url: str,
        key: str,
        cards: _list[dict[str, Any]],
        height: int | None = None,
        start: _list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """Keep this reader's own Explore panel on one table of a published board.

        The page then opens as the reader left it. The board and other readers are
        untouched. 404 for a table the board has no Explore for.

        Args:
            url: The board's published URL slug.
            key: The table's key on the Explore page.
            cards: The open cards, filters and all (up to 40).
            height: Panel height in pixels (up to 4000).
            start: The cards the reader began with (up to 40).

        Returns:
            Dict with the saved ``cards``, ``height`` and ``start``.

        Raises:
            MammothValidationError: If *url* or *key* is empty.
        """
        url, key = _require_explore_target(url, key)
        body: dict[str, Any] = {"cards": cards}
        if height is not None:
            body["height"] = height
        if start is not None:
            body["start"] = start
        return await self._client._request_json(
            "PUT", f"/dashboards/url/{url}/explore/{key}/panel", json=body
        )

    async def published_explore_query(
        self,
        url: str,
        key: str,
        param: dict[str, Any],
        display_properties: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Run one Explore card query (a pivot or a count) on a published board, as a job.

        Runs on the board's own copy of the table. A column the reader may not explore, or
        any other kind of query, is refused (400). Follow the job with
        :meth:`wait_for_job_by_url`.

        Args:
            url: The board's published URL slug.
            key: The table's key on the Explore page.
            param: The query, with one operation key (``PIVOT``, ``METRIC``,
                ``WIDTH_BUCKETS``, ``SELECT`` or ``FUNNEL``), e.g.
                ``{"PIVOT": {"GROUP_BY": [...], "SELECT": [...]}}``.
            display_properties: How to display the result, e.g. ``{"LIMIT": 10000}``.

        Returns:
            Dict with ``job_id``.

        Raises:
            MammothValidationError: If *url* or *key* is empty or *param* is empty.
        """
        url, key = _require_explore_target(url, key)
        if not param:
            raise MammothValidationError(ERR_EXPLORE_PARAM_EMPTY)
        body: dict[str, Any] = {"param": param}
        if display_properties is not None:
            body["display_properties"] = display_properties
        return await self._client._request_json(
            "POST", f"/dashboards/url/{url}/explore/{key}/query", json=body
        )

    # -- Live charts: saved charts and the Ask start screen ---------------------------------

    async def live_chart_saved_list(self) -> dict[str, Any]:
        """List every live chart the caller made in this workspace.

        The ones on Home come first, in Home's order, then the rest, newest first.

        Returns:
            Dict with ``items`` (each with ``dashboard_id``, ``state`` (``pending``, ``live``
            or ``broken``), ``on_home`` and the board's view ``token``).
        """
        return await self._client._request_json("GET", "/dashboards/v3/live-charts/saved")

    async def live_chart_start_screen_get(self) -> dict[str, Any]:
        """List the live charts the caller put on their Ask start screen, first to last.

        Returns:
            Dict with ``items`` (same shape as :meth:`live_chart_saved_list`).
        """
        return await self._client._request_json("GET", "/dashboards/v3/live-charts/start-screen")

    async def live_chart_start_screen_arrange(self, dashboard_ids: _list[int]) -> dict[str, Any]:
        """Reorder the caller's Ask start screen.

        Args:
            dashboard_ids: Every chart on the start screen, once each, in the new order (up
                to 200). 400 when the list does not match the screen.

        Returns:
            Empty dict (the server answers 204).

        Raises:
            MammothValidationError: If *dashboard_ids* holds an id that is not a positive
                integer.
        """
        if any(isinstance(i, bool) or not isinstance(i, int) or i <= 0 for i in dashboard_ids):
            raise MammothValidationError(ERR_START_SCREEN_IDS)
        return await self._client._request_json(
            "PUT",
            "/dashboards/v3/live-charts/start-screen",
            json={"params": {"dashboard_ids": list(dashboard_ids)}},
        )

    async def live_chart_start_screen_add(self, dashboard_id: int) -> dict[str, Any]:
        """Put a live chart at the end of the caller's Ask start screen.

        A chart already there stays where it is. Own charts only.

        Args:
            dashboard_id: ID of the live chart (must be > 0).

        Returns:
            Empty dict (the server answers 204).

        Raises:
            MammothValidationError: If *dashboard_id* <= 0.
        """
        _require_dashboard_id(dashboard_id)
        return await self._client._request_json(
            "POST", f"/dashboards/v3/live-charts/{dashboard_id}/start-screen"
        )

    async def live_chart_start_screen_remove(self, dashboard_id: int) -> dict[str, Any]:
        """Take a live chart off the caller's Ask start screen.

        The chart itself, its link and its embeds stay as they are.

        Args:
            dashboard_id: ID of the live chart (must be > 0).

        Returns:
            Empty dict (the server answers 204).

        Raises:
            MammothValidationError: If *dashboard_id* <= 0.
        """
        _require_dashboard_id(dashboard_id)
        return await self._client._request_json(
            "DELETE", f"/dashboards/v3/live-charts/{dashboard_id}/start-screen"
        )

    # -- "Use my data" sheet pick and template source connect -------------------------------

    async def own_data_sheet_choose(self, dashboard_id: int, sheet: str) -> dict[str, Any]:
        """Pick the sheet of a multi-sheet workbook a "use my data" run waits on.

        Reads the picked sheet and goes on to the fit. 409 when the run is not waiting for a
        sheet, the sheet is not in the workbook, or a newer upload replaced the run.

        Args:
            dashboard_id: ID of the dashboard (must be > 0).
            sheet: Name of the sheet (1 to 255 characters; the run lists them as ``sheets``).

        Returns:
            Dict with the run, now preparing: ``status``, ``stage``, ``job_id`` (wait with
            ``client.wait_if_job``), ``dataset_id`` and ``dataview_id``.

        Raises:
            MammothValidationError: If *dashboard_id* <= 0 or *sheet* is empty.
        """
        _require_dashboard_id(dashboard_id)
        if not sheet:
            raise MammothValidationError(ERR_SHEET_EMPTY)
        return await self._client._request_json(
            "POST",
            f"/dashboards/v3/{dashboard_id}/own-data/sheet",
            json={"params": {"sheet": sheet}},
        )

    async def source_connect_get(self, dashboard_id: int) -> dict[str, Any]:
        """Read a template board's source and how far connecting it has got.

        Args:
            dashboard_id: ID of the dashboard (must be > 0).

        Returns:
            Dict with ``source`` (name, the table it delivers, whether its sign-in is set up
            here) and ``stage`` (``offered``, ``signing_in``, ``choosing``, ``connecting``,
            ``fitting``, ``review``, ``ready``, ``failed`` or ``dismissed``), plus ``account``,
            ``choices``, ``dataset_id``, ``dataview_id`` and ``error``. ``{"source": None}``
            for a board that did not come from a template with a connector.

        Raises:
            MammothValidationError: If *dashboard_id* <= 0.
        """
        _require_dashboard_id(dashboard_id)
        return await self._client._request_json(
            "GET", f"/dashboards/v3/{dashboard_id}/source-connect"
        )

    async def source_connect_choose(self, dashboard_id: int, choice_id: str) -> dict[str, Any]:
        """Pick the account the board reads, once the sign-in offered several.

        Args:
            dashboard_id: ID of the dashboard (must be > 0).
            choice_id: ``id`` of one of the ``choices`` :meth:`source_connect_get` lists.

        Returns:
            The source-connect state, as :meth:`source_connect_get` returns it.

        Raises:
            MammothValidationError: If *dashboard_id* <= 0 or *choice_id* is empty.
        """
        _require_dashboard_id(dashboard_id)
        if not choice_id:
            raise MammothValidationError(ERR_CHOICE_ID_EMPTY)
        return await self._client._request_json(
            "POST",
            f"/dashboards/v3/{dashboard_id}/source-connect/choose",
            json={"params": {"choice_id": choice_id}},
        )

    async def source_connect_dismiss(self, dashboard_id: int) -> dict[str, Any]:
        """Hide the offer to connect the template's source.

        Args:
            dashboard_id: ID of the dashboard (must be > 0).

        Returns:
            The source-connect state, as :meth:`source_connect_get` returns it.

        Raises:
            MammothValidationError: If *dashboard_id* <= 0.
        """
        _require_dashboard_id(dashboard_id)
        return await self._client._request_json(
            "POST", f"/dashboards/v3/{dashboard_id}/source-connect/dismiss"
        )

    async def source_connect_retry(self, dashboard_id: int) -> dict[str, Any]:
        """Try connecting the template's source again after a failure.

        Args:
            dashboard_id: ID of the dashboard (must be > 0).

        Returns:
            The source-connect state, as :meth:`source_connect_get` returns it.

        Raises:
            MammothValidationError: If *dashboard_id* <= 0.
        """
        _require_dashboard_id(dashboard_id)
        return await self._client._request_json(
            "POST", f"/dashboards/v3/{dashboard_id}/source-connect/retry"
        )

    async def source_connect_sign_in(
        self, dashboard_id: int, values: _list[str] | None = None
    ) -> dict[str, Any]:
        """Start signing in to the board's template source.

        Returns the provider's sign-in address to open in a browser. 409 with the reason when
        the sign-in is not set up here. The browser's return to Mammoth finishes the
        connection; there is no SDK call for that step.

        Args:
            dashboard_id: ID of the dashboard (must be > 0).
            values: Extra values the provider asks for before sign-in (at most 4 strings).

        Returns:
            Dict with ``oauth_url``.

        Raises:
            MammothValidationError: If *dashboard_id* <= 0.
        """
        _require_dashboard_id(dashboard_id)
        params = _drop_none({"values": values})
        return await self._client._request_json(
            "POST",
            f"/dashboards/v3/{dashboard_id}/source-connect/sign-in",
            json={"params": params},
        )

    # -- Text blocks, view-as people and the writing pass -----------------------------------

    async def text_block_add(
        self, dashboard_id: int, tile: str, text: str, kind: str | None = None
    ) -> dict[str, Any]:
        """Attach a source or caveat text block to a tile of the board (editors).

        The tile is an added figure's id (the ``figure_id`` that adding a figure returned).
        The same block sent twice writes nothing the second time. A tile shows one caption,
        so a tile that already has one, or a page with 12 or more text blocks, is refused.
        Starts the async bake of the board.

        Args:
            dashboard_id: ID of the dashboard (must be > 0).
            tile: ID of the tile the block qualifies.
            text: The words (markdown subset, up to 1000 characters).
            kind: ``"source"`` (where the data came from; the server default) or
                ``"caveat"`` (what the data does not cover).

        Returns:
            Dict with ``block_id``, ``page_id``, ``created`` (false when the page already had
            it), ``sequence`` and ``bake_job_id`` (``None`` when nothing was written).

        Raises:
            MammothValidationError: If *dashboard_id* <= 0, *tile* or *text* is empty, *text*
                is over 1000 characters or *kind* is not ``"source"`` or ``"caveat"``.
        """
        _require_dashboard_id(dashboard_id)
        if not tile:
            raise MammothValidationError(ERR_TEXT_BLOCK_TILE_EMPTY)
        if not text or len(text) > _TEXT_BLOCK_MAX:
            raise MammothValidationError(ERR_TEXT_BLOCK_TEXT.format(_TEXT_BLOCK_MAX))
        if kind is not None and kind not in _TEXT_BLOCK_KINDS:
            raise MammothValidationError(
                ERR_TEXT_BLOCK_KIND.format(kind, valid=list(_TEXT_BLOCK_KINDS))
            )
        params = _drop_none({"tile": tile, "text": text, "kind": kind})
        return await self._client._request_json(
            "POST", f"/dashboards/{dashboard_id}/text-blocks", json={"params": params}
        )

    async def view_as_people(self, dashboard_id: int) -> dict[str, Any]:
        """List the people an editor can view the published board as. Editors only.

        Covers everyone who can open the board: editors, the project's viewers, the people
        it is shared with and anyone given rows by email.

        Args:
            dashboard_id: ID of the dashboard (must be > 0).

        Returns:
            Dict with ``people`` (each with ``email``, ``name``, ``via``, ``rows`` (``all``,
            ``some`` or ``none``) and ``values``) and ``rls_column`` (``None`` when row
            security is off).

        Raises:
            MammothValidationError: If *dashboard_id* <= 0.
        """
        _require_dashboard_id(dashboard_id)
        return await self._client._request_json("GET", f"/dashboards/{dashboard_id}/view-as/people")

    async def writing_start(self, dashboard_id: int) -> dict[str, Any]:
        """Queue the writing pass for the board's Notes and Report words now.

        Works for a board with a chart page and no words yet, whatever its saved Writing
        level, so a preview can show them before anything is saved. Viewers see nothing new:
        at Glance the words stay hidden. The pass lands as a new draft version.

        Args:
            dashboard_id: ID of the dashboard (must be > 0).

        Returns:
            Dict with ``queued`` (false when the board already has its words or has no chart
            page to write about).

        Raises:
            MammothValidationError: If *dashboard_id* <= 0.
        """
        _require_dashboard_id(dashboard_id)
        return await self._client._request_json("POST", f"/dashboards/{dashboard_id}/writing")


def check_token_ttl(token_ttl: object) -> None:
    """Refuse an embed session lifetime outside 60..3600 seconds."""
    if isinstance(token_ttl, bool) or not isinstance(token_ttl, int) or not 60 <= token_ttl <= 3600:
        raise MammothValidationError(ERR_EMBED_TOKEN_TTL_RANGE.format(token_ttl))


# ── Private helpers ───────────────────────────────────────────────────────────


def _require_dashboard_id(dashboard_id: int) -> None:
    """Reject a dashboard id that is not a positive integer."""
    if isinstance(dashboard_id, bool) or not isinstance(dashboard_id, int) or dashboard_id <= 0:
        raise MammothValidationError(ERR_DASHBOARD_ID_POSITIVE.format(dashboard_id))


def _require_explore_url(url: str) -> str:
    """Reject an empty published URL slug and return it path-encoded."""
    if not url:
        raise MammothValidationError(ERR_EXPLORE_URL_EMPTY)
    return quote(url, safe="")


def _require_explore_target(url: str, key: str) -> tuple[str, str]:
    """Reject an empty URL slug or table key and return both path-encoded."""
    if not key:
        raise MammothValidationError(ERR_EXPLORE_KEY_EMPTY)
    return _require_explore_url(url), quote(key, safe="")


def _drop_none(fields: dict[str, Any]) -> dict[str, Any]:
    """Keep only the fields that were given."""
    return {name: value for name, value in fields.items() if value is not None}


def _require_attachment_id(attachment_id: int) -> None:
    """Reject an attachment id that is not a positive integer."""
    if isinstance(attachment_id, bool) or not isinstance(attachment_id, int) or attachment_id <= 0:
        raise MammothValidationError(ERR_ATTACHMENT_ID_POSITIVE.format(attachment_id))


def _require_attachment_view_id(dataview_id: int) -> None:
    """Reject a target view id that is not a positive integer."""
    if isinstance(dataview_id, bool) or not isinstance(dataview_id, int) or dataview_id <= 0:
        raise MammothValidationError(ERR_ATTACHMENT_VIEW_POSITIVE.format(dataview_id))


def _require_window_days(days: int) -> None:
    """Reject an audience window the server does not serve."""
    if isinstance(days, bool) or days not in _AUDIENCE_WINDOWS:
        raise MammothValidationError(ERR_WINDOW_DAYS.format(days))


def _thumbnail_path(template_id: str) -> str:
    """The in-product thumbnail route of one template, its slug path-encoded."""
    if not template_id:
        raise MammothValidationError(ERR_TEMPLATE_ID_EMPTY)
    return f"/dashboards/v3/templates/{quote(template_id, safe='')}/thumbnail"


def _write_bytes_atomic(content: bytes, output_path: Path) -> Path:
    """Write ``content`` to ``output_path``, publishing it only once complete.

    Uses a same-directory temporary file so the final ``os.replace`` is atomic
    even when the destination is on a different filesystem from the process
    temp dir; the destination is never opened for writing until the full
    content has been flushed and fsynced.
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fd, raw_temp_path = tempfile.mkstemp(
        prefix=f".{output_path.name}.", suffix=".part", dir=output_path.parent
    )
    temp_path = Path(raw_temp_path)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp_path, output_path)
    except OSError:
        with suppress(OSError):
            temp_path.unlink()
        raise
    return output_path


def _validate_patch_item(item: DashboardPatchItem) -> None:
    """Raise MammothValidationError if the patch item's value constraints fail."""
    if item.path is DashboardPatchPath.INTENT:
        if not isinstance(item.value, str):
            raise MammothValidationError(ERR_INTENT_VALUE_NOT_STR)
        if len(item.value) < _INTENT_MIN_LEN:
            raise MammothValidationError(ERR_INTENT_VALUE_TOO_SHORT.format(item.value))
    elif item.path is DashboardPatchPath.TITLE:
        if not isinstance(item.value, str):
            raise MammothValidationError(ERR_TITLE_VALUE_NOT_STR)
    elif item.path is DashboardPatchPath.THEME:
        if not isinstance(item.value, str):
            raise MammothValidationError(ERR_THEME_VALUE_NOT_STR)


# Generated from the pinned production OpenAPI operation inventory. Keeping
# these as ordinary functions preserves inspectable typed signatures for SDK
# users and the CLI schema builder while avoiding hand-maintained route drift.
from mammoth.api import dashboard_generated as _generated  # noqa: E402

for _method_name in _generated.GENERATED_METHODS:
    setattr(DashboardsAPI, _method_name, getattr(_generated, _method_name))
