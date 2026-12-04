"""The evaluated numbers of a board a write just built or changed.

``dashboard v3 generate`` and ``dashboard chat edit`` return card and tile
*definitions*; the numbers are only produced when the board's baked
descriptors are evaluated. Without them an agent cannot tell a KPI that reads
21.9% from one that reads 14.9%, and reports what it has not seen.

The bake binds every KPI card (``<page>:kpi:<n>``) and every added tile
(``<page>:add:<key>``) to descriptor ids (``canvas get`` ``meta.figures``).
:func:`board_values` reads that binding and evaluates the ids in ONE
``dashboard descriptor-data`` call -- the backend's own evaluation of the
already-baked descriptors, not a recomputation here.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

CANVAS_GET = "mammoth.api.dashboards.DashboardsAPI.canvas_get"
DESCRIPTOR_DATA = "mammoth.api.dashboards.DashboardsAPI.descriptor_data"

#: Rows of a grouped tile kept per series; ``row_count`` says how many there are.
TILE_ROW_CAP = 10
#: ``dashboard get --all-rows``: every row of each tile, not the first :data:`TILE_ROW_CAP`.
ALL_ROWS_FLAG = "--all-rows"
_KINDS = {"kpi": "kpi", "add": "tile"}
_API_SUFFIX = "/api/v2"


def _dump(value: Any) -> Any:
    return value.model_dump(mode="json") if hasattr(value, "model_dump") else value


def dashboard_link(base_url: str, workspace_id: int, dashboard_id: int) -> str:
    """The web app address of a v3 board, from the API base url.

    The web app routes by hash: without ``#/`` the address is a 404 (UQA-RT2-04).
    """
    origin = base_url.rstrip("/")
    origin = origin[: -len(_API_SUFFIX)] if origin.endswith(_API_SUFFIX) else origin
    return f"{origin}/#/workspaces/{workspace_id}/publish/{dashboard_id}"


def figure_bindings(canvas_doc: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Every KPI card and tile with the descriptor ids that carry its number.

    Returns ``{"figure", "kind", "label", "descriptors": {series: id}}`` in
    figure order. Detail tables and filter controls are not numbers and are
    left out. A card's ``period`` and ``filters`` are its value's own; its other
    series (the previous period, the sparkline) keep theirs in ``series_filters``.
    """
    meta = canvas_doc.get("meta")
    figures = meta.get("figures") if isinstance(meta, Mapping) else None
    if not isinstance(figures, Mapping):
        return []
    labels = _labels(canvas_doc)
    axes = _tile_axes(canvas_doc)
    periods = _periods(meta)
    filters = _tile_filters(meta)
    series_filters = _card_series_filters(meta)
    bindings: list[dict[str, Any]] = []
    for figure, entry in figures.items():
        parts = str(figure).split(":")
        kind = _KINDS.get(parts[1]) if len(parts) == 3 else None
        descriptors = entry.get("descriptors") if isinstance(entry, Mapping) else None
        if kind is None or not isinstance(descriptors, Mapping) or not descriptors:
            continue
        bindings.append(
            {
                "figure": str(figure),
                "kind": kind,
                "label": labels.get(str(figure)),
                "descriptors": {str(name): str(did) for name, did in descriptors.items()},
                "axis": axes.get(str(figure)),
                "period": periods.get(str(figure)),
                "filters": filters.get(str(figure)),
                "series_filters": series_filters.get(str(figure), {}),
            }
        )
    return bindings


def _periods(meta: Any) -> dict[str, str]:
    """The board period each figure counts (``"June 2011"``), from its bake receipt: a
    board period scopes every card and tile not bucketed by its date (UQA-RT9-03)."""
    receipts = meta.get("receipts") if isinstance(meta, Mapping) else None
    if not isinstance(receipts, Mapping):
        return {}
    periods = {
        str(figure): _period_of(_shown_receipt(str(figure), receipt))
        for figure, receipt in receipts.items()
    }
    return {figure: period for figure, period in periods.items() if period}


_OPERATORS = {"eq": "=", "neq": "!=", "gt": ">", "gte": ">=", "lt": "<", "lte": "<="}


def _tile_filters(meta: Any) -> dict[str, list[str]]:
    """The filters each figure's author set (``["hub = Zaragoza"]``), from its bake receipt.

    The board period is not here: it is the figure's ``period``.
    """
    receipts = meta.get("receipts") if isinstance(meta, Mapping) else None
    if not isinstance(receipts, Mapping):
        return {}
    filters = {
        str(figure): _filters_of(_shown_receipt(str(figure), receipt))
        for figure, receipt in receipts.items()
    }
    return {figure: texts for figure, texts in filters.items() if texts}


def _is_card(figure: str) -> bool:
    parts = figure.split(":")
    return len(parts) == 3 and _KINDS.get(parts[1]) == "kpi"


def _shown_receipt(figure: str, receipt: Any) -> Any:
    """The part of a receipt that scopes the number shown: a card's value series alone.

    A card with a comparison bakes ``value``, ``prev`` and ``spark``; joining their filters
    made the card look filtered to two windows at once (PRD-3699).
    """
    series = receipt.get("series") if isinstance(receipt, Mapping) else None
    if not _is_card(figure) or not isinstance(series, Mapping) or "value" not in series:
        return receipt
    return {"series": {"value": series["value"]}}


def _card_series_filters(meta: Any) -> dict[str, dict[str, list[str]]]:
    """The filters of each card's other series: ``{figure: {"prev": ["..."]}}``."""
    receipts = meta.get("receipts") if isinstance(meta, Mapping) else None
    found: dict[str, dict[str, list[str]]] = {}
    for figure, receipt in receipts.items() if isinstance(receipts, Mapping) else ():
        series = receipt.get("series") if isinstance(receipt, Mapping) else None
        if not _is_card(str(figure)) or not isinstance(series, Mapping):
            continue
        found[str(figure)] = {
            str(name): _filters_of({"series": {name: entry}})
            for name, entry in series.items()
            if name != "value"
        }
    return found


def _filters_of(receipt: Any) -> list[str]:
    series = receipt.get("series") if isinstance(receipt, Mapping) else None
    entries = series.values() if isinstance(series, Mapping) else ()
    texts: list[str] = []
    for entry in entries:
        for filter_ in entry.get("filters") or () if isinstance(entry, Mapping) else ():
            term = filter_.get("term") if isinstance(filter_, Mapping) else None
            if filter_.get("origin") == "period" or not isinstance(term, Mapping):
                continue
            op = str(term.get("op"))
            text = f"{term.get('field')} {_OPERATORS.get(op, op)} {term.get('value')}"
            if text not in texts:
                texts.append(text)
    return texts


def _period_of(receipt: Any) -> str | None:
    series = receipt.get("series") if isinstance(receipt, Mapping) else None
    entries = series.values() if isinstance(series, Mapping) else ()
    terms = [t for e in entries if isinstance(e, Mapping) for t in e.get("filters") or ()]
    for term in terms:
        if isinstance(term, Mapping) and term.get("origin") == "period":
            return str(term.get("label") or term.get("month"))
    return None


def _pages(canvas_doc: Mapping[str, Any]) -> list[tuple[str, Mapping[str, Any]]]:
    """``(page id, page)`` for the canvas's first page and each of its ``pages``."""
    canvas = canvas_doc.get("canvas")
    if not isinstance(canvas, Mapping):
        return []
    pages = [("p1", canvas)]
    for page in canvas.get("pages") or []:
        if isinstance(page, Mapping) and isinstance(page.get("id"), str):
            pages.append((page["id"], page))
    return pages


def pages_without_values(
    canvas_doc: Mapping[str, Any], bindings: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """The pages that have cards or tiles but no figure bound to a descriptor.

    Values used to cover the first page only on a two-page board, with nothing saying the
    second was left out (mammothsdk#442).

    Args:
        canvas_doc: The ``canvas get`` payload.
        bindings: :func:`figure_bindings` of it.

    Returns:
        ``{"page", "title"}`` for each such page, in canvas order.
    """
    bound = {str(binding["figure"]).split(":")[0] for binding in bindings}
    skipped: list[dict[str, Any]] = []
    for page_id, page in _pages(canvas_doc):
        focus = page.get("focus")
        has_cards = isinstance(focus, Mapping) and bool(focus.get("kpis"))
        if (has_cards or page.get("added")) and page_id not in bound:
            skipped.append({"page": page_id, "title": page.get("title")})
    return skipped


def _tile_axes(canvas_doc: Mapping[str, Any]) -> dict[str, tuple[str, frozenset[str]]]:
    """``figure id -> (axis field, measure names)`` for each tile grouped by a date or a
    dimension: what an evaluated row must carry besides its numbers to be drawn."""
    axes: dict[str, tuple[str, frozenset[str]]] = {}
    for page_id, page in _pages(canvas_doc):
        for index, tile in enumerate(page.get("added") or []):
            if not isinstance(tile, Mapping):
                continue
            bucket = tile.get("date_bucket")
            axis = bucket.get("field") if isinstance(bucket, Mapping) else tile.get("dim")
            if isinstance(axis, str) and axis:
                key = tile.get("id") or index
                axes[f"{page_id}:add:{key}"] = (axis, _measures(tile))
    return axes


def _measures(tile: Mapping[str, Any]) -> frozenset[str]:
    encoding = tile.get("encoding")
    series = encoding.get("series") if isinstance(encoding, Mapping) else None
    named = [tile.get("measure"), tile.get("measure2")]
    named += [item.get("measure") for item in series or [] if isinstance(item, Mapping)]
    return frozenset(name for name in named if isinstance(name, str))


def _labels(canvas_doc: Mapping[str, Any]) -> dict[str, str]:
    """``figure id -> title`` for the cards and tiles the canvas names, best effort."""
    labels: dict[str, str] = {}
    for page_id, page in _pages(canvas_doc):
        focus = page.get("focus")
        kpis = focus.get("kpis") if isinstance(focus, Mapping) else None
        for index, card in enumerate(kpis or []):
            _put_label(labels, f"{page_id}:kpi:{index}", card, ("label", "title"))
        for index, tile in enumerate(page.get("added") or []):
            key = tile.get("id") if isinstance(tile, Mapping) and tile.get("id") else index
            _put_label(labels, f"{page_id}:add:{key}", tile, ("title", "label"))
    return labels


def _put_label(labels: dict[str, str], figure: str, item: Any, fields: tuple[str, ...]) -> None:
    if not isinstance(item, Mapping):
        return
    for field in fields:
        if isinstance(item.get(field), str) and item[field]:
            labels[figure] = item[field]
            return


def results_of(evaluated: Any) -> Mapping[str, Any] | None:
    """The ``{descriptor_id: {status, value|data}}`` map of a descriptor-data result."""
    evaluated = _dump(evaluated)
    for candidate in (evaluated, _get(evaluated, "response"), _get(evaluated, "result")):
        results = _get(candidate, "results")
        if isinstance(results, Mapping):
            return results
    return None


def _get(value: Any, key: str) -> Any:
    return value.get(key) if isinstance(value, Mapping) else None


def _entry_values(entry: Any, row_cap: int | None = TILE_ROW_CAP) -> dict[str, Any]:
    """One evaluated descriptor as ``{value}`` or ``{rows, row_count}``, or its error.

    ``row_cap`` None keeps every row (``dashboard get --all-rows``).
    """
    if not isinstance(entry, Mapping):
        return {"error": "no result"}
    if entry.get("status") not in (None, "success"):
        return {"status": entry.get("status"), "error": entry.get("error")}
    if "value" in entry:
        return {"value": entry["value"]}
    rows = entry.get("data")
    if isinstance(rows, list):
        return {"rows": rows if row_cap is None else rows[:row_cap], "row_count": len(rows)}
    return {"error": "no value or rows in the result"}


def _drawable(entry: dict[str, Any], axis: tuple[str, frozenset[str]] | None) -> dict[str, Any]:
    """*entry*, or an error when a grouped tile's rows carry only its measures: the
    grouping was lost and the chart has no axis to draw (UQA-RT2-05)."""
    if axis is not None and "value" in entry:
        # A tile bucketed by a date or a dim that bakes ONE total has no series to draw:
        # a bar needs a dim, a trend is a line (UQA-RT10-03).
        return {
            "error": (
                f"the tile evaluates to one total, not a series by {axis[0]},"
                " so it draws nothing"
            )
        }
    rows = entry.get("rows")
    if axis is None or not rows:
        return entry
    field, measures = axis
    if all(isinstance(row, Mapping) and set(row) <= measures for row in rows):
        return {"error": f"the rows carry no {field} values, so this chart draws nothing"}
    return entry


def attach_values(
    bindings: list[dict[str, Any]],
    results: Mapping[str, Any],
    row_cap: int | None = TILE_ROW_CAP,
) -> list[dict[str, Any]]:
    """Fill each figure with the evaluated numbers of its descriptors.

    A card always has its number at the top level; its previous period and sparkline, when
    it has them, are under ``series`` with the filters they count under.

    Args:
        bindings: :func:`figure_bindings` of the canvas.
        results: The evaluated descriptors by id.
        row_cap: The rows kept per tile; None keeps them all.

    Returns:
        One entry per figure, in the order of ``bindings``.
    """
    values: list[dict[str, Any]] = []
    for binding in bindings:
        series = {
            name: _drawable(_entry_values(results.get(did), row_cap), binding["axis"])
            for name, did in binding["descriptors"].items()
        }
        item = {
            key: binding[key]
            for key in ("figure", "kind", "label", "period", "filters")
            if binding[key]
        }
        if binding["kind"] == "kpi":
            item.update(series.pop("value", {}))
            for name, texts in binding["series_filters"].items():
                if texts and name in series:
                    series[name]["filters"] = texts
        if series:
            item["series"] = series
        values.append(item)
    return values


def board_style(canvas_doc: Any) -> dict[str, Any] | None:
    """The board's theme and light/dark mode from its canvas, or None when it names neither.

    The theme was readable only from a screenshot of the editor (mammothsdk#419).

    Args:
        canvas_doc: The canvas read (``{"canvas": {...}}`` or the canvas itself).

    Returns:
        ``{"style_id", "mode"}`` with what the canvas carries, or None.
    """
    if not isinstance(canvas_doc, Mapping):
        return None
    inner = canvas_doc.get("canvas")
    canvas = inner if isinstance(inner, Mapping) else canvas_doc
    style = {key: canvas.get(key) for key in ("style_id", "mode") if canvas.get(key)}
    return style or None


def board_values(
    service: Any, dashboard_id: int, row_cap: int | None = TILE_ROW_CAP
) -> dict[str, Any]:
    """The evaluated KPI and tile numbers of ``dashboard_id`` (one descriptor-data call).

    Each tile keeps its first ``row_cap`` rows (None: all of them) and its ``row_count``.

    Never raises for a board that will not evaluate: the write already
    happened, so a failed read comes back as ``{"unavailable": reason}``
    instead of hiding it or failing the write.
    """
    try:
        canvas_doc = _dump(service.call(CANVAS_GET, dashboard_id=dashboard_id))
        style = board_style(canvas_doc)
        bindings = figure_bindings(canvas_doc if isinstance(canvas_doc, Mapping) else {})
        if not bindings:
            unbound: dict[str, Any] = {
                "unavailable": "the canvas has no KPI or tile bound to a descriptor"
            }
            return {**unbound, "style": style} if style else unbound
        ids = sorted({did for binding in bindings for did in binding["descriptors"].values()})
        body = {"params": {"descriptor_ids": ids}}
        evaluated = service.wait_if_job(
            _dump(service.call(DESCRIPTOR_DATA, dashboard_id=dashboard_id, body=body))
        )
        results = results_of(evaluated)
        if results is None:
            return {"unavailable": "descriptor-data returned no results"}
        out: dict[str, Any] = {"values": attach_values(bindings, results, row_cap)}
        if style:
            out["style"] = style
        skipped = pages_without_values(canvas_doc, bindings)
        if skipped:
            out["pages_not_evaluated"] = skipped
            out["note"] = (
                "These pages have cards or tiles but the bake bound none of them to a "
                "number, so their values are not shown. Read them in the app, or run "
                f"mammoth dashboard get {dashboard_id} again once the page has baked."
            )
        return out
    except Exception as exc:  # noqa: BLE001 -- the write already succeeded
        return {"unavailable": getattr(exc, "message", None) or str(exc)}
