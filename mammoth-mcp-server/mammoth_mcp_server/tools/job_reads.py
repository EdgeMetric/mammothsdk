"""Read a job that outlasted the tool call that started it.

A tool waits only seconds for a job, and a big upload, an extract or a view copy can
run longer. The tool names the job; this reads it, so the work is not started twice.
"""

import asyncio
import time

from mcp.server.mcpserver.exceptions import ToolError

from ..cli_bridge import run_command
from ..consts import (
    JOB_POLL_MAX_SECONDS,
    JOB_POLL_SECONDS,
    JOB_TIMEOUT_SECONDS,
    JobFields,
)
from ..deadline import seconds_left
from ..jobs import JobFailed, JobStillRunning, describe_job_failure, read_job, still_running
from ..sdk import API_ERROR_PREFIX, JsonValue
from ..server import mcp_server
from ..tool_kinds import READS

STILL_GOING = (
    "Mammoth is still running it. Do not start the same work again: call get_job"
    " again in a while, and tell the user it is taking a while."
)


@mcp_server.tool(title="Get job", annotations=READS)
async def get_job(workspace_id: int, job_id: int) -> dict[str, JsonValue]:
    """Read a job a tool named when its call ended before the job did.

    Waits a while for the job to finish before answering.

    Args:
        workspace_id: Which workspace the job runs in.
        job_id: The job, as the tool named it.

    Returns:
        `job_id` and `status`. A finished job has `result`: what the tool
        would have returned. One still running has `note`: what to do now.
        A failed job is an error naming the reason.
    """
    try:
        result = await _wait_for(workspace_id, job_id)
    except JobStillRunning as running:
        return still_running(running, STILL_GOING)
    return {JobFields.JOB_ID: job_id, JobFields.STATUS: JobFields.SUCCESS, JobFields.RESULT: result}


async def _wait_for(workspace_id: int, job_id: int) -> dict[str, JsonValue]:
    """Read the job until it finishes, or the wait runs out, and return its result.

    `job get` answers at once, so the wait is here: a failed job's reason is in what
    it answers, and `job wait` keeps that out of the error it raises.

    Args:
        workspace_id: The workspace the job runs in.
        job_id: The job to read.

    Returns:
        The job's result.

    Raises:
        JobStillRunning: If the job has not finished when the wait runs out.
        JobFailed: If the job failed; it names the reason.
        ToolError: If the job cannot be read, or its result is not an object.
    """
    seconds = min(JOB_TIMEOUT_SECONDS, seconds_left())
    deadline = time.monotonic() + seconds
    gap = JOB_POLL_SECONDS
    while True:
        job = read_job(await run_command(["job", "get", str(job_id)], workspace_id=workspace_id))
        if job[JobFields.STATUS] != JobFields.PROCESSING:
            break
        if time.monotonic() > deadline:
            raise JobStillRunning(job, seconds)
        # Never past the deadline: what follows the wait needs the time.
        await asyncio.sleep(max(0.0, min(gap, deadline - time.monotonic())))
        gap = min(gap * 2, JOB_POLL_MAX_SECONDS)
    if job[JobFields.STATUS] != JobFields.SUCCESS:
        raise JobFailed(f"{API_ERROR_PREFIX}: {describe_job_failure(job)}")
    result = job[JobFields.RESPONSE]
    if not isinstance(result, dict):
        raise ToolError(f"{API_ERROR_PREFIX}: the job returned no object to read")
    return result
