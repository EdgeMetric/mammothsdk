"""Authentication and project-context resolution precedence.

Authentication requires a login: credentials resolve from an explicit login
(handed in by ``auth login``) or from a saved profile. An environment
token (MAMMOTH_API_TOKEN) outranks both, for CI.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from mammoth_cli.context import credentials, profiles
from mammoth_cli.context.resolver import (
    ExplicitLogin,
    resolve_auth,
    resolve_project,
)
from mammoth_cli.errors.envelope import CliError
from mammoth_cli.runtime.invocation import Invocation
from mammoth_cli.runtime.shared import remembering_auth


def _invocation(**overrides: object) -> Invocation:
    fields: dict[str, object] = {"command_id": "auth.status"}
    fields.update(overrides)
    return Invocation(**fields)  # type: ignore[arg-type]


def test_resolve_auth_raises_when_no_profile(isolated_cli_config: Path) -> None:
    with pytest.raises(CliError) as excinfo:
        resolve_auth(_invocation())
    assert excinfo.value.code == "not_authenticated"
    assert excinfo.value.exit_status == 4


def test_resolve_auth_uses_profile_credentials(isolated_cli_config: Path) -> None:
    profiles.save_profile(
        profiles.ProfileRecord(name="default", workspace_id=4, server_prefix="release")
    )
    credentials.store_credentials("default", "profile-key", "profile-secret", storage="file")
    resolved = resolve_auth(_invocation())
    assert resolved.api_key == "profile-key"
    assert resolved.workspace_id == 4
    assert resolved.base_url == "https://release.mammoth.io/api/v2"


def test_resolve_auth_explicit_login_overrides_profile(isolated_cli_config: Path) -> None:
    profiles.save_profile(
        profiles.ProfileRecord(name="default", workspace_id=4, server_prefix="release")
    )
    credentials.store_credentials("default", "profile-key", "profile-secret", storage="file")
    explicit = ExplicitLogin(api_key="explicit-key", api_secret="explicit-secret", workspace_id=1)
    resolved = resolve_auth(_invocation(), explicit_login=explicit)
    assert resolved.api_key == "explicit-key"
    assert resolved.workspace_id == 1


def test_resolve_auth_uses_named_profile(isolated_cli_config: Path) -> None:
    """``--profile`` selects which saved profile authenticates."""
    profiles.save_profile(profiles.ProfileRecord(name="staging", workspace_id=7))
    credentials.store_credentials("staging", "k", "s", storage="file")
    resolved = resolve_auth(_invocation(profile="staging"))
    assert resolved.workspace_id == 7


def test_resolve_auth_profile_without_credentials_is_not_authenticated(
    isolated_cli_config: Path,
) -> None:
    """A profile record with no stored credentials cannot authenticate."""
    profiles.save_profile(profiles.ProfileRecord(name="default", workspace_id=4))
    with pytest.raises(CliError) as excinfo:
        resolve_auth(_invocation())
    assert excinfo.value.code == "not_authenticated"


def test_resolve_auth_rejects_non_positive_profile_workspace(isolated_cli_config: Path) -> None:
    """A saved profile with a non-positive workspace id is rejected centrally."""
    profiles.save_profile(
        profiles.ProfileRecord(name="default", workspace_id=0, server_prefix="release")
    )
    credentials.store_credentials("default", "k", "s", storage="file")
    with pytest.raises(CliError) as excinfo:
        resolve_auth(_invocation())
    assert excinfo.value.code == "invalid_workspace_id"


def test_resolve_auth_rejects_non_positive_explicit_workspace(isolated_cli_config: Path) -> None:
    """An explicit login with a non-positive workspace id is rejected centrally."""
    explicit = ExplicitLogin(api_key="k", api_secret="s", workspace_id=-1)
    with pytest.raises(CliError) as excinfo:
        resolve_auth(_invocation(), explicit_login=explicit)
    assert excinfo.value.code == "invalid_workspace_id"


def test_resolve_project_prefers_flag() -> None:
    record = profiles.ProfileRecord(name="default", workspace_id=1, project_id=7)
    assert resolve_project(_invocation(project=42), record) == 42


def test_resolve_project_falls_back_to_profile() -> None:
    record = profiles.ProfileRecord(name="default", workspace_id=1, project_id=7)
    assert resolve_project(_invocation(), record) == 7


def test_resolve_project_none_when_nothing_set() -> None:
    assert resolve_project(_invocation(), None) is None


def test_workspace_flag_overrides_the_profile_workspace(isolated_cli_config: Path) -> None:
    profiles.save_profile(
        profiles.ProfileRecord(name="default", workspace_id=4, server_prefix="release")
    )
    credentials.store_credentials("default", "profile-key", "profile-secret", storage="file")
    assert resolve_auth(_invocation(workspace=9)).workspace_id == 9
    assert resolve_auth(_invocation()).workspace_id == 4


def test_one_lines_workspace_does_not_reach_the_next(isolated_cli_config: Path) -> None:
    """Inside 'mammoth run' the auth is remembered per profile; --workspace is not."""
    profiles.save_profile(
        profiles.ProfileRecord(name="default", workspace_id=4, server_prefix="release")
    )
    credentials.store_credentials("default", "profile-key", "profile-secret", storage="file")
    with remembering_auth():
        assert resolve_auth(_invocation(workspace=9)).workspace_id == 9
        assert resolve_auth(_invocation()).workspace_id == 4


def test_workspace_flag_overrides_an_explicit_login() -> None:
    explicit = ExplicitLogin(api_key="k", api_secret="s", workspace_id=1)
    assert resolve_auth(_invocation(workspace=2), explicit_login=explicit).workspace_id == 2


def test_workspace_flag_must_be_positive(isolated_cli_config: Path) -> None:
    explicit = ExplicitLogin(api_key="k", api_secret="s", workspace_id=1)
    with pytest.raises(CliError) as excinfo:
        resolve_auth(_invocation(workspace=0), explicit_login=explicit)
    assert excinfo.value.code == "invalid_workspace_id"


def test_another_workspace_drops_the_saved_project() -> None:
    """The saved project belongs to the profile's workspace, not the one asked for."""
    record = profiles.ProfileRecord(name="default", workspace_id=1, project_id=7)
    assert resolve_project(_invocation(workspace=2), record) is None
    assert resolve_project(_invocation(workspace=1), record) == 7
    assert resolve_project(_invocation(workspace=2, project=5), record) == 5


def test_resolve_auth_uses_the_ci_token_from_the_environment(
    isolated_cli_config: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """A CI job with only MAMMOTH_API_TOKEN set authenticates without a saved login."""
    monkeypatch.setenv("MAMMOTH_API_TOKEN", "mm_ci_token")
    monkeypatch.setenv("MAMMOTH_SERVER_PREFIX", "release")
    monkeypatch.setattr("mammoth_cli.context.resolver.resolve_token_workspace", lambda *_a, **_k: 9)
    resolved = resolve_auth(_invocation())
    assert resolved.api_token == "mm_ci_token"
    err = capsys.readouterr().err
    assert "MAMMOTH_API_TOKEN" in err and "release.mammoth.io" in err and "mm_ci_token" not in err
    assert resolved.workspace_id == 9
    assert resolved.base_url == "https://release.mammoth.io/api/v2"


def test_resolve_auth_explicit_profile_beats_the_environment_token(
    isolated_cli_config: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """A token left exported in the shell must not override the profile the user typed."""
    profiles.save_profile(
        profiles.ProfileRecord(name="koyal", workspace_id=4, server_prefix="release")
    )
    credentials.store_credentials("koyal", "k", "s", storage="file")
    monkeypatch.setenv("MAMMOTH_API_TOKEN", "mm_ambient")
    resolved = resolve_auth(_invocation(profile="koyal"))
    assert (resolved.api_key, resolved.api_token, resolved.workspace_id) == ("k", None, 4)
    assert "MAMMOTH_API_TOKEN" not in capsys.readouterr().err


def test_not_authenticated_for_a_named_profile_logs_that_profile_in(
    isolated_cli_config: Path,
) -> None:
    with pytest.raises(CliError) as excinfo:
        resolve_auth(_invocation(profile="nope"))
    error = excinfo.value
    assert error.recovery_commands == ["mammoth auth login --profile nope"]
    assert "'mammoth auth login --profile nope'" in (error.hint or "")
    assert "--input creds.json" in (error.hint or "")


def test_not_authenticated_for_the_default_profile_keeps_the_bare_command(
    isolated_cli_config: Path,
) -> None:
    with pytest.raises(CliError) as excinfo:
        resolve_auth(_invocation())
    assert excinfo.value.recovery_commands == ["mammoth auth login"]
    assert excinfo.value.hint is not None
    assert "--profile" not in excinfo.value.hint


def test_the_profile_name_in_a_recovery_command_is_shell_quoted(
    isolated_cli_config: Path,
) -> None:
    with pytest.raises(CliError) as excinfo:
        resolve_auth(_invocation(profile="my work"))
    assert excinfo.value.recovery_commands == ["mammoth auth login --profile 'my work'"]


def _token_profile(name: str, workspace_id: int) -> None:
    profiles.save_profile(
        profiles.ProfileRecord(name=name, workspace_id=workspace_id, server_prefix="release")
    )
    credentials.store_credentials(name, api_token=f"mm_{name}", storage="file")


def test_a_token_profile_refuses_another_workspace(isolated_cli_config: Path) -> None:
    # mammothsdk#512/#513: the server refuses the token there, or answers from its own
    # workspace while the output names the other one.
    _token_profile("g2", 2)
    with pytest.raises(CliError) as excinfo:
        resolve_auth(_invocation(profile="g2", workspace=88))
    err = excinfo.value
    assert err.code == "workspace_mismatch"
    assert "profile g2" in err.message and "workspace 2 only" in err.message
    assert err.details["token_workspace_id"] == 2
    # The password login takes the workspace and needs no browser (#512's N workspaces);
    # the profile's server goes with it.
    assert err.recovery_commands == [
        "mammoth auth login --profile ws-88 --server-prefix release --method password "
        "--username USER --password-stdin --workspace 88"
    ]
    assert resolve_auth(_invocation(profile="g2", workspace=2)).workspace_id == 2


def test_the_refusal_names_a_profile_signed_in_to_that_workspace(
    isolated_cli_config: Path,
) -> None:
    _token_profile("g2", 2)
    _token_profile("w88", 88)
    with pytest.raises(CliError) as excinfo:
        resolve_auth(_invocation(profile="g2", workspace=88))
    assert "--profile w88" in str(excinfo.value.hint)
    assert excinfo.value.recovery_commands == []


def test_a_profile_on_another_server_is_not_offered(isolated_cli_config: Path) -> None:
    # Workspace ids repeat across servers.
    _token_profile("g2", 2)
    profiles.save_profile(profiles.ProfileRecord(name="prod88", workspace_id=88))
    credentials.store_credentials("prod88", api_token="mm_prod", storage="file")
    with pytest.raises(CliError) as excinfo:
        resolve_auth(_invocation(profile="g2", workspace=88))
    assert "prod88" not in str(excinfo.value.hint)
    assert excinfo.value.recovery_commands


def test_the_environment_token_refuses_another_workspace(
    isolated_cli_config: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("MAMMOTH_API_TOKEN", "mm_ci_token")
    monkeypatch.setenv("MAMMOTH_SERVER_PREFIX", "release")
    monkeypatch.setattr("mammoth_cli.context.resolver.resolve_token_workspace", lambda *_a, **_k: 9)
    with pytest.raises(CliError) as excinfo:
        resolve_auth(_invocation(workspace=10))
    assert "MAMMOTH_API_TOKEN" in excinfo.value.message
