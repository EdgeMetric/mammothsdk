"""Idempotent reads retry a transient 502/503/504; writes never do.

Runs against a real loopback HTTP server (no transport doubles).
"""

from __future__ import annotations

import json
import threading
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from mammoth.client import MammothClient
from mammoth.exceptions import MammothAPIError


class _FlakyServer(HTTPServer):
    fail_first: int = 1
    fail_status: int = 502
    retry_after: str | None = None
    gateway_page: bool = False
    fail_header: tuple[str, str] | None = None
    #: A body (and its content type) the failing answer sends instead of the default JSON.
    fail_body: tuple[str, bytes] | None = None

    def __init__(self) -> None:
        super().__init__(("127.0.0.1", 0), _Handler)
        self.hits: list[str] = []


class _Handler(BaseHTTPRequestHandler):
    server: _FlakyServer

    def _answer(self) -> None:
        length = int(self.headers.get("Content-Length") or 0)
        if length:
            self.rfile.read(length)
        self.server.hits.append(self.command)
        failing = len(self.server.hits) <= self.server.fail_first
        self.send_response(self.server.fail_status if failing else 200)
        if failing and self.server.retry_after is not None:
            self.send_header("Retry-After", self.server.retry_after)
        if failing and self.server.fail_header is not None:
            self.send_header(*self.server.fail_header)
        if failing and self.server.fail_body is not None:
            content_type, content = self.server.fail_body
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)
            return
        if failing and self.server.gateway_page:
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(b"<html><body><h1>Blocked</h1>The request could not be satisfied.")
            return
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps({"ok": not failing}).encode())

    do_GET = do_POST = _answer  # noqa: N815

    def log_message(self, *args: object) -> None:
        return


@pytest.fixture
def server() -> Iterator[_FlakyServer]:
    srv = _FlakyServer()
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield srv
    srv.shutdown()


def _client(port: int) -> MammothClient:
    return MammothClient(
        "key",
        "secret",
        workspace_id=1,
        base_url=f"http://127.0.0.1:{port}/api/v2",
        allow_insecure_loopback_http=True,
    )


async def test_get_retries_one_502_then_succeeds(server: _FlakyServer) -> None:
    result = await _client(server.server_port)._request("GET", "/things")
    assert result == {"ok": True}
    assert server.hits == ["GET", "GET"]


async def test_get_502_is_not_retried_when_gateway_retries_are_off(server: _FlakyServer) -> None:
    client = _client(server.server_port)
    client.retry_gateway_errors = False
    with pytest.raises(MammothAPIError) as excinfo:
        await client._request("GET", "/things")
    assert excinfo.value.status_code == 502
    assert server.hits == ["GET"]


async def test_get_honours_retry_after(server: _FlakyServer) -> None:
    server.fail_status = 503
    server.retry_after = "0"
    assert await _client(server.server_port)._request("GET", "/things") == {"ok": True}
    assert len(server.hits) == 2


async def test_post_502_is_not_retried(server: _FlakyServer) -> None:
    with pytest.raises(MammothAPIError) as excinfo:
        await _client(server.server_port)._request("POST", "/things", json={"a": 1})
    assert excinfo.value.status_code == 502
    assert server.hits == ["POST"]


async def test_a_gateway_page_on_a_write_is_marked_with_its_timing(server: _FlakyServer) -> None:
    """NetSuite friction 11-03 (#11): nginx answered a POST in 2 ms while the service was down;
    the error now says the reply was the gateway's own page and how fast it came."""
    server.gateway_page = True
    with pytest.raises(MammothAPIError) as excinfo:
        await _client(server.server_port)._request("POST", "/things", json={"a": 1})
    assert excinfo.value.details["gateway_reply"] is True
    assert isinstance(excinfo.value.details["elapsed_ms"], int)


async def test_a_json_502_from_the_service_is_not_a_gateway_page(server: _FlakyServer) -> None:
    with pytest.raises(MammothAPIError) as excinfo:
        await _client(server.server_port)._request("POST", "/things", json={"a": 1})
    assert "gateway_reply" not in excinfo.value.details
    assert isinstance(excinfo.value.details["elapsed_ms"], int)


async def test_an_html_403_on_a_write_is_marked_as_the_edge_not_the_app(
    server: _FlakyServer,
) -> None:
    """Prod 2026-12-05: CloudFront answered a POST with an HTML 403 in 4 ms; Mammoth never saw
    it. The error carries the gateway mark and the edge name, and the POST is sent once."""
    server.fail_status = 403
    server.gateway_page = True
    server.fail_header = ("X-Cache", "Error from cloudfront")
    with pytest.raises(MammothAPIError) as excinfo:
        await _client(server.server_port)._request("POST", "/things", json={"a": 1})
    assert excinfo.value.status_code == 403
    assert excinfo.value.details["gateway_reply"] is True
    assert excinfo.value.details["edge"] == "cloudfront"
    assert server.hits == ["POST"]


async def test_an_html_403_on_a_read_is_sent_once_and_marked(server: _FlakyServer) -> None:
    """A 403 is never retried by the SDK, edge page or not."""
    server.fail_status = 403
    server.gateway_page = True
    with pytest.raises(MammothAPIError) as excinfo:
        await _client(server.server_port)._request("GET", "/things")
    assert excinfo.value.details["gateway_reply"] is True
    assert server.hits == ["GET"]


_HTML = ("text/html", b"<html><body><h1>Blocked</h1>The request could not be satisfied.</body>")
_TEXT = ("text/plain", b"Forbidden")
_EMPTY = ("text/plain", b"")
_JSON_OBJECT = ("application/json", b'{"detail": "forbidden"}')
_JSON_LIST = ("application/json", b'["forbidden"]')
_JSON_WRONG_TYPE = ("text/html", b'{"detail": "forbidden"}')


@pytest.mark.parametrize(
    ("body", "x_cache", "gateway_reply", "edge"),
    [
        (_HTML, "Error from cloudfront", True, "cloudfront"),
        (_HTML, "error from CloudFront", True, "cloudfront"),
        (_HTML, "Miss from cloudfront", True, None),  # a page, but the origin's own
        (_HTML, "Hit from cloudfront", True, None),
        (_HTML, None, True, None),
        (_TEXT, None, True, None),
        (_EMPTY, "Error from cloudfront", True, "cloudfront"),  # the marker alone names the sender
        (_EMPTY, "Miss from cloudfront", False, None),  # nothing names the sender
        (_EMPTY, None, False, None),  # an allowlist or a geo rule answers like this too
        (_JSON_OBJECT, None, False, None),
        (_JSON_OBJECT, "Miss from cloudfront", False, None),
        # CloudFront writes the marker on every error it passes on, the app's JSON
        # included (mammothsdk#550: a plan refusal, 403 4SUBS101, read as an edge block).
        (_JSON_OBJECT, "Error from cloudfront", False, None),
        (_JSON_LIST, "Error from cloudfront", False, None),
        (_JSON_LIST, None, False, None),  # the API's own answers are JSON, a list included
        (_JSON_LIST, "Miss from cloudfront", False, None),
        (_JSON_WRONG_TYPE, None, False, None),  # JSON with the wrong content type
    ],
    ids=[
        "html-error-from-cloudfront",
        "html-error-from-cloudfront-any-case",
        "html-miss-from-cloudfront",
        "html-hit-from-cloudfront",
        "html-no-header",
        "plain-text",
        "empty-error-from-cloudfront",
        "empty-miss-from-cloudfront",
        "empty-no-header",
        "json-object",
        "json-object-miss-from-cloudfront",
        "json-object-error-from-cloudfront",
        "json-list-error-from-cloudfront",
        "json-list",
        "json-list-miss-from-cloudfront",
        "json-wrong-content-type",
    ],
)
async def test_a_403_is_the_edge_s_only_when_the_service_could_not_have_written_it(
    server: _FlakyServer,
    body: tuple[str, bytes],
    x_cache: str | None,
    gateway_reply: bool,
    edge: str | None,
) -> None:
    server.fail_status = 403
    server.fail_body = body
    server.fail_header = ("X-Cache", x_cache) if x_cache else None
    with pytest.raises(MammothAPIError) as excinfo:
        await _client(server.server_port)._request("POST", "/things", json={"a": 1})
    assert excinfo.value.status_code == 403
    assert excinfo.value.details.get("gateway_reply", False) is gateway_reply
    assert excinfo.value.details.get("edge") == edge
    assert server.hits == ["POST"]


async def test_a_json_403_from_the_service_is_not_a_gateway_reply(server: _FlakyServer) -> None:
    server.fail_status = 403
    with pytest.raises(MammothAPIError) as excinfo:
        await _client(server.server_port)._request("POST", "/things", json={"a": 1})
    assert excinfo.value.status_code == 403
    assert "gateway_reply" not in excinfo.value.details
    assert "edge" not in excinfo.value.details


async def test_get_fails_after_bounded_attempts(server: _FlakyServer) -> None:
    server.fail_first = 99
    with pytest.raises(MammothAPIError) as excinfo:
        await _client(server.server_port)._request("GET", "/things")
    assert excinfo.value.status_code == 502
    assert server.hits == ["GET", "GET", "GET"]


async def test_get_connect_error_is_bounded_and_mapped() -> None:
    srv = _FlakyServer()
    port = srv.server_port
    srv.server_close()  # nothing listening
    with pytest.raises(MammothAPIError, match="Connection error"):
        await _client(port)._request("GET", "/things")
