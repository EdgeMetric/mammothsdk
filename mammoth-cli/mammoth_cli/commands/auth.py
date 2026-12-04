"""Bespoke `auth` command family: login, status, logout, switch.

Two ways in. A browser sign-in (OAuth, PKCE) stores a refreshable ``mm_`` access
token; pasting an API token (``mm_...``, sent as ``Authorization: Bearer``)
stores that token. Either way the token names its own workspace, which login
learns from the server, and there is an optional server prefix (default
``app``). There is no environment credential path. These commands never accept
a secret as an ordinary command-line value: it comes from the browser, a hidden
TTY prompt, or a permission-checked JSON/YAML login document read through
``--input``.
"""

from __future__ import annotations

import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

import typer
from pydantic import ValidationError

from mammoth_cli.context import credentials, oauth, profiles, resolver
from mammoth_cli.context.endpoint import resolve_base_url
from mammoth_cli.context.resolver import ResolvedAuth, resolve_auth
from mammoth_cli.contracts.auth import LoginRequest
from mammoth_cli.errors.envelope import (
    CODE_AUTHENTICATION_FAILED,
    CODE_CONFIRMATION_DECLINED,
    CODE_CONFIRMATION_REQUIRED,
    CODE_INVALID_ARGUMENT,
    CODE_INVALID_WORKSPACE_ID,
    EXIT_AUTH,
    EXIT_USAGE,
    CliError,
)
from mammoth_cli.output.policy import MACHINE_OUTPUTS
from mammoth_cli.runtime import executor, labels
from mammoth_cli.runtime import options as go
from mammoth_cli.runtime.etag_store import forget_etags
from mammoth_cli.runtime.input_loader import load_input_document
from mammoth_cli.runtime.invocation import Invocation
from mammoth_cli.runtime.token_scope import forget_pins, pin_names, pinned_projects, pins_label
from mammoth_cli.runtime.view_dataset_cache import forget_view_datasets
from mammoth_cli.services import factory as service_factory
from mammoth_cli.services.secret_files import read_secret_file, refuse_shared_file

_STORAGE_MODES = ("auto", "keyring", "file")


def _forget_credential_caches() -> None:
    """Drop what was kept per credential: a sign-in or sign-out may change what it reaches."""
    forget_pins()
    forget_view_datasets()
    forget_etags()


def _preflight_login_input(path_or_dash: str | None) -> None:
    """Check a credential file before any specialized parser reads it."""
    if path_or_dash is None or path_or_dash == "-" or path_or_dash.lstrip().startswith("{"):
        return
    path = Path(path_or_dash)
    if not path.exists():
        raise CliError(
            code="input_file_not_found",
            message=f"'{path}' does not exist.",
            exit_status=EXIT_USAGE,
        )
    refuse_shared_file(path)


def _load_login_document(path_or_dash: str, input_format: str | None) -> dict[str, Any]:
    """Read and parse the `auth login --input` document.

    Args:
        path_or_dash: A file path, or ``"-"`` for stdin.
        input_format: ``"json"`` or ``"yaml"``; required for stdin, otherwise
            detected from the file suffix when omitted.

    Returns:
        The parsed document as a plain dict.

    Raises:
        CliError: On a missing file, an insecure file, a missing
            ``--input-format`` for stdin, an unsupported format, or a
            document that does not parse to an object.
    """
    _preflight_login_input(path_or_dash)
    loaded = load_input_document(path_or_dash, input_format)
    # ``load_input_document`` already enforces a mapping top-level shape.  Keep
    # this assertion as a typed seam for the bespoke LoginRequest validator.
    assert loaded is not None
    return loaded


def _validate_login_document(document: dict[str, Any]) -> LoginRequest:
    """Validate a raw login document against :class:`LoginRequest`.

    Args:
        document: The parsed document.

    Returns:
        The validated :class:`LoginRequest`.

    Raises:
        CliError: ``invalid_login_document`` with sanitized (secret-free)
            field errors.
    """
    try:
        return LoginRequest.model_validate(document)
    except ValidationError as exc:
        errors = [
            {"loc": ".".join(str(part) for part in error["loc"]), "type": error["type"]}
            for error in exc.errors()
        ]
        raise CliError(
            code="invalid_login_document",
            message="The login request document failed validation.",
            exit_status=EXIT_USAGE,
            hint=(
                'Expected {"api_token": "mm_..."} with an optional '
                '"server_prefix". API key + secret pairs are no longer accepted; create '
                "a token in Workspace settings -> API Tokens."
            ),
            details={"errors": errors},
        ) from exc


def _masked_receipt(value: str) -> str:
    """Describe a secret without revealing it: its length and last four characters."""
    if len(value) <= 4:
        return f"{len(value)} characters"
    return f"{len(value)} characters, ending in …{value[-4:]}"


def _ask(label: str, **options: Any) -> str:
    """Prompt once; a closed stdin (Ctrl-D, EOF) is a usage error, not a crash."""
    try:
        return str(typer.prompt(label, **options))
    except typer.Abort:
        raise _no_choice(label) from None


def _prompt_secret(label: str) -> str:
    """Prompt for one secret with hidden input, then confirm what was captured.

    A hidden prompt shows nothing while typing, so a paste that silently
    carried a newline or trailing space, or an empty return, used to surface
    only later as an opaque 401. Surrounding whitespace is stripped, an empty
    entry is rejected here, and a masked receipt (length and last four
    characters, never the value) is printed to stderr as feedback.
    """
    value = _ask(label, hide_input=True).strip()
    if not value:
        raise CliError(
            code="login_input_required",
            message=f"The {label} was empty.",
            exit_status=EXIT_USAGE,
            hint=f"Paste the {label} at the hidden prompt; nothing is echoed while you type.",
        )
    typer.echo(f"  {label}: {_masked_receipt(value)}", err=True)
    return str(value)


TOKEN_PREFIX = "mm_"  # noqa: S105 - a public prefix, not a credential
# A token is ``mm_`` + 43 url-safe characters. Its public id (``app_key``) is
# ``mm_`` + 16 hex characters and cannot authenticate: catch that paste early.
_APP_KEY_LENGTH = 19


def _check_token_shape(token: str) -> None:
    """Reject a value that cannot be an API token before any network call."""
    if not token.startswith(TOKEN_PREFIX):
        raise CliError(
            code="invalid_credentials",
            message="That is not a Mammoth API token (tokens start with mm_).",
            exit_status=EXIT_USAGE,
            hint=(
                "Create a token in Workspace settings -> API Tokens and paste the value "
                "shown once (mm_ followed by about 43 characters). API key + secret "
                "pairs are no longer accepted at login."
            ),
        )
    if len(token) <= _APP_KEY_LENGTH:
        raise CliError(
            code="invalid_credentials",
            message="That looks like the token's id (app key), not the token.",
            exit_status=EXIT_USAGE,
            hint=(
                "Use the token shown once when it was created (mm_ followed by about "
                "43 characters). If it is lost, create a new token in Workspace "
                "settings -> API Tokens."
            ),
        )


def _prompt_blockers(invocation: Invocation) -> list[str]:
    """Reasons this invocation cannot interactively prompt, in report order.

    Mirrors the ``can_prompt`` rule used by
    :func:`mammoth_cli.runtime.confirm.enforce_confirmation` — a real TTY,
    without ``--no-input`` and not a machine output format. A genuine
    interactive terminal is ground truth for "a human is present," so it
    intentionally does NOT consult the ``CI``/``TERM=dumb`` heuristic: those
    only proxy for the absence of a human, which a real TTY disproves. Returns
    an empty list when prompting is possible.
    """
    reasons: list[str] = []
    if not sys.stdin.isatty():
        reasons.append("stdin is not an interactive terminal")
    if invocation.no_input:
        reasons.append("--no-input is set")
    if invocation.output in MACHINE_OUTPUTS:
        reasons.append(f"--output {invocation.output} is a machine format")
    return reasons


def _verify_login(
    invocation: Invocation,
    *,
    base_url: str,
    api_token: str,
    names: dict[str, Any] | None = None,
    project_id: int | None = None,
    project_ids: tuple[int, ...] | None = None,
) -> int:
    """Learn the token's workspace from the server and run the connection check.

    Nothing is saved here; a failure leaves existing profile state unchanged.

    Returns:
        The workspace id the server reports for the token.

    Raises:
        CliError: ``authentication_failed`` (with the endpoint and a masked
            receipt of the token) when the server rejects it; any other mapped
            transport error as is.
    """
    try:
        workspace_id = resolver.resolve_token_workspace(base_url, api_token, invocation.timeout)
        service = service_factory.build_service(
            ResolvedAuth(
                api_key=None,
                api_secret=None,
                workspace_id=workspace_id,
                base_url=base_url,
                api_token=api_token,
            ),
            timeout=invocation.timeout,
        )
        try:
            service.check_connection()
            if names is not None:
                # Best effort: a name is a courtesy and never fails the login.
                names["workspace"] = labels.workspace_name(service, workspace_id)
                if project_id is not None:
                    names["project"] = labels.project_name(service, project_id)
                if project_ids is not None:
                    names["projects"] = pin_names(service, project_ids)
        finally:
            service.close()
    except CliError as exc:
        if exc.code == CODE_AUTHENTICATION_FAILED:
            # Say exactly what was tried, without the secret: the endpoint and
            # a masked receipt of the token. Credentials are per environment,
            # and a release token typed at a production login is the common
            # cause of an otherwise opaque 401.
            exc.details = {
                **exc.details,
                "endpoint_base_url": base_url,
                # A receipt only (length and last four characters). The output
                # layer redacts any key that looks like a credential, so this
                # is named for what it is: a description, not the value.
                "credential_receipt": {"type": "api token", "shape": _masked_receipt(api_token)},
            }
            exc.hint = (
                f"{base_url} rejected this token. Credentials are per environment: "
                "a token issued on one Mammoth server does not authenticate on "
                "another. Check the token and that --server-prefix matches where "
                "it was issued."
            )
        raise
    return workspace_id


_LOGIN_METHODS = ("oauth", "device", "token", "password")


def _choose_method(
    method: str | None, invocation: Invocation, *, server_prefix: str | None, blockers: list[str]
) -> str:
    """Pick ``oauth``, ``device``, ``password`` or ``token``: explicit, implied, or asked.

    A server with no CLI OAuth client, a non-interactive run, and ``--input``
    all keep the token login that existed before browser sign-in.
    """
    if method is not None:
        if method not in _LOGIN_METHODS:
            raise CliError(
                code="invalid_login_method",
                message=f"'{method}' is not a valid --method value.",
                exit_status=EXIT_USAGE,
                hint=f"Use one of: {', '.join(_LOGIN_METHODS)}.",
            )
        if method != "token" and invocation.input_file is not None:
            raise CliError(
                code="invalid_argument_combination",
                message=f"--input is for token logins; it cannot be used with --method {method}.",
                exit_status=EXIT_USAGE,
            )
        return method
    if invocation.input_file is not None or blockers:
        return "token"
    typer.echo("How do you want to sign in?", err=True)
    typer.echo("  1) Browser (OAuth)      recommended", err=True)
    typer.echo("  2) Device code          no browser on this machine", err=True)
    typer.echo("  3) Paste an API token   for CI and scripts", err=True)
    if sys.stdin.isatty():
        return _choose_by_keypress()
    # No default: an empty line is asked again, so Enter never picks a method.
    choice = _ask("Choose").strip()
    if choice not in _METHOD_KEYS:
        raise _bad_choice(choice)
    return _METHOD_KEYS[choice]


_METHOD_KEYS = {"1": "oauth", "2": "device", "3": "token"}
_METHOD_LABELS = {"1": "Browser (OAuth)", "2": "Device code", "3": "API token"}


def _bad_choice(choice: str) -> CliError:
    return CliError(
        code="invalid_login_method",
        message=f"'{choice}' is not a valid choice; choose 1, 2 or 3.",
        exit_status=EXIT_USAGE,
        hint="Enter 1 for the browser, 2 for a device code or 3 to paste an API token.",
    )


def _choose_by_keypress() -> str:
    """Read one key on a terminal: 1, 2 or 3 selects at once.

    Enter picks nothing: it and any other key ask again, up to three times, then
    error naming the last key. Ctrl-C and Ctrl-D are a usage error, or an invalid
    choice when a wrong key came first.
    """
    key = ""
    for _attempt in range(3):
        typer.echo("Choose: ", nl=False, err=True)
        try:
            key = typer.getchar()
        except (KeyboardInterrupt, EOFError):
            typer.echo("", err=True)
            raise (_bad_choice(key) if key.strip() else _no_choice()) from None
        if key in _METHOD_KEYS:
            typer.echo(f"{key} {_METHOD_LABELS[key]}", err=True)
            return _METHOD_KEYS[key]
        typer.echo("", err=True)
        typer.echo("Enter 1, 2 or 3.", err=True)
    raise _bad_choice(key)


def _no_choice(label: str = "choice") -> CliError:
    return CliError(
        code="login_input_required",
        message=f"No {label} was entered.",
        exit_status=EXIT_USAGE,
        hint=(
            "Pass --device (a code approved on another device), --method oauth --no-browser "
            "(a sign-in URL), or --input FILE for a non-interactive login."
        ),
        recovery_commands=["mammoth auth login --device"],
    )


def _iso(epoch: int) -> str:
    return datetime.fromtimestamp(epoch, UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


#: What ``expires_at`` is. Users read it as the login expiring; it is only the short-lived
#: access token, which the CLI renews from the refresh token on its own.
EXPIRY_NOTE = (
    "expires_at is when the short-lived access token ends, not when the login does: "
    "the token refreshes automatically. Only a revoked or expired refresh token needs "
    "a new 'mammoth auth login'."
)


def _expiry_fields(epoch: int) -> dict[str, Any]:
    """``expires_at`` kept for compatibility, with the clearer names beside it."""
    stamp = _iso(epoch)
    return {
        "expires_at": stamp,
        "access_token_expires_at": stamp,
        "refreshes_automatically": True,
        "expires_at_note": EXPIRY_NOTE,
    }


def _login_server_prefix(profile_name: str, server_prefix: str | None) -> str | None:
    """An explicit --server-prefix wins, else the profile's stored prefix, else None."""
    profiles.validate_profile_name(profile_name)
    if server_prefix is not None:
        return server_prefix
    existing = profiles.get_profile(profile_name)
    return existing.server_prefix if existing is not None else None


def _warn_signed_out_profiles(
    profile_name: str, base_url: str, session: credentials.OAuthSession
) -> None:
    """Warn about other profiles whose session this login just replaced on the server.

    A profile with an unsupported legacy server setting is named in a warning instead of
    checked, so that profile cannot turn a login that has landed into an error. Another
    profile's invalid server prefix still raises ``invalid_server_prefix``.

    Args:
        profile_name: The profile that was just signed in; not warned about.
        base_url: The server the login is on.
        session: The new login's session.
    """
    others: dict[str, tuple[str, credentials.OAuthSession | None]] = {}
    unreadable: list[str] = []
    for name in profiles.list_profile_names():
        if name == profile_name:
            continue
        try:
            record = profiles.get_profile(name)
        except CliError as exc:
            # The login has already landed; a legacy profile this CLI cannot read is
            # named instead of checked.
            if exc.code != "unsupported_profile_base_url":
                raise
            unreadable.append(name)
            continue
        credential = credentials.load_credential(name)
        if record is not None and credential is not None:
            others[name] = (resolve_base_url(record.server_prefix), credential.oauth)
    if unreadable:
        typer.echo(
            "Warning: Could not check whether these profiles were signed out, as their "
            f"server setting is no longer supported: {', '.join(unreadable)}. Run "
            "mammoth auth logout --profile NAME, then log in again, to fix them.",
            err=True,
        )
    crowded = oauth.logins_over_cap_note(base_url, session, others)
    if crowded:
        typer.echo(f"Warning: {crowded}", err=True)
    for name in oauth.signed_out_profiles(base_url, session, others):
        typer.echo(
            f'Warning: Profile "{name}" used the same Mammoth sign-in and is now signed out; '
            f"sign it in again or remove it with mammoth auth logout --profile {name}.",
            err=True,
        )


def _selection_before() -> str | None:
    """The profile selected before this login, or None when nothing is selected yet."""
    return profiles.get_selected() if profiles.has_selected_profile() else None


def _should_select(profile_name: str, select: bool, previous: str | None) -> bool:
    """Whether this login makes its profile the selected one (mammothsdk#350).

    Args:
        profile_name: The profile being signed in.
        select: Whether ``--select`` was passed.
        previous: The profile selected before the login (None when nothing was).

    Returns:
        True with ``--select``, when nothing is selected yet, or when the profile already is
        the selected one; False otherwise, so a login never moves another session's profile.
    """
    return select or previous is None or previous == profile_name


def _say_selection(profile_name: str, selected: bool, previous: str | None) -> None:
    """Tell the user whether this login changed the selected profile.

    Args:
        profile_name: The profile that was signed in.
        selected: Whether it was made the selected profile.
        previous: The profile selected before the login (None when nothing was).
    """
    if selected:
        if previous is not None and previous != profile_name:
            typer.echo(f'Active profile is now "{profile_name}" (was "{previous}").', err=True)
    else:
        typer.echo(
            f'Profile "{profile_name}" saved; the active profile stays "{previous}". '
            f"To switch, run: {_select_command(profile_name)}",
            err=True,
        )


def _select_command(profile_name: str) -> str:
    """The command that signs a profile in again and makes it the selected one."""
    return f"mammoth auth login --profile {profile_name} --select"


def _selection_fields(profile_name: str, selected: bool, previous: str | None) -> dict[str, Any]:
    """The login result fields that say which profile is active afterwards (mammothsdk#350).

    Args:
        profile_name: The profile that was signed in.
        selected: Whether it was made the selected profile.
        previous: The profile selected before the login (None when nothing was).

    Returns:
        ``selected`` and ``active_profile``; when the login did not select its profile, also a
        ``hint`` naming the command that does.
    """
    if selected:
        return {"selected": True, "active_profile": profile_name}
    return {
        "selected": False,
        "active_profile": previous,
        "hint": (
            f'Profile "{profile_name}" is saved but not active; "{previous}" stays active. '
            f"To switch, run: {_select_command(profile_name)}"
        ),
    }


def _read_login_password(password_stdin: bool, password_file: str | None) -> str:
    """Read the password for ``--method password`` from stdin or a file, never from argv.

    Args:
        password_stdin: Whether ``--password-stdin`` was passed.
        password_file: The ``--password-file`` path, or None.

    Returns:
        The password, without its trailing newline.

    Raises:
        CliError: When neither or both sources are given, the file is unreadable or readable by
            others, or the password is empty.
    """
    if password_stdin == (password_file is not None):
        raise CliError(
            code="login_input_required",
            message="--method password needs the password from --password-stdin or "
            "--password-file, and not both.",
            exit_status=EXIT_USAGE,
            hint=(
                "The password is never taken as a command-line value. Pipe it in: "
                "printf '%s' \"$PASSWORD\" | mammoth auth login --method password "
                "--username USER --password-stdin"
            ),
        )
    if password_file is not None:
        return read_secret_file(password_file, field="--password-file")
    password = sys.stdin.read().rstrip("\r\n")
    if not password:
        raise CliError(
            code="login_input_required",
            message="--password-stdin read no password: standard input was empty.",
            exit_status=EXIT_USAGE,
            hint="Pipe the password into the command, for example: printf '%s' \"$PW\" | ...",
        )
    return password


def _run_oauth_login(
    invocation: Invocation,
    *,
    server_prefix: str | None,
    storage: str,
    open_browser: bool,
    interactive: bool,
    device: bool = False,
    select: bool = False,
    password_login: tuple[str, str] | None = None,
    workspace_id: int | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Sign in through the browser, a device code or a password and persist the session.

    ``password_login`` is the ``(username, password)`` of a non-interactive password sign-in;
    ``workspace_id`` is sent with it to pick one of the account's workspaces.

    The credential store is settled before the sign-in code is shown, so a machine with no
    keyring falls back to the owner-only file with a notice instead of failing after the
    user approved (mammothsdk#303). The selected profile changes only as
    :func:`_should_select` allows (mammothsdk#350).
    """
    profile_name = invocation.profile or profiles.DEFAULT_PROFILE_NAME
    server_prefix = _login_server_prefix(profile_name, server_prefix)
    storage = credentials.resolve_login_storage(
        cast(credentials.StorageMode, storage), say=lambda line: typer.echo(line, err=True)
    )
    base_url = resolve_base_url(server_prefix)
    client_id = oauth.client_id_for(server_prefix)
    say = lambda line: typer.echo(line, err=True)  # noqa: E731
    if password_login is not None:
        session = oauth.password_login(
            base_url,
            client_id=client_id,
            username=password_login[0],
            password=password_login[1],
            workspace_id=workspace_id,
            profile=profile_name,
        )
    elif device:
        session = oauth.device_login(base_url, client_id=client_id, say=say, profile=profile_name)
    else:
        session = oauth.browser_login(
            base_url,
            client_id=client_id,
            open_browser=open_browser,
            say=say,
            profile=profile_name,
        )
    existing = profiles.get_profile(profile_name)
    pins = session.project_ids
    project_id: int | None
    if pins is not None and existing is not None and existing.project_id in pins:
        # A sign-in limited to several projects keeps the profile's project when it is
        # one of them; otherwise the profile moves to the lowest pinned project.
        project_id = existing.project_id
    elif session.project_id is not None:
        project_id = session.project_id
    else:
        project_id = existing.project_id if existing is not None else None
    # The server-verified workspace wins over the grant's own workspace_id.
    names: dict[str, Any] = {}
    workspace_id = _verify_login(
        invocation,
        base_url=base_url,
        api_token=session.access,
        names=names,
        project_id=project_id,
        project_ids=pins,
    )
    previous = _selection_before()
    selected = _should_select(profile_name, select, previous)
    profiles.save_profile(
        profiles.ProfileRecord(
            name=profile_name,
            workspace_id=workspace_id,
            server_prefix=server_prefix,
            project_id=project_id,
        ),
        select=selected,
    )
    _say_selection(profile_name, selected, previous)
    _forget_credential_caches()
    storage_used = credentials.store_credentials(
        profile_name,
        storage=storage,
        interactive=interactive,
        oauth=session,
    )
    _warn_signed_out_profiles(profile_name, base_url, session)
    where = labels.label("workspace", workspace_id, names.get("workspace"))
    if pins is not None:
        where += ", limited to " + pins_label(pins, names.get("projects"))
    elif project_id is not None:
        where += ", " + labels.label("project", project_id, names.get("project"))
    typer.echo(
        f"Signed in to {where}. Credential stored in {storage_used} "
        f'(profile "{profile_name}"). The token refreshes automatically.',
        err=True,
    )
    data: dict[str, Any] = {
        "profile": profile_name,
        "workspace_id": workspace_id,
        "base_url": base_url,
        "storage": storage_used,
        "credential": "oauth",
        **_selection_fields(profile_name, selected, previous),
        **_expiry_fields(session.expires_at),
    }
    if names.get("workspace"):
        data["workspace_name"] = names["workspace"]
    if project_id is not None and names.get("project"):
        data["project_name"] = names["project"]
    if pins is not None:
        data["project_ids"] = list(pins)
    return data, {"profile": profile_name, "workspace_id": workspace_id}


def _run_login(
    invocation: Invocation,
    *,
    server_prefix: str | None,
    storage: str,
    method: str | None = None,
    no_browser: bool = False,
    device: bool = False,
    select: bool = False,
    username: str | None = None,
    password_stdin: bool = False,
    password_file: str | None = None,
    workspace: int | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Validate, connection-check, and persist one `auth login` invocation."""
    wants_password = username is not None or password_stdin or password_file is not None
    if wants_password and method is None and not device:
        method = "password"
    if device:
        if method not in (None, "device"):
            raise CliError(
                code="invalid_argument_combination",
                message=f"--device cannot be used with --method {method}.",
                exit_status=EXIT_USAGE,
                hint="Use --device alone, or --method device.",
            )
        method = "device"
    if storage not in _STORAGE_MODES:
        raise CliError(
            code="invalid_storage_mode",
            message=f"'{storage}' is not a valid --storage value.",
            exit_status=EXIT_USAGE,
            hint=f"Use one of: {', '.join(_STORAGE_MODES)}.",
        )

    if server_prefix is not None:
        # A malformed prefix is the thing to fix first, ahead of how to sign in.
        resolve_base_url(server_prefix)

    blockers = _prompt_blockers(invocation)

    profile_name = invocation.profile or profiles.DEFAULT_PROFILE_NAME
    chosen = _choose_method(method, invocation, server_prefix=server_prefix, blockers=blockers)
    if workspace is not None and chosen != "password":
        raise CliError(
            code="invalid_argument_combination",
            message="--workspace is for --method password.",
            exit_status=EXIT_USAGE,
            hint="Add --method password, or drop it.",
        )
    if wants_password and chosen != "password":
        raise CliError(
            code="invalid_argument_combination",
            message="--username, --password-stdin and --password-file are for --method password.",
            exit_status=EXIT_USAGE,
            hint="Add --method password, or drop them.",
        )
    if chosen == "password":
        if not username:
            raise CliError(
                code="login_input_required",
                message="--method password needs --username.",
                exit_status=EXIT_USAGE,
                hint="Pass --username USER and pipe the password with --password-stdin.",
            )
        return _run_oauth_login(
            invocation,
            server_prefix=server_prefix,
            storage=storage,
            open_browser=False,
            interactive=False,
            select=select,
            password_login=(username, _read_login_password(password_stdin, password_file)),
            workspace_id=workspace,
        )
    if chosen in ("oauth", "device"):
        return _run_oauth_login(
            invocation,
            server_prefix=server_prefix,
            storage=storage,
            open_browser=not no_browser,
            interactive=not blockers,
            device=chosen == "device",
            select=select,
        )

    if invocation.input_file is not None:
        # The permission check is deliberately separate from parsing so a
        # secret-bearing file is rejected before any bytes are read.  The
        # shared loader then performs the one bounded source read and strict
        # JSON/YAML admission used by every other command.
        _preflight_login_input(invocation.input_file)
        document = load_input_document(invocation.input_file, invocation.input_format)
        assert document is not None
        request = _validate_login_document(document)
        api_token = request.api_token.strip()
        _check_token_shape(api_token)
        effective_prefix = _login_server_prefix(
            profile_name, server_prefix if server_prefix is not None else request.server_prefix
        )
    elif not blockers:
        # Two flows, nothing else: a terminal prompts for the token, and
        # non-interactive uses --input.
        api_token = _prompt_secret("API token")
        _check_token_shape(api_token)
        effective_prefix = _login_server_prefix(profile_name, server_prefix)
    else:
        raise CliError(
            code="login_input_required",
            message="Non-interactive login needs --device, --method oauth --no-browser or --input.",
            exit_status=EXIT_USAGE,
            hint=(
                "Interactive prompting is off because "
                + "; ".join(blockers)
                + ". Pass --device to get a link and code the user approves on any other device, "
                "or --method oauth --no-browser to get a sign-in URL, "
                "or --input FILE|- (with --input-format for stdin) with an API token, "
                "or run in an interactive terminal."
            ),
            recovery_commands=["mammoth auth login --device"],
        )

    resolved_base_url = resolve_base_url(effective_prefix)
    effective_workspace = _verify_login(invocation, base_url=resolved_base_url, api_token=api_token)

    existing = profiles.get_profile(profile_name)
    record = profiles.ProfileRecord(
        name=profile_name,
        workspace_id=effective_workspace,
        server_prefix=effective_prefix,
        project_id=existing.project_id if existing is not None else None,
    )
    # Persist the record and the selection pointer in one write, before the
    # secret goes to its store: a stored secret with no readable record is the
    # "credentials present / no profile" state that strands a later doctor run.
    previous = _selection_before()
    selected = _should_select(profile_name, select, previous)
    profiles.save_profile(record, select=selected)
    _say_selection(profile_name, selected, previous)
    _forget_credential_caches()
    storage_used = credentials.store_credentials(
        profile_name,
        storage=cast(credentials.StorageMode, storage),
        interactive=not blockers,
        api_token=api_token,
    )

    data = {
        "profile": profile_name,
        "workspace_id": effective_workspace,
        "base_url": resolved_base_url,
        "storage": storage_used,
        "credential": "token",
        **_selection_fields(profile_name, selected, previous),
    }
    return data, {"profile": profile_name, "workspace_id": effective_workspace}


def auth_login(
    output: str = go.output_option(),
    profile: str | None = go.profile_option(),
    project: int | None = go.project_option(),
    timeout: float | None = go.timeout_option(),
    job_timeout: float | None = go.job_timeout_option(),
    pipeline_timeout: float | None = go.pipeline_timeout_option(),
    color: str = go.color_option(),
    no_input: bool = go.no_input_option(),
    no_progress: bool = go.no_progress_option(),
    debug: bool = go.debug_option(),
    input_file: str | None = go.input_file_option(),
    input_format: str | None = go.input_format_option(),
    server_prefix: str | None = typer.Option(
        None, "--server-prefix", help="Server prefix (one DNS label). Default 'app'."
    ),
    storage: str = typer.Option(
        "auto", "--storage", help="Credential storage backend.", metavar="auto|keyring|file"
    ),
    method: str | None = typer.Option(
        None,
        "--method",
        help=(
            "How to sign in: a browser (oauth), a code typed on another device (device), "
            "a pasted API token (token) or a username and password read from stdin or a "
            "file (password)."
        ),
        metavar="oauth|device|token|password",
    ),
    no_browser: bool = typer.Option(
        False, "--no-browser", help="Print the sign-in URL instead of opening a browser."
    ),
    select: bool = typer.Option(
        False,
        "--select",
        help=(
            "Make this profile the active one. Without it, a login keeps the active profile "
            "unless none is selected yet."
        ),
    ),
    username: str | None = typer.Option(
        None,
        "--username",
        help="Username for --method password (a non-interactive sign-in for automation).",
    ),
    password_stdin: bool = typer.Option(
        False,
        "--password-stdin",
        help="Read the password for --method password from standard input.",
    ),
    password_file: str | None = typer.Option(
        None,
        "--password-file",
        help="Read the password for --method password from this owner-only file.",
    ),
    workspace: int | None = typer.Option(
        None,
        "--workspace",
        help=(
            "Workspace id for --method password, when the account belongs to several "
            "(sent as workspace_id)."
        ),
    ),
    device: bool = typer.Option(
        False,
        "--device",
        help=(
            "Sign in with a device code, for a machine with no browser: the CLI prints "
            "a short code and a URL, you approve on any other device, and the CLI "
            "polls until you do. Same as --method device."
        ),
    ),
) -> None:
    """Log in and store one profile's credentials.

    In a terminal, choose a browser sign-in (OAuth; the CLI keeps a token that
    refreshes itself), a device code (``--device``: for a machine with no
    browser, you type a short code on any other device) or paste an API token
    (mm_..., from Workspace settings -> API Tokens). The token names its
    workspace. For non-interactive use (agents, CI), pass ``--input FILE`` with
    {"api_token": ...} instead, or ``--method password --username U --password-stdin`` (the
    password is read from stdin or ``--password-file``, never from an argument).
    Performs a lightweight connection check before saving anything; a failed
    check leaves existing profile state unchanged.
    """
    invocation = go.make_invocation(
        "auth.login",
        output=output,
        profile=profile,
        project=project,
        timeout=timeout,
        job_timeout=job_timeout,
        pipeline_timeout=pipeline_timeout,
        color=color,
        no_input=no_input,
        no_progress=no_progress,
        debug=debug,
        input_file=input_file,
        input_format=input_format,
        input_preflight=_preflight_login_input,
    )

    def producer() -> tuple[Any, dict[str, Any]]:
        # Run the secret-safe preflight inside the shared executor boundary;
        # the specialized login loader then performs its one actual read.
        invocation.prepare_input()
        return _run_login(
            invocation,
            server_prefix=server_prefix,
            storage=storage,
            method=method,
            no_browser=no_browser,
            device=device,
            select=select,
            username=username,
            password_stdin=password_stdin,
            password_file=password_file,
            workspace=workspace,
        )

    executor.run(
        invocation.command_id,
        invocation.output,
        producer,
        agent_mode=invocation.no_input,
        invocation=invocation,
    )


def _run_status(invocation: Invocation, *, check: bool) -> tuple[dict[str, Any], dict[str, Any]]:
    """Report local (or, with `--check`, live) authentication state."""
    profile_name = invocation.profile or profiles.get_selected()
    record = profiles.get_profile(profile_name)
    credential = credentials.load_credential(profile_name)
    has_creds = credential is not None
    if invocation.profile and record is None and credential is None:
        # Naming a profile that was never saved is a mistake to report, not a signed-out state.
        raise CliError(
            code=CODE_AUTHENTICATION_FAILED,
            message=f"No profile named '{profile_name}' exists.",
            exit_status=EXIT_AUTH,
            hint=f"Sign in with 'mammoth auth login --profile {profile_name}'.",
            details={"profile": profile_name},
            recovery_commands=[f"mammoth auth login --profile {profile_name}"],
        )

    if record is not None:
        endpoint = resolve_base_url(record.server_prefix)
        workspace_id: int | None = record.workspace_id
        saved_project = record.project_id
    else:
        endpoint = resolve_base_url(None)
        workspace_id = None
        saved_project = None

    data: dict[str, Any] = {
        "profile": profile_name,
        "workspace_id": workspace_id,
        "project_id": saved_project,
        "endpoint": endpoint,
        "has_credentials": has_creds,
        "credential": credential.kind if credential is not None else None,
        "checked": False,
        "connected": None,
    }
    if credential is not None and credential.oauth is not None:
        data.update(_expiry_fields(credential.oauth.expires_at))
        data["client_id"] = credential.oauth.client_id
    if credential is not None and credential.kind == "key_secret":
        data["recommendation"] = (
            "This profile uses a legacy API key + secret. Create an API token in "
            "Workspace settings -> API Tokens and run 'mammoth auth login' again."
        )

    if check:
        auth = resolve_auth(invocation)
        service = service_factory.build_service(auth, timeout=invocation.timeout)
        try:
            service.check_connection()
            data["connected"] = True
            pins = pinned_projects(service, auth, profile=invocation.profile, refresh=True)
            data["token_project"] = pins[0] if pins is not None else None
            data["token_projects"] = list(pins) if pins is not None else None
            ws_name = labels.workspace_name(service, workspace_id) if workspace_id else None
            if ws_name:
                data["workspace_name"] = ws_name
            if saved_project is not None:
                saved_name = pin_names(service, (saved_project,)).get(saved_project)
                if saved_name:
                    data["project_name"] = saved_name
            pinned_names = pin_names(service, pins)
            if pins is not None and len(pins) == 1 and pinned_names.get(pins[0]):
                data["token_project_name"] = pinned_names[pins[0]]
            elif pins is not None and any(pinned_names.values()):
                data["token_project_names"] = [pinned_names.get(pin) for pin in pins]
        finally:
            service.close()
        data["checked"] = True

    return data, {"profile": profile_name, "workspace_id": workspace_id}


def auth_status(
    output: str = go.output_option(),
    profile: str | None = go.profile_option(),
    project: int | None = go.project_option(),
    timeout: float | None = go.timeout_option(),
    job_timeout: float | None = go.job_timeout_option(),
    pipeline_timeout: float | None = go.pipeline_timeout_option(),
    color: str = go.color_option(),
    no_input: bool = go.no_input_option(),
    no_progress: bool = go.no_progress_option(),
    debug: bool = go.debug_option(),
    input_file: str | None = go.input_file_option(),
    input_format: str | None = go.input_format_option(),
    check: bool = typer.Option(False, "--check", help="Perform a live connection check."),
) -> None:
    """Report local authentication state for one profile.

    Makes no network call unless `--check` is given. With `--check` it also reports
    `token_projects`: the project ids the token is limited to, or null when it is not
    limited, and `token_project`: the lowest of them.
    """
    invocation = go.make_invocation(
        "auth.status",
        output=output,
        profile=profile,
        project=project,
        timeout=timeout,
        job_timeout=job_timeout,
        pipeline_timeout=pipeline_timeout,
        color=color,
        no_input=no_input,
        no_progress=no_progress,
        debug=debug,
        input_file=input_file,
        input_format=input_format,
    )

    def producer() -> tuple[Any, dict[str, Any]]:
        return _run_status(invocation, check=check)

    executor.run(
        invocation.command_id,
        invocation.output,
        producer,
        agent_mode=invocation.no_input,
        invocation=invocation,
    )


def _revoke_oauth_connection(profile_name: str, warnings: list[str]) -> None:
    """Revoke a browser login's server-side connection; warn on failure, never raise.

    Logout must always clear local state, so every failure here (no record, an
    unreadable keyring, a refused or unreachable server) becomes a warning.
    """
    try:
        credential = credentials.load_credential(profile_name)
        record = profiles.get_profile(profile_name)
        if credential is None or credential.oauth is None or record is None:
            return
        base_url = resolve_base_url(record.server_prefix)
        session = credential.oauth
        if not oauth.is_fresh(session):
            session = oauth.refresh_session(profile_name, base_url)
        problem = oauth.revoke_grant(base_url, session)
    except CliError as exc:
        if exc.code == oauth.CODE_LOGIN_EXPIRED:
            problem = oauth.GRANT_ALREADY_ENDED
        else:
            problem = f"Could not revoke the connection on the server: {exc.message}"
    if problem == oauth.GRANT_ALREADY_ENDED:
        typer.echo(f"{problem} Local credentials are still removed.", err=True)
    elif problem is not None:
        warnings.append(problem)
        typer.echo(f"Warning: {problem} Local credentials are still removed.", err=True)


def _run_logout(
    invocation: Invocation, *, all_profiles: bool, yes: bool
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Remove one profile's (or every profile's) stored credentials."""
    if all_profiles and invocation.profile is not None:
        raise CliError(
            code="invalid_argument_combination",
            message="--all and --profile are mutually exclusive.",
            exit_status=EXIT_USAGE,
        )

    if not yes:
        blockers = _prompt_blockers(invocation)
        if blockers:
            raise CliError(
                code=CODE_CONFIRMATION_REQUIRED,
                message="auth logout requires --yes in non-interactive mode.",
                exit_status=EXIT_USAGE,
                hint=(
                    "Interactive confirmation is off because "
                    + "; ".join(blockers)
                    + ". Re-run with --yes, or run in an interactive terminal."
                ),
            )
        if not typer.confirm("Remove the stored credentials?", default=False):
            raise CliError(
                code=CODE_CONFIRMATION_DECLINED,
                message="Logout was not confirmed.",
                exit_status=EXIT_USAGE,
            )

    removed: list[str] = []
    warnings: list[str] = []
    if all_profiles:
        # Iterate raw profile names so an unparseable legacy profile (for
        # example one with an unsupported base_url) is still cleaned up rather
        # than blocking the very command meant to remove it.
        for name in profiles.list_profile_names():
            _revoke_oauth_connection(name, warnings)
            if credentials.delete_credentials(name):
                removed.append(name)
            profiles.delete_profile(name)
    else:
        profile_name = invocation.profile or profiles.get_selected()
        _revoke_oauth_connection(profile_name, warnings)
        if credentials.delete_credentials(profile_name):
            removed.append(profile_name)
        profiles.delete_profile(profile_name)

    _forget_credential_caches()
    data: dict[str, Any] = {"removed_profiles": sorted(removed), "all": all_profiles}
    if warnings:
        data["warnings"] = warnings
    return data, {}


def auth_logout(
    output: str = go.output_option(),
    profile: str | None = go.profile_option(),
    project: int | None = go.project_option(),
    timeout: float | None = go.timeout_option(),
    job_timeout: float | None = go.job_timeout_option(),
    pipeline_timeout: float | None = go.pipeline_timeout_option(),
    color: str = go.color_option(),
    no_input: bool = go.no_input_option(),
    no_progress: bool = go.no_progress_option(),
    debug: bool = go.debug_option(),
    input_file: str | None = go.input_file_option(),
    input_format: str | None = go.input_format_option(),
    all_profiles: bool = typer.Option(False, "--all", help="Remove every profile."),
    yes: bool = typer.Option(False, "--yes", help="Confirm the removal without a prompt."),
) -> None:
    """Remove one profile's (or every profile's) stored credentials.

    Idempotent: removing a profile that does not exist succeeds.
    """
    invocation = go.make_invocation(
        "auth.logout",
        output=output,
        profile=profile,
        project=project,
        timeout=timeout,
        job_timeout=job_timeout,
        pipeline_timeout=pipeline_timeout,
        color=color,
        no_input=no_input,
        no_progress=no_progress,
        debug=debug,
        input_file=input_file,
        input_format=input_format,
    )

    def producer() -> tuple[Any, dict[str, Any]]:
        return _run_logout(invocation, all_profiles=all_profiles, yes=yes)

    executor.run(
        invocation.command_id,
        invocation.output,
        producer,
        agent_mode=invocation.no_input,
        invocation=invocation,
    )


def _switch_target(
    invocation: Invocation,
) -> tuple[str, profiles.ProfileRecord, credentials.Credential]:
    """Load the profile ``auth switch`` acts on and its stored credential.

    Args:
        invocation: The invocation; its ``profile`` (else the selected profile) is used.

    Returns:
        The profile name, its record and its credential.

    Raises:
        CliError: ``authentication_failed`` when the profile does not exist or holds no
            credential.
    """
    profile_name = invocation.profile or profiles.get_selected()
    record = profiles.get_profile(profile_name)
    credential = credentials.load_credential(profile_name)
    if record is None or credential is None:
        login = profiles.login_command(profile_name)
        raise CliError(
            code=CODE_AUTHENTICATION_FAILED,
            message=f"Profile '{profile_name}' is not signed in.",
            exit_status=EXIT_AUTH,
            hint=f"Sign in with `{login}` first.",
            details={"profile": profile_name},
            recovery_commands=[login],
        )
    return profile_name, record, credential


def _already_in_workspace_error(profile_name: str, workspace_id: int, save_as: str) -> CliError:
    """The refusal of ``--save-as`` for a profile that is already in the workspace asked for."""
    return CliError(
        code=CODE_INVALID_ARGUMENT,
        message=(
            f"Profile '{profile_name}' is already in workspace {workspace_id}, so there is "
            f"nothing new to save as '{save_as}'."
        ),
        exit_status=EXIT_USAGE,
        hint="Omit --save-as, or pick another workspace.",
    )


def _run_switch(
    invocation: Invocation, *, workspace_id: int, save_as: str | None
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Move a browser sign-in to another workspace the same user belongs to.

    Without ``save_as`` the profile itself ends up in the new workspace. With it, the profile
    is left as it was and ``save_as`` is created for the new workspace (it must not exist yet),
    on the same server and with the same credential storage backend. A new login can make
    the server end another profile's login, so it warns as ``auth login`` does.

    Args:
        invocation: The invocation; its ``profile`` names the sign-in to switch.
        workspace_id: The workspace to switch to.
        save_as: The profile to write the new sign-in to, or None to switch the profile.

    Returns:
        The result data and the readback ids.

    Raises:
        CliError: ``invalid_workspace_id`` for a non-positive id; ``invalid_argument`` when
            ``save_as`` is the profile itself or an existing profile, or the profile is
            already in the workspace;
            ``workspace_switch_unsupported`` for an API-token profile (it is bound to its
            workspace) or a server that cannot switch; plus the errors of
            :func:`mammoth_cli.context.oauth.switch_workspace`.
    """
    if workspace_id <= 0:
        raise CliError(
            code=CODE_INVALID_WORKSPACE_ID,
            message="workspace_id must be a positive integer.",
            exit_status=EXIT_USAGE,
        )
    profile_name, record, credential = _switch_target(invocation)
    if save_as is not None:
        profiles.validate_profile_name(save_as)
        if save_as == profile_name:
            raise CliError(
                code=CODE_INVALID_ARGUMENT,
                message=f"--save-as names the profile being switched ('{profile_name}').",
                exit_status=EXIT_USAGE,
                hint="Omit --save-as to move the profile itself, or pick another name.",
            )
        if save_as in profiles.list_profile_names():
            raise CliError(
                code=CODE_INVALID_ARGUMENT,
                message=f"Profile '{save_as}' already exists; --save-as would replace it.",
                exit_status=EXIT_USAGE,
                hint=f"Pick another name, or `mammoth auth logout --profile {save_as}` first.",
                details={"profile": save_as},
            )
    base_url = resolve_base_url(record.server_prefix)
    if credential.oauth is None:
        hint, commands = profiles.other_workspace_hint(workspace_id, record.server_prefix)
        raise CliError(
            code=oauth.CODE_WORKSPACE_SWITCH_UNSUPPORTED,
            message=(
                f"Profile '{profile_name}' signs in with an API token, which is bound to "
                f"workspace {record.workspace_id}; it cannot switch."
            ),
            exit_status=EXIT_USAGE,
            hint=f"Log in again for workspace {workspace_id}. {hint}",
            details={"profile": profile_name, "workspace_id": workspace_id},
            recovery_commands=commands,
        )
    if workspace_id == record.workspace_id and save_as is not None:
        raise _already_in_workspace_error(profile_name, workspace_id, save_as)

    stored: list[credentials.OAuthSession] = []
    target = save_as or profile_name
    old_login = credential.oauth

    def store_new_login(new_login: credentials.OAuthSession) -> None:
        # The record goes first, as in `auth login`: a stored secret with no record
        # strands doctor. If storing the secret fails, even after the write landed,
        # the record and secret are put back as they were (both removed for --save-as,
        # whose name would otherwise refuse a rerun).
        profiles.save_profile(
            profiles.ProfileRecord(
                name=target,
                workspace_id=workspace_id,
                server_prefix=record.server_prefix,
                project_id=new_login.project_id,
            )
        )
        try:
            if save_as is None:
                credentials.replace_oauth_session(profile_name, new_login)
            else:
                credentials.store_credentials(
                    save_as, storage=credentials.stored_backend(profile_name), oauth=new_login
                )
        except BaseException as exc:
            try:  # Best effort; the switch never rotates the old login, so it still works.
                if save_as is None:
                    profiles.save_profile(record)
                    credentials.replace_oauth_session(profile_name, old_login)
                else:
                    profiles.delete_profile(save_as)
                    credentials.delete_credentials(save_as)
            except Exception as restore_error:
                raise exc from restore_error
            raise
        stored.append(new_login)

    oauth.switch_workspace(
        profile_name,
        base_url,
        workspace_id,
        current_workspace_id=record.workspace_id,
        store=store_new_login,
    )
    # No new login was stored: the server renewed the profile's own sign-in, which
    # switch_workspace has already saved back into the profile.
    already = not stored
    if already and record.workspace_id != workspace_id:
        profiles.save_profile(
            profiles.ProfileRecord(
                name=profile_name,
                workspace_id=workspace_id,
                server_prefix=record.server_prefix,
                project_id=record.project_id,
            )
        )
    _forget_credential_caches()
    if stored:
        _warn_signed_out_profiles(target, base_url, stored[0])
    if already and save_as is not None:
        raise _already_in_workspace_error(profile_name, workspace_id, save_as)
    data: dict[str, Any] = {
        "profile": target,
        "workspace_id": workspace_id,
        "base_url": base_url,
        "switched": not already,
    }
    if already:
        data["note"] = f"Profile '{profile_name}' was already in workspace {workspace_id}."
    elif save_as is not None:
        data["original_profile"] = profile_name
        data["original_workspace_id"] = record.workspace_id
        data["original_still_valid"] = True
        data["note"] = (
            f"Saved a new sign-in as '{save_as}' for workspace {workspace_id}. Profile "
            f"'{profile_name}' is unchanged and still signed in to workspace "
            f"{record.workspace_id}. Use it with: mammoth --profile {save_as} ..."
        )
    else:
        data["previous_workspace_id"] = record.workspace_id
        data["note"] = (
            f"Profile '{profile_name}' now acts in workspace {workspace_id} "
            f"(was {record.workspace_id})."
        )
    typer.echo(data["note"], err=True)
    return data, {"profile": target, "workspace_id": workspace_id}


def auth_switch(
    output: str = go.output_option(),
    profile: str | None = go.profile_option(),
    project: int | None = go.project_option(),
    timeout: float | None = go.timeout_option(),
    job_timeout: float | None = go.job_timeout_option(),
    pipeline_timeout: float | None = go.pipeline_timeout_option(),
    color: str = go.color_option(),
    no_input: bool = go.no_input_option(),
    no_progress: bool = go.no_progress_option(),
    debug: bool = go.debug_option(),
    input_file: str | None = go.input_file_option(),
    input_format: str | None = go.input_format_option(),
    workspace_id: int = typer.Argument(..., help="Workspace id to switch to."),
    save_as: str | None = typer.Option(
        None,
        "--save-as",
        help=(
            "Save the new sign-in as this profile (a name not in use) and leave the current "
            "profile as it is. Without it the current profile moves to the workspace."
        ),
    ),
) -> None:
    """Switch a browser sign-in to another workspace of the same user.

    Needs a profile signed in with a browser, device code or password (not a pasted API
    token, which is bound to its workspace) and a server that supports switching. With
    ``--save-as NAME`` the current profile keeps its login and workspace, and NAME (which must
    not exist yet) gets a new login for the other one.
    """
    invocation = go.make_invocation(
        "auth.switch",
        output=output,
        profile=profile,
        project=project,
        timeout=timeout,
        job_timeout=job_timeout,
        pipeline_timeout=pipeline_timeout,
        color=color,
        no_input=no_input,
        no_progress=no_progress,
        debug=debug,
        input_file=input_file,
        input_format=input_format,
    )

    def producer() -> tuple[Any, dict[str, Any]]:
        return _run_switch(invocation, workspace_id=workspace_id, save_as=save_as)

    executor.run(
        invocation.command_id,
        invocation.output,
        producer,
        agent_mode=invocation.no_input,
        invocation=invocation,
    )
