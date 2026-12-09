"""Credentials in command answers: masked by default, ``--reveal`` prints them, and a key
shown only once is refused before anything is sent unless ``--reveal`` is given. Inside the
Mammoth app, the live-link key may not be revealed and a new tools key may not be made.

The commands go through the real CLI parser and handler against the in-memory fake service;
the embedded calls go through ``mammoth_cli.embed.invoke`` with that service.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from mammoth_cli.context import resolver
from mammoth_cli.context.resolver import ExplicitLogin
from mammoth_cli.embed import invoke
from mammoth_cli.output.normalize import REDACTED
from mammoth_cli.runtime import embedded
from mammoth_cli.runtime.embed_scope import refused_embedded
from mammoth_cli.services import factory as service_factory
from mammoth_cli.services.testing import FakeMammothService
from mammoth_cli.testing import login_default_profile, make_runner

_LIVE_KEY = "mammoth.api.exports.ExportsAPI.live_link_key"
_TOOLS_KEY = "mammoth.api.support.SupportAPI.notification_tools_key_create"
_START = "mammoth.api.workflows.WorkflowsAPI.start"
_KEY = "LIVEKEY123"


@pytest.fixture(autouse=True)
def _env_auth(isolated_cli_config: Path) -> None:
    login_default_profile()


@pytest.fixture(autouse=True)
def _offline(fake_service: FakeMammothService, block_real_network: None) -> FakeMammothService:
    return fake_service


def _invoke(*argv: str) -> Any:
    return make_runner().invoke([*argv, "--project", "25654", "--output", "json"])


def _live_key(fake_service: FakeMammothService) -> None:
    fake_service.responses[_LIVE_KEY] = {"key": _KEY, "url_with_key": f"https://app/x?key={_KEY}"}


def _sent(fake_service: FakeMammothService, symbol: str) -> list[dict[str, Any]]:
    return [kwargs for called, kwargs in fake_service.call_log if called == symbol]


def test_the_live_link_key_is_masked_by_default(fake_service: FakeMammothService) -> None:
    _live_key(fake_service)
    result = _invoke("view", "export", "live-link", "key", "123", "456")
    assert result.exit_code == 0, result.output
    data = json.loads(result.output)["data"]
    assert data["key"] == data["url_with_key"] == REDACTED
    assert _KEY not in result.output


def test_reveal_prints_the_live_link_key(fake_service: FakeMammothService) -> None:
    _live_key(fake_service)
    result = _invoke("view", "export", "live-link", "key", "123", "456", "--reveal")
    assert result.exit_code == 0, result.output
    assert json.loads(result.output)["data"]["url_with_key"] == f"https://app/x?key={_KEY}"


def test_a_tools_key_needs_reveal_and_nothing_is_sent_without_it(
    fake_service: FakeMammothService,
) -> None:
    result = _invoke("support", "notification", "tools-key", "create", "--yes")
    assert result.exit_code == 2, result.output
    assert "--reveal" in json.loads(result.output)["error"]["message"]
    assert fake_service.call_log == []

    fake_service.responses[_TOOLS_KEY] = {"key": "TOOLSKEY9"}
    result = _invoke("support", "notification", "tools-key", "create", "--yes", "--reveal")
    assert result.exit_code == 0, result.output
    assert json.loads(result.output)["data"]["key"] == "TOOLSKEY9"
    assert len(_sent(fake_service, _TOOLS_KEY)) == 1


def test_workflow_start_with_a_callback_needs_reveal_and_starts_nothing(
    fake_service: FakeMammothService,
) -> None:
    callback = json.dumps({"callback_url": "https://hooks.example.com/r"})
    result = _invoke("workflow", "start", "42", "--input", callback, "--yes")
    assert result.exit_code == 2, result.output
    assert "--reveal" in json.loads(result.output)["error"]["message"]
    assert fake_service.call_log == []

    fake_service.responses[_START] = {"run_id": "r1", "callback_secret": "CBSECRET"}
    result = _invoke("workflow", "start", "42", "--input", callback, "--yes", "--reveal")
    assert result.exit_code == 0, result.output
    assert json.loads(result.output)["data"]["callback_secret"] == "CBSECRET"
    assert _sent(fake_service, _START)[0]["callback_url"] == "https://hooks.example.com/r"


def test_the_help_says_which_credentials_are_shown_once() -> None:
    once = make_runner().invoke(["support", "notification", "tools-key", "create", "--help"])
    again = make_runner().invoke(["view", "export", "live-link", "key", "--help"])
    assert once.exit_code == again.exit_code == 0
    once_text, again_text = " ".join(once.output.split()), " ".join(again.output.split())
    assert "shown only once" in once_text and "refused before anything is sent" in once_text
    assert "masked. Pass --reveal to print it." in again_text and "only once" not in again_text


# --- inside the Mammoth app ---------------------------------------------------------------


@pytest.fixture
def app_login(monkeypatch: pytest.MonkeyPatch, fake_service: FakeMammothService) -> ExplicitLogin:
    monkeypatch.setattr(resolver, "resolve_token_workspace", lambda *_args: 7)
    monkeypatch.setattr(service_factory, "build_service", lambda auth, **_kw: fake_service)
    return ExplicitLogin(
        api_key=None,
        api_secret=None,
        api_token="jwt-user",
        server_prefix="box",
        headers={"Authorization": "Bearer jwt-user"},
    )


def test_the_app_refuses_the_host_file_and_the_new_tools_key(app_login: ExplicitLogin) -> None:
    refused = ["support.workspace.ai.report", "support.notification.tools-key.create"]
    assert not any(refused_embedded(command_id) for command_id in refused)
    token = embedded.enter(embedded.EmbeddedCall(login=app_login))
    try:
        assert all(refused_embedded(command_id) for command_id in refused)
        assert not refused_embedded("view.export.live-link.key")
    finally:
        embedded.leave(token)
    envelope = invoke(["support", "notification", "tools-key", "create", "--yes"], login=app_login)
    assert envelope["error"]["code"] == "not_available_embedded", envelope


def test_the_app_reads_the_live_link_key_masked_and_refuses_to_reveal_it(
    app_login: ExplicitLogin, fake_service: FakeMammothService
) -> None:
    _live_key(fake_service)
    masked = invoke(["view", "export", "live-link", "key", "123", "456"], login=app_login)
    assert masked["data"]["key"] == REDACTED

    revealed = invoke(
        ["view", "export", "live-link", "key", "123", "456", "--reveal"], login=app_login
    )
    assert revealed["error"]["code"] == "not_available_embedded", revealed
    assert _KEY not in json.dumps(revealed)
    assert len(_sent(fake_service, _LIVE_KEY)) == 1
