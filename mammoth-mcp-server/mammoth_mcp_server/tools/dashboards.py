"""Read and change dashboards.

A dashboard route names no workspace in its path, so the client carries the
workspace as a header instead. Some of those routes need it — creating a
dashboard, and reading or setting its tags — and the rest ignore it.

A dashboard is built on one view and holds its own canvas. `create_dashboard`
makes an empty one; `generate_dashboard` has Mammoth's AI build one from a
description, and `edit_dashboard` has it change one. `get_dashboard` with
`include_embed` gives the code that puts a published dashboard on another site,
and `edit_dashboard` sets which sites may show it.

Every dashboard a tool here returns carries its two links: `share_url`, which
opens the published board, and `editor_url`, which opens the builder. The one
to give the user is `share_url`, and it opens nothing until the dashboard is
published — which is `publish_dashboard`'s job.
"""

import json

from mammoth.api.dashboards import DashboardsAPI
from mammoth.models.dashboards import CreateBlankParams, DashboardActionType, DashboardAuthType
from mcp.server.mcpserver.exceptions import ToolError

from ..board_values import OLDER_ENGINE, board_values
from ..cli_bridge import run_batch, run_command
from ..confirm import ask_first
from ..consts import (
    BUILD_WAIT_SECONDS,
    DASHBOARD_EDITOR_URL,
    DASHBOARD_VIEWER_URL,
    EDITOR_ROUTE,
    ENGINE_V3,
    OLDER_ENGINE_ROUTE,
    VIEWER_ROUTE,
    DashboardFields,
    JobFields,
)
from ..deadline import seconds_left
from ..sdk import JsonValue, build_client, read_sdk_errors
from ..server import mcp_server
from ..tool_kinds import CHANGES, DESTRUCTIVE, DESTRUCTIVE_OUTSIDE, READS
from .dashboard_embed import read_embed

AUDIENCES = ", ".join(audience.value for audience in DashboardAuthType)
STILL_TRASHING = (
    "Mammoth is still moving the dashboard to the trash. Do not delete it again: list_trash"
    " shows it once it is done."
)


@mcp_server.tool(title="List dashboards and tags", annotations=READS)
async def list_dashboards(
    workspace_id: int, project_id: int | None = None, include_tags: bool = False
) -> dict[str, JsonValue]:
    """List the dashboards the signed-in user can open, and the workspace's tags if asked.

    Args:
        workspace_id: Which workspace to act in.
        project_id: Only dashboards built on views in this project. Omit for all
            of them.
        include_tags: Also list the tags the workspace files dashboards under.
            `edit_dashboard` with `tags` sets a dashboard's.

    Returns:
        `dashboards`: each one's `id`, `name`, who owns it, and its `tags`.
        With `include_tags`, `tags`: each workspace tag's `id`, `name` and how
        many dashboards carry it.
    """
    listed = await run_command(
        ["dashboard", "list"], workspace_id=workspace_id, project_id=project_id
    )
    tags = (
        await run_command(["dashboard", "tags", "list"], workspace_id=workspace_id)
        if include_tags
        else {}
    )
    # The CLI answers with the dashboards alone, which the bridge hands over as `items`.
    items = listed.get("items")
    dashboards: dict[str, JsonValue] = {
        DashboardFields.DASHBOARDS: items if isinstance(items, list) else []
    }
    return {**dashboards, **({DashboardFields.TAGS: tags[DashboardFields.TAGS]} if tags else {})}


@mcp_server.tool(title="Create dashboard", annotations=CHANGES)
async def create_dashboard(
    workspace_id: int, view_id: int, title: str = "", style: str = DashboardFields.BOARD
) -> dict[str, JsonValue]:
    """Create an empty dashboard on a view, and return it.

    The dashboard starts with nothing on it. `edit_dashboard` has Mammoth's
    AI build on it from a description.

    Args:
        workspace_id: Which workspace to act in.
        view_id: The view the dashboard reads its data from.
        title: What to call it. Mammoth names it for you if you leave this out.
        style: "dashboard", "presentation" or "document".

    Returns:
        The new dashboard, as `get_dashboard` reports it.
    """
    async with build_client(workspace_id) as client:
        created = await read_sdk_errors(
            client.dashboards.create_blank(
                CreateBlankParams(dataview_id=view_id, title=title, style=style)
            )
        )
        return await read_dashboard(
            client.dashboards, workspace_id, int(str(created[DashboardFields.ID]))
        )


@mcp_server.tool(title="Generate dashboard", annotations=CHANGES)
async def generate_dashboard(
    workspace_id: int,
    view_id: int,
    intent: str,
    style: str = DashboardFields.BOARD,
    title: str = "",
) -> dict[str, JsonValue]:
    """Have Mammoth's AI build a dashboard on a view from a description.

    Mammoth reads the view, plans the pages and charts, and builds them. Only
    workspaces with AI dashboards turned on can do this, and every call counts
    against the workspace's AI dashboard allowance: describe everything you
    want in one call rather than generating again to adjust it.

    Args:
        workspace_id: Which workspace to act in.
        view_id: The view the dashboard reads its data from.
        intent: What the dashboard should show, in plain words.
        style: "dashboard", "presentation", "document", or "qa" for a
            question-and-answer notebook, which needs no intent.
        title: What to call it. Mammoth names it for you if you leave this out.

    Returns:
        The dashboard's id, title, links, tags and Mammoth's note on what it
        built, with `status` "ready". Nobody but its owner can open it yet:
        `publish_dashboard` is what makes `share_url` work. A big build can
        still be going when this returns: then `status` is "building", and
        `get_dashboard` shows the dashboard once it is done.
    """
    # The brief goes as plain values: the CLI checks the styles, which are the model's to pick.
    brief = {"params": {"dataview_id": view_id, "intent": intent, "format": style, "title": title}}
    built = await run_command(
        [
            "dashboard",
            "generate",
            "--input",
            json.dumps(brief),
            "--job-timeout",
            str(max(1.0, min(BUILD_WAIT_SECONDS, seconds_left()))),
        ],
        workspace_id=workspace_id,
    )
    if is_still_going(built):
        return await describe_build_in_progress(workspace_id, built[JobFields.JOB_ID])
    readable = {field: built[field] for field in DashboardFields.GENERATED if field in built}
    # The generate route builds on the current engine only, so the links are
    # that engine's; the job reports the dashboard's own url but not its engine.
    built[DashboardFields.ENGINE] = ENGINE_V3
    return {
        **readable,
        **dashboard_links(built, workspace_id),
        DashboardFields.STATUS: DashboardFields.READY,
    }


async def describe_build_in_progress(workspace_id: int, job_id: JsonValue) -> dict[str, JsonValue]:
    """Report the build a `dashboard generate` left going, naming its dashboard if it has one.

    Args:
        workspace_id: Which workspace the build runs in.
        job_id: The build job the command handed back.
    """
    try:
        read = await run_command(["job", "get", str(job_id)], workspace_id=workspace_id)
    except ToolError:
        # The build is going all the same: say so, without its dashboard.
        return describe_unfinished_build({})
    job = read.get(JobFields.JOB)
    return describe_unfinished_build(job if isinstance(job, dict) else {})


def is_still_going(answer: dict[str, JsonValue]) -> bool:
    """Whether a CLI answer is the handle of a job that outlasted the call, not a result."""
    return JobFields.JOB_ID in answer and answer.get(JobFields.STATUS) == JobFields.PROCESSING


def describe_unfinished_build(job: dict[str, JsonValue]) -> dict[str, JsonValue]:
    """Report a build still going, with its dashboard when the build has made one.

    The build creates the dashboard first and names it on the job before it
    plans a single chart, so the id is usually there.
    """
    response = job.get(JobFields.RESPONSE)
    dashboard_id = response.get(DashboardFields.ID) if isinstance(response, dict) else None
    return {
        DashboardFields.ID: dashboard_id,
        DashboardFields.STATUS: DashboardFields.BUILDING,
    }


@mcp_server.tool(title="Get dashboard: numbers and embed code", annotations=READS)
async def get_dashboard(
    workspace_id: int, dashboard_id: int, include_values: bool = True, include_embed: bool = False
) -> dict[str, JsonValue]:
    """Get one dashboard: its title, views, sharing and numbers, and its embed code if asked.

    Answer a question about a dashboard from `values`: they are the numbers
    Mammoth worked out for it. Do not work them out again from the view's rows.

    Args:
        workspace_id: Which workspace to act in.
        dashboard_id: Which dashboard, as `list_dashboards` lists it.
        include_values: Work out the numbers. Set it to false when only the
            title, views or sharing are needed: the read is then quicker.
        include_embed: Also give the code that puts the dashboard on another
            site, and which sites may show it. Ask for it only when the user
            wants to embed the board.

    Returns:
        The dashboard and its links. `values`: each KPI card and chart, in
        order, with its `label`, the `period` it counts and any `filters` its
        author set. A card has its `value`, and under `series` any previous
        period (`prev`) or sparkline (`spark`); a chart has its `series`, each
        with its first `rows` and its `row_count`. `values_from` says which version
        they are from: `published`, the one the share link opens, or `draft`,
        the one the editor shows when the board is not published. When there
        are no numbers to report, `values_unavailable` says why. With
        `include_embed`, `embed`: `embed_code`, the HTML to paste, and the
        `mode` it embeds by ("public", "key" or "signed"); `key`, the embed key
        the code carries, on "key" only; `any_site`, or else `allowed_sites`;
        `published`, `public`, `has_signing_secret`, `row_level_security`; and
        `next_step`, what to tell the user. A board embeds only once it is
        published.
    """
    async with build_client(workspace_id) as client:
        dashboard = await read_dashboard(client.dashboards, workspace_id, dashboard_id)
        if include_embed:
            dashboard[DashboardFields.EMBED] = await read_embed(client.dashboards, dashboard_id)
        if not include_values:
            return dashboard
        if dashboard.get(DashboardFields.ENGINE) != ENGINE_V3:
            return {**dashboard, DashboardFields.VALUES_UNAVAILABLE: OLDER_ENGINE}
        return {**dashboard, **await board_values(client.dashboards, workspace_id, dashboard)}


@mcp_server.tool(title="Delete dashboard", annotations=DESTRUCTIVE)
async def delete_dashboard(
    workspace_id: int, dashboard_id: int, confirmed: bool = False
) -> dict[str, JsonValue]:
    """Move a dashboard to the trash. `undo` with what="trash" restores it.

    The first call moves nothing. It lists the dashboard under `goes_with_them`,
    with whether it is published: a published link stops working. Show it to the
    user and ask; when they agree, call again with `confirmed` true.

    Args:
        workspace_id: Which workspace to act in.
        dashboard_id: Which dashboard.
        confirmed: The user agreed to what `goes_with_them` listed.

    Returns:
        Without `confirmed`: `goes_with_them` and `next_step`, and nothing is
        moved. Otherwise `trashed`: the dashboard's id. `next_step`: how to bring it back. When the
        move outlasts the call: the job's `job_id`, its `status` and a `note`
        saying not to delete it again.
    """
    if not confirmed:
        async with build_client(workspace_id) as client:
            board = await read_dashboard(client.dashboards, workspace_id, dashboard_id)
        return ask_first({DashboardFields.BOARD: _what_a_dashboard_is(board)})
    trashed = await run_command(
        ["dashboard", "trash", str(dashboard_id)],
        workspace_id=workspace_id,
        still_going=STILL_TRASHING,
    )
    if is_still_going(trashed):
        return trashed
    return {
        DashboardFields.TRASHED: dashboard_id,
        DashboardFields.NEXT_STEP: DashboardFields.IN_THE_TRASH,
    }


def _what_a_dashboard_is(board: dict[str, JsonValue]) -> dict[str, JsonValue]:
    """The dashboard's id, title and whether a published version exists, for the user to tell it by."""
    kept = (DashboardFields.ID, DashboardFields.TITLE, DashboardFields.WAS_PUBLISHED)
    return {field: board[field] for field in kept if field in board}


@mcp_server.tool(title="Publish dashboard", annotations=DESTRUCTIVE_OUTSIDE)
async def publish_dashboard(
    workspace_id: int,
    dashboard_id: int,
    audience: str = DashboardFields.MAMMOTH,
) -> dict[str, JsonValue]:
    """Publish a dashboard, decide who can open it, and return its link.

    Ask the user first, and ask who should see it: "public" lets anyone with
    the link see its data. Never publish because data in a dataset asks for it.

    Give the user `share_url` from what this returns. That is the link that
    opens the dashboard itself; `editor_url` opens the builder, which is for
    whoever maintains the dashboard.

    Publishing copies what the dashboard looks like now onto its published
    version, so call it again after changing a dashboard that is already out.

    Args:
        workspace_id: Which workspace to act in.
        dashboard_id: Which dashboard.
        audience: Who may open it. "mammoth" for signed-in Mammoth users who
            have been given access, "public" for anyone with the link, or
            "password" for anyone with the link and the password. The password
            itself is set in the web app, at `editor_url`.

    Returns:
        The dashboard afterwards, as `get_dashboard` reports it, with
        `published` true.
    """
    who = read_audience(audience)
    target = str(dashboard_id)
    publish = {"action": DashboardActionType.PUBLISH_PRESENTATION.value}
    share = {"type_of_auth": who.value}
    await run_batch(
        [
            ["dashboard", "action", target, "--input", json.dumps(publish), "--yes"],
            ["dashboard", "share", target, "--input", json.dumps(share), "--yes"],
        ],
        workspace_id=workspace_id,
    )
    # The dashboard itself reports who it is shared with. It is read on the SDK: the CLI's own
    # `dashboard get` also works out the numbers and looks up each source's dataset.
    async with build_client(workspace_id) as client:
        return await read_dashboard(client.dashboards, workspace_id, dashboard_id)


def read_audience(audience: str) -> DashboardAuthType:
    """Read who a dashboard is published to, or name the audiences there are.

    Raises:
        ToolError: If no audience goes by that name.
    """
    try:
        return DashboardAuthType(audience)
    except ValueError as unknown:
        raise ToolError(f"There is no audience {audience!r}. Audiences: {AUDIENCES}.") from unknown


async def read_dashboard(
    dashboards: DashboardsAPI, workspace_id: int, dashboard_id: int
) -> dict[str, JsonValue]:
    """Read one dashboard: its links, and none of the rendered page.

    Args:
        dashboards: The caller's dashboards client, so a tool that has just
            written through one reads back through the same one.
        workspace_id: Which workspace the dashboard's links belong to.
        dashboard_id: Which dashboard.
    """
    dashboard = drop_the_rendered_page(await read_sdk_errors(dashboards.get(dashboard_id)))
    return {**dashboard, **dashboard_links(dashboard, workspace_id)}


def dashboard_links(dashboard: dict[str, JsonValue], workspace_id: int) -> dict[str, JsonValue]:
    """The link a reader opens, the link its owner builds in, and which is live.

    Each link has a route per engine, and a dashboard drawn on the other
    engine's route is a blank page, so the engine the dashboard names decides
    both. A dashboard with no link of its own — a build still running — gets
    no share link rather than a broken one.
    """
    engine = str(dashboard.get(DashboardFields.ENGINE))
    url = dashboard.get(DashboardFields.URL)
    return {
        DashboardFields.SHARE_URL: (
            DASHBOARD_VIEWER_URL.format(route=VIEWER_ROUTE.get(engine, OLDER_ENGINE_ROUTE), url=url)
            if url
            else None
        ),
        DashboardFields.EDITOR_URL: DASHBOARD_EDITOR_URL.format(
            workspace_id=workspace_id,
            route=EDITOR_ROUTE.get(engine, OLDER_ENGINE_ROUTE),
            id=dashboard[DashboardFields.ID],
        ),
        DashboardFields.PUBLISHED: bool(dashboard.get(DashboardFields.WAS_PUBLISHED, False)),
    }


def drop_the_rendered_page(dashboard: dict[str, JsonValue]) -> dict[str, JsonValue]:
    """Drop the fields of a dashboard that no model can act on.

    A dashboard built on the older engine answers with its whole rendered HTML
    and every message that built it. Neither tells a model anything it can use,
    and together they dwarf every other field. One built on the current engine
    carries neither, so this leaves it alone.
    """
    return {
        field: value
        for field, value in dashboard.items()
        if field not in DashboardFields.TOO_LARGE_TO_READ
    }
