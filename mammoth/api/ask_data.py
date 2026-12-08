"""The caller's data for Ask, Explore files and canvases."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any
from urllib.parse import quote

from mammoth.exceptions import MammothValidationError

if TYPE_CHECKING:
    from mammoth.client import MammothClient

ERR_ID_REQUIRED = "`{0}` must be a non-empty string, got {1!r}."
ERR_POSITIVE_ID = "`{0}` must be a positive integer, got {1!r}."
ERR_NAME_REQUIRED = "`name` must be a non-empty string."
ERR_NOTHING_TO_CHANGE = "Give at least one field to change."
ERR_PAUSE_DAYS = "`days` must be a whole number from 0 to 90 (0 resumes the alert), got {0!r}."
ERR_VALUE_INVALID = "`{0}` must be one of {1}, got {2!r}."
ERR_TEXT_REQUIRED = "`{0}` must be a non-empty string."
ERR_LIST_REQUIRED = "`{0}` must be a non-empty list."

#: The values the server's schemas list for the enum fields below.
VALID_EXPLORE_FORMATS = ("csv", "xlsx")
VALID_CANVAS_TILE_KINDS = ("chart", "answer")
VALID_CANVAS_TILE_SIZES = ("s", "m", "l")
VALID_SHARE_ACCESS = ("workspace", "people", "off")
VALID_REPORT_ACTIONS = ("start", "pause", "resume", "stop")
VALID_ALERT_CHANNELS = ("email", "slack")
VALID_ALERT_ORIGINS = ("chat", "block", "digest", "tab", "agent")
VALID_ALERT_FUNCTIONS = ("sum", "avg", "count", "min", "max")
VALID_ALERT_GRAINS = ("day", "week", "month", "quarter", "year")
VALID_ALERT_RULES = (
    "falls_by",
    "rises_by",
    "moves_by",
    "above",
    "below",
    "far_below",
    "far_above",
)
VALID_ALERT_UNITS = ("percent", "number")
#: The most days an alert can be paused for.
ALERT_PAUSE_MAX_DAYS = 90


def _require_id(name: str, value: str) -> str:
    """Check that a string id is not empty and make it safe for a URL path.

    Args:
        name: The argument's name, for the error message.
        value: The id.

    Returns:
        The id, percent-encoded for use inside a path.

    Raises:
        MammothValidationError: If the id is not a non-empty string.
    """
    if not isinstance(value, str) or not value:
        raise MammothValidationError(ERR_ID_REQUIRED.format(name, value))
    return quote(value, safe="")


def _require_positive(name: str, value: int) -> int:
    """Check that an id is a positive whole number.

    Args:
        name: The argument's name, for the error message.
        value: The id.

    Returns:
        The id as an int.

    Raises:
        MammothValidationError: If the id is not a positive whole number.
    """
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise MammothValidationError(ERR_POSITIVE_ID.format(name, value))
    return value


def _require_text(name: str, value: str) -> str:
    """Check that a required string is not empty.

    Args:
        name: The argument's name, for the error message.
        value: The text.

    Returns:
        The text.

    Raises:
        MammothValidationError: If the text is not a non-empty string.
    """
    if not isinstance(value, str) or not value.strip():
        raise MammothValidationError(ERR_TEXT_REQUIRED.format(name))
    return value


def _require_one_of(name: str, value: Any, allowed: tuple[str, ...]) -> None:
    """Check that a value is one of the choices the server lists.

    Args:
        name: The argument's name, for the error message.
        value: The value to check.
        allowed: The choices.

    Raises:
        MammothValidationError: If the value is not one of the choices.
    """
    if value not in allowed:
        raise MammothValidationError(ERR_VALUE_INVALID.format(name, ", ".join(allowed), value))


def _given(**fields: Any) -> dict[str, Any]:
    """Keep only the fields that were given (not None).

    Args:
        **fields: Field names and values.

    Returns:
        The fields whose value is not None.
    """
    return {key: value for key, value in fields.items() if value is not None}


class AskDataAPI:
    """The caller's data for Ask, Explore files and canvases.

    Also shared chats, alerts and scheduled reports.

    Access via ``client.ask_data``::

        data = await client.ask_data.ask_data_get()
        files = await client.ask_data.explore_files()
        canvas = await client.ask_data.canvas_create("Weekly numbers")
        await client.ask_data.chat_share_set(session_id, "workspace")

    These routes belong to the signed-in person and are not scoped to a workspace in the
    path. Where the API lets a manager read another person's view, ``preview_user_id`` does it.
    """

    def __init__(self, client: MammothClient) -> None:
        self._client = client

    # ------------------------------------------------------------------ data for Ask

    async def ask_data_get(self, preview_user_id: int | None = None) -> dict[str, Any]:
        """Read the caller's data for Ask: whether they have chosen, and their list.

        Args:
            preview_user_id: Read this person's data instead. Only a manager of AI Agent
                settings may; anyone else gets 403.

        Returns:
            Dict with ``all``, ``explore_cards``, ``files``, ``folders``, ``left_out``,
            ``names`` and ``nudged``.
        """
        params = _given(preview_user_id=preview_user_id)
        return await self._client._request_json("GET", "/agents/access/ask-data", params=params)

    async def ask_data_save(
        self,
        all: bool | None = None,
        explore_cards: bool | None = None,
        files: list[int] | None = None,
        folders: list[int] | None = None,
        left_out: list[int] | None = None,
        names: list[str] | None = None,
        nudged: bool | None = None,
        projects: list[int] | None = None,
        preview_user_id: int | None = None,
    ) -> dict[str, Any]:
        """Keep the caller's data for Ask: what Ask answers from and Today reads.

        Only the fields given are sent; the server fills the rest with its defaults.

        Args:
            all: Use every file the caller can read.
            explore_cards: Whether Explore opens a file with cards.
            files: File (datasource) ids to use.
            folders: Folder ids to follow whole.
            left_out: File ids left out of a project or folder that is followed whole.
            names: Names of the chosen files.
            nudged: Whether the caller has been asked to choose.
            projects: Project ids to follow whole.
            preview_user_id: Save for this person instead. Only a manager of AI Agent
                settings may; anyone else gets 403.

        Returns:
            Dict with the saved data, as :meth:`ask_data_get` reads it.
        """
        body = _given(
            all=all,
            explore_cards=explore_cards,
            files=files,
            folders=folders,
            left_out=left_out,
            names=names,
            nudged=nudged,
            projects=projects,
        )
        params = _given(preview_user_id=preview_user_id)
        return await self._client._request_json(
            "PUT", "/agents/access/ask-data", params=params, json=body
        )

    async def ask_data_discovery(self, preview_user_id: int | None = None) -> dict[str, Any]:
        """Read which of the caller's tables Ask reads, sorted by lineage.

        While a worker sorts them the answer is ``working``: ask again in a few seconds.

        Args:
            preview_user_id: Read this person's instead. Only a manager of AI Agent
                settings may; anyone else gets 403.

        Returns:
            Dict with the tables Ask reads, those inside others (``inside``) and those that
            failed their checks (``checks_failed``).
        """
        params = _given(preview_user_id=preview_user_id)
        return await self._client._request_json(
            "GET", "/agents/access/ask-data/discovery", params=params
        )

    async def ask_data_files(self) -> list[dict[str, Any]]:
        """List every file the caller can read, for choosing their data for Ask.

        Returns:
            List of file dicts (``file_id``, ``name``, ``about``, ``covers``, ...).
        """
        return await self._client._request_list("GET", "/agents/access/ask-data/files")

    async def ask_data_folders(self) -> dict[str, Any]:
        """Read the folders of each project the caller reads whole.

        Each folder comes with its parent and the datasets directly in it, for following a
        folder in their data for Ask.

        Returns:
            Dict with ``root``, the tree of folders by project id.
        """
        return await self._client._request_json("GET", "/agents/access/ask-data/folders")

    async def ask_data_welcome(self, preview_user_id: int | None = None) -> dict[str, Any]:
        """Read what the caller's first visit to Ask offers: their topics, picked.

        Each project is a topic in plain words, the agent's picks first, with copies and test
        files left out. Someone with few tables gets no choice at all.

        Args:
            preview_user_id: Read this person's instead. Only a manager of AI Agent
                settings may; anyone else gets 403.

        Returns:
            Dict with ``topics``, ``questions``, ``simple``, ``left_out`` and ``giver``.
        """
        params = _given(preview_user_id=preview_user_id)
        return await self._client._request_json(
            "GET", "/agents/access/ask-data/welcome", params=params
        )

    async def ask_data_tables(self) -> dict[str, Any]:
        """Read the tables Your room uses, and why the rest are not used.

        The AI picks them from the caller's list, with no cap. The caller adds or removes
        some and confirms; until then Your room is off Ask. While the AI sorts them the
        answer is ``working``: ask again in a few seconds.

        Returns:
            Dict with the tables, ``confirmed_at`` and ``confirmed_by``.
        """
        return await self._client._request_json("GET", "/agents/access/ask-data/tables")

    async def ask_data_table_change(
        self,
        file_id: int,
        use: bool,
        asked: str | None = None,
        drop_boards: bool | None = None,
    ) -> dict[str, Any]:
        """Use a table in Your room too, or stop using it.

        Args:
            file_id: The table's file (datasource) id.
            use: True to use the table in Your room, False to stop using it.
            asked: What the caller asked, when they asked for the table in words.
            drop_boards: When stopping, also take off the boards that read the table.

        Returns:
            Dict with the tables, as :meth:`ask_data_tables` reads them.

        Raises:
            MammothValidationError: If ``file_id`` is not a positive integer.
        """
        body = {"file_id": _require_positive("file_id", file_id), "use": bool(use)}
        body.update(_given(asked=asked, drop_boards=drop_boards))
        return await self._client._request_json("PUT", "/agents/access/ask-data/tables", json=body)

    async def ask_data_tables_confirm(self) -> dict[str, Any]:
        """Confirm Your room's tables and put it in Ask.

        Returns:
            Dict with the tables, as :meth:`ask_data_tables` reads them, now confirmed.
        """
        return await self._client._request_json("POST", "/agents/access/ask-data/tables/confirm")

    # ------------------------------------------------------------------ Explore

    async def explore_files(self) -> list[dict[str, Any]]:
        """List the files of the caller's data for Ask, newest first.

        Every file they can read while their data for Ask is everything. It is what Your data
        shows and what Explore's + picks from; Explore itself lists :meth:`explore_list_get`.

        Returns:
            List of file dicts.
        """
        return await self._client._request_list("GET", "/agents/access/explore-files")

    async def explore_cards(self, view_id: int) -> dict[str, Any]:
        """Set up the Explore cards a file opens with, for the caller.

        Up to four columns, chosen for what the caller told their agent; none when they could
        not be chosen.

        Args:
            view_id: The file's view id.

        Returns:
            Dict with ``cards`` (each ``{column, why}``) and ``compare``.

        Raises:
            MammothValidationError: If ``view_id`` is not a positive integer.
        """
        view = _require_positive("view_id", view_id)
        return await self._client._request_json(
            "POST", f"/agents/access/explore-files/{view}/cards"
        )

    async def explore_download(
        self,
        view_id: int,
        condition: dict[str, Any] | None = None,
        format: str | None = None,
    ) -> dict[str, Any]:
        """Download the rows the caller filtered in a file's Explore (binary).

        The body is a CSV or Excel workbook of the file's rows under the Explore filters,
        every column by display name, at most 500,000 rows. Only a person who may read the
        file's rows at the Explore level can call it, and only with the workspace's downloads
        on (403 otherwise). The result is a binary artifact: ``{"content_type", "size_bytes",
        "sha256"}`` plus ``"text"`` for a CSV or ``"content_base64"`` for an Excel file.

        Args:
            view_id: The file's view id.
            condition: The Explore filter to apply (a condition document). Leave unset for
                every row.
            format: ``"csv"`` (the server's default) or ``"xlsx"``.

        Returns:
            The binary artifact dict described above.

        Raises:
            MammothValidationError: If ``view_id`` is not a positive integer or ``format`` is
                not ``csv`` or ``xlsx``.
        """
        view = _require_positive("view_id", view_id)
        if format is not None:
            _require_one_of("format", format, VALID_EXPLORE_FORMATS)
        body = _given(condition=condition, format=format)
        return await self._client._request_binary(
            "POST", f"/agents/access/explore-files/{view}/download", json=body
        )

    async def explore_highlights(
        self,
        view_id: int,
        breakdown: str,
        number: str,
        groups: list[dict[str, Any]],
        months: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """Read what stands out in a file's Explore: a number totalled by a breakdown.

        Up to three facts about the totals the caller's Explore worked out over every row,
        each a label, a hero value and a caption with ``{placeholders}`` for its other values.
        Quiet when the biggest group holds under 15% of its side of zero. It changes nothing.

        Args:
            view_id: The file's view id.
            breakdown: The column the number is split by.
            number: The column that is totalled.
            groups: The totals, each ``{"key": ..., "total": ...}``.
            months: Month totals for the same number, each ``{"key": ..., "total": ...}``.

        Returns:
            Dict with ``facts``.

        Raises:
            MammothValidationError: If ``view_id`` is not a positive integer or a required
                text is empty.
        """
        view = _require_positive("view_id", view_id)
        body: dict[str, Any] = {
            "breakdown": _require_text("breakdown", breakdown),
            "number": _require_text("number", number),
            "groups": groups,
        }
        body.update(_given(months=months))
        return await self._client._request_json(
            "POST", f"/agents/access/explore-files/{view}/highlights", json=body
        )

    async def explore_preview(
        self, view_id: int, preview_user_id: int | None = None
    ) -> dict[str, Any]:
        """Read the first rows of a file the caller can explore.

        Up to twelve columns, by display name, with their kinds; the first rows only for
        someone who may read the file's rows.

        Args:
            view_id: The file's view id.
            preview_user_id: Read what this person is shown. Only a manager of AI Agent
                settings may.

        Returns:
            Dict with ``columns``, ``column_count``, ``covers`` and the rows.

        Raises:
            MammothValidationError: If ``view_id`` is not a positive integer.
        """
        view = _require_positive("view_id", view_id)
        params = _given(preview_user_id=preview_user_id)
        return await self._client._request_json(
            "GET", f"/agents/access/explore-files/{view}/preview", params=params
        )

    async def explore_questions(self, view_id: int) -> dict[str, Any]:
        """Read questions to start a chat about a file the caller can read.

        Up to four, written for the file and kept; empty when none could be written.

        Args:
            view_id: The file's view id.

        Returns:
            Dict with ``questions``, a list of strings.

        Raises:
            MammothValidationError: If ``view_id`` is not a positive integer.
        """
        view = _require_positive("view_id", view_id)
        return await self._client._request_json(
            "GET", f"/agents/access/explore-files/{view}/questions"
        )

    async def explore_display(self, view_id: int) -> dict[str, Any]:
        """Read how Ask's Explore shows a file to the caller.

        That is its date (rows by it, and the opening line over time), the number that line
        adds up, and how its money is written when the room's or the caller's rules name a
        currency. The server makes no model call.

        Args:
            view_id: The file's view id.

        Returns:
            Dict with ``date``, ``money`` and the number the line adds up.

        Raises:
            MammothValidationError: If ``view_id`` is not a positive integer.
        """
        view = _require_positive("view_id", view_id)
        return await self._client._request_json(
            "GET", f"/agents/access/explore-files/{view}/display"
        )

    async def explore_list_get(self) -> list[dict[str, Any]]:
        """List the files on the caller's Explore, the last added first.

        Empty until they add one with Explore's +; only files they can still read.

        Returns:
            List of file dicts.
        """
        return await self._client._request_list("GET", "/agents/access/explore-list")

    async def explore_list_save(
        self, add: list[int] | None = None, remove: list[int] | None = None
    ) -> list[dict[str, Any]]:
        """Put files on the caller's Explore and take others off.

        Only files of their data for Ask are added; their data for Ask never changes.

        Args:
            add: File (datasource) ids to put on Explore.
            remove: File (datasource) ids to take off Explore.

        Returns:
            The caller's Explore list after the change, as :meth:`explore_list_get` reads it.
        """
        body = _given(add=add, remove=remove)
        return await self._client._request_list("PUT", "/agents/access/explore-list", json=body)

    # ------------------------------------------------------------------ canvases

    async def canvas_list(self) -> list[dict[str, Any]]:
        """List the caller's canvases, the last used first.

        The first time, a person's earlier saved charts and kept answers become one canvas
        called Saved.

        Returns:
            List of canvas dicts (``id``, ``name``, ``tile_count``, ``last_used_at``,
            ``dashboard_id``).
        """
        return await self._client._request_list("GET", "/agents/access/canvases")

    async def canvas_create(self, name: str) -> dict[str, Any]:
        """Make a new, empty canvas.

        Args:
            name: The canvas name (1 to 80 characters).

        Returns:
            The new canvas dict.

        Raises:
            MammothValidationError: If ``name`` is empty.
        """
        if not isinstance(name, str) or not name.strip():
            raise MammothValidationError(ERR_NAME_REQUIRED)
        return await self._client._request_json(
            "POST", "/agents/access/canvases", json={"name": name}
        )

    async def canvas_addables(self) -> dict[str, Any]:
        """List what the caller can put on a canvas from their last ten chats.

        Charts that can be saved, the answers given, and the one numbers those charts make.
        The newest come first; charts of files the caller can no longer read are left out.

        Returns:
            Dict with ``charts``, ``answers`` and the numbers (``kpi`` bindings).
        """
        return await self._client._request_json("GET", "/agents/access/canvases/addables")

    async def canvas_stars(self) -> list[dict[str, Any]]:
        """List the figures the caller starred for Home, the first starred first.

        Each is drawn alone from its canvas's board. A figure since taken off its board is
        left out.

        Returns:
            List of dicts (``canvas_id``, ``dashboard_id``, ``page_id``, ``figure_id``,
            ``title``, ``token``).
        """
        return await self._client._request_list("GET", "/agents/access/canvases/starred")

    async def canvas_get(self, canvas_id: int) -> dict[str, Any]:
        """Read one canvas and its private board.

        A canvas from before the board was added is moved onto one on its first read.

        Args:
            canvas_id: The canvas id.

        Returns:
            Dict with ``id``, ``name``, ``dashboard_id``, ``editable``, ``figures``, ``look``
            and the objects with their ``objects_version``.

        Raises:
            MammothValidationError: If ``canvas_id`` is not a positive integer.
        """
        canvas = _require_positive("canvas_id", canvas_id)
        return await self._client._request_json("GET", f"/agents/access/canvases/{canvas}")

    async def canvas_rename(
        self,
        canvas_id: int,
        name: str | None = None,
        look: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Rename a canvas (and its board), or change how it looks.

        Args:
            canvas_id: The canvas id.
            name: The new name.
            look: The canvas look: ``{"mode": "app"|"light"|"dark", "pattern":
                "dots"|"grid"|"plain", "style_id": ..., "background": ...}``.

        Returns:
            The changed canvas dict.

        Raises:
            MammothValidationError: If ``canvas_id`` is not a positive integer or nothing is
                given to change.
        """
        canvas = _require_positive("canvas_id", canvas_id)
        body = _given(name=name, look=look)
        if not body:
            raise MammothValidationError(ERR_NOTHING_TO_CHANGE)
        return await self._client._request_json(
            "PATCH", f"/agents/access/canvases/{canvas}", json=body
        )

    async def canvas_delete(self, canvas_id: int) -> dict[str, Any]:
        """Delete a canvas and its board.

        Its charts and answers stay the caller's.

        Args:
            canvas_id: The canvas id.

        Returns:
            Empty dict (the server answers 204).

        Raises:
            MammothValidationError: If ``canvas_id`` is not a positive integer.
        """
        canvas = _require_positive("canvas_id", canvas_id)
        return await self._client._request_json("DELETE", f"/agents/access/canvases/{canvas}")

    async def canvas_figure_add(
        self,
        canvas_id: int,
        view_id: int,
        figure: dict[str, Any],
        title: str,
        derived: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Put a chat chart on a canvas.

        Makes the canvas's board when it has none, and places an object showing the chart (a
        metric for a KPI) right of the top row's right-most object. A chart already on the
        board is answered with its own figure (and a new object). The server answers 400 when
        the canvas cannot read one more file or the caller cannot read this one.

        Args:
            canvas_id: The canvas id.
            view_id: The view the chart's numbers come from.
            figure: The chat chart's ``source.figure``: an added figure without its id.
            title: The chart title (1 to 200 characters).
            derived: The chat chart's ``source.derived``: the rate it draws.

        Returns:
            Dict with ``dashboard_id``, ``figure_id`` and the placed ``object``.

        Raises:
            MammothValidationError: If an id is not a positive integer or ``title`` is empty.
        """
        canvas = _require_positive("canvas_id", canvas_id)
        body: dict[str, Any] = {
            "view_id": _require_positive("view_id", view_id),
            "figure": figure,
            "title": _require_text("title", title),
        }
        body.update(_given(derived=derived))
        return await self._client._request_json(
            "POST", f"/agents/access/canvases/{canvas}/figures", json=body
        )

    async def canvas_objects_save(
        self, canvas_id: int, base_version: int, objects: list[dict[str, Any]]
    ) -> dict[str, Any]:
        """Save a canvas's objects: the whole document.

        It is based on the ``objects_version`` it was read at; the server answers 409 when
        someone saved since (read the canvas again). A chart or number whose last object went
        is taken off the canvas's board.

        Args:
            canvas_id: The canvas id.
            base_version: The ``objects_version`` the objects were read at.
            objects: Every object of the canvas. Each has ``id``, ``kind`` (``chart``,
                ``metric``, ``text``, ``sticky``, ``snippet`` or ``frame``), ``x``, ``y``,
                ``w``, ``h``, ``z`` and, by kind, ``figure_id``, ``text``, ``style``,
                ``snippet`` or ``frozen``.

        Returns:
            Dict with the new ``objects_version``.

        Raises:
            MammothValidationError: If ``canvas_id`` is not a positive integer or
                ``base_version`` is not a whole number from 0.
        """
        canvas = _require_positive("canvas_id", canvas_id)
        if isinstance(base_version, bool) or not isinstance(base_version, int) or base_version < 0:
            raise MammothValidationError(
                ERR_VALUE_INVALID.format("base_version", "0 or more", base_version)
            )
        body = {"base_version": base_version, "objects": objects}
        return await self._client._request_json(
            "PUT", f"/agents/access/canvases/{canvas}/objects", json=body
        )

    async def canvas_snippet_add(
        self,
        canvas_id: int,
        session_id: str,
        text: str,
        turn_id: str | None = None,
    ) -> dict[str, Any]:
        """Place words of one of the caller's chat answers on a canvas.

        The snippet is dated today and kept as it is. The server answers 404 for another
        person's chat, or for a turn the chat has no answer of.

        Args:
            canvas_id: The canvas id.
            session_id: The caller's chat session id.
            text: The words to place (1 to 4000 characters).
            turn_id: The turn the words came from.

        Returns:
            Dict with the placed ``object``.

        Raises:
            MammothValidationError: If ``canvas_id`` is not a positive integer, or
                ``session_id`` or ``text`` is empty.
        """
        canvas = _require_positive("canvas_id", canvas_id)
        body: dict[str, Any] = {
            "session_id": _require_text("session_id", session_id),
            "text": _require_text("text", text),
        }
        body.update(_given(turn_id=turn_id))
        return await self._client._request_json(
            "POST", f"/agents/access/canvases/{canvas}/snippets", json=body
        )

    async def canvas_star(self, canvas_id: int, figure_id: str, on: bool) -> dict[str, Any]:
        """Star a canvas figure for Home, or take the star off.

        Home holds four across the caller's canvases: a fifth takes the oldest off. The first
        star also takes the caller's older Home charts off.

        Args:
            canvas_id: The canvas id.
            figure_id: The figure's id on the canvas's board.
            on: True to star the figure, False to take the star off.

        Returns:
            Dict with ``starred``, the figure ids now starred.

        Raises:
            MammothValidationError: If ``canvas_id`` is not a positive integer or
                ``figure_id`` is empty.
        """
        canvas = _require_positive("canvas_id", canvas_id)
        body = {"figure_id": _require_text("figure_id", figure_id), "on": bool(on)}
        return await self._client._request_json(
            "PUT", f"/agents/access/canvases/{canvas}/star", json=body
        )

    async def canvas_tile_add(
        self, canvas_id: int, kind: str, ref: int, size: str | None = None
    ) -> dict[str, Any]:
        """Put one of the caller's live charts or kept answers on a canvas.

        A live chart's figure is copied onto the canvas's board. A kept answer becomes a live
        figure, or a note when no figure can redraw it.

        Args:
            canvas_id: The canvas id.
            kind: ``"chart"`` (a live chart) or ``"answer"`` (a kept answer).
            ref: The id of the chart or the kept answer.
            size: ``"s"``, ``"m"`` (the server's default) or ``"l"``.

        Returns:
            The canvas dict after the change.

        Raises:
            MammothValidationError: If an id is not a positive integer, or ``kind`` or
                ``size`` is not one the server lists.
        """
        canvas = _require_positive("canvas_id", canvas_id)
        _require_one_of("kind", kind, VALID_CANVAS_TILE_KINDS)
        if size is not None:
            _require_one_of("size", size, VALID_CANVAS_TILE_SIZES)
        body: dict[str, Any] = {"kind": kind, "ref": _require_positive("ref", ref)}
        body.update(_given(size=size))
        return await self._client._request_json(
            "POST", f"/agents/access/canvases/{canvas}/tiles", json=body
        )

    async def chat_chart_edits(self, session_id: str) -> dict[str, Any]:
        """List the charts edited in a chat.

        Returns the chat's own board (null before its first edit) and the figure each edited
        chart became, by its place in the chat (``<message id>:<chart index>``). The server
        answers 404 for a chat that is not the caller's.

        Args:
            session_id: The chat session id.

        Returns:
            Dict with ``dashboard_id`` and ``figures``.

        Raises:
            MammothValidationError: If ``session_id`` is empty.
        """
        session = _require_id("session_id", session_id)
        return await self._client._request_json(
            "GET", f"/agents/access/canvases/chats/{session}/charts"
        )

    async def chat_chart_edit(
        self,
        session_id: str,
        chart: str,
        view_id: int,
        figure: dict[str, Any],
        title: str,
        derived: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Edit a chat chart on the chat's own board.

        Puts the answer's chart on the chat's private board, made on the first edit, for the
        dashboard chart panel to edit. A chart edited before answers its own figure, edits and
        all. It changes no dashboard. The server answers 400 when the caller cannot read the
        chart's file or the chat holds its most edited charts.

        Args:
            session_id: The chat session id.
            chart: The chart's place in the chat: ``<message id>:<chart index>``.
            view_id: The view the chart's numbers come from.
            figure: The chat chart's ``source.figure``: an added figure without its id.
            title: The chart title (1 to 200 characters).
            derived: The chat chart's ``source.derived``: the rate it draws.

        Returns:
            Dict with ``dashboard_id``, ``page_id`` and ``figure_id``.

        Raises:
            MammothValidationError: If ``session_id``, ``chart`` or ``title`` is empty or
                ``view_id`` is not a positive integer.
        """
        session = _require_id("session_id", session_id)
        new_figure: dict[str, Any] = {
            "view_id": _require_positive("view_id", view_id),
            "figure": figure,
            "title": _require_text("title", title),
        }
        new_figure.update(_given(derived=derived))
        body = {"chart": _require_text("chart", chart), "figure": new_figure}
        return await self._client._request_json(
            "POST", f"/agents/access/canvases/chats/{session}/charts", json=body
        )

    async def chat_chart_undo(self, session_id: str, chart: str) -> dict[str, Any]:
        """Undo a chat chart's edits.

        The chart goes back to what the agent drew: its figure comes off the chat's board.
        Nothing to undo is not an error.

        Args:
            session_id: The chat session id.
            chart: The chart's place in the chat: ``<message id>:<chart index>``.

        Returns:
            Empty dict (the server answers 204).

        Raises:
            MammothValidationError: If ``session_id`` or ``chart`` is empty.
        """
        session = _require_id("session_id", session_id)
        params = {"chart": _require_text("chart", chart)}
        return await self._client._request_json(
            "DELETE", f"/agents/access/canvases/chats/{session}/charts", params=params
        )

    # ------------------------------------------------------------------ shared chats

    async def chat_share_get(self, session_id: str) -> dict[str, Any] | None:
        """Read a chat's share as its owner sees it. Owner only.

        Args:
            session_id: The chat session id.

        Returns:
            Dict with ``access`` (``workspace``, ``people`` or ``off``), ``is_behind`` (the
            page is older than the chat) and ``opened_by``; ``None`` when the chat was never
            shared.

        Raises:
            MammothValidationError: If ``session_id`` is empty.
        """
        session = _require_id("session_id", session_id)
        result = await self._client._request_json("GET", f"/agents/access/chats/{session}/share")
        if result.get("response", True) is None and "access" not in result:
            return None
        return result

    async def chat_share_set(
        self, session_id: str, access: str, people: list[int] | None = None
    ) -> dict[str, Any]:
        """Share an Ask chat as a page, or change who may open it. Owner only.

        The first share takes the snapshot; later changes keep the page and its link.

        Args:
            session_id: The chat session id.
            access: ``"workspace"`` (anyone in the chat's workspace with the link),
                ``"people"`` (only ``people``) or ``"off"``.
            people: User ids in the workspace, for ``access="people"``. Find them with
                :meth:`share_people`.

        Returns:
            The share dict, as :meth:`chat_share_get` reads it.

        Raises:
            MammothValidationError: If ``session_id`` is empty or ``access`` is not one the
                server lists.
        """
        session = _require_id("session_id", session_id)
        _require_one_of("access", access, VALID_SHARE_ACCESS)
        body: dict[str, Any] = {"access": access}
        body.update(_given(people=people))
        return await self._client._request_json(
            "PUT", f"/agents/access/chats/{session}/share", json=body
        )

    async def chat_share_refresh(self, session_id: str) -> dict[str, Any]:
        """Update a chat's shared page to the chat as it is now. Owner only.

        Args:
            session_id: The chat session id.

        Returns:
            The share dict, as :meth:`chat_share_get` reads it.

        Raises:
            MammothValidationError: If ``session_id`` is empty.
        """
        session = _require_id("session_id", session_id)
        return await self._client._request_json(
            "POST", f"/agents/access/chats/{session}/share/refresh"
        )

    async def share_people(self, q: str | None = None) -> list[dict[str, Any]]:
        """Find workspace members to share a chat with, by name or email.

        Args:
            q: Part of a name or email (up to 100 characters). Leave unset to list members.

        Returns:
            List of dicts with ``id``, ``name``, ``email`` and ``kind`` (``builder`` or
            ``ask``).
        """
        params = _given(q=q)
        return await self._client._request_list("GET", "/agents/access/share-people", params=params)

    async def chart_excel(
        self,
        title: str,
        columns: list[dict[str, Any]],
        rows: list[dict[str, Any]],
        chart: dict[str, Any] | None = None,
        source: str | None = None,
        total: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Make a chat chart's table into a formatted Excel workbook (binary).

        The server formats the table sent here and reads no data. The workbook has a Data
        sheet with the title, header, rows, total and source line, and a Chart sheet with a
        native chart when ``chart`` is given. A percent column holds fractions. The result is
        a binary artifact: ``{"content_type", "size_bytes", "sha256", "content_base64"}``.

        Args:
            title: The workbook title.
            columns: The columns, each ``{"key": ..., "label": ..., "kind": "text" |
                "number" | "date" | "percent"}``.
            rows: The rows, each a dict keyed by the column keys.
            chart: A native chart for the Chart sheet: ``{"kind": "bar" | "line" | "area" |
                "pie", "category": <column key>, "series": [<column key>, ...]}``.
            source: The source line under the table.
            total: The total row, keyed by the column keys.

        Returns:
            The binary artifact dict described above.

        Raises:
            MammothValidationError: If ``title`` is empty or ``columns`` is not a list.
        """
        if not isinstance(columns, list) or not columns:
            raise MammothValidationError(ERR_LIST_REQUIRED.format("columns"))
        body: dict[str, Any] = {
            "title": _require_text("title", title),
            "columns": columns,
            "rows": rows,
        }
        body.update(_given(chart=chart, source=source, total=total))
        return await self._client._request_binary("POST", "/agents/access/chart-excel", json=body)

    # ------------------------------------------------------------------ alerts

    async def alert_list(self) -> list[dict[str, Any]]:
        """List the caller's alerts, newest first, each with its table's name.

        Returns:
            List of dicts, each with an ``alert`` and its table's name.
        """
        return await self._client._request_list("GET", "/agents/access/alerts")

    async def alert_create(
        self,
        when: str,
        condition: dict[str, Any],
        name: str | None = None,
        channels: list[str] | None = None,
        created_from: str | None = None,
    ) -> dict[str, Any]:
        """Keep an alert: it is checked each time its table refreshes.

        Args:
            when: The alert in a sentence (1 to 300 characters).
            condition: The condition. Needs ``file_id`` and ``date_column``; may have
                ``fn`` (``sum``, ``avg``, ``count``, ``min``, ``max``), ``column``, ``each``,
                ``filters`` (a list of ``{"column": ..., "value": ...}``), ``grain`` (``day``,
                ``week``, ``month``, ``quarter``, ``year``), ``rule`` (``falls_by``,
                ``rises_by``, ``moves_by``, ``above``, ``below``, ``far_below``,
                ``far_above``), ``amount`` and ``unit`` (``percent`` or ``number``). Use
                :meth:`alert_draft` to get one from a sentence.
            name: A name for the alert (up to 80 characters).
            channels: Where it tells the caller: ``"email"``, ``"slack"``.
            created_from: Where it was made: ``chat``, ``block``, ``digest``, ``tab`` (the
                server's default) or ``agent``.

        Returns:
            Dict with the kept ``alert``.

        Raises:
            MammothValidationError: If ``when`` is empty, or ``channels`` or ``created_from``
                has a value the server does not list.
        """
        body = _alert_body(when, condition, name, channels, created_from)
        return await self._client._request_json("POST", "/agents/access/alerts", json=body)

    async def alert_draft(
        self,
        intent: str | None = None,
        session_id: str | None = None,
        block_id: str | None = None,
        view_id: int | None = None,
        command: str | None = None,
        column: str | None = None,
        fn: str | None = None,
    ) -> dict[str, Any]:
        """Draft an alert to confirm, from a sentence, a chat's latest answer, a block or a view.

        The condition comes from the query that answered the chat or the block, or from the
        caller's tables for a sentence. The preview shows its value now and the full periods
        it would have fired on. The server answers 422 when there is nothing to watch. It
        keeps nothing: confirm the draft with :meth:`alert_create`.

        Args:
            intent: What to watch, in a sentence.
            session_id: Draft from this chat's latest answer.
            block_id: Draft from this block of the Today page.
            view_id: Draft from a view's number.
            command: A command the draft should follow.
            column: The column to watch.
            fn: How to total it: ``sum`` (the server's default), ``avg``, ``count``, ``min``
                or ``max``.

        Returns:
            Dict with the drafted ``condition``, the preview and ``asked_window``.

        Raises:
            MammothValidationError: If ``fn`` is not one the server lists.
        """
        if fn is not None:
            _require_one_of("fn", fn, VALID_ALERT_FUNCTIONS)
        body = _given(
            intent=intent,
            session_id=session_id,
            block_id=block_id,
            view_id=view_id,
            command=command,
            column=column,
            fn=fn,
        )
        return await self._client._request_json("POST", "/agents/access/alerts/draft", json=body)

    async def alert_preview(
        self,
        file_id: int,
        date_column: str,
        fn: str | None = None,
        column: str | None = None,
        each: str | None = None,
        filters: list[dict[str, str]] | None = None,
        grain: str | None = None,
        rule: str | None = None,
        amount: float | None = None,
        unit: str | None = None,
    ) -> dict[str, Any]:
        """Preview a condition: its sentence, its value now and the full periods it would fire on.

        It keeps nothing.

        Args:
            file_id: The table's file (datasource) id.
            date_column: The date column the periods run by.
            fn: ``sum`` (the server's default), ``avg``, ``count``, ``min`` or ``max``.
            column: The column to total.
            each: A column to watch each value of separately.
            filters: Rows to watch, each ``{"column": ..., "value": ...}``.
            grain: ``day``, ``week`` (default), ``month``, ``quarter`` or ``year``.
            rule: ``falls_by`` (default), ``rises_by``, ``moves_by``, ``above``, ``below``,
                ``far_below`` or ``far_above``.
            amount: The size of the change or the limit.
            unit: ``percent`` (default) or ``number``.

        Returns:
            Dict with the ``bars`` (each period and whether it fired), ``before`` and the
            change now.

        Raises:
            MammothValidationError: If ``file_id`` is not a positive integer, ``date_column``
                is empty, or an enum field has a value the server does not list.
        """
        body = _alert_condition(
            file_id, date_column, fn, column, each, filters, grain, rule, amount, unit
        )
        return await self._client._request_json("POST", "/agents/access/alerts/preview", json=body)

    async def alert_update(
        self,
        alert_id: str,
        when: str,
        condition: dict[str, Any],
        name: str | None = None,
        channels: list[str] | None = None,
        created_from: str | None = None,
    ) -> dict[str, Any]:
        """Change an alert's intent, condition, name or where it tells the caller.

        The server replaces the whole alert, so send the ``when`` and ``condition`` again.

        Args:
            alert_id: The alert id.
            when: The alert in a sentence (1 to 300 characters).
            condition: The condition, as for :meth:`alert_create`.
            name: A name for the alert (up to 80 characters).
            channels: Where it tells the caller: ``"email"``, ``"slack"``.
            created_from: Where it was made: ``chat``, ``block``, ``digest``, ``tab`` or
                ``agent``.

        Returns:
            Dict with the changed ``alert``.

        Raises:
            MammothValidationError: If ``alert_id`` or ``when`` is empty, or ``channels`` or
                ``created_from`` has a value the server does not list.
        """
        alert = _require_id("alert_id", alert_id)
        body = _alert_body(when, condition, name, channels, created_from)
        return await self._client._request_json("PUT", f"/agents/access/alerts/{alert}", json=body)

    async def alert_delete(self, alert_id: str) -> dict[str, Any]:
        """Delete an alert.

        Args:
            alert_id: The alert id.

        Returns:
            Empty dict (the server answers 204).

        Raises:
            MammothValidationError: If ``alert_id`` is empty.
        """
        alert = _require_id("alert_id", alert_id)
        return await self._client._request_json("DELETE", f"/agents/access/alerts/{alert}")

    async def alert_pause(self, alert_id: str, days: int) -> dict[str, Any]:
        """Pause an alert for some days, or resume it with 0.

        Args:
            alert_id: The alert id.
            days: Days to pause for, 1 to 90. 0 resumes the alert.

        Returns:
            Dict with the changed ``alert``.

        Raises:
            MammothValidationError: If ``alert_id`` is empty or ``days`` is not a whole
                number from 0 to 90.
        """
        alert = _require_id("alert_id", alert_id)
        if (
            isinstance(days, bool)
            or not isinstance(days, int)
            or not 0 <= days <= ALERT_PAUSE_MAX_DAYS
        ):
            raise MammothValidationError(ERR_PAUSE_DAYS.format(days))
        return await self._client._request_json(
            "POST", f"/agents/access/alerts/{alert}/pause", json={"days": days}
        )

    # ------------------------------------------------------------------ reports

    async def report_list(self) -> list[dict[str, Any]]:
        """List the caller's scheduled reports, newest first, with each next run.

        Returns:
            List of dicts, each with a ``report`` and its ``next_run``.
        """
        return await self._client._request_list("GET", "/agents/access/reports")

    async def report_act(self, report_id: str, action: str) -> list[dict[str, Any]]:
        """Start, pause, resume or stop one of the caller's reports.

        Args:
            report_id: The report id.
            action: ``"start"``, ``"pause"``, ``"resume"`` or ``"stop"``.

        Returns:
            The caller's reports after the change, as :meth:`report_list` reads them.

        Raises:
            MammothValidationError: If ``report_id`` is empty or ``action`` is not one the
                server lists.
        """
        report = _require_id("report_id", report_id)
        _require_one_of("action", action, VALID_REPORT_ACTIONS)
        return await self._client._request_list(
            "POST", f"/agents/access/reports/{report}/act", json={"action": action}
        )


def _alert_condition(
    file_id: int,
    date_column: str,
    fn: str | None,
    column: str | None,
    each: str | None,
    filters: list[dict[str, str]] | None,
    grain: str | None,
    rule: str | None,
    amount: float | None,
    unit: str | None,
) -> dict[str, Any]:
    """Build an alert condition, checking the enum fields.

    Args:
        file_id: The table's file (datasource) id.
        date_column: The date column the periods run by.
        fn: How to total the column.
        column: The column to total.
        each: A column to watch each value of separately.
        filters: Rows to watch.
        grain: The period length.
        rule: The kind of change that fires the alert.
        amount: The size of the change or the limit.
        unit: ``percent`` or ``number``.

    Returns:
        The condition with the fields given.

    Raises:
        MammothValidationError: If ``file_id`` is not a positive integer, ``date_column`` is
            empty or an enum field has a value the server does not list.
    """
    for name, value, allowed in (
        ("fn", fn, VALID_ALERT_FUNCTIONS),
        ("grain", grain, VALID_ALERT_GRAINS),
        ("rule", rule, VALID_ALERT_RULES),
        ("unit", unit, VALID_ALERT_UNITS),
    ):
        if value is not None:
            _require_one_of(name, value, allowed)
    body: dict[str, Any] = {
        "file_id": _require_positive("file_id", file_id),
        "date_column": _require_text("date_column", date_column),
    }
    body.update(
        _given(
            fn=fn,
            column=column,
            each=each,
            filters=filters,
            grain=grain,
            rule=rule,
            amount=amount,
            unit=unit,
        )
    )
    return body


def _alert_body(
    when: str,
    condition: dict[str, Any],
    name: str | None,
    channels: list[str] | None,
    created_from: str | None,
) -> dict[str, Any]:
    """Build the body that creates or replaces an alert.

    Args:
        when: The alert in a sentence.
        condition: The condition.
        name: A name for the alert.
        channels: Where it tells the caller.
        created_from: Where it was made.

    Returns:
        The request body with the fields given.

    Raises:
        MammothValidationError: If ``when`` is empty, or ``channels`` or ``created_from`` has
            a value the server does not list.
    """
    for channel in channels or []:
        _require_one_of("channels", channel, VALID_ALERT_CHANNELS)
    if created_from is not None:
        _require_one_of("created_from", created_from, VALID_ALERT_ORIGINS)
    body: dict[str, Any] = {"when": _require_text("when", when), "condition": condition}
    body.update(_given(name=name, channels=channels, created_from=created_from))
    return body
