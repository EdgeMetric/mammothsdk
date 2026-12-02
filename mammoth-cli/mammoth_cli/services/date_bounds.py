"""End-of-day upper bounds for date-time columns (mammothsdk#466).

A date-only bound such as ``2026-10-31`` compared with a date-time column means
``2026-10-31 00:00:00``, so ``IN_RANGE [2026-10-01, 2026-10-31]`` drops every row
stamped on the last day. This module widens such an upper bound to the last
microsecond of that day, on date-time columns only, and records what it did so the
result can say so. A start bound, a lower comparison (``GT``, ``GTE``, ``LT``) and
any bound that already carries a time are left exactly as given.

A date-time column is a DATE column whose display format shows a time of day
(``display_properties.FORMAT_INFO[internal].date_format`` with ``%H``, ``%I``,
``%M``, ``%S`` and the like). The backend stores every DATE column as a timestamp,
so the display format is the only place the column says it holds times.
"""

from __future__ import annotations

import re
from datetime import date
from typing import Any

from mammoth_cli.services.conditions import _resolve_operator

#: The time appended to a date-only upper bound; the backend accepts this format
#: (``TIMESTAMP_FORMAT_WITH_MICROSECONDS``).
END_OF_DAY = "23:59:59.999999"
_ISO_DAY = re.compile(r"^\d{4}-\d{2}-\d{2}$")
#: strftime directives that print a time of day.
_TIME_DIRECTIVE = re.compile(r"%[HIMSpfTXcrR]")
_DATE_FORMAT_KEY = "date_format"
#: Leaf fields that make the value something other than a plain literal bound.
_NOT_A_PLAIN_BOUND = ("value_is_column", "value_is_date_fn", "component", "truncate")


def has_time_format(date_format: Any) -> bool:
    """Whether a strftime ``date_format`` shows a time of day.

    Args:
        date_format: The column's display date format, or anything else.

    Returns:
        True when the format has an hour, minute, second or similar directive.
    """
    return isinstance(date_format, str) and _TIME_DIRECTIVE.search(date_format) is not None


def datetime_columns(info: Any) -> frozenset[str]:
    """Display names of the DATE columns of a dataview that show a time of day.

    Args:
        info: The dataview record (``metadata`` and ``display_properties``).

    Returns:
        The display names, empty when the view has no such column or no format info.
    """
    if not isinstance(info, dict):
        return frozenset()
    props = info.get("display_properties")
    formats = props.get("FORMAT_INFO") if isinstance(props, dict) else None
    metadata = info.get("metadata")
    if not isinstance(formats, dict) or not isinstance(metadata, list):
        return frozenset()
    found: set[str] = set()
    for column in metadata:
        if not isinstance(column, dict) or column.get("type") != "DATE":
            continue
        fmt = formats.get(column.get("internal_name"))
        display = column.get("display_name")
        if (
            isinstance(fmt, dict)
            and isinstance(display, str)
            and has_time_format(fmt.get(_DATE_FORMAT_KEY))
        ):
            found.add(display)
    return frozenset(found)


def _is_day(value: Any) -> bool:
    if not isinstance(value, str) or not _ISO_DAY.match(value.strip()):
        return False
    try:
        date.fromisoformat(value.strip())
    except ValueError:
        return False
    return True


def _widened(value: str) -> str:
    return f"{value.strip()} {END_OF_DAY}"


def _end_index(leaf: dict[str, Any], operator: str) -> int | None:
    """Index of the upper bound in a leaf's value, or None when it has no date-only one."""
    value = leaf.get("value")
    if operator == "LTE":
        return -1 if _is_day(value) else None
    if operator == "IN_RANGE" and isinstance(value, list) and len(value) == 2:
        return 1 if _is_day(value[1]) else None
    return None


def end_of_day_leaf(
    leaf: dict[str, Any], columns: frozenset[str], notes: list[dict[str, str]]
) -> dict[str, Any]:
    """The leaf with a date-only upper bound on a date-time column widened to end of day.

    Args:
        leaf: One ``{"column", "operator", "value"}`` condition leaf.
        columns: Display names of the date-time columns (see :func:`datetime_columns`).
        notes: Receives ``{"column", "operator", "given", "used"}`` for each rewrite.

    Returns:
        A new leaf when rewritten; the same leaf otherwise.
    """
    column = leaf.get("column")
    if (
        not isinstance(column, str)
        or column not in columns
        or any(leaf.get(key) for key in _NOT_A_PLAIN_BOUND)
    ):
        return leaf
    operator = _resolve_operator(leaf.get("operator"))
    index = _end_index(leaf, operator)
    if index is None:
        return leaf
    value = leaf["value"]
    given = str(value[index] if isinstance(value, list) else value).strip()
    used = _widened(given)
    widened: Any = [value[0], used] if isinstance(value, list) else used
    note = {"column": str(column), "operator": operator, "given": given, "used": used}
    if note not in notes:
        notes.append(note)
    return {**leaf, "value": widened}


def rewrite_condition(spec: Any, columns: frozenset[str], notes: list[dict[str, str]]) -> Any:
    """Widen every date-only upper bound on a date-time column in a condition spec.

    Args:
        spec: A condition spec (leaf, ``and`` / ``or`` / ``not``), or anything else.
        columns: Display names of the date-time columns.
        notes: Receives one entry per rewrite.

    Returns:
        The spec, rewritten; anything that is not a condition mapping is returned as is.
    """
    if not columns or not isinstance(spec, dict):
        return spec
    for key in ("and", "or"):
        if isinstance(spec.get(key), list):
            return {key: [rewrite_condition(item, columns, notes) for item in spec[key]]}
    if "not" in spec:
        return {"not": rewrite_condition(spec["not"], columns, notes)}
    if "column" in spec and "operator" in spec:
        return end_of_day_leaf(spec, columns, notes)
    return spec


def warning_lines(notes: list[dict[str, str]]) -> list[str]:
    """One plain sentence per rewritten bound, for the result's ``warnings``.

    Args:
        notes: The entries :func:`end_of_day_leaf` recorded.

    Returns:
        Sentences naming the column, the bound given and the bound used.
    """
    return [
        f"Column '{n['column']}' holds dates with times, so the end '{n['given']}' of its "
        f"{n['operator']} was read as the end of that day ({n['used']}), not midnight. "
        f"Give an explicit time (for example '{n['given']} 00:00:00') to stop at midnight."
        for n in notes
    ]
