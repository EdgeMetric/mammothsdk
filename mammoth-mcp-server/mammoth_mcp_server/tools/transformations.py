"""What a transformation is, and how one becomes a step of a view's pipeline.

`add_transformations` in `pipeline.py` is the tool that adds them; everything
it needs to read, validate, build and run one step lives here.

The operations and their argument shapes are in `transform_operations.py`. The
`mammoth` CLI turns one into a pipeline task: `cli_input` says which command and
what input. `task_params.py` still builds the task of a step that is previewed or
edited, which have no CLI command that takes an operation.

All shapes together are far too large to send with every request, so
`add_transformations` takes each operation as an object and
`get_schema` with kind="transformation" returns one operation's shape on demand.
"""

import typing
from collections.abc import Callable
from typing import Any, TypedDict, cast

from mammoth.client import MammothClient
from mammoth.exceptions import MammothColumnError, MammothValidationError
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import BaseModel, TypeAdapter, ValidationError

from ..consts import StepFields, TaskFields
from ..sdk import JsonValue, read_sdk_errors
from ..task_params import StepPlace, build_task_param
from ..transform_operations import (
    ComparisonCondition,
    ConditionInput,
    GroupCondition,
    OrderBySpec,
    TransformOperation,
)

_OPERATION_ADAPTER: TypeAdapter[TransformOperation] = TypeAdapter(TransformOperation)
_OPERATIONS: dict[str, type[BaseModel]] = {
    model.model_fields["op"].default: model
    for model in typing.get_args(typing.get_args(TransformOperation)[0])
}
OPERATION_NAMES = ", ".join(sorted(_OPERATIONS))
# What a model is told to do once a step fails when it runs.
FIX_A_FAILED_STEP = (
    "The failing step is kept. Tell the user which step failed and why, then call"
    " get_pipeline to see it, and fix it with edit_transformation_step, suspend it"
    " there, or delete it with delete_transformation_step."
)


def operation_schema(operation: str) -> dict[str, JsonValue]:
    """The arguments one transformation takes, as a JSON schema, for `get_schema`.

    Args:
        operation: The operation's name, e.g. "limit" or "math".
    """
    model = _OPERATIONS.get(operation)
    if model is None:
        raise ToolError(f"No operation '{operation}'. Operations: {OPERATION_NAMES}")
    return cast(dict[str, JsonValue], model.model_json_schema())


def read_operation(operation: dict[str, JsonValue]) -> TransformOperation:
    """Validate an operation against its shape, or explain what is wrong."""
    try:
        return _OPERATION_ADAPTER.validate_python(operation)
    except ValidationError as error:
        raise ToolError(f"Invalid operation: {error}") from error


async def build_param(
    client: MammothClient,
    operation: TransformOperation,
    ids: dict[str, int],
    place: StepPlace | None = None,
) -> dict[str, JsonValue]:
    """Turn a validated operation into the task the add-task route takes.

    The view's columns are read through the API as the caller, so a caller who
    may not see the view is refused before any column name can reach them.
    `place` builds it to replace the step that stands there.

    Raises:
        ToolError: The operation does not fit the view, in the builder's own
            words, or the API refused a read.
    """
    return await read_sdk_errors(explain_build_errors(client, operation, ids, place))


async def explain_build_errors(
    client: MammothClient,
    operation: TransformOperation,
    ids: dict[str, int],
    place: StepPlace | None = None,
) -> dict[str, JsonValue]:
    """Build the task, and say what is wrong with the operation in plain words."""
    try:
        return await build_task_param(
            client, operation, ids["dataset_id"], ids["dataview_id"], place
        )
    except (MammothColumnError, MammothValidationError) as error:
        raise ToolError(error.message) from error


def check_change(
    change: dict[str, JsonValue], lead: str = "The transformation was not added"
) -> dict[str, JsonValue]:
    """Return a pipeline change that was made, or explain why it was not.

    Args:
        change: What the route answered with.
        lead: How to open the message, e.g. "The step was not changed".
    """
    status = change[TaskFields.STATUS]
    running = status == TaskFields.PROCESSING and change.get(TaskFields.RUN_ID)
    if (status != TaskFields.DONE and not running) or change.get(TaskFields.HAS_ERROR):
        raise ToolError(f"{lead}: {change.get(TaskFields.ERROR_INFO)}")
    return change


def check_run(run: dict[str, JsonValue], lead: str) -> None:
    """Explain why a pipeline run failed, if it did.

    Args:
        run: The run job's result.
        lead: How to open the message, e.g. "The pipeline".
    """
    if not run.get(TaskFields.HAS_ERROR):
        return
    errors = list(run_errors(run).values())
    raise ToolError(f"{lead} failed to run: {errors}. {FIX_A_FAILED_STEP}")


def run_errors(run: dict[str, JsonValue]) -> dict[int, JsonValue]:
    """Why each step a run reports failed, by step id. A clean step is left out."""
    results = run.get(TaskFields.TASK_RESULTS) if run.get(TaskFields.HAS_ERROR) else None
    tasks = results.items() if isinstance(results, dict) else []
    errors: dict[int, JsonValue] = {
        int(step_id): task[TaskFields.ERROR_DETAILS]
        for step_id, task in tasks
        if isinstance(task, dict) and task.get(TaskFields.ERROR_DETAILS)
    }
    # A run that failed as a whole names the step whose change started it.
    failed_step = run.get(StepFields.STEP_ID)
    if run.get(TaskFields.HAS_ERROR) and isinstance(failed_step, int) and not errors:
        errors[failed_step] = run.get(StepFields.ERROR)
    return errors


def is_failing(step: dict[str, JsonValue]) -> bool:
    """Whether the tasks route lists a step as in error."""
    return step.get(StepFields.RUN_STATE) in StepFields.FAILED_STATES or bool(
        step.get(StepFields.REFERENCE_ERRORS)
    )


def failing_ids(
    steps: list[dict[str, JsonValue]], run: dict[str, JsonValue] | None = None
) -> set[int]:
    """The steps in error: the ones the tasks route lists so, and the ones a run failed."""
    listed = {int(str(step[StepFields.ID])) for step in steps if is_failing(step)}
    return listed | set(run_errors(run or {}))


def problems_of(
    steps: list[dict[str, JsonValue]], run: dict[str, JsonValue] | None = None
) -> list[dict[str, JsonValue]]:
    """Each step in error, with why, as a model tells a user.

    Args:
        steps: The pipeline's steps, as the tasks route lists them.
        run: The run that just ended, whose own reasons name a failure the
            steps do not record.
    """
    errors = run_errors(run or {})
    failing = failing_ids(steps, run)
    return [
        {
            StepFields.STEP_ID: step[StepFields.ID],
            StepFields.SEQUENCE: step.get(StepFields.SEQUENCE),
            StepFields.TASK: operation_of(step),
            StepFields.RUN_STATE: step.get(StepFields.RUN_STATE),
            StepFields.ERROR: (
                step.get(StepFields.REFERENCE_ERRORS) or errors.get(int(str(step[StepFields.ID])))
            ),
        }
        for step in steps
        if int(str(step[StepFields.ID])) in failing
    ]


def operation_of(step: dict[str, JsonValue]) -> JsonValue:
    """Which operation a step is, as Mammoth names it, e.g. "MATH"."""
    params = step.get(StepFields.PARAMS)
    return params.get(StepFields.TASK_KEY) if isinstance(params, dict) else None


# What each operation is called as a `mammoth view transform` command. An operation not
# listed here is a CLI command of the same name.
_CLI_COMMANDS: dict[str, str] = {
    "add_column": "add-column",
    "bulk_replace": "bulk-replace",
    "combine": "combine-columns",
    "convert": "convert-type",
    "copy": "copy-columns",
    "date_diff": "date-diff",
    "delete": "delete-columns",
    "discard_duplicates": "discard-duplicates",
    "extract_date": "extract-date",
    "fill": "fill-missing",
    "fill_null": "set-values",
    "gen_ai": "ai",
    "group_aggregate": "pivot",
    "increment_date": "increment-date",
    "json_extract": "json-extract",
    "limit": "limit-rows",
    "select": "filter",
    "set": "set-values",
    "small_large": "small-large",
    "sql": "generate-sql",
    "text_transform": "text",
}
SQL_OPERATION = "sql"
ADD_SQL = "add-sql"


class CliStep(TypedDict):
    """One `mammoth view transform` command: its name after `view.transform.`, and its input."""

    op: str
    input: dict[str, JsonValue]


def cli_input(operation: TransformOperation) -> CliStep:
    """Turn one MCP operation into the `mammoth view transform` step that runs it.

    Args:
        operation: The validated transformation.

    Returns:
        `op`: the CLI transform command (`view.transform.<op>`) and `input`: its
        input document, with columns named as the user sees them. `dataset_id` is
        not in it. For `sql` it is `generate-sql`; the query it writes is applied
        with `add-sql`.
    """
    document = _kept(_TRANSLATORS[operation.op](operation))
    return {"op": _CLI_COMMANDS.get(operation.op, operation.op), "input": document}


def _kept(fields: dict[str, JsonValue]) -> dict[str, JsonValue]:
    """The fields that have a value: the CLI takes an absent field, not a null one."""
    return {key: value for key, value in fields.items() if value is not None}


def cli_condition(condition: ConditionInput) -> dict[str, JsonValue]:
    """A row condition as the CLI reads it: a leaf, `and`/`or` or `not`.

    Args:
        condition: The MCP condition tree.
    """
    if isinstance(condition, ComparisonCondition):
        return _kept(
            {
                "column": condition.column,
                "operator": condition.operator.value,
                "value": cast(JsonValue, condition.value),
                "case_sensitive": condition.case_sensitive,
            }
        )
    if isinstance(condition, GroupCondition):
        return {condition.logic: [cli_condition(child) for child in condition.conditions]}
    return {"not": cli_condition(condition.condition)}


def _condition(condition: ConditionInput | None) -> dict[str, JsonValue] | None:
    """The CLI form of an optional condition."""
    return cli_condition(condition) if condition is not None else None


def _order_by(order_by: list[OrderBySpec]) -> list[JsonValue] | None:
    """Sort criteria as the CLI reads them: `[column, direction]` pairs, or None."""
    return [[spec.column, spec.direction.value] for spec in order_by] or None


def _json(model: BaseModel, **renames: str) -> dict[str, JsonValue]:
    """A nested model as plain JSON, without its unset fields, under the CLI's names.

    Args:
        model: The nested part of an operation.
        **renames: The CLI's name for each field it names differently, by the model's name.
    """
    fields = cast(dict[str, JsonValue], model.model_dump(mode="json", exclude_none=True))
    return {renames.get(name, name): value for name, value in fields.items()}


def _fill_null(op: Any) -> dict[str, JsonValue]:
    """A literal fill: write the value into the column's empty cells."""
    empty: dict[str, JsonValue] = {"column": op.column, "operator": "IS_EMPTY"}
    return {
        "values": [{"value": op.value, "condition": empty}],
        "existing_column": op.column,
    }


def _set_values(op: Any) -> dict[str, JsonValue]:
    """Write literal values, each under its own condition, into a new or an existing column."""
    return {
        "values": [
            _kept({"value": spec.value, "condition": _condition(spec.condition)})
            for spec in op.values
        ],
        "new_column": op.new_column,
        "existing_column": op.existing_column,
        "column_type": op.column_type.value,
        "condition": _condition(op.condition),
    }


# Each operation's fields under the CLI command's names. A value of None is left out.
_TRANSLATORS: dict[str, Callable[[Any], dict[str, JsonValue]]] = {
    "add_column": lambda op: {"name": op.name, "column_type": op.column_type.value},
    "bulk_replace": lambda op: {
        "columns": op.columns,
        "mapping": [_json(mapping) for mapping in op.mapping],
        "match_case": op.match_case,
        "match_words": op.match_words,
        "condition": _condition(op.condition),
    },
    "combine": lambda op: {
        "sources": op.columns,
        "new_column": op.new_column,
        "column_type": op.column_type.value,
        "separator": op.separator,
    },
    "convert": lambda op: {
        "conversions": [
            _json(conversion, to_type="to", date_format="format") for conversion in op.conversions
        ]
    },
    "copy": lambda op: {
        "copies": [
            _kept(
                {
                    "source": copy.source,
                    "as_name": copy.new_name,
                    "type": copy.column_type.value,
                    "condition": _condition(copy.condition),
                }
            )
            for copy in op.copies
        ]
    },
    "date_diff": lambda op: {
        "component": op.unit.value,
        "start": op.start,
        "end": op.end,
        "new_column": op.new_column,
        "existing_column": op.existing_column,
    },
    "delete": lambda op: {"columns": op.columns},
    "discard_duplicates": lambda op: {"ignore_columns": op.ignore_columns or None},
    "extract_date": lambda op: {
        "column": op.column,
        "component": op.component.value,
        "new_column": op.new_column,
        "existing_column": op.existing_column,
    },
    "fill": lambda op: {
        "column": op.column,
        "direction": op.direction.value,
        "partition_by": op.partition_by,
        "order_by": _order_by(op.order_by),
    },
    "fill_null": _fill_null,
    "gen_ai": lambda op: {
        "prompt": op.prompt,
        "context_columns": op.context_columns,
        "new_column": op.new_column,
    },
    "group_aggregate": lambda op: {
        "group_by": op.group_by,
        "aggregations": [_json(aggregation) for aggregation in op.aggregations],
        "condition": _condition(op.condition),
    },
    "increment_date": lambda op: {
        "column": op.column,
        "delta": _json(op.delta),
        "new_column": op.new_column,
        "existing_column": op.existing_column,
        "condition": _condition(op.condition),
    },
    "join": lambda op: {
        "foreign_view": op.foreign_view_id,
        "join_type": op.join_type.value,
        "on": [_json(key) for key in op.on],
        "select": [_json(select) for select in op.select],
        "column_prefix": op.column_prefix,
    },
    "json_extract": lambda op: {
        "column": op.column,
        "json_type": op.json_type.value,
        "keys": op.keys,
        "extractions": (
            [_json(extraction, column_type="type") for extraction in op.extractions]
            if op.extractions is not None
            else None
        ),
        "keep_source": op.keep_source,
    },
    "limit": lambda op: {
        "n": op.n,
        "bottom": op.bottom,
        "order_by": _order_by(op.order_by),
    },
    "lookup": lambda op: {
        "source": op.source,
        "lookup_view_id": op.foreign_view_id,
        "key": op.key,
        "value": op.value,
        "new_column": op.new_column,
        "existing_column": op.existing_column,
    },
    "math": lambda op: {
        "expression": op.expression,
        "new_column": op.new_column,
        "column_type": op.column_type.value,
    },
    "replace": lambda op: {
        "columns": op.columns,
        "find": op.find,
        "replace": op.replace,
        "match_case": op.match_case,
        "match_words": op.match_words,
    },
    "select": lambda op: {
        "condition": cli_condition(op.condition),
        "filter_type": "SHOW" if op.keep_matching else "REMOVE",
    },
    "set": _set_values,
    "small_large": lambda op: {
        "function": op.function.value,
        "columns": op.columns,
        "index": op.index,
        "constants": op.constants or None,
        "new_column": op.new_column,
        "existing_column": op.existing_column,
    },
    "split": lambda op: {
        "column": op.column,
        "delimiter": op.delimiter,
        "new_columns": [_json(new, column_type="type") for new in op.new_columns],
    },
    "sql": lambda op: {"intent": op.intent},
    "substring": lambda op: {
        "column": op.column,
        "direction": op.direction.value if op.direction is not None else None,
        "num_char": op.num_char,
        "char_position": op.char_position,
        "regex_pattern": op.regex_pattern,
        "regex_invert": op.regex_invert,
        "new_column": op.new_column,
        "existing_column": op.existing_column,
        "condition": _condition(op.condition),
    },
    "text_transform": lambda op: {
        "columns": op.columns,
        "case": op.case.value if op.case is not None else None,
        "trim": op.trim,
    },
    "unnest": lambda op: {
        "columns": op.columns,
        "label_column": op.label_column,
        "value_column": op.value_column,
    },
    "window": lambda op: {
        "function": op.function.value,
        "column": op.column,
        "new_column": op.new_column,
        "existing_column": op.existing_column,
        "column_type": op.column_type.value,
        "partition_by": op.partition_by or None,
        "order_by": _order_by(op.order_by),
        "range_type": op.range_type.value,
    },
}
