"""What came of an upload: the files and datasets it made, and what each waits on.

Mammoth reads an upload in steps that end at different times, and some end
waiting for the user: a workbook asks which sheets to bring in, a column of
dates that reads either way asks whether it is US or UK, a sheet with a title
above the table asks where the table starts, a locked file asks for its
password. The upload's job resolves before most of that — the Excel path
resolves it before it has even read the sheets — so the job cannot say when
the upload is over. The items can: an upload is done once every file and
dataset made since it was sent has settled.

What each item waits on is Mammoth's own `user_action_required`, the field the
web app draws its "action needed" badge from, read through the resources API
as the polling user. What it does not name is read off the status instead: an
item that is neither still being read nor finished has stopped, and saying so
is the difference between a user who knows and one who finds out later.
"""

from datetime import UTC, datetime

from mammoth.client import MammothClient
from mcp.server.mcpserver.exceptions import ToolError

from .consts import (
    MAMMOTH_PROJECT_URL,
    ApiFields,
    ApiPaths,
    DatasetStatus,
    FileStatus,
    InterpretationFields,
    ListFields,
    ResourceTypes,
    UploadFields,
    UploadReportFields,
    UserActions,
)
from .sdk import JsonValue, build_client, read_sdk_errors, request_api
from .shape import view_url
from .store import Record

type Item = dict[str, JsonValue]

# An item in one of these is still being read; any other status is where it
# stays until someone acts.
BUSY = {
    ResourceTypes.FILE: {
        FileStatus.PROCESSING,
        FileStatus.EXTRACTING,
    },
    ResourceTypes.DATASET: {
        DatasetStatus.UNPROCESSED,
        DatasetStatus.PROCESSING,
        DatasetStatus.DUPLICATING,
        DatasetStatus.APPENDING,
        DatasetStatus.MERGING,
    },
}
# And in one of these it arrived: Mammoth read it, and the user has their data.
# Anything else has stopped somewhere, whether or not Mammoth named what it
# waits on — which is listed rather than assumed, so a status no one here has
# seen is reported instead of passing for one that worked.
FINISHED = {
    ResourceTypes.FILE: {
        FileStatus.PROCESSED,
        FileStatus.EXTRACTED,
    },
    ResourceTypes.DATASET: {
        DatasetStatus.READY,
        DatasetStatus.PROCESSED,
    },
}
# Every action ends here: the choice is the user's, and a model that guesses it
# is wrong silently — the wrong sheets, or every date in the file read the wrong
# way round. So each step says to ask, and to stop until the answer comes.
ASK_FIRST = "Ask them before you do anything else, and do not choose for them."
# What the model does about each action Mammoth can wait on. The first two are
# settled with a tool; the rest need the web app.
NEXT_STEP = {
    UserActions.SHEET_SELECTION_REQUIRED: (
        "Ask the user which of these sheets to bring in, then call"
        f" extract_sheets with this file_id. {ASK_FIRST}"
    ),
    UserActions.AMBIGUOUS_DATE_FORMAT: (
        "Call set_file_settings with this dataset_id and no format, which changes"
        " nothing and names the columns waiting to be told. Ask the user"
        " whether those are US (MM/DD/YYYY) or UK (DD/MM/YYYY) — naming them,"
        " because a file can hold one of each — and call it again with the"
        f" answer. {ASK_FIRST}"
    ),
    UserActions.PASSWORD_REQUIRED: (
        "Ask the user for the file's password and call unlock_file with it —"
        " offering, in the same message, to enter it at mammoth_url instead,"
        " because a password typed here is stored with the conversation and a"
        f" password typed in Mammoth is not. {ASK_FIRST}"
    ),
}
# The same action covers two different problems, told apart by whether Mammoth
# left an interpretation to answer: it could not decide how to READ the file,
# or it read it and some rows did not fit. Only the first is settled here.
READ_IT_DIFFERENTLY = (
    "Ask the user how the file should be read. `summary` is what Mammoth could"
    " not decide and `suggested_instructions` are its own ways of answering it;"
    " quote them. Then call interpret_file with this dataset_id, show the user"
    f" the rows it returns, and call it again with apply. {ASK_FIRST}"
)
UNREADABLE_ROWS = (
    "Call review_unreadable_rows with this dataset_id, which changes nothing"
    " and answers with the lines that would not go in and the reason for each."
    " Show them all. Ask the user whether to discard them and finish the"
    " dataset with the rows that did fit, and call it again with discard only"
    " if they say so — discarded lines do not come back. A line they want to"
    " keep instead has to be corrected in Mammoth at mammoth_url: say so"
    f" rather than discarding it for them. {ASK_FIRST}"
)
IN_MAMMOTH = (
    "Ask the user to review this in Mammoth at mammoth_url, because no tool"
    f" here settles it. {ASK_FIRST}"
)
# An upload is a step of something larger — a dataset to clean, a dashboard to
# build — and a model that reports the upload and stops leaves the user to ask
# for the rest again. So every step ends by pointing back at what they wanted.
CARRY_ON = (
    "Then carry on with what the user originally asked for, and with the other"
    " files: only a file nobody can rescue ends the work on that file."
)
# What to say about an item that stopped without Mammoth naming a wait. Nobody
# can settle these, so they are told plainly rather than asked about. Keyed by
# the status alone: a file and a dataset both call it "error", and both are put
# right the same way, by deleting the file and uploading it again.
NOTHING_TO_DO = {
    FileStatus.ERROR: (
        "Mammoth could not read this file at all. No tool and no amount of"
        " waiting changes that: tell the user, and offer to delete it with"
        " delete_file so they can fix it and upload it again."
    ),
    DatasetStatus.EMPTY: "This file held no rows to read. Tell the user; it is theirs to fix.",
}
STOPPED = (
    "This stopped before it was ready, and Mammoth did not say what it waits"
    " on. Read it with get_file or get_dataset, tell the user what it says,"
    " and offer them mammoth_url."
)
# One page of the newest items is plenty: an upload makes a handful.
NEWEST_ITEMS = 50


async def report_upload(ticket: Record, only_mine: bool = False) -> dict[str, JsonValue]:
    """Say whether Mammoth has finished reading an upload, and what it made.

    A dataset that is ready also names its view, which every later step reads
    through: left out, the model guesses one. It links to that view, too.
    With `only_mine`, a dataset someone else made in that time is left out.
    """
    since = read_time(ticket[UploadFields.UPLOADED_AT])
    workspace_id = int(ticket[UploadFields.WORKSPACE_ID])
    project_id = int(ticket[UploadFields.PROJECT_ID])
    folder = ticket.get(UploadFields.FOLDER_RESOURCE_ID)
    listed = await list_newest(workspace_id, project_id, None if folder is None else int(folder))
    made = find_made_since(listed, since)
    if only_mine and made:
        made = await made_by_the_caller(workspace_id, project_id, made)
    described = [describe(item, ticket) for item in made]
    for item, entry in zip(made, described, strict=True):
        if is_ready_dataset(item):
            view_id = await read_first_view(workspace_id, project_id, int(str(item["object_id"])))
            entry[UploadReportFields.VIEW_ID] = view_id
            if view_id is not None:
                entry[UploadReportFields.MAMMOTH_URL] = view_url(workspace_id, project_id, view_id)
    return {UploadFields.STATUS: upload_status(made), UploadFields.FILES: list(described)}


async def made_by_the_caller(workspace_id: int, project_id: int, items: list[Item]) -> list[Item]:
    """The items the caller made. Mammoth names a dataset's maker, not a file's, so files stay.

    Mammoth records the maker by name, so an item whose maker cannot be read
    is kept: one more dataset to ask about beats one the user never hears of.
    """
    async with build_client(workspace_id, project_id) as client:
        try:
            me = await request_api(
                client, "GET", ApiPaths.SELF, query={UploadFields.FIELDS: UploadFields.NAMES}
            )
        except ToolError:
            return items
        makers = [await _maker_of(client, workspace_id, project_id, item) for item in items]
    mine = full_name(me)
    return [item for item, maker in zip(items, makers, strict=True) if maker in (None, mine)]


def full_name(user: dict[str, JsonValue]) -> str:
    """A user's name as Mammoth writes it in `created_by`: the first name, then the last if any."""
    first, last = user.get(UploadFields.FIRST_NAME), user.get(UploadFields.LAST_NAME)
    return f"{first} {last}" if last else str(first)


async def _maker_of(
    client: MammothClient, workspace_id: int, project_id: int, item: Item
) -> JsonValue:
    """Who made a dataset, by name; None for a file, or when Mammoth does not say."""
    if item["resource_type"] != ResourceTypes.DATASET:
        return None
    try:
        read = await read_sdk_errors(
            client.datasets.get(
                int(str(item["object_id"])),
                workspace_id=workspace_id,
                project_id=project_id,
                fields=UploadFields.CREATED_BY,
            )
        )
    except ToolError:
        return None
    dataset = read.get(ListFields.DATASET)
    return dataset.get(UploadFields.CREATED_BY) if isinstance(dataset, dict) else None


def is_ready_dataset(item: Item) -> bool:
    """A dataset Mammoth finished reading, which has its view."""
    return (
        item["resource_type"] == ResourceTypes.DATASET
        and item[UploadFields.STATUS] in (FINISHED[ResourceTypes.DATASET])
    )


async def read_first_view(workspace_id: int, project_id: int, dataset_id: int) -> JsonValue:
    """The dataset's first view: the one Mammoth made with it.

    An upload makes a dataset with one view. Should there be more, the oldest
    is the one it came with, and the lowest id is the oldest.
    """
    async with build_client(workspace_id, project_id) as client:
        listed = await read_sdk_errors(
            client.browse.dataviews(
                dataset_id,
                project_id=project_id,
                workspace_id=workspace_id,
                fields=ApiFields.MINIMAL,
            )
        )
    ids = [view["id"] for view in listed.get("dataviews") or [] if isinstance(view, dict)]
    return min(ids, default=None)


async def list_newest(
    workspace_id: int, project_id: int, folder_resource_id: int | None = None
) -> list[Item]:
    """List the project's newest files and datasets, with what each waits on.

    Mammoth lists only what sits in the project itself unless asked for one
    folder, so an upload into a folder is looked for in that folder.
    """
    in_folder: dict[str, str | int] = (
        {}
        if folder_resource_id is None
        else {"parent_type": ResourceTypes.FOLDER, "parent_id": folder_resource_id}
    )
    async with build_client(workspace_id, project_id) as client:
        listed = await request_api(
            client,
            "GET",
            ApiPaths.RESOURCES.format(workspace_id=workspace_id, project_id=project_id),
            query={
                "type": f"{ResourceTypes.FILE},{ResourceTypes.DATASET}",
                "sort": "created_at:desc",
                "limit": NEWEST_ITEMS,
                "fields": "full",
                **in_folder,
            },
        )
    resources = listed.get("resources")
    if not isinstance(resources, list):
        return []
    return [item for item in resources if isinstance(item, dict)]


def find_made_since(listed: list[Item], since: datetime) -> list[Item]:
    """Keep the items the upload made: those created once it was sent."""
    return [item for item in listed if read_time(item["created_at"]) >= since]


def read_time(stamp: JsonValue) -> datetime:
    """Read a timestamp as UTC. Mammoth writes a naive UTC time with a `Z`."""
    read = datetime.fromisoformat(str(stamp).removesuffix("Z"))
    return read if read.tzinfo else read.replace(tzinfo=UTC)


def summarize(items: list[Item], ticket: Record) -> dict[str, JsonValue]:
    """What the upload made, and whether it is over."""
    return {
        UploadFields.STATUS: upload_status(items),
        UploadFields.FILES: [describe(item, ticket) for item in items],
    }


def upload_status(items: list[Item]) -> str:
    """`processing` while any item is still being read, else `done`."""
    return UploadFields.PROCESSING if any(is_busy(item) for item in items) else UploadFields.DONE


def is_busy(item: Item) -> bool:
    """Still being read, and so not waiting on anybody yet."""
    return item[UploadFields.STATUS] in BUSY.get(str(item["resource_type"]), set()) or is_replaying(
        read_properties(item)
    )


def is_replaying(properties: Item) -> bool:
    """True for a batch about to be read the way its dataset was read before.

    Mammoth gives it the same status as a file whose rows do not fit, and tells
    the two apart by a marker of its own — `BatchManager.datasource_needs_review`
    in `api.ds.batch` is where that rule lives. A replay needs nobody: asking
    the user about it interrupts them over a file that was finishing anyway.
    """
    unread = properties.get(InterpretationFields.ADDITIONAL_INFO)
    if not isinstance(unread, dict):
        return False
    return bool(unread.get(InterpretationFields.REPLAYING)) and not unread.get(
        InterpretationFields.INTERPRETATION
    )


def read_properties(item: Item) -> Item:
    """What the core list holds about an item, which it may hold nothing of."""
    properties = item.get("object_properties")
    return properties if isinstance(properties, dict) else {}


def describe(item: Item, ticket: Record) -> Item:
    """One item, and — when it waits on the user — what to do about it."""
    is_file = item["resource_type"] == ResourceTypes.FILE
    id_field = UploadReportFields.FILE_ID if is_file else UploadReportFields.DATASET_ID
    described: Item = {
        UploadReportFields.KIND: "file" if is_file else "dataset",
        id_field: item["object_id"],
        UploadReportFields.NAME: item["name"],
        UploadFields.STATUS: item["status"],
    }
    needs = describe_wait(item, read_properties(item), ticket)
    if needs:
        described[UploadReportFields.NEEDS] = needs
    return described


def describe_wait(item: Item, properties: Item, ticket: Record) -> Item:
    """What stands between this item and data the user can work with.

    Either Mammoth named what it waits on, or the item stopped somewhere it
    cannot leave by itself. The second is reported too: an item the report says
    nothing about reads as one that worked, and the user finds out later that
    half their upload is missing.
    """
    if is_replaying(properties):
        return {}
    action = properties.get(UploadReportFields.USER_ACTION_REQUIRED)
    if isinstance(action, dict):
        return describe_action(action, properties, ticket)
    if has_stopped(item):
        return describe_stop(item, ticket)
    return {}


def has_stopped(item: Item) -> bool:
    """True when an item is neither still being read nor finished."""
    kind = str(item["resource_type"])
    # Still coming or already arrived: either way nobody has to do anything.
    under_way = BUSY.get(kind, set()) | FINISHED.get(kind, set())
    return item[UploadFields.STATUS] not in under_way


def describe_stop(item: Item, ticket: Record) -> Item:
    """An item that went no further, and what — if anything — is left to try."""
    status = str(item[UploadFields.STATUS])
    return {
        UploadReportFields.ACTION: status,
        UploadReportFields.NEXT_STEP: f"{NOTHING_TO_DO.get(status, STOPPED)} {CARRY_ON}",
        UploadReportFields.MAMMOTH_URL: project_url(ticket),
    }


def describe_action(action: Item, properties: Item, ticket: Record) -> Item:
    """What the item waits on, what to do, and what the user has to be told."""
    kind = str(action.get(UserActions.TYPE))
    unread = read_interpretation(properties)
    needs: Item = {
        UploadReportFields.ACTION: kind,
        UploadReportFields.NEXT_STEP: f"{find_next_step(kind, unread)} {CARRY_ON}",
        UploadReportFields.MAMMOTH_URL: project_url(ticket),
        **unread,
    }
    sheets = action.get(UserActions.SHEET_INFO)
    if sheets:
        needs[UploadReportFields.SHEETS] = sheets
    return needs


def project_url(ticket: Record) -> str:
    """Where the user looks at this upload in the web app."""
    return MAMMOTH_PROJECT_URL.format(
        workspace_id=ticket[UploadFields.WORKSPACE_ID],
        project_id=ticket[UploadFields.PROJECT_ID],
    )


def find_next_step(kind: str, unread: Item) -> str:
    """What the model does about this action.

    `unstructured_rows` is two problems under one name. With an interpretation,
    Mammoth could not decide how to read the file and is waiting to be told —
    which `interpret_file` does. Without one, it read the file and some rows
    did not fit it, which `review_unreadable_rows` shows and discards.
    """
    if kind == UserActions.UNSTRUCTURED_ROWS:
        return READ_IT_DIFFERENTLY if unread else UNREADABLE_ROWS
    return NEXT_STEP.get(kind, IN_MAMMOTH)


def read_interpretation(properties: Item) -> Item:
    """What Mammoth could not decide about a file's layout, if that is the wait.

    Its sample rows are left behind: the model shows the user the rows an
    instruction actually makes, which `interpret_file` answers with.
    """
    info = properties.get(InterpretationFields.ADDITIONAL_INFO)
    unread = info.get(InterpretationFields.INTERPRETATION) if isinstance(info, dict) else None
    if not isinstance(unread, dict):
        return {}
    return {
        UploadReportFields.SUMMARY: unread.get(InterpretationFields.SUMMARY),
        UploadReportFields.SUGGESTIONS: unread.get(InterpretationFields.SUGGESTIONS),
    }
