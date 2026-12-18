"""Read and change a view's pipeline: its steps, draft mode and runs.

A step is one transformation in the pipeline, and `add_transformations` adds
them. In draft mode, steps are staged without running until the draft is
submitted. The `mammoth` CLI does the reading and the changing; a preview of a
step, which no CLI command takes an operation for, is still built here.
"""

import asyncio
import logging
from typing import Literal

from mcp.server.mcpserver.exceptions import ToolError

from ..confirm import ask_first
from ..consts import (
    PREVIEW_ROWS_DEFAULT,
    PREVIEW_ROWS_MAX,
    JoinCheckFields,
    ListFields,
    PipelineFields,
    StepFields,
    VersionFields,
    ViewShape,
)
from ..join_check import MATCHING_OPERATIONS, measure, read_before, read_view
from ..sdk import JsonValue, build_client, read_sdk_errors
from ..server import mcp_server
from ..shape import view_url
from ..step_names import with_display_names
from ..tool_kinds import CHANGES_OUTSIDE, DESTRUCTIVE_OUTSIDE, READS
from ..transform_operations import TransformOperation
from ..view_commands import outlasted, run_view_command
from .transformations import (
    ADD_SQL,
    FIX_A_FAILED_STEP,
    OPERATION_NAMES,
    SQL_OPERATION,
    CliStep,
    build_param,
    check_run,
    cli_input,
    problems_of,
    read_operation,
)

# What a tool tells the model when the run it started outlasts the call.
RUN_GOES_ON = "The run is still going. Do not run it again: call get_pipeline later to see it end."
#: The CLI's answer to a step that would change nothing, so was not added.
NO_CHANGE = "no_change"
NOTHING_ADDED = (
    "Step {number} ({op}) was not added: {why} No step was added. Leave it out and send"
    " the other steps again."
)
STAGING_OUTLASTED = (
    "Staging the steps took too long, so they were not run. Read the pipeline with"
    " get_pipeline to see what is there before adding any again, a few at a time."
)
STEPS_RUN_ON = (
    "The steps were added and their run is still going. Do not add them again."
    " Call get_pipeline later; once the run is over, call manage_draft with"
    ' action "stop" to leave draft mode.'
)
DELETE_RUNS_ON = (
    "The step was deleted and the view's run is still going. Call get_pipeline later to see it end."
)
NO_SQL_WRITTEN = (
    "Mammoth wrote no SQL query for that intent. Rephrase the transformation more"
    " concretely, or use a structured operation."
)

STAGED_NOT_RUN = (
    "Changes are staged in draft mode and have not run, so the view's data does not"
    ' show them yet. Tell the user. Call manage_draft with "run" to run them, or'
    ' "drop" to throw them away.'
)

type DraftAction = Literal["start", "run", "drop", "stop"]
RUN_THE_DRAFT = "run"
_log = logging.getLogger(__name__)
# Kept until done: the event loop holds a task only weakly.
_tidying: set[asyncio.Task[None]] = set()
# What each action asks the draft-mode route to do. One route, one operation.
DRAFT_ACTIONS: dict[str, str] = {
    "start": PipelineFields.DRAFT_ON,
    RUN_THE_DRAFT: PipelineFields.DRAFT_SUBMIT,
    "drop": PipelineFields.DRAFT_DISCARD,
    "stop": PipelineFields.DRAFT_OFF,
}
# The draft operations the CLI asks to confirm, as it would a person at a terminal.
_CONFIRMED_DRAFT_OPERATIONS = frozenset({PipelineFields.DRAFT_SUBMIT, PipelineFields.DRAFT_DISCARD})
# What the CLI adds to the answer of a change that waited for the view's run.
_CLI_RUN_NOTES = ("row_check", "pipeline_error")
_CLI_HINT = "hint"


@mcp_server.tool(title="Get pipeline: steps and versions", annotations=READS)
async def get_pipeline(
    workspace_id: int,
    project_id: int,
    dataset_id: int,
    view_id: int,
    include_versions: bool = False,
) -> dict[str, JsonValue]:
    """Get a view's pipeline: its state and its steps, in order, and its versions if asked.

    Args:
        workspace_id: Which workspace the view is in.
        project_id: Which project the view is in.
        dataset_id: Which dataset the view belongs to.
        view_id: Which view.
        include_versions: Also list the pipeline's latest versions, to put it
            back as it was with `undo`. Mammoth saves one after each change.

    Returns:
        `pipeline`: the state (`draft_mode` is off, clean or dirty; `auto_run`;
        `execution_state`). `steps`: each step's `id`, `sequence`, `status`
        and `params`, with columns named as the user sees them. `mammoth_url`: the
        page in Mammoth the view opens on. When a step is in error, or changes
        are staged and not run: `problems` (each step in error, with why) and
        `next_step`, what to tell the user and do. With `include_versions`,
        `versions`: the latest first, each with its `id`, `name`, the
        `modification_type` that made it, `created_at` and `change_summary`.
    """
    ids = view_ids(workspace_id, project_id, dataset_id, view_id)
    tasks = await run_view_command(ids, "view.task.list", view_id)
    state = await read_pipeline_state(ids)
    # The steps' last added columns are named only by the view itself.
    view = await read_view(ids)
    versions = {VersionFields.VERSIONS: await read_versions(ids)} if include_versions else {}
    steps = tasks[PipelineFields.TASKS]
    listed = steps if isinstance(steps, list) else []
    columns = view.get(ViewShape.METADATA)
    return {
        PipelineFields.PIPELINE: state,
        PipelineFields.STEPS: with_display_names(
            listed, columns if isinstance(columns, list) else []
        ),
        ListFields.MAMMOTH_URL: view_url(workspace_id, project_id, view_id),
        **what_needs_doing(state, listed),
        **versions,
    }


async def read_versions(ids: dict[str, int]) -> list[JsonValue]:
    """A view's latest pipeline versions, newest first, with what a model needs of each."""
    listed = await run_view_command(
        ids,
        "view.version.list",
        ids["dataview_id"],
        document={"sort": VersionFields.NEWEST_FIRST, "limit": VersionFields.LISTED},
    )
    versions = listed[VersionFields.VERSIONS]
    return [
        {field: version[field] for field in VersionFields.ITEM_FIELDS if field in version}
        for version in (versions if isinstance(versions, list) else [])
        if isinstance(version, dict)
    ]


@mcp_server.tool(title="Delete transformation step", annotations=DESTRUCTIVE_OUTSIDE)
async def delete_transformation_step(
    workspace_id: int,
    project_id: int,
    dataset_id: int,
    view_id: int,
    step_id: int,
    confirmed: bool = False,
) -> dict[str, JsonValue]:
    """Delete one step of a view's pipeline and wait for the view to run again.

    The first call deletes nothing. It lists the step under `goes_with_them`,
    and the steps after it, which run again without it and fail when they use
    a column it made. Show it to the user and ask; when they agree, call again
    with `confirmed` true. `undo` with what="pipeline" puts the pipeline back.

    Args:
        workspace_id: Which workspace the view is in.
        project_id: Which project the view is in.
        dataset_id: Which dataset the view belongs to.
        view_id: Which view.
        step_id: The step's `id`, as `get_pipeline` lists it.
        confirmed: The user agreed to what `goes_with_them` listed.

    Returns:
        Without `confirmed`: `goes_with_them` and `next_step`, and nothing is
        deleted.
    """
    ids = view_ids(workspace_id, project_id, dataset_id, view_id)
    if not confirmed:
        return ask_first(await _what_a_step_takes(ids, view_id, step_id))
    answer = await run_view_command(
        ids, "view.task.delete", view_id, step_id, confirmed=True, still_going=DELETE_RUNS_ON
    )
    running = outlasted(answer, DELETE_RUNS_ON)
    if running is not None:
        return running
    return settled(answer, "The step was deleted but the pipeline")


async def _what_a_step_takes(
    ids: dict[str, int], view_id: int, step_id: int
) -> dict[str, JsonValue]:
    """The step a delete names, and the steps after it, as the view's steps list them.

    Raises:
        ToolError: If the view has no such step.
    """
    listed = (await run_view_command(ids, "view.task.list", view_id))[PipelineFields.TASKS]
    steps = [step for step in listed if isinstance(step, dict)] if isinstance(listed, list) else []
    chosen = next((step for step in steps if step.get(StepFields.ID) == step_id), None)
    if chosen is None:
        raise ToolError(f"The view has no step {step_id}. get_pipeline lists its steps.")
    kept = (StepFields.ID, StepFields.SEQUENCE, StepFields.STATUS, StepFields.PARAMS)
    place = int(str(chosen.get(StepFields.SEQUENCE)))
    after = [
        {field: step[field] for field in kept[:3] if field in step}
        for step in steps
        if int(str(step.get(StepFields.SEQUENCE))) > place
    ]
    return {
        "step": {field: chosen[field] for field in kept if field in chosen},
        "steps_after_it": list[JsonValue](after),
    }


@mcp_server.tool(title="Preview transformation", annotations=READS)
async def preview_transformation(
    workspace_id: int,
    project_id: int,
    dataset_id: int,
    view_id: int,
    operation: dict[str, JsonValue],
    rows: int = PREVIEW_ROWS_DEFAULT,
) -> dict[str, JsonValue]:
    """Show what a transformation would do to a sample of a view, without adding it.

    Args:
        workspace_id: Which workspace the view is in.
        project_id: Which project the view is in.
        dataset_id: Which dataset the view belongs to.
        view_id: Which view.
        operation: The transformation, in the shape `add_transformations`
            takes each of its own.
        rows: How many of the view's rows the preview runs on (at most 100).

    Returns:
        `data`: the sample's rows after the transformation, keyed by column
        name. `metadata`: the columns after it.
    """
    ids = view_ids(workspace_id, project_id, dataset_id, view_id)
    async with build_client(workspace_id, project_id) as client:
        param = await build_param(client, read_operation(operation), ids)
        return await read_sdk_errors(
            client.pipeline.preview_task(
                ids["dataview_id"],
                param,
                dataset_id=ids["dataset_id"],
                sample_size=min(rows, PREVIEW_ROWS_MAX),
            )
        )


@mcp_server.tool(title="Manage pipeline draft", annotations=DESTRUCTIVE_OUTSIDE)
async def manage_draft(
    workspace_id: int,
    project_id: int,
    dataset_id: int,
    view_id: int,
    action: DraftAction,
) -> dict[str, JsonValue]:
    """Stage a view's transformations instead of running each one as it is added.

    In draft mode a new step is staged and does not run, so steps can be looked
    over with `preview_transformation` and then run together. Draft mode is the
    same as auto-run off. `add_transformations` already does all of this by
    itself; reach for this tool when the user wants to see the steps before
    they run, or to drop them.

    Args:
        workspace_id: Which workspace the view is in.
        project_id: Which project the view is in.
        dataset_id: Which dataset the view belongs to.
        view_id: Which view.
        action: "start" to turn draft mode on, "run" to run the staged steps
            and wait for them, "drop" to throw them away, "stop" to turn draft
            mode off. The view stays in draft mode after "run" and "drop".

    Returns:
        The pipeline's state afterwards, as `get_pipeline` reports it. After
        "run", any step in error, as `problems`, and what to do, as
        `next_step`. When the run outlasts the call: the run's `job_id` and
        what to do next.
    """
    ids = view_ids(workspace_id, project_id, dataset_id, view_id)
    if action != RUN_THE_DRAFT:
        await change_draft(ids, DRAFT_ACTIONS[action])
        return await read_pipeline(ids)
    # Only the submit starts a run; the other three answer for themselves.
    try:
        answer = await change_draft(ids, DRAFT_ACTIONS[action])
    except ToolError:
        # The CLI waits for the run inside the submit, so a failed run is raised: report the
        # steps in error as a run that ended would, and raise the CLI's words when none is.
        failed = problems_of(await read_steps(ids))
        if not failed:
            raise
        return {
            **await read_pipeline(ids),
            StepFields.PROBLEMS: list[JsonValue](failed),
            StepFields.NEXT_STEP: FIX_A_FAILED_STEP,
        }
    running = outlasted(answer, RUN_GOES_ON)
    if running is not None:
        return running
    problems = problems_of(await read_steps(ids), answer)
    if not problems:
        return await read_pipeline(ids)
    return {
        **await read_pipeline(ids),
        StepFields.PROBLEMS: list[JsonValue](problems),
        StepFields.NEXT_STEP: FIX_A_FAILED_STEP,
    }


@mcp_server.tool(
    title="Add transformation steps",
    annotations=CHANGES_OUTSIDE,
    description=(
        "Add transformations to a view's pipeline and wait for them to run."
        " Pass one operation or several: several are run together, once, after"
        f" the last. Operations: {OPERATION_NAMES}. Call"
        ' get_schema with kind="transformation" for the arguments of an operation before'
        " using it, and get_view for the view's column names. Columns are named"
        " by their display name."
    ),
)
async def add_transformations(
    workspace_id: int,
    project_id: int,
    dataset_id: int,
    view_id: int,
    operations: list[dict[str, JsonValue]],
) -> dict[str, JsonValue]:
    """Add transformations to a view, and run its pipeline once.

    The steps are staged in draft mode and run together after the last one, so
    a step may use a column an earlier one adds. If a step cannot be added,
    none is kept. A step that is added and then fails when it runs IS kept:
    the view keeps it, and `get_pipeline` shows its error. If the view is
    already in draft mode, the steps stay staged for `manage_draft`.

    A step that adds a column leaves the view with columns this does not
    report. Call `get_view` again before reading rows or naming a column: the
    new column has an internal name of its own, and `get_data` takes internal
    names rather than the name a person reads.

    Args:
        workspace_id: Which workspace the view is in.
        project_id: Which project the view is in.
        dataset_id: Which dataset the view belongs to.
        view_id: Which view to transform.
        operations: The transformations, in order. Each is an object like
            `{"op": "limit", "n": 10}`, shaped as `get_schema` with kind="transformation"
            describes for its `op`.

    Returns:
        The pipeline's state afterwards, as `get_pipeline` reports it. A join
        or a lookup added on its own also gets `join_check`: rows before and
        after, the columns added, `unmatched_rows` and `match_rate` over the
        whole view, and notes to act on. When Mammoth could not count the
        matches, `join_check` has no `match_rate` and a note says why; the step
        is in all the same, so do not add it again. When the run outlasts the call: the
        run's `job_id` and what to do next.
    """
    ids = view_ids(workspace_id, project_id, dataset_id, view_id)
    # The API refuses to show the pipeline to a caller who may not see the view.
    pipeline = await read_pipeline(ids)
    steps = [read_operation(operation) for operation in operations]
    if pipeline[PipelineFields.DRAFT_MODE] != PipelineFields.NOT_DRAFTING:
        await stage_steps(ids, steps)
        return await read_pipeline(ids)
    matching = [step for step in steps if step.op in MATCHING_OPERATIONS]
    before = await read_before(ids) if matching and len(steps) == 1 else None
    running = await run_in_one_draft(ids, steps)
    if running is not None:
        return running
    state = await read_pipeline(ids)
    if before is not None:
        state[JoinCheckFields.JOIN_CHECK] = await measure(ids, before)
    elif matching:
        state[JoinCheckFields.JOIN_CHECK] = {JoinCheckFields.NOTES: [JoinCheckFields.ALONE_NOTE]}
    return state


@mcp_server.tool(title="Run pipeline", annotations=DESTRUCTIVE_OUTSIDE)
async def run_pipeline(
    workspace_id: int, project_id: int, dataset_id: int, view_id: int
) -> dict[str, JsonValue]:
    """Run all of a view's steps again, e.g. after its dataset got new data.

    Waits for the run and reports any step that failed.

    Args:
        workspace_id: Which workspace the view is in.
        project_id: Which project the view is in.
        dataset_id: Which dataset the view belongs to.
        view_id: Which view.

    Returns:
        The pipeline's state after the run, as `get_pipeline` reports it. When
        the run outlasts the call: the run's `job_id` and what to do next.
    """
    ids = view_ids(workspace_id, project_id, dataset_id, view_id)
    answer = await run_view_command(ids, "view.pipeline.run", view_id, still_going=RUN_GOES_ON)
    running = outlasted(answer, RUN_GOES_ON)
    if running is not None:
        return running
    settled(answer, "The pipeline")
    return await read_pipeline(ids)


def view_ids(workspace_id: int, project_id: int, dataset_id: int, view_id: int) -> dict[str, int]:
    """The path ids of a view, named as the API's routes name them."""
    return {
        "workspace_id": workspace_id,
        "project_id": project_id,
        "dataset_id": dataset_id,
        "dataview_id": view_id,
    }


def what_needs_doing(state: dict[str, JsonValue], steps: list[JsonValue]) -> dict[str, JsonValue]:
    """What a model must tell the user about a pipeline: steps in error, or staged changes.

    Nothing, for a pipeline that ran clean and has nothing staged.
    """
    problems = problems_of([step for step in steps if isinstance(step, dict)])
    staged = state.get(PipelineFields.DRAFT_MODE) == PipelineFields.DRAFT_DIRTY
    notes = [FIX_A_FAILED_STEP] if problems else []
    notes += [STAGED_NOT_RUN] if staged else []
    told: dict[str, JsonValue] = (
        {StepFields.PROBLEMS: list[JsonValue](problems)} if problems else {}
    )
    return {**told, StepFields.NEXT_STEP: " ".join(notes)} if notes else told


def settled(answer: dict[str, JsonValue], lead: str) -> dict[str, JsonValue]:
    """The answer of a change that waited for the view's run, once the run is known clean.

    Args:
        answer: What the CLI answered. It adds the rows before and after, and the run's
            error, which are not part of what the tool has always reported.
        lead: How to open the message when the run failed, e.g. "The pipeline".

    Raises:
        ToolError: The run failed, with why and what to do.
    """
    check_run(answer, lead)
    if answer.get(StepFields.STATUS) == "failed":
        raise ToolError(
            f"{lead} failed to run: {answer.get('pipeline_error')}. {FIX_A_FAILED_STEP}"
        )
    return {key: value for key, value in answer.items() if key not in _CLI_RUN_NOTES}


async def read_steps(ids: dict[str, int]) -> list[dict[str, JsonValue]]:
    """Read every step of a view's pipeline, in order."""
    listed = await run_view_command(ids, "view.task.list", ids["dataview_id"])
    steps = listed.get(PipelineFields.TASKS)
    return [step for step in steps if isinstance(step, dict)] if isinstance(steps, list) else []


async def run_in_one_draft(
    ids: dict[str, int], steps: list[TransformOperation]
) -> dict[str, JsonValue] | None:
    """Stage the steps in a draft of their own, run them once, and leave draft mode.

    A step that cannot be added drops the draft, so the view is left as it was.
    A step that is added and then fails when it RUNS is kept: the draft is
    spent, and the route refuses to discard it. Either way the caller is told
    why the step failed — the tidying up can fail too, and its own error must
    never take the place of that reason.

    A run that outlasts the tool call is left in draft mode: leaving it now
    would land under the run. Staging that outlasts it drops the draft like any
    other step that cannot be added, so it is not reported as a run. A hard stop
    drops it too, in the background: the stop must not wait on the tidying.

    Returns:
        None when the steps have run. When the run outlasts the call: its job and
        what to do next.

    Raises:
        ToolError: If a step could not be added, staging ran out of time, or the
            run failed.
    """
    await change_draft(ids, PipelineFields.DRAFT_ON)
    try:
        await stage_steps(ids, steps)
    except asyncio.CancelledError:
        start_tidying(ids, PipelineFields.DRAFT_DISCARD, PipelineFields.DRAFT_OFF)
        raise
    except Exception:
        await tidy_up(ids, PipelineFields.DRAFT_DISCARD, PipelineFields.DRAFT_OFF)
        raise
    try:
        submitted = await change_draft(ids, PipelineFields.DRAFT_SUBMIT)
    except asyncio.CancelledError:
        start_tidying(ids, PipelineFields.DRAFT_DISCARD, PipelineFields.DRAFT_OFF)
        raise
    except ToolError as failed:
        # The CLI waits for the run inside the submit, so a run that failed lands here. A
        # spent draft cannot be discarded (that is logged and passed over); it is left.
        await tidy_up(ids, PipelineFields.DRAFT_DISCARD, PipelineFields.DRAFT_OFF)
        raise ToolError(f"{failed} {FIX_A_FAILED_STEP}") from failed
    except Exception:
        await tidy_up(ids, PipelineFields.DRAFT_DISCARD, PipelineFields.DRAFT_OFF)
        raise
    running = outlasted(submitted, STEPS_RUN_ON)
    if running is not None:
        return running
    await tidy_up(ids, PipelineFields.DRAFT_OFF)
    check_run(submitted, "The pipeline")
    return None


async def tidy_up(ids: dict[str, int], *operations: str) -> None:
    """Put a view's draft mode back, without hiding why we are putting it back.

    The call's hard stop must not leave a view half staged, so this finishes on
    its own if the call is cut off around it.

    Args:
        ids: The view's path ids.
        *operations: The draft operations to send, in order.
    """
    await asyncio.shield(start_tidying(ids, *operations))


def start_tidying(ids: dict[str, int], *operations: str) -> asyncio.Task[None]:
    """Send the draft operations in a task of their own, which a cancelled call leaves running.

    Args:
        ids: The view's path ids.
        *operations: The draft operations to send, in order.

    Returns:
        The running task. It never raises.
    """
    tidying = asyncio.ensure_future(_send_draft_changes(ids, operations))
    _tidying.add(tidying)
    tidying.add_done_callback(_tidying.discard)
    return tidying


async def _send_draft_changes(ids: dict[str, int], operations: tuple[str, ...]) -> None:
    """Send each draft operation, carrying on past one that fails."""
    for operation in operations:
        try:
            await change_draft(ids, operation)
        except Exception:
            _log.warning("Could not send draft operation %s", operation, exc_info=True)


async def stage_steps(ids: dict[str, int], steps: list[TransformOperation]) -> None:
    """Add the steps in order: each is built on the columns the one before left.

    Raises:
        ToolError: A step cannot be added, would add nothing, or staging outlasted the call.
    """
    for number, step in enumerate(steps, start=1):
        await stage_step(ids, step, number)


async def stage_step(ids: dict[str, int], step: TransformOperation, number: int = 1) -> None:
    """Stage one step of a view that is in draft mode, with the CLI command that builds it.

    Args:
        ids: The view's path ids.
        step: The operation to add.
        number: Where it is in the list the caller sent, counting from 1, for the error.

    Raises:
        ToolError: The step cannot be added, would add nothing (the CLI answers
            `no_change`, e.g. a convert to the type a column already has), or staging it
            outlasted the call.
    """
    cli = cli_input(step)
    if step.op == SQL_OPERATION:
        cli = await write_query(ids, cli)
    answer = await run_view_command(
        ids,
        f"view.transform.{cli['op']}",
        ids["dataview_id"],
        document=cli["input"],
        still_going=STAGING_OUTLASTED,
    )
    if outlasted(answer) is not None:
        raise ToolError(STAGING_OUTLASTED)
    if answer.get(StepFields.STATUS) == NO_CHANGE:
        why = answer.get("note") or "it would change nothing"
        raise ToolError(NOTHING_ADDED.format(number=number, op=step.op, why=why))


async def write_query(ids: dict[str, int], step: CliStep) -> CliStep:
    """Have Mammoth write the SQL of an `sql` step, as the step that adds it.

    Args:
        ids: The view's path ids.
        step: The `generate-sql` step `cli_input` made of the operation.

    Raises:
        ToolError: Mammoth wrote no query.
    """
    written = await run_view_command(
        ids, "view.transform.generate-sql", ids["dataview_id"], document=step["input"]
    )
    query = written.get("apply_sql") or written.get("sql")
    if not isinstance(query, str) or not query:
        raise ToolError(NO_SQL_WRITTEN)
    return {"op": ADD_SQL, "input": {"query": query}}


async def read_pipeline_state(ids: dict[str, int]) -> dict[str, JsonValue]:
    """A view's pipeline state, as the API reports it."""
    state = await run_view_command(ids, "view.pipeline.get", ids["dataview_id"])
    return {key: value for key, value in state.items() if key != _CLI_HINT}


async def read_pipeline(ids: dict[str, int]) -> dict[str, JsonValue]:
    """Read a view's pipeline state, with the page in Mammoth the view opens on."""
    state = await read_pipeline_state(ids)
    url = view_url(ids["workspace_id"], ids["project_id"], ids["dataview_id"])
    return {**state, ListFields.MAMMOTH_URL: url}


async def change_draft(ids: dict[str, int], operation: str) -> dict[str, JsonValue]:
    """Send one draft operation (enter, exit, submit or discard) for a view.

    A submit waits for the run it starts, and answers with its result.
    """
    return await run_view_command(
        ids,
        "view.draft.command",
        ids["dataview_id"],
        document={"command": operation},
        confirmed=operation in _CONFIRMED_DRAFT_OPERATIONS,
    )
