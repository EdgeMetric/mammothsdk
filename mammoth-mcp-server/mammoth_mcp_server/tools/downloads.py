"""Hand a view's rows to the user as a file they can fetch: Parquet, CSV and the like."""

from mammoth.api.exports import DownloadFileType

from ..deadline import seconds_left
from ..sdk import JsonValue, build_client, read_sdk_errors
from ..server import mcp_server
from ..tool_kinds import CHANGES


@mcp_server.tool(title="Download a view as a file", annotations=CHANGES)
async def download_view(
    workspace_id: int,
    project_id: int,
    dataset_id: int,
    view_id: int,
    file_type: DownloadFileType = "parquet",
) -> dict[str, JsonValue]:
    """Make a file of a view's rows and return a link the user can fetch it from.

    Use `parquet` to hand the rows to a tool that reads Parquet, such as DuckDB or
    pandas. The link is signed and stops working after a while.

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
    return {"url": made["url"], "file_type": file_type}
