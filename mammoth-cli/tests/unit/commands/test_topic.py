"""Room topic commands (Build > Topics, A1184) and room house rules (mammothsdk#514).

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

# (argv, sdk method, expected SDK arguments)
_DRY_RUNS: list[tuple[list[str], str, dict[str, Any]]] = [
    (["topic", "list"], "topic_list", {}),
    (["topic", "get", "4"], "topic_get", {"topic_id": 4}),
    (
        ["topic", "create", "--input", '{"name": "Sales", "file_ids": [11]}', "--yes"],
        "topic_create",
        {"name": "Sales", "file_ids": [11]},
    ),
    (
        ["topic", "update", "4", "--input", '{"name": "Sales EU"}', "--yes"],
        "topic_update",
        {"topic_id": 4, "name": "Sales EU"},
    ),
    (["topic", "delete", "4", "--yes"], "topic_delete", {"topic_id": 4}),
    (["topic", "tables", "4"], "topic_tables", {"topic_id": 4}),
    (
        ["topic", "add-table", "4", "11", "--yes"],
        "topic_add_table",
        {"topic_id": 4, "file_id": 11},
    ),
    (
        ["topic", "remove-table", "4", "11", "--input", '{"drop_boards": true}', "--yes"],
        "topic_remove_table",
        {"topic_id": 4, "file_id": 11, "drop_boards": True},
    ),
    (["topic", "confirm", "4", "--yes"], "topic_confirm", {"topic_id": 4}),
    (
        ["topic", "add-board", "4", "9", "--input", '{"add_tables": true}', "--yes"],
        "topic_add_board",
        {"topic_id": 4, "dashboard_id": 9, "add_tables": True},
    ),
    (
        ["topic", "remove-board", "4", "9", "--yes"],
        "topic_remove_board",
        {"topic_id": 4, "dashboard_id": 9},
    ),
    (["topic", "room", "add", "4", "7", "--yes"], "topic_room_add", {"topic_id": 4, "room_id": 7}),
    (
        ["topic", "room", "remove", "4", "7", "--yes"],
        "topic_room_remove",
        {"topic_id": 4, "room_id": 7},
    ),
    (["topic", "room", "list", "7"], "topic_room_list", {"room_id": 7}),
    (["room", "rules", "list", "7"], "room_rules", {"room_id": 7}),
    (
        ["room", "rules", "add", "7", "--input", '{"text": "Show money in EUR."}', "--yes"],
        "room_rule_add",
        {"room_id": 7, "text": "Show money in EUR."},
    ),
    (
        ["room", "rules", "set", "7", "--input", '{"rules": ["Show money in EUR."]}', "--yes"],
        "room_rules_set",
        {"room_id": 7, "rules": ["Show money in EUR."]},
    ),
]

#: Topic and rule commands that came with the server master routes of 2026-12-08, after
#: this file's set; the output-schema fixture test runs each of them on its example.
_AFTER_A1184 = frozenset(
    {
        "room.rules.groups",
        "room.rules.move",
        "room.rules.set-every",
        "topic.board-choices",
        "topic.draft",
        "topic.history",
        "topic.map",
        "topic.split",
    }
)

_COMMAND_IDS = sorted(
    {
        command_id
        for command_id in HANDLERS
        if (command_id.startswith("topic.") or command_id.startswith("room.rules."))
        and command_id not in _AFTER_A1184
    }
)


@pytest.fixture(autouse=True)
def _offline(fake_service: FakeMammothService, block_real_network: None) -> FakeMammothService:
    """Every test here runs on the fake service, and a real network transport raises."""
    login_default_profile()
    fake_service.responses[f"{_AGENTS}.topic_get"] = {"id": 4, "name": "Sales"}
    fake_service.responses[f"{_AGENTS}.room_get"] = {"id": 7, "name": "Sales"}
    return fake_service


def test_every_topic_and_rule_command_has_a_dry_run_here() -> None:
    covered = {method for _, method, _ in _DRY_RUNS}
    assert len(_COMMAND_IDS) == 17
    assert len(covered) == len(_COMMAND_IDS)


@pytest.mark.parametrize("command_id", _COMMAND_IDS)
def test_the_command_is_registered_and_reachable_from_the_cli(command_id: str) -> None:
    record = command_by_id(command_id)
    assert record is not None
    result = make_runner().invoke([*record["command_path"].split(), "--help"])
    assert result.exit_code == 0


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
        ["topic", "delete", "4"],
        ["topic", "update", "4", "--input", '{"name": "x"}'],
        ["topic", "room", "remove", "4", "7"],
        ["room", "rules", "add", "7", "--input", '{"text": "abc"}'],
        ["room", "rules", "set", "7", "--input", '{"rules": ["abc"]}'],
    ],
    ids=lambda v: " ".join(v[:3]),
)
def test_a_topic_or_rule_write_is_refused_without_yes(
    argv: list[str], fake_service: FakeMammothService
) -> None:
    result = make_runner().invoke([*argv, "--no-input", "--output", "json"])
    assert result.exit_code != 0
    assert json.loads(result.output)["error"]["code"] == "confirmation_required"
    assert fake_service.call_log == []


def test_room_rules_have_add_and_a_whole_list_save() -> None:
    # mammothsdk#514: a read-append-PUT wiped two rooms' rules. Adding one rule has its own
    # command; the whole-list save is refused without --yes (see the refusal test above).
    # set-every is the whole-list save of the rules for every room; it needs --confirm too.
    rules = {c for c in HANDLERS if c.startswith("room.rules.")}
    assert rules == {
        "room.rules.list",
        "room.rules.add",
        "room.rules.set",
        "room.rules.groups",
        "room.rules.move",
        "room.rules.set-every",
    }


def test_a_topic_room_add_is_undone_by_its_remove() -> None:
    record = command_by_id("topic.room.add")
    assert record is not None
    assert record["undo"] == {"strategy": "inverse", "command": "topic.room.remove"}
