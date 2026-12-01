"""A pipeline tool whose run outlasts the tool call answers that it is still running."""

import asyncio
from unittest.mock import AsyncMock, patch

import pytest
from mcp.server.mcpserver.exceptions import ToolError

from mammoth_mcp_server.consts import JobFields
from mammoth_mcp_server.tools.pipeline import (
    STAGING_OUTLASTED,
    run_in_one_draft,
    tidy_up,
    view_ids,
)

from .helpers import WORKSPACE, a_fake_api, as_caller, call_tool, run

PROJECT, DATASET, VIEW = 3, 5, 9
VIEW_PATH = f"/workspaces/{WORKSPACE}/projects/{PROJECT}/datasets/{DATASET}/dataviews/{VIEW}"
PIPELINE = f"{VIEW_PATH}/pipeline"
DRAFT = f"{VIEW_PATH}/draft-mode"
JOB = "/jobs/11"
# An empty page as the SDK's `PipelineExportsPaginated` reads it (`next` is required).
EMPTY_EXPORTS = {"limit": 10, "offset": 0, "next": "", "exports": []}
RUNNING = {"job": {"id": 11, "status": "processing", "response": {}}}
# A budget no test waits out, so a job that is still going outlasts the call.
SHORT_CALL = patch("mammoth_mcp_server.deadline.TOOL_CALL_SECONDS", 0.05)
STAGE = "mammoth_mcp_server.tools.pipeline.stage_steps"
CHANGE_DRAFT = "mammoth_mcp_server.tools.pipeline.change_draft"
IDS = {"workspace_id": WORKSPACE, "project_id": PROJECT, "dataset_id": DATASET, "view_id": VIEW}


def draft_operations(api: object) -> list[str]:
    return [api.body(sent)["draft_operation"] for sent in api.sent("POST", DRAFT)]  # type: ignore[attr-defined]


def a_view_whose_run_never_ends(api: object, draft_mode: str = "off") -> None:
    api.answer("GET", PIPELINE, {"draft_mode": draft_mode})  # type: ignore[attr-defined]
    api.answer("POST", DRAFT, {"draft_mode": "clean"})  # type: ignore[attr-defined]
    api.answer("POST", DRAFT, {"draft_mode": "dirty", "job": {"id": 11}})  # type: ignore[attr-defined]
    api.answer("PATCH", PIPELINE, {"job": {"id": 11}})  # type: ignore[attr-defined]
    api.answer("GET", JOB, RUNNING)  # type: ignore[attr-defined]
    # What the CLI reads around a write: the view, its tasks and its end-of-pipeline exports.
    api.answer("GET", VIEW_PATH, {"id": VIEW, "row_count": 1, "metadata": []})  # type: ignore[attr-defined]
    api.answer("GET", f"{PIPELINE}/tasks", {"tasks": []})  # type: ignore[attr-defined]
    api.answer("GET", f"{PIPELINE}/exports", EMPTY_EXPORTS)  # type: ignore[attr-defined]


class TestARunThatOutlastsTheToolCall:
    def test_the_draft_is_left_alone_while_its_run_goes_on(self) -> None:
        # Leaving draft mode now would land under the run.
        with a_fake_api() as api, as_caller(), SHORT_CALL:
            a_view_whose_run_never_ends(api)
            running = run(run_in_one_draft(view_ids(WORKSPACE, PROJECT, DATASET, VIEW), []))

        assert running is not None
        assert running[JobFields.JOB_ID] == 11
        assert draft_operations(api) == ["enter", "submit"]

    def test_adding_steps_answers_that_they_are_added_and_still_running(self) -> None:
        with a_fake_api() as api, as_caller(), SHORT_CALL:
            a_view_whose_run_never_ends(api)
            answer = call_tool("add_transformations", operations=[], **IDS)

        assert answer[JobFields.JOB_ID] == 11
        assert answer[JobFields.STATUS] == JobFields.PROCESSING
        assert "Do not add them again" in answer[JobFields.NOTE]
        assert draft_operations(api) == ["enter", "submit"]

    def test_running_the_pipeline_answers_that_the_run_is_still_going(self) -> None:
        with a_fake_api() as api, as_caller(), SHORT_CALL:
            a_view_whose_run_never_ends(api)
            answer = call_tool("run_pipeline", **IDS)

        assert answer[JobFields.JOB_ID] == 11
        assert answer[JobFields.STATUS] == JobFields.PROCESSING
        assert "Do not run it again" in answer[JobFields.NOTE]

    def test_running_a_draft_answers_that_the_run_is_still_going(self) -> None:
        with a_fake_api() as api, as_caller(), SHORT_CALL:
            api.answer("POST", DRAFT, {"draft_mode": "dirty", "job": {"id": 11}})
            api.answer("GET", JOB, RUNNING)
            api.answer("GET", PIPELINE, {"draft_mode": "dirty"})
            api.answer("GET", f"{PIPELINE}/tasks", {"tasks": []})
            answer = call_tool("manage_draft", action="run", **IDS)

        assert answer[JobFields.JOB_ID] == 11
        assert "Do not run it again" in answer[JobFields.NOTE]
        assert draft_operations(api) == ["submit"]


class TestStagingThatOutlastsTheToolCall:
    def test_it_drops_the_draft_and_does_not_say_the_steps_were_added(self) -> None:
        stuck = AsyncMock(side_effect=ToolError(STAGING_OUTLASTED))
        with a_fake_api() as api, as_caller(), patch(STAGE, stuck):
            a_view_whose_run_never_ends(api)
            with pytest.raises(ToolError, match="not run"):
                run(run_in_one_draft(view_ids(WORKSPACE, PROJECT, DATASET, VIEW), []))

        assert draft_operations(api) == ["enter", "discard", "exit"]

    def test_the_tool_reports_an_error_and_no_job_to_wait_on(self) -> None:
        stuck = AsyncMock(side_effect=ToolError(STAGING_OUTLASTED))
        with a_fake_api() as api, as_caller(), patch(STAGE, stuck):
            a_view_whose_run_never_ends(api)
            with pytest.raises(ToolError, match="not run"):
                call_tool("add_transformations", operations=[], **IDS)


def test_a_call_cut_off_while_staging_drops_the_draft_without_holding_up_the_stop() -> None:
    sent: list[str] = []

    async def change(_ids: dict[str, int], operation: str) -> dict[str, object]:
        if operation != "enter":
            await asyncio.sleep(0.01)
        sent.append(operation)
        return {}

    async def stuck(*_args: object) -> None:
        await asyncio.sleep(5)

    async def cut_off() -> None:
        with patch(CHANGE_DRAFT, change), patch(STAGE, stuck):
            staging = asyncio.create_task(run_in_one_draft({}, []))
            await asyncio.sleep(0)
            await asyncio.sleep(0)
            staging.cancel()
            with pytest.raises(asyncio.CancelledError):
                await staging
            assert sent == ["enter"], "the stop waited on the tidying"
            await asyncio.sleep(0.05)

    run(cut_off())

    assert sent == ["enter", "discard", "exit"]


def test_one_draft_operation_failing_does_not_skip_the_next() -> None:
    sent: list[str] = []

    async def change(_ids: dict[str, int], operation: str) -> dict[str, object]:
        sent.append(operation)
        raise ValueError("the route answered something odd")

    with patch(CHANGE_DRAFT, change):
        run(tidy_up({}, "discard", "exit"))

    assert sent == ["discard", "exit"]


def test_a_call_cut_off_mid_tidy_still_leaves_the_view_out_of_draft() -> None:
    """The hard stop cancels the call; the view must not stay half staged."""
    sent: list[str] = []

    async def slow_change(_ids: dict[str, int], operation: str) -> dict[str, object]:
        await asyncio.sleep(0.01)
        sent.append(operation)
        return {}

    async def cut_off() -> None:
        with patch(CHANGE_DRAFT, slow_change):
            tidying = asyncio.create_task(tidy_up({}, "discard", "exit"))
            await asyncio.sleep(0)
            tidying.cancel()
            with pytest.raises(asyncio.CancelledError):
                await tidying
            await asyncio.sleep(0.05)

    run(cut_off())

    assert sent == ["discard", "exit"]


def test_a_step_that_would_change_nothing_is_not_reported_as_added() -> None:
    # The CLI adds no task for a convert to the type the column already has, and says
    # `no_change`: the tool must not answer that the step was added.
    amount = {"display_name": "Amount", "internal_name": "column_1", "type": "NUMERIC"}
    convert = {"op": "convert", "conversions": [{"column": "Amount", "to_type": "NUMERIC"}]}
    with a_fake_api() as api, as_caller():
        api.answer("GET", PIPELINE, {"draft_mode": "off"})
        api.answer("POST", DRAFT, {"draft_mode": "clean"})
        api.answer("GET", VIEW_PATH, {"id": VIEW, "row_count": 1, "metadata": [amount]})
        api.answer("GET", f"{PIPELINE}/tasks", {"tasks": []})
        with pytest.raises(ToolError, match=r"Step 1 \(convert\) was not added"):
            call_tool("add_transformations", operations=[convert], **IDS)

    assert not [r for r in api.requests if r.method == "POST" and r.url.path.endswith("/tasks")]
    assert draft_operations(api) == ["enter", "discard", "exit"]
