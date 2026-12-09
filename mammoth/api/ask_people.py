"""Ask topics, people in rooms, grants and the room data map."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from mammoth.exceptions import MammothValidationError

if TYPE_CHECKING:
    from mammoth.client import MammothClient

ERR_EMAIL_REQUIRED = "`email` must be a non-empty email address, got {0!r}."
ERR_ITEMS_REQUIRED = "`items` must list at least one project."
ERR_FILE_IDS_REQUIRED = "`file_ids` must list at least one table."
ERR_DAYS_RANGE = "`days` must be a whole number from 1 to 365, got {0!r}."
ERR_MAIN_ROOM_INVALID = '`main_room` must be "keep" or "this", got {0!r}.'
ERR_HIDDEN_BOOL = "`hidden` must be true or false, got {0!r}."
ERR_COLUMN_REQUIRED = "`column` must be a non-empty column name, got {0!r}."
ERR_SPLIT_VALUES = '`values` must map each split column to a list of values or to "all".'

_MAIN_ROOM_CHOICES = ("keep", "this")
_MAX_DAYS = 365


def _check_email(email: str) -> None:
    """Raise when *email* is empty or not a string."""
    if not isinstance(email, str) or not email.strip():
        raise MammothValidationError(ERR_EMAIL_REQUIRED.format(email))


class AskPeopleAPI:
    """Ask topics, people in rooms, grants and the room data map.

    Access via ``client.ask_people``. The API calls an Ask room a preset; here every
    argument is named ``room_id`` and is sent as ``preset_id`` where the API wants that.
    """

    def __init__(self, client: MammothClient) -> None:
        self._client = client

    # ------------------------------------------------------------------
    # Grants
    # ------------------------------------------------------------------

    async def grant_previous(self, email: str) -> dict[str, Any]:
        """Read what a person held before their access ended.

        Use it to start the Give access form from the old grant when inviting them again.

        Args:
            email: Email address of the person.

        Returns:
            Dict with ``items`` (the files they covered), ``level``, ``can_download`` and
            ``ended_at`` of their latest ended grant. When the person holds a grant now or
            never held one the server answers null, and this returns
            ``{"status_code": 200, "response": None}``.

        Raises:
            MammothValidationError: If *email* is empty.
        """
        _check_email(email)
        return await self._client._request_json(
            "GET", "/agents/access/grants/previous", params={"email": email}
        )

    async def grant_welcome_draft(self, items: list[dict[str, Any]]) -> dict[str, Any]:
        """Draft what an invited person sees first. Managers only.

        The agent writes a note, three starter questions and a digest for the files named,
        for the giver to edit before inviting. Nothing is saved.

        Args:
            items: What the person will cover (at least one), each ``{"project_id": 1}`` for
                the whole project, or with ``file_ids`` or ``folder_ids`` to narrow it.

        Returns:
            The draft: the note, the starter questions and the digest.

        Raises:
            MammothValidationError: If *items* is empty.
        """
        if not items:
            raise MammothValidationError(ERR_ITEMS_REQUIRED)
        return await self._client._request_json(
            "POST", "/agents/access/grants/welcome-draft", json={"items": items}
        )

    async def grant_reset_to_preset(self, grant_id: int) -> dict[str, Any]:
        """Give a person their room's preset again. Workspace owners only.

        Their access follows the room again, and its page, Explore and canvases are copied
        in again (on their first visit when they have not joined).

        Args:
            grant_id: ID of the grant (from ``AgentsAPI.access_grants_list``).

        Returns:
            Empty dict (the server answers 204).
        """
        return await self._client._request_json(
            "POST", f"/agents/access/grants/{int(grant_id)}/reset-to-preset"
        )

    async def grant_room_move(self, grant_id: int, room_id: int) -> dict[str, Any]:
        """Move a person to another room. Workspace owners only.

        Their access follows the new room, and its page, Explore and canvases are copied in
        again (on their first visit when they have not joined).

        Args:
            grant_id: ID of the grant (from ``AgentsAPI.access_grants_list``).
            room_id: ID of the room to move them to (sent as ``preset_id``). The server
                answers 404 for a room of another workspace or a deleted one.

        Returns:
            Empty dict (the server answers 204).
        """
        return await self._client._request_json(
            "PUT",
            f"/agents/access/grants/{int(grant_id)}/room",
            json={"preset_id": int(room_id)},
        )

    async def grant_room_remove(self, grant_id: int, room_id: int) -> dict[str, Any]:
        """Take a person out of one room. Workspace owners only.

        They keep their other rooms' data. Their access ends when it was their only room.

        Args:
            grant_id: ID of the grant (from ``AgentsAPI.access_grants_list``).
            room_id: ID of the room to take them out of. The server answers 404 for a room
                they are not in.

        Returns:
            Empty dict (the server answers 204).
        """
        return await self._client._request_json(
            "DELETE",
            f"/agents/access/grants/{int(grant_id)}/room",
            params={"room_id": int(room_id)},
        )

    async def grant_send_invite(self, grant_id: int) -> dict[str, Any]:
        """Send a held invite now, before the person's first visit is ready.

        Args:
            grant_id: ID of the grant (from ``AgentsAPI.access_grants_list``).

        Returns:
            Dict with the invite's ``state``, ``invite_id``, ``due_at`` and ``sent_at``.
            When there is no invite to send the server answers null, and this returns
            ``{"status_code": 200, "response": None}``.
        """
        return await self._client._request_json(
            "POST", f"/agents/access/grants/{int(grant_id)}/send-invite"
        )

    async def invite_preview(
        self,
        email: str,
        items: list[dict[str, Any]] | None = None,
        room_id: int | None = None,
        name: str | None = None,
        note: str | None = None,
        main_room: str | None = None,
        join_digest: dict[str, Any] | None = None,
        split: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Show one person's invite email as it would be sent. Nothing is sent or saved.

        Only for someone who may give the room's data. The preview never names who invites.

        Args:
            email: Address of the person (3 to 320 characters).
            items: What they would cover, each ``{"project_id": 1}`` with optional
                ``file_ids`` and ``folder_ids`` (up to 200).
            room_id: Preview the invite into this room (sent as ``preset_id``).
            name: The person's name (up to 80 characters).
            note: A note to put in the email (up to 600 characters).
            main_room: ``"keep"`` or ``"this"``: whether this room becomes the one that
                answers their emails.
            join_digest: Their digest on joining: ``{"schedule", "day", "hour", "timezone",
                "channels", "invited_by"}``, all optional.
            split: Their split values, each column mapped to a list of values or ``"all"``.

        Returns:
            Dict with the email's sender name and address, ``to``, subject and html.

        Raises:
            MammothValidationError: If *email* is empty or *main_room* is not ``"keep"``
                or ``"this"``.
        """
        _check_email(email)
        if main_room is not None and main_room not in _MAIN_ROOM_CHOICES:
            raise MammothValidationError(ERR_MAIN_ROOM_INVALID.format(main_room))
        body: dict[str, Any] = {"email": email}
        fields = {
            "items": items,
            "preset_id": room_id,
            "name": name,
            "note": note,
            "main_room": main_room,
            "join_digest": join_digest,
            "split": split,
        }
        body.update({key: value for key, value in fields.items() if value is not None})
        return await self._client._request_json("POST", "/agents/access/invite-preview", json=body)

    async def main_room_get(self, room_id: int, email: str) -> dict[str, Any]:
        """Ask whether to choose which room answers someone's emails.

        Call it after a person is given *room_id* as a second room.

        Args:
            room_id: ID of the room they were just given.
            email: Email address of the person.

        Returns:
            Dict with the person's ``name``, ``room_id`` and ``room_name`` of the main room
            they have now. The server answers null when there is nothing to ask (one room,
            it is already *room_id*, or the caller is neither them nor a workspace owner),
            and this returns ``{"status_code": 200, "response": None}``.

        Raises:
            MammothValidationError: If *email* is empty.
        """
        _check_email(email)
        return await self._client._request_json(
            "GET",
            "/agents/access/main-room",
            params={"email": email, "room_id": int(room_id)},
        )

    async def main_room_pick(self, room_id: int, email: str) -> dict[str, Any]:
        """Choose which room answers someone's emails.

        For the person themselves or a workspace owner. The server answers 400 unless the
        person is in the room.

        Args:
            room_id: ID of the room to make the main room.
            email: Email address of the person.

        Returns:
            Dict with ``chosen``, ``id``, ``name`` and ``rooms``.

        Raises:
            MammothValidationError: If *email* is empty.
        """
        _check_email(email)
        return await self._client._request_json(
            "PUT",
            "/agents/access/main-room",
            json={"email": email, "room_id": int(room_id)},
        )

    async def file_reach(self, file_id: int) -> dict[str, Any]:
        """Show who outside asks about a file's project, by folder, and who sees the file.

        Managers only.

        Args:
            file_id: ID of the file.

        Returns:
            Dict with ``file_id``, ``file_name``, ``project_name``, ``folders``, ``outside``,
            ``reached`` and ``prompt``. When nobody outside asks about the project the
            server answers null, and this returns ``{"status_code": 200, "response": None}``.
        """
        return await self._client._request_json("GET", f"/agents/access/files/{int(file_id)}/reach")

    # ------------------------------------------------------------------
    # Room data map
    # ------------------------------------------------------------------

    async def room_map(self) -> dict[str, Any]:
        """Read the tables Room data lists, with their sources and prep.

        Each table comes with the connectors or uploads it draws from and a prep box that
        says in plain words what was done between them. The words are those the AI wrote
        when the room's tables were confirmed, or code-written ones; no model is called.

        Returns:
            The room map: tables, their sources and the prep boxes.
        """
        return await self._client._request_json("GET", "/agents/access/room-map")

    # ------------------------------------------------------------------
    # Rooms (member-facing)
    # ------------------------------------------------------------------

    async def room_engagement(self, room_id: int, days: int | None = None) -> dict[str, Any]:
        """Show who asked what in one room. Workspace managers only.

        Members are named.

        Args:
            room_id: ID of the room.
            days: How many days back to look, 1 to 365 (server default 30).

        Returns:
            The room's engagement: who asked what.

        Raises:
            MammothValidationError: If *days* is not a whole number from 1 to 365.
        """
        params: dict[str, Any] = {}
        if days is not None:
            if isinstance(days, bool) or not isinstance(days, int) or not 1 <= days <= _MAX_DAYS:
                raise MammothValidationError(ERR_DAYS_RANGE.format(days))
            params["days"] = days
        return await self._client._request_json(
            "GET", f"/agents/access/rooms/{int(room_id)}/engagement", params=params
        )

    async def room_dashboards(self, room_id: int) -> list[dict[str, Any]]:
        """List a room's dashboards, for a person in the room.

        Args:
            room_id: ID of the room.

        Returns:
            One dict per dashboard. ``ready`` false means it reads a table the room does
            not use and is being updated.
        """
        return await self._client._request_list(
            "GET", f"/agents/access/rooms/{int(room_id)}/dashboards"
        )

    async def room_dashboard_hidden(
        self, room_id: int, dashboard_id: int, hidden: bool
    ) -> list[dict[str, Any]]:
        """Hide a room's dashboard from your own Dashboards list, or show it again.

        It changes the caller's list only: the dashboard stays in the room and everyone
        else still sees it.

        Args:
            room_id: ID of the room.
            dashboard_id: ID of the dashboard.
            hidden: True to hide it, False to show it.

        Returns:
            The room's dashboards, as :meth:`room_dashboards` does.

        Raises:
            MammothValidationError: If *hidden* is not a boolean.
        """
        if not isinstance(hidden, bool):
            raise MammothValidationError(ERR_HIDDEN_BOOL.format(hidden))
        return await self._client._request_list(
            "PUT",
            f"/agents/access/rooms/{int(room_id)}/dashboards/{int(dashboard_id)}/hidden",
            json={"hidden": hidden},
        )

    async def room_invite_ask(
        self,
        room_id: int,
        email: str,
        note: str | None = None,
        reason: str | None = None,
    ) -> dict[str, Any]:
        """Ask to add a colleague to a room.

        The result is ``added`` when the room lets its builder's email domain in and the
        email is on it (the person is invited as an owner's invite does). Otherwise it is
        ``waiting`` for the builder, who is emailed.

        Args:
            room_id: ID of the room.
            email: Email address of the colleague.
            note: A note for the colleague (up to 400 characters).
            reason: Why they should be added (up to 1000 characters).

        Returns:
            Dict with ``invite`` and ``status`` (``added`` or ``waiting``).

        Raises:
            MammothValidationError: If *email* is empty.
            MammothAPIError: 409 ``ROOMINV001`` (already in the room), ``ROOMINV002``
                (already waiting) or ``ROOMINV003`` (invites off); 400 ``ROOMINV004``
                (bad email).
        """
        _check_email(email)
        body: dict[str, Any] = {"email": email}
        if note is not None:
            body["note"] = note
        if reason is not None:
            body["reason"] = reason
        return await self._client._request_json(
            "POST", f"/agents/access/rooms/{int(room_id)}/invites", json=body
        )

    async def room_invite_cancel(self, room_id: int, invite_id: int) -> dict[str, Any]:
        """Take back your own waiting ask to add someone.

        Args:
            room_id: ID of the room.
            invite_id: ID of the ask (from :meth:`room_people`, under ``mine``).

        Returns:
            Empty dict (the server answers 204).

        Raises:
            MammothAPIError: 409 ``ROOMINV005`` once the builder has answered it.
        """
        return await self._client._request_json(
            "DELETE", f"/agents/access/rooms/{int(room_id)}/invites/{int(invite_id)}"
        )

    async def room_people(self, room_id: int) -> dict[str, Any]:
        """List who is in a room (names only), how it takes invites, and your asks.

        For anyone in the room. The server answers 403 for anyone not in it.

        Args:
            room_id: ID of the room.

        Returns:
            Dict with ``people`` (names only, the builder first) and ``mine`` (the caller's
            own asks to add someone in the last 30 days, newest first), plus how the room
            takes invites.
        """
        return await self._client._request_json(
            "GET", f"/agents/access/rooms/{int(room_id)}/people"
        )

    async def room_split_get(self, room_id: int) -> dict[str, Any]:
        """Read the columns a room's topics split rows by, and each person's values.

        Args:
            room_id: ID of the room.

        Returns:
            The room's split columns and each person's values.
        """
        return await self._client._request_json("GET", f"/agents/access/rooms/{int(room_id)}/split")

    async def room_split_set(
        self, room_id: int, email: str, values: dict[str, Any]
    ) -> dict[str, Any]:
        """Set the values a person in a split room sees.

        Args:
            room_id: ID of the room.
            email: Email address of the person.
            values: Each split column mapped to the list of values they may see, or to
                ``"all"``.

        Returns:
            Dict with the person's ``email``, ``values`` and ``missing``.

        Raises:
            MammothValidationError: If *email* is empty or *values* is not a dict.
        """
        _check_email(email)
        if not isinstance(values, dict):
            raise MammothValidationError(ERR_SPLIT_VALUES)
        return await self._client._request_json(
            "PUT",
            f"/agents/access/rooms/{int(room_id)}/split",
            json={"email": email, "values": values},
        )

    async def room_split_values(self, room_id: int, column: str) -> list[str]:
        """List every value of a split column in the room's tables, to pick from.

        Args:
            room_id: ID of the room.
            column: Name of the split column.

        Returns:
            The column's values, as strings.

        Raises:
            MammothValidationError: If *column* is empty.
        """
        if not isinstance(column, str) or not column.strip():
            raise MammothValidationError(ERR_COLUMN_REQUIRED.format(column))
        return await self._client._request_strings(
            "GET",
            f"/agents/access/rooms/{int(room_id)}/split/values",
            params={"column": column},
        )

    # ------------------------------------------------------------------
    # Topics
    # ------------------------------------------------------------------

    async def topic_draft(self, file_ids: list[int]) -> dict[str, Any]:
        """Have the AI draft a name and a sentence for a topic of these tables.

        Nothing is saved: pass the result to ``AgentsAPI.topic_create``.

        Args:
            file_ids: IDs of the tables (dataset files), 1 to 500.

        Returns:
            Dict with ``name`` and ``description``.

        Raises:
            MammothValidationError: If *file_ids* is empty.
        """
        if not file_ids:
            raise MammothValidationError(ERR_FILE_IDS_REQUIRED)
        return await self._client._request_json(
            "POST",
            "/agents/access/topics/draft",
            json={"file_ids": [int(i) for i in file_ids]},
        )

    async def topic_board_choices(self, topic_id: int) -> list[dict[str, Any]]:
        """List the dashboards that can go in a topic.

        Args:
            topic_id: ID of the topic.

        Returns:
            One dict per dashboard that can be added with ``AgentsAPI.topic_add_board``.
        """
        return await self._client._request_list(
            "GET", f"/agents/access/topics/{int(topic_id)}/dashboards/choices"
        )

    async def topic_history(self, topic_id: int) -> dict[str, Any]:
        """Show what changed in a topic's tables, newest first. Workspace owners only.

        Args:
            topic_id: ID of the topic.

        Returns:
            The topic's change history.
        """
        return await self._client._request_json(
            "GET", f"/agents/access/topics/{int(topic_id)}/history"
        )

    async def topic_map(self, topic_id: int) -> dict[str, Any]:
        """Read the Room data map of a topic's tables. Workspace owners only.

        Each table comes with its sources and a prep box in plain words. No model is called.

        Args:
            topic_id: ID of the topic.

        Returns:
            The map, as :meth:`room_map` returns it.
        """
        return await self._client._request_json("GET", f"/agents/access/topics/{int(topic_id)}/map")

    async def topic_split(self, topic_id: int) -> dict[str, Any]:
        """Read a topic's split column and the columns its tables could split by.

        Args:
            topic_id: ID of the topic.

        Returns:
            The current split column and the columns it could change to.
        """
        return await self._client._request_json(
            "GET", f"/agents/access/topics/{int(topic_id)}/split"
        )
