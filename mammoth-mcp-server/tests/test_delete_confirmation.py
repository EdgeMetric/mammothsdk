"""Every tool that deletes asks first: the first call changes nothing and says what would go.

The shape is `delete_views`'s (tests/test_tools_undo.py): the first call answers
`goes_with_them` and sends no write; a second call with `confirmed` does the delete.
The SDK client and the tool are real; only the HTTP transport is a fake, as in the
other tool tests.
"""

from typing import Any

import pytest

from mammoth_mcp_server.appends import record_batch_modes

from .helpers import WORKSPACE, FakeApi, a_fake_api, a_fake_store, as_caller, call_tool

PROJECT, DATASET, VIEW = 3, 5, 9
PROJECT_PATH = f"/workspaces/{WORKSPACE}/projects/{PROJECT}"
VIEW_PATH = f"{PROJECT_PATH}/datasets/{DATASET}/dataviews/{VIEW}"
IDS = {"workspace_id": WORKSPACE, "project_id": PROJECT}
VIEW_IDS = {**IDS, "dataset_id": DATASET, "view_id": VIEW}
DONE = {"job": {"id": 41, "status": "success", "response": {}}}
WRITES = ("POST", "PUT", "PATCH", "DELETE")


def nothing_was_written(api: FakeApi) -> bool:
    return not [request for request in api.requests if request.method in WRITES]


def asked(answer: dict[str, Any]) -> dict[str, Any]:
    """The first answer of every delete: nothing deleted, what would go, and what to do."""
    assert answer["deleted"] == []
    assert "confirmed=true" in answer["next_step"]
    goes: dict[str, Any] = answer["goes_with_them"]
    return goes


class TestDashboard:
    BOARD = {"id": 7, "title": "Sales", "engine": "v3", "was_published": True, "url": "abc"}

    def test_the_first_call_moves_nothing_and_names_it_and_the_second_trashes_it(self) -> None:
        with a_fake_api() as api, as_caller():
            api.answer("GET", "/dashboards/7", self.BOARD)
            api.answer("POST", "/dashboards/7/trash", {"job": {"id": 41}})
            api.answer("GET", "/jobs/41", DONE)
            first = call_tool("delete_dashboard", workspace_id=WORKSPACE, dashboard_id=7)
            assert nothing_was_written(api)
            second = call_tool(
                "delete_dashboard", workspace_id=WORKSPACE, dashboard_id=7, confirmed=True
            )

        assert asked(first)["dashboard"] == {"id": 7, "title": "Sales", "was_published": True}
        assert second["trashed"] == 7
        assert len(api.sent("POST", "/dashboards/7/trash")) == 1


class TestAutomation:
    PATH = f"{PROJECT_PATH}/automations"
    WEEKLY = {"id": 12, "name": "Weekly refresh", "status": "active"}

    def test_the_first_call_moves_nothing_and_names_it_and_the_second_trashes_it(self) -> None:
        with a_fake_api() as api, as_caller():
            api.answer("GET", f"{self.PATH}/12", {"automation": self.WEEKLY})
            api.answer("POST", f"{self.PATH}/12/trash", {})
            api.answer("GET", self.PATH, {"automations": []})
            first = call_tool("delete_automation", automation_id=12, **IDS)
            assert nothing_was_written(api)
            second = call_tool("delete_automation", automation_id=12, confirmed=True, **IDS)

        assert asked(first)["automation"] == self.WEEKLY
        assert second == {"automations": []}
        assert len(api.sent("POST", f"{self.PATH}/12/trash")) == 1


class TestExport:
    EXPORTS = f"{VIEW_PATH}/pipeline/exports"
    SENDS = {"id": 61, "dataview_id": VIEW, "handler_type": "sftp", "status": "executed"}

    def test_the_first_call_deletes_nothing_and_names_it_and_the_second_deletes_it(self) -> None:
        with a_fake_api() as api, as_caller():
            api.answer(
                "GET",
                self.EXPORTS,
                {"limit": 50, "offset": 0, "next": "", "exports": [self.SENDS]},
            )
            api.answer("DELETE", f"{self.EXPORTS}/61", {})
            first = call_tool("delete_export", export_id=61, **VIEW_IDS)
            assert nothing_was_written(api)
            second = call_tool("delete_export", export_id=61, confirmed=True, **VIEW_IDS)

        [export] = asked(first)["exports"]
        assert (export["id"], export["handler_type"]) == (61, "sftp")
        assert "exports" in second
        assert len(api.sent("DELETE", f"{self.EXPORTS}/61")) == 1


class TestFile:
    FILE = f"{PROJECT_PATH}/files/12"
    READ = {"file": {"id": 12, "name": "orders.csv", "additional_info": {"final_ds_id": DATASET}}}

    def test_the_first_call_deletes_nothing_and_names_it_and_the_second_deletes_it(self) -> None:
        with a_fake_api() as api, as_caller():
            api.answer("GET", self.FILE, self.READ)
            api.answer("DELETE", self.FILE, {"job": {"id": 41}})
            api.answer("GET", "/jobs/41", DONE)
            first = call_tool("delete_file", file_id=12, **IDS)
            assert nothing_was_written(api)
            second = call_tool("delete_file", file_id=12, confirmed=True, **IDS)

        assert asked(first)["file"]["name"] == "orders.csv"
        assert second["deleted_file"] == 12
        assert len(api.sent("DELETE", self.FILE)) == 1


class TestTransformationStep:
    TASKS = f"{VIEW_PATH}/pipeline/tasks"
    STEPS = [
        {"id": 101, "sequence": 1, "status": "executed", "params": {"TASK_KEY": "MATH"}},
        {"id": 102, "sequence": 2, "status": "executed", "params": {"TASK_KEY": "MATH"}},
    ]

    def test_the_first_call_deletes_nothing_and_lists_it_and_the_steps_after_it(self) -> None:
        with a_fake_api() as api, as_caller():
            api.answer("GET", self.TASKS, {"tasks": self.STEPS})
            api.answer("DELETE", f"{self.TASKS}/101", {"job": {"id": 31}})
            api.answer(
                "GET",
                "/jobs/31",
                {"job": {"id": 31, "status": "success", "response": {"future_id": 21}}},
            )
            api.answer(
                "GET",
                "/jobs/21",
                {"job": {"id": 21, "status": "success", "response": {"has_error": False}}},
            )
            api.answer("GET", f"{VIEW_PATH}/pipeline", {"draft_mode": "off", "state": "ready"})
            api.answer("GET", VIEW_PATH, {"id": VIEW, "metadata": []})
            first = call_tool("delete_transformation_step", step_id=101, **VIEW_IDS)
            assert nothing_was_written(api)
            call_tool("delete_transformation_step", step_id=101, confirmed=True, **VIEW_IDS)

        goes = asked(first)
        assert goes["step"]["id"] == 101
        assert [step["id"] for step in goes["steps_after_it"]] == [102]
        assert len(api.sent("DELETE", f"{self.TASKS}/101")) == 1

    def test_a_step_the_view_does_not_have_is_refused_before_anything_is_sent(self) -> None:
        with a_fake_api() as api, as_caller():
            api.answer("GET", self.TASKS, {"tasks": self.STEPS})
            with pytest.raises(Exception, match="no step 999"):
                call_tool("delete_transformation_step", step_id=999, **VIEW_IDS)

        assert nothing_was_written(api)


class TestWorkflow:
    WORKFLOW = f"{PROJECT_PATH}/workflows/41"
    PLAN = {
        "workflow_id": 41,
        "name": "Month end",
        "blocked": None,
        "items": [{"key": "dashboard:7", "kind": "dashboard", "name": "Sales"}],
    }

    def test_the_first_call_deletes_nothing_and_lists_the_plan_and_the_second_deletes(self) -> None:
        with a_fake_api() as api, as_caller():
            api.answer("GET", f"{self.WORKFLOW}/delete-plan", self.PLAN)
            api.answer("POST", f"{self.WORKFLOW}/delete", {"workflow_id": 41, "job_ids": []})
            first = call_tool("delete_workflow", workflow_id=41, **IDS)
            assert nothing_was_written(api)
            second = call_tool("delete_workflow", workflow_id=41, confirmed=True, **IDS)

        assert asked(first)["workflow"] == self.PLAN
        assert second == {"deleted": 41}
        assert len(api.sent("POST", f"{self.WORKFLOW}/delete")) == 1


class TestBatches:
    BATCHES = f"{PROJECT_PATH}/datasets/{DATASET}/batches"
    LISTED = {"batches": [{"id": 1, "name": "jan.csv"}, {"id": 2, "name": "feb.csv"}]}

    def test_the_first_call_removes_nothing_and_lists_the_batches_and_the_second_removes(
        self,
    ) -> None:
        dataset = {"dataset": {"id": DATASET, "stats": {"row_count": 20}}}
        with a_fake_api() as api, a_fake_store(), as_caller():
            api.answer("GET", self.BATCHES, self.LISTED)
            api.answer("GET", f"{PROJECT_PATH}/datasets/{DATASET}", dataset)
            api.answer("DELETE", self.BATCHES, {})
            from .helpers import run

            run(record_batch_modes(WORKSPACE, DATASET, [2], "add"))
            first = call_tool("undo", what="batch", dataset_id=DATASET, batch_ids=[2], **IDS)
            assert nothing_was_written(api)
            second = call_tool(
                "undo", what="batch", dataset_id=DATASET, batch_ids=[2], confirmed=True, **IDS
            )

        goes = asked(first)
        assert [batch["id"] for batch in goes["batches"]] == [2]
        assert goes["dataset_rows"] == 20
        assert second["removed"] == [2]
        assert len(api.sent("DELETE", self.BATCHES)) == 1
