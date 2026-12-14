"""What the server records about a call, so the launch can be measured.

One JSON line per event, on its own logger, so a deployment ships these to its
own analytics without parsing the server's ordinary logs. Each event is also
sent to Mammoth's user events with the caller's own token, so Mammoth stores it
with the user, as it stores the web app's events.

What is recorded is the shape of the traffic: which tool ran, from which
client, how long it took and whether it failed. What is never recorded is what
the call was about. A tool's arguments carry the user's own data — column
names, filter values, file names — so the name of the tool is kept and the
arguments are dropped on the floor. No token, no id and no row ever reaches an
event. One argument is kept: the connector a user connects, which is a name
from Mammoth's own list of connectors, not the user's data. Of a tool's answer,
only how many rows came back and whether it was an error are kept.

So that a person's activity shows what followed a connect, the server also
says when a connection first listed its tools, and when a connection went quiet:
how long it was open, how many requests and tool calls it made and how many
failed. The server keeps those counts per connection in its store until then,
with the caller's latest token sealed, because the end is sent as the caller too.

A connection is what Mammoth names one (`TokenClaims.CONNECTION`), not the
token: an OAuth client refreshes its token every hour, and each refresh would
otherwise start a connection that never said which client it is. A token that
has died by the time its session's end is sent cannot send it; the end then
waits for the connection's next request, and goes with that request's token.
"""

import asyncio
import base64
import hashlib
import json
import logging
import sys
import time
from typing import Any, TextIO
from urllib.parse import urlsplit

from cryptography.fernet import InvalidToken
from mammoth.exceptions import MammothAuthError, MammothError
from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.auth.provider import AccessToken
from mcp.server.context import HandlerResult, ServerRequestContext
from redis.exceptions import RedisError

from . import sdk, store
from .config import SERVER_URL
from .consts import TokenClaims

EVENT_LOGGER = "mammoth_mcp_server.events"
_log = logging.getLogger(EVENT_LOGGER)
# Not the events logger: its every line is an event.
_problems = logging.getLogger(__name__)


class Events:
    """The events this server emits, and the outcomes a call can have."""

    INITIALIZE = "mcp_initialize"
    TOOLS_LISTED = "mcp_tools_listed"
    TOOL_CALLED = "mcp_tool_called"
    SESSION_ENDED = "mcp_session_ended"
    SOURCE_LINKED = "mcp_source_linked"
    SOURCE_CONNECTED = "mcp_source_connected"
    NEW_DATASETS = "mcp_new_datasets"
    OK = "ok"
    FAILED = "failed"
    # The error of a call whose tool answered with an error rather than raising.
    TOOL_ERROR = "tool_error"


class TelemetryFields:
    """The keys an event carries. Analytics reads these names."""

    EVENT = "event"
    TOOL = "tool"
    CLIENT = "client"
    CLIENT_VERSION = "client_version"
    DURATION_MS = "duration_ms"
    OUTCOME = "outcome"
    ERROR = "error"
    CONNECTOR = "connector"
    STATUS = "status"
    DATASETS = "datasets"
    TOOLS = "tools"
    LISTED_TOOLS = "listed_tools"
    ROWS = "rows"
    MINUTES_OPEN = "minutes_open"
    REQUESTS = "requests"
    TOOL_CALLS = "tool_calls"
    FAILED_CALLS = "failed_calls"


# The JSON-RPC methods worth an event of their own.
_INITIALIZE = "initialize"
_TOOL_CALL = "tools/call"
_TOOLS_LIST = "tools/list"


class _EventsHandler(logging.StreamHandler[TextIO]):
    """The handler `write_events` adds, so a second call can find it."""


def write_events() -> None:
    """Send the events to stdout, one JSON line each.

    Nothing else configures this logger: uvicorn configures only its own, so
    without this the level stays WARNING and every event is dropped. Calling it
    again changes nothing.
    """
    if any(isinstance(one, _EventsHandler) for one in _log.handlers):
        return
    _log.addHandler(_EventsHandler(sys.stdout))
    _log.setLevel(logging.INFO)
    # The line is already the whole event; the root logger would add a second copy.
    _log.propagate = False


# What Mammoth's user events call the part of the product an event came from.
_ORIGIN = "mcp"
_USER_EVENTS_PATH = "/workspaces/{workspace_id}/mm-ue"
# Kept until done: the event loop holds a task only weakly.
_sending: set[asyncio.Task[None]] = set()
# The client a connection named at its handshake, kept so its later requests
# can name it too.
_CLIENTS = "client"
_CLIENT_SECONDS = 24 * 60 * 60
# What each connection did so far, until it goes quiet. A client with Mammoth
# loaded checks in every few minutes, so half an hour of nothing is an end.
_SESSIONS = "session"
SESSION_IDLE_SECONDS = 30 * 60
SESSION_SWEEP_SECONDS = 5 * 60
# Long enough for a worker to send the end; Redis drops one no worker took.
_SESSION_SECONDS = 2 * 24 * 60 * 60
# The end of a session whose token had died, until its connection comes back.
_UNSENT = "unsent_end"


class _Session:
    """The fields of one connection's record in the store."""

    STARTED = "started"
    LAST_SEEN = "last_seen"
    CALLER = "caller"
    LISTED = "listed"


def record(event: str, **fields: Any) -> None:
    """Emit one event, as a single JSON line, and send it to Mammoth."""
    _log.info(json.dumps({TelemetryFields.EVENT: event, **fields}))
    caller = get_access_token()
    if caller is None:
        return
    _in_background(_send(caller.token, _workspace(caller), event, fields, _connection(caller)))


def _in_background(work: Any) -> None:
    """Run it without the caller waiting: the caller waits on the tool, not on its measurement."""
    task = asyncio.get_running_loop().create_task(work)
    _sending.add(task)
    task.add_done_callback(_sending.discard)


def _workspace(caller: AccessToken) -> Any:
    return (caller.claims or {})[TokenClaims.WORKSPACE_ID]


async def sending() -> None:
    """Wait until every event on its way to Mammoth got there or failed."""
    await asyncio.gather(*_sending)


async def _send(
    token: str,
    workspace_id: Any,
    event: str,
    fields: dict[str, Any],
    connection: str,
    at: float | None = None,
) -> bool:
    """Store one event in Mammoth as the caller's own. A failure is logged, never raised.

    Returns False only when Mammoth refused the token, so the event could go
    again with a live one; any other failure is not worth a second try.
    """
    path = _USER_EVENTS_PATH.format(workspace_id=workspace_id)
    happened = _user_event(connection, event, fields, time.time() if at is None else at)
    encoded = base64.b64encode(json.dumps(happened).encode()).decode()
    try:
        async with sdk.client_with(token) as client:
            # The SDK has no method for this route; one would need a mammoth-io release.
            await client.request_json("POST", path, json={"encoded_data": encoded})
    except MammothAuthError:
        _problems.warning("Mammoth refused the token the %s event was sent with", event)
        return False
    except MammothError:
        _problems.warning("Mammoth did not store the %s event", event, exc_info=True)
    return True


def _user_event(connection: str, event: str, fields: dict[str, Any], at: float) -> dict[str, Any]:
    """The event as Mammoth's user events take it. Mammoth adds the user from the token."""
    return {
        "event_name": event,
        "event_origin": _ORIGIN,
        "event_context": {},
        "additional_info": fields,
        # The fields a browser fills in. Here the client stands in for the browser.
        "browser_name": fields.get(TelemetryFields.CLIENT) or "",
        "browser_version": fields.get(TelemetryFields.CLIENT_VERSION) or "",
        "browser_size": {},
        "device_info": sdk.USER_AGENT,
        "domain": urlsplit(SERVER_URL).netloc,
        "os_name": "",
        # Empty: Mammoth fills in the caller's own email.
        "email_id": "",
        "user_name": "",
        "timestamp": at,
        # Without it Mammoth keeps the token's first characters.
        "session_identifier": connection,
    }


def _connection(caller: AccessToken) -> str:
    """A hash of what Mammoth names the connection by, else of the token.

    It groups one connection's requests and keeps no part of the secret. The
    name survives a token refresh; a Mammoth that predates it gives none, and
    then each token is a connection of its own.
    """
    named = (caller.claims or {}).get(TokenClaims.CONNECTION)
    held = f"connection:{named}" if named else caller.token
    return hashlib.sha256(held.encode()).hexdigest()[:32]


class Telemetry:
    """A `ServerMiddleware` that records each call without changing it.

    It times the handler, records the outcome and re-raises whatever was
    raised: an error the server would have reported must still be reported,
    and measuring it must never be the reason it is swallowed.
    """

    async def __call__(self, ctx: ServerRequestContext[Any, Any], call_next: Any) -> HandlerResult:
        if ctx.method == _INITIALIZE:
            return await self._handshake(ctx, call_next)
        # Every request names its client: most connections never handshake
        # again, and the first a record sees may be any of these.
        who = await _who(ctx)
        if ctx.method == _TOOL_CALL:
            return await self._tool_call(ctx, call_next, who)
        if ctx.method == _TOOLS_LIST:
            return await self._tools_list(ctx, call_next, who)
        _count(_Count(client=who))
        return await call_next(ctx)

    async def _handshake(
        self, ctx: ServerRequestContext[Any, Any], call_next: Any
    ) -> HandlerResult:
        """Who connected, which is the only place a client names itself."""
        client = (ctx.params or {}).get("clientInfo") or {}
        named = {
            TelemetryFields.CLIENT: client.get("name"),
            TelemetryFields.CLIENT_VERSION: client.get("version"),
        }
        record(Events.INITIALIZE, **named)
        await _remember_client(named)
        _count(_Count(client=named))
        return await call_next(ctx)

    async def _tools_list(
        self, ctx: ServerRequestContext[Any, Any], call_next: Any, who: dict[str, Any]
    ) -> HandlerResult:
        """The first time a connection lists the tools: Mammoth is loaded in its chat."""
        listed = await call_next(ctx)
        tools = listed.get("tools") if isinstance(listed, dict) else getattr(listed, "tools", None)
        _count(_Count(client=who, listing=len(tools) if isinstance(tools, list) else None))
        return listed

    async def _tool_call(
        self, ctx: ServerRequestContext[Any, Any], call_next: Any, who: dict[str, Any]
    ) -> HandlerResult:
        """Which tool ran, how long it took, and whether it worked."""
        # The name only. `arguments` is the user's own data and is not read.
        tool = (ctx.params or {}).get("name")
        started = time.monotonic()
        outcome, error, rows = Events.OK, None, None
        try:
            answer = await call_next(ctx)
            # The SDK turns a tool's error into an answer, so most failures raise nothing.
            if _is_error(answer):
                outcome, error = Events.FAILED, Events.TOOL_ERROR
            rows = _rows(answer)
            return answer
        except BaseException as failed:
            outcome, error = Events.FAILED, type(failed).__name__
            raise
        finally:
            record(
                Events.TOOL_CALLED,
                **{
                    TelemetryFields.TOOL: tool,
                    **who,
                    TelemetryFields.DURATION_MS: round((time.monotonic() - started) * 1000),
                    TelemetryFields.OUTCOME: outcome,
                    TelemetryFields.ERROR: error,
                    TelemetryFields.ROWS: rows,
                },
            )
            _count(_Count(client=who, calls=1, failed=int(outcome == Events.FAILED)))


def _is_error(answer: Any) -> bool:
    if isinstance(answer, dict):
        return bool(answer.get("isError"))
    return bool(getattr(answer, "is_error", False))


def _rows(answer: Any) -> int | None:
    """How many rows a tool's `data` held: a count, never the rows."""
    if isinstance(answer, dict):
        content = answer.get("structuredContent")
    else:
        content = getattr(answer, "structured_content", None)
    data = content.get("data") if isinstance(content, dict) else None
    return len(data) if isinstance(data, list) else None


class _Count:
    """What one request adds to its connection's record."""

    def __init__(
        self,
        client: dict[str, Any] | None = None,
        calls: int = 0,
        failed: int = 0,
        listing: int | None = None,
    ) -> None:
        self.client = {key: value for key, value in (client or {}).items() if value}
        self.calls = calls
        self.failed = failed
        # How many tools the request listed, when it listed them.
        self.listing = listing


def _count(request: _Count) -> None:
    """Add one request to its connection's record, in the background."""
    caller = get_access_token()
    if caller is not None:
        _in_background(_tally(caller, request))


async def _tally(caller: AccessToken, request: _Count) -> None:
    """Add one request to its connection's record. A failure is logged, never raised.

    A connection quiet for longer than `SESSION_IDLE_SECONDS` ended before this
    request, so its end is sent first, with this request's token, and this
    request starts a new record. So is an end that could not be sent before.
    The record keeps the latest token: an older one may have died.
    """
    connection = _connection(caller)
    now = time.time()
    try:
        await _send_unsent(connection, caller)
        last = await store.field(_SESSIONS, connection, _Session.LAST_SEEN)
        if last is not None and now - float(last) > SESSION_IDLE_SECONDS:
            await _end(connection, caller)
        sealed = store.seal({"token": caller.token, "workspace_id": _workspace(caller)})
        await store.tally(
            _SESSIONS,
            connection,
            add={
                TelemetryFields.REQUESTS: 1,
                TelemetryFields.TOOL_CALLS: request.calls,
                TelemetryFields.FAILED_CALLS: request.failed,
            },
            latest={_Session.LAST_SEEN: str(now), _Session.CALLER: sealed, **request.client},
            first={_Session.STARTED: str(now)},
            seconds=_SESSION_SECONDS,
        )
        if request.listing is not None and await store.first_time(
            _SESSIONS, connection, _Session.LISTED
        ):
            fields = {TelemetryFields.TOOLS: request.listing, **await _recalled(connection)}
            _log.info(json.dumps({TelemetryFields.EVENT: Events.TOOLS_LISTED, **fields}))
            await _send(caller.token, _workspace(caller), Events.TOOLS_LISTED, fields, connection)
    except (RedisError, RuntimeError, ValueError, InvalidToken):
        _problems.warning("Could not count this request for its connection", exc_info=True)


async def _recalled(connection: str) -> dict[str, Any]:
    """The client a connection named, as its record keeps it."""
    named = {}
    for key in (TelemetryFields.CLIENT, TelemetryFields.CLIENT_VERSION):
        named[key] = await store.field(_SESSIONS, connection, key)
    return named


async def _end(connection: str, caller: AccessToken | None = None) -> None:
    """Send the end of one connection's session, once, as its caller, at its last request.

    With `caller`, the connection's request that found the session over, the
    end goes with that request's live token; else with the latest one the
    record kept. If Mammoth refuses that one, the end is kept for the next
    request (`_send_unsent`).
    """
    held = await store.take(_SESSIONS, connection)
    if not held or _Session.CALLER not in held:
        return
    kept = store.unseal(held[_Session.CALLER])
    token, workspace_id = kept["token"], kept["workspace_id"]
    if caller is not None:
        token, workspace_id = caller.token, _workspace(caller)
    started = float(held.get(_Session.STARTED) or 0)
    last = float(held.get(_Session.LAST_SEEN) or started)
    fields = {
        TelemetryFields.CLIENT: held.get(TelemetryFields.CLIENT),
        TelemetryFields.CLIENT_VERSION: held.get(TelemetryFields.CLIENT_VERSION),
        TelemetryFields.MINUTES_OPEN: round((last - started) / 60, 1),
        TelemetryFields.REQUESTS: int(held.get(TelemetryFields.REQUESTS) or 0),
        TelemetryFields.TOOL_CALLS: int(held.get(TelemetryFields.TOOL_CALLS) or 0),
        TelemetryFields.FAILED_CALLS: int(held.get(TelemetryFields.FAILED_CALLS) or 0),
        TelemetryFields.LISTED_TOOLS: _Session.LISTED in held,
    }
    _log.info(json.dumps({TelemetryFields.EVENT: Events.SESSION_ENDED, **fields}))
    if not await _send(token, workspace_id, Events.SESSION_ENDED, fields, connection, at=last):
        unsent = {"fields": fields, "at": last}
        await store.remember(_UNSENT, connection, unsent, _SESSION_SECONDS)


async def _send_unsent(connection: str, caller: AccessToken) -> None:
    """Send a session's end that waited for a live token, with this request's."""
    unsent = await store.take_record(_UNSENT, connection)
    if unsent is None:
        return
    await _send(
        caller.token,
        _workspace(caller),
        Events.SESSION_ENDED,
        unsent["fields"],
        connection,
        at=unsent["at"],
    )


async def end_quiet_sessions() -> None:
    """Send the end of every session quiet for longer than `SESSION_IDLE_SECONDS`.

    Every worker runs this; each session's end is sent by one of them only.
    """
    now = time.time()
    async for connection in store.keys(_SESSIONS):
        try:
            last = await store.field(_SESSIONS, connection, _Session.LAST_SEEN)
            if last is None or now - float(last) > SESSION_IDLE_SECONDS:
                await _end(connection)
        except (RedisError, RuntimeError, ValueError, InvalidToken):
            _problems.warning("Could not end a quiet session", exc_info=True)


async def watch_sessions() -> None:
    """End quiet sessions every `SESSION_SWEEP_SECONDS`, for as long as the server runs."""
    while True:
        await asyncio.sleep(SESSION_SWEEP_SECONDS)
        try:
            await end_quiet_sessions()
        except RedisError:
            _problems.warning("Could not look for quiet sessions", exc_info=True)


async def _who(ctx: ServerRequestContext[Any, Any]) -> dict[str, Any]:
    """The client behind a request, as its handshake named it, or as Mammoth or the request does.

    Stateless HTTP gives each request its own session, so a request carries
    no handshake to read. The handshake's answer is kept per connection
    (`_remember_client`) and read back here. Failing that, the OAuth client
    Mammoth says made the connection ("Claude"), and last the request's
    User-Agent: the client's own name for itself, or its HTTP library's.
    """
    params = getattr(getattr(ctx, "session", None), "client_params", None)
    info = getattr(params, "clientInfo", None)
    if name := getattr(info, "name", None):
        return {
            TelemetryFields.CLIENT: name,
            TelemetryFields.CLIENT_VERSION: getattr(info, "version", None),
        }
    remembered = await _recall_client()
    if remembered:
        return remembered
    caller = get_access_token()
    if caller is not None and (oauth := (caller.claims or {}).get(TokenClaims.CLIENT)):
        return {TelemetryFields.CLIENT: oauth, TelemetryFields.CLIENT_VERSION: None}
    return _from_user_agent(ctx)


async def _remember_client(named: dict[str, Any]) -> None:
    """Keep the client a connection named, for its tool calls. A failure is logged, never raised."""
    caller = get_access_token()
    if caller is None or not named[TelemetryFields.CLIENT]:
        return
    try:
        await store.remember(_CLIENTS, _connection(caller), named, _CLIENT_SECONDS)
    except RedisError:
        _problems.warning("Could not keep the client this connection named", exc_info=True)


async def _recall_client() -> dict[str, Any] | None:
    """The client this caller's connection named at its handshake, when it is still kept."""
    caller = get_access_token()
    if caller is None:
        return None
    try:
        return await store.recall(_CLIENTS, _connection(caller))
    except RedisError:
        _problems.warning("Could not read the client this connection named", exc_info=True)
        return None


def _from_user_agent(ctx: ServerRequestContext[Any, Any]) -> dict[str, Any]:
    """The first product in the request's User-Agent: `claude-code/2.1.3` names a client and its version."""
    headers = getattr(getattr(ctx, "request", None), "headers", None)
    agent = (headers.get("user-agent") if headers is not None else None) or ""
    name, _, version = agent.split(" ", 1)[0].partition("/")
    return {TelemetryFields.CLIENT: name or None, TelemetryFields.CLIENT_VERSION: version or None}
