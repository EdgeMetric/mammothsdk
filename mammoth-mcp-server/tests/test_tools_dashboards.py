"""What the dashboard tools make of an answer, and what they send for a dashboard."""

from typing import Any
from unittest.mock import patch

import pytest
from mcp.server.mcpserver.exceptions import ToolError

from mammoth_mcp_server.tools.dashboards import (
    dashboard_links,
    describe_unfinished_build,
    drop_the_rendered_page,
)

from .helpers import WORKSPACE, a_fake_api, as_caller, call_tool

DASHBOARD = "/dashboards/42"
GENERATE = "/dashboards/v3/generate"
SHORT_CALL = patch("mammoth_mcp_server.deadline.TOOL_CALL_SECONDS", 0.05)
BOARD: dict[str, Any] = {
    "id": 42,
    "title": "Sales",
    "url": "abc123",
    "engine": "v3",
    "was_published": False,
}
BUILT = {
    "job": {
        "id": 41,
        "status": "success",
        "response": {
            "id": 42,
            "title": "Sales",
            "message": "Built a sales board.",
            "tags": [],
            "url": "abc123",
            "canvas": {"pages": ["a whole canvas"]},
        },
    }
}
BUILDING = {"job": {"id": 41, "status": "processing", "response": {"id": 42}}}


class TestTheLinksAUserOpens:
    """Which link is which, without a dashboard: the engine decides both routes.

    A v3 board on the v2 viewer route draws an empty page, and the editor route
    on the viewer host bounces back to the viewer, so a link built on the wrong
    half of either pair looks like a working link and is not.
    """

    def test_a_current_dashboard_is_read_and_edited_on_the_v3_routes(self) -> None:
        links = dashboard_links({"id": 7, "url": "abc123", "engine": "v3"}, 3)

        assert links["share_url"].endswith("/#/dashboard-v3/abc123")
        assert links["editor_url"].endswith("/#/workspaces/3/publish/7")

    def test_an_older_dashboard_keeps_the_routes_its_engine_draws(self) -> None:
        links = dashboard_links({"id": 7, "url": "abc123", "engine": "v2"}, 3)

        assert links["share_url"].endswith("/#/dashboard/abc123")
        assert links["editor_url"].endswith("/#/workspaces/3/dashboard/7")

    def test_a_dashboard_naming_no_engine_is_read_as_the_older_one(self) -> None:
        # A null engine is a v2 row: v3 names itself.
        links = dashboard_links({"id": 7, "url": "abc123"}, 3)

        assert links["share_url"].endswith("/#/dashboard/abc123")

    def test_a_dashboard_with_no_link_of_its_own_is_given_none(self) -> None:
        # A build still going has no url yet, and half a link is worse than none.
        assert dashboard_links({"id": 7, "engine": "v3"}, 3)["share_url"] is None


class TestReadingADashboardBuiltOnTheOlderEngine:
    """The older engine answers with a whole rendered page; a model cannot use it.

    No dashboard the tools create carries those fields, so the payload is built
    here rather than fetched — otherwise the assertion would hold whether or not
    anything was dropped.
    """

    def test_the_rendered_page_and_its_messages_are_dropped(self) -> None:
        kept = drop_the_rendered_page(
            {
                "id": 7,
                "title": "An older dashboard",
                "html": "<html>" + "x" * 500_000 + "</html>",
                "messages": [{"role": "user", "content": "build me a dashboard"}],
                "url": "abc123",
            }
        )

        assert kept == {"id": 7, "title": "An older dashboard", "url": "abc123"}

    def test_a_dashboard_without_them_is_left_alone(self) -> None:
        current = {"id": 9, "title": "A current dashboard", "sources": [3]}

        assert drop_the_rendered_page(current) == current


class TestABuildStillGoing:
    """What a model is told when the wait runs out before the build is done."""

    def test_the_dashboard_being_built_is_named(self) -> None:
        job = {"id": 11, "status": "processing", "response": {"id": 42}}

        assert describe_unfinished_build(job) == {"id": 42, "status": "building"}

    def test_a_build_that_has_made_no_dashboard_yet_says_so(self) -> None:
        job = {"id": 11, "status": "processing", "response": None}

        assert describe_unfinished_build(job) == {"id": None, "status": "building"}


class TestListingDashboards:
    def test_the_dashboards_of_a_project_are_asked_for_by_its_id(self) -> None:
        with a_fake_api() as api, as_caller():
            api.answer("GET", "/dashboards", {"dashboards": [BOARD]})
            answer = call_tool("list_dashboards", workspace_id=WORKSPACE, project_id=3)

        [sent] = api.sent("GET", "/dashboards")
        assert sent.url.params["project_id"] == "3"
        assert answer == {"dashboards": [BOARD]}


class TestGeneratingADashboard:
    def generate(self, **arguments: object) -> Any:
        return call_tool(
            "generate_dashboard", workspace_id=WORKSPACE, view_id=5, intent="Sales", **arguments
        )

    def test_the_brief_is_sent_as_it_was_given(self) -> None:
        with a_fake_api() as api, as_caller():
            api.answer("POST", GENERATE, {"job_id": 41})
            api.answer("GET", "/jobs/41", BUILT)
            self.generate(style="presentation", title="Sales deck")

        [sent] = api.sent("POST", GENERATE)
        assert api.body(sent) == {
            "params": {
                "dataview_id": 5,
                "intent": "Sales",
                "format": "presentation",
                "title": "Sales deck",
            }
        }

    def test_a_finished_build_names_the_dashboard_and_its_links_and_not_its_canvas(self) -> None:
        with a_fake_api() as api, as_caller():
            api.answer("POST", GENERATE, {"job_id": 41})
            api.answer("GET", "/jobs/41", BUILT)
            answer = self.generate()

        assert answer["id"] == 42
        assert answer["status"] == "ready"
        assert answer["message"] == "Built a sales board."
        assert answer["share_url"].endswith("/#/dashboard-v3/abc123")
        assert answer["editor_url"].endswith("/#/workspaces/7/publish/42")
        assert "canvas" not in answer
        assert "verify" not in answer

    def test_a_build_still_going_names_its_dashboard(self) -> None:
        with a_fake_api() as api, as_caller(), SHORT_CALL:
            api.answer("POST", GENERATE, {"job_id": 41})
            api.answer("GET", "/jobs/41", BUILDING)
            answer = self.generate()

        assert answer == {"id": 42, "status": "building"}

    def test_a_style_that_is_not_one_is_refused_before_anything_is_built(self) -> None:
        with a_fake_api() as api, as_caller():
            api.answer("POST", GENERATE, {"job_id": 41})
            with pytest.raises(ToolError, match="format"):
                self.generate(style="poster")

        assert not api.sent("POST", GENERATE)

    def test_a_job_that_failed_says_why(self) -> None:
        failed = {"job": {"id": 41, "status": "failure", "response": {"error": "AI is off"}}}
        with a_fake_api() as api, as_caller():
            api.answer("POST", GENERATE, {"job_id": 41})
            api.answer("GET", "/jobs/41", failed)
            with pytest.raises(ToolError, match="AI is off"):
                self.generate()


class TestPublishingADashboard:
    def test_it_is_published_then_shared_with_the_audience_and_read_back(self) -> None:
        with a_fake_api() as api, as_caller():
            api.answer("GET", DASHBOARD, {**BOARD, "was_published": True})
            api.answer("POST", f"{DASHBOARD}/action", {})
            api.answer("POST", f"{DASHBOARD}/share", {})
            answer = call_tool(
                "publish_dashboard", workspace_id=WORKSPACE, dashboard_id=42, audience="public"
            )

        [action] = api.sent("POST", f"{DASHBOARD}/action")
        [share] = api.sent("POST", f"{DASHBOARD}/share")
        assert api.body(action) == {"action": "publish-presentation"}
        assert api.body(share) == {"params": {"auth": {"type_of_auth": "public"}}}
        assert answer["published"] is True
        assert answer["share_url"].endswith("/#/dashboard-v3/abc123")

    def test_an_audience_that_is_not_one_is_refused_before_anything_is_sent(self) -> None:
        with a_fake_api() as api, as_caller(), pytest.raises(ToolError, match="no audience"):
            call_tool("publish_dashboard", workspace_id=WORKSPACE, dashboard_id=42, audience="all")

        assert not api.requests
