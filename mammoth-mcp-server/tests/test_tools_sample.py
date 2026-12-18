"""`load_sample`: the sample dataset goes into a project once, not once per call."""

from unittest.mock import patch

from .helpers import WORKSPACE, a_fake_api, as_caller, call_tool

PROJECT = 3
DATASETS = f"/workspaces/{WORKSPACE}/projects/{PROJECT}/datasets"
SAMPLE_FLOW = f"/workspaces/{WORKSPACE}/projects/{PROJECT}/sample-flow"
SAMPLE = {"id": 55, "name": "Sample data - amazon"}
OTHER = {"id": 8, "name": "Orders"}
SHORT_CALL = patch("mammoth_mcp_server.deadline.TOOL_CALL_SECONDS", 0.05)


def test_the_first_call_imports_the_sample_and_returns_its_id_after_the_job_ends() -> None:
    with a_fake_api() as api, as_caller():
        api.answer("GET", DATASETS, {"datasets": [OTHER]})
        api.answer("GET", DATASETS, {"datasets": [OTHER, SAMPLE]})
        api.answer("POST", SAMPLE_FLOW, {"name": "Sample data - amazon.csv", "job_id": 41})
        api.answer("GET", "/jobs/41", {"job": {"id": 41, "status": "success", "response": {}}})
        answer = call_tool("load_sample", workspace_id=WORKSPACE, project_id=PROJECT)

    assert answer["dataset_id"] == 55
    assert answer["created"] is True
    assert len(api.sent("POST", SAMPLE_FLOW)) == 1


def test_a_second_call_returns_the_same_id_and_imports_nothing() -> None:
    with a_fake_api() as api, as_caller():
        api.answer("GET", DATASETS, {"datasets": [OTHER, SAMPLE]})
        answer = call_tool("load_sample", workspace_id=WORKSPACE, project_id=PROJECT)

    assert answer["dataset_id"] == 55
    assert answer["created"] is False
    assert api.sent("POST", SAMPLE_FLOW) == []


def test_an_import_that_outlasts_the_call_hands_back_the_job_not_a_second_import() -> None:
    with a_fake_api() as api, as_caller(), SHORT_CALL:
        api.answer("GET", DATASETS, {"datasets": []})
        api.answer("POST", SAMPLE_FLOW, {"name": "Sample data - amazon.csv", "job_id": 41})
        api.answer("GET", "/jobs/41", {"job": {"id": 41, "status": "processing"}})
        answer = call_tool("load_sample", workspace_id=WORKSPACE, project_id=PROJECT)

    assert answer["job_id"] == 41
    assert answer["status"] == "processing"
    assert "dataset_id" not in answer
