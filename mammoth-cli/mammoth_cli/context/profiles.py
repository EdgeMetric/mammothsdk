"""Non-secret profile store.

Stores named profiles (workspace id, optional one-label server prefix, active
project id) and profile-scoped settings (output mode, timeouts) in
``platformdirs.user_config_dir("mammoth-cli", "Mammoth")/profiles.toml``,
plus a top-level ``selected`` profile pointer. Secrets never live here; see
:mod:`mammoth_cli.context.credentials`. Writes are atomic (temp file plus
``os.replace``) and, on POSIX, the directory is mode ``0700`` and the file is
mode ``0600``.
"""

from __future__ import annotations

import os
import re
import shlex
import stat
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import platformdirs
import tomlkit
from tomlkit import TOMLDocument

from mammoth_cli.errors.envelope import EMBEDDED_NO_PROFILE_HINT, EXIT_USAGE, CliError
from mammoth_cli.runtime import embedded

PROFILE_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
DEFAULT_PROFILE_NAME = "default"
PROFILES_FILENAME = "profiles.toml"

# A canonical Mammoth endpoint, e.g. ``https://release.mammoth.io/api/v2``. A
# legacy profile that stored such a base url is migrated to its server prefix on
# load; any other stored base url is unsupported and rejected explicitly rather
# than silently dropped (which would redirect the profile to the app
# default). The trailing ``/api/v2`` and optional slash mirror
# :func:`mammoth_cli.context.endpoint.resolve_base_url`.
_CANONICAL_BASE_URL_RE = re.compile(
    r"^https://(?P<prefix>[A-Za-z0-9]([A-Za-z0-9-]{0,61}[A-Za-z0-9])?)\.mammoth\.io/api/v2/?$"
)


def _server_prefix_from_legacy_base_url(profile_name: str, base_url: str) -> str:
    """Migrate a legacy stored ``base_url`` to its server prefix, or reject it.

    Args:
        profile_name: The profile whose record carried the legacy base url.
        base_url: The stored legacy base url.

    Returns:
        The server prefix extracted from a canonical Mammoth url.

    Raises:
        CliError: ``unsupported_profile_base_url`` when ``base_url`` is not a
            canonical Mammoth endpoint and therefore cannot be represented by a
            server prefix.
    """
    match = _CANONICAL_BASE_URL_RE.match(base_url)
    if match is not None:
        return match.group("prefix")
    raise CliError(
        code="unsupported_profile_base_url",
        message=(
            f"Profile '{profile_name}' has an unsupported legacy base_url "
            f"'{base_url}'. The CLI now configures endpoints by server prefix only."
        ),
        exit_status=EXIT_USAGE,
        hint=(
            f"Edit {profiles_path()}: remove the profile's base_url and set a "
            "one-label server_prefix (for example server_prefix = 'app')."
        ),
    )


@dataclass(frozen=True)
class ProfileRecord:
    """One non-secret profile record.

    Attributes:
        name: The profile name.
        workspace_id: The token's workspace, as the server reported it at login.
        server_prefix: A one-label server prefix, or None (default ``app``).
        project_id: The active project id, or None.
    """

    name: str
    workspace_id: int
    server_prefix: str | None = None
    project_id: int | None = None


def validate_profile_name(name: str) -> None:
    """Validate a profile name against the reviewed naming rule.

    Args:
        name: The candidate profile name.

    Raises:
        CliError: ``invalid_profile_name`` when the name does not match
            ``[A-Za-z0-9][A-Za-z0-9._-]{0,63}``.
    """
    if not PROFILE_NAME_RE.match(name):
        raise CliError(
            code="invalid_profile_name",
            message=f"'{name}' is not a valid profile name.",
            exit_status=EXIT_USAGE,
            hint="Use letters, digits, '.', '_' or '-'; start with a letter or digit.",
        )


def config_dir() -> Path:
    """Return the platform-native configuration directory for the CLI."""
    return Path(platformdirs.user_config_dir("mammoth-cli", "Mammoth"))


def profiles_path() -> Path:
    """Return the path to the non-secret profiles file."""
    return config_dir() / PROFILES_FILENAME


def _ensure_config_dir() -> Path:
    directory = config_dir()
    directory.mkdir(parents=True, exist_ok=True)
    if os.name == "posix":
        os.chmod(directory, stat.S_IRWXU)
    return directory


def _load_document() -> TOMLDocument:
    path = profiles_path()
    if not path.exists():
        return tomlkit.document()
    return tomlkit.parse(path.read_text(encoding="utf-8"))


def _write_document(document: TOMLDocument) -> None:
    directory = _ensure_config_dir()
    fd, tmp_name = tempfile.mkstemp(dir=str(directory), prefix=".profiles-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(tomlkit.dumps(document))
        if os.name == "posix":
            os.chmod(tmp_name, stat.S_IRUSR | stat.S_IWUSR)
        os.replace(tmp_name, profiles_path())
    except BaseException:
        if os.path.exists(tmp_name):
            os.remove(tmp_name)
        raise


def _profiles_table(document: TOMLDocument) -> Any:
    return document.get("profiles")


def _parse_profile(name: str, value: Any) -> ProfileRecord:
    """Parse one raw profile table entry into a :class:`ProfileRecord`.

    Args:
        name: The profile name.
        value: The raw TOML table for that profile.

    Raises:
        CliError: ``unsupported_profile_base_url`` when the entry carries a
            legacy base_url that is not a canonical Mammoth endpoint.
    """
    server_prefix = value.get("server_prefix")
    legacy_base_url = value.get("base_url")
    if legacy_base_url is not None and server_prefix is None:
        # Migrate a legacy base_url to its server prefix, or reject it. This
        # must not be silently ignored: dropping it would redirect the
        # profile to the app default endpoint.
        server_prefix = _server_prefix_from_legacy_base_url(name, str(legacy_base_url))
    return ProfileRecord(
        name=name,
        workspace_id=int(value["workspace_id"]),
        server_prefix=server_prefix,
        project_id=value.get("project_id"),
    )


def load_profiles() -> dict[str, ProfileRecord]:
    """Load every stored profile.

    Returns:
        A mapping of profile name to :class:`ProfileRecord`.

    Raises:
        CliError: ``unsupported_profile_base_url`` if any profile carries an
            unsupported legacy base_url. Use :func:`get_profile` to load a
            single profile without being blocked by an unrelated invalid one.
    """
    document = _load_document()
    table = _profiles_table(document)
    if not table:
        return {}
    return {str(name): _parse_profile(str(name), value) for name, value in table.items()}


def list_profiles() -> list[ProfileRecord]:
    """Return every stored profile, sorted by name."""
    return sorted(load_profiles().values(), key=lambda record: record.name)


def list_profile_names() -> list[str]:
    """Return every stored profile name, sorted, without parsing records.

    Unlike :func:`list_profiles`, this reads only the profile table keys, so an
    unsupported legacy profile never raises. It exists for bulk maintenance
    commands (for example ``auth logout --all``) that must operate on every
    profile precisely including any that can no longer be parsed.
    """
    document = _load_document()
    table = _profiles_table(document)
    if not table:
        return []
    return sorted(str(name) for name in table.keys())


def get_profile(name: str) -> ProfileRecord | None:
    """Return one stored profile, or None if it does not exist.

    Only the requested profile is parsed, so an unrelated invalid profile (for
    example one with an unsupported legacy base_url) never blocks loading a
    different, valid profile. Requesting the invalid profile itself still fails.

    Args:
        name: The profile name.

    Raises:
        CliError: ``unsupported_profile_base_url`` if the requested profile
            carries an unsupported legacy base_url.
    """
    document = _load_document()
    table = _profiles_table(document)
    if not table or name not in table:
        return None
    return _parse_profile(name, table[name])


def save_profile(record: ProfileRecord, *, select: bool = False) -> None:
    """Create or replace one profile's non-secret record.

    Args:
        record: The complete profile record to store. Replaces any existing
            record with the same name.
        select: Also make this profile the selected one, in the same write.
            Login uses this so the record and the selection pointer can never
            be persisted separately: a pointer to a profile whose record is
            missing is exactly the state ``doctor`` reports as
            ``no profile``.

    Raises:
        CliError: ``invalid_profile_name`` for a malformed name.
        CliError: ``profile_write_failed`` if the record cannot be read back
            from the file just written.
    """
    validate_profile_name(record.name)
    document = _load_document()
    table = document.get("profiles")
    if table is None:
        table = tomlkit.table()
        document["profiles"] = table
    entry = tomlkit.table()
    entry["workspace_id"] = record.workspace_id
    if record.server_prefix is not None:
        entry["server_prefix"] = record.server_prefix
    if record.project_id is not None:
        entry["project_id"] = record.project_id
    table[record.name] = entry
    if select:
        document["selected"] = record.name
    _write_document(document)
    stored = get_profile(record.name)
    if stored is None or stored.workspace_id != record.workspace_id:
        raise CliError(
            code="profile_write_failed",
            message=f"Profile '{record.name}' was not persisted to {profiles_path()}.",
            exit_status=EXIT_USAGE,
            hint="Check that no other process rewrites the configuration directory, then retry.",
            details={"path": str(profiles_path())},
        )


def delete_profile(name: str) -> bool:
    """Delete one profile's non-secret record.

    If the deleted profile was selected, ``default`` becomes selected when it
    still exists; otherwise the selection is cleared. Deleting a profile that
    does not exist is an idempotent no-op.

    Args:
        name: The profile name.

    Returns:
        True if a record was removed, False if none existed.
    """
    document = _load_document()
    table = document.get("profiles")
    removed = False
    if table is not None and name in table:
        del table[name]
        removed = True
    settings_table = document.get("settings")
    if settings_table is not None and name in settings_table:
        del settings_table[name]
    selected = document.get("selected")
    if selected == name:
        if table is not None and DEFAULT_PROFILE_NAME in table:
            document["selected"] = DEFAULT_PROFILE_NAME
        elif "selected" in document:
            del document["selected"]
    _write_document(document)
    return removed


def login_command(profile: str | None, flags: str = "") -> str:
    """The ``mammoth auth login`` line that signs in ``profile``.

    A bare ``mammoth auth login`` signs in the default profile, so a recovery
    command for any other profile has to name it. The default profile (and an
    unknown one) keeps the bare form.
    """
    named = (
        f" --profile {shlex.quote(profile)}" if profile and profile != DEFAULT_PROFILE_NAME else ""
    )
    return f"mammoth auth login{named}{flags}"


def other_workspace_hint(workspace_id: int, server_prefix: str | None) -> tuple[str, list[str]]:
    """Say how to act in a workspace the current sign-in is not for.

    A token (an ``mm_`` token or a browser login) acts in the one workspace it was issued
    for, and a refresh keeps that workspace, so another workspace needs a profile signed
    in to it. The password login takes the workspace and needs no browser, so a script
    can sign in to several.

    Args:
        workspace_id: The workspace asked for.
        server_prefix: The server of the current sign-in (None: the default server);
            only profiles on that server are offered, as workspace ids repeat across
            servers.

    Returns:
        The hint, and the commands that act there: none when a saved profile on the same
        server is signed in to that workspace (it is named in the hint), else the
        password login that makes one.
    """
    server = server_prefix or "app"
    names = sorted(
        r.name
        for r in list_profiles()
        if r.workspace_id == workspace_id and (r.server_prefix or "app") == server
    )
    if names:
        flags = ", ".join(f"--profile {shlex.quote(name)}" for name in names)
        return (
            f"A token acts in its own workspace only. Signed in to workspace {workspace_id}"
            f": {flags}.",
            [],
        )
    profile = f"ws-{workspace_id}"
    on_server = f" --server-prefix {shlex.quote(server)}" if server != "app" else ""
    login = login_command(
        profile,
        f"{on_server} --method password --username USER --password-stdin "
        f"--workspace {workspace_id}",
    )
    return (
        f"A token acts in its own workspace only, and a refresh keeps it. Sign a profile "
        f"in to workspace {workspace_id} and pass --profile {profile}: printf '%s' "
        f'"$PASSWORD" | {login} (no browser; or {login_command(profile, on_server)} and '
        f"choose workspace {workspace_id}).",
        [login],
    )


def get_selected() -> str:
    """Return the currently selected profile name (default ``"default"``)."""
    document = _load_document()
    selected = document.get("selected")
    return str(selected) if selected else DEFAULT_PROFILE_NAME


def has_selected_profile() -> bool:
    """Whether a selected profile is recorded and still has a stored record.

    Login uses this to tell a first sign-in (nothing selected yet, so the new profile
    becomes the selected one) from a later one that must leave the selection alone
    (mammothsdk#350).

    Returns:
        True when ``selected`` names a profile that exists.
    """
    document = _load_document()
    selected = document.get("selected")
    table = document.get("profiles")
    return bool(selected) and table is not None and str(selected) in table


def set_selected(name: str) -> None:
    """Set the selected profile pointer.

    Args:
        name: The profile name to select.

    Raises:
        CliError: ``invalid_profile_name`` for a malformed name.
    """
    validate_profile_name(name)
    document = _load_document()
    table = document.get("profiles")
    if table is None or name not in table:
        raise CliError(
            code="profile_not_found",
            message=f"Profile '{name}' has no stored record, so it cannot be selected.",
            exit_status=EXIT_USAGE,
            hint=(
                EMBEDDED_NO_PROFILE_HINT
                if embedded.active()
                else f"Run 'mammoth auth login --profile {name}' to create it first."
            ),
        )
    document["selected"] = name
    _write_document(document)


def get_setting(name: str, key: str) -> str | None:
    """Return one profile-scoped setting value, or None if unset.

    Args:
        name: The profile name.
        key: The setting key (for example ``"output"`` or ``"timeout"``).
    """
    document = _load_document()
    settings_table = document.get("settings")
    if settings_table is None or name not in settings_table:
        return None
    value = settings_table[name].get(key)
    return str(value) if value is not None else None


def list_settings(name: str) -> dict[str, str]:
    """Return every setting stored for one profile.

    Args:
        name: The profile name.
    """
    document = _load_document()
    settings_table = document.get("settings")
    if settings_table is None or name not in settings_table:
        return {}
    return {str(key): str(value) for key, value in settings_table[name].items()}


def set_setting(name: str, key: str, value: str) -> None:
    """Set one profile-scoped setting value.

    Args:
        name: The profile name.
        key: The setting key.
        value: The value to store (always a string).

    Raises:
        CliError: ``invalid_profile_name`` for a malformed name.
    """
    validate_profile_name(name)
    document = _load_document()
    settings_table = document.get("settings")
    if settings_table is None:
        settings_table = tomlkit.table()
        document["settings"] = settings_table
    profile_settings = settings_table.get(name)
    if profile_settings is None:
        profile_settings = tomlkit.table()
        settings_table[name] = profile_settings
    profile_settings[key] = value
    _write_document(document)
