"""``mammoth sql query``: one read-only SQL SELECT over a project's views.

The real CLI, SDK and job wait run here; only the HTTP transport under the SDK client is
faked, with the answers the server's contract gives (mvc-service ``sql/query``): a 202 job
envelope, then ``GET /jobs/{id}``.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Iterator
from typing import Any
from unittest.mock import patch

import httpx
import pytest
from mammoth.client import MammothClient

from mammoth_cli.context.resolver import ExplicitLogin
from mammoth_cli.embed import invoke

WORKSPACE, PROJECT = 7, 3
QUERY = f"/workspaces/{WORKSPACE}/projects/{PROJECT}/sql/query"
SQL = "SELECT region, sum(amount) FROM view_123 GROUP BY 1"
RESULT = {
    "columns": [{"name": "region", "type": "VARCHAR"}, {"name": "sum(amount)", "type": "DOUBLE"}],
    "rows": [["East", 1200.5], ["West", 800.0]],
    "row_count": 2,
    "truncated": False,
    "max_rows": 10000,
}
ACCEPTED = (202, {"job": {"id": 41, "status": "processing", "response": {}}})

Answer = tuple[int, Any]


class FakeServer:
    """Answers each (method, path) with a queue of answers; the last one repeats."""

    def __init__(self) -> None:
        self.answers: dict[tuple[str, str], list[Answer]] = {}
        self.requests: list[httpx.Request] = []

    def on(self, method: str, path: str, *answers: Answer) -> None:
        self.answers[(method, path)] = list(answers)

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        queue = self.answers.get((request.method, request.url.path))
        if not queue:
            return httpx.Response(404, json={"message": f"no fake for {request.url.path}"})
        status, body = queue.pop(0) if len(queue) > 1 else queue[0]
        return httpx.Response(status, json=body)

    def sent(self, method: str, path: str) -> list[httpx.Request]:
        return [r for r in self.requests if (r.method, r.url.path) == (method, path)]


@pytest.fixture
def server() -> Iterator[FakeServer]:
    fake = FakeServer()

    class ClientOverAFake(MammothClient):
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            super().__init__(*args, **kwargs)
            self.session = httpx.AsyncClient(
                transport=httpx.MockTransport(fake), headers=dict(self.session.headers)
            )

    with patch("mammoth.client.MammothClient", ClientOverAFake):
        yield fake


@pytest.fixture
def ask() -> Callable[..., dict[str, Any]]:
    login = ExplicitLogin(
        api_key=None,
        api_secret=None,
        api_token="mm_test",
        workspace_id=WORKSPACE,
        base_url="http://127.0.0.1:1",
        api_root=None,
    )

    def _ask(*extra: str) -> dict[str, Any]:
        args = ["sql", "query", SQL, "--project", str(PROJECT), *extra]
        envelope: dict[str, Any] = invoke(args, login=login, job_timeout=5, return_running=True)
        return envelope

    return _ask


def test_it_posts_the_sql_and_gives_back_the_rows(
    server: FakeServer, ask: Callable[..., dict[str, Any]]
) -> None:
    server.on("POST", QUERY, ACCEPTED)
    server.on(
        "GET", "/jobs/41", (200, {"job": {"id": 41, "status": "success", "response": RESULT}})
    )

    envelope = ask()

    assert envelope.get("error") is None
    assert envelope["data"]["rows"] == [["East", 1200.5], ["West", 800.0]]
    assert envelope["data"]["columns"][0] == {"name": "region", "type": "VARCHAR"}
    assert envelope["data"]["truncated"] is False
    [sent] = server.sent("POST", QUERY)
    assert json.loads(sent.content) == {"sql": SQL}


def test_a_refusal_at_the_door_says_why_and_nothing_waits(
    server: FakeServer, ask: Callable[..., dict[str, Any]]
) -> None:
    refusal = {
        "error_code": "4SQLQ003",
        "name": "SQL_QUERY_VIEW_NOT_FOUND",
        "message": "No view named view_123 can be read here.",
    }
    server.on("POST", QUERY, (404, refusal))

    envelope = ask()

    assert "No view named view_123 can be read here." in envelope["error"]["message"]
    assert server.sent("GET", "/jobs/41") == []


def test_a_query_that_failed_in_the_job_gives_its_reason(
    server: FakeServer, ask: Callable[..., dict[str, Any]]
) -> None:
    reason = "The query ran longer than 20 seconds and was stopped. Filter or aggregate more."
    failed = {"error_code": "4SQLQ011", "name": "SQL_QUERY_TIMEOUT", "reason": reason}
    server.on("POST", QUERY, ACCEPTED)
    server.on("GET", "/jobs/41", (200, {"job": {"id": 41, "status": "error", "response": failed}}))

    envelope = ask()

    assert reason in envelope["error"]["message"]


def test_a_query_still_running_when_the_wait_ends_gives_the_job_to_resume(
    server: FakeServer, ask: Callable[..., dict[str, Any]]
) -> None:
    server.on("POST", QUERY, ACCEPTED)
    server.on("GET", "/jobs/41", (200, {"job": {"id": 41, "status": "processing", "response": {}}}))

    envelope = ask("--job-timeout", "1")

    assert envelope.get("error") is None
    assert envelope["data"]["status"] == "running"
    assert envelope["data"]["job_id"] == 41


def test_a_query_the_rules_refuse_says_which_rule(
    server: FakeServer, ask: Callable[..., dict[str, Any]]
) -> None:
    server.on(
        "POST",
        QUERY,
        (
            400,
            {
                "error_code": "4SQLQ001",
                "name": "SQL_QUERY_REJECTED",
                "message": "Only view_<id> tables can be read; 'orders' is not one.",
            },
        ),
    )

    envelope = ask()

    assert "Only view_<id> tables can be read; 'orders' is not one." in envelope["error"]["message"]


def test_a_third_running_query_is_told_to_wait_not_that_the_server_is_down(
    server: FakeServer, ask: Callable[..., dict[str, Any]]
) -> None:
    server.on(
        "POST",
        QUERY,
        (
            429,
            {
                "error_code": "4SQLQ004",
                "name": "SQL_QUERY_TOO_MANY_RUNNING",
                "message": "2 queries are already running on this connection.",
            },
        ),
    )

    envelope = ask()

    assert "2 queries are already running on this connection." in envelope["error"]["message"]
    assert envelope["error"]["retryable"] is True
