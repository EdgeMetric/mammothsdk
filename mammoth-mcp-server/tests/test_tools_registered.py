"""Which tools a client is offered."""

from unittest.mock import patch

import pytest
from mammoth_cli.commands.registry import HANDLERS
from mcp.server.mcpserver.exceptions import ToolError

from mammoth_mcp_server.cli_bridge import TOOL_COMMANDS, TOOL_FOR_COMMAND, as_tool_hint
from mammoth_mcp_server.server import mcp_server, register_tools

from .helpers import WORKSPACE, a_fake_api, as_caller, call_tool, run

TOOLS = {
    "add_dataset_from_connection",
    "add_export",
    "add_transformations",
    "aggregate_data",
    "build_workflow",
    "check_upload",
    "connect_source",
    "create_automation",
    "create_dashboard",
    "create_folder",
    "create_project",
    "create_view",
    "create_workflow",
    "delete_automation",
    "delete_dashboard",
    "delete_export",
    "delete_file",
    "delete_transformation_step",
    "delete_views",
    "delete_workflow",
    "download_view",
    "draft_workflow",
    "edit_dashboard",
    "edit_export",
    "edit_transformation_step",
    "extract_sheets",
    "find_new_connection",
    "find_new_datasets",
    "find_workflow_template",
    "generate_dashboard",
    "get_automation",
    "get_dashboard",
    "get_data",
    "get_dataset",
    "get_export",
    "get_file",
    "get_help",
    "get_job",
    "get_pipeline",
    "get_schema",
    "get_view",
    "get_workflow",
    "interpret_file",
    "list_automations",
    "list_connections",
    "list_connectors",
    "list_dashboards",
    "list_datasets",
    "list_exports",
    "list_files",
    "list_projects",
    "list_tables",
    "list_trash",
    "list_views",
    "list_workflows",
    "list_workspaces",
    "load_sample",
    "manage_draft",
    "preview_query",
    "preview_transformation",
    "propose_workflow_changes",
    "publish_dashboard",
    "query_sql",
    "rename",
    "request_upload",
    "review_unreadable_rows",
    "run_pipeline",
    "run_workflow",
    "save_workflow",
    "set_file_settings",
    "set_workflow_trigger",
    "undo",
    "unlock_file",
    "update_automation",
    "upload_file",
    "whoami",
    "usage_get",
}


def test_the_server_offers_exactly_these_tools() -> None:
    # A tool dropped by a bad import would otherwise go unnoticed: the server
    # still starts, with one tool fewer.
    register_tools()

    # `query_sql` waits on its server release: it is offered once the pinned spec has the route.
    with patch("mammoth_cli.manifest.loader.server_status", return_value="served"):
        assert {tool.name for tool in run(mcp_server.list_tools())} == TOOLS
    # Each tool names the CLI commands it runs (none for an MCP-only tool), and the CLI has them.
    assert set(TOOL_COMMANDS) == TOOLS
    missing = {c for commands in TOOL_COMMANDS.values() for c in commands} - set(HANDLERS)
    assert missing == set()


def test_a_cli_hint_names_tools_a_model_can_call_not_commands_it_cannot() -> None:
    assert set(TOOL_FOR_COMMAND) <= set(HANDLERS)
    assert set(TOOL_FOR_COMMAND.values()) <= TOOLS
    hint = as_tool_hint("List the datasets with `mammoth dataset list --project 3`.")
    assert hint == "List the datasets with the list_datasets tool."
    # A command no tool runs, or a flag, is left out rather than passed on.
    assert as_tool_hint('Describe the goal: mammoth how "GOAL"') == ""
    assert as_tool_hint("Pass --yes to go on.") == ""
    assert as_tool_hint("Check the column names.") == "Check the column names."


def test_a_tool_that_builds_a_client_without_a_workspace_still_acts_as_the_caller() -> None:
    # `list_workspaces` is the one tool that builds its client with no workspace,
    # because its route is absolute. The caller's token still has to ride on it.
    with a_fake_api() as api, as_caller():
        api.answer("GET", f"/workspaces/{WORKSPACE}", {"id": WORKSPACE, "name": "Home"})
        listed = call_tool("list_workspaces")

    [request] = api.sent("GET", f"/workspaces/{WORKSPACE}")
    assert listed["workspaces"] == [{"id": WORKSPACE, "name": "Home"}]
    assert request.headers["authorization"].startswith("Bearer mm_")


def test_no_tool_takes_an_argument_it_does_not_name() -> None:
    # A model that guesses a parameter must be told, not have it dropped while
    # the call reports success.
    register_tools()

    for tool in run(mcp_server.list_tools()):
        assert tool.input_schema.get("additionalProperties") is False, tool.name


def test_an_unknown_argument_is_refused_with_the_accepted_ones_and_nothing_is_sent() -> None:
    with a_fake_api() as api, as_caller():
        api.answer("GET", f"/workspaces/{WORKSPACE}/projects", [])
        with pytest.raises(ToolError) as refused:
            call_tool("list_projects", workspace_id=WORKSPACE, append_to_ds_id=315779)

    assert "append_to_ds_id" in str(refused.value)
    assert "accepted: workspace_id" in str(refused.value)
    assert api.sent("GET", f"/workspaces/{WORKSPACE}/projects") == []


def test_a_known_argument_still_works_after_the_check() -> None:
    register_tools()
    register_tools()  # twice: the check must not stack or break the tools

    with a_fake_api() as api, as_caller():
        api.answer("GET", f"/workspaces/{WORKSPACE}", {"id": WORKSPACE, "name": "Home"})
        listed = call_tool("list_workspaces")

    assert listed["workspaces"] == [{"id": WORKSPACE, "name": "Home"}]


READ_ONLY = {
    "aggregate_data",
    "check_upload",
    "connect_source",
    "draft_workflow",
    "find_new_connection",
    "find_new_datasets",
    "find_workflow_template",
    "get_automation",
    "get_dashboard",
    "get_data",
    "get_dataset",
    "get_export",
    "get_file",
    "get_help",
    "get_job",
    "get_pipeline",
    "get_schema",
    "get_view",
    "get_workflow",
    "list_automations",
    "list_connections",
    "list_connectors",
    "list_dashboards",
    "list_datasets",
    "list_exports",
    "list_files",
    "list_projects",
    "list_tables",
    "list_trash",
    "list_views",
    "list_workflows",
    "list_workspaces",
    "preview_transformation",
    "query_sql",
    "whoami",
    "usage_get",
}
# Deletes, sends rows out, publishes, sets something to run, or throws data away.
DESTRUCTIVE = {
    "add_dataset_from_connection",
    "add_export",
    "build_workflow",
    "create_automation",
    "delete_automation",
    "delete_dashboard",
    "delete_export",
    "delete_file",
    "delete_transformation_step",
    "delete_views",
    "delete_workflow",
    "edit_dashboard",
    "edit_export",
    "edit_transformation_step",
    "manage_draft",
    "preview_query",
    "publish_dashboard",
    "request_upload",
    "review_unreadable_rows",
    "run_pipeline",
    "run_workflow",
    "save_workflow",
    "set_workflow_trigger",
    "undo",
    "update_automation",
    "upload_file",
}


def offered() -> dict[str, object]:
    register_tools()
    return {tool.name: tool for tool in run(mcp_server.list_tools())}


OUTSIDE_THE_WORKSPACE = {
    "add_dataset_from_connection",
    "add_export",
    "add_transformations",
    "build_workflow",
    "create_automation",
    "delete_transformation_step",
    "download_view",
    "edit_dashboard",
    "edit_export",
    "edit_transformation_step",
    "list_tables",
    "manage_draft",
    "preview_query",
    "publish_dashboard",
    "run_pipeline",
    "run_workflow",
    "save_workflow",
    "set_workflow_trigger",
    "undo",
    "update_automation",
}


def test_every_tool_sets_every_hint_a_directory_requires() -> None:
    for name, tool in offered().items():
        annotations = tool.annotations  # type: ignore[attr-defined]
        assert isinstance(annotations.read_only_hint, bool), name
        assert isinstance(annotations.destructive_hint, bool), name
        assert annotations.open_world_hint == (name in OUTSIDE_THE_WORKSPACE), name


def test_every_tool_says_whether_it_changes_anything() -> None:
    # A client treats a tool with no annotations as one that may do anything.
    for name, tool in offered().items():
        annotations = tool.annotations  # type: ignore[attr-defined]
        assert annotations is not None, name
        read_only = annotations.read_only_hint is True
        assert read_only == (name in READ_ONLY), name
        if not read_only:
            assert annotations.destructive_hint == (name in DESTRUCTIVE), name


def test_tools_that_send_data_out_or_publish_say_to_ask_the_user_first() -> None:
    tools = offered()
    for name in (
        "add_export",
        "publish_dashboard",
        "create_automation",
        "preview_query",
        "add_dataset_from_connection",
        "build_workflow",
        "run_workflow",
        "set_workflow_trigger",
        "delete_workflow",
        "save_workflow",
    ):
        assert "Ask the user first" in tools[name].description, name  # type: ignore[attr-defined]


def test_every_tool_carries_a_title() -> None:
    """Claude's connector directory shows a title per tool, and falls back to
    the bare function name without one. A title is what a user reads when they
    decide whether to allow a call, so every tool owes one."""
    register_tools()

    missing = sorted(tool.name for tool in run(mcp_server.list_tools()) if not tool.title)

    assert missing == []


def test_a_title_reads_as_a_label_not_a_sentence() -> None:
    """Titles sit in a list in the client's UI: short, capitalised, no full stop."""
    register_tools()

    for tool in run(mcp_server.list_tools()):
        assert tool.title is not None
        assert tool.title[0].isupper(), tool.name
        assert not tool.title.endswith("."), tool.name
        assert len(tool.title) <= 40, tool.name


# A tool that does several jobs hides all but one behind a short name. A client
# that loads tools by searching their words, and a model picking from a list,
# find the rest only in the title and the description's first line.
FOLDED_JOBS = {
    "delete_views": ("views", "dataset"),
    "rename": ("project", "dataset", "view"),
    "set_file_settings": ("date format", "delimiter", "header"),
    "undo": ("trash", "roll back"),
    "get_pipeline": ("steps", "versions"),
    "get_schema": ("transformation", "export", "automation"),
    "edit_dashboard": ("rename", "tags", "embed"),
    "get_dashboard": ("numbers", "embed"),
    "list_dashboards": ("tags",),
}


@pytest.mark.parametrize("name", sorted(FOLDED_JOBS))
def test_a_tool_with_several_jobs_names_each_up_front(name: str) -> None:
    tool = offered()[name]
    title = (tool.title or "").lower()  # type: ignore[attr-defined]
    first_line = (tool.description or "").splitlines()[0].lower()  # type: ignore[attr-defined]
    # The title is a label in a list, capped at 40 characters: it names one job.
    assert any(job in title for job in FOLDED_JOBS[name]), name
    for job in FOLDED_JOBS[name]:
        assert job in first_line, (name, job)


@pytest.mark.parametrize(
    "tool", ["list_connectors", "list_projects", "list_datasets", "list_views", "list_files"]
)
def test_a_list_tool_shows_the_api_cap_in_its_schema(tool: str) -> None:
    """A model that cannot see the cap asks for more, and the API refuses it."""
    register_tools()
    listed = run(mcp_server.list_tools())
    schema = next(one for one in listed if one.name == tool).input_schema

    assert schema["properties"]["limit"]["maximum"] == 100
    assert schema["properties"]["limit"]["minimum"] == 1
