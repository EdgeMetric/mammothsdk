"""Unit tests for the surplus-positional (R5) and input-field-type (R6) checks.

These call the real validators (:mod:`mammoth_cli.runtime.strict`) against
real manifest commands and their real backing SDK signatures — no mocks.
"""

from __future__ import annotations

import pytest

from mammoth_cli.errors.envelope import EXIT_USAGE, CliError
from mammoth_cli.runtime.strict import validate_extra_args, validate_input_fields

_PROJECT_DELETE = "project.delete"
_BULK_REPLACE = "view.transform.bulk-replace"
_PROJECT_LIST = "project.list"
_SKILL_INSTALL = "skill.install"


# --- R5: a surplus positional token is rejected, not silently dropped -----


def test_surplus_positional_beyond_the_accepted_count_is_rejected() -> None:
    """'project delete' accepts one (optional) positional; a second is refused."""
    with pytest.raises(CliError) as excinfo:
        validate_extra_args(_PROJECT_DELETE, ["1", "2"])
    assert excinfo.value.code == "unexpected_argument"
    assert excinfo.value.exit_status == EXIT_USAGE


def test_single_positional_for_project_delete_still_passes() -> None:
    validate_extra_args(_PROJECT_DELETE, ["1"])


def test_project_delete_with_no_positional_still_passes() -> None:
    """The project-id positional is optional (falls back to the active project)."""
    validate_extra_args(_PROJECT_DELETE, [])


def test_view_receiver_command_accepts_exactly_one_positional() -> None:
    """A View-method command (bulk-replace) synthesizes exactly one id slot."""
    validate_extra_args(_BULK_REPLACE, ["1039"])
    with pytest.raises(CliError) as excinfo:
        validate_extra_args(_BULK_REPLACE, ["1039", "1040"])
    assert excinfo.value.code == "unexpected_argument"
    assert excinfo.value.exit_status == EXIT_USAGE


def test_unknown_option_is_still_rejected_before_the_positional_count_check() -> None:
    """An option-like token fails as 'unknown_option', not 'unexpected_argument'."""
    with pytest.raises(CliError) as excinfo:
        validate_extra_args(_BULK_REPLACE, ["1039", "--nope"])
    assert excinfo.value.code == "unknown_option"
    assert excinfo.value.hint == (
        "Run 'mammoth view transform bulk-replace --help' to list its options and input fields."
    )


def test_option_that_names_a_positional_is_pointed_at_the_positional_form() -> None:
    """``--name`` on ``project create`` is a guess at the positional ``name``."""
    with pytest.raises(CliError) as excinfo:
        validate_extra_args("project.create", ["--name", "Revenue"])
    assert excinfo.value.code == "unknown_option"
    assert excinfo.value.hint == (
        "'name' is positional argument 1 of 'project create', not an option: "
        "mammoth project create NAME."
    )
    assert excinfo.value.details == {"option": "--name", "positional": "name"}


def test_option_that_names_an_input_field_is_pointed_at_input() -> None:
    """``--dataset-id=456`` names the dual-sourced ``dataset_id`` input field."""
    with pytest.raises(CliError) as excinfo:
        validate_extra_args(_BULK_REPLACE, ["1039", "--dataset-id=456"])
    assert excinfo.value.code == "unknown_option"
    assert excinfo.value.hint == (
        "'dataset_id' is an --input field of 'view transform bulk-replace', not an "
        "option: pass --input '{\"dataset_id\": VALUE}' after the positional arguments."
    )
    assert excinfo.value.details == {"option": "--dataset-id=456", "input_field": "dataset_id"}


# --- R6: --input field values are validated/coerced to their real type ----


def test_int_field_given_an_unparsable_string_is_rejected() -> None:
    """'project list --input {"limit": "abc"}' must not crash the SDK call."""
    with pytest.raises(CliError) as excinfo:
        validate_input_fields(_PROJECT_LIST, {"limit": "abc"})
    assert excinfo.value.code == "invalid_input_field_type"
    assert excinfo.value.exit_status == EXIT_USAGE


def test_int_field_given_a_numeric_string_is_coerced() -> None:
    document = {"limit": "25"}
    validate_input_fields(_PROJECT_LIST, document)
    assert document["limit"] == 25
    assert isinstance(document["limit"], int)


def test_int_field_given_a_real_int_is_left_alone() -> None:
    document = {"limit": 25}
    validate_input_fields(_PROJECT_LIST, document)
    assert document["limit"] == 25


def test_bool_field_false_string_coerces_to_the_real_false() -> None:
    """Must never be a blanket bool('false'), which is True."""
    document = {"force": "false"}
    validate_input_fields(_SKILL_INSTALL, document)
    assert document["force"] is False


@pytest.mark.parametrize("token", ["true", "1", "TRUE", "yes", "on"])
def test_bool_field_true_spellings_coerce_to_true(token: str) -> None:
    document = {"force": token}
    validate_input_fields(_SKILL_INSTALL, document)
    assert document["force"] is True


@pytest.mark.parametrize("token", ["false", "0", "FALSE", "no", "off"])
def test_bool_field_false_spellings_coerce_to_false(token: str) -> None:
    document = {"force": token}
    validate_input_fields(_SKILL_INSTALL, document)
    assert document["force"] is False


def test_bool_field_given_an_unrecognized_string_is_rejected() -> None:
    with pytest.raises(CliError) as excinfo:
        validate_input_fields(_SKILL_INSTALL, {"force": "maybe"})
    assert excinfo.value.code == "invalid_input_field_type"


def test_unaffected_field_types_pass_through_unchanged() -> None:
    """A list-typed field (columns) is untouched by scalar coercion."""
    document = {"columns": ["Item"], "mapping": [], "match_case": True}
    validate_input_fields(_BULK_REPLACE, document)
    assert document["columns"] == ["Item"]
    assert document["match_case"] is True


@pytest.mark.parametrize(
    ("command_id", "document"),
    [
        ("project.bulk-delete", {"project_ids": ["abc"]}),
        (_BULK_REPLACE, {"columns": "not-a-list", "mapping": []}),
        (_BULK_REPLACE, {"columns": ["Item"], "mapping": "not-a-list"}),
        (_SKILL_INSTALL, {"agents": "codex"}),
    ],
)
def test_recursive_collection_validation_rejects_malformed_values(
    command_id: str, document: dict[str, object]
) -> None:
    with pytest.raises(CliError) as excinfo:
        validate_input_fields(command_id, document)
    assert excinfo.value.code == "invalid_input_field_type"


def test_nested_dataclass_requires_and_validates_members() -> None:
    # ``replace`` is a string field; a bool is never coerced to a string, so a
    # nested member of the wrong type is still reported by its path.
    with pytest.raises(CliError) as excinfo:
        validate_input_fields(
            _BULK_REPLACE,
            {"columns": ["Item"], "mapping": [{"search": [], "replace": True}]},
        )
    assert excinfo.value.code == "invalid_input_field_type"
    assert "mapping[0].replace" in excinfo.value.message


def test_positional_resource_id_is_not_accepted_again_in_input() -> None:
    with pytest.raises(CliError) as excinfo:
        validate_input_fields(_PROJECT_DELETE, {"project_id": 1})
    assert excinfo.value.code == "unknown_input_field"


def test_fallback_positional_field_remains_valid_structured_input() -> None:
    document = {"name": "Input-only project"}
    validate_input_fields("project.create", document)
    assert document == {"name": "Input-only project"}


@pytest.mark.parametrize(
    ("command_id", "document", "path"),
    [
        ("project.bulk-delete", {"project_ids": []}, "project_ids"),
        ("project.bulk-delete", {"project_ids": [-1, 2]}, "project_ids[0]"),
        ("project.bulk-delete", {"project_ids": [1, 0]}, "project_ids[1]"),
        ("job.get-many", {"job_ids": []}, "job_ids"),
        ("job.get-many", {"job_ids": [0]}, "job_ids[0]"),
    ],
)
def test_resource_id_collections_are_non_empty_and_positive(
    command_id: str, document: dict[str, object], path: str
) -> None:
    with pytest.raises(CliError) as excinfo:
        validate_input_fields(command_id, document)
    assert excinfo.value.code == "invalid_input_field_type"
    assert path in excinfo.value.message


@pytest.mark.parametrize(
    ("command_id", "field"),
    [
        ("skill.install", "home"),
        ("skill.install", "cwd"),
        ("skill.install", "timestamp"),
        ("skill.update", "timestamp"),
        ("skill.path", "home"),
        ("job.get", "timeout"),
    ],
)
def test_handler_ignored_or_replaced_fields_are_rejected(command_id: str, field: str) -> None:
    with pytest.raises(CliError) as excinfo:
        validate_input_fields(command_id, {field: "ignored"})
    assert excinfo.value.code == "unknown_input_field"


@pytest.mark.parametrize("threshold", [5, 5.0, 0.5])
def test_body_schema_numeric_oneof_accepts_integral_values(threshold: float) -> None:
    # The backend declares ``threshold`` as oneOf[number, integer, ...]; an
    # integral value matches both branches and strict oneOf rejected it while
    # the backend accepts it. Validation treats that pattern as anyOf.
    document = {
        "body": {
            "name": "chk",
            "pinned_to_end": True,
            "checks": [
                {
                    "check_type": "null_percentage",
                    "config": {"column": "Status", "condition": "lt", "threshold": threshold},
                }
            ],
        }
    }
    validate_input_fields("view.data-check.create", document)


def test_body_schema_still_rejects_a_wrong_type() -> None:
    document = {
        "body": {
            "name": "chk",
            "pinned_to_end": True,
            "checks": [
                {
                    "check_type": "null_percentage",
                    "config": {"column": "Status", "condition": "lt", "threshold": "five"},
                }
            ],
        }
    }
    with pytest.raises(CliError) as excinfo:
        validate_input_fields("view.data-check.create", document)
    assert excinfo.value.code == "invalid_input_field_type"


def test_canvas_save_wrong_shape_names_the_wrapping() -> None:
    with pytest.raises(CliError) as raised:
        validate_input_fields("dashboard.canvas.save", {"canvas": {"pages": []}})
    assert raised.value.code == "unknown_input_field"
    assert '{"body": {"params": {"canvas": CANVAS}}}' in (raised.value.hint or "")


def test_dataset_list_project_id_input_names_the_project_option() -> None:
    """project_id is a global option, not an --input field; the hint must say so.

    Agents kept sending --input {"project_id": N} to dataset list and got a
    bare 'unknown field' with no pointer to --project.
    """
    with pytest.raises(CliError) as raised:
        validate_input_fields("dataset.list", {"project_id": 5})
    assert raised.value.code == "unknown_input_field"
    assert "--project" in (raised.value.hint or "")


def test_project_id_in_input_names_the_global_option_with_its_value() -> None:
    """An agent that puts the project in --input gets the exact fix, value included,
    so its next call is the right one (koyal trace: two wasted calls otherwise)."""
    with pytest.raises(CliError) as excinfo:
        validate_input_fields("dataset.list", {"project_id": 4589})
    assert excinfo.value.hint is not None
    assert "--project 4589" in excinfo.value.hint
    assert "after the command" in excinfo.value.hint


@pytest.mark.parametrize(
    ("command_id", "extra"),
    [
        ("view.transform.filter", {}),
        ("view.transform.set-values", {"values": [{"column": "A", "value": 1}]}),
    ],
)
def test_a_wrong_condition_operator_is_named_with_the_valid_ones(
    command_id: str, extra: dict[str, object]
) -> None:
    condition = {"column": "A", "operator": "NOT_EQUALS", "value": 1}
    with pytest.raises(CliError) as excinfo:
        validate_input_fields(command_id, {"condition": condition, **extra})
    error = excinfo.value
    assert error.code == "invalid_condition"
    assert error.exit_status == EXIT_USAGE
    assert "NOT_EQUALS" in error.message and "Did you mean NE?" in error.message
    assert "NE" in error.details["accepted"]


def test_surplus_file_paths_name_the_files_input_field() -> None:
    with pytest.raises(CliError) as excinfo:
        validate_extra_args("file.upload", ["a.csv", "b.csv"])
    assert excinfo.value.code == "unexpected_argument"
    assert '"files"' in (excinfo.value.hint or "")
    assert "--input" in (excinfo.value.hint or "")


# --- input aliases: sort_by -> order_by, limit -> n ------------------------

_SORT = "view.transform.sort"
_LIMIT_ROWS = "view.transform.limit-rows"


@pytest.mark.parametrize(
    "entries",
    [
        [["Revenue", "DESC"], ["Region", "ASC"]],
        ["Revenue desc", "Region"],
        ["Revenue DESC", "Region asc"],
    ],
)
def test_sort_by_in_any_entry_form_is_the_canonical_order_by(entries: list[object]) -> None:
    document = {"sort_by": entries}

    validate_input_fields(_SORT, document)

    assert document == {"order_by": [["Revenue", "DESC"], ["Region", "ASC"]]}


def test_a_string_sort_entry_keeps_a_column_name_with_spaces() -> None:
    document = {"order_by": ["Net Revenue desc", "Sales Amount"]}

    validate_input_fields(_SORT, document)

    assert document == {"order_by": [["Net Revenue", "DESC"], ["Sales Amount", "ASC"]]}


def test_sort_leaves_an_unknown_direction_word_in_a_pair_for_the_sort_to_refuse() -> None:
    document = {"sort_by": [["Revenue", "sideways"]]}

    validate_input_fields(_SORT, document)

    assert document == {"order_by": [["Revenue", "sideways"]]}


def test_limit_is_the_alias_of_n_for_limit_rows() -> None:
    document = {"limit": 5}

    validate_input_fields(_LIMIT_ROWS, document)

    assert document == {"n": 5}


def test_limit_rows_refuses_n_and_limit_together() -> None:
    with pytest.raises(CliError) as excinfo:
        validate_input_fields(_LIMIT_ROWS, {"n": 5, "limit": 3})
    assert excinfo.value.exit_status == EXIT_USAGE
    assert "'n'" in excinfo.value.message and "'limit'" in excinfo.value.message


@pytest.mark.parametrize("key", ["sort_by", "order_by"])
def test_a_single_string_sort_is_a_one_entry_list(key: str) -> None:
    document = {key: "Revenue desc"}

    validate_input_fields(_SORT, document)

    assert document == {"order_by": [["Revenue", "DESC"]]}


def test_sort_by_takes_column_and_order_objects() -> None:
    # Recorded: {"sort_by":[{"column":"Total Revenue","order":"DESC"}]} (twice, one turn).
    document = {"sort_by": [{"column": "Total Revenue", "order": "DESC"}, {"column": "Region"}]}

    validate_input_fields(_SORT, document)

    assert document == {"order_by": [["Total Revenue", "DESC"], ["Region", "ASC"]]}


def test_filter_is_the_alias_of_condition_for_a_view_query() -> None:
    # Recorded: view data query with {"filter": {"column", "operator", "value"}, "limit": 100}.
    condition = {"value": "App store code", "column": "Item Title", "operator": "EQ"}
    document = {"limit": 100, "filter": condition}

    validate_input_fields("view.data.query", document)

    assert document == {"limit": 100, "condition": condition}


def test_a_dashboard_generate_format_moves_into_the_params_with_the_other_flat_keys() -> None:
    # Recorded: dashboard v3 generate with flat dataview_id, format and intent.
    document = {"format": "dashboard", "intent": "Rank summaries", "dataview_id": 312477}

    validate_input_fields("dashboard.v3.generate", document)

    assert document == {
        "body": {
            "params": {"format": "dashboard", "intent": "Rank summaries", "dataview_id": 312477}
        }
    }


def test_a_create_blank_with_flat_fields_moves_them_into_the_params() -> None:
    # A1201: create-blank wants {"params": {...}}; flat fields were refused.
    document = {"dataview_id": 312477, "title": "Sales", "style_id": "s1"}

    validate_input_fields("dashboard.create-blank", document)

    assert document == {"params": {"dataview_id": 312477, "title": "Sales"}, "style_id": "s1"}


def test_a_create_blank_with_params_and_a_stray_flat_field_is_still_refused() -> None:
    with pytest.raises(CliError) as excinfo:
        validate_input_fields(
            "dashboard.create-blank", {"params": {"dataview_id": 1}, "title": "x"}
        )
    assert excinfo.value.details["unknown"] == ["title"]


def test_an_unknown_field_names_the_nearest_field_and_the_command_to_read() -> None:
    with pytest.raises(CliError) as excinfo:
        validate_input_fields(_LIMIT_ROWS, {"bottm": True})

    error = excinfo.value
    assert error.details["did_you_mean"] == {"bottm": "bottom"}
    assert error.recovery_commands == [f"mammoth schema get {_LIMIT_ROWS}"]


def test_an_unknown_field_with_nothing_close_has_no_suggestion_but_still_a_recovery_command() -> (
    None
):
    with pytest.raises(CliError) as excinfo:
        validate_input_fields(_LIMIT_ROWS, {"zzzzzz": 1})

    assert excinfo.value.details["did_you_mean"] == {}
    assert excinfo.value.recovery_commands == [f"mammoth schema get {_LIMIT_ROWS}"]


def test_a_mistyped_field_names_the_command_to_read() -> None:
    with pytest.raises(CliError) as excinfo:
        validate_input_fields(_LIMIT_ROWS, {"n": "many"})

    assert excinfo.value.code == "invalid_input_field_type"
    assert excinfo.value.recovery_commands == [f"mammoth schema get {_LIMIT_ROWS}"]


@pytest.mark.parametrize("field", ["wait", "timeout"])
def test_rest_fill_refuses_the_wait_switches_it_would_ignore(field: str) -> None:
    # #279: wait/timeout were accepted, then replaced by wait=True and --job-timeout.
    with pytest.raises(CliError) as excinfo:
        validate_input_fields(
            "view.export.rest-fill", {"docs_url": "https://example.com", field: 1}
        )
    assert excinfo.value.code == "unknown_input_field"
