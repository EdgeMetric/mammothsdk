"""Make, push, publish and AI-build an app: a folder of web files that viewers open from a link."""

from typing import Any

from mammoth.api.apps import app_link
from mammoth.exceptions import MammothJobTimeoutError
from mcp.server.mcpserver.exceptions import ToolError

from ..consts import BUILD_WAIT_SECONDS, JobFields
from ..deadline import seconds_left
from ..sdk import JsonValue, build_client, read_sdk_errors
from ..server import mcp_server
from ..tool_kinds import CHANGES, DESTRUCTIVE_OUTSIDE, READS

NO_SUCH_APP = "No app with app_id {0} in this workspace. list_apps names them."
BUILD_STILL_RUNNING = (
    "The build is still running: do not call build_app again, which starts another paid build."
    " When job_id is set, ask again with get_job and that job_id;"
    " when it is null, ask get_app_build with build_id. Once it is done, the build's version is the app's latest: publish_app with no number"
    " publishes it. build_id names the build, and job_id is null when it has no job to follow."
)


def _shown(value: dict[str, Any]) -> dict[str, JsonValue]:
    """An SDK answer as the JSON a tool returns."""
    shown: dict[str, JsonValue] = dict(value)
    return shown


@mcp_server.tool(title="List apps", annotations=READS)
async def list_apps(
    workspace_id: int, project_id: int, before_id: int | None = None, limit: int | None = None
) -> dict[str, JsonValue]:
    """List a project's apps, newest first.

    Args:
        workspace_id: Which workspace the project is in.
        project_id: Which project to list.
        before_id: The `next_before_id` of the page before, to get the next page.
        limit: Page size, 1 to 100.

    Returns:
        `apps`: each one's `id`, `name`, `url`, `owner_id`, `created_at` and
        `updated_at`; and `next_before_id`, set while there is another page.
    """
    async with build_client(workspace_id, project_id) as client:
        listed = await read_sdk_errors(client.apps.list(project_id, before_id, limit))
    return _shown(listed)


@mcp_server.tool(title="Get app", annotations=READS)
async def get_app(workspace_id: int, app_id: int) -> dict[str, JsonValue]:
    """Read one app and the address viewers open it at.

    Args:
        workspace_id: Which workspace the app is in.
        app_id: Which app, as `list_apps` lists it.

    Returns:
        The app (`id`, `project_id`, `name`, `url`, `owner_id`, `created_at`,
        `updated_at`) and `link`: the address to give the user. It opens for a
        viewer only once a version is published.
    """
    async with build_client(workspace_id) as client:
        app = await read_sdk_errors(client.apps.get(app_id), NO_SUCH_APP.format(app_id))
        link = app_link(client.base_url, app["url"])
    return {**_shown(app), "link": link}


@mcp_server.tool(title="Create app", annotations=CHANGES)
async def create_app(workspace_id: int, project_id: int, name: str) -> dict[str, JsonValue]:
    """Create an empty app in a project. `push_app` or `build_app` then puts something in it.

    Args:
        workspace_id: Which workspace the project is in.
        project_id: Which project to create it in.
        name: The app's name, 1 to 120 characters.

    Returns:
        The app: `id` (what the other app tools take as `app_id`), `name` and `url`.
    """
    async with build_client(workspace_id, project_id) as client:
        made = await read_sdk_errors(client.apps.create(name, project_id))
    return _shown(made)


@mcp_server.tool(title="Push app version", annotations=CHANGES)
async def push_app(
    workspace_id: int,
    app_id: int,
    files: list[dict[str, str]],
    manifest: dict[str, JsonValue] | None = None,
) -> dict[str, JsonValue]:
    """Push files as the app's next version. Nothing changes for viewers until `publish_app`.

    Args:
        workspace_id: Which workspace the app is in.
        app_id: Which app, as `list_apps` lists it.
        files: The app's files, each `path` (relative, such as `index.html` or
            `js/app.js`) and `content`. `index.html` is required. Add `encoding`
            "base64" for a binary file such as an image; the default is "utf-8".
            `content_type` is guessed from the path when left out. At most 10 MiB.
        manifest: What the app reads, writes and runs, as `mammoth-app.json` holds it.
            Needed in effect: a manifest that declares nothing is refused.

    Returns:
        The new version: `app_id`, `number`, `manifest`, `created_by` and `created_at`.
    """
    async with build_client(workspace_id) as client:
        pushed = await read_sdk_errors(
            client.apps.push_version(app_id, files, dict(manifest or {})),
            NO_SUCH_APP.format(app_id),
        )
    return _shown(pushed)


@mcp_server.tool(title="Publish app", annotations=DESTRUCTIVE_OUTSIDE)
async def publish_app(
    workspace_id: int, app_id: int, number: int | None = None
) -> dict[str, JsonValue]:
    """Publish a version of an app: viewers who open its link get this version from now on.

    Ask the user first: publishing replaces what viewers see.

    Args:
        workspace_id: Which workspace the app is in.
        app_id: Which app, as `list_apps` lists it.
        number: Which version, as `push_app` reports it. Leave out for the latest, which is
            what `build_app` made.

    Returns:
        The publication, and `link`: the address to give the user.
    """
    async with build_client(workspace_id) as client:
        app = await read_sdk_errors(client.apps.get(app_id), NO_SUCH_APP.format(app_id))
        published = await read_sdk_errors(client.apps.publish(app_id, number))
        link = app_link(client.base_url, app["url"])
    return {**_shown(published), "link": link}


@mcp_server.tool(title="Get app build", annotations=READS)
async def get_app_build(workspace_id: int, app_id: int, build_id: int) -> dict[str, JsonValue]:
    """Read one AI build of an app: how it stands and the version it made.

    Args:
        workspace_id: Which workspace the app is in.
        app_id: Which app, as `list_apps` lists it.
        build_id: Which build, as `build_app` reports it while it is still running.

    Returns:
        The build: `id`, `status`, `result_version` and `error`.
    """
    async with build_client(workspace_id) as client:
        build = await read_sdk_errors(client.apps.get_build(app_id, build_id))
    return _shown(build)


@mcp_server.tool(title="Build app with AI", annotations=CHANGES)
async def build_app(
    workspace_id: int,
    app_id: int,
    prompt: str,
    sources: list[dict[str, JsonValue]] | None = None,
    from_version: int | None = None,
) -> dict[str, JsonValue]:
    """Have Mammoth's AI build or change an app from a description, as a new version.

    Args:
        workspace_id: Which workspace the app is in.
        app_id: Which app, as `list_apps` lists it.
        prompt: What to build or change, in plain words.
        sources: The views the app may read, each `label` and `view_id`.
        from_version: The version to change. Leave out to build from scratch.

    Returns:
        The finished build: `id`, `status`, `result_version` (the version it made) and
        `error`. When the build is still running, `build_id`, `job_id` (null when the build has
        no job) and `next_step`: check a `job_id` with `get_job`, or the build with
        `get_app_build`.
    """
    async with build_client(workspace_id) as client:
        started = await read_sdk_errors(
            client.apps.start_build(app_id, prompt, sources, from_version),
            NO_SUCH_APP.format(app_id),
        )
        try:
            built = await read_sdk_errors(
                client.apps.follow_build(
                    app_id, started, timeout=max(1.0, min(BUILD_WAIT_SECONDS, seconds_left()))
                )
            )
        except ToolError as refused:
            # ``read_sdk_errors`` has already made the timeout a ToolError: its cause tells.
            if not isinstance(refused.__cause__, MammothJobTimeoutError):
                raise
            return {
                JobFields.JOB_ID: started["job_id"],
                "build_id": started["build_id"],
                "next_step": BUILD_STILL_RUNNING,
            }
    return _shown(built)
