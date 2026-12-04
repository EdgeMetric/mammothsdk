"""Check a dashboard against what its data holds, after each authoring step.

The skill tells an agent to put the money on the board and to decide on
blanks, but an agent that authors the canvas directly never reads that part
(cold-agent eval, CLI 2.0.40: counts only, blanks undecided). The check runs
where the agent already looks: the result of ``create-blank``, ``canvas
save`` and ``pages add``. It uses the column profile the dashboard backend
computes for the canvas (``plan.hints._profiles``), so it costs one read.
"""

from __future__ import annotations

import json
import re
import shlex
from collections.abc import Iterable, Mapping
from typing import Any

CANVAS_GET = "mammoth.api.dashboards.DashboardsAPI.canvas_get"

#: A dashboard reads the view's columns as of its last sync; a column added or renamed
#: later is refused on save and publish (4DASH020/4DASH023) until the board is synced, even
#: with auto-sync on (A1045). ``dashboard action ID {"action": "sync"}`` picks it up, and the
#: in-product agent may run it, unlike ``create-blank`` (A218).
NEW_COLUMN_NOTE = (
    "A dashboard sees the view's columns as of its last sync. Run each fix first, then sync "
    'the board (mammoth dashboard action DASHBOARD_ID --input \'{"action": "sync"}\' --yes) '
    "before you build on the new columns."
)
#: The same fact, for the upload result, where no dashboard exists yet.
UPLOAD_NOTE = (
    "Run these before you make a dashboard: a dashboard sees only the columns "
    "the view had when the dashboard was made."
)

_MONEY = re.compile(
    r"price|amount|revenue|sales|cost|spend|fee|income|profit|margin|total|value|gmv|arr|mrr",
    re.IGNORECASE,
)
_REVENUE = re.compile(r"revenue|sales|amount|gmv|income|total", re.IGNORECASE)
_UNIT = re.compile(r"price|rate|unit|per[_ ]", re.IGNORECASE)
_QUANTITY = re.compile(r"^(qty|quantity|units?|count|volume|pieces|items?)\b", re.IGNORECASE)
_RATE_TITLE = re.compile(r"\brate\b|%|on[- ]time|share of", re.IGNORECASE)
_MEASURE_KEYS = ("measure", "measure2", "measure_x", "measure_y", "measure_size")
_LIST_MEASURE_KEYS = ("measures", "extra_measures")


def _profiles(canvas_doc: Mapping[str, Any]) -> list[dict[str, Any]]:
    plan = canvas_doc.get("plan")
    hints = plan.get("hints") if isinstance(plan, Mapping) else None
    profiles = hints.get("_profiles") if isinstance(hints, Mapping) else None
    return [p for p in profiles or [] if isinstance(p, dict) and isinstance(p.get("name"), str)]


def _charts(canvas: Mapping[str, Any]) -> Iterable[tuple[Mapping[str, Any], Mapping[str, Any]]]:
    """Yield ``(container, figure)`` for every authored figure and focus."""
    containers = [canvas, *[p for p in canvas.get("pages") or [] if isinstance(p, Mapping)]]
    for container in containers:
        focus = container.get("focus")
        if isinstance(focus, Mapping):
            yield container, focus
        for figure in container.get("added") or []:
            if isinstance(figure, Mapping):
                yield container, figure


def _used(canvas: Mapping[str, Any]) -> tuple[set[str], set[str], list[tuple[str, str]]]:
    """Measures and dimensions the board uses, and ``(measure, agg)`` pairs."""
    derived = {
        str(d.get("id")): [d.get("numerator"), d.get("denominator")]
        for d in canvas.get("derived") or []
        if isinstance(d, Mapping)
    }
    measures: set[str] = set()
    dims: set[str] = set()
    aggs: list[tuple[str, str]] = []

    def add(name: Any, agg: Any) -> None:
        if not isinstance(name, str):
            return
        for part in derived.get(name, [name]):
            if isinstance(part, str):
                measures.add(part)
                aggs.append((part, str(agg or "sum").lower()))

    for _, figure in _charts(canvas):
        agg = figure.get("agg")
        for key in _MEASURE_KEYS:
            add(figure.get(key), agg)
        for key in _LIST_MEASURE_KEYS:
            for name in figure.get(key) or []:
                add(name.get("field") if isinstance(name, Mapping) else name, agg)
        for kpi in figure.get("kpis") or []:
            if isinstance(kpi, Mapping):
                add(kpi.get("field"), kpi.get("agg"))
        for key in ("dim", "col_dim", "row_dim", "series", "date_field"):
            if isinstance(figure.get(key), str):
                dims.add(figure[key])
    return measures, dims, aggs


def _counts_titled_as_rates(canvas: Mapping[str, Any]) -> list[dict[str, Any]]:
    """A KPI or tile that counts rows while its title promises a rate or a share."""
    warnings: list[dict[str, Any]] = []
    for _, figure in _charts(canvas):
        kpis = [k for k in figure.get("kpis") or [] if isinstance(k, Mapping)]
        for item in kpis or [figure]:
            title = item.get("label") or item.get("title") or figure.get("title")
            plain_count = str(item.get("agg") or "").lower() == "count"
            if isinstance(title, str) and plain_count and _RATE_TITLE.search(title):
                warnings.append(
                    {
                        "issue": "count_titled_as_rate",
                        "detail": (
                            f"'{title}' shows a count, title reads as a rate. Show the "
                            "ratio (numerator over denominator) or retitle it as a count."
                        ),
                    }
                )
    return warnings


def _no_quantity_advice(
    text_quantities: list[str], fallback: str = "chart revenue, not the sum of the price."
) -> str:
    """What to say when no numeric quantity column exists to multiply the price by."""
    if not text_quantities:
        return fallback
    return (
        f"{', '.join(text_quantities)} is not NUMERIC, so there is nothing to multiply the "
        "price by yet: convert it to NUMERIC first (mammoth view transform convert-type), "
        "then add revenue = quantity * price and chart its sum."
    )


def _math_fix(view_id: Any, dataset_id: Any, quantity: str, price: str) -> str:
    spec = json.dumps(
        {
            "dataset_id": dataset_id if dataset_id is not None else "DATASET_ID",
            "expression": f"{quantity} * {price}",
            "new_column": "revenue",
        }
    )
    return f"mammoth view transform math {view_id} --input {shlex.quote(spec)}"


def profiles_from_view(
    metadata: Iterable[Mapping[str, Any]], rows: Iterable[Mapping[str, Any]]
) -> list[dict[str, Any]]:
    """A stand-in for ``plan.hints._profiles`` from view metadata and a data page.

    A blank canvas has no profile until its first bake, so ``create-blank``
    builds one: NUMERIC columns are measures, and ``nullRate`` is the share of
    blank values in the rows given (display-name keyed).
    """
    materialised = [row for row in rows if isinstance(row, Mapping)]
    profiles: list[dict[str, Any]] = []
    for column in metadata:
        name = column.get("display_name")
        if not isinstance(name, str):
            continue
        kind = str(column.get("type") or "").upper()
        profile: dict[str, Any] = {
            "name": name,
            "type": "measure" if kind == "NUMERIC" else "date" if kind == "DATE" else "dimension",
        }
        # Only rows that carry the column count; a column the page left out
        # is unknown, not blank.
        values = [row[name] for row in materialised if name in row]
        blank = sum(1 for v in values if v is None or (isinstance(v, str) and not v.strip()))
        if blank:
            profile["nullRate"] = blank / len(values)
        profiles.append(profile)
    return profiles


def _rate(value: Any) -> float:
    """A profile rate as a float; anything that is not a number is 0."""
    return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else 0.0


def _percent(rate: float) -> str:
    """A share as a whole percent, never rounding a real share down to 0%."""
    return f"{max(round(rate * 100), 1)}%"


def review(
    canvas_doc: Any,
    dataset_id: int | None = None,
    fallback_profiles: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Return warnings about money and blanks for a canvas read.

    Args:
        canvas_doc: A ``dashboard canvas get`` payload (``canvas``, ``plan``).
        dataset_id: The view's parent dataset, for the suggested command.

    Returns:
        ``money_not_shown``, ``unit_price_summed``, ``blank_values`` and
        ``count_titled_as_rate`` records (``issue``, ``detail``, optional ``fix``); empty when none.
    """
    if not isinstance(canvas_doc, Mapping):
        return []
    canvas = canvas_doc.get("canvas")
    if not isinstance(canvas, Mapping):
        return []
    rates = _counts_titled_as_rates(canvas)
    profiles = _profiles(canvas_doc) or list(fallback_profiles or [])
    if not profiles:
        return rates
    source = canvas.get("dataset")
    view_id = source.get("dataview_id") if isinstance(source, Mapping) else None
    view_ref = view_id if view_id is not None else "VIEW_ID"
    measures, dims, aggs = _used(canvas)
    numeric = [p for p in profiles if p.get("type") == "measure"]
    unit_prices = [
        p["name"]
        for p in numeric
        if p.get("perUnit") is True or (_UNIT.search(p["name"]) and _MONEY.search(p["name"]))
    ]
    money = [
        p["name"] for p in numeric if _MONEY.search(p["name"]) and p["name"] not in unit_prices
    ]
    # "Unit Price" starts with "unit", so the quantity pattern also matches it:
    # a price or money column is never the quantity (revenue = price * price).
    quantities = [
        p["name"]
        for p in numeric
        if (p.get("semantic") == "count" or _QUANTITY.search(p["name"]))
        and p["name"] not in unit_prices
        and p["name"] not in money
    ]
    # A quantity stored as text ("N/A" in one row) cannot be multiplied yet.
    text_quantities = [
        p["name"]
        for p in profiles
        if p.get("type") != "measure"
        and _QUANTITY.search(p["name"])
        and p["name"] not in unit_prices
    ]
    warnings: list[dict[str, Any]] = []
    shows_money = any(name in measures for name in money + unit_prices)
    if (money or unit_prices) and not shows_money:
        if money:
            detail = (
                f"The view has money ({', '.join(money)}) but no chart or KPI shows it. "
                f"Add a KPI and a chart with the sum of {money[0]}."
            )
            warnings.append({"issue": "money_not_shown", "detail": detail})
        else:
            record: dict[str, Any] = {
                "issue": "money_not_shown",
                "detail": (
                    f"The view has a unit price ({', '.join(unit_prices)}) but no chart shows "
                    "money. A unit price is not revenue: "
                    + (
                        f"add revenue = {quantities[0]} * {unit_prices[0]}, then chart its sum."
                        if quantities
                        else _no_quantity_advice(text_quantities)
                    )
                ),
            }
            if quantities:
                record["fix"] = _math_fix(view_ref, dataset_id, quantities[0], unit_prices[0])
            warnings.append(record)
    summed = sorted({name for name, agg in aggs if name in unit_prices and agg == "sum"})
    if summed:
        revenue = next((name for name in money if _REVENUE.search(name)), None)
        record = {
            "issue": "unit_price_summed",
            "detail": (
                f"A chart sums the unit price {summed[0]}; that total means nothing. "
                + (
                    f"The view already has {revenue}: chart the sum of {revenue} instead."
                    if revenue
                    else (
                        f"Chart the sum of revenue = {quantities[0]} * {summed[0]} instead."
                        if quantities
                        else _no_quantity_advice(text_quantities, "Use avg, or chart revenue.")
                    )
                )
            ),
        }
        if quantities and not revenue:
            record["fix"] = _math_fix(view_ref, dataset_id, quantities[0], summed[0])
        warnings.append(record)
    shown = measures | dims
    quiet: list[dict[str, Any]] = []
    for profile in profiles:
        name = profile["name"]
        nulls = _rate(profile.get("nullRate"))
        # ``emptyRate`` is (nulls + zeros) / rows, so its excess over the null
        # rate is the share of zeros, which are values and not blanks.
        zeros = max(_rate(profile.get("emptyRate")) - nulls, 0.0)
        if nulls <= 0 and zeros <= 0:
            continue
        if shown and name not in shown:
            continue
        parts = []
        if nulls > 0:
            parts.append(f"{_percent(nulls)} of {name} is blank (null or empty)")
        if zeros > 0:
            parts.append(f"{_percent(zeros)} of {name} is 0")
        record = {
            "issue": "blank_values" if nulls > 0 else "zero_values",
            "column": name,
            "detail": "; ".join(parts) + ".",
        }
        (warnings if shown else quiet).append(record)
    return warnings + _once_per_table(quiet) + rates


def _once_per_table(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Fold the sparse-column records of a board that reads no known column into one per issue.

    A wide table where each source fills different columns has many sparse columns, and a board
    whose figures name none of them cannot say which matter: one record per issue lists them
    all instead of one warning each (mammothsdk#405). A single record stays as it is.

    Args:
        records: Per-column ``blank_values``/``zero_values`` records, in profile order.

    Returns:
        The records, with two or more of one issue folded into a record that has ``columns``.
    """
    folded: list[dict[str, Any]] = []
    for issue in dict.fromkeys(str(r["issue"]) for r in records):
        group = [r for r in records if r["issue"] == issue]
        if len(group) == 1:
            folded.extend(group)
            continue
        names = [str(r["column"]) for r in group]
        what = "blank (null or empty)" if issue == "blank_values" else "0"
        detail = (
            f"{len(names)} columns are partly {what}: {', '.join(names)}. No figure on "
            "the board reads them yet; check a column's blanks once a figure uses it."
        )
        # A blank record can also carry its column's zero rate; keep it in the fold.
        zeros = [
            part
            for r in group
            for part in str(r["detail"]).rstrip(".").split("; ")
            if issue == "blank_values" and part.endswith(" is 0")
        ]
        if zeros:
            detail += " Also: " + "; ".join(zeros) + "."
        folded.append({"issue": issue, "columns": names, "detail": detail})
    return folded


def upload_hints(
    view_id: Any,
    metadata: Iterable[Mapping[str, Any]],
    rows: Iterable[Mapping[str, Any]],
    dataset_id: Any = None,
    text_numbers: Iterable[str] = (),
) -> list[dict[str, Any]]:
    """The money warnings for a new view, before any dashboard exists.

    The fix is cheapest here: a column added before ``create-blank`` is on
    the dashboard, one added after is not (``NEW_COLUMN_NOTE``).
    ``text_numbers`` are the columns ``column_warnings`` found to be numbers
    stored as text; they count as numbers here, and the warning says to
    convert them first.
    """
    pending = set(text_numbers)
    profiles = [
        {**profile, "type": "measure"} if profile["name"] in pending else profile
        for profile in profiles_from_view(metadata, rows)
    ]
    canvas_doc = {"canvas": {"dataset": {"dataview_id": view_id}}}
    warnings = []
    # Blanks are already in the upload's column_warnings.
    for warning in review(canvas_doc, dataset_id, profiles):
        if warning["issue"] == "blank_values":
            continue
        # No board exists yet: drop the "no chart shows it" clause.
        detail = (
            str(warning["detail"])
            .replace(" but no chart shows money", "")
            .replace(" but no chart or KPI shows it", "")
        )
        convert = sorted(name for name in pending if name in detail)
        if convert:
            detail = (
                f"Convert {', '.join(convert)} to NUMERIC first (see column_warnings). " + detail
            )
        warnings.append({**warning, "detail": detail})
    return warnings


def sync_command(dashboard_id: Any) -> str:
    """Return the command that syncs a board onto its view's current columns.

    Args:
        dashboard_id: The board, or None for a placeholder.

    Returns:
        The ``dashboard action ... sync`` command line.
    """
    board = dashboard_id if dashboard_id is not None else "DASHBOARD_ID"
    return f'mammoth dashboard action {board} --input \'{{"action": "sync"}}\' --yes'


def columns_not_on_dashboard(
    canvas_doc: Any,
    view_columns: Iterable[Mapping[str, Any]] | None,
    dashboard_id: Any = None,
) -> list[dict[str, Any]]:
    """Warn about view columns that the dashboard's profile does not have.

    A dashboard sees the view's columns as of its last sync (``NEW_COLUMN_NOTE``), so a
    column added or renamed since is refused until the board is synced. The fix is the sync,
    which every mode may run; the cause is a guess and the warning says so (A218, A1045).

    Args:
        canvas_doc: The canvas read, with the backend's column profile.
        view_columns: The view's own profile (``profiles_from_view``).
        dashboard_id: The board, for the sync command.

    Returns:
        One ``columns_not_on_dashboard`` warning, or none.
    """
    known = {p["name"] for p in _profiles(canvas_doc)} if isinstance(canvas_doc, Mapping) else set()
    if not known or not view_columns:
        return []
    missing = [
        str(c["name"])
        for c in view_columns
        if isinstance(c.get("name"), str) and c["name"] not in known
    ]
    if not missing:
        return []
    them = "it" if len(missing) == 1 else "them"
    return [
        {
            "issue": "columns_not_on_dashboard",
            "columns": missing,
            "detail": (
                f"The view has {', '.join(missing)}, which this dashboard does not have yet. "
                f"Likely cause (a guess, not checked): {them} came after the board's last "
                f"sync. A save or publish that uses {them} is refused (4DASH020/4DASH023) "
                "until the board is synced: sync it, then build."
            ),
            "fix": sync_command(dashboard_id),
        }
    ]


def has_profiles(canvas_doc: Any) -> bool:
    """Whether a canvas read carries the backend's column profile."""
    return isinstance(canvas_doc, Mapping) and bool(_profiles(canvas_doc))


def reporting_month(canvas_doc: Any, dashboard_id: int) -> list[dict[str, Any]]:
    """``board_scoped_to_month`` when the board reports one month of its data.

    The builder opens a new board on the data's latest month when the ask names
    no period, so "total sales and sales by region" came back as December 2018
    only (UQA-RT22-01). Only the agent knows whether the user asked for a month,
    so it is shown the scope and the one edit that widens it.
    """
    canvas = canvas_doc.get("canvas") if isinstance(canvas_doc, Mapping) else None
    period = canvas.get("period") if isinstance(canvas, Mapping) else None
    month = period.get("value") if isinstance(period, Mapping) else None
    if not isinstance(month, str):
        return []
    prompt = json.dumps({"body": {"params": {"prompt": "Cover all dates: no reporting month"}}})
    return [
        {
            "issue": "board_scoped_to_month",
            "detail": (
                f"This board reports only {month}: its KPI cards, breakdowns and table count "
                "that month, while trend charts still plot every date. If the user did not "
                "ask for that month, widen it with the fix."
            ),
            "fix": f"mammoth dashboard chat edit {dashboard_id} --input {shlex.quote(prompt)}",
        }
    ]
