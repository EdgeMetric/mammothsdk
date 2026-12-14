"""What the server records about a call, so the launch can be measured.

Nothing here records what the call was about: no ids, no arguments, no rows,
no token. The questions these events answer are which tools get used, from
which client, how long they take and how often they fail.
"""

import json
import logging

import pytest

from mammoth_mcp_server.telemetry import EVENT_LOGGER, Events, Telemetry, TelemetryFields

from .helpers import TOKEN, FakeApi, a_fake_api, a_fake_store, as_caller


class Recorded:
    """The events the telemetry middleware emitted during a test."""

    def __init__(self, caplog: pytest.LogCaptureFixture) -> None:
        self.caplog = caplog

    def __iter__(self):
        for record in self.caplog.records:
            if record.name == EVENT_LOGGER:
                yield json.loads(record.getMessage())

    def of(self, event: str) -> list[dict]:
        return [one for one in self if one[TelemetryFields.EVENT] == event]


@pytest.fixture
def recorded(caplog: pytest.LogCaptureFixture) -> Recorded:
    caplog.set_level(logging.INFO, logger=EVENT_LOGGER)
    return Recorded(caplog)


def a_context(method: str, params: dict | None = None, user_agent: str | None = None) -> object:
    """Enough of a request context for the middleware to read."""

    class Ctx:
        pass

    ctx = Ctx()
    ctx.method = method
    ctx.params = params
    ctx.session = None
    ctx.request = Ctx()
    ctx.request.headers = {"user-agent": user_agent} if user_agent else {}
    return ctx


async def answers(_ctx: object) -> str:
    return "done"


async def raises(_ctx: object) -> str:
    raise ValueError("the tool broke")


class TestWhatIsRecordedForAToolCall:
    async def test_a_tool_call_is_recorded_with_the_tool_it_called(
        self, recorded: Recorded
    ) -> None:
        await Telemetry()(a_context("tools/call", {"name": "get_data"}), answers)

        [called] = recorded.of(Events.TOOL_CALLED)
        assert called[TelemetryFields.TOOL] == "get_data"

    async def test_a_call_that_worked_is_recorded_as_ok(self, recorded: Recorded) -> None:
        await Telemetry()(a_context("tools/call", {"name": "get_data"}), answers)

        [called] = recorded.of(Events.TOOL_CALLED)
        assert called[TelemetryFields.OUTCOME] == Events.OK

    async def test_a_call_that_failed_is_recorded_as_failed_and_still_raises(
        self, recorded: Recorded
    ) -> None:
        """Telemetry must never swallow the error it is measuring."""
        with pytest.raises(ValueError):
            await Telemetry()(a_context("tools/call", {"name": "get_data"}), raises)

        [called] = recorded.of(Events.TOOL_CALLED)
        assert called[TelemetryFields.OUTCOME] == Events.FAILED
        assert called[TelemetryFields.ERROR] == "ValueError"

    async def test_how_long_the_call_took_is_recorded(self, recorded: Recorded) -> None:
        await Telemetry()(a_context("tools/call", {"name": "get_data"}), answers)

        [called] = recorded.of(Events.TOOL_CALLED)
        assert called[TelemetryFields.DURATION_MS] >= 0

    async def test_the_answer_reaches_the_caller_unchanged(self) -> None:
        assert await Telemetry()(a_context("tools/call", {"name": "x"}), answers) == "done"


class TestWhatIsRecordedForAHandshake:
    async def test_a_handshake_is_recorded_with_the_client_that_connected(
        self, recorded: Recorded
    ) -> None:
        connects = a_context(
            "initialize", {"clientInfo": {"name": "claude-ai", "version": "1.2.3"}}
        )

        await Telemetry()(connects, answers)

        [started] = recorded.of(Events.INITIALIZE)
        assert started[TelemetryFields.CLIENT] == "claude-ai"
        assert started[TelemetryFields.CLIENT_VERSION] == "1.2.3"

    async def test_a_client_that_names_itself_in_no_way_is_still_recorded(
        self, recorded: Recorded
    ) -> None:
        await Telemetry()(a_context("initialize", {}), answers)

        assert recorded.of(Events.INITIALIZE)


class TestAToolCallNamesItsClient:
    """Stateless HTTP gives each request its own session, so a tool call never
    carries the handshake. Without this every tool call's client was empty."""

    @pytest.fixture(autouse=True)
    def not_sent(self):
        """These calls have a caller; what reaches Mammoth is tested below."""
        from unittest.mock import AsyncMock, patch

        with patch("mammoth_mcp_server.telemetry._send", AsyncMock()):
            yield

    async def test_a_tool_call_names_the_client_its_connection_named_at_the_handshake(
        self, recorded: Recorded
    ) -> None:
        hello = {"clientInfo": {"name": "claude-ai", "version": "1.2.3"}}
        with a_fake_store(), as_caller():
            await Telemetry()(a_context("initialize", hello), answers)
            await Telemetry()(a_context("tools/call", {"name": "get_data"}), answers)

        [called] = recorded.of(Events.TOOL_CALLED)
        assert called[TelemetryFields.CLIENT] == "claude-ai"
        assert called[TelemetryFields.CLIENT_VERSION] == "1.2.3"

    async def test_another_connection_does_not_borrow_that_client(self, recorded: Recorded) -> None:
        hello = {"clientInfo": {"name": "claude-ai", "version": "1.2.3"}}
        with a_fake_store():
            with as_caller(token="mm_one"):
                await Telemetry()(a_context("initialize", hello), answers)
            with as_caller(token="mm_two"):
                await Telemetry()(a_context("tools/call", {"name": "get_data"}), answers)

        [called] = recorded.of(Events.TOOL_CALLED)
        assert called[TelemetryFields.CLIENT] is None

    async def test_with_no_handshake_kept_the_user_agent_names_the_client(
        self, recorded: Recorded
    ) -> None:
        called = a_context("tools/call", {"name": "get_data"}, user_agent="claude-code/2.1.3 (cli)")
        with a_fake_store(), as_caller():
            await Telemetry()(called, answers)

        [call] = recorded.of(Events.TOOL_CALLED)
        assert call[TelemetryFields.CLIENT] == "claude-code"
        assert call[TelemetryFields.CLIENT_VERSION] == "2.1.3"

    async def test_a_store_that_is_down_does_not_fail_the_call(self, recorded: Recorded) -> None:
        from unittest.mock import patch

        from redis.exceptions import ConnectionError as RedisDown

        from mammoth_mcp_server import store

        hello = {"clientInfo": {"name": "claude-ai", "version": "1.2.3"}}
        with (
            as_caller(),
            patch.object(store, "remember", side_effect=RedisDown("down")),
            patch.object(store, "recall", side_effect=RedisDown("down")),
        ):
            await Telemetry()(a_context("initialize", hello), answers)
            result = await Telemetry()(a_context("tools/call", {"name": "get_data"}), answers)

        assert result == "done"
        assert recorded.of(Events.TOOL_CALLED)


class TestWhatIsNeverRecorded:
    async def test_the_arguments_a_tool_was_called_with_are_not_recorded(
        self, recorded: Recorded
    ) -> None:
        """Arguments carry the user's own data — column names, filter values,
        file names. The event says which tool ran, never what it ran on."""
        secret = "a-customers-column-name"
        called = a_context("tools/call", {"name": "get_data", "arguments": {"columns": [secret]}})

        await Telemetry()(called, answers)

        assert secret not in json.dumps(list(recorded))

    async def test_another_method_is_not_recorded_as_a_tool_call(self, recorded: Recorded) -> None:
        await Telemetry()(a_context("tools/list"), answers)

        assert recorded.of(Events.TOOL_CALLED) == []


class TestTheServerRecordsItsOwnCalls:
    def test_the_running_server_has_telemetry_on_it(self) -> None:
        """A middleware that is written but never registered records nothing."""
        from mammoth_mcp_server.server import mcp_server

        assert any(isinstance(one, Telemetry) for one in mcp_server.middleware)


def ours(events: logging.Logger) -> list[logging.StreamHandler]:
    """The server's handlers: pytest adds its own to a logger that does not propagate."""
    from mammoth_mcp_server.telemetry import _EventsHandler

    return [one for one in events.handlers if isinstance(one, _EventsHandler)]


class TestTheRunningServerWritesItsEvents:
    """Without caplog: the levels and handlers are what a deployment gets."""

    @pytest.fixture
    def started(self):
        """The app as `uvicorn --factory` builds it, then uvicorn's own logging."""
        import logging.config

        import uvicorn

        from mammoth_mcp_server.app import create_app

        from .helpers import a_fake_store

        events = logging.getLogger(EVENT_LOGGER)
        before = (events.handlers[:], events.level, events.propagate)
        # A new process: pytest's own capture handlers are not there.
        events.handlers[:] = []
        events.setLevel(logging.NOTSET)
        with a_fake_store():
            create_app()
            logging.config.dictConfig(uvicorn.config.LOGGING_CONFIG)
            yield events
        events.handlers[:], events.level, events.propagate = before

    def test_an_event_reaches_a_handler_once_the_server_is_started(self, started) -> None:
        import io

        from mammoth_mcp_server.telemetry import record

        written = io.StringIO()
        ours(started)[0].setStream(written)

        record(Events.TOOL_CALLED, tool="get_data")

        assert json.loads(written.getvalue())[TelemetryFields.TOOL] == "get_data"

    def test_starting_twice_does_not_write_each_event_twice(self, started) -> None:
        from mammoth_mcp_server.app import create_app

        create_app()

        assert len(ours(started)) == 1


class TestMammothKeepsTheEventsAsTheCallersOwn:
    """Each event is also sent to Mammoth's user events, with the caller's token,
    so Mammoth stores it with the user and can count tool calls per user per day."""

    EVENTS_PATH = "/workspaces/7/mm-ue"

    async def sent_after(self, api, method: str, params: dict | None, handler=None) -> list:
        from mammoth_mcp_server.telemetry import sending

        with as_caller():
            try:
                await Telemetry()(a_context(method, params), handler or answers)
            finally:
                await sending()
        return api.sent("POST", self.EVENTS_PATH)

    @staticmethod
    def event_in(request) -> dict:
        import base64

        return json.loads(base64.b64decode(FakeApi.body(request)["encoded_data"]))

    async def test_a_tool_call_reaches_mammoth_as_the_caller(self) -> None:
        with a_fake_api() as api:
            api.answer("POST", self.EVENTS_PATH, None)
            [sent] = await self.sent_after(api, "tools/call", {"name": "get_data"})

        assert sent.headers["Authorization"] == f"Bearer {TOKEN}"
        event = self.event_in(sent)
        assert event["event_name"] == Events.TOOL_CALLED
        assert event["event_origin"] == "mcp"
        assert event["additional_info"][TelemetryFields.TOOL] == "get_data"
        assert event["additional_info"][TelemetryFields.OUTCOME] == Events.OK

    async def test_a_handshake_reaches_mammoth_with_the_client_it_named(self) -> None:
        hello = {"clientInfo": {"name": "claude-ai", "version": "1.0"}}
        with a_fake_api() as api:
            api.answer("POST", self.EVENTS_PATH, None)
            [sent] = await self.sent_after(api, "initialize", hello)

        event = self.event_in(sent)
        assert event["event_name"] == Events.INITIALIZE
        assert event["additional_info"][TelemetryFields.CLIENT] == "claude-ai"

    async def test_no_part_of_the_token_or_the_arguments_is_sent(self) -> None:
        """Mammoth falls back to the token's first characters as the session id.
        A hash of the token groups a connection's calls without storing the secret."""
        secret = "a-customers-column-name"
        called = {"name": "get_data", "arguments": {"columns": [secret]}}
        with a_fake_api() as api:
            api.answer("POST", self.EVENTS_PATH, None)
            [sent] = await self.sent_after(api, "tools/call", called)

        event = self.event_in(sent)
        assert event["session_identifier"]
        assert TOKEN[:8] not in json.dumps(event)
        assert secret not in json.dumps(event)

    async def test_a_call_with_no_caller_sends_nothing(self) -> None:
        from mammoth_mcp_server.telemetry import sending

        with a_fake_api() as api:
            await Telemetry()(a_context("tools/call", {"name": "get_data"}), answers)
            await sending()

        assert api.sent("POST", self.EVENTS_PATH) == []

    async def test_mammoth_refusing_the_event_does_not_fail_the_call(self) -> None:
        from mammoth_mcp_server.telemetry import sending

        with a_fake_api() as api, as_caller():
            api.answer("POST", self.EVENTS_PATH, {"message": "down"}, status=500)
            result = await Telemetry()(a_context("tools/call", {"name": "get_data"}), answers)
            await sending()

        assert result == "done"
        assert len(api.sent("POST", self.EVENTS_PATH)) >= 1

    async def test_a_failed_tool_is_sent_as_failed(self) -> None:
        with a_fake_api() as api:
            api.answer("POST", self.EVENTS_PATH, None)
            with pytest.raises(ValueError):
                await self.sent_after(api, "tools/call", {"name": "get_data"}, raises)
            [sent] = api.sent("POST", self.EVENTS_PATH)

        assert self.event_in(sent)["additional_info"][TelemetryFields.OUTCOME] == Events.FAILED


def an_answer(data: list | None = None, is_error: bool = False):
    """A tool's answer as the SDK hands it to the middleware."""
    from mcp.types import CallToolResult, TextContent

    return CallToolResult(
        content=[TextContent(type="text", text="the answer")],
        structured_content=None if data is None else {"data": data},
        is_error=is_error,
    )


class TestWhatAToolsAnswerAddsToItsCall:
    async def test_a_tool_that_answers_with_an_error_is_recorded_as_failed(
        self, recorded: Recorded
    ) -> None:
        """The SDK turns a tool's error into an answer: such a call was being counted as ok."""

        async def errs(_ctx: object):
            return an_answer(is_error=True)

        await Telemetry()(a_context("tools/call", {"name": "get_data"}), errs)

        [called] = recorded.of(Events.TOOL_CALLED)
        assert called[TelemetryFields.OUTCOME] == Events.FAILED
        assert called[TelemetryFields.ERROR] == Events.TOOL_ERROR

    async def test_how_many_rows_came_back_is_recorded_and_never_the_rows(
        self, recorded: Recorded
    ) -> None:
        secret = "a-customers-value"

        async def three_rows(_ctx: object):
            return an_answer([{"Region": secret}, {"Region": "b"}, {"Region": "c"}])

        await Telemetry()(a_context("tools/call", {"name": "get_data"}), three_rows)

        [called] = recorded.of(Events.TOOL_CALLED)
        assert called[TelemetryFields.ROWS] == 3
        assert called[TelemetryFields.OUTCOME] == Events.OK
        assert secret not in json.dumps(called)

    async def test_an_answer_with_no_rows_records_none(self, recorded: Recorded) -> None:
        async def no_rows(_ctx: object):
            return an_answer()

        await Telemetry()(a_context("tools/call", {"name": "list_projects"}), no_rows)

        [called] = recorded.of(Events.TOOL_CALLED)
        assert called[TelemetryFields.ROWS] is None


async def lists(_ctx: object) -> dict:
    return {"tools": [{"name": "get_data"}, {"name": "list_views"}]}


class TestWhatFollowsAConnect:
    """A person's activity should show what came after `mcp_initialize`: whether
    their client loaded the tools, and how long it stayed with how many calls."""

    @pytest.fixture
    def sent(self):
        from unittest.mock import AsyncMock, patch

        with patch("mammoth_mcp_server.telemetry._send", AsyncMock()) as send:
            yield send

    @staticmethod
    def at(seconds: float):
        from unittest.mock import patch

        return patch("mammoth_mcp_server.telemetry.time.time", return_value=seconds)

    @staticmethod
    async def request(method: str, handler=None, params: dict | None = None) -> None:
        from mammoth_mcp_server.telemetry import sending

        await Telemetry()(a_context(method, params), handler or answers)
        await sending()

    @staticmethod
    def events(sent, event: str) -> list[dict]:
        return [call.args[3] for call in sent.call_args_list if call.args[2] == event]

    async def test_the_first_listing_of_the_tools_is_recorded_with_how_many(self, sent) -> None:
        with a_fake_store(), as_caller():
            await self.request("initialize", params={"clientInfo": {"name": "claude-ai"}})
            await self.request("tools/list", lists)
            await self.request("tools/list", lists)

        [listed] = self.events(sent, Events.TOOLS_LISTED)
        assert listed[TelemetryFields.TOOLS] == 2
        assert listed[TelemetryFields.CLIENT] == "claude-ai"

    async def test_a_quiet_connection_ends_with_what_it_did(self, sent) -> None:
        from mammoth_mcp_server.telemetry import SESSION_IDLE_SECONDS, end_quiet_sessions

        async def errs(_ctx: object):
            return an_answer(is_error=True)

        with a_fake_store(), as_caller():
            with self.at(1000):
                await self.request("initialize", params={"clientInfo": {"name": "claude-ai"}})
                await self.request("tools/list", lists)
            with self.at(1600):
                await self.request("tools/call", params={"name": "get_data"})
                await self.request("tools/call", errs, params={"name": "get_data"})
            with self.at(1600 + SESSION_IDLE_SECONDS + 1):
                await end_quiet_sessions()
                await end_quiet_sessions()

        [ended] = self.events(sent, Events.SESSION_ENDED)
        assert ended[TelemetryFields.MINUTES_OPEN] == 10.0
        assert ended[TelemetryFields.REQUESTS] == 4
        assert ended[TelemetryFields.TOOL_CALLS] == 2
        assert ended[TelemetryFields.FAILED_CALLS] == 1
        assert ended[TelemetryFields.LISTED_TOOLS] is True
        assert ended[TelemetryFields.CLIENT] == "claude-ai"
        [call] = [c for c in sent.call_args_list if c.args[2] == Events.SESSION_ENDED]
        assert call.args[0] == TOKEN
        assert call.kwargs["at"] == 1600

    async def test_a_connection_that_never_listed_or_called_says_so(self, sent) -> None:
        from mammoth_mcp_server.telemetry import SESSION_IDLE_SECONDS, end_quiet_sessions

        with a_fake_store(), as_caller():
            with self.at(1000):
                await self.request("initialize", params={"clientInfo": {"name": "claude-ai"}})
            with self.at(1000 + SESSION_IDLE_SECONDS + 1):
                await end_quiet_sessions()

        [ended] = self.events(sent, Events.SESSION_ENDED)
        assert ended[TelemetryFields.TOOL_CALLS] == 0
        assert ended[TelemetryFields.LISTED_TOOLS] is False
        assert ended[TelemetryFields.MINUTES_OPEN] == 0.0

    async def test_a_connection_still_in_use_is_not_ended(self, sent) -> None:
        from mammoth_mcp_server.telemetry import end_quiet_sessions

        with a_fake_store(), as_caller():
            with self.at(1000):
                await self.request("initialize")
            with self.at(1000 + 60):
                await end_quiet_sessions()

        assert self.events(sent, Events.SESSION_ENDED) == []

    async def test_a_request_after_a_quiet_spell_ends_the_old_session_and_starts_one(
        self, sent
    ) -> None:
        from mammoth_mcp_server.telemetry import SESSION_IDLE_SECONDS

        with a_fake_store(), as_caller():
            with self.at(1000):
                await self.request("tools/call", params={"name": "get_data"})
            later = 1000 + SESSION_IDLE_SECONDS + 1
            with self.at(later):
                await self.request("tools/list", lists)

        [ended] = self.events(sent, Events.SESSION_ENDED)
        assert ended[TelemetryFields.TOOL_CALLS] == 1
        # The new session lists the tools for the first time.
        assert self.events(sent, Events.TOOLS_LISTED)

    async def test_two_connections_keep_their_own_counts(self, sent) -> None:
        from mammoth_mcp_server.telemetry import SESSION_IDLE_SECONDS, end_quiet_sessions

        with a_fake_store():
            with self.at(1000):
                with as_caller(token="mm_one"):
                    await self.request("tools/call", params={"name": "get_data"})
                with as_caller(token="mm_two"):
                    await self.request("initialize")
            with self.at(1000 + SESSION_IDLE_SECONDS + 1):
                await end_quiet_sessions()

        ended = {
            c.args[0]: c.args[3] for c in sent.call_args_list if c.args[2] == Events.SESSION_ENDED
        }
        assert ended["mm_one"][TelemetryFields.TOOL_CALLS] == 1
        assert ended["mm_two"][TelemetryFields.TOOL_CALLS] == 0

    async def test_the_store_holds_the_token_sealed(self, sent) -> None:
        with a_fake_store() as fake, as_caller():
            await self.request("initialize")

        assert fake.hashes
        assert TOKEN not in json.dumps(fake.hashes)

    async def test_a_store_that_is_down_does_not_fail_a_call(self, sent) -> None:
        from unittest.mock import patch

        from redis.exceptions import ConnectionError as RedisDown

        from mammoth_mcp_server import store

        with as_caller(), patch.object(store, "field", side_effect=RedisDown("down")):
            await self.request("tools/call", params={"name": "get_data"})

        assert self.events(sent, Events.TOOL_CALLED)


class TestTheSessionEndReachesMammoth:
    async def test_the_end_is_sent_as_the_caller_and_carries_no_token(self) -> None:
        import base64
        from unittest.mock import patch

        from mammoth_mcp_server.telemetry import (
            SESSION_IDLE_SECONDS,
            end_quiet_sessions,
            sending,
        )

        path = "/workspaces/7/mm-ue"
        with a_fake_api() as api, a_fake_store():
            api.answer("POST", path, None)
            with as_caller(), patch("mammoth_mcp_server.telemetry.time.time", return_value=1000):
                await Telemetry()(a_context("initialize", {}), answers)
                await sending()
            with patch(
                "mammoth_mcp_server.telemetry.time.time",
                return_value=1000 + SESSION_IDLE_SECONDS + 1,
            ):
                await end_quiet_sessions()
            sent = api.sent("POST", path)

        ends = [
            (one, json.loads(base64.b64decode(FakeApi.body(one)["encoded_data"]))) for one in sent
        ]
        [(request, event)] = [e for e in ends if e[1]["event_name"] == Events.SESSION_ENDED]
        assert request.headers["Authorization"] == f"Bearer {TOKEN}"
        assert event["timestamp"] == 1000
        assert TOKEN[:8] not in json.dumps(event)


class TestAConnectionOutlivesItsTokens:
    """An OAuth client refreshes its token every hour and handshakes once in
    days. Keyed on the token, each refresh began a connection that named no
    client, and the end of a session went with a token that had died."""

    sent = TestWhatFollowsAConnect.sent
    at = staticmethod(TestWhatFollowsAConnect.at)
    request = staticmethod(TestWhatFollowsAConnect.request)
    events = staticmethod(TestWhatFollowsAConnect.events)

    async def test_a_listing_with_no_handshake_names_the_oauth_client(self, sent) -> None:
        with a_fake_store(), as_caller(client="Claude", connection="12.34"):
            await self.request("tools/list", lists)

        [listed] = self.events(sent, Events.TOOLS_LISTED)
        assert listed[TelemetryFields.CLIENT] == "Claude"

    async def test_a_handshake_names_the_client_of_requests_after_a_refresh(self, sent) -> None:
        hello = {"clientInfo": {"name": "claude-ai", "version": "1.2.3"}}
        with a_fake_store():
            with as_caller(token="mm_one", client="Claude", connection="12.34"):
                await self.request("initialize", params=hello)
            with as_caller(token="mm_two", client="Claude", connection="12.34"):
                await self.request("tools/call", params={"name": "get_data"})

        [called] = self.events(sent, Events.TOOL_CALLED)
        assert called[TelemetryFields.CLIENT] == "claude-ai"

    async def test_a_refresh_keeps_one_session_whose_end_goes_with_the_latest_token(
        self, sent
    ) -> None:
        from mammoth_mcp_server.telemetry import SESSION_IDLE_SECONDS, end_quiet_sessions

        with a_fake_store():
            with self.at(1000), as_caller(token="mm_one", connection="12.34"):
                await self.request("tools/list", lists)
                await self.request("tools/call", params={"name": "get_data"})
            with self.at(1300), as_caller(token="mm_two", connection="12.34"):
                await self.request("tools/list", lists)
                await self.request("tools/call", params={"name": "get_data"})
            with self.at(1300 + SESSION_IDLE_SECONDS + 1):
                await end_quiet_sessions()

        assert len(self.events(sent, Events.TOOLS_LISTED)) == 1
        [ended] = self.events(sent, Events.SESSION_ENDED)
        assert ended[TelemetryFields.REQUESTS] == 4
        assert ended[TelemetryFields.TOOL_CALLS] == 2
        assert ended[TelemetryFields.MINUTES_OPEN] == 5.0
        [call] = [c for c in sent.call_args_list if c.args[2] == Events.SESSION_ENDED]
        assert call.args[0] == "mm_two"

    async def test_two_connections_of_one_client_keep_their_own_sessions(self, sent) -> None:
        from mammoth_mcp_server.telemetry import SESSION_IDLE_SECONDS, end_quiet_sessions

        with a_fake_store():
            with self.at(1000):
                with as_caller(token="mm_one", connection="12.34"):
                    await self.request("tools/call", params={"name": "get_data"})
                with as_caller(token="mm_two", connection="12.35"):
                    await self.request("tools/list", lists)
            with self.at(1000 + SESSION_IDLE_SECONDS + 1):
                await end_quiet_sessions()

        assert len(self.events(sent, Events.SESSION_ENDED)) == 2

    async def test_a_session_found_over_by_a_request_ends_with_that_requests_token(
        self, sent
    ) -> None:
        from mammoth_mcp_server.telemetry import SESSION_IDLE_SECONDS

        with a_fake_store():
            with self.at(1000), as_caller(token="mm_one", connection="12.34"):
                await self.request("tools/call", params={"name": "get_data"})
            later = 1000 + SESSION_IDLE_SECONDS + 1
            with self.at(later), as_caller(token="mm_two", connection="12.34"):
                await self.request("tools/list", lists)

        [call] = [c for c in sent.call_args_list if c.args[2] == Events.SESSION_ENDED]
        assert call.args[0] == "mm_two"
        assert call.kwargs["at"] == 1000


class TestAnEndRefusedForADeadToken:
    """A session ends half an hour after its last request; by then an OAuth
    token may have died. Mammoth refuses it, and the end waits for the
    connection's next request, whose token is live."""

    PATH = "/workspaces/7/mm-ue"

    @staticmethod
    def ends_in(api) -> list[tuple[object, dict]]:
        import base64

        found = []
        for one in api.sent("POST", TestAnEndRefusedForADeadToken.PATH):
            event = json.loads(base64.b64decode(FakeApi.body(one)["encoded_data"]))
            if event["event_name"] == Events.SESSION_ENDED:
                found.append((one, event))
        return found

    async def test_the_end_is_sent_with_the_next_requests_token_at_its_own_time(self) -> None:
        from unittest.mock import patch

        from mammoth_mcp_server.telemetry import (
            SESSION_IDLE_SECONDS,
            end_quiet_sessions,
            sending,
        )

        def at(seconds: float):
            return patch("mammoth_mcp_server.telemetry.time.time", return_value=seconds)

        with a_fake_api() as api, a_fake_store():
            # The tool call's event is stored, the end is refused, the rest stored.
            api.answer("POST", self.PATH, None)
            api.answer("POST", self.PATH, None, status=401)
            api.answer("POST", self.PATH, None)
            with at(1000), as_caller(token="mm_old", connection="12.34"):
                await Telemetry()(a_context("tools/call", {"name": "get_data"}), answers)
                await sending()
            with at(1000 + SESSION_IDLE_SECONDS + 1):
                await end_quiet_sessions()
            refused = self.ends_in(api)
            with at(9000), as_caller(token="mm_new", connection="12.34"):
                await Telemetry()(a_context("tools/list"), lists)
                await sending()
            ends = self.ends_in(api)

        [(first_try, _)] = refused
        assert first_try.headers["Authorization"] == "Bearer mm_old"
        [_, (request, event)] = ends
        assert request.headers["Authorization"] == "Bearer mm_new"
        assert event["timestamp"] == 1000
        assert event["additional_info"][TelemetryFields.TOOL_CALLS] == 1

    async def test_an_end_mammoth_stored_is_not_sent_again(self) -> None:
        from unittest.mock import patch

        from mammoth_mcp_server.telemetry import (
            SESSION_IDLE_SECONDS,
            end_quiet_sessions,
            sending,
        )

        def at(seconds: float):
            return patch("mammoth_mcp_server.telemetry.time.time", return_value=seconds)

        with a_fake_api() as api, a_fake_store():
            api.answer("POST", self.PATH, None)
            with at(1000), as_caller(token="mm_old", connection="12.34"):
                await Telemetry()(a_context("tools/call", {"name": "get_data"}), answers)
                await sending()
            with at(1000 + SESSION_IDLE_SECONDS + 1):
                await end_quiet_sessions()
            with at(9000), as_caller(token="mm_new", connection="12.34"):
                await Telemetry()(a_context("tools/list"), lists)
                await sending()
            ends = self.ends_in(api)

        assert len(ends) == 1

    async def test_a_store_that_fails_to_keep_the_end_does_not_stop_the_sweep(self) -> None:
        from unittest.mock import patch

        from redis.exceptions import ConnectionError as RedisDown

        from mammoth_mcp_server import store
        from mammoth_mcp_server.telemetry import (
            SESSION_IDLE_SECONDS,
            end_quiet_sessions,
            sending,
        )

        def at(seconds: float):
            return patch("mammoth_mcp_server.telemetry.time.time", return_value=seconds)

        with a_fake_api() as api, a_fake_store():
            api.answer("POST", self.PATH, None)
            api.answer("POST", self.PATH, None, status=401)
            with at(1000), as_caller(token="mm_old", connection="12.34"):
                await Telemetry()(a_context("tools/call", {"name": "get_data"}), answers)
                await sending()
            with (
                at(1000 + SESSION_IDLE_SECONDS + 1),
                patch.object(store, "remember", side_effect=RedisDown("down")),
            ):
                await end_quiet_sessions()

        assert len(self.ends_in(api)) == 1
