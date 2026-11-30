"""``view share`` and ``view share settings get|set`` on the fake service."""

from __future__ import annotations

import json
from typing import Any

import pytest

from mammoth_cli.commands.registry import HANDLERS
from mammoth_cli.services.testing import FakeMammothService
from mammoth_cli.testing import login_default_profile, make_runner

_API = "mammoth.api.dashboards.DashboardsAPI"
_NO_LINK = {"exists": False, "live": False, "sample_data": False}
_LIVE = {
    "exists": True,
    "live": True,
    "ready": True,
    "settled": True,
    "dashboard_id": 9,
    "url": "tok123",
    "type_of_auth": "public",
    "downloads": True,
    "columns": None,
}


@pytest.fixture(autouse=True)
def _offline(fake_service: FakeMammothService, block_real_network: None) -> FakeMammothService:
    """Every test here runs on the fake service, and a real network transport raises."""
    login_default_profile()
    return fake_service


def _run(argv: list[str]) -> Any:
    return make_runner().invoke([*argv, "--output", "json"])


def _symbols(fake: FakeMammothService) -> list[str]:
    return [symbol.removeprefix(f"{_API}.") for symbol, _ in fake.call_log]


@pytest.mark.parametrize(
    "command_id", ["view.share", "view.share.settings.get", "view.share.settings.set"]
)
def test_the_commands_are_registered(command_id: str) -> None:
    assert command_id in HANDLERS


def test_an_existing_live_link_is_returned_without_a_prompt(
    fake_service: FakeMammothService,
) -> None:
    fake_service.responses[f"{_API}.view_link_get"] = _LIVE
    result = _run(["view", "share", "12", "--no-input"])
    assert result.exit_code == 0, result.output
    data = json.loads(result.output)["data"]
    assert data["share_url"].endswith("/dashboards/url/tok123/share")
    assert _symbols(fake_service) == ["view_link_get"]


def test_a_new_link_is_refused_without_yes(fake_service: FakeMammothService) -> None:
    fake_service.responses[f"{_API}.view_link_get"] = _NO_LINK
    result = _run(["view", "share", "12", "--no-input"])
    assert json.loads(result.output)["error"]["code"] == "confirmation_required"
    assert _symbols(fake_service) == ["view_link_get"]


def test_a_new_link_is_made_with_yes(fake_service: FakeMammothService) -> None:
    fake_service.responses[f"{_API}.view_link_get"] = _NO_LINK
    fake_service.responses[f"{_API}.view_link_create"] = _LIVE
    result = _run(["view", "share", "12", "--yes", "--input", '{"title": "Sales"}'])
    assert result.exit_code == 0, result.output
    assert json.loads(result.output)["data"]["share_url"].endswith("/tok123/share")
    assert _symbols(fake_service) == ["view_link_get", "view_link_create"]
    assert fake_service.call_log[1][1]["title"] == "Sales"


def test_a_view_on_sample_data_is_refused_before_any_write(
    fake_service: FakeMammothService,
) -> None:
    fake_service.responses[f"{_API}.view_link_get"] = {**_NO_LINK, "sample_data": True}
    result = _run(["view", "share", "12", "--yes"])
    assert result.exit_code != 0
    assert "sample data" in json.loads(result.output)["error"]["message"]
    assert _symbols(fake_service) == ["view_link_get"]


def test_columns_on_an_existing_link_point_to_settings(fake_service: FakeMammothService) -> None:
    fake_service.responses[f"{_API}.view_link_get"] = _LIVE
    result = _run(["view", "share", "12", "--yes", "--input", '{"columns": ["A"]}'])
    assert result.exit_code != 0
    assert "view share settings set 12" in json.loads(result.output)["error"]["hint"]


def test_unknown_input_fields_are_named(fake_service: FakeMammothService) -> None:
    result = _run(["view", "share", "12", "--yes", "--input", '{"password": "x"}'])
    assert result.exit_code != 0
    assert "password" in json.loads(result.output)["error"]["message"]


def test_settings_get_adds_the_address(fake_service: FakeMammothService) -> None:
    fake_service.responses[f"{_API}.view_link_get"] = _LIVE
    result = _run(["view", "share", "settings", "get", "12"])
    assert result.exit_code == 0, result.output
    assert json.loads(result.output)["data"]["share_url"].endswith("/tok123/share")


def test_settings_set_asks_first(fake_service: FakeMammothService) -> None:
    fake_service.responses[f"{_API}.view_link_get"] = _LIVE
    result = _run(
        ["view", "share", "settings", "set", "12", "--input", '{"downloads": false}', "--no-input"]
    )
    assert json.loads(result.output)["error"]["code"] == "confirmation_required"
    assert "view_link_settings_set" not in _symbols(fake_service)


def test_settings_set_with_yes_sends_the_change(fake_service: FakeMammothService) -> None:
    fake_service.responses[f"{_API}.view_link_get"] = _LIVE
    fake_service.responses[f"{_API}.view_link_settings_set"] = {**_LIVE, "downloads": False}
    result = _run(
        ["view", "share", "settings", "set", "12", "--input", '{"downloads": false}', "--yes"]
    )
    assert result.exit_code == 0, result.output
    assert fake_service.call_log[-1] == (
        f"{_API}.view_link_settings_set",
        {"view_id": 12, "downloads": False},
    )


def test_settings_set_needs_an_existing_link(fake_service: FakeMammothService) -> None:
    fake_service.responses[f"{_API}.view_link_get"] = _NO_LINK
    result = _run(
        ["view", "share", "settings", "set", "12", "--input", '{"downloads": false}', "--yes"]
    )
    assert result.exit_code != 0
    assert "mammoth view share 12" in json.loads(result.output)["error"]["hint"]


def test_settings_set_with_no_setting_is_refused(fake_service: FakeMammothService) -> None:
    result = _run(["view", "share", "settings", "set", "12", "--yes"])
    assert result.exit_code != 0
