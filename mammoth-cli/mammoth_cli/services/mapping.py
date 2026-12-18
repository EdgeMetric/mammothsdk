"""Translate SDK failures into the CLI's versioned recovery contract."""

from __future__ import annotations

import json
import re
import shlex
from dataclasses import dataclass
from typing import Any, TypeGuard

from mammoth.api.jobs import AUTH_STATUSES
from mammoth.exceptions import (
    MammothAPIError,
    MammothAuthError,
    MammothColumnError,
    MammothError,
    MammothJobFailedError,
    MammothJobTimeoutError,
    MammothPipelineTimeoutError,
    MammothValidationError,
    safe_response_body,
)

from mammoth_cli.context import credentials, profiles
from mammoth_cli.errors.envelope import (
    CODE_API_ERROR,
    CODE_AUTHENTICATION_FAILED,
    CODE_AUTHORIZATION_REQUIRED,
    CODE_CONFLICT,
    CODE_FEATURE_DISABLED,
    CODE_INTERNAL_ERROR,
    CODE_INVALID_ARGUMENT,
    CODE_INVALID_ARGUMENTS,
    CODE_JOB_FAILED,
    CODE_OUTCOME_UNKNOWN,
    CODE_PLAN_LIMIT,
    CODE_RESOURCE_NOT_FOUND,
    CODE_RETRYABLE,
    EMBEDDED_AUTH_HINT,
    EXIT_API,
    EXIT_AUTH,
    EXIT_CONFLICT,
    EXIT_NOT_FOUND,
    EXIT_RETRYABLE,
    EXIT_USAGE,
    REFRESH_FILE_DATASET_HINT,
    CliError,
    interrupted_error,
)
from mammoth_cli.runtime import embedded
from mammoth_cli.services.delete_check import GONE_BACKEND_CODES

_RETRYABLE_READ_STATUSES = frozenset({408, 425, 429, 502, 503, 504})

#: The sentence that blames a project-limited token; dropped or made specific by
#: :func:`mammoth_cli.runtime.token_scope.qualify_pin_hint` once the pin is known.
PINNED_PROJECT_HINT = (
    "An API token limited to one project gets this in every other "
    "project, including one it created: pass that project's --project ID, "
    "or log in with a token created without a project."
)


#: A PDF job that failed because pdf-to-csv no longer holds the PDF's extraction: the
#: tables must be extracted again before ``dataset create-from-pdf`` can read them.
_PDF_EXTRACTION_EXPIRED = "pdf_extraction_expired"
_PDF_EXTRACTION_EXPIRED_HINT = (
    "The PDF's extraction has expired. Extract its tables again with mammoth file update "
    '<file_object_id> --input \'{"patch_request": {"patch": [{"op": "replace", "path": '
    '"extract_pdf_tables", "value": {"extraction_method": "tables_only", '
    '"extract_full_document": true}}]}}\', '
    "read the tables from mammoth file get <file_object_id> (table_info), then run "
    "mammoth dataset create-from-pdf <file_object_id> with table_list."
)
#: A client app's key is a credential identifier; an envelope never repeats it.
_CLIENT_KEY_SEGMENT = re.compile(r"(/clientapps/)[^/?#]+")


def _metadata(exc: MammothAPIError) -> dict[str, Any]:
    """Copy only safe, bounded recovery metadata from an SDK exception."""
    details: dict[str, Any] = {}
    if exc.status_code is not None:
        details["status_code"] = exc.status_code
    for name in ("method", "operation_state", "phase", "job_handle", "resource_handle"):
        value = getattr(exc, name, None)
        if value is not None:
            details[name] = value
    endpoint = getattr(exc, "endpoint", None)
    if endpoint is not None:
        details["endpoint"] = _CLIENT_KEY_SEGMENT.sub(r"\1{client_key}", str(endpoint))
    for name in ("rejection_note", "rejected_task_keys", "elapsed_ms", "gateway_reply", "edge"):
        # A refused task write: the SDK named the keys the server cannot take. A gateway
        # page and its timing tell a write that never reached the service (#11); ``edge``
        # names the CDN that sent a 403 page of its own.
        if name in exc.details:
            details[name] = exc.details[name]
    kept = exc.details.get("update_method_kept")
    if kept:
        # A mode an append set stayed on the dataset: the caller must be told.
        details["update_method_kept"] = kept
    if exc.retry_after is not None:
        details["retry_after"] = exc.retry_after
    if exc.request_id is not None:
        details["request_id"] = exc.request_id
    if exc.response_body:
        details["response_body"] = exc.response_body
        # Backends commonly carry their stable diagnostic code in the JSON
        # body. Preserve it independently of the human message so callers do
        # not need to parse prose to decide the next safe action.
        for name in ("code", "error_code"):
            value = exc.response_body.get(name)
            if isinstance(value, (str, int)) and not isinstance(value, bool):
                details.setdefault("backend_code", value)
                break
    for name in (
        "backend_code",
        "error_code",
        "exception_type",
        "operation_state",
        "phase",
        "job_handle",
        "resource_handle",
        "response_body",
        "errno",
        "quarantined_path",
        "post_submitted",
        "task_handle",
        "dataview_id",
        "dataset_id",
        "project_id",
        "readback_error",
        "remote_export_state",
        "local_artifact_state",
        "recovery_hint",
    ):
        if name in exc.details and name not in details:
            details[name] = (
                safe_response_body(exc.details[name])
                if name == "response_body"
                else exc.details[name]
            )
    return details


def _is_known_read(method: object) -> bool:
    """Return whether transport metadata proves the request was observational."""
    return isinstance(method, str) and method.upper() in {"GET", "HEAD", "OPTIONS"}


def _is_refused_poll(exc: BaseException) -> TypeGuard[MammothAPIError]:
    """Whether ``exc`` is a refused sign-in on the poll of a job the server had accepted."""
    return (
        isinstance(exc, MammothAPIError)
        and exc.status_code in AUTH_STATUSES
        and not exc.details.get("gateway_reply")
        and exc.operation_state == CODE_OUTCOME_UNKNOWN
        and exc.phase == "polling"
        and exc.job_handle is not None
    )


#: A gateway page faster than this came back before Mammoth's service could have worked on
#: the request: the service was down or restarting (NetSuite friction 11-03, #11).
_FAST_GATEWAY_MS = 250


def _edge_block_text(details: dict[str, Any], method: object) -> tuple[str, str]:
    """Message and hint for a 403 page the network edge sent instead of Mammoth's service.

    The retry is bounded in the hint: once more after a few seconds, then stop; a rule that
    matches the request refuses the identical request every time. A write is repeated at once
    only when it most likely never reached the service: CloudFront's own error page, or any
    page faster than ``_FAST_GATEWAY_MS`` (the same test as a gateway 502/503). Any other page
    on a write says to read first, as only a read proves nothing changed.

    Args:
        details: The error's details (``edge``, ``elapsed_ms``).
        method: The HTTP method of the refused request.

    Returns:
        The ``(message, hint)`` pair.
    """
    elapsed = details.get("elapsed_ms")
    never_reached = details.get("edge") == "cloudfront" or (
        isinstance(elapsed, int) and elapsed < _FAST_GATEWAY_MS
    )
    stop = "if it is refused again, stop and tell the user."
    if never_reached or _is_known_read(method):
        return (
            "The network edge refused the request before Mammoth's service saw it; "
            "this is not a permission problem.",
            f"Wait a few seconds and run the same command once more; {stop}",
        )
    return (
        "A page that is not Mammoth's refused the request (a proxy in front of the service); "
        "this is not a permission problem, but the service may have seen the request.",
        "Confirm with a read that nothing changed, wait a few seconds and run the same command "
        f"once more; {stop}",
    )


def _uncertain_write_text(details: dict[str, Any]) -> tuple[str, str]:
    """Message and hint for a write whose outcome is unknown.

    A fast gateway page with no reply from the service means the write almost certainly never
    reached it, so the text says so; the code stays ``outcome_unknown`` and the reads stay
    first, because only a read proves it.
    """
    elapsed = details.get("elapsed_ms")
    if details.get("gateway_reply") and isinstance(elapsed, int) and elapsed < _FAST_GATEWAY_MS:
        return (
            f"Mammoth's service sent no reply: the gateway answered in {elapsed} ms, which "
            "means the service was down or restarting, so this request most likely never "
            "reached it.",
            "Confirm nothing was created or changed with the read below, then run the "
            "command again.",
        )
    return (
        "The request may have committed, but its outcome was not confirmed.",
        "Do not replay this operation. Inspect the observed job/resource "
        "and original request context before taking any further mutation.",
    )


def _polling_outcome_error(
    exc: MammothAPIError,
    job_id: object,
    details: dict[str, Any],
    *,
    profile: str | None,
    project_id: int | None,
    workspace_id: int | None,
    login: str | None = None,
) -> CliError:
    """The outcome of a job that was accepted but whose poll failed.

    The job was accepted, so its outcome is unknown and the code is ``outcome_unknown``; the
    next step is to read the job, never to resubmit. When ``login`` is set the poll was refused
    for its credentials, and signing in again comes first.

    Args:
        exc: The SDK error, labelled ``outcome_unknown`` in phase ``polling``.
        job_id: The accepted job.
        details: The caller's details for the error (kept whole; this only fills gaps).
        profile: The profile name, for the job commands.
        project_id: The project to scope the job commands to, if known.
        workspace_id: The workspace, recorded in the details if known.
        login: The sign-in command when the poll was refused for its credentials, else None.

    Returns:
        An ``outcome_unknown`` error whose recovery commands are the job reads, preceded by
        ``login`` when it is set.
    """
    details = dict(details)
    details.setdefault("job_handle", job_id)
    details.setdefault("operation_state", CODE_OUTCOME_UNKNOWN)
    if workspace_id is not None:
        details.setdefault("workspace_id", workspace_id)
    if project_id is not None:
        details.setdefault("project_id", project_id)
    recovery = _job_recovery(job_id, profile=profile, project_id=project_id)
    if login is None:
        message = (
            f"Mammoth accepted the request as job {job_id}, but reading the job's "
            "state failed, so it is unknown whether it is still running or done."
        )
        hint = (
            f"Do not resubmit it. Read the job with '{recovery[0]}' until it is done, "
            "then check the result."
        )
    else:
        message = (
            f"Mammoth accepted the request as job {job_id}, but the server refused your "
            "credentials while the job was being read, so it is unknown whether it is still "
            "running or done."
        )
        hint = (
            f"Do not resubmit it. Sign in again (`{login}`, or set the profile's token), "
            f"then read the job with '{recovery[0]}' until it is done, and check the result."
        )
        recovery = [login, *recovery]
    return CliError(
        code=CODE_OUTCOME_UNKNOWN,
        message=message,
        exit_status=EXIT_RETRYABLE,
        hint=hint,
        details=details,
        request_id=exc.request_id,
        retryable=False,
        recovery_commands=recovery,
    )


def _job_recovery(
    job_id: object, *, profile: str | None = None, project_id: int | None = None
) -> list[str]:
    scope = f" --project {project_id}" if isinstance(project_id, int) else ""
    profile_option = f" --profile {shlex.quote(profile)}" if profile else ""
    return [
        f"mammoth job get {job_id}{scope}{profile_option}",
        f"mammoth job wait {job_id}{scope}{profile_option}",
    ]


def _pipeline_recovery(exc: MammothPipelineTimeoutError, *, profile: str | None) -> list[str]:
    scope = f" --project {exc.project_id}" if exc.project_id is not None else ""
    scope += f" --profile {shlex.quote(profile)}" if profile else ""
    return [
        f"mammoth view pipeline get {exc.dataview_id}{scope}",
        f"mammoth view pipeline wait {exc.dataview_id}{scope}",
    ]


def _observed_job_fields(details: dict[str, Any]) -> dict[str, Any]:
    """The ``operation``/``path`` of the last observed job, when the server sent them."""
    observed = details.get("observed_job")
    if not isinstance(observed, dict):
        return {}
    return {key: observed[key] for key in ("operation", "path") if observed.get(key) is not None}


_PROJECT_DELETE = re.compile(r"/workspaces/\d+/projects/(\d+)/?$")
_DASHBOARD_WRITE = re.compile(r"/dashboards/(\d+)(?:/|$)")
_ENDPOINT_WORKSPACE = re.compile(r"/workspaces/(\d+)")


def _workspace_mismatch_error(
    exc: MammothAuthError, workspace_id: int | None, profile: str | None = None
) -> CliError | None:
    """A 401 whose endpoint targets a workspace other than the profile's own
    is a scoping mistake, not invalid credentials, so it must not tell the
    user to reauthenticate (release evidence T4-L-002 — the in-product agent
    parroted "reauthenticate" to a web user for exactly this case).
    """
    if workspace_id is None:
        return None
    endpoint = getattr(exc, "endpoint", None)
    if not isinstance(endpoint, str):
        return None
    match = _ENDPOINT_WORKSPACE.search(endpoint)
    if match is None:
        return None
    target_workspace_id = int(match.group(1))
    if target_workspace_id == workspace_id:
        return None
    hint = "Use a profile whose token belongs to that workspace."
    if not embedded.active():
        # Named in the hint only: a login line among the recovery commands reads as
        # "reauthenticate", which is not the fix (T4-L-002).
        record = profiles.get_profile(profile) if profile else None
        server = record.server_prefix if record is not None else None
        hint = profiles.other_workspace_hint(target_workspace_id, server)[0]
    return CliError(
        code=CODE_AUTHORIZATION_REQUIRED,
        message=(
            f"No access to workspace {target_workspace_id} "
            f"(this sign-in is for workspace {workspace_id})."
        ),
        exit_status=EXIT_AUTH,
        hint=hint,
        details=_metadata(exc),
        request_id=exc.request_id,
        authorization_required=True,
    )


def _resource_recovery(
    method: object, endpoint: object, project_id: object, *, profile: str | None = None
) -> list[str]:
    """Reads that settle an unknown outcome for writes with no job handle.

    Seen on release during an outage: ``dashboard create-blank`` and
    ``project delete`` timed out with nothing to inspect, and agents could
    not tell whether to replay. Each command here answers that question.
    """
    if not isinstance(endpoint, str):
        return []
    options = f"{' --profile ' + shlex.quote(profile) if profile else ''}"
    verb = str(method or "").upper()
    if verb == "DELETE" and (match := _PROJECT_DELETE.search(endpoint)):
        # Deletion is asynchronous (202): read until resource_not_found.
        return [f"mammoth project get {match.group(1)}{options}"]
    if verb == "POST" and endpoint.rstrip("/").endswith("/dashboards/v3/blank"):
        project = f" --project {project_id}" if isinstance(project_id, int) else ""
        # Look for a dashboard with the title you sent before creating another.
        return [f"mammoth dashboard list{project}{options}"]
    if verb in {"POST", "PUT", "PATCH"} and (match := _DASHBOARD_WRITE.search(endpoint)):
        return [f"mammoth dashboard canvas get {match.group(1)}{options}"]
    return []


def with_dashboard_scope(error: CliError, dashboard_url: str) -> CliError:
    """Point a timed-out published-dashboard job's recovery at the URL-scoped route.

    ``GET /jobs/{id}`` answers ``4PERM002`` for these jobs, so the generic
    ``job get``/``job wait`` recovery would fail; ``job wait`` takes the
    dashboard URL as an ``--input`` field and polls the URL-scoped route.
    """
    job_id = error.details.get("job_id")
    if error.code != "timeout" or job_id is None:
        return error
    document = shlex.quote(json.dumps({"dashboard_url": dashboard_url}))
    error.details["resume"] = f"mammoth job wait {job_id} --input {document}"
    error.recovery_commands = [
        f"mammoth dashboard job-by-url {shlex.quote(dashboard_url)} {job_id}",
        error.details["resume"],
    ]
    return error


def running_handle(error: CliError, command_id: str) -> dict[str, Any] | None:
    """The ``status: running`` payload for a wait that ran out, else ``None``.

    Used by ``--return-running``: a job wait or pipeline wait that timed out is
    not a failure, so the caller gets the handle to resume with instead.
    """
    details = error.details
    if error.code != "timeout" or "resume" not in details:
        return None
    if details.get("phase") == "pipeline" and "dataview_id" in details:
        handle: dict[str, Any] = {"dataview_id": details["dataview_id"]}
    elif "job_id" in details:
        handle = {"job_id": details["job_id"], **_observed_job_fields(details)}
    else:
        return None
    return {
        "status": "running",
        **handle,
        "command": command_id,
        "waited_seconds": details.get("waited_seconds"),
        "resume": details["resume"],
    }


#: ``sql query`` refusals that come as a 404 or 429: a status the CLI would otherwise read as
#: "no such route" or "try again later", which hides what the server said (which view cannot be
#: read; that two queries already run).
_SQL_QUERY_NOT_FOUND = "4SQLQ003"  # SQL_QUERY_VIEW_NOT_FOUND
_SQL_QUERY_TOO_MANY_RUNNING = "4SQLQ004"  # SQL_QUERY_TOO_MANY_RUNNING


def _sql_query_refusal(
    exc: MammothAPIError, details: dict[str, Any], request_id: str | None
) -> CliError | None:
    """The refusal of a ``sql query`` the server answered 404 or 429, in its own words.

    Args:
        exc: The failed request.
        details: The error's structured metadata.
        request_id: The request's id, when the server sent one.

    Returns:
        The refusal, or ``None`` when the answer is not one of these two.
    """
    body = exc.response_body
    backend_code = body.get("error_code") if isinstance(body, dict) else None
    message = _backend_message(body, exc.status_code)
    if message is None:
        return None
    if exc.status_code == 404 and backend_code == _SQL_QUERY_NOT_FOUND:
        return CliError(
            code=CODE_RESOURCE_NOT_FOUND,
            message=message,
            exit_status=EXIT_NOT_FOUND,
            hint="Find the view ids with 'mammoth view list'; the tables are view_<id>.",
            details=details,
            request_id=request_id,
        )
    if exc.status_code == 429 and backend_code == _SQL_QUERY_TOO_MANY_RUNNING:
        return CliError(
            code=CODE_RETRYABLE,
            message=message,
            exit_status=EXIT_RETRYABLE,
            hint=_retry_hint(exc.retry_after),
            details=details,
            request_id=request_id,
            retryable=True,
        )
    return None


def _retry_hint(retry_after: str | None) -> str:
    """How to retry a read that failed for a transient reason."""
    if retry_after:
        return f"Retry the read after {retry_after} s, as the server's Retry-After asks."
    return "Retry the read once; it changed nothing. If it fails again, tell the user."


#: A backend error ``name`` that refuses an action for lack of permission
#: (``DASHBOARD_CREATE_NOT_ALLOWED``) arrives as a 400, not a 403.
_NOT_ALLOWED_SUFFIX = "_NOT_ALLOWED"
#: The generic permission refusal (4PERM002), which some routes send as a 400.
_PERMISSION_ERROR_NAME = "PERMISSION_ERROR"


@dataclass(frozen=True)
class _Refusal:
    """How a backend code that refuses by account state, not by request, reads in the CLI."""

    code: str
    hint: str
    #: Replaces the backend's own words when they name no cause the user can act on.
    message: str | None = None


_PLAN_LIMIT_REFUSAL = _Refusal(
    code=CODE_PLAN_LIMIT,
    hint=(
        "The workspace's plan or monthly AI quota does not cover this; the ids "
        "and permissions are not the problem. Do not retry: tell the user, who "
        "can upgrade the plan or ask Mammoth support to extend the quota."
    ),
)
_FEATURE_DISABLED_REFUSAL = _Refusal(
    code=CODE_FEATURE_DISABLED,
    hint=(
        "This feature is switched off for this user and workspace; the request is not "
        "the problem. Do not retry or rephrase: tell the user to ask Mammoth support or "
        "the workspace admin to turn it on."
    ),
)
_INACTIVE_SUBSCRIPTION_REFUSAL = _Refusal(
    code=CODE_PLAN_LIMIT,
    hint=(
        "The workspace has no active subscription or trial, so Mammoth refuses every "
        "change in it while reads still work; the ids and permissions are not the "
        "problem. Do not retry or work around it: tell the user the workspace needs "
        "an active plan or trial, which they can start from Billing or ask Mammoth "
        "support about."
    ),
    message="This workspace has no active subscription, so Mammoth refuses changes in it.",
)
#: Backend codes that refuse an action because of the account (its subscription, plan, AI quota, a
#: feature switched off), not the request or the user's permissions: no id or role change
#: fixes them, and a retry gives the same answer.
_BACKEND_REFUSALS: dict[str, _Refusal] = {
    "4SUBS012": _INACTIVE_SUBSCRIPTION_REFUSAL,  # INVALID_SUBSCRIPTION
    "4SUBS101": _PLAN_LIMIT_REFUSAL,  # FEATURE_NOT_AVAILABLE_ON_PLAN
    "4SUBS102": _PLAN_LIMIT_REFUSAL,  # CONNECTOR_NOT_AVAILABLE_ON_PLAN
    "4SUBS103": _PLAN_LIMIT_REFUSAL,  # PLAN_PAYMENT_REQUIRED
    "4SUBS104": _PLAN_LIMIT_REFUSAL,  # AI_QUOTA_EXHAUSTED
    "4SUBS105": _PLAN_LIMIT_REFUSAL,  # WORKSPACE_OVER_PLAN_LIMITS
    "4SUBS106": _PLAN_LIMIT_REFUSAL,  # PLAN_LIMIT_REACHED
    "5GENR012": _FEATURE_DISABLED_REFUSAL,  # FEATURE_DISABLED
}


def _not_allowed_reason(body: Any, status: int | None) -> str | None:
    """The backend's own reason when a 4xx refuses an action as not allowed."""
    if status is None or not 400 <= status < 500 or not isinstance(body, dict):
        return None
    name = body.get("name")
    message = body.get("message")
    if not isinstance(name, str) or not (
        name.endswith(_NOT_ALLOWED_SUFFIX) or name == _PERMISSION_ERROR_NAME
    ):
        return None
    return message if isinstance(message, str) and message else name


def _backend_refusal(body: Any, status: int | None) -> tuple[_Refusal, str] | None:
    """The refusal and the backend's own words when a 4xx refuses for the account's state.

    Args:
        body: The parsed response body.
        status: The HTTP status.

    Returns:
        The matching :class:`_Refusal` and the backend message (its code when it sent none),
        or ``None`` when the code is not in :data:`_BACKEND_REFUSALS`.
    """
    if status is None or not 400 <= status < 500 or not isinstance(body, dict):
        return None
    backend_code = body.get("error_code") or body.get("code")
    refusal = _BACKEND_REFUSALS.get(backend_code) if isinstance(backend_code, str) else None
    if refusal is None:
        return None
    if refusal.message:
        return refusal, refusal.message
    message = body.get("message")
    text = message if isinstance(message, str) and message else str(backend_code)
    feature = _refused_feature(body)
    return refusal, f"{text} (feature: {feature})" if feature else text


#: Keys under a refusal's ``details`` that name the feature the plan lacks.
_FEATURE_KEYS = ("feature", "feature_key", "feature_name")


def _refused_feature(body: dict[str, Any]) -> str | None:
    """The feature a plan refusal names in its ``details``, when the backend sent one.

    Args:
        body: The parsed response body.

    Returns:
        The feature's name, or ``None`` when the body names none.
    """
    details = body.get("details")
    if not isinstance(details, dict):
        return None
    for key in _FEATURE_KEYS:
        value = details.get(key)
        if isinstance(value, str) and value:
            return value
    return None


#: A bare error name such as ``PERMISSION_ERROR``: a label, not a reason.
_ERROR_NAME_ONLY = re.compile(r"[A-Z][A-Z0-9_]*")


def _backend_message(body: Any, status: int | None) -> str | None:
    """The backend's own words for a 4xx: message, reason under it, field errors, then code."""
    if status is None or not 400 <= status < 500 or not isinstance(body, dict):
        return None
    details = body.get("details")
    details = details if isinstance(details, dict) else {}
    text = body.get("message") or details.get("detail")
    if not isinstance(text, str) or not text:
        return None
    reason = details.get("message")
    if isinstance(reason, str) and reason and reason not in text:
        # A generic backend message ("Invalid arguments passed") carries the real
        # reason one level down.
        text = f"{text}: {reason}"
    name = body.get("name")
    if isinstance(name, str) and name and name not in text and not _ERROR_NAME_ONLY.fullmatch(name):
        # The reason can sit in ``name`` ("Workspace Creation Failed" over a missing field).
        text = f"{text}: {name}"
    extra = details.get("extra")
    if isinstance(extra, list) and extra:
        text = "\n".join([text, *(_field_error_line(item) for item in extra)])
    backend_code = body.get("error_code") or body.get("code")
    return f"{text} [{backend_code}]" if isinstance(backend_code, str) and backend_code else text


def _field_error_line(item: Any) -> str:
    """One ``extra`` entry as ``key: message``."""
    if not isinstance(item, dict):
        return str(item)
    message = str(item.get("message", ""))
    return f"{item['key']}: {message}" if item.get("key") else message


CODE_CLI_KEYS_NOT_ALLOWED = "cli_keys_not_allowed"
CODE_CLI_KEYS_NEED_BROWSER_SIGN_IN = "cli_keys_need_browser_sign_in"
CODE_CLI_KEY_EXPIRED = "cli_key_expired"
_TOKEN_EXPIRED_NAME = "API_TOKEN_EXPIRED"  # noqa: S105 - an error name
_TOKEN_REFUSED_NAME = "INVALID_TOKEN_FOR_CLIENT_APPS"  # noqa: S105 - an error name


def _is_cli_keys_refused(exc: BaseException) -> bool:
    """True for the server's refusal of an ``mm_`` token on the client-apps routes."""
    body = getattr(exc, "response_body", None)
    return isinstance(body, dict) and body.get("name") == _TOKEN_REFUSED_NAME


def _is_token_expired(exc: BaseException) -> bool:
    """True for the server's 401 naming an API key that is past its expiry."""
    body = getattr(exc, "response_body", None)
    return isinstance(body, dict) and body.get("name") == _TOKEN_EXPIRED_NAME


def _is_missing_route(exc: BaseException) -> bool:
    """True for a 404 whose whole body is the framework's ``{"detail": "Not Found"}``.

    A missing object comes back with the Mammoth error fields (``error_code``, ``name``,
    ``message``); a bare ``detail`` means the server has no such route.
    """
    body = getattr(exc, "response_body", None)
    if not isinstance(body, dict):
        return False
    detail = body.get("detail")
    extra = set(body) - {"detail", "status_code"}
    return isinstance(detail, str) and detail.lower() == "not found" and not extra


_MISSING_ROUTE_HINT = "The server is older than this command, or the feature is not deployed there."


def is_missing_route_error(error: CliError) -> bool:
    """True for the error :func:`_missing_route_error` builds."""
    return error.code == CODE_RESOURCE_NOT_FOUND and error.hint == _MISSING_ROUTE_HINT


def _missing_route_error(details: dict[str, Any], request_id: str | None) -> CliError:
    """The error for an endpoint this server does not serve (not a missing object)."""
    endpoint = str(details.get("endpoint") or "")
    what = "agent definitions" if "/agent-definitions" in endpoint else f"the endpoint {endpoint}"
    return CliError(
        code=CODE_RESOURCE_NOT_FOUND,
        message=f"This server does not have {what}.",
        exit_status=EXIT_NOT_FOUND,
        hint=_MISSING_ROUTE_HINT,
        details=details,
        request_id=request_id,
    )


def _stored_credential_kind(profile: str | None) -> str | None:
    """The stored credential kind of ``profile`` (the selected one when None)."""
    credential = credentials.load_credential(profile or profiles.get_selected())
    return credential.kind if credential is not None else None


def _not_refreshable(message: str, details: dict[str, Any], request_id: str | None) -> CliError:
    """The error for refreshing, or automating the refresh of, a dataset with no source.

    Args:
        message: The message to show.
        details: The structured details of the API error.
        request_id: The server's request id, when it sent one.

    Returns:
        A ``dataset_not_refreshable`` error with the ways forward.
    """
    return CliError(
        code="dataset_not_refreshable",
        message=message,
        exit_status=EXIT_USAGE,
        hint=REFRESH_FILE_DATASET_HINT,
        details=details,
        request_id=request_id,
        recovery_commands=[
            "mammoth file upload FILE --input '{\"append_to_ds_id\": DATASET_ID}'",
            "mammoth connector connection list",
        ],
    )


def map_sdk_exception(
    exc: BaseException,
    *,
    profile: str | None = None,
    project_id: int | None = None,
    workspace_id: int | None = None,
    non_member_project_id: int | None = None,
) -> CliError:
    """Map one SDK or transport failure to a typed, stable CLI outcome.

    Mutation timeouts and retry responses are *not* blanket-retryable: the SDK
    marks those calls ``outcome_unknown`` because the server may have committed
    the write while the response was lost.  A read timeout remains safely
    retryable.  This function only describes recovery; it never sends a second
    request.
    """
    if isinstance(exc, CliError):
        # Already a typed outcome (for example a login that could not refresh
        # mid-call); mapping it again would flatten it into a generic failure.
        return exc

    if isinstance(exc, KeyboardInterrupt):
        job_id = getattr(exc, "job_handle", None) or getattr(exc, "job_id", None)
        return interrupted_error(
            job_id=job_id,
            operation_state=getattr(exc, "operation_state", None),
            phase=getattr(exc, "phase", None),
            details=getattr(exc, "details", None),
        )

    login = profiles.login_command(profile)
    if _is_refused_poll(exc):
        return _polling_outcome_error(
            exc,
            exc.job_handle,
            _metadata(exc),
            profile=profile,
            project_id=project_id,
            workspace_id=workspace_id,
            login=login,
        )
    if isinstance(exc, MammothAuthError) and _is_token_expired(exc):
        return CliError(
            code=CODE_CLI_KEY_EXPIRED,
            message=f"This API key has expired; run `{login}` to sign in again.",
            exit_status=EXIT_AUTH,
            hint="Sign in again to get a new key.",
            details=_metadata(exc),
            request_id=exc.request_id,
            recovery_commands=[login],
        )

    if isinstance(exc, MammothAuthError):
        mismatch = _workspace_mismatch_error(exc, workspace_id, profile)
        if mismatch is not None:
            return mismatch
        in_app = embedded.active()
        server_hint = getattr(exc, "hint", None)
        server_code = getattr(exc, "error_code", None)
        return CliError(
            code=CODE_AUTHENTICATION_FAILED,
            message=(
                "Mammoth rejected the provided credentials."
                if server_code is None
                else f"Mammoth rejected the provided credentials [{server_code}]."
            ),
            exit_status=EXIT_AUTH,
            hint=(
                server_hint
                or (
                    EMBEDDED_AUTH_HINT
                    if in_app
                    else (
                        "Your sign-in may have expired or been revoked: "
                        f"run `{login}` again, or check the API token."
                    )
                )
            ),
            details=_metadata(exc),
            request_id=exc.request_id,
            recovery_commands=[] if in_app else [login],
        )

    if isinstance(exc, MammothPipelineTimeoutError):
        recovery = _pipeline_recovery(exc, profile=profile)
        details = dict(exc.details)
        details["waited_seconds"] = details.get("timeout")
        details["resume"] = recovery[1]
        return CliError(
            code="timeout",
            message="The view pipeline did not finish before the timeout.",
            exit_status=EXIT_RETRYABLE,
            hint="No job is involved; read the view's pipeline state and wait for it to finish.",
            details=details,
            retryable=True,
            recovery_commands=recovery,
        )

    if isinstance(exc, MammothJobTimeoutError):
        job_id = getattr(exc, "job_handle", None) or getattr(exc, "job_id", None)
        details = dict(getattr(exc, "details", {}) or {})
        if job_id is not None:
            details.setdefault("job_id", job_id)
        details.setdefault("operation_state", "running")
        details.setdefault("phase", getattr(exc, "phase", None) or "polling")
        details.update(_observed_job_fields(details))
        details["waited_seconds"] = details.get("timeout")
        if job_id is not None:
            details["resume"] = _job_recovery(job_id, profile=profile, project_id=project_id)[1]
        return CliError(
            code="timeout",
            message="The operation did not finish before the timeout.",
            exit_status=EXIT_RETRYABLE,
            hint="Inspect the job and wait for it to reach a terminal state.",
            details=details,
            retryable=True,
            recovery_commands=(
                _job_recovery(job_id, profile=profile, project_id=project_id)
                if job_id is not None
                else []
            ),
        )

    if isinstance(exc, MammothJobFailedError):
        details = dict(getattr(exc, "details", {}) or {})
        job_id = getattr(exc, "job_handle", None) or getattr(exc, "job_id", None)
        details["status"] = "failure"
        details["reason"] = details.get("failure_reason") or "no reason recorded by the job"
        details.update(_observed_job_fields(details))
        return CliError(
            code=CODE_JOB_FAILED,
            message=f"The Mammoth job failed: {details['reason']}",
            exit_status=EXIT_API,
            hint=(
                _PDF_EXTRACTION_EXPIRED_HINT
                if _PDF_EXTRACTION_EXPIRED in str(details)
                else "Inspect the job response for the failure reason."
            ),
            details=details,
            recovery_commands=(
                _job_recovery(job_id, profile=profile, project_id=project_id)[:1]
                if job_id is not None
                else []
            ),
        )

    if isinstance(exc, MammothAPIError):
        status = exc.status_code
        details = _metadata(exc)
        operation_state = getattr(exc, "operation_state", None) or details.get("operation_state")
        job_id = getattr(exc, "job_handle", None) or details.get("job_handle")
        if job_id is None and isinstance(exc.response_body, dict):
            candidate = exc.response_body.get("job_id")
            if candidate is None and isinstance(exc.response_body.get("job"), dict):
                job_body = exc.response_body["job"]
                candidate = job_body.get("id") or job_body.get("job_id")
            if candidate is not None:
                job_id = candidate
        if job_id is not None:
            details.setdefault("job_handle", job_id)
        request_id = getattr(exc, "request_id", None)
        method = getattr(exc, "method", None) or details.get("method")
        sql_refusal = _sql_query_refusal(exc, details, request_id)
        if sql_refusal is not None:
            return sql_refusal
        recovery = (
            _job_recovery(job_id, profile=profile, project_id=project_id)
            if job_id is not None
            else []
        )
        if details.get("post_submitted"):
            task_id = details.get("task_handle")
            dataview_id = details.get("dataview_id")
            dataset_id = details.get("dataset_id")
            recovery_project_id = details.get("project_id")
            valid_scope = all(
                isinstance(value, int) and not isinstance(value, bool)
                for value in (dataview_id, dataset_id, recovery_project_id)
            )
            if (
                isinstance(task_id, int)
                and not isinstance(task_id, bool)
                and isinstance(dataview_id, int)
                and not isinstance(dataview_id, bool)
                and isinstance(dataset_id, int)
                and not isinstance(dataset_id, bool)
                and isinstance(recovery_project_id, int)
                and not isinstance(recovery_project_id, bool)
            ):
                recovery = [
                    f"mammoth view task get {dataview_id} {task_id} --project {recovery_project_id}"
                    f"{' --profile ' + shlex.quote(profile) if profile else ''} "
                    f"--input '{{\"dataset_id\": {dataset_id}}}'"
                ]
            elif not recovery and valid_scope:
                recovery = [
                    f"mammoth view pipeline items-all {dataview_id} --project {recovery_project_id}"
                    f"{' --profile ' + shlex.quote(profile) if profile else ''} "
                    f"--input '{{\"dataset_id\": {dataset_id}}}'"
                ]

        # A complete destination was intentionally not published by the SDK
        # when a local write failed (for example ENOSPC).  This is a terminal
        # artifact error, not an invitation to replay a remote export job.
        if details.get("errno") is not None:
            return CliError(
                code="download_failed",
                message="The export could not be saved locally; the destination was not replaced.",
                exit_status=EXIT_API,
                hint=str(
                    details.get(
                        "recovery_hint",
                        "Free disk space or choose another destination, then inspect the "
                        "export job before downloading again.",
                    )
                ),
                details=details,
                request_id=request_id,
                recovery_commands=recovery,
            )

        # Missing metadata must never be interpreted as a safe read. Likewise,
        # a write with a lost/gateway response can have committed even when an
        # older SDK did not attach ``operation_state=outcome_unknown``.
        uncertain_effect = operation_state == "outcome_unknown" or (
            not _is_known_read(method)
            and (
                status is None
                or status in {408, 425}  # 429 refused the request before any effect
                or (status is not None and status >= 500)
            )
        )
        if uncertain_effect:
            if not recovery:
                recovery = _resource_recovery(
                    method, details.get("endpoint"), project_id, profile=profile
                )
            details.setdefault("operation_state", CODE_OUTCOME_UNKNOWN)
            if method is None:
                details.setdefault("metadata_missing", ["method", "operation_state"])
            if details.get("phase") == "polling" and job_id is not None:
                return _polling_outcome_error(
                    exc,
                    job_id,
                    details,
                    profile=profile,
                    project_id=project_id,
                    workspace_id=workspace_id,
                )
            if workspace_id is not None:
                details.setdefault("workspace_id", workspace_id)
            if project_id is not None:
                details.setdefault("project_id", project_id)
            unknown_message, unknown_hint = _uncertain_write_text(details)
            return CliError(
                code=CODE_OUTCOME_UNKNOWN,
                message=unknown_message,
                exit_status=EXIT_RETRYABLE,
                hint=unknown_hint,
                details=details,
                request_id=request_id,
                retryable=False,
                recovery_commands=recovery,
            )
        if status == 404 and _is_missing_route(exc):
            return _missing_route_error(details, request_id)
        if status == 404:
            return CliError(
                code=CODE_RESOURCE_NOT_FOUND,
                message="The requested Mammoth resource does not exist.",
                exit_status=EXIT_NOT_FOUND,
                hint="Check the resource id and scope.",
                details=details,
                request_id=request_id,
            )
        if status == 403 and details.get("gateway_reply") and not exc.response_body:
            # The 403 came from the network edge, not from Mammoth (prod 2026-12-05: CloudFront
            # blocked a POST in 4 ms and a retry seconds later worked). It says nothing about
            # the user's permissions, so it is not ``authorization_required``. A 403 with a
            # JSON body is Mammoth's own answer even when an older SDK marked it as the edge's
            # (it read CloudFront's ``Error from cloudfront``, which tags every error the
            # origin sends: mammothsdk#550, a plan refusal reported as an edge block).
            edge_message, edge_hint = _edge_block_text(details, method)
            return CliError(
                code=CODE_RETRYABLE,
                message=edge_message,
                exit_status=EXIT_RETRYABLE,
                hint=edge_hint,
                details=details,
                request_id=request_id,
                retryable=True,
            )
        if status == 403 and non_member_project_id is not None:
            return CliError(
                code=CODE_AUTHORIZATION_REQUIRED,
                message=f"You are not a member of project {non_member_project_id}.",
                exit_status=EXIT_AUTH,
                hint=(
                    "Project lists show only the projects you belong to. Ask a project "
                    "admin to add you; a workspace owner can see the project but cannot "
                    "open it without being a member."
                ),
                details=details,
                request_id=request_id,
                authorization_required=True,
            )
        if (
            status == 403
            and _is_cli_keys_refused(exc)
            and _stored_credential_kind(profile) == "token"
        ):
            return CliError(
                code=CODE_CLI_KEYS_NEED_BROWSER_SIGN_IN,
                message=(
                    "This call used an API token, and the server refuses API tokens when "
                    f"creating or listing API keys; run `{login}` (browser "
                    "sign-in) and try again."
                ),
                exit_status=EXIT_AUTH,
                hint="Sign in with the browser, not an API token, to manage API keys.",
                details=details,
                request_id=request_id,
                recovery_commands=[login],
            )
        if status == 403 and _is_cli_keys_refused(exc):
            token_login = profiles.login_command(profile, " --method token")
            return CliError(
                code=CODE_CLI_KEYS_NOT_ALLOWED,
                message=(
                    "This server doesn't allow CLI-created keys yet; create one in "
                    f"Settings → API keys, then `{token_login}`."
                ),
                exit_status=EXIT_AUTH,
                hint="A browser sign-in cannot create API keys on this server.",
                details=details,
                request_id=request_id,
                recovery_commands=[token_login],
            )
        refusal = _backend_refusal(exc.response_body, status)
        if refusal is not None:
            return CliError(
                code=refusal[0].code,
                message=refusal[1],
                exit_status=EXIT_AUTH,
                hint=refusal[0].hint,
                details=details,
                request_id=request_id,
                retryable=False,
            )
        if status == 403:
            return CliError(
                code=CODE_AUTHORIZATION_REQUIRED,
                message="Mammoth denied access to the requested resource or operation.",
                exit_status=EXIT_AUTH,
                hint=(
                    "Check the ids and scope first: a view id given with another dataset's id, "
                    "or an id from a different project, is refused the same way. Then ask an "
                    "administrator for permission. " + PINNED_PROJECT_HINT
                ),
                details=details,
                request_id=request_id,
                authorization_required=True,
            )
        not_allowed = _not_allowed_reason(exc.response_body, status)
        if not_allowed is not None:
            return CliError(
                code=CODE_AUTHORIZATION_REQUIRED,
                message=not_allowed,
                exit_status=EXIT_AUTH,
                hint=(
                    "This user lacks the permission for this action here. Do not retry or "
                    "work around it: tell the user what is blocked and who can grant it."
                ),
                details=details,
                request_id=request_id,
                authorization_required=True,
            )
        if status == 413:
            # The ingress in front of the API caps a request body (measured
            # on release 2026-09-19: a 16 MB upload passes, 60 MB does not);
            # the application never sees the file, so the body is a bare
            # "Request Entity Too Large" with no backend code.
            return CliError(
                code=CODE_INVALID_ARGUMENT,
                message="The request body is larger than Mammoth accepts.",
                exit_status=EXIT_USAGE,
                hint="Split the file (or compress it: .zip/.gz/.bz2/.7z are accepted) "
                "and upload the parts; see 'mammoth schema get file.upload'.",
                details=details,
                request_id=request_id,
                retryable=False,
            )
        if status == 409:
            return CliError(
                code=CODE_CONFLICT,
                message=_backend_message(exc.response_body, status)
                or "Mammoth rejected the request because the target is in conflict.",
                exit_status=EXIT_CONFLICT,
                hint="Inspect current remote state and resolve the conflict before retrying.",
                details=details,
                request_id=request_id,
                recovery_commands=recovery,
            )
        # A read that hit a gateway or capacity limit (502/504 from the edge,
        # 503, 429, 408/425) has no effect to reconcile: retry it.
        if status in _RETRYABLE_READ_STATUSES or (status is None and _is_known_read(method)):
            return CliError(
                code=CODE_RETRYABLE,
                message="Mammoth is temporarily unavailable or the request timed out.",
                exit_status=EXIT_RETRYABLE,
                hint=_retry_hint(exc.retry_after),
                details=details,
                request_id=request_id,
                retryable=True,
            )
        message = _backend_message(exc.response_body, status)
        if message and details.get("rejection_note"):
            message = f"{message} {details['rejection_note']}"
        for backend_code, (noun, list_command) in GONE_BACKEND_CODES.items():
            if message and backend_code in message:
                return CliError(
                    code=CODE_RESOURCE_NOT_FOUND,
                    message=f"No {noun} with that id exists in this project.",
                    exit_status=EXIT_NOT_FOUND,
                    hint=f"Check the {noun} id with 'mammoth {list_command}'.",
                    details=details,
                    request_id=request_id,
                )
        if message and "4AUTO006" in message:
            return _not_refreshable(message, details, request_id)
        if message and "4DSET048" in message:
            # 'dataset refresh' on a dataset with no cloud or database source.
            return _not_refreshable(
                f"Only a dataset with a cloud or database source can be refreshed ({message}).",
                details,
                request_id,
            )
        return CliError(
            code=CODE_API_ERROR,
            message=message or "Mammoth returned an API error.",
            exit_status=EXIT_API,
            hint="Inspect the structured details and correct the request.",
            details=details,
            request_id=request_id,
            recovery_commands=recovery,
        )

    if isinstance(exc, (MammothValidationError, MammothColumnError)):
        # The SDK rejected the arguments before any request was sent; its
        # message names the offending argument, so surface it instead of a
        # generic API-error envelope that hides what to change.
        return CliError(
            code=CODE_INVALID_ARGUMENTS,
            message=str(getattr(exc, "message", None) or exc),
            exit_status=EXIT_USAGE,
            hint="Correct the listed argument; no request was sent.",
            details={
                "exception_type": type(exc).__name__,
                **dict(getattr(exc, "details", {}) or {}),
            },
        )

    if isinstance(exc, MammothError):
        return CliError(
            code=CODE_API_ERROR,
            message="Mammoth could not complete the operation.",
            exit_status=EXIT_API,
            hint="Inspect the structured details and correct the request.",
            details=dict(getattr(exc, "details", {}) or {}),
        )

    errors = getattr(exc, "errors", None)
    if type(exc).__name__ == "ValidationError" and callable(errors):
        # A pydantic validation failure: say which fields, not just the class
        # name, or the operator cannot tell what was wrong with the call.
        try:
            raw_errors = errors(include_url=False, include_input=False)
        except TypeError:
            raw_errors = errors()
        summary = [
            {
                "loc": ".".join(str(part) for part in item.get("loc", ())),
                "type": item.get("type"),
                "msg": item.get("msg"),
            }
            for item in list(raw_errors)[:10]
        ]
        return CliError(
            code=CODE_API_ERROR,
            message=(
                f"The SDK could not validate {getattr(exc, 'title', 'the payload')} "
                "against its model."
            ),
            exit_status=EXIT_API,
            hint="Compare the listed fields with 'mammoth schema get COMMAND_ID'.",
            details={
                "exception_type": "ValidationError",
                "model": getattr(exc, "title", None),
                "validation_errors": summary,
            },
        )

    # Not an SDK, transport or validation failure: the CLI itself broke (a rendering fault, a
    # malformed response, a bug). Say so; "api_error" would send the caller to retry the API.
    return CliError(
        code=CODE_INTERNAL_ERROR,
        message=f"The CLI hit an unexpected internal error ({type(exc).__name__}).",
        exit_status=EXIT_API,
        hint=(
            "This is a bug in the CLI, not in your request or the API. Re-run with --debug to "
            "print the traceback, and report it with the run log named in log_ref."
        ),
        details={"exception_type": type(exc).__name__, "exception_message": str(exc)[:500]},
    )
