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


def _a_file_made(api: FakeApi, url: str = LINK) -> None:
    job = {
        "id": 41,
        "status": "success",
        "response": {"url": url, "trigger_id": 7},
        "path": EXPORTS,
        "operation": "add_export",
        "created_at": "2026-12-17T11:00:07",
        "last_updated_at": "2026-12-17T11:00:09",
    }
    api.answer("POST", EXPORTS, {"job": job})
    api.answer("GET", "/jobs/41", {"job": job})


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
