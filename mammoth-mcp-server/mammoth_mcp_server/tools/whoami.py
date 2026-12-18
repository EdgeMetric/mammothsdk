"""The tool that says who a connection acts as, and what it may touch."""

from mcp.server.mcpserver.exceptions import ToolError

from ..cli_bridge import run_command
from ..sdk import JsonValue, own_workspace
from ..server import mcp_server
from ..tool_kinds import READS

#: The fields of the signed-in person's record that `whoami` repeats.
PERSON_FIELDS = ("id", "email", "first_name", "last_name")


@mcp_server.tool(title="Who am I", annotations=READS)
async def whoami() -> dict[str, JsonValue]:
    """Say who this connection acts as, in which workspace, and what it may do.

    Read it first when a write is refused, or before telling the user what the
    connection can touch.

    Returns:
        `person`: the signed-in person's `id`, `email`, `first_name` and `last_name`.
        `workspace_id` and `plan`: the workspace and its plan name (null when
        Mammoth names none). `read_only`: true when the user granted this connection
        read access only, so every change is refused. `project_ids`: the only projects
        the connection may act in, or null when it is not limited to any.
        `connection` and `client`: what Mammoth calls the connection and the app that
        made it, when it says.
    """
    mine = own_workspace()
    scope = await run_command(["workspace", "current"], workspace_id=mine)
    person = await run_command(["user", "get"], workspace_id=mine)
    projects = scope.get("projects")
    return {
        "person": {key: person.get(key) for key in PERSON_FIELDS},
        "workspace_id": scope.get("id"),
        "plan": await _plan_name(mine),
        "read_only": bool(scope.get("read_only")),
        "project_ids": list(projects) if isinstance(projects, list) else None,
        "connection": scope.get("connection"),
        "client": scope.get("client"),
    }


async def _plan_name(workspace_id: int) -> JsonValue:
    """The workspace's current plan name from its subscription, or None when it names none."""
    try:
        found = await run_command(["billing", "subscription", "get"], workspace_id=workspace_id)
    except ToolError:
        return None
    plan = found.get("current_plan_new") or found.get("current_plan")
    return plan.get("name") if isinstance(plan, dict) else None
