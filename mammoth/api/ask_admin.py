"""Ask analytics, announcements and the assistant."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any
from urllib.parse import quote

from mammoth.exceptions import MammothValidationError

if TYPE_CHECKING:
    from mammoth.client import MammothClient

ERR_ID_REQUIRED = "`{0}` must be a non-empty string, got {1!r}."
ERR_POSITIVE_ID = "`{0}` must be a positive integer, got {1!r}."
ERR_NEEDS_ROOMS = "`room_ids` must list at least one room."
ERR_NOTHING_TO_CHANGE = "Give at least one {0} field to change."
ERR_TEXT_REQUIRED = "`{0}` must be a non-empty string, got {1!r}."
ERR_DISMISS_REASON_INVALID = '`reason` must be "hide", "not_here", "fixed" or "done", got {0!r}.'
ERR_NOT_HERE_NEEDS_ROOM = '`room_id` is required when `reason` is "not_here".'
ERR_SLACK_ACTION_INVALID = '`action` must be "give" or "decline", got {0!r}.'
ERR_REPEAT_INVALID = '`repeat` must be "monthly" or None, got {0!r}.'
ERR_DIGEST_SCHEDULE_INVALID = '`schedule` must be "off", "weekly" or "daily", got {0!r}.'
ERR_DIGEST_DAY_INVALID = "`day` must be a weekday name such as 'monday', got {0!r}."
ERR_DIGEST_HOUR_INVALID = "`hour` must be 0 to 23, got {0!r}."
ERR_BLOCK_SHAPE_INVALID = '`shape` must be "words", "chart", "table" or "list", got {0!r}.'
ERR_ANSWER_STYLE_INVALID = '`answer_style` must be "words", "balanced" or "charts", got {0!r}.'
ERR_ORDER_INVALID = '`order` must be "lift", "unusual" or "arranged", got {0!r}.'
ERR_DAYS_INVALID = "`days` must be 1 to 365, got {0!r}."
ERR_KEYS_REQUIRED = "`keys` must list at least one key."

_WEEKDAYS = (
    "monday",
    "tuesday",
    "wednesday",
    "thursday",
    "friday",
    "saturday",
    "sunday",
)
_DIGEST_SCHEDULES = ("off", "weekly", "daily")
_DISMISS_REASONS = ("hide", "not_here", "fixed", "done")
_BLOCK_SHAPES = ("words", "chart", "table", "list")
_ANSWER_STYLES = ("words", "balanced", "charts")
_ORDERS = ("lift", "unusual", "arranged")


def _positive_id(name: str, value: int) -> int:
    """Return *value*, or raise if it is not a positive integer."""
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise MammothValidationError(ERR_POSITIVE_ID.format(name, value))
    return value


def _text(name: str, value: str) -> str:
    """Return *value*, or raise if it is not a non-empty string."""
    if not isinstance(value, str) or not value.strip():
        raise MammothValidationError(ERR_TEXT_REQUIRED.format(name, value))
    return value


def _path_part(name: str, value: str) -> str:
    """Return *value* quoted for use as one path segment, or raise if it is empty."""
    if not isinstance(value, str) or not value.strip():
        raise MammothValidationError(ERR_ID_REQUIRED.format(name, value))
    return quote(value, safe="")


def _room_ids(room_ids: list[int]) -> list[int]:
    """Return the room ids, or raise if the list is empty or holds a bad id."""
    if not room_ids:
        raise MammothValidationError(ERR_NEEDS_ROOMS)
    return [_positive_id("room_ids", room_id) for room_id in room_ids]


def _given(fields: dict[str, Any]) -> dict[str, Any]:
    """Keep only the fields that were given (not ``None``)."""
    return {key: value for key, value in fields.items() if value is not None}


def _digest_body(
    schedule: str | None, day: str | None, hour: int | None, emails_off: bool | None
) -> dict[str, Any]:
    """Build and check the body of a digest change."""
    if schedule is not None and schedule not in _DIGEST_SCHEDULES:
        raise MammothValidationError(ERR_DIGEST_SCHEDULE_INVALID.format(schedule))
    if day is not None and day not in _WEEKDAYS:
        raise MammothValidationError(ERR_DIGEST_DAY_INVALID.format(day))
    if hour is not None and (isinstance(hour, bool) or not 0 <= hour <= 23):
        raise MammothValidationError(ERR_DIGEST_HOUR_INVALID.format(hour))
    body = _given({"schedule": schedule, "day": day, "hour": hour, "emails_off": emails_off})
    if not body:
        raise MammothValidationError(ERR_NOTHING_TO_CHANGE.format("digest"))
    return body


def _announcement_body(
    subject: str, body: str, room_ids: list[int], repeat: str | None
) -> dict[str, Any]:
    """Check and build the body of an announcement draft."""
    _text("subject", subject)
    _text("body", body)
    if repeat is not None and repeat != "monthly":
        raise MammothValidationError(ERR_REPEAT_INVALID.format(repeat))
    return _given(
        {"subject": subject, "body": body, "room_ids": _room_ids(room_ids), "repeat": repeat}
    )


class AskAdminAPI:
    """Ask analytics, announcements and the assistant.

    Also verified answers, usage and Slack, mostly for workspace managers.

    Access via ``client.ask_admin``.
    """

    def __init__(self, client: MammothClient) -> None:
        self._client = client

    # ------------------------------------------------------------------
    # Analytics and unanswered questions
    # ------------------------------------------------------------------

    async def analytics_get(
        self, days: int | None = None, people_only: bool | None = None
    ) -> dict[str, Any]:
        """Get how Ask is used across the rooms. Workspace managers only.

        Args:
            days: Look back this many days, 1 to 365 (server default 30).
            people_only: Count real people only, leaving out test questions.

        Returns:
            Dict with ``days``, ``questions``, ``people_active``, ``people_with_access``,
            ``median_answer_ms``, ``daily``, ``rooms``, ``unanswered``, ``dismissed`` and more.

        Raises:
            MammothValidationError: If *days* is outside 1 to 365.
        """
        if days is not None and (isinstance(days, bool) or not 1 <= days <= 365):
            raise MammothValidationError(ERR_DAYS_INVALID.format(days))
        params = _given({"days": days, "people_only": people_only})
        return await self._client._request_json(
            "GET", "/agents/access/analytics", params=params or None
        )

    async def unanswered_dismiss(
        self, key: str, question: str, reason: str, room_id: int | None = None
    ) -> dict[str, Any]:
        """Dismiss an unanswered question from Ask Analytics. Workspace managers only.

        Args:
            key: The question's key, as the analytics list gives it.
            question: The question's text.
            reason: ``"hide"`` (hidden until it goes unanswered 3 more times), ``"not_here"``
                (hidden for good; the room gets a house rule that it lacks that data),
                ``"fixed"`` or ``"done"``.
            room_id: The room that gets the house rule. Required for ``"not_here"``.

        Returns:
            Dict with ``ok`` and ``rule_id`` (the house rule made, if any).

        Raises:
            MammothValidationError: If *key* or *question* is empty, *reason* is not one of
                the four values, or *room_id* is missing for ``"not_here"``.
        """
        _text("key", key)
        _text("question", question)
        if reason not in _DISMISS_REASONS:
            raise MammothValidationError(ERR_DISMISS_REASON_INVALID.format(reason))
        if reason == "not_here" and room_id is None:
            raise MammothValidationError(ERR_NOT_HERE_NEEDS_ROOM)
        body = _given({"key": key, "question": question, "reason": reason, "room_id": room_id})
        return await self._client._request_json(
            "POST", "/agents/access/analytics/unanswered/dismiss", json=body
        )

    async def unanswered_restore(self, key: str) -> dict[str, Any]:
        """List a dismissed unanswered question again. Workspace managers only.

        A house rule the dismissal added stays.

        Args:
            key: The question's key.

        Returns:
            Dict with ``ok``.

        Raises:
            MammothValidationError: If *key* is empty.
        """
        _text("key", key)
        return await self._client._request_json(
            "POST", "/agents/access/analytics/unanswered/restore", json={"key": key}
        )

    async def unanswered_tell_mammoth(self, key: str) -> dict[str, Any]:
        """Tell Mammoth's team that a question keeps failing. Workspace managers only.

        This emails the team the last time the question was missed.

        Args:
            key: The question's key.

        Returns:
            Dict with ``sent`` (whether the email went).

        Raises:
            MammothValidationError: If *key* is empty.
        """
        _text("key", key)
        return await self._client._request_json(
            "POST", "/agents/access/analytics/unanswered/tell-mammoth", json={"key": key}
        )

    async def unanswered_try(self, key: str) -> dict[str, Any]:
        """Ask an unanswered question again, as its room's people get it.

        Only workspace managers who build the room's data may call it. It starts the turn in
        a new preview chat that is never counted as asked. Read how it went with
        ``unanswered_try_get``.

        Args:
            key: The question's key.

        Returns:
            Dict with ``session_id`` and ``turn_id``.

        Raises:
            MammothValidationError: If *key* is empty.
        """
        _text("key", key)
        return await self._client._request_json(
            "POST", "/agents/access/analytics/unanswered/try", json={"key": key}
        )

    async def unanswered_try_get(self, session_id: str) -> dict[str, Any]:
        """Read how a "Try it now" went. Workspace managers only; the caller's own tries.

        Args:
            session_id: The ``session_id`` that ``unanswered_try`` returned.

        Returns:
            Dict with ``state``, ``answered``, ``answer``, ``chart`` and ``why``.

        Raises:
            MammothValidationError: If *session_id* is empty.
        """
        part = _path_part("session_id", session_id)
        return await self._client._request_json(
            "GET", f"/agents/access/analytics/unanswered/try/{part}"
        )

    async def unanswered_wait_for_data(self, key: str) -> dict[str, Any]:
        """Answer the people who asked again once a question's data lands. Managers only.

        For a question whose figures stop early. Each person who asked it (but the caller)
        is answered again in their chat once the file has the months. The question leaves
        the list until it is missed again.

        Args:
            key: The question's key.

        Returns:
            Dict with ``people`` (who will be answered).

        Raises:
            MammothValidationError: If *key* is empty.
        """
        _text("key", key)
        return await self._client._request_json(
            "POST", "/agents/access/analytics/unanswered/wait-for-data", json={"key": key}
        )

    # ------------------------------------------------------------------
    # What people asked, verified answers
    # ------------------------------------------------------------------

    async def asked_get(self) -> dict[str, Any]:
        """Get what people asked in Ask mode. Managers only; members are counted, not named.

        Returns:
            Dict with ``asked``, ``topics``, ``people``, ``briefs``, ``proposals`` and ``days``.
        """
        return await self._client._request_json("GET", "/agents/access/asked")

    async def proposal_dismiss(self, key: str) -> dict[str, Any]:
        """Hide a proposed View from the asked list. Managers only.

        Args:
            key: The proposal's key, as ``asked_get`` lists it.

        Returns:
            An empty dict (the server answers 204).

        Raises:
            MammothValidationError: If *key* is empty.
        """
        part = _path_part("key", key)
        return await self._client._request_json(
            "POST", f"/agents/access/asked/proposals/{part}/dismiss"
        )

    async def answer_verify(
        self,
        session_id: str,
        turn_id: str,
        question: str,
        keys: list[str],
        also_on: list[int] | None = None,
        execution: int | None = None,
    ) -> dict[str, Any]:
        """Verify an answer so it becomes a template on each asker's data.

        Only managers who can edit the project the answer reads from may call it.

        Args:
            session_id: The chat session that holds the answer.
            turn_id: The turn in that session.
            question: The question the answer is for, up to 300 characters.
            keys: Keys of the answer's parts to verify (1 to 200).
            also_on: Ids of other files to offer the same answer on (up to 20).
            execution: Id of the execution to verify, when the turn has several.

        Returns:
            Dict with the verified answer: ``id``, ``does``, ``check``, ``file_name``, ``by``
            and ``at``.

        Raises:
            MammothValidationError: If *session_id*, *turn_id* or *question* is empty, or
                *keys* is empty.
        """
        _text("session_id", session_id)
        _text("turn_id", turn_id)
        _text("question", question)
        if not keys:
            raise MammothValidationError(ERR_KEYS_REQUIRED)
        body = _given(
            {
                "session_id": session_id,
                "turn_id": turn_id,
                "question": question,
                "keys": keys,
                "also_on": also_on,
                "execution": execution,
            }
        )
        return await self._client._request_json("POST", "/agents/access/asked/verify", json=body)

    async def answer_unverify(self, verified_id: int) -> dict[str, Any]:
        """Take back a verified answer. Managers only.

        Args:
            verified_id: Id of the verified answer.

        Returns:
            An empty dict (the server answers 204).

        Raises:
            MammothValidationError: If *verified_id* is not a positive integer.
        """
        verified_id = _positive_id("verified_id", verified_id)
        return await self._client._request_json(
            "DELETE", f"/agents/access/asked/verified/{int(verified_id)}"
        )

    async def usage_get(self) -> dict[str, Any]:
        """Get this month's Ask use: guests' questions and how fast answers come.

        Returns:
            Dict with ``guests``, ``guest_questions``, ``question_limit``, ``near_limit``,
            ``over_limit``, ``new_questions``, ``new_median_ms``, ``prepared_served`` and
            ``prepared_median_ms``.
        """
        return await self._client._request_json("GET", "/agents/access/settings/usage")

    # ------------------------------------------------------------------
    # Slack
    # ------------------------------------------------------------------

    async def slack_get(self) -> dict[str, Any]:
        """Get the workspace's Slack: connected or not, its channels and who waits.

        Returns:
            Dict with ``configured``, ``connected``, ``team_name``, ``connected_by``,
            ``connected_at``, ``channels``, ``waiting``, ``events_url`` and ``redirect_url``.
        """
        return await self._client._request_json("GET", "/agents/access/slack")

    async def slack_disconnect(self) -> dict[str, Any]:
        """Disconnect the workspace's Slack. Managers only.

        Returns:
            An empty dict (the server answers 204).
        """
        return await self._client._request_json("DELETE", "/agents/access/slack")

    async def slack_link_code_create(self) -> dict[str, Any]:
        """Make a single-use code that links the caller to a Slack user.

        For a Slack that hides emails. The caller sends ``@Mammoth link <code>`` in a Slack
        DM and is answered as themselves from then on.

        Returns:
            Dict with ``code`` and ``expires_at``.
        """
        return await self._client._request_json("POST", "/agents/access/slack/link-code")

    async def slack_waiting_resolve(self, waiting_id: int, action: str) -> dict[str, Any]:
        """Give someone who asked in Slack the same access, or decline. Managers only.

        Args:
            waiting_id: Id of the waiting person, as ``slack_get`` lists it.
            action: ``"give"`` or ``"decline"``.

        Returns:
            Dict with the Slack state after the change (as ``slack_get``).

        Raises:
            MammothValidationError: If *waiting_id* is not a positive integer or *action* is
                not ``"give"`` or ``"decline"``.
        """
        waiting_id = _positive_id("waiting_id", waiting_id)
        if action not in ("give", "decline"):
            raise MammothValidationError(ERR_SLACK_ACTION_INVALID.format(action))
        return await self._client._request_json(
            "POST", f"/agents/access/slack/waiting/{int(waiting_id)}", json={"action": action}
        )

    # ------------------------------------------------------------------
    # Announcements
    # ------------------------------------------------------------------

    async def announcements_list(self) -> dict[str, Any]:
        """List announcements that are ready to send and those sent. Workspace owners only.

        Mammoth's new drafts are made first: the assistant's intro, and each capability
        shipped in the last 60 days.

        Returns:
            Dict with ``ready``, ``sent``, ``auto`` and ``auto_by``.
        """
        return await self._client._request_json("GET", "/agents/access/announcements")

    async def announcement_create(
        self,
        subject: str,
        body: str,
        room_ids: list[int],
        repeat: str | None = None,
    ) -> dict[str, Any]:
        """Write an announcement, kept as a draft. Workspace owners only.

        Args:
            subject: The subject line, 1 to 150 characters.
            body: The words, 1 to 2000 characters.
            room_ids: Ids of the Ask rooms it goes to (at least one live room).
            repeat: ``"monthly"`` to send it every month (one-off if left out).

        Returns:
            Dict with the draft: ``id``, ``key``, ``body``, ``room_ids``, ``rooms``,
            ``repeat``, ``created_at`` and more.

        Raises:
            MammothValidationError: If *subject* or *body* is empty, *room_ids* is empty or
                *repeat* is not ``"monthly"``.
        """
        payload = _announcement_body(subject, body, room_ids, repeat)
        return await self._client._request_json(
            "POST", "/agents/access/announcements", json=payload
        )

    async def announcement_change(
        self,
        announcement_id: int,
        subject: str,
        body: str,
        room_ids: list[int],
        repeat: str | None = None,
    ) -> dict[str, Any]:
        """Change a draft's words, rooms or repeat. Workspace owners only.

        The server rejects (409) a draft that is already sent or put away. The whole draft
        is sent again, so give every field.

        Args:
            announcement_id: Id of the draft.
            subject: The subject line, 1 to 150 characters.
            body: The words, 1 to 2000 characters.
            room_ids: Ids of the Ask rooms it goes to (at least one).
            repeat: ``"monthly"`` to send it every month (one-off if left out).

        Returns:
            Dict with the draft after the change.

        Raises:
            MammothValidationError: If *announcement_id* is not a positive integer, *subject*
                or *body* is empty, *room_ids* is empty or *repeat* is not ``"monthly"``.
        """
        announcement_id = _positive_id("announcement_id", announcement_id)
        payload = _announcement_body(subject, body, room_ids, repeat)
        return await self._client._request_json(
            "PUT", f"/agents/access/announcements/{int(announcement_id)}", json=payload
        )

    async def announcement_send(self, announcement_id: int) -> dict[str, Any]:
        """Send a draft now, for the caller. Workspace owners only.

        Everyone in its rooms gets it once: by email where the room lets members ask by
        email and they did not opt out of updates, and on their Today page. The server
        rejects (409) a draft that is already sent or put away.

        Args:
            announcement_id: Id of the draft.

        Returns:
            Dict with the announcement after sending (``sent_at``, ``reached``, ``emailed``).

        Raises:
            MammothValidationError: If *announcement_id* is not a positive integer.
        """
        announcement_id = _positive_id("announcement_id", announcement_id)
        return await self._client._request_json(
            "POST", f"/agents/access/announcements/{int(announcement_id)}/send"
        )

    async def announcement_stop(self, announcement_id: int) -> dict[str, Any]:
        """Stop a monthly announcement. Workspace owners only.

        Args:
            announcement_id: Id of the announcement.

        Returns:
            Dict with the announcement after the change.

        Raises:
            MammothValidationError: If *announcement_id* is not a positive integer.
        """
        announcement_id = _positive_id("announcement_id", announcement_id)
        return await self._client._request_json(
            "POST", f"/agents/access/announcements/{int(announcement_id)}/stop"
        )

    async def announcement_dismiss(self, announcement_id: int) -> dict[str, Any]:
        """Put a draft away ("not now"). Workspace owners only.

        Args:
            announcement_id: Id of the draft.

        Returns:
            Dict with the announcement after the change.

        Raises:
            MammothValidationError: If *announcement_id* is not a positive integer.
        """
        announcement_id = _positive_id("announcement_id", announcement_id)
        return await self._client._request_json(
            "POST", f"/agents/access/announcements/{int(announcement_id)}/dismiss"
        )

    async def announcement_reach(
        self, room_ids: list[int], announcement_id: int | None = None
    ) -> dict[str, Any]:
        """Show who sending would reach in these rooms now. Workspace owners only.

        It sends nothing.

        Args:
            room_ids: Ids of the Ask rooms (at least one).
            announcement_id: Id of a draft, so people it already reached are left out.

        Returns:
            Dict with ``people``, ``emailed``, ``today_only``, ``said_no_updates``,
            ``waiting``, ``rooms`` and ``greeting``.

        Raises:
            MammothValidationError: If *room_ids* is empty or an id is not positive.
        """
        body: dict[str, Any] = {"room_ids": _room_ids(room_ids)}
        if announcement_id is not None:
            body["announcement_id"] = _positive_id("announcement_id", announcement_id)
        return await self._client._request_json(
            "POST", "/agents/access/announcements/reach", json=body
        )

    async def announcements_auto_set(self, on: bool) -> dict[str, Any]:
        """Send Mammoth's drafts on their own, or ask each time. Workspace owners only.

        When on, each draft goes 2 days after it is made, sent for the caller.

        Args:
            on: True to send on their own, False to ask each time.

        Returns:
            Dict with the announcements list (``ready``, ``sent``, ``auto``, ``auto_by``).
        """
        return await self._client._request_json(
            "PUT", "/agents/access/announcements/auto", json={"on": bool(on)}
        )

    async def announcements_mine(self) -> list[dict[str, Any]]:
        """List the caller's announcements for their Today page.

        The last 30 days, newest first, without those the caller dismissed.

        Returns:
            One dict per announcement card.
        """
        return await self._client._request_list("GET", "/agents/access/announcements/mine")

    async def announcement_mine_dismiss(self, card_id: int) -> dict[str, Any]:
        """Dismiss one of the caller's announcement cards.

        Args:
            card_id: Id of the card, as ``announcements_mine`` lists it (404 if it is not
                the caller's).

        Returns:
            An empty dict (the server answers 204).

        Raises:
            MammothValidationError: If *card_id* is not a positive integer.
        """
        card_id = _positive_id("card_id", card_id)
        return await self._client._request_json(
            "DELETE", f"/agents/access/announcements/mine/{int(card_id)}"
        )

    # ------------------------------------------------------------------
    # The caller's assistant
    # ------------------------------------------------------------------

    async def assistant_get(self) -> dict[str, Any]:
        """Get the caller's assistant: on or off, what it knows and what it sent.

        Returns:
            Dict with ``on``, ``name``, ``digest``, ``facts``, ``main_room``, ``sent``,
            ``builders``, ``timezone`` and ``updates``.
        """
        return await self._client._request_json("GET", "/agents/access/assistant")

    async def assistant_switch(self, on: bool) -> dict[str, Any]:
        """Turn the assistant's questions and check-ins on or off.

        Args:
            on: True for on, False for off.

        Returns:
            Dict with the assistant after the change (as ``assistant_get``).
        """
        return await self._client._request_json(
            "PUT", "/agents/access/assistant", json={"on": bool(on)}
        )

    async def assistant_digest_set(
        self,
        schedule: str | None = None,
        day: str | None = None,
        hour: int | None = None,
        emails_off: bool | None = None,
    ) -> dict[str, Any]:
        """Set the caller's digest: every day, every week on a day, or off.

        The digest is also the Today page: off means no email and no Today page. Only the
        fields given are sent.

        Args:
            schedule: ``"off"``, ``"weekly"`` or ``"daily"``.
            day: Weekday name (``"monday"`` to ``"sunday"``), for a weekly digest.
            hour: Hour of the day to send, 0 to 23.
            emails_off: True to stop the digest email but keep the Today page.

        Returns:
            Dict with the assistant after the change (as ``assistant_get``).

        Raises:
            MammothValidationError: If nothing was given or a value is not allowed.
        """
        body = _digest_body(schedule, day, hour, emails_off)
        return await self._client._request_json("PUT", "/agents/access/assistant/digest", json=body)

    async def assistant_fact_forget(self, fact_id: str) -> dict[str, Any]:
        """Forget a fact the assistant knows.

        Args:
            fact_id: The fact's id, as ``assistant_get`` lists it (404 if the caller has no
                such fact).

        Returns:
            Dict with the assistant after the change (as ``assistant_get``).

        Raises:
            MammothValidationError: If *fact_id* is empty.
        """
        part = _path_part("fact_id", fact_id)
        return await self._client._request_json("DELETE", f"/agents/access/assistant/facts/{part}")

    async def assistant_fact_keep(self, fact_id: str) -> dict[str, Any]:
        """Say a fact the assistant picked up is right.

        From then on it counts as checked with the person.

        Args:
            fact_id: The fact's id, as ``assistant_get`` lists it (404 if the caller has no
                such fact).

        Returns:
            Dict with the assistant after the change (as ``assistant_get``).

        Raises:
            MammothValidationError: If *fact_id* is empty.
        """
        part = _path_part("fact_id", fact_id)
        return await self._client._request_json(
            "PUT", f"/agents/access/assistant/facts/{part}/keep"
        )

    async def assistant_main_room_set(self, room_id: int) -> dict[str, Any]:
        """Pick the room the assistant answers email and sends the digest from.

        Args:
            room_id: Id of an Ask room the caller is in (400 otherwise).

        Returns:
            Dict with the assistant after the change (as ``assistant_get``).

        Raises:
            MammothValidationError: If *room_id* is not a positive integer.
        """
        room_id = _positive_id("room_id", room_id)
        return await self._client._request_json(
            "PUT", "/agents/access/assistant/main-room", json={"room_id": room_id}
        )

    async def assistant_updates_switch(self, on: bool) -> dict[str, Any]:
        """Choose whether owners' announcements also come by email, or on Today only.

        Args:
            on: True to get announcements by email too, False for Today only.

        Returns:
            Dict with the assistant after the change (as ``assistant_get``).
        """
        return await self._client._request_json(
            "PUT", "/agents/access/assistant/updates", json={"on": bool(on)}
        )

    # ------------------------------------------------------------------
    # Another person's assistant
    # ------------------------------------------------------------------

    async def person_assistant_get(self, person_id: int) -> dict[str, Any]:
        """Get a person's "Your assistant" page, read only.

        The server answers 403 unless the caller is the person, an owner, or built one of
        the rooms the person is in.

        Args:
            person_id: Id of the person.

        Returns:
            Dict with ``on``, ``name``, ``digest``, ``facts``, ``main_room``, ``sent``,
            ``builders``, ``timezone`` and ``updates``.

        Raises:
            MammothValidationError: If *person_id* is not a positive integer.
        """
        person_id = _positive_id("person_id", person_id)
        return await self._client._request_json(
            "GET", f"/agents/access/assistant/people/{int(person_id)}"
        )

    async def person_block_preview(
        self,
        person_id: int,
        about: str,
        block_id: str | None = None,
        shape: str | None = None,
        only_when: float | None = None,
        shows_landing: str | None = None,
    ) -> dict[str, Any]:
        """Preview one part of a person's summary as it reads for them now.

        Args:
            person_id: Id of the person.
            about: What the part is about, 1 to 300 characters.
            block_id: An id for the part, up to 24 characters (sent as ``id``).
            shape: ``"words"``, ``"chart"``, ``"table"`` or ``"list"`` (server default
                ``"words"``).
            only_when: Show the part only when the value moves by this factor (1.1 to 10).
            shows_landing: What the part links to, up to 10 characters.

        Returns:
            Dict with the part as it reads now: ``headline``, ``rows``, ``columns``,
            ``chart``, ``answered`` and more.

        Raises:
            MammothValidationError: If *person_id* is not a positive integer, *about* is
                empty or *shape* is not allowed.
        """
        person_id = _positive_id("person_id", person_id)
        _text("about", about)
        if shape is not None and shape not in _BLOCK_SHAPES:
            raise MammothValidationError(ERR_BLOCK_SHAPE_INVALID.format(shape))
        body = _given(
            {
                "about": about,
                "id": block_id,
                "shape": shape,
                "only_when": only_when,
                "shows_landing": shows_landing,
            }
        )
        return await self._client._request_json(
            "POST", f"/agents/access/assistant/people/{int(person_id)}/blocks/preview", json=body
        )

    async def person_brief_get(self, person_id: int) -> dict[str, Any]:
        """Get a person's assistant settings, as they and their room builders see them.

        The server answers 403 unless the caller is the person, an owner, or built one of
        their rooms.

        Args:
            person_id: Id of the person.

        Returns:
            Dict with ``fields`` (the summary's parts, order, rules, writing style, alerts and
            what the assistant remembers), ``changes`` (recent changes and who made each),
            ``names``, ``prepared``, ``setup_done`` and ``slack_connected``.

        Raises:
            MammothValidationError: If *person_id* is not a positive integer.
        """
        person_id = _positive_id("person_id", person_id)
        return await self._client._request_json(
            "GET", f"/agents/access/assistant/people/{int(person_id)}/brief"
        )

    async def person_brief_update(
        self,
        person_id: int,
        alerts: list[dict[str, Any]] | None = None,
        answer_style: str | None = None,
        assistant_off: bool | None = None,
        blocks: list[dict[str, Any]] | None = None,
        delivery: dict[str, Any] | None = None,
        facts: list[dict[str, Any]] | None = None,
        order: str | None = None,
        page: list[dict[str, Any]] | None = None,
        shown_name: str | None = None,
        updates_off: bool | None = None,
    ) -> dict[str, Any]:
        """Change a person's assistant settings, as they could.

        Only the fields given are sent; one left out stays. A list is given whole (it
        replaces the old one). The last change wins and both pages say who made it. Only the
        person can stop all their email. The server answers 403 unless the caller is the
        person, an owner, or built one of their rooms.

        Args:
            person_id: Id of the person.
            alerts: The alerts (up to 12), each a dict as ``person_brief_get`` shows.
            answer_style: ``"words"``, ``"balanced"`` or ``"charts"``.
            assistant_off: Whether the assistant is off.
            blocks: The summary's parts (up to 12), each a dict as ``person_brief_get`` shows.
            delivery: Where and how the summary is delivered.
            facts: What the assistant remembers (up to 40).
            order: ``"lift"``, ``"unusual"`` or ``"arranged"``.
            page: The Today page rules (up to 20).
            shown_name: The name the assistant uses for the person (up to 120 characters).
            updates_off: Whether owners' announcements by email are off.

        Returns:
            Dict with the brief after the change (as ``person_brief_get``).

        Raises:
            MammothValidationError: If *person_id* is not a positive integer, nothing was
                given or *answer_style* or *order* is not allowed.
        """
        person_id = _positive_id("person_id", person_id)
        if answer_style is not None and answer_style not in _ANSWER_STYLES:
            raise MammothValidationError(ERR_ANSWER_STYLE_INVALID.format(answer_style))
        if order is not None and order not in _ORDERS:
            raise MammothValidationError(ERR_ORDER_INVALID.format(order))
        body = _given(
            {
                "alerts": alerts,
                "answer_style": answer_style,
                "assistant_off": assistant_off,
                "blocks": blocks,
                "delivery": delivery,
                "facts": facts,
                "order": order,
                "page": page,
                "shown_name": shown_name,
                "updates_off": updates_off,
            }
        )
        if not body:
            raise MammothValidationError(ERR_NOTHING_TO_CHANGE.format("brief"))
        return await self._client._request_json(
            "PATCH", f"/agents/access/assistant/people/{int(person_id)}/brief", json=body
        )

    async def person_change_undo(self, person_id: int, change_id: str) -> dict[str, Any]:
        """Put back one change to a person's assistant settings.

        The server answers 404 for a change no longer in their history, and 403 unless the
        caller is the person, an owner, or built one of their rooms.

        Args:
            person_id: Id of the person.
            change_id: Id of the change, as ``person_brief_get`` lists it in ``changes``.

        Returns:
            Dict with the brief after the undo (as ``person_brief_get``).

        Raises:
            MammothValidationError: If *person_id* is not a positive integer or *change_id*
                is empty.
        """
        person_id = _positive_id("person_id", person_id)
        part = _path_part("change_id", change_id)
        return await self._client._request_json(
            "POST", f"/agents/access/assistant/people/{int(person_id)}/changes/{part}/undo"
        )

    async def person_digest_set(
        self,
        person_id: int,
        schedule: str | None = None,
        day: str | None = None,
        hour: int | None = None,
        emails_off: bool | None = None,
    ) -> dict[str, Any]:
        """Change a person's digest, as a builder of their rooms could.

        The same setting as the person's own: the last change wins and their page says who
        made it. The server answers 403 unless the caller is the person, an owner, or built
        one of their rooms. Only the fields given are sent.

        Args:
            person_id: Id of the person.
            schedule: ``"off"``, ``"weekly"`` or ``"daily"``.
            day: Weekday name (``"monday"`` to ``"sunday"``), for a weekly digest.
            hour: Hour of the day to send, 0 to 23.
            emails_off: True to stop the digest email but keep the Today page.

        Returns:
            Dict with the digest after the change: ``schedule``, ``day``, ``hour``,
            ``emails_off``, ``timezone``, ``room_id`` and ``room_name``.

        Raises:
            MammothValidationError: If *person_id* is not a positive integer, nothing was
                given or a value is not allowed.
        """
        person_id = _positive_id("person_id", person_id)
        body = _digest_body(schedule, day, hour, emails_off)
        return await self._client._request_json(
            "PUT", f"/agents/access/assistant/people/{int(person_id)}/digest", json=body
        )

    async def person_main_room_set(self, person_id: int, room_id: int) -> dict[str, Any]:
        """Set the room that answers a person's emails, as a builder of their rooms could.

        The server answers 400 when the person is not in that room, and 403 unless the
        caller is the person, an owner, or built one of their rooms.

        Args:
            person_id: Id of the person.
            room_id: Id of an Ask room the person is in.

        Returns:
            Dict with ``chosen``, ``id``, ``name`` and ``rooms``.

        Raises:
            MammothValidationError: If *person_id* or *room_id* is not a positive integer.
        """
        person_id = _positive_id("person_id", person_id)
        room_id = _positive_id("room_id", room_id)
        return await self._client._request_json(
            "PUT",
            f"/agents/access/assistant/people/{int(person_id)}/main-room",
            json={"room_id": room_id},
        )

    async def person_email_move(self, person_id: int, email: str) -> dict[str, Any]:
        """Move a person to a new email address.

        This is never an edit in place. The new address is invited to the person's rooms at
        their level. Once it accepts, their assistant settings move to it and the old
        account's rooms here end. The brief's ``fields.moving_to`` shows what waits. The
        server answers 400 for the person's own address, an address that already has access
        here, or while another move waits.

        Args:
            person_id: Id of the person.
            email: The new email address.

        Returns:
            Dict with the brief after the request (as ``person_brief_get``).

        Raises:
            MammothValidationError: If *person_id* is not a positive integer or *email* is
                empty.
        """
        person_id = _positive_id("person_id", person_id)
        _text("email", email)
        return await self._client._request_json(
            "POST",
            f"/agents/access/assistant/people/{int(person_id)}/move-email",
            json={"email": email},
        )

    async def person_email_move_cancel(self, person_id: int) -> dict[str, Any]:
        """Cancel a person's waiting move to a new email.

        The new address's access here ends. The server answers 404 with no move waiting.

        Args:
            person_id: Id of the person.

        Returns:
            Dict with the brief after the cancel (as ``person_brief_get``).

        Raises:
            MammothValidationError: If *person_id* is not a positive integer.
        """
        person_id = _positive_id("person_id", person_id)
        return await self._client._request_json(
            "DELETE", f"/agents/access/assistant/people/{int(person_id)}/move-email"
        )

    async def person_summary_email_get(self, person_id: int) -> dict[str, Any]:
        """Get a person's next summary email, written now and not sent.

        Args:
            person_id: Id of the person.

        Returns:
            Dict with ``subject``, ``html``, ``blocks`` and ``empty`` (a reason when the
            person is in no room or it has nothing yet).

        Raises:
            MammothValidationError: If *person_id* is not a positive integer.
        """
        person_id = _positive_id("person_id", person_id)
        return await self._client._request_json(
            "GET", f"/agents/access/assistant/people/{int(person_id)}/summary-email"
        )

    async def person_summary_email_test(self, person_id: int) -> dict[str, Any]:
        """Mail a person's next summary to the caller, as a test.

        It goes to the caller, never to the person. The server answers 400 when there is
        nothing to send yet.

        Args:
            person_id: Id of the person.

        Returns:
            Dict with ``subject``, ``html``, ``blocks`` and ``empty``.

        Raises:
            MammothValidationError: If *person_id* is not a positive integer.
        """
        person_id = _positive_id("person_id", person_id)
        return await self._client._request_json(
            "POST", f"/agents/access/assistant/people/{int(person_id)}/summary-email/test"
        )
