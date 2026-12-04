"""Checks around ``dashboard canvas save`` and the other layout writes.

What a raw canvas write gets wrong without them:

* A canvas read before a sync names the table the board read then. A sync re-pins the
  board to a new table item for the same view, so a save built from the old read points
  the board back at a table without the new columns, and the bake fails with "unknown
  column" (A967). :func:`with_fresh_tables` puts the board's current table item ids back.
* A page on a view the board does not read needs a ``table_item_id`` only the server
  makes (A1045). :func:`unpinned_table_warning` names ``pages add``, which pins it.
* A board reads at most five tables (``4GENR001``), found only when the save fails
  (A1201). :func:`table_count_warning` says so before the save.
* A KPI or column ``polarity`` takes ``normal`` or ``inverse`` only, and the server's
  refusal does not list them (A1201). :func:`check_polarity` refuses before the save.
* Auto-publish republishes data refreshes only: a layout change stays in the draft and
  readers keep seeing the last published layout (A462). :func:`publish_pending_warning`
  says so and names the publish command.
"""

from __future__ import annotations

import copy
from typing import Any

from mammoth_cli.errors.envelope import CODE_INVALID_ARGUMENT, EXIT_USAGE, CliError

CANVAS_GET = "mammoth.api.dashboards.DashboardsAPI.canvas_get"
DASHBOARD_GET = "mammoth.api.dashboards.DashboardsAPI.get"

#: The tables a board may read; a personal board (an Ask canvas) may read 12.
MAX_TABLES = 5

#: Layout writes that leave the published board as it was.
LAYOUT_WRITES = frozenset({"dashboard.canvas.save", "dashboard.pages.add", "dashboard.chat.edit"})


#: The values the server's ``Polarity`` takes (``contracts/profile.py``).
POLARITIES = ("normal", "inverse")


def _dump(value: Any) -> Any:
    return value.model_dump(mode="json") if hasattr(value, "model_dump") else value


def _canvas_of(kwargs: dict[str, Any]) -> dict[str, Any] | None:
    body = kwargs.get("body")
    params = body.get("params") if isinstance(body, dict) else None
    canvas = params.get("canvas") if isinstance(params, dict) else None
    return canvas if isinstance(canvas, dict) else None


def _dataset_refs(canvas: dict[str, Any]) -> list[dict[str, Any]]:
    """Return the board's dataset ref and each page's own, in order."""
    refs = [canvas["dataset"]] if isinstance(canvas.get("dataset"), dict) else []
    for page in canvas.get("pages") or []:
        if isinstance(page, dict) and isinstance(page.get("dataset"), dict):
            refs.append(page["dataset"])
    return refs


def _table_key(ref: dict[str, Any]) -> str | None:
    """Name the table a ref reads, as the server groups them (``dv:``/``snap:``)."""
    if ref.get("snapshot_id") is not None:
        return f"snap:{ref['snapshot_id']}"
    if ref.get("dataview_id") is not None:
        return f"dv:{ref['dataview_id']}"
    return None


def with_fresh_tables(
    service: Any, dashboard_id: int, kwargs: dict[str, Any]
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Point each view the saved canvas reads at the board's current table item.

    The dataview id is stable across a sync and the table item id is not, so a ref whose
    view the board still reads takes the board's table item id for that view. A ref on a
    view the board does not read (a deliberate re-point) is left alone.

    Args:
        service: The session service.
        dashboard_id: The board being saved.
        kwargs: The bound ``canvas_save`` arguments (``body.params.canvas``).

    Returns:
        The arguments to send, and one ``{dataview_id, from, to}`` per ref changed.
    """
    canvas = _canvas_of(kwargs)
    if canvas is None:
        return kwargs, []
    current = _canvas_of(
        {"body": {"params": _dump(service.call(CANVAS_GET, dashboard_id=dashboard_id))}}
    )
    if current is None:
        return kwargs, []
    items = {
        ref["dataview_id"]: ref["table_item_id"]
        for ref in _dataset_refs(current)
        if ref.get("dataview_id") is not None and ref.get("table_item_id") is not None
    }
    sent = copy.deepcopy(kwargs)
    changed: list[dict[str, Any]] = []
    for ref in _dataset_refs(_canvas_of(sent) or {}):
        view, item = ref.get("dataview_id"), ref.get("table_item_id")
        fresh = items.get(view)
        if ref.get("snapshot_id") is None and fresh is not None and item != fresh:
            ref["table_item_id"] = fresh
            changed.append({"dataview_id": view, "from": item, "to": fresh})
    return sent, changed


def refreshed_note(changed: list[dict[str, Any]]) -> str:
    """Return the sentence that reports the table item ids :func:`with_fresh_tables` set.

    Args:
        changed: Its ``{dataview_id, from, to}`` list, not empty.

    Returns:
        One sentence naming each view.
    """
    views = ", ".join(f"view {c['dataview_id']}: {c['from']} -> {c['to']}" for c in changed)
    return (
        "The canvas named a table the board no longer reads (it was read before a sync), "
        f"so the save uses the board's current table ({views})."
    )


def table_count_warning(kwargs: dict[str, Any]) -> dict[str, Any] | None:
    """Warn when the saved canvas reads more tables than a board may.

    Args:
        kwargs: The bound ``canvas_save`` arguments.

    Returns:
        A ``too_many_tables`` warning, or None when the canvas reads five or fewer.
    """
    canvas = _canvas_of(kwargs)
    if canvas is None:
        return None
    tables = list(dict.fromkeys(k for k in map(_table_key, _dataset_refs(canvas)) if k))
    if len(tables) <= MAX_TABLES:
        return None
    return {
        "issue": "too_many_tables",
        "tables": tables,
        "detail": (
            f"This canvas reads {len(tables)} tables and a board may read {MAX_TABLES} "
            "(a personal Ask canvas 12): the save is refused with 4GENR001. Put fewer "
            "tables on the board's pages, or join or stack them into one view first."
        ),
    }


def unpinned_table_warning(kwargs: dict[str, Any], dashboard_id: int) -> dict[str, Any] | None:
    """Warn about a page put on a view the board does not read yet (A1045).

    A dataset ref needs the ``table_item_id`` the server pins for its view, and only the
    server makes one: :func:`with_fresh_tables` fills it for views the board already reads.
    ``dashboard pages add`` with ``dataset: {dataview_id}`` pins the table itself.

    Args:
        kwargs: The bound ``canvas_save`` arguments, after :func:`with_fresh_tables`.
        dashboard_id: The board being saved.

    Returns:
        A ``table_not_pinned`` warning naming the views, or None.
    """
    canvas = _canvas_of(kwargs)
    views = [
        ref["dataview_id"]
        for ref in (_dataset_refs(canvas) if canvas is not None else [])
        if ref.get("dataview_id") is not None
        and ref.get("table_item_id") is None
        and ref.get("snapshot_id") is None
    ]
    if not views:
        return None
    return {
        "issue": "table_not_pinned",
        "views": list(dict.fromkeys(views)),
        "detail": (
            "A page reads a view the board does not read yet, and its dataset has no "
            "table_item_id, which only the server makes. Add that page with "
            f"mammoth dashboard pages add {dashboard_id} --confirm {dashboard_id} --yes "
            '(body.params.pages[].dataset: {"dataview_id": VIEW_ID}), which pins the table.'
        ),
    }


def publish_pending_warning(service: Any, dashboard_id: int) -> dict[str, Any] | None:
    """Warn when a published board's layout change is not live yet.

    Args:
        service: The session service.
        dashboard_id: The board just changed.

    Returns:
        A ``layout_not_published`` warning, or None when there is nothing to publish,
        the board was never published, or it cannot be read: the write already landed,
        so a failed read must not turn it into an error.
    """
    try:
        board = _dump(service.call(DASHBOARD_GET, dashboard_id=dashboard_id))
    except CliError:
        return None
    if not isinstance(board, dict) or not board.get("was_published"):
        return None
    if not board.get("is_publish_presentation_pending"):
        return None
    command = (
        f"mammoth dashboard action {dashboard_id} --input "
        '\'{"action": "publish-presentation"}\' --yes'
    )
    return {
        "issue": "layout_not_published",
        "command": command,
        "detail": (
            "Readers still see the last published layout: this change is in the draft. "
            "Auto-publish republishes data refreshes only. Publish it when the user asks: "
            f"{command}"
        ),
    }


def _bad_polarities(node: Any, path: str) -> list[str]:
    """Return ``path=value`` for each ``polarity`` under ``node`` the server refuses."""
    found: list[str] = []
    if isinstance(node, dict):
        for key, value in node.items():
            here = f"{path}.{key}" if path else str(key)
            if key == "polarity" and value is not None and value not in POLARITIES:
                found.append(f"{here}={value!r}")
            else:
                found.extend(_bad_polarities(value, here))
    elif isinstance(node, list):
        for index, item in enumerate(node):
            found.extend(_bad_polarities(item, f"{path}.{index}"))
    return found


def check_polarity(kwargs: dict[str, Any]) -> None:
    """Refuse a canvas whose ``polarity`` is not ``normal`` or ``inverse``.

    Args:
        kwargs: The bound ``canvas_save`` arguments.

    Raises:
        CliError: ``invalid_argument`` naming each bad value and the allowed ones.
    """
    bad = _bad_polarities(_canvas_of(kwargs), "canvas")
    if not bad:
        return
    raise CliError(
        code=CODE_INVALID_ARGUMENT,
        message=f"polarity must be one of {', '.join(POLARITIES)}; got {', '.join(bad)}.",
        exit_status=EXIT_USAGE,
        hint=(
            "normal: higher is better (the default). inverse: lower is better (a cost, churn,"
            " a discount). Nothing was saved."
        ),
        details={"allowed": list(POLARITIES), "invalid": bad},
    )
