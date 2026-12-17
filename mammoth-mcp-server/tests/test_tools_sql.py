"""`query_sql`: one read-only SQL SELECT over a project's views.

The tool runs `mammoth sql query` as the caller. The real CLI and SDK run; only the HTTP
transport under them is faked, with the answers the server's contract gives: a 202 job
envelope at `POST .../sql/query`, then the job at `GET /jobs/{id}`.
"""

from unittest.mock import patch

import pytest
from mcp.server.auth.middleware.auth_context import auth_context_var
from mcp.server.auth.middleware.bearer_auth import AuthenticatedUser
from mcp.server.auth.provider import AccessToken
from mcp.server.mcpserver.exceptions import ToolError

from mammoth_mcp_server.config import MCP_RESOURCE_URL
from mammoth_mcp_server.read_only import READ_SCOPE, ReadOnly, may_run
from mammoth_mcp_server.server import mcp_server, register_tools

from .helpers import WORKSPACE, a_fake_api, as_caller, call_tool, run

PROJECT = 3
QUERY = f"/workspaces/{WORKSPACE}/projects/{PROJECT}/sql/query"
SQL = "SELECT region, sum(amount) FROM view_123 GROUP BY 1"
ACCEPTED = {"job": {"id": 41, "status": "processing", "response": {}}}
RESULT = {
    "columns": [{"name": "region", "type": "VARCHAR"}, {"name": "sum(amount)", "type": "DOUBLE"}],
    "rows": [["East", 1200.5], ["West", 800.0]],
    "row_count": 2,
    "truncated": False,
    "max_rows": 10000,
}
SHORT_CALL = patch("mammoth_mcp_server.deadline.TOOL_CALL_SECONDS", 0.05)
# The route is on the server's branch, not yet in the pinned prod spec, so the CLI marks the
# command pending and an embedded call refuses it; the mark goes when the server ships.
SERVED = patch("mammoth_cli.manifest.loader.server_status", return_value="served")


def ask(sql: str = SQL) -> dict:
    return call_tool("query_sql", workspace_id=WORKSPACE, project_id=PROJECT, sql=sql)


class TestRunningAQuery:
    def test_the_rows_come_back_with_their_columns(self) -> None:
        with a_fake_api() as api, as_caller(), SERVED:
            api.answer("POST", QUERY, ACCEPTED, status=202)
            api.answer(
                "GET", "/jobs/41", {"job": {"id": 41, "status": "success", "response": RESULT}}
            )
            answer = ask()

        assert answer["rows"] == [["East", 1200.5], ["West", 800.0]]
        assert answer["columns"][0] == {"name": "region", "type": "VARCHAR"}
        assert answer["truncated"] is False
        [sent] = api.sent("POST", QUERY)
        assert api.body(sent) == {"sql": SQL}

    def test_sql_that_opens_with_a_comment_is_sent_whole(self) -> None:
        commented = "-- by region\nSELECT 1"
        with a_fake_api() as api, as_caller(), SERVED:
            api.answer("POST", QUERY, ACCEPTED, status=202)
            api.answer(
                "GET", "/jobs/41", {"job": {"id": 41, "status": "success", "response": RESULT}}
            )
            ask(commented)

        [sent] = api.sent("POST", QUERY)
        assert api.body(sent)["sql"].strip() == commented


class TestARefusal:
    def test_a_view_that_cannot_be_read_is_named(self) -> None:
        refusal = {
            "error_code": "4SQLQ003",
            "name": "SQL_QUERY_VIEW_NOT_FOUND",
            "message": "No view named view_123 can be read here.",
        }
        with a_fake_api() as api, as_caller(), SERVED:
            api.answer("POST", QUERY, refusal, status=404)
            with pytest.raises(ToolError, match="No view named view_123 can be read here."):
                ask()

    def test_a_query_that_failed_while_running_gives_its_reason(self) -> None:
        reason = "The query ran longer than 20 seconds and was stopped. Filter or aggregate more."
        failed = {"error_code": "4SQLQ011", "name": "SQL_QUERY_TIMEOUT", "reason": reason}
        with a_fake_api() as api, as_caller(), SERVED:
            api.answer("POST", QUERY, ACCEPTED, status=202)
            api.answer(
                "GET", "/jobs/41", {"job": {"id": 41, "status": "error", "response": failed}}
            )
            with pytest.raises(ToolError, match="stopped. Filter or aggregate more"):
                ask()


class TestAQueryThatOutlastsTheCall:
    def test_the_job_is_named_and_the_query_is_not_sent_again(self) -> None:
        with a_fake_api() as api, as_caller(), SERVED, SHORT_CALL:
            api.answer("POST", QUERY, ACCEPTED, status=202)
            api.answer("GET", "/jobs/41", ACCEPTED)
            answer = ask()

        assert answer["job_id"] == 41
        assert answer["status"] == "processing"
        assert "get_job" in answer["note"]
        assert len(api.sent("POST", QUERY)) == 1


def offered() -> set[str]:
    register_tools()
    return {tool.name for tool in run(mcp_server.list_tools())}


class TestACommandPendingAServerRelease:
    """While the route is not on prod the tool is not offered; it comes back by itself."""

    def test_the_tool_is_not_offered(self) -> None:
        assert "query_sql" not in offered()
        assert "aggregate_data" in offered()

    def test_a_call_is_refused_without_reaching_the_api(self) -> None:
        with a_fake_api() as api, as_caller():
            api.answer("POST", QUERY, ACCEPTED, status=202)
            with pytest.raises(ToolError, match="not available yet"):
                ask()

        assert api.sent("POST", QUERY) == []

    def test_the_tool_is_offered_once_the_server_serves_it(self) -> None:
        with SERVED:
            assert "query_sql" in offered()


class TestAReadOnlyConnection:
    def setup_method(self) -> None:
        register_tools()

    def teardown_method(self) -> None:
        auth_context_var.set(None)

    def test_it_may_run_a_query(self) -> None:
        auth_context_var.set(
            AuthenticatedUser(
                AccessToken(
                    token="mm_test",
                    client_id="a-client",
                    scopes=[READ_SCOPE],
                    resource=MCP_RESOURCE_URL,
                    claims={},
                )
            )
        )

        assert may_run("query_sql") is True

    def test_the_tool_says_it_only_reads(self) -> None:
        with SERVED:
            [tool] = [t for t in run(mcp_server.list_tools()) if t.name == "query_sql"]

        assert tool.annotations is not None
        assert tool.annotations.read_only_hint is True
        assert tool.annotations.destructive_hint is False


async def test_the_middleware_lets_a_read_only_connection_through() -> None:
    register_tools()

    class Ctx:
        method = "tools/call"
        params = {"name": "query_sql"}
        session = None

    async def answers(_ctx: object) -> str:
        return "done"

    auth_context_var.set(
        AuthenticatedUser(
            AccessToken(
                token="mm_test",
                client_id="a-client",
                scopes=[READ_SCOPE],
                resource=MCP_RESOURCE_URL,
                claims={},
            )
        )
    )
    try:
        assert await ReadOnly()(Ctx(), answers) == "done"
    finally:
        auth_context_var.set(None)
