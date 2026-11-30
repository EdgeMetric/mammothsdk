"""Browser sign-in pieces that run on real local objects: files, sockets, hashes."""

from __future__ import annotations

import base64
import datetime as dt
import hashlib
import json
import threading
import time
import types
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import httpx
import pytest
from mammoth import oauth as oauth_sdk

from mammoth_cli.context import credentials, oauth
from mammoth_cli.context.credentials import OAuthSession
from mammoth_cli.errors.envelope import CliError
from mammoth_cli.runtime import runlog


def _session(expires_in: int) -> OAuthSession:
    return OAuthSession(
        access="mm_" + "a" * 43,
        refresh="12.secret.mac",
        expires_at=int(time.time()) + expires_in,
        client_id="oc_test",
        grant_id=12,
    )


def test_pkce_challenge_is_s256_of_the_verifier() -> None:
    verifier, challenge = oauth.new_pkce_pair()
    digest = hashlib.sha256(verifier.encode()).digest()
    assert challenge == base64.urlsafe_b64encode(digest).rstrip(b"=").decode()
    assert 43 <= len(verifier) <= 128


def test_session_survives_the_file_store_and_replace_keeps_the_backend(
    isolated_cli_config: Path,
) -> None:
    first = _session(3600)
    credentials.store_credentials("default", storage="file", oauth=first)
    loaded = credentials.load_credential("default")
    assert loaded is not None and loaded.kind == "oauth" and loaded.oauth == first
    renewed = OAuthSession("mm_" + "b" * 43, "12.next.mac", first.expires_at + 3600, "oc_test", 12)
    assert credentials.replace_oauth_session("default", renewed) == "file"
    stored = credentials.load_credential("default")
    assert stored is not None and stored.oauth == renewed


def test_a_token_credential_still_loads_as_a_token(isolated_cli_config: Path) -> None:
    credentials.store_credentials("default", storage="file", api_token="mm_" + "t" * 43)
    loaded = credentials.load_credential("default")
    assert loaded is not None and loaded.kind == "token" and loaded.oauth is None


def test_refresh_lock_admits_one_process_at_a_time(isolated_cli_config: Path) -> None:
    counter = isolated_cli_config / "counter"
    counter.write_text("0")

    def bump() -> None:
        with oauth._file_lock("default"):
            value = int(counter.read_text())
            time.sleep(0.01)
            counter.write_text(str(value + 1))

    threads = [threading.Thread(target=bump) for _ in range(8)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert counter.read_text() == "8"


def test_a_fresh_stored_session_is_returned_without_a_refresh(isolated_cli_config: Path) -> None:
    fresh = _session(3600)
    credentials.store_credentials("default", storage="file", oauth=fresh)
    # The base url is unroutable on purpose: a fresh session must not touch it.
    assert oauth.refresh_session("default", "https://127.0.0.1:9/api/v2") == fresh


def test_refresh_without_a_stored_session_says_login_expired(isolated_cli_config: Path) -> None:
    with pytest.raises(CliError) as caught:
        oauth.refresh_session("default", "https://127.0.0.1:9/api/v2")
    assert caught.value.code == oauth.CODE_LOGIN_EXPIRED


def test_login_expired_for_a_named_profile_names_it_in_the_recovery(
    isolated_cli_config: Path,
) -> None:
    with pytest.raises(CliError) as caught:
        oauth.refresh_session("work", "https://127.0.0.1:9/api/v2")
    assert caught.value.recovery_commands == ["mammoth auth login --profile work"]
    assert "mammoth auth login --profile work" in caught.value.message


def test_login_expired_for_the_default_profile_keeps_the_bare_command() -> None:
    error = oauth.login_expired_error("default")
    assert error.recovery_commands == ["mammoth auth login"]
    assert error.message == "Login expired, run `mammoth auth login`."


def test_a_device_code_that_expired_for_a_named_profile_reruns_it() -> None:
    error = oauth.device_login_expired_error("work")
    assert error.recovery_commands == ["mammoth auth login --profile work --device"]


def test_loopback_listener_receives_the_redirect_on_a_random_port() -> None:
    with oauth.loopback_listener() as server:
        uri = oauth.redirect_uri_for(server)
        assert uri.startswith("http://127.0.0.1:") and uri.endswith("/callback")
        reply: list[httpx.Response] = []
        client = threading.Thread(
            target=lambda: reply.append(httpx.get(uri, params={"code": "c1", "state": "s1"}))
        )
        client.start()
        params = oauth.wait_for_callback(server, timeout=10)
        client.join()
    assert params == {"code": "c1", "state": "s1"} and reply[0].status_code == 200


@pytest.mark.parametrize(
    "params",
    [
        {"code": "c", "state": "other"},
        {"code": "c", "state": "s", "iss": "https://evil.example/api/v2"},
        {"error": "access_denied", "state": "s"},
        {"state": "s"},
    ],
)
def test_callback_checks_refuse_a_bad_redirect(params: dict[str, str]) -> None:
    with pytest.raises(CliError) as caught:
        oauth.check_callback(params, state="s", issuer="https://x.mammoth.io/api/v2")
    assert caught.value.code == oauth.CODE_OAUTH_LOGIN_FAILED


def test_callback_checks_accept_the_matching_redirect() -> None:
    params = {"code": "c", "state": "s", "iss": "https://x.mammoth.io/api/v2"}
    assert oauth.check_callback(params, state="s", issuer="https://x.mammoth.io/api/v2") == "c"


# --- device code (RFC 8628) ---------------------------------------------------------

_CHALLENGE = {
    "device_code": "dc_secret",
    "user_code": "BCDF-GHJK",
    "verification_uri": "https://app.mammoth.io/#/oauth/device",
    "verification_uri_complete": "https://app.mammoth.io/#/oauth/device?user_code=BCDF-GHJK",
    "expires_in": 900,
    "interval": 5,
}
_GRANT = {"access_token": "mm_" + "a" * 43, "refresh_token": "12.r.m", "expires_in": 3600}


def test_device_challenge_is_read_from_the_server_answer() -> None:
    challenge = oauth.parse_device_challenge(dict(_CHALLENGE))
    assert (challenge.user_code, challenge.interval, challenge.expires_in) == ("BCDF-GHJK", 5, 900)
    assert challenge.verification_uri_complete.endswith("user_code=BCDF-GHJK")


def test_device_challenge_without_a_complete_uri_is_still_usable() -> None:
    body = {k: v for k, v in _CHALLENGE.items() if k != "verification_uri_complete"}
    assert oauth.parse_device_challenge(body).verification_uri_complete == ""


def test_an_unreadable_device_challenge_is_a_failed_login() -> None:
    with pytest.raises(CliError) as caught:
        oauth.parse_device_challenge({"device_code": "x"})
    assert caught.value.code == oauth.CODE_OAUTH_LOGIN_FAILED


def test_pending_keeps_the_interval() -> None:
    assert oauth.read_poll(400, {"error": "authorization_pending"}, 5) == 5


def test_slow_down_adds_five_seconds() -> None:
    assert oauth.read_poll(400, {"error": "slow_down"}, 5) == 10
    assert oauth.read_poll(400, {"error": "slow_down"}, 10) == 15


def test_an_approved_poll_returns_the_tokens() -> None:
    grant = oauth.read_poll(200, dict(_GRANT), 5)
    assert isinstance(grant, oauth.TokenGrant)
    assert grant.access == _GRANT["access_token"] and grant.expires_in == 3600


def test_a_denied_poll_is_a_failed_login() -> None:
    with pytest.raises(CliError) as caught:
        oauth.read_poll(400, {"error": "access_denied"}, 5)
    assert caught.value.code == oauth.CODE_OAUTH_LOGIN_FAILED
    assert "denied" in caught.value.message


def test_an_expired_code_says_to_run_device_login_again() -> None:
    with pytest.raises(CliError) as caught:
        oauth.read_poll(400, {"error": "expired_token"}, 5)
    assert caught.value.code == oauth.CODE_DEVICE_LOGIN_EXPIRED
    assert caught.value.recovery_commands == ["mammoth auth login --device"]


@pytest.mark.parametrize(
    "status, body",
    [(400, {"error": "invalid_grant"}), (500, {}), (401, {"error": "invalid_client"})],
)
def test_any_other_poll_answer_stops_the_login(status: int, body: dict[str, object]) -> None:
    with pytest.raises(CliError) as caught:
        oauth.read_poll(status, body, 5)
    assert caught.value.code == oauth.CODE_OAUTH_LOGIN_FAILED


def test_device_grant_type_is_the_rfc_8628_urn() -> None:
    assert oauth.DEVICE_GRANT_TYPE == "urn:ietf:params:oauth:grant-type:device_code"


def test_a_grant_carries_the_workspace_and_project_the_server_pinned() -> None:
    grant = oauth._parse_grant({**_GRANT, "workspace_id": 247, "project_id": 16712})
    assert (grant.workspace_id, grant.project_id) == (247, 16712)
    session = oauth.session_from_grant(grant, "oc_test")
    assert (session.workspace_id, session.project_id) == (247, 16712)


def test_a_grant_limited_to_several_projects_carries_all_of_them() -> None:
    grant = oauth._parse_grant({**_GRANT, "project_id": 3, "project_ids": [7, 3]})
    assert (grant.project_id, grant.project_ids) == (3, (3, 7))
    session = oauth.session_from_grant(grant, "oc_test")
    assert (session.project_id, session.project_ids) == (3, (3, 7))


@pytest.mark.parametrize("project_ids", [None, [], [16712]])
def test_a_grant_of_one_project_or_all_has_no_project_set(project_ids: object) -> None:
    grant = oauth._parse_grant({**_GRANT, "project_id": 16712, "project_ids": project_ids})
    assert grant.project_ids is None


@pytest.mark.parametrize("extra", [{}, {"workspace_id": None, "project_id": None}])
def test_a_grant_without_scope_has_none(extra: dict[str, object]) -> None:
    grant = oauth._parse_grant({**_GRANT, **extra})
    assert grant.workspace_id is None and grant.project_id is None


# Real network, no stand-ins. No test covers a server that publishes
# ``mammoth_cli_client_id``: none does yet, and a fake server is not allowed.


@pytest.fixture(autouse=False)
def fresh_metadata_cache() -> None:
    oauth.published_client_id.cache_clear()


def test_koyal_signs_in_with_what_it_publishes_else_the_builtin_client(
    fresh_metadata_cache: None,
) -> None:
    published = oauth.published_client_id("koyal")
    assert oauth.client_id_for("koyal") == (published or oauth.BUILTIN_CLIENT_ID)


def test_a_server_that_answers_no_metadata_uses_the_builtin_client(
    fresh_metadata_cache: None,
) -> None:
    # www.mammoth.io is a real host that has no OAuth metadata (it redirects).
    assert oauth.published_client_id("www") is None
    assert oauth.client_id_for("www") == "mammoth-cli"


def test_an_unreachable_server_uses_the_builtin_client(fresh_metadata_cache: None) -> None:
    assert oauth.published_client_id("no-such-env-for-mammoth-cli-test") is None
    assert oauth.client_id_for("no-such-env-for-mammoth-cli-test") == "mammoth-cli"


class _TokenServer(HTTPServer):
    def __init__(self, status: int, *, silent_first: int = 0) -> None:
        super().__init__(("127.0.0.1", 0), _TokenHandler)
        self.status = status
        self.silent_first = silent_first  # requests to accept and not answer


class _TokenHandler(BaseHTTPRequestHandler):
    server: _TokenServer

    def do_POST(self) -> None:
        self.rfile.read(int(self.headers.get("Content-Length") or 0))
        if self.server.silent_first > 0:
            self.server.silent_first -= 1
            return
        if self.server.status == 0:  # accept, then close without answering
            return
        body = (
            json.dumps(
                {
                    "access_token": "mm_" + "n" * 43,
                    "refresh_token": "12.next.mac",
                    "expires_in": 3600,
                }
            )
            if self.server.status == 200
            else json.dumps({"error": "invalid_grant"})
        )
        self.send_response(self.server.status)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(body.encode())

    def log_message(self, *args: object) -> None:
        return


def _refresh_logged(status: int, *, silent_first: int = 0) -> list[dict[str, object]]:
    server = _TokenServer(status, silent_first=silent_first)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    credentials.store_credentials("default", storage="file", oauth=_session(-10))
    run = runlog.RunLog.start("test.refresh")
    try:
        try:
            oauth.refresh_session("default", f"http://127.0.0.1:{server.server_port}")
        except CliError:
            pass
    finally:
        run.finish(0)
        server.shutdown()
    lines = runlog.log_file_for(dt.date.today()).read_text("utf-8")
    return [r for r in map(json.loads, lines.splitlines()) if r["event"] == "oauth.refresh"]


def test_a_renewed_refresh_is_written_to_the_run_log(
    isolated_cli_config: Path, isolated_run_log: Path
) -> None:
    (record,) = _refresh_logged(200)
    assert (record["profile"], record["family_id"], record["http_status"]) == ("default", 12, 200)
    assert record["outcome"] == "renewed"
    assert "secret" not in json.dumps(record)


def test_a_refused_refresh_is_written_to_the_run_log(
    isolated_cli_config: Path, isolated_run_log: Path
) -> None:
    (record,) = _refresh_logged(400)
    assert (record["family_id"], record["http_status"]) == (12, 400)
    assert record["outcome"] == "login_expired"
    assert "secret" not in json.dumps(record)


def test_a_refresh_that_gets_no_answer_is_written_to_the_run_log(
    isolated_cli_config: Path, isolated_run_log: Path
) -> None:
    retry, record = _refresh_logged(0)
    assert retry["outcome"] == "network_retry"
    assert (record["family_id"], record["http_status"]) == (12, None)
    assert record["outcome"] == "network_error"
    assert "secret" not in json.dumps(record)


def test_a_refresh_whose_answer_was_lost_is_retried_once_and_renews_the_sign_in(
    isolated_cli_config: Path, isolated_run_log: Path
) -> None:
    retry, record = _refresh_logged(200, silent_first=1)
    assert retry["outcome"] == "network_retry"
    assert (record["outcome"], record["http_status"]) == ("renewed", 200)
    assert oauth._stored_session("default").refresh == "12.next.mac"


@pytest.mark.parametrize(
    ("status", "expected"),
    [(200, None), (204, None), (401, oauth.GRANT_ALREADY_ENDED), (404, oauth.GRANT_ALREADY_ENDED)],
)
def test_revoke_status_note_treats_dead_sign_in_as_already_ended(
    status: int, expected: str | None
) -> None:
    assert oauth.revoke_status_note(status) == expected


def test_revoke_status_note_keeps_the_connected_apps_hint_for_other_statuses() -> None:
    note = oauth.revoke_status_note(403)
    assert note is not None
    assert "HTTP 403" in note
    assert "Connected apps" in note


def test_signed_out_profiles_names_same_server_same_grant_only() -> None:
    new = _session(3600)
    same = _session(3600)
    other_grant = OAuthSession(access="x", refresh="r", expires_at=0, client_id="c", grant_id=99)
    others = {
        "stale": ("https://app.mammoth.io", same),
        "other-server": ("https://eu.mammoth.io", same),
        "other-grant": ("https://app.mammoth.io", other_grant),
        "api-token": ("https://app.mammoth.io", None),
    }
    assert oauth.signed_out_profiles("https://app.mammoth.io", new, others) == ["stale"]


def test_a_per_login_token_signs_no_other_profile_out() -> None:
    # mammothsdk#444: per-login tokens share the connection segment across a user's
    # logins, but each login has its own session, so a new one ends no other.
    new = OAuthSession(
        access="x", refresh="12.7.secret.mac", expires_at=0, client_id="c", grant_id=12
    )
    same_user = OAuthSession(
        access="y", refresh="12.5.secret.mac", expires_at=0, client_id="c", grant_id=12
    )
    others = {"work": ("https://app.mammoth.io", same_user)}
    assert oauth.signed_out_profiles("https://app.mammoth.io", new, others) == []


@pytest.mark.parametrize(
    ("token", "expected"),
    [("12.7.secret.mac", 7), ("12.secret.mac", None), ("12.x.secret.mac", None), ("", None)],
)
def test_login_id_is_the_session_segment_of_a_four_part_token(
    token: str, expected: int | None
) -> None:
    assert oauth.login_id_from_refresh_token(token) == expected


def _challenge(expires_in: int = 600) -> oauth.DeviceChallenge:
    return oauth.DeviceChallenge(
        device_code="dc",
        user_code="ABCD-EFGH",
        verification_uri="https://example.test/device",
        verification_uri_complete="",
        expires_in=expires_in,
        interval=1,
    )


def test_device_login_keeps_polling_through_a_transport_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    answers: list[object] = [
        httpx.ConnectError("boom"),
        (400, {"error": "authorization_pending"}),
        (200, _GRANT),
    ]

    def fake_token_request(base_url: str, form: dict[str, str]) -> tuple[int, object]:
        step = answers.pop(0)
        if isinstance(step, Exception):
            raise oauth_sdk.OAuthTransportError(str(step))
        assert isinstance(step, tuple)
        return step

    monkeypatch.setattr(oauth, "start_device_login", lambda *a, **k: _challenge())
    monkeypatch.setattr(oauth_sdk, "token_request", fake_token_request)
    fake_time = types.SimpleNamespace(
        sleep=lambda _s: None, monotonic=time.monotonic, time=time.time
    )
    monkeypatch.setattr(oauth, "time", fake_time)
    session = oauth.device_login("https://x.test", client_id="oc", say=lambda _m: None)
    assert session.access == _GRANT["access_token"]
    assert answers == []


def test_device_login_that_never_reaches_the_server_reports_the_endpoint(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def always_down(base_url: str, form: dict[str, str]) -> tuple[int, object]:
        raise oauth_sdk.OAuthTransportError("down")

    clock = iter(range(0, 10_000, 100))
    monkeypatch.setattr(oauth, "start_device_login", lambda *a, **k: _challenge(250))
    monkeypatch.setattr(oauth_sdk, "token_request", always_down)
    fake_time = types.SimpleNamespace(sleep=lambda _s: None, monotonic=lambda: float(next(clock)))
    monkeypatch.setattr(oauth, "time", fake_time)
    with pytest.raises(CliError) as caught:
        oauth.device_login("https://x.test", client_id="oc", say=lambda _m: None)
    assert caught.value.code == "network_error"
    assert caught.value.details["endpoint"] == "https://x.test/oauth/token"
    assert caught.value.details["exception_type"] == "OAuthTransportError"


def test_ten_other_profiles_on_one_connection_warn_about_the_login_cap() -> None:
    new = OAuthSession(access="x", refresh="12.11.s.m", expires_at=0, client_id="c", grant_id=12)
    others: dict[str, tuple[str, OAuthSession | None]] = {
        f"p{n}": (
            "https://app.mammoth.io",
            OAuthSession(
                access="y", refresh=f"12.{n}.s.m", expires_at=0, client_id="c", grant_id=12
            ),
        )
        for n in range(oauth.MAX_LOGINS_PER_CONNECTION)
    }
    note = oauth.logins_over_cap_note("https://app.mammoth.io", new, others)
    assert note is not None and "least recently used" in note
    del others["p0"]
    assert oauth.logins_over_cap_note("https://app.mammoth.io", new, others) is None
