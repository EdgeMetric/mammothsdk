"""The Workflows API commands: workflow runnable, run start/status/result and verify-callback.

The commands go through the real CLI parser and handler against the in-memory fake service.
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

import pytest
from mammoth.workflow_callbacks import sign_callback

from mammoth_cli.commands import workflow_callback as wf
from mammoth_cli.commands.registry import HANDLERS
from mammoth_cli.commands.schema import _accepted_fields
from mammoth_cli.commands.schema.find import find_schemas
from mammoth_cli.errors.envelope import CliError
from mammoth_cli.manifest.loader import command_by_id
from mammoth_cli.services.testing import FakeMammothService
from mammoth_cli.testing import login_default_profile, make_runner

_API = "mammoth.api.workflows.WorkflowsAPI"
_TRIGGERS = "mammoth.api.workflow_triggers.WorkflowTriggersAPI"
_RUN = "3f2b8c1e-6a4d-4e9b-9a51-0c7d2e5f8a10"
_SECRET = "9c1e" * 16


@pytest.fixture(autouse=True)
def _env_auth(isolated_cli_config: Path) -> None:
    login_default_profile()


@pytest.fixture(autouse=True)
def _offline(fake_service: FakeMammothService, block_real_network: None) -> FakeMammothService:
    return fake_service


def _invoke(*argv: str) -> Any:
    return make_runner().invoke([*argv, "--project", "25654", "--output", "json"])


def _status(status: str, **extra: Any) -> dict[str, Any]:
    return {"run_id": _RUN, "workflow_id": 42, "status": status, **extra}


# --- wiring ---------------------------------------------------------------------------------

_SDK = {
    "workflow.runnable": f"{_API}.list_runnable",
    "workflow.run.start": f"{_TRIGGERS}.run",
    "workflow.run.status": f"{_API}.run_status",
    "workflow.run.result": f"{_API}.run_result",
    "workflow.verify-callback": "mammoth_cli.commands.workflow_callback.verify_callback_file",
}


def test_every_new_command_is_registered_and_backed_by_its_method() -> None:
    assert set(_SDK) <= set(HANDLERS)
    for command_id, symbol in _SDK.items():
        assert command_by_id(command_id)["sdk_symbol"] == symbol  # type: ignore[index]


def test_the_existing_workflow_list_is_unchanged() -> None:
    assert command_by_id("workflow.list")["sdk_symbol"] == f"{_API}.list"  # type: ignore[index]


@pytest.mark.parametrize(
    ("query", "command_id"),
    [
        ("run a workflow", "workflow.run.start"),
        ("workflow run status", "workflow.run.status"),
        ("verify workflow callback signature", "workflow.verify-callback"),
    ],
)
def test_schema_find_finds_the_run_commands(query: str, command_id: str) -> None:
    found = [m["command_id"] for m in find_schemas(query)["matches"]]
    assert command_id in found[:5], found


# --- workflow runnable / run status / result ----------------------------------------------------


def test_runnable_lists_the_project_workflows(fake_service: FakeMammothService) -> None:
    listed = [{"workflow_id": 42, "name": "Weekly", "running": False, "last_run": None}]
    fake_service.responses[f"{_API}.list_runnable"] = listed
    result = _invoke("workflow", "runnable")
    assert result.exit_code == 0, result.output
    assert json.loads(result.output)["data"] == listed
    assert fake_service.call_log == [(f"{_API}.list_runnable", {"project_id": 25654})]


@pytest.mark.parametrize(("verb", "method"), [("status", "run_status"), ("result", "run_result")])
def test_status_and_result_pass_the_workflow_and_run_ids(
    fake_service: FakeMammothService, verb: str, method: str
) -> None:
    fake_service.responses[f"{_API}.{method}"] = _status("success", outputs=[])
    result = _invoke("workflow", "run", verb, "42", _RUN)
    assert result.exit_code == 0, result.output
    assert fake_service.call_log == [
        (f"{_API}.{method}", {"workflow_id": 42, "run_id": _RUN, "project_id": 25654})
    ]


def test_status_needs_the_run_id() -> None:
    result = _invoke("workflow", "run", "status", "42")
    assert result.exit_code == 2, result.output


# --- workflow run start with a callback -----------------------------------------------------

_CALLBACK = '{"callback_url": "https://hooks.example.com/r"}'


def _started(fake_service: FakeMammothService) -> None:
    fake_service.responses[f"{_TRIGGERS}.run"] = {
        "run_id": _RUN,
        "already_running": False,
        "callback_secret": _SECRET,
    }


@pytest.mark.parametrize("extra", [[], ["--dry-run"]])
def test_run_start_with_a_callback_needs_reveal_and_starts_nothing(
    fake_service: FakeMammothService, extra: list[str]
) -> None:
    result = _invoke("workflow", "run", "start", "42", "--input", _CALLBACK, *extra)
    assert result.exit_code == 2, result.output
    assert "--reveal" in json.loads(result.output)["error"]["message"]
    assert fake_service.call_log == []


def test_run_start_without_a_callback_needs_no_reveal(fake_service: FakeMammothService) -> None:
    fake_service.responses[f"{_TRIGGERS}.run"] = {"run_id": _RUN, "already_running": False}
    result = _invoke("workflow", "run", "start", "42")
    assert result.exit_code == 0, result.output


def test_run_start_reveal_prints_the_callback_secret(fake_service: FakeMammothService) -> None:
    _started(fake_service)
    result = _invoke("workflow", "run", "start", "42", "--input", _CALLBACK, "--reveal")
    assert result.exit_code == 0, result.output
    assert json.loads(result.output)["data"]["callback_secret"] == _SECRET
    sent = [kwargs for symbol, kwargs in fake_service.call_log if symbol == f"{_TRIGGERS}.run"]
    assert sent == [
        {"workflow_id": 42, "project_id": 25654, "callback_url": "https://hooks.example.com/r"}
    ]


def test_run_start_dry_run_refuses_an_empty_callback_url(
    fake_service: FakeMammothService,
) -> None:
    result = _invoke(
        "workflow", "run", "start", "42", "--dry-run", "--input", '{"callback_url": " "}'
    )
    assert result.exit_code == 2, result.output
    assert fake_service.call_log == []


# --- waiting for a run (run-now waits by default; run start with wait) ----------------------

_RUN_NOW = f"{_API}.run_now"


def _ended(result: str, **row: Any) -> dict[str, Any]:
    """What the SDK answers for a run it waited on: the start plus the Recent runs row."""
    full_row = {
        "id": _RUN,
        "result": result,
        "rows_out": 12,
        "seconds": 48,
        "finished_at": "2026-12-13T10:00:48Z",
        "reason": None,
        "report_lines": ["12 rows out"],
        "deliveries": [],
        **row,
    }
    return {"run_id": _RUN, "already_running": False, "run": full_row, "result": result}


def _data(result: Any) -> dict[str, Any]:
    return json.loads(result.output)["data"]  # type: ignore[no-any-return]


def _error(result: Any) -> dict[str, Any]:
    return json.loads(result.output)["error"]  # type: ignore[no-any-return]


def test_run_now_waits_for_the_run_and_answers_a_short_summary(
    fake_service: FakeMammothService,
) -> None:
    """Handoff 2026-12-14: run-now returned on the 202, so agents read last month's numbers."""
    fake_service.responses[_RUN_NOW] = _ended("success")
    result = _invoke("workflow", "run-now", "42", "--yes")
    assert result.exit_code == 0, result.output
    data = _data(result)
    assert {key: data[key] for key in ("run_id", "result", "rows_out", "seconds")} == {
        "run_id": _RUN,
        "result": "success",
        "rows_out": 12,
        "seconds": 48,
    }
    assert "run" not in data and "report_lines" not in json.dumps(data)
    assert fake_service.call_log == [
        (_RUN_NOW, {"workflow_id": 42, "project_id": 25654, "wait": True})
    ]


def test_run_now_with_wait_false_says_the_run_is_still_going(
    fake_service: FakeMammothService,
) -> None:
    fake_service.responses[_RUN_NOW] = {"run_id": _RUN, "already_running": False}
    result = _invoke("workflow", "run-now", "42", "--yes", "--input", '{"wait": false}')
    assert result.exit_code == 0, result.output
    data = _data(result)
    assert data["status"] == "processing"
    assert data["verify"]["outcome"] == "pending"
    assert data["next_command"] == f"mammoth workflow run wait 42 {_RUN}"
    assert "still going" in data["note"]
    assert fake_service.call_log == [
        (_RUN_NOW, {"workflow_id": 42, "project_id": 25654, "wait": False})
    ]


def test_run_now_on_a_running_workflow_waits_for_that_run_and_says_so(
    fake_service: FakeMammothService,
) -> None:
    fake_service.responses[_RUN_NOW] = {**_ended("success"), "already_running": True}
    result = _invoke("workflow", "run-now", "42", "--yes")
    assert result.exit_code == 0, result.output
    data = _data(result)
    assert data["already_running"] is True
    assert "already running" in data["note"]


@pytest.mark.parametrize(
    "argv",
    [
        ["workflow", "run-now", "42", "--yes"],
        ["workflow", "run", "start", "42", "--input", '{"wait": true}'],
    ],
    ids=["run-now", "run-start-wait"],
)
def test_a_run_paused_for_approval_is_still_going_not_done(
    fake_service: FakeMammothService, argv: list[str]
) -> None:
    """The server counts a held run as open (mvc-service ``_OPEN = {RUNNING, WAITING}``): its
    result tables still hold the previous run's, so it must never read as done."""
    held = _ended("waiting", rows_out=None, seconds=None, finished_at=None)
    fake_service.responses[_RUN_NOW] = held
    fake_service.responses[f"{_TRIGGERS}.run"] = held
    result = _invoke(*argv)
    assert result.exit_code == 0, result.output
    data = _data(result)
    assert (data["result"], data["status"]) == ("waiting", "processing")
    assert data["verify"]["outcome"] == "pending"
    # A wait returns at once on a paused run: the next step is the approval, not a wait.
    assert data["next_command"] == "mammoth workflow approval list 42"
    assert "approval" in data["note"]
    assert f"mammoth workflow run wait 42 {_RUN}" in data["note"]


@pytest.mark.parametrize(
    "argv",
    [
        ["workflow", "run-now", "42", "--yes"],
        ["workflow", "run", "start", "42", "--input", '{"wait": true}'],
    ],
    ids=["run-now", "run-start-wait"],
)
def test_a_failed_run_exits_1_with_its_reason(
    fake_service: FakeMammothService, argv: list[str]
) -> None:
    failed = _ended("failure", reason="Stopped by a server restart; run it again")
    fake_service.responses[_RUN_NOW] = failed
    fake_service.responses[f"{_TRIGGERS}.run"] = failed
    result = _invoke(*argv)
    assert result.exit_code == 1, result.output
    error = _error(result)
    assert error["code"] == "job_failed"
    assert "Stopped by a server restart" in error["message"]
    assert error["recovery_commands"] == [f"mammoth workflow run result 42 {_RUN}"]


@pytest.mark.parametrize(
    "argv",
    [
        ["workflow", "run-now", "42", "--yes"],
        ["workflow", "run", "start", "42", "--input", '{"wait": true, "timeout": 1}'],
    ],
    ids=["run-now", "run-start-wait"],
)
def test_a_run_still_going_when_the_wait_ran_out_exits_7_with_its_id(
    fake_service: FakeMammothService, argv: list[str]
) -> None:
    going = {"run_id": _RUN, "already_running": False, "run": None, "result": "running"}
    fake_service.responses[_RUN_NOW] = going
    fake_service.responses[f"{_TRIGGERS}.run"] = going
    result = _invoke(*argv)
    assert result.exit_code == 7, result.output
    error = _error(result)
    assert error["code"] == "timeout"
    assert error["retryable"] is False
    assert _RUN in error["message"]
    assert error["recovery_commands"] == [f"mammoth workflow run wait 42 {_RUN}"]


def test_run_start_with_wait_answers_the_summary(fake_service: FakeMammothService) -> None:
    fake_service.responses[f"{_TRIGGERS}.run"] = _ended("success")
    result = _invoke("workflow", "run", "start", "42", "--input", '{"wait": true}')
    assert result.exit_code == 0, result.output
    data = _data(result)
    assert (data["result"], data["rows_out"], data["seconds"]) == ("success", 12, 48)
    assert "run" not in data


def test_run_now_no_wait_flag_returns_once_the_run_has_started(
    fake_service: FakeMammothService,
) -> None:
    fake_service.responses[_RUN_NOW] = {"run_id": _RUN, "already_running": False}
    result = _invoke("workflow", "run-now", "42", "--no-wait", "--yes")
    assert result.exit_code == 0, result.output
    data = _data(result)
    assert data["status"] == "processing"
    assert data["verify"]["outcome"] == "pending"
    assert data["next_command"] == f"mammoth workflow run wait 42 {_RUN}"
    assert "has started" in data["note"]
    assert fake_service.call_log == [
        (_RUN_NOW, {"workflow_id": 42, "project_id": 25654, "wait": False})
    ]


def test_run_now_no_wait_with_wait_true_is_refused_before_anything_starts(
    fake_service: FakeMammothService,
) -> None:
    result = _invoke("workflow", "run-now", "42", "--no-wait", "--yes", "--input", '{"wait": true}')
    assert result.exit_code == 2, result.output
    assert json.loads(result.output)["error"]["code"] == "invalid_input"
    assert fake_service.call_log == []


def test_run_start_does_not_take_no_wait(fake_service: FakeMammothService) -> None:
    result = _invoke("workflow", "run", "start", "42", "--no-wait", "--yes")
    assert result.exit_code == 2, result.output
    assert json.loads(result.output)["error"]["code"] == "unknown_option"
    assert fake_service.call_log == []


_WAIT_FOR_RUN = f"{_TRIGGERS}.wait_for_run"


@pytest.mark.parametrize(
    ("row", "shown"),
    [(None, "had not shown in Recent runs"), ({"id": _RUN, "result": "running"}, "still running")],
    ids=["not-listed-yet", "still-running"],
)
def test_run_wait_that_ran_out_exits_7_not_done(
    fake_service: FakeMammothService, row: dict[str, Any] | None, shown: str
) -> None:
    """It answered exit 0 with data null (live on challenger, 2026-12-15)."""
    fake_service.responses[_WAIT_FOR_RUN] = row
    result = _invoke("workflow", "run", "wait", "42", _RUN)
    assert result.exit_code == 7, result.output
    error = json.loads(result.output)["error"]
    assert error["code"] == "timeout"
    assert shown in error["message"]
    assert f"mammoth workflow run wait 42 {_RUN}" in json.dumps(error)
    # An unlisted run may be a wrong id: its recovery also lists the runs.
    assert ("mammoth workflow run list 42" in json.dumps(error)) == (row is None)


def test_run_wait_answers_the_ended_runs_row_and_a_paused_run_as_still_going(
    fake_service: FakeMammothService,
) -> None:
    fake_service.responses[_WAIT_FOR_RUN] = {"id": _RUN, "result": "success", "rows_out": 4}
    result = _invoke("workflow", "run", "wait", "42", _RUN)
    assert result.exit_code == 0, result.output
    data = _data(result)
    assert data["result"] == "success"
    assert data["rows_out"] == 4
    assert "status" not in data
    fake_service.responses[_WAIT_FOR_RUN] = {"id": _RUN, "result": "waiting"}
    result = _invoke("workflow", "run", "wait", "42", _RUN)
    assert result.exit_code == 0, result.output
    data = _data(result)
    assert (data["result"], data["status"]) == ("waiting", "processing")
    assert data["next_command"] == "mammoth workflow approval list 42"
    assert "Someone must approve it" in data["note"]
    assert f"mammoth workflow run wait 42 {_RUN}" in data["note"]


def test_schema_says_run_now_waits_by_default() -> None:
    fields = _accepted_fields(command_by_id("workflow.run-now") or {})
    assert {field["name"]: field["default"] for field in fields or []} == {
        "wait": True,
        "timeout": 600.0,
    }


# --- workflow verify-callback ---------------------------------------------------------------


def _callback(tmp_path: Path, *, body: bytes = b'{"run_id":"r1"}') -> tuple[str, str, str]:
    body_file = tmp_path / "body.json"
    body_file.write_bytes(body)
    secret_file = tmp_path / "secret.txt"
    secret_file.write_text(_SECRET + "\n", encoding="utf-8")
    secret_file.chmod(0o600)
    header = sign_callback(_SECRET, int(time.time()), body)
    return header, str(body_file), str(secret_file)


def test_verify_callback_accepts_a_valid_signature(tmp_path: Path) -> None:
    header, body_file, secret_file = _callback(tmp_path)
    document = {"header": header, "body_file": body_file, "secret_file": secret_file}
    result = make_runner().invoke(
        ["workflow", "verify-callback", "--input", json.dumps(document), "--output", "json"]
    )
    assert result.exit_code == 0, result.output
    assert json.loads(result.output)["data"] == {"valid": True, "reason": None}


def test_verify_callback_refuses_a_changed_body(tmp_path: Path) -> None:
    header, body_file, _ = _callback(tmp_path)
    Path(body_file).write_bytes(b'{"run_id":"r2"}')
    document = {"header": header, "body_file": body_file, "secret": _SECRET}
    result = make_runner().invoke(
        ["workflow", "verify-callback", "--input", json.dumps(document), "--output", "json"]
    )
    assert result.exit_code == 1, result.output
    error = json.loads(result.output)["error"]
    assert error["code"] == "invalid_signature"
    assert "does not match" in error["message"]
    assert _SECRET not in result.output


def test_verify_callback_refuses_a_stale_timestamp_unless_tolerance_is_zero(
    tmp_path: Path,
) -> None:
    body = tmp_path / "body.json"
    body.write_bytes(b"{}")
    header = sign_callback(_SECRET, 1_000, b"{}")
    stale = wf.verify_callback_file(header, str(body), secret=_SECRET)
    assert stale["valid"] is False
    assert "seconds from now" in stale["reason"]
    assert wf.verify_callback_file(header, str(body), secret=_SECRET, tolerance=0)["valid"]


@pytest.mark.parametrize(
    "kwargs",
    [
        {},
        {"secret": _SECRET, "secret_file": "x"},
        {"secret": _SECRET, "tolerance": -1},
        {"secret": _SECRET, "tolerance": True},
    ],
)
def test_verify_callback_usage_errors(tmp_path: Path, kwargs: dict[str, Any]) -> None:
    body = tmp_path / "body.json"
    body.write_bytes(b"{}")
    with pytest.raises(CliError) as caught:
        wf.verify_callback_file("t=1,v1=00", str(body), **kwargs)
    assert caught.value.exit_status == 2


def test_verify_callback_unreadable_body_is_a_usage_error(tmp_path: Path) -> None:
    with pytest.raises(CliError) as caught:
        wf.verify_callback_file("t=1,v1=00", str(tmp_path / "missing"), secret=_SECRET)
    assert caught.value.exit_status == 2
