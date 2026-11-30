"""A date-only upper bound on a date-time column means the end of that day (mammothsdk#466)."""

from __future__ import annotations

from typing import Any

import pytest

from mammoth_cli.services import date_bounds as db
from mammoth_cli.services import read_queries as rq
from mammoth_cli.services.testing import FakeMammothService

_END = "23:59:59.999999"
_COLUMNS = frozenset({"Approved at"})


def _info(date_format: str | None, kind: str = "DATE") -> dict[str, Any]:
    formats = {} if date_format is None else {"column_1": {"date_format": date_format}}
    return {
        "metadata": [{"display_name": "Approved at", "internal_name": "column_1", "type": kind}],
        "display_properties": {"FORMAT_INFO": formats},
    }


@pytest.mark.parametrize(
    ("date_format", "kind", "expected"),
    [
        ("%Y-%m-%d %H:%M:%S", "DATE", True),
        ("%d-%b-%Y %I:%M %p", "DATE", True),
        ("%Y-%m-%d", "DATE", False),
        ("%m/%d/%Y", "DATE", False),
        (None, "DATE", False),
        ("%Y-%m-%d %H:%M:%S", "TEXT", False),
    ],
)
def test_datetime_columns_are_date_columns_whose_format_shows_a_time(
    date_format: str | None, kind: str, expected: bool
) -> None:
    assert (db.datetime_columns(_info(date_format, kind)) == _COLUMNS) is expected


def test_in_range_end_becomes_end_of_day_and_the_start_stays() -> None:
    notes: list[dict[str, str]] = []
    leaf = {"column": "Approved at", "operator": "IN_RANGE", "value": ["2026-10-01", "2026-10-31"]}
    out = db.rewrite_condition(leaf, _COLUMNS, notes)
    assert out["value"] == ["2026-10-01", f"2026-10-31 {_END}"]
    assert notes == [
        {
            "column": "Approved at",
            "operator": "IN_RANGE",
            "given": "2026-10-31",
            "used": f"2026-10-31 {_END}",
        }
    ]


@pytest.mark.parametrize("operator", ["LTE", "<="])
def test_lte_value_becomes_end_of_day(operator: str) -> None:
    out = db.rewrite_condition(
        {"column": "Approved at", "operator": operator, "value": "2026-10-31"}, _COLUMNS, []
    )
    assert out["value"] == f"2026-10-31 {_END}"


@pytest.mark.parametrize(
    "leaf",
    [
        {"column": "Approved at", "operator": "GTE", "value": "2026-10-31"},
        {"column": "Approved at", "operator": "GT", "value": "2026-10-31"},
        {"column": "Approved at", "operator": "LT", "value": "2026-11-01"},
        {"column": "Approved at", "operator": "LTE", "value": "2026-10-31 12:00:00"},
        {
            "column": "Approved at",
            "operator": "IN_RANGE",
            "value": ["2026-10-01", "2026-10-31 08:00:00"],
        },
        {"column": "Approved at", "operator": "LTE", "value": "2026-02-30"},
        {"column": "Approved at", "operator": "LTE", "value": "Cutoff", "value_is_column": True},
        {"column": "Other", "operator": "LTE", "value": "2026-10-31"},
    ],
)
def test_everything_else_is_left_alone(leaf: dict[str, Any]) -> None:
    notes: list[dict[str, str]] = []
    assert db.rewrite_condition(leaf, _COLUMNS, notes) == leaf
    assert notes == []


def test_date_columns_without_a_time_are_untouched() -> None:
    leaf = {"column": "Approved at", "operator": "LTE", "value": "2026-10-31"}
    assert db.rewrite_condition(leaf, frozenset(), []) == leaf


def test_nested_conditions_are_rewritten() -> None:
    inner = {"column": "Approved at", "operator": "LTE", "value": "2026-10-31"}
    spec = {"and": [{"not": {"or": [inner]}}, {"column": "X", "operator": "EQ", "value": 1}]}
    out = db.rewrite_condition(spec, _COLUMNS, [])
    assert out["and"][0]["not"]["or"][0]["value"] == f"2026-10-31 {_END}"
    assert out["and"][1] == {"column": "X", "operator": "EQ", "value": 1}


def test_warning_names_the_column_and_the_bound_used() -> None:
    (line,) = db.warning_lines(
        [{"column": "Approved at", "operator": "LTE", "given": "2026-10-31", "used": "U"}]
    )
    assert "Approved at" in line
    assert "2026-10-31" in line
    assert "(U)" in line


def _ctx(columns: frozenset[str]) -> rq.ReadContext:
    return rq.ReadContext(
        FakeMammothService(),
        dataset_id=9,
        view_id=7,
        project_id=1,
        display_to_internal={"Approved at": "column_1"},
        column_types={"Approved at": "DATE"},
        datetime_columns=columns,
    )


def test_read_context_rewrites_and_reports_in_the_result() -> None:
    ctx = _ctx(_COLUMNS)
    spec = {
        "column": "Approved at",
        "operator": "IN_RANGE",
        "value": ["2026-10-01", "2026-10-31"],
    }
    out = rq.resolve_text_date_conditions(ctx, spec)
    assert out["value"][1] == f"2026-10-31 {_END}"
    result = rq.with_assumptions(ctx, {"data": [{"agg_0": 5}]})
    assert result["date_bounds"][0]["column"] == "Approved at"
    assert "Approved at" in result["warnings"][0]
    assert result["data"] == [{"agg_0": 5}]


def test_read_context_on_a_plain_date_column_adds_nothing() -> None:
    ctx = _ctx(frozenset())
    spec = {"column": "Approved at", "operator": "LTE", "value": "2026-10-31"}
    assert rq.resolve_text_date_conditions(ctx, spec) == spec
    assert rq.with_assumptions(ctx, {"data": []}) == {"data": []}
