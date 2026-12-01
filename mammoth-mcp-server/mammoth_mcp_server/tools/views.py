"""Create, copy and delete the views of a dataset.

A view is where transformations run, so a second view is the safe place to
experiment: copy the view, change the copy, delete the copy.
"""

import asyncio
import json

from mcp.server.mcpserver.exceptions import ToolError

from ..cli_bridge import run_command
from ..consts import IMPACT_READS_AT_ONCE, LIST_LIMIT_DEFAULT, JobFields, ListFields, ViewFields
from ..sdk import JsonValue
from ..server import mcp_server
from ..shape import view_url
from ..tool_kinds import CHANGES, DESTRUCTIVE

IN_THE_TRASH = (
    'They are in the trash. To bring one back, call undo with what="trash";'
    " list_trash shows them, with how long the trash keeps them."
)
STILL_TRASHING = (
    "Mammoth is still moving the dataset to the trash. Do not delete it again: list_trash"
    " shows it once it is done."
)
STILL_TRASHING_VIEW = (
    "Mammoth is still moving the view to the trash. Do not delete it again: list_trash"
    " shows it once it is done."
)
ASK = (
    "Nothing was deleted yet. Tell the user what goes with them, under goes_with_them;"
    " when they agree, call again with confirmed=true. A view other views or"
    " automations depend on cannot go to the trash until those are removed."
)
LAST_VIEW = (
    "These are all the views of dataset {dataset_id}, and Mammoth moves a dataset to the"
    " trash with its last view. To delete the dataset, ask the user, then call again"
    " with whole_dataset=true."
)
# The CLI's own names for what it reads and takes: a view's own id in a new view's answer,
# the page of a dataset's views, and what a pipeline step says of its last run.
_NEW_VIEW_IDS = ("view_id", "id")
_LISTED_VIEWS = "dataviews"
_TASKS = "tasks"
_TASK_STATUS = "transform_status"
_TASK_REFERENCE_ERRORS = "reference_errors"
_TASK_FAILED = frozenset({"ERROR", "REFERROR", "EXCEPTION"})


@mcp_server.tool(title="Create view", annotations=CHANGES)
async def create_view(
    workspace_id: int,
    project_id: int,
    dataset_id: int,
    name: str,
    copy_from_view_id: int | None = None,
) -> dict[str, JsonValue]:
    """Create a view of a dataset, empty or as a copy of another view.

    Copy a view before experimenting with its transformations: the original
    stays as it is.

    Args:
        workspace_id: Which workspace the dataset is in.
        project_id: Which project the dataset is in.
        dataset_id: Which dataset the new view belongs to.
        name: Name of the new view. Mammoth may add a number to it, e.g.
            "Scratch" becomes "Scratch 1"; read the name back with `list_views`.
        copy_from_view_id: A view of the same dataset whose transformations the
            new view starts with. Omit for a view with no transformations.

    Returns:
        The new view's id, under the key `dataview_id`, and `mammoth_url`, the
        page in Mammoth it opens on. `next_step` when a copied step failed.
    """
    document: dict[str, JsonValue] = {"name": name}
    if copy_from_view_id is not None:
        document["clone_from"] = copy_from_view_id
    # The command waits for the creation job itself, so the new view's id is what
    # comes back, along with a short summary the model has no use for.
    created = await run_command(
        ["view", "create", str(dataset_id), "--input", json.dumps(document)],
        workspace_id=workspace_id,
        project_id=project_id,
    )
    if created.get(JobFields.STATUS) == JobFields.PROCESSING:
        return created
    view_id = next((created[key] for key in _NEW_VIEW_IDS if created.get(key) is not None), None)
    view: dict[str, JsonValue] = {
        ListFields.VIEW_ID: view_id,
        ListFields.MAMMOTH_URL: view_url(workspace_id, project_id, view_id),
    }
    if copy_from_view_id is not None and await _a_step_failed(
        workspace_id, project_id, dataset_id, view_id
    ):
        view[ViewFields.NEXT_STEP] = ViewFields.COPY_FAILED
    return view


@mcp_server.tool(title="Delete views", annotations=DESTRUCTIVE)
async def delete_views(
    workspace_id: int,
    project_id: int,
    dataset_id: int,
    view_ids: list[int] | None = None,
    whole_dataset: bool = False,
    confirmed: bool = False,
) -> dict[str, JsonValue]:
    """Move views of a dataset, or the whole dataset, to the trash.

    Ask the user before calling this. `undo` with what="trash" brings a view or
    a dataset back, with its transformations, until Mammoth empties the trash.
    Mammoth moves a dataset to the trash with its last view, so deleting every
    view of a dataset is refused: pass `whole_dataset` to delete the dataset.

    The first call deletes nothing when something else goes too: the exports,
    dashboards, views and automations built on the views, or the dataset. It
    lists them under `goes_with_them`. Tell the user; when they agree, call
    again with `confirmed` true.

    Args:
        workspace_id: Which workspace the dataset is in.
        project_id: Which project the dataset is in.
        dataset_id: Which dataset the views belong to.
        view_ids: The views to delete. Omit with `whole_dataset`.
        whole_dataset: Delete the dataset, with all its views.
        confirmed: The user agreed to what `goes_with_them` listed.

    Returns:
        `deleted`: the view ids moved to the trash, or `trashed_dataset`. `failed`:
        each view that was not, with the reason; one failure does not stop the
        others. `still_going`: the view whose move outlasted the call, with its
        `job_id`, and `not_started`: the views after it, which are untouched, so
        those are the ones to delete next. `goes_with_them`, when nothing was deleted
        yet. `next_step`. With
        `whole_dataset`, when the move outlasts the call: the job's `job_id`, its
        `status` and a `note` saying not to delete it again.
    """
    ids = {"workspace_id": workspace_id, "project_id": project_id, "dataset_id": dataset_id}
    targets = await _views_to_delete(ids, view_ids, whole_dataset)
    goes = await _what_goes_with(ids, targets)
    if whole_dataset:
        goes = {ViewFields.DATASET: dataset_id, ViewFields.VIEWS: list(targets), **goes}
    if goes and not confirmed:
        return {ViewFields.DELETED: [], ViewFields.GOES_WITH: goes, ViewFields.NEXT_STEP: ASK}
    if whole_dataset:
        trashing = await run_command(
            ["dataset", "trash", str(dataset_id)],
            workspace_id=workspace_id,
            project_id=project_id,
            still_going=STILL_TRASHING,
        )
        if trashing.get(JobFields.STATUS) == JobFields.PROCESSING:
            return trashing
        return {ViewFields.TRASHED_DATASET: dataset_id, ViewFields.NEXT_STEP: IN_THE_TRASH}
    return await _trash_views(ids, targets)


async def _a_step_failed(
    workspace_id: int, project_id: int, dataset_id: int, view_id: JsonValue
) -> bool:
    """Whether a step copied into a new view failed to run, as the view's steps say.

    Args:
        workspace_id: Which workspace the view is in.
        project_id: Which project the view is in.
        dataset_id: Which dataset the view belongs to.
        view_id: The new view.

    Returns:
        True when a step of the view reports a failed run or a reference error. A view
        whose steps cannot be read is not reported as failed: it was created.
    """
    try:
        listed = await run_command(
            [
                "view",
                "task",
                "list",
                str(view_id),
                "--input",
                json.dumps({"dataset_id": dataset_id}),
            ],
            workspace_id=workspace_id,
            project_id=project_id,
        )
    except ToolError:
        return False
    steps = listed.get(_TASKS)
    return any(
        isinstance(step, dict)
        and (step.get(_TASK_STATUS) in _TASK_FAILED or step.get(_TASK_REFERENCE_ERRORS))
        for step in (steps if isinstance(steps, list) else [])
    )


async def _every_view(ids: dict[str, int]) -> list[int]:
    """The ids of every view of the dataset, page by page: one page is not all of them."""
    every: list[int] = []
    while True:
        page = await run_command(
            [
                "view",
                "list",
                str(ids["dataset_id"]),
                "--input",
                # `full`: the views as Mammoth lists them, without a summary read for each.
                json.dumps({"full": True, "limit": LIST_LIMIT_DEFAULT, "offset": len(every)}),
            ],
            workspace_id=ids["workspace_id"],
            project_id=ids["project_id"],
        )
        listed = page.get(_LISTED_VIEWS)
        views = (
            [view for view in listed if isinstance(view, dict)] if isinstance(listed, list) else []
        )
        new = [view_id for view in views if (view_id := int(str(view[ListFields.ID]))) not in every]
        every += new
        # A short page is the last; a page with nothing new means the route ignores `offset`.
        if len(views) < LIST_LIMIT_DEFAULT or not new:
            return every


async def _views_to_delete(
    ids: dict[str, int], view_ids: list[int] | None, whole: bool
) -> list[int]:
    """The views the call deletes, refused when they would take the dataset with them."""
    if not view_ids and not whole:
        raise ToolError("Name the views to delete in view_ids, or pass whole_dataset.")
    if view_ids and whole:
        raise ToolError("Name the views in view_ids, or pass whole_dataset: not both.")
    every = await _every_view(ids)
    if whole:
        return every
    named = list(dict.fromkeys(view_ids or []))
    if every and set(every) <= set(named):
        raise ToolError(LAST_VIEW.format(dataset_id=ids["dataset_id"]))
    return named


async def _what_goes_with(ids: dict[str, int], view_ids: list[int]) -> dict[str, JsonValue]:
    """What deleting the views takes with them, by kind, as Mammoth lists it."""
    at_once = asyncio.Semaphore(IMPACT_READS_AT_ONCE)

    async def impact_of(view_id: int) -> dict[str, JsonValue]:
        async with at_once:
            return await run_command(
                [
                    "view",
                    "impact",
                    str(view_id),
                    str(ids["dataset_id"]),
                    "--input",
                    json.dumps({"scope": ViewFields.IMPACT_SCOPE}),
                ],
                workspace_id=ids["workspace_id"],
                project_id=ids["project_id"],
            )

    # Read side by side: a dataset of many views would spend the call's time in turn.
    # A TaskGroup stops the other reads when one fails, before the call ends.
    try:
        async with asyncio.TaskGroup() as reads:
            tasks = [reads.create_task(impact_of(view_id)) for view_id in view_ids]
    except ExceptionGroup as failed:
        raise failed.exceptions[0] from None
    impacts = [task.result() for task in tasks]
    goes: dict[str, list[JsonValue]] = {}
    for view_id, impact in zip(view_ids, impacts, strict=True):
        for kind in ViewFields.IMPACT_KINDS:
            items = impact.get(kind)
            for item in items if isinstance(items, list) else []:
                if not isinstance(item, dict):
                    continue
                kept = {k: item[k] for k in ViewFields.IMPACT_ITEM_FIELDS if k in item}
                goes.setdefault(kind, []).append({ViewFields.VIEW_ID: view_id, **kept})
    return dict(goes)


async def _trash_view(ids: dict[str, int], view_id: int) -> dict[str, JsonValue]:
    """Move one view to the trash and wait for the job that does it.

    Args:
        ids: The workspace, project and dataset the view is in.
        view_id: The view.

    Returns:
        What the job came to, or its `job_id` with a `status` of processing when it
        was still going at the end of the call.

    Raises:
        ToolError: If Mammoth refuses the view, or the job fails.
    """
    started = await run_command(
        ["view", "trash", str(view_id), str(ids["dataset_id"])],
        workspace_id=ids["workspace_id"],
        project_id=ids["project_id"],
    )
    # The command answers when Mammoth took the move on; the move is the job it started.
    job = started.get(JobFields.JOB)
    job_id = job.get(JobFields.ID) if isinstance(job, dict) else started.get(JobFields.JOB_ID)
    if job_id is None:
        return started
    return await run_command(
        ["job", "wait", str(job_id)],
        workspace_id=ids["workspace_id"],
        still_going=STILL_TRASHING_VIEW,
    )


async def _trash_views(ids: dict[str, int], view_ids: list[int]) -> dict[str, JsonValue]:
    deleted: list[JsonValue] = []
    failed: list[JsonValue] = []
    still_going: dict[str, JsonValue] = {}
    not_started: list[JsonValue] = []
    for place, view_id in enumerate(view_ids):
        try:
            moved = await _trash_view(ids, view_id)
        except ToolError as error:
            failed.append({ViewFields.VIEW_ID: view_id, ViewFields.ERROR: str(error)})
            continue
        if moved.get(JobFields.STATUS) == JobFields.PROCESSING:
            # The call has no time left for the rest, and this one has not failed.
            still_going = {
                ViewFields.VIEW_ID: view_id,
                JobFields.JOB_ID: moved[JobFields.JOB_ID],
            }
            not_started = list(view_ids[place + 1 :])
            break
        deleted.append(view_id)
    return {
        ViewFields.DELETED: deleted,
        ViewFields.FAILED: failed,
        **({ViewFields.STILL_GOING: still_going} if still_going else {}),
        **({ViewFields.NOT_STARTED: not_started} if not_started else {}),
        **({ViewFields.NEXT_STEP: IN_THE_TRASH} if deleted or still_going else {}),
    }
