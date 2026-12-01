"""`create_view` answers with the new view, not the run that built it."""

from typing import Any

from mammoth_mcp_server.server import mcp_server, register_tools

from .helpers import WORKSPACE, a_fake_api, as_caller, run

PROJECT, DATASET, VIEW, COPIED_FROM = 3, 5, 8644, 8600
PROJECT_PATH = f"/workspaces/{WORKSPACE}/projects/{PROJECT}"
VIEWS = f"{PROJECT_PATH}/datasets/{DATASET}/dataviews"
# What Mammoth answered for a copy of a view with one step (a dev server, 28 Oct 2026).
COPIED = {
    "taskwise_execution_result": {
        "2797": {"status": "DONE", "task_id": 2797, "error_details": None, "params": {}}
    },
    "has_error": False,
    "tables_to_be_dropped": [],
    "dataview_id": VIEW,
    "context": {
        "context_type": "run_pending_updates",
        "ram_size": 15.25,
        "cpu_count": 2,
        "instance_type": "r6a.large",
    },
}
# The view as Mammoth reads it back once it exists, and the project's answer to
# "which dataset is this view of".
THE_VIEW = {"id": VIEW, "name": "Scratch", "ds_id": DATASET, "metadata": []}
OF_THE_DATASET = {"resource": {"id": COPIED_FROM, "dataset": {"id": DATASET, "name": "Sales"}}}


def create(tasks: list[dict[str, Any]] | None = None) -> dict:
    """Create a view called Scratch; with `tasks`, as a copy of a view whose steps they are."""
    # `name` is the tool's own argument, so it cannot go through call_tool.
    register_tools()
    arguments: dict[str, Any] = {
        "workspace_id": WORKSPACE,
        "project_id": PROJECT,
        "dataset_id": DATASET,
        "name": "Scratch",
    }
    with a_fake_api() as api, as_caller():
        api.answer("POST", VIEWS, COPIED)
        api.answer("GET", f"{VIEWS}/{VIEW}", THE_VIEW)
        if tasks is not None:
            arguments["copy_from_view_id"] = COPIED_FROM
            api.answer("GET", f"{PROJECT_PATH}/resources/dataview/{COPIED_FROM}", OF_THE_DATASET)
            api.answer("GET", f"{VIEWS}/{VIEW}/pipeline/tasks", {"tasks": tasks})
        result = run(mcp_server.call_tool("create_view", arguments)).structured_content
    return dict(result)


def test_a_copy_answers_with_the_new_view_alone() -> None:
    created = create([{"id": 2797, "transform_status": "DONE", "reference_errors": []}])

    assert set(created) == {"dataview_id", "mammoth_url"}
    assert created["dataview_id"] == VIEW


def test_a_view_made_without_a_copy_answers_with_the_new_view_alone() -> None:
    created = create()

    assert set(created) == {"dataview_id", "mammoth_url"}
    assert created["dataview_id"] == VIEW


def test_a_copy_whose_steps_failed_says_so() -> None:
    created = create([{"id": 2797, "transform_status": "ERROR", "reference_errors": []}])

    assert created["dataview_id"] == VIEW
    assert "get_pipeline" in created["next_step"]
