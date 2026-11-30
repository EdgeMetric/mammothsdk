"""Ask room commands (the API calls a room a preset), and the room input of the access commands.

Each dry run goes through the real CLI parser and handler and stops before the request leaves.
"""

from __future__ import annotations

import json
from typing import Any

import pytest

from mammoth_cli.commands.registry import HANDLERS
from mammoth_cli.manifest.loader import command_by_id
from mammoth_cli.services.testing import FakeMammothService
from mammoth_cli.testing import login_default_profile, make_runner

_AGENTS = "mammoth.api.agents.AgentsAPI"
_ITEMS = '[{"project_id": 3}]'

# (argv, sdk method, expected SDK arguments)
_DRY_RUNS: list[tuple[list[str], str, dict[str, Any]]] = [
    (["room", "list"], "room_list", {}),
    (["room", "get", "7"], "room_get", {"room_id": 7}),
    (
        ["room", "create", "--input", f'{{"name": "Sales", "items": {_ITEMS}}}', "--yes"],
        "room_create",
        {"name": "Sales", "items": [{"project_id": 3}]},
    ),
    (
        ["room", "update", "7", "--input", '{"name": "Sales EU"}', "--yes"],
        "room_update",
        {"room_id": 7, "name": "Sales EU"},
    ),
    (["room", "delete", "7", "--yes"], "room_delete", {"room_id": 7}),
    (["room", "test", "7"], "room_test", {"room_id": 7}),
    (["room", "retest", "7", "--yes"], "room_retest", {"room_id": 7}),
    (["room", "publish", "7", "--yes"], "room_publish", {"room_id": 7}),
    (["room", "unpublish", "7", "--yes"], "room_unpublish", {"room_id": 7}),
    (["room", "tables", "7"], "room_tables", {"room_id": 7}),
    (["room", "boards", "7"], "room_boards", {"room_id": 7}),
    (
        ["room", "suggested-blocks", "--input", f'{{"items": {_ITEMS}, "name": "Sales"}}'],
        "room_suggested_blocks",
        {"items": [{"project_id": 3}], "name": "Sales"},
    ),
    (
        [
            "room",
            "try-block",
            "--input",
            f'{{"items": {_ITEMS}, "block": {{"about": "Revenue"}}, "room_id": 7}}',
        ],
        "room_try_block",
        {"items": [{"project_id": 3}], "block": {"about": "Revenue"}, "room_id": 7},
    ),
    (
        ["agent", "access", "today", "--input", '{"room_id": 7}'],
        "access_today",
        {"room_id": 7},
    ),
    (
        [
            "agent",
            "access",
            "grant",
            "give",
            "--input",
            f'{{"emails": ["a@example.com"], "level": "ask", "items": {_ITEMS}, "room_id": 7}}',
            "--yes",
        ],
        "access_grant_give",
        {"emails": ["a@example.com"], "room_id": 7},
    ),
]

_COMMAND_IDS = [
    "room.list",
    "room.get",
    "room.create",
    "room.update",
    "room.delete",
    "room.test",
    "room.retest",
    "room.publish",
    "room.unpublish",
    "room.tables",
    "room.boards",
    "room.suggested-blocks",
    "room.try-block",
]


@pytest.fixture(autouse=True)
def _offline(fake_service: FakeMammothService, block_real_network: None) -> FakeMammothService:
    """Every test here runs on the fake service, and a real network transport raises."""
    login_default_profile()
    fake_service.responses[f"{_AGENTS}.room_get"] = {"id": 7, "name": "Sales"}
    return fake_service


@pytest.mark.parametrize("command_id", _COMMAND_IDS)
def test_the_command_is_registered_and_reachable_from_the_cli(command_id: str) -> None:
    assert command_id in HANDLERS
    record = command_by_id(command_id)
    assert record is not None
    result = make_runner().invoke([*record["command_path"].split(), "--help"])
    assert result.exit_code == 0


def test_the_room_group_says_what_the_api_calls_a_room() -> None:
    result = make_runner().invoke(["room", "--help"])
    assert result.exit_code == 0
    assert "preset" in result.output


@pytest.mark.parametrize(("argv", "method", "arguments"), _DRY_RUNS, ids=lambda v: str(v)[:40])
def test_dry_run_sends_the_expected_sdk_call(
    argv: list[str], method: str, arguments: dict[str, Any]
) -> None:
    result = make_runner().invoke([*argv, "--dry-run", "--output", "json"])
    assert result.exit_code == 0, result.output
    data = json.loads(result.output)["data"]
    assert data["dry_run"] is True and data["ran"] is False
    call = data["would_call"]
    assert call["sdk_symbol"] == f"{_AGENTS}.{method}"
    assert {k: v for k, v in call["arguments"].items() if k in arguments} == arguments


@pytest.mark.parametrize(
    "argv",
    [
        ["room", "delete", "7"],
        ["room", "publish", "7"],
        ["room", "unpublish", "7"],
        ["room", "retest", "7"],
        ["room", "update", "7", "--input", '{"name": "x"}'],
        ["room", "create", "--input", '{"name": "x"}'],
    ],
    ids=lambda v: " ".join(v[:3]),
)
def test_a_room_write_is_refused_without_yes(
    argv: list[str], fake_service: FakeMammothService
) -> None:
    result = make_runner().invoke([*argv, "--no-input", "--output", "json"])
    assert result.exit_code != 0
    assert json.loads(result.output)["error"]["code"] == "confirmation_required"
    assert fake_service.call_log == []


def test_room_delete_goes_ahead_with_yes(fake_service: FakeMammothService) -> None:
    result = make_runner().invoke(["room", "delete", "7", "--yes", "--output", "json"])
    assert result.exit_code == 0, result.output
    assert (f"{_AGENTS}.room_delete", {"room_id": 7}) in [
        (symbol, {k: v for k, v in kwargs.items() if k == "room_id"})
        for symbol, kwargs in fake_service.call_log
    ]
