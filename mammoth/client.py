"""Main client for the Mammoth Analytics SDK.

Provides ``MammothClient`` — the single entry point for all API interactions.
All sub-clients (projects, datasets, views, pipeline, exports, connectors,
dashboards, webhooks, automations, ai) are accessible as attributes.

Example::

    from mammoth import MammothClient

    client = MammothClient(
        api_token="mm_...",
        base_url="https://app.mammoth.io/api/v2",
    )
    client.set_project_id(10)

    # List projects
    projects = await client.projects.list()

    # Get a rich View object and apply transformations
    view = await client.get_view(1039)
    await view.filter_rows(Condition("Sales", Operator.GTE, 1000))
"""

from __future__ import annotations

import asyncio
import base64
import functools
import hashlib
import http.cookiejar
import importlib
import inspect
import logging
import math
import time
import uuid
from collections.abc import Awaitable, Callable, Mapping
from ipaddress import ip_address
from typing import TYPE_CHECKING, Any, TypeVar, cast
from urllib.parse import urljoin, urlsplit

import httpx

from mammoth.etag import MAX_BODY_BYTES as MAX_ETAG_BODY_BYTES
from mammoth.etag import CachedResponse, ETagCache, MemoryETagCache
from mammoth.exceptions import (
    MammothAPIError,
    MammothAuthError,
    MammothValidationError,
    safe_response_body,
)


# Lazy __version__ import to avoid circular dependency with __init__
def _get_version() -> str:
    try:
        from mammoth import __version__

        return __version__
    except ImportError:
        return "0.2.0"


def _is_loopback_host(hostname: str | None) -> bool:
    """Return whether a parsed host is an explicit local development target."""
    if hostname == "localhost":
        return True
    if hostname is None:
        return False
    try:
        return ip_address(hostname).is_loopback
    except ValueError:
        return False


ERR_DOT_SEGMENT_ENDPOINT = (
    "Refused {0!r}: a `.` or `..` path part would send the request to another route."
)

# ── Configurable defaults ─────────────────────────────────────
DEFAULT_TIMEOUT = 30  # seconds — max time for any single API call
DEFAULT_JOB_TIMEOUT = 60  # seconds — max time to poll a job to completion
# seconds between polls of a running job (the cap on the growing gap). Half a
# second keeps a caller answering a person responsive; a job still running
# after a minute is checked every few seconds (see ``mammoth.api.jobs``).
DEFAULT_JOB_POLL_SECONDS = 0.5
DEFAULT_PIPELINE_TIMEOUT = 3600  # seconds — max time to wait for pipeline readiness

_list = list  # Alias to avoid shadowing by method name


#: Transport log. Silent unless a handler is attached (the CLI attaches one
#: per invocation). Records carry a ``mammoth`` dict in ``extra``: method,
#: path, status, duration_ms, request_id, outcome. Never headers or bodies,
#: and never a credential a path carries — see ``safe_log_path``.
_HTTP_LOG = logging.getLogger("mammoth.http")

REDACTED = "***"
#: Path segments followed by a credential rather than an identifier, and how many segments
#: after them it sits.
#: `/workspaces/<id>/clientapps/<app_key>` carries the API token itself: the
#: server matches that segment against `ClientApp.app_key`, which is the string
#: a caller authenticates with.
#: `/workflow-runs/<id>/<secret>` is a workflow link: whoever holds it can start the
#: workflow without signing in.
_SECRET_AFTER = {"clientapps": 1, "workflow-runs": 2}


def safe_log_path(endpoint: str) -> str:
    """The path as a log may keep it: no query string, no credential segment.

    Args:
        endpoint: The path a request was made to, as the caller wrote it.

    Returns:
        The same path with any query string dropped and any credential
        segment replaced by `REDACTED`.
    """
    parts = endpoint.split("?", 1)[0].split("/")
    for index, part in enumerate(parts):
        if part in _SECRET_AFTER and index + _SECRET_AFTER[part] < len(parts):
            parts[index + _SECRET_AFTER[part]] = REDACTED
    return "/".join(parts)


#: Response headers kept on the log line of a failed or retried request, to tell a gateway or
#: CDN error (CloudFront, an ALB) from the service's own (mammothsdk#431).
_DIAGNOSTIC_HEADERS = ("Server", "Via", "X-Cache", "X-Amz-Cf-Id", "Retry-After")


def _diagnostic_headers(response: Any) -> dict[str, str]:
    """The `_DIAGNOSTIC_HEADERS` a response carries, by their canonical names.

    Args:
        response: The HTTP response (any object; one without readable headers gives `{}`).

    Returns:
        Header name to value, only for the headers the response has.
    """
    try:
        lowered = {str(key).lower(): str(value) for key, value in response.headers.items()}
    except (AttributeError, TypeError):
        return {}
    return {name: lowered[name.lower()] for name in _DIAGNOSTIC_HEADERS if name.lower() in lowered}


def _log_http(
    method: str,
    endpoint: str,
    *,
    started: float,
    status: int | None,
    request_id: str | None = None,
    outcome: str,
    attempt: int | None = None,
    error: str | None = None,
    retry_wait_ms: int | None = None,
    headers: dict[str, str] | None = None,
) -> None:
    """Log one HTTP attempt on `mammoth.http`.

    Args:
        method: The HTTP method.
        endpoint: The path as the caller wrote it (redacted before logging).
        started: `time.perf_counter()` when the attempt began.
        status: The response status, or None when none came.
        request_id: The server's request id, when it sent one.
        outcome: `ok`, `error`, `retry`, `timeout` and so on.
        attempt: The 1-based attempt number of a retried read.
        error: The exception name of a transport failure.
        retry_wait_ms: For a `retry`, the backoff slept before the next attempt (mammothsdk#431).
        headers: Diagnostic response headers of a non-2xx response (mammothsdk#431).
    """
    if not _HTTP_LOG.isEnabledFor(logging.INFO):
        return
    elapsed_ms = round((time.perf_counter() - started) * 1000)
    tried = f" attempt={attempt}/{_MAX_READ_RETRIES + 1}" if attempt else ""
    failed = f" error={error}" if error else ""
    path = safe_log_path(endpoint)
    detail: dict[str, Any] = {}
    if attempt:
        detail["attempt"] = attempt
    if retry_wait_ms is not None:
        detail["retry_wait_ms"] = retry_wait_ms
    if headers:
        detail["headers"] = headers
    _HTTP_LOG.info(
        "http %s %s%s outcome=%s status=%s%s elapsed_ms=%s",
        method,
        path,
        tried,
        outcome,
        status,
        failed,
        elapsed_ms,
        extra={
            "mammoth": {
                "event": "http",
                "method": method,
                "path": path,
                "status": status,
                "duration_ms": elapsed_ms,
                "request_id": request_id,
                "outcome": outcome,
                **detail,
            }
        },
    )


def _log_attempt_start(method: str, endpoint: str, attempt: int, timeout: Any) -> None:
    """One line when a request attempt starts, so a hang shows which attempt never ended."""
    if _HTTP_LOG.isEnabledFor(logging.INFO):
        _HTTP_LOG.info(
            "http %s %s attempt=%s/%s start timeout=%s",
            method,
            safe_log_path(endpoint),
            attempt,
            _MAX_READ_RETRIES + 1,
            timeout,
        )


_RETRY_STATUSES = frozenset({429, 502, 503, 504})
_RETRY_METHODS = frozenset({"GET", "HEAD"})
_MAX_READ_RETRIES = 2
_RETRY_BACKOFF_S = 0.25
_RETRY_AFTER_CAP_S = 5.0
#: Header that makes a write safe to send again: the server runs it once per key.
IDEMPOTENCY_KEY_HEADER = "Idempotency-Key"
#: Backend error code of a keyed write whose first attempt is still running.
_KEY_IN_PROGRESS_CODE = "4GENR038"
#: API base URLs that echoed an ``Idempotency-Key``, so honour it (learned per process).
_HONOURS_IDEMPOTENCY: set[str] = set()


def honours_idempotency_keys(base_url: str) -> bool:
    """Whether the server at ``base_url`` is known to run a keyed write only once.

    Args:
        base_url: The client's API base URL.

    Returns:
        True once a response from it echoed an ``Idempotency-Key``, or after
        :func:`mark_idempotency_keys_honoured`.
    """
    return base_url.rstrip("/") in _HONOURS_IDEMPOTENCY


def mark_idempotency_keys_honoured(base_url: str) -> None:
    """Record that the server at ``base_url`` honours ``Idempotency-Key``.

    A caller that keeps state between processes (the CLI) calls this with what
    an earlier process learned, so the first write of a new process can be
    retried too.

    Args:
        base_url: The client's API base URL.
    """
    _HONOURS_IDEMPOTENCY.add(base_url.rstrip("/"))


def _key_in_progress(response: httpx.Response) -> bool:
    """Whether a keyed write was refused because its first attempt still runs."""
    if response.status_code != 409:
        return False
    try:
        body = response.json()
    except ValueError:
        return False
    return isinstance(body, dict) and body.get("error_code") == _KEY_IN_PROGRESS_CODE


def _retry_delay(attempt: int, retry_after: str | None) -> float:
    """Backoff before retry ``attempt`` (0-based); honours a numeric Retry-After, capped."""
    if retry_after is not None:
        try:
            return min(max(float(retry_after), 0.0), _RETRY_AFTER_CAP_S)
        except ValueError:
            pass
    return min(_RETRY_BACKOFF_S * 2**attempt, _RETRY_AFTER_CAP_S)


class ViewsResource:
    """Resource that returns rich View objects.

    Access via client.views::

        view = await client.views.get(view_id)           # returns View object
        views = await client.views.list()                 # returns list of View objects
        view = await client.views.create(dataset_id)      # returns View object
    """

    def __init__(self, client: MammothClient) -> None:
        self._client = client

    async def get(self, view_id: int, dataset_id: int | None = None) -> View:
        """Get a rich View object for a dataview.

        Args:
            view_id: ID of the dataview.
            dataset_id: Known parent dataset ID. When supplied, the SDK uses
                that exact parent and does not probe other datasets.

        Returns:
            View object with transformation methods and metadata.
        """
        from mammoth.view import View

        if dataset_id is None:
            dataset_id = await self._client.pipeline.find_dataset_for_dataview(view_id)

        data = await self._client.dataviews.get(
            dataset_id=dataset_id,
            dataview_id=view_id,
        )
        return View(self._client, data, dataset_id)

    async def list(self, dataset_id: int) -> _list[View]:
        """List all dataviews in a dataset as View objects.

        Args:
            dataset_id: ID of the dataset to list views from.

        Returns:
            List of View objects.
        """
        from mammoth.view import View

        dv_resp = await self._client.dataviews.list(dataset_id=dataset_id)
        views: _list[View] = []
        for dv in dv_resp.get("dataviews", []):
            views.append(View(self._client, dv, dataset_id))
        return views

    async def create(
        self,
        dataset_id: int,
        name: str = "View",
        clone_from: int | None = None,
    ) -> View:
        """Create a new dataview and return as View object.

        Args:
            dataset_id: ID of the dataset.
            name: Name for the new dataview (default "View").
            clone_from: ID of dataview to clone config from (optional).

        Returns:
            View object for the newly created dataview.
        """
        from mammoth.view import View

        data = await self._client.dataviews.create(
            dataset_id=dataset_id,
            name=name,
            clone_config_from=clone_from,
        )
        view_id = data.get("dataview_id") or data.get("id")
        if view_id:
            full_data = await self._client.dataviews.get(
                dataset_id=dataset_id,
                dataview_id=view_id,
            )
            return View(self._client, full_data, dataset_id)
        return View(self._client, data, dataset_id)

    async def delete(self, view_id: int, dataset_id: int | None = None) -> dict[str, Any]:
        """Delete a dataview.

        Args:
            view_id: ID of the dataview.
            dataset_id: Known parent dataset ID. When supplied, deletion is
                sent directly to that nested endpoint and parent discovery is
                skipped; API errors (including 403) are preserved.

        Returns:
            Dict with deletion result.
        """
        if dataset_id is None:
            dataset_id = await self._client.pipeline.find_dataset_for_dataview(view_id)
        return await self._client.dataviews.delete(dataset_id=dataset_id, dataview_id=view_id)

    async def bulk_delete(
        self, view_ids: _list[int], dataset_id: int | None = None
    ) -> dict[str, Any]:
        """Delete multiple dataviews.

        Args:
            view_ids: List of dataview IDs to delete.

        Returns:
            Dict with bulk deletion result.
        """
        if not view_ids:
            raise ValueError("view_ids must contain at least one dataview ID")
        if dataset_id is None:
            dataset_id = await self._client.pipeline.find_dataset_for_dataview(view_ids[0])
        return await self._client.dataviews.bulk_delete(
            dataset_id=dataset_id, dataview_ids=view_ids
        )


#: Artifact media types returned as text rather than base64.
_TEXT_ARTIFACT_TYPES = frozenset(
    {"text/html", "text/plain", "text/csv", "application/xml", "text/xml"}
)


def _read_error_detail(body: dict[str, Any]) -> str | None:
    """The sentence a server sent with a refusal, whichever field carries it.

    Mammoth puts it in `message`, and on a 404 sends `detail: null` beside it —
    a key that is present and empty, so reading `detail` with `message` as a
    fallback found the null and stopped there. On a business error `detail` is
    an object instead of a sentence. Either way the reason was lost and the
    caller was handed a bare status code, which nobody can act on.

    Args:
        body: The parsed response body of a failed request.

    Returns:
        The first sentence found, or None when the body carries none.
    """
    for value in (body.get("message"), body.get("detail")):
        if isinstance(value, str) and value.strip():
            return value
        if isinstance(value, dict):
            nested = value.get("message") or value.get("detail")
            if isinstance(nested, str) and nested.strip():
                return nested
    return None


_ApiT = TypeVar("_ApiT")

_blocking_lookup_warned = False


def _warn_once_blocking_lookup() -> None:
    """Log, once per process, that a direct ``workspace_id`` read blocked the event loop."""
    global _blocking_lookup_warned
    if not _blocking_lookup_warned:
        _blocking_lookup_warned = True
        logging.getLogger("mammoth").warning(
            "client.workspace_id made a blocking lookup inside a running event loop; "
            "await client.resolve_workspace_id() first to avoid it"
        )


_TOKEN_WORKSPACES: dict[tuple[str, str], int] = {}
_TOKEN_WORKSPACES_MAX = 64


def resolve_token_workspace_id(base_url: str, api_token: str, timeout: float) -> int:
    """Ask the server which workspace an ``mm_`` token belongs to.

    The answer is cached per (server, token) for the life of the process, up
    to the 64 most recent tokens.

    Args:
        base_url: The API base url, ending in ``/api/v2``.
        api_token: The ``mm_...`` Bearer token.
        timeout: Request timeout in seconds.

    Raises:
        MammothAuthError: The server rejected the token.
        MammothAPIError: The request failed or the answer carried no workspace id.
    """
    key = (base_url, api_token)
    if key not in _TOKEN_WORKSPACES:
        try:
            response = httpx.get(
                f"{base_url}/workspaces/current",
                headers={"Authorization": f"Bearer {api_token}"},
                timeout=timeout,
                follow_redirects=False,
            )
        except httpx.HTTPError as exc:
            raise MammothAPIError(
                "Could not reach Mammoth to resolve the token's workspace"
            ) from exc
        _remember_token_workspace(key, response)
    return _TOKEN_WORKSPACES[key]


def server_health(base_url: str, timeout: float = 10.0) -> dict[str, Any]:
    """GET ``<base_url>/health``, the public API v2 liveness route, and time it.

    It needs no token, so it answers even when authentication would fail.

    Args:
        base_url: The API base url, ending in ``/api/v2``.
        timeout: Request timeout in seconds.

    Returns:
        ``{"status_code": int, "latency_ms": int}``, plus ``version`` and ``commit`` when the
        answer is a JSON object carrying them as strings. Any HTTP status is returned, not
        raised: the caller decides whether it is healthy.

    Raises:
        MammothAPIError: The server timed out or could not be reached.
    """
    started = time.monotonic()
    try:
        response = httpx.get(f"{base_url}/health", timeout=timeout, follow_redirects=False)
    except httpx.TimeoutException as exc:
        raise MammothAPIError(f"No answer from {base_url}/health within {timeout:g}s") from exc
    except httpx.HTTPError as exc:
        raise MammothAPIError(f"{base_url} unreachable ({type(exc).__name__})") from exc
    result: dict[str, Any] = {
        "status_code": response.status_code,
        "latency_ms": round((time.monotonic() - started) * 1000),
    }
    try:
        body = response.json()
    except ValueError:
        return result
    if isinstance(body, dict):
        result.update({k: body[k] for k in ("version", "commit") if isinstance(body.get(k), str)})
    return result


def shared_http_client(
    *,
    timeout: float = 60.0,
    max_connections: int = 100,
    max_keepalive_connections: int = 32,
    keepalive_expiry: float = 30.0,
) -> httpx.AsyncClient:
    """An ``httpx.AsyncClient`` fit to be shared by many users' clients as ``http_client``.

    It holds no credentials and keeps no cookies, and it does not follow redirects.
    An ``httpx.AsyncClient`` belongs to the event loop that first uses it, so use one
    long-lived loop for every client that shares it. The caller closes it.

    Args:
        timeout: Fallback timeout in seconds for a request that names none (the SDK
            sets its own per request).
        max_connections: Most connections open at once; further requests wait.
        max_keepalive_connections: Idle connections kept for reuse.
        keepalive_expiry: Seconds an idle connection is kept; keep it below the
            server's own idle timeout.

    Returns:
        The new client.
    """
    client = httpx.AsyncClient(
        timeout=timeout,
        follow_redirects=False,
        limits=httpx.Limits(
            max_connections=max_connections,
            max_keepalive_connections=max_keepalive_connections,
            keepalive_expiry=keepalive_expiry,
        ),
    )
    client.cookies.jar.set_policy(http.cookiejar.DefaultCookiePolicy(allowed_domains=[]))
    return client


async def resolve_token_workspace_id_async(
    session: httpx.AsyncClient, base_url: str, api_token: str, timeout: float
) -> int:
    """Ask the server which workspace an ``mm_`` token belongs to, without blocking.

    The same question and the same per-process cache as
    :func:`resolve_token_workspace_id`, asked over ``session`` so it waits on
    the event loop instead of holding it.

    Args:
        session: The async HTTP client to ask through. It sends no credentials
            of its own; the token goes on this one request.
        base_url: The API base url, ending in ``/api/v2``.
        api_token: The ``mm_...`` Bearer token.
        timeout: Request timeout in seconds.

    Raises:
        MammothAuthError: The server rejected the token.
        MammothAPIError: The request failed or the answer carried no workspace id.
    """
    key = (base_url, api_token)
    if key not in _TOKEN_WORKSPACES:
        try:
            response = await session.get(
                f"{base_url}/workspaces/current",
                headers={"Authorization": f"Bearer {api_token}"},
                timeout=timeout,
                follow_redirects=False,
            )
        except httpx.HTTPError as exc:
            raise MammothAPIError(
                "Could not reach Mammoth to resolve the token's workspace"
            ) from exc
        _remember_token_workspace(key, response)
    return _TOKEN_WORKSPACES[key]


def _remember_token_workspace(key: tuple[str, str], response: httpx.Response) -> None:
    """Read the workspace id off a ``/workspaces/current`` answer and cache it."""
    if response.status_code == 401:
        try:
            refused = response.json()
        except ValueError:
            refused = None
        raise MammothAuthError(
            "Invalid API credentials",
            response_body=refused if isinstance(refused, dict) else None,
        )
    workspace_id: object = None
    if response.status_code == 200:
        try:
            body = response.json()
        except ValueError as exc:
            raise MammothAPIError(
                "Mammoth returned an unreadable answer for the token's workspace",
                status_code=response.status_code,
            ) from exc
        workspace_id = body.get("id") if isinstance(body, dict) else None
    if not isinstance(workspace_id, int) or workspace_id <= 0:
        raise MammothAPIError(
            "Mammoth did not return the token's workspace", status_code=response.status_code
        )
    if len(_TOKEN_WORKSPACES) >= _TOKEN_WORKSPACES_MAX:
        _TOKEN_WORKSPACES.pop(next(iter(_TOKEN_WORKSPACES)))
    _TOKEN_WORKSPACES[key] = workspace_id


if TYPE_CHECKING:
    from mammoth.api.activity_logs import ActivityLogsAPI
    from mammoth.api.addons import AddonsAPI
    from mammoth.api.agents import AgentsAPI
    from mammoth.api.ai import AIAPI
    from mammoth.api.annotations import AnnotationsAPI
    from mammoth.api.apps import AppsAPI
    from mammoth.api.ask_admin import AskAdminAPI
    from mammoth.api.ask_data import AskDataAPI
    from mammoth.api.ask_home import AskHomeAPI
    from mammoth.api.ask_people import AskPeopleAPI
    from mammoth.api.ask_rooms import AskRoomsAPI
    from mammoth.api.automations import AutomationsAPI
    from mammoth.api.batches import BatchesAPI
    from mammoth.api.billing import BillingAPI
    from mammoth.api.browse import BrowseAPI
    from mammoth.api.checkpoints import CheckpointsAPI
    from mammoth.api.clientapps import ClientAppsAPI
    from mammoth.api.collections import CollectionsAPI
    from mammoth.api.connector_ai import ConnectorAIAPI
    from mammoth.api.connector_drafts import ConnectorDraftsAPI
    from mammoth.api.connectors import ConnectorsAPI
    from mammoth.api.dashboards import DashboardsAPI
    from mammoth.api.data_checks import DataChecksAPI
    from mammoth.api.datasets import DatasetsAPI
    from mammoth.api.dataviews import DataviewsAPI
    from mammoth.api.derivatives import DerivativesAPI
    from mammoth.api.exports import ExportsAPI
    from mammoth.api.external_keys import ExternalKeysAPI
    from mammoth.api.files import FilesAPI
    from mammoth.api.folders import FoldersAPI
    from mammoth.api.jobs import JobsAPI
    from mammoth.api.notifications import NotificationsAPI
    from mammoth.api.oauth_clients import OAuthClientsAPI
    from mammoth.api.parameters import ParametersAPI
    from mammoth.api.pipeline import DataviewDatasetStore, PipelineAPI
    from mammoth.api.pipeline_versions import PipelineVersionsAPI
    from mammoth.api.projects import ProjectsAPI
    from mammoth.api.reports import ReportsAPI
    from mammoth.api.schedules import SchedulesAPI
    from mammoth.api.snippets import SnippetsAPI
    from mammoth.api.support import SupportAPI
    from mammoth.api.templates import TemplatesAPI
    from mammoth.api.trash import TrashAPI
    from mammoth.api.user_profile import UserProfileAPI
    from mammoth.api.users import UsersAPI
    from mammoth.api.webhooks import WebhooksAPI
    from mammoth.api.workflow_describe import WorkflowDescribeAPI
    from mammoth.api.workflow_templates import WorkflowTemplatesAPI
    from mammoth.api.workflow_triggers import WorkflowTriggersAPI
    from mammoth.api.workflows import WorkflowsAPI
    from mammoth.api.workspace import WorkspaceAPI
    from mammoth.api.workspaces import WorkspacesAPI


# Sub-client attribute -> (module, class). Built on first access so a
# caller that never touches an API (or only one) does not import every API
# module and its models at ``import mammoth.client`` time.
SUB_CLIENTS: dict[str, tuple[str, str]] = {
    "files": ("mammoth.api.files", "FilesAPI"),
    "appends": ("mammoth.api.appends", "AppendsAPI"),
    "jobs": ("mammoth.api.jobs", "JobsAPI"),
    "exports": ("mammoth.api.exports", "ExportsAPI"),
    "workspaces": ("mammoth.api.workspace", "WorkspaceAPI"),
    "client_apps": ("mammoth.api.clientapps", "ClientAppsAPI"),
    "projects": ("mammoth.api.projects", "ProjectsAPI"),
    "folders": ("mammoth.api.folders", "FoldersAPI"),
    "datasets": ("mammoth.api.datasets", "DatasetsAPI"),
    "dataviews": ("mammoth.api.dataviews", "DataviewsAPI"),
    "pipeline": ("mammoth.api.pipeline", "PipelineAPI"),
    "connectors": ("mammoth.api.connectors", "ConnectorsAPI"),
    "dashboards": ("mammoth.api.dashboards", "DashboardsAPI"),
    "webhooks": ("mammoth.api.webhooks", "WebhooksAPI"),
    "automations": ("mammoth.api.automations", "AutomationsAPI"),
    "ai": ("mammoth.api.ai", "AIAPI"),
    "schedules": ("mammoth.api.schedules", "SchedulesAPI"),
    "batches": ("mammoth.api.batches", "BatchesAPI"),
    "external_keys": ("mammoth.api.external_keys", "ExternalKeysAPI"),
    "activity_logs": ("mammoth.api.activity_logs", "ActivityLogsAPI"),
    "browse": ("mammoth.api.browse", "BrowseAPI"),
    "user_profile": ("mammoth.api.user_profile", "UserProfileAPI"),
    "addons": ("mammoth.api.addons", "AddonsAPI"),
    "reports": ("mammoth.api.reports", "ReportsAPI"),
    "agents": ("mammoth.api.agents", "AgentsAPI"),
    "annotations": ("mammoth.api.annotations", "AnnotationsAPI"),
    "apps": ("mammoth.api.apps", "AppsAPI"),
    "billing": ("mammoth.api.billing", "BillingAPI"),
    "checkpoints": ("mammoth.api.checkpoints", "CheckpointsAPI"),
    "collections": ("mammoth.api.collections", "CollectionsAPI"),
    "connector_ai": ("mammoth.api.connector_ai", "ConnectorAIAPI"),
    "connector_drafts": ("mammoth.api.connector_drafts", "ConnectorDraftsAPI"),
    "data_checks": ("mammoth.api.data_checks", "DataChecksAPI"),
    "derivatives": ("mammoth.api.derivatives", "DerivativesAPI"),
    "notifications": ("mammoth.api.notifications", "NotificationsAPI"),
    "oauth_clients": ("mammoth.api.oauth_clients", "OAuthClientsAPI"),
    "parameters": ("mammoth.api.parameters", "ParametersAPI"),
    "pipeline_versions": ("mammoth.api.pipeline_versions", "PipelineVersionsAPI"),
    "snippets": ("mammoth.api.snippets", "SnippetsAPI"),
    "support": ("mammoth.api.support", "SupportAPI"),
    "templates": ("mammoth.api.templates", "TemplatesAPI"),
    "trash": ("mammoth.api.trash", "TrashAPI"),
    "users": ("mammoth.api.users", "UsersAPI"),
    "workflow_describe": ("mammoth.api.workflow_describe", "WorkflowDescribeAPI"),
    "workflow_templates": ("mammoth.api.workflow_templates", "WorkflowTemplatesAPI"),
    "workflow_triggers": ("mammoth.api.workflow_triggers", "WorkflowTriggersAPI"),
    "workflows": ("mammoth.api.workflows", "WorkflowsAPI"),
    "ask_rooms": ("mammoth.api.ask_rooms", "AskRoomsAPI"),
    "ask_people": ("mammoth.api.ask_people", "AskPeopleAPI"),
    "ask_home": ("mammoth.api.ask_home", "AskHomeAPI"),
    "ask_data": ("mammoth.api.ask_data", "AskDataAPI"),
    "ask_admin": ("mammoth.api.ask_admin", "AskAdminAPI"),
    # ``workspaces`` (WorkspaceAPI) is the current-workspace CRUD seam kept
    # for backward compatibility; ``workspace`` (WorkspacesAPI) exposes the
    # workspace-collection, membership, invite, usage, and AI operations.
    "workspace": ("mammoth.api.workspaces", "WorkspacesAPI"),
}


class MammothClient:
    """Main client for interacting with the Mammoth Analytics API.

    Provides access to all API endpoints through organized sub-clients.

    Example::

        client = MammothClient(api_token="mm_...")
        client.set_project_id(10)

        # Resource-based CRUD
        projects = await client.projects.list()
        datasets = await client.datasets.list()

        # Rich View objects with transformations
        view = await client.views.get(1039)
        await view.filter_rows(Condition("Sales", Operator.GTE, 1000))
        await view.export.to_csv("output.csv")
    """

    if TYPE_CHECKING:
        files: FilesAPI
        jobs: JobsAPI
        exports: ExportsAPI
        workspaces: WorkspaceAPI
        client_apps: ClientAppsAPI
        collections: CollectionsAPI
        projects: ProjectsAPI
        folders: FoldersAPI
        datasets: DatasetsAPI
        dataviews: DataviewsAPI
        pipeline: PipelineAPI
        connectors: ConnectorsAPI
        dashboards: DashboardsAPI
        webhooks: WebhooksAPI
        automations: AutomationsAPI
        ai: AIAPI
        schedules: SchedulesAPI
        batches: BatchesAPI
        external_keys: ExternalKeysAPI
        activity_logs: ActivityLogsAPI
        browse: BrowseAPI
        user_profile: UserProfileAPI
        addons: AddonsAPI
        reports: ReportsAPI
        agents: AgentsAPI
        annotations: AnnotationsAPI
        apps: AppsAPI
        billing: BillingAPI
        checkpoints: CheckpointsAPI
        connector_ai: ConnectorAIAPI
        connector_drafts: ConnectorDraftsAPI
        data_checks: DataChecksAPI
        derivatives: DerivativesAPI
        notifications: NotificationsAPI
        oauth_clients: OAuthClientsAPI
        parameters: ParametersAPI
        pipeline_versions: PipelineVersionsAPI
        snippets: SnippetsAPI
        ask_rooms: AskRoomsAPI
        ask_people: AskPeopleAPI
        ask_home: AskHomeAPI
        ask_data: AskDataAPI
        ask_admin: AskAdminAPI
        support: SupportAPI
        templates: TemplatesAPI
        trash: TrashAPI
        users: UsersAPI
        workflow_describe: WorkflowDescribeAPI
        workflow_templates: WorkflowTemplatesAPI
        workflow_triggers: WorkflowTriggersAPI
        workflows: WorkflowsAPI
        workspace: WorkspacesAPI

    def __init__(
        self,
        api_key: str | None = None,
        api_secret: str | None = None,
        workspace_id: int | None = None,
        base_url: str = "https://app.mammoth.io/api/v2",
        timeout: float = DEFAULT_TIMEOUT,
        job_timeout: float = DEFAULT_JOB_TIMEOUT,
        job_poll_seconds: float = DEFAULT_JOB_POLL_SECONDS,
        pipeline_timeout: float = DEFAULT_PIPELINE_TIMEOUT,
        allow_insecure_loopback_http: bool = False,
        *,
        api_token: str | None = None,
        api_root: str | None = "/api/v2",
        retry_gateway_errors: bool = True,
        token_provider: Callable[[], str] | None = None,
        user_agent: str | None = None,
        http_client: httpx.AsyncClient | None = None,
        default_headers: Mapping[str, str] | None = None,
    ) -> None:
        """Initialize the Mammoth client.

        Pass either ``api_token`` (the ``mm_...`` token from Workspace settings
        -> API Tokens, sent as ``Authorization: Bearer``) or the deprecated
        ``api_key`` + ``api_secret`` pair, never both.

        Args:
            api_key: Deprecated API key; use ``api_token``.
            api_secret: Deprecated API secret; use ``api_token``.
            workspace_id: Your Mammoth workspace ID. Required with the deprecated
                ``api_key`` + ``api_secret`` pair. With an ``api_token`` it is a
                trusted hint: the token names its own workspace, and a hint saves
                the request that would ask which. The SDK does not check it, so
                a wrong one makes requests fail on the server.
            base_url: Base URL for the Mammoth API.
            timeout: Request timeout in seconds.
            job_timeout: Job polling timeout in seconds.
            job_poll_seconds: How long to wait between polls of a running
                job. Lower it when a person is waiting on the answer.
            pipeline_timeout: Pipeline readiness polling timeout in seconds.
            allow_insecure_loopback_http: Permit HTTP only for an explicit
                loopback development endpoint. Production API credentials must
                use HTTPS.
            api_token: Your Mammoth API token (``mm_...``).
            api_root: The path the API is served under, appended to
                ``base_url`` when it is not already there. ``None`` takes
                ``base_url`` exactly as given, which is what a caller inside
                the network needs: the server mounts these routes at their own
                paths, and whatever sits in front of it adds the prefix.
            token_provider: A callable returning the current ``mm_...`` token. It
                is called for every request, so a short-lived token that is
                refreshed elsewhere is always sent fresh. Use it instead of
                ``api_token``; ``workspace_id`` is optional and, when absent,
                is learned from the token the provider returns.
            user_agent: A product token such as ``my-tool/1.2`` placed before the
                SDK's own ``mammoth-io/<version>`` in the ``User-Agent`` header,
                so the server can tell a caller built on the SDK from a direct
                SDK call.
            retry_gateway_errors: Retry a read that got a 429/502/503/504, twice.
                Turn it off when the server answering is the process making
                the call: a retry then adds load to the very worker that is
                overloaded. Connection errors are still retried.
            http_client: An ``httpx.AsyncClient`` to send API requests through,
                so many clients (one per caller) can share one connection pool.
                The SDK never closes it and never writes credentials into its
                ``headers``: Authorization, ``X-API-*`` and ``User-Agent`` go on
                each request, so a second client sends its own and not the
                first one's. The caller owns its lifetime and its timeouts, and
                its cookie jar: a pool shared between users should keep no
                cookies (``http.cookiejar.DefaultCookiePolicy(allowed_domains=[])``).
            default_headers: Extra headers sent on every request this client makes,
                after the credential headers so they override them (a forwarded
                ``Cookie``, a tracing id). They belong to this client alone: with a
                shared ``http_client`` they go on each request, never into its
                ``headers``. Add more later with :meth:`add_default_headers`.
        """
        if token_provider is not None and (
            api_token is not None or api_key is not None or api_secret is not None
        ):
            raise ValueError("pass token_provider or an api_token / api_key + api_secret, not both")
        if token_provider is not None and not callable(token_provider):
            raise ValueError("token_provider must be callable")
        if api_token is not None and (api_key is not None or api_secret is not None):
            raise ValueError("pass api_token or api_key + api_secret, not both")
        if token_provider is None and api_token is None and (not api_key or not api_secret):
            raise ValueError("pass api_token (mm_...) or both api_key and api_secret")
        if api_token is not None and (not isinstance(api_token, str) or not api_token.strip()):
            raise ValueError("api_token must be a non-empty string")
        if api_token is None and token_provider is None and workspace_id is None:
            raise ValueError("workspace_id is required")
        if not isinstance(base_url, str):
            raise ValueError("base_url must be an HTTPS URL")
        self.base_url = base_url.rstrip("/")
        supplied_base_url = urlsplit(self.base_url)
        has_unsafe_url_components = any(
            (
                supplied_base_url.username,
                supplied_base_url.password,
                supplied_base_url.query,
                supplied_base_url.fragment,
            )
        )
        if api_root is not None and not self.base_url.endswith(api_root):
            self.base_url = urljoin(self.base_url, api_root)
        parsed_base_url = urlsplit(self.base_url)
        valid_base_url = not has_unsafe_url_components and (
            parsed_base_url.scheme == "https"
            and parsed_base_url.hostname is not None
            or (
                parsed_base_url.scheme == "http"
                and allow_insecure_loopback_http is True
                and _is_loopback_host(parsed_base_url.hostname)
            )
        )
        if not valid_base_url:
            raise ValueError(
                "base_url must use HTTPS; HTTP is permitted only for an explicit "
                "loopback development endpoint"
            )

        self.api_token = api_token.strip() if api_token is not None else None
        self._token_provider = token_provider
        self.api_key = api_key
        self.api_secret = api_secret
        self._workspace_id = workspace_id
        if isinstance(timeout, bool) or not isinstance(timeout, (int, float)):
            raise ValueError("timeout must be a positive finite number")
        if not math.isfinite(timeout) or timeout <= 0:
            raise ValueError("timeout must be a positive finite number")
        for name, value in (
            ("job_timeout", job_timeout),
            ("job_poll_seconds", job_poll_seconds),
            ("pipeline_timeout", pipeline_timeout),
        ):
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError(f"{name} must be a positive finite number")
            if not math.isfinite(value) or value <= 0:
                raise ValueError(f"{name} must be a positive finite number")
        self.timeout = timeout
        self.job_timeout = job_timeout
        self.job_poll_seconds = job_poll_seconds
        self.pipeline_timeout = pipeline_timeout
        self.retry_gateway_errors = retry_gateway_errors

        self.project_id: int | None = None
        #: Optional store that keeps dataview -> dataset answers between processes
        #: (:class:`mammoth.api.pipeline.DataviewDatasetStore`). None: kept in memory only.
        self.dataview_dataset_store: DataviewDatasetStore | None = None
        #: Where reads that came with an ``ETag`` are kept, so the next read of the same
        #: URL sends ``If-None-Match`` and a 304 reuses the body (:mod:`mammoth.etag`).
        #: In memory by default; a store that outlives the process may replace it, and
        #: None turns conditional reads off.
        self.etag_cache: ETagCache | None = MemoryETagCache()

        self._owns_session = http_client is None
        self.session = (
            http_client
            if http_client is not None
            else httpx.AsyncClient(timeout=self.timeout, follow_redirects=False)
        )
        if self._token_provider is not None:
            # The Authorization header is computed per request in ``_request``.
            credential_headers = {}
        elif self.api_token is not None:
            credential_headers = {"Authorization": f"Bearer {self.api_token}"}
        else:
            credential_headers = {
                "X-API-KEY": str(self.api_key),
                "X-API-SECRET": str(self.api_secret),
                "X-WORKSPACE-ID": str(workspace_id),
            }
        self._default_headers = {
            **credential_headers,
            "User-Agent": " ".join(
                part for part in (user_agent, f"mammoth-io/{_get_version()}") if part
            ),
        }
        if default_headers:
            self.add_default_headers(default_headers)
        elif self._owns_session:
            self.session.headers.update(self._default_headers)
        # Signed export URLs are commonly served from a storage origin rather
        # than the API origin.  Keep that traffic on a separate session so API
        # credentials are never attached to a signed URL (or its redirects).
        self.download_session = httpx.AsyncClient(timeout=self.timeout)

        # ── Sub-clients ──
        self.views = self._resolving(ViewsResource(self))

    def __getattr__(self, name: str) -> Any:
        """Build a sub-client the first time it is read, then cache it."""
        target = SUB_CLIENTS.get(name)
        if target is None:
            raise AttributeError(f"{type(self).__name__!r} object has no attribute {name!r}")
        module_name, class_name = target
        api = self._resolving(getattr(importlib.import_module(module_name), class_name)(self))
        setattr(self, name, api)
        return api

    def _resolving(self, api: _ApiT) -> _ApiT:
        """Make each public coroutine method of ``api`` learn the workspace first.

        The API classes read ``workspace_id`` while building a URL, before any
        request goes out, and that read must not make a blocking call on the
        event loop. A token client that does not know its workspace yet
        therefore asks for it, asynchronously, at the top of each call. A client
        that knows it (a hint, a key pair, a lookup already made) is left bare.
        """
        if self._workspace_id is not None:
            return api
        workspace_free: frozenset[str] = getattr(type(api), "WORKSPACE_FREE", frozenset())
        for name in dir(type(api)):
            if name.startswith("_") or name in workspace_free:
                continue
            if not inspect.iscoroutinefunction(getattr(type(api), name)):
                continue
            setattr(api, name, self._resolve_first(getattr(api, name)))
        return api

    def _resolve_first(
        self, method: Callable[..., Awaitable[Any]]
    ) -> Callable[..., Awaitable[Any]]:
        @functools.wraps(method)
        async def call(*args: Any, **kwargs: Any) -> Any:
            if self._workspace_id is None:
                await self.resolve_workspace_id()
            return await method(*args, **kwargs)

        return call

    async def find_dataset_for_dataview(
        self, dataview_id: int, dataset_id: int | None = None
    ) -> int:
        """Find the parent dataset ID for a given dataview.

        Searches all datasets in the current project to locate which
        dataset contains the specified dataview.

        Args:
            dataview_id: ID of the dataview.
            dataset_id: Known parent dataset ID. When supplied, no unrelated
                dataset is probed.

        Returns:
            Dataset ID that contains the dataview.

        Raises:
            MammothAPIError: If the dataview cannot be found in any dataset.

        Example::

            dataset_id = await client.find_dataset_for_dataview(1039)
        """
        if dataset_id is None:
            return await self.pipeline.find_dataset_for_dataview(dataview_id)
        return await self.pipeline.find_dataset_for_dataview(dataview_id, dataset_id)

    def _conditional(
        self,
        method: str,
        url: str,
        params: dict[str, Any] | None,
        headers: dict[str, str],
        is_mutation: bool,
    ) -> tuple[str | None, CachedResponse | None]:
        """Prepare a read to be conditional, or forget what was kept before a write.

        A write may change anything kept, and the server may answer the next read
        before it has changed the tag, so every write empties :attr:`etag_cache`.

        Args:
            method: The upper-case HTTP method.
            url: The request URL, without its query string.
            params: The query parameters.
            headers: The request headers; ``If-None-Match`` is added to them when a body
                is kept for this URL and the caller did not set one.
            is_mutation: Whether the request may change server state.

        Returns:
            The cache key and the kept response, or ``(None, None)`` when the request
            does not go through the cache.
        """
        cache = self.etag_cache
        if cache is None:
            return None, None
        if is_mutation:
            cache.clear()
            return None, None
        if method != "GET" or any(name.lower() == "if-none-match" for name in headers):
            return None, None
        key = str(httpx.URL(url, params=params)) if params else url
        if self._token_provider is not None:
            # The credential changes between requests (one client, many users): a body kept
            # for one token is never offered to another.
            token = next((v for n, v in headers.items() if n.lower() == "authorization"), "")
            key = f"{hashlib.sha256(token.encode()).hexdigest()[:16]}|{key}"
        cached = cache.get(key)
        if cached is not None:
            headers["If-None-Match"] = cached.etag
        return key, cached

    def _through_etag_cache(
        self, key: str, cached: CachedResponse | None, response: httpx.Response
    ) -> httpx.Response:
        """Answer a 304 from the kept body, and keep a new body that came with an ``ETag``.

        Args:
            key: The cache key of the read.
            cached: The response kept for it, if any.
            response: What the server answered.

        Returns:
            ``response``, or for a 304 a 200 rebuilt from the kept body.
        """
        cache = self.etag_cache
        if cache is None:
            return response
        if response.status_code == 304 and cached is not None:
            return httpx.Response(
                200,
                content=cached.content,
                headers={**cached.headers, "etag": cached.etag},
                request=response.request,
            )
        etag = response.headers.get("etag") if response.status_code == 200 else None
        content = getattr(response, "content", None)
        if etag and isinstance(content, bytes) and len(content) <= MAX_ETAG_BODY_BYTES:
            content_type = response.headers.get("content-type")
            cache.put(
                key,
                CachedResponse(
                    etag=etag,
                    content=content,
                    headers={"content-type": content_type} if content_type else {},
                ),
            )
        return response

    async def _send_with_read_retry(
        self, method: str, endpoint: str, url: str, request_kwargs: dict[str, Any]
    ) -> httpx.Response:
        """Send once; retry only GET/HEAD on 429/502/503/504 (unless ``retry_gateway_errors`` is
        off) or connect errors, at most twice.

        A draining worker answers a read with one transient gateway error; a 429
        waits for its Retry-After (capped at 5 seconds).
        A write is replayed only when it carries an ``Idempotency-Key`` and the
        server is known to honour one: then a dropped connection, a gateway error
        or "first attempt still running" is retried with the same key, and the
        server runs the write once. When retries run out the last response (or
        transport error) is returned/raised for the normal error mapping.
        """
        keyed = any(
            name.lower() == IDEMPOTENCY_KEY_HEADER.lower()
            for name in request_kwargs.get("headers") or {}
        )
        retryable = method in _RETRY_METHODS
        for attempt in range(_MAX_READ_RETRIES + 1):
            started = time.perf_counter()
            replayable = keyed and honours_idempotency_keys(self.base_url)
            last = attempt == _MAX_READ_RETRIES or not (retryable or replayable)
            _log_attempt_start(method, endpoint, attempt + 1, request_kwargs.get("timeout"))
            try:
                response = await self.session.request(method, url, **request_kwargs)
            except httpx.TransportError as e:
                if last or not (replayable or isinstance(e, httpx.ConnectError)):
                    raise
                wait = _retry_delay(attempt, None)
                _log_http(
                    method,
                    endpoint,
                    started=started,
                    status=None,
                    outcome="retry",
                    attempt=attempt + 1,
                    error=type(e).__name__,
                    retry_wait_ms=round(wait * 1000),
                )
                await asyncio.sleep(wait)
                continue
            if keyed and getattr(response, "headers", {}).get(IDEMPOTENCY_KEY_HEADER):
                mark_idempotency_keys_honoured(self.base_url)
            again = (response.status_code in _RETRY_STATUSES and self.retry_gateway_errors) or (
                replayable and _key_in_progress(response)
            )
            if last or not again:
                return response
            wait = _retry_delay(attempt, response.headers.get("Retry-After"))
            _log_http(
                method,
                endpoint,
                started=started,
                status=response.status_code,
                outcome="retry",
                attempt=attempt + 1,
                retry_wait_ms=round(wait * 1000),
                headers=_diagnostic_headers(response),
            )
            await asyncio.sleep(wait)
        raise AssertionError("unreachable")

    @property
    def workspace_id(self) -> int:
        """The workspace this client acts in.

        Given at construction (required with ``api_key`` + ``api_secret``, a
        hint with an ``api_token``). A token client without a hint learns it
        from the API once, on first use, and keeps it. SDK calls made from
        async code learn it without blocking the event loop. Reading this
        property first, inside a running loop, still works but blocks the loop
        for that one lookup: ``await client.resolve_workspace_id()`` avoids it.
        """
        if self._workspace_id is None:
            token = self._token_provider() if self._token_provider else self.api_token
            if token is None:
                raise ValueError("workspace_id is required with api_key + api_secret")
            try:
                asyncio.get_running_loop()
            except RuntimeError:
                pass
            else:
                _warn_once_blocking_lookup()
            self._workspace_id = resolve_token_workspace_id(self.base_url, token, self.timeout)
        return self._workspace_id

    async def resolve_workspace_id(self) -> int:
        """The workspace this client acts in, learned without blocking the event loop.

        Returns at once when it is already known. Otherwise asks the API through
        this client's own connection pool, once, and keeps the answer.

        Raises:
            MammothAuthError: The API rejected the token.
            MammothAPIError: The request failed or the answer carried no workspace id.
        """
        if self._workspace_id is None:
            token = self._token_provider() if self._token_provider else self.api_token
            if token is None:
                raise ValueError("workspace_id is required with api_key + api_secret")
            self._workspace_id = await resolve_token_workspace_id_async(
                self.session, self.base_url, token.strip(), self.timeout
            )
        return self._workspace_id

    async def _request(
        self,
        method: str,
        endpoint: str,
        params: dict[str, Any] | None = None,
        json: dict[str, Any] | None = None,
        files: list[Any] | None = None,
        operation_effect: str | None = None,
        expected_response_shape: str | None = None,
        **kwargs: Any,
    ) -> dict[str, Any] | list[dict[str, Any]]:
        """Make an authenticated request to the Mammoth API.

        Args:
            method: HTTP method (GET, POST, PATCH, DELETE).
            endpoint: API endpoint (without base URL).
            params: Query parameters.
            json: JSON body for the request.
            files: Files for multipart upload.
            **kwargs: Additional arguments passed to httpx.

        Returns:
            Parsed JSON response.

        Raises:
            MammothAuthError: If authentication fails.
            MammothAPIError: If the API returns an error or network fails.
        """
        if any(part in (".", "..") for part in urlsplit(endpoint).path.split("/")):
            raise MammothValidationError(ERR_DOT_SEGMENT_ENDPOINT.format(endpoint))
        url = urljoin(self.base_url + "/", endpoint.lstrip("/"))
        api_origin = urlsplit(self.base_url)
        request_origin = urlsplit(url)
        if (
            request_origin.scheme.lower(),
            request_origin.netloc.lower(),
        ) != (
            api_origin.scheme.lower(),
            api_origin.netloc.lower(),
        ):
            raise ValueError("Authenticated API requests must target the configured API origin")

        if kwargs.pop("allow_redirects", False):
            raise ValueError("Authenticated API requests do not support redirects")

        request_kwargs: dict[str, Any] = {
            "timeout": self.timeout,
            # httpx otherwise follows redirects and preserves these
            # custom session headers across origins.  API credentials must
            # never leave the authenticated API request's original URL.
            **kwargs,
        }

        if params:
            request_kwargs["params"] = params

        # Ours go on each request, so a pool shared with other clients never carries them.
        # httpx lowercases header names, so merge through its own mapping.
        merged = httpx.Headers(dict(self.session.headers))
        merged.update(self._default_headers)
        headers = dict(merged)
        if self._token_provider is not None:
            headers["Authorization"] = f"Bearer {self._token_provider().strip()}"
        if "headers" in kwargs:
            headers.update(kwargs.pop("headers"))

        request_method = method.upper()
        if operation_effect not in {None, "read", "mutation"}:
            raise ValueError("operation_effect must be 'read', 'mutation', or None")
        is_mutation = operation_effect == "mutation" or (
            operation_effect is None and request_method not in {"GET", "HEAD", "OPTIONS"}
        )
        # A file stream can't be sent twice, so an upload is never keyed.
        if (
            is_mutation
            and not files
            and not any(name.lower() == IDEMPOTENCY_KEY_HEADER.lower() for name in headers)
        ):
            headers[IDEMPOTENCY_KEY_HEADER] = uuid.uuid4().hex

        if files:
            request_kwargs["files"] = files
            request_kwargs["headers"] = headers
        elif json is not None:
            headers["Content-Type"] = "application/json"
            request_kwargs["headers"] = headers
            request_kwargs["json"] = json
        else:
            request_kwargs["headers"] = headers

        operation_state = "outcome_unknown" if is_mutation else "not_started"

        cache_key, cached = self._conditional(request_method, url, params, headers, is_mutation)

        started = time.perf_counter()
        try:
            response = await self._send_with_read_retry(
                request_method, endpoint, url, request_kwargs
            )
            if cache_key is not None:
                response = self._through_etag_cache(cache_key, cached, response)
        except httpx.TimeoutException as e:
            _log_http(
                request_method,
                endpoint,
                started=started,
                status=None,
                outcome="timeout",
                error=type(e).__name__,
            )
            raise MammothAPIError(
                "Request timed out",
                details={"exception_type": type(e).__name__},
                method=request_method,
                operation_state=operation_state,
                phase="request",
                endpoint=endpoint,
            ) from e
        except httpx.ConnectError as e:
            _log_http(
                request_method,
                endpoint,
                started=started,
                status=None,
                outcome="connection_error",
                error=type(e).__name__,
            )
            raise MammothAPIError(
                "Connection error",
                details={"exception_type": type(e).__name__},
                method=request_method,
                operation_state=operation_state,
                phase="request",
                endpoint=endpoint,
            ) from e
        except httpx.HTTPError as e:
            _log_http(
                request_method,
                endpoint,
                started=started,
                status=None,
                outcome="request_failed",
                error=type(e).__name__,
            )
            raise MammothAPIError(
                "Request failed",
                details={"exception_type": type(e).__name__},
                method=request_method,
                operation_state=operation_state,
                phase="request",
                endpoint=endpoint,
            ) from e

        response_headers = getattr(response, "headers", {})

        def response_header(*names: str) -> str | None:
            for name in names:
                try:
                    value = response_headers.get(name)
                except (AttributeError, TypeError):
                    value = None
                if value is not None:
                    return str(value)
            try:
                lowered = {str(key).lower(): value for key, value in response_headers.items()}
            except (AttributeError, TypeError):
                lowered = {}
            for name in names:
                value = lowered.get(name.lower())
                if value is not None:
                    return str(value)
            return None

        request_id = response_header("X-Request-ID", "X-Correlation-ID", "Request-ID")
        retry_after = response_header("Retry-After")
        _log_http(
            request_method,
            endpoint,
            started=started,
            status=response.status_code,
            request_id=request_id,
            outcome="ok" if 200 <= response.status_code < 300 else "error",
            headers=None if 200 <= response.status_code < 300 else _diagnostic_headers(response),
        )

        body: dict[str, Any] = {}
        app_replied = False
        body_is_json = False
        if not 200 <= response.status_code < 300:
            try:
                parsed_body = response.json()
                body_is_json = True
                if isinstance(parsed_body, dict):
                    body = safe_response_body(parsed_body)
                    app_replied = True
            except (ValueError, TypeError):
                body = {}

        def observed_handles(data: dict[str, Any]) -> tuple[object | None, object | None]:
            job_handle: object | None = data.get("job_id")
            job = data.get("job")
            if job_handle is None and isinstance(job, dict):
                job_handle = job.get("id") or job.get("job_id")
            if job_handle is None and data.get("status") in {
                "processing",
                "success",
                "failure",
                "error",
            }:
                job_handle = data.get("id")
            resource_handle = data.get("resource_id") or data.get("dataset_id")
            resource = data.get("resource")
            if resource_handle is None and isinstance(resource, dict):
                resource_handle = resource.get("id") or resource.get("resource_id")
            return job_handle, resource_handle

        job_handle, resource_handle = observed_handles(body)
        observed_phase = body.get("phase") or body.get("execution_phase")
        phase = observed_phase if isinstance(observed_phase, str) else "response"
        error_details: dict[str, Any] = {
            "response_body": body,
            "exception_type": None,
        }
        if not 200 <= response.status_code < 300:
            error_details["elapsed_ms"] = round((time.perf_counter() - started) * 1000)
            # A 502/503 with no JSON body is the gateway's own page: Mammoth's service sent
            # nothing back (NetSuite friction 11-03, #11: nginx answered a POST in 2 ms while
            # the service restarted). The CLI weighs it with ``elapsed_ms``.
            if response.status_code in (502, 503) and not app_replied:
                error_details["gateway_reply"] = True
            # A 403 the API did not write is the edge's own page: the CDN in front of the API
            # blocked the request (prod 2026-12-05: CloudFront answered a POST in 4 ms with an
            # HTML page and Mammoth never saw it; a retry seconds later worked). Mammoth's API
            # answers its 403s with JSON, so any body that parses as JSON, a dict or a list, is
            # the app's reply, whatever the headers say. A body that is not JSON counts as the
            # edge's only when it has content (an HTML or text page) or carries the CloudFront
            # marker: an empty 403 with no marker could as well come from an allowlist or a geo
            # rule, and nothing then names the sender.
            if response.status_code == 403 and not body_is_json:
                # CloudFront writes ``Error from cloudfront`` on every error status it passes
                # on, the origin's own JSON 401/403/404 included (seen on app.mammoth.io
                # 2026-12-15; mammothsdk#550: a plan refusal, 403 4SUBS101, was reported as
                # an edge block). So the marker only names CloudFront as the sender of a
                # reply that is not the app's.
                edge_error = "error from cloudfront" in (response_header("X-Cache") or "").lower()
                page = bool(response.content.strip())
                if edge_error or page:
                    error_details["gateway_reply"] = True
                if edge_error:
                    error_details["edge"] = "cloudfront"

        if response.status_code == 401:
            detail = "Invalid API credentials"
            candidate = body.get("message", body.get("detail"))
            if isinstance(candidate, str) and candidate:
                detail = candidate
            server_code = body.get("error_code") or body.get("code")
            server_hint = body.get("hint")
            raise MammothAuthError(
                detail,
                error_code=server_code if isinstance(server_code, (str, int)) else None,
                hint=server_hint if isinstance(server_hint, str) else None,
                response_body=body,
                details=error_details,
                method=request_method,
                request_id=request_id,
                retry_after=retry_after,
                operation_state="failed",
                phase=phase,
                job_handle=job_handle,
                resource_handle=resource_handle,
                endpoint=endpoint,
            )

        if 200 <= response.status_code < 300:
            if expected_response_shape == "binary":
                # Artifact routes (PNG, PDF, MP4, HTML) are not JSON. Describe
                # the body instead of parsing it, so callers get a stable dict.
                content = response.content or b""
                content_type = response.headers.get("Content-Type", "") or ""
                payload: dict[str, Any] = {
                    "content_type": content_type,
                    "size_bytes": len(content),
                    "sha256": hashlib.sha256(content).hexdigest(),
                }
                if content_type.split(";", 1)[0].strip() in _TEXT_ARTIFACT_TYPES:
                    payload["text"] = response.text
                    if payload["text"].encode("utf-8") != content:
                        # Not UTF-8: the text lost bytes, so the bytes go along.
                        payload["content_base64"] = base64.b64encode(content).decode("ascii")
                else:
                    payload["content_base64"] = base64.b64encode(content).decode("ascii")
                return payload
            if response.status_code == 204 or not response.content:
                if expected_response_shape == "list_or_dict":
                    return []
                return {}
            try:
                parsed_response = response.json()
            except (ValueError, TypeError) as e:
                raise MammothAPIError(
                    "Invalid JSON response",
                    status_code=response.status_code,
                    response_body={},
                    details={"exception_type": type(e).__name__},
                    method=request_method,
                    request_id=request_id,
                    retry_after=retry_after,
                    # A mutation may have committed before an intermediary
                    # truncated or corrupted its successful response.  Do not
                    # tell callers it failed and invite a duplicate write.
                    operation_state=operation_state,
                    phase=phase,
                    endpoint=endpoint,
                ) from e
            if expected_response_shape == "dict" and not isinstance(parsed_response, dict):
                # A 2xx is the server's confirmation. Several routes that
                # declare no response schema (202 "processing continues
                # off-line" deletes, PATCH /segments, DELETE file_settings)
                # answer with a scalar or null; a list is likewise data. Keep
                # the body and the status instead of reporting a committed
                # write as outcome_unknown.
                return {"status_code": response.status_code, "response": parsed_response}
            if expected_response_shape == "list_or_dict" and not isinstance(
                parsed_response, (list, dict)
            ):
                return {"status_code": response.status_code, "response": parsed_response}
            return parsed_response

        error_detail = _read_error_detail(body) or f"HTTP {response.status_code}"

        # A mutation is definitively not applied only when the server returns
        # an ordinary client-side rejection.  Redirects, timeouts/rate limits,
        # and server/gateway errors can all happen after a write is committed.
        # Preserve that uncertainty so callers reconcile instead of replaying.
        response_operation_state = operation_state
        if not is_mutation or (
            400 <= response.status_code < 500 and response.status_code not in {408, 425, 429}
        ):
            response_operation_state = "failed"
        if is_mutation and _key_in_progress(response):
            # 409 "first attempt still running" is the server saying the write is under way:
            # it may still finish, so it is neither failed nor safe to send again.
            response_operation_state = "outcome_unknown"

        raise MammothAPIError(
            f"API request failed: {error_detail}",
            status_code=response.status_code,
            response_body=body,
            details=error_details,
            method=request_method,
            request_id=request_id,
            retry_after=retry_after,
            operation_state=response_operation_state,
            phase=phase,
            job_handle=job_handle,
            resource_handle=resource_handle,
            endpoint=endpoint,
        )

    async def _request_json(
        self,
        method: str,
        endpoint: str,
        params: dict[str, Any] | None = None,
        json: dict[str, Any] | None = None,
        files: list[Any] | None = None,
        operation_effect: str | None = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """Make an authenticated request expecting a dict response."""
        result = await self._request(
            method,
            endpoint,
            params=params,
            json=json,
            files=files,
            operation_effect=operation_effect,
            expected_response_shape="dict",
            **kwargs,
        )
        # ``expected_response_shape`` above rejects every non-dict successful
        # response before it reaches this typed wrapper.
        return cast(dict[str, Any], result)

    async def request_json(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        json: dict[str, Any] | None = None,
        files: list[Any] | None = None,
    ) -> dict[str, Any]:
        """Call a route this SDK has no method for, and return its JSON object.

        The request carries this client's credentials, timeouts, retries and
        error handling, as every SDK method's does.

        Args:
            method: HTTP method, e.g. ``"GET"``.
            path: The route's path under the API root, e.g. ``"/workspaces"``.
            params: Query parameters.
            json: JSON body.
            files: Files for a multipart body, as httpx takes them.

        Raises:
            MammothAPIError: If the route refuses the call, or answers with
                anything but a JSON object.
        """
        return await self._request_json(method, path, params=params, json=json, files=files)

    async def _request_binary(
        self,
        method: str,
        endpoint: str,
        params: dict[str, Any] | None = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """Make an authenticated request for a non-JSON artifact.

        Returns ``{"content_type", "size_bytes", "sha256"}`` plus ``"text"``
        for HTML/plain-text bodies or ``"content_base64"`` for binary ones. A text body
        that is not UTF-8 has both.
        """
        result = await self._request(
            method, endpoint, params=params, expected_response_shape="binary", **kwargs
        )
        assert isinstance(result, dict)
        return result

    async def _request_list(
        self,
        method: str,
        endpoint: str,
        params: dict[str, Any] | None = None,
        json: dict[str, Any] | None = None,
        operation_effect: str | None = None,
        **kwargs: Any,
    ) -> list[dict[str, Any]]:
        """Make an authenticated request expecting a list response."""
        result = await self._request(
            method,
            endpoint,
            params=params,
            json=json,
            operation_effect=operation_effect,
            # Several established list endpoints legitimately return a single
            # object.  Preserve that SDK compatibility while still rejecting
            # scalar/null response-contract violations.
            expected_response_shape="list_or_dict",
            **kwargs,
        )
        if isinstance(result, dict):
            return [result]
        return result

    async def _request_strings(
        self,
        method: str,
        endpoint: str,
        params: dict[str, Any] | None = None,
        json: dict[str, Any] | None = None,
        **kwargs: Any,
    ) -> list[str]:
        """Make an authenticated request whose answer is a list of strings.

        Args:
            method: HTTP method.
            endpoint: API endpoint (without base URL).
            params: Query parameters.
            json: JSON body for the request.
            **kwargs: Additional arguments passed to :meth:`_request`.

        Returns:
            The strings, in the order the API sent them.

        Raises:
            MammothAPIError: The API answered something other than a list of strings.
        """
        # Typed Any: ``_request`` declares dict items, and these lists hold strings.
        result: Any = await self._request(
            method,
            endpoint,
            params=params,
            json=json,
            expected_response_shape="list_or_dict",
            **kwargs,
        )
        strings = (
            [item for item in result if isinstance(item, str)] if isinstance(result, list) else []
        )
        if not isinstance(result, list) or len(strings) != len(result):
            raise MammothAPIError(
                "Expected a list of strings from the API",
                details={"received_type": type(result).__name__},
                method=method,
                endpoint=endpoint,
            )
        return strings

    async def _wait_if_job(
        self,
        response: dict[str, Any],
        timeout: int | None = None,
        poll_interval: float | None = None,
        fetch: Callable[[int, float], Awaitable[dict[str, Any]]] | None = None,
    ) -> dict[str, Any]:
        """Detect job references in API responses and wait for completion.

        Handles three job response schemas:
        - ``{"job_id": N}`` (ObjectJobSchema)
        - ``{"job": {"id": N, ...}}`` (JobResponse)
        - ``{"id": N, "status": "processing|..."}`` (ResponseJobSchema)

        Args:
            response: Raw API response dict.
            timeout: Max wait time in seconds (default: client.job_timeout).
            poll_interval: Seconds between polls (default:
                ``client.job_poll_seconds``).

        Returns:
            Completed job's inner response data, or the original response
            if no job reference was detected.
        """
        if not isinstance(response, dict):
            return response

        job_id = None

        # Pattern 1: {"job_id": N}
        if "job_id" in response:
            job_id = response["job_id"]
        # Pattern 2: {"job": {"id": N}}
        elif isinstance(response.get("job"), dict):
            job_id = response["job"].get("id")
        # Pattern 3: {"id": N, "status": "processing|..."}
        elif "id" in response and response.get("status") in (
            "processing",
            "success",
            "failure",
            "error",
        ):
            job_id = response["id"]
        # Pattern 4: PipelineModificationResp — {"future_id": N, ...}
        elif "future_id" in response and response.get("future_id") is not None:
            job_id = response["future_id"]

        if job_id:
            t = timeout if timeout is not None else self.job_timeout
            every = poll_interval if poll_interval is not None else self.job_poll_seconds
            completed = await self.jobs.wait_for_job(
                job_id, timeout=t, poll_interval=every, fetch=fetch
            )
            return completed.get("response", completed)

        return response

    async def wait_if_job(
        self,
        response: dict[str, Any],
        timeout: int | None = None,
        poll_interval: float | None = None,
        fetch: Callable[[int, float], Awaitable[dict[str, Any]]] | None = None,
    ) -> dict[str, Any]:
        """Wait when an API response contains a recognized job reference.

        This is the public counterpart to the SDK's internal response helper,
        intended for integrations that dispatch generated SDK methods and must
        apply the same job timeout and polling semantics as handwritten APIs.
        ``fetch`` swaps the job observer, e.g.
        ``client.dashboards.job_by_url`` for published-dashboard jobs, which
        ``GET /jobs/{id}`` refuses with ``4PERM002``.
        """
        return await self._wait_if_job(
            response, timeout=timeout, poll_interval=poll_interval, fetch=fetch
        )

    def add_default_headers(self, headers: Mapping[str, str]) -> None:
        """Send ``headers`` on every request this client makes, over the credential headers.

        The headers are kept on this client and added to each request, never
        written to the ``http_client`` it may share with other clients, so one
        caller's ``Cookie`` or run id cannot reach another caller's requests.
        A header named like an earlier one (any letter case) replaces it.

        Args:
            headers: Header name -> value.
        """
        for name, value in headers.items():
            for existing in [key for key in self._default_headers if key.lower() == name.lower()]:
                del self._default_headers[existing]
            self._default_headers[name] = value
        if self._owns_session:
            self.session.headers.update(self._default_headers)

    def set_workspace_id(self, workspace_id: int) -> None:
        """Name the workspace this client acts in.

        A token client otherwise asks the API once, on first use. A caller that
        already knows the token's workspace saves that request. The API still
        refuses a workspace the token is not for.

        Args:
            workspace_id: ID of the workspace.
        """
        self._workspace_id = workspace_id
        self._default_headers["X-WORKSPACE-ID"] = str(workspace_id)
        if self._owns_session:
            self.session.headers["X-WORKSPACE-ID"] = str(workspace_id)

    def set_project_id(self, project_id: int) -> None:
        """Set the active project for subsequent API calls.

        Most operations (datasets, views, pipeline) require a project context.
        Call this once after creating the client.

        Args:
            project_id: ID of the project to use.

        Example::

            client.set_project_id(1134)
        """
        self.project_id = project_id

    async def test_connection(self) -> bool:
        """Test the connection to the Mammoth API.

        Makes a lightweight API call to verify credentials and network
        connectivity.

        Returns:
            ``True`` if credentials are valid and API is reachable,
            ``False`` otherwise.

        Example::

            if await client.test_connection():
                print("Connected!")
        """
        try:
            await self._request(
                "GET",
                f"/workspaces/{self.workspace_id}/projects",
                params={"fields": "id", "limit": 1},
            )
            return True
        except MammothAuthError:
            return False
        except Exception:
            return False

    # ── Top-level Convenience Methods ──────────────────────────

    async def get_view(self, view_id: int) -> View:
        """Get a rich View object by dataview ID.

        Shortcut for ``client.views.get(view_id)``. Automatically finds
        the parent dataset.

        Args:
            view_id: ID of the dataview.

        Returns:
            :class:`~mammoth.view.View` with transformation methods and
            metadata.

        Example::

            view = await client.get_view(1039)
            print(view.display_names)
        """
        return await self.views.get(view_id)

    async def branch_out(
        self,
        view_id: int,
        dataset_name: str,
        *,
        target_ds_id: int | None = None,
        column_mapping: dict[str, str] | None = None,
        **kwargs: Any,
    ) -> int:
        """Branch out a view — save its data as a Mammoth dataset.

        Args:
            view_id: Source dataview ID.
            dataset_name: Name for the new dataset (display name when writing
                into an existing one).
            target_ds_id: Existing dataset to write into; None creates a new one.
            column_mapping: Source -> destination column-name map (optional).
            **kwargs: Additional options forwarded to :meth:`View.branch_out`
                (``save_as_mode``, ``label_ids``, ``condition``, ``timeout``).

        Returns:
            The id of the dataset written to (new when ``target_ds_id`` is None,
            otherwise ``target_ds_id``).
        """
        view = await self.views.get(view_id)
        return await view.branch_out(
            dataset_name, target_ds_id=target_ds_id, column_mapping=column_mapping, **kwargs
        )

    async def close(self) -> None:
        """Close the owned HTTP sessions.

        A shared ``http_client`` is left open: its owner closes it. Safe to call
        more than once. After a CLI command completes, the caller
        closes the client deterministically instead of relying on interpreter
        shutdown.
        """
        closed_sessions: set[int] = set()
        for name in ("session", "download_session"):
            if name == "session" and not self._owns_session:
                continue
            session = getattr(self, name, None)
            if session is not None and id(session) not in closed_sessions:
                await session.aclose()
                closed_sessions.add(id(session))

    async def __aenter__(self) -> MammothClient:
        """Context manager entry."""
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: Any,
    ) -> None:
        """Context manager exit."""
        await self.close()


if TYPE_CHECKING:
    from mammoth.view import View as View


def __getattr__(name: str) -> Any:
    """Serve ``mammoth.client.View`` without importing the view stack up front."""
    if name == "View":
        from mammoth.view import View

        return View
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
