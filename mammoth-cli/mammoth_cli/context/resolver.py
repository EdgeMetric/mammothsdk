"""Resolve authentication and project context for one command invocation.

Authentication requires a login. Credentials come from an explicit secure
input to the current command (a prompt or a permission-checked ``--input``
file), or from the selected or ``--profile`` profile's saved credentials.
For CI, an ``mm_...`` token in ``MAMMOTH_API_TOKEN`` (server prefix in
``MAMMOTH_SERVER_PREFIX``) is used instead of a profile. The API endpoint falls back to the ``app``
default when a profile supplies no server prefix. Project context resolves
separately: ``--project`` overrides the saved profile project id, which
overrides no project at all.
"""

from __future__ import annotations

import hashlib
import os
import sys
from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace

from mammoth_cli.context import credentials, profiles
from mammoth_cli.context.endpoint import resolve_base_url
from mammoth_cli.context.profiles import ProfileRecord
from mammoth_cli.errors.envelope import (
    CODE_INVALID_WORKSPACE_ID,
    CODE_WORKSPACE_MISMATCH,
    EMBEDDED_AUTH_HINT,
    EXIT_AUTH,
    EXIT_USAGE,
    CliError,
)
from mammoth_cli.runtime import embedded
from mammoth_cli.runtime.invocation import Invocation
from mammoth_cli.runtime.shared import AUTH_MEMO
from mammoth_cli.services.mapping import map_sdk_exception


@dataclass(frozen=True)
class ExplicitLogin:
    """Ad-hoc credentials supplied directly to :func:`resolve_auth`.

    Never populated from an ordinary CLI argument. Only from a secure prompt,
    stdin, or a permission-checked file the caller already validated.

    Attributes:
        api_key: The deprecated Mammoth API key (with ``api_secret``).
        api_secret: The deprecated Mammoth API secret.
        workspace_id: The workspace id. Required with the deprecated key +
            secret. With an ``api_token`` it is a hint that saves asking the
            server which workspace the token names; a wrong hint is caught on
            the first 401 or 403 (``workspace_mismatch``).
        server_prefix: A one-label server prefix, or None.
        api_token: The ``mm_...`` Bearer token, instead of a key + secret.
        headers: Extra request headers sent on every API call, after the
            credential headers so they override them. Set only by an
            embedding host that forwards its caller's session.
        base_url: The full API base url, instead of the one ``server_prefix``
            names. Set only by an embedding host that reaches the API at an
            address of its own (an in-cluster service, a loopback test server).
        api_root: The path the API is served under at ``base_url``; None for a
            server that mounts its routes at their own paths. Read only with
            ``base_url``.
    """

    api_key: str | None
    api_secret: str | None
    workspace_id: int | None = None
    server_prefix: str | None = None
    api_token: str | None = None
    headers: Mapping[str, str] | None = None
    base_url: str | None = None
    api_root: str | None = "/api/v2"


@dataclass(frozen=True)
class ResolvedAuth:
    """Fully resolved credentials and endpoint for one command invocation.

    Attributes:
        api_key: The deprecated Mammoth API key, or None with a token.
        api_secret: The deprecated Mammoth API secret, or None with a token.
        workspace_id: The Mammoth workspace id.
        base_url: The resolved API base url.
        api_token: The ``mm_...`` Bearer token, or None with a key + secret.
        headers: Extra request headers from an embedding host, or None.
        token_provider: Returns the current access token of a browser login
            (refreshing it when due); set instead of ``api_token``.
        api_root: The path the API is served under at ``base_url``.
        host_endpoint: The embedding host named ``base_url`` itself, so plain
            HTTP to a loopback address is allowed (the SDK refuses it elsewhere).
        bound_to: The profile (or ``MAMMOTH_API_TOKEN``) whose token acts in
            ``workspace_id`` only, or None when ``--workspace`` may move it (a key and
            secret, an explicit or embedded login).
        server_prefix: The server prefix of a ``bound_to`` sign-in (None: default).
    """

    api_key: str | None
    api_secret: str | None
    workspace_id: int
    base_url: str
    api_token: str | None = None
    headers: Mapping[str, str] | None = None
    token_provider: Callable[[], str] | None = None
    api_root: str | None = "/api/v2"
    host_endpoint: bool = False
    bound_to: str | None = None
    server_prefix: str | None = None


def not_authenticated_error(profile: str | None = None) -> CliError:
    """Build the stable error for a command with no available credentials."""
    if embedded.active():
        return CliError(
            code="not_authenticated",
            message="No Mammoth credentials are available for this command.",
            exit_status=EXIT_AUTH,
            hint=EMBEDDED_AUTH_HINT,
        )
    login = profiles.login_command(profile)
    return CliError(
        code="not_authenticated",
        message="No Mammoth credentials are available for this command.",
        exit_status=EXIT_AUTH,
        hint=(
            f"Log in first: run '{login}' "
            f"(or '{profiles.login_command(profile, ' --input creds.json')}')."
        ),
        recovery_commands=[login],
    )


def _require_positive_workspace(workspace_id: int, *, source: str) -> int:
    """Return ``workspace_id`` if positive, else raise ``invalid_workspace_id``.

    A single choke point so every credential source -- environment, explicit
    login, and a saved profile -- rejects a non-positive workspace id, rather
    than only the environment path.

    Args:
        workspace_id: The candidate workspace id.
        source: A short phrase naming where the id came from, for the message.
    """
    if workspace_id <= 0:
        raise CliError(
            code=CODE_INVALID_WORKSPACE_ID,
            message=f"The {source} workspace id must be a positive integer, got {workspace_id}.",
            exit_status=EXIT_USAGE,
        )
    return workspace_id


def resolve_token_workspace(base_url: str, api_token: str, timeout: float | None) -> int:
    """Learn which workspace a token belongs to from the server.

    Args:
        base_url: The resolved API base url.
        api_token: The ``mm_...`` token.
        timeout: Request timeout in seconds, or None for the SDK default.

    Raises:
        CliError: The mapped SDK failure (``authentication_failed`` for a
            rejected token).
    """
    from mammoth import DEFAULT_TIMEOUT
    from mammoth.client import resolve_token_workspace_id

    try:
        return resolve_token_workspace_id(base_url, api_token, timeout or DEFAULT_TIMEOUT)
    except Exception as exc:
        raise map_sdk_exception(exc) from exc


def _explicit_workspace(login: ExplicitLogin, base_url: str, timeout: float | None) -> int:
    """The workspace of an explicit login: the key pair's given id, or the token's hint or own."""
    if login.api_token is None or login.workspace_id is not None:
        return _require_positive_workspace(login.workspace_id or 0, source="login")
    return resolve_token_workspace(base_url, login.api_token, timeout)


def _endpoint(server_prefix: str | None) -> str:
    """Resolve one endpoint from a server prefix (default ``app``)."""
    return resolve_base_url(server_prefix)


#: Environment variables a CI job sets instead of running ``mammoth auth login``.
API_TOKEN_ENV = "MAMMOTH_API_TOKEN"  # noqa: S105 -- the variable name, not a secret
SERVER_PREFIX_ENV = "MAMMOTH_SERVER_PREFIX"


def _env_token_login() -> ExplicitLogin | None:
    """The ``mm_...`` token in ``MAMMOTH_API_TOKEN`` as a login, or None when unset."""
    token = os.environ.get(API_TOKEN_ENV, "").strip()
    if not token:
        return None
    prefix = os.environ.get(SERVER_PREFIX_ENV, "").strip() or None
    return ExplicitLogin(api_key=None, api_secret=None, server_prefix=prefix, api_token=token)


def env_token_key() -> str | None:
    """A short digest that tells one ``MAMMOTH_API_TOKEN`` from another, never the token.

    Returns:
        The first 16 hex digits of the token's SHA-256, or None when the variable is unset.
    """
    login = _env_token_login()
    if login is None or login.api_token is None:
        return None
    return hashlib.sha256(login.api_token.encode()).hexdigest()[:16]


def env_token_in_use(invocation: Invocation) -> bool:
    """Whether this invocation would sign in with ``MAMMOTH_API_TOKEN``.

    Args:
        invocation: The command's resolved global options.

    Returns:
        True when the token is set and no explicit ``--profile`` outranks it.
    """
    explicit = invocation.profile is not None and not invocation.profile_is_default
    return not explicit and _env_token_login() is not None


def resolve_auth(
    invocation: Invocation,
    explicit_login: ExplicitLogin | None = None,
) -> ResolvedAuth:
    """Resolve credentials, workspace id, and base url for one invocation.

    Inside a ``mammoth run`` the answer is kept per profile (see
    :func:`mammoth_cli.runtime.shared.remembering_auth`): the keyring, the profile file
    and the environment token are read once for all the lines, not once per line. An
    explicit login and an embedded call are never kept. ``--workspace`` replaces the
    resolved workspace id after the memo, so one line's ``--workspace`` never reaches the next.
    """
    memo = AUTH_MEMO.get()
    if memo is None or explicit_login is not None or embedded.active():
        return _in_workspace(invocation, _resolve_auth(invocation, explicit_login))
    key = (invocation.profile, invocation.profile_is_default)
    if key not in memo:
        memo[key] = _resolve_auth(invocation, None)
    remembered: ResolvedAuth = memo[key]
    return _in_workspace(invocation, remembered)


def _in_workspace(invocation: Invocation, auth: ResolvedAuth) -> ResolvedAuth:
    """``auth`` in the ``--workspace`` of ``invocation``, when one was given.

    Args:
        invocation: The current command's resolved global options.
        auth: The credentials and endpoint resolved from the login or profile.

    Returns:
        ``auth`` with ``--workspace`` as its workspace id, or ``auth`` unchanged.

    Raises:
        CliError: ``invalid_workspace_id`` when ``--workspace`` is not positive.
    """
    if invocation.workspace is None:
        return auth
    workspace_id = _require_positive_workspace(invocation.workspace, source="--workspace")
    if auth.bound_to is not None and workspace_id != auth.workspace_id:
        raise _bound_workspace_error(workspace_id, auth)
    return replace(auth, workspace_id=workspace_id)


def _bound_workspace_error(workspace_id: int, auth: ResolvedAuth) -> CliError:
    """Refuse ``--workspace`` for a token issued for another workspace (mammothsdk#512, #513).

    The server either refuses the token there (``4RESO003``) or answers from the token's
    own workspace while the output says the other one, so nothing is sent.

    Args:
        workspace_id: The ``--workspace`` asked for.
        auth: The resolved sign-in, with ``bound_to`` set.

    Returns:
        A ``workspace_mismatch`` error naming the sign-in and how to act there.
    """
    hint, commands = profiles.other_workspace_hint(workspace_id, auth.server_prefix)
    return CliError(
        code=CODE_WORKSPACE_MISMATCH,
        message=(
            f"--workspace {workspace_id} cannot be used with {auth.bound_to}: its token acts "
            f"in workspace {auth.workspace_id} only."
        ),
        exit_status=EXIT_AUTH,
        hint=hint,
        details={
            "workspace_id": workspace_id,
            "token_workspace_id": auth.workspace_id,
            "signed_in_as": auth.bound_to,
        },
        recovery_commands=commands,
    )


def _resolve_auth(
    invocation: Invocation,
    explicit_login: ExplicitLogin | None = None,
) -> ResolvedAuth:
    """Resolve credentials, workspace id, and base url for one invocation.

    Credentials come from an explicit login (a secure prompt or ``--input``
    document handed to :func:`resolve_auth` by ``auth login``, or the login of
    the current embedded call, :mod:`mammoth_cli.runtime.embedded`), otherwise from
    the selected or ``--profile`` saved profile. A ``MAMMOTH_API_TOKEN`` (and optional
    ``MAMMOTH_SERVER_PREFIX``) in the environment outranks the selected profile, for CI,
    but never an explicit ``--profile``; using it prints one stderr line.

    Args:
        invocation: The current command's resolved global options.
        explicit_login: Ad-hoc credentials that outrank the saved profile.

    Returns:
        A :class:`ResolvedAuth` with the credentials and endpoint to use.

    Raises:
        CliError: ``not_authenticated`` when no source supplies credentials;
            ``invalid_workspace_id`` when the resolved workspace id is not a
            positive integer; endpoint errors from :func:`resolve_base_url`.
    """
    if explicit_login is None and (call := embedded.current()) is not None:
        explicit_login = call.login
    from_env = False
    if explicit_login is None and (invocation.profile is None or invocation.profile_is_default):
        # An explicit ``--profile`` outranks the ambient environment token.
        explicit_login = _env_token_login()
        from_env = explicit_login is not None
    if explicit_login is not None:
        host_endpoint = explicit_login.base_url is not None
        base_url = explicit_login.base_url or _endpoint(explicit_login.server_prefix)
        if from_env:
            print(f"Using {API_TOKEN_ENV} for {base_url}", file=sys.stderr)
        return ResolvedAuth(
            api_key=explicit_login.api_key,
            api_secret=explicit_login.api_secret,
            workspace_id=_explicit_workspace(explicit_login, base_url, invocation.timeout),
            base_url=base_url,
            api_token=explicit_login.api_token,
            headers=explicit_login.headers,
            api_root=explicit_login.api_root if host_endpoint else "/api/v2",
            host_endpoint=host_endpoint,
            bound_to=API_TOKEN_ENV if from_env else None,
            server_prefix=explicit_login.server_prefix,
        )

    profile_name = invocation.profile or profiles.get_selected()
    record = profiles.get_profile(profile_name)
    if record is not None:
        credential = credentials.load_credential(profile_name)
        if credential is not None:
            base_url = _endpoint(record.server_prefix)
            if credential.oauth is not None:
                # Imported here: only a browser-signed-in profile refreshes a token.
                from mammoth_cli.context import oauth

                return ResolvedAuth(
                    None,
                    None,
                    _require_positive_workspace(record.workspace_id, source="profile"),
                    base_url,
                    token_provider=oauth.token_source(profile_name, base_url),
                    bound_to=f"profile {profile_name}",
                    server_prefix=record.server_prefix,
                )
            return ResolvedAuth(
                credential.api_key,
                credential.api_secret,
                _require_positive_workspace(record.workspace_id, source="profile"),
                base_url,
                api_token=credential.api_token,
                bound_to=f"profile {profile_name}" if credential.api_token else None,
                server_prefix=record.server_prefix,
            )

    raise not_authenticated_error(profile_name)


def resolve_project(invocation: Invocation, profile: ProfileRecord | None) -> int | None:
    """Resolve the active project id for one invocation.

    Args:
        invocation: The current command's resolved global options.
        profile: The relevant profile record, or None.

    Returns:
        ``--project`` when given, else the profile's saved project id, else
        None. The caller decides whether a missing project id is fatal.
    """
    if invocation.project is not None:
        return invocation.project
    if profile is None:
        return None
    if invocation.workspace is not None and invocation.workspace != profile.workspace_id:
        # The saved project is in the profile's workspace, not the one asked for.
        return None
    return profile.project_id
