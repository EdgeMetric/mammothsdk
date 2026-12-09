"""The caller's own Ask home."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from mammoth.api.agents import ASK_ROOM_HEADER
from mammoth.exceptions import MammothValidationError

if TYPE_CHECKING:
    from mammoth.client import MammothClient

ERR_ID_REQUIRED = "`{0}` must be a positive whole number, got {1!r}."
ERR_TEXT_REQUIRED = "`{0}` must be a non-empty string, got {1!r}."
ERR_TEXT_LENGTH = "`{0}` must be {1} to {2} characters, got {3}."
ERR_SHAPE_INVALID = '`shape` must be "words", "chart", "table" or "list", got {0!r}.'
ERR_CHANNEL_INVALID = '`channel` must be "email" or "slack", got {0!r}.'
ERR_WATCH_OP_INVALID = '`op` must be "changes", "above" or "below", got {0!r}.'
ERR_ANSWER_STYLE_INVALID = '`answer_style` must be "words", "balanced" or "charts", got {0!r}.'
ERR_ORDER_INVALID = '`order` must be "lift", "unusual" or "arranged", got {0!r}.'
ERR_NOTHING_TO_CHANGE = "Give at least one {0} field to change."
ERR_ASK_TEXTS = "`texts` must list 1 to 5 asks, each a string of 3 to 200 characters."
ERR_RULES_LIST = (
    "`rules` must be a list of up to 30 rule texts (strings); an empty list clears them."
)
ERR_MENU_OR_RESET = "Give `menu` to keep your own menu, or `reset=True` to drop it."
ERR_CHART_INDEX = "`chart_index` must be a whole number from 0 to 99, got {0!r}."

VALID_SHAPES = frozenset({"words", "chart", "table", "list"})
VALID_CHANNELS = frozenset({"email", "slack"})
VALID_WATCH_OPS = frozenset({"changes", "above", "below"})
VALID_ANSWER_STYLES = frozenset({"words", "balanced", "charts"})
VALID_ORDERS = frozenset({"lift", "unusual", "arranged"})
#: The server's length limits on an ask and on a question put to the Today page.
ASK_TEXT_MIN = 3
ASK_TEXT_MAX = 200
ASKS_MAX = 5
RULES_MAX = 30
CHART_INDEX_MAX = 99


def _positive_id(name: str, value: Any) -> int:
    """Return *value* as an int, or raise if it is not a positive whole number."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise MammothValidationError(ERR_ID_REQUIRED.format(name, value))
    return value


def _required_text(name: str, value: Any) -> str:
    """Return *value*, or raise if it is not a non-empty string."""
    if not isinstance(value, str) or not value.strip():
        raise MammothValidationError(ERR_TEXT_REQUIRED.format(name, value))
    return value


def _text_between(name: str, value: Any, low: int, high: int) -> str:
    """Return *value*, or raise if it is not a string of *low* to *high* characters."""
    if not isinstance(value, str) or not low <= len(value) <= high:
        size = len(value) if isinstance(value, str) else 0
        raise MammothValidationError(ERR_TEXT_LENGTH.format(name, low, high, size))
    return value


def _room_headers(room_id: int | None) -> dict[str, str]:
    """Headers that make an Ask call read the page, menu or rules of one room."""
    if room_id is None:
        return {}
    return {ASK_ROOM_HEADER: str(_positive_id("room_id", room_id))}


def _query(**values: Any) -> dict[str, Any] | None:
    """Query parameters from the values that were given; ``None`` when there are none."""
    params = {key: value for key, value in values.items() if value is not None}
    return params or None


def _block_body(
    about: str,
    id: str | None,
    shape: str | None,
    only_when: float | None,
    shows_landing: str | None,
) -> dict[str, Any]:
    """The body that describes one block of the Today page."""
    _text_between("about", about, 1, 300)
    if shape is not None and shape not in VALID_SHAPES:
        raise MammothValidationError(ERR_SHAPE_INVALID.format(shape))
    given = {
        "id": id,
        "shape": shape,
        "only_when": only_when,
        "shows_landing": shows_landing,
    }
    body: dict[str, Any] = {"about": about}
    body.update({key: value for key, value in given.items() if value is not None})
    return body


class AskHomeAPI:
    """The caller's own Ask home.

    The Today page and its asks, My agent, pins, offers, menus and rules.

    Access via ``client.ask_home``.

    Where a method takes ``room_id``, it reads or changes the room's view of the home
    instead of the caller's own. The API calls a room a preset; this sends the room id in
    the ``X-Mammoth-Ask-Room`` header. Where a method takes ``preview_user_id``, a manager
    of AI Agent settings (or the room's owner, for rules and asks) reads that person's
    view; anyone else gets 403.
    """

    def __init__(self, client: MammothClient) -> None:
        self._client = client

    # -- First visit, welcome and your data ----------------------------------------------------

    async def first_visit_prepare(self) -> dict[str, Any]:
        """Prepare the caller's first visit to Ask in the background.

        Returns:
            Empty dict; the server does the work after it answers.
        """
        return await self._client._request_json("POST", "/agents/access/first-visit/prepare")

    async def welcome_get(self, preview_user_id: int | None = None) -> dict[str, Any]:
        """Get what the caller was given and what they start with.

        Args:
            preview_user_id: A manager of AI Agent settings may read this person's own
                welcome (it only reads); anyone else gets 403.

        Returns:
            Dict with the giver's note, starter questions and digest. Without a grant the
            server answers null, which comes back as ``{"status_code": 200, "response": None}``.
        """
        return await self._client._request_json(
            "GET", "/agents/access/welcome", params=_query(preview_user_id=preview_user_id)
        )

    async def your_data_get(self) -> dict[str, Any]:
        """Get what the caller can ask about: a summary, and each dataset's detail.

        Returns:
            Dict for someone given data. For someone who opens their own data the server
            answers null, which comes back as ``{"status_code": 200, "response": None}``.
        """
        return await self._client._request_json("GET", "/agents/access/your-data")

    async def start_over(
        self, delete_chats: bool | None = None, delete_snippets: bool | None = None
    ) -> dict[str, Any]:
        """Make the caller a new Ask user again in this workspace. Deletes for good.

        What the agent knows about them, their data for Ask, digest, page and Explore cards
        go. Their Ask chats and snippets go too, unless you say otherwise. This cannot be
        undone.

        Args:
            delete_chats: Also delete the caller's Ask chats. The server's default is true.
            delete_snippets: Also delete the caller's snippets. The server's default is true.

        Returns:
            Dict with ``chats`` and ``snippets``, how many of each were deleted.
        """
        body = {
            key: value
            for key, value in {
                "delete_chats": delete_chats,
                "delete_snippets": delete_snippets,
            }.items()
            if value is not None
        }
        return await self._client._request_json("POST", "/agents/access/start-over", json=body)

    async def start_screen_chart(
        self, session_id: str, message_id: str, chart_index: int
    ) -> dict[str, Any]:
        """Put a chart of the caller's chat on their Ask start screen, made live.

        The chart and its source are read from the caller's own chat. Someone given data
        gets a board of their own; the chart's file must be one the caller can read now
        (403 otherwise). The same chart twice is the same live chart.

        Args:
            session_id: ID of the caller's chat session.
            message_id: ID of the message that holds the chart.
            chart_index: Which chart of that message, counted from 0 (0 to 99).

        Returns:
            Dict with ``dashboard_id`` and ``job_id`` (the bake to wait on; null when the
            chart is already live).

        Raises:
            MammothValidationError: If an id is empty or *chart_index* is out of range.
        """
        _text_between("session_id", session_id, 1, 64)
        _text_between("message_id", message_id, 1, 64)
        if (
            isinstance(chart_index, bool)
            or not isinstance(chart_index, int)
            or not 0 <= chart_index <= CHART_INDEX_MAX
        ):
            raise MammothValidationError(ERR_CHART_INDEX.format(chart_index))
        body = {"session_id": session_id, "message_id": message_id, "chart_index": chart_index}
        return await self._client._request_json(
            "POST", "/agents/access/start-screen/chart", json=body
        )

    # -- My agent -------------------------------------------------------------------------------

    async def my_agent_get(self, preview_user_id: int | None = None) -> dict[str, Any]:
        """Get what the caller told their agent (My agent), with recent changes.

        Args:
            preview_user_id: A manager of AI Agent settings may read this person's instead;
                anyone else gets 403.

        Returns:
            Dict with ``fields``, ``changes``, ``names``, ``prepared``, ``setup_done`` and
            ``slack_connected``.
        """
        return await self._client._request_json(
            "GET", "/agents/access/my-agent", params=_query(preview_user_id=preview_user_id)
        )

    async def my_agent_update(
        self,
        words: str | None = None,
        purpose: str | None = None,
        role: str | None = None,
        shown_name: str | None = None,
        answer_style: str | None = None,
        order: str | None = None,
        facts: list[dict[str, Any]] | None = None,
        blocks: list[dict[str, Any]] | None = None,
        page: list[dict[str, Any]] | None = None,
        alerts: list[dict[str, Any]] | None = None,
        alert_drafts: list[dict[str, Any]] | None = None,
        reports: list[dict[str, Any]] | None = None,
        tracks: list[dict[str, Any]] | None = None,
        delivery: dict[str, Any] | None = None,
        looked: dict[str, Any] | None = None,
        assistant_off: bool | None = None,
        assistant_intro_at: str | None = None,
        assistant_sent: list[dict[str, Any]] | None = None,
        digest_own: bool | None = None,
        emails_off: bool | None = None,
        updates_off: bool | None = None,
        checkin_cap: int | None = None,
        checkin_offers: dict[str, str] | None = None,
        checkin_weights: dict[str, float] | None = None,
        guessed_from: int | None = None,
        offered_on: str | None = None,
        preview_user_id: int | None = None,
    ) -> dict[str, Any]:
        """Change the caller's My agent settings; a field left out stays as it is.

        Args:
            words: What the caller wants their agent to know, in their own words (up to
                2000 characters).
            purpose: What they use Mammoth for (up to 400 characters).
            role: Their role (up to 200 characters).
            shown_name: The name the agent shows for them (up to 120 characters).
            answer_style: ``"words"``, ``"balanced"`` or ``"charts"``.
            order: How the page orders its blocks: ``"lift"``, ``"unusual"`` or ``"arranged"``.
            facts: What the agent knows about them (up to 40).
            blocks: The blocks of their Today page (up to 12), each ``{about, shape, ...}``.
            page: Rules for their page (up to 20).
            alerts: Their alerts (up to 12).
            alert_drafts: Alerts the agent drafted for them (up to 5).
            reports: Their reports (up to 10).
            tracks: What they track (up to 12).
            delivery: When and where their digest is delivered.
            looked: What they have looked at.
            assistant_off: Turn the assistant off.
            assistant_intro_at: When the assistant introduced itself.
            assistant_sent: Mail the assistant sent (up to 50).
            digest_own: Send their own digest instead of the room's.
            emails_off: Stop Ask emails.
            updates_off: Stop update notices.
            checkin_cap: How many check-in offers the agent may make.
            checkin_offers: Check-in offers already made, by key.
            checkin_weights: How much each kind of check-in counts.
            guessed_from: The number of questions the last guesses were made from.
            offered_on: When the agent last made an offer.
            preview_user_id: A manager of AI Agent settings may change this person's; anyone
                else gets 403.

        Returns:
            Dict with the updated ``fields``, ``changes``, ``names``, ``prepared``,
            ``setup_done`` and ``slack_connected``.

        Raises:
            MammothValidationError: If no field is given, or *answer_style*, *order* is not
                one the API lists.
        """
        if answer_style is not None and answer_style not in VALID_ANSWER_STYLES:
            raise MammothValidationError(ERR_ANSWER_STYLE_INVALID.format(answer_style))
        if order is not None and order not in VALID_ORDERS:
            raise MammothValidationError(ERR_ORDER_INVALID.format(order))
        given = {
            "words": words,
            "purpose": purpose,
            "role": role,
            "shown_name": shown_name,
            "answer_style": answer_style,
            "order": order,
            "facts": facts,
            "blocks": blocks,
            "page": page,
            "alerts": alerts,
            "alert_drafts": alert_drafts,
            "reports": reports,
            "tracks": tracks,
            "delivery": delivery,
            "looked": looked,
            "assistant_off": assistant_off,
            "assistant_intro_at": assistant_intro_at,
            "assistant_sent": assistant_sent,
            "digest_own": digest_own,
            "emails_off": emails_off,
            "updates_off": updates_off,
            "checkin_cap": checkin_cap,
            "checkin_offers": checkin_offers,
            "checkin_weights": checkin_weights,
            "guessed_from": guessed_from,
            "offered_on": offered_on,
        }
        body = {key: value for key, value in given.items() if value is not None}
        if not body:
            raise MammothValidationError(ERR_NOTHING_TO_CHANGE.format("My agent"))
        return await self._client._request_json(
            "PATCH",
            "/agents/access/my-agent",
            params=_query(preview_user_id=preview_user_id),
            json=body,
        )

    async def my_agent_change_undo(
        self, change_id: str, preview_user_id: int | None = None
    ) -> dict[str, Any]:
        """Put back what one change to the caller's My agent changed.

        Args:
            change_id: ID of the change (in ``changes`` of :meth:`my_agent_get`).
            preview_user_id: A manager of AI Agent settings may undo for this person;
                anyone else gets 403.

        Returns:
            Dict with the My agent view after the undo.

        Raises:
            MammothValidationError: If *change_id* is empty.
        """
        _required_text("change_id", change_id)
        return await self._client._request_json(
            "POST",
            f"/agents/access/my-agent/changes/{change_id}/undo",
            params=_query(preview_user_id=preview_user_id),
        )

    async def my_agent_guess(self, preview_user_id: int | None = None) -> dict[str, Any]:
        """Work out what the caller's Ask questions say about them, when it is due.

        Args:
            preview_user_id: A manager of AI Agent settings may do this for this person;
                anyone else gets 403.

        Returns:
            Dict with the My agent view, now with the new guesses when any were due.
        """
        return await self._client._request_json(
            "POST",
            "/agents/access/my-agent/guesses",
            params=_query(preview_user_id=preview_user_id),
        )

    async def my_agent_prepare(self) -> dict[str, Any]:
        """Prepare the caller's fast answers again, in the background.

        Returns:
            Empty dict; the server does the work after it answers.
        """
        return await self._client._request_json("POST", "/agents/access/my-agent/prepare")

    async def my_agent_tile_list(self) -> list[dict[str, Any]]:
        """List the answers the caller can add as tiles, each with its value now.

        Returns:
            List of dicts with ``id``, ``kind``, ``question``, ``does``, ``file_name``,
            ``preview`` and ``verified_by``.
        """
        return await self._client._request_list("GET", "/agents/access/my-agent/tiles")

    async def my_agent_tile_add_verified(self, verified_id: int) -> list[dict[str, Any]]:
        """Add a verified answer as a tile, run on the caller's own data.

        Args:
            verified_id: ID of the verified answer (a ``verified`` choice in
                :meth:`my_agent_tile_list`).

        Returns:
            The caller's pins after the add (see :meth:`pin_list`).

        Raises:
            MammothValidationError: If *verified_id* is not a positive number.
        """
        _positive_id("verified_id", verified_id)
        return await self._client._request_list(
            "POST", f"/agents/access/my-agent/tiles/verified/{int(verified_id)}"
        )

    async def my_agent_tile_add(self, prepared_id: int) -> list[dict[str, Any]]:
        """Add a prepared answer as a tile on the caller's Ask home.

        Args:
            prepared_id: ID of the prepared answer (a ``prepared`` choice in
                :meth:`my_agent_tile_list`).

        Returns:
            The caller's pins after the add (see :meth:`pin_list`).

        Raises:
            MammothValidationError: If *prepared_id* is not a positive number.
        """
        _positive_id("prepared_id", prepared_id)
        return await self._client._request_list(
            "POST", f"/agents/access/my-agent/tiles/{int(prepared_id)}"
        )

    # -- Offers ---------------------------------------------------------------------------------

    async def offer_next(self) -> dict[str, Any]:
        """Get what the agent noticed about the caller, to offer in their chat now.

        Returns:
            Dict with ``fact_id``, ``text``, ``about`` and ``why``. When there is nothing to
            offer the server answers null, which comes back as
            ``{"status_code": 200, "response": None}``.
        """
        return await self._client._request_json("GET", "/agents/access/offers/next")

    async def offer_answer(self, fact_id: str, keep: bool) -> dict[str, Any]:
        """Keep what the agent noticed on top of Today, or not now.

        Args:
            fact_id: ID of the offered fact (``fact_id`` of :meth:`offer_next`).
            keep: True to keep it on top of Today, False for not now.

        Returns:
            Dict with the server's answer (often empty).

        Raises:
            MammothValidationError: If *fact_id* is empty.
        """
        _required_text("fact_id", fact_id)
        return await self._client._request_json(
            "POST", f"/agents/access/offers/{fact_id}", json={"keep": bool(keep)}
        )

    # -- Pins -----------------------------------------------------------------------------------

    async def pin_list(self) -> list[dict[str, Any]]:
        """List the caller's pinned answers, each run again under their access.

        Returns:
            List of pins, each ``{id, title, columns, rows, does, why, file_name, chart_type,
            refreshed_at, unavailable, watch}``.
        """
        return await self._client._request_list("GET", "/agents/access/pins")

    async def pin_add(self, session_id: str, turn_id: str, title: str) -> dict[str, Any]:
        """Pin an answer to the caller's Ask home.

        Args:
            session_id: ID of the caller's chat session.
            turn_id: ID of the turn whose answer to pin.
            title: Title of the pin (1 to 200 characters).

        Returns:
            Dict for the new pin (see :meth:`pin_list`).

        Raises:
            MammothValidationError: If an id is empty or *title* is not 1 to 200 characters.
        """
        _required_text("session_id", session_id)
        _required_text("turn_id", turn_id)
        _text_between("title", title, 1, 200)
        body = {"session_id": session_id, "turn_id": turn_id, "title": title}
        return await self._client._request_json("POST", "/agents/access/pins", json=body)

    async def pin_remove(self, pin_id: int) -> dict[str, Any]:
        """Remove one of the caller's pins.

        Args:
            pin_id: ID of the pin.

        Returns:
            Empty dict.

        Raises:
            MammothValidationError: If *pin_id* is not a positive number.
        """
        _positive_id("pin_id", pin_id)
        return await self._client._request_json("DELETE", f"/agents/access/pins/{int(pin_id)}")

    async def pin_watch(
        self,
        pin_id: int,
        channel: str | None = None,
        op: str | None = None,
        value: float | None = None,
        last_value: float | None = None,
    ) -> dict[str, Any]:
        """Watch one of the caller's tiles: an alert when its number changes.

        Args:
            pin_id: ID of the pin.
            channel: ``"email"`` or ``"slack"``. The server's default is ``"email"``.
            op: When to alert: ``"changes"``, ``"above"`` or ``"below"``. The server's default
                is ``"changes"``.
            value: The number to compare with, for ``"above"`` and ``"below"``.
            last_value: The number the tile showed when the watch was set.

        Returns:
            Dict for the pin, with its ``watch``.

        Raises:
            MammothValidationError: If *pin_id* is not a positive number, or *channel* or
                *op* is not one the API lists.
        """
        _positive_id("pin_id", pin_id)
        if channel is not None and channel not in VALID_CHANNELS:
            raise MammothValidationError(ERR_CHANNEL_INVALID.format(channel))
        if op is not None and op not in VALID_WATCH_OPS:
            raise MammothValidationError(ERR_WATCH_OP_INVALID.format(op))
        given = {"channel": channel, "op": op, "value": value, "last_value": last_value}
        body = {key: val for key, val in given.items() if val is not None}
        return await self._client._request_json(
            "PUT", f"/agents/access/pins/{int(pin_id)}/watch", json=body
        )

    async def pin_unwatch(self, pin_id: int) -> dict[str, Any]:
        """Stop watching one of the caller's tiles.

        Args:
            pin_id: ID of the pin.

        Returns:
            Empty dict.

        Raises:
            MammothValidationError: If *pin_id* is not a positive number.
        """
        _positive_id("pin_id", pin_id)
        return await self._client._request_json(
            "DELETE", f"/agents/access/pins/{int(pin_id)}/watch"
        )

    # -- The Today page -------------------------------------------------------------------------

    async def today_ask(
        self,
        question: str,
        number_id: str | None = None,
        aside: bool | None = None,
        preview_user_id: int | None = None,
        room_id: int | None = None,
    ) -> dict[str, Any]:
        """Ask what a number on the Today page asks, in a new Ask chat.

        Args:
            question: The question (3 to 200 characters).
            number_id: ID of the number on the page the question is about.
            aside: Ask it as an aside to the chat.
            preview_user_id: A manager of AI Agent settings may ask as this person; anyone
                else gets 403.
            room_id: Ask inside this Ask room (sent in the ``X-Mammoth-Ask-Room`` header).

        Returns:
            Dict with ``session_id`` of the new chat.

        Raises:
            MammothValidationError: If *question* is not 3 to 200 characters.
        """
        _text_between("question", question, ASK_TEXT_MIN, ASK_TEXT_MAX)
        body: dict[str, Any] = {"question": question}
        if number_id is not None:
            body["number_id"] = number_id
        if aside is not None:
            body["aside"] = aside
        return await self._client._request_json(
            "POST",
            "/agents/access/today/ask",
            params=_query(preview_user_id=preview_user_id),
            json=body,
            headers=_room_headers(room_id),
        )

    async def today_seen(
        self, preview_user_id: int | None = None, room_id: int | None = None
    ) -> dict[str, Any]:
        """Say the caller has seen their page as it is: the next says what changed since.

        Args:
            preview_user_id: A manager of AI Agent settings may do this for this person;
                anyone else gets 403.
            room_id: The room whose page was seen (sent in the ``X-Mammoth-Ask-Room`` header).

        Returns:
            Dict with ``seen``.
        """
        return await self._client._request_json(
            "POST",
            "/agents/access/today/seen",
            params=_query(preview_user_id=preview_user_id),
            headers=_room_headers(room_id),
        )

    async def today_fact_forget(
        self,
        fact_id: str,
        preview_user_id: int | None = None,
        room_id: int | None = None,
    ) -> dict[str, Any]:
        """Take a fact off the caller's agent from the block it shaped.

        The fact is never used or offered again. The answer is the change, so it can be
        undone with :meth:`my_agent_change_undo`.

        Args:
            fact_id: ID of the fact.
            preview_user_id: A manager of AI Agent settings may do this for this person;
                anyone else gets 403.
            room_id: The room of the page (sent in the ``X-Mammoth-Ask-Room`` header).

        Returns:
            Dict for the change.

        Raises:
            MammothValidationError: If *fact_id* is empty.
        """
        _required_text("fact_id", fact_id)
        return await self._client._request_json(
            "POST",
            f"/agents/access/today/facts/{fact_id}/forget",
            params=_query(preview_user_id=preview_user_id),
            headers=_room_headers(room_id),
        )

    # -- Blocks of the Today page ---------------------------------------------------------------

    async def today_block_preview(
        self,
        about: str,
        id: str | None = None,
        shape: str | None = None,
        only_when: float | None = None,
        shows_landing: str | None = None,
        preview_user_id: int | None = None,
        room_id: int | None = None,
    ) -> dict[str, Any]:
        """Answer one block of the caller's page now, as they edit it.

        Args:
            about: What the block is about, in words (1 to 300 characters).
            id: ID of the block, when it is already on the page (up to 24 characters).
            shape: ``"words"``, ``"chart"``, ``"table"`` or ``"list"``. The server's default
                is ``"words"``.
            only_when: Show the block only when its number is at least this many times the
                usual (1.1 to 10).
            shows_landing: Where the block lands (up to 10 characters).
            preview_user_id: A manager of AI Agent settings may preview for this person;
                anyone else gets 403.
            room_id: The room of the page (sent in the ``X-Mammoth-Ask-Room`` header).

        Returns:
            Dict for the block's answer.

        Raises:
            MammothValidationError: If *about* is not 1 to 300 characters or *shape* is not
                one the API lists.
        """
        body = _block_body(about, id, shape, only_when, shows_landing)
        return await self._client._request_json(
            "POST",
            "/agents/access/today/blocks/preview",
            params=_query(preview_user_id=preview_user_id),
            json=body,
            headers=_room_headers(room_id),
        )

    async def today_block_check(
        self,
        about: str,
        id: str | None = None,
        shape: str | None = None,
        only_when: float | None = None,
        shows_landing: str | None = None,
        preview_user_id: int | None = None,
        room_id: int | None = None,
    ) -> dict[str, Any]:
        """Say a block of the builder's page looks right.

        Everyone reading the same files sees the block checked until the files' columns
        change. 403 for someone who only reads data shared with them.

        Args:
            about: What the block is about, in words (1 to 300 characters).
            id: ID of the block, when it is already on the page (up to 24 characters).
            shape: ``"words"``, ``"chart"``, ``"table"`` or ``"list"``.
            only_when: Show the block only when its number is at least this many times the
                usual (1.1 to 10).
            shows_landing: Where the block lands (up to 10 characters).
            preview_user_id: A manager of AI Agent settings may check for this person;
                anyone else gets 403.
            room_id: The room of the page (sent in the ``X-Mammoth-Ask-Room`` header).

        Returns:
            Dict for the block's check.

        Raises:
            MammothValidationError: If *about* is not 1 to 300 characters or *shape* is not
                one the API lists.
        """
        body = _block_body(about, id, shape, only_when, shows_landing)
        return await self._client._request_json(
            "POST",
            "/agents/access/today/blocks/check",
            params=_query(preview_user_id=preview_user_id),
            json=body,
            headers=_room_headers(room_id),
        )

    async def today_block_explore(
        self,
        block: dict[str, Any],
        by: str | None = None,
        grain: str | None = None,
        measure: str | None = None,
        rows: bool | None = None,
        values_of: str | None = None,
        where: list[dict[str, Any]] | None = None,
        preview_user_id: int | None = None,
        room_id: int | None = None,
    ) -> dict[str, Any]:
        """Read a block's chart again, broken down, filtered or as its rows.

        The block's own kept query is run on the files the caller's page reads. The block
        itself is not changed.

        Args:
            block: The block, as ``{"about": ..., "shape": ..., "id": ...}``.
            by: A column to break the chart down by (up to 200 characters).
            grain: ``"day"``, ``"week"``, ``"month"``, ``"quarter"`` or ``"year"``.
            measure: The measure to draw (up to 200 characters).
            rows: Return the rows instead of a chart.
            values_of: A column whose values to list (up to 200 characters).
            where: Up to 3 filters, each ``{"column": ..., "value": ...}``.
            preview_user_id: A manager of AI Agent settings may explore for this person;
                anyone else gets 403.
            room_id: The room of the page (sent in the ``X-Mammoth-Ask-Room`` header).

        Returns:
            Dict with ``found`` (false while the block has no kept query that draws a chart)
            and the chart.

        Raises:
            MammothValidationError: If *block* is not a dict with an ``about``.
        """
        if not isinstance(block, dict) or not block.get("about"):
            raise MammothValidationError(ERR_TEXT_REQUIRED.format("block.about", block))
        body: dict[str, Any] = {"block": block}
        given = {
            "by": by,
            "grain": grain,
            "measure": measure,
            "rows": rows,
            "values_of": values_of,
            "where": where,
        }
        body.update({key: value for key, value in given.items() if value is not None})
        return await self._client._request_json(
            "POST",
            "/agents/access/today/blocks/explore",
            params=_query(preview_user_id=preview_user_id),
            json=body,
            headers=_room_headers(room_id),
        )

    async def today_block_follow_ups(
        self,
        about: str,
        id: str | None = None,
        shape: str | None = None,
        only_when: float | None = None,
        shows_landing: str | None = None,
        preview_user_id: int | None = None,
        room_id: int | None = None,
    ) -> list[str]:
        """Get questions to ask next about one block of the caller's page.

        Args:
            about: What the block is about, in words (1 to 300 characters).
            id: ID of the block, when it is already on the page (up to 24 characters).
            shape: ``"words"``, ``"chart"``, ``"table"`` or ``"list"``.
            only_when: Show the block only when its number is at least this many times the
                usual (1.1 to 10).
            shows_landing: Where the block lands (up to 10 characters).
            preview_user_id: A manager of AI Agent settings may ask for this person;
                anyone else gets 403.
            room_id: The room of the page (sent in the ``X-Mammoth-Ask-Room`` header).

        Returns:
            List of question strings.

        Raises:
            MammothValidationError: If *about* is not 1 to 300 characters or *shape* is not
                one the API lists.
        """
        body = _block_body(about, id, shape, only_when, shows_landing)
        return await self._client._request_strings(
            "POST",
            "/agents/access/today/blocks/follow-ups",
            params=_query(preview_user_id=preview_user_id),
            json=body,
            headers=_room_headers(room_id),
        )

    async def today_block_suggest(
        self,
        current: list[dict[str, Any]] | None = None,
        preview_user_id: int | None = None,
        room_id: int | None = None,
    ) -> list[dict[str, Any]]:
        """Get blocks to suggest for the caller's page, none already on it.

        Args:
            current: The blocks already on the page (up to 12), each ``{"about": ...}``.
            preview_user_id: A manager of AI Agent settings may ask for this person;
                anyone else gets 403.
            room_id: The room of the page (sent in the ``X-Mammoth-Ask-Room`` header).

        Returns:
            List of block specs, each ``{id, about, shape, ...}``.
        """
        body: dict[str, Any] = {}
        if current is not None:
            body["current"] = current
        return await self._client._request_list(
            "POST",
            "/agents/access/today/blocks/more",
            params=_query(preview_user_id=preview_user_id),
            json=body,
            headers=_room_headers(room_id),
        )

    # -- What the caller asked their page to show -----------------------------------------------

    async def today_asks_get(
        self, preview_user_id: int | None = None, room_id: int | None = None
    ) -> dict[str, Any]:
        """Get what the caller asked their page to show here, and where each ask stands.

        Args:
            preview_user_id: A room's owner may read this person's asks, with nothing
                queued (Viewing as).
            room_id: The room to read (sent in the ``X-Mammoth-Ask-Room`` header).

        Returns:
            Dict with ``asked`` (false: Today asks them what they want to see), ``asks``,
            ``key`` and ``skipped``.
        """
        return await self._client._request_json(
            "GET",
            "/agents/access/today/asks",
            params=_query(preview_user_id=preview_user_id),
            headers=_room_headers(room_id),
        )

    async def today_asks_save(self, texts: list[str], room_id: int | None = None) -> dict[str, Any]:
        """Keep the caller's asks (1 to 5, in order); new ones are checked.

        Args:
            texts: The asks, each 3 to 200 characters, in the order to show.
            room_id: The room to save in (sent in the ``X-Mammoth-Ask-Room`` header).

        Returns:
            Dict with ``asked``, ``asks``, ``key`` and ``skipped``.

        Raises:
            MammothValidationError: If *texts* is not 1 to 5 strings of 3 to 200 characters.
        """
        if (
            not isinstance(texts, list)
            or not 1 <= len(texts) <= ASKS_MAX
            or not all(
                isinstance(text, str) and ASK_TEXT_MIN <= len(text) <= ASK_TEXT_MAX
                for text in texts
            )
        ):
            raise MammothValidationError(ERR_ASK_TEXTS)
        return await self._client._request_json(
            "PUT",
            "/agents/access/today/asks",
            json={"texts": texts},
            headers=_room_headers(room_id),
        )

    async def today_asks_about(self, room_id: int | None = None) -> dict[str, Any]:
        """Get one sentence on what the room's data is about, said over the question.

        Args:
            room_id: The room to read (sent in the ``X-Mammoth-Ask-Room`` header).

        Returns:
            Dict with ``sentence`` and ``examples``.
        """
        return await self._client._request_json(
            "GET", "/agents/access/today/asks/about", headers=_room_headers(room_id)
        )

    async def today_asks_ideas(self, room_id: int | None = None) -> list[str]:
        """Get asks to offer under the question, from what the room's tables answer.

        Args:
            room_id: The room to read (sent in the ``X-Mammoth-Ask-Room`` header).

        Returns:
            List of ask texts.
        """
        return await self._client._request_strings(
            "GET", "/agents/access/today/asks/ideas", headers=_room_headers(room_id)
        )

    async def today_asks_reset(self, room_id: int | None = None) -> dict[str, Any]:
        """Forget the caller's asks in Your room: they are asked again.

        Args:
            room_id: The room to reset in (sent in the ``X-Mammoth-Ask-Room`` header).

        Returns:
            Dict with ``asked``, ``asks``, ``key`` and ``skipped``.
        """
        return await self._client._request_json(
            "POST", "/agents/access/today/asks/reset", headers=_room_headers(room_id)
        )

    async def today_asks_skip(self, room_id: int | None = None) -> dict[str, Any]:
        """Say the caller skipped the question: the room's page only.

        Args:
            room_id: The room to skip in (sent in the ``X-Mammoth-Ask-Room`` header).

        Returns:
            Dict with ``asked``, ``asks``, ``key`` and ``skipped``.
        """
        return await self._client._request_json(
            "POST", "/agents/access/today/asks/skip", headers=_room_headers(room_id)
        )

    async def today_ask_request(self, ask_id: str, room_id: int | None = None) -> dict[str, Any]:
        """Ask the room's owners for the data one ask needs.

        Args:
            ask_id: ID of the ask (in ``asks`` of :meth:`today_asks_get`).
            room_id: The room to ask in (sent in the ``X-Mammoth-Ask-Room`` header).

        Returns:
            Dict with ``asked``, ``asks``, ``key`` and ``skipped``.

        Raises:
            MammothValidationError: If *ask_id* is empty.
        """
        _required_text("ask_id", ask_id)
        return await self._client._request_json(
            "POST",
            f"/agents/access/today/asks/{ask_id}/request",
            headers=_room_headers(room_id),
        )

    async def today_ask_reword(
        self, ask_id: str, text: str, room_id: int | None = None
    ) -> dict[str, Any]:
        """Put one ask in new words (a choice, or said another way); it is checked again.

        Args:
            ask_id: ID of the ask (in ``asks`` of :meth:`today_asks_get`).
            text: The new words (3 to 200 characters).
            room_id: The room of the ask (sent in the ``X-Mammoth-Ask-Room`` header).

        Returns:
            Dict with ``asked``, ``asks``, ``key`` and ``skipped``.

        Raises:
            MammothValidationError: If *ask_id* is empty or *text* is not 3 to 200 characters.
        """
        _required_text("ask_id", ask_id)
        _text_between("text", text, ASK_TEXT_MIN, ASK_TEXT_MAX)
        return await self._client._request_json(
            "POST",
            f"/agents/access/today/asks/{ask_id}/reword",
            json={"text": text},
            headers=_room_headers(room_id),
        )

    # -- Room digest issues ---------------------------------------------------------------------

    async def today_issue_list(self, room_id: int | None = None) -> list[dict[str, Any]]:
        """List the issues of the caller's room digest, newest first.

        Each time a room's digest goes out its issue is kept. This lists them for the slice
        of the room the caller reads.

        Args:
            room_id: The room to read (sent in the ``X-Mammoth-Ask-Room`` header).

        Returns:
            List of issues, each ``{no, at, latest, gist}``.
        """
        return await self._client._request_list(
            "GET", "/agents/access/today/issues", headers=_room_headers(room_id)
        )

    async def today_issue_get(self, no: int, room_id: int | None = None) -> dict[str, Any]:
        """Get one issue of the caller's room digest, as it went out.

        Args:
            no: The issue number (``no`` in :meth:`today_issue_list`).
            room_id: The room to read (sent in the ``X-Mammoth-Ask-Room`` header).

        Returns:
            Dict for the Today page as that issue showed it.

        Raises:
            MammothValidationError: If *no* is not a positive number.
        """
        _positive_id("no", no)
        return await self._client._request_json(
            "GET", f"/agents/access/today/issues/{int(no)}", headers=_room_headers(room_id)
        )

    # -- Menu and rules of the room the caller reads --------------------------------------------

    async def menu_get(self, room_id: int | None = None) -> dict[str, Any]:
        """Get the Ask menu of the room the caller reads now: theirs and the room's.

        Args:
            room_id: The room to read (sent in the ``X-Mammoth-Ask-Room`` header).

        Returns:
            Dict with ``menu`` (the one in force), ``own``, ``room`` and ``room_id``.
        """
        return await self._client._request_json(
            "GET", "/agents/access/menu", headers=_room_headers(room_id)
        )

    async def menu_save(
        self,
        menu: dict[str, Any] | None = None,
        reset: bool | None = None,
        room_id: int | None = None,
    ) -> dict[str, Any]:
        """Keep the caller's own Ask menu in the room they read now, or reset it.

        Args:
            menu: Their menu: ``{"order": [...], "today": bool, "snippets": bool}``, where
                ``order`` lists ``"today"``, ``"chats"``, ``"explore"``, ``"dashboards"`` and
                ``"snippets"``.
            reset: True drops their own menu: they see the room's menu again.
            room_id: The room to save in (sent in the ``X-Mammoth-Ask-Room`` header).

        Returns:
            Dict with ``menu``, ``own``, ``room`` and ``room_id``.

        Raises:
            MammothValidationError: If neither *menu* nor *reset* is given.
        """
        if menu is None and not reset:
            raise MammothValidationError(ERR_MENU_OR_RESET)
        body: dict[str, Any] = {}
        if menu is not None:
            body["menu"] = menu
        if reset is not None:
            body["reset"] = reset
        return await self._client._request_json(
            "PUT", "/agents/access/menu/mine", json=body, headers=_room_headers(room_id)
        )

    async def rules_get(
        self, preview_user_id: int | None = None, room_id: int | None = None
    ) -> dict[str, Any]:
        """Get the house rules of the room the caller reads now, and their own rules.

        Your room has no house rules: its rules are the person's own.

        Args:
            preview_user_id: A room's owner may read this person's rules (Viewing as).
            room_id: The room to read (sent in the ``X-Mammoth-Ask-Room`` header).

        Returns:
            Dict with the room's house rules and the caller's own rules.
        """
        return await self._client._request_json(
            "GET",
            "/agents/access/rules",
            params=_query(preview_user_id=preview_user_id),
            headers=_room_headers(room_id),
        )

    async def rules_save(self, rules: list[str], room_id: int | None = None) -> dict[str, Any]:
        """Keep the caller's own rules in the room they read now, in order.

        Each rule is checked against the room's house rules. One that says the opposite is
        kept, marked with the house rule that wins.

        Args:
            rules: Up to 30 rule texts, in order. An empty list clears them.
            room_id: The room to save in (sent in the ``X-Mammoth-Ask-Room`` header).

        Returns:
            Dict with the room's house rules and the caller's own rules.

        Raises:
            MammothValidationError: If *rules* is not a list of up to 30 strings.
        """
        if (
            not isinstance(rules, list)
            or len(rules) > RULES_MAX
            or not all(isinstance(rule, str) for rule in rules)
        ):
            raise MammothValidationError(ERR_RULES_LIST)
        return await self._client._request_json(
            "PUT",
            "/agents/access/rules/mine",
            json={"rules": rules},
            headers=_room_headers(room_id),
        )
