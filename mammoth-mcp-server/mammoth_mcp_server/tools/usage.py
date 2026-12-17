"""The tool that says how much of the month's results a workspace has used."""

from ..cli_bridge import run_command
from ..sdk import JsonValue, own_workspace
from ..server import mcp_server
from ..tool_kinds import READS

#: The field every results meter carries; a server without the meter sends none.
METER_FIELD = "results_this_month"
NOT_AVAILABLE = (
    "Results usage is not available on this server yet: it does not report a results"
    " meter for this workspace."
)


@mcp_server.tool(title="Results usage this month", annotations=READS)
async def usage_get() -> dict[str, JsonValue]:
    """Say how many results this workspace has delivered this month, and its limits.

    Check it before a large read, or when a read was refused because the month's
    results are used. Reading it costs no results.

    Returns:
        `results_this_month`: results delivered so far. `results_allowance`: what the
        plan and its bonuses allow, null for no limit. `pause_point`: the count at
        which new results stop, null when none. `stop_at_limit`: true when the owner
        chose to stop at the plan instead of going past it. `paused` and `pause_reason`:
        whether results are stopped now, and why. The answer has more fields about
        pages and overage. When this server reports no results meter, `available` is
        false with a `note`.
    """
    workspace_id = own_workspace()
    found = await run_command(
        ["billing", "subscription", "get"], workspace_id=workspace_id, not_found=NOT_AVAILABLE
    )
    meter = found.get("results_info")
    if not isinstance(meter, dict) or METER_FIELD not in meter:
        return {"available": False, "note": NOT_AVAILABLE}
    return {"available": True, **meter}
