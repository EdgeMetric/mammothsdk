"""``file upload`` follow-ups: waiting workbooks, batch ids, undo, needs_user (pure functions)."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import pytest
from mammoth.appends import WOULD_EMPTY

from mammoth_cli.commands import file as file_cmd
from mammoth_cli.runtime import journal
from mammoth_cli.runtime.invocation import Invocation
from mammoth_cli.runtime.verify import with_verify


def _inv(command_id: str, **overrides: object) -> Invocation:
    return Invocation(command_id=command_id, **overrides)  # type: ignore[arg-type]


def _no_status(_dataset_id: int) -> tuple[str, None, None]:
    raise AssertionError("no dataset was made, so no status is read")


_WORKBOOK = {
    "file_id": 77,
    "name": "book.xlsx",
    "status": "action_needed",
    "action_needed": "sheet_selection_required",
    "sheets_info": [{"sheet_name": "Q1"}, {"sheet_name": "Q2"}],
}


def test_a_workbook_waiting_for_sheets_names_the_extract_command() -> None:
    data = file_cmd._upload_result([], _no_status, files=[_WORKBOOK])
    assert data["status"] == "needs_sheet_choice"
    assert data["files"][0]["sheets_info"] == ["Q1", "Q2"]
    assert data["next_command"] == 'mammoth file extract-sheets 77 --input \'{"sheets": ["Q1"]}\''
    assert "choose" in data["message"]


def test_a_password_protected_file_names_set_password() -> None:
    locked = {"file_id": 5, "name": "x.xlsx", "action_needed": "password_required"}
    data = file_cmd._upload_result([], _no_status, files=[locked])
    assert data["status"] == "needs_password"
    assert data["next_command"].startswith("mammoth file set-password 5 --input ./password.json")


def test_a_waiting_pdf_names_the_command_that_extracts_its_tables() -> None:
    pdf = {"file_id": 31, "name": "invoices.pdf", "status": "action_needed"}
    data = file_cmd._upload_result([], _no_status, files=[pdf])
    assert data["status"] == "no_dataset"
    assert data["next_command"] == file_cmd.extract_pdf_command(31)
    assert data["next_command"].startswith("mammoth file update 31 --input ")
    assert "Mammoth app" not in data["message"]
    assert "dataset create-from-pdf" in data["message"]


def test_a_pdf_with_no_explaining_file_keeps_the_pdf_message() -> None:
    data = file_cmd._upload_result([], _no_status, files=[])
    assert data["status"] == "no_dataset"


def test_need_action_by_header_cause_points_at_interpretation() -> None:
    info = {"need_action": "Header row"}
    data = file_cmd._upload_result([58], lambda _id: ("need_action", info, None))
    assert data["datasets"][0]["next_command"] == "mammoth dataset interpretation preview 58"


def _listed(*ids: int) -> Callable[[int], list[int] | str]:
    """The dataset's batch listing as plain data, read by the undo when it is planned."""
    return lambda _dataset: list(ids)


def test_append_undo_deletes_each_batch_newest_first() -> None:
    data = {"appended_to": 9, "batch_ids": [2, 3], "update_method": {"mode": "add"}}
    lines, reason = journal._append_undo(data, {"project": 9}, _listed(1, 2, 3)) or ([], None)
    assert [line["args"] for line in lines] == [[9, 3], [9, 2]]
    assert all(line["cmd"] == "batch delete" and line["flags"]["yes"] for line in lines)
    assert reason is None


def test_a_replace_upload_has_no_undo_and_says_why() -> None:
    data = {"appended_to": 9, "batch_ids": [2], "update_method": {"mode": "replace"}}
    lines, reason = journal._append_undo(data, {}, _listed(1, 2, 3)) or ([], None)
    assert lines == []
    assert reason == "It replaced the dataset's rows; the rows it replaced are not kept."


def test_a_replace_mode_read_from_the_stored_settings_refuses_undo() -> None:
    # No ``mode`` was passed: the result carries the mode the dataset already held.
    data = {
        "appended_to": 9,
        "batch_ids": [2],
        "update_method": {"mode": "replace", "effect": "Each new file replaces the rows."},
    }
    lines, reason = journal._append_undo(data, {}, _listed(1, 2, 3)) or ([], None)
    assert lines == [] and "replaced" in str(reason)


@pytest.mark.parametrize(
    "method", [None, {"mode": None, "effect": "Unknown."}, {"effect": "no mode"}]
)
def test_an_unknown_mode_refuses_undo_with_a_reason(method: Any) -> None:
    data = {"appended_to": 9, "batch_ids": [2], "update_method": method}
    if method is None:
        del data["update_method"]
    lines, reason = journal._append_undo(data, {}, _listed(1, 2, 3)) or ([], None)
    assert lines == []
    assert reason is not None and "not known" in reason


def test_unmatched_batches_alone_give_no_undo_and_say_so() -> None:
    data = {
        "appended_to": 9,
        "batch_ids": [],
        "unmatched_batch_ids": [5],
        "update_method": {"mode": "add"},
    }
    lines, reason = journal._append_undo(data, {}, _listed(1, 2, 3)) or ([], None)
    assert lines == [] and reason is not None and "none is deleted" in reason


def test_an_upload_that_is_not_an_append_has_no_batch_undo() -> None:
    assert journal._append_undo({"dataset_ids": [1]}, {}, _listed(1)) is None


def test_an_append_undo_that_would_empty_the_dataset_is_refused() -> None:
    data = {"appended_to": 9, "batch_ids": [2, 3], "update_method": {"mode": "add"}}
    lines, reason = journal._append_undo(data, {}, _listed(2, 3)) or ([], None)
    assert lines == []
    assert reason == WOULD_EMPTY.format([2, 3])


def test_an_append_undo_whose_batches_cannot_be_read_says_why() -> None:
    data = {"appended_to": 9, "batch_ids": [2], "update_method": {"mode": "add"}}
    lines, reason = journal._append_undo(data, {}, lambda _dataset: "HTTP 503") or ([], None)
    assert lines == []
    assert reason is not None and "(HTTP 503)" in reason


@pytest.mark.parametrize(
    "data",
    [
        {
            "status": "need_action",
            "datasets": [
                {
                    "id": 5,
                    "status": "need_action",
                    "next_command": "mammoth dataset file-settings get 5",
                }
            ],
        },
        {"status": "unhealthy", "datasets": [{"id": 5, "status": "unhealthy"}]},
        {
            "status": "needs_view",
            "datasets": [
                {"id": 5, "status": "needs_view", "next_command": "mammoth view create 5"}
            ],
        },
        {
            "status": "needs_sheet_choice",
            "message": "Choose sheets.",
            "datasets": [],
            "next_command": "mammoth file extract-sheets 7 --input '{}'",
        },
        {"status": "needs_password", "message": "Locked.", "datasets": []},
    ],
)
def test_upload_outcomes_that_wait_on_a_person_set_needs_user(data: dict[str, Any]) -> None:
    assert with_verify(data, _inv("file.upload"))["verify"]["needs_user"]


def test_needs_user_names_the_dataset_and_next_command() -> None:
    data = {
        "status": "need_action",
        "datasets": [
            {
                "id": 5,
                "name": "a.csv",
                "status": "need_action",
                "next_command": "mammoth dataset file-settings get 5",
            }
        ],
    }
    said = with_verify(data, _inv("file.upload"))["verify"]["needs_user"]
    assert "a.csv" in said and "mammoth dataset file-settings get 5" in said


def test_a_ready_upload_does_not_set_needs_user() -> None:
    data = {"status": "ready", "datasets": [{"id": 5, "status": "ready"}]}
    assert with_verify(data, _inv("file.upload"))["verify"]["needs_user"] is None


def test_a_dataset_list_with_need_action_entries_does_not_set_needs_user() -> None:
    data = {"datasets": [{"id": 5, "status": "need_action"}]}
    assert with_verify(data, _inv("dataset.list"))["verify"]["needs_user"] is None
    assert with_verify(data)["verify"]["needs_user"] is None


def test_a_schema_mismatched_append_is_a_failure_with_its_own_code() -> None:
    appended = {
        "failure": "schema_mismatch",
        "reason": "The server did not append the file: its columns do not match dataset 9's.",
        "next_step": "Fix the file and upload it again.",
        "kept_dataset_ids": [900],
        "rows_added": 0,
    }
    error = file_cmd._append_failed_error(9, None, appended)
    assert error.code == "schema_mismatch"
    assert error.exit_status == 1
    assert "do not match dataset 9" in error.message
    assert error.hint.startswith("Fix the file and upload it again.")
    assert "mammoth dataset schema-diff 9 900" in error.hint
    assert "mammoth batch create 9 900 --input" in error.hint
    assert error.details["kept_dataset_ids"] == [900]
    assert error.details["rows_added"] == 0


def test_an_append_that_ended_in_a_failed_status_stays_a_job_failure() -> None:
    error = file_cmd._append_failed_error(9, "error", {"append_failed": True})
    assert error.code == "job_failed"
