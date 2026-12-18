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
    pandas. The link is signed and stops working after a while. The link leaves Mammoth:
    anyone who holds it can fetch the file until it stops working.

    Args:
        workspace_id: Which workspace the view is in.
        project_id: Which project the view is in.
        dataset_id: Which dataset the view belongs to.
        view_id: Which view.
        file_type: `parquet` (the default), `csv`, `xlsx`, `json`, `ndjson`, `xml` or `yaml`.

    Returns:
        `url`: the signed link to the file. `file_type`: the format made.
    """
    async with build_client(workspace_id, project_id) as client:
        made = await read_sdk_errors(
            client.exports.to_file_url(
                view_id, file_type, timeout=max(1, int(seconds_left())), dataset_id=dataset_id
            )
        )
        # The file is already written, so the export that made it is not kept: it would
        # add one more row to the view's export list on every call.
        note = await _drop_temporary_export(client, view_id, dataset_id, made.get("trigger_id"))
    answer: dict[str, JsonValue] = {"url": made["url"], "file_type": file_type}
    if note:
        answer["note"] = note
    return answer


async def _drop_temporary_export(
    client: MammothClient, view_id: int, dataset_id: int, export_id: int | None
) -> str | None:
    """Delete the export `to_file_url` made, or say why it stays; the link still works."""
    if export_id is None:
        return "Mammoth did not name the export made for this file, so it was left on the view."
    try:
        await client.exports.delete(view_id, export_id, dataset_id=dataset_id)
    except MammothError as refused:
        return f"The export made for this file (id {export_id}) stays on the view: {refused}"
    return None
