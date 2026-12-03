"""Branch out to a view (mammothsdk#452, mvc-service #7701): create, change the columns,
preview, read and remove the link.

Each dry run goes through the real CLI parser and handler and stops before the request leaves.
"""

from __future__ import annotations

import json
from typing import Any

import pytest

from mammoth_cli.manifest.loader import command_by_id
from mammoth_cli.services.testing import FakeMammothService
from mammoth_cli.testing import login_default_profile, make_runner

_EXPORTS = "mammoth.api.exports.ExportsAPI"

_COMMANDS = [
    "view.export.branch-view",
    "view.export.branch-view-update",
    "view.export.branch-view-preview",
    "view.source.get",
    "view.source.unlink",
]

# (argv, sdk method, expected SDK arguments)
_DRY_RUNS: list[tuple[list[str], str, dict[str, Any]]] = [
    (
        [
            "view",
            "export",
            "branch-view",
            "101",
            "--input",
            '{"target_dataview_id": 202, "selected_columns": ["col_a"]}',
            "--yes",
        ],
        "to_view",
        {"dataview_id": 101, "target_dataview_id": 202, "selected_columns": ["col_a"]},
    ),
    (
        [
            "view",
            "export",
            "branch-view-update",
            "101",
            "55",
            "--input",
            '{"selected_columns": ["col_b"]}',
            "--yes",
        ],
        "to_view_update",
        {"dataview_id": 101, "export_id": 55, "selected_columns": ["col_b"]},
    ),
    (
        ["view", "export", "branch-view-preview", "101", "202"],
        "branch_view_preview",
        {"dataview_id": 101, "target_dataview_id": 202},
    ),
    (["view", "source", "get", "202"], "view_source", {"dataview_id": 202}),
    (["view", "source", "unlink", "202", "--yes"], "view_source_unlink", {"dataview_id": 202}),
]


@pytest.fixture(autouse=True)
def _offline(fake_service: FakeMammothService, block_real_network: None) -> FakeMammothService:
    """Every test here runs on the fake service, and a real network transport raises."""
    login_default_profile()
    fake_service.responses[f"{_EXPORTS}.view_source"] = {
        "source": {"dataview_id": 101, "dataview_name": "Sales", "status": "active"}
    }
    return fake_service


@pytest.mark.parametrize("command_id", _COMMANDS)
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
    assert call["sdk_symbol"] == f"{_EXPORTS}.{method}"
    assert {k: v for k, v in call["arguments"].items() if k in arguments} == arguments


def test_an_unlink_dry_run_names_the_source_view() -> None:
    argv = ["view", "source", "unlink", "202", "--yes", "--dry-run", "--output", "json"]
    result = make_runner().invoke(argv)
    assert result.exit_code == 0, result.output
    (target,) = json.loads(result.output)["data"]["targets"]
    assert target["type"] == "branch out link"
    assert "Sales" in target["name"]


@pytest.mark.parametrize(
    "argv",
    [
        ["view", "export", "branch-view", "101", "--input", '{"new_view_name": "West"}'],
        ["view", "source", "unlink", "202"],
    ],
    ids=["branch-view", "unlink"],
)
def test_a_branch_write_is_refused_without_yes(
    argv: list[str], fake_service: FakeMammothService
) -> None:
    result = make_runner().invoke([*argv, "--no-input", "--output", "json"])
    assert result.exit_code != 0
    assert json.loads(result.output)["error"]["code"] == "confirmation_required"
    assert fake_service.call_log == []
