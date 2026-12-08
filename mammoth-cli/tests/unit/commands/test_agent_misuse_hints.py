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
from mammoth_cli.commands.capability import find_capabilities
from mammoth_cli.commands.schema import get_schema, schema_entries
from mammoth_cli.commands.schema.find import find_schemas
from mammoth_cli.commands.view import aggregate as aggregate_cmd
from mammoth_cli.commands.view_ops import transforms as view_transforms
from mammoth_cli.context.resolver import ExplicitLogin
from mammoth_cli.errors.envelope import CliError
from mammoth_cli.runtime import embedded
from mammoth_cli.runtime.embed_scope import recipe_hidden_embedded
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
