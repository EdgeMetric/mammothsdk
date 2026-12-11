"""A bad ``view transform batch`` step is named, and a bad operator is explained.

The steps are bound before anything is sent, so these need no service.
"""

from __future__ import annotations

import asyncio
from types import SimpleNamespace
from typing import Any

import pytest
from mammoth import CopySpec, DateComponent, SetValue, SplitColumnSpec, View

from mammoth_cli.commands.view_ops.batch import _batch_steps, _build_batch, _created_columns
from mammoth_cli.errors.envelope import CliError
from mammoth_cli.services.sdk_service import add_columns_to_view

_BAD_OPERATOR = {"column": "Status", "operator": "NOT_EQUALS", "value": "x"}


def _build(steps: list[dict[str, Any]]) -> None:
    _build_batch(SimpleNamespace(command_id="view.transform.batch"), object(), 1, 2, steps)  # type: ignore[arg-type]


def test_a_step_missing_a_required_field_is_named() -> None:
    steps = [
        {"op": "sort", "input": {"order_by": [{"column": "A", "direction": "ASC"}]}},
        {"op": "sort", "input": {"columns": ["A"]}},
    ]
    with pytest.raises(CliError) as excinfo:
        _build(steps[1:])
    error = excinfo.value
    assert error.message.startswith("steps[0] (sort): ")
    assert "order_by" in error.message
    assert error.details["step_index"] == 0 and error.details["op"] == "sort"


@pytest.mark.parametrize(
    ("op", "field"),
    [("filter", "condition"), ("set-values", "condition")],
)
def test_a_bad_operator_in_a_step_names_the_step_and_the_closest_operator(
    op: str, field: str
) -> None:
    payload: dict[str, Any] = {field: _BAD_OPERATOR}
    if op == "set-values":
        payload["values"] = [{"column": "Status", "value": "y"}]
    with pytest.raises(CliError) as excinfo:
        _build([{"op": op, "input": payload}])
    error = excinfo.value
    assert error.message.startswith(f"steps[0] ({op}): ")
    assert "NOT_EQUALS" in error.message and "Did you mean NE?" in error.message
    assert error.details["step_index"] == 0 and error.details["op"] == op
    assert "NE" in error.details["accepted"]


@pytest.mark.parametrize("op", ["split", "unnest", "pivot"])
def test_a_batch_takes_split_unnest_and_pivot_as_its_last_step(op: str) -> None:
    steps = [{"op": "limit-rows", "input": {"n": 3}}, {"op": op, "input": {}}]

    assert _batch_steps({"steps": steps}) == steps


def test_a_batch_takes_a_split_before_other_steps() -> None:
    steps = [{"op": "split", "input": {}}, {"op": "limit-rows", "input": {"n": 3}}]

    assert _batch_steps({"steps": steps}) == steps


@pytest.mark.parametrize("op", ["unnest", "pivot"])
def test_a_step_that_replaces_the_columns_must_be_last(op: str) -> None:
    with pytest.raises(CliError) as excinfo:
        _batch_steps({"steps": [{"op": op, "input": {}}, {"op": "limit-rows", "input": {"n": 3}}]})
    assert excinfo.value.message.startswith(f"steps[0] ({op})")
    assert excinfo.value.details == {"step": 0, "op": op}


def _view() -> View:
    metadata = [
        {"internal_name": "column_actors", "display_name": "Top Actors", "type": "TEXT"},
        {"internal_name": "column_year", "display_name": "Year", "type": "NUMERIC"},
    ]
    return View(None, {"id": 1, "metadata": metadata}, 2)


def _built(view: View, method: str, **kwargs: Any) -> dict[str, Any]:
    with view.build_only():
        return asyncio.run(getattr(view, method)(**kwargs))["task_spec"]


def test_split_then_trim_the_split_columns_then_unnest_passes_validation() -> None:
    view = _view()
    split = _built(
        view,
        "split_column",
        column="Top Actors",
        delimiter=",",
        new_columns=[SplitColumnSpec("Actor 1"), SplitColumnSpec("Actor 2")],
    )
    steps = [
        {"op": "split", "input": {}},
        {"op": "text", "input": {}},
        {"op": "unnest", "input": {}},
    ]
    assert _batch_steps({"steps": steps}) == steps

    add_columns_to_view(view, _created_columns(split))
    trim = _built(view, "text_transform", columns=["Actor 1", "Actor 2"], trim=True)
    unnest = _built(view, "unnest", columns=["Actor 1", "Actor 2"])

    assert trim["TEXT_TRANSFORM"]
    assert unnest["UNNEST"]["COLUMNS"][0]["COLUMN"] == split["SPLIT"]["AS"][0]["INTERNAL_NAME"]


def test_a_column_a_split_creates_is_unknown_to_a_view_that_was_not_told() -> None:
    view = _view()
    split = _built(
        view,
        "split_column",
        column="Top Actors",
        delimiter=",",
        new_columns=[SplitColumnSpec("A1")],
    )
    assert _created_columns(split)[0]["COLUMN"] == "A1"

    with pytest.raises(Exception, match="A1"):
        _built(view, "text_transform", columns=["A1"], trim=True)


def test_a_copy_columns_new_column_is_carried_to_later_steps() -> None:
    view = _view()
    copy = _built(view, "copy_columns", copies=[CopySpec("Year", as_name="Year 2")])
    add_columns_to_view(view, _created_columns(copy))

    assert view.columns["Year 2"] == _created_columns(copy)[0]["INTERNAL_NAME"]
    assert view.column_types["Year 2"] == _created_columns(copy)[0]["TYPE"]


@pytest.mark.parametrize("last", ["unnest", "pivot"])
def test_a_sort_before_a_step_that_replaces_the_columns_is_refused(last: str) -> None:
    steps = [{"op": "sort", "input": {"order_by": [["A", "ASC"]]}}, {"op": last, "input": {}}]
    with pytest.raises(CliError) as excinfo:
        _batch_steps({"steps": steps})
    assert excinfo.value.message.startswith("steps[0] (sort)")


def test_every_batch_op_that_makes_a_column_carries_it_forward() -> None:
    view = _view()
    substring = _built(view, "substring", column="Top Actors", num_char=3, new_column="Prefix")
    extract = _built(
        view, "extract_date", column="Year", component=DateComponent.YEAR, new_column="Yr"
    )
    copy = _built(view, "copy_columns", copies=[CopySpec("Year", as_name="Year 2")])

    made = [c["COLUMN"] for spec in (substring, extract, copy) for c in _created_columns(spec)]
    assert made == ["Prefix", "Yr", "Year 2"]

    for spec in (substring, extract, copy):
        add_columns_to_view(view, _created_columns(spec))
    # A filter on the substring's column validates once it is carried, as the batch would.
    _built(view, "filter_rows", condition={"column": "Prefix", "operator": "EQ", "value": "Tom"})


@pytest.mark.parametrize("op", ["math", "set-values", "lookup"])
def test_a_batch_takes_math_set_values_and_lookup(op: str) -> None:
    """F-1206: a batch refused lookup/math/set-values, so most prep steps could not go in one."""
    steps = [{"op": op, "input": {}}, {"op": "limit-rows", "input": {"n": 3}}]

    assert _batch_steps({"steps": steps}) == steps


@pytest.mark.parametrize(
    ("op", "payload"),
    [
        ("math", {"expression": "Year + 1"}),
        ("math", {"expression": "Year + 1", "new_column": "N", "existing_column": "Year"}),
        ("set-values", {"values": [{"value": "x"}]}),
        ("lookup", {"source": "Year", "lookup_view_id": 5, "key": "k", "value": "v"}),
    ],
)
def test_a_one_column_step_needs_exactly_one_destination(op: str, payload: dict[str, Any]) -> None:
    with pytest.raises(CliError) as excinfo:
        _build([{"op": op, "input": payload}])
    assert excinfo.value.message.startswith(f"steps[0] ({op}): ")
    assert "new_column or existing_column" in excinfo.value.message


def test_a_math_column_is_carried_to_a_later_step() -> None:
    view = _view()
    math = _built(view, "math", expression="Year + 1", new_column="Next year")
    assert [c["COLUMN"] for c in _created_columns(math)] == ["Next year"]

    add_columns_to_view(view, _created_columns(math))
    _built(view, "filter_rows", condition={"column": "Next year", "operator": "GT", "value": 2000})


def test_a_set_values_column_is_carried_to_a_later_step() -> None:
    view = _view()
    labels = _built(view, "set_values", values=[SetValue("x")], new_column="Label")
    assert [c["COLUMN"] for c in _created_columns(labels)] == ["Label"]

    add_columns_to_view(view, _created_columns(labels))
    _built(view, "filter_rows", condition={"column": "Label", "operator": "EQ", "value": "x"})


def test_a_lookup_column_is_carried_to_a_later_step() -> None:
    view = _view()
    found = _built(
        view, "lookup", source="Year", lookup_view_id=5, key="k", value="v", new_column="Site"
    )
    assert [c["COLUMN"] for c in _created_columns(found)] == ["Site"]

    add_columns_to_view(view, _created_columns(found))
    _built(view, "filter_rows", condition={"column": "Site", "operator": "EQ", "value": "x"})
