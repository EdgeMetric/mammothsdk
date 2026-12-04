"""Browser sign-in (OAuth 2.0 authorization code + PKCE), device-code sign-in
(RFC 8628) and token refresh.

``mammoth auth login`` opens the Mammoth consent page, receives the code on a
loopback listener (RFC 8252), and exchanges it for a 1 h ``mm_`` access token
plus a rotating refresh token. The CLI is a public client: it holds no secret.

``mammoth auth login --device`` is for a machine with no browser: it prints a
short code and a URL to open on any other device, then polls the token endpoint
until the code is approved, denied or expired.

The refresh token rotates on every use, and replaying an already-used one
revokes the whole connection on the server. Two CLI processes must therefore
never refresh at once: :func:`refresh_session` takes a file lock, re-reads the
stored session once it holds the lock, and refreshes only if that session is
still near expiry.
"""

from __future__ import annotations

import base64
import contextlib
import functools
import hashlib
import logging
import os
import secrets
import threading
import time
import urllib.parse
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from typing import TYPE_CHECKING

from mammoth_cli.context import credentials, profiles
from mammoth_cli.context.credentials import OAuthSession
from mammoth_cli.context.endpoint import DEFAULT_SERVER_PREFIX, resolve_base_url
from mammoth_cli.context.profiles import config_dir
from mammoth_cli.errors.envelope import (
    CODE_AUTHENTICATION_FAILED,
    EXIT_AUTH,
    EXIT_USAGE,
    CliError,
)

if TYPE_CHECKING:
    from mammoth_cli.context.oauth_loopback import CallbackServer as _CallbackServer

_LOG = logging.getLogger("mammoth_cli.oauth")

#: The first-party CLI's OAuth client id: the same in every environment. The
#: server publishes it in its OAuth metadata (see :func:`published_client_id`);
#: this is the id used when it publishes nothing.
BUILTIN_CLIENT_ID = "mammoth-cli"

#: Refresh when the access token has less than this long to live.
REFRESH_MARGIN_SECONDS = 120
CALLBACK_PATH = "/callback"
LOGIN_TIMEOUT_SECONDS = 300.0
_LOCK_POLL_SECONDS = 0.1
_LOCK_WAIT_SECONDS = 60.0

CODE_LOGIN_EXPIRED = "login_expired"
CODE_OAUTH_LOGIN_FAILED = "oauth_login_failed"
CODE_DEVICE_LOGIN_EXPIRED = "device_login_expired"
CODE_WORKSPACE_SWITCH_REFUSED = "workspace_switch_refused"
CODE_WORKSPACE_SWITCH_UNSUPPORTED = "workspace_switch_unsupported"
CODE_PASSWORD_INVALID_REQUEST = "password_login_invalid_request"  # noqa: S105 - an error code
CODE_PASSWORD_GRANT_REFUSED = "password_grant_not_allowed"  # noqa: S105 - an error code

#: RFC 6749 §4.3: the grant type of a username and password sign-in.
PASSWORD_GRANT_TYPE = "password"  # noqa: S105 - an OAuth grant type
#: RFC 8628 §3.4: the grant type the device sign-in polls with.
DEVICE_GRANT_TYPE = "urn:ietf:params:oauth:grant-type:device_code"
#: RFC 8628 §3.5: a slow_down answer adds this many seconds to the interval.
SLOW_DOWN_STEP_SECONDS = 5
#: Added to every wait so a poll never lands a hair before the server's interval.
POLL_MARGIN_SECONDS = 1.0


def login_expired_error(profile: str | None = None) -> CliError:
    """The stable error for a session that can no longer be refreshed."""
    login = profiles.login_command(profile)
    return CliError(
        code=CODE_LOGIN_EXPIRED,
        message=f"Login expired, run `{login}`.",
        exit_status=EXIT_AUTH,
        hint="Your browser sign-in is no longer valid. Sign in again.",
        recovery_commands=[login],
    )


#: The metadata field carrying the CLI's client id on servers that publish it.
METADATA_CLIENT_ID_FIELD = "mammoth_cli_client_id"


@functools.cache
def published_client_id(prefix: str) -> str | None:
    """The client id the server publishes in its OAuth metadata, or None.

    One GET per environment per process. None when the field is absent, the
    server cannot be reached, or it answers anything but metadata: the caller
    then uses :data:`BUILTIN_CLIENT_ID`.
    """
    from mammoth import oauth as sdk_oauth

    try:
        status, body = sdk_oauth.metadata_request(resolve_base_url(prefix))
    except CliError:
        return None
    except sdk_oauth.OAuthTransportError:
        return None
    if status != 200:
        return None
    value = body.get(METADATA_CLIENT_ID_FIELD) if isinstance(body, dict) else None
    return value if isinstance(value, str) and value else None


def client_id_for(server_prefix: str | None) -> str:
    """Return the CLI's OAuth client id: the published one, else the built-in one."""
    prefix = server_prefix if server_prefix is not None else DEFAULT_SERVER_PREFIX
    return published_client_id(prefix) or BUILTIN_CLIENT_ID


# --- PKCE ---------------------------------------------------------------------


def new_pkce_pair() -> tuple[str, str]:
    """Return ``(code_verifier, S256 code_challenge)``."""
    verifier = secrets.token_urlsafe(64)
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    return verifier, base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")


def authorize_url(
    base_url: str, *, client_id: str, redirect_uri: str, challenge: str, state: str
) -> str:
    """Build the consent-page URL for one login attempt."""
    query = urllib.parse.urlencode(
        {
            "response_type": "code",
            "client_id": client_id,
            "redirect_uri": redirect_uri,
            "code_challenge": challenge,
            "code_challenge_method": "S256",
            "state": state,
        }
    )
    return f"{base_url}/oauth/authorize?{query}"


# --- loopback listener ----------------------------------------------------------


def loopback_listener() -> contextlib.AbstractContextManager[_CallbackServer]:
    """Listen on 127.0.0.1 on a random free port, for one callback."""
    from mammoth_cli.context.oauth_loopback import loopback_listener as listen

    return listen()


def redirect_uri_for(server: _CallbackServer) -> str:
    return f"http://127.0.0.1:{server.server_port}{CALLBACK_PATH}"


def wait_for_callback(
    server: _CallbackServer, timeout: float, profile: str | None = None
) -> dict[str, str]:
    """Serve requests until the callback arrives, or raise on timeout."""
    login = profiles.login_command(profile)
    deadline = time.monotonic() + timeout
    server.timeout = 1.0
    while server.params is None:
        if time.monotonic() >= deadline:
            raise CliError(
                code=CODE_OAUTH_LOGIN_FAILED,
                message="Timed out waiting for the browser sign-in.",
                exit_status=EXIT_AUTH,
                hint=f"Run `{login}` again and approve the request in the browser.",
                recovery_commands=[login],
            )
        server.handle_request()
    return server.params


def check_callback(
    params: dict[str, str], *, state: str, issuer: str, profile: str | None = None
) -> str:
    """Validate the redirect's ``state`` (and RFC 9207 ``iss``); return the code.

    Raises:
        CliError: ``oauth_login_failed`` on a denial, a state mismatch, a
            foreign issuer, or a missing code.
    """
    if "error" in params:
        detail = params.get("error_description") or params["error"]
        raise _login_failed(f"The sign-in was not approved: {detail}", profile)
    if not secrets.compare_digest(params.get("state", ""), state):
        raise _login_failed(
            "The sign-in response did not match this login attempt (state).", profile
        )
    if "iss" in params and params["iss"] != issuer:
        raise _login_failed("The sign-in response came from an unexpected issuer.", profile)
    if not params.get("code"):
        raise _login_failed("The sign-in response carried no authorization code.", profile)
    return params["code"]


def _login_failed(message: str, profile: str | None = None) -> CliError:
    login = profiles.login_command(profile)
    return CliError(
        code=CODE_OAUTH_LOGIN_FAILED,
        message=message,
        exit_status=EXIT_AUTH,
        hint=f"Run `{login}` again.",
        recovery_commands=[login],
    )


# --- token endpoint -------------------------------------------------------------


@dataclass(frozen=True)
class TokenGrant:
    """The parsed answer of the token endpoint."""

    access: str
    refresh: str
    expires_in: int
    workspace_id: int | None = None
    project_id: int | None = None
    #: Every project of a grant limited to several (sorted); None for one project or All.
    project_ids: tuple[int, ...] | None = None


def _post_token(base_url: str, form: dict[str, str]) -> tuple[int, dict[str, object]]:
    from mammoth import oauth as sdk_oauth

    try:
        status, body = sdk_oauth.token_request(base_url, form)
    except sdk_oauth.OAuthTransportError as exc:
        raise CliError(
            code="network_error",
            message="Could not reach Mammoth's sign-in service.",
            exit_status=EXIT_AUTH,
            hint="Check your connection and try again.",
            details={
                "endpoint": f"{base_url}/oauth/token",
                "exception_type": type(exc).__name__,
                "error": str(exc),
            },
            retryable=True,
        ) from exc
    return status, body if isinstance(body, dict) else {}


def _optional_id(value: object) -> int | None:
    return None if value is None else int(str(value))


def _project_set(value: object) -> tuple[int, ...] | None:
    """A grant's ``project_ids`` when it names several projects; None otherwise."""
    if value is None:
        return None
    if not isinstance(value, list):
        raise TypeError("project_ids is not a list")
    ids = tuple(sorted({int(str(item)) for item in value}))
    return ids if len(ids) > 1 else None


def _parse_grant(body: dict[str, object]) -> TokenGrant:
    try:
        return TokenGrant(
            access=str(body["access_token"]),
            refresh=str(body["refresh_token"]),
            expires_in=int(str(body["expires_in"])),
            workspace_id=_optional_id(body.get("workspace_id")),
            project_id=_optional_id(body.get("project_id")),
            project_ids=_project_set(body.get("project_ids")),
        )
    except (ValueError, KeyError, TypeError) as exc:
        raise _login_failed("Mammoth's sign-in service returned an unreadable answer.") from exc


def exchange_code(
    base_url: str, *, client_id: str, code: str, verifier: str, redirect_uri: str
) -> TokenGrant:
    """Trade the authorization code for tokens."""
    status, body = _post_token(
        base_url,
        {
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": redirect_uri,
            "client_id": client_id,
            "code_verifier": verifier,
        },
    )
    if status != 200:
        raise _login_failed(f"Mammoth refused the sign-in (HTTP {status}).")
    return _parse_grant(body)


def grant_id_from_refresh_token(refresh_token: str) -> int | None:
    """Return the server connection id, the leading segment of the refresh token.

    Tokens are ``<connection>.<session>.<random>.<mac>``; older servers issued
    ``<connection>.<random>.<mac>``. Every login of one user and client shares the
    connection segment, so it names the app connection, not one login.

    Args:
        refresh_token: The refresh token the server issued.

    Returns:
        The connection id, or None when the token has no numeric leading segment.
    """
    head = refresh_token.split(".", 1)[0]
    return int(head) if head.isdigit() else None


def login_id_from_refresh_token(refresh_token: str) -> int | None:
    """Return the per-login session id of a ``<connection>.<session>.<random>.<mac>`` token.

    Args:
        refresh_token: The refresh token the server issued.

    Returns:
        The session id, or None for an older three-part token that has no session.
    """
    parts = refresh_token.split(".")
    if len(parts) != 4 or not (parts[1].isascii() and parts[1].isdecimal()):
        return None
    return int(parts[1])


#: Logins the server keeps per user and app connection; a new one past this ends the
#: least recently used (mvc-service ``api/oauth_grants/sessions.py`` MAX_SESSIONS_PER_APP).
MAX_LOGINS_PER_CONNECTION = 10


def logins_over_cap_note(
    new_base_url: str,
    new_session: OAuthSession,
    others: dict[str, tuple[str, OAuthSession | None]],
) -> str | None:
    """Warn when this login may have made the server end another profile's login.

    Args:
        new_base_url: The server the new login is for.
        new_session: The session the new login stored.
        others: Profile name to (base_url, session) for every other profile.

    Returns:
        The warning when other profiles here already hold the server's limit of logins on
        the same connection, else None.
    """
    if new_session.grant_id is None or login_id_from_refresh_token(new_session.refresh) is None:
        return None
    same = sorted(
        name
        for name, (base_url, session) in others.items()
        if base_url == new_base_url
        and session is not None
        and session.grant_id == new_session.grant_id
    )
    if len(same) < MAX_LOGINS_PER_CONNECTION:
        return None
    return (
        f"Mammoth keeps {MAX_LOGINS_PER_CONNECTION} logins per user for this app and ends the "
        f"least recently used one past that; {len(same)} other profiles here share this "
        f"connection ({', '.join(same)}), so one of them may now be signed out. Remove "
        "profiles you no longer use with mammoth auth logout --profile NAME."
    )


def session_from_grant(grant: TokenGrant, client_id: str, now: float | None = None) -> OAuthSession:
    issued = int(now if now is not None else time.time())
    return OAuthSession(
        access=grant.access,
        refresh=grant.refresh,
        expires_at=issued + grant.expires_in,
        client_id=client_id,
        grant_id=grant_id_from_refresh_token(grant.refresh),
        workspace_id=grant.workspace_id,
        project_id=grant.project_id,
        project_ids=grant.project_ids,
    )


def browser_login(
    base_url: str,
    *,
    client_id: str,
    open_browser: bool,
    say: Callable[[str], None],
    timeout: float = LOGIN_TIMEOUT_SECONDS,
    profile: str | None = None,
) -> OAuthSession:
    """Run one PKCE loopback sign-in and return the resulting session."""
    verifier, challenge = new_pkce_pair()
    state = secrets.token_urlsafe(24)
    with loopback_listener() as server:
        redirect_uri = redirect_uri_for(server)
        url = authorize_url(
            base_url,
            client_id=client_id,
            redirect_uri=redirect_uri,
            challenge=challenge,
            state=state,
        )
        import webbrowser

        opened = open_browser and webbrowser.open(url)
        if opened:
            say("Opening your browser to sign in to Mammoth.")
        say(f"If it does not open, visit:\n  {url}")
        say(f"Waiting for approval on {redirect_uri} ...")
        params = wait_for_callback(server, timeout, profile)
    code = check_callback(params, state=state, issuer=base_url, profile=profile)
    grant = exchange_code(
        base_url, client_id=client_id, code=code, verifier=verifier, redirect_uri=redirect_uri
    )
    return session_from_grant(grant, client_id)


# --- device code (RFC 8628) -----------------------------------------------------


@dataclass(frozen=True)
class DeviceChallenge:
    """What the server issues to start a device sign-in."""

    device_code: str
    user_code: str
    verification_uri: str
    verification_uri_complete: str
    expires_in: int
    interval: int


def parse_device_challenge(body: dict[str, object]) -> DeviceChallenge:
    """Read the device-authorization answer; an unreadable one is a failed login."""
    try:
        return DeviceChallenge(
            device_code=str(body["device_code"]),
            user_code=str(body["user_code"]),
            verification_uri=str(body["verification_uri"]),
            verification_uri_complete=str(body.get("verification_uri_complete") or ""),
            expires_in=int(str(body["expires_in"])),
            interval=int(str(body["interval"])),
        )
    except (ValueError, KeyError, TypeError) as exc:
        raise _login_failed("Mammoth's sign-in service returned an unreadable answer.") from exc


def start_device_login(base_url: str, *, client_id: str) -> DeviceChallenge:
    """Ask Mammoth for a device code and the code the person will type."""
    from mammoth import oauth as sdk_oauth

    try:
        status, body = sdk_oauth.device_authorization_request(base_url, {"client_id": client_id})
    except sdk_oauth.OAuthTransportError as exc:
        raise CliError(
            code="network_error",
            message="Could not reach Mammoth's sign-in service.",
            exit_status=EXIT_AUTH,
            hint="Check your connection and try again.",
        ) from exc
    if status != 200 or not isinstance(body, dict):
        raise _login_failed(f"Mammoth refused to start a device sign-in (HTTP {status}).")
    return parse_device_challenge(body)


def read_poll(
    status: int, body: dict[str, object], interval: int, profile: str | None = None
) -> TokenGrant | int:
    """Interpret one poll answer.

    Returns the tokens once approved, or the seconds to wait before the next
    poll (longer after ``slow_down``).

    Raises:
        CliError: ``oauth_login_failed`` when the person denied the sign-in or
            the answer is not one RFC 8628 lets the client retry on;
            ``device_login_expired`` when the code ran out.
    """
    if status == 200:
        return _parse_grant(body)
    error = str(body.get("error", ""))
    if error == "authorization_pending":
        return interval
    if error == "slow_down":
        return interval + SLOW_DOWN_STEP_SECONDS
    if error == "access_denied":
        raise _login_failed("The sign-in was denied in the browser.", profile)
    if error == "expired_token":
        raise device_login_expired_error(profile)
    raise _login_failed(f"Mammoth refused the sign-in ({error or f'HTTP {status}'}).", profile)


def device_login_expired_error(profile: str | None = None) -> CliError:
    login = profiles.login_command(profile, " --device")
    return CliError(
        code=CODE_DEVICE_LOGIN_EXPIRED,
        message="The sign-in code expired before it was approved.",
        exit_status=EXIT_AUTH,
        hint=f"Run `{login}` again and approve the new code.",
        recovery_commands=[login],
    )


def device_login(
    base_url: str,
    *,
    client_id: str,
    say: Callable[[str], None],
    profile: str | None = None,
) -> OAuthSession:
    """Run one device sign-in: print the code, poll until it is approved."""
    challenge = start_device_login(base_url, client_id=client_id)
    say(f"To sign in, open {challenge.verification_uri} on any device and enter:")
    say(f"  {challenge.user_code}")
    if challenge.verification_uri_complete:
        say(f"Or open this link directly:\n  {challenge.verification_uri_complete}")
    say("Waiting for approval ...")
    deadline = time.monotonic() + challenge.expires_in
    interval = challenge.interval
    last_transport_error: CliError | None = None
    polls = 0
    while time.monotonic() < deadline:
        time.sleep(interval + POLL_MARGIN_SECONDS)
        polls += 1
        try:
            status, body = _post_token(
                base_url,
                {
                    "grant_type": DEVICE_GRANT_TYPE,
                    "device_code": challenge.device_code,
                    "client_id": client_id,
                },
            )
        except CliError as exc:
            if exc.code != "network_error":
                raise
            # One dropped connection must not lose a code the person may have approved.
            last_transport_error = exc
            _log_device_poll(profile, polls, None, "transport_error", exc.details)
            continue
        last_transport_error = None
        outcome = str(body.get("error") or ("approved" if status == 200 else status))
        _log_device_poll(profile, polls, status, outcome, {})
        step = read_poll(status, body, interval, profile)
        if isinstance(step, TokenGrant):
            return session_from_grant(step, client_id)
        interval = step
    if last_transport_error is not None:
        # The last poll before the deadline never reached the server: say so, not "expired".
        raise last_transport_error
    raise device_login_expired_error(profile)


def _log_device_poll(
    profile: str | None,
    poll: int,
    status: int | None,
    outcome: str,
    details: dict[str, object],
) -> None:
    """One ``oauth.device_poll`` run-log record per token poll. No code or token is logged.

    Args:
        profile: The profile being signed in.
        poll: The 1-based poll number.
        status: The HTTP status, or None when the request never got an answer.
        outcome: ``approved``, an RFC 8628 error name, ``transport_error`` or the status.
        details: For a transport error, its ``endpoint`` and ``exception_type``.
    """
    _LOG.info(
        "oauth.device_poll %s poll=%d status=%s outcome=%s",
        profile,
        poll,
        status,
        outcome,
        extra={
            "mammoth": {
                "event": "oauth.device_poll",
                "profile": profile,
                "poll": poll,
                "http_status": status,
                "outcome": outcome,
                **{k: v for k, v in details.items() if k in ("endpoint", "exception_type")},
            }
        },
    )


# --- username and password (RFC 6749 section 4.3) --------------------------------------


def password_login(
    base_url: str,
    *,
    client_id: str,
    username: str,
    password: str,
    workspace_id: int | None = None,
    profile: str | None = None,
) -> OAuthSession:
    """Sign in with a username and password and return the resulting session.

    This is the resource-owner password grant, for automation with no browser. The password
    goes only into the request body; it is never logged, echoed or put in an error.

    Args:
        base_url: The server's base URL.
        client_id: The CLI's OAuth client id.
        username: The account's username.
        password: The account's password.
        workspace_id: The workspace to sign in to, for an account with several; sent as
            ``workspace_id`` when given.
        profile: The profile being signed in, for the error's recovery command.

    Returns:
        The refreshable session, stored exactly like a browser sign-in's.

    Raises:
        CliError: ``password_grant_not_allowed`` when the server or client does not allow the
            password grant; ``authentication_failed`` when the credentials are refused
            (the server's description is in the message);
            ``password_login_invalid_request`` when the request is incomplete or names no
            workspace of the account; ``oauth_login_failed`` for any other refusal.
    """
    form = {
        "grant_type": PASSWORD_GRANT_TYPE,
        "username": username,
        "password": password,
        "client_id": client_id,
    }
    if workspace_id is not None:
        form["workspace_id"] = str(workspace_id)
    status, body = _post_token(base_url, form)
    if status == 200:
        return session_from_grant(_parse_grant(body), client_id)
    error = str(body.get("error", ""))
    description = str(body.get("error_description") or "").strip()
    if error in ("unsupported_grant_type", "unauthorized_client") or status in (404, 405):
        raise CliError(
            code=CODE_PASSWORD_GRANT_REFUSED,
            message=(
                f"{base_url} does not allow the password grant for the CLI client "
                f"({error or f'HTTP {status}'})."
            ),
            exit_status=EXIT_AUTH,
            hint=(
                "Direct password sign-in is switched off for this server or client. Use "
                "'mammoth auth login --device' (approve on another device) or an API token "
                "('mammoth auth login --method token --input FILE')."
            ),
            details={"error": error or None, "http_status": status},
        )
    if error == "invalid_grant":
        raise CliError(
            code=CODE_AUTHENTICATION_FAILED,
            message=(
                f"{base_url} rejected the username or password"
                + (f": {description}" if description else ".")
            ),
            exit_status=EXIT_AUTH,
            hint=(
                "Check the username and password, and that --server-prefix matches the server "
                "the account is on. An account that needs a second factor or a single sign-on "
                "login cannot use a password grant; use --device instead."
            ),
            details={"username": username, "error": error},
        )
    if error == "invalid_request":
        raise CliError(
            code=CODE_PASSWORD_INVALID_REQUEST,
            message=description or f"{base_url} refused the password sign-in request.",
            exit_status=EXIT_USAGE,
            hint=(
                "Pass --workspace ID with one of the listed workspaces."
                if "workspace" in description.lower()
                else None
            ),
            details={"error": error, "workspace_id": workspace_id},
        )
    raise _login_failed(f"Mammoth refused the sign-in ({error or f'HTTP {status}'}).", profile)


# --- refresh under a file lock ----------------------------------------------------


@contextlib.contextmanager
def _file_lock(profile: str) -> Iterator[None]:
    """Hold an exclusive cross-process lock for one profile's refresh."""
    directory = config_dir()
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    path = directory / f".oauth-{profile}.lock"
    fd = os.open(path, os.O_RDWR | os.O_CREAT, 0o600)
    deadline = time.monotonic() + _LOCK_WAIT_SECONDS
    try:
        while not _try_lock(fd):
            if time.monotonic() >= deadline:
                raise CliError(
                    code="lock_timeout",
                    message="Another mammoth command is refreshing the login and did not finish.",
                    exit_status=EXIT_AUTH,
                    hint="Try the command again.",
                )
            time.sleep(_LOCK_POLL_SECONDS)
        try:
            yield
        finally:
            _unlock(fd)
    finally:
        os.close(fd)


def _try_lock(fd: int) -> bool:
    if os.name == "posix":
        import fcntl

        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return False
        return True
    import msvcrt

    try:
        msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)  # type: ignore[attr-defined]
    except OSError:
        return False
    return True


def _unlock(fd: int) -> None:
    if os.name == "posix":
        import fcntl

        fcntl.flock(fd, fcntl.LOCK_UN)
    else:
        import msvcrt

        msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)  # type: ignore[attr-defined]


def is_fresh(session: OAuthSession, now: float | None = None) -> bool:
    """True while the access token has more than the refresh margin left."""
    return session.expires_at - (now if now is not None else time.time()) > REFRESH_MARGIN_SECONDS


def _stored_session(profile: str, *, fresh: bool = False) -> OAuthSession:
    credential = credentials.load_credential(profile, fresh=fresh)
    if credential is None or credential.oauth is None:
        raise login_expired_error(profile)
    return credential.oauth


def _log_refresh(profile: str, session: OAuthSession, status: int | None, outcome: str) -> None:
    """One ``oauth.refresh`` run-log record; the family id is the refresh token's
    leading row id, never a secret. No token value is logged."""
    family = session.refresh.partition(".")[0]
    _LOG.info(
        "oauth.refresh %s outcome=%s status=%s",
        profile,
        outcome,
        status,
        extra={
            "mammoth": {
                "event": "oauth.refresh",
                "profile": profile,
                "family_id": int(family) if family.isdecimal() else None,
                "http_status": status,
                "outcome": outcome,
                "pid": os.getpid(),
            }
        },
    )


def refresh_session(profile: str, base_url: str) -> OAuthSession:
    """Return a session with a fresh access token, refreshing under the lock.

    Raises:
        CliError: ``login_expired`` when the server refuses the refresh token
            (expired, revoked, or already used).
    """
    with _file_lock(profile):
        # Another process may have refreshed while this one waited.
        session = _stored_session(profile, fresh=True)
        if is_fresh(session):
            _log_refresh(profile, session, None, "skipped_fresh")
            return session
        form = {
            "grant_type": "refresh_token",
            "refresh_token": session.refresh,
            "client_id": session.client_id,
        }
        try:
            status, body = _post_token(base_url, form)
        except CliError:
            # The server may have rotated the token before the answer was lost; it
            # honours the previous one for a short grace window, so retry at once.
            _log_refresh(profile, session, None, "network_retry")
            try:
                status, body = _post_token(base_url, form)
            except CliError:
                # The server may still have rotated the token; the log is the trail.
                _log_refresh(profile, session, None, "network_error")
                raise
        if status in (400, 401):
            _log_refresh(profile, session, status, "login_expired")
            raise login_expired_error(profile)
        if status != 200:
            _log_refresh(profile, session, status, "failed")
            raise _login_failed(f"Mammoth refused the refresh (HTTP {status}).", profile)
        renewed = session_from_grant(_parse_grant(body), session.client_id)
        credentials.replace_oauth_session(profile, renewed)
        _log_refresh(profile, session, status, "renewed")
        return renewed


def _description(body: dict[str, object]) -> str | None:
    """The token endpoint's ``error_description``, when it sent a non-empty one."""
    value = body.get("error_description")
    return value.strip() if isinstance(value, str) and value.strip() else None


def _switch_refused_error(workspace_id: int, body: dict[str, object]) -> CliError:
    """The error for a token endpoint that answered ``invalid_request`` to a switch."""
    return CliError(
        code=CODE_WORKSPACE_SWITCH_REFUSED,
        message=(
            _description(body) or f"The signed-in user is not a member of workspace {workspace_id}."
        ),
        exit_status=EXIT_USAGE,
        hint=(
            "A sign-in can switch only to a workspace its user belongs to, and a sign-in "
            "limited to projects cannot switch at all."
        ),
        details={"workspace_id": workspace_id},
    )


def _switch_failed(
    profile: str, session: OAuthSession, workspace_id: int, status: int, body: dict[str, object]
) -> CliError:
    """Map a non-200 answer to a workspace switch to a stable error, by its ``error`` field."""
    error = body.get("error")
    if error == "invalid_request":
        _log_refresh(profile, session, status, "switch_refused")
        return _switch_refused_error(workspace_id, body)
    if error == "unauthorized_client":
        _log_refresh(profile, session, status, "switch_unauthorized_client")
        return CliError(
            code=CODE_WORKSPACE_SWITCH_UNSUPPORTED,
            message=_description(body) or "This sign-in cannot switch workspace.",
            exit_status=EXIT_USAGE,
            hint=(
                "Only the first-party mammoth CLI sign-in can switch workspace. Sign in "
                "again for the other workspace instead."
            ),
        )
    if status in (400, 401):
        # invalid_grant, or an answer with no error field: the refresh token is gone.
        _log_refresh(profile, session, status, "login_expired")
        return login_expired_error(profile)
    _log_refresh(profile, session, status, "failed")
    return _login_failed(f"Mammoth refused the workspace switch (HTTP {status}).", profile)


def _switch_network_error(profile: str, workspace_id: int, cause: CliError) -> CliError:
    """The error for a workspace switch whose request got no answer.

    Args:
        profile: The profile whose login was used.
        workspace_id: The workspace the switch asked for.
        cause: The ``network_error`` raised by the token request.

    Returns:
        A retryable error saying the switch may or may not have happened.
    """
    return CliError(
        code="network_error",
        message=(
            f"Could not confirm the switch to workspace {workspace_id}: the request got no "
            "answer, so the switch may or may not have happened on the server."
        ),
        exit_status=cause.exit_status,
        hint=(
            f'The profile "{profile}" is unchanged and still valid. Run the command again; '
            "an extra login on the server is harmless."
        ),
        details=cause.details,
        retryable=True,
    )


def switch_workspace(
    profile: str,
    base_url: str,
    workspace_id: int,
    *,
    current_workspace_id: int,
    store: Callable[[OAuthSession], object],
) -> OAuthSession:
    """Sign the profile's user in to another workspace through the refresh grant.

    Sends the profile's refresh token with ``workspace_id`` to the token endpoint, under
    the profile's refresh lock. A server that supports it answers with a NEW login for
    that workspace and leaves the profile's own login (and its refresh token) as it was.
    The new login's session is handed to ``store`` while the lock is held; ``store`` is
    called only for a real switch, so the caller can tell a switch from a refresh.

    A server that does not support it ignores ``workspace_id`` and does an ordinary
    refresh, which ROTATES the profile's refresh token. That renewed session is stored
    back in the profile first, so the login is never lost, and then the call fails.
    Asking for the workspace the profile is already in is an ordinary refresh too: the
    renewed session is stored in the profile, ``store`` is not called, and it is returned.
    A refresh is told from a switch by the profile's workspace and, when the tokens carry
    one, by the login (session) id, which a rotation keeps and a new login does not.

    Args:
        profile: The profile whose login is used.
        base_url: The Mammoth API base URL of the profile's server.
        workspace_id: The workspace to switch to.
        current_workspace_id: The workspace the profile is in now.
        store: Where to put the new login's session when the switch happened (never
            called for a refresh).

    Returns:
        The session for ``workspace_id``: the new login's, or, when the profile was already
        in that workspace, the profile's renewed one (its ``workspace_id`` equals
        ``current_workspace_id``).

    Raises:
        CliError: ``login_expired`` for a refresh token the server no longer accepts;
            ``workspace_switch_refused`` when the user is not a member of the workspace or
            the sign-in is limited to projects; ``workspace_switch_unsupported`` when the
            client may not switch or the server is too old to; ``network_error`` when the
            request got no answer (not retried: the switch may have happened).
    """
    with _file_lock(profile):
        session = _stored_session(profile, fresh=True)
        form = {
            "grant_type": "refresh_token",
            "refresh_token": session.refresh,
            "client_id": session.client_id,
            "workspace_id": str(workspace_id),
        }
        try:
            status, body = _post_token(base_url, form)
        except CliError as exc:
            # No retry, unlike refresh_session: a switch does not rotate the profile's token,
            # so there is no grace window to lean on, and a second POST could open a second
            # login on the server if the first one got through.
            _log_refresh(profile, session, None, "network_error")
            raise _switch_network_error(profile, workspace_id, exc) from exc
        if status != 200:
            raise _switch_failed(profile, session, workspace_id, status, body)
        grant = _parse_grant(body)
        renewed = session_from_grant(grant, session.client_id)
        if grant.workspace_id != workspace_id:
            # An older server ignored workspace_id and rotated this profile's token.
            credentials.replace_oauth_session(profile, renewed)
            _log_refresh(profile, session, status, "switch_unsupported_renewed")
            raise CliError(
                code=CODE_WORKSPACE_SWITCH_UNSUPPORTED,
                message=(
                    "This Mammoth server cannot switch workspace yet: it renewed the "
                    f"sign-in in workspace {grant.workspace_id} instead."
                ),
                exit_status=EXIT_USAGE,
                hint=(
                    f'The profile "{profile}" is unchanged and still signed in. Sign in '
                    f"for workspace {workspace_id} with a separate profile instead."
                ),
                details={"workspace_id": workspace_id, "server_workspace_id": grant.workspace_id},
            )
        old_login = login_id_from_refresh_token(session.refresh)
        rotated = old_login is not None and old_login == login_id_from_refresh_token(
            renewed.refresh
        )
        if workspace_id == current_workspace_id or rotated:
            # Not a new login: the profile's own token rotated, so it must be kept.
            credentials.replace_oauth_session(profile, renewed)
            _log_refresh(profile, session, status, "switch_same_workspace")
            return renewed
        store(renewed)
        _log_refresh(profile, session, status, "switched")
        return renewed


class TokenSource:
    """Callable that returns the current access token, refreshing when due.

    Passed to the SDK as ``token_provider`` so every request carries a fresh
    token. The token is cached in memory; the stored session is read again
    only when the cached one nears expiry.
    """

    def __init__(self, profile: str, base_url: str, session: OAuthSession) -> None:
        self._profile = profile
        self._base_url = base_url
        self._session = session
        self._guard = threading.Lock()

    def __call__(self) -> str:
        with self._guard:
            if not is_fresh(self._session):
                self._session = refresh_session(self._profile, self._base_url)
            return self._session.access


def token_source(profile: str, base_url: str) -> TokenSource:
    """Build a :class:`TokenSource` for a stored session, refreshing it now if due.

    Raises:
        CliError: ``login_expired`` when the stored session cannot be refreshed.
    """
    source = TokenSource(profile, base_url, _stored_session(profile))
    source()
    return source


# --- logout -----------------------------------------------------------------------


def revoke_grant(base_url: str, session: OAuthSession) -> str | None:
    """Ask the server to drop this connection. Return a warning, or None on success."""
    from mammoth import oauth as sdk_oauth

    if session.grant_id is None:
        return "The server connection id is unknown, so it was not revoked on the server."
    try:
        status = sdk_oauth.revoke_grant(base_url, session.grant_id, session.access)
    except sdk_oauth.OAuthTransportError:
        return "Could not reach Mammoth to revoke the connection on the server."
    return revoke_status_note(status)


#: Said when the server no longer knows this sign-in (another login rotated it, or it was removed).
GRANT_ALREADY_ENDED = "This sign-in was already ended on the server; nothing to revoke."


def revoke_status_note(status: int) -> str | None:
    """Map a revoke response status to None (revoked), the already-ended note, or a warning."""
    if status in (200, 204):
        return None
    if status in (401, 404):
        return GRANT_ALREADY_ENDED
    return (
        f"Mammoth did not revoke the connection on the server (HTTP {status}). "
        "Remove it under Settings -> Connected apps."
    )


def signed_out_profiles(
    new_base_url: str,
    new_session: OAuthSession,
    others: dict[str, tuple[str, OAuthSession | None]],
) -> list[str]:
    """Return the other profiles on the same server that the new login signed out.

    A server that issues per-login tokens (``<connection>.<session>.<random>.<mac>``)
    gives each login its own session, so a new login does not replace another profile's
    tokens, even one of the same user (mammothsdk#444): the answer is empty. The server
    still keeps at most :data:`MAX_LOGINS_PER_CONNECTION` logins per connection and ends
    the least recently used one past that; :func:`logins_over_cap_note` warns about that
    case, since which login goes is the server's choice. Only an older server, whose
    three-part tokens carry no session, rotated the one token family every same-user
    profile shared, and that case is what this names.

    Args:
        new_base_url: The server the new login is for.
        new_session: The session the new login stored.
        others: Profile name to (base_url, session) for every other profile.

    Returns:
        The sorted names of profiles whose tokens the new login replaced.
    """
    if new_session.grant_id is None:
        return []
    if login_id_from_refresh_token(new_session.refresh) is not None:
        return []
    return sorted(
        name
        for name, (base_url, session) in others.items()
        if base_url == new_base_url
        and session is not None
        and session.grant_id == new_session.grant_id
    )
