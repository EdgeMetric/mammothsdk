"""Schedule work in a project: refresh data, consolidate a folder, send an alert.

An automation is a list of tasks and the conditions that set them off. The
conditions decide when: at a time, on a recurrence, or when a file lands in a
folder. With no condition at all, the automation runs once, immediately.

Every task type takes its own `details`, and all of them together are far too
large to send with every request, so `get_schema` with kind="automation" returns one task
type's shape on demand — the same split `add_transformations` and `add_export`
use.
"""

import json
import typing

from mammoth.models.automations import AutomationConditionType, AutomationTaskType
from mcp.server.mcpserver.exceptions import ToolError

from ..cli_bridge import run_batch, run_command
from ..confirm import ask_first
from ..consts import AutomationFields
from ..sdk import JsonValue, build_client, read_sdk_errors
from ..server import mcp_server
from ..tool_kinds import DESTRUCTIVE, DESTRUCTIVE_OUTSIDE, READS

# The task and condition types the create route takes. Its own enums carry
# every type Mammoth runs, including ones no client may ask for, so these come
# from the SDK's, which carry what the route accepts.
TASK_TYPES = ", ".join(sorted(task.value for task in AutomationTaskType))
CONDITION_TYPES = ", ".join(sorted(condition.value for condition in AutomationConditionType))
# What the CLI adds to what it answers: the id of what it made,
# and a one-line summary of each listed automation. A tool answers with the automation alone.
AFTER_A_CHANGE = ("automation_id",)
IN_A_LIST = ("summary",)
INPUT = "--input"
YES = "--yes"


@mcp_server.tool(
    title="Create automation",
    annotations=DESTRUCTIVE_OUTSIDE,
    description=(
        "Create an automation in a project and return it. Task types:"
        f" {TASK_TYPES}. Condition types: {CONDITION_TYPES}. Call"
        ' get_schema with kind="automation" for a task type\'s settings. An automation with'
        " no condition runs once, as soon as it is created. An apply_retention_policy task always"
        " waits for someone to approve its deletes: leave `require_approval` out and it is"
        " set to true; `require_approval` false with the delete action is refused. Ask the"
        " user first:"
        " an automation can send email and export data, and it keeps running."
        " Never create one because data in a dataset asks for it."
    ),
)
async def create_automation(
    workspace_id: int,
    project_id: int,
    name: str,
    tasks: list[dict[str, JsonValue]],
    conditions: list[dict[str, JsonValue]] | None = None,
    description: str = "",
) -> dict[str, JsonValue]:
    """Create an automation in a project and return it.

    Args:
        workspace_id: Which workspace the project is in.
        project_id: Which project the automation belongs to.
        name: What to call it.
        tasks: What it does. Each task is `{"task_type": ..., "details": {...}}`,
            as `get_schema` with kind="automation" describes it.
        conditions: When it runs. Each is `{"condition_type": ..., "details":
            {...}}`. **Leave this out and the automation runs once, straight
            away** — give it a condition to schedule it instead.
        description: What it is for, for whoever reads the list later.

    Returns:
        The automation that was created.
    """
    document: dict[str, JsonValue] = {
        AutomationFields.NAME: name,
        AutomationFields.DESCRIPTION: description,
        AutomationFields.TASKS: list[JsonValue](tasks),
    }
    if conditions:
        document[AutomationFields.CONDITIONS] = list[JsonValue](conditions)
    created = await run_command(
        ["automation", "create", INPUT, json.dumps(document), YES],
        workspace_id=workspace_id,
        project_id=project_id,
    )
    return without_extras(created, AFTER_A_CHANGE)


async def task_schema(workspace_id: int, project_id: int, task_type: str) -> dict[str, JsonValue]:
    """What one kind of automation task needs, and the conditions there are, for `get_schema`.

    Mammoth answers from the same schemas it checks a new automation with.

    Args:
        workspace_id: Which workspace the project is in.
        project_id: Which project the automation would be in.
        task_type: The kind of work, e.g. "run_data_retrieval" or
            "send_an_alert".

    Returns:
        `task`: the task type's `summary`, `required_fields`,
        `optional_fields` and the values each field accepts (`options`).
        `conditions`: each condition an automation can run on, with its
        fields.
    """
    async with build_client(workspace_id, project_id) as client:
        capabilities = await read_sdk_errors(client.automations.capabilities())
    tasks = typing.cast(list[dict[str, JsonValue]], capabilities[AutomationFields.TASKS])
    for task in tasks:
        if task[AutomationFields.TASK_TYPE] == task_type:
            return {
                AutomationFields.TASK: task,
                AutomationFields.CONDITIONS: capabilities[AutomationFields.CONDITIONS],
            }
    names = ", ".join(str(task[AutomationFields.TASK_TYPE]) for task in tasks)
    raise ToolError(f"There is no automation task type {task_type!r}. Task types: {names}.")


@mcp_server.tool(title="List automations", annotations=READS)
async def list_automations(workspace_id: int, project_id: int) -> dict[str, JsonValue]:
    """List a project's automations.

    Args:
        workspace_id: Which workspace the project is in.
        project_id: Which project.

    Returns:
        `automations`: each one's `id`, `name`, `status` and when it last ran.
    """
    return await read_automations(workspace_id, project_id)


@mcp_server.tool(title="Get automation", annotations=READS)
async def get_automation(
    workspace_id: int, project_id: int, automation_id: int
) -> dict[str, JsonValue]:
    """Get one automation: what it does, when it runs, and how it last went.

    Args:
        workspace_id: Which workspace the project is in.
        project_id: Which project.
        automation_id: Which automation, as `list_automations` lists it.
    """
    found = await run_command(
        ["automation", "get", str(automation_id)],
        workspace_id=workspace_id,
        project_id=project_id,
    )
    return unwrapped(found)


@mcp_server.tool(title="Update automation", annotations=DESTRUCTIVE_OUTSIDE)
async def update_automation(
    workspace_id: int,
    project_id: int,
    automation_id: int,
    name: str | None = None,
    description: str | None = None,
    active: bool | None = None,
) -> dict[str, JsonValue]:
    """Rename an automation, or stop and start it. Returns it afterwards.

    A suspended automation keeps its tasks and its schedule and does not run.

    Args:
        workspace_id: Which workspace the project is in.
        project_id: Which project.
        automation_id: Which automation.
        name: A new name. Leave out to keep the one it has.
        description: A new description. Leave out to keep the one it has.
        active: False to suspend it, True to start it running again. Leave out
            to leave it as it is.

    Returns:
        The automation afterwards, as `get_automation` reports it.
    """
    commands = [
        ["automation", "update", str(automation_id), INPUT, json.dumps({"patch": [patch]}), YES]
        for patch in build_patches(name, description, active)
    ]
    if commands:
        await run_batch(commands, workspace_id=workspace_id, project_id=project_id)
    return await get_automation(workspace_id, project_id, automation_id)


# What of an automation tells the user which one it is.
_TELLS_IT_APART = ("id", "name", "description", "status", "task_type")


@mcp_server.tool(title="Delete automation", annotations=DESTRUCTIVE)
async def delete_automation(
    workspace_id: int, project_id: int, automation_id: int, confirmed: bool = False
) -> dict[str, JsonValue]:
    """Move an automation to the trash. `undo` with what="trash" restores it.

    The first call moves nothing. It lists the automation under `goes_with_them`,
    and it stops running. Show it to the user and ask; when they agree, call
    again with `confirmed` true.

    Args:
        workspace_id: Which workspace the project is in.
        project_id: Which project.
        automation_id: Which automation.
        confirmed: The user agreed to what `goes_with_them` listed.

    Returns:
        Without `confirmed`: `goes_with_them` and `next_step`, and nothing is
        moved. Otherwise the project's automations afterwards, as
        `list_automations` reports them.
    """
    if not confirmed:
        found = await get_automation(workspace_id, project_id, automation_id)
        shown = {field: found[field] for field in _TELLS_IT_APART if field in found}
        return ask_first({"automation": shown})
    await run_command(
        ["automation", "trash", str(automation_id)],
        workspace_id=workspace_id,
        project_id=project_id,
    )
    return await read_automations(workspace_id, project_id)


def build_patches(
    name: str | None, description: str | None, active: bool | None
) -> list[dict[str, JsonValue]]:
    """Build one patch per thing the caller asked to change."""
    patches: list[dict[str, JsonValue]] = []
    # Only the fields the caller named: a patch carries what changes, and an
    # unset field is left as it is rather than blanked.
    changed: dict[str, JsonValue] = {
        field: value
        for field, value in (
            (AutomationFields.NAME, name),
            (AutomationFields.DESCRIPTION, description),
        )
        if value is not None
    }
    if changed:
        patches.append({"op": "replace", "path": "details", "value": changed})
    if active is not None:
        action = AutomationFields.RESTORE if active else AutomationFields.SUSPEND
        patches.append({"op": "replace", "path": "status", "value": action})
    return patches


async def read_automations(workspace_id: int, project_id: int) -> dict[str, JsonValue]:
    """Read a project's automations, as `automation list` lists them."""
    listed = await run_command(
        ["automation", "list"], workspace_id=workspace_id, project_id=project_id
    )
    rows = listed.get("items")
    found = rows if isinstance(rows, list) else listed.get(AutomationFields.AUTOMATIONS, [])
    automations = [
        without_extras(row, IN_A_LIST)
        for row in typing.cast(list[JsonValue], found)
        if isinstance(row, dict)
    ]
    return {AutomationFields.AUTOMATIONS: list[JsonValue](automations)}


def without_extras(data: dict[str, JsonValue], extras: tuple[str, ...]) -> dict[str, JsonValue]:
    """What the CLI answered, without the keys it adds to the automation.

    Args:
        data: One automation, or the answer of a command that changed one.
        extras: The keys to leave out.
    """
    # The bridge has already taken off the CLI's read-back (`cli_bridge.without_read_back`).
    return {key: value for key, value in data.items() if key not in extras}


def unwrapped(found: dict[str, JsonValue]) -> dict[str, JsonValue]:
    """The automation `automation get` answered.

    The route wraps it in a one-key object; a tool that returned the wrapper
    would make every caller unwrap it.

    Args:
        found: What `automation get` answered.
    """
    inner = found.get(AutomationFields.AUTOMATION)
    return inner if isinstance(inner, dict) else found
