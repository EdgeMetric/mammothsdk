"""Names, limits and field names the MCP server uses."""

from .config import APP_URL, DASHBOARD_DOMAIN

MCP_SERVER_NAME = "Mammoth Analytics"
OPENAI_CHALLENGE_PATH = "/.well-known/openai-apps-challenge"
# The name, title and description the registry entry (`server.json`) and the
# server card both carry; a test holds `server.json` to these.
REGISTRY_NAME = "io.mammoth/mcp"
REGISTRY_DESCRIPTION = (
    "Mammoth is the data engine for agents: store, transform and query data with SQL."
)
MCP_INSTRUCTIONS = (
    "Mammoth Analytics lets you explore, clean, transform and export data, and "
    "automate that work as workflows: find a ready-made one with "
    "`find_workflow_template` or describe one to `draft_workflow`, then "
    "`build_workflow`, `run_workflow` and `set_workflow_trigger` to run it on a "
    "clock, after another workflow, or by link; change one as on its canvas with "
    "`propose_workflow_changes` and `save_workflow`. "
    "Data is organised as workspace > project > dataset > view; a view is a "
    "pipeline of transformation tasks over a dataset. Every tool acts as the "
    "signed-in user, with that user's permissions. "
    "Mammoth works out the numbers: answer with `aggregate_data`, or with the "
    "`values` `get_dashboard` reports, and never by adding up rows yourself. "
    "When a result carries `mammoth_url` or `share_url`, give the user that link. "
    "`whoami` says who you act as and what the connection may do, `usage_get` how many of "
    "the month's results are used, `load_sample` gives a project data to try things on, "
    "`query_sql` runs read-only SQL over a project's views when it is offered, and "
    "`download_view` makes a Parquet or CSV file of a view. A tool that deletes answers "
    "its first call with `goes_with_them` and deletes nothing: show it to the user, ask, "
    "and call again with `confirmed` true only when they agree."
)

# The same upload, drawn in the chat by a client that speaks MCP Apps. The host
# lets the page's frame fetch only from the origins its resource names.
UPLOAD_APP_URI = "ui://mammoth/upload.html"
CONNECT_APP_URI = "ui://mammoth/connect.html"
DATASET_APP_URI = "ui://mammoth/dataset.html"
# Where the user settles, in the web app, what an upload waits on and no tool can.
MAMMOTH_PROJECT_URL = f"{APP_URL}/#/workspaces/{{workspace_id}}/projects/{{project_id}}"
# The pages a view and a dataset open on, as the web app routes them.
MAMMOTH_VIEW_URL = f"{MAMMOTH_PROJECT_URL}/views/{{view_id}}"
MAMMOTH_DATASET_URL = f"{MAMMOTH_PROJECT_URL}/datasets/{{dataset_id}}"
# The project's data page, where the web app opens "Add data" when a link asks.
MAMMOTH_DATA_URL = f"{MAMMOTH_PROJECT_URL}/data/datasets"
# A dashboard's two links, built as the share emails build them
# (`api.email.transactional`). The one to give the user is the viewer link: it
# opens the published board, on the host that serves it. The editor link is the
# owner's, and the viewer host bounces it back to the viewer. Each pair has a
# route per engine, and a board drawn on the other engine's route is blank.
DASHBOARD_VIEWER_URL = f"{DASHBOARD_DOMAIN}/#/{{route}}/{{url}}"
DASHBOARD_EDITOR_URL = f"{APP_URL}/#/workspaces/{{workspace_id}}/{{route}}/{{id}}"
# The engine the current dashboards are drawn on, as the API names it.
ENGINE_V3 = "v3"
VIEWER_ROUTE = {ENGINE_V3: "dashboard-v3"}
EDITOR_ROUTE = {ENGINE_V3: "publish"}
OLDER_ENGINE_ROUTE = "dashboard"
# How long an upload link is good for: long enough to leave the conversation,
# find the file and come back, and no longer.
UPLOAD_SECONDS = 30 * 60
# How long `check_upload` holds the call while the user is still picking their
# file. Answering at once ends the model's turn, and a turn that has ended
# needs the user to start another one just to say the file is in. It spends
# from `TOOL_CALL_SECONDS`, and is short enough to leave room for the job wait
# that follows.
UPLOAD_WAIT_SECONDS = 20.0
UPLOAD_POLL_SECONDS = 1.0
# How long the model keeps calling `check_upload` from `request_upload`, as long
# as `connect_source` watches for a connection. The link itself lasts longer.
UPLOAD_WATCH_SECONDS = 5 * 60
# How long an upload into an existing dataset waits for its rows to land: the
# upload's job ends when the staging dataset is made, and the rows reach the
# target after that, while it reads "processing".
APPEND_WAIT_SECONDS = 20.0
# Left of a call after an append's waits: without the report's batch ids, `undo` refuses.
APPEND_REPORT_SECONDS = 2.0
APPEND_POLL_SECONDS = 1.0
# The mode each batch was added under is kept this long, per batch. A batch
# whose record has gone is refused by `undo`, never guessed at.
BATCH_MODE_KIND = "batchmode"
BATCH_MODE_SECONDS = 90 * 24 * 60 * 60
# Connecting a source takes the user two or three minutes in Mammoth, so the
# watch for the new connection runs for five. One tool call cannot hold that
# long: Claude gives up on a call well inside a minute (a 40-second hold was cut
# off), so each call holds 20 seconds, looking every ten, and the model or the
# card calls again until the watch ends.
CONNECT_WATCH_SECONDS = 5 * 60
CONNECT_WAIT_SECONDS = 20.0
CONNECT_POLL_SECONDS = 10.0
# Listing tools page by default, so one call cannot fill the model's context.
LIST_LIMIT_DEFAULT = 50
# The most the API's list routes return in one page; it refuses a larger `limit`.
LIST_LIMIT_MAX = 100
# How many views' delete impact `delete_views` reads at once.
IMPACT_READS_AT_ONCE = 8

# Rows one `get_data` call returns. A model reads a sample to decide what to do
# next; it does not read the table. The cap is the API's page limit.
DATA_LIMIT_DEFAULT = 50
DATA_LIMIT_MAX = 400
# Groups one `aggregate_data` call returns. A total or a ranking needs a few;
# a model that wants every group of a big column should narrow it instead.
GROUPS_LIMIT_DEFAULT = 100
GROUPS_LIMIT_MAX = 1000
# A chart's rows a dashboard read reports; `row_count` says how many there are.
CHART_ROWS_SHOWN = 10
# Descriptors one descriptor-data call evaluates, as the route caps them. A
# board's cards and charts past the cap report no number rather than fail.
DESCRIPTORS_PER_READ = 200

# Async API routes answer with a job, so a tool polls until the job finishes.
# A tool call has to return inside the client's own request timeout.
JOB_POLL_SECONDS = 0.2
# A wait between checks doubles from `JOB_POLL_SECONDS` up to this: a short job is
# seen at once, and a long build is not checked several times a second.
JOB_POLL_MAX_SECONDS = 2.0
# Most jobs finish well inside this (95% of a live run of every tool). One that
# does not comes back as a `job_id` for `get_job`, which waits this long again,
# so polling paces itself: the model has no way to sleep between calls.
JOB_TIMEOUT_SECONDS = 10.0
# A new export runs after the job that adds it: how often to look at it until it has.
EXPORT_POLL_SECONDS = 1.0
# How long one tool call may wait in all, over every job it waits on. CloudFront
# cuts a response off after `OriginReadTimeout` (30s on mcp.mammoth.io) of
# silence, and the client then reports the server as down, so the answer must
# come before then.
TOOL_CALL_SECONDS = 25.0
# The most a tool call may take at all. The waits above stop themselves, but one
# request to Mammoth can run for `ROUTE_TIMEOUT_SECONDS`, and CloudFront would cut
# it off first. Past this the call answers that its outcome is unknown.
CALL_HARD_STOP_SECONDS = 28.0
# How long to wait on an AI dashboard build before answering "still building".
# No longer than the rest: a build outlasts any wait worth making, and a client
# that gives up first never sees the answer at all — so the model is told
# nothing, assumes nothing was built, and starts a second, paid-for build.
BUILD_WAIT_SECONDS = 10.0

# How long one API route may take before a tool gives up on it. A route that
# never answers would hold this worker until gunicorn kills it, which drops every
# other caller's connection too.
ROUTE_TIMEOUT_SECONDS = 90.0


# Rows a step preview runs on. A preview is for checking a step's shape, not
# for reading the table.
PREVIEW_ROWS_DEFAULT = 10
PREVIEW_ROWS_MAX = 100

# How many times to read set-aside lines while discarding them. One read returns
# the first 100, so this covers 5,000 lines and still ends.
DISCARD_READS = 50

# The multipart field the API's upload route reads the file from.
UPLOAD_FIELD = "data"
# What a model can hand over as text and Mammoth can read. Anything else has to
# go through the web app, because a tool argument carries no binary.
UPLOAD_MEDIA_TYPES = {
    ".csv": "text/csv",
    ".tsv": "text/tab-separated-values",
    ".json": "application/json",
    ".txt": "text/plain",
}


class UploadFields:
    """The upload handoff: its record, its link, and what `check_upload` reports."""

    # Who made a dataset, by name, and the caller's name as `/self` reports it.
    CREATED_BY = "created_by"
    FIELDS = "fields"
    FIRST_NAME = "first_name"
    LAST_NAME = "last_name"
    NAMES = "first_name,last_name"
    # The kind the ticket is stored under, and the query the page is opened with.
    TICKET = "upload"
    UPLOAD_ID = "upload_id"
    UPLOAD_URL = "upload_url"
    # What the record holds while the user is away.
    WORKSPACE_ID = "workspace_id"
    PROJECT_ID = "project_id"
    CALLER = "caller"
    JOB_ID = "job_id"
    # What the upload job returns: one job per file, under this key.
    JOB_IDS = "job_ids"
    # A file whose job failed: the job, the file, and why.
    FAILED = "failed"
    FILE_OBJECT_ID = "file_object_id"
    ERROR = "error"
    FOLDER_RESOURCE_ID = "folder_resource_id"
    NEXT_STEP = "next_step"
    FILE_NAMES = "file_names"
    # When the link was made: `check_upload` is polled from then.
    STARTED = "started"
    # When the files were sent: what the upload made is what was created since.
    UPLOADED_AT = "uploaded_at"
    # Where the upload has got to. `waiting` until the user picks a file,
    # `processing` while Mammoth reads it, then `done`.
    STATUS = "status"
    WAITING = "waiting"
    PROCESSING = "processing"
    DONE = "done"
    FILES = "files"
    REJECTED = "rejected"
    # Where the upload job lists the files Mammoth refused.
    ERRORS = "errors"
    # The dataset an upload adds to, how to (the tool's `mode`), and what was
    # read of it just before the files were sent.
    APPEND_TO = "append_to_dataset_id"
    APPEND = "append"
    MODE = "mode"


class ModelWatchFields:
    """The note that says whether the model is waiting on a widget's work too."""

    KIND = "model_watch"
    POLLED_AT = "polled_at"
    # What the widget is told, in `MODEL`, and passes `FROM_WIDGET` to hear.
    MODEL = "model"
    FROM_WIDGET = "from_widget"
    TOLD = "told"
    WATCHING = "watching"
    GONE = "gone"
    # The longest a model may take between two polls and still count as polling:
    # a held call, then the time it takes to answer and call again.
    GAP_SECONDS = 45.0


class AppendFields:
    """Adding a file to an existing dataset: the API's names and what is reported."""

    # The query parameter the upload route takes the target dataset in.
    TARGET_QUERY = "append_to_ds_id"
    # The route's batch list, and what a batch is told apart by.
    BATCHES = "batches"
    BATCH_FIELDS = ("id", "name", "status", "created_at", "created_by", "source")
    PREVIOUS_MODE = "previous_mode"
    ROWS_BEFORE = "rows_before"
    # What an upload into a dataset, and `get_dataset`, report.
    APPENDED_TO = "appended_to"
    UPDATE_METHOD = "update_method"
    ROWS_AFTER = "rows_after"
    ROWS_ADDED = "rows_added"
    BATCH_ID = "batch_id"
    BATCH_IDS = "batch_ids"
    UNMATCHED_BATCH_IDS = "unmatched_batch_ids"
    APPEND_PENDING = "append_pending"
    APPEND_FAILED = "append_failed"
    STATUS = "status"
    REASON = "reason"
    READ_ERROR = "read_error"
    NEXT_STEP = "next_step"
    NOTES = "notes"
    REMOVED = "removed"
    REMOVABLE = "removable"
    MODE = "mode"
    ERROR = "error"
    BATCHES_ERROR = "batches_error"


class UploadReportFields:
    """One file or dataset in what `check_upload` reports, and what it waits on."""

    KIND = "kind"
    FILE_ID = "file_id"
    DATASET_ID = "dataset_id"
    # The view a finished dataset is read through: a dashboard, a read or a
    # transformation takes the view, not the dataset.
    VIEW_ID = "view_id"
    NAME = "name"
    NEEDS = "needs"
    ACTION = "action"
    NEXT_STEP = "next_step"
    MAMMOTH_URL = "mammoth_url"
    SHEETS = "sheets"
    # What Mammoth could not decide about a file's layout, and the ways of
    # answering it that Mammoth itself suggests.
    SUMMARY = "summary"
    SUGGESTIONS = "suggested_instructions"
    # The core-list property Mammoth keeps what an item waits on in.
    USER_ACTION_REQUIRED = "user_action_required"


class InterpretationFields:
    """Telling Mammoth how to read a file it found more than one way to read.

    The dataset carries what it could not decide under its own
    `interpretation`, which the resources API reports with everything else it
    holds. The preview route turns a plain-English instruction into rows, and
    the confirm route reads the whole file that way.
    """

    # Where the dataset keeps it, as the resources API nests it.
    ADDITIONAL_INFO = "additional_info"
    INTERPRETATION = "interpretation"
    # Set on a batch that is about to be read the way its dataset was read
    # before. It carries the same status as a file nobody can read, and this
    # is what tells the two apart.
    REPLAYING = "recipe_replay_pending"
    SUMMARY = "interpretation_summary"
    SUGGESTIONS = "instruction_suggestions"
    # The rows the web app's modal draws its own preview from. A model reads
    # the rows an instruction makes instead, so it never asks for these.
    SAMPLE_ROWS = "sample_rows"
    # What the two routes take, and what the preview answers with.
    INSTRUCTION = "user_instruction"
    STRUCTURE_MAP = "structure_map"
    ROWS = "preview_rows"
    TOTAL_ROWS = "total_row_count"
    APPLIED = "applied"
    # How a refusal arrives: the plan is replaced by the verdict, and the
    # answer is otherwise an ordinary empty preview. A first reading is judged
    # on whether the instruction reshapes the file at all; a batch added to an
    # existing dataset, on whether it still fits that dataset's columns.
    IN_SCOPE = "is_in_scope"
    COMPATIBLE = "schema_compatible"
    REFUSED = "out_of_scope_reason"
    # What says "read the whole file the way you just previewed it". The route
    # never trusts a map sent back to it — `transform_sql` would be arbitrary
    # SQL — so it re-reads the one the preview saved, and only this field's
    # presence chooses that over deriving a fresh one.
    REUSE_THE_PREVIEW: dict[str, str] = {}


class UnstructuredFields:
    """The lines of a file that did not fit the dataset Mammoth built from it.

    A file whose rows are ragged is read as far as it can be, and the lines
    that did not fit are set aside. The dataset then holds data and still
    waits, because nobody has said what to do about them.
    """

    ROWS = "unstructured_rows"
    ROW_COUNT = "row_count"
    LINE = "line"
    LINE_NUMBER = "line_num"
    REASON = "reason"
    BATCH_ID = "batch_id"
    DELETED = "rows_deleted"
    DISCARDED = "discarded"


class FilePatchFields:
    """The body `PATCH /files/{id}` accepts: which sheets of a workbook to bring
    in, and the password that opens a locked one."""

    PATCH = "patch"
    OP = "op"
    REPLACE = "replace"
    PATH = "path"
    EXTRACT_SHEETS = "extract_sheets"
    PASSWORD = "password"
    VALUE = "value"
    SHEETS = "sheets"


class FileSettingsFields:
    """How Mammoth read a dataset's file, as its `file_settings` route has it.

    Re-reading the file with a date format sends back the settings it was read
    with, so nothing else changes. That includes the choices already made about
    single columns: the route takes the whole set every time, so one left out
    is one undone.
    """

    INFO = "info"
    DATE_FORMAT = "date_format"
    # A format for one named column, which beats the whole file's. A file put
    # together from two systems can hold a column of each.
    DATE_FORMATS = "date_formats"
    PROJECT_DEFAULT = "set_project_level_date_format"
    # The date columns the user may set, which is the ambiguous ones and the
    # ones already set by hand.
    DATE_COLUMNS = "editable_date_columns"
    AMBIGUOUS_COLUMNS = "date_columns"
    APPLIED = "applied"
    DELIMITER = "delimiter"
    HAS_HEADER = "has_header"
    SKIP_COUNT = "initial_skip_count"
    QUOTE_CHAR = "quotechar"
    KEPT = (DELIMITER, HAS_HEADER, SKIP_COUNT, QUOTE_CHAR)
    SETTINGS = "settings"
    # The settings as `set_file_settings` takes them, by the route's names.
    SHOWN = {
        "delimiter": DELIMITER,
        "has_header": HAS_HEADER,
        "skip_rows": SKIP_COUNT,
        "quote_char": QUOTE_CHAR,
        "date_format": DATE_FORMAT,
    }


class ApiPaths:
    """The routes a tool calls that the SDK has no method for yet."""

    WORKSPACES = "/workspaces"
    FILES = "/workspaces/{workspace_id}/projects/{project_id}/files"
    FILE = FILES + "/{file_id}"
    FILE_SETTINGS = (
        "/workspaces/{workspace_id}/projects/{project_id}/datasets/{dataset_id}/file_settings"
    )
    RESOURCES = "/workspaces/{workspace_id}/projects/{project_id}/resources"
    BROWSE = "/workspaces/{workspace_id}/browse"
    # The SDK's list sends no paging or filter, and the route pages by ten.
    CONNECTORS = "/workspaces/{workspace_id}/connectors"
    # One connection, with the connector key base64-encoded as the route reads it.
    CONNECTION = (
        "/workspaces/{workspace_id}/projects/{project_id}"
        "/connectors/{connector}/connections/{connection_key}"
    )
    SELF = "/self"


class ResourceTypes:
    """The kinds of item a project lists that an upload makes."""

    FILE = "file_object"
    DATASET = "datasource"
    # A folder is a label to the resources route: what it holds lists under it.
    FOLDER = "label"


class FileStatus:
    """The states an uploaded file moves through."""

    PROCESSING = "processing"
    EXTRACTING = "extracting"
    PROCESSED = "processed"
    EXTRACTED = "extracted"
    ERROR = "error"
    ACTION_NEEDED = "action_needed"


class UnlockedFileFields:
    """What `unlock_file` reports about the file."""

    FILE_ID = "file_id"
    STATUS = "status"


class DatasetStatus:
    """The states a dataset moves through while Mammoth reads its file."""

    UNPROCESSED = "unprocessed"
    PROCESSING = "processing"
    DUPLICATING = "duplicating"
    APPENDING = "appending"
    MERGING = "merging"
    READY = "ready"
    PROCESSED = "processed"
    EMPTY = "empty"
    ACTION_NEEDED = "need_action"
    HAS_UNSTRUCTURED_DATA = "has_unstructured_data"


class UserActions:
    """What Mammoth says a file or dataset waits on the user for."""

    TYPE = "type"
    SHEET_INFO = "sheet_info"
    SHEET_SELECTION_REQUIRED = "sheet_selection_required"
    AMBIGUOUS_DATE_FORMAT = "ambiguous_date_format"
    PASSWORD_REQUIRED = "password_required"
    UNSTRUCTURED_ROWS = "unstructured_rows"


class ErrorFields:
    """Where an API error body, or a failed job, puts its reason."""

    NAME = "name"
    MESSAGE = "message"
    # A failed SQL job says why here, not under `message`.
    REASON = "reason"
    ERROR_CODE = "error_code"
    # Set on a refusal that left a dataset in the update method this upload gave it.
    UPDATE_METHOD_KEPT = "update_method_kept"


class ListFields:
    """Keys the API's list answers put their rows under, and a row's own fields."""

    WORKSPACES = "workspaces"
    PROJECTS = "projects"
    DATASETS = "datasets"
    DATASET = "dataset"
    VIEWS = "dataviews"
    VIEW_ID = "dataview_id"
    ID = "id"
    NAME = "name"
    # The page in Mammoth where the user opens it, as upload results name it too.
    MAMMOTH_URL = "mammoth_url"


class BrowseFields:
    """The browse route's query parameters and the key its rows come under.

    Browse is the one route that answers for a named resource id, which is how
    a pinned connection reads its own project without paging for it.
    """

    RESOURCES = "resources"
    TYPE = "browse_type"
    PROJECT = "project"
    IDS = "ids"
    LEVEL = "level"
    # Level 1 is the resources themselves, with none of their children.
    ITSELF = 1


class JobFields:
    """The job an async API route returns, and the statuses it moves through."""

    JOB = "job"
    JOB_ID = "job_id"
    ID = "id"
    STATUS = "status"
    RESPONSE = "response"
    # The API route that started the job, which says what it is a job of.
    PATH = "path"
    PROCESSING = "processing"
    SUCCESS = "success"
    # What a tool that answers before its job finished tells the model to do.
    NOTE = "note"
    # What `get_job` reports of a finished job.
    RESULT = "result"


class ViewFields:
    """What `create_view` and `delete_views` report. The SDK names the fields it sends itself."""

    VIEW_ID = "view_id"
    ERROR = "error"
    DELETED = "deleted"
    FAILED = "failed"
    STILL_GOING = "still_going"
    NOT_STARTED = "not_started"
    NEXT_STEP = "next_step"
    HAS_ERROR = "has_error"
    COPY_FAILED = (
        "The view was created, but a step copied into it failed to run. Call"
        " get_pipeline on the new view to see which, and tell the user."
    )
    GOES_WITH = "goes_with_them"
    TRASHED_DATASET = "trashed_dataset"
    DATASET = "dataset"
    VIEWS = "views"
    # What deleting a view takes with it, as Mammoth's impact route lists it,
    # and what of each item tells the user what it is.
    IMPACT_SCOPE = "view"
    IMPACT_KINDS = ("exports", "dashboards", "views", "automations")
    IMPACT_ITEM_FIELDS = ("id", "name", "handler_type", "destination", "project_id")


class RenameFields:
    """What `create_project` and `rename` take and report."""

    PROJECT = "project"
    DATASET = "dataset"
    PROJECT_ID = "project_id"
    DATASET_ID = "dataset_id"
    VIEW_ID = "view_id"
    RENAMED = "renamed"


class DeletedFileFields:
    """What `delete_file` reports, and where Mammoth names the dataset a file made."""

    DELETED_FILE = "deleted_file"
    DATASET_KEPT = "dataset_kept"
    NEXT_STEP = "next_step"
    FILE = "file"
    ADDITIONAL_INFO = "additional_info"
    FINAL_DATASET_ID = "final_ds_id"


class FolderFields:
    """A project's folders, as the API lists them and this server reports them."""

    FOLDERS = "folders"
    FOLDER = "folder"
    ID = "id"
    RESOURCE_ID = "resource_id"
    NAME = "name"
    PARENT_ID = "parent_id"
    FOLDER_ID = "folder_id"
    FOLDER_RESOURCE_ID = "folder_resource_id"


class TrashFields:
    """The trash of a project, as its route lists it and this server reports it."""

    ITEMS = "items"
    TYPE = "type"
    # A dataset that is not in the trash, sent only so the web app can group
    # its trashed views under it. Nothing to restore.
    IS_ACTIVE_PARENT = "is_active_parent"
    # What a model needs of a trashed item to restore it and tell the user.
    ITEM_FIELDS = ("id", "type", "name", "dataset_id", "trashed_at", "days_until_purge")
    RETENTION_DAYS = "retention_days"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    LISTED = 50


class VersionFields:
    """A view's pipeline versions, as the versions route lists them."""

    VERSIONS = "versions"
    # Newest first, as the route writes a sort.
    NEWEST_FIRST = "(id:desc)"
    LISTED = 10
    ITEM_FIELDS = ("id", "name", "modification_type", "created_at", "change_summary")
    NEXT_STEP = "next_step"
    # A view's run after a version is put back: still going, or failed.
    EXECUTION_STATE = "execution_state"
    RUNNING_STATES = ("waiting_for_lock", "submitted", "running", "exports_running")
    RUNTIME_ERROR = "runtime_error"


class TaskFields:
    """A pipeline change, and the pipeline run it may start.

    The add-task route answers with the change itself when it rejects it up
    front, and otherwise with a job whose result is the change. A change that
    started a run is still processing and names the run's job in `future_id`.
    """

    STATUS = "status"
    DONE = "done"
    PROCESSING = "processing"
    HAS_ERROR = "has_error"
    ERROR_INFO = "error_info"
    RUN_ID = "future_id"
    TASK_RESULTS = "taskwise_execution_result"
    ERROR_DETAILS = "error_details"
    # The view a task param is for, as the task routes name it.
    DATAVIEW_ID = "DATAVIEW_ID"


class ColumnFields:
    """One column of a view or of a file, as the API lists it."""

    DISPLAY_NAME = "display_name"
    INTERNAL_NAME = "internal_name"
    TYPE = "type"
    FORMAT = "format"
    DATE_FORMAT_TYPE = "date_format_type"


class SqlGenerationFields:
    """What the SQL generation job answers with, under `response`."""

    RESPONSE = "response"
    STATUS_CODE = "status_code"
    DETAIL = "detail"
    RESULT = "result"
    SUCCESS = "SQ01"


class AutomationFields:
    """The body `POST automations` accepts, and the patches that change one."""

    ID = "id"
    NAME = "name"
    DESCRIPTION = "description"
    TASKS = "tasks"
    TASK_TYPE = "task_type"
    # What `get_schema` answers for an automation: one task type, and every condition.
    TASK = "task"
    CONDITIONS = "conditions"
    AUTOMATIONS = "automations"
    # The status patch names the ACTION, not the status it leaves behind:
    # "suspend" sets the status "suspended".
    SUSPEND = "suspend"
    RESTORE = "restore"
    AUTOMATION = "automation"


class DashboardFields:
    """The bodies the dashboard routes accept, and what a dashboard reports."""

    ID = "id"
    DASHBOARDS = "dashboards"
    TRASHED = "trashed"
    NEXT_STEP = "next_step"
    IN_THE_TRASH = (
        'The dashboard is in the trash. To bring it back, call undo with what="trash";'
        " list_trash shows it, with how long the trash keeps it."
    )
    TITLE = "title"
    TAGS = "tags"
    BOARD = "dashboard"
    MAMMOTH = "mammoth"
    MESSAGE = "message"
    URL = "url"
    STATUS = "status"
    READY = "ready"
    BUILDING = "building"
    ENGINE = "engine"
    # Whether a published version exists, as the route names it and as this
    # server reports it. The route's name reads as a past tense and is not one.
    WAS_PUBLISHED = "was_published"
    PUBLISHED = "published"
    # The two links a dashboard has: the one its audience opens, and the one
    # its owner builds it in.
    SHARE_URL = "share_url"
    EDITOR_URL = "editor_url"
    # What a finished AI build reports that a model can use. The rest is its
    # whole canvas and internal version numbers. `url` is the share link's last
    # segment on its own, so the links are built from it rather than reported.
    GENERATED = (ID, TITLE, MESSAGE, TAGS)
    # A dashboard built on the older engine answers with its whole rendered page
    # and the messages that built it. A model can act on neither, and together
    # they dwarf every other field.
    TOO_LARGE_TO_READ = frozenset({"html", "messages"})
    # What each card and chart shows, or why a read could not say.
    VALUES = "values"
    VALUES_UNAVAILABLE = "values_unavailable"
    # Which version the numbers are from: "published" or "draft".
    VALUES_FROM = "values_from"
    DRAFT = "draft"
    # What a finished AI edit reports that a model can use. The rest is the
    # whole canvas and its layout.
    CHANGED = "changed"
    EDITED = (MESSAGE, CHANGED)
    EDITING = "editing"
    NEXT_STEP = "next_step"
    # A board's embed, as `get_dashboard` and `edit_dashboard` report it.
    EMBED = "embed"
    # What of an AI edit did not land, from Mammoth's own check, and the
    # job a later call picks an unfinished edit up by.
    PARTIAL = "partial"
    NOT_DONE = "not_done"
    JOB_ID = "job_id"
    # What the edit's job reports of Mammoth's own check: each ask with its
    # status, "applied" for one that landed, and what it could not do.
    ASKS = "asks"
    ASK = "ask"
    ASK_STATUS = "status"
    APPLIED = "applied"
    COULD_NOT_DO = "could_not_do"


class EmbedFields:
    """A dashboard's embed settings, as this server reports them."""

    MODE = "mode"
    KEY_MODE = "key"
    SIGNED_MODE = "signed"
    PUBLISHED = "published"
    PUBLIC = "public"
    HAS_SIGNING_SECRET = "has_signing_secret"
    # The route's origins are the sites a user names.
    ANY_SITE = "any_site"
    ALLOWED_SITES = "allowed_sites"
    MOST_SITES = 20
    KEY = "key"
    EMBED_CODE = "embed_code"
    ROW_LEVEL_SECURITY = "row_level_security"
    NEXT_STEP = "next_step"
    # The web app's frame height when none is saved.
    HEIGHT = "height"
    DEFAULT_HEIGHT = 640
    # What a signed embed's host page puts in place of a token it signs per viewer.
    TOKEN_PLACEHOLDER = "TOKEN"


class ConnectorFields:
    """A connector as the connectors route lists it, and how a link opens one.

    The web app's data page reads `action` and `connector` from its link and
    opens "Add data" on that connector, as Mammoth's own agent links do.
    """

    CONNECTORS = "connectors"
    KEY = "name_key"
    NAME = "disp_name"
    AVAILABLE = "is_available"
    LISTED = "name_key,disp_name,is_available"
    # The route filters by `has_connections` only within the page it read,
    # so the connected ones are found here: every page of the catalogue is
    # read, at the route's largest page, with each connector's count.
    LISTED_CONNECTED = LISTED + ",connection_count"
    CONNECTION_COUNT = "connection_count"
    EVERY_CONNECTOR = 100
    # Pages read at most: far more connectors than Mammoth has.
    MOST_CONNECTORS = 2000
    FIELDS = "fields"
    LIMIT = "limit"
    OFFSET = "offset"
    PROJECT_ID = "project_id"
    ACTION = "action"
    ADD_CONNECTOR = "addConnector"
    CONNECTOR = "connector"
    # Tells the page the link came from an AI chat, so it says to go back there.
    FROM = "from"
    ASSISTANT = "assistant"
    # The watch `connect_source` starts and `find_new_connection` reads.
    WATCH = "connect_watch"
    WATCH_ID = "watch_id"
    WORKSPACE_ID = "workspace_id"
    PROJECT_ID_KEY = "project_id"
    KNOWN = "known"
    STARTED = "started"
    STATUS = "status"
    WAITING = "waiting"
    CONNECTED = "connected"
    GAVE_UP = "gave_up"
    # What `connect_source` reports.
    SHOWN_KEY = "key"
    SHOWN_NAME = "name"
    SINCE = "since"
    NEXT_STEP = "next_step"
    # The caller's own roles, as `/self` reports them. Only this project role
    # may connect a source: Mammoth checks the role on the project itself.
    USER_ROLES = "user_roles"
    PROJECTS = "projects"
    CONNECTS = "project_admin"


class ConnectionFields:
    """A connection the project already has, and the dataset made through one."""

    CONNECTIONS = "connections"
    # The SQL databases: their data is chosen with a query, which a model writes well.
    # "parquet" and "datalake" read a container's Parquet files the same way: a folder
    # is the schema, each file a table, and the query is SQL over the tables.
    DATABASES = frozenset({
        "postgres", "mysql", "mssql", "redshift", "snowflake", "databricks", "hana", "bigquery",
        "parquet", "datalake",
    })  # fmt: skip
    # A query that reads starts with one of these, is one statement, and has
    # none of the WRITES words outside its strings, comments and quoted names.
    # The check is a guard, not a parser: the connection's database account
    # still decides what a query may change.
    READING = ("select", "with")
    WRITES = frozenset({
        "insert", "update", "delete", "merge", "into", "drop", "create", "alter",
        "truncate", "grant", "revoke", "call", "exec", "execute",
    })  # fmt: skip
    # The quoting below cannot follow a backslash escape (Postgres E'' strings,
    # MySQL strings) or a dollar quote (Postgres and Snowflake $$ strings). A
    # query with either is refused before it is stripped.
    DOLLAR_QUOTE = r"\$\w*\$"
    # Databases read comments differently: Postgres nests /* */, MySQL needs a
    # space after --, runs /*! */ and ends a line at #, Snowflake ends one at
    # //. So a comment is not stripped, and one left outside a string is refused.
    COMMENTS = ("--", "/*", "#", "//")
    # Strings and quoted names, which may hold any word. A [name] is not
    # stripped: Postgres reads brackets as an array index. SQL Server reads
    # them as a name that may hold a quote, so there a bracket is refused.
    BRACKETED = "mssql"
    BRACKETS = ("[", "]")
    QUOTED = r"'(?:[^']|'')*'|\"[^\"]*\"|`[^`]*`"
    SAMPLE = "data_sample"
    SCHEMA = "dataschema"
    ROWS = "rows"
    NAME = "name"
    COLUMNS = "columns"
    ROWS_SHOWN = 20
    # Seconds the database has to answer a preview, inside one tool call.
    PREVIEW_SECONDS = 25.0
    # How `datasets.create` takes a dataset from a connection.
    CREATION_TYPE = "cloud"
    CONNECTOR_KEY = "connector_key"
    CONNECTION_KEY = "connection_key"
    QUERY_PROPERTIES = "query_properties"
    DS_NAME = "ds_name"
    TABLE_NAME = "table_name"
    QUERY = "query"
    PROFILE = "profile"
    JOB_ID = "job_id"
    # How `add_dataset_from_connection` takes its schedule, and how Mammoth does.
    # Mammoth refuses a dataset with no schedule; unless asked, it is one pull, now.
    SCHEDULE_PROPERTIES = "schedule_properties"
    RECURRENCE_INFO = "recurrence_info"
    SCHEDULE_TYPE = "schedule_type"
    FIRST_PULL_AT = "first_pull_at"
    ON_REFRESH_ACTION = "on_refresh_action"
    UNIQUE_SEQUENCE_COLUMN = "unique_sequence_column"
    C_NAME = "c_name"
    C_TYPE = "c_type"
    MOMENT = "moment"
    PERIOD = "period"
    NOW = "now"
    LATER = "later"
    INTERVAL = "interval"
    FREQUENCY = "frequency"
    START_AT = "start_at"
    UNTIL = "until"
    ONCE = "once"
    UNITS = {"hourly": "hour", "daily": "day", "weekly": "week", "monthly": "month"}
    REFRESH_WORDS = {"replace": "replacing the rows", "append": "adding the new rows"}
    COMBINE = "combine"
    # The names the tool takes them under, which the dataset form sends.
    REPEAT = "repeat"
    EVERY = "every"
    ON_REFRESH = "on_refresh"
    SCHEDULE = "schedule"
    SOURCE = "source"
    WORKSPACE_ID = "workspace_id"
    PROJECT_ID = "project_id"
    # A sample's column, as Mammoth names it.
    COLUMN_NAME = "c_name"
    # What a connection is asked for: its schemas (`profiles`), or the form the
    # web app draws for one schema, which lists that schema's tables.
    CONCERN = "concern"
    PROFILES = "profiles"
    DS_CONFIG_SPEC = "ds_config_spec"
    TABLES_AT = ("ux", "attributes", "tables", "items")
    VALUE = "value"
    IS_VALID = "is_valid"
    SCHEMAS = "schemas"
    SCHEMA_NAME = "schema"
    TABLES = "tables"
    # Long enough for Mammoth to refuse the dataset; the pull itself runs on.
    CHECK_SECONDS = 15.0


class BoardFields:
    """A current-engine board's canvas, and what its numbers are read from.

    The bake binds each KPI card (`<page>:kpi:<n>`) and each added chart
    (`<page>:add:<key>`) to descriptors in `meta.figures`, and records the
    filters each one counts under in `meta.receipts`. One descriptor-data call
    evaluates the descriptors: Mammoth's own numbers, not worked out here.
    """

    CANVAS = "canvas"
    META = "meta"
    FIGURES = "figures"
    RECEIPTS = "receipts"
    DESCRIPTORS = "descriptors"
    RESULTS = "results"
    PAGES = "pages"
    FIRST_PAGE = "p1"
    FOCUS = "focus"
    KPIS = "kpis"
    ADDED = "added"
    SERIES = "series"
    FILTERS = "filters"
    ORIGIN = "origin"
    PERIOD = "period"
    LABEL = "label"
    MONTH = "month"
    TITLE = "title"
    TERM = "term"
    FIELD = "field"
    OP = "op"
    ID = "id"
    # Figure kinds as the figure id names them, and as a read reports them.
    KINDS = {"kpi": "kpi", "add": "chart"}
    KPI = "kpi"
    SERIES_FILTERS = "series_filters"
    # What a figure's binding holds for the read itself, not for the caller.
    NOT_SHOWN = (DESCRIPTORS, SERIES_FILTERS)
    # What one evaluated descriptor reports.
    STATUS = "status"
    SUCCESS = "success"
    VALUE = "value"
    DATA = "data"
    ERROR = "error"
    ROWS = "rows"
    ROW_COUNT = "row_count"
    FIGURE = "figure"
    KIND = "kind"
    OPERATORS = {"eq": "=", "neq": "!=", "gt": ">", "gte": ">=", "lt": "<", "lte": "<="}


class AggregateFields:
    """What `aggregate_data` takes, and the result names the query route uses.

    The SDK names the n-th aggregation `agg_<n>` and the n-th group `group_<n>`
    in the rows it returns; a tool hands them on under the names asked for.
    """

    COLUMN = "column"
    FUNCTION = "function"
    AS_NAME = "as_name"
    TRUNCATE = "truncate"
    AGG = "agg_"
    GROUP = "group_"
    DATA = "data"
    NOTE = "note"
    DESCENDING = "DESC"
    ASCENDING = "ASC"
    # How a result reads when no name was given for it: "Sum of Revenue".
    NAMES = {
        "SUM": "Sum",
        "COUNT": "Count",
        "AVG": "Average",
        "MIN": "Min",
        "MAX": "Max",
        "STDDEV": "Standard deviation",
        "DISTINCT_COUNT": "Distinct count",
    }


class ApiFields:
    """the API's `fields` query parameter and its presets."""

    FIELDS = "fields"
    MINIMAL = "__min"
    STANDARD = "__standard"
    FULL = "__full"


# Whoever the token was issued to: Mammoth does not say, and nothing here asks.
TOKEN_CLIENT = "mammoth"


class TokenClaims:
    """What a caller's access token carries, so a tool call can act as them."""

    # The one workspace the caller's token belongs to.
    WORKSPACE_ID = "workspace_id"
    # The projects the user picked when they connected, sorted, or None when
    # they picked "All projects". Mammoth refuses the token on any other project.
    PROJECT_IDS = "project_ids"
    # The OAuth client that made the connection ("Claude"), or None.
    CLIENT = "client"
    # What names the connection and stays the same when its tokens are
    # refreshed, or None from a Mammoth that predates it.
    CONNECTION = "connection"


class PipelineFields:
    """A view's pipeline and the requests that change it."""

    PIPELINE = "pipeline"
    STEPS = "steps"
    TASKS = "tasks"
    DRAFT_MODE = "draft_mode"
    NOT_DRAFTING = "off"
    # Staged changes that have not run.
    DRAFT_DIRTY = "dirty"
    DRAFT_OPERATION = "draft_operation"
    DRAFT_ON = "enter"
    DRAFT_OFF = "exit"
    DRAFT_SUBMIT = "submit"
    DRAFT_DISCARD = "discard"
    PATCHES = "patches"
    RUN = {"op": "command", "path": "run", "value": None}


class StepFields:
    """One step of a pipeline as the tasks route lists it, and what a tool says of it."""

    ID = "id"
    SEQUENCE = "sequence"
    STATUS = "status"
    SUSPENDED = "suspended"
    PARAMS = "params"
    # The columns a step reads: the ones the steps before it leave.
    COLUMNS_READ = "prev_metadata"
    # For the web app: a join's key analysis, with the other view's columns it uses.
    DISPLAY_INFO = "display_info"
    RUN_STATE = "transform_status"
    FAILED_STATES = frozenset({"ERROR", "REFERROR", "EXCEPTION"})
    REFERENCE_ERRORS = "reference_errors"
    # Inside `params`: which operation the step is, and what it makes.
    TASK_KEY = "TASK_KEY"
    NEW_COLUMN = "COLUMN"
    INTERNAL_NAME = "INTERNAL_NAME"
    # The keys of a stored step, besides its operation, that the edit route takes back.
    KEPT_ON_PUT_BACK = ("CONDITION", "VERSION", "ORDER_BY", "ORDER", "PRESET")
    # The edit route's patch.
    OP = "op"
    PATH = "path"
    VALUE = "value"
    REPLACE = "replace"
    COMMAND = "command"
    REPLACE_PARAMS = "params"
    # What a change that would break a later step is refused with.
    DEPENDENTS = "column_to_dependencies_dict"
    # Inside it: the steps that read a column, and the view each is in.
    TASKS = "tasks"
    VIEW_ID = "dataview_id"
    # What a tool reports.
    STEP = "step"
    STEP_ID = "step_id"
    TASK = "task"
    ERROR = "error"
    PROBLEMS = "problems"
    OUTCOME = "outcome"
    NEXT_STEP = "next_step"
    CHANGED = "changed"
    RAN = "ran"
    RUN_FAILED = "run_failed"
    RUN_PENDING = "run_pending"
    NOT_LISTED = "not_listed"
    ADDED = "added"
    STAGED = "staged"
    PUT_BACK = "put_back"
    NOT_PUT_BACK = "not_put_back"


class ExportFields:
    """One export of a view as the exports route lists it, and what a tool says of it."""

    ID = "id"
    STATUS = "status"
    SUSPENDED = "suspended"
    SUSPENDING = "suspending"
    ADDED = "added"
    EXECUTING = "executing"
    DESTINATION = "handler_type"
    SETTINGS = "target_properties"
    EXTRA = "additional_properties"
    WHEN = "trigger_type"
    ON_A_SCHEDULE = "schedule"
    SCHEDULE = "schedule"
    # Names the export a save replaces.
    TRIGGER_ID = "TRIGGER_ID"
    # One run, as the export's run history lists it.
    RUN_STATUS = "status"
    FAILED = "failed"
    # What a tool reports.
    EXPORT = "export"
    LAST_RUN = "last_run"
    RECENT_RUNS = "recent_runs"
    WHICH_DATASET = "which_dataset"
    DATASETS = "datasets"


class DatasetExportFields:
    """The settings of an export into a Mammoth dataset, as a model passes them."""

    DATASET_NAME = "dataset_name"
    TARGET_NAME = "target_dataset_name"
    TARGET_ID = "target_ds_id"
    MODE = "save_as_mode"
    COLUMN_MAPPING = "column_mapping"
    ONE_OF = (DATASET_NAME, TARGET_NAME, TARGET_ID)
    OPTIONAL = (MODE, COLUMN_MAPPING)
    APPEND = "append"
    REPLACE = "replace"


class PageFields:
    """A page of rows, as the API answers it and as a tool hands it on."""

    NEXT = "next"
    LIMIT = "limit"
    DATA = "data"
    PAGING = "paging"
    OFFSET = "offset"
    COUNT = "count"
    TOTAL = "total"
    NEXT_OFFSET = "next_offset"


class ViewShape:
    """The fields of a view that a model reads; the API sends many more."""

    KEPT = ("id", "name", "ds_id", "status", "row_count", "column_count", "updated_at")
    METADATA = "metadata"
    ROW_COUNT = "row_count"
    COLUMN_KEPT = ("display_name", "internal_name", "type", "format", "min", "max")
    NUMERIC = "NUMERIC"
    DATE = "DATE"
    # The row identity Mammoth adds to every data page; the web app never shows it.
    SYSTEM_COLUMNS = frozenset({"hash"})


class JoinCheckFields:
    """What `add_transformations` reports about how a join or a lookup matched."""

    JOIN_CHECK = "join_check"
    ROWS_BEFORE = "rows_before"
    ROWS_AFTER = "rows_after"
    COLUMNS_ADDED = "columns_added"
    UNMATCHED_ROWS = "unmatched_rows"
    MATCH_RATE = "match_rate"
    NOTES = "notes"
    # Where the aggregate route puts the one count asked for.
    COUNT = "agg_0"
    UNMATCHED_NOTE = (
        "{} of {} rows found no match: every column the step brought in is empty."
        " If that is more than a few, compare the key columns of both views (type,"
        " case, spaces) before building on this, or tell the user."
    )
    NOT_COUNTED_NOTE = (
        "The step ran, but Mammoth could not count the rows it matched ({}), so how"
        " well it matched is not known. Do not add it again: read the rows with"
        " get_data to check them."
    )
    NO_NEW_COLUMN_NOTE = (
        "The step added no column, so matched rows cannot be counted; read the rows"
        " with get_data to check them."
    )
    ROWS_REPEAT_NOTE = (
        "The join added {} rows: a key repeats in the other view, so the rows it"
        " matches repeat too, and totals count them more than once. A lookup brings"
        " in one value per key."
    )
    ROWS_DROPPED_NOTE = (
        "{} rows found no match and were dropped (an INNER join keeps matched rows only)."
    )
    ALONE_NOTE = (
        "Add a join or a lookup in a call of its own to get its join_check: with other"
        " steps in the same call, its matches cannot be told apart."
    )


# A file-backed dataset has no source a refresh could pull from.
_NOT_REFRESHABLE = (
    "A dataset made from an uploaded file has no source to pull from, so it cannot be"
    " refreshed or retrieved on a schedule. Upload the new file instead, or bring the"
    " data in from a cloud or database connection (find_new_connection, then"
    " add_dataset_from_connection): such a dataset refreshes on its own schedule."
)
# Mammoth's error codes for a delivery paused because the month's results (6730) or
# document pages (6731) are used up. Their reason already says when they start again.
PLAN_PAUSE_CODES = frozenset({"6730", "6731"})
PLAN_PAGE_URL = f"{APP_URL}/#/workspaces/{{workspace_id}}/plan-selection"
PLAN_PAUSE_HINT = (
    "Tell the user, and do not retry until it starts again. They can change the plan at"
    " {plan_url}"
)
# What to add to a refusal whose own words give no reason or way forward, by
# Mammoth's error code.
REFUSAL_HINTS: dict[object, str] = {
    "4AUTO006": _NOT_REFRESHABLE,
    "4DSET048": _NOT_REFRESHABLE,
}
