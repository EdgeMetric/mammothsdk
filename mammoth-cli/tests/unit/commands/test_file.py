"""Unit tests for the ``file`` command handlers."""

from __future__ import annotations

import json
import shlex
from pathlib import Path
from typing import Any

import pytest

from mammoth_cli.commands import file as file_cmd
from mammoth_cli.errors.envelope import CliError
from mammoth_cli.runtime.invocation import Invocation
from mammoth_cli.services import mapping
from mammoth_cli.services.testing import FakeMammothService
from mammoth_cli.testing import login_default_profile

_LIST = "mammoth.api.files.FilesAPI.list"
_GET = "mammoth.api.files.FilesAPI.get"
_UPDATE = "mammoth.api.files.FilesAPI.update"
_SET_PASSWORD = "mammoth.api.files.FilesAPI.set_password"
_EXTRACT_SHEETS = "mammoth.api.files.FilesAPI.extract_sheets"
_BULK_DELETE = "mammoth.api.files.FilesAPI.bulk_delete"
_UPLOAD = "mammoth.api.files.FilesAPI.upload"
_UPLOAD_RESULT = "mammoth.api.files.FilesAPI.upload_result"
_APPEND = "mammoth.api.appends.AppendsAPI.append"
_DATASET_GET = "mammoth.api.datasets.DatasetsAPI.get"
_UPLOAD_FOLDER = "mammoth.api.files.FilesAPI.upload_folder"


@pytest.fixture(autouse=True)
def _env_auth(isolated_cli_config: Path) -> None:
    """Authenticate every test with a saved default profile."""
    login_default_profile()


@pytest.fixture(autouse=True)
def _local_fixture_files(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Upload tests name local files; ``file upload`` checks they exist first."""
    monkeypatch.chdir(tmp_path)
    for name in ("a.csv", "b.csv", "customers.csv"):
        (tmp_path / name).write_text("h\n1\n", encoding="utf-8")
    return tmp_path


def _inv(command_id: str, **overrides: object) -> Invocation:
    return Invocation(command_id=command_id, **overrides)  # type: ignore[arg-type]


def test_list_with_no_input_passes_no_kwargs(fake_service: FakeMammothService) -> None:
    file_cmd.file_list(_inv("file.list"))
    assert fake_service.call_log == [(_LIST, {})]


def test_list_drops_the_raw_next_url_and_adds_paging(fake_service: FakeMammothService) -> None:
    fake_service.responses[_LIST] = {
        "files": [{"id": 1}, {"id": 2}],
        "next": "http://api.example/files?offset=2",
        "total": None,
    }
    data, _ = file_cmd.file_list(_inv("file.list"))
    assert "next" not in data
    assert "total" not in data
    assert data["paging"]["offset"] == 0
    assert data["paging"]["next_command"] is None


def test_list_full_page_names_the_next_page_as_a_command(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    fake_service.responses[_LIST] = {"files": [{"id": 1}, {"id": 2}], "next": "http://x/y"}
    doc = tmp_path / "in.json"
    doc.write_text(json.dumps({"limit": 2}), encoding="utf-8")
    data, _ = file_cmd.file_list(_inv("file.list", input_file=str(doc)))
    assert data["paging"]["next_offset"] == 2
    assert data["paging"]["next_command"].startswith("mammoth file list")
    assert "http" not in json.dumps(data)


def test_list_forwards_optional_fields(fake_service: FakeMammothService, tmp_path: Path) -> None:
    doc = tmp_path / "in.json"
    doc.write_text(
        json.dumps({"limit": 10, "offset": 5, "names": ["a.csv"], "statuses": ["ready"]}),
        encoding="utf-8",
    )
    file_cmd.file_list(_inv("file.list", input_file=str(doc)))
    assert fake_service.call_log == [
        (_LIST, {"limit": 10, "offset": 5, "names": ["a.csv"], "statuses": ["ready"]})
    ]


def test_get_uses_positional_file_id(fake_service: FakeMammothService) -> None:
    file_cmd.file_get(_inv("file.get", extra_args=["7"]))
    assert fake_service.call_log == [(_GET, {"file_id": 7})]


def test_get_without_file_id_is_usage_error(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        file_cmd.file_get(_inv("file.get"))
    assert excinfo.value.code == "missing_argument"


def test_get_invalid_file_id_is_usage_error(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        file_cmd.file_get(_inv("file.get", extra_args=["abc"]))
    assert excinfo.value.code == "invalid_argument"


def test_get_forwards_fields(fake_service: FakeMammothService, tmp_path: Path) -> None:
    doc = tmp_path / "in.json"
    doc.write_text(json.dumps({"fields": "id,name"}), encoding="utf-8")
    file_cmd.file_get(_inv("file.get", extra_args=["7"], input_file=str(doc)))
    assert fake_service.call_log == [(_GET, {"file_id": 7, "fields": "id,name"})]


def test_update_requires_patch_request(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        file_cmd.file_update(_inv("file.update", extra_args=["7"]))
    assert excinfo.value.code == "missing_field"


def test_update_forwards_patch_request(fake_service: FakeMammothService, tmp_path: Path) -> None:
    doc = tmp_path / "in.json"
    patch_request = {"patch": [{"op": "replace", "path": "password", "value": "secret"}]}
    doc.write_text(json.dumps({"patch_request": patch_request}), encoding="utf-8")
    file_cmd.file_update(_inv("file.update", extra_args=["7"], input_file=str(doc)))
    assert fake_service.call_log == [(_UPDATE, {"file_id": 7, "patch_request": patch_request})]


def _pdf_hint_inputs() -> list[str]:
    """The ``--input`` of every command the CLI prints to extract a PDF's tables."""
    printed = shlex.split(file_cmd.extract_pdf_command(7))
    hint = mapping._PDF_EXTRACTION_EXPIRED_HINT
    start = hint.index("--input '") + len("--input '")
    return [printed[printed.index("--input") + 1], hint[start : hint.index("'", start)]]


@pytest.mark.parametrize("given", _pdf_hint_inputs(), ids=["upload-next-command", "expired-hint"])
def test_each_printed_pdf_extraction_command_binds(
    fake_service: FakeMammothService, tmp_path: Path, given: str
) -> None:
    """An object value without filename is taken as typed (#520); the SDK names the file."""
    doc = tmp_path / "in.json"
    doc.write_text(given, encoding="utf-8")
    file_cmd.file_update(_inv("file.update", extra_args=["7"], input_file=str(doc)))
    [(symbol, kwargs)] = fake_service.call_log
    assert symbol == _UPDATE
    value = kwargs["patch_request"]["patch"][0]["value"]
    assert value["extraction_method"] == "tables_only"
    assert value["extract_full_document"] is True


def test_set_password_requires_password(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        file_cmd.file_set_password(
            _inv("file.set-password", extra_args=["7"], yes=True, confirm="7")
        )
    assert excinfo.value.code == "missing_field"


def test_set_password_blocked_without_confirmation(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    doc = tmp_path / "in.json"
    doc.write_text(json.dumps({"password": "s3cret"}), encoding="utf-8")
    with pytest.raises(CliError) as excinfo:
        file_cmd.file_set_password(
            _inv("file.set-password", extra_args=["7"], input_file=str(doc), output="json")
        )
    assert excinfo.value.code == "confirmation_required"
    assert fake_service.call_log == []


def test_set_password_target_mismatch(fake_service: FakeMammothService, tmp_path: Path) -> None:
    doc = tmp_path / "in.json"
    doc.write_text(json.dumps({"password": "s3cret"}), encoding="utf-8")
    with pytest.raises(CliError) as excinfo:
        file_cmd.file_set_password(
            _inv(
                "file.set-password",
                extra_args=["7"],
                input_file=str(doc),
                yes=True,
                confirm="8",
            )
        )
    assert excinfo.value.code == "confirmation_target_mismatch"
    assert fake_service.call_log == []


def test_set_password_proceeds_with_matching_confirm(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    doc = tmp_path / "in.json"
    doc.write_text(json.dumps({"password": "s3cret"}), encoding="utf-8")
    file_cmd.file_set_password(
        _inv("file.set-password", extra_args=["7"], input_file=str(doc), yes=True, confirm="7")
    )
    assert fake_service.call_log == [(_SET_PASSWORD, {"file_id": 7, "password": "s3cret"})]


def test_extract_sheets_requires_sheets(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        file_cmd.file_extract_sheets(_inv("file.extract-sheets", extra_args=["7"]))
    assert excinfo.value.code == "missing_field"


def test_extract_sheets_forwards_optional_flags(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    doc = tmp_path / "in.json"
    doc.write_text(
        json.dumps(
            {
                "sheets": ["Sheet1", "Sheet2"],
                "delete_file_after_extract": False,
                "combine_after_extract": True,
            }
        ),
        encoding="utf-8",
    )
    file_cmd.file_extract_sheets(_inv("file.extract-sheets", extra_args=["7"], input_file=str(doc)))
    assert fake_service.call_log == [
        (
            _EXTRACT_SHEETS,
            {
                "file_id": 7,
                "sheets": ["Sheet1", "Sheet2"],
                "delete_file_after_extract": False,
                "combine_after_extract": True,
            },
        )
    ]


def test_delete_blocked_without_confirmation(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        file_cmd.file_delete(_inv("file.delete", extra_args=["7"], output="json"))
    assert excinfo.value.code == "confirmation_required"
    assert fake_service.call_log == []


def test_bulk_delete_requires_file_ids(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        file_cmd.file_bulk_delete(_inv("file.bulk-delete", yes=True))
    assert excinfo.value.code == "missing_field"


def test_bulk_delete_blocked_without_confirmation(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    doc = tmp_path / "in.json"
    doc.write_text(json.dumps({"file_ids": [1, 2]}), encoding="utf-8")
    with pytest.raises(CliError) as excinfo:
        file_cmd.file_bulk_delete(_inv("file.bulk-delete", input_file=str(doc), output="json"))
    assert excinfo.value.code == "confirmation_required"
    assert fake_service.call_log == []


def test_bulk_delete_proceeds_with_yes(fake_service: FakeMammothService, tmp_path: Path) -> None:
    doc = tmp_path / "in.json"
    doc.write_text(json.dumps({"file_ids": [1, 2]}), encoding="utf-8")
    file_cmd.file_bulk_delete(_inv("file.bulk-delete", input_file=str(doc), yes=True))
    assert fake_service.call_log == [(_BULK_DELETE, {"file_ids": [1, 2]})]


def test_upload_uses_positional_paths(fake_service: FakeMammothService) -> None:
    fake_service.responses[_UPLOAD_RESULT] = {"dataset_ids": [], "errors": {}}
    file_cmd.file_upload(_inv("file.upload", extra_args=["a.csv", "b.csv"]))
    assert fake_service.call_log == [(_UPLOAD_RESULT, {"files": ["a.csv", "b.csv"]})]


def test_upload_uses_files_input_field_when_no_positional(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    doc = tmp_path / "in.json"
    doc.write_text(
        json.dumps(
            {
                "files": ["a.csv"],
                "folder_resource_id": "r1",
                "wait_for_completion": False,
                "timeout": 30,
            }
        ),
        encoding="utf-8",
    )
    file_cmd.file_upload(_inv("file.upload", input_file=str(doc)))
    assert fake_service.call_log == [
        (
            _UPLOAD,
            {
                "files": ["a.csv"],
                "folder_resource_id": "r1",
                "wait_for_completion": False,
                "timeout": 30,
            },
        )
    ]


def test_upload_with_no_files_is_a_usage_error(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        file_cmd.file_upload(_inv("file.upload"))
    assert excinfo.value.code == "missing_argument"
    assert excinfo.value.exit_status == 2
    assert fake_service.call_log == []


def test_upload_of_a_directory_points_at_upload_folder(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    (tmp_path / "docs").mkdir()
    with pytest.raises(CliError) as excinfo:
        file_cmd.file_upload(_inv("file.upload", extra_args=[str(tmp_path / "docs")]))
    assert "is a directory" in excinfo.value.message
    assert "file upload-folder" in (excinfo.value.hint or "")
    assert fake_service.call_log == []


def test_upload_with_append_to_ds_id_and_no_files_is_missing_argument(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    doc = tmp_path / "in.json"
    doc.write_text(json.dumps({"append_to_ds_id": 9}), encoding="utf-8")
    with pytest.raises(CliError) as excinfo:
        file_cmd.file_upload(_inv("file.upload", input_file=str(doc)))
    assert excinfo.value.code == "missing_argument"
    assert "files" in excinfo.value.message
    assert fake_service.call_log == []


@pytest.mark.parametrize(
    "fields",
    [
        {"override_target_schema": True},
        {"append_to_ds_id": 9, "override_target_schema": True, "wait_for_completion": False},
    ],
)
def test_override_target_schema_needs_an_append_and_the_wait(
    fake_service: FakeMammothService, tmp_path: Path, fields: dict[str, Any]
) -> None:
    doc = tmp_path / "in.json"
    doc.write_text(json.dumps(fields), encoding="utf-8")
    with pytest.raises(CliError) as excinfo:
        file_cmd.file_upload(_inv("file.upload", extra_args=["a.csv"], input_file=str(doc)))
    assert excinfo.value.code == "invalid_argument"
    assert excinfo.value.details["field"] == "override_target_schema"
    assert "replace" in (excinfo.value.hint or "")
    assert fake_service.call_log == []


def test_upload_reports_ready_dataset(fake_service: FakeMammothService) -> None:
    # The SDK waits and returns the new dataset id as a bare int; the handler
    # labels it and reports the status the platform holds for that dataset.
    fake_service.responses[_UPLOAD_RESULT] = {"dataset_ids": [303694], "errors": {}}
    fake_service.responses[_DATASET_GET] = {"dataset": {"id": 303694, "status": "ready"}}
    data, _ = file_cmd.file_upload(_inv("file.upload", extra_args=["a.csv"]))
    assert data == {
        "status": "ready",
        "dataset_ids": [303694],
        "datasets": [
            {
                "id": 303694,
                "status": "ready",
                "preview_error": "dataset 303694 has no view to preview",
            }
        ],
        "dataset_id": 303694,
    }
    assert fake_service.call_log[1] == (_DATASET_GET, {"dataset_id": 303694})


def test_upload_reports_need_action_instead_of_assuming_ready(
    fake_service: FakeMammothService,
) -> None:
    # A finished upload job can still leave the dataset in need_action (for
    # example an ambiguous date column); the envelope must say so and point at
    # the settings read, not claim a ready dataset.
    fake_service.responses[_UPLOAD_RESULT] = {"dataset_ids": [58], "errors": {}}
    fake_service.responses[_DATASET_GET] = {
        "dataset": {
            "id": 58,
            "status": "need_action",
            "status_info": {"need_action": "We need your input before we process this file"},
        }
    }
    data, _ = file_cmd.file_upload(_inv("file.upload", extra_args=["a.csv"]))
    assert data["status"] == "need_action"
    assert data["datasets"] == [
        {
            "id": 58,
            "status": "need_action",
            "status_info": {"need_action": "We need your input before we process this file"},
            "next_command": "mammoth dataset file-settings get 58",
        }
    ]


def test_upload_reports_ready_with_a_plausibility_message_as_needs_view(
    fake_service: FakeMammothService,
) -> None:
    # An all-text CSV comes back "ready" with the message below: its rows are
    # ingested but no view is created, and confirming settings does not create
    # one. `view create` does, so that is the route reported.
    fake_service.responses[_UPLOAD_RESULT] = {"dataset_ids": [74], "errors": {}}
    fake_service.responses[_DATASET_GET] = {
        "dataset": {
            "id": 74,
            "status": "ready",
            "status_info": {"ready": "This file has more than one plausible way to be read."},
        }
    }
    data, _ = file_cmd.file_upload(_inv("file.upload", extra_args=["customers.csv"]))
    assert data["status"] == "needs_view"
    assert data["datasets"][0]["next_command"] == "mammoth view create 74"


def test_upload_reports_multiple_dataset_ids(fake_service: FakeMammothService) -> None:
    fake_service.responses[_UPLOAD_RESULT] = {"dataset_ids": [11, 22], "errors": {}}
    fake_service.responses[_DATASET_GET] = {"dataset": {"status": "ready"}}
    data, _ = file_cmd.file_upload(_inv("file.upload", extra_args=["a.csv", "b.csv"]))
    assert data["dataset_ids"] == [11, 22]
    assert [(d["id"], d["status"]) for d in data["datasets"]] == [(11, "ready"), (22, "ready")]
    assert all("preview_error" in d for d in data["datasets"])


def _mixed_get(log: list[tuple[str, dict[str, Any]]]) -> dict[str, Any]:
    dataset_id = log[-1][1]["dataset_id"]
    if dataset_id == 11:
        return {"dataset": {"id": 11, "name": "good.csv", "status": "ready"}}
    return {
        "dataset": {
            "id": 22,
            "name": "empty.csv",
            "status": "error",
            "status_info": {"error": "The file is empty"},
        }
    }


def test_upload_of_one_good_and_one_empty_file_is_partial_with_the_reason(
    fake_service: FakeMammothService,
) -> None:
    fake_service.responses[_UPLOAD_RESULT] = {"dataset_ids": [11, 22], "errors": {}}
    fake_service.responses[_DATASET_GET] = _mixed_get
    data, _ = file_cmd.file_upload(_inv("file.upload", extra_args=["a.csv", "b.csv"]))
    assert data["partial"] is True
    assert data["status"] == "partial"
    assert [(d["id"], d["status"]) for d in data["datasets"]] == [(11, "ready"), (22, "error")]
    assert "The file is empty" in " ".join(data["warnings"])


def test_upload_with_a_refused_file_and_a_ready_one_is_partial(
    fake_service: FakeMammothService,
) -> None:
    fake_service.responses[_UPLOAD_RESULT] = {
        "dataset_ids": [11],
        "errors": {"unsupported": ["x.pbix"]},
    }
    fake_service.responses[_DATASET_GET] = _mixed_get
    data, _ = file_cmd.file_upload(_inv("file.upload", extra_args=["a.csv", "b.csv"]))
    assert data["partial"] is True
    assert data["refused_files"] == ["x.pbix"]


def test_upload_status_is_unknown_when_the_read_back_fails(
    fake_service: FakeMammothService,
) -> None:
    # The upload succeeded; a failed status read must not turn it into an
    # error or into a false "ready".
    fake_service.responses[_UPLOAD_RESULT] = {"dataset_ids": [7], "errors": {}}

    fake_service.responses[_DATASET_GET] = CliError(code="api_error", message="boom", exit_status=1)
    data, _ = file_cmd.file_upload(_inv("file.upload", extra_args=["a.csv"]))
    assert data["status"] == "unknown"
    assert data["datasets"] == [{"id": 7, "status": "unknown"}]


def test_upload_without_wait_returns_raw_handle(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    # With wait_for_completion=false the SDK returns a bare job id; the handler
    # passes it through unchanged rather than claiming a ready dataset.
    fake_service.responses[_UPLOAD] = 99
    doc = tmp_path / "in.json"
    doc.write_text(json.dumps({"files": ["a.csv"], "wait_for_completion": False}), encoding="utf-8")
    data, _ = file_cmd.file_upload(_inv("file.upload", input_file=str(doc)))
    assert data == 99


def test_upload_folder_requires_folder_path(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        file_cmd.file_upload_folder(_inv("file.upload-folder"))
    assert excinfo.value.code == "missing_argument"


def test_upload_folder_uses_positional_path(fake_service: FakeMammothService) -> None:
    file_cmd.file_upload_folder(_inv("file.upload-folder", extra_args=["/data/in"]))
    assert fake_service.call_log == [(_UPLOAD_FOLDER, {"folder_path": "/data/in"})]


def test_upload_folder_forwards_optional_fields(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    doc = tmp_path / "in.json"
    doc.write_text(
        json.dumps({"folder_path": "/data/in", "folder_resource_id": "r1", "timeout": 60}),
        encoding="utf-8",
    )
    file_cmd.file_upload_folder(_inv("file.upload-folder", input_file=str(doc)))
    assert fake_service.call_log == [
        (
            _UPLOAD_FOLDER,
            {"folder_path": "/data/in", "folder_resource_id": "r1", "timeout": 60},
        )
    ]


def test_upload_names_a_missing_local_file_before_any_request(
    fake_service: FakeMammothService,
) -> None:
    # A relative path from the wrong working directory used to surface as an
    # opaque ``api_error ValueError`` from the SDK; it is a usage error here.
    with pytest.raises(CliError) as excinfo:
        file_cmd.file_upload(_inv("file.upload", extra_args=["a.csv", "missing.csv"]))
    assert excinfo.value.code == "invalid_argument"
    assert "missing.csv" in excinfo.value.message
    assert excinfo.value.details["cwd"] == str(Path.cwd())
    assert fake_service.call_log == []


def test_upload_result_shows_what_mammoth_made_of_each_file(
    fake_service: FakeMammothService,
) -> None:
    fake_service.responses[_UPLOAD_RESULT] = {"dataset_ids": [84], "errors": {}}
    fake_service.responses["mammoth.api.datasets.DatasetsAPI.get"] = {
        "id": 84,
        "status": "ready",
    }
    fake_service.responses["mammoth.api.dataviews.DataviewsAPI.list"] = {
        "dataviews": [
            {
                "id": 81,
                "row_count": 4,
                "metadata": [
                    {"display_name": "id", "internal_name": "column_1", "type": "TEXT"},
                    {"display_name": "price", "internal_name": "column_2", "type": "TEXT"},
                ],
            }
        ]
    }
    fake_service.responses["mammoth.api.dataviews.DataviewsAPI.get_data"] = {
        "data": [
            {"column_1": "a", "column_2": "10.5"},
            {"column_1": "b", "column_2": "4"},
            {"column_1": "c", "column_2": "N/A"},
            {"column_1": "d", "column_2": "7"},
            {"column_1": "e", "column_2": "12"},
        ]
    }
    data, _ = file_cmd.file_upload(_inv("file.upload", extra_args=["a.csv"]))
    view = data["datasets"][0]["view"]
    assert view["view_id"] == 81
    assert view["columns"] == {"id": "TEXT", "price": "TEXT"}
    assert view["sample_rows"][0] == {"id": "a", "price": "10.5"}
    assert [w["issue"] for w in view["column_warnings"]] == ["numbers_stored_as_text"]
    # A price read as TEXT still counts as money: convert it, then add revenue.
    hint = view["before_dashboard"]["warnings"][0]
    assert hint["issue"] == "money_not_shown"
    assert hint["detail"].startswith("Convert price to NUMERIC first")


def test_an_upload_that_made_no_dataset_is_not_ready(fake_service: FakeMammothService) -> None:
    # #255: a PDF ends in action_needed with no dataset; it was reported ready and verified.
    from mammoth_cli.runtime.verify import with_verify

    fake_service.responses[_UPLOAD_RESULT] = {"dataset_ids": [], "errors": {}}
    data, _ = file_cmd.file_upload(_inv("file.upload", extra_args=["a.csv"]))
    assert data["status"] == "no_dataset"
    assert data["next_command"] == "mammoth file list"
    verify = with_verify(data)["verify"]
    assert verify["state"] == "no_dataset"
    assert "no dataset was made" in (verify["needs_user"] or "")


def test_upload_result_names_revenue_to_add_before_a_dashboard(
    fake_service: FakeMammothService,
) -> None:
    fake_service.responses[_UPLOAD_RESULT] = {"dataset_ids": [84], "errors": {}}
    fake_service.responses["mammoth.api.datasets.DatasetsAPI.get"] = {"id": 84, "status": "ready"}
    fake_service.responses["mammoth.api.dataviews.DataviewsAPI.list"] = {
        "dataviews": [
            {
                "id": 81,
                "row_count": 2,
                "metadata": [
                    {"display_name": "qty", "internal_name": "column_1", "type": "NUMERIC"},
                    {"display_name": "price", "internal_name": "column_2", "type": "NUMERIC"},
                ],
            }
        ]
    }
    fake_service.responses["mammoth.api.dataviews.DataviewsAPI.get_data"] = {
        "data": [{"column_1": 2, "column_2": 3.5}, {"column_1": 1, "column_2": 4}]
    }
    data, _ = file_cmd.file_upload(_inv("file.upload", extra_args=["a.csv"]))
    hint = data["datasets"][0]["view"]["before_dashboard"]
    assert [w["issue"] for w in hint["warnings"]] == ["money_not_shown"]
    assert '"expression": "qty * price"' in hint["warnings"][0]["fix"]
    assert hint["note"].startswith("Run these before you make a dashboard")
    assert "no chart" not in hint["warnings"][0]["detail"]


def test_upload_result_names_each_dataset_in_its_health_entry(
    isolated_cli_config: object, fake_service: FakeMammothService
) -> None:
    """Bug bash 2026-10-15: ``dataset_health`` after ``file upload`` had ``name: null``."""
    fake_service.responses[_UPLOAD_RESULT] = {"dataset_ids": [84], "errors": {}}
    fake_service.responses["mammoth.api.datasets.DatasetsAPI.get"] = {
        "id": 84,
        "name": "foo.csv",
        "status": "has_unstructured_data",
    }
    data, _ = file_cmd.file_upload(_inv("file.upload", extra_args=["a.csv"]))
    assert data["datasets"][0]["name"] == "foo.csv"
    from mammoth_cli.runtime.dataset_health import with_dataset_health

    assert with_dataset_health(data)["dataset_health"][0]["name"] == "foo.csv"


def _input_doc(tmp_path: Path, document: dict[str, Any]) -> Path:
    doc = tmp_path / "in.json"
    doc.write_text(json.dumps(document))
    return doc


def test_a_one_sheet_workbook_follows_its_extraction_to_the_dataset(
    fake_service: FakeMammothService, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # mammothsdk#374: the upload job ended before the server extracted the only sheet, so
    # the result said no_dataset (with PDF advice) while the dataset appeared seconds later.
    (tmp_path / "dates.xlsx").write_bytes(b"PK")
    monkeypatch.setattr(file_cmd, "_EXTRACT_PAUSE", 0.0)
    fake_service.responses[_UPLOAD_RESULT] = {
        "dataset_ids": [],
        "errors": {},
        "files": [{"file_id": 50, "name": "dates.xlsx", "status": "processed"}],
    }
    pages = iter(
        [
            {"files": [{"id": 50, "name": "dates.xlsx", "additional_info": {}}]},
            {
                "files": [
                    # An earlier upload of the same name is not this one's dataset.
                    {"id": 12, "name": "dates.xlsx", "additional_info": {"final_ds_id": 3}},
                    {"id": 50, "name": "dates.xlsx", "additional_info": {}},
                    {"id": 51, "name": "dates.xlsx", "additional_info": {"final_ds_id": 77}},
                ]
            },
        ]
    )
    fake_service.responses[_LIST] = lambda _log: next(pages)
    fake_service.responses[_DATASET_GET] = {"dataset": {"id": 77, "status": "ready"}}
    data, _ = file_cmd.file_upload(_inv("file.upload", extra_args=["dates.xlsx"]))
    assert data["dataset_ids"] == [77]
    assert data["status"] == "ready"


def test_a_workbook_that_made_no_dataset_gets_no_pdf_advice(
    fake_service: FakeMammothService, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "dates.xlsx").write_bytes(b"PK")
    monkeypatch.setattr(file_cmd, "_EXTRACT_PAUSE", 0.0)
    fake_service.responses[_UPLOAD_RESULT] = {
        "dataset_ids": [],
        "errors": {},
        "files": [{"file_id": 50, "name": "dates.xlsx", "status": "processing"}],
    }
    fake_service.responses[_LIST] = {"files": []}
    data, _ = file_cmd.file_upload(_inv("file.upload", extra_args=["dates.xlsx"]))
    assert data["status"] == "no_dataset"
    assert "PDF" not in data["message"]
    assert len([call for call in fake_service.call_log if call[0] == _LIST]) == 10


def test_the_extraction_wait_honours_timeout(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    (tmp_path / "dates.xlsx").write_bytes(b"PK")
    fake_service.responses[_UPLOAD_RESULT] = {
        "dataset_ids": [],
        "errors": {},
        "files": [{"file_id": 50, "name": "dates.xlsx", "status": "processing"}],
    }
    fake_service.responses[_LIST] = {"files": []}
    file_cmd.file_upload(_inv("file.upload", extra_args=["dates.xlsx"], timeout=0))
    assert len([call for call in fake_service.call_log if call[0] == _LIST]) == 1


def test_an_append_upload_does_not_follow_the_staging_dataset(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    # The dataset an extraction yields on an append is the staging one the backend deletes,
    # not the target: the file list must not be read to follow it.
    (tmp_path / "dates.xlsx").write_bytes(b"PK")
    fake_service.responses[_APPEND] = {
        "dataset_ids": [],
        "errors": {},
        "files": [{"file_id": 50, "name": "dates.xlsx", "status": "processing"}],
    }
    fake_service.responses[_LIST] = {
        "files": [{"id": 50, "name": "dates.xlsx", "additional_info": {"final_ds_id": 77}}]
    }
    doc = _input_doc(tmp_path, {"append_to_ds_id": 9})
    data, _ = file_cmd.file_upload(
        _inv("file.upload", extra_args=["dates.xlsx"], input_file=str(doc))
    )
    assert [call for call in fake_service.call_log if call[0] == _LIST] == []
    assert 77 not in data["dataset_ids"]


def test_extraction_boundary_and_duplicate_names_use_the_lowest_file_id(
    fake_service: FakeMammothService,
) -> None:
    files = [
        {"file_id": 60, "name": "a.xlsx"},
        {"file_id": 50, "name": "a.xlsx"},
    ]
    fake_service.responses[_LIST] = {
        "files": [
            {"id": 49, "name": "a.xlsx", "additional_info": {"final_ds_id": 1}},
            {"id": 50, "name": "a.xlsx", "additional_info": {"final_ds_id": 2}},
            {"id": 60, "name": "a.xlsx", "additional_info": {"final_ds_id": 3}},
        ]
    }
    found = file_cmd._follow_extracted_sheets(fake_service, files, 0)
    assert found == [2, 3]


def test_an_append_whose_mode_stayed_says_so_and_one_put_back_says_nothing() -> None:
    # A307: a mode asked for applies to that upload only; the SDK puts the old one back.
    kept = {"update_method": {"mode": "replace", "previous_mode": "add", "kept": "Still replace."}}
    restored = {"update_method": {"mode": "replace", "previous_mode": "add", "restored_to": "add"}}
    assert file_cmd._append_warnings(77, kept) == ["Still replace."]
    assert file_cmd._append_warnings(77, restored) == []
