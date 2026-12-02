"""Run `mammoth view ...` commands on one view, and tell a finished one from one still running."""

import json

from .cli_bridge import STILL_GOING, run_command
from .consts import JobFields
from .sdk import JsonValue

# What the CLI answers a command with when its run outlasted the call.
#: How the CLI marks a run it stopped waiting for (`mammoth_cli` view settle).
UNFINISHED = "unfinished"
_RUNNING_HANDLE = frozenset({JobFields.JOB_ID, "view_id", JobFields.STATUS, JobFields.NOTE})


async def run_view_command(
    ids: dict[str, int],
    command: str,
    *positionals: int,
    document: dict[str, JsonValue] | None = None,
    confirmed: bool = False,
    still_going: str = STILL_GOING,
) -> dict[str, JsonValue]:
    """Run one `mammoth view ...` command on a view, as the caller.

    Args:
        ids: The view's path ids: `workspace_id`, `project_id`, `dataset_id` and
            `dataview_id`. The dataset goes into the input, so the CLI looks nothing up.
        command: The CLI command id, e.g. `view.task.list`.
        *positionals: The command's positional ids, after the command.
        document: The command's input fields, besides the dataset.
        confirmed: Whether the command asks to confirm its target: it is
            confirmed for this view, as nobody is there to be asked.
        still_going: What to tell the model when the command's run outlasts the call.

    Returns:
        The command's `data`.

    Raises:
        ToolError: The command failed, in the CLI's own words.
    """
    fields: dict[str, JsonValue] = {"dataset_id": ids["dataset_id"], **(document or {})}
    args = [*command.split("."), *map(str, positionals), "--input", json.dumps(fields)]
    if confirmed:
        args += ["--yes", "--confirm", str(ids["dataview_id"])]
    return await run_command(
        args,
        workspace_id=ids["workspace_id"],
        project_id=ids["project_id"],
        still_going=still_going,
    )


def outlasted(answer: dict[str, JsonValue], note: str | None = None) -> dict[str, JsonValue] | None:
    """The handle of a run that outlasted the tool call, or None for a command that finished.

    Args:
        answer: What `run_view_command` returned.
        note: What the model should do now, in place of the CLI's note.
    """
    unfinished = _unfinished_run(answer)
    if unfinished is not None:
        answer = unfinished
    elif answer.get(JobFields.STATUS) != JobFields.PROCESSING or not set(answer) <= _RUNNING_HANDLE:
        return None
    if note is None:
        return answer
    return {**answer, JobFields.NOTE: note}


def _unfinished_run(answer: dict[str, JsonValue]) -> dict[str, JsonValue] | None:
    """The handle of a write whose run the CLI stopped waiting for, or None.

    The CLI answers such a write normally, with `pipeline_error` marked unfinished;
    the run's job, when the write started one, is in the write's own `job`.
    """
    error = answer.get("pipeline_error")
    if not isinstance(error, dict) or error.get("execution_state") != UNFINISHED:
        return None
    job = answer.get("job")
    job_id = job.get(JobFields.ID) if isinstance(job, dict) else None
    named = {JobFields.JOB_ID: job_id} if job_id is not None else {}
    return {**named, JobFields.STATUS: JobFields.PROCESSING, JobFields.NOTE: STILL_GOING}
