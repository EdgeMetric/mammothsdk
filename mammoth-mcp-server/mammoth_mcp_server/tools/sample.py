"""The tool that puts Mammoth's sample dataset in a project, once."""

import asyncio

from mcp.server.mcpserver.exceptions import ToolError

from ..cli_bridge import run_command
from ..consts import LIST_LIMIT_DEFAULT, ApiFields, JobFields, ListFields
from ..jobs import read_job
from ..sdk import JsonValue, build_client, read_sdk_errors
from ..server import mcp_server
from ..shape import dataset_url, not_found_message
from ..tool_kinds import CHANGES

#: The name Mammoth gives the sample dataset it imports (its file's name, without `.csv`).
SAMPLE_DATASET_NAME = "Sample data - amazon"
STILL_IMPORTING = (
    "Mammoth is still importing the sample. Do not call load_sample again: call get_job in a"
    " while, then list_datasets."
)
NOT_LISTED = (
    "The sample import finished, but the dataset is not listed yet. Call list_datasets in a"
    " moment and look for '" + SAMPLE_DATASET_NAME + "'. Do not call load_sample again."
)

# One import at a time per project in this server process. The check and the import are two
# API calls and Mammoth has no "import once" route, so without this two calls made together
# both find no sample and both import it. `_started` keeps the job of an import that outlasted
# its call, so a later call does not import again while that job still runs. Two server
# processes do not share either: the tool description says so.
_PROJECT_LOCKS: dict[tuple[int, int], asyncio.Lock] = {}
_STARTED: dict[tuple[int, int], int] = {}


@mcp_server.tool(title="Load sample data", annotations=CHANGES)
async def load_sample(workspace_id: int, project_id: int) -> dict[str, JsonValue]:
    """Put Mammoth's sample dataset (product sales) in a project, so there is data to try things on.

    The sample is imported once: when the project already holds it, this returns that
    dataset and imports nothing. Calls made together on one project are run one after the
    other, so they import it once. Do not call it again from two clients at the same moment:
    the one-at-a-time guard lives in this server process only.

    Args:
        workspace_id: Which workspace the project is in.
        project_id: Which project to put the sample in.

    Returns:
        `dataset_id` and `mammoth_url` of the sample, and `created`: false when it was
        already there. When the import outlasts the call: `job_id`, `status` "processing"
        and a `note` saying to call `get_job` and not to call this again.
    """
    ids = {"workspace_id": workspace_id, "project_id": project_id}
    key = (workspace_id, project_id)
    async with _PROJECT_LOCKS.setdefault(key, asyncio.Lock()):
        return await _load_once(ids, key)


async def _load_once(ids: dict[str, int], key: tuple[int, int]) -> dict[str, JsonValue]:
    """Check for the sample and import it when it is not there; the caller holds the lock."""
    workspace_id, project_id = key
    found = await _find_sample(ids)
    if found is not None:
        _STARTED.pop(key, None)
        return _answer(ids, found, created=False)
    earlier = _STARTED.get(key)
    if earlier is not None and await _still_running(workspace_id, earlier):
        return {
            JobFields.JOB_ID: earlier,
            JobFields.STATUS: JobFields.PROCESSING,
            JobFields.NOTE: STILL_IMPORTING,
        }
    # The command waits for the import's job, within the time the call has left.
    started = await run_command(
        ["project", "sample-flow", str(project_id)],
        workspace_id=workspace_id,
        still_going=STILL_IMPORTING,
    )
    if started.get(JobFields.STATUS) == JobFields.PROCESSING:
        job_id = started.get(JobFields.JOB_ID)
        if isinstance(job_id, int):
            _STARTED[key] = job_id
        return started
    found = await _find_sample(ids)
    if found is None:
        raise ToolError(NOT_LISTED)
    return _answer(ids, found, created=True)


async def _still_running(workspace_id: int, job_id: int) -> bool:
    """Whether the import an earlier call started has not ended yet."""
    async with build_client(workspace_id) as client:
        job = read_job(await read_sdk_errors(client.jobs.get_job(job_id)))
    return job[JobFields.STATUS] == JobFields.PROCESSING


def _answer(ids: dict[str, int], dataset_id: int, created: bool) -> dict[str, JsonValue]:
    """The sample's id and page."""
    return {
        "dataset_id": dataset_id,
        "mammoth_url": dataset_url(ids["workspace_id"], ids["project_id"], dataset_id),
        "created": created,
    }


async def _find_sample(ids: dict[str, int]) -> int | None:
    """The id of the sample dataset the project holds, reading every page of its datasets."""
    seen = 0
    async with build_client(ids["workspace_id"]) as client:
        while True:
            page = await read_sdk_errors(
                client.browse.datasets(
                    project_id=ids["project_id"],
                    workspace_id=ids["workspace_id"],
                    fields=ApiFields.MINIMAL,
                    limit=LIST_LIMIT_DEFAULT,
                    offset=seen,
                ),
                not_found_message(ids["workspace_id"], ids["project_id"]),
            )
            rows = page.get(ListFields.DATASETS)
            datasets = (
                [row for row in rows if isinstance(row, dict)] if isinstance(rows, list) else []
            )
            for row in datasets:
                if row.get(ListFields.NAME) == SAMPLE_DATASET_NAME:
                    return int(str(row[ListFields.ID]))
            seen += len(datasets)
            if len(datasets) < LIST_LIMIT_DEFAULT:
                return None
