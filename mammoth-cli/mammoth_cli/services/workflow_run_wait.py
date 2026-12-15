"""Follow a workflow run the CLI started until it ends, and say how it ended in a few fields.

``workflow run-now`` and ``workflow run start`` share the server's run route, which answers
as soon as the run has started (``run_id``, ``already_running``). ``run-now`` waits by
default (``--no-wait`` or ``{"wait": false}`` starts it and returns at once); ``run start``
waits with
``{"wait": true}``. A wait answers with :func:`mammoth.api.workflow_triggers.run_summary`,
about a hundred bytes, never the Recent runs row (report lines, deliveries, fallout: KB an
agent re-reads on every later turn). A run that failed exits 1 (``job_failed``); one still
running when the wait ran out exits 7 (``timeout``) with the run's id, and is never started
again by the CLI. A run paused at an approval step (``waiting``) is reported as still going
(``status: processing``), never as done: only a person can answer the approval.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Any

from mammoth.api.workflow_triggers import RUN_FAILURE, RUN_RUNNING, RUN_WAITING, run_summary

from mammoth_cli.errors.envelope import (
    CODE_INVALID_INPUT,
    CODE_JOB_FAILED,
    EXIT_API,
    EXIT_RETRYABLE,
    EXIT_USAGE,
    CliError,
)
from mammoth_cli.runtime.invocation import Invocation
from mammoth_cli.runtime.no_wait import NO_WAIT_COMMANDS, NO_WAIT_FLAG

#: The commands that start a run and may follow it.
RUN_STARTS = frozenset({"workflow.run.start", "workflow.run-now"})
#: The command that follows a run already started.
RUN_WAIT = "workflow.run.wait"
#: Input fields whose CLI default differs from the SDK method's: ``run-now`` waits unless
#: its input says ``{"wait": false}``. ``schema get`` shows these defaults.
INPUT_DEFAULTS: dict[str, dict[str, Any]] = {"workflow.run-now": {"wait": True}}
#: ``status`` of a run started without a wait: the runtime reads it as pending, not done.
_STARTED_STATUS = "processing"


def take_no_wait(invocation: Invocation) -> tuple[Invocation, bool]:
    """Take :data:`NO_WAIT_FLAG` off a command line, before its ids are read.

    Args:
        invocation: The command as typed.

    Returns:
        The invocation without the flag, and whether the flag was given. Commands that do
        not wait by default keep their arguments as typed (the flag is refused there).
    """
    if invocation.command_id not in NO_WAIT_COMMANDS or NO_WAIT_FLAG not in invocation.extra_args:
        return invocation, False
    kept = [arg for arg in invocation.extra_args if arg != NO_WAIT_FLAG]
    return replace(invocation, extra_args=kept), True


def with_default_wait(
    command_id: str, kwargs: dict[str, Any], *, no_wait: bool = False
) -> dict[str, Any]:
    """The SDK arguments of a run start, with ``wait`` on where the command waits by default.

    Args:
        command_id: The command being run.
        kwargs: The bound SDK arguments.
        no_wait: Whether :data:`NO_WAIT_FLAG` was given.

    Returns:
        *kwargs*, with ``wait`` set to true for ``workflow run-now`` when the input left it
        out, or false with ``--no-wait``.

    Raises:
        CliError: ``invalid_input`` (exit 2) for ``--no-wait`` with ``{"wait": true}``.
    """
    if no_wait:
        if kwargs.get("wait") is True:
            raise CliError(
                code=CODE_INVALID_INPUT,
                message=f'{NO_WAIT_FLAG} and {{"wait": true}} ask for opposite things.',
                exit_status=EXIT_USAGE,
                hint=f"Pass {NO_WAIT_FLAG} to return once the run has started, or neither to wait.",
            )
        return {**kwargs, "wait": False}
    defaults = INPUT_DEFAULTS.get(command_id, {})
    return {**defaults, **kwargs}


def settle_run(workflow_id: int, data: Any, *, waited: bool) -> Any:
    """What a run start answers: a started run marked as still going, or the ended run's summary.

    Args:
        workflow_id: The workflow's id.
        data: What the SDK answered (with a wait, it carries ``run`` and ``result``).
        waited: Whether the call followed the run.

    Returns:
        Without a wait, *data* with ``status`` ``processing`` (shown as pending, never as
        done) and ``next_command``, the command that waits for it. With a wait, the run's
        summary: ``run_id``, ``already_running``, ``result``, ``rows_out``, ``seconds``,
        ``finished_at`` and ``reason``; for a run paused at an approval step, also
        ``status`` ``processing``, a ``note`` and ``next_command``.

    Raises:
        CliError: ``job_failed`` (exit 1) when the run failed; ``timeout`` (exit 7) when it was
            still running as the wait ran out.
    """
    if not isinstance(data, dict) or data.get("run_id") is None:
        return data
    run_id = str(data["run_id"])
    wait_command = f"mammoth workflow run wait {workflow_id} {run_id}"
    if not waited:
        going = "was already running" if data.get("already_running") else "has started"
        return {
            **data,
            "status": _STARTED_STATUS,
            "note": f"Run {run_id} {going} and is still going; its results are not in yet.",
            "next_command": wait_command,
        }
    row = data.get("run")
    summary = run_summary(data, row if isinstance(row, dict) else None)
    if summary["already_running"]:
        summary["note"] = f"The workflow was already running; waited for that run ({run_id})."
    if summary["result"] == RUN_RUNNING:
        raise CliError(
            code="timeout",
            message=f"Workflow run {run_id} was still running when the wait ran out.",
            exit_status=EXIT_RETRYABLE,
            hint=(
                "The run goes on on the server. Wait for it with the command below; do not "
                "start the workflow again. Pass a longer wait with --input "
                "'{\"timeout\": SECONDS}'."
            ),
            details=summary,
            retryable=False,
            recovery_commands=[wait_command],
        )
    if summary["result"] == RUN_WAITING:
        # The server counts a held run as open (mvc-service triggers/history.py ``_OPEN``):
        # its results are not in, and the tables still hold the previous run's.
        return {
            **summary,
            "status": _STARTED_STATUS,
            "note": (
                f"Run {run_id} is paused at an approval step; its results are not in yet. "
                f"Someone must approve it (mammoth workflow approval list {workflow_id} shows "
                "the request), then wait for the run."
            ),
            "next_command": wait_command,
        }
    if summary["result"] == RUN_FAILURE:
        reason = summary.get("reason") or "no reason given"
        raise CliError(
            code=CODE_JOB_FAILED,
            message=f"Workflow run {run_id} failed: {reason}",
            exit_status=EXIT_API,
            hint="Read what still worked and what shows old numbers with the command below.",
            details=summary,
            retryable=False,
            recovery_commands=[f"mammoth workflow run result {workflow_id} {run_id}"],
        )
    return summary


def settle_wait(workflow_id: int, run_id: object, row: Any) -> Any:
    """What ``workflow run wait`` answers: the ended run's row, or a timeout that says so.

    The SDK answers the row as it stood when the wait ran out, and ``None`` for a run not
    in Recent runs yet; both read as done (exit 0, ``data: null``) though the run's results
    were not in.

    Args:
        workflow_id: The workflow's id.
        run_id: The run waited for.
        row: What the SDK answered.

    Returns:
        *row* for a run that ended; for one paused at an approval step, *row* with
        ``status`` ``processing`` and the command that waits again.

    Raises:
        CliError: ``timeout`` (exit 7, not retryable) when the run was still going, or had not
            shown in Recent runs, as the wait ran out.
    """
    wait_command = f"mammoth workflow run wait {workflow_id} {run_id}"
    result = row.get("result") if isinstance(row, dict) else None
    if row is None or result == RUN_RUNNING:
        shown = "was still running" if row is not None else "had not shown in Recent runs"
        raise CliError(
            code="timeout",
            message=f"Workflow run {run_id} {shown} when the wait ran out.",
            exit_status=EXIT_RETRYABLE,
            hint=(
                "The run goes on on the server. Wait again with the command below; do not "
                "start the workflow again. Pass a longer wait with --input "
                "'{\"timeout\": SECONDS}'."
            ),
            details={"run_id": str(run_id), "result": RUN_RUNNING},
            retryable=False,
            recovery_commands=[wait_command],
        )
    if result == RUN_WAITING:
        return {**row, "status": _STARTED_STATUS, "next_command": wait_command}
    return row
