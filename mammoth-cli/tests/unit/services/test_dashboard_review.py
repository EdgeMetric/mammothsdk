"""Tests for the dashboard deliverable check (money shown, blanks decided)."""

from __future__ import annotations

from typing import Any

from mammoth_cli.services.dashboard_review import (
    columns_not_on_dashboard,
    profiles_from_view,
    reporting_month,
    review,
    upload_hints,
)

# The profile the dashboard backend computed for the eval's orders view.
_PROFILES = [
    {"name": "order_id", "type": "dimension", "identifier": True},
    {"name": "product", "type": "dimension"},
    {"name": "segment", "type": "dimension", "nullRate": 0.05},
    {"name": "qty", "type": "measure", "semantic": "count", "nullRate": 0.025},
    {"name": "price", "type": "measure", "perUnit": True, "semantic": "score", "nullRate": 0.1},
]


def _doc(pages: list[dict[str, Any]], profiles: list[dict[str, Any]] | None = None) -> Any:
    return {
        "canvas": {"dataset": {"dataview_id": 81}, "pages": pages, "derived": []},
        "plan": {"hints": {"_profiles": _PROFILES if profiles is None else profiles}},
    }


def _issues(warnings: list[dict[str, Any]]) -> list[str]:
    return [w["issue"] for w in warnings]


def test_counts_only_board_is_told_to_add_revenue_with_the_exact_command() -> None:
    board = _doc([{"id": "p1", "added": [{"kind": "hbar", "dim": "product", "measure": "qty"}]}])
    warnings = review(board, dataset_id=84)
    money = next(w for w in warnings if w["issue"] == "money_not_shown")
    assert "qty * price" in money["detail"]
    assert money["fix"] == (
        "mammoth view transform math 81 --input "
        '\'{"dataset_id": 84, "expression": "qty * price", "new_column": "revenue"}\''
    )


def test_summing_a_unit_price_is_flagged() -> None:
    board = _doc(
        [
            {
                "id": "p1",
                "added": [{"kind": "hbar", "dim": "segment", "measure": "price", "agg": "sum"}],
            }
        ]
    )
    assert "unit_price_summed" in _issues(review(board))
    assert "money_not_shown" not in _issues(review(board))


def test_a_board_that_charts_revenue_gets_no_money_warning() -> None:
    profiles = [*_PROFILES, {"name": "revenue", "type": "measure"}]
    board = _doc(
        [
            {
                "id": "p1",
                "focus": {"measure": "revenue", "kpis": [{"field": "revenue", "agg": "sum"}]},
            }
        ],
        profiles,
    )
    assert not {"money_not_shown", "unit_price_summed"} & set(_issues(review(board)))


def test_blanks_are_reported_for_the_columns_the_board_shows() -> None:
    board = _doc([{"id": "p1", "added": [{"kind": "hbar", "dim": "segment", "measure": "qty"}]}])
    blanks = [w["column"] for w in review(board) if w["issue"] == "blank_values"]
    assert blanks == ["segment", "qty"]


def test_an_empty_board_lists_every_blank_column_in_one_warning() -> None:
    # mammothsdk#405: a board that reads no column gets one table-level record, not one each.
    blanks = [w for w in review(_doc([{"id": "p1"}])) if w["issue"] == "blank_values"]
    assert len(blanks) == 1
    assert blanks[0]["columns"] == ["segment", "qty", "price"]
    assert "column" not in blanks[0]


def test_zeros_are_reported_as_zeros_and_never_as_blank() -> None:
    # emptyRate is (nulls + zeros) / rows: 48% zeros and no nulls is not "48% blank".
    profiles = [
        {"name": "discount", "type": "measure", "nullRate": 0, "emptyRate": 0.48},
        {"name": "profit", "type": "measure", "nullRate": 0.01, "emptyRate": 0.03},
    ]
    warnings = review(_doc([{"id": "p1"}], profiles=profiles))
    found = {w["column"]: w for w in warnings if "column" in w}
    assert found["discount"]["issue"] == "zero_values"
    assert found["discount"]["detail"] == "48% of discount is 0."
    assert found["profit"]["issue"] == "blank_values"
    assert found["profit"]["detail"] == "1% of profit is blank (null or empty); 2% of profit is 0."


def test_no_profile_means_no_advice() -> None:
    assert review(_doc([{"id": "p1"}], profiles=[])) == []
    assert review({"canvas": None}) == []


def test_profiles_from_view_types_columns_and_measures_blanks() -> None:
    metadata = [
        {"display_name": "product", "type": "TEXT"},
        {"display_name": "qty", "type": "NUMERIC"},
        {"display_name": "day", "type": "DATE"},
    ]
    rows = [{"product": "a", "qty": 1}, {"product": " ", "qty": None}, {"product": "c", "qty": 3}]
    assert profiles_from_view(metadata, rows) == [
        {"name": "product", "type": "dimension", "nullRate": 1 / 3},
        {"name": "qty", "type": "measure", "nullRate": 1 / 3},
        {"name": "day", "type": "date"},
    ]


def test_upload_hints_name_revenue_before_any_dashboard_and_leave_blanks_out() -> None:
    metadata = [
        {"display_name": "qty", "type": "NUMERIC"},
        {"display_name": "price", "type": "NUMERIC"},
    ]
    hints = upload_hints(81, metadata, [{"qty": 2, "price": None}], dataset_id=84)
    assert _issues(hints) == ["money_not_shown"]
    assert hints[0]["fix"] == (
        "mammoth view transform math 81 --input "
        '\'{"dataset_id": 84, "expression": "qty * price", "new_column": "revenue"}\''
    )


def test_unit_price_with_a_numeric_quantity_multiplies_quantity_by_price() -> None:
    metadata = [
        {"display_name": "Unit Price", "type": "NUMERIC"},
        {"display_name": "Quantity", "type": "NUMERIC"},
    ]
    (hint,) = upload_hints(81, metadata, [{"Unit Price": 2, "Quantity": 3}], dataset_id=84)
    assert "add revenue = Quantity * Unit Price" in hint["detail"]
    assert '"expression": "Quantity * Unit Price"' in hint["fix"]


def test_unit_price_with_a_text_quantity_never_multiplies_the_price_by_itself() -> None:
    metadata = [
        {"display_name": "Unit Price", "type": "NUMERIC"},
        {"display_name": "Quantity", "type": "TEXT"},
    ]
    rows = [{"Unit Price": 2, "Quantity": "3"}, {"Unit Price": 4, "Quantity": "N/A"}]
    (hint,) = upload_hints(81, metadata, rows, dataset_id=84)
    assert "Unit Price * Unit Price" not in hint["detail"]
    assert "fix" not in hint
    assert "Quantity is not NUMERIC" in hint["detail"]
    assert "convert it to NUMERIC first" in hint["detail"]


def test_unit_price_alone_is_not_its_own_quantity_on_a_board_review() -> None:
    profiles = [{"name": "Unit Price", "type": "measure"}]
    doc = _doc([{"id": "p1", "measure": "Unit Price", "agg": "sum"}], profiles=profiles)
    warnings = review(doc, 84)
    assert warnings
    assert all("Unit Price * Unit Price" not in str(w) for w in warnings)
    assert all("fix" not in w for w in warnings)


def test_a_view_column_the_dashboard_profile_lacks_is_named_with_the_sync() -> None:
    # A1045: a sync picks the column up. A218: create-blank is refused in-product, and the
    # cause is a guess.
    board = _doc([])
    view = [*[{"name": p["name"]} for p in _PROFILES], {"name": "revenue", "type": "measure"}]
    (warning,) = columns_not_on_dashboard(board, view, 12)
    assert warning["issue"] == "columns_not_on_dashboard"
    assert warning["columns"] == ["revenue"]
    assert warning["fix"] == 'mammoth dashboard action 12 --input \'{"action": "sync"}\' --yes'
    assert "a guess" in warning["detail"]
    assert columns_not_on_dashboard(board, [{"name": "qty"}]) == []
    assert columns_not_on_dashboard(_doc([], profiles=[]), view) == []


def test_a_board_on_one_month_names_the_month_and_the_edit_that_widens_it() -> None:
    """UQA-RT22-01: "total sales and sales by region" opened on December 2018."""
    doc = {"canvas": {"dataset": {"dataview_id": 81}, "period": {"value": "2018-12"}}}
    [warning] = reporting_month(doc, 196)
    assert warning["issue"] == "board_scoped_to_month"
    assert "only 2018-12" in warning["detail"]
    assert warning["fix"].startswith("mammoth dashboard chat edit 196 --input '")
    assert "no reporting month" in warning["fix"]


def test_a_board_over_all_dates_gets_no_scope_warning() -> None:
    assert reporting_month(_doc([]), 196) == []
    assert reporting_month({"canvas": {"period": None}}, 196) == []


def test_a_plain_count_whose_title_reads_as_a_rate_is_flagged_on_a_kpi_and_a_tile() -> None:
    board = _doc(
        [
            {
                "id": "p1",
                "focus": {"kpis": [{"label": "On-time rate", "field": "id", "agg": "count"}]},
                "added": [{"kind": "hbar", "title": "Share of late orders", "agg": "count"}],
            }
        ],
        profiles=[],
    )
    warnings = [w for w in review(board) if w["issue"] == "count_titled_as_rate"]
    assert [w["detail"].split("'")[1] for w in warnings] == ["On-time rate", "Share of late orders"]
    assert all("shows a count, title reads as a rate" in w["detail"] for w in warnings)


def test_a_sum_or_a_count_titled_as_a_count_is_not_flagged() -> None:
    kpis = [
        {"label": "Orders", "field": "id", "agg": "count"},
        {"label": "Delivery rate", "field": "rate", "agg": "avg"},
    ]
    board = _doc([{"id": "p1", "focus": {"kpis": kpis}}], profiles=[])
    assert "count_titled_as_rate" not in _issues(review(board))


def test_summed_unit_price_points_at_the_revenue_column_the_view_already_has() -> None:
    """B5: no new revenue column and no math command when `revenue` already exists."""
    profiles = [*_PROFILES, {"name": "revenue", "type": "measure"}]
    board = _doc(
        [
            {
                "id": "p1",
                "added": [{"kind": "hbar", "dim": "segment", "measure": "price", "agg": "sum"}],
            }
        ],
        profiles,
    )
    finding = next(w for w in review(board, dataset_id=84) if w["issue"] == "unit_price_summed")
    assert "chart the sum of revenue instead" in finding["detail"]
    assert "qty * price" not in finding["detail"]
    assert "fix" not in finding


def test_a_folded_blank_record_keeps_the_zero_rate_detail() -> None:
    profiles = [
        {"name": "a", "type": "measure", "nullRate": 0.01, "emptyRate": 0.03},
        {"name": "b", "type": "measure", "nullRate": 0.02},
    ]
    (record,) = [w for w in review(_doc([{"id": "p1"}], profiles=profiles))]
    assert record["columns"] == ["a", "b"]
    assert "2% of a is 0" in record["detail"]
