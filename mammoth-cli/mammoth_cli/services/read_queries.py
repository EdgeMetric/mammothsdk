"""Read-query helpers that make a read say what it did (PLAN-021 "truth").

Three things a data read must not leave to the caller's imagination:

* a date stored as TEXT is bucketed and range-filtered here, read-only, with the
  detected format stated in the result (see :mod:`mammoth_cli.services.text_dates`);
* ``order_by`` / ``top`` reach the backend as a real SORT + LIMIT, and a ``limit``
  with no sort is flagged as unordered instead of looking like a top-N;
* an empty result names the observed range of the columns it was filtered on.

Every function here either returns the truthful thing or raises a
:class:`~mammoth_cli.errors.envelope.CliError` that says why.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date
from typing import Any

from mammoth.api.dataviews import (
    _add_explore_cumulative,
    _add_explore_percentages,
    _explore_percentage_field,
    _explore_sort_and_limit,
)

from mammoth_cli.errors.envelope import (
    CODE_INVALID_ARGUMENTS,
    EXIT_USAGE,
    CliError,
)
from mammoth_cli.output.normalize import DataRows
from mammoth_cli.services import data_profile as dp
from mammoth_cli.services import date_bounds, text_dates
from mammoth_cli.services.conditions import CONDITION_KWARG, _resolve_operator, compile_condition

AGGREGATE_SYMBOL = "mammoth.api.dataviews.DataviewsAPI.aggregate"
#: A stored string no date can equal: what a range that matches nothing compiles to.
NO_MATCH = "__no_stored_date_in_range__"
_ISO_DAY = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_RANGE_OPERATORS = frozenset({"GT", "GTE", "LT", "LTE", "IN_RANGE"})
_MAX_RANGE_COLUMNS = 3
_MAX_SORT_KEYS = 3
_UNORDERED_NOTE = (
    "'limit' without 'order_by' keeps arbitrary rows, not the top ones. "
    "Pass order_by (and top) to rank."
)


def _fail(message: str, hint: str = "", details: dict[str, Any] | None = None) -> CliError:
    return CliError(
        code=CODE_INVALID_ARGUMENTS,
        message=message,
        exit_status=EXIT_USAGE,
        hint=hint,
        details=details or {},
    )


@dataclass
class ReadContext:
    """What a read needs to ask the backend extra questions about one view."""

    service: Any
    dataset_id: int
    view_id: int
    project_id: int | None
    display_to_internal: dict[str, str]
    column_types: dict[str, str]
    sequence: int | None = None
    requested_format: str | None = None
    assumptions: dict[str, dict[str, Any]] = field(default_factory=dict)
    #: Display names of the DATE columns that hold times (see :mod:`date_bounds`).
    datetime_columns: frozenset[str] = frozenset()
    #: Date-only upper bounds widened to the end of their day, one entry per rewrite.
    bound_notes: list[dict[str, str]] = field(default_factory=list)
    _days: dict[str, tuple[text_dates.TextDateFormat, dict[str, date | None]]] = field(
        default_factory=dict
    )

    def query(self, **fields: Any) -> dict[str, Any]:
        """Run one aggregate against this view."""
        kwargs: dict[str, Any] = {
            "dataset_id": self.dataset_id,
            "dataview_id": self.view_id,
            "project_id": self.project_id,
            **fields,
        }
        if self.sequence is not None:
            kwargs["sequence"] = self.sequence
        response = self.service.call(AGGREGATE_SYMBOL, **kwargs)
        return response if isinstance(response, dict) else {}

    def internal(self, column: str) -> str:
        return self.display_to_internal.get(column, column)

    def is_text(self, column: str) -> bool:
        return self.column_types.get(column) == "TEXT"

    def column_days(self, column: str) -> tuple[text_dates.TextDateFormat, dict[str, date | None]]:
        """Format and parsed distinct values of a TEXT date column (read once)."""
        if column not in self._days:
            values = self._distinct(column)
            fmt = text_dates.detect_format(values, column, self.requested_format)
            self._days[column] = (fmt, text_dates.parse_all(values, fmt))
            self.assumptions[column] = {
                "column": column,
                "assumed_format": fmt.label,
                "because": fmt.reason,
            }
        return self._days[column]

    def _distinct(self, column: str) -> list[Any]:
        cap = text_dates.MAX_DISTINCT_VALUES
        response = self.query(
            aggregations=[{"function": "COUNT", "as_name": "n"}],
            group_by=[self.internal(column)],
            limit=cap + 1,
        )
        values = [row.get("group_0") for row in _rows(response)]
        if len(values) > cap:
            raise _fail(
                f"Column '{column}' has more than {cap} distinct values, "
                "too many to read as dates.",
                "Filter the view first, or convert the column with 'view transform convert-type'.",
            )
        return values


def _rows(response: dict[str, Any]) -> list[dict[str, Any]]:
    data = response.get("data")
    return [row for row in data if isinstance(row, dict)] if isinstance(data, list) else []


# ---------------------------------------------------------------------------
# text-date conditions
# ---------------------------------------------------------------------------


def _iso_bound(value: Any, column: str) -> date | None:
    if isinstance(value, str) and _ISO_DAY.match(value.strip()):
        try:
            return date.fromisoformat(value.strip())
        except ValueError as exc:
            raise _fail(f"'{value}' is not a real calendar date (column '{column}').") from exc
    return None


def _bounds(leaf: dict[str, Any], operator: str) -> list[date] | None:
    """The ISO date bound(s) of a range/compare leaf, or ``None`` if it is not one."""
    raw = leaf.get("value")
    values = raw if operator == "IN_RANGE" and isinstance(raw, list) else [raw]
    parsed = [_iso_bound(v, str(leaf.get("column"))) for v in values]
    if any(b is None for b in parsed) or (operator == "IN_RANGE" and len(parsed) != 2):
        return None
    return [b for b in parsed if b is not None]


def _tester(operator: str, bounds: list[date]) -> Any:
    low = bounds[0]
    return {
        "GT": lambda d: d > low,
        "GTE": lambda d: d >= low,
        "LT": lambda d: d < low,
        "LTE": lambda d: d <= low,
        "IN_RANGE": lambda d: low <= d <= bounds[-1],
    }[operator]


def _rewrite_leaf(ctx: ReadContext, leaf: dict[str, Any]) -> dict[str, Any]:
    leaf = date_bounds.end_of_day_leaf(leaf, ctx.datetime_columns, ctx.bound_notes)
    column = str(leaf.get("column"))
    operator = _resolve_operator(leaf.get("operator"))
    if operator not in _RANGE_OPERATORS or not ctx.is_text(column) or leaf.get("value_is_column"):
        return leaf
    bounds = _bounds(leaf, operator)
    if bounds is None:
        return leaf
    fmt, days = ctx.column_days(column)
    matched = text_dates.in_range_values(days, _tester(operator, bounds))
    if len(matched) > text_dates.MAX_DISTINCT_VALUES:
        raise _fail(f"The range on '{column}' matches too many distinct stored dates.")
    return {
        "column": column,
        "operator": "IN_LIST",
        "value": matched or [NO_MATCH],
    }


def resolve_text_date_conditions(ctx: ReadContext, spec: Any) -> Any:
    """Rewrite range/compare leaves on TEXT date columns into exact stored-value lists.

    A leaf ``{"column": C, "operator": GT|GTE|LT|LTE|IN_RANGE, "value": "YYYY-MM-DD"}``
    on a TEXT column is parsed from the column's stored format and compiled to the
    stored strings that satisfy it. Everything else passes through untouched.
    """
    if not isinstance(spec, dict):
        return spec
    for key in ("and", "or"):
        if key in spec and isinstance(spec[key], list):
            return {key: [resolve_text_date_conditions(ctx, item) for item in spec[key]]}
    if "not" in spec:
        return {"not": resolve_text_date_conditions(ctx, spec["not"])}
    return _rewrite_leaf(ctx, spec) if "column" in spec and "operator" in spec else spec


def condition_columns(spec: Any) -> list[str]:
    """Display names of the columns a condition spec filters on, in order."""
    if not isinstance(spec, dict):
        return []
    found: list[str] = []
    for key in ("and", "or"):
        for item in spec.get(key, []) if isinstance(spec.get(key), list) else []:
            found.extend(condition_columns(item))
    if "not" in spec:
        found.extend(condition_columns(spec["not"]))
    if isinstance(spec.get("column"), str):
        found.append(spec["column"])
    return list(dict.fromkeys(found))


# ---------------------------------------------------------------------------
# bucketing a TEXT date in a pivot
# ---------------------------------------------------------------------------


def _part_level(item: dict[str, Any], kind: str) -> str:
    """The bucket level of a ``{"column", "part"}`` entry, or a loud refusal."""
    column = item.get("column")
    if item.get("truncate") is not None:
        raise _fail(f"Give 'part' or 'truncate' for '{column}', not both.")
    if kind not in ("DATE", "TEXT"):
        raise _fail(
            "'part' groups a DATE column, or a TEXT column of dates; "
            f"'{column}' is {kind or 'unknown'}."
        )
    return text_dates.require_part(item["part"])


def text_date_group_levels(group_by: Any, column_types: dict[str, str]) -> dict[int, str]:
    """Fail loud on a ``truncate``/``part`` the column cannot take; return the CLI-bucketed ones.

    Maps a group_by position to its bucket level for every ``{"column", "truncate"}``
    entry on a TEXT column and every ``{"column", "part"}`` entry on a DATE or TEXT
    column. A truncate on a NUMERIC column (or ``resolution`` on a non-NUMERIC one)
    is refused with the reason -- never silently ignored.
    """
    levels: dict[int, str] = {}
    for index, item in enumerate(group_by if isinstance(group_by, list) else []):
        if not isinstance(item, dict):
            continue
        column = str(item.get("column"))
        kind = column_types.get(column, "")
        if item.get("part") is not None:
            levels[index] = _part_level(item, kind)
            continue
        if item.get("truncate") is not None:
            if kind == "TEXT":
                levels[index] = text_dates.require_level(item["truncate"])
            elif kind not in ("DATE", ""):
                raise _fail(
                    f"'truncate' buckets a DATE column; '{column}' is {kind}.",
                    "Use 'resolution' for a NUMERIC column.",
                )
        if item.get("resolution") is not None and kind not in ("NUMERIC", ""):
            raise _fail(
                f"'resolution' buckets a NUMERIC column; '{column}' is {kind}.",
                "Use 'truncate' for a DATE column.",
            )
    return levels


@dataclass(frozen=True)
class _Plan:
    aggregations: list[dict[str, Any]]
    functions: dict[str, str]
    averages: dict[str, str]


def _plan_aggregations(aggregations: list[dict[str, Any]]) -> _Plan:
    """Turn the requested aggregates into ones that can be recombined per bucket."""
    planned: list[dict[str, Any]] = []
    functions: dict[str, str] = {}
    averages: dict[str, str] = {}
    hidden: list[dict[str, Any]] = []
    for index, agg in enumerate(aggregations):
        function = str(agg.get("function") or "").upper()
        key = f"agg_{index}"
        if function == "AVG":
            planned.append({**agg, "function": "SUM"})
            functions[key] = "SUM"
            hidden.append(
                {"function": "COUNT", "column": agg.get("column"), "as_name": f"n_{index}"}
            )
            averages[key] = f"agg_{len(aggregations) + len(hidden) - 1}"
        elif function in text_dates.ADDITIVE_FUNCTIONS:
            planned.append(agg)
            functions[key] = function
        else:
            raise _fail(
                f"{function} cannot be computed per month/year of a TEXT date: it cannot be "
                "recombined from the stored-value groups.",
                "Use SUM, COUNT, MIN, MAX or AVG, or convert the column with "
                "'view transform convert-type'.",
            )
    for offset, _item in enumerate(hidden):
        functions[f"agg_{len(aggregations) + offset}"] = "COUNT"
    return _Plan([*planned, *hidden], functions, averages)


def _finish_averages(rows: list[dict[str, Any]], averages: dict[str, str]) -> None:
    for row in rows:
        for total_key, count_key in averages.items():
            count = row.pop(count_key, None)
            total = row.get(total_key)
            row[total_key] = total / count if count and total is not None else None


def _group_days(
    ctx: ReadContext, display: str, rows: list[dict[str, Any]], key: str
) -> dict[str, date | None]:
    """The date behind each group value: parsed from the stored text, or (a DATE
    column grouped by day) read straight from the backend's ISO value."""
    if ctx.is_text(display):
        return ctx.column_days(display)[1]
    days: dict[str, date | None] = {}
    for row in rows:
        raw = row.get(key)
        days[text_dates.raw_key(raw)] = None if raw is None else _iso_day(raw)
    return days


def _iso_day(value: Any) -> date:
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError as exc:
        raise _fail(
            f"The backend returned '{value}', which is not a date.", "Retry the read."
        ) from exc


def _bucket_note(level: str) -> str:
    if level.startswith(text_dates.PART_PREFIX):
        return f"{level.removeprefix(text_dates.PART_PREFIX)} (named, calendar order)"
    return f"{level} (period start date, ISO)"


def pivot_with_text_dates(
    ctx: ReadContext,
    *,
    aggregations: list[dict[str, Any]],
    group_by: list[Any],
    levels: dict[int, str],
    condition: Any,
) -> dict[str, Any]:
    """Run a PIVOT whose group_by buckets a TEXT date, regrouped in the CLI.

    ``aggregations`` and ``group_by`` use internal column names, ``group_by`` with
    the TEXT date entry already reduced to its plain column. The backend groups by
    the raw stored string; the CLI parses it (format stated in ``ctx.assumptions``)
    and regroups by ``level``.
    """
    if len(levels) != 1:
        raise _fail(
            "Bucket at most one TEXT date column per query.",
            "Group by one part or truncation of the date, or run 'view transform convert-type' "
            "to make it a DATE column first.",
        )
    ((position, level),) = levels.items()
    entry = group_by[position]
    internal = entry["column"] if isinstance(entry, dict) else entry
    display = next((d for d, i in ctx.display_to_internal.items() if i == internal), internal)
    plan = _plan_aggregations(aggregations)
    fields: dict[str, Any] = {"aggregations": plan.aggregations, "group_by": group_by}
    if condition is not None:
        fields["condition"] = condition
    response = ctx.query(**fields)
    rows = _rows(response)
    if len(rows) >= 40000:
        raise _fail("The grouped result hit the 40000-row backend cap; narrow it with a condition.")
    days = _group_days(ctx, display, rows, f"group_{position}")
    others = [f"group_{i}" for i in range(len(group_by)) if i != position]
    regrouped = text_dates.rebucket(
        rows,
        date_key=f"group_{position}",
        other_keys=others,
        functions=plan.functions,
        days=days,
        level=level,
    )
    _finish_averages(regrouped, plan.averages)
    if display in ctx.assumptions:
        ctx.assumptions[display]["bucket"] = _bucket_note(level)
    return {**response, "data": regrouped, "row_count": len(regrouped)}


def apply_explore_order(
    rows: list[dict[str, Any]],
    sort: str | None,
    page: tuple[int | None, int | None],
    cumulative: bool = False,
    percentage_of: str | None = None,
) -> list[dict[str, Any]]:
    """Percentages, running total, order and paging for a bucketed explore, like the SDK's own."""
    _add_explore_percentages(
        rows, _explore_percentage_field(percentage_of, any("agg_1" in r for r in rows))
    )
    if cumulative:
        _add_explore_cumulative(rows)
    return _explore_sort_and_limit(rows, "DATE", sort, page)


# ---------------------------------------------------------------------------
# order_by / top
# ---------------------------------------------------------------------------


def _sort_entry(item: Any, labels: dict[str, str]) -> tuple[str, str]:
    if isinstance(item, str):
        column, _, direction = item.rpartition(" ")
        if direction.lower() in ("asc", "desc") and column:
            item = {"column": column, "direction": direction}
        else:
            item = {"column": item}
    elif isinstance(item, (list, tuple)) and len(item) == 2:
        item = {"column": item[0], "direction": item[1]}
    if not isinstance(item, dict) or "column" not in item:
        raise _fail(
            'Each order_by entry is a column label, ["label", "desc"] or '
            '{"column": ..., "direction": ...}.'
        )
    label = str(item["column"])
    direction = str(item.get("direction", "desc")).upper()
    if label not in labels:
        raise _fail(
            f"order_by column '{label}' is not a column of this result.",
            f"Order by one of: {', '.join(labels)}.",
        )
    if direction not in ("ASC", "DESC"):
        raise _fail(f"order_by direction must be asc or desc, got {item.get('direction')!r}.")
    return labels[label], direction


def _first_measure(as_map: dict[str, str]) -> str:
    """The result label of the first aggregation, or a stand-in when the read has none."""
    return next(
        (label for internal, label in as_map.items() if internal.startswith("agg_")), "Total"
    )


def parse_order(
    document: dict[str, Any], as_map: dict[str, str]
) -> tuple[list[list[str]] | None, int | None]:
    """Resolve ``order_by`` and ``top`` to backend SORT pairs and a row limit.

    ``as_map`` maps internal result names (``agg_0``/``group_0``) to the labels the
    caller sees. ``top`` is a limit that requires an order; giving both ``top`` and
    ``limit`` is refused as ambiguous.
    """
    order_by, top, limit = document.get("order_by"), document.get("top"), document.get("limit")
    if top is not None and limit is not None:
        raise _fail("Pass either 'top' or 'limit', not both.", "'top' is 'limit' after 'order_by'.")
    if top is not None and not order_by:
        raise _fail(
            "'top' needs 'order_by': the top N of what?",
            f'Add "order_by": ["{_first_measure(as_map)} desc"] to rank by your first aggregation.',
        )
    sort: list[list[str]] | None = None
    if order_by:
        entries = order_by if isinstance(order_by, list) else [order_by]
        if len(entries) > _MAX_SORT_KEYS:
            raise _fail(f"order_by takes at most {_MAX_SORT_KEYS} columns.")
        labels = {label: internal for internal, label in as_map.items()}
        sort = [list(_sort_entry(entry, labels)) for entry in entries]
    return sort, (int(top) if top is not None else None)


def mark_unordered(document: dict[str, Any], data: Any) -> Any:
    """Flag a limited, unsorted result so it cannot pass for a ranking."""
    if document.get("limit") is None or document.get("order_by") or not isinstance(data, dict):
        return data
    return {**data, "ordered": False, "note": _UNORDERED_NOTE}


def sort_locally(rows: list[dict[str, Any]], sort: list[list[str]] | None) -> list[dict[str, Any]]:
    """Apply backend-style SORT pairs to already-fetched rows (blanks last)."""
    ordered = list(rows)
    for internal, direction in reversed(sort or []):
        present = [r for r in ordered if r.get(internal) is not None]
        blank = [r for r in ordered if r.get(internal) is None]
        ordered = sorted(present, key=lambda r: r[internal], reverse=direction == "DESC") + blank
    return ordered


# ---------------------------------------------------------------------------
# empty result: say what the data covers
# ---------------------------------------------------------------------------


def _column_range(ctx: ReadContext, column: str, condition: Any = None) -> dict[str, Any] | None:
    kind = ctx.column_types.get(column, "")
    if kind == "TEXT":
        try:
            fmt, days = ctx.column_days(column)
        except CliError:
            return None
        found = text_dates.observed_range(days)
        return {"column": column, "type": f"TEXT date ({fmt.label})", **found} if found else None
    if kind not in ("DATE", "NUMERIC"):
        return None
    internal = ctx.internal(column)
    response = ctx.query(
        aggregations=[
            {"function": "MIN", "column": internal, "as_name": "min"},
            {"function": "MAX", "column": internal, "as_name": "max"},
        ],
        **({} if condition is None else {"condition": condition}),
    )
    rows = _rows(response)
    if not rows:
        return None
    return {
        "column": column,
        "type": kind,
        "min": rows[0].get("agg_0"),
        "max": rows[0].get("agg_1"),
    }


def explore_range(
    ctx: ReadContext, column: str, condition: Any, text_dates_read: bool
) -> dict[str, Any]:
    """The exact earliest and latest value of the explored column (the card's footer).

    A DATE or NUMERIC column honours the explore ``condition``; a TEXT column of dates is
    read whole, so a condition on one fails loud rather than answering for other rows.
    """
    kind = ctx.column_types.get(column, "")
    if kind not in ("DATE", "NUMERIC") and not text_dates_read:
        raise _fail(
            f"'range' needs a DATE, NUMERIC or text-date column; '{column}' is "
            f"{kind or 'unknown'}.",
            "Drop 'range', or explore a DATE or NUMERIC column.",
        )
    if text_dates_read and condition is not None:
        raise _fail(
            f"'range' of the text-date column '{column}' cannot honour a condition.",
            "Drop 'condition', or convert the column with 'view transform convert-type'.",
        )
    found = _column_range(ctx, column, condition)
    return found or {"column": column, "type": kind, "min": None, "max": None}


def with_variant_hint(ctx: ReadContext, data: Any, column: str) -> Any:
    """On a read of a TEXT column, say how many spelling-variant groups its values hold.

    One value-table query (what ``view data profile`` reads), grouped by
    :mod:`mammoth_cli.services.data_profile`, so a column that looks clean in its
    top values but holds ``Acme Ltd`` and ``ACME Limited`` shows it in the read
    that is naturally done first.
    """
    if not isinstance(data, dict) or not ctx.is_text(column):
        return data
    limit = dp.MAX_LISTED_DISTINCT
    rows = _rows(
        ctx.query(
            aggregations=[{"function": "COUNT", "as_name": "n"}],
            group_by=[ctx.internal(column)],
            limit=limit + 2,
        )
    )
    if len(rows) > limit + 1:
        found: dict[str, Any] = {"checked": False, "reason": f"more than {limit} distinct values"}
        return {**data, "spelling_variants": found}
    counts = {
        r["group_0"]: int(r.get("agg_0") or 0) for r in rows if isinstance(r.get("group_0"), str)
    }
    groups, likely = dp.variant_groups(counts), dp.likely_groups(counts)
    found = {"checked": True, "groups": len(groups), "likely_groups": len(likely)}
    if groups or likely:
        found["examples"] = [[v["value"] for v in g["variants"]] for g in (groups + likely)[:3]]
        found["next"] = (
            f"mammoth view data profile {ctx.view_id} lists every group and the bulk-replace "
            "that merges the sure ones; confirm likely_groups with the user first."
        )
    return {**data, "spelling_variants": found}


_ADDITIVE = ("SUM", "COUNT")


def _number(value: Any) -> float | None:
    try:
        return None if value is None or isinstance(value, bool) else float(value)
    except (TypeError, ValueError):
        return None


def with_leader_share(
    ctx: ReadContext, data: Any, fields: dict[str, Any], condition: Any, limit: int | None
) -> Any:
    """On a ranked group-by, say how much of the filtered total its first rows hold.

    One extra ungrouped query over the same filter for the first SUM/COUNT
    aggregation. ``share_of_total`` names that total, the first row's share and
    the returned rows' share, so one order holding a quarter of a month shows
    without a second question.
    """
    rows = data.get("data") if isinstance(data, dict) else None
    aggregations = fields.get("aggregations") or []
    slot = next((i for i, a in enumerate(aggregations) if a.get("function") in _ADDITIVE), None)
    if not (fields.get("group_by") and limit is not None and rows and slot is not None):
        return data
    extra: dict[str, Any] = {"aggregations": [aggregations[slot]]}
    if condition is not None:
        extra[CONDITION_KWARG] = condition
    total_rows = _rows(ctx.query(**extra))
    total = _number(total_rows[0].get("agg_0")) if total_rows else None
    parsed = [_number(row.get(f"agg_{slot}")) for row in rows]
    values = [v for v in parsed if v is not None]
    if not total or len(values) != len(parsed):
        return data
    return {
        **data,
        "share_of_total": {
            "aggregation": aggregations[slot].get("as_name"),
            "total": total_rows[0].get("agg_0"),
            "first_row": round(values[0] / total, 3),
            "returned_rows": round(sum(values) / total, 3),
        },
    }


def _is_zero_scalar(rows: Any) -> bool:
    """One row whose every value is a numeric zero (a metric that may have matched nothing)."""
    if not isinstance(rows, list) or len(rows) != 1 or not isinstance(rows[0], dict):
        return False
    values = list(rows[0].values())
    return bool(values) and all(
        isinstance(v, int | float) and not isinstance(v, bool) and v == 0 for v in values
    )


def _coverage(ctx: ReadContext, columns: list[str]) -> dict[str, Any] | None:
    """Min/max of the first DATE or text-date column of ``columns`` (one query at most).

    A TEXT column counts only once a text-date condition or bucket has already
    read it as dates, so a plain text filter costs nothing.
    """
    for column in columns:
        if ctx.column_types.get(column) == "DATE" or column in ctx.assumptions:
            found = _column_range(ctx, column)
            if found and found.get("min") is not None and found.get("max") is not None:
                return {"column": column, "min": found["min"], "max": found["max"]}
            return None
    return None


def with_observed_range(
    ctx: ReadContext, data: Any, columns: list[str], coverage: bool = False
) -> Any:
    """On an empty (or scalar-zero) result, add the observed min/max of the filtered columns.

    With ``coverage``, a non-empty result gets ``coverage: {column, min, max}`` for
    the first date column among ``columns``, so a filter that reached past the
    data is visible.
    """
    rows = data.get("data") if isinstance(data, dict) else None
    if not isinstance(data, dict) or not columns:
        return data
    zero = _is_zero_scalar(rows)
    if rows != [] and not zero:
        found = _coverage(ctx, columns) if coverage and rows else None
        return {**data, "coverage": found} if found else data
    ranges = [r for c in columns[:_MAX_RANGE_COLUMNS] if (r := _column_range(ctx, c))]
    if not ranges:
        return data
    message = (
        "The result is 0, which may mean no rows matched. The data covers, "
        "per filtered/date column:"
        if zero
        else "No rows matched. The data covers, per filtered/date column:"
    )
    return {**data, "empty_result": message, "observed_range": ranges}


#: Text operators whose match depends on case; ``case_sensitive: false`` widens them.
_CASED_OPERATORS = frozenset({"EQ", "IN_LIST", "CONTAINS", "STARTS_WITH", "ENDS_WITH"})


def _ignoring_case(ctx: ReadContext, spec: Any) -> tuple[Any, bool]:
    """*spec* with every cased TEXT leaf made case-insensitive, and whether any was."""
    if not isinstance(spec, dict):
        return spec, False
    for key in ("and", "or"):
        if isinstance(spec.get(key), list):
            pairs = [_ignoring_case(ctx, item) for item in spec[key]]
            return {key: [p[0] for p in pairs]}, any(p[1] for p in pairs)
    if "not" in spec:
        # Widening a negated match narrows the result; leave it as the caller wrote it.
        return spec, False
    column, operator = spec.get("column"), spec.get("operator")
    if (
        not isinstance(column, str)
        or not ctx.is_text(column)
        or spec.get("case_sensitive") is False
    ):
        return spec, False
    try:
        name = _resolve_operator(operator)
    except CliError:
        return spec, False
    if name not in _CASED_OPERATORS:
        return spec, False
    return {**spec, "case_sensitive": False}, True


def with_case_hint(ctx: ReadContext, data: Any, spec: Any) -> Any:
    """On an empty result, say when the same condition ignoring case would match rows.

    Text conditions compare case-sensitively, so ``CONTAINS "total"`` on a column
    holding ``Total`` returns nothing, with no error: the read looks like a real "none".
    """
    rows = data.get("data") if isinstance(data, dict) else None
    if not isinstance(data, dict) or (rows != [] and not _is_zero_scalar(rows)):
        return data
    widened, changed = _ignoring_case(ctx, spec)
    if not changed:
        return data
    condition = compile_condition(widened).build(
        ctx.display_to_internal or None, ctx.column_types or None
    )
    counted = _rows(
        ctx.query(aggregations=[{"function": "COUNT", "as_name": "n"}], condition=condition)
    )
    matches = int(counted[0].get("agg_0") or 0) if counted else 0
    if not matches:
        return data
    return {
        **data,
        "empty_result": (
            f"No rows matched, but {matches} rows match when case is ignored: text conditions "
            "are case-sensitive. Re-run with the condition below."
        ),
        "condition_ignoring_case": widened,
    }


def with_assumptions(ctx: ReadContext, data: Any) -> Any:
    """Attach what a read assumed, so the answer can state it.

    That is the text-date formats it parsed (``text_dates``) and the date-only upper bounds
    it widened to the end of the day on a date-time column (``date_bounds``, with one
    sentence each in ``warnings``).
    """
    if not isinstance(data, dict):
        return data
    result = data
    if ctx.assumptions:
        result = {**result, "text_dates": list(ctx.assumptions.values())}
    if ctx.bound_notes:
        warnings = [*result.get("warnings", []), *date_bounds.warning_lines(ctx.bound_notes)]
        result = {**result, "date_bounds": list(ctx.bound_notes), "warnings": warnings}
    return result


# ---------------------------------------------------------------------------
# Display rounding
# ---------------------------------------------------------------------------


def _round_for_display(value: Any) -> Any:
    """A float rounded to what a person reads: 2 decimals, 4 below 1 so a rate survives."""
    if isinstance(value, bool) or not isinstance(value, float):
        return value
    return round(value, 2 if abs(value) >= 1 else 4)


def round_result_rows(data: Any) -> Any:
    """``data`` with every float in its result rows rounded for display.

    Sums and averages come back with float noise (``428257.2699000002``) that
    would be quoted to a user as is. Only the answer rows are rounded; a caller
    that joins or diffs figures reads the unrounded handler instead.
    """
    rows = data.get("data") if isinstance(data, dict) else None
    if not isinstance(rows, list):
        return data
    rounded = [
        {k: _round_for_display(v) for k, v in row.items()} if isinstance(row, dict) else row
        for row in rows
    ]
    return {**data, "data": DataRows(rounded) if isinstance(rows, DataRows) else rounded}
