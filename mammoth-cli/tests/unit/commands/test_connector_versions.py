"""AI-built connector versions: list, find by code id, delete (mammothsdk#464), and a draft save
that names the tables to save (mammothsdk#467).

Each dry run goes through the real CLI parser and handler and stops before the request leaves.
"""

from __future__ import annotations

import json
from typing import Any

import pytest

from mammoth_cli.manifest.loader import command_by_id
from mammoth_cli.services.testing import FakeMammothService
from mammoth_cli.testing import login_default_profile, make_runner

_DRAFTS = "mammoth.api.connector_drafts.ConnectorDraftsAPI"

_VERSIONS = {
    "connector_slug": "school_ab12",
    "versions": [
        {"version": 1, "code_id": 41, "status": "verified", "is_active": False},
        {"version": 2, "code_id": 42, "status": "verified", "is_active": True},
    ],
}

# (argv, sdk method, expected SDK arguments)
_DRY_RUNS: list[tuple[list[str], str, dict[str, Any]]] = [
    (
        ["connector", "version", "list", "school_ab12"],
        "version_list",
        {"connector_slug": "school_ab12"},
    ),
    (["connector", "version", "by-code", "42"], "version_by_code", {"code_id": 42}),
    (
        ["connector", "version", "delete", "school_ab12", "1", "--yes"],
        "version_delete",
        {"connector_slug": "school_ab12", "version": 1},
    ),
    (
        [
            "connector",
            "draft",
            "save",
            "494",
            "--input",
            '{"tables": [{"source_id": "s3", "dataset_name": "Pokemon"}]}',
            "--yes",
        ],
        "save",
        {"draft_id": 494, "tables": [{"source_id": "s3", "dataset_name": "Pokemon"}]},
    ),
]


@pytest.fixture(autouse=True)
def _offline(fake_service: FakeMammothService, block_real_network: None) -> FakeMammothService:
    """Every test here runs on the fake service, and a real network transport raises."""
    login_default_profile()
    fake_service.responses[f"{_DRAFTS}.version_list"] = _VERSIONS
    fake_service.responses[f"{_DRAFTS}.get"] = {"id": 494, "title": "Pokemon API"}
    return fake_service


@pytest.mark.parametrize(
    "command_id",
    ["connector.version.list", "connector.version.by-code", "connector.version.delete"],
)
def test_the_command_is_registered_and_reachable_from_the_cli(command_id: str) -> None:
    record = command_by_id(command_id)
    assert record is not None
    result = make_runner().invoke([*record["command_path"].split(), "--help"])
    assert result.exit_code == 0


@pytest.mark.parametrize(("argv", "method", "arguments"), _DRY_RUNS, ids=lambda v: str(v)[:48])
def test_dry_run_sends_the_expected_sdk_call(
    argv: list[str], method: str, arguments: dict[str, Any]
) -> None:
    result = make_runner().invoke([*argv, "--dry-run", "--output", "json"])
    assert result.exit_code == 0, result.output
    data = json.loads(result.output)["data"]
    assert data["dry_run"] is True and data["ran"] is False
    call = data["would_call"]
    assert call["sdk_symbol"] == f"{_DRAFTS}.{method}"
    assert {k: v for k, v in call["arguments"].items() if k in arguments} == arguments


def test_a_delete_dry_run_names_the_version_it_would_remove() -> None:
    argv = ["connector", "version", "delete", "school_ab12", "1", "--yes", "--dry-run"]
    result = make_runner().invoke([*argv, "--output", "json"])
    assert result.exit_code == 0, result.output
    (target,) = json.loads(result.output)["data"]["targets"]
    assert target["type"] == "connector version"
    assert "1 (verified)" in target["name"]


def test_a_version_delete_is_refused_without_yes(fake_service: FakeMammothService) -> None:
    argv = ["connector", "version", "delete", "school_ab12", "1", "--no-input", "--output", "json"]
    result = make_runner().invoke(argv)
    assert result.exit_code != 0
    assert json.loads(result.output)["error"]["code"] == "confirmation_required"
    assert fake_service.call_log == []


def test_a_version_delete_cannot_be_undone() -> None:
    record = command_by_id("connector.version.delete")
    assert record is not None
    assert record["undo"]["strategy"] == "irreversible"
