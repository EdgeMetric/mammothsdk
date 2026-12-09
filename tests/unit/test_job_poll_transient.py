"""One 502 on a job poll is polled again, not reported as the job's outcome (issue #368).

So is a 403 page the network edge sent in place of the API (a CDN block page): it says nothing
about the credentials.
"""

from __future__ import annotations

import json
import threading
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any

import pytest

from mammoth.client import MammothClient
from mammoth.exceptions import MammothAPIError


def _client() -> MammothClient:
    return MammothClient("key", "secret", workspace_id=1)


async def test_a_transient_poll_failure_is_polled_again(monkeypatch: pytest.MonkeyPatch) -> None:
    client = _client()
    answers: list[Any] = [
        MammothAPIError("bad gateway", status_code=502),
        {"job": {"id": 7, "status": "success"}},
    ]

    async def get_job(job_id: int, timeout: float | None = None) -> Any:
        answer = answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer

    monkeypatch.setattr(client.jobs, "get_job", get_job)
    job = await client.jobs.wait_for_job(7, timeout=30, poll_interval=0.01)
    assert job["status"] == "success"


async def test_a_refused_poll_still_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    client = _client()

    async def get_job(job_id: int, timeout: float | None = None) -> Any:
        raise MammothAPIError("forbidden", status_code=403)

    monkeypatch.setattr(client.jobs, "get_job", get_job)
    with pytest.raises(MammothAPIError) as raised:
        await client.jobs.wait_for_job(7, timeout=30, poll_interval=0.01)
    assert raised.value.job_handle == 7


async def test_a_poll_that_keeps_failing_raises_at_the_deadline(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = _client()

    async def get_job(job_id: int, timeout: float | None = None) -> Any:
        raise MammothAPIError("bad gateway", status_code=502)

    monkeypatch.setattr(client.jobs, "get_job", get_job)
    with pytest.raises(MammothAPIError) as raised:
        await client.jobs.wait_for_job(7, timeout=0.3, poll_interval=0.01)
    assert raised.value.operation_state == "outcome_unknown"


_BLOCK_PAGE = b"<html><body><h1>Blocked</h1>The request could not be satisfied.</body></html>"


class _PollServer(HTTPServer):
    """A loopback server whose first ``blocked`` job reads get a 403 and the rest a done job."""

    blocked: int = 1
    #: ``html`` for the CDN's page (with its marker), ``json`` for the API's own 403.
    block_kind: str = "html"

    def __init__(self) -> None:
        super().__init__(("127.0.0.1", 0), _PollHandler)
        self.hits = 0


class _PollHandler(BaseHTTPRequestHandler):
    server: _PollServer

    def do_GET(self) -> None:  # noqa: N802
        self.server.hits += 1
        if self.server.hits <= self.server.blocked:
            self.send_response(403)
            if self.server.block_kind == "html":
                self.send_header("Content-Type", "text/html")
                self.send_header("X-Cache", "Error from cloudfront")
                body = _BLOCK_PAGE
            else:
                self.send_header("Content-Type", "application/json")
                body = json.dumps({"detail": "forbidden"}).encode()
        else:
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            body = json.dumps({"job": {"id": 7, "status": "success"}}).encode()
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args: object) -> None:
        return


@pytest.fixture
def poll_server() -> Iterator[_PollServer]:
    srv = _PollServer()
    threading.Thread(target=srv.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True).start()
    yield srv
    srv.shutdown()
    srv.server_close()


def _loopback_client(server: _PollServer) -> MammothClient:
    """A client aimed at the loopback ``server``.

    Args:
        server: The running loopback server.

    Returns:
        A real SDK client for it.
    """
    return MammothClient(
        "key",
        "secret",
        workspace_id=1,
        base_url=f"http://127.0.0.1:{server.server_port}/api/v2",
        allow_insecure_loopback_http=True,
    )


async def test_an_edge_403_on_a_poll_is_polled_again(poll_server: _PollServer) -> None:
    """A CDN block page on the first poll, then the job: the wait goes on and finishes."""
    job = await _loopback_client(poll_server).jobs.wait_for_job(7, timeout=30, poll_interval=0.01)
    assert job["status"] == "success"
    assert poll_server.hits == 2


async def test_an_edge_403_that_never_clears_stops_at_the_deadline_without_a_sign_in_step(
    poll_server: _PollServer,
) -> None:
    poll_server.blocked = 10_000
    with pytest.raises(MammothAPIError) as raised:
        await _loopback_client(poll_server).jobs.wait_for_job(7, timeout=0.5, poll_interval=0.01)
    assert raised.value.status_code == 403
    assert raised.value.operation_state == "outcome_unknown"
    assert raised.value.job_handle == 7
    assert raised.value.details["gateway_reply"] is True
    assert "next_step" not in raised.value.details
    assert poll_server.hits > 1


async def test_a_json_403_on_a_poll_stops_at_once_and_says_to_sign_in(
    poll_server: _PollServer,
) -> None:
    poll_server.block_kind = "json"
    with pytest.raises(MammothAPIError) as raised:
        await _loopback_client(poll_server).jobs.wait_for_job(7, timeout=30, poll_interval=0.01)
    assert raised.value.status_code == 403
    assert "sign in again" in raised.value.details["next_step"]
    assert poll_server.hits == 1
