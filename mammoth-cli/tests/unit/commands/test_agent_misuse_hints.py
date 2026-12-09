"""Inputs the in-product agent got wrong in prod (week to 2026-12-08), each now answered locally.

Every case is one the agent sent: ``browse resources`` with ``folder`` and a column list as
``fields``; a field that belongs to another command; ``--full`` quoted into a ``schema get`` id;
discovery offering a dashboard command the app refuses; a Postgres-only function in an
``add-sql`` query; and an empty ``view data aggregate``.
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from mammoth import MammothAPIError

from mammoth_cli.commands import browse as browse_cmd
from mammoth_cli.commands import registry
from mammoth_cli.commands.capabilities import unsupported
from mammoth_cli.commands.capability import find_capabilities
from mammoth_cli.commands.schema import get_schema, schema_entries
from mammoth_cli.commands.schema.find import find_schemas
from mammoth_cli.commands.view import aggregate as aggregate_cmd
from mammoth_cli.commands.view_ops import transforms as view_transforms
from mammoth_cli.context.resolver import ExplicitLogin
from mammoth_cli.errors.envelope import CliError
from mammoth_cli.manifest.loader import load_commands
from mammoth_cli.runtime import embedded
from mammoth_cli.runtime.embed_scope import recipe_hidden_embedded, without_refused_commands
from mammoth_cli.runtime.intent_only import HAND_CRAFT_COMMANDS
from mammoth_cli.runtime.invocation import Invocation, ResourceRef
from mammoth_cli.runtime.strict import apply_input_aliases, validate_input_fields
from mammoth_cli.services.mapping import map_sdk_exception
from mammoth_cli.services.sql_check import explain_unknown_function
from mammoth_cli.services.testing import FakeMammothService
from mammoth_cli.testing import login_default_profile

_RESOURCES = "mammoth.api.browse.BrowseAPI.resources_list"
_SEARCH = "mammoth.api.browse.BrowseAPI.resources_search"
_LOGIN = ExplicitLogin(
    api_key=None, api_secret=None, api_token="jwt", server_prefix="box", headers={}
)
_DUCKDB_REFUSAL = "Catalog Error: Scalar Function with name initcap does not exist!"


@pytest.fixture(autouse=True)
def _env_auth(isolated_cli_config: Path) -> None:
    login_default_profile()


@pytest.fixture
def in_app() -> Iterator[None]:
    """Run the test as the in-product agent's embedded CLI."""
    token = embedded.enter(embedded.EmbeddedCall(login=_LOGIN))
    try:
        yield
    finally:
        embedded.leave(token)


def _inv(command_id: str, **overrides: object) -> Invocation:
    return Invocation(command_id=command_id, **overrides)  # type: ignore[arg-type]


def _input(tmp_path: Path, document: dict[str, Any]) -> str:
    path = tmp_path / "in.json"
    path.write_text(json.dumps(document), encoding="utf-8")
    return str(path)


# ── browse resources / search ──


@pytest.mark.parametrize(
    ("given", "sent"),
    [("dataset", "datasource"), ("folder", "label"), ("view", "dataview"), ("file", "file_object")],
)
def test_resources_names_each_resource_type_as_the_route_does(
    given: str, sent: str, fake_service: FakeMammothService, tmp_path: Path
) -> None:
    fake_service.responses[_RESOURCES] = {"resources": []}
    document = {"resource_type": f"{given},report"}
    browse_cmd.browse_resources(
        _inv("browse.resources", project=180, input_file=_input(tmp_path, document))
    )
    sent_kwargs = [kwargs for name, kwargs in fake_service.call_log if name == _RESOURCES]
    assert sent_kwargs[0]["resource_type"] == f"{sent},report"


def test_resources_names_a_folder_parent_as_the_route_does(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    fake_service.responses[_RESOURCES] = {"resources": []}
    document = {"parent_type": "folder", "parent_id": 5}
    browse_cmd.browse_resources(
        _inv("browse.resources", project=180, input_file=_input(tmp_path, document))
    )
    sent = [kwargs for name, kwargs in fake_service.call_log if name == _RESOURCES]
    assert sent[0]["parent_type"] == "label"


def test_resources_sends_any_other_parent_type_as_given(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    fake_service.responses[_RESOURCES] = {"resources": []}
    document = {"parent_type": "dataset", "parent_id": 5}
    browse_cmd.browse_resources(
        _inv("browse.resources", project=180, input_file=_input(tmp_path, document))
    )
    sent = [kwargs for name, kwargs in fake_service.call_log if name == _RESOURCES]
    assert sent[0]["parent_type"] == "dataset"


_HANDLERS = {
    "browse.resources": browse_cmd.browse_resources,
    "browse.search": browse_cmd.browse_search,
}


@pytest.mark.parametrize("command_id", sorted(_HANDLERS))
@pytest.mark.parametrize("fields", ["id,name", "name"])
def test_fields_other_than_a_detail_tier_is_refused_before_the_call(
    command_id: str, fields: str, fake_service: FakeMammothService, tmp_path: Path
) -> None:
    document = {"search": "x", "fields": fields}
    with pytest.raises(CliError) as excinfo:
        _HANDLERS[command_id](_inv(command_id, project=180, input_file=_input(tmp_path, document)))
    assert excinfo.value.code == "invalid_argument"
    assert excinfo.value.details == {"field": "fields", "accepted": ["minimal", "standard", "full"]}
    assert fake_service.call_log == []


@pytest.mark.parametrize("fields", ["minimal", "standard", "full"])
def test_a_detail_tier_as_fields_is_sent(
    fields: str, fake_service: FakeMammothService, tmp_path: Path
) -> None:
    fake_service.responses[_SEARCH] = {"resources": []}
    document = {"search": "x", "fields": fields}
    browse_cmd.browse_search(_inv("browse.search", input_file=_input(tmp_path, document)))
    assert fake_service.call_log == [(_SEARCH, {"search": "x", "fields": fields})]


# ── a field another command takes ──


def test_explore_takes_top_as_its_limit() -> None:
    document: dict[str, Any] = {"top": 5}
    apply_input_aliases("view.data.explore", document)
    assert document == {"limit": 5}


def test_a_condition_on_view_data_get_points_to_view_data_query() -> None:
    with pytest.raises(CliError) as excinfo:
        validate_input_fields("view.data.get", {"condition": {"column": "A"}})
    assert excinfo.value.code == "unknown_input_field"
    assert "mammoth view data query" in str(excinfo.value.hint)


def test_folder_ids_on_dataset_list_points_to_browse_resources() -> None:
    with pytest.raises(CliError) as excinfo:
        validate_input_fields("dataset.list", {"folder_ids": [3]})
    assert "mammoth browse resources" in str(excinfo.value.hint)
    assert '"parent_type": "folder"' in str(excinfo.value.hint)


# ── schema get / schema find ──


def test_a_flag_quoted_into_the_schema_get_id_is_the_flag() -> None:
    data, _ = registry._schema_get(_inv("schema.get", extra_args=["dataset.download-plan --full"]))
    assert data["errors"] == []
    assert data["schemas"] == [get_schema("dataset.download-plan")]


def _offered() -> dict[str, str]:
    """Each discovery command's answer for a dashboard write, as text."""
    return {
        "schema find": json.dumps(find_schemas("dashboard pages add")),
        "schema list": json.dumps(schema_entries()),
        "capability find": json.dumps(find_capabilities("dashboard pages add")),
    }


def test_discovery_in_app_leaves_out_the_refused_dashboard_writes(in_app: None) -> None:
    for command, answer in _offered().items():
        assert "dashboard.pages.add" not in answer, command


_DASHBOARD_RECIPE = {"run": [{"cmd": "dashboard pages add"}]}


def test_a_recipe_that_runs_a_refused_dashboard_write_is_hidden_in_app(in_app: None) -> None:
    assert recipe_hidden_embedded(_DASHBOARD_RECIPE)


def test_the_same_recipe_is_shown_outside_the_app() -> None:
    assert not recipe_hidden_embedded(_DASHBOARD_RECIPE)


def test_discovery_outside_the_app_still_lists_them() -> None:
    for command, answer in _offered().items():
        assert "dashboard.pages.add" in answer, command


# ── text that sends the agent to a refused command ──


def _spellings(command_id: str) -> list[str]:
    """Every way a command can be written in a note, lower case: id, words, hyphen as space.

    Args:
        command_id: A dotted command id.

    Returns:
        The distinct spellings, sorted.
    """
    words = command_id.replace(".", " ")
    return sorted({command_id, words, words.replace("-", " ")})


def _is_name_part(char: str) -> bool:
    """Whether ``char`` would make a match a part of a longer name (``save-draft``, ``x_save``).

    Args:
        char: A single character, or an empty string at the end of the text.

    Returns:
        True for a letter, a digit, ``_`` or ``-``.
    """
    return bool(char) and (char.isalnum() or char in "_-")


def _named_refused(text: str) -> set[str]:
    """The hand-crafting commands a text names, found with plain string operations.

    Independent of the filter under test: the text is lower-cased and every run of whitespace
    (and a JSON-escaped ``\\n``) is one space, then each spelling of each command is looked up
    with ``str.find`` and kept only when it is a whole name: no name character before it, none
    after it, and no ``.word`` after it either.

    Args:
        text: Any served text.

    Returns:
        The ids of the refused commands the text names.
    """
    flat = " ".join(text.lower().replace("\\n", " ").split())
    found = set()
    for command_id in HAND_CRAFT_COMMANDS:
        for spelling in _spellings(command_id):
            at = flat.find(spelling)
            while at != -1:
                before = flat[at - 1] if at else " "
                after = flat[at + len(spelling) :]
                longer = _is_name_part(after[:1]) or (after[:1] == "." and after[1:2].isalnum())
                if not (_is_name_part(before) or before == ".") and not longer:
                    found.add(command_id)
                at = flat.find(spelling, at + 1)
    return found


def _restricted_records() -> list[dict[str, Any]]:
    """Records of a command the app runs whose ``known_restrictions`` name a refused command."""
    return [
        record
        for record in load_commands()
        if record.get("disposition") != "alias"
        and record["command_id"] not in HAND_CRAFT_COMMANDS
        and _named_refused(str(record.get("known_restrictions") or ""))
    ]


@pytest.mark.parametrize(
    ("text", "kept"),
    [
        ("Use dashboard canvas save to write it.", ""),
        ("Use dashboard.canvas.save to write it.", ""),
        ("Use mammoth dashboard canvas save to write it.", ""),
        ("Use `mammoth dashboard canvas save`. Say it in a sentence.", "Say it in a sentence."),
        ("Reads a board. Then dashboard pages add. Done.", "Reads a board. Done."),
        ("Say it in a sentence; use dashboard canvas save for units.", "Say it in a sentence."),
        ("Use dashboard canvas save first; then read it back.", "then read it back."),
        (
            "Reads a board; dashboard pages add writes one; lists pages.",
            "Reads a board; lists pages.",
        ),
        ("Use it (e.g. dashboard canvas save) for units. Read it.", "Read it."),
        (
            'Body {"note": "dashboard canvas save. then x"}. Done.',
            "Done.",
        ),
        (
            'Body {"note": "x. y"}; use dashboard canvas save. Done.',
            'Body {"note": "x. y"}. Done.',
        ),
        (
            "Takes 1.5 s. Run dashboard chat edit. It is fast.",
            "Takes 1.5 s. Run dashboard chat edit. It is fast.",
        ),
        (
            "Read it; dashboard canvas save-draft is another command.",
            "Read it; dashboard canvas save-draft is another command.",
        ),
        ("Read the dashboard canvas saved earlier.", "Read the dashboard canvas saved earlier."),
        ("See dashboard.canvas.save.x for more.", "See dashboard.canvas.save.x for more."),
        ("A board. dashboard create-blank is for authoring by hand.", "A board."),
        ("Nothing to drop here.", "Nothing to drop here."),
        # A name in any case, or wrapped over lines, is still the name.
        ("Dashboard canvas save writes a canvas by hand. Read it.", "Read it."),
        ("Use DASHBOARD CANVAS SAVE now. Fine.", "Fine."),
        ("Use dashboard\ncanvas save to write. Read it.", "Read it."),
        ("Use dashboard   canvas\tsave to write. Read it.", "Read it."),
        ("Use dashboard create blank by hand. Read it.", "Read it."),
        # An opener that never closes on its line swallows nothing after it.
        (
            "First (see below. Then dashboard canvas save. Last sentence stays.",
            "First (see below. Last sentence stays.",
        ),
        (
            'Say "x. Use dashboard canvas save. Then more.',
            'Say "x. Then more.',
        ),
        (
            'Say "x. Use dashboard canvas save. Real info about the 5" screen. More.',
            'Say "x. Real info about the 5" screen. More.',
        ),
        # A line that starts a list item ends the clause before it.
        (
            "Do A.\n- use dashboard pages add\n- do B\n- do C",
            "Do A.\n- do B\n- do C",
        ),
        ("Do A\n1. use dashboard pages add\n2. do B", "Do A\n2. do B"),
        # Backticks hold a unit: a ``;`` inside them splits nothing.
        ("Use `a; b dashboard canvas save; c` for it. Done.", "Done."),
        ("Use `a; b` for it; dashboard canvas save too. Done.", "Use `a; b` for it. Done."),
        # A list number written inline goes with its item.
        (
            "Steps: 1. Read the board. 2. Use dashboard canvas save. 3. Verify it.",
            "Steps: 1. Read the board. 3. Verify it.",
        ),
        # A number after a colon is a value: its sentence ends there and stays.
        ("Limit: 10. Use dashboard canvas save for more. Done.", "Limit: 10. Done."),
        ("Max rows: 10. Use dashboard canvas save for more.", "Max rows: 10."),
        # A first list number after a colon goes with its item, not with the colon.
        ("Steps: 1. Use dashboard canvas save. 2. Read the board.", "2. Read the board."),
    ],
)
def test_a_clause_naming_a_refused_command_is_dropped_in_app(
    in_app: None, text: str, kept: str
) -> None:
    assert without_refused_commands(text) == kept


def test_a_clause_naming_a_refused_command_is_kept_outside_the_app() -> None:
    for text in (
        "Use dashboard canvas save to write it.",
        "Use dashboard.canvas.save to write it.",
        "Use mammoth dashboard canvas save to write it. Read it.",
    ):
        assert without_refused_commands(text) == text


def test_the_text_keeps_the_whitespace_it_ended_with_in_app(in_app: None) -> None:
    assert without_refused_commands("Read it. Use dashboard canvas save.\n") == "Read it.\n"


@pytest.mark.parametrize(
    ("text", "named"),
    [
        ("Use dashboard canvas save.", {"dashboard.canvas.save"}),
        ("Ends with dashboard canvas save", {"dashboard.canvas.save"}),
        ("dashboard.pages.add", {"dashboard.pages.add"}),
        ("Dashboard Canvas Save writes it.", {"dashboard.canvas.save"}),
        ("Use dashboard\ncanvas save.", {"dashboard.canvas.save"}),
        ('{"note": "dashboard\\ncanvas save"}', {"dashboard.canvas.save"}),
        ("Run dashboard.pages.add now.", {"dashboard.pages.add"}),
        ("A dashboard create blank board.", {"dashboard.create-blank"}),
        ("Run dashboard.create-blank.", {"dashboard.create-blank"}),
        ("Read dashboard canvas save-draft.", set()),
        ("See dashboard.canvas.save.x.", set()),
        ("Read the dashboard canvas saved earlier.", set()),
        ("Nothing here.", set()),
    ],
)
def test_the_leak_check_finds_a_name_by_plain_string_search(text: str, named: set[str]) -> None:
    assert _named_refused(text) == named


def test_some_commands_name_a_refused_one_in_their_notes() -> None:
    assert _restricted_records()


def test_schema_get_in_app_names_no_refused_command_in_any_record(in_app: None) -> None:
    leaks = {
        record["command_id"]: _named_refused(json.dumps(get_schema(record["command_id"])))
        for record in load_commands()
        if record.get("disposition") != "alias" and record["command_id"] not in HAND_CRAFT_COMMANDS
    }
    assert {command_id: named for command_id, named in leaks.items() if named} == {}


def test_schema_get_in_app_keeps_the_rest_of_a_note(in_app: None) -> None:
    served = str(get_schema("dashboard.chat.edit")["preconditions"])
    assert "dashboard canvas save" not in served
    assert served.startswith("Changes an existing board from one sentence")
    assert served.endswith("Use it for a change you can say in a sentence.")


def test_the_other_discovery_commands_in_app_name_no_refused_command(in_app: None) -> None:
    answers = [
        json.dumps(schema_entries()),
        json.dumps(unsupported()),
        json.dumps(unsupported("workbook")),
    ]
    for record in _restricted_records():
        query = str(record["command_path"])
        answers.append(json.dumps(find_schemas(query)))
        answers.append(json.dumps(find_capabilities(query)))
    assert {command_id for answer in answers for command_id in _named_refused(answer)} == set()


def test_a_limitation_about_a_refused_command_is_left_out_in_app(in_app: None) -> None:
    ids = {entry["id"] for entry in unsupported()["limitations"]}
    assert "workbook-synthetic-data" not in ids
    assert ids


def test_schema_get_outside_the_app_still_names_them() -> None:
    assert "dashboard canvas save" in str(get_schema("dashboard.chat.edit")["preconditions"])
    for record in _restricted_records():
        served = json.dumps(get_schema(record["command_id"]))
        assert _named_refused(served), record["command_id"]
    assert "workbook-synthetic-data" in {entry["id"] for entry in unsupported()["limitations"]}


# ── add-sql on DuckDB ──


def test_a_function_duckdb_lacks_is_named_with_what_to_use() -> None:
    refusal = CliError(
        code="api_error",
        message="Request failed (4GENR007).",
        exit_status=1,
        details={"response_body": {"error_message": _DUCKDB_REFUSAL}},
    )
    explained = explain_unknown_function(refusal)
    assert explained.code == "invalid_argument"
    assert "DuckDB" in explained.message and "INITCAP" in explained.message
    assert '"case": "TITLE"' in str(explained.hint)
    assert explained.details == {
        "response_body": {"error_message": _DUCKDB_REFUSAL},
        "function": "initcap",
        "engine": "duckdb",
    }


def test_any_other_add_sql_error_is_left_alone() -> None:
    other = CliError(code="api_error", message="Request failed.", exit_status=1)
    assert explain_unknown_function(other) is other


def test_add_sql_raises_the_explained_error(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    refusal = MammothAPIError(
        "Request failed.",
        status_code=400,
        response_body={"message": _DUCKDB_REFUSAL},
        request_id="req-1",
    )
    fake_service.view_responses[(3, "add_sql")] = map_sdk_exception(refusal)
    with pytest.raises(CliError) as excinfo:
        view_transforms.view_transform_add_sql(
            _inv(
                "view.transform.add-sql",
                extra_args=["3"],
                resource_ref=ResourceRef(dataset_id=122, view_id=3),
                input_file=_input(tmp_path, {"query": "SELECT initcap(a) FROM t"}),
            )
        )
    error = excinfo.value
    assert error.code == "invalid_argument"
    assert '"case": "TITLE"' in str(error.hint)
    assert error.request_id == "req-1"
    assert error.details["function"] == "initcap"
    assert error.details["response_body"] == {"message": _DUCKDB_REFUSAL}


# ── view data aggregate ──


def test_an_empty_aggregate_shows_an_example(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        aggregate_cmd.view_data_aggregate(
            _inv("view.data.aggregate", project=180, extra_args=["3"])
        )
    assert excinfo.value.code == "invalid_arguments"
    hint = str(excinfo.value.hint)
    assert "mammoth view data aggregate 3 --input" in hint
    assert '"aggregations"' in hint and '"metric"' in hint
