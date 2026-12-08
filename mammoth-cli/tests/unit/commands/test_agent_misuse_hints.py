"""Inputs the in-product agent got wrong in prod (week to 2026-12-08), each now answered locally.

Every case is one the agent sent: ``browse resources`` with ``folder`` and a column list as
``fields``; a field that belongs to another command; ``--full`` quoted into a ``schema get`` id;
``schema find`` offering a dashboard command the app refuses; a Postgres-only function in an
``add-sql`` query; and an empty ``view data aggregate``.
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from mammoth_cli.commands import browse as browse_cmd
from mammoth_cli.commands import registry
from mammoth_cli.commands.schema import get_schema
from mammoth_cli.commands.schema.find import find_schemas
from mammoth_cli.commands.view import aggregate as aggregate_cmd
from mammoth_cli.commands.view_ops import transforms as view_transforms
from mammoth_cli.context.resolver import ExplicitLogin
from mammoth_cli.errors.envelope import CliError
from mammoth_cli.runtime import embedded
from mammoth_cli.runtime.invocation import Invocation
from mammoth_cli.runtime.strict import apply_input_aliases, validate_input_fields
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


def test_resources_names_a_folder_parent_and_type_as_the_route_does(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    fake_service.responses[_RESOURCES] = {"resources": []}
    document = {"parent_type": "folder", "parent_id": 5, "resource_type": "folder,view"}
    browse_cmd.browse_resources(
        _inv("browse.resources", project=180, input_file=_input(tmp_path, document))
    )
    sent = [kwargs for name, kwargs in fake_service.call_log if name == _RESOURCES]
    assert sent[0]["parent_type"] == "label"
    assert sent[0]["resource_type"] == "label,dataview"


@pytest.mark.parametrize("command_id", ["browse.resources", "browse.search"])
def test_a_column_list_as_fields_is_refused_before_the_call(
    command_id: str, fake_service: FakeMammothService, tmp_path: Path
) -> None:
    handler = (
        browse_cmd.browse_resources
        if command_id == "browse.resources"
        else (browse_cmd.browse_search)
    )
    document = {"search": "x", "fields": "id,name"}
    with pytest.raises(CliError) as excinfo:
        handler(_inv(command_id, project=180, input_file=_input(tmp_path, document)))
    assert excinfo.value.code == "invalid_argument"
    assert excinfo.value.details == {"field": "fields", "accepted": ["minimal", "standard", "full"]}
    assert fake_service.call_log == []


def test_a_detail_tier_as_fields_is_sent(fake_service: FakeMammothService, tmp_path: Path) -> None:
    fake_service.responses[_SEARCH] = {"resources": []}
    document = {"search": "x", "fields": "minimal"}
    browse_cmd.browse_search(_inv("browse.search", input_file=_input(tmp_path, document)))
    assert fake_service.call_log == [(_SEARCH, {"search": "x", "fields": "minimal"})]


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


def test_schema_find_in_app_leaves_out_the_refused_dashboard_writes(in_app: None) -> None:
    found = [match["command_id"] for match in find_schemas("dashboard pages add")["matches"]]
    assert "dashboard.pages.add" not in found


def test_schema_find_outside_the_app_still_lists_them() -> None:
    found = [match["command_id"] for match in find_schemas("dashboard pages add")["matches"]]
    assert "dashboard.pages.add" in found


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
    assert explained.details == {"function": "initcap", "engine": "duckdb"}


def test_any_other_add_sql_error_is_left_alone() -> None:
    other = CliError(code="api_error", message="Request failed.", exit_status=1)
    assert explain_unknown_function(other) is other


def test_add_sql_raises_the_explained_error(
    fake_service: FakeMammothService, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def refuse(*_args: object, **_kwargs: object) -> None:
        raise CliError(code="api_error", message=_DUCKDB_REFUSAL, exit_status=1)

    monkeypatch.setattr(view_transforms, "_dispatch_view", refuse)
    with pytest.raises(CliError) as excinfo:
        view_transforms.view_transform_add_sql(
            _inv(
                "view.transform.add-sql",
                extra_args=["3"],
                input_file=_input(tmp_path, {"query": "SELECT initcap(a) FROM t"}),
            )
        )
    assert excinfo.value.details == {"function": "initcap", "engine": "duckdb"}


# ── view data aggregate ──


def test_an_empty_aggregate_shows_an_example(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        aggregate_cmd.view_data_aggregate(
            _inv("view.data.aggregate", project=180, extra_args=["3"])
        )
    assert excinfo.value.code == "invalid_arguments"
    assert "mammoth view data aggregate 3 --input" in str(excinfo.value.hint)
    assert '"aggregations"' in str(excinfo.value.hint)
