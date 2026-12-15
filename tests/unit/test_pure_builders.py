"""Unit tests for the pure parameter builders (``mammoth._pure``).

Every ``build_<op>_params`` is exercised against the **typed spec** inputs the
public View methods take (ConversionSpec, CopySpec, SetValue, ...), asserting
the exact backend dict it emits. A deterministic ``name_gen`` makes generated
INTERNAL_NAMEs reproducible so the asserts are byte-exact.

Coverage goal: 100% line + branch on ``mammoth/_pure/`` — each builder's
new/existing/neither destination paths, optional CONDITION, and enum branches
are covered explicitly, plus the BE-conformance corrections (CONVERT FORMAT
dict, UNNEST/JSON_HANDLE INTERNAL_NAME, literal-fill as SET+IS_EMPTY).
"""

from __future__ import annotations

from collections.abc import Callable

import pytest

from mammoth._expression_parser import parameter_names
from mammoth._pure import builders as b
from mammoth._pure.resolve import (
    build_as_column,
    build_condition,
    next_internal_name,
    resolve_column,
    resolve_columns,
    resolve_order_by,
)
from mammoth.condition import Condition
from mammoth.exceptions import MammothColumnError, MammothValidationError
from mammoth.models.exports import (
    DashboardSpecKey,
    ExportTargetKey,
    HandlerType,
    TriggerType,
)
from mammoth.models.pipeline import (
    AggregateFunction,
    AggregationSpec,
    BulkReplaceMapping,
    ColumnType,
    ConversionSpec,
    CopySpec,
    CrosstabSpec,
    DateComponent,
    DateDelta,
    DateDiffUnit,
    FillDirection,
    FilterType,
    JoinKeySpec,
    JoinSelectSpec,
    JoinType,
    JsonExtractionSpec,
    JsonOpType,
    JsonType,
    Operator,
    RepeatBound,
    RepeatBoundKind,
    RepeatOrder,
    RepeatSeries,
    SaveAsDatasetMode,
    SetValue,
    SortDirection,
    SplitColumnSpec,
    SubstringDirection,
    TextCase,
    WindowFunction,
    WindowRange,
)

pytestmark = pytest.mark.unit

# ── Fixtures: column metadata ──────────────────────────────────
COLS = {"Sales": "c1", "Region": "c2", "Order Date": "c3", "Notes": "c4", "End Date": "c5"}
INTERNALS = ["c1", "c2", "c3", "c4", "c5"]
TYPES = {
    "Sales": "NUMERIC",
    "Region": "TEXT",
    "Order Date": "DATE",
    "Notes": "TEXT",
    "End Date": "DATE",
}


def gen() -> Callable[[], str]:
    """A deterministic internal-name generator: gen1, gen2, gen3, ..."""
    counter = {"n": 0}

    def _g() -> str:
        counter["n"] += 1
        return f"gen{counter['n']}"

    return _g


def cond(value: int = 1000) -> Condition:
    """A simple reusable Condition on the NUMERIC Sales column."""
    return Condition("Sales", Operator.GTE, value)


def built_cond(value: int = 1000) -> dict:
    """The built form of :func:`cond` (fresh dict each call)."""
    return Condition("Sales", Operator.GTE, value).build(COLS, TYPES)


# ===============================================================
# resolve.py
# ===============================================================


class TestResolve:
    def test_resolve_column_display_name(self) -> None:
        assert resolve_column("Sales", COLS, INTERNALS) == "c1"

    def test_resolve_column_passthrough_internal(self) -> None:
        assert resolve_column("c3", COLS, INTERNALS) == "c3"

    def test_resolve_column_unknown_raises(self) -> None:
        with pytest.raises(MammothColumnError):
            resolve_column("Nope", COLS, INTERNALS)

    def test_resolve_columns(self) -> None:
        assert resolve_columns(["Sales", "c2"], COLS, INTERNALS) == ["c1", "c2"]

    def test_next_internal_name_custom(self) -> None:
        assert next_internal_name(gen()) == "gen1"

    def test_next_internal_name_default(self) -> None:
        name = next_internal_name()
        assert name.startswith("column_") and len(name) == len("column_") + 10

    def test_build_as_column_with_name_gen(self) -> None:
        assert build_as_column("New", ColumnType.NUMERIC, name_gen=gen()) == {
            "COLUMN": "New",
            "TYPE": "NUMERIC",
            "INTERNAL_NAME": "gen1",
        }

    def test_build_as_column_explicit_internal(self) -> None:
        assert build_as_column("New", "text", internal_name="fixed") == {
            "COLUMN": "New",
            "TYPE": "TEXT",
            "INTERNAL_NAME": "fixed",
        }

    def test_build_as_column_default_internal(self) -> None:
        spec = build_as_column("New")
        assert spec["COLUMN"] == "New" and spec["TYPE"] == "TEXT"
        assert spec["INTERNAL_NAME"].startswith("column_")

    def test_build_condition_none(self) -> None:
        assert build_condition(None, COLS) is None

    def test_build_condition_raw_dict_passthrough(self) -> None:
        raw = {"c1": {"GTE": {"VALUE": 1}}}
        assert build_condition(raw, COLS) is raw

    def test_build_condition_object(self) -> None:
        assert build_condition(cond(), COLS, TYPES) == built_cond()

    def test_resolve_order_by_with_direction(self) -> None:
        assert resolve_order_by([["Sales", SortDirection.DESC]], COLS) == [["c1", "DESC"]]

    def test_resolve_order_by_default_asc(self) -> None:
        assert resolve_order_by([["Sales"]], COLS) == [["c1", "ASC"]]

    def test_resolve_order_by_passthrough_unknown(self) -> None:
        assert resolve_order_by([["unknown_internal", "ASC"]], COLS) == [
            ["unknown_internal", "ASC"]
        ]


# ===============================================================
# Column operations
# ===============================================================


class TestColumnOps:
    def test_add_column(self) -> None:
        assert b.build_add_column_params("Score", ColumnType.NUMERIC, gen()) == {
            "ADD_COLUMN": [{"COLUMN": "Score", "TYPE": "NUMERIC", "INTERNAL_NAME": "gen1"}]
        }

    def test_add_column_default_type(self) -> None:
        spec = b.build_add_column_params("Notes2")
        assert spec["ADD_COLUMN"][0]["TYPE"] == "TEXT"

    def test_delete(self) -> None:
        assert b.build_delete_params(["Sales", "Region"], COLS, INTERNALS) == {
            "DELETE": ["c1", "c2"]
        }

    def test_copy_with_as_and_condition(self) -> None:
        copies = [
            CopySpec(
                source="Sales", as_name="Sales Copy", type=ColumnType.NUMERIC, condition=cond()
            )
        ]
        assert b.build_copy_params(copies, COLS, INTERNALS, TYPES, gen()) == {
            "COPY": [
                {
                    "SOURCE": "c1",
                    "AS": {"COLUMN": "Sales Copy", "TYPE": "NUMERIC", "INTERNAL_NAME": "gen1"},
                    "CONDITION": built_cond(),
                }
            ],
            "VERSION": 2,
        }

    def test_copy_default_as_no_condition(self) -> None:
        spec = b.build_copy_params([CopySpec(source="Region")], COLS, INTERNALS, name_gen=gen())
        item = spec["COPY"][0]
        assert item["SOURCE"] == "c2"
        assert item["AS"]["COLUMN"] == "Region Copy"
        assert "CONDITION" not in item
        assert spec["VERSION"] == 2

    def test_copy_destination_resolves_internal_name(self) -> None:
        copies = [CopySpec(source="Sales", destination="Region")]
        spec = b.build_copy_params(copies, COLS, INTERNALS, TYPES, gen())
        item = spec["COPY"][0]
        assert item["SOURCE"] == "c1"
        assert item["DESTINATION"] == "c2"
        assert "AS" not in item
        assert "CONDITION" not in item
        assert spec["VERSION"] == 2

    def test_copy_destination_with_condition(self) -> None:
        copies = [CopySpec(source="Sales", destination="Region", condition=cond())]
        spec = b.build_copy_params(copies, COLS, INTERNALS, TYPES, gen())
        item = spec["COPY"][0]
        assert item["SOURCE"] == "c1"
        assert item["DESTINATION"] == "c2"
        assert "AS" not in item
        assert item["CONDITION"] == built_cond()

    def test_copy_destination_passthrough_internal_name(self) -> None:
        # destination given as an internal name (already resolved) passes through.
        copies = [CopySpec(source="Sales", destination="c4")]
        spec = b.build_copy_params(copies, COLS, INTERNALS, TYPES)
        item = spec["COPY"][0]
        assert item["DESTINATION"] == "c4"
        assert "AS" not in item

    def test_copy_as_name_and_destination_raises(self) -> None:
        copies = [CopySpec(source="Sales", as_name="Sales Copy", destination="Region")]
        with pytest.raises(ValueError, match="mutually exclusive"):
            b.build_copy_params(copies, COLS, INTERNALS)

    def test_combine_new_column_with_condition(self) -> None:
        spec = b.build_combine_params(
            ["Region", "Notes"],
            COLS,
            INTERNALS,
            new_column="Combo",
            separator="-",
            condition=cond(),
            column_types=TYPES,
            name_gen=gen(),
        )
        assert spec == {
            "COMBINE": {
                "SOURCE": [{"COLUMN": "c2"}, {"STRING": "-"}, {"COLUMN": "c4"}],
                "AS": {"COLUMN": "Combo", "TYPE": "TEXT", "INTERNAL_NAME": "gen1"},
            },
            "CONDITION": built_cond(),
        }

    def test_combine_existing_column(self) -> None:
        spec = b.build_combine_params(["Region"], COLS, INTERNALS, existing_column="Notes")
        assert spec["COMBINE"]["DESTINATION"] == "c4"
        assert "AS" not in spec["COMBINE"]
        assert "CONDITION" not in spec

    def test_combine_neither_destination(self) -> None:
        spec = b.build_combine_params(["Region", "Notes"], COLS, INTERNALS)
        assert "AS" not in spec["COMBINE"] and "DESTINATION" not in spec["COMBINE"]

    def test_convert_with_format_dict(self) -> None:
        conversions = [ConversionSpec(column="Order Date", to=ColumnType.DATE, format="MM/DD/YYYY")]
        assert b.build_convert_params(conversions, COLS, INTERNALS) == {
            "CONVERT": [
                {"SOURCE": "c3", "TO_TYPE": "DATE", "FORMAT": {"date_format": "MM/DD/YYYY"}}
            ]
        }

    def test_convert_date_formats_follow_the_backend_contract(self) -> None:
        """mvc-service validation.py `_convert`: parse formats at the FORMAT top level,
        the display format under `output_format`, the layout hint as `input_format_preference`."""
        conversions = [
            ConversionSpec(
                column="Order Date",
                to=ColumnType.DATE,
                input_formats=["DD/MM/YYYY", "DD-Mon-YYYY"],
                output_format="DD-Mon-YYYY",
                input_format_preference="uk",
            )
        ]
        assert b.build_convert_params(conversions, COLS, INTERNALS) == {
            "CONVERT": [
                {
                    "SOURCE": "c3",
                    "TO_TYPE": "DATE",
                    "FORMAT": {
                        "postgres_date_format": ["DD/MM/YYYY", "DD-Mon-YYYY"],
                        "output_format": {"postgres_date_format": "DD-Mon-YYYY"},
                        "input_format_preference": "uk",
                    },
                }
            ]
        }

    def test_convert_one_input_format_is_a_string(self) -> None:
        conversions = [ConversionSpec("Order Date", ColumnType.DATE, input_formats=["MM/DD/YYYY"])]
        fmt = b.build_convert_params(conversions, COLS, INTERNALS)["CONVERT"][0]["FORMAT"]
        assert fmt == {"postgres_date_format": "MM/DD/YYYY"}

    def test_convert_format_alias_still_sends_date_format(self) -> None:
        conversions = [
            ConversionSpec(
                "Order Date", ColumnType.DATE, format="%d/%m/%Y", output_format="YYYY-MM-DD"
            )
        ]
        fmt = b.build_convert_params(conversions, COLS, INTERNALS)["CONVERT"][0]["FORMAT"]
        assert fmt == {
            "date_format": "%d/%m/%Y",
            "output_format": {"postgres_date_format": "YYYY-MM-DD"},
        }

    def test_convert_rejects_a_preference_the_backend_refuses(self) -> None:
        conversions = [ConversionSpec("Order Date", ColumnType.DATE, input_format_preference="eu")]  # type: ignore[arg-type]
        with pytest.raises(MammothValidationError, match="'uk', 'us' or 'strict'"):
            b.build_convert_params(conversions, COLS, INTERNALS)

    def test_convert_accepts_the_strict_preference(self) -> None:
        conversions = [
            ConversionSpec("Order Date", ColumnType.DATE, input_format_preference="strict")
        ]
        fmt = b.build_convert_params(conversions, COLS, INTERNALS)["CONVERT"][0]["FORMAT"]
        assert fmt == {"input_format_preference": "strict"}

    def test_convert_date_formats_need_a_date_target(self) -> None:
        conversions = [ConversionSpec("Sales", ColumnType.TEXT, output_format="DD-Mon-YYYY")]
        with pytest.raises(MammothValidationError, match="only when to=DATE"):
            b.build_convert_params(conversions, COLS, INTERNALS)

    def test_convert_no_format(self) -> None:
        conversions = [ConversionSpec(column="Sales", to=ColumnType.TEXT)]
        spec = b.build_convert_params(conversions, COLS, INTERNALS)
        assert spec == {"CONVERT": [{"SOURCE": "c1", "TO_TYPE": "TEXT"}]}
        assert "FORMAT" not in spec["CONVERT"][0]


# ===============================================================
# Filter / Set
# ===============================================================


class TestFilterSet:
    def test_filter_show(self) -> None:
        spec = b.build_filter_params(cond(), COLS, TYPES, FilterType.SHOW, prompt="big sales")
        expected = built_cond()
        expected["FILTER_TYPE"] = "SHOW"
        expected["PROMPT"] = "big sales"
        assert spec == {"SELECT": "ALL", "CONDITION": expected}

    def test_filter_remove(self) -> None:
        spec = b.build_filter_params(cond(), COLS, TYPES, FilterType.REMOVE)
        assert spec["CONDITION"]["FILTER_TYPE"] == "REMOVE"
        assert spec["CONDITION"]["PROMPT"] == ""

    def test_filter_none_condition_branch(self) -> None:
        # Covers the `not isinstance(built, dict)` branch (built is None).
        spec = b.build_filter_params(None, COLS)  # type: ignore[arg-type]
        assert spec == {"SELECT": "ALL", "CONDITION": None}

    def test_set_new_column_value_condition_and_global(self) -> None:
        values = [SetValue("High", condition=cond(10000)), SetValue("Low")]
        spec = b.build_set_params(
            values,
            COLS,
            new_column="Risk",
            column_type=ColumnType.TEXT,
            condition=cond(),
            column_types=TYPES,
            name_gen=gen(),
        )
        # The backend's VERSION 2 VALUES form ignores a task-level CONDITION,
        # so the global condition is folded into every value: AND-ed with a
        # value's own condition, and applied alone to an unconditional value.
        assert spec == {
            "SET": {
                "VALUES": [
                    {
                        "PROVIDER_TYPE": "FIXED",
                        "PROVIDER": "High",
                        "CONDITION": {
                            "AND": [built_cond(10000), built_cond()],
                            "FILTER_TYPE": "SHOW",
                        },
                    },
                    {
                        "PROVIDER_TYPE": "FIXED",
                        "PROVIDER": "Low",
                        "CONDITION": {"FILTER_TYPE": "SHOW", **built_cond()},
                    },
                ],
                "AS": {"COLUMN": "Risk", "TYPE": "TEXT", "INTERNAL_NAME": "gen1"},
            },
            "VERSION": 2,
        }
        assert "CONDITION" not in spec

    def test_set_existing_column_global_condition_only_applies_per_value(self) -> None:
        # The fill-blanks case: one unconditional value plus a task condition.
        # Emitted at task level the backend would overwrite every row.
        spec = b.build_set_params(
            [SetValue("0")],
            COLS,
            existing_column="Sales",
            condition=cond(),
            column_types=TYPES,
        )
        assert spec["SET"]["VALUES"] == [
            {
                "PROVIDER_TYPE": "FIXED",
                "PROVIDER": "0",
                "CONDITION": {"FILTER_TYPE": "SHOW", **built_cond()},
            }
        ]
        assert "CONDITION" not in spec

    def test_set_existing_column_no_global_condition(self) -> None:
        spec = b.build_set_params(
            [SetValue("X")],
            COLS,
            existing_column="Notes",
            internal_names=INTERNALS,
        )
        assert spec["SET"]["DESTINATION"] == "c4"
        assert "AS" not in spec["SET"]
        assert "CONDITION" not in spec

    def test_set_neither_destination(self) -> None:
        spec = b.build_set_params([SetValue("X")], COLS)
        assert "AS" not in spec["SET"] and "DESTINATION" not in spec["SET"]


# ===============================================================
# Math
# ===============================================================


class TestMath:
    def test_math_new_column_with_condition(self) -> None:
        spec = b.build_math_params(
            "Sales * 2",
            COLS,
            new_column="Doubled",
            condition=cond(),
            column_types=TYPES,
            name_gen=gen(),
        )
        assert spec["MATH"]["AS"] == {
            "COLUMN": "Doubled",
            "TYPE": "NUMERIC",
            "INTERNAL_NAME": "gen1",
        }
        assert "EXPRESSION" in spec["MATH"]
        assert spec["CONDITION"] == built_cond()

    def test_math_existing_column(self) -> None:
        spec = b.build_math_params(
            "Sales + 1", COLS, existing_column="Sales", internal_names=INTERNALS
        )
        assert spec["MATH"]["DESTINATION"] == "c1"
        assert "CONDITION" not in spec

    def test_math_neither(self) -> None:
        spec = b.build_math_params("Sales * 2", COLS)
        assert "AS" not in spec["MATH"] and "DESTINATION" not in spec["MATH"]

    def test_math_parameter_token_becomes_a_parameter_atom(self) -> None:
        spec = b.build_math_params("Sales * {tax rate}", COLS, parameter_ids={"tax rate": 7})
        assert spec["MATH"]["EXPRESSION"] == [
            {"TYPE": "COLUMN", "VALUE": "c1"},
            {"TYPE": "OPERATOR", "VALUE": "*"},
            {"TYPE": "NUMBER", "VALUE": {"type": "parameter", "parameter_id": 7}},
        ]

    def test_math_parameter_inside_parentheses(self) -> None:
        spec = b.build_math_params("({a} + 1) * {b}", COLS, parameter_ids={"a": 1, "b": 2})
        atom_a = {"TYPE": "NUMBER", "VALUE": {"type": "parameter", "parameter_id": 1}}
        assert spec["MATH"]["EXPRESSION"][0] == [
            atom_a,
            {"TYPE": "OPERATOR", "VALUE": "+"},
            {"TYPE": "NUMBER", "VALUE": 1},
        ]

    def test_math_unknown_or_unclosed_parameter_is_refused(self) -> None:
        with pytest.raises(ValueError, match="no parameter named 'nope'"):
            b.build_math_params("Sales * {nope}", COLS, parameter_ids={"rate": 1})
        with pytest.raises(ValueError, match="unclosed brace"):
            b.build_math_params("Sales * {rate", COLS, parameter_ids={"rate": 1})

    def test_parameter_names_lists_each_name_once(self) -> None:
        assert parameter_names("Sales * { rate } + {rate} - {fee}") == ["rate", "fee"]
        assert parameter_names("Sales * 2") == []


# ===============================================================
# Text operations
# ===============================================================


class TestTextOps:
    def test_text_transform_case_and_condition(self) -> None:
        spec = b.build_text_transform_params(
            ["Region"],
            COLS,
            INTERNALS,
            case=TextCase.UPPER,
            trim=True,
            condition=cond(),
            column_types=TYPES,
        )
        assert spec == {
            "TEXT_TRANSFORM": {"SOURCE": ["c2"], "TRIM": True, "CASE": "UPPER"},
            "CONDITION": built_cond(),
        }

    def test_text_transform_no_case_no_condition(self) -> None:
        spec = b.build_text_transform_params(["Region", "Notes"], COLS, INTERNALS, trim=True)
        assert spec == {"TEXT_TRANSFORM": {"SOURCE": ["c2", "c4"], "TRIM": True}}

    def test_replace_with_condition(self) -> None:
        spec = b.build_replace_params(
            ["Region"],
            COLS,
            INTERNALS,
            find="NYC",
            replace="New York",
            match_case=True,
            condition=cond(),
            column_types=TYPES,
        )
        assert spec["REPLACE"]["VALUE_PAIR"] == [
            {"SEARCH_VALUE": "NYC", "REPLACE_VALUE": "New York"}
        ]
        assert spec["REPLACE"]["MATCH_CASE"] is True
        assert spec["CONDITION"] == built_cond()

    def test_replace_no_condition(self) -> None:
        spec = b.build_replace_params(["Region"], COLS, INTERNALS, find="a", replace="b")
        assert "CONDITION" not in spec
        assert spec["REPLACE"]["MATCH_CASE"] is False

    def test_bulk_replace_with_condition(self) -> None:
        mapping = [BulkReplaceMapping(search=["6 inch", "8 inch"], replace="CAKE")]
        spec = b.build_bulk_replace_params(
            ["Notes"],
            COLS,
            INTERNALS,
            mapping,
            condition=cond(),
            column_types=TYPES,
        )
        assert spec["REPLACE"]["MAPPING"] == [
            {"SEARCH_VALUE": ["6 inch", "8 inch"], "REPLACE_VALUE": "CAKE"}
        ]
        assert spec["REPLACE"]["MATCH_CASE"] is True
        assert spec["CONDITION"] == built_cond()

    def test_bulk_replace_no_condition(self) -> None:
        mapping = [BulkReplaceMapping(search=["x"], replace="y")]
        spec = b.build_bulk_replace_params(["Notes"], COLS, INTERNALS, mapping)
        assert "CONDITION" not in spec

    def test_split(self) -> None:
        new_cols = [SplitColumnSpec("First"), SplitColumnSpec("Last", type=ColumnType.TEXT)]
        spec = b.build_split_params("Notes", " ", new_cols, COLS, INTERNALS, gen())
        assert spec == {
            "SPLIT": {
                "SOURCE": "c4",
                "DELIMITER": " ",
                "AS": [
                    {"COLUMN": "First", "TYPE": "TEXT", "INTERNAL_NAME": "gen1"},
                    {"COLUMN": "Last", "TYPE": "TEXT", "INTERNAL_NAME": "gen2"},
                ],
            }
        }

    def test_substring_regex_new_column(self) -> None:
        spec = b.build_substring_params(
            "Notes",
            COLS,
            INTERNALS,
            regex_pattern="@(.+)",
            regex_invert=True,
            new_column="Domain",
            name_gen=gen(),
        )
        assert spec["SUBSTRING"]["REGEX"] == {"EXPRESSION": "@(.+)", "INVERT": True}
        assert spec["SUBSTRING"]["AS"]["COLUMN"] == "Domain"

    def test_substring_direction_numchar_existing(self) -> None:
        spec = b.build_substring_params(
            "Notes",
            COLS,
            INTERNALS,
            direction=SubstringDirection.START,
            num_char=3,
            existing_column="Region",
        )
        assert spec["SUBSTRING"]["DIRECTION"] == "START"
        assert spec["SUBSTRING"]["NUM_CHAR"] == 3
        assert spec["SUBSTRING"]["DESTINATION"] == "c2"

    def test_substring_charposition_with_condition_neither_dest(self) -> None:
        spec = b.build_substring_params(
            "Notes",
            COLS,
            INTERNALS,
            direction=SubstringDirection.LEFT,
            char_position=5,
            condition=cond(),
            column_types=TYPES,
        )
        assert spec["SUBSTRING"]["CHAR_POSITION"] == 5
        assert "AS" not in spec["SUBSTRING"] and "DESTINATION" not in spec["SUBSTRING"]
        assert spec["CONDITION"] == built_cond()

    def test_substring_rejects_left_with_numchar(self) -> None:
        with pytest.raises(ValueError, match="LEFT/RIGHT"):
            b.build_substring_params(
                "Notes", COLS, INTERNALS, direction=SubstringDirection.LEFT, num_char=3
            )


# ===============================================================
# Date operations
# ===============================================================


class TestDateOps:
    def test_extract_date_text_component_new(self) -> None:
        spec = b.build_extract_date_params(
            "Order Date",
            DateComponent.WEEKDAY_TEXT,
            COLS,
            INTERNALS,
            new_column="Weekday",
            name_gen=gen(),
        )
        assert spec["EXTRACT_DATE"]["COMPONENT"] == "weekday_text"
        assert spec["EXTRACT_DATE"]["AS"]["TYPE"] == "TEXT"

    def test_extract_date_numeric_component_existing(self) -> None:
        spec = b.build_extract_date_params(
            "Order Date",
            DateComponent.YEAR,
            COLS,
            INTERNALS,
            existing_column="Sales",
        )
        assert spec["EXTRACT_DATE"]["COMPONENT"] == "year"
        assert spec["EXTRACT_DATE"]["DESTINATION"] == "c1"

    def test_extract_date_neither(self) -> None:
        spec = b.build_extract_date_params("Order Date", DateComponent.MONTH, COLS, INTERNALS)
        assert "AS" not in spec["EXTRACT_DATE"] and "DESTINATION" not in spec["EXTRACT_DATE"]

    # The component -> AS.TYPE rule used to be BINARY: a five-member "text" set, everything
    # else NUMERIC. That cannot express DATE, and it mis-typed two composite components.
    # These expectations are not invented -- they are what production actually stores,
    # counted over 16259 real task rows:
    #
    #   year_month_day_as_date -> DATE     (5 rows)   was TEXT      -- DATE unrepresentable
    #   year_month_day         -> TEXT     (6 rows)   was NUMERIC   -- absent from the set
    #   year_month             -> TEXT     (5 rows)   was NUMERIC   -- absent from the set
    #   year_month_number      -> TEXT    (31 rows)   already right
    #   weekday_text/month_text-> TEXT (5+18 rows)    already right
    #   year/month/week/quarter/day/hour/day_of_year -> NUMERIC     already right
    @pytest.mark.parametrize(
        ("component", "expected_type"),
        [
            (DateComponent.YEAR_MONTH_DAY_AS_DATE, "DATE"),
            (DateComponent.YEAR_MONTH_DAY, "TEXT"),
            (DateComponent.YEAR_MONTH, "TEXT"),
            (DateComponent.YEAR_MONTH_NUMBER, "TEXT"),
            (DateComponent.WEEKDAY_TEXT, "TEXT"),
            (DateComponent.MONTH_TEXT, "TEXT"),
            (DateComponent.YEAR, "NUMERIC"),
            (DateComponent.MONTH, "NUMERIC"),
            (DateComponent.WEEK, "NUMERIC"),
            (DateComponent.QUARTER, "NUMERIC"),
            (DateComponent.DAY, "NUMERIC"),
            (DateComponent.HOUR, "NUMERIC"),
            (DateComponent.DAY_OF_YEAR, "NUMERIC"),
        ],
    )
    def test_extract_date_output_type_matches_production(
        self, component: DateComponent, expected_type: str
    ) -> None:
        spec = b.build_extract_date_params(
            "Order Date", component, COLS, INTERNALS, new_column="Out", name_gen=gen()
        )
        assert spec["EXTRACT_DATE"]["AS"]["TYPE"] == expected_type

    def test_every_date_component_has_an_explicit_output_type(self) -> None:
        """No silent default. The old rule's ``else NUMERIC`` meant a newly added component
        was typed NUMERIC without anyone deciding that -- which is exactly how
        ``year_month_day`` and ``year_month`` came to be mis-typed. The map must be TOTAL
        over the enum, so adding a component without classifying it fails here."""
        missing = [c.value for c in DateComponent if c.value not in b.DATE_COMPONENT_TYPE]
        assert not missing, f"unclassified DateComponent(s): {missing}"

    def test_date_diff_new(self) -> None:
        spec = b.build_date_diff_params(
            DateDiffUnit.DAY,
            "Order Date",
            "End Date",
            COLS,
            INTERNALS,
            new_column="Duration",
            name_gen=gen(),
        )
        assert spec["DATE_DIFF"]["COMPONENT"] == "DAY"
        assert spec["DATE_DIFF"]["MINUEND"] == {"TYPE": "COLUMN", "VALUE": "c5"}
        assert spec["DATE_DIFF"]["SUBTRAHEND"] == {"TYPE": "COLUMN", "VALUE": "c3"}
        assert spec["DATE_DIFF"]["AS"]["COLUMN"] == "Duration"

    def test_date_diff_existing(self) -> None:
        spec = b.build_date_diff_params(
            DateDiffUnit.MONTH,
            "Order Date",
            "End Date",
            COLS,
            INTERNALS,
            existing_column="Sales",
        )
        assert spec["DATE_DIFF"]["DESTINATION"] == "c1"

    def test_date_diff_neither(self) -> None:
        spec = b.build_date_diff_params(DateDiffUnit.DAY, "Order Date", "End Date", COLS, INTERNALS)
        assert "AS" not in spec["DATE_DIFF"] and "DESTINATION" not in spec["DATE_DIFF"]

    def test_increment_date_new_with_condition(self) -> None:
        spec = b.build_increment_date_params(
            "Order Date",
            DateDelta(days=30, months=-1),
            COLS,
            INTERNALS,
            new_column="Due",
            condition=cond(),
            column_types=TYPES,
            name_gen=gen(),
        )
        assert spec["INCREMENT_DATE"]["DELTA"] == {"MONTH": -1, "DAY": 30}
        assert spec["INCREMENT_DATE"]["AS"]["TYPE"] == "DATE"
        assert spec["CONDITION"] == built_cond()

    def test_increment_date_existing_no_condition(self) -> None:
        spec = b.build_increment_date_params(
            "Order Date",
            DateDelta(years=1),
            COLS,
            INTERNALS,
            existing_column="Order Date",
        )
        assert spec["INCREMENT_DATE"]["DESTINATION"] == "c3"
        assert "CONDITION" not in spec

    def test_increment_date_neither(self) -> None:
        spec = b.build_increment_date_params("Order Date", DateDelta(days=1), COLS, INTERNALS)
        assert "AS" not in spec["INCREMENT_DATE"] and "DESTINATION" not in spec["INCREMENT_DATE"]


# ===============================================================
# Row operations
# ===============================================================


class TestRowOps:
    def test_fill_with_partition_and_order(self) -> None:
        spec = b.build_fill_params(
            "Sales",
            FillDirection.LAST_VALUE,
            COLS,
            INTERNALS,
            partition_by="Region",
            order_by=[["Order Date", SortDirection.ASC]],
        )
        assert spec == {
            "FILL": {
                "COLUMN": "c1",
                "WITH": "LAST_VALUE",
                "PARTITION_BY": "c2",
                "ORDER_BY": [["c3", "ASC"]],
            }
        }

    def test_fill_minimal(self) -> None:
        spec = b.build_fill_params("Sales", FillDirection.FIRST_VALUE, COLS, INTERNALS)
        assert spec == {"FILL": {"COLUMN": "c1", "WITH": "FIRST_VALUE"}}

    def test_fill_value_set_is_empty(self) -> None:
        assert b.build_fill_value_params("Sales", 0, COLS, INTERNALS) == {
            "SET": {
                "DESTINATION": "c1",
                "VALUES": [
                    {
                        "PROVIDER_TYPE": "FIXED",
                        "PROVIDER": 0,
                        "CONDITION": {"c1": {"IS_EMPTY": True}},
                    }
                ],
            },
            "VERSION": 2,
        }

    def test_limit_with_order(self) -> None:
        spec = b.build_limit_params(10, COLS, order_by=[["Sales", SortDirection.DESC]])
        assert spec == {"LIMIT": {"LIMIT": 10, "BOTTOM": False}, "ORDER_BY": [["c1", "DESC"]]}

    def test_limit_bottom_no_order(self) -> None:
        assert b.build_limit_params(5, COLS, bottom=True) == {"LIMIT": {"LIMIT": 5, "BOTTOM": True}}

    def test_discard_duplicates_with_ignore(self) -> None:
        assert b.build_discard_duplicates_params(COLS, INTERNALS, ["Notes"]) == {
            "DISCARD_DUPLICATES": True,
            "IGNORE_COLUMNS": ["c4"],
        }

    def test_discard_duplicates_all(self) -> None:
        assert b.build_discard_duplicates_params(COLS, INTERNALS) == {
            "DISCARD_DUPLICATES": True,
            "IGNORE_COLUMNS": [],
        }

    def test_unnest_display_names(self) -> None:
        spec = b.build_unnest_params(
            ["Sales", "Region"],
            COLS,
            INTERNALS,
            label_column="Metric",
            value_column="Amount",
            name_gen=gen(),
        )
        assert spec == {
            "UNNEST": {
                "COLUMNS": [
                    {"COLUMN": "c1", "LABEL": "Sales"},
                    {"COLUMN": "c2", "LABEL": "Region"},
                ],
                "LABEL": {"COLUMN": "Metric", "TYPE": "TEXT", "INTERNAL_NAME": "gen1"},
                "VALUE": {"COLUMN": "Amount", "TYPE": "TEXT", "INTERNAL_NAME": "gen2"},
            }
        }

    def test_unnest_internal_name_reverse_lookup(self) -> None:
        # Passing an internal name resolves LABEL back to the display name.
        spec = b.build_unnest_params(["c1"], COLS, INTERNALS, name_gen=gen())
        assert spec["UNNEST"]["COLUMNS"] == [{"COLUMN": "c1", "LABEL": "Sales"}]

    @pytest.mark.parametrize("value_type", ["NUMERIC", "DATE", "TEXT"])
    def test_unnest_value_type_is_caller_supplied(self, value_type: str) -> None:
        """VALUE.TYPE was hardcoded "TEXT" with NO way to override, so unpivoting numeric
        columns produced a TEXT value column. Production disagrees on the majority of rows:
        VALUE.TYPE is NUMERIC 85 / TEXT 28 / DATE 1 across the 114 real UNNEST rows -- i.e.
        the hardcoded default was wrong ~75% of the time and DATE was unreachable.
        """
        spec = b.build_unnest_params(
            ["Sales", "Region"], COLS, INTERNALS, value_type=value_type, name_gen=gen()
        )
        assert spec["UNNEST"]["VALUE"]["TYPE"] == value_type

    def test_unnest_label_type_stays_text(self) -> None:
        """LABEL holds the melted COLUMN NAMES, so TEXT is correct, not a hardcode to fix --
        all 114 production rows have LABEL.TYPE == TEXT. Asserted so a future "make the
        types configurable" sweep does not make a right answer configurable-and-wrong."""
        spec = b.build_unnest_params(
            ["Sales", "Region"], COLS, INTERNALS, value_type="NUMERIC", name_gen=gen()
        )
        assert spec["UNNEST"]["LABEL"]["TYPE"] == "TEXT"


class TestRepeatRows:
    def test_times(self) -> None:
        assert b.build_repeat_params(COLS, INTERNALS, times=2) == {"REPEAT": {"TIMES": 2}}

    def test_new_column_type_with_times_is_refused(self) -> None:
        with pytest.raises(MammothValidationError, match="new_column_type is for"):
            b.build_repeat_params(COLS, INTERNALS, times=2, new_column_type=ColumnType.TEXT)

    def test_new_column_type_with_existing_column_is_refused(self) -> None:
        with pytest.raises(MammothValidationError, match="new_column_type is for"):
            b.build_repeat_params(
                COLS,
                INTERNALS,
                values=["x"],
                existing_column="Notes",
                new_column_type=ColumnType.TEXT,
            )

    def test_times_bounds_pass(self) -> None:
        assert b.build_repeat_params(COLS, INTERNALS, times=10_000) == {"REPEAT": {"TIMES": 10_000}}

    @pytest.mark.parametrize("times", [1, 10_001, True])
    def test_times_out_of_range(self, times: int) -> None:
        with pytest.raises(MammothValidationError, match="times must be a whole number"):
            b.build_repeat_params(COLS, INTERNALS, times=times)

    def test_times_takes_no_column_or_order(self) -> None:
        with pytest.raises(MammothValidationError, match="takes no column"):
            b.build_repeat_params(COLS, INTERNALS, times=3, existing_column="Notes")
        with pytest.raises(MammothValidationError, match="takes no column"):
            b.build_repeat_params(COLS, INTERNALS, times=3, order=RepeatOrder.GROUPED)

    def test_exactly_one_mode(self) -> None:
        with pytest.raises(MammothValidationError, match="exactly one of times, values or series"):
            b.build_repeat_params(COLS, INTERNALS)
        with pytest.raises(MammothValidationError, match="exactly one of times, values or series"):
            b.build_repeat_params(COLS, INTERNALS, times=2, values=["x"], new_column="N")

    def test_values_into_existing_column_keeping_originals(self) -> None:
        spec = b.build_repeat_params(
            COLS,
            INTERNALS,
            values=["x", "y"],
            existing_column="Notes",
            keep_original=True,
            order=RepeatOrder.INTERLEAVED,
        )
        assert spec == {
            "REPEAT": {
                "VALUES": ["x", "y"],
                "DESTINATION": "c4",
                "KEEP_ORIGINAL": True,
                "ORDER": "INTERLEAVED",
            }
        }

    def test_values_into_new_numeric_column(self) -> None:
        spec = b.build_repeat_params(
            COLS,
            INTERNALS,
            values=[1, "2.5"],
            new_column="Rank",
            new_column_type=ColumnType.NUMERIC,
            name_gen=gen(),
        )
        assert spec == {
            "REPEAT": {
                "VALUES": [1, "2.5"],
                "AS": {"COLUMN": "Rank", "TYPE": "NUMERIC", "INTERNAL_NAME": "gen1"},
            }
        }

    def test_values_into_new_column_need_a_text_or_numeric_type(self) -> None:
        with pytest.raises(MammothValidationError, match="TEXT or NUMERIC"):
            b.build_repeat_params(COLS, INTERNALS, values=["x"], new_column="N")
        with pytest.raises(MammothValidationError, match="TEXT or NUMERIC"):
            b.build_repeat_params(
                COLS, INTERNALS, values=["x"], new_column="N", new_column_type=ColumnType.DATE
            )

    def test_values_count_limits(self) -> None:
        with pytest.raises(MammothValidationError, match="1 to 1000 values"):
            b.build_repeat_params(COLS, INTERNALS, values=[], existing_column="Notes")
        with pytest.raises(MammothValidationError, match="1 to 1000 values"):
            b.build_repeat_params(
                COLS, INTERNALS, values=[str(i) for i in range(1001)], existing_column="Notes"
            )

    def test_destination_xor_new_column(self) -> None:
        for kwargs in ({}, {"new_column": "N", "existing_column": "Notes"}):
            with pytest.raises(MammothValidationError, match="exactly one of new_column"):
                b.build_repeat_params(COLS, INTERNALS, values=["x"], **kwargs)  # type: ignore[arg-type]

    def test_keep_original_only_for_values_into_an_existing_column(self) -> None:
        with pytest.raises(MammothValidationError, match="keep_original"):
            b.build_repeat_params(
                COLS,
                INTERNALS,
                values=["x"],
                new_column="N",
                new_column_type=ColumnType.TEXT,
                keep_original=True,
            )
        with pytest.raises(MammothValidationError, match="keep_original"):
            b.build_repeat_params(
                COLS,
                INTERNALS,
                series=RepeatSeries(1, 3, step=1),
                existing_column="Sales",
                keep_original=True,
            )

    def test_date_series_with_moving_bounds(self) -> None:
        series = RepeatSeries(
            RepeatBound(RepeatBoundKind.EARLIEST, column="Order Date"),
            RepeatBound(RepeatBoundKind.TODAY),
            delta=DateDelta(months=3),
        )
        spec = b.build_repeat_params(
            COLS, INTERNALS, series=series, new_column="Quarter", name_gen=gen()
        )
        assert spec == {
            "REPEAT": {
                "SERIES": {
                    "START": {"KIND": "EARLIEST", "COLUMN": "c3"},
                    "END": {"KIND": "TODAY"},
                    "DELTA": {"MONTH": 3},
                },
                "AS": {"COLUMN": "Quarter", "TYPE": "DATE", "INTERNAL_NAME": "gen1"},
            }
        }

    def test_date_series_with_fixed_dates_and_start_of_year(self) -> None:
        fixed = RepeatSeries("2026-01-01", "2026-12-31", delta=DateDelta(days=1))
        assert b.build_repeat_params(COLS, INTERNALS, series=fixed, existing_column="End Date") == {
            "REPEAT": {
                "SERIES": {"START": "2026-01-01", "END": "2026-12-31", "DELTA": {"DAY": 1}},
                "DESTINATION": "c5",
            }
        }
        moving = RepeatSeries(
            RepeatBound(RepeatBoundKind.START_OF_YEAR), "2026-12-31", delta=DateDelta(weeks=1)
        )
        built = b.build_repeat_params(COLS, INTERNALS, series=moving, existing_column="End Date")
        assert built["REPEAT"]["SERIES"]["START"] == {"KIND": "START_OF_YEAR"}

    def test_number_series_into_new_column_is_numeric(self) -> None:
        spec = b.build_repeat_params(
            COLS, INTERNALS, series=RepeatSeries(0, 1, step=0.1), new_column="T", name_gen=gen()
        )
        assert spec["REPEAT"]["SERIES"] == {"START": 0, "END": 1, "STEP": 0.1}
        assert spec["REPEAT"]["AS"]["TYPE"] == "NUMERIC"

    def test_series_new_column_type_must_match_the_series(self) -> None:
        with pytest.raises(MammothValidationError, match="series writes NUMERIC"):
            b.build_repeat_params(
                COLS,
                INTERNALS,
                series=RepeatSeries(1, 3, step=1),
                new_column="N",
                new_column_type=ColumnType.TEXT,
            )

    @pytest.mark.parametrize(
        "series,match",
        [
            (RepeatSeries(1, 3), "exactly one of delta or step"),
            (RepeatSeries("2026-01-01", "2026-02-01", delta=DateDelta(days=1), step=1), "exactly"),
            (RepeatSeries(1, 3, step=0), "step must be greater than 0"),
            (RepeatSeries(1, 3, step=-1), "step must be greater than 0"),
            (RepeatSeries("2026-01-01", "2026-02-01", delta=DateDelta()), "exactly one of years"),
            (
                RepeatSeries("2026-01-01", "2026-02-01", delta=DateDelta(days=1, weeks=1)),
                "exactly one of years",
            ),
            (RepeatSeries("2026-01-01", "2026-02-01", delta=DateDelta(hours=1)), "exactly one"),
            (RepeatSeries("2026-01-01", "2026-02-01", delta=DateDelta(days=-1)), "1 or more"),
            (
                RepeatSeries(RepeatBound(RepeatBoundKind.TODAY), "2026-02-01", DateDelta(days=1)),
                "not valid here",
            ),
            (
                RepeatSeries(
                    "2026-01-01", RepeatBound(RepeatBoundKind.START_OF_YEAR), DateDelta(days=1)
                ),
                "not valid here",
            ),
            (
                RepeatSeries(RepeatBound(RepeatBoundKind.START_OF_YEAR), 3, step=1),
                "not valid here",
            ),
            (
                RepeatSeries(
                    RepeatBound(RepeatBoundKind.EARLIEST), "2026-02-01", DateDelta(days=1)
                ),
                "bound column with EARLIEST",
            ),
        ],
    )
    def test_invalid_series(self, series: RepeatSeries, match: str) -> None:
        with pytest.raises(MammothValidationError, match=match):
            b.build_repeat_params(COLS, INTERNALS, series=series, existing_column="Sales")

    def test_earliest_bound_resolves_an_unknown_column_loudly(self) -> None:
        series = RepeatSeries(
            RepeatBound(RepeatBoundKind.EARLIEST, column="Nope"), "2026-02-01", DateDelta(days=1)
        )
        with pytest.raises(MammothColumnError):
            b.build_repeat_params(COLS, INTERNALS, series=series, existing_column="End Date")


# ===============================================================
# Aggregation
# ===============================================================


class TestAggregation:
    def test_pivot_with_delimiter_and_condition(self) -> None:
        aggs = [
            AggregationSpec(column="Sales", function=AggregateFunction.SUM, as_name="Total"),
            AggregationSpec(column="Notes", function=AggregateFunction.CONCAT, delimiter=", "),
        ]
        spec = b.build_pivot_params(
            ["Region"],
            aggs,
            COLS,
            INTERNALS,
            condition=cond(),
            column_types=TYPES,
        )
        assert spec["PIVOT"]["GROUP_BY"] == [{"COLUMN": "c2", "ORDER": 0}]
        assert spec["PIVOT"]["SELECT"] == [
            {"ORDER": 1, "FUNCTION": "SUM", "COLUMN": "c1", "AS": "Total"},
            {
                "ORDER": 2,
                "FUNCTION": "CONCAT",
                "COLUMN": "c4",
                "AS": "CONCAT_Notes",
                "DELIMITER": ", ",
            },
        ]
        assert spec["PIVOT"]["CONDITION"] == built_cond()

    def test_pivot_no_condition_default_as(self) -> None:
        aggs = [AggregationSpec(column="Sales", function=AggregateFunction.AVG)]
        spec = b.build_pivot_params(["Region"], aggs, COLS, INTERNALS)
        assert spec["PIVOT"]["SELECT"][0]["AS"] == "AVG_Sales"
        assert "DELIMITER" not in spec["PIVOT"]["SELECT"][0]
        assert "CONDITION" not in spec["PIVOT"]

    @pytest.mark.parametrize(
        ("fn", "keyword"),
        [
            (AggregateFunction.COUNT, "COUNT"),
            (AggregateFunction.COUNT_DISTINCT, "DISTINCT_COUNT"),
            (AggregateFunction.SUM, "SUM"),
            (AggregateFunction.AVG, "AVG"),
            (AggregateFunction.MIN, "MIN"),
            (AggregateFunction.MAX, "MAX"),
            (AggregateFunction.STDDEV, "STDDEV"),
            (AggregateFunction.CONCAT, "CONCAT"),
        ],
    )
    def test_pivot_sends_each_accepted_function_as_the_server_keyword(
        self, fn: AggregateFunction, keyword: str
    ) -> None:
        aggs = [AggregationSpec(column="Sales", function=fn)]
        spec = b.build_pivot_params(["Region"], aggs, COLS, INTERNALS)
        assert spec["PIVOT"]["SELECT"][0]["FUNCTION"] == keyword

    @pytest.mark.parametrize(
        "fn",
        [
            AggregateFunction.VARIANCE,
            AggregateFunction.MEDIAN,
            AggregateFunction.FIRST,
            AggregateFunction.LAST,
        ],
    )
    def test_pivot_refuses_a_function_the_server_rejects(self, fn: AggregateFunction) -> None:
        aggs = [
            AggregationSpec(column="Sales", function=AggregateFunction.SUM),
            AggregationSpec(column="Sales", function=fn),
        ]
        with pytest.raises(MammothValidationError, match=f"does not support the {fn.value}"):
            b.build_pivot_params(["Region"], aggs, COLS, INTERNALS)

    def test_window_column_partition_order_new(self) -> None:
        spec = b.build_window_params(
            WindowFunction.SUM,
            COLS,
            INTERNALS,
            column="Sales",
            new_column="Running",
            partition_by=["Region"],
            order_by=[["Order Date", SortDirection.ASC]],
            range_type=WindowRange.RUNNING,
            name_gen=gen(),
        )
        assert spec["WINDOW"]["EVALUATE"] == {
            "FUNCTION": "SUM",
            "SOURCES": "c1",
            "ARGUMENTS": ["c1"],
        }
        assert spec["WINDOW"]["RANGE"] == "RUNNING"
        assert spec["WINDOW"]["AS"]["COLUMN"] == "Running"
        assert spec["WINDOW"]["GROUP_BY"] == [{"COLUMN": "c2"}]
        assert spec["WINDOW"]["ORDER_BY"] == [["c3", "ASC"]]

    def test_window_no_column_existing(self) -> None:
        spec = b.build_window_params(
            WindowFunction.ROW_NUMBER,
            COLS,
            INTERNALS,
            existing_column="Sales",
        )
        assert "SOURCES" not in spec["WINDOW"]["EVALUATE"]
        assert spec["WINDOW"]["DESTINATION"] == "c1"
        assert spec["WINDOW"]["RANGE"] == "UNBOUNDED"

    def test_window_neither_dest(self) -> None:
        spec = b.build_window_params(WindowFunction.RANK, COLS, INTERNALS)
        assert "AS" not in spec["WINDOW"] and "DESTINATION" not in spec["WINDOW"]
        assert "GROUP_BY" not in spec["WINDOW"] and "ORDER_BY" not in spec["WINDOW"]

    def test_crosstab_with_value_column(self) -> None:
        tp = b.build_crosstab_params(
            ["Region"],
            "Notes",
            CrosstabSpec(function=AggregateFunction.SUM, column="Sales"),
            "Region x Notes",
            COLS,
            INTERNALS,
            TYPES,
        )
        assert tp["DS_NAME"] == "Region x Notes"
        assert tp["TARGET_DS_ID"] is None
        assert tp["SAVE_AS_DS_MODE"] == "REPLACE_IN_DS"
        assert tp["COLUMNS_USED"] == {
            "c2": {"display_name": "Region", "internal_name": "c2", "type": "TEXT"},
            "c4": {"display_name": "Notes", "internal_name": "c4", "type": "TEXT"},
            "c1": {"display_name": "Sales", "internal_name": "c1", "type": "NUMERIC"},
        }
        ct = tp["TRANSFORM"]["CROSSTAB"]
        assert ct["ROWS"] == [{"COLUMN": "c2", "TYPE": "TEXT"}]
        assert ct["COLUMNS"] == [{"COLUMN": "c4", "TYPE": "TEXT"}]
        assert ct["SELECT"] == [{"FUNCTION": "SUM", "COLUMN": "c1"}]

    def test_crosstab_count_no_column(self) -> None:
        tp = b.build_crosstab_params(
            ["Region"],
            "Notes",
            CrosstabSpec(function=AggregateFunction.COUNT),
            "DS",
            COLS,
            INTERNALS,
            TYPES,
        )
        assert tp["TRANSFORM"]["CROSSTAB"]["SELECT"] == [{"FUNCTION": "COUNT"}]
        # COUNT references no value column → not in COLUMNS_USED.
        assert set(tp["COLUMNS_USED"]) == {"c2", "c4"}

    def test_crosstab_distinct_count_keyword_remap(self) -> None:
        # SDK enum spells it COUNT_DISTINCT; the crosstab backend wants
        # DISTINCT_COUNT (different word order).
        tp = b.build_crosstab_params(
            ["Region"],
            "Notes",
            CrosstabSpec(function=AggregateFunction.COUNT_DISTINCT, column="Sales"),
            "DS",
            COLS,
            INTERNALS,
            TYPES,
        )
        assert tp["TRANSFORM"]["CROSSTAB"]["SELECT"] == [
            {"FUNCTION": "DISTINCT_COUNT", "COLUMN": "c1"}
        ]

    def test_crosstab_multi_aggregation_list(self) -> None:
        tp = b.build_crosstab_params(
            ["Region"],
            "Notes",
            [
                CrosstabSpec(function=AggregateFunction.COUNT),
                CrosstabSpec(function=AggregateFunction.SUM, column="Sales"),
            ],
            "DS",
            COLS,
            INTERNALS,
            TYPES,
            save_as_mode=SaveAsDatasetMode.APPEND,
            target_ds_id=42,
        )
        assert tp["SAVE_AS_DS_MODE"] == "APPEND_TO_DS"
        assert tp["TARGET_DS_ID"] == 42
        assert tp["TRANSFORM"]["CROSSTAB"]["SELECT"] == [
            {"FUNCTION": "COUNT"},
            {"FUNCTION": "SUM", "COLUMN": "c1"},
        ]


class TestCrosstabValidation:
    """Negative + edge cases — every validation branch must raise."""

    def _xtab(self, select, dataset_name="DS"):
        return b.build_crosstab_params(
            ["Region"], "Notes", select, dataset_name, COLS, INTERNALS, TYPES
        )

    def test_empty_dataset_name_raises(self) -> None:
        with pytest.raises(MammothValidationError) as exc:
            self._xtab(CrosstabSpec(function=AggregateFunction.COUNT), dataset_name="")
        assert exc.value.message == b.ERR_CROSSTAB_DATASET_NAME

    def test_empty_select_list_raises(self) -> None:
        with pytest.raises(MammothValidationError) as exc:
            self._xtab([])
        assert exc.value.message == b.ERR_CROSSTAB_EMPTY_SELECT

    @pytest.mark.parametrize(
        "fn",
        [
            AggregateFunction.MEDIAN,
            AggregateFunction.FIRST,
            AggregateFunction.LAST,
            AggregateFunction.CONCAT,
        ],
    )
    def test_unsupported_function_raises_with_supported_list(self, fn) -> None:
        with pytest.raises(MammothValidationError) as exc:
            self._xtab(CrosstabSpec(function=fn, column="Sales"))
        assert fn.value in exc.value.message
        # The error advertises the allowed functions and carries them in details.
        assert "SUM" in exc.value.message
        assert exc.value.details["function"] == fn.value
        # `supported` advertises the SDK enum values a caller passes, NOT the
        # backend wire keyword (COUNT_DISTINCT -> DISTINCT_COUNT remap happens
        # only when building a *valid* payload).
        assert "COUNT_DISTINCT" in exc.value.details["supported"]
        assert "DISTINCT_COUNT" not in exc.value.details["supported"]

    def test_count_with_column_raises(self) -> None:
        with pytest.raises(MammothValidationError) as exc:
            self._xtab(CrosstabSpec(function=AggregateFunction.COUNT, column="Sales"))
        assert "COUNT" in exc.value.message
        assert exc.value.details["column"] == "Sales"

    @pytest.mark.parametrize(
        "fn",
        [
            AggregateFunction.SUM,
            AggregateFunction.AVG,
            AggregateFunction.MIN,
            AggregateFunction.MAX,
            AggregateFunction.STDDEV,
            AggregateFunction.VARIANCE,
            AggregateFunction.COUNT_DISTINCT,
        ],
    )
    def test_non_count_without_column_raises(self, fn) -> None:
        with pytest.raises(MammothValidationError) as exc:
            self._xtab(CrosstabSpec(function=fn))
        assert exc.value.message == b.ERR_CROSSTAB_MISSING_COLUMN.format(fn=fn.value)

    def test_one_bad_spec_in_a_list_still_raises(self) -> None:
        # A valid COUNT followed by an invalid SUM-without-column.
        with pytest.raises(MammothValidationError):
            self._xtab(
                [
                    CrosstabSpec(function=AggregateFunction.COUNT),
                    CrosstabSpec(function=AggregateFunction.SUM),
                ]
            )

    def test_unknown_row_column_raises_column_error(self) -> None:
        with pytest.raises(MammothColumnError):
            b.build_crosstab_params(
                ["NoSuchCol"],
                "Notes",
                CrosstabSpec(function=AggregateFunction.COUNT),
                "DS",
                COLS,
                INTERNALS,
                TYPES,
            )

    def test_unknown_pivot_column_raises_column_error(self) -> None:
        with pytest.raises(MammothColumnError):
            b.build_crosstab_params(
                ["Region"],
                "NoSuchPivot",
                CrosstabSpec(function=AggregateFunction.COUNT),
                "DS",
                COLS,
                INTERNALS,
                TYPES,
            )

    def test_date_row_emits_date_type(self) -> None:
        # Edge: a DATE row column carries its live TYPE (not defaulted to TEXT).
        tp = b.build_crosstab_params(
            ["Order Date"],
            "Notes",
            CrosstabSpec(function=AggregateFunction.COUNT),
            "DS",
            COLS,
            INTERNALS,
            TYPES,
        )
        assert tp["TRANSFORM"]["CROSSTAB"]["ROWS"] == [{"COLUMN": "c3", "TYPE": "DATE"}]


class TestBranchOut:
    """build_branch_out_params — shapes + validation (happy, edge, negative)."""

    def test_new_dataset_shape(self) -> None:
        tp = b.build_branch_out_params("Fresh DS")
        assert tp == {
            "DS_NAME": "Fresh DS",
            "TARGET_DS_ID": None,
            "SAVE_AS_DS_MODE": "REPLACE_IN_DS",
            "COLUMN_MAPPING": {},
            "TARGET_DS_LABEL_IDS": None,
            "TRANSFORM": None,
        }

    def test_omitted_name_uses_product_default(self) -> None:
        tp = b.build_branch_out_params()
        assert tp["DS_NAME"] == b.DEFAULT_BRANCH_OUT_DATASET_NAME == "Result Dataset"

    def test_given_name_wins_over_default(self) -> None:
        assert b.build_branch_out_params("Orders")["DS_NAME"] == "Orders"

    def test_existing_dataset_append_with_mapping_and_labels(self) -> None:
        tp = b.build_branch_out_params(
            "Existing",
            target_ds_id=7,
            save_as_mode=SaveAsDatasetMode.APPEND,
            column_mapping={"Sales": "Revenue"},
            label_ids=[3, 4],
        )
        assert tp["TARGET_DS_ID"] == 7
        assert tp["SAVE_AS_DS_MODE"] == "APPEND_TO_DS"
        assert tp["COLUMN_MAPPING"] == {"Sales": "Revenue"}
        assert tp["TARGET_DS_LABEL_IDS"] == [3, 4]
        assert tp["TRANSFORM"] is None

    def test_empty_dataset_name_raises(self) -> None:
        with pytest.raises(MammothValidationError) as exc:
            b.build_branch_out_params("")
        assert exc.value.message == b.ERR_BRANCHOUT_DATASET_NAME

    def test_append_without_target_raises(self) -> None:
        with pytest.raises(MammothValidationError) as exc:
            b.build_branch_out_params("DS", save_as_mode=SaveAsDatasetMode.APPEND)
        assert exc.value.message == b.ERR_BRANCHOUT_APPEND_NO_TARGET
        assert exc.value.details["save_as_mode"] == "APPEND_TO_DS"

    def test_append_with_target_is_allowed(self) -> None:
        tp = b.build_branch_out_params("DS", target_ds_id=9, save_as_mode=SaveAsDatasetMode.APPEND)
        assert tp["TARGET_DS_ID"] == 9

    # ===============================================================
    # Advanced operations
    # ===============================================================

    def test_cross_project_adds_the_web_apps_trio_and_user(self) -> None:
        tp = b.build_branch_out_params(
            "Feed", target_project_id=57, source_project_id=58, user_id=5
        )
        assert tp["USER_ID"] == 5
        assert tp["export_project"] is True
        assert tp["project_id"] == 57
        assert tp["source_project_id"] == 58
        assert tp["TARGET_DS_ID"] is None

    def test_same_project_target_is_not_flagged_as_cross_project(self) -> None:
        tp = b.build_branch_out_params(
            "Feed", target_project_id=58, source_project_id=58, user_id=5
        )
        assert tp["export_project"] is False and tp["project_id"] == 58

    def test_cross_project_without_user_raises(self) -> None:
        with pytest.raises(MammothValidationError):
            b.build_branch_out_params("Feed", target_project_id=57, source_project_id=58)

    def test_default_shape_carries_no_project_keys(self) -> None:
        tp = b.build_branch_out_params("Fresh DS")
        assert "USER_ID" not in tp and "project_id" not in tp


class TestAdvanced:
    def test_join_foreign_unknown_display_name_fails_before_payload(self) -> None:
        with pytest.raises(MammothColumnError):
            b.build_join_params(
                2050,
                JoinType.LEFT,
                on=[JoinKeySpec(left="Region", right="Missing")],
                select=["Category"],
                col_map=COLS,
                internal_names=INTERNALS,
                foreign_columns={"Customer ID": "fc1", "Category": "fc2"},
            )

    def test_lookup_resolves_foreign_display_names(self) -> None:
        spec = b.build_lookup_params(
            "Region",
            2055,
            key="Customer ID",
            value="Category",
            col_map=COLS,
            internal_names=INTERNALS,
            foreign_columns={"Customer ID": "fc1", "Category": "fc2"},
            new_column="Looked Up",
            name_gen=gen(),
        )
        assert spec["LOOKUP"]["KEY"] == "fc1"
        assert spec["LOOKUP"]["VALUE"] == "fc2"

    def test_join_foreign_columns_and_prefix(self) -> None:
        foreign = {"Customer ID": "fc1", "Category": "fc2"}
        spec = b.build_join_params(
            2050,
            JoinType.LEFT,
            on=[JoinKeySpec(left="Region", right="Customer ID")],
            select=["Category", JoinSelectSpec(column="Category", alias="Cat")],
            col_map=COLS,
            internal_names=INTERNALS,
            foreign_columns=foreign,
            column_prefix="L_",
            join_id="testjoin",
        )
        assert spec == {
            "JOIN": {
                "JOIN_ID": "testjoin",
                "DATAVIEW_ID": 2050,
                "TYPE": "LEFT",
                "ON": [{"LEFT": "c2", "RIGHT": "fc1"}],
                "SELECT": [
                    {"COLUMN": "fc2", "ALIAS": "Category"},
                    {"COLUMN": "fc2", "ALIAS": "Cat"},
                ],
                "COLUMN_PREFIX": "L_",
            }
        }

    def test_join_no_foreign_columns_default_alias_uuid(self) -> None:
        spec = b.build_join_params(
            2051,
            JoinType.INNER,
            on=[JoinKeySpec(left="Region", right="column_x")],
            select=["column_y", JoinSelectSpec(column="column_z")],
            col_map=COLS,
            internal_names=INTERNALS,
        )
        join = spec["JOIN"]
        assert join["ON"] == [{"LEFT": "c2", "RIGHT": "column_x"}]
        assert join["SELECT"] == [
            {"COLUMN": "column_y", "ALIAS": "column_y"},
            {"COLUMN": "column_z", "ALIAS": "column_z"},
        ]
        assert isinstance(join["JOIN_ID"], str) and len(join["JOIN_ID"]) == 8
        assert "COLUMN_PREFIX" not in join

    def test_lookup_new(self) -> None:
        spec = b.build_lookup_params(
            "Region",
            2055,
            key="k",
            value="v",
            col_map=COLS,
            internal_names=INTERNALS,
            new_column="Looked Up",
            name_gen=gen(),
        )
        assert spec["LOOKUP"] == {
            "DATAVIEW_ID": 2055,
            "SOURCE": "c2",
            "KEY": "k",
            "VALUE": "v",
            "AS": {"COLUMN": "Looked Up", "TYPE": "TEXT", "INTERNAL_NAME": "gen1"},
        }

    def test_lookup_existing(self) -> None:
        spec = b.build_lookup_params(
            "Region",
            2055,
            key="k",
            value="v",
            col_map=COLS,
            internal_names=INTERNALS,
            existing_column="Notes",
        )
        assert spec["LOOKUP"]["DESTINATION"] == "c4"

    @pytest.mark.parametrize("column_type", ["NUMERIC", "DATE", "TEXT"])
    def test_lookup_new_column_type_is_caller_supplied(self, column_type: str) -> None:
        """AS.TYPE was the literal "TEXT" with no override, so a lookup that fetches a
        number or a date created a TEXT column and the values arrived as strings.
        Production: TEXT 254 / NUMERIC 244 / DATE 17 -- the hardcode was wrong on roughly
        half of all real LOOKUP rows. The type belongs to the FOREIGN view's value column,
        which this pure builder cannot see, so the caller supplies it."""
        spec = b.build_lookup_params(
            "Region",
            2055,
            key="k",
            value="v",
            col_map=COLS,
            internal_names=INTERNALS,
            new_column="Looked Up",
            new_column_type=column_type,
            name_gen=gen(),
        )
        assert spec["LOOKUP"]["AS"]["TYPE"] == column_type

    def test_lookup_neither(self) -> None:
        spec = b.build_lookup_params(
            "Region", 1, key="k", value="v", col_map=COLS, internal_names=INTERNALS
        )
        assert "AS" not in spec["LOOKUP"] and "DESTINATION" not in spec["LOOKUP"]

    def test_json_extract_extractions_object(self) -> None:
        extractions = [
            JsonExtractionSpec(key="name", as_name="Name"),
            JsonExtractionSpec(key="age", as_name="Age", type=ColumnType.NUMERIC),
        ]
        spec = b.build_json_extract_params(
            "Notes",
            COLS,
            INTERNALS,
            extractions=extractions,
            name_gen=gen(),
        )
        jh = spec["JSON_HANDLE"]
        assert jh["TYPE"] == "JSON_OBJECT"
        assert jh["JSON_OBJECT_OP_TYPE"] == "JSON_OBJECT_TO_COLUMNS"
        assert jh["JSON_EXTRACT"] == [
            {"COLUMN": "Name", "KEY": "name", "TYPE": "TEXT", "INTERNAL_NAME": "gen1"},
            {"COLUMN": "Age", "KEY": "age", "TYPE": "NUMERIC", "INTERNAL_NAME": "gen2"},
        ]

    def test_json_extract_nested_key_paths(self) -> None:
        extractions = [
            JsonExtractionSpec(key=["company", "location", "country"]),
            JsonExtractionSpec(key=["orders", 0, "total"], as_name="First total"),
        ]
        spec = b.build_json_extract_params(
            "Notes", COLS, INTERNALS, extractions=extractions, name_gen=gen()
        )
        assert spec["JSON_HANDLE"]["JSON_EXTRACT"] == [
            {
                "COLUMN": "company.location.country",
                "KEY": ["company", "location", "country"],
                "TYPE": "TEXT",
                "INTERNAL_NAME": "gen1",
            },
            {
                "COLUMN": "First total",
                "KEY": ["orders", 0, "total"],
                "TYPE": "TEXT",
                "INTERNAL_NAME": "gen2",
            },
        ]

    @pytest.mark.parametrize("key", [[], ["a", -1], ["a", True], ["a", 1.5], ["a", None]])
    def test_json_extract_invalid_key_path_is_refused(self, key: list) -> None:
        with pytest.raises(MammothValidationError, match="key path"):
            b.build_json_extract_params(
                "Notes", COLS, INTERNALS, extractions=[JsonExtractionSpec(key=key)]
            )

    def test_json_extract_keys_list_op_override_wrong_count_raises(self) -> None:
        """DBAdapter's json_handle asserts ``len(column_spec) == 2`` for
        JSON_LIST_TO_ROWS; a single key used to sail through and reach the
        backend as a one-element JSON_EXTRACT, which emptied the view (task
        runtime error 7000). It must never leave this builder.
        """
        with pytest.raises(ValueError, match="exactly two"):
            b.build_json_extract_params(
                "Notes",
                COLS,
                INTERNALS,
                json_type=JsonType.LIST,
                keys=["a"],
                keep_source=True,
                op_type=JsonOpType.JSON_LIST_TO_ROWS,
                name_gen=gen(),
            )

    def test_json_extract_list_to_rows_defaults_to_item_and_index(self) -> None:
        """With no ``keys``/``extractions``, JSON_LIST_TO_ROWS gets the
        product's own Item (TEXT) + Index (NUMERIC) pair, each with an
        INTERNAL_NAME like every other extract spec.
        """
        spec = b.build_json_extract_params(
            "Notes",
            COLS,
            INTERNALS,
            json_type=JsonType.LIST,
            name_gen=gen(),
        )
        jh = spec["JSON_HANDLE"]
        assert jh["TYPE"] == "JSON_LIST"
        assert jh["JSON_LIST_OP_TYPE"] == "JSON_LIST_TO_ROWS"
        assert jh["JSON_EXTRACT"] == [
            {"COLUMN": "Item", "TYPE": "TEXT", "_IS_ITEM": 0, "INTERNAL_NAME": "gen1"},
            {"COLUMN": "Index", "TYPE": "NUMERIC", "_IS_INDEX": 0, "INTERNAL_NAME": "gen2"},
        ]

    def test_json_extract_list_to_rows_explicit_two_specs_passes_through(self) -> None:
        extractions = [
            JsonExtractionSpec(key="item", as_name="Item"),
            JsonExtractionSpec(key="index", as_name="Index", type=ColumnType.NUMERIC),
        ]
        spec = b.build_json_extract_params(
            "Notes",
            COLS,
            INTERNALS,
            json_type=JsonType.LIST,
            extractions=extractions,
            name_gen=gen(),
        )
        assert len(spec["JSON_HANDLE"]["JSON_EXTRACT"]) == 2

    def test_json_extract_empty(self) -> None:
        spec = b.build_json_extract_params("Notes", COLS, INTERNALS)
        assert spec["JSON_HANDLE"]["JSON_EXTRACT"] == []

    def test_gen_ai_with_assistant_data_and_derivation(self) -> None:
        spec = b.build_gen_ai_params(
            "classify",
            ["Notes"],
            COLS,
            INTERNALS,
            new_column="Sentiment",
            assistant_data=["hint"],
            context_columns_derivation=True,
            name_gen=gen(),
        )
        assert spec["GEN_AI"] == {
            "AS": {"COLUMN": "Sentiment", "TYPE": "TEXT", "INTERNAL_NAME": "gen1"},
            "ASSISTANT_DATA": ["hint"],
            "query": "classify",
            "context_columns": ["c4"],
            "context_columns_derivation": True,
        }

    def test_gen_ai_defaults(self) -> None:
        spec = b.build_gen_ai_params("do it", ["Notes"], COLS, INTERNALS)
        assert spec["GEN_AI"]["ASSISTANT_DATA"] == []
        assert "context_columns_derivation" not in spec["GEN_AI"]

    def test_sql(self) -> None:
        assert b.build_sql_params("SELECT 1") == {"SQL": {"USER_QUERY": "SELECT 1"}}

    def test_sql_carries_intent(self) -> None:
        assert b.build_sql_params("SELECT 1", intent="get one") == {
            "SQL": {"USER_QUERY": "SELECT 1", "INTENT": "get one"}
        }

    def test_sql_omits_empty_intent(self) -> None:
        # None or "" must not add an INTENT key — keeps the prior query-only shape.
        assert b.build_sql_params("SELECT 1", intent="") == {"SQL": {"USER_QUERY": "SELECT 1"}}
        assert b.build_sql_params("SELECT 1", intent=None) == {"SQL": {"USER_QUERY": "SELECT 1"}}


# ===============================================================
# Date normalization
# ===============================================================


class TestDateNormalize:
    def test_normalize_with_format(self) -> None:
        assert b.build_date_normalize_params(
            "Order Date",
            COLS,
            INTERNALS,
            formats=["%m/%d/%Y", "%Y-%m-%d"],
        ) == {
            "CONVERT": [{"SOURCE": "c3", "TO_TYPE": "DATE", "FORMAT": {"date_format": "%m/%d/%Y"}}]
        }

    def test_normalize_no_format(self) -> None:
        spec = b.build_date_normalize_params("Order Date", COLS, INTERNALS)
        assert spec == {"CONVERT": [{"SOURCE": "c3", "TO_TYPE": "DATE"}]}

    def test_normalize_rejects_non_date(self) -> None:
        with pytest.raises(ValueError, match="ColumnType.DATE"):
            b.build_date_normalize_params(
                "Order Date", COLS, INTERNALS, target_type=ColumnType.TEXT
            )


# Short aliases keep the constant references readable in the dense asserts below.
_K = ExportTargetKey
_D = DashboardSpecKey

_MYSQL_TARGET = {
    _K.HOST: "db.example.com",
    _K.USERNAME: "u",
    _K.PASSWORD: "p",
    _K.DATABASE: "analytics",
    _K.TABLE: "sales",
}


class TestExportSpec:
    """build_export_spec — envelope shape, per-handler key contracts, validation.

    Each assert checks the EMITTED dict (the shape add_action_trigger consumes),
    not just that the call succeeds. The bug-guard tests pin the corrected wire
    keys (ftp domain/directory/file, email emails) the old View methods got wrong;
    those tests pass the *wrong* keys as raw literals on purpose — they encode the
    bug being rejected, not a contract constant.
    """

    def test_mysql_envelope_exact(self) -> None:
        spec = b.build_export_spec(HandlerType.MYSQL, _MYSQL_TARGET, dataview_id=42)
        assert spec["DATAVIEW_ID"] == 42
        assert spec["handler_type"] == HandlerType.MYSQL.value
        assert spec["trigger_type"] == TriggerType.PIPELINE.value
        assert spec["run_immediately"] is True
        assert spec["end_of_pipeline"] is True
        assert spec["validate_only"] is False
        assert spec["sequence"] is None
        assert spec["TRIGGER_ID"] is None
        # port default injected; all creds carried through for backend-side split
        assert spec["target_properties"] == {**_MYSQL_TARGET, _K.PORT: 3306}

    def test_db_handlers_get_distinct_default_ports(self) -> None:
        ports = {
            HandlerType.POSTGRES: 5432,
            HandlerType.MYSQL: 3306,
            HandlerType.MSSQL: 1433,
            HandlerType.REDSHIFT: 5439,
        }
        for handler, port in ports.items():
            spec = b.build_export_spec(handler, _MYSQL_TARGET, dataview_id=1)
            assert spec["target_properties"][_K.PORT] == port

    def test_explicit_port_overrides_default(self) -> None:
        spec = b.build_export_spec(
            HandlerType.MYSQL, {**_MYSQL_TARGET, _K.PORT: 3307}, dataview_id=1
        )
        assert spec["target_properties"][_K.PORT] == 3307

    def test_ftp_uses_domain_directory_file_not_host_path(self) -> None:
        spec = b.build_export_spec(
            HandlerType.FTP,
            {
                _K.DOMAIN: "ftp.x",
                _K.USERNAME: "u",
                _K.PASSWORD: "p",
                _K.DIRECTORY: "/out",
                _K.FILE: "data.csv",
            },
            dataview_id=1,
        )
        tp = spec["target_properties"]
        assert tp[_K.DOMAIN] == "ftp.x" and tp[_K.DIRECTORY] == "/out" and tp[_K.FILE] == "data.csv"
        assert tp[_K.PORT] == 21
        # the old wrong keys (host/path) are rejected — the correct ftp keys are
        # reported as missing rather than the bad payload shipping silently
        with pytest.raises(MammothValidationError, match="requires domain, directory, file"):
            b.build_export_spec(
                HandlerType.FTP,
                {"host": "ftp.x", "path": "/out/data.csv", "username": "u", "password": "p"},
                dataview_id=1,
            )

    def test_stray_key_on_well_defined_handler_rejected(self) -> None:
        # all required present, but an unexpected key -> fail loud (not bigquery/rest)
        with pytest.raises(MammothValidationError, match="unexpected target_properties"):
            b.build_export_spec(HandlerType.MYSQL, {**_MYSQL_TARGET, "bogus": 1}, dataview_id=1)

    def test_email_requires_emails_not_recipients(self) -> None:
        spec = b.build_export_spec(HandlerType.EMAIL, {_K.EMAILS: ["a@x.io"]}, dataview_id=7)
        assert spec["target_properties"][_K.EMAILS] == ["a@x.io"]
        # 'recipients' was the old wrong key -> missing required 'emails'
        with pytest.raises(MammothValidationError, match="requires emails"):
            b.build_export_spec(HandlerType.EMAIL, {"recipients": ["a@x.io"]}, dataview_id=7)

    def test_empty_emails_list_counts_as_missing(self) -> None:
        with pytest.raises(MammothValidationError, match="requires emails"):
            b.build_export_spec(HandlerType.EMAIL, {_K.EMAILS: []}, dataview_id=7)

    def test_s3_only_file_required_no_stray_defaults(self) -> None:
        spec = b.build_export_spec(
            HandlerType.S3, {_K.FILE: "out.csv", _K.FILE_TYPE: "csv"}, dataview_id=3
        )
        assert spec["target_properties"] == {_K.FILE: "out.csv", _K.FILE_TYPE: "csv"}

    def test_missing_required_key_named_in_error(self) -> None:
        with pytest.raises(MammothValidationError, match="password"):
            b.build_export_spec(
                HandlerType.POSTGRES,
                {_K.HOST: "h", _K.USERNAME: "u", _K.DATABASE: "d", _K.TABLE: "t"},
                dataview_id=1,
            )

    def test_blank_required_value_rejected(self) -> None:
        with pytest.raises(MammothValidationError, match="requires"):
            b.build_export_spec(
                HandlerType.MYSQL, {**_MYSQL_TARGET, _K.PASSWORD: "   "}, dataview_id=1
            )

    def test_unknown_handler_string_raises(self) -> None:
        with pytest.raises(MammothValidationError, match="unknown export handler"):
            b.build_export_spec("not_a_destination", {"x": 1}, dataview_id=1)

    def test_known_but_unsupported_handler_raises(self) -> None:
        # powerbi is a real HandlerType but has no agent export contract
        with pytest.raises(MammothValidationError, match="not supported"):
            b.build_export_spec(HandlerType.POWERBI, {"x": 1}, dataview_id=1)

    def test_sequence_and_end_of_pipeline_mutually_exclusive(self) -> None:
        with pytest.raises(MammothValidationError, match="not both"):
            b.build_export_spec(HandlerType.S3, {_K.FILE: "o.csv"}, dataview_id=1, sequence=2)
        spec = b.build_export_spec(
            HandlerType.S3, {_K.FILE: "o.csv"}, dataview_id=1, sequence=2, end_of_pipeline=False
        )
        assert spec["sequence"] == 2 and spec["end_of_pipeline"] is False

    def test_bigquery_allows_open_ended_keys(self) -> None:
        spec = b.build_export_spec(
            HandlerType.BIGQUERY,
            {
                _K.SELECTED_PROFILE: {"name": "p"},
                _K.SELECTED_IDENTITY: {"host": "x"},
                _K.TABLE: "t",
                _K.EXPORT_TYPE: "REPLACE",
                "some_future_key": 1,
            },
            dataview_id=9,
        )
        assert spec["target_properties"]["some_future_key"] == 1

    def test_handler_enum_value_accepted(self) -> None:
        spec = b.build_export_spec(HandlerType.S3, {_K.FILE: "o.csv"}, dataview_id=1)
        assert spec["handler_type"] == HandlerType.S3.value

    def test_condition_and_additional_default_empty(self) -> None:
        spec = b.build_export_spec(HandlerType.S3, {_K.FILE: "o.csv"}, dataview_id=1)
        assert spec["condition"] == {}
        assert spec["additional_properties"] == {}


class TestDashboardGenSpec:
    """build_dashboard_gen_spec — exact params envelope + every validation branch."""

    def test_exact_envelope(self) -> None:
        spec = b.build_dashboard_gen_spec("Revenue by region over time", [42])
        assert spec == {
            _D.PARAMS: {
                _D.INTENT: "Revenue by region over time",
                _D.SOURCE: [42],
                _D.ENABLE_FILTERS: True,
                _D.ENABLE_PAGES: False,
            }
        }

    def test_flags_and_multi_source_passthrough(self) -> None:
        spec = b.build_dashboard_gen_spec(
            "Show me the sales trends", [1, 2], enable_filters=False, enable_pages=True
        )
        assert spec[_D.PARAMS][_D.ENABLE_FILTERS] is False
        assert spec[_D.PARAMS][_D.ENABLE_PAGES] is True
        assert spec[_D.PARAMS][_D.SOURCE] == [1, 2]

    def test_short_intent_raises(self) -> None:
        with pytest.raises(MammothValidationError, match="at least 10"):
            b.build_dashboard_gen_spec("too short", [1])

    def test_blank_intent_raises(self) -> None:
        with pytest.raises(MammothValidationError, match="at least 10"):
            b.build_dashboard_gen_spec("          ", [1])

    def test_empty_source_raises(self) -> None:
        with pytest.raises(MammothValidationError, match="at least one View"):
            b.build_dashboard_gen_spec("A valid dashboard intent", [])

    def test_non_positive_source_raises(self) -> None:
        with pytest.raises(MammothValidationError, match="positive integers"):
            b.build_dashboard_gen_spec("A valid dashboard intent", [1, 0, -3])

    def test_bool_source_rejected(self) -> None:
        # bool is an int subclass; it must NOT pass as a View id
        with pytest.raises(MammothValidationError, match="positive integers"):
            b.build_dashboard_gen_spec("A valid dashboard intent", [True])

    def test_intent_is_stripped(self) -> None:
        spec = b.build_dashboard_gen_spec("   Revenue by region   ", [5])
        assert spec[_D.PARAMS][_D.INTENT] == "Revenue by region"
