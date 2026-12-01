"""Change one export of a view: its settings, whether it runs, or run it now.

One tool does all of it, as `edit_transformation_step` does for a step, so a
model has one place to go to fix an export. An export sends rows out of
Mammoth, so nothing here sends them unless the model asks for "run":

- "replace" changes the settings and sends nothing. The new settings apply
  from the next run.
- "suspend" and "restore" stop and start the export running with the view.
- "run" sends the rows now, and reports how the run went.

Every change goes through `mammoth view export update`. The one read the CLI
cannot give is the stored settings of an export: it redacts credentials, and a
"replace" must send the settings back with the credentials as Mammoth masked them.
"""

from typing import Literal

from mammoth_cli.output.normalize import REDACTED
from mcp.server.mcpserver.exceptions import ToolError

from ..consts import ExportFields, StepFields
from ..export_runs import (
    DATASET_ID,
    RUN_FAILED_NOTE,
    RUN_GOES_ON,
    YES,
    is_still_going,
    last_run,
    read_view_exports,
    report,
    report_run,
    run_in_view,
    run_since,
    wait_for_change,
    with_input,
)
from ..jobs import JobStillRunning, job_id_of, still_running
from ..sdk import JsonValue, build_client, read_sdk_errors
from ..server import mcp_server
from ..tool_kinds import DESTRUCTIVE_OUTSIDE
from .exports import build_export
from .pipeline import view_ids

type ExportChange = Literal["replace", "suspend", "restore", "run"]
REPLACE = "replace"
SUSPEND = "suspend"
RESTORE = "restore"
RUN = "run"
# What an export's status reads while it does not run with its view.
NOT_RUNNING = frozenset({ExportFields.SUSPENDED, ExportFields.SUSPENDING})
# The preset of the export route that returns the export whole.
FULL = "__full"
PATCHES = "patches"

NOT_CHANGED = "The export was not changed"
REPLACED_NOTE = (
    "The settings are saved and nothing was sent. They apply from the export's next"
    " run. Tell the user. To send the rows now, ask them first, then call edit_export"
    ' with "run".'
)
SUSPENDED_NOTE = "The export no longer runs when the view runs. Tell the user."
RESTORED_NOTE = "The export runs again when the view runs. Tell the user."


@mcp_server.tool(title="Edit export", annotations=DESTRUCTIVE_OUTSIDE)
async def edit_export(
    workspace_id: int,
    project_id: int,
    dataset_id: int,
    view_id: int,
    export_id: int,
    change: ExportChange,
    settings: dict[str, JsonValue] | None = None,
) -> dict[str, JsonValue]:
    """Change one export of a view, or run it now.

    `change` says what to do:
    - "replace": change the export's settings. Pass only the settings that
      change, and null for one to drop; the rest stay as they are. A
      password reads back masked; leave it out to keep it. Nothing is sent.
    - "suspend": the export stops running when the view runs.
    - "restore": a suspended export runs with the view again.
    - "run": send the view's rows now. Ask the user first.

    Args:
        workspace_id: Which workspace the view is in.
        project_id: Which project the view is in.
        dataset_id: Which dataset the view belongs to.
        view_id: Which view.
        export_id: The export's `id`, as `list_exports` lists it.
        change: "replace", "suspend", "restore" or "run".
        settings: With "replace" only: the settings that change, named as
            `get_schema` with kind="export" names them.

    Returns:
        `outcome`: "changed", "ran", "run_failed" or "run_pending" (Mammoth
        has not recorded the run yet). `next_step`: what to tell the user.
        `export`: the export afterwards. `last_run`: after "run", how it went.
        `mammoth_url`: the view in Mammoth.
    """
    ids = view_ids(workspace_id, project_id, dataset_id, view_id)
    export = find_export(await read_view_exports(ids), export_id)
    document = await export_update(ids, export, change, settings)
    # The newest run before this one, so an older run is not reported as this one.
    before = await last_run(ids, export_id)
    command = [
        *with_input(["view", "export", "update", str(view_id), str(export_id)], document),
        YES,
    ]
    try:
        answer = await run_in_view(ids, command, RUN_GOES_ON)
        if is_still_going(answer, RUN_GOES_ON):
            return answer
        if job_id_of(answer) is not None:
            await wait_for_change(ids, answer)
    except JobStillRunning as running:
        return still_running(running, RUN_GOES_ON)
    except ToolError as failed:
        if change != RUN:
            raise
        note = f"{RUN_FAILED_NOTE} Mammoth said: {failed}"
        run = await run_since(ids, export_id, before)
        return await report(ids, export_id, StepFields.RUN_FAILED, note, run)
    if change != RUN:
        note = CHANGE_NOTES[change]
        return await report(ids, export_id, StepFields.CHANGED, note, before)
    return await report_run(ids, export_id, before)


CHANGE_NOTES = {REPLACE: REPLACED_NOTE, SUSPEND: SUSPENDED_NOTE, RESTORE: RESTORED_NOTE}


def find_export(exports: list[dict[str, JsonValue]], export_id: int) -> dict[str, JsonValue]:
    """The export with this id in the view, or why there is none."""
    for export in exports:
        if export.get(ExportFields.ID) == export_id:
            return export
    listed = [export.get(ExportFields.ID) for export in exports]
    raise ToolError(
        f"This view has no export {export_id}. Its exports: {listed}."
        " Call list_exports to see them."
    )


async def export_update(
    ids: dict[str, int],
    export: dict[str, JsonValue],
    change: str,
    settings: dict[str, JsonValue] | None,
) -> dict[str, JsonValue]:
    """The `--input` of `view export update` for one change, or why it cannot be made.

    Args:
        ids: The view's path ids, as `view_ids` names them.
        export: The export as `view export list` shows it.
        change: "replace", "suspend", "restore" or "run".
        settings: The settings that change, for "replace".

    Returns:
        The input document, naming the dataset the view belongs to.

    Raises:
        ToolError: If the change does not fit the export, or its settings do not fit the
            destination.
    """
    if change != REPLACE:
        if settings is not None:
            raise ToolError(f'Pass `settings` only with "replace", not with "{change}".')
        check_command(export, change)
        patch: dict[str, JsonValue] = {
            StepFields.OP: StepFields.COMMAND,
            StepFields.PATH: change,
            StepFields.VALUE: None,
        }
        return {PATCHES: [patch], DATASET_ID: ids["dataset_id"]}
    if not settings:
        raise ToolError('"replace" needs `settings`: the settings that change.')
    export_id = int(str(export.get(ExportFields.ID)))
    stored = await read_stored_export(ids, export_id)
    changes: dict[str, JsonValue] = {
        ExportFields.SETTINGS: replaced_settings(ids["dataview_id"], stored, settings),
        # Names the export the save replaces.
        ExportFields.TRIGGER_ID: export_id,
        **dropped_schedule(stored),
    }
    replacing: dict[str, JsonValue] = {
        StepFields.OP: StepFields.REPLACE,
        StepFields.PATH: StepFields.REPLACE_PARAMS,
        StepFields.VALUE: changes,
    }
    return {PATCHES: [replacing], DATASET_ID: ids["dataset_id"]}


def dropped_schedule(stored: dict[str, JsonValue]) -> dict[str, JsonValue]:
    """`schedule: null` for an export that runs with the pipeline but stores a schedule.

    Mammoth refuses a schedule on an export that runs with the pipeline, even one left
    over in what the export stores, and the CLI sends back whatever schedule is stored.

    Args:
        stored: The export as Mammoth stores it.
    """
    extra = stored.get(ExportFields.EXTRA)
    left_over = isinstance(extra, dict) and extra.get(ExportFields.SCHEDULE) is not None
    on_a_schedule = stored.get(ExportFields.WHEN) == ExportFields.ON_A_SCHEDULE
    return {ExportFields.SCHEDULE: None} if left_over and not on_a_schedule else {}


async def read_stored_export(ids: dict[str, int], export_id: int) -> dict[str, JsonValue]:
    """The export as Mammoth stores it, with credentials masked by Mammoth rather than the CLI.

    The CLI redacts credential-shaped keys in what it shows, so its copy cannot be sent
    back: Mammoth keeps a stored credential only when it comes back as Mammoth masked it.

    Args:
        ids: The view's path ids, as `view_ids` names them.
        export_id: Which export.
    """
    async with build_client(ids["workspace_id"], ids["project_id"]) as client:
        stored = await read_sdk_errors(
            client.exports.get(
                ids["dataview_id"],
                export_id,
                fields=FULL,
                dataset_id=ids["dataset_id"],
                project_id=ids["project_id"],
            )
        )
    return dict(stored)


def check_command(export: dict[str, JsonValue], change: str) -> None:
    """Refuse a command that cannot do anything to the export as it stands."""
    stopped = export.get(ExportFields.STATUS) in NOT_RUNNING
    export_id = export.get(ExportFields.ID)
    if change == SUSPEND and stopped:
        raise ToolError(f"Export {export_id} is suspended already.")
    if change == RESTORE and not stopped:
        raise ToolError(f"Export {export_id} is not suspended: it runs with the view already.")
    if change == RUN and stopped:
        raise ToolError(
            f'Export {export_id} is suspended, so it cannot run. Call edit_export with "restore"'
            " first, if the user wants it running again."
        )


def replaced_settings(
    view_id: int, stored: dict[str, JsonValue], settings: dict[str, JsonValue]
) -> dict[str, JsonValue]:
    """The export's settings with the caller's changes made, checked against its destination.

    The CLI keeps everything else the export had: when it runs, where it sits in the
    pipeline, its schedule and the condition on its rows.

    Args:
        view_id: The view the export belongs to.
        stored: The export as Mammoth stores it.
        settings: The settings that change; null drops one.

    Returns:
        The settings `view export update` takes as `target_properties`.

    Raises:
        ToolError: If the changed settings do not fit the destination.
    """
    current = stored.get(ExportFields.SETTINGS)
    # Only a setting the caller sets to null is dropped; a stored null stays.
    dropped = {name for name, value in settings.items() if value is None}
    # What the CLI shows in place of a credential is not one: a caller who sends it back
    # means to keep the stored credential, as with the mask Mammoth shows.
    changes = {name: value for name, value in settings.items() if value != REDACTED}
    merged = {**(current if isinstance(current, dict) else {}), **changes}
    kept: dict[str, JsonValue] = {
        name: value for name, value in merged.items() if name not in dropped
    }
    spec = build_export(str(stored.get(ExportFields.DESTINATION)), kept, view_id, run_now=False)
    properties = spec.model_dump(mode="json", exclude_none=True)[ExportFields.SETTINGS]
    return dict(properties)
