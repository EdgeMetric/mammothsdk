"""Hand a view's rows to the user as a file they can fetch: Parquet, CSV and the like."""

from mammoth.api.exports import DownloadFileType
from mammoth.client import MammothClient
from mammoth.exceptions import MammothError

from ..deadline import seconds_left
from ..sdk import JsonValue, build_client, read_sdk_errors
from ..server import mcp_server
from ..tool_kinds import CHANGES_OUTSIDE


@mcp_server.tool(title="Download a view as a file", annotations=CHANGES_OUTSIDE)
async def download_view(
    workspace_id: int,
    project_id: int,
    dataset_id: int,
    view_id: int,
    file_type: DownloadFileType = "parquet",
) -> dict[str, JsonValue]:
    """Make a file of a view's rows and return a link the user can fetch it from.

    Use `parquet` to hand the rows to a tool that reads Parquet, such as DuckDB or
    pandas. The link is not signed: its file name is a long random string, and Mammoth
    deletes the file about 7 days after it is made. Anyone who holds the link can fetch
    the file until then, so share it only with people who may see these rows.

    Args:
        workspace_id: Which workspace the view is in.
        project_id: Which project the view is in.
        dataset_id: Which dataset the view belongs to.
        view_id: Which view.
        file_type: `parquet` (the default), `csv`, `xlsx`, `json`, `ndjson`, `xml` or `yaml`.

    Returns:
        `url`: the link to the file. `file_type`: the format made.
    """
    async with build_client(workspace_id, project_id) as client:
        made = await read_sdk_errors(
            client.exports.to_file_url(
                view_id, file_type, timeout=max(1, int(seconds_left())), dataset_id=dataset_id
            )
        )
        # A one-off file export saves nothing on the view; when the server did save one
        # (it named it), delete it so calls do not pile up rows in the view's export list.
        note = await _drop_temporary_export(client, view_id, dataset_id, made.get("trigger_id"))
    answer: dict[str, JsonValue] = {"url": made["url"], "file_type": file_type}
    if note:
        answer["note"] = note
    return answer


async def _drop_temporary_export(
    client: MammothClient, view_id: int, dataset_id: int, export_id: int | None
) -> str | None:
    """Delete the export `to_file_url` saved on the view, if it saved one, or say why it
    stays; the link works either way."""
    if export_id is None:
        return None
    try:
        await client.exports.delete(view_id, export_id, dataset_id=dataset_id)
    except MammothError as refused:
        return f"The export made for this file (id {export_id}) stays on the view: {refused}"
    return None
