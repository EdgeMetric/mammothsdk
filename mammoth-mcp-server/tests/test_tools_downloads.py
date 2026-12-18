"""`download_view`: a link to a file of the view's rows, Parquet by default."""

from typing import Any

import pytest
from mcp.server.mcpserver.exceptions import ToolError

from .helpers import WORKSPACE, FakeApi, a_fake_api, as_caller, call_tool

PROJECT, DATASET, VIEW = 3, 5, 9
EXPORTS = (
    f"/workspaces/{WORKSPACE}/projects/{PROJECT}/datasets/{DATASET}/dataviews/{VIEW}"
    "/pipeline/exports"
)
IDS = {"workspace_id": WORKSPACE, "project_id": PROJECT, "dataset_id": DATASET, "view_id": VIEW}
LINK = "https://files.example.com/temp_export.parquet?sig=abc"


def _a_file_made(
    api: FakeApi, url: str = LINK, delete_status: int = 200, saved_export: bool = True
) -> None:
    response: dict[str, Any] = {"url": url}
    if saved_export:
        response["trigger_id"] = 7
    job = {
        "id": 41,
        "status": "success",
        "response": response,
        "path": EXPORTS,
        "operation": "add_export",
        "created_at": "2026-12-17T11:00:07",
        "last_updated_at": "2026-12-17T11:00:09",
    }
    api.answer("POST", EXPORTS, {"job": job})
    api.answer("GET", "/jobs/41", {"job": job})
    api.answer("DELETE", f"{EXPORTS}/7", {"message": "no"}, status=delete_status)


def _target_sent(api: FakeApi) -> dict[str, Any]:
    [sent] = api.sent("POST", EXPORTS)
    target: dict[str, Any] = api.body(sent)["target_properties"]
    return target


def test_a_download_with_no_format_asks_mammoth_for_a_parquet_file() -> None:
    with a_fake_api() as api, as_caller():
        _a_file_made(api)
        answer = call_tool("download_view", **IDS)

    assert _target_sent(api)["file_type"] == "parquet"
    assert _target_sent(api)["file"].endswith(".parquet")
    assert answer == {"url": LINK, "file_type": "parquet"}


def test_another_format_is_asked_for_as_named() -> None:
    with a_fake_api() as api, as_caller():
        _a_file_made(api, "https://files.example.com/temp_export.csv?sig=abc")
        answer = call_tool("download_view", file_type="csv", **IDS)

    assert _target_sent(api)["file_type"] == "csv"
    assert answer["file_type"] == "csv"


def test_a_format_mammoth_does_not_download_is_refused_before_anything_is_made() -> None:
    with a_fake_api() as api, as_caller(), pytest.raises(ToolError, match="parquet"):
        call_tool("download_view", file_type="docx", **IDS)

    assert not api.sent("POST", EXPORTS)


def test_the_export_made_for_the_file_is_deleted_so_the_views_export_list_does_not_grow() -> None:
    with a_fake_api() as api, as_caller():
        _a_file_made(api)
        first = call_tool("download_view", **IDS)
        second = call_tool("download_view", **IDS)

    # Each call made one export and removed the one it made: none are left over.
    assert len(api.sent("POST", EXPORTS)) == 2
    assert len(api.sent("DELETE", f"{EXPORTS}/7")) == 2
    assert first == second == {"url": LINK, "file_type": "parquet"}


def test_an_export_that_cannot_be_deleted_is_named_and_the_link_is_still_returned() -> None:
    with a_fake_api() as api, as_caller():
        _a_file_made(api, delete_status=500)
        answer = call_tool("download_view", **IDS)

    assert answer["url"] == LINK
    assert "id 7" in str(answer["note"])


def test_a_one_off_file_that_saved_no_export_deletes_nothing_and_adds_no_note() -> None:
    # A one-off S3 file export saves no export on the view, so the job names none.
    with a_fake_api() as api, as_caller():
        _a_file_made(api, saved_export=False)
        answer = call_tool("download_view", **IDS)

    assert api.sent("DELETE", f"{EXPORTS}/7") == []
    assert answer == {"url": LINK, "file_type": "parquet"}
