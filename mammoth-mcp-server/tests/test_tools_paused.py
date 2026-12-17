"""A workspace whose month's results are used: the tool says why and where to go, as an error."""

import pytest
from mcp.server.mcpserver.exceptions import ToolError

from .helpers import WORKSPACE, a_fake_api, as_caller, call_tool

PROJECT, DATASET, VIEW = 3, 5, 9
DATASETS = f"/workspaces/{WORKSPACE}/projects/{PROJECT}/datasets"
VIEW_PATH = f"{DATASETS}/{DATASET}/dataviews/{VIEW}"
IDS = {"workspace_id": WORKSPACE, "project_id": PROJECT, "dataset_id": DATASET}
REASON = (
    "You've used this month's 1,000 results. Get Plus to keep going, or keep it in Mammoth:"
    " the table stays here and nothing is lost. Results start again on 1 Jan."
)
PLAN_PAGE = f"/#/workspaces/{WORKSPACE}/plan-selection"


def paused(code: str, message: str) -> dict[str, object]:
    """How Mammoth answers a paused delivery: the code, its headline and the reason in details."""
    return {"error_code": code, "message": message, "details": {"message": REASON}}


def test_a_paused_workspaces_get_data_answers_the_reason_and_the_plan_page_as_an_error() -> None:
    with a_fake_api() as api, as_caller():
        api.answer("GET", VIEW_PATH, {"id": VIEW, "name": "Sales", "metadata": []})
        api.answer(
            "POST",
            f"{VIEW_PATH}/data",
            paused("6730", "This month's results are used."),
            status=400,
        )
        with pytest.raises(ToolError) as refused:
            call_tool("get_data", view_id=VIEW, **IDS)

    said = str(refused.value)
    assert REASON in said
    assert PLAN_PAGE in said
    assert "Mammoth API error" in said


def test_a_pages_pause_on_a_tool_run_through_the_cli_gets_the_same_words() -> None:
    with a_fake_api() as api, as_caller():
        api.answer(
            "GET",
            f"{DATASETS}/{DATASET}",
            paused("6731", "This month's document pages are used."),
            status=400,
        )
        with pytest.raises(ToolError) as refused:
            call_tool("get_dataset", **IDS)

    said = str(refused.value)
    assert REASON in said
    assert PLAN_PAGE in said


def test_another_refusal_does_not_get_the_plan_page() -> None:
    with a_fake_api() as api, as_caller():
        api.answer("GET", VIEW_PATH, {"id": VIEW, "name": "Sales", "metadata": []})
        api.answer(
            "POST", f"{VIEW_PATH}/data", {"error_code": "4DSET001", "message": "Bad"}, status=400
        )
        with pytest.raises(ToolError) as refused:
            call_tool("get_data", view_id=VIEW, **IDS)

    assert "plan-selection" not in str(refused.value)
