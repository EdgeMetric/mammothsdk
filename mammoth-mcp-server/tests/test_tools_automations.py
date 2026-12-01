"""What an automation task needs, as Mammoth itself says it, and the automation tools."""

import pytest
from mcp.server.mcpserver.exceptions import ToolError

from .helpers import WORKSPACE, a_fake_api, as_caller, call_tool

PROJECT = 3
AUTOMATIONS = f"/workspaces/{WORKSPACE}/projects/{PROJECT}/automations"
CAPABILITIES = f"{AUTOMATIONS}/capabilities"
AUTOMATION_ID = 12
AUTOMATION = f"{AUTOMATIONS}/{AUTOMATION_ID}"
WEEKLY = {"id": AUTOMATION_ID, "name": "Weekly refresh", "status": "active"}
IDS = {"workspace_id": WORKSPACE, "project_id": PROJECT}
ALERT = {
    "task_type": "send_an_alert",
    "summary": "Email recipients with the selected views attached as CSV files.",
    "required_fields": ["alert_type", "recipients", "subject", "attachments"],
    "optional_fields": ["message"],
    "options": {},
}
SCHEDULE = {"condition_type": "schedule", "summary": "At a time.", "fields": ["start_at"]}


def test_a_task_types_schema_is_what_mammoth_says_it_takes() -> None:
    # Mammoth builds this from the schemas it checks a create with, so it
    # cannot go stale the way a written example does.
    with a_fake_api() as api, as_caller():
        api.answer("GET", CAPABILITIES, {"tasks": [ALERT], "conditions": [SCHEDULE]})
        schema = call_tool(
            "get_schema",
            kind="automation",
            of="send_an_alert",
            workspace_id=WORKSPACE,
            project_id=PROJECT,
        )

    assert schema == {"task": ALERT, "conditions": [SCHEDULE]}


def test_an_automation_schema_names_the_project_it_is_for() -> None:
    # Mammoth answers it per project, so the call needs one.
    with (
        a_fake_api() as api,
        as_caller(),
        pytest.raises(ToolError, match="project_id"),
    ):
        call_tool("get_schema", kind="automation", of="send_an_alert", workspace_id=WORKSPACE)

    assert not api.requests


def test_an_unknown_task_type_names_the_ones_there_are() -> None:
    with a_fake_api() as api, as_caller():
        api.answer("GET", CAPABILITIES, {"tasks": [ALERT], "conditions": []})
        with pytest.raises(ToolError, match="send_an_alert"):
            call_tool(
                "get_schema",
                kind="automation",
                of="send_a_fax",
                workspace_id=WORKSPACE,
                project_id=PROJECT,
            )


class TestTheAutomationTools:
    def test_a_created_automation_is_reported_without_the_cli_read_back(self) -> None:
        alert = {
            "task_type": "send_an_alert",
            "details": {
                "alert_type": "email",
                "recipients": ["ops@example.com"],
                "subject": "Weekly",
                "attachments": {"dataview_ids": [9]},
            },
        }
        weekly = {
            "condition_type": "at_specific_time",
            "details": {"interval": 1, "start_at": "2027-01-01T09:00:00"},
        }
        with a_fake_api() as api, as_caller():
            api.answer("POST", AUTOMATIONS, WEEKLY)
            api.answer("GET", AUTOMATION, {"automation": WEEKLY})
            answer = call_tool(
                "create_automation",
                name="Weekly refresh",
                tasks=[alert],
                conditions=[weekly],
                **IDS,
            )

        [sent] = api.sent("POST", AUTOMATIONS)
        assert api.body(sent)["conditions"][0]["condition_type"] == "at_specific_time"
        assert answer["id"] == AUTOMATION_ID
        assert not {"verify", "state", "automation_id"} & set(answer)

    def test_the_list_is_the_automations_alone(self) -> None:
        with a_fake_api() as api, as_caller():
            api.answer("GET", AUTOMATIONS, {"automations": [WEEKLY]})
            answer = call_tool("list_automations", **IDS)

        # The CLI's one-line `summary` of each is not part of what this tool reports.
        assert answer == {"automations": [WEEKLY]}

    def test_an_automation_is_reported_without_the_route_wrapper(self) -> None:
        with a_fake_api() as api, as_caller():
            api.answer("GET", AUTOMATION, {"automation": WEEKLY})
            answer = call_tool("get_automation", automation_id=AUTOMATION_ID, **IDS)

        assert answer == WEEKLY

    def test_a_rename_and_a_suspend_are_one_change_each(self) -> None:
        suspended = {**WEEKLY, "name": "Daily refresh", "status": "suspended"}
        with a_fake_api() as api, as_caller():
            api.answer("PATCH", AUTOMATION, {})
            api.answer("GET", AUTOMATION, {"automation": suspended})
            answer = call_tool(
                "update_automation",
                automation_id=AUTOMATION_ID,
                name="Daily refresh",
                active=False,
                **IDS,
            )

        details, status = (api.body(sent)["patch"][0] for sent in api.sent("PATCH", AUTOMATION))
        assert (details["path"], details["value"]["name"]) == ("details", "Daily refresh")
        assert (status["path"], status["value"]) == ("status", "suspend")
        assert answer == suspended

    def test_deleting_one_leaves_the_rest_listed(self) -> None:
        with a_fake_api() as api, as_caller():
            api.answer("POST", f"{AUTOMATION}/trash", {})
            api.answer("GET", AUTOMATION, {"automation": {**WEEKLY, "status": "trashed"}})
            api.answer("GET", AUTOMATIONS, {"automations": []})
            answer = call_tool("delete_automation", automation_id=AUTOMATION_ID, **IDS)

        assert answer == {"automations": []}
