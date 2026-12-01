"""How an export's run went, for the tools that add, edit or run one.

Adding an export starts a job that ends before the export runs: the run comes
after it, and when a new export's first run fails, Mammoth removes the export.
So a tool that runs an export reads the export and its runs afterwards.

Every read and change goes through the `mammoth` CLI (`view export ...`, `job get`),
as the caller. The CLI does not wait for the job an export change starts, so the
wait is here: `wait_for_change` polls `job get` until the job ends or the call's
time runs out.
"""

import asyncio
import json
import time

from mammoth.models.exports import ExportRun, PipelineExportsPaginated
from mcp.server.mcpserver.exceptions import ToolError

from .cli_bridge import STILL_GOING, run_batch, run_command
from .consts import (
    EXPORT_POLL_SECONDS,
    JOB_POLL_MAX_SECONDS,
    JOB_POLL_SECONDS,
    JOB_TIMEOUT_SECONDS,
    ExportFields,
    JobFields,
    ListFields,
    StepFields,
)
from .deadline import seconds_left
from .jobs import JobFailed, JobStillRunning, describe_job_failure, find_job_id
from .sdk import API_ERROR_PREFIX, JsonValue
from .shape import view_url

RAN_NOTE = "Tell the user the rows were sent: `last_run` says how many, and where."
RUN_PENDING_NOTE = (
    "The run's job ended, but Mammoth has not recorded the run yet, so how it went"
    " is not known. Do not run it again: call get_export in a minute, and tell the"
    " user what its newest run says."
)
RUN_FAILED_NOTE = (
    "The run failed: `last_run` says why. Tell the user. Fix the settings with"
    ' edit_export "replace" (get_schema with kind="export" lists them), then "run" again; or'
    ' "suspend" the export until it can be fixed.'
)
RUN_GOES_ON = (
    "The export is still running. Do not run it again: call get_export later to see"
    " how the run went."
)
REMOVED_NOTE = (
    "The export's first run failed, so Mammoth removed the export and sent nothing."
    ' Tell the user. Check the settings against get_schema with kind="export", then'
    " add the export again."
)
# What a new export's status reads until its first run ends.
NOT_RUN_YET = frozenset({ExportFields.ADDED, ExportFields.EXECUTING})
# How many exports one read of a view lists, when looking for one: the route's largest page.
EXPORTS_PER_READ = 100
# How many exports a list holds when it is not told how many.
EXPORTS_PER_PAGE = 50
# The CLI's keys for what an export read or a run list holds.
EXPORTS = "exports"
RUNS = "runs"
ITEMS = "items"
INPUT = "--input"
YES = "--yes"
DATASET_ID = "dataset_id"
LIMIT = "limit"


async def run_in_view(
    ids: dict[str, int], args: list[str], still_going: str = STILL_GOING
) -> dict[str, JsonValue]:
    """Run one CLI command in the view's workspace and project, as the caller.

    Args:
        ids: The view's path ids, as `view_ids` names them.
        args: The command line after `mammoth`.
        still_going: What to tell the model when the command's job outlasts the call.

    Returns:
        The command's data.
    """
    return await run_command(
        args,
        workspace_id=ids["workspace_id"],
        project_id=ids["project_id"],
        still_going=still_going,
    )


async def run_all_in_view(
    ids: dict[str, int], commands: list[list[str]]
) -> list[dict[str, JsonValue]]:
    """Run several CLI commands in the view's workspace and project, stopping at a failure.

    Args:
        ids: The view's path ids, as `view_ids` names them.
        commands: Each command line after `mammoth`.

    Returns:
        Each command's data, in order.
    """
    return await run_batch(commands, workspace_id=ids["workspace_id"], project_id=ids["project_id"])


def with_input(args: list[str], document: dict[str, JsonValue]) -> list[str]:
    """A command line with its structured input, which a CLI call takes inline.

    Args:
        args: The command and its positional arguments.
        document: The `--input` document.
    """
    return [*args, INPUT, json.dumps(document)]


def rows_of(data: dict[str, JsonValue], key: str) -> list[dict[str, JsonValue]]:
    """The rows a CLI list command answered: under `key`, or under `items` for a bare list.

    Args:
        data: What `run_command` returned.
        key: The key the command lists them under.
    """
    rows = data.get(key)
    if not isinstance(rows, list):
        rows = data.get(ITEMS)
    return [dict(row) for row in rows if isinstance(row, dict)] if isinstance(rows, list) else []


async def read_view_exports(ids: dict[str, int]) -> list[dict[str, JsonValue]]:
    """Every export of a view, as `view export list` lists them (the newest page of 100)."""
    data = await run_in_view(
        ids,
        with_input(
            ["view", "export", "list", str(ids["dataview_id"]), str(ids["dataset_id"])],
            {LIMIT: EXPORTS_PER_READ},
        ),
    )
    exports = exports_page(data)[EXPORTS]
    return (
        [export for export in exports if isinstance(export, dict)]
        if isinstance(exports, list)
        else []
    )


async def read_exports(ids: dict[str, int]) -> dict[str, JsonValue]:
    """A view's exports, as `list_exports` reports them.

    Args:
        ids: The view's path ids, as `view_ids` names them.

    Returns:
        `limit`, `offset`, `next` and `exports`, each export as the SDK's model names its fields.
    """
    data = await run_in_view(
        ids, ["view", "export", "list", str(ids["dataview_id"]), str(ids["dataset_id"])]
    )
    return exports_page(data)


def exports_page(data: dict[str, JsonValue]) -> dict[str, JsonValue]:
    """A page of exports as the SDK's model dumps it, from what `view export list` answered.

    The CLI replaces the route's `limit`, `offset` and `next` with a `paging` block.

    Args:
        data: What `run_command` returned.
    """
    paging = data.get("paging")
    shown = paging if isinstance(paging, dict) else {}
    page = {
        LIMIT: shown.get(LIMIT, EXPORTS_PER_PAGE),
        "offset": shown.get("offset", 0),
        "next": "",
        EXPORTS: rows_of(data, EXPORTS),
    }
    return dict(PipelineExportsPaginated.model_validate(page).model_dump(mode="json"))


async def read_runs(ids: dict[str, int], export_id: int, limit: int) -> list[JsonValue]:
    """An export's newest runs, newest first, each as the SDK's model names its fields.

    Args:
        ids: The view's path ids, as `view_ids` names them.
        export_id: Which export.
        limit: How many runs, from 1 to 50.
    """
    data = await run_in_view(ids, runs_command(ids, export_id, limit))
    return runs_of(data)


def runs_command(ids: dict[str, int], export_id: int, limit: int) -> list[str]:
    """The `view export runs` command line for an export's newest `limit` runs."""
    return with_input(
        [
            "view",
            "export",
            "runs",
            str(ids["dataview_id"]),
            str(export_id),
            str(ids["dataset_id"]),
        ],
        {LIMIT: limit},
    )


def runs_of(data: dict[str, JsonValue]) -> list[JsonValue]:
    """The runs `view export runs` answered, as the SDK's model dumps them."""
    runs = rows_of(data, RUNS)
    return [ExportRun.model_validate(run).model_dump(mode="json") for run in runs]


async def wait_for_change(ids: dict[str, int], answer: dict[str, JsonValue]) -> None:
    """Wait for the job an export change started, as long as the tool call may wait.

    Args:
        ids: The view's path ids, as `view_ids` names them.
        answer: What the change command returned; it names the job.

    Raises:
        JobStillRunning: If the job outlasts the tool call. It keeps running.
        JobFailed: If the job fails.
        ToolError: If the change started no job, or the job cannot be read.
    """
    job_id = find_job_id(answer)
    seconds = min(JOB_TIMEOUT_SECONDS, seconds_left())
    deadline = time.monotonic() + seconds
    gap = JOB_POLL_SECONDS
    while True:
        read = read_job_of(await run_in_view(ids, ["job", "get", str(job_id)]))
        job = {JobFields.ID: job_id, **read}
        if job[JobFields.STATUS] != JobFields.PROCESSING:
            break
        if time.monotonic() > deadline:
            raise JobStillRunning(job, seconds)
        # Never past the deadline: what follows the wait needs the time.
        await asyncio.sleep(max(0.0, min(gap, deadline - time.monotonic())))
        gap = min(gap * 2, JOB_POLL_MAX_SECONDS)
    if job[JobFields.STATUS] != JobFields.SUCCESS:
        raise JobFailed(f"{API_ERROR_PREFIX}: {describe_job_failure(job)}")


def read_job_of(data: dict[str, JsonValue]) -> dict[str, JsonValue]:
    """The job `job get` answered: under `job`, or the answer itself.

    Raises:
        ToolError: If the answer holds no job with a status.
    """
    inner = data.get(JobFields.JOB)
    job = inner if isinstance(inner, dict) else data
    if JobFields.STATUS not in job:
        raise ToolError(f"{API_ERROR_PREFIX}: the job route returned no job")
    return job


def is_still_going(answer: dict[str, JsonValue], note: str) -> bool:
    """Whether a command's answer is the handle of work that outlasted the call.

    Args:
        answer: What `run_command` returned.
        note: The note the command was run with as `still_going`.
    """
    return answer.get(JobFields.STATUS) == JobFields.PROCESSING and (
        answer.get(JobFields.NOTE) == note
    )


async def wait_for_first_run(ids: dict[str, int], export_id: int) -> dict[str, JsonValue]:
    """Wait for a new export's first run, and say how it went.

    Waits while the export reads "added" or "executing", as long as the tool
    call may wait.
    """
    while True:
        exports = await read_view_exports(ids)
        now = [export for export in exports if export.get(ExportFields.ID) == export_id]
        if not now:
            return outcome(ids, StepFields.RUN_FAILED, REMOVED_NOTE, None, None)
        if now[0].get(ExportFields.STATUS) not in NOT_RUN_YET:
            return await report_run(ids, export_id, None)
        if seconds_left() <= EXPORT_POLL_SECONDS:
            return outcome(ids, StepFields.RUN_PENDING, RUN_GOES_ON, now[0], None)
        await asyncio.sleep(EXPORT_POLL_SECONDS)


async def report(
    ids: dict[str, int],
    export_id: int,
    result: str,
    note: str,
    run: JsonValue,
) -> dict[str, JsonValue]:
    """What a change came to: the export now, its newest run, and what to do."""
    exports = await read_view_exports(ids)
    now = [export for export in exports if export.get(ExportFields.ID) == export_id]
    return outcome(ids, result, note, now[0] if now else None, run)


def outcome(
    ids: dict[str, int], result: str, note: str, export: JsonValue, run: JsonValue
) -> dict[str, JsonValue]:
    """The answer a tool gives about one export."""
    return {
        StepFields.OUTCOME: result,
        StepFields.NEXT_STEP: note,
        ExportFields.EXPORT: export,
        ExportFields.LAST_RUN: run,
        ListFields.MAMMOTH_URL: view_url(
            ids["workspace_id"], ids["project_id"], ids["dataview_id"]
        ),
    }


async def report_run(
    ids: dict[str, int], export_id: int, before: JsonValue
) -> dict[str, JsonValue]:
    """How a run the tool started went, from a run newer than `before`."""
    run = await run_since(ids, export_id, before)
    if not isinstance(run, dict):
        return await report(ids, export_id, StepFields.RUN_PENDING, RUN_PENDING_NOTE, None)
    if run.get(ExportFields.RUN_STATUS) == ExportFields.FAILED:
        return await report(ids, export_id, StepFields.RUN_FAILED, RUN_FAILED_NOTE, run)
    return await report(ids, export_id, StepFields.RAN, RAN_NOTE, run)


async def run_since(ids: dict[str, int], export_id: int, before: JsonValue) -> JsonValue:
    """The export's newest run when it is newer than `before`, else None."""
    run = await last_run(ids, export_id)
    old_id = before.get(ExportFields.ID) if isinstance(before, dict) else None
    return run if isinstance(run, dict) and run.get(ExportFields.ID) != old_id else None


async def last_run(ids: dict[str, int], export_id: int) -> JsonValue:
    """The export's newest run, or None when it never ran."""
    runs = await read_runs(ids, export_id, 1)
    return runs[0] if runs else None
