"""Agents API client for Mammoth AI chat agents."""

from __future__ import annotations

import asyncio
import time
import uuid
from typing import TYPE_CHECKING, Any
from urllib.parse import quote

from mammoth.exceptions import MammothAPIError, MammothValidationError

if TYPE_CHECKING:
    from ..client import MammothClient

ERR_SESSION_ID_REQUIRED = "`session_id` must be a non-empty string, got {0!r}."
ERR_CREDENTIAL_CARD_INPUT = (
    "A credential card answer needs the card's `widget_id` and non-empty `credentials`."
)
ERR_ID_REQUIRED = "`{0}` must be a non-empty string, got {1!r}."
ERR_NO_PLAN = "Session {0!r} has no plan to act on."
ERR_SESSION_NOT_LISTED = (
    "Session {0!r} is not among your recent sessions, so its scope is unknown; pass `scope`."
)
ERR_NO_PROPOSED_STEP = "Session {0!r} has no proposed plan step to approve."
ERR_VISIBILITY_INVALID = '`visibility` must be "private" or "shared", got {0!r}.'

VALID_VISIBILITIES = frozenset({"private", "shared"})

#: The header that makes an Ask read run inside one room (the server's ``ASK_ROOM_HEADER``).
ASK_ROOM_HEADER = "X-Mammoth-Ask-Room"
ERR_TODAY_ROOM_PAGE = "`room_page` reads a room's own page: give `room_id` too."
#: What ``room_update`` carries over from the room it reads, as the server's whole-preset body.
_ROOM_KEEP_FIELDS = ("can_download", "starters", "blocks", "explore", "allow_explore")
_ROOM_ITEM_FIELDS = ("project_id", "file_ids", "folder_ids", "hidden", "views")

ERR_ACCESS_NOTHING_TO_CHANGE = "Give at least one {0} field to change."
ERR_ACCESS_NEEDS_PEOPLE = "`emails` must list at least one address."
ERR_ROOM_NAME = "`name` must be a non-empty room name."
ERR_ACCESS_NEEDS_ITEMS = "`items` must list at least one project."
ERR_TOPIC_NAME = "`name` must be a non-empty topic name."
ERR_TOPIC_NEEDS_TABLES = "`file_ids` must list at least one table."
ERR_RULE_TEXT = "`text` must be a rule of at least 3 characters."
ERR_RULES_LIST = "`rules` must be a list of rule texts (strings); an empty list clears them."
ERR_GRANT_LEVEL_INVALID = '`level` must be "ask" or "explore", got {0!r}.'
ERR_REQUEST_STATUS_INVALID = (
    '`status` must be "open", "done", "declined" or "dismissed", got {0!r}.'
)
ERR_RESOLVE_STATUS_INVALID = '`status` must be "done", "declined" or "dismissed", got {0!r}.'
ERR_REQUEST_KIND_INVALID = '`kind` must be "access", "change" or "feedback", got {0!r}.'
ERR_REQUEST_TEXT_LENGTH = "`text` must be 1 to {0} characters."
ERR_RATING_INVALID = '`rating` must be "up" or "down", got {0!r}.'
ERR_COMMENT_LENGTH = "`comment` must be at most {0} characters."
ERR_PROJECT_ID_POSITIVE = "`project_id` must be a positive integer, got {0!r}."
ERR_WORKFLOW_LINE_LENGTH = "`text` must be 1 to {0} characters."

VALID_GRANT_LEVELS = frozenset({"ask", "explore"})
VALID_REQUEST_STATUSES = frozenset({"open", "done", "declined", "dismissed"})
VALID_RESOLVE_STATUSES = frozenset({"done", "declined", "dismissed"})
VALID_REQUEST_KINDS = frozenset({"access", "change", "feedback"})
VALID_RATINGS = frozenset({"up", "down"})
#: The server's length limit on a request's text and on a rating's comment.
REQUEST_TEXT_MAX = 2000
#: The server's length limit on a line said in the chat from a workflow page.
WORKFLOW_LINE_MAX = 600

#: Gateway statuses on which a chat submit is sent again with the same ``request_key``.
CHAT_RETRY_STATUSES = frozenset({502, 503, 504})
CHAT_MAX_ATTEMPTS = 3
CHAT_POLL_SECONDS = 2.0
#: Statuses of a background run that is still working by itself (waiting for a person,
#: paused and capped runs need someone, so a wait does not follow them).
#: Run states that still progress on their own (mvc-service ``api/agents/runs/states.py``).
RUN_IN_FLIGHT_STATUSES = frozenset(
    {"running", "queued", "waiting_job", "waiting_time", "pending", "starting"}
)
#: How many of the caller's newest sessions are searched for a plan decision's chat.
SESSION_LOOKUP_LIMIT = 100


class AgentsAPI:
    """Client for Mammoth AI agent chat and session operations.

    Access via ``client.agents``::

        reply = await client.agents.chat(
            message="What changed in this dataset?",
            scope={"type": "workspace", "workspace_id": 2},
        )
        sessions = await client.agents.session_list()
        await client.agents.session_set_visibility(session_id, "shared")
        await client.agents.session_delete(session_id)
    """

    def __init__(self, client: MammothClient) -> None:
        self._client = client

    async def chat(
        self,
        message: str,
        scope: dict[str, Any],
        agent_key: str | None = None,
        session_id: str | None = None,
        client_context: dict[str, Any] | None = None,
        selection: dict[str, Any] | None = None,
        request_key: str | None = None,
        wait: float | None = None,
        plan_ref: dict[str, Any] | None = None,
        intelligence: str | None = None,
    ) -> dict[str, Any]:
        """Send a chat message to a Mammoth AI agent.

        The server starts the turn and answers at once with its ids. Each submit
        carries a ``request_key`` (made here unless given): a send that fails on a
        gateway error is repeated with the same key and gets the turn it already
        started, never a second one.

        Args:
            message: Chat message text (1-20000 characters).
            scope: Scope of the chat, e.g.
                ``{"type": "workspace", "workspace_id": 2}``. ``type`` must be
                one of ``"workspace"``, ``"user"``, or ``"account"``.
            agent_key: Identifier of the agent to chat with (max 80 chars).
            session_id: Existing session ID to continue (max 128 chars).
            client_context: Free-form context dict passed through to the agent.
            selection: Prior clarification answers, e.g.
                ``{"request_id": "...", "answers": {"field": ["value"]}}``.
            request_key: Idempotency id of this submit (1-128 chars). Leave unset
                to have one made; pass the same value to repeat a submit.
            wait: Seconds to wait for the turn to finish. ``None`` returns as
                soon as the turn has started.
            plan_ref: The step of the chat's current plan this message points at,
                e.g. ``{"plan_id": "..."}`` (the whole plan: Run it). Prefer
                :meth:`plan_approve`, :meth:`plan_skip` and :meth:`plan_discard`.
            intelligence: Model level for this turn, one of the ``intelligence_levels``
                that ``GET /agents/access/me`` lists (``fast``, ``balanced``, ``expert``,
                ``auto``). Leave unset for the server's default.

        Returns:
            Dict with ``session_id``, ``turn_id`` and ``request_key``. With
            *wait*, also ``working`` (still writing when the wait ran out) and
            ``reply`` (the assistant message this turn wrote, or ``None``). When the
            server moved the turn to a background run, the wait follows the run until it
            ends or *wait* runs out (``run`` is the last run record read); if no answer
            has landed by then, ``reply`` is ``None`` and ``background`` is true with
            ``next``, the command that reads it later. An earlier turn's reply is never
            returned in its place.
        """
        key = request_key or uuid.uuid4().hex
        body: dict[str, Any] = {"request_key": key, "message": message, "scope": scope}
        if agent_key is not None:
            body["agent_key"] = agent_key
        if session_id is not None:
            body["session_id"] = session_id
        if client_context is not None:
            body["client_context"] = client_context
        if selection is not None:
            body["selection"] = selection
        if plan_ref is not None:
            body["plan_ref"] = plan_ref
        if intelligence is not None:
            body["intelligence"] = intelligence
        started = await self._submit_chat(body)
        started["request_key"] = key
        if wait is None:
            return started
        return await self._wait_for_reply(started, wait)

    async def plan_approve(
        self, session_id: str, scope: dict[str, Any] | None = None, wait: float | None = None
    ) -> dict[str, Any]:
        """Approve (Run it) every proposed step of the chat's current plan.

        This is what the web app's Run it button sends. Typing "Run it" as a chat
        message does not approve anything.

        Args:
            session_id: ID of the chat session.
            scope: Scope of the chat, as for :meth:`chat`; left out, it is read
                from the session (one of your own recent sessions).
            wait: Seconds to wait for the turn to finish; ``None`` returns once it started.

        Returns:
            The :meth:`chat` result (``session_id``, ``turn_id``, ``request_key``).

        Raises:
            MammothValidationError: If the chat has no plan, or no proposed step.
        """
        plan = await self._current_plan(session_id)
        if not any(step.get("status") == "proposed" for step in plan.get("steps", [])):
            raise MammothValidationError(ERR_NO_PROPOSED_STEP.format(session_id))
        return await self._plan_decision(session_id, scope, {"plan_id": plan["plan_id"]}, wait)

    async def plan_skip(
        self,
        session_id: str,
        n: int,
        scope: dict[str, Any] | None = None,
        wait: float | None = None,
    ) -> dict[str, Any]:
        """Skip one proposed step (*n*, 1-based) of the chat's current plan.

        Args:
            session_id: ID of the chat session.
            scope: Scope of the chat, as for :meth:`chat`; left out, it is read
                from the session (one of your own recent sessions).
            n: Number of the proposed step to skip.
            wait: Seconds to wait for the turn to finish; ``None`` returns once it started.

        Returns:
            The :meth:`chat` result.

        Raises:
            MammothValidationError: If the chat has no plan.
        """
        plan = await self._current_plan(session_id)
        ref = {"plan_id": plan["plan_id"], "n": n, "action": "skip"}
        return await self._plan_decision(session_id, scope, ref, wait)

    async def plan_discard(
        self, session_id: str, scope: dict[str, Any] | None = None, wait: float | None = None
    ) -> dict[str, Any]:
        """Skip every proposed step of the chat's current plan.

        Args:
            session_id: ID of the chat session.
            scope: Scope of the chat, as for :meth:`chat`; left out, it is read
                from the session (one of your own recent sessions).
            wait: Seconds to wait for the turn to finish; ``None`` returns once it started.

        Returns:
            The :meth:`chat` result.

        Raises:
            MammothValidationError: If the chat has no plan.
        """
        plan = await self._current_plan(session_id)
        ref = {"plan_id": plan["plan_id"], "action": "discard"}
        return await self._plan_decision(session_id, scope, ref, wait)

    async def _current_plan(self, session_id: str) -> dict[str, Any]:
        """The plan in force in the session; raises when the chat has none."""
        _require_id("session_id", session_id)
        plan: dict[str, Any] | None = (await self.session_messages(session_id)).get("plan")
        if not plan:
            raise MammothValidationError(ERR_NO_PLAN.format(session_id))
        return plan

    async def _plan_decision(
        self,
        session_id: str,
        scope: dict[str, Any] | None,
        plan_ref: dict[str, Any],
        wait: float | None,
    ) -> dict[str, Any]:
        """Send an empty chat message that carries only the plan reference.

        The chat's agent, scope and project come from the session itself, so the
        turn lands in the same chat the plan belongs to.
        """
        target = await self._session_target(session_id)
        if scope is not None:
            target["scope"] = scope
        if "scope" not in target:
            raise MammothValidationError(ERR_SESSION_NOT_LISTED.format(session_id))
        return await self.chat(
            message="", session_id=session_id, plan_ref=plan_ref, wait=wait, **target
        )

    async def _session_target(self, session_id: str) -> dict[str, Any]:
        """``agent_key``, ``scope`` and ``client_context`` of one of the caller's sessions."""
        listed = await self.session_list(limit=SESSION_LOOKUP_LIMIT)
        found = next(
            (s for s in listed.get("sessions", []) if s.get("session_id") == session_id), None
        )
        if found is None:
            return {}
        target: dict[str, Any] = {"agent_key": found["agent_key"]}
        kind, scope_id = found.get("scope_type"), found.get("scope_id")
        if kind in ("workspace", "user") and scope_id is not None:
            target["scope"] = {"type": kind, f"{kind}_id": scope_id}
        elif kind == "account":
            target["scope"] = {"type": "account"}
        if found.get("project_id") is not None:
            target["client_context"] = {"project_id": found["project_id"]}
        return target

    async def _submit_chat(self, body: dict[str, Any]) -> dict[str, Any]:
        """POST the chat, repeating it with the same body on a gateway error."""
        for attempt in range(1, CHAT_MAX_ATTEMPTS + 1):
            try:
                return await self._client._request_json("POST", "/agents/chat", json=body)
            except MammothAPIError as error:
                if error.status_code not in CHAT_RETRY_STATUSES or attempt == CHAT_MAX_ATTEMPTS:
                    raise
                await asyncio.sleep(attempt)
        raise AssertionError("unreachable")

    async def _wait_for_reply(self, started: dict[str, Any], wait: float) -> dict[str, Any]:
        """Poll the session's messages until its turn is no longer writing."""
        deadline = time.monotonic() + wait
        while True:
            page = await self.session_messages(started["session_id"])
            working = bool(page.get("working")) and page.get("turn_id") in (
                None,
                started["turn_id"],
            )
            if not working or time.monotonic() >= deadline:
                break
            await asyncio.sleep(CHAT_POLL_SECONDS)
        reply = self._reply_of_turn(page.get("messages", []), started["turn_id"])
        result = {**started, "working": working, "reply": reply}
        if reply is None and not working:
            # The server moved the turn to a background run: its answer lands in the session
            # later, and no earlier reply may stand in for it. Follow the run until it ends
            # or the wait runs out (mammothsdk#417).
            reply, run = await self._follow_background_run(started, deadline)
            result["reply"] = reply
            if run is not None:
                result["run"] = run
            if reply is None:
                result["background"] = True
                result["next"] = f"mammoth agent session messages {started['session_id']}"
        return result

    async def _follow_background_run(
        self, started: dict[str, Any], deadline: float
    ) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
        """Poll a handed-off turn's run until it ends or *deadline* passes, then read its answer.

        The server hands a long turn to a background run; the run stays readable, so a wait
        keeps following it instead of returning at the hand-off (mammothsdk#417). A run that is
        waiting for a person, paused or capped does not progress by itself and is not followed.

        Args:
            started: The send's ids (``session_id``, ``turn_id``).
            deadline: ``time.monotonic()`` value at which the wait ends.

        Returns:
            The final assistant message after the turn's user message (``None`` when none has
            landed) and the last run record read (``None`` when the server gave none).
        """
        session_id = started["session_id"]
        run: dict[str, Any] | None = None
        while True:
            try:
                body = await self.run_status(session_id)
            except MammothAPIError:
                # No run is left to follow: it ended, or the server keeps none for this chat.
                run = None
                break
            found = body.get("run")
            run = found if isinstance(found, dict) else None
            status = str(run.get("status") or "").lower() if run else ""
            if status not in RUN_IN_FLIGHT_STATUSES or time.monotonic() >= deadline:
                break
            await asyncio.sleep(CHAT_POLL_SECONDS)
        page = await self.session_messages(session_id)
        messages = page.get("messages", [])
        reply = self._reply_of_turn(messages, started["turn_id"])
        if reply is None:
            # The run writes its answer under its own turn, so take what follows the user's message.
            last_user = max(
                (i for i, m in enumerate(messages) if m.get("role") == "user"), default=-1
            )
            after = [m for m in messages[last_user + 1 :] if m.get("role") == "assistant"]
            reply = after[-1] if after else None
        return reply, run

    @staticmethod
    def _reply_of_turn(messages: list[dict[str, Any]], turn_id: str) -> dict[str, Any] | None:
        """The assistant message written by *turn_id*, never an earlier turn's reply.

        Rows from before the server tagged messages with a turn fall back to the assistant
        messages after the session's last user message.

        Args:
            messages: The session's messages, oldest first.
            turn_id: The turn the send returned.

        Returns:
            The newest assistant message of that turn, or ``None`` when it has written none.
        """
        assistant = [m for m in messages if m.get("role") == "assistant"]
        of_turn = [m for m in assistant if m.get("turn_id") == turn_id]
        if of_turn:
            return of_turn[-1]
        if any(m.get("turn_id") for m in assistant):
            return None
        last_user = max((i for i, m in enumerate(messages) if m.get("role") == "user"), default=-1)
        after = [m for m in messages[last_user + 1 :] if m.get("role") == "assistant"]
        return after[-1] if after else None

    async def session_delete(self, session_id: str) -> dict[str, Any]:
        """Delete an agent chat session.

        Args:
            session_id: ID of the session to delete.

        Returns:
            Dict with the deletion result.

        Raises:
            MammothValidationError: If *session_id* is empty.
        """
        if not session_id:
            raise MammothValidationError(ERR_SESSION_ID_REQUIRED.format(session_id))
        return await self._client._request_json("DELETE", f"/agents/sessions/{session_id}")

    async def session_list(
        self,
        agent_key: str | None = None,
        limit: int | None = None,
        offset: int | None = None,
        include_shared: bool | None = None,
        workspace_id: int | None = None,
    ) -> dict[str, Any]:
        """List agent chat sessions.

        Args:
            agent_key: Filter by agent identifier.
            limit: Maximum number of results.
            offset: Number of results to skip.
            include_shared: Whether to include sessions shared by other users.
            workspace_id: Filter by workspace ID.

        Returns:
            Dict with the sessions list.
        """
        params: dict[str, Any] = {}
        if agent_key is not None:
            params["agent_key"] = agent_key
        if limit is not None:
            params["limit"] = limit
        if offset is not None:
            params["offset"] = offset
        if include_shared is not None:
            params["include_shared"] = include_shared
        if workspace_id is not None:
            params["workspace_id"] = workspace_id
        return await self._client._request_json("GET", "/agents/sessions", params=params or None)

    async def session_messages(self, session_id: str) -> dict[str, Any]:
        """Get the messages for an agent chat session.

        Args:
            session_id: ID of the session.

        Returns:
            Dict with the session ID and its messages.

        Raises:
            MammothValidationError: If *session_id* is empty.
        """
        if not session_id:
            raise MammothValidationError(ERR_SESSION_ID_REQUIRED.format(session_id))
        return await self._client._request_json("GET", f"/agents/sessions/{session_id}/messages")

    async def session_credential_test(
        self, session_id: str, widget_id: str, credentials: dict[str, Any]
    ) -> dict[str, Any]:
        """Answer an open credential card in an agent chat: test the key and connect.

        This is the card's "Test and connect" button (mammothsdk#319). The server uses
        the values for one check and keeps them only when the check passes on an AI
        connector draft; the chat learns the outcome, never the values.

        Args:
            session_id: ID of the chat that shows the card.
            widget_id: The card's id (the ``widget.id`` of its message).
            credentials: The card's fields and their values.

        Returns:
            Dict with the outcome of the check.

        Raises:
            MammothValidationError: If *session_id* or *widget_id* is empty, or
                *credentials* is empty.
        """
        if not session_id:
            raise MammothValidationError(ERR_SESSION_ID_REQUIRED.format(session_id))
        if not widget_id or not credentials:
            raise MammothValidationError(ERR_CREDENTIAL_CARD_INPUT)
        return await self._client._request_json(
            "POST",
            f"/agents/sessions/{session_id}/credential-test",
            json={"widget_id": widget_id, "credentials": credentials},
        )

    async def session_set_visibility(self, session_id: str, visibility: str) -> dict[str, Any]:
        """Set the visibility of an agent chat session.

        Args:
            session_id: ID of the session.
            visibility: Either ``"private"`` or ``"shared"``.

        Returns:
            Dict with the updated session summary.

        Raises:
            MammothValidationError: If *session_id* is empty or *visibility* is
                not one of ``"private"``/``"shared"``.
        """
        if not session_id:
            raise MammothValidationError(ERR_SESSION_ID_REQUIRED.format(session_id))
        if visibility not in VALID_VISIBILITIES:
            raise MammothValidationError(ERR_VISIBILITY_INVALID.format(visibility))
        return await self._client._request_json(
            "PATCH",
            f"/agents/sessions/{session_id}",
            json={"visibility": visibility},
        )

    async def action_list(self, session_id: str) -> dict[str, Any]:
        """List the changes an agent chat session made (its write record).

        Args:
            session_id: ID of the session.

        Returns:
            Dict with the session's recorded actions, each marking whether the
            chat created the object it touched.

        Raises:
            MammothValidationError: If *session_id* is empty.
        """
        _require_id("session_id", session_id)
        return await self._client._request_json("GET", f"/agents/sessions/{session_id}/actions")

    async def action_delete(self, session_id: str, action_id: str) -> dict[str, Any]:
        """Delete the object an agent chat session created, by its action id.

        The server refuses an action whose object the chat did not create.

        Args:
            session_id: ID of the session.
            action_id: ID of the recorded action.

        Returns:
            Dict with the deletion result.

        Raises:
            MammothValidationError: If *session_id* or *action_id* is empty.
        """
        _require_id("session_id", session_id)
        _require_id("action_id", action_id)
        return await self._client._request_json(
            "DELETE", f"/agents/sessions/{session_id}/actions/{action_id}"
        )

    async def run_status(self, session_id: str) -> dict[str, Any]:
        """Get the current durable run of an agent chat session.

        Args:
            session_id: ID of the session.

        Returns:
            Dict with the session's current run (state, step, active time).

        Raises:
            MammothValidationError: If *session_id* is empty.
        """
        _require_id("session_id", session_id)
        return await self._client._request_json("GET", f"/agents/sessions/{session_id}/run")

    async def run_list(self, session_id: str) -> dict[str, Any]:
        """List the durable runs of an agent chat session.

        Args:
            session_id: ID of the session.

        Returns:
            Dict with the session's runs.

        Raises:
            MammothValidationError: If *session_id* is empty.
        """
        _require_id("session_id", session_id)
        return await self._client._request_json("GET", f"/agents/sessions/{session_id}/runs")

    async def run_pause(self, session_id: str, run_id: str) -> dict[str, Any]:
        """Pause a run after its current call.

        Args:
            session_id: ID of the session.
            run_id: ID of the run.

        Returns:
            Dict with the run after the request.

        Raises:
            MammothValidationError: If *session_id* or *run_id* is empty.
        """
        return await self._run_action(session_id, run_id, "pause")

    async def run_resume(self, session_id: str, run_id: str) -> dict[str, Any]:
        """Resume a paused run. The server refuses this from inside the run itself.

        Args:
            session_id: ID of the session.
            run_id: ID of the run.

        Returns:
            Dict with the run after the request.

        Raises:
            MammothValidationError: If *session_id* or *run_id* is empty.
        """
        return await self._run_action(session_id, run_id, "resume")

    async def run_stop(self, session_id: str, run_id: str) -> dict[str, Any]:
        """Stop a run and cancel its live step.

        Args:
            session_id: ID of the session.
            run_id: ID of the run.

        Returns:
            Dict with the run after the request.

        Raises:
            MammothValidationError: If *session_id* or *run_id* is empty.
        """
        return await self._run_action(session_id, run_id, "stop")

    async def run_extend(self, session_id: str, run_id: str) -> dict[str, Any]:
        """Give a capped run a fresh time budget. The server refuses this from inside the run.

        Args:
            session_id: ID of the session.
            run_id: ID of the run.

        Returns:
            Dict with the run after the request.

        Raises:
            MammothValidationError: If *session_id* or *run_id* is empty.
        """
        return await self._run_action(session_id, run_id, "extend")

    async def run_units_set(
        self, session_id: str, run_id: str, step: int, kind: str, units: list[dict[str, Any]]
    ) -> dict[str, Any]:
        """Report the objects a plan step of a run will work on, once, as queued units.

        The server shows them in the run panel and measures progress and the time left
        from their completions; the agent never states either. A unit already listed
        is left as it is.

        Args:
            session_id: ID of the session.
            run_id: ID of the run.
            step: Number of the plan step that will work on the units.
            kind: Kind of the objects, e.g. ``"dataset"`` or ``"view"``.
            units: Objects, each ``{"id": 12, "name": "Sales", "project_id": 3}``
                (``name`` and ``project_id`` optional); 1 to 1000.

        Returns:
            Dict with ``registered`` (units sent) and ``units_total`` (the run's total).

        Raises:
            MammothValidationError: If *session_id* or *run_id* is empty.
        """
        _require_id("session_id", session_id)
        _require_id("run_id", run_id)
        return await self._client._request_json(
            "POST",
            f"/agents/sessions/{session_id}/runs/{run_id}/units",
            json={"step": step, "kind": kind, "units": units},
        )

    async def turn_cancel(self, session_id: str, turn_id: str) -> dict[str, Any]:
        """Stop one agent turn. Only the session's owner may.

        The turn starts no further model or tool call, the call running is cut, and the
        turn ends with a ``stopped`` event listing the writes already made. Repeating the
        call, or calling after the turn ended, is safe.

        Args:
            session_id: ID of the session.
            turn_id: ID of the turn.

        Returns:
            Dict with ``session_id``, ``turn_id`` and ``status``: ``stopping``,
            ``stopped`` or ``ended``.

        Raises:
            MammothValidationError: If *session_id* or *turn_id* is empty.
        """
        _require_id("session_id", session_id)
        _require_id("turn_id", turn_id)
        return await self._client._request_json(
            "POST", f"/agents/sessions/{session_id}/turns/{turn_id}/cancel"
        )

    async def run_units_list(
        self,
        session_id: str,
        run_id: str,
        step: int | None = None,
        state: str | None = None,
        cursor: int | None = None,
    ) -> dict[str, Any]:
        """List the units of work a run's steps do, one page at a time.

        Args:
            session_id: ID of the session.
            run_id: ID of the run.
            step: Only the units of this plan step.
            state: Only the units in this state: ``queued``, ``running``, ``done``,
                ``failed`` or ``skipped``.
            cursor: Offset of the page to read.

        Returns:
            Dict with the page of units.

        Raises:
            MammothValidationError: If *session_id* or *run_id* is empty.
        """
        _require_id("session_id", session_id)
        _require_id("run_id", run_id)
        params = {
            key: value
            for key, value in {"step": step, "state": state, "cursor": cursor}.items()
            if value is not None
        }
        return await self._client._request_json(
            "GET",
            f"/agents/sessions/{session_id}/runs/{run_id}/units",
            params=params or None,
        )

    async def run_instances_list(self, session_id: str, run_id: str) -> dict[str, Any]:
        """List the agents of a run: the main agent, its workers and recon helpers.

        Args:
            session_id: ID of the session.
            run_id: ID of the run.

        Returns:
            Dict with the run's agent instances.

        Raises:
            MammothValidationError: If *session_id* or *run_id* is empty.
        """
        _require_id("session_id", session_id)
        _require_id("run_id", run_id)
        return await self._client._request_json(
            "GET", f"/agents/sessions/{session_id}/runs/{run_id}/instances"
        )

    async def run_instance_messages(
        self, session_id: str, run_id: str, instance_id: str
    ) -> dict[str, Any]:
        """List the messages an agent of a run sent or received.

        Args:
            session_id: ID of the session.
            run_id: ID of the run.
            instance_id: ID of the agent instance (from ``run_instances_list``).

        Returns:
            Dict with the instance's messages.

        Raises:
            MammothValidationError: If *session_id*, *run_id* or *instance_id* is empty.
        """
        _require_id("session_id", session_id)
        _require_id("run_id", run_id)
        _require_id("instance_id", instance_id)
        return await self._client._request_json(
            "GET",
            f"/agents/sessions/{session_id}/runs/{run_id}/instances/{instance_id}/messages",
        )

    async def run_instance_transcript(
        self, session_id: str, run_id: str, instance_id: str
    ) -> dict[str, Any]:
        """Get the model messages of an agent of a run, with credentials redacted.

        Args:
            session_id: ID of the session.
            run_id: ID of the run.
            instance_id: ID of the agent instance (from ``run_instances_list``).

        Returns:
            Dict with the instance's model messages.

        Raises:
            MammothValidationError: If *session_id*, *run_id* or *instance_id* is empty.
        """
        _require_id("session_id", session_id)
        _require_id("run_id", run_id)
        _require_id("instance_id", instance_id)
        return await self._client._request_json(
            "GET",
            f"/agents/sessions/{session_id}/runs/{run_id}/instances/{instance_id}/transcript",
        )

    async def run_retry(self, session_id: str, run_id: str) -> dict[str, Any]:
        """Retry a failed or stopped run as a new run. Starts paid model work.

        Args:
            session_id: ID of the session.
            run_id: ID of the run.

        Returns:
            Dict with the new run.

        Raises:
            MammothValidationError: If *session_id* or *run_id* is empty.
        """
        _require_id("session_id", session_id)
        _require_id("run_id", run_id)
        return await self._client._request_json(
            "POST", f"/agents/sessions/{session_id}/runs/{run_id}/retry"
        )

    async def message_set_request_kind(
        self, session_id: str, message_id: str, request_kind: str
    ) -> dict[str, Any]:
        """Correct the request kind a reply answered. Only the session's creator may.

        Args:
            session_id: ID of the session.
            message_id: ID of the reply message.
            request_kind: One of ``"ask"``, ``"insight"``, ``"build"``, ``"automate"``
                or ``"fix"``.

        Returns:
            Dict with the updated message.

        Raises:
            MammothValidationError: If *session_id* or *message_id* is empty.
        """
        _require_id("session_id", session_id)
        _require_id("message_id", message_id)
        return await self._client._request_json(
            "PATCH",
            f"/agents/sessions/{session_id}/messages/{message_id}/request-kind",
            json={"request_kind": request_kind},
        )

    async def plan_edit_proposal(
        self,
        session_id: str,
        plan_id: str,
        action: str,
        key: str,
        name: str | None = None,
    ) -> dict[str, Any]:
        """Rename or remove an item of the plan's waiting workflow proposal. Creator only.

        Args:
            session_id: ID of the session.
            plan_id: ID of the plan.
            action: ``"rename"`` or ``"remove"``.
            key: Key of the proposal item to change.
            name: New name; required for ``"rename"``.

        Returns:
            Dict with the updated proposal.

        Raises:
            MammothValidationError: If *session_id* is empty.
        """
        _require_id("session_id", session_id)
        body: dict[str, Any] = {"plan_id": plan_id, "action": action, "key": key}
        if name is not None:
            body["name"] = name
        return await self._client._request_json(
            "PATCH", f"/agents/sessions/{session_id}/plan/proposal", json=body
        )

    # -- Access: who may use the agent, how far, and the requests they make ------------------
    # Settings > AI Agent. All of it is scoped to the client's workspace (X-WORKSPACE-ID).

    async def access_me(
        self, project_id: int | None = None, preview_user_id: int | None = None
    ) -> dict[str, Any]:
        """What the agent may do for the caller in this workspace.

        Args:
            project_id: Read the level for this project (``None`` when the caller cannot
                open it) instead of the highest of the caller's levels.
            preview_user_id: A manager of AI Agent settings may read the same for this
                person; anyone else gets 403.

        Returns:
            Dict with ``enabled``, ``level``, ``levels`` (by project id), ``can_manage``,
            ``downloads`` and ``grant_only`` (projects held only through a "can ask" grant).
        """
        params = {
            key: value
            for key, value in {"project_id": project_id, "preview_user_id": preview_user_id}.items()
            if value is not None
        }
        return await self._client._request_json("GET", "/agents/access/me", params=params or None)

    async def access_today(
        self,
        room_id: int | None = None,
        room_page: bool = False,
        ahead: bool = False,
        preview_user_id: int | None = None,
    ) -> dict[str, Any]:
        """Read the caller's Today page on the Ask home, or a room's.

        The server starts writing a new page when one is due, so the read can queue work;
        it changes nothing the caller wrote.

        Args:
            room_id: Read the Today page as a member of this Ask room sees it (a builder
                otherwise gets their own page). The API calls a room a preset; this sends
                the room id in the ``X-Mammoth-Ask-Room`` header.
            room_page: Read the room's own page, as the room editor shows it, instead of
                the caller's Today. Needs ``room_id``.
            ahead: Start the page when it is due without counting the read in the owner's
                speed figures.
            preview_user_id: Read the page as this person sees it (builders previewing a
                member's view).

        Returns:
            Dict with ``state`` (``page``, ``writing`` or ``empty``), ``updating`` (a newer
            page is being written; the one shown stays until it is), ``blocks`` (the page,
            each ``{id, about, shape, state, answer, ...}``), ``blocks_label`` and ``alerts``.

        Raises:
            MammothValidationError: If ``room_page`` is set without ``room_id``.
        """
        if room_page and room_id is None:
            raise MammothValidationError(ERR_TODAY_ROOM_PAGE)
        headers = {ASK_ROOM_HEADER: str(room_id)} if room_id is not None else {}
        params: dict[str, Any] = {}
        if room_page:
            params["room"] = "true"
        if ahead:
            params["ahead"] = "true"
        if preview_user_id is not None:
            params["preview_user_id"] = int(preview_user_id)
        return await self._client._request_json(
            "GET", "/agents/access/today", headers=headers, params=params or None
        )

    async def access_settings_get(self) -> dict[str, Any]:
        """Get the workspace's AI Agent controls. Managers only.

        Returns:
            Dict with ``enabled``, ``can_make_changes``, ``downloads``, ``viewers_explore``,
            ``managers`` and ``role_exceptions``.
        """
        return await self._client._request_json("GET", "/agents/access/settings")

    async def access_settings_update(
        self,
        enabled: bool | None = None,
        can_make_changes: bool | None = None,
        downloads: bool | None = None,
        viewers_explore: bool | None = None,
        managers: list[str] | None = None,
        role_exceptions: list[dict[str, Any]] | None = None,
        ask_mode: bool | None = None,
        monthly_question_limit: int | None = None,
    ) -> dict[str, Any]:
        """Change the workspace's AI Agent controls. Managers only.

        Only the fields given are sent; one left out stays as it is.

        Args:
            enabled: Whether the agent is on in the workspace.
            can_make_changes: Whether the agent may change things, not only read.
            downloads: Whether the agent may offer downloads.
            viewers_explore: Whether viewers can explore with the agent.
            managers: The people or roles that manage these settings.
            role_exceptions: Per-role overrides, each ``{"role", "has_agent",
                "can_make_changes"}``.
            ask_mode: Whether Ask mode (people ask about data they cannot open) is on.
            monthly_question_limit: Questions each person may ask a month, 1 to 100000.

        Returns:
            Dict with the settings after the change.

        Raises:
            MammothValidationError: If nothing to change was given.
        """
        fields: dict[str, Any] = {
            "enabled": enabled,
            "can_make_changes": can_make_changes,
            "downloads": downloads,
            "viewers_explore": viewers_explore,
            "managers": managers,
            "role_exceptions": role_exceptions,
            "ask_mode": ask_mode,
            "monthly_question_limit": monthly_question_limit,
        }
        body = {key: value for key, value in fields.items() if value is not None}
        check_settings_update(body)
        return await self._client._request_json("PATCH", "/agents/access/settings", json=body)

    async def access_grants_list(self) -> list[dict[str, Any]]:
        """List who can ask the agent about projects without opening the data. Managers only.

        Returns:
            One dict per grant: ``id``, ``user``, ``level``, ``items`` (projects, and the
            files when not the whole project), ``can_download``, ``granted_by`` and
            ``created_at``.
        """
        return await self._client._request_list("GET", "/agents/access/grants")

    async def access_grant_give(
        self,
        emails: list[str],
        level: str,
        items: list[dict[str, Any]],
        can_download: bool | None = None,
        room_id: int | None = None,
        room_name: str | None = None,
    ) -> dict[str, Any]:
        """Give people access to ask about projects. Managers only.

        People outside the workspace are invited as free guests. A person who can already
        open a project gets no grant for it. Every invite goes into an Ask room (the API
        calls it a preset): the one named by *room_id*, or else a new room made from *items*.

        Args:
            emails: Email addresses of the people (at least one).
            level: ``"ask"`` or ``"explore"``.
            items: What to cover (at least one), each ``{"project_id": 1}`` for the whole
                project or ``{"project_id": 1, "file_ids": [2, 3]}`` for those files only.
            can_download: Whether they may download answer tables (server default if left out).
            room_id: Invite them into this published Ask room (sent as ``preset_id``). The
                room's own data and download setting replace *items* and *can_download*, but
                the server still needs *items* to list at least one project.
            room_name: Name for the room made when no *room_id* is given (the server names it
                from the data if left out).

        Returns:
            Dict with ``grants`` (new grant ids), ``invited`` and ``already_had_access``.

        Raises:
            MammothValidationError: If *emails* or *items* is empty, or *level* is not
                ``"ask"`` or ``"explore"``.
        """
        check_grant_give(emails, level, items)
        body: dict[str, Any] = {"emails": emails, "level": level, "items": items}
        if can_download is not None:
            body["can_download"] = can_download
        if room_id is not None:
            body["preset_id"] = room_id
        if room_name is not None:
            body["room_name"] = room_name
        return await self._client._request_json("POST", "/agents/access/grants", json=body)

    async def access_grant_update(
        self,
        grant_id: int,
        level: str | None = None,
        items: list[dict[str, Any]] | None = None,
        can_download: bool | None = None,
    ) -> dict[str, Any]:
        """Change a person's access. Managers only.

        Args:
            grant_id: ID of the grant (from :meth:`access_grants_list`).
            level: New level, ``"ask"`` or ``"explore"``.
            items: New coverage, replacing the old: ``{"project_id", "file_ids"}`` entries.
            can_download: Whether they may download answer tables (mammothsdk#351).

        Returns:
            Empty dict (the server answers 204).

        Raises:
            MammothValidationError: If nothing to change was given, *level* is invalid, or
                *items* is empty (leave it out to keep the coverage).
        """
        check_grant_update(level, items, can_download)
        body: dict[str, Any] = {}
        if level is not None:
            body["level"] = level
        if items is not None:
            body["items"] = items
        if can_download is not None:
            body["can_download"] = can_download
        return await self._client._request_json(
            "PATCH", f"/agents/access/grants/{grant_id}", json=body
        )

    async def access_grant_revoke(self, grant_id: int) -> dict[str, Any]:
        """Revoke a person's access. Managers only.

        Args:
            grant_id: ID of the grant (from :meth:`access_grants_list`).

        Returns:
            Empty dict (the server answers 204).
        """
        return await self._client._request_json("DELETE", f"/agents/access/grants/{grant_id}")

    async def access_people(self, search: str | None = None) -> list[dict[str, Any]]:
        """List the workspace's members and what their own access gives their agent.

        Managers only.

        Args:
            search: Keep only people whose name or email matches.

        Returns:
            One dict per person: ``user`` and ``summary`` (a level per project).
        """
        return await self._client._request_list(
            "GET", "/agents/access/people", params={"search": search} if search else None
        )

    async def access_tree(self) -> list[dict[str, Any]]:
        """List the projects and files the Give access tree offers. Managers only.

        Returns:
            One dict per project: ``project_id``, ``name`` and ``files``.
        """
        return await self._client._request_list("GET", "/agents/access/tree")

    async def access_project_askers(self, project_id: int) -> dict[str, Any]:
        """Count the people who can ask about a project without opening it.

        For workspace managers and for anyone who manages the project's people.

        Args:
            project_id: ID of the project.

        Returns:
            Dict with ``count``.
        """
        return await self._client._request_json(
            "GET", f"/agents/access/projects/{project_id}/askers"
        )

    async def access_reach(self, user_id: int | None = None) -> list[dict[str, Any]]:
        """List what one person's agent can see.

        Any member reads their own; another person's is for managers only.

        Args:
            user_id: The person; leave out (or pass the caller) for the caller's own.

        Returns:
            One dict per project: ``project_id``, ``name``, ``level``, ``files`` and
            ``starters`` (suggested questions).
        """
        return await self._client._request_list(
            "GET",
            "/agents/access/reach",
            params={"user_id": user_id} if user_id is not None else None,
        )

    async def access_requests_list(self, status: str | None = None) -> list[dict[str, Any]]:
        """List the workspace's agent requests. Owners and admins.

        Args:
            status: ``"open"`` (the server's default), ``"done"``, ``"declined"`` or
                ``"dismissed"``.

        Returns:
            One dict per request: ``id``, ``kind``, ``requester``, ``text``, ``status`` ...

        Raises:
            MammothValidationError: If *status* is not one of the four.
        """
        if status is not None and status not in VALID_REQUEST_STATUSES:
            raise MammothValidationError(ERR_REQUEST_STATUS_INVALID.format(status))
        return await self._client._request_list(
            "GET",
            "/agents/access/requests",
            params={"status": status} if status is not None else None,
        )

    async def access_requests_mine(self, session_id: str) -> list[dict[str, Any]]:
        """List the caller's own requests made from one chat.

        Args:
            session_id: ID of the chat session.

        Returns:
            One dict per request, as in :meth:`access_requests_list`.

        Raises:
            MammothValidationError: If *session_id* is empty.
        """
        _require_id("session_id", session_id)
        return await self._client._request_list(
            "GET", "/agents/access/requests/mine", params={"session_id": session_id}
        )

    async def access_request_create(
        self,
        kind: str,
        text: str,
        project_id: int | None = None,
        file_id: int | None = None,
        asked: str | None = None,
        session_id: str | None = None,
        turn_id: str | None = None,
        dashboard_id: int | None = None,
    ) -> dict[str, Any]:
        """Ask for access or a change, or flag an answer, from the chat. Any member.

        The same person asking the same thing of the same turn again gets the open request
        back. An access or change request tells the workspace's owners and admins.

        Args:
            kind: ``"access"``, ``"change"`` or ``"feedback"``.
            text: What is asked (1-2000 characters).
            project_id: The project it is about.
            file_id: The file it is about.
            asked: The question the person asked the agent (1-200 characters).
            session_id: The chat session it was raised from.
            turn_id: The turn it is about.
            dashboard_id: The dashboard it is about.

        Returns:
            Dict with the request.

        Raises:
            MammothValidationError: If *kind* is invalid or *text* is empty or too long.
        """
        check_request_create(kind, text)
        fields: dict[str, Any] = {
            "project_id": project_id,
            "file_id": file_id,
            "asked": asked,
            "session_id": session_id,
            "turn_id": turn_id,
            "dashboard_id": dashboard_id,
        }
        body: dict[str, Any] = {"kind": kind, "text": text}
        body.update({key: value for key, value in fields.items() if value is not None})
        return await self._client._request_json("POST", "/agents/access/requests", json=body)

    async def access_request_resolve(self, request_id: int, status: str) -> dict[str, Any]:
        """Close a request. Owners, admins and the file's keeper.

        Args:
            request_id: ID of the request.
            status: ``"done"``, ``"declined"`` or ``"dismissed"``.

        Returns:
            Dict with the closed request.

        Raises:
            MammothValidationError: If *status* is not one of the three.
        """
        check_request_resolve(status)
        return await self._client._request_json(
            "PATCH", f"/agents/access/requests/{request_id}", json={"status": status}
        )

    async def access_request_add_to_context(self, request_id: int) -> dict[str, Any]:
        """Keep a thumbs-down's correction in the project's agent context. Owners and admins.

        Keeps the comment of a feedback request in the project's agent context, which
        every agent reading the project gets, and marks the request done.

        Args:
            request_id: ID of the feedback request.

        Returns:
            Dict with the request.
        """
        return await self._client._request_json(
            "POST", f"/agents/access/requests/{request_id}/project-context"
        )

    async def access_chart_save(
        self,
        session_id: str,
        turn_id: str,
        dashboard_id: int | None = None,
        new_dashboard_name: str | None = None,
    ) -> dict[str, Any]:
        """Save the chart of an answer to the caller's own dashboard (Explore level).

        The dashboard builder draws the chart in the background from the intent alone.

        Args:
            session_id: ID of the chat session (the caller's own).
            turn_id: ID of the turn whose chart to save.
            dashboard_id: A dashboard the caller saved to before. Leave out to make a new one.
            new_dashboard_name: Name of the new dashboard (up to 200 characters).

        Returns:
            Dict with ``dashboard_id``.

        Raises:
            MammothValidationError: If *session_id* or *turn_id* is empty.
        """
        _require_id("session_id", session_id)
        _require_id("turn_id", turn_id)
        body: dict[str, Any] = {"session_id": session_id, "turn_id": turn_id}
        if dashboard_id is not None:
            body["dashboard_id"] = dashboard_id
        if new_dashboard_name is not None:
            body["new_dashboard_name"] = new_dashboard_name
        return await self._client._request_json("POST", "/agents/access/saved-charts", json=body)

    # -- Ratings of a chat's replies -----------------------------------------------------------

    async def turn_feedback_list(self, session_id: str) -> list[dict[str, Any]]:
        """List the ratings the creator gave one chat's replies.

        Args:
            session_id: ID of the chat session.

        Returns:
            One dict per rated turn: ``turn_id``, ``rating``, ``comment``, ``user_id`` and
            ``created_at``.

        Raises:
            MammothValidationError: If *session_id* is empty.
        """
        _require_id("session_id", session_id)
        return await self._client._request_list(
            "GET", f"/agents/sessions/{quote(session_id, safe='')}/feedback"
        )

    async def turn_rate(
        self, session_id: str, turn_id: str, rating: str, comment: str | None = None
    ) -> dict[str, Any]:
        """Rate one agent reply. Only the chat's creator may.

        A later rating of the same turn replaces the earlier one.

        Args:
            session_id: ID of the chat session.
            turn_id: ID of the turn (the reply).
            rating: ``"up"`` or ``"down"``.
            comment: Why (up to 2000 characters).

        Returns:
            Empty dict (the server answers 204).

        Raises:
            MammothValidationError: If an id is empty, *rating* is not ``"up"`` or
                ``"down"``, or *comment* is too long.
        """
        _require_id("session_id", session_id)
        _require_id("turn_id", turn_id)
        check_rating(rating, comment)
        body: dict[str, Any] = {"rating": rating}
        if comment is not None:
            body["comment"] = comment
        session, turn = quote(session_id, safe=""), quote(turn_id, safe="")
        return await self._client._request_json(
            "POST", f"/agents/sessions/{session}/turns/{turn}/feedback", json=body
        )

    # Ask rooms. The API calls a room a preset: /agents/access/presets. Workspace owners
    # only, except room_list (a guest sees the one room they were given).

    async def room_list(self) -> list[dict[str, Any]]:
        """List the Ask rooms the caller may use (owners: all; others: the one given to them).

        Returns:
            One dict per room: ``id``, ``name``, ``items`` (its projects and files),
            ``starters``, ``blocks``, ``people``, ``set_up``, ``today_ready`` and ``waiting``.
        """
        return await self._client._request_list("GET", "/agents/access/presets")

    async def room_get(self, room_id: int) -> dict[str, Any]:
        """Get one Ask room. Workspace owners only.

        Args:
            room_id: ID of the room (its ``id`` in :meth:`room_list`).

        Returns:
            The room, as in :meth:`room_list`.
        """
        return await self._client._request_json("GET", f"/agents/access/presets/{int(room_id)}")

    async def room_create(
        self,
        name: str,
        items: list[dict[str, Any]] | None = None,
        can_download: bool | None = None,
        starters: list[str] | None = None,
        blocks: list[dict[str, Any]] | None = None,
        explore: list[int] | None = None,
        canvas_ids: list[int] | None = None,
        allow_explore: bool | None = None,
    ) -> dict[str, Any]:
        """Make an Ask room (a draft until published). Workspace owners only.

        Args:
            name: Room name (1 to 80 characters).
            items: The room's data, each ``{"project_id": 1}`` for a whole project or
                ``{"project_id": 1, "file_ids": [2, 3]}`` for those files only.
            can_download: Whether people in the room may download answer tables.
            starters: Starting questions (the server takes a few).
            blocks: The room's Today blocks, each ``{"about": "...", "shape": "words"}``;
                left out, the agent suggests them from the data.
            explore: IDs of the files people can explore.
            canvas_ids: IDs of canvases to put in the room.
            allow_explore: Whether people in the room may explore.

        Returns:
            The new room.

        Raises:
            MammothValidationError: If *name* is empty.
        """
        if not name or not name.strip():
            raise MammothValidationError(ERR_ROOM_NAME)
        body: dict[str, Any] = {"name": name}
        fields = {
            "items": items,
            "can_download": can_download,
            "starters": starters,
            "blocks": blocks,
            "explore": explore,
            "canvas_ids": canvas_ids,
            "allow_explore": allow_explore,
        }
        body.update({key: value for key, value in fields.items() if value is not None})
        return await self._client._request_json("POST", "/agents/access/presets", json=body)

    async def room_update(
        self,
        room_id: int,
        name: str | None = None,
        items: list[dict[str, Any]] | None = None,
        can_download: bool | None = None,
        starters: list[str] | None = None,
        blocks: list[dict[str, Any]] | None = None,
        explore: list[int] | None = None,
        canvas_ids: list[int] | None = None,
        allow_explore: bool | None = None,
    ) -> dict[str, Any]:
        """Change an Ask room. Workspace owners only.

        The server saves the whole room (``PUT``), and a field left out would reset: no
        data, and Today blocks suggested again. So this reads the room first and sends it
        back with only the fields you give changed.

        A change to the data or downloads changes the access of everyone still following
        the room (``moved`` in the result).

        Args:
            room_id: ID of the room.
            name: New name.
            items: New data, replacing the old (same shape as :meth:`room_create`).
            can_download: Whether people in the room may download answer tables.
            starters: New starting questions, replacing the old.
            blocks: New Today blocks, replacing the old.
            explore: New explore file IDs, replacing the old.
            canvas_ids: New canvas IDs, replacing the old.
            allow_explore: Whether people in the room may explore.

        Returns:
            Dict with ``preset`` (the saved room) and ``moved`` (people whose access changed).

        Raises:
            MammothValidationError: If nothing to change was given.
        """
        changes = {
            "name": name,
            "items": items,
            "can_download": can_download,
            "starters": starters,
            "blocks": blocks,
            "explore": explore,
            "canvas_ids": canvas_ids,
            "allow_explore": allow_explore,
        }
        given = {key: value for key, value in changes.items() if value is not None}
        if not given:
            raise MammothValidationError(ERR_ACCESS_NOTHING_TO_CHANGE.format("room"))
        current = await self.room_get(room_id)
        body: dict[str, Any] = {"name": current.get("name")}
        for key in _ROOM_KEEP_FIELDS:
            if current.get(key) is not None:
                body[key] = current[key]
        body["items"] = [
            {key: item[key] for key in _ROOM_ITEM_FIELDS if item.get(key) is not None}
            for item in current.get("items") or []
        ]
        body["canvas_ids"] = [canvas["id"] for canvas in current.get("canvases") or []]
        body.update(given)
        return await self._client._request_json(
            "PUT", f"/agents/access/presets/{int(room_id)}", json=body
        )

    async def room_delete(self, room_id: int) -> dict[str, Any]:
        """Delete an Ask room. Workspace owners only.

        People given the room keep their access and their copies.

        Args:
            room_id: ID of the room.

        Returns:
            Empty dict (the server answers 204).
        """
        return await self._client._request_json("DELETE", f"/agents/access/presets/{int(room_id)}")

    async def room_test(self, room_id: int) -> dict[str, Any]:
        """Read a room's last test: the questions the agent asked in it. Owners only.

        Args:
            room_id: ID of the room.

        Returns:
            Dict with ``asked_at``, ``questions``, ``stopped`` and ``skipped``; an empty
            result when the room was never tested.
        """
        return await self._client._request_json(
            "GET", f"/agents/access/presets/{int(room_id)}/test"
        )

    async def room_retest(self, room_id: int) -> dict[str, Any]:
        """Ask a tested room its questions again. Workspace owners only.

        The test runs in a worker task (the server answers 202); read the result with
        :meth:`room_test` a little later. The server answers 409 for a room never tested.

        Args:
            room_id: ID of the room.

        Returns:
            Empty dict.
        """
        return await self._client._request_json(
            "POST", f"/agents/access/presets/{int(room_id)}/test"
        )

    async def room_publish(self, room_id: int) -> dict[str, Any]:
        """Make a draft room live. Workspace owners only.

        The room shows in Ask's room switcher and everyone given it while it was a draft
        is emailed. The server answers 400 ``ROOM_TODAY_NOT_READY`` until its Today has
        blocks; a room already live is returned as it is.

        Args:
            room_id: ID of the room.

        Returns:
            The room.
        """
        return await self._client._request_json(
            "POST", f"/agents/access/presets/{int(room_id)}/publish"
        )

    async def room_unpublish(self, room_id: int) -> dict[str, Any]:
        """Put a live room back to draft. Workspace owners only.

        The room closes to everyone given it until it is published again, and nobody can
        be invited to it meanwhile.

        Args:
            room_id: ID of the room.

        Returns:
            The room.
        """
        return await self._client._request_json(
            "POST", f"/agents/access/presets/{int(room_id)}/unpublish"
        )

    async def room_tables(self, room_id: int) -> dict[str, Any]:
        """List the tables a room uses and why the rest are not used. Owners only.

        Args:
            room_id: ID of the room.

        Returns:
            Dict with ``state`` (``ready``, or ``working`` while the AI sorts the tables:
            ask again in a few seconds), ``set_up``, ``total``, ``used``, ``not_used``
            and ``new``.
        """
        return await self._client._request_json(
            "GET", f"/agents/access/presets/{int(room_id)}/tables"
        )

    async def room_boards(self, room_id: int) -> list[dict[str, Any]]:
        """List a room's dashboards and what each reads. Workspace owners only.

        Args:
            room_id: ID of the room.

        Returns:
            One dict per dashboard, in the owner's order: ``id``, ``title``, ``state``
            (``ready`` when people in the room can open it) and ``needs``.
        """
        return await self._client._request_list(
            "GET", f"/agents/access/presets/{int(room_id)}/dashboards"
        )

    async def room_suggested_blocks(
        self,
        items: list[dict[str, Any]],
        name: str | None = None,
        about: str | None = None,
        starters: list[str] | None = None,
        boards: list[str] | None = None,
    ) -> list[dict[str, Any]]:
        """Get the Today blocks the agent suggests for a room's data. Owners only.

        Nothing is saved: pass the blocks you keep to :meth:`room_create` or
        :meth:`room_update`.

        Args:
            items: The room's data (same shape as :meth:`room_create`; at least one).
            name: The room's name, to steer the suggestion.
            about: Who the room is for, in the owner's words (up to 600 characters).
            starters: The room's starting questions.
            boards: What the room's dashboards track (up to 12 measures).

        Returns:
            Suggested blocks, each ``{"id", "about", "shape", ...}``.

        Raises:
            MammothValidationError: If *items* is empty.
        """
        if not items:
            raise MammothValidationError(ERR_ACCESS_NEEDS_ITEMS)
        fields = {"name": name, "about": about, "starters": starters, "boards": boards}
        body: dict[str, Any] = {"items": items}
        body.update({key: value for key, value in fields.items() if value is not None})
        return await self._client._request_list(
            "POST", "/agents/access/presets/suggested-blocks", json=body
        )

    async def room_try_block(
        self,
        items: list[dict[str, Any]],
        block: dict[str, Any],
        can_download: bool | None = None,
        room_id: int | None = None,
    ) -> dict[str, Any]:
        """Answer one Today block from a room's data, to try it before saving. Owners only.

        Args:
            items: The room's data (same shape as :meth:`room_create`; at least one).
            block: The block, ``{"about": "what it shows", "shape": "words"}``.
            can_download: The room's download setting, so the answer is what a person in
                the room would see.
            room_id: The room being edited, so its house rules shape the answer.

        Returns:
            The block with its answer.

        Raises:
            MammothValidationError: If *items* is empty.
        """
        if not items:
            raise MammothValidationError(ERR_ACCESS_NEEDS_ITEMS)
        body: dict[str, Any] = {"items": items, "block": block}
        if can_download is not None:
            body["can_download"] = can_download
        if room_id is not None:
            body["room_id"] = room_id
        return await self._client._request_json(
            "POST", "/agents/access/presets/try-block", json=body
        )

    async def room_rules(self, room_id: int) -> list[dict[str, Any]]:
        """List a room's house rules, in order. Workspace owners only.

        Args:
            room_id: ID of the room.

        Returns:
            One dict per rule: ``id``, ``text``, ``at``, ``by`` (who wrote it) and
            ``agent_only`` (followed by the agent, not shown to the room's people).
        """
        return await self._client._request_list(
            "GET", f"/agents/access/presets/{int(room_id)}/rules"
        )

    async def room_rule_add(self, room_id: int, text: str) -> list[dict[str, Any]]:
        """Add one house rule after a room's own. Workspace owners only.

        The room's other rules stay as they are (``POST .../rules/add``). This never reads
        the rules and saves the whole list back: such a save, built from a read that
        carried no rules, wiped two rooms' rules (mammothsdk#514).

        Args:
            room_id: ID of the room.
            text: The rule, 3 characters or more.

        Returns:
            The room's house rules after the add, as in :meth:`room_rules`.

        Raises:
            MammothValidationError: If *text* is shorter than 3 characters.
        """
        cleaned = " ".join((text or "").split())
        if len(cleaned) < 3:
            raise MammothValidationError(ERR_RULE_TEXT)
        return await self._client._request_list(
            "POST", f"/agents/access/presets/{int(room_id)}/rules/add", json={"text": cleaned}
        )

    async def room_rules_set(self, room_id: int, rules: list[str]) -> list[dict[str, Any]]:
        """Replace a room's whole list of house rules. Workspace owners only.

        The list sent is the list kept (``PUT .../rules``): a rule left out is deleted, and an
        empty list clears them all. A rule whose words stay keeps who wrote it. To add one rule
        and keep the rest use :meth:`room_rule_add`. The server checks each rule (3 to 240
        characters) and refuses the whole save with the rule's number.

        Args:
            room_id: ID of the room.
            rules: The room's rules, in order, as texts.

        Returns:
            The room's house rules after the save, as in :meth:`room_rules`.

        Raises:
            MammothValidationError: If *rules* is not a list of strings.
        """
        if not isinstance(rules, list) or not all(isinstance(r, str) for r in rules):
            raise MammothValidationError(ERR_RULES_LIST)
        return await self._client._request_list(
            "PUT", f"/agents/access/presets/{int(room_id)}/rules", json={"rules": rules}
        )

    # Room topics (Build > Topics): a room's data set up once as a named, described topic
    # that any number of rooms hold. Workspace owners only.

    async def topic_list(self) -> list[dict[str, Any]]:
        """List the workspace's room topics.

        Returns:
            One dict per topic: ``id``, ``name``, ``description``, ``rooms``, ``tables``
            and ``table_names``, ``boards`` and ``board_names``, ``split_column`` and
            ``set_up`` (its tables are confirmed, so a room with it is in Ask). ``own``
            marks a room's own data that is not a topic of its own yet.
        """
        return await self._client._request_list("GET", "/agents/access/topics")

    async def topic_get(self, topic_id: int) -> dict[str, Any]:
        """Get one topic.

        Args:
            topic_id: ID of the topic.

        Returns:
            The topic, as in :meth:`topic_list`.
        """
        return await self._client._request_json("GET", f"/agents/access/topics/{int(topic_id)}")

    async def topic_create(
        self,
        name: str,
        file_ids: list[int],
        description: str | None = None,
        split_column: str | None = None,
        room_ids: list[int] | None = None,
    ) -> dict[str, Any]:
        """Make a topic of the tables picked.

        The topic's tables are the AI's pick of that data: taken at once for a few
        tables, else once the pick is ready (``set_up`` false until then).

        Args:
            name: Topic name.
            file_ids: IDs of the tables (dataset files) it is made of, at least one.
            description: The sentence that says what the topic is about.
            split_column: A column its rows are split by, so each person sees their rows.
            room_ids: Rooms to put it in at once.

        Returns:
            The new topic.

        Raises:
            MammothValidationError: If *name* is empty or *file_ids* is empty.
        """
        if not name or not name.strip():
            raise MammothValidationError(ERR_TOPIC_NAME)
        if not file_ids:
            raise MammothValidationError(ERR_TOPIC_NEEDS_TABLES)
        body: dict[str, Any] = {"name": name, "file_ids": [int(i) for i in file_ids]}
        fields = {
            "description": description,
            "split_column": split_column,
            "room_ids": room_ids,
        }
        body.update({key: value for key, value in fields.items() if value is not None})
        return await self._client._request_json("POST", "/agents/access/topics", json=body)

    async def topic_update(
        self,
        topic_id: int,
        name: str | None = None,
        description: str | None = None,
        split_column: str | None = None,
        no_split: bool | None = None,
    ) -> dict[str, Any]:
        """Rename a topic, or change its sentence or split; what is not given stays.

        A change to the split re-reads the rows of every room holding the topic at once.

        Args:
            topic_id: ID of the topic.
            name: New name (a room's own data is renamed by renaming the room).
            description: New sentence.
            split_column: New column to split rows by.
            no_split: True takes the split off, so everyone sees every row.

        Returns:
            The topic after the change.

        Raises:
            MammothValidationError: If nothing to change was given.
        """
        changes = {
            "name": name,
            "description": description,
            "split_column": split_column,
            "no_split": no_split or None,
        }
        body = {key: value for key, value in changes.items() if value is not None}
        if not body:
            raise MammothValidationError(ERR_ACCESS_NOTHING_TO_CHANGE.format("topic"))
        return await self._client._request_json(
            "PUT", f"/agents/access/topics/{int(topic_id)}", json=body
        )

    async def topic_delete(self, topic_id: int) -> dict[str, Any]:
        """Delete a topic no room needs: each room it is in must keep another topic.

        Args:
            topic_id: ID of the topic.

        Returns:
            Empty dict.
        """
        return await self._client._request_json("DELETE", f"/agents/access/topics/{int(topic_id)}")

    async def topic_tables(self, topic_id: int) -> dict[str, Any]:
        """Read a topic's tables, and why the rest of its data is not used.

        Args:
            topic_id: ID of the topic.

        Returns:
            The tables, as ``room tables`` shows a room's.
        """
        return await self._client._request_json(
            "GET", f"/agents/access/topics/{int(topic_id)}/tables"
        )

    async def topic_add_table(
        self, topic_id: int, file_id: int, asked: str | None = None
    ) -> dict[str, Any]:
        """Use a table in a topic; every room holding the topic gets it at once.

        Args:
            topic_id: ID of the topic.
            file_id: ID of the table (a dataset file in the workspace).
            asked: The question the table is added for, kept in the topic's history.

        Returns:
            The topic's tables after the change.
        """
        body: dict[str, Any] = {"file_id": int(file_id), "use": True}
        if asked is not None:
            body["asked"] = asked
        return await self._client._request_json(
            "PUT", f"/agents/access/topics/{int(topic_id)}/tables", json=body
        )

    async def topic_remove_table(
        self, topic_id: int, file_id: int, drop_boards: bool | None = None
    ) -> dict[str, Any]:
        """Stop using a table in a topic; a topic keeps at least one.

        Args:
            topic_id: ID of the topic.
            file_id: ID of the table.
            drop_boards: True also takes out the dashboards that read the table; without
                it such a change is refused and names them.

        Returns:
            The topic's tables after the change.
        """
        body: dict[str, Any] = {"file_id": int(file_id), "use": False}
        if drop_boards:
            body["drop_boards"] = True
        return await self._client._request_json(
            "PUT", f"/agents/access/topics/{int(topic_id)}/tables", json=body
        )

    async def topic_confirm(self, topic_id: int) -> dict[str, Any]:
        """Confirm a topic's tables as the AI sorted them; a topic goes in a room only then.

        Args:
            topic_id: ID of the topic.

        Returns:
            The topic's tables, confirmed.
        """
        return await self._client._request_json(
            "POST", f"/agents/access/topics/{int(topic_id)}/tables/confirm"
        )

    async def topic_add_board(
        self, topic_id: int, dashboard_id: int, add_tables: bool | None = None
    ) -> dict[str, Any]:
        """Put a published dashboard in a topic; every room holding the topic shows it.

        Args:
            topic_id: ID of the topic.
            dashboard_id: ID of the published dashboard.
            add_tables: True also puts the tables it reads that the topic lacks in the
                topic; without it such an add is refused and names them (``needs``).

        Returns:
            The topic after the change.
        """
        body: dict[str, Any] = {"dashboard_id": int(dashboard_id)}
        if add_tables:
            body["add_tables"] = True
        return await self._client._request_json(
            "POST", f"/agents/access/topics/{int(topic_id)}/dashboards", json=body
        )

    async def topic_remove_board(self, topic_id: int, dashboard_id: int) -> dict[str, Any]:
        """Take a dashboard out of a topic; the tables it brought in stay.

        Args:
            topic_id: ID of the topic.
            dashboard_id: ID of the dashboard.

        Returns:
            The topic after the change.
        """
        return await self._client._request_json(
            "DELETE", f"/agents/access/topics/{int(topic_id)}/dashboards/{int(dashboard_id)}"
        )

    async def topic_room_add(self, topic_id: int, room_id: int) -> dict[str, Any]:
        """Put a topic in a room: everyone in the room is given its tables at once.

        The topic's tables must be confirmed first (:meth:`topic_confirm`).

        Args:
            topic_id: ID of the topic.
            room_id: ID of the room.

        Returns:
            The topic after the change.
        """
        return await self._client._request_json(
            "PUT", f"/agents/access/topics/{int(topic_id)}/rooms/{int(room_id)}"
        )

    async def topic_room_remove(self, topic_id: int, room_id: int) -> dict[str, Any]:
        """Take a topic out of a room; a room keeps at least one topic.

        Args:
            topic_id: ID of the topic.
            room_id: ID of the room.

        Returns:
            The topic after the change.
        """
        return await self._client._request_json(
            "DELETE", f"/agents/access/topics/{int(topic_id)}/rooms/{int(room_id)}"
        )

    async def topic_room_list(self, room_id: int) -> dict[str, Any]:
        """List a room's topics, each with the tables it gives.

        Args:
            room_id: ID of the room.

        Returns:
            ``room_id`` and its topics.
        """
        return await self._client._request_json(
            "GET", f"/agents/access/presets/{int(room_id)}/topics"
        )

    # -- Connector hand-off: let someone else add the key or sign in ------------------------

    async def session_connector_handoff_get(self, session_id: str) -> dict[str, Any]:
        """Read where the chat's connector hand-off link stands. Only the session's owner may.

        Never returns the link itself.

        Args:
            session_id: ID of the chat session.

        Returns:
            Dict with ``status`` (a new link is ``waiting``), ``kind``, ``email``,
            ``expires_at`` and ``done_by``.

        Raises:
            MammothValidationError: If *session_id* is empty.
        """
        _require_id("session_id", session_id)
        session = quote(session_id, safe="")
        return await self._client._request_json(
            "GET", f"/agents/sessions/{session}/connector-handoff"
        )

    async def session_connector_handoff_create(
        self,
        session_id: str,
        widget_id: str,
        email: str | None = None,
        send_email: bool | None = None,
    ) -> dict[str, Any]:
        """Make a link someone else can use to add the key or sign in. Only the owner may.

        The link is for the chat's open credential card and replaces any earlier link. With
        an *email* (and *send_email* on, the server default), Mammoth emails that person the
        link.

        Args:
            session_id: ID of the chat session.
            widget_id: ID of the credential card the link is for (1 to 200 characters).
            email: Address to send the link to (up to 320 characters).
            send_email: Whether to email the link when *email* is given.

        Returns:
            Dict with ``url`` (the link), ``kind``, ``status``, ``expires_at``, ``email`` and
            ``emailed``.

        Raises:
            MammothValidationError: If *session_id* or *widget_id* is empty.
        """
        _require_id("session_id", session_id)
        _require_id("widget_id", widget_id)
        body: dict[str, Any] = {"widget_id": widget_id}
        if email is not None:
            body["email"] = email
        if send_email is not None:
            body["send_email"] = send_email
        session = quote(session_id, safe="")
        return await self._client._request_json(
            "POST", f"/agents/sessions/{session}/connector-handoff", json=body
        )

    async def session_connector_handoff_cancel(self, session_id: str) -> dict[str, Any]:
        """Cancel the chat's connector hand-off link. Only the session's owner may.

        Args:
            session_id: ID of the chat session.

        Returns:
            Empty dict (the server answers 204).

        Raises:
            MammothValidationError: If *session_id* is empty.
        """
        _require_id("session_id", session_id)
        session = quote(session_id, safe="")
        return await self._client._request_json(
            "DELETE", f"/agents/sessions/{session}/connector-handoff"
        )

    async def session_connector_handoff_continue(self, session_id: str) -> dict[str, Any]:
        """Carry the chat on once the hand-off link was used. Only the session's owner may.

        Starts the agent turn that follows the hand-off, as the owner. 409 when the link is
        not done or the chat was already carried on.

        Args:
            session_id: ID of the chat session.

        Returns:
            Dict with ``session_id``, ``turn_id``, ``message_id`` and ``queued``.

        Raises:
            MammothValidationError: If *session_id* is empty.
        """
        _require_id("session_id", session_id)
        session = quote(session_id, safe="")
        return await self._client._request_json(
            "POST", f"/agents/sessions/{session}/connector-handoff/continue"
        )

    # -- A turn's unmet need, and the workflows a chat's jobs became ------------------------

    async def turn_need(self, session_id: str, turn_id: str) -> dict[str, Any]:
        """Tell Mammoth the owner needs what one reply could not give.

        The note is kept on the turn's trace beside any rating and emailed to the Mammoth
        team once; a second call changes nothing. 404 when the chat has no trace for the
        turn.

        Args:
            session_id: ID of the chat session.
            turn_id: ID of the turn (the reply that said it could not).

        Returns:
            Empty dict (the server answers 204).

        Raises:
            MammothValidationError: If *session_id* or *turn_id* is empty.
        """
        _require_id("session_id", session_id)
        _require_id("turn_id", turn_id)
        session, turn = quote(session_id, safe=""), quote(turn_id, safe="")
        return await self._client._request_json(
            "POST", f"/agents/sessions/{session}/turns/{turn}/need"
        )

    async def session_workflow_list(self, session_id: str) -> dict[str, Any]:
        """List the workflows this chat's jobs became. Only the chat's creator may.

        Args:
            session_id: ID of the chat session.

        Returns:
            Dict with ``workflows``: every offered job the frontend linked, each with
            ``offer_id``, ``project_id``, ``name``, ``state`` (``draft``, ``saved``,
            ``discarded``, ``sent`` or ``deleted``, read live), ``draft_id``,
            ``workflow_id`` and ``frame``.

        Raises:
            MammothValidationError: If *session_id* is empty.
        """
        _require_id("session_id", session_id)
        session = quote(session_id, safe="")
        return await self._client._request_json("GET", f"/agents/sessions/{session}/workflows")

    async def session_workflow_set(
        self,
        session_id: str,
        offer_id: str,
        project_id: int,
        draft_id: str | None = None,
        workflow_id: int | None = None,
        discarded: bool | None = None,
        sent: bool | None = None,
        name: str | None = None,
        frame: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Link one of the chat's offered jobs to its draft or workflow. Creator only.

        A field left out keeps its value. Setting *workflow_id* also makes this chat the
        workflow's home chat when it has none yet.

        Args:
            session_id: ID of the chat session.
            offer_id: ID of the offered job.
            project_id: ID of the project the workflow lives in (must be > 0).
            draft_id: UUID of the workflow draft.
            workflow_id: ID of the saved workflow.
            discarded: Whether the offer was discarded.
            sent: Whether a one-off email went instead of a workflow.
            name: Name of the workflow (up to 120 characters).
            frame: A one-off's frame (at most 64 KB as JSON).

        Returns:
            The link, as :meth:`session_workflow_list` shows it.

        Raises:
            MammothValidationError: If *session_id* or *offer_id* is empty or *project_id*
                is not a positive integer.
        """
        _require_id("session_id", session_id)
        _require_id("offer_id", offer_id)
        if isinstance(project_id, bool) or not isinstance(project_id, int) or project_id <= 0:
            raise MammothValidationError(ERR_PROJECT_ID_POSITIVE.format(project_id))
        body: dict[str, Any] = {"project_id": project_id}
        for field, value in (
            ("draft_id", draft_id),
            ("workflow_id", workflow_id),
            ("discarded", discarded),
            ("sent", sent),
            ("name", name),
            ("frame", frame),
        ):
            if value is not None:
                body[field] = value
        session, offer = quote(session_id, safe=""), quote(offer_id, safe="")
        return await self._client._request_json(
            "PUT", f"/agents/sessions/{session}/workflows/{offer}", json=body
        )

    async def session_workflow_keep_tables(self, session_id: str, offer_id: str) -> dict[str, Any]:
        """Keep a one-off's tables in Data. Only the chat's creator may.

        The tables read from the files this offer filed (a chat PDF's tables) leave the draft
        hold and stay in Data, because a one-off makes no draft whose save would release them.
        Safe to call again.

        Args:
            session_id: ID of the chat session.
            offer_id: ID of the offered job.

        Returns:
            Dict with ``released``, how many files were released.

        Raises:
            MammothValidationError: If *session_id* or *offer_id* is empty.
        """
        _require_id("session_id", session_id)
        _require_id("offer_id", offer_id)
        session, offer = quote(session_id, safe=""), quote(offer_id, safe="")
        return await self._client._request_json(
            "POST", f"/agents/sessions/{session}/workflows/{offer}/keep"
        )

    async def session_workflow_say(
        self,
        session_id: str,
        offer_id: str,
        text: str,
        next: list[str] | None = None,
        warn: bool | None = None,
    ) -> dict[str, Any]:
        """Say a line in the chat from the workflow beside it. Only the chat's creator may.

        The line is stored as one of the chat's replies, so it reloads in order, and is told
        to the agent as its own earlier words.

        Args:
            session_id: ID of the chat session.
            offer_id: ID of the offered job.
            text: What the workflow page just did or found (1 to 600 characters).
            next: Quick replies to offer after the line (at most 2).
            warn: Whether to show the line as a warning.

        Returns:
            The chat row the line became (``role``, ``content``, ``at``, ``status`` and
            ``quick_replies``).

        Raises:
            MammothValidationError: If *session_id* or *offer_id* is empty or *text* is not
                1 to 600 characters.
        """
        _require_id("session_id", session_id)
        _require_id("offer_id", offer_id)
        if not text or len(text) > WORKFLOW_LINE_MAX:
            raise MammothValidationError(ERR_WORKFLOW_LINE_LENGTH.format(WORKFLOW_LINE_MAX))
        body: dict[str, Any] = {"text": text}
        if next is not None:
            body["next"] = next
        if warn is not None:
            body["warn"] = warn
        session, offer = quote(session_id, safe=""), quote(offer_id, safe="")
        return await self._client._request_json(
            "POST", f"/agents/sessions/{session}/workflows/{offer}/lines", json=body
        )

    async def _run_action(self, session_id: str, run_id: str, action: str) -> dict[str, Any]:
        _require_id("session_id", session_id)
        _require_id("run_id", run_id)
        return await self._client._request_json(
            "POST", f"/agents/sessions/{session_id}/runs/{run_id}/{action}"
        )


def check_settings_update(fields: dict[str, Any]) -> None:
    """Refuse a settings change that names no field (also run by the CLI before a dry run)."""
    if not any(value is not None for value in fields.values()):
        raise MammothValidationError(ERR_ACCESS_NOTHING_TO_CHANGE.format("settings"))


def check_grant_give(emails: list[str], level: str, items: list[dict[str, Any]]) -> None:
    """Refuse a grant the server would refuse (also run by the CLI before a dry run)."""
    if not emails:
        raise MammothValidationError(ERR_ACCESS_NEEDS_PEOPLE)
    if not items:
        raise MammothValidationError(ERR_ACCESS_NEEDS_ITEMS)
    if level not in VALID_GRANT_LEVELS:
        raise MammothValidationError(ERR_GRANT_LEVEL_INVALID.format(level))


def check_grant_update(
    level: str | None, items: list[dict[str, Any]] | None, can_download: bool | None = None
) -> None:
    """Refuse a grant change the server would refuse (nothing given, bad level, no items).

    Args:
        level: New level, or None to keep it.
        items: New coverage, or None to keep it.
        can_download: New download permission, or None to keep it.

    Raises:
        MammothValidationError: If nothing is given, the level is invalid or items is empty.
    """
    if level is None and items is None and can_download is None:
        raise MammothValidationError(ERR_ACCESS_NOTHING_TO_CHANGE.format("grant"))
    if level is not None and level not in VALID_GRANT_LEVELS:
        raise MammothValidationError(ERR_GRANT_LEVEL_INVALID.format(level))
    if items is not None and not items:
        raise MammothValidationError(ERR_ACCESS_NEEDS_ITEMS)


def check_request_create(kind: str, text: str) -> None:
    """Refuse a request the server would refuse (unknown kind, empty or long text)."""
    if kind not in VALID_REQUEST_KINDS:
        raise MammothValidationError(ERR_REQUEST_KIND_INVALID.format(kind))
    if not text or len(text) > REQUEST_TEXT_MAX:
        raise MammothValidationError(ERR_REQUEST_TEXT_LENGTH.format(REQUEST_TEXT_MAX))


def check_request_resolve(status: str) -> None:
    """Refuse a status a request cannot be closed with (``open`` reopens nothing)."""
    if status not in VALID_RESOLVE_STATUSES:
        raise MammothValidationError(ERR_RESOLVE_STATUS_INVALID.format(status))


def check_rating(rating: str, comment: str | None) -> None:
    """Refuse a rating the server would refuse (not up or down, comment too long)."""
    if rating not in VALID_RATINGS:
        raise MammothValidationError(ERR_RATING_INVALID.format(rating))
    if comment is not None and len(comment) > REQUEST_TEXT_MAX:
        raise MammothValidationError(ERR_COMMENT_LENGTH.format(REQUEST_TEXT_MAX))


def _require_id(name: str, value: str) -> None:
    if not value:
        raise MammothValidationError(ERR_ID_REQUIRED.format(name, value))
