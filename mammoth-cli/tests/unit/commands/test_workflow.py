"""Unit tests for the ``workflow`` command handlers."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from mammoth.exceptions import MammothAPIError

from mammoth_cli.commands import workflow as workflow_cmd
from mammoth_cli.errors.envelope import CliError
from mammoth_cli.runtime.invocation import Invocation
from mammoth_cli.services.mapping import map_sdk_exception
from mammoth_cli.services.testing import FakeMammothService
from mammoth_cli.testing import login_default_profile

_LIST = "mammoth.api.workflows.WorkflowsAPI.list"
_GET = "mammoth.api.workflows.WorkflowsAPI.get"
_GRAPH = "mammoth.api.workflows.WorkflowsAPI.graph"
_CLEANUP = "mammoth.api.workflows.WorkflowsAPI.cleanup"
_WS_DATASETS = "mammoth.api.workflows.WorkflowsAPI.workspace_datasets"
_WS_EXPORTS = "mammoth.api.workflows.WorkflowsAPI.workspace_exports"
_WS_SOURCES = "mammoth.api.workflows.WorkflowsAPI.workspace_sources"
_CREATE = "mammoth.api.workflows.WorkflowsAPI.create"
_UPDATE = "mammoth.api.workflows.WorkflowsAPI.update"
_DELETE = "mammoth.api.workflows.WorkflowsAPI.delete"
_PLAN = "mammoth.api.workflows.WorkflowsAPI.delete_plan"
_WAIT_JOBS = "mammoth.api.jobs.JobsAPI.wait_for_jobs"
_FROM_TEMPLATE = "mammoth.api.workflows.WorkflowsAPI.from_template"
_CANVAS = "mammoth.api.workflows.WorkflowsAPI.canvas"
_BLOCK_ADD = "mammoth.api.workflows.WorkflowsAPI.block_add"
_BLOCK_AUTH = "mammoth.api.workflows.WorkflowsAPI.block_auth"
_BLOCK_CONFIG = "mammoth.api.workflows.WorkflowsAPI.block_config"
_BLOCK_TYPE = "mammoth.api.workflows.WorkflowsAPI.block_type"


@pytest.fixture(autouse=True)
def _env_auth(isolated_cli_config: Path) -> None:
    """Authenticate every test with a saved default profile."""
    login_default_profile()


def _inv(command_id: str, **overrides: object) -> Invocation:
    return Invocation(command_id=command_id, **overrides)  # type: ignore[arg-type]


def _write(tmp_path: Path, payload: dict[str, object]) -> str:
    doc = tmp_path / "in.json"
    doc.write_text(json.dumps(payload), encoding="utf-8")
    return str(doc)


# -- list / read-only project-scoped commands --------------------------------


def test_list_requires_project(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        workflow_cmd.workflow_list(_inv("workflow.list"))
    assert excinfo.value.code == "project_required"


def test_list_passes_project(fake_service: FakeMammothService) -> None:
    workflow_cmd.workflow_list(_inv("workflow.list", project=180))
    assert fake_service.call_log == [(_LIST, {"project_id": 180})]


def test_get_uses_positional_workflow_id(fake_service: FakeMammothService) -> None:
    workflow_cmd.workflow_get(_inv("workflow.get", project=180, extra_args=["7"]))
    assert fake_service.call_log == [(_GET, {"workflow_id": 7, "project_id": 180})]


def test_get_without_workflow_id_is_usage_error(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        workflow_cmd.workflow_get(_inv("workflow.get", project=180))
    assert excinfo.value.code == "missing_argument"


def test_get_invalid_workflow_id_is_usage_error(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        workflow_cmd.workflow_get(_inv("workflow.get", project=180, extra_args=["nope"]))
    assert excinfo.value.code == "invalid_argument"


def test_graph_passes_project(fake_service: FakeMammothService) -> None:
    fake_service.responses[_GRAPH] = {
        "nodes": [{"id": "a"}, {"id": "b"}],
        "edges": [{"source": "a", "target": "b"}, {"source": "b", "target": "a"}],
    }
    data, _ = workflow_cmd.workflow_graph(_inv("workflow.graph", project=180))
    assert fake_service.call_log == [(_GRAPH, {"project_id": 180})]
    assert data["nodes"] == [{"id": "a"}, {"id": "b"}]
    assert data["cli_navigation"]["complete"] is True
    assert data["cli_navigation"]["nodes"] == [
        {"id": "a", "upstream": ["b"], "downstream": ["b"]},
        {"id": "b", "upstream": ["a"], "downstream": ["a"]},
    ]


def test_graph_marks_hidden_or_unauthorized_neighbors_incomplete(
    fake_service: FakeMammothService,
) -> None:
    fake_service.responses[_GRAPH] = {
        "nodes": [{"id": "a"}],
        "edges": [{"source": "a", "target": "hidden"}],
    }
    data, _ = workflow_cmd.workflow_graph(_inv("workflow.graph", project=180))

    assert data["cli_navigation"]["complete"] is False
    assert data["cli_navigation"]["hidden_regions"] == ["unresolved_edge_endpoint"]
    assert data["cli_navigation"]["edges"] == []


def test_graph_unknown_shape_is_preserved_with_incomplete_navigation(
    fake_service: FakeMammothService,
) -> None:
    fake_service.responses[_GRAPH] = {"graph_payload": {"opaque": True}}
    data, _ = workflow_cmd.workflow_graph(_inv("workflow.graph", project=180))

    assert data["graph_payload"] == {"opaque": True}
    assert data["cli_navigation"] == {
        "nodes": [],
        "edges": [],
        "complete": False,
        "hidden_regions": ["unknown_shape"],
    }


def test_graph_navigation_uses_free_namespace_without_overwriting_backend_keys(
    fake_service: FakeMammothService,
) -> None:
    fake_service.responses[_GRAPH] = {
        "cli_navigation": {"backend": 1},
        "cli_navigation_v1": {"backend": 2},
        "nodes": [],
        "edges": [],
    }
    data, _ = workflow_cmd.workflow_graph(_inv("workflow.graph", project=180))

    assert data["cli_navigation"] == {"backend": 1}
    assert data["cli_navigation_v1"] == {"backend": 2}
    assert data["cli_navigation_v2"]["complete"] is True


def test_cleanup_passes_project(fake_service: FakeMammothService) -> None:
    workflow_cmd.workflow_cleanup(_inv("workflow.cleanup", project=180, yes=True))
    assert fake_service.call_log == [(_CLEANUP, {"project_id": 180})]


def test_workspace_datasets_passes_project(fake_service: FakeMammothService) -> None:
    workflow_cmd.workflow_workspace_datasets(_inv("workflow.workspace-datasets", project=180))
    assert fake_service.call_log == [(_WS_DATASETS, {"project_id": 180})]


def test_workspace_exports_passes_project(fake_service: FakeMammothService) -> None:
    workflow_cmd.workflow_workspace_exports(_inv("workflow.workspace-exports", project=180))
    assert fake_service.call_log == [(_WS_EXPORTS, {"project_id": 180})]


def test_workspace_sources_passes_project(fake_service: FakeMammothService) -> None:
    workflow_cmd.workflow_workspace_sources(_inv("workflow.workspace-sources", project=180))
    assert fake_service.call_log == [(_WS_SOURCES, {"project_id": 180})]


# -- create --------------------------------------------------------------


def test_create_uses_positional_name(fake_service: FakeMammothService) -> None:
    workflow_cmd.workflow_create(_inv("workflow.create", project=180, extra_args=["Pipeline"]))
    assert fake_service.call_log == [(_CREATE, {"name": "Pipeline", "project_id": 180})]


def test_create_requires_name(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        workflow_cmd.workflow_create(_inv("workflow.create", project=180))
    assert excinfo.value.code == "missing_argument"


def test_create_forwards_optional_fields(fake_service: FakeMammothService, tmp_path: Path) -> None:
    input_file = _write(
        tmp_path,
        {"name": "Pipeline", "shape": "full", "purpose": "ETL", "seed_datasource_id": 9},
    )
    workflow_cmd.workflow_create(_inv("workflow.create", project=180, input_file=input_file))
    assert fake_service.call_log == [
        (
            _CREATE,
            {
                "name": "Pipeline",
                "project_id": 180,
                "shape": "full",
                "purpose": "ETL",
                "seed_datasource_id": 9,
            },
        )
    ]


# -- update --------------------------------------------------------------


def test_update_requires_a_field(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        workflow_cmd.workflow_update(_inv("workflow.update", project=180, extra_args=["7"]))
    assert excinfo.value.code == "missing_field"


def test_update_forwards_fields(fake_service: FakeMammothService, tmp_path: Path) -> None:
    input_file = _write(tmp_path, {"name": "New", "notes": "n"})
    workflow_cmd.workflow_update(
        _inv("workflow.update", project=180, extra_args=["7"], input_file=input_file)
    )
    assert fake_service.call_log == [
        (_UPDATE, {"workflow_id": 7, "project_id": 180, "name": "New", "notes": "n"})
    ]


def test_update_without_workflow_id_is_usage_error(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        workflow_cmd.workflow_update(_inv("workflow.update", project=180))
    assert excinfo.value.code == "missing_argument"


# -- delete ----------------------------------------------------------------


def test_delete_blocked_without_confirmation(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        workflow_cmd.workflow_delete(
            _inv("workflow.delete", project=180, extra_args=["7"], output="json")
        )
    assert excinfo.value.code == "confirmation_required"
    assert fake_service.call_log == []


def _plan(*items: dict[str, object], blocked: object = None) -> dict[str, object]:
    return {"workflow_id": 7, "name": "W", "blocked": blocked, "items": list(items)}


def _item(key: str, kind: str, checked: bool = True, **extra: object) -> dict[str, object]:
    return {
        "key": key,
        "kind": kind,
        "name": key,
        "checked": checked,
        "locked_by": None,
        "follows": [],
        **extra,
    }


def _delete(fake_service: FakeMammothService, tmp_path: Path, doc: dict | None = None):  # type: ignore[no-untyped-def]
    kwargs: dict[str, object] = {"project": 180, "extra_args": ["7"], "yes": True}
    if doc is not None:
        kwargs["input_file"] = _write(tmp_path, doc)
    return workflow_cmd.workflow_delete(_inv("workflow.delete", **kwargs))


def _sent(fake_service: FakeMammothService) -> list[str]:
    return next(kw["trash"] for sym, kw in fake_service.call_log if sym == _DELETE)


def test_delete_sends_default_ticked_keys_and_waits(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    fake_service.responses[_PLAN] = _plan(
        _item("view:1", "steps"),
        _item("dataset:2", "result"),
        _item("dashboard:3", "dashboard", checked=False, follows=["view:1"]),
        _item("automation:4", "schedule", follows=["view:1"]),
        _item("dataset:5", "input", checked=False),
        _item("view:6", "steps", locked_by="Other"),
    )
    fake_service.responses[_DELETE] = {
        "workflow_id": 7,
        "trashed": 4,
        "kept_steps": 0,
        "job_ids": [9],
    }
    data, _ = _delete(fake_service, tmp_path)
    assert _sent(fake_service) == ["view:1", "dataset:2", "dashboard:3", "automation:4"]
    assert (_WAIT_JOBS, {"job_ids": [9], "timeout": 600}) in [
        (s, {**kw, "timeout": 600}) for s, kw in fake_service.call_log
    ]
    assert data["trashed"] == 4
    assert {k["key"]: k["reason"] for k in data["kept"]} == {
        "dataset:5": "inputs stay unless trash_inputs is set",
        "view:6": "used by workflow Other",
    }


@pytest.mark.parametrize(
    ("item_type", "key", "kind"),
    [
        ("dataview", "view:1", "steps"),
        ("dataset", "dataset:1", "result"),
        ("dashboard", "dashboard:1", "dashboard"),
        ("automation", "automation:1", "schedule"),
    ],
)
def test_delete_reports_items_the_job_could_not_trash(
    fake_service: FakeMammothService, tmp_path: Path, item_type: str, key: str, kind: str
) -> None:
    fake_service.responses[_PLAN] = _plan(_item(key, kind), _item("dataset:2", "result"))
    fake_service.responses[_DELETE] = {
        "trashed": [key, "dataset:2"],
        "kept_steps": [],
        "job_ids": [9],
    }
    failed = {
        "id": 1,
        "type": item_type,
        "name": "Sales",
        "error_code": "TRASH_DEPENDENT_BLOCK",
        "information": "Another view uses it.",
    }
    fake_service.responses[_WAIT_JOBS] = {
        "jobs": [{"id": 9, "status": "success", "response": {"failed": [failed]}}]
    }
    data, _ = _delete(fake_service, tmp_path)
    assert data["partial"] is True
    assert data["failed"] == [failed]
    assert data["trashed"] == ["dataset:2"]
    assert data["warnings"][0] == f"{key} (Sales) was not moved to the Trash: Another view uses it."
    assert "may show as their own workflow" in data["warnings"][1]


def test_delete_reports_every_failed_item_of_every_job(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    keys = ["view:1", "dataset:2", "dashboard:3", "view:4"]
    fake_service.responses[_PLAN] = _plan(*(_item(key, "steps") for key in keys))
    fake_service.responses[_DELETE] = {"trashed": keys, "kept_steps": [], "job_ids": [9, 10]}
    first = {"id": 1, "type": "dataview", "information": "A."}
    second = {"id": 2, "type": "dataset", "information": "B."}
    third = {"id": 3, "type": "dashboard", "information": "C."}
    fake_service.responses[_WAIT_JOBS] = {
        "jobs": [
            {"id": 9, "response": {"failed": [first, second]}},
            {"id": 10, "response": {"failed": [third]}},
        ]
    }
    data, _ = _delete(fake_service, tmp_path)
    assert data["failed"] == [first, second, third]
    assert data["trashed"] == ["view:4"]
    assert data["warnings"][:3] == [
        "view:1 was not moved to the Trash: A.",
        "dataset:2 was not moved to the Trash: B.",
        "dashboard:3 was not moved to the Trash: C.",
    ]


def test_delete_failure_without_text_names_its_code(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    fake_service.responses[_PLAN] = _plan(_item("view:1", "steps"))
    fake_service.responses[_DELETE] = {"trashed": ["view:1"], "job_ids": [9]}
    failed = {"id": 1, "type": "dataview", "error_code": "BLOCKED", "information": {"a": 1}}
    fake_service.responses[_WAIT_JOBS] = {"jobs": [{"id": 9, "response": {"failed": [failed]}}]}
    data, _ = _delete(fake_service, tmp_path)
    assert data["warnings"][0] == "view:1 was not moved to the Trash: BLOCKED."


def test_delete_kept_steps_are_explained_and_clean_delete_is_quiet(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    fake_service.responses[_PLAN] = _plan(_item("view:1", "steps"))
    fake_service.responses[_DELETE] = {"trashed": [], "kept_steps": ["Sales"], "job_ids": []}
    data, _ = _delete(fake_service, tmp_path, {"keep_steps": True})
    assert data["warnings"][0] == "Kept steps show as their own workflow after the delete: Sales."
    assert "View 1 stayed: keep_steps is set." in data["warnings"]
    assert "partial" not in data
    fake_service.responses[_DELETE] = {"trashed": ["view:1"], "kept_steps": [], "job_ids": [9]}
    fake_service.responses[_WAIT_JOBS] = {
        "jobs": [{"id": 9, "response": {"succeeded": [{"id": 1}], "failed": []}}]
    }
    data, _ = _delete(fake_service, tmp_path)
    assert "warnings" not in data
    assert "partial" not in data


def test_delete_trash_inputs_and_keep_steps(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    fake_service.responses[_PLAN] = _plan(
        _item("view:1", "steps"),
        _item("dataset:2", "result"),
        _item("dashboard:3", "dashboard", follows=["view:1"]),
        _item("automation:4", "schedule", follows=["view:1"]),
        _item("dataset:5", "input", checked=False),
        _item("automation:8", "schedule"),
    )
    fake_service.responses[_DELETE] = {"job_ids": []}
    _delete(fake_service, tmp_path, {"trash_inputs": True})
    assert _sent(fake_service) == [
        "view:1",
        "dataset:2",
        "dashboard:3",
        "automation:4",
        "dataset:5",
        "automation:8",
    ]
    fake_service.call_log.clear()
    _delete(fake_service, tmp_path, {"keep_steps": True})
    # steps and result stay, so the dashboard and the schedule that follow them stay too
    assert _sent(fake_service) == ["automation:8"]


def test_delete_dashboard_goes_with_any_trashed_step(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    fake_service.responses[_PLAN] = _plan(
        _item("view:1", "steps"),
        _item("view:2", "steps", locked_by="Other"),
        _item("dashboard:3", "dashboard", checked=False, follows=["view:1", "view:2"]),
        _item("dashboard:4", "dashboard", follows=["view:2"]),
    )
    fake_service.responses[_DELETE] = {"job_ids": []}
    _delete(fake_service, tmp_path)
    assert _sent(fake_service) == ["view:1", "dashboard:3"]


def test_delete_explicit_trash_checked_against_plan(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    fake_service.responses[_PLAN] = _plan(
        _item("view:1", "steps"), _item("view:6", "steps", locked_by="Other")
    )
    fake_service.responses[_DELETE] = {"job_ids": []}
    _delete(fake_service, tmp_path, {"trash": ["view:1"]})
    assert _sent(fake_service) == ["view:1"]
    for bad in (["view:6"], ["view:99"]):
        with pytest.raises(CliError) as excinfo:
            _delete(fake_service, tmp_path, {"trash": bad})
        assert excinfo.value.code == "invalid_input"
    with pytest.raises(CliError):
        _delete(fake_service, tmp_path, {"trash": [], "keep_steps": True})
    with pytest.raises(CliError):
        _delete(fake_service, tmp_path, {"bogus": True})


def test_delete_blocked_plan_is_a_conflict(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    fake_service.responses[_PLAN] = _plan(blocked={"code": "X", "message": "A run is in progress."})
    with pytest.raises(CliError) as excinfo:
        _delete(fake_service, tmp_path)
    assert excinfo.value.code == "conflict"
    assert "run is in progress" in excinfo.value.message
    assert all(sym != _DELETE for sym, _ in fake_service.call_log)


def test_delete_old_server_falls_back_to_plain_delete(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    fake_service.responses[_PLAN] = map_sdk_exception(
        MammothAPIError("nf", status_code=404, response_body={"detail": "Not Found"})
    )
    fake_service.responses[_DELETE] = {"deleted": True}
    data, _ = _delete(fake_service, tmp_path)
    assert fake_service.call_log[-1] == (_DELETE, {"workflow_id": 7, "project_id": 180})
    assert data["delete_plan"] == "unavailable"


def test_delete_missing_workflow_is_not_a_fallback(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    fake_service.responses[_PLAN] = map_sdk_exception(
        MammothAPIError(
            "nf", status_code=404, response_body={"detail": "Not Found", "error_code": "4WKFL404"}
        )
    )
    with pytest.raises(CliError) as excinfo:
        _delete(fake_service, tmp_path)
    assert excinfo.value.code == "resource_not_found"
    assert all(sym != _DELETE for sym, _ in fake_service.call_log)


def test_delete_409_has_steps_gets_an_actionable_error(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    fake_service.responses[_PLAN] = map_sdk_exception(
        MammothAPIError("nf", status_code=404, response_body={"detail": "Not Found"})
    )
    fake_service.responses[_DELETE] = map_sdk_exception(
        MammothAPIError(
            "x",
            status_code=409,
            response_body={"error_code": "4WKFL310", "message": "WORKFLOW_HAS_STEPS"},
        )
    )
    with pytest.raises(CliError) as excinfo:
        _delete(fake_service, tmp_path)
    assert excinfo.value.code == "conflict"
    assert "still has steps" in excinfo.value.message
    assert "workflow delete-plan" in (excinfo.value.hint or "")


# -- from-template -----------------------------------------------------------


def test_from_template_requires_workflow_name(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    input_file = _write(tmp_path, {})
    with pytest.raises(CliError) as excinfo:
        workflow_cmd.workflow_from_template(
            _inv("workflow.from-template", project=180, extra_args=["3"], input_file=input_file)
        )
    assert excinfo.value.code == "missing_argument"


def test_from_template_requires_template_id(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        workflow_cmd.workflow_from_template(_inv("workflow.from-template", project=180))
    assert excinfo.value.code == "missing_argument"


def test_from_template_uses_positional_name_and_input_template_id(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    input_file = _write(tmp_path, {"workflow_name": "Copy"})
    workflow_cmd.workflow_from_template(
        _inv("workflow.from-template", project=180, extra_args=["3"], input_file=input_file)
    )
    assert fake_service.call_log == [
        (_FROM_TEMPLATE, {"template_id": 3, "workflow_name": "Copy", "project_id": 180})
    ]


def test_from_template_name_from_input_field(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    input_file = _write(tmp_path, {"workflow_name": "Copy"})
    workflow_cmd.workflow_from_template(
        _inv("workflow.from-template", project=180, extra_args=["3"], input_file=input_file)
    )
    assert fake_service.call_log == [
        (_FROM_TEMPLATE, {"template_id": 3, "workflow_name": "Copy", "project_id": 180})
    ]


# -- canvas ------------------------------------------------------------------


def test_canvas_requires_canvas_state(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        workflow_cmd.workflow_canvas(_inv("workflow.canvas", project=180, extra_args=["7"]))
    assert excinfo.value.code == "missing_field"


def test_canvas_forwards_state(fake_service: FakeMammothService, tmp_path: Path) -> None:
    input_file = _write(tmp_path, {"canvas_state": {"nodes": []}})
    workflow_cmd.workflow_canvas(
        _inv("workflow.canvas", project=180, extra_args=["7"], input_file=input_file)
    )
    assert fake_service.call_log == [
        (_CANVAS, {"workflow_id": 7, "canvas_state": {"nodes": []}, "project_id": 180})
    ]


# -- block.add -----------------------------------------------------------


def test_block_add_requires_block_type(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        workflow_cmd.workflow_block_add(_inv("workflow.block.add", project=180, extra_args=["7"]))
    assert excinfo.value.code == "missing_field"


def test_block_add_forwards_optional_fields(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    input_file = _write(
        tmp_path,
        {
            "block_type": "source",
            "display_name": "Source A",
            "connection_type": "s3",
            "position_hint": {"x": 1, "y": 2},
        },
    )
    workflow_cmd.workflow_block_add(
        _inv("workflow.block.add", project=180, extra_args=["7"], input_file=input_file)
    )
    assert fake_service.call_log == [
        (
            _BLOCK_ADD,
            {
                "workflow_id": 7,
                "block_type": "source",
                "project_id": 180,
                "display_name": "Source A",
                "connection_type": "s3",
                "position_hint": {"x": 1, "y": 2},
            },
        )
    ]


# -- block.auth ------------------------------------------------------------


def test_block_auth_uses_two_positionals(fake_service: FakeMammothService, tmp_path: Path) -> None:
    input_file = _write(tmp_path, {"auth_data": {"token": "t"}})
    workflow_cmd.workflow_block_auth(
        _inv(
            "workflow.block.auth",
            project=180,
            extra_args=["7", "3"],
            input_file=input_file,
            yes=True,
            confirm="3",
        )
    )
    assert fake_service.call_log == [
        (
            _BLOCK_AUTH,
            {
                "workflow_id": 7,
                "block_id": 3,
                "auth_data": {"token": "t"},
                "project_id": 180,
            },
        )
    ]


def test_block_auth_requires_block_id(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        workflow_cmd.workflow_block_auth(_inv("workflow.block.auth", project=180, extra_args=["7"]))
    assert excinfo.value.code == "missing_argument"


def test_block_auth_requires_auth_data(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        workflow_cmd.workflow_block_auth(
            _inv("workflow.block.auth", project=180, extra_args=["7", "3"])
        )
    assert excinfo.value.code == "missing_field"


# -- block.config ----------------------------------------------------------


def test_block_config_uses_two_positionals(fake_service: FakeMammothService) -> None:
    workflow_cmd.workflow_block_config(
        _inv("workflow.block.config", project=180, extra_args=["7", "3"])
    )
    assert fake_service.call_log == [
        (_BLOCK_CONFIG, {"workflow_id": 7, "block_id": 3, "project_id": 180})
    ]


def test_block_config_requires_block_id(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        workflow_cmd.workflow_block_config(
            _inv("workflow.block.config", project=180, extra_args=["7"])
        )
    assert excinfo.value.code == "missing_argument"


# -- block.type ------------------------------------------------------------


def test_block_type_uses_two_positionals_and_field(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    input_file = _write(tmp_path, {"connection_type": "gcs"})
    workflow_cmd.workflow_block_type(
        _inv("workflow.block.type", project=180, extra_args=["7", "3"], input_file=input_file)
    )
    assert fake_service.call_log == [
        (
            _BLOCK_TYPE,
            {"workflow_id": 7, "block_id": 3, "connection_type": "gcs", "project_id": 180},
        )
    ]


def test_block_type_requires_connection_type(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        workflow_cmd.workflow_block_type(
            _inv("workflow.block.type", project=180, extra_args=["7", "3"])
        )
    assert excinfo.value.code == "missing_field"


def test_delete_that_leaves_views_names_each_one_and_the_commands(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    fake_service.responses[_PLAN] = _plan(
        _item("view:11", "steps", name="Budget vs actual · budget"),
        _item("view:12", "steps", name="Budget vs actual · actuals", locked_by="Other"),
        _item("dataset:5", "input", checked=False),
    )
    fake_service.responses[_DELETE] = {"trashed": [], "kept_steps": [], "job_ids": []}
    data, _ = _delete(fake_service, tmp_path, {"keep_steps": True})
    warnings = data["warnings"]
    assert any(
        "View 11 (Budget vs actual · budget) stayed: keep_steps is set." in w for w in warnings
    )
    assert any(
        "View 12 (Budget vs actual · actuals) stayed: used by workflow Other." in w
        for w in warnings
    )
    assert any("new workflow named after its input file" in w for w in warnings)
    assert (
        "Delete the remaining views with: mammoth view delete 11 --project 180 --yes." in warnings
    )
    assert data["delete_check"]["commands"] == ["mammoth view delete 11 --project 180 --yes"]
    assert [v["view_id"] for v in data["delete_check"]["views_remaining"]] == ["11", "12"]
    assert data["delete_check"]["notes"] == warnings


def test_delete_that_could_not_trash_a_view_gives_its_command(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    fake_service.responses[_PLAN] = _plan(_item("view:1", "steps"))
    fake_service.responses[_DELETE] = {"trashed": ["view:1"], "job_ids": [9]}
    failed = {"id": 1, "type": "dataview", "information": "Busy."}
    fake_service.responses[_WAIT_JOBS] = {"jobs": [{"id": 9, "response": {"failed": [failed]}}]}
    data, _ = _delete(fake_service, tmp_path)
    assert data["delete_check"]["commands"] == ["mammoth view delete 1 --project 180 --yes"]


def test_delete_that_leaves_only_inputs_has_no_view_caveat(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    fake_service.responses[_PLAN] = _plan(
        _item("view:1", "steps"), _item("dataset:5", "input", checked=False)
    )
    fake_service.responses[_DELETE] = {"trashed": ["view:1"], "kept_steps": [], "job_ids": [9]}
    fake_service.responses[_WAIT_JOBS] = {"jobs": [{"id": 9, "response": {"failed": []}}]}
    data, _ = _delete(fake_service, tmp_path)
    assert "delete_check" not in data
    assert "warnings" not in data
