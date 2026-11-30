"""Job wait cadence against a real loopback HTTP server (no transport doubles)."""

from __future__ import annotations

import asyncio
import json
import threading
import time
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from mammoth.api.jobs import _poll_delay
from mammoth.client import MammothClient
from mammoth.exceptions import MammothAPIError, MammothJobTimeoutError

FINISH_AFTER_S = 0.5


class _JobHandler(BaseHTTPRequestHandler):
    """Reports job 7 as processing until FINISH_AFTER_S after the first poll."""

    first_poll: float | None = None
    poll_times: list[float] = []

    def do_GET(self) -> None:  # noqa: N802
        now = time.monotonic()
        cls = type(self)
        if cls.first_poll is None:
            cls.first_poll = now
        cls.poll_times.append(now)
        done = now - cls.first_poll >= FINISH_AFTER_S
        body = json.dumps({"job": {"id": 7, "status": "success" if done else "processing"}})
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(body.encode())

    def log_message(self, *args: object) -> None:
        return


@pytest.fixture
def client() -> Iterator[MammothClient]:
    _JobHandler.first_poll = None
    _JobHandler.poll_times = []
    server = HTTPServer(("127.0.0.1", 0), _JobHandler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield MammothClient(
        "key",
        "secret",
        workspace_id=1,
        base_url=f"http://127.0.0.1:{server.server_port}/api/v2",
        allow_insecure_loopback_http=True,
    )
    server.shutdown()


def test_poll_delay_grows_and_is_capped() -> None:
    gaps = [_poll_delay(n, 2) for n in range(8)]
    assert gaps[0] < 0.5
    assert gaps == sorted(gaps)
    assert gaps[-1] == 2


def test_poll_delay_rises_to_five_seconds_for_a_long_wait() -> None:
    # A typical upload or transform job (15-30 s) keeps the 2 s cap.
    assert _poll_delay(30, 2, elapsed=30.0) == 2
    assert _poll_delay(30, 2, elapsed=59.0) == 2
    assert _poll_delay(30, 2, elapsed=60.0) == 5
    assert _poll_delay(30, 8, elapsed=60.0) == 8


async def test_fast_job_is_not_held_for_a_fixed_two_second_poll(client: MammothClient) -> None:
    started = time.monotonic()
    job = await client.jobs.wait_for_job(7, timeout=10)
    elapsed = time.monotonic() - started

    assert job["status"] == "success"
    assert _JobHandler.poll_times[0] - started < 0.5  # first check is immediate
    assert elapsed < 1.5  # a fixed 2 s poll could not finish before 2 s


async def test_each_poll_request_is_capped_and_a_stall_leaves_room_to_ask_again(
    client: MammothClient,
) -> None:
    timeouts: list[float] = []

    async def fetch(job_id: int, request_timeout: float) -> dict[str, object]:
        timeouts.append(request_timeout)
        if len(timeouts) == 1:
            raise MammothAPIError("read timed out", status_code=None)
        return {"job": {"id": job_id, "status": "success"}}

    job = await client.jobs.wait_for_job(7, timeout=300, fetch=fetch)

    assert job["status"] == "success"
    assert timeouts == [30.0, 30.0]  # never the whole 300 s budget


async def test_a_stalled_last_poll_reports_the_last_observed_state_as_a_timeout(
    client: MammothClient,
) -> None:
    calls = 0

    async def fetch(job_id: int, request_timeout: float) -> dict[str, object]:
        nonlocal calls
        calls += 1
        if calls == 1:
            return {"job": {"id": job_id, "status": "processing"}}
        await asyncio.sleep(0.05)
        raise MammothAPIError("read timed out", status_code=None)

    with pytest.raises(MammothJobTimeoutError) as caught:
        await client.jobs.wait_for_job(7, timeout=0.3, poll_interval=0.05, fetch=fetch)

    assert caught.value.details["observed_job"]["status"] == "processing"
