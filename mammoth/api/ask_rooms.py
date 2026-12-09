"""Ask rooms (the API calls a room a preset), for owners and builders."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any
from urllib.parse import quote

from mammoth.exceptions import MammothValidationError

if TYPE_CHECKING:
    from mammoth.client import MammothClient

ERR_NOTHING_TO_CHANGE = "Give at least one {0} field to change."
ERR_ROOM_NAME = "`name` must be a non-empty room name."
ERR_ITEMS_REQUIRED = "`items` must list at least one project."
ERR_BLOCK_REQUIRED = "`block` must be a Today block, e.g. {'about': '...', 'shape': 'words'}."
ERR_ALERT_WHEN = "`when` must be a non-empty string (the alert in words)."
ERR_ALERT_BODY = "`alert` must be an object with `when` and `condition`."
ERR_ALERT_ID = "`alert_id` must be a non-empty string, got {0!r}."
ERR_RULE_ID = "`rule_id` must be a non-empty string, got {0!r}."
ERR_RULES_LIST = "`rules` must be a list of rule texts (strings); an empty list clears them."
ERR_USER_IDS = "`user_ids` must list at least one user id."
ERR_DASHBOARD_IDS = "`dashboard_ids` must be a list of dashboard ids."
ERR_TOPIC_IDS = "`topic_ids` must be a list of topic ids."
ERR_QUESTIONS = "`questions` must be a list of question texts (strings)."
ERR_QUESTION_TEXT = "`question` must be a non-empty string."
ERR_ENUM = "`{0}` must be one of {1}, got {2!r}."

VALID_ANSWER_STYLES = frozenset({"words", "balanced", "charts"})
VALID_INVITE_MODES = frozenset({"ask", "domain", "off"})
VALID_RULE_TARGETS = frozenset({"every", "room"})
VALID_MENU_ITEMS = frozenset({"today", "chats", "explore", "dashboards", "snippets"})
#: What ``room_agent_settings_set`` carries over from the settings it reads (the server saves
#: the whole object, so a field left out would fall back to its default).
_AGENT_SETTINGS_FIELDS = ("alerts", "answer_style", "members_ask_by_email", "update", "who_for")


def _enum_error(name: str, allowed: frozenset[str], value: Any) -> MammothValidationError:
    """Build the error for a value outside an enum the spec lists."""
    return MammothValidationError(ERR_ENUM.format(name, sorted(allowed), value))


def _given(**fields: Any) -> dict[str, Any]:
    """Keep only the fields that are not ``None``."""
    return {key: value for key, value in fields.items() if value is not None}


class AskRoomsAPI:
    """Ask rooms (the API calls a room a preset), for owners and builders.

    Room setup, dashboards, menus, rules, alerts, invites and tests. Unless a method says
    otherwise, only workspace owners may call it. ``room_id`` is the room's id (the
    server's ``preset_id``).

    Access via ``client.ask_rooms``::

        menu = await client.ask_rooms.room_menu_get(room_id)
        await client.ask_rooms.room_dashboard_add(room_id, dashboard_id, add_tables=True)
    """

    def __init__(self, client: MammothClient) -> None:
        self._client = client

    # ------------------------------------------------------------------
    # Setting a room up: data, discovery, split, duplicate, avatar, topics.
    # ------------------------------------------------------------------

    async def room_files(self, items: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """List the files a room's data reaches. Workspace owners only.

        Args:
            items: The room's data, each ``{"project_id": 1}`` for a whole project or
                with ``file_ids`` / ``folder_ids`` to narrow it (at least one).

        Returns:
            One dict per file: ``file_id``, ``name``, ``project_id``, ``project_name``,
            ``reads`` and its ``views``.

        Raises:
            MammothValidationError: If *items* is empty.
        """
        if not items:
            raise MammothValidationError(ERR_ITEMS_REQUIRED)
        return await self._client._request_list(
            "POST", "/agents/access/presets/files", json={"items": items}
        )

    async def room_file_columns(
        self, items: list[dict[str, Any]], file_id: int, view_id: int | None = None
    ) -> list[str]:
        """List a file's columns, for a room's Columns picker. Workspace owners only.

        The columns are read through *view_id* when people given the room may read it, else
        through the file's first view. The server answers 404 for a file the room's data
        does not reach.

        Args:
            items: The room's data (same shape as :meth:`room_files`; at least one).
            file_id: ID of the file.
            view_id: View to read the columns through.

        Returns:
            The column names, as strings.

        Raises:
            MammothValidationError: If *items* is empty.
        """
        if not items:
            raise MammothValidationError(ERR_ITEMS_REQUIRED)
        body = {"items": items, "file_id": file_id, **_given(view_id=view_id)}
        return await self._client._request_strings(
            "POST", "/agents/access/presets/file-columns", json=body
        )

    async def room_suggestions(
        self,
        items: list[dict[str, Any]],
        name: str | None = None,
        about: str | None = None,
        starters: list[str] | None = None,
        boards: list[str] | None = None,
    ) -> dict[str, Any]:
        """Get the Today page the agent suggests for a room's data, once worked out.

        A worker task works it out: while it runs the answer is not ``ready``, so ask
        again in a few seconds. Nothing is saved. Workspace owners only.

        Args:
            items: The room's data (same shape as :meth:`room_files`; at least one).
            name: The room's name, to steer the suggestion (up to 80 characters).
            about: Who the room is for, in the owner's words (up to 600 characters).
            starters: The room's starting questions.
            boards: What the room's dashboards track.

        Returns:
            Dict with ``blocks`` (suggested Today blocks) and whether it is ``ready``.

        Raises:
            MammothValidationError: If *items* is empty.
        """
        if not items:
            raise MammothValidationError(ERR_ITEMS_REQUIRED)
        body = {
            "items": items,
            **_given(name=name, about=about, starters=starters, boards=boards),
        }
        return await self._client._request_json(
            "POST", "/agents/access/presets/suggestions", json=body
        )

    async def room_block(
        self,
        items: list[dict[str, Any]],
        block: dict[str, Any],
        can_download: bool | None = None,
        room_id: int | None = None,
    ) -> dict[str, Any]:
        """Answer one Today block from a room's data, by a worker task. Owners only.

        The answer's ``state`` is ``writing`` while the worker task runs: ask again in a few
        seconds. Nothing is saved.

        Args:
            items: The room's data (same shape as :meth:`room_files`).
            block: The block, ``{"about": "...", "shape": "words"}`` (``shape`` is one of
                ``words``, ``chart``, ``table``, ``list``; ``about`` is 1 to 300 characters).
            can_download: The room's download setting, so the answer is what a person in
                the room would see.
            room_id: The room being edited, so its house rules shape the answer.

        Returns:
            The block with its ``state`` and, once answered, its ``answer``.

        Raises:
            MammothValidationError: If *items* is empty or *block* is not a dict.
        """
        if not items:
            raise MammothValidationError(ERR_ITEMS_REQUIRED)
        if not isinstance(block, dict) or not block:
            raise MammothValidationError(ERR_BLOCK_REQUIRED)
        body = {"items": items, "block": block, **_given(can_download=can_download)}
        if room_id is not None:
            body["room_id"] = room_id
        return await self._client._request_json("POST", "/agents/access/presets/block", json=body)

    async def room_discovery_get(self, room_id: int) -> dict[str, Any]:
        """Read which of a room's tables Ask reads. Workspace owners only.

        The tables are sorted by lineage: tables Ask reads, tables inside them, lookups,
        tables set aside and coverage checks that failed. While a worker task sorts them
        the answer says ``working``: ask again in a few seconds.

        Args:
            room_id: ID of the room.

        Returns:
            Dict with ``checks_failed``, ``inside`` and the other groups of tables.
        """
        return await self._client._request_json(
            "GET", f"/agents/access/presets/{int(room_id)}/discovery"
        )

    async def room_read_too_set(self, room_id: int, file_id: int, read: bool) -> dict[str, Any]:
        """Have Ask read a set-aside table of a room too, or take it back. Owners only.

        Only a table the room's discovery set aside can be picked. Everyone given the room
        reads it as a key table.

        Args:
            room_id: ID of the room.
            file_id: ID of the table (file).
            read: True to read it too, False to take it back.

        Returns:
            The room's discovery after the change, as in :meth:`room_discovery_get`.
        """
        return await self._client._request_json(
            "PUT",
            f"/agents/access/presets/{int(room_id)}/read-too",
            json={"file_id": file_id, "read": bool(read)},
        )

    async def room_split_folders(self) -> list[dict[str, Any]]:
        """List the folders a One per value step writes into. Workspace owners only.

        Returns:
            One dict per folder: ``folder_id``, ``folder_name``, ``project_id``,
            ``column_name`` and its ``values``.
        """
        return await self._client._request_list("GET", "/agents/access/preset-sets/split-folders")

    async def room_split(self, room_id: int, folder_id: int) -> dict[str, Any]:
        """Make a room one room per value of a column. Workspace owners only.

        Each value gets a member room reading the room's other data plus its own folder.
        A room that people follow cannot be split.

        Args:
            room_id: ID of the room to split.
            folder_id: ID of the folder the values' folders are written into (see
                :meth:`room_split_folders`).

        Returns:
            The room, as set up after the split.
        """
        return await self._client._request_json(
            "POST", f"/agents/access/presets/{int(room_id)}/split", json={"folder_id": folder_id}
        )

    async def room_keep_value(self, room_id: int) -> dict[str, Any]:
        """Keep a split room's value that has left its column. Workspace owners only.

        Use it on a member room of a split (a set) whose value is no longer in the column.

        Args:
            room_id: ID of the member room.

        Returns:
            The room.
        """
        return await self._client._request_json(
            "POST", f"/agents/access/presets/{int(room_id)}/keep"
        )

    async def room_duplicate(
        self, room_id: int, name: str, bring: dict[str, bool] | None = None
    ) -> dict[str, Any]:
        """Copy a room under a new name. Workspace owners only.

        The copy is a draft with the room's data, limits and its own canvases. Its
        dashboards are the same boards. Nobody follows it and no row scope comes over.

        Args:
            room_id: ID of the room to copy.
            name: Name of the copy (1 to 80 characters).
            bring: Which parts to bring, each a bool: ``tables``, ``today``, ``dashboards``,
                ``rules``, ``alerts_email``, ``menu``. All are brought by default.

        Returns:
            The new room.

        Raises:
            MammothValidationError: If *name* is empty.
        """
        if not isinstance(name, str) or not name.strip():
            raise MammothValidationError(ERR_ROOM_NAME)
        body = {"name": name, **_given(bring=bring)}
        return await self._client._request_json(
            "POST", f"/agents/access/presets/{int(room_id)}/duplicate", json=body
        )

    async def room_avatar_set(
        self, room_id: int, avatar: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        """Pick a room's avatar, or make it a new one. Workspace owners only.

        Args:
            room_id: ID of the room.
            avatar: ``{"seed": "...", "hue": 0}`` (hue 0 to 11). Leave unset to give the
                room a new avatar on the hue the workspace uses least.

        Returns:
            The room's avatar, ``{"seed": ..., "hue": ...}``.
        """
        return await self._client._request_json(
            "PUT", f"/agents/access/presets/{int(room_id)}/avatar", json=_given(avatar=avatar)
        )

    async def room_topics_set(self, room_id: int, topic_ids: list[int]) -> dict[str, Any]:
        """Give a room just made its topics (New room, step 1). Workspace owners only.

        Args:
            room_id: ID of the room.
            topic_ids: IDs of the topics (see ``AgentsAPI.topic_list``).

        Returns:
            Dict with ``room_id``, ``topic_backed`` and the room's ``topics``.

        Raises:
            MammothValidationError: If *topic_ids* is not a list.
        """
        if not isinstance(topic_ids, list):
            raise MammothValidationError(ERR_TOPIC_IDS)
        return await self._client._request_json(
            "PUT", f"/agents/access/presets/{int(room_id)}/topics", json={"topic_ids": topic_ids}
        )

    async def room_map(self, room_id: int) -> dict[str, Any]:
        """Get the Room data map of the tables a room uses. Workspace owners only.

        It shows each table with its sources and a prep box saying in plain words what was
        done between them. No model is called.

        Args:
            room_id: ID of the room.

        Returns:
            Dict with ``sources`` and ``preps``.
        """
        return await self._client._request_json("GET", f"/agents/access/presets/{int(room_id)}/map")

    # ------------------------------------------------------------------
    # Followers: copies, reset, join and leave.
    # ------------------------------------------------------------------

    async def room_copies_get(self, room_id: int) -> dict[str, Any]:
        """Read who a change to a room's page or Explore reaches. Workspace owners only.

        Args:
            room_id: ID of the room.

        Returns:
            Dict with ``people`` (following the room), ``own_today`` and ``own_explore``
            (who changed their own) and ``behind``.
        """
        return await self._client._request_json(
            "GET", f"/agents/access/presets/{int(room_id)}/copies"
        )

    async def room_copies_update(self, room_id: int) -> dict[str, Any]:
        """Give people following a room its page and Explore as they are now. Owners only.

        Everyone following the room gets its page and Explore as they are now, except where
        they changed their own. Canvases stay as copied.

        Args:
            room_id: ID of the room.

        Returns:
            Dict with ``updated``, how many people were updated.
        """
        return await self._client._request_json(
            "POST", f"/agents/access/presets/{int(room_id)}/copies"
        )

    async def room_reset_mine(self) -> dict[str, Any]:
        """Reset the caller's Ask to the room they were given. Any member may call it.

        The caller's page, Explore and canvases go back to the room as it is now. Chats
        stay.

        Returns:
            An empty dict (the server answers 204).
        """
        return await self._client._request_json("POST", "/agents/access/preset/reset")

    async def room_join(self, room_id: int) -> dict[str, Any]:
        """Join a room you can edit. Builders only.

        From then on the room's updates and alerts reach the caller and their questions
        count. Joining twice is joining once. The server answers 403 for a guest and 404
        for a room the caller cannot edit, a draft, or one that is gone.

        Args:
            room_id: ID of the room.

        Returns:
            An empty dict (the server answers 204).
        """
        return await self._client._request_json(
            "POST", f"/agents/access/presets/{int(room_id)}/join"
        )

    async def room_leave(self, room_id: int) -> dict[str, Any]:
        """Leave a room you joined. Builders only.

        The server answers 204 also when the caller was not in the room.

        Args:
            room_id: ID of the room.

        Returns:
            An empty dict (the server answers 204).
        """
        return await self._client._request_json(
            "DELETE", f"/agents/access/presets/{int(room_id)}/join"
        )

    # ------------------------------------------------------------------
    # Room tables: use or stop, confirm, history.
    # ------------------------------------------------------------------

    async def room_table_change(
        self,
        room_id: int,
        file_id: int,
        use: bool,
        asked: str | None = None,
        drop_boards: bool | None = None,
    ) -> dict[str, Any]:
        """Use a table of a room's data too, or stop using it. Workspace owners only.

        The change is a draft until the room is confirmed; once it is, everyone in the
        room is given the change now.

        Args:
            room_id: ID of the room.
            file_id: ID of the table (file).
            use: True to use the table, False to stop.
            asked: The question the change is made for, kept in the room's history.
            drop_boards: When stopping a table, also take out the dashboards that read it.

        Returns:
            The room's tables, with ``confirmed_at`` and ``confirmed_by``.
        """
        body = {
            "file_id": file_id,
            "use": bool(use),
            **_given(asked=asked, drop_boards=drop_boards),
        }
        return await self._client._request_json(
            "PUT", f"/agents/access/presets/{int(room_id)}/tables", json=body
        )

    async def room_table_confirm(self, room_id: int) -> dict[str, Any]:
        """Confirm a room's tables and put it in Ask. Workspace owners only.

        Everyone in the room is given only these tables, and the room's Today page is
        prepared from them.

        Args:
            room_id: ID of the room.

        Returns:
            The room's tables, as in :meth:`room_table_change`.
        """
        return await self._client._request_json(
            "POST", f"/agents/access/presets/{int(room_id)}/tables/confirm"
        )

    async def room_table_history(self, room_id: int) -> dict[str, Any]:
        """Read what changed in a room's data, newest first. Workspace owners only.

        Each table used or stopped is listed with who did it (a person, or the AI on its
        own), and each confirm, with the question a change was made for and whether it has
        been answered since.

        Args:
            room_id: ID of the room.

        Returns:
            Dict with ``changes``.
        """
        return await self._client._request_json(
            "GET", f"/agents/access/presets/{int(room_id)}/tables/history"
        )

    async def room_today_pick(self, room_id: int) -> dict[str, Any]:
        """Let the agent pick a room's Today blocks. The room's owner or builder only.

        The agent picks three to five blocks from the room's confirmed tables, saves them as
        the room's own and prepares them for everyone in it. The room comes back at once;
        while the agent picks, it reads ``page_state: updating`` with its old blocks. The
        server answers 409 when the room's tables are not confirmed.

        Args:
            room_id: ID of the room.

        Returns:
            The room.
        """
        return await self._client._request_json(
            "POST", f"/agents/access/presets/{int(room_id)}/today/pick"
        )

    # ------------------------------------------------------------------
    # Room tests.
    # ------------------------------------------------------------------

    async def room_test_add_table(self, room_id: int, file_id: int) -> dict[str, Any]:
        """Add the table a room test offered, and test again. Workspace owners only.

        The file joins the room's data where it is. The room is asked its questions again in
        a worker task (the server answers 202); read the new result later with
        ``AgentsAPI.room_test``.

        Args:
            room_id: ID of the room.
            file_id: ID of the table (file) the test offered.

        Returns:
            The test as it stands until the new run ends. The server may answer with no
            test (JSON ``null``); then this is ``{"status_code": 202, "response": None}``.
        """
        return await self._client._request_json(
            "POST", f"/agents/access/presets/{int(room_id)}/test/add", json={"file_id": file_id}
        )

    async def room_test_questions_set(self, room_id: int, questions: list[str]) -> dict[str, Any]:
        """Change the questions a room's test asks. Workspace owners only.

        Questions it still asks keep their last result. All are asked again in a worker
        task. The server answers 409 when the room was never tested.

        Args:
            room_id: ID of the room.
            questions: The questions, as texts.

        Returns:
            The test as it stands until the new run ends.

        Raises:
            MammothValidationError: If *questions* is not a list of strings.
        """
        if not isinstance(questions, list) or not all(isinstance(q, str) for q in questions):
            raise MammothValidationError(ERR_QUESTIONS)
        return await self._client._request_json(
            "PUT",
            f"/agents/access/presets/{int(room_id)}/test/questions",
            json={"questions": questions},
        )

    async def room_test_use_table(
        self, room_id: int, file_id: int, question: str
    ) -> dict[str, Any]:
        """Tell a room to use one of its own tables for a question its test missed. Owners only.

        From then on every read of the room's files says the table is for that question. The
        room is asked its questions again in a worker task.

        Args:
            room_id: ID of the room.
            file_id: ID of the table (file) to use.
            question: The question the table answers (1 to 2000 characters).

        Returns:
            The test as it stands until the new run ends. The server may answer with no
            test (JSON ``null``); then this is ``{"status_code": 202, "response": None}``.

        Raises:
            MammothValidationError: If *question* is empty.
        """
        if not isinstance(question, str) or not question.strip():
            raise MammothValidationError(ERR_QUESTION_TEXT)
        return await self._client._request_json(
            "POST",
            f"/agents/access/presets/{int(room_id)}/test/use",
            json={"file_id": file_id, "question": question},
        )

    # ------------------------------------------------------------------
    # Dashboards in a room.
    # ------------------------------------------------------------------

    async def room_dashboard_candidates(self, room_id: int) -> list[dict[str, Any]]:
        """List dashboards that could go in a room. Workspace owners only.

        Each says what adding it takes: ``ready``, ``adds`` (tables of the room's data it
        brings in), or why it cannot (``outside``, ``other_view``).

        Args:
            room_id: ID of the room.

        Returns:
            One dict per dashboard: ``id``, ``title``, ``state``, ``needs``, ``can_publish``,
            ``in_room_projects`` and ``published`` (an unpublished one goes in once published).
        """
        return await self._client._request_list(
            "GET", f"/agents/access/presets/{int(room_id)}/dashboards/candidates"
        )

    async def room_dashboard_add(
        self, room_id: int, dashboard_id: int, add_tables: bool | None = None
    ) -> list[dict[str, Any]]:
        """Put a published dashboard in a room. Workspace owners only.

        The server refuses, naming the tables, when the dashboard reads tables of the room's
        data that the room does not use, unless *add_tables* is true.

        Args:
            room_id: ID of the room.
            dashboard_id: ID of the dashboard.
            add_tables: Bring in the tables the dashboard needs.

        Returns:
            The room's dashboards after the change, as in :meth:`room_dashboard_candidates`.
        """
        body = {"dashboard_id": dashboard_id, **_given(add_tables=add_tables)}
        return await self._client._request_list(
            "PUT", f"/agents/access/presets/{int(room_id)}/dashboards", json=body
        )

    async def room_dashboard_order(
        self, room_id: int, dashboard_ids: list[int]
    ) -> list[dict[str, Any]]:
        """Order a room's dashboards. Workspace owners only.

        Args:
            room_id: ID of the room.
            dashboard_ids: The room's dashboard IDs, in the order to show them.

        Returns:
            The room's dashboards, in the new order.

        Raises:
            MammothValidationError: If *dashboard_ids* is not a list.
        """
        if not isinstance(dashboard_ids, list):
            raise MammothValidationError(ERR_DASHBOARD_IDS)
        return await self._client._request_list(
            "PUT",
            f"/agents/access/presets/{int(room_id)}/dashboards/order",
            json={"dashboard_ids": dashboard_ids},
        )

    async def room_dashboard_remove(self, room_id: int, dashboard_id: int) -> list[dict[str, Any]]:
        """Take a dashboard out of a room. Workspace owners only.

        The tables it brought in stay.

        Args:
            room_id: ID of the room.
            dashboard_id: ID of the dashboard.

        Returns:
            The room's dashboards after the change.
        """
        return await self._client._request_list(
            "DELETE", f"/agents/access/presets/{int(room_id)}/dashboards/{int(dashboard_id)}"
        )

    async def room_dashboards_to_check(self) -> list[dict[str, Any]]:
        """List rooms' dashboards that their people cannot open. Workspace owners only.

        Each reads a table its room does not use: add the tables, or take the dashboard out
        of the room.

        Returns:
            One dict per case: ``board``, ``room_id``, ``room_name`` and ``published_by``.
        """
        return await self._client._request_list("GET", "/agents/access/presets/dashboards/to-check")

    async def room_dashboard_rooms(
        self, dashboard_id: int, draft: bool | None = None
    ) -> list[dict[str, Any]]:
        """List the rooms a dashboard is in or could go in. Workspace owners only.

        For the dashboard's Share dialog. ``holds`` marks a room that has the dashboard;
        for the others ``state`` and ``needs`` say what adding it takes.

        Args:
            dashboard_id: ID of the dashboard.
            draft: Judge each room against the dashboard's draft, as its next publish
                would leave it.

        Returns:
            One dict per room: ``name``, ``holds``, ``state``, ``needs`` and ``avatar``.
        """
        params = _given(draft=draft)
        return await self._client._request_list(
            "GET",
            f"/agents/access/presets/dashboards/{int(dashboard_id)}/rooms",
            params=params or None,
        )

    async def room_dashboard_topics(self, dashboard_id: int) -> dict[str, Any]:
        """List the topics a dashboard is in or could go in. Workspace owners only.

        For the dashboard's Share > Rooms: every topic with the rooms it is in.

        Args:
            dashboard_id: ID of the dashboard.

        Returns:
            Dict with ``topics`` (each with ``holds``, ``state`` and ``needs``) and
            ``tables`` (what the dashboard reads).
        """
        return await self._client._request_json(
            "GET", f"/agents/access/presets/dashboards/{int(dashboard_id)}/topics"
        )

    # ------------------------------------------------------------------
    # House rules for every room.
    # ------------------------------------------------------------------

    async def room_rule_groups(self, room_id: int) -> dict[str, Any]:
        """Read a room's Rules tab: the rules for every room, then its own. Owners only.

        Args:
            room_id: ID of the room.

        Returns:
            Dict with ``every`` (rules for every room; ``beaten_by`` names the room's own
            rule that wins over it), ``own`` (``also_in`` names the other rooms that keep
            the same words) and ``rooms`` (how many rooms the rules for every room reach).
        """
        return await self._client._request_json(
            "GET", f"/agents/access/presets/{int(room_id)}/rule-groups"
        )

    async def room_rule_move(self, room_id: int, rule_id: str, to: str) -> dict[str, Any]:
        """Move a rule to every room, or to this room only. Workspace owners only.

        To every room: the same words leave every room that keeps them. To this room: the
        rule leaves the rules for every room.

        Args:
            room_id: ID of the room whose Rules tab the rule is on.
            rule_id: ID of the rule (from :meth:`room_rule_groups`).
            to: ``"every"`` or ``"room"``.

        Returns:
            The room's rule groups after the move, as in :meth:`room_rule_groups`.

        Raises:
            MammothValidationError: If *rule_id* is empty or *to* is not listed.
        """
        if not isinstance(rule_id, str) or not rule_id.strip():
            raise MammothValidationError(ERR_RULE_ID.format(rule_id))
        if to not in VALID_RULE_TARGETS:
            raise _enum_error("to", VALID_RULE_TARGETS, to)
        return await self._client._request_json(
            "POST",
            f"/agents/access/presets/{int(room_id)}/rules/move",
            json={"rule_id": rule_id, "to": to},
        )

    async def room_every_rules_set(self, room_id: int, rules: list[str]) -> dict[str, Any]:
        """Keep the rules for every room, in order. Workspace owners only.

        The list sent is the list kept. Every room follows these rules before its own, and
        every room's page is prepared again. The answer is the Rules tab of room *room_id*.

        Args:
            room_id: ID of a room, whose Rules tab is returned.
            rules: The rules for every room, as texts, in order. An empty list clears them.

        Returns:
            The room's rule groups after the save, as in :meth:`room_rule_groups`.

        Raises:
            MammothValidationError: If *rules* is not a list of strings.
        """
        if not isinstance(rules, list) or not all(isinstance(r, str) for r in rules):
            raise MammothValidationError(ERR_RULES_LIST)
        return await self._client._request_json(
            "PUT", f"/agents/access/presets/{int(room_id)}/every-room-rules", json={"rules": rules}
        )

    # ------------------------------------------------------------------
    # Builders, menu, agent settings, asks.
    # ------------------------------------------------------------------

    async def room_builders_get(self, room_id: int) -> dict[str, Any]:
        """Read who may build on a room's dashboards with their Ask agent. Owners only.

        Args:
            room_id: ID of the room.

        Returns:
            Dict with ``everyone`` (off by default) and ``emails`` (chosen people).
        """
        return await self._client._request_json(
            "GET", f"/agents/access/presets/{int(room_id)}/builders"
        )

    async def room_builders_set(
        self, room_id: int, everyone: bool | None = None, emails: list[str] | None = None
    ) -> dict[str, Any]:
        """Let everyone in a room, or chosen people, build on its dashboards. Owners only.

        Through their Ask agent they may add charts and pages to the room's dashboards and
        publish them. It is one choice: everyone, or chosen people. The server saves what is
        sent and a field left out goes back to its default (``everyone`` off, no ``emails``),
        so ``emails`` alone means only these people and ``everyone=True`` alone clears the
        list. The server answers 400 for an email that is not in the room.

        Args:
            room_id: ID of the room.
            everyone: Let everyone in the room build.
            emails: Let only these people build.

        Returns:
            The saved builders, as in :meth:`room_builders_get`.

        Raises:
            MammothValidationError: If neither field is given.
        """
        body = _given(everyone=everyone, emails=emails)
        if not body:
            raise MammothValidationError(ERR_NOTHING_TO_CHANGE.format("builders"))
        return await self._client._request_json(
            "PUT", f"/agents/access/presets/{int(room_id)}/builders", json=body
        )

    async def room_menu_get(self, room_id: int) -> dict[str, Any]:
        """Read a room's Ask menu, and how many keep their own. Workspace owners only.

        Args:
            room_id: ID of the room.

        Returns:
            Dict with ``menu`` (``order``, ``today``, ``snippets``) and ``own_count``.
        """
        return await self._client._request_json(
            "GET", f"/agents/access/presets/{int(room_id)}/menu"
        )

    async def room_menu_set(
        self,
        room_id: int,
        order: list[str] | None = None,
        today: bool | None = None,
        snippets: bool | None = None,
    ) -> dict[str, Any]:
        """Keep a room's Ask menu. Workspace owners only.

        It is the order everyone in the room starts with, and whether Today and Snippets are
        on. People who keep their own menu are left as they are. The server saves the whole
        menu (``PUT``) and a field left out would reset, so this reads the menu first and
        sends it back with only the fields you give changed.

        Args:
            room_id: ID of the room.
            order: Menu items in order, from ``today``, ``chats``, ``explore``,
                ``dashboards`` and ``snippets``.
            today: Whether Today is on.
            snippets: Whether Snippets is on.

        Returns:
            The saved menu, as in :meth:`room_menu_get`.

        Raises:
            MammothValidationError: If nothing is given or *order* names an unknown item.
        """
        changes = _given(order=order, today=today, snippets=snippets)
        if not changes:
            raise MammothValidationError(ERR_NOTHING_TO_CHANGE.format("menu"))
        for item in order or []:
            if item not in VALID_MENU_ITEMS:
                raise _enum_error("order", VALID_MENU_ITEMS, item)
        current = await self.room_menu_get(room_id)
        body = dict(current.get("menu") or {})
        body.update(changes)
        return await self._client._request_json(
            "PUT", f"/agents/access/presets/{int(room_id)}/menu", json=body
        )

    async def room_agent_settings_get(self, room_id: int) -> dict[str, Any]:
        """Read a room's agent: its update, alerts and answer style. Workspace owners only.

        A room nobody set up reads as update off, no alerts, balanced.

        Args:
            room_id: ID of the room.

        Returns:
            Dict with ``update`` (``schedule``, ``day`` 0 for Monday to 6, ``hour``,
            ``timezone``, ``reach``), ``alerts``, ``answer_style``, ``members_ask_by_email``
            and ``who_for`` (who the room is for).
        """
        return await self._client._request_json(
            "GET", f"/agents/access/presets/{int(room_id)}/agent-settings"
        )

    async def room_agent_settings_set(
        self,
        room_id: int,
        update: dict[str, Any] | None = None,
        alerts: list[dict[str, Any]] | None = None,
        answer_style: str | None = None,
        members_ask_by_email: bool | None = None,
        who_for: str | None = None,
    ) -> dict[str, Any]:
        """Set a room's agent. Workspace owners only.

        The update mails the room's Today to everyone in the room. Each alert watches one
        of the room's tables and mails the same people. The server saves the whole object
        (``PUT``) and a field left out would reset, so this reads the settings first and
        sends them back with only the fields you give changed. The server answers 400 for an
        alert that watches no table of the room.

        Args:
            room_id: ID of the room.
            update: The update email, e.g. ``{"schedule": "weekly", "day": 0, "hour": 8}``
                (``schedule`` is ``off``, ``weekly``, ``weekdays``, ``daily`` or ``monthly``;
                ``reach`` is ``home_and_email``, ``home`` or ``off``). Its keys are merged
                into the room's current update, so give only the ones to change.
            alerts: The room's alerts, replacing the old (up to 12).
            answer_style: ``"words"``, ``"balanced"`` or ``"charts"``.
            members_ask_by_email: Whether members may ask by email.
            who_for: Who the room is for, in the owner's words (up to 600 characters).

        Returns:
            The saved settings, as in :meth:`room_agent_settings_get`.

        Raises:
            MammothValidationError: If nothing is given or *answer_style* is not listed.
        """
        changes = _given(
            update=update,
            alerts=alerts,
            answer_style=answer_style,
            members_ask_by_email=members_ask_by_email,
            who_for=who_for,
        )
        if not changes:
            raise MammothValidationError(ERR_NOTHING_TO_CHANGE.format("agent settings"))
        if answer_style is not None and answer_style not in VALID_ANSWER_STYLES:
            raise _enum_error("answer_style", VALID_ANSWER_STYLES, answer_style)
        current = await self.room_agent_settings_get(room_id)
        body = {key: current[key] for key in _AGENT_SETTINGS_FIELDS if key in current}
        body.update(changes)
        if update is not None:
            body["update"] = {**(current.get("update") or {}), **update}
        return await self._client._request_json(
            "PUT", f"/agents/access/presets/{int(room_id)}/agent-settings", json=body
        )

    async def room_asks_count(self, room_id: int) -> dict[str, Any]:
        """Count how many people asked a room's Today for things, and how many asks. Owners only.

        Args:
            room_id: ID of the room.

        Returns:
            Dict with ``people`` and ``asks``.
        """
        return await self._client._request_json(
            "GET", f"/agents/access/presets/{int(room_id)}/asks"
        )

    async def room_asks_reset(self, room_id: int) -> dict[str, Any]:
        """Forget everyone's Today asks in a room: each is asked again. Workspace owners only.

        Args:
            room_id: ID of the room.

        Returns:
            Dict with ``people`` and ``asks``.
        """
        return await self._client._request_json(
            "POST", f"/agents/access/presets/{int(room_id)}/asks/reset"
        )

    # ------------------------------------------------------------------
    # Invites.
    # ------------------------------------------------------------------

    async def room_invites_get(self, room_id: int) -> dict[str, Any]:
        """Read how a room takes members' invites, and its waiting asks. Owners only.

        Args:
            room_id: ID of the room.

        Returns:
            Dict with ``mode`` (``ask``, ``domain`` or ``off``), ``domain`` and ``waiting``
            (the asks to add someone that wait for an answer).
        """
        return await self._client._request_json(
            "GET", f"/agents/access/presets/{int(room_id)}/invites"
        )

    async def room_invite_mode_set(self, room_id: int, mode: str) -> dict[str, Any]:
        """Set how a room takes members' invites: ask, domain or off. Workspace owners only.

        Args:
            room_id: ID of the room.
            mode: ``"ask"`` (a member asks, an owner answers), ``"domain"`` or ``"off"``.

        Returns:
            Dict with ``mode`` and ``domain``.

        Raises:
            MammothValidationError: If *mode* is not listed.
        """
        if mode not in VALID_INVITE_MODES:
            raise _enum_error("mode", VALID_INVITE_MODES, mode)
        return await self._client._request_json(
            "PUT", f"/agents/access/presets/{int(room_id)}/invite-mode", json={"mode": mode}
        )

    async def room_invites_waiting(self) -> list[dict[str, Any]]:
        """List every waiting ask to add someone to a room. Workspace owners only.

        Returns:
            One dict per ask: ``id``, ``preset_id`` (the room), ``room_name``, ``email``,
            ``asked_by_name``, ``reason`` and ``created_at``.
        """
        return await self._client._request_list("GET", "/agents/access/presets/invites/waiting")

    async def room_invite_answer(self, invite_id: int, add: bool) -> dict[str, Any]:
        """Add the person a member asked to add, or not. Workspace owners only.

        With ``add`` true the person is invited as an owner's room invite does, added by the
        asker. The asker is emailed either way. The server answers 409 (``ROOMINV005``) when
        the ask is no longer waiting.

        Args:
            invite_id: ID of the ask (``id`` in :meth:`room_invites_waiting`).
            add: True to add the person, False to decline.

        Returns:
            The ask, with its ``status`` (``added`` or ``not_added``).
        """
        return await self._client._request_json(
            "POST",
            f"/agents/access/presets/invites/{int(invite_id)}/answer",
            json={"add": bool(add)},
        )

    # ------------------------------------------------------------------
    # Alerts set up for people in a room.
    # ------------------------------------------------------------------

    async def room_person_alerts_get(self, room_id: int) -> list[dict[str, Any]]:
        """List the alerts set up for people in a room. Workspace owners only.

        Args:
            room_id: ID of the room.

        Returns:
            One dict per person with a Mammoth account in the room: ``user_id``, ``name``,
            ``email`` and their ``alerts`` here, newest first. An alert the person removed
            has ``removed_at``; ``changed_by_name`` is who saved it last.
        """
        return await self._client._request_list(
            "GET", f"/agents/access/presets/{int(room_id)}/person-alerts"
        )

    async def room_person_alerts_set_up(
        self, room_id: int, user_ids: list[int], alert: dict[str, Any]
    ) -> dict[str, Any]:
        """Set up an alert for people in a room. Workspace owners only.

        Each person gets their own copy, theirs to edit, pause or remove. Nobody is emailed.
        Someone holding the most alerts already is skipped and named in ``full``. The server
        answers 400 for a table the room does not use and 404 for someone not in the room.

        Args:
            room_id: ID of the room.
            user_ids: IDs of the people to set it up for (at least one).
            alert: The alert: ``when`` (1 to 300 characters) and ``condition`` (``file_id``,
                ``date_column``, and optionally ``fn``, ``column``, ``grain``, ``rule``,
                ``unit``, ``amount``, ``each``, ``filters``), plus optional ``name``,
                ``channels`` (``email``, ``slack``) and ``created_from``.

        Returns:
            Dict with ``made`` (user IDs) and ``full`` (people skipped).

        Raises:
            MammothValidationError: If *user_ids* or *alert* is empty.
        """
        if not user_ids:
            raise MammothValidationError(ERR_USER_IDS)
        if not isinstance(alert, dict) or not alert:
            raise MammothValidationError(ERR_ALERT_BODY)
        return await self._client._request_json(
            "POST",
            f"/agents/access/presets/{int(room_id)}/person-alerts",
            json={"user_ids": user_ids, "alert": alert},
        )

    async def room_person_alert_change(
        self,
        room_id: int,
        user_id: int,
        alert_id: str,
        when: str,
        condition: dict[str, Any],
        name: str | None = None,
        channels: list[str] | None = None,
        created_from: str | None = None,
    ) -> dict[str, Any]:
        """Change an alert set up for someone in a room. Workspace owners only.

        The person sees the change. Either side may edit; the last save wins.

        Args:
            room_id: ID of the room.
            user_id: ID of the person.
            alert_id: ID of the alert (``id`` in :meth:`room_person_alerts_get`).
            when: The alert in words (1 to 300 characters).
            condition: The condition, as in :meth:`room_person_alerts_set_up`.
            name: Name of the alert (up to 80 characters).
            channels: Where it is sent, from ``email`` and ``slack``.
            created_from: Where it was made: ``chat``, ``block``, ``digest``, ``tab`` or
                ``agent``.

        Returns:
            The saved alert.

        Raises:
            MammothValidationError: If *alert_id* or *when* is empty.
        """
        if not isinstance(alert_id, str) or not alert_id.strip():
            raise MammothValidationError(ERR_ALERT_ID.format(alert_id))
        if not isinstance(when, str) or not when.strip():
            raise MammothValidationError(ERR_ALERT_WHEN)
        alert = quote(alert_id, safe="")
        body = {
            "when": when,
            "condition": condition,
            **_given(name=name, channels=channels, created_from=created_from),
        }
        return await self._client._request_json(
            "PUT",
            f"/agents/access/presets/{int(room_id)}/person-alerts/{int(user_id)}/{alert}",
            json=body,
        )

    async def room_person_alert_remove(
        self, room_id: int, user_id: int, alert_id: str
    ) -> dict[str, Any]:
        """Remove an alert set up for someone in a room. Workspace owners only.

        Also clears one the person removed from the builder's list.

        Args:
            room_id: ID of the room.
            user_id: ID of the person.
            alert_id: ID of the alert (``id`` in :meth:`room_person_alerts_get`).

        Returns:
            An empty dict (the server answers 204).

        Raises:
            MammothValidationError: If *alert_id* is empty.
        """
        if not isinstance(alert_id, str) or not alert_id.strip():
            raise MammothValidationError(ERR_ALERT_ID.format(alert_id))
        alert = quote(alert_id, safe="")
        return await self._client._request_json(
            "DELETE",
            f"/agents/access/presets/{int(room_id)}/person-alerts/{int(user_id)}/{alert}",
        )

    # ------------------------------------------------------------------
    # What a room sends the caller.
    # ------------------------------------------------------------------

    async def room_updates_get(self, room_id: int) -> dict[str, Any]:
        """Read what a room sends the caller: its update email and its alerts.

        Anyone in the room may call it, its builder too. The server answers 403 for someone
        not in the room.

        Args:
            room_id: ID of the room.

        Returns:
            Dict with ``digest``, ``digest_schedule``, ``email`` (whether the caller gets
            the update email), ``email_schedule`` (null when the room sends no email),
            ``room_alerts`` (each says whether the caller stopped it), ``set_by`` and
            ``yours``.
        """
        return await self._client._request_json(
            "GET", f"/agents/access/presets/{int(room_id)}/updates"
        )

    async def room_updates_set(
        self,
        room_id: int,
        email: bool | None = None,
        stop_alert: str | None = None,
        resume_alert: str | None = None,
    ) -> dict[str, Any]:
        """Stop or get again a room's email or one of its alerts, for the caller.

        Only the caller's own sends change. The server answers 400 for an alert the room does
        not have.

        Args:
            room_id: ID of the room.
            email: False to stop the room's update email, True to get it again.
            stop_alert: ID of an alert to stop.
            resume_alert: ID of an alert to get again.

        Returns:
            The room's updates, as in :meth:`room_updates_get`.

        Raises:
            MammothValidationError: If none of the fields is given.
        """
        body = _given(email=email, stop_alert=stop_alert, resume_alert=resume_alert)
        if not body:
            raise MammothValidationError(ERR_NOTHING_TO_CHANGE.format("updates"))
        return await self._client._request_json(
            "PUT", f"/agents/access/presets/{int(room_id)}/updates", json=body
        )
