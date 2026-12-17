"""Bring data into Mammoth as a file, and manage the files a project holds.

There are two ways in, and the size of the file picks between them. A tool
argument carries text, never binary, so `upload_file` takes the content the
model has — a CSV it wrote, or one the user pasted — and every row of it costs
tokens twice. Anything larger, or binary, goes through `request_upload`
(`upload_app`): the user drops the file on an uploader in the chat, or opens a
link, and the browser sends it, so the bytes never enter the conversation.
"""

import asyncio
import json
import time
import typing
from datetime import UTC, datetime
from pathlib import PurePosixPath
from typing import Literal, TypedDict

from mcp.server.mcpserver.exceptions import ToolError

from ..appends import NOT_AN_APPEND, NOT_IN_A_FOLDER, Mode, append_file, finish_append
from ..cli_bridge import run_command
from ..confirm import ask_first
from ..consts import (
    DISCARD_READS,
    LIST_LIMIT_DEFAULT,
    PREVIEW_ROWS_DEFAULT,
    UPLOAD_MEDIA_TYPES,
    UPLOAD_POLL_SECONDS,
    UPLOAD_WAIT_SECONDS,
    UPLOAD_WATCH_SECONDS,
    ApiFields,
    ApiPaths,
    ColumnFields,
    DeletedFileFields,
    FileSettingsFields,
    FolderFields,
    InterpretationFields,
    JobFields,
    ModelWatchFields,
    UnlockedFileFields,
    UnstructuredFields,
    UploadFields,
)
from ..deadline import seconds_left
from ..jobs import JobStillRunning, find_job_id, still_running, wait_for_job
from ..model_watch import model_gave_up, model_is_polling, model_state, model_was_told
from ..sdk import JsonValue, ListLimit, build_client, request_api
from ..server import mcp_server
from ..store import Record
from ..tool_kinds import CHANGES, DESTRUCTIVE, READS
from ..upload_tickets import read_ticket
from ..upload_wait import finish_upload
from .folders import read_folders

KEEP_WAITING = (
    "The user has not picked a file yet. Call `check_upload` again now, and do not"
    " end your turn: the uploader cannot start a new one, so the file would go"
    " unnoticed until the user writes. Say nothing between calls."
)
STOP_WAITING = (
    "No file in five minutes, so stop calling `check_upload`. Tell the user the"
    " upload link still works for a while, and to say when the file is in."
)
APPEND_NOT_YET = (
    "The file is not in the dataset yet. Do not upload it again: call check_upload"
    " with the same upload_id in a minute, and it reports what the file added."
)

SHEETS_GO_ON = (
    "The sheets are still coming in. Do not ask for them again: call check_upload with"
    " the same upload_id in a minute."
)
REREAD_GOES_ON = (
    "The new settings are saved and Mammoth is still rereading the file. Do not change"
    " them again: read the job with get_job."
)
DELETE_GOES_ON = (
    "The file is still being deleted. Do not delete it again: read the job with get_job."
)
ADD_GOES_ON = (
    "The file is still going into the dataset. Do not upload it again: read the job"
    " with get_job, then read_append_history for what it added."
)


def _input(document: dict[str, JsonValue]) -> list[str]:
    """The `--input` option for a command, with the document as inline JSON."""
    return ["--input", json.dumps(document)]


class Where(TypedDict):
    """The workspace and project a command runs in."""

    workspace_id: int
    project_id: int


type DateFormat = Literal["US", "UK"]
type Delimiter = Literal[",", "\t", "|", ";"]
type QuoteChar = Literal['"', "'", ""]


@mcp_server.tool(title="Upload file", annotations=DESTRUCTIVE)
async def upload_file(
    workspace_id: int,
    project_id: int,
    file_name: str,
    content: str,
    append_to_dataset_id: int | None = None,
    mode: Mode | None = None,
    folder_resource_id: int | None = None,
) -> dict[str, JsonValue]:
    """Create a dataset in a project from text you have, or add the text to one it already has.

    Use this to bring a table into Mammoth: write the rows as CSV and upload
    them. Waits for Mammoth to read the file, so the dataset exists when this
    returns. To read an existing dataset instead, use `list_datasets`.

    With `append_to_dataset_id` the file goes into that dataset instead of
    making a new one, and the dataset's update method decides what happens to
    its rows: "add" puts the file's rows under the ones it holds, "replace"
    throws the old rows away and keeps the file's. Without `mode` the dataset
    keeps the method it has (`get_dataset` with `include_batches` reads it).
    A `mode` applies to this upload only: once its rows land the dataset's old
    method is put back. Ask before a "replace", which cannot be taken back.

    Only for text you already hold, and only up to a few megabytes of it: the
    content travels through this conversation, so every row costs tokens twice.
    For a file on the user's own machine — a spreadsheet, a large CSV, anything
    binary — use `request_upload` instead.

    Args:
        workspace_id: Which workspace to upload into.
        project_id: Which project to upload into.
        file_name: Name of the file, ending in .csv, .tsv, .json or .txt.
        content: The file's content, for example "name,amount\\nfoo,1\\n".
        append_to_dataset_id: An existing dataset to put the file into, from
            `list_datasets`. Leave out to make a new dataset.
        mode: "add" or "replace", only together with `append_to_dataset_id`:
            the dataset's update method, set before the file goes in. If the
            upload fails the previous method is put back.
        folder_resource_id: A folder of the project to put the file in, as
            `list_files` or `create_folder` names it. A folder automation
            picks up what lands there. Leave out for the project itself, and
            for an upload into a dataset.

    Returns:
        As `check_upload` reports it: `status`, and `files`, the file and the
        dataset it made. A dataset that is ready carries `view_id`; one that
        waits on the user carries `needs`. `processing`, with `job_ids`, when
        Mammoth was still reading the file as the call ended. `rejected`: what
        Mammoth refused. `failed`: each file Mammoth could not read, with its
        `job_id`, `file_object_id` and `error`; the other files landed. For an
        upload into a dataset instead: `appended_to`, the `update_method` it ran under
        (`mode`, `effect`, and `previous_mode` when this upload changed it),
        `rows_before`, `rows_after` and `rows_added`, and for "add" the
        `batch_ids` (`batch_id` when there is one) that `undo` with
        what="batch" removes. A "replace" has no batch to remove.
    """
    if mode is not None and append_to_dataset_id is None:
        raise ToolError(NOT_AN_APPEND)
    if folder_resource_id is not None and append_to_dataset_id is not None:
        raise ToolError(NOT_IN_A_FOLDER)
    if append_to_dataset_id is not None:
        try:
            return await append_file(
                workspace_id, project_id, append_to_dataset_id, file_name, content.encode(), mode
            )
        except JobStillRunning as running:
            return still_running(running, ADD_GOES_ON)
    since = datetime.now(UTC).isoformat()
    async with build_client(workspace_id, project_id) as client:
        started = await request_api(
            client,
            "POST",
            ApiPaths.FILES.format(workspace_id=workspace_id, project_id=project_id),
            upload=[(file_name, content.encode(), find_media_type(file_name))],
            query=(
                {UploadFields.FOLDER_RESOURCE_ID: folder_resource_id}
                if folder_resource_id is not None
                else None
            ),
        )
    ticket: Record = {
        UploadFields.UPLOADED_AT: since,
        UploadFields.WORKSPACE_ID: workspace_id,
        UploadFields.PROJECT_ID: project_id,
    }
    if folder_resource_id is not None:
        ticket[UploadFields.FOLDER_RESOURCE_ID] = folder_resource_id
    report, _ = await finish_upload(ticket, started)
    return report


async def wait_for_the_file(upload_id: str) -> Record:
    """The upload's ticket, once the user's file has reached Mammoth.

    Holds the call while they are still choosing, because answering at once
    ends the model's turn and only the user can start another one. The wait is
    bounded: a user who never comes back gets a ticket with no job on it, and
    the tool says `waiting` rather than hanging.

    Args:
        upload_id: What `request_upload` returned.

    Returns:
        The ticket, with a job on it if the file arrived in time.

    Raises:
        ToolError: If the link was never minted, or has expired.
    """
    give_up_at = time.monotonic() + min(UPLOAD_WAIT_SECONDS, seconds_left())
    while True:
        ticket = await read_ticket(upload_id)
        if ticket is None:
            raise ToolError("That upload link has expired. Call request_upload for a new one.")
        if ticket.get(UploadFields.JOB_ID) is not None or time.monotonic() >= give_up_at:
            return ticket
        await asyncio.sleep(UPLOAD_POLL_SECONDS)


@mcp_server.tool(title="Check upload", annotations=READS)
async def check_upload(upload_id: str, from_widget: bool = False) -> dict[str, JsonValue]:
    """Wait for the user to upload their files, and report what came of them.

    Call this straight after `request_upload`, and keep your turn open until
    it reports the files: a chat's uploader cannot start a turn for you, so a
    turn that ends here leaves the user to say the file is in. Each call waits
    up to 20 seconds. `waiting` means call again, and `next_step` says when to
    stop, five minutes after `request_upload`.

    Args:
        upload_id: What `request_upload` returned.
        from_widget: Set only by the uploader in the chat. Leave it out.

    Returns:
        `status`: `waiting` (nothing uploaded yet), `processing` (Mammoth is
        still reading them) or `done`. With the last two, `files`: every file
        and dataset the upload made. An upload into an existing dataset
        (`request_upload` with `append_to_dataset_id`) also reports
        `appended_to`, the `update_method` it ran under, `rows_before`,
        `rows_after` and `rows_added`, and for "add" the `batch_ids` that
        `undo` with what="batch" removes; a "replace" has none to remove.
        `append_pending` means the rows had not all landed yet: call again.
        Those fields come only once Mammoth has read the files; until then the
        status is `processing` and `next_step` says to call again. A dataset that is ready carries `view_id`:
        read, transform and build dashboards on that view. An item Mammoth cannot finish without the
        user carries `needs`: the `action`, the `next_step` to take, and
        whatever that step needs — the `sheets` to choose from, or the
        `summary` of what could not be decided and the `suggested_instructions`
        that would answer it. Follow `next_step`: each one is settled from here
        without the user opening Mammoth. Put every one of them to the user in
        one message and wait for their answer — the choice is theirs, and
        guessing it spoils the data quietly. Several files can wait on
        different things. `rejected`: files Mammoth refused. `failed`: files
        Mammoth took but could not read, each with its `job_id`, `file_object_id`
        and `error`; the other files landed, so do not upload them again.
    """
    if from_widget:
        return {
            **await read_upload_state(upload_id),
            ModelWatchFields.MODEL: await model_state(upload_id),
        }
    await model_is_polling(upload_id)
    report = await read_upload_state(upload_id)
    if report.get(UploadFields.STATUS) == UploadFields.DONE:
        await model_was_told(upload_id)
    elif report.get(UploadFields.NEXT_STEP) == STOP_WAITING:
        await model_gave_up(upload_id)
    return report


async def read_upload_state(upload_id: str) -> dict[str, JsonValue]:
    """What came of the upload, once the user's file is in or the wait is up.

    Args:
        upload_id: What `request_upload` returned.

    Returns:
        What `check_upload` reports.
    """
    ticket = await wait_for_the_file(upload_id)
    job_id = ticket.get(UploadFields.JOB_ID)
    if job_id is None:
        started = float(ticket.get(UploadFields.STARTED, 0))
        over = time.time() >= started + UPLOAD_WATCH_SECONDS
        return {
            UploadFields.STATUS: UploadFields.WAITING,
            UploadFields.FILE_NAMES: ticket.get(UploadFields.FILE_NAMES),
            UploadFields.NEXT_STEP: STOP_WAITING if over else KEEP_WAITING,
        }
    # Read the job as the polling user, so Mammoth refuses an upload that is
    # not theirs exactly as it would refuse any other job of a stranger's.
    plan = ticket.get(UploadFields.APPEND)
    report, landed = await finish_upload(
        ticket, {JobFields.JOB_ID: job_id}, APPEND_NOT_YET if plan else None
    )
    if plan and landed:
        report.update(
            await finish_append(
                int(ticket[UploadFields.WORKSPACE_ID]),
                int(ticket[UploadFields.PROJECT_ID]),
                plan,
                ticket[UploadFields.FILE_NAMES],
            )
        )
    return report


@mcp_server.tool(title="Extract sheets", annotations=CHANGES)
async def extract_sheets(
    workspace_id: int, project_id: int, file_id: int, sheets: list[str]
) -> dict[str, JsonValue]:
    """Bring the chosen sheets of an uploaded workbook in, one dataset each.

    Only for a file `check_upload` reports as needing `sheet_selection_required`.
    Ask the user which of its `sheets` they want first. Then call `check_upload`
    again with the same `upload_id` to see the datasets the sheets became.

    Args:
        workspace_id: Which workspace the file is in.
        project_id: Which project the file is in.
        file_id: The workbook, as `check_upload` reported it.
        sheets: The names of the sheets to bring in.
    """
    sheets_to_bring: list[JsonValue] = list(sheets)
    return await run_command(
        ["file", "extract-sheets", str(file_id), *_input({"sheets": sheets_to_bring})],
        workspace_id=workspace_id,
        project_id=project_id,
        still_going=SHEETS_GO_ON,
    )


@mcp_server.tool(title="Unlock file", annotations=CHANGES)
async def unlock_file(
    workspace_id: int, project_id: int, file_id: int, password: str
) -> dict[str, JsonValue]:
    """Open a file that is password protected, so Mammoth can read it.

    Only for a file `check_upload` reports as needing `password_required`.

    Ask the user first: they can give the password here, or enter it at
    `mammoth_url`. A password given here stays in the conversation; one entered
    in Mammoth does not.

    A wrong password is refused and nothing changes, so it can be tried again.

    Args:
        workspace_id: Which workspace the file is in.
        project_id: Which project the file is in.
        file_id: The locked file, as `check_upload` reported it.
        password: The password, exactly as the user gave it.

    Returns:
        `file_id`, and `status`: "processing" while Mammoth reads the file,
        "processed" when its datasets are made, "action_needed" when it still
        waits on a step (a PDF needs its tables extracted in the Mammoth app).
    """
    target = str(file_id)
    where = Where(workspace_id=workspace_id, project_id=project_id)
    started = await run_command(
        [
            "file",
            "set-password",
            target,
            *_input({"password": password}),
            "--yes",
            "--confirm",
            target,
        ],
        **where,
    )
    if started.get(JobFields.STATUS) == JobFields.PROCESSING:
        raise JobStillRunning({JobFields.ID: started[JobFields.JOB_ID]}, seconds_left())
    found = await run_command(
        ["file", "get", target, *_input({ApiFields.FIELDS: ApiFields.STANDARD})], **where
    )
    return {UnlockedFileFields.FILE_ID: file_id, UnlockedFileFields.STATUS: found.get("status")}


@mcp_server.tool(title="Interpret file", annotations=CHANGES)
async def interpret_file(
    workspace_id: int,
    project_id: int,
    dataset_id: int,
    instruction: str,
    apply: bool = False,
) -> dict[str, JsonValue]:
    """Say how a file is meant to be read, when Mammoth found more than one way.

    Only for a dataset `check_upload` reports as needing `unstructured_rows`
    with a `summary`. Mammoth could not tell where the table starts — a title
    sits above it, the header runs over two rows, one sheet holds several
    tables — and it will not guess, because guessing wrong quietly throws rows
    away. The instruction is plain English: "the header is on row 4", "skip the
    first three lines", "there is one table per region, stacked".

    Call it with `apply` false first and show the user the rows it returns:
    only they can say whether the file now reads the way they meant. Then call
    it again with the same instruction and `apply` true: that reads the whole
    file the way the preview the user saw read it, with no new preview. Carry
    on with what they originally asked for.

    Args:
        workspace_id: Which workspace the dataset is in.
        project_id: Which project the dataset is in.
        dataset_id: The dataset, as `check_upload` reported it.
        instruction: How the file is meant to be read, in the user's own
            words. `suggested_instructions` are Mammoth's own wording for it.
        apply: Read the whole file this way and finish the dataset. Leave it
            false to see the first rows first.

    Returns:
        A preview: `preview_rows`, the first rows as the dataset would hold
        them, the header first, and `total_row_count`, how many rows the whole
        file makes this way. `applied`: whether the dataset was finished with it.

    Raises:
        ToolError: If Mammoth will not read the file that way, with its reason.
            Put that to the user and ask them to say it another way.
    """
    where = Where(workspace_id=workspace_id, project_id=project_id)
    if apply:
        # A new preview would save a new answer over the one the user approved. The empty
        # plan tells the route to re-read the plan the preview saved.
        await run_command(
            [
                "dataset",
                "interpretation",
                "confirm",
                str(dataset_id),
                *_input({"user_instruction": instruction, "structure_map": {}}),
            ],
            **where,
        )
        return {InterpretationFields.APPLIED: True}
    preview = await run_command(
        [
            "dataset",
            "interpretation",
            "preview",
            str(dataset_id),
            *_input({"user_instruction": instruction}),
        ],
        **where,
    )
    return read_preview(preview)


def read_preview(preview: dict[str, JsonValue]) -> dict[str, JsonValue]:
    """The rows an instruction makes, or why Mammoth will not read a file so.

    A refusal arrives as an ordinary answer with the verdict where the plan
    should be and no rows, so it is read rather than passed on as an empty
    file. Only the first rows are kept: the user is deciding whether the table
    now starts in the right place, not reading the data.

    Raises:
        ToolError: If Mammoth refused the instruction.
    """
    plan = preview.get(InterpretationFields.STRUCTURE_MAP)
    plan = plan if isinstance(plan, dict) else {}
    if not plan.get(InterpretationFields.IN_SCOPE, True) or not plan.get(
        InterpretationFields.COMPATIBLE, True
    ):
        raise ToolError(
            f"Mammoth will not read the file that way: {plan.get(InterpretationFields.REFUSED)}"
        )
    rows = preview.get(InterpretationFields.ROWS)
    return {
        InterpretationFields.ROWS: (
            rows[: PREVIEW_ROWS_DEFAULT + 1] if isinstance(rows, list) else rows
        ),
        InterpretationFields.TOTAL_ROWS: preview.get(InterpretationFields.TOTAL_ROWS),
        InterpretationFields.APPLIED: False,
    }


@mcp_server.tool(title="Review unreadable rows", annotations=DESTRUCTIVE)
async def review_unreadable_rows(
    workspace_id: int,
    project_id: int,
    dataset_id: int,
    discard: bool = False,
) -> dict[str, JsonValue]:
    """Show the lines of a file that did not fit, and discard them on request.

    For a dataset `check_upload` reports as needing `unstructured_rows` with no
    `interpretation_summary` beside it. Mammoth read the file, and some lines
    would not go into the dataset it built: a line carrying more fields than
    the header, or a value the column's type refuses. Those lines are set
    aside rather than dropped, and the dataset waits with them.

    Call it with no `discard` first. It changes nothing and answers with the
    rows and the reason each was set aside. Show the user every row — they are
    the only one who knows whether a line matters — and ask whether to discard
    them. Call it again with `discard` only if they say so.

    A row they want to keep cannot be repaired here: correcting a line is the
    web app's, at `mammoth_url`. Say so rather than discarding it for them.

    Args:
        workspace_id: Which workspace the dataset is in.
        project_id: Which project the dataset is in.
        dataset_id: The dataset, as `check_upload` reported it.
        discard: Throw the set-aside lines away and finish the dataset with
            the rows that did fit. This cannot be undone.

    Returns:
        Without `discard`: `unstructured_rows`, each with its `line`,
        `line_num` and the `reason` it did not fit, and `row_count`, which is
        how many there are in all — more than the rows returned, when the file
        set many aside. With `discard`: `rows_deleted`.
    """
    where = Where(workspace_id=workspace_id, project_id=project_id)
    if discard:
        return await discard_unreadable_rows(where, dataset_id)
    found = await run_command(["dataset", "broken-rows", "list", str(dataset_id)], **where)
    return read_unreadable_rows(found)


async def discard_unreadable_rows(where: Where, dataset_id: int) -> dict[str, JsonValue]:
    """Discard every set-aside line, and say how many went.

    A read returns the first lines only, and the API discards the lines it is
    given, so this reads and discards until a read brings nothing new.

    Args:
        where: The workspace and project the dataset is in.
        dataset_id: The dataset the lines were set aside from.

    Returns:
        How many lines went, and that they were discarded.
    """
    target = str(dataset_id)
    gone: set[tuple[int, int]] = set()
    for _ in range(DISCARD_READS):
        found = await run_command(["dataset", "broken-rows", "list", target], **where)
        waiting = group_lines_by_batch(found.get(UnstructuredFields.ROWS), gone)
        if not waiting:
            break
        for batch_id, lines in waiting.items():
            started = await run_command(
                [
                    "dataset",
                    "broken-rows",
                    "resolve",
                    target,
                    *_input(
                        {
                            "op": "remove",
                            "batch_id": batch_id,
                            "rows": typing.cast(JsonValue, lines),
                        }
                    ),
                    "--yes",
                ],
                **where,
            )
            await run_command(["job", "wait", str(find_job_id(started))], **where)
            gone.update(
                (batch_id, int(str(line[UnstructuredFields.LINE_NUMBER]))) for line in lines
            )
    return {UnstructuredFields.DELETED: len(gone), UnstructuredFields.DISCARDED: True}


def group_lines_by_batch(
    rows: JsonValue, gone: set[tuple[int, int]]
) -> dict[int, list[dict[str, JsonValue]]]:
    """The set-aside lines not discarded yet, under the upload each came from.

    A read made straight after a discard can still show the lines that went.
    """
    waiting: dict[int, list[dict[str, JsonValue]]] = {}
    for row in rows if isinstance(rows, list) else []:
        if not isinstance(row, dict):
            continue
        batch_id = int(str(row[UnstructuredFields.BATCH_ID]))
        line_number = int(str(row[UnstructuredFields.LINE_NUMBER]))
        if (batch_id, line_number) in gone:
            continue
        waiting.setdefault(batch_id, []).append(
            {
                UnstructuredFields.LINE_NUMBER: line_number,
                UnstructuredFields.LINE: row[UnstructuredFields.LINE],
            }
        )
    return waiting


def read_unreadable_rows(found: dict[str, JsonValue]) -> dict[str, JsonValue]:
    """The set-aside lines, capped, with what they cost still reported.

    A file can set thousands of lines aside, and every one of them would go
    through the conversation. The user is deciding whether to keep any of
    them, which the first few and the true count answer.
    """
    rows = found.get(UnstructuredFields.ROWS)
    return {
        UnstructuredFields.ROWS: rows[:PREVIEW_ROWS_DEFAULT] if isinstance(rows, list) else rows,
        UnstructuredFields.ROW_COUNT: found.get(UnstructuredFields.ROW_COUNT),
        UnstructuredFields.DISCARDED: False,
    }


@mcp_server.tool(title="Set file settings and date format", annotations=CHANGES)
async def set_file_settings(
    workspace_id: int,
    project_id: int,
    dataset_id: int,
    date_format: DateFormat | None = None,
    columns: dict[str, DateFormat] | None = None,
    for_the_whole_project: bool = False,
    delimiter: Delimiter | None = None,
    has_header: bool | None = None,
    skip_rows: int | None = None,
    quote_char: QuoteChar | None = None,
) -> dict[str, JsonValue]:
    """Change how a file is read — delimiter, header, rows to skip, quotes — or its date format.

    With nothing to change it reads the `settings` the file was read with, and
    `date_columns`. A setting left out stays as it is. Mammoth reads the file
    again with the new settings, so the dataset's rows change: tell the user.

    The date format:
    For a dataset waiting on this: one `check_upload` reports as needing
    `ambiguous_date_format`, or one `get_dataset` shows with the status
    `need_action`. A date column whose every value fits both orders stops the
    file: 01/02/2026 is 2 January read as `US` (MM/DD/YYYY) and 1 February read
    as `UK` (DD/MM/YYYY). Mammoth will not guess, because guessing wrong moves
    every date in the file and says nothing.

    Call it with no format first. It answers with `date_columns`, the columns
    waiting to be told, and changes nothing. Name them to the user and ask:
    only they know where the file came from, and the values cannot settle it —
    if they could, Mammoth would have read them already. Then call it again
    with their answer.

    Args:
        workspace_id: Which workspace the dataset is in.
        project_id: Which project the dataset is in.
        dataset_id: The dataset, as `check_upload` reported it.
        date_format: `US` or `UK`, for every one of the file's date columns.
        columns: A format for single columns, by the display name
            `date_columns` gives, for a file whose columns disagree — one put
            together from two systems can hold a column of each. Beats
            `date_format`, and may be given instead of it or with it.
        for_the_whole_project: Make this the project's own default too, so
            later uploads are never asked about it. Only with `date_format`,
            and only when the user says so: it outlives this file.
        delimiter: What separates the columns: ",", "\\t", "|" or ";".
        has_header: Whether the first row read is the header.
        skip_rows: How many lines above the table to skip, such as a title.
        quote_char: What quotes a value: '"', "'", or "" for none.

    Returns:
        With nothing to change, `settings`, `date_columns` and `applied` false.
        Otherwise the reread dataset, and `applied` true.
    """
    return await change_file_settings(
        Where(workspace_id=workspace_id, project_id=project_id),
        dataset_id,
        date_format=date_format,
        columns=columns,
        for_the_whole_project=for_the_whole_project,
        reading={
            FileSettingsFields.DELIMITER: delimiter,
            FileSettingsFields.HAS_HEADER: has_header,
            FileSettingsFields.SKIP_COUNT: skip_rows,
            FileSettingsFields.QUOTE_CHAR: quote_char,
        },
    )


async def change_file_settings(
    where: Where,
    dataset_id: int,
    *,
    date_format: DateFormat | None,
    columns: dict[str, DateFormat] | None,
    for_the_whole_project: bool,
    reading: dict[str, JsonValue],
) -> dict[str, JsonValue]:
    """Report how the file is read, or change what was given and reread the file.

    Args:
        where: The workspace and project the dataset is in.
        dataset_id: The dataset made from the file.
        date_format: One format for every date column, or None to leave it.
        columns: A format for single columns, by display name.
        for_the_whole_project: Also make the format the project's default.
        reading: The route's own settings to change, by its names; None for
            one left as it is.

    Returns:
        How the file is read now, or the reread dataset with `applied` true.
    """
    settings = await read_file_settings(where, dataset_id)
    date_columns = find_date_columns(settings)
    changed = {key: value for key, value in reading.items() if value is not None}
    if date_format is None and not columns and not changed:
        return report_file_settings(settings, date_columns)
    per_column: dict[str, JsonValue] = {
        **already_set(settings),
        **name_the_columns(columns, date_columns),
    }
    body: dict[str, JsonValue] = {
        key: settings.get(key) for key in FileSettingsFields.KEPT if settings.get(key) is not None
    }
    body.update(changed)
    chosen = date_format or settings.get(FileSettingsFields.DATE_FORMAT)
    if chosen is not None:
        body[FileSettingsFields.DATE_FORMAT] = chosen
    if per_column:
        body[FileSettingsFields.DATE_FORMATS] = per_column
    body[FileSettingsFields.PROJECT_DEFAULT] = for_the_whole_project
    reread = await run_command(
        ["dataset", "file-settings", "update", str(dataset_id), *_input(body)],
        still_going=REREAD_GOES_ON,
        **where,
    )
    return {**reread, FileSettingsFields.APPLIED: True}


def report_file_settings(
    settings: dict[str, JsonValue], date_columns: dict[str, str]
) -> dict[str, JsonValue]:
    """How the file is read now, under the names the tool takes them by."""
    waiting: list[JsonValue] = [str(name) for name in sorted(date_columns)]
    shown: dict[str, JsonValue] = {
        argument: settings.get(key) for argument, key in FileSettingsFields.SHOWN.items()
    }
    return {
        FileSettingsFields.SETTINGS: shown,
        FileSettingsFields.AMBIGUOUS_COLUMNS: waiting,
        FileSettingsFields.APPLIED: False,
    }


async def read_file_settings(where: Where, dataset_id: int) -> dict[str, JsonValue]:
    """How Mammoth read this dataset's file, as it must be sent back to change it.

    Args:
        where: The workspace and project the dataset is in.
        dataset_id: The dataset made from the file.

    Raises:
        ToolError: If the dataset was not made from a file, so there is nothing
            to read it differently.
    """
    read = await run_command(["dataset", "file-settings", "get", str(dataset_id)], **where)
    settings = read.get(FileSettingsFields.INFO)
    if not isinstance(settings, dict):
        raise ToolError(f"Mammoth has no file settings for dataset {dataset_id}.")
    return settings


def list_date_columns(settings: dict[str, JsonValue]) -> list[dict[str, JsonValue]]:
    """The file's date columns, as the settings list them, and nothing else."""
    listed = settings.get(FileSettingsFields.DATE_COLUMNS)
    if not isinstance(listed, list):
        return []
    return [
        column
        for column in listed
        if isinstance(column, dict) and ColumnFields.INTERNAL_NAME in column
    ]


def find_date_columns(settings: dict[str, JsonValue]) -> dict[str, str]:
    """The date columns the user may set: display name to the route's own name."""
    return {
        str(column.get(ColumnFields.DISPLAY_NAME)): str(column[ColumnFields.INTERNAL_NAME])
        for column in list_date_columns(settings)
    }


def already_set(settings: dict[str, JsonValue]) -> dict[str, str]:
    """The columns somebody has already answered for, which a new call keeps.

    The route takes every per-column choice each time and forgets the ones left
    out, so an answer given in the web app would be undone by an answer given
    here about a different column.
    """
    settled: dict[str, str] = {}
    for column in list_date_columns(settings):
        chosen = column.get(ColumnFields.FORMAT)
        if isinstance(chosen, dict) and chosen.get(ColumnFields.DATE_FORMAT_TYPE):
            settled[str(column[ColumnFields.INTERNAL_NAME])] = str(
                chosen[ColumnFields.DATE_FORMAT_TYPE]
            )
    return settled


def name_the_columns(
    columns: dict[str, DateFormat] | None, date_columns: dict[str, str]
) -> dict[str, str]:
    """Put the user's column names into the names the route knows them by.

    Raises:
        ToolError: If a column named is not one of the file's date columns,
            which is how a display name the model guessed is caught rather than
            quietly setting nothing.
    """
    unknown = sorted(set(columns or {}) - set(date_columns))
    if unknown:
        raise ToolError(
            f"This file has no date column called {', '.join(unknown)}. Its date"
            f" columns are: {', '.join(sorted(date_columns)) or 'none'}."
        )
    return {date_columns[name]: chosen for name, chosen in (columns or {}).items()}


def find_media_type(file_name: str) -> str:
    """Return the media type of a file a tool may upload.

    Raises:
        ToolError: If Mammoth cannot read that kind of file from text.
    """
    media_type = UPLOAD_MEDIA_TYPES.get(PurePosixPath(file_name).suffix.lower())
    if media_type is None:
        raise ToolError(
            f"Cannot upload '{file_name}'. Upload one of:"
            f" {', '.join(UPLOAD_MEDIA_TYPES)}. Any other kind of file has to be"
            " uploaded in the Mammoth web app."
        )
    return media_type


@mcp_server.tool(title="List files", annotations=READS)
async def list_files(
    workspace_id: int,
    project_id: int,
    limit: ListLimit = LIST_LIMIT_DEFAULT,
    offset: int = 0,
) -> dict[str, JsonValue]:
    """List the files uploaded to a project, and its folders.

    A file is what was uploaded; the dataset is what Mammoth made of it.

    Args:
        workspace_id: Which workspace the project is in.
        project_id: Which project to look in.
        limit: How many files to return, at most 100. Page with `offset`.
        offset: How many files to skip, for paging.

    Returns:
        `files`, and `folders`: each folder's `folder_id`, `name`, `parent_id`
        and `folder_resource_id`, which uploads and folder automations take.
    """
    async with build_client(workspace_id, project_id) as client:
        listed = await request_api(
            client,
            "GET",
            ApiPaths.FILES.format(workspace_id=workspace_id, project_id=project_id),
            query={
                ApiFields.FIELDS: ApiFields.MINIMAL,
                "limit": limit,
                "offset": offset,
            },
        )
        folders = await read_folders(client, workspace_id, project_id)
    return {**listed, FolderFields.FOLDERS: folders}


@mcp_server.tool(title="Get file", annotations=READS)
async def get_file(workspace_id: int, project_id: int, file_id: int) -> dict[str, JsonValue]:
    """Get one file, with its status and what Mammoth read from it.

    Args:
        workspace_id: Which workspace the file is in.
        project_id: Which project the file is in.
        file_id: Which file to read.

    Returns:
        The file, under the key `file`.
    """
    async with build_client(workspace_id, project_id) as client:
        return await request_api(
            client,
            "GET",
            ApiPaths.FILE.format(workspace_id=workspace_id, project_id=project_id, file_id=file_id),
            query={ApiFields.FIELDS: ApiFields.STANDARD},
        )


@mcp_server.tool(title="Delete file", annotations=DESTRUCTIVE)
async def delete_file(
    workspace_id: int, project_id: int, file_id: int, confirmed: bool = False
) -> dict[str, JsonValue]:
    """Delete a file from a project.

    The dataset Mammoth made from the file stays, with its views. To delete it
    too, use `delete_views` with `whole_dataset`. The file cannot be brought
    back from here.

    The first call deletes nothing. It lists the file under `goes_with_them`.
    Show it to the user and ask; when they agree, call again with `confirmed`
    true.

    Args:
        workspace_id: Which workspace the file is in.
        project_id: Which project the file is in.
        file_id: Which file to delete.
        confirmed: The user agreed to what `goes_with_them` listed.

    Returns:
        Without `confirmed`: `goes_with_them` and `next_step`, and nothing is
        deleted. Otherwise `deleted_file`, and `dataset_kept`: the dataset made
        from it, when it made one.
    """
    path = ApiPaths.FILE.format(workspace_id=workspace_id, project_id=project_id, file_id=file_id)
    async with build_client(workspace_id, project_id) as client:
        found = await request_api(client, "GET", path, query={ApiFields.FIELDS: ApiFields.STANDARD})
        if not confirmed:
            return ask_first({DeletedFileFields.FILE: found.get(DeletedFileFields.FILE)})
        started = await request_api(client, "DELETE", path)
    try:
        await wait_for_job(workspace_id, started)
    except JobStillRunning as running:
        return still_running(running, DELETE_GOES_ON)
    return {DeletedFileFields.DELETED_FILE: file_id, **_dataset_kept(found)}


def _dataset_kept(found: dict[str, JsonValue]) -> dict[str, JsonValue]:
    """The dataset a deleted file leaves behind, and how to delete it too."""
    file = found.get(DeletedFileFields.FILE)
    info = file.get(DeletedFileFields.ADDITIONAL_INFO) if isinstance(file, dict) else None
    dataset_id = info.get(DeletedFileFields.FINAL_DATASET_ID) if isinstance(info, dict) else None
    if dataset_id is None:
        return {}
    return {
        DeletedFileFields.DATASET_KEPT: dataset_id,
        DeletedFileFields.NEXT_STEP: (
            f"Dataset {dataset_id}, made from the file, stays. To delete it too, ask the user,"
            " then call delete_views with whole_dataset=true."
        ),
    }
