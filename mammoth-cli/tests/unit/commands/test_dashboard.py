"""Unit tests for the ``dashboard`` command handlers."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from mammoth.exceptions import MammothAPIError

from mammoth_cli.commands import dashboard as dashboard_cmd
from mammoth_cli.commands.dashboard import generated as dashboard_generated
from mammoth_cli.commands.dashboard import workbook as dashboard_workbook
from mammoth_cli.commands.registry import HANDLERS
from mammoth_cli.context.resolver import ExplicitLogin
from mammoth_cli.errors.envelope import CliError
from mammoth_cli.manifest.loader import load_commands
from mammoth_cli.runtime import embedded
from mammoth_cli.runtime.invocation import Invocation
from mammoth_cli.services.mapping import map_sdk_exception
from mammoth_cli.services.testing import FakeMammothService
from mammoth_cli.testing import login_default_profile

_ACTION = "mammoth.api.dashboards.DashboardsAPI.action"
_ARCHIVE = "mammoth.api.dashboards.DashboardsAPI.archive"
_ANALYTICS = "mammoth.api.dashboards.DashboardsAPI.get_analytics"
_CANCEL_GENERATION = "mammoth.api.dashboards.DashboardsAPI.cancel_generation"
_CREATE_BLANK = "mammoth.api.dashboards.DashboardsAPI.create_blank"
_DELETE = "mammoth.api.dashboards.DashboardsAPI.delete"
_DATA_DRAFT = "mammoth.api.dashboards.DashboardsAPI.get_draft_data"
_GENERATE = "mammoth.api.dashboards.DashboardsAPI.generate_v3"
_DATA_PUBLISHED = "mammoth.api.dashboards.DashboardsAPI.get_publish_data"
_GET = "mammoth.api.dashboards.DashboardsAPI.get"
_GET_BY_URL = "mammoth.api.dashboards.DashboardsAPI.get_by_url"
_JOB_BY_URL = "mammoth.api.dashboards.DashboardsAPI.job_by_url"
_LIST = "mammoth.api.dashboards.DashboardsAPI.list"
_PUBLISHED_DATA_BY_URL = "mammoth.api.dashboards.DashboardsAPI.published_data_by_url"
_RESTORE = "mammoth.api.dashboards.DashboardsAPI.restore"
_SHARE = "mammoth.api.dashboards.DashboardsAPI.share"
_SOURCE_LIST = "mammoth.api.dashboards.DashboardsAPI.get_sources"
_TRASH = "mammoth.api.dashboards.DashboardsAPI.trash"
_UPDATE = "mammoth.api.dashboards.DashboardsAPI.update"
_WIDGET_DATA = "mammoth.api.dashboards.DashboardsAPI.widget_data"
_WIDGET_DATA_BY_URL = "mammoth.api.dashboards.DashboardsAPI.widget_data_by_url"
_ADD_PAGES = "mammoth.api.dashboards.DashboardsAPI.add_pages"
_EXTRACT_CONTEXT = "mammoth.api.dashboards.DashboardsAPI.extract_context"
_EXTRACT_EXEMPLAR = "mammoth.api.dashboards.DashboardsAPI.extract_exemplar"
_SWAP_DATA = "mammoth.api.dashboards.DashboardsAPI.swap_data"


@pytest.fixture(autouse=True)
def _env_auth(isolated_cli_config: Path) -> None:
    """Authenticate every test with a saved default profile."""
    login_default_profile()


def _inv(command_id: str, **overrides: object) -> Invocation:
    return Invocation(command_id=command_id, **overrides)  # type: ignore[arg-type]


def _write_doc(tmp_path: Path, payload: dict[str, object]) -> str:
    doc = tmp_path / "in.json"
    doc.write_text(json.dumps(payload), encoding="utf-8")
    return str(doc)


def test_archive_requires_target_confirmation_and_forwards_set_state(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    doc = _write_doc(tmp_path, {"archived": True})
    invocation = _inv(
        "dashboard.archive",
        extra_args=["7"],
        input_file=doc,
        yes=True,
        confirm="7",
    )
    dashboard_cmd.dashboard_archive(invocation)
    assert fake_service.call_log == [(_ARCHIVE, {"dashboard_id": 7, "archived": True})]


def test_archive_wraps_scalar_response_in_committed_state(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    # The archive route declares no response body and answers with a non-dict
    # JSON value; the CLI used to report outcome_unknown on that 200.
    fake_service.responses[_ARCHIVE] = True
    doc = _write_doc(tmp_path, {"archived": True})
    data, _meta = dashboard_cmd.dashboard_archive(
        _inv("dashboard.archive", extra_args=["7"], input_file=doc, yes=True, confirm="7")
    )
    assert data == {"dashboard_id": 7, "archived": True, "response": True}


def test_archive_rejects_non_boolean_state(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    doc = _write_doc(tmp_path, {"archived": "true"})
    with pytest.raises(CliError) as excinfo:
        dashboard_cmd.dashboard_archive(
            _inv("dashboard.archive", extra_args=["7"], input_file=doc, yes=True, confirm="7")
        )
    assert excinfo.value.code == "invalid_input_field_type"
    assert fake_service.call_log == []


def test_archive_requires_confirmation(fake_service: FakeMammothService, tmp_path: Path) -> None:
    doc = _write_doc(tmp_path, {"archived": False})
    with pytest.raises(CliError) as excinfo:
        dashboard_cmd.dashboard_archive(_inv("dashboard.archive", extra_args=["7"], input_file=doc))
    assert excinfo.value.code == "confirmation_required"
    assert fake_service.call_log == []


def test_pages_add_forwards_exact_body_and_target_confirmation(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    doc = _write_doc(
        tmp_path,
        {
            "body": {
                "params": {
                    "pages": [{"title": "Revenue", "type": "summary"}],
                    "base_sequence": 3,
                }
            }
        },
    )
    dashboard_generated.generated_dashboard(
        _inv("dashboard.pages.add", extra_args=["7"], input_file=doc, yes=True, confirm="7")
    )
    assert fake_service.call_log == [
        (
            _ADD_PAGES,
            {
                "dashboard_id": 7,
                "body": {
                    "params": {
                        "pages": [{"title": "Revenue", "type": "summary"}],
                        "base_sequence": 3,
                    }
                },
            },
        ),
        # deliverable_check: one canvas read after the authoring step
        (_CANVAS_GET, {"dashboard_id": 7}),
        # A462: is the layout change published?
        (_GET, {"dashboard_id": 7}),
    ]


def test_context_extract_requires_body_wrapper_and_dispatches_exact_symbol(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    bare = _write_doc(tmp_path, {"params": {"name": "context.txt"}})
    with pytest.raises(CliError):
        dashboard_generated.generated_dashboard(_inv("dashboard.context.extract", input_file=bare))
    assert fake_service.call_log == []

    wrapped = _write_doc(tmp_path, {"body": {"params": {"name": "context.txt", "size": 0}}})
    dashboard_generated.generated_dashboard(_inv("dashboard.context.extract", input_file=wrapped))
    assert fake_service.call_log == [
        (_EXTRACT_CONTEXT, {"body": {"params": {"name": "context.txt", "size": 0}}})
    ]


def test_exemplar_extract_requires_body_wrapper_and_dispatches_exact_symbol(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    bare = _write_doc(tmp_path, {"params": {"name": "example.pdf"}})
    with pytest.raises(CliError):
        dashboard_generated.generated_dashboard(_inv("dashboard.exemplar.extract", input_file=bare))
    assert fake_service.call_log == []

    wrapped = _write_doc(tmp_path, {"body": {"params": {"name": "example.pdf", "size": 0}}})
    dashboard_generated.generated_dashboard(_inv("dashboard.exemplar.extract", input_file=wrapped))
    assert fake_service.call_log == [
        (_EXTRACT_EXEMPLAR, {"body": {"params": {"name": "example.pdf", "size": 0}}})
    ]


def test_swap_data_dispatches_exact_symbol(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    doc = _write_doc(tmp_path, {"body": {"params": {"dataview_id": 9}}})
    dashboard_generated.generated_dashboard(
        _inv("dashboard.swap-data", extra_args=["7"], input_file=doc, yes=True, confirm="7")
    )
    assert fake_service.call_log == [
        (_SWAP_DATA, {"dashboard_id": 7, "body": {"params": {"dataview_id": 9}}})
    ]


def test_pages_add_requires_exact_confirmation_before_transport(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    doc = _write_doc(tmp_path, {"body": {"params": {"pages": [{}]}}})
    with pytest.raises(CliError) as excinfo:
        dashboard_generated.generated_dashboard(
            _inv("dashboard.pages.add", extra_args=["7"], input_file=doc)
        )
    assert excinfo.value.code == "confirmation_required"
    assert fake_service.call_log == []


def test_pages_add_rejects_empty_pages_before_confirmation_or_transport(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    doc = _write_doc(tmp_path, {"body": {"params": {"pages": []}}})
    with pytest.raises(CliError) as excinfo:
        dashboard_generated.generated_dashboard(
            _inv("dashboard.pages.add", extra_args=["7"], input_file=doc, yes=True, confirm="7")
        )
    assert excinfo.value.code in {"invalid_argument", "invalid_input_field_type"}
    assert fake_service.call_log == []


def test_pages_add_waits_for_the_bake_it_started(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    """Pages add waits for the bake and says how it went in ``bake`` (mammothsdk#406)."""
    fake_service.responses[_ADD_PAGES] = {"sequence": 4, "bake_job_id": 99}
    doc = _write_doc(tmp_path, {"body": {"params": {"pages": [{"title": "Revenue"}]}}})
    data, _ = dashboard_generated.generated_dashboard(
        _inv("dashboard.pages.add", extra_args=["7"], input_file=doc, yes=True, confirm="7")
    )
    assert data.pop("deliverable_check")["checked"] is True
    assert data == {"sequence": 4, "bake_job_id": 99, "bake": "done"}
    assert fake_service.wait_log == [{"job_id": 99}]


def test_pages_add_without_a_bake_job_waits_for_nothing(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    fake_service.responses[_ADD_PAGES] = {"sequence": 4}
    doc = _write_doc(tmp_path, {"body": {"params": {"pages": [{"title": "Revenue"}]}}})
    data, _ = dashboard_generated.generated_dashboard(
        _inv("dashboard.pages.add", extra_args=["7"], input_file=doc, yes=True, confirm="7")
    )
    assert "bake" not in data
    assert fake_service.wait_log == []


# --- dashboard list / get -------------------------------------------------


def test_list_passes_no_kwargs(fake_service: FakeMammothService) -> None:
    dashboard_cmd.dashboard_list(_inv("dashboard.list"))
    assert fake_service.call_log == [(_LIST, {})]


def test_get_uses_positional_dashboard_id(fake_service: FakeMammothService) -> None:
    dashboard_cmd.dashboard_get(_inv("dashboard.get", extra_args=["7"]))
    assert fake_service.call_log[0] == (_GET, {"dashboard_id": 7})


def test_get_without_id_is_usage_error(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        dashboard_cmd.dashboard_get(_inv("dashboard.get"))
    assert excinfo.value.code == "missing_argument"
    assert fake_service.call_log == []


def test_get_invalid_id_is_usage_error(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        dashboard_cmd.dashboard_get(_inv("dashboard.get", extra_args=["abc"]))
    assert excinfo.value.code == "invalid_argument"


def test_get_returns_programmed_response(fake_service: FakeMammothService) -> None:
    fake_service.responses[_GET] = {"id": 7, "name": "Sales"}
    data, meta = dashboard_cmd.dashboard_get(_inv("dashboard.get", extra_args=["7"]))
    assert {key: data[key] for key in ("id", "name")} == {"id": 7, "name": "Sales"}
    assert data["dashboard_link"].endswith("/publish/7")
    assert "values" in data
    assert meta == {"profile": None, "workspace_id": 4, "project_id": None}


def test_get_and_canvas_get_read_by_id_whatever_project_is_active(
    fake_service: FakeMammothService,
) -> None:
    """A board open in another project reads by id: no project reaches either route."""
    fake_service.responses[_GET] = {"id": 7, "title": "Sales", "project_id": 9}
    fake_service.responses[_CANVAS_GET] = {"canvas": {}}
    data, _ = dashboard_cmd.dashboard_get(_inv("dashboard.get", extra_args=["7"], project=3))
    HANDLERS["dashboard.canvas.get"](_inv("dashboard.canvas.get", extra_args=["7"], project=3))
    assert data["project_id"] == 9
    assert all("project_id" not in kwargs for _, kwargs in fake_service.call_log)


def test_get_says_project_id_null_when_the_backend_does_not_name_one(
    fake_service: FakeMammothService,
) -> None:
    fake_service.responses[_GET] = {"id": 7, "title": "Sales"}
    data, _ = dashboard_cmd.dashboard_get(_inv("dashboard.get", extra_args=["7"]))
    assert "project_id" in data and data["project_id"] is None


def test_get_all_rows_before_the_id_returns_every_row_of_a_tile(
    fake_service: FakeMammothService,
) -> None:
    # A1283: a tile showed ten sample rows; --all-rows may come before or after the id.
    fake_service.responses[_GET] = {"id": 7, "title": "Sales"}
    fake_service.responses[_CANVAS_GET] = {
        "canvas": {"pages": []},
        "meta": {"figures": {"p1:add:t1": {"descriptors": {"Sales": "d1"}}}},
    }
    rows = [{"Region": f"r{i}", "Sales": i} for i in range(12)]
    fake_service.responses["mammoth.api.dashboards.DashboardsAPI.descriptor_data"] = {
        "results": {"d1": {"status": "success", "data": rows}}
    }
    data, _ = dashboard_cmd.dashboard_get(_inv("dashboard.get", extra_args=["--all-rows", "7"]))
    assert fake_service.call_log[0] == (_GET, {"dashboard_id": 7})
    (tile,) = data["values"]["values"]
    assert len(tile["series"]["Sales"]["rows"]) == 12


# --- dashboard get-by-url --------------------------------------------------


def test_get_by_url_uses_positional_url(fake_service: FakeMammothService) -> None:
    dashboard_cmd.dashboard_get_by_url(_inv("dashboard.get-by-url", extra_args=["abc-slug"]))
    assert fake_service.call_log == [(_GET_BY_URL, {"url": "abc-slug"})]


def test_get_by_url_without_url_is_usage_error(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        dashboard_cmd.dashboard_get_by_url(_inv("dashboard.get-by-url"))
    assert excinfo.value.code == "missing_argument"
    assert fake_service.call_log == []


# --- dashboard analytics ---------------------------------------------------


def test_analytics_uses_positional_dashboard_id(fake_service: FakeMammothService) -> None:
    dashboard_cmd.dashboard_analytics(_inv("dashboard.analytics", extra_args=["9"]))
    assert fake_service.call_log == [(_ANALYTICS, {"dashboard_id": 9})]


def test_analytics_without_id_is_usage_error(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        dashboard_cmd.dashboard_analytics(_inv("dashboard.analytics"))
    assert excinfo.value.code == "missing_argument"


# --- dashboard data draft / published ---------------------------------------

_WIDGET = "550e8400-e29b-41d4-a716-446655440000"


def test_data_draft_requires_widget_id(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        dashboard_cmd.dashboard_data_draft(_inv("dashboard.data.draft", extra_args=["7"]))
    assert excinfo.value.code == "missing_field"
    assert fake_service.call_log == []


def test_data_draft_forwards_widget_data_spec_fields(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    # The route takes a WidgetDataSpec; a top-level ``sql`` body was rejected
    # on release with HTTP 400 "params: Field required".
    doc = _write_doc(tmp_path, {"widget_id": _WIDGET, "global_filters": {"region": "North"}})
    dashboard_cmd.dashboard_data_draft(
        _inv("dashboard.data.draft", extra_args=["7"], input_file=doc)
    )
    assert fake_service.call_log == [
        (
            _DATA_DRAFT,
            {"dashboard_id": 7, "widget_id": _WIDGET, "global_filters": {"region": "North"}},
        )
    ]


def test_data_draft_rejects_non_object_filters(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    doc = _write_doc(tmp_path, {"widget_id": _WIDGET, "drilldown_filters": ["x"]})
    with pytest.raises(CliError) as excinfo:
        dashboard_cmd.dashboard_data_draft(
            _inv("dashboard.data.draft", extra_args=["7"], input_file=doc)
        )
    assert excinfo.value.code == "invalid_input_field_type"
    assert fake_service.call_log == []


def test_data_published_requires_widget_id(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        dashboard_cmd.dashboard_data_published(_inv("dashboard.data.published", extra_args=["7"]))
    assert excinfo.value.code == "missing_field"


def test_data_published_forwards_widget_id(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    doc = _write_doc(tmp_path, {"widget_id": _WIDGET})
    dashboard_cmd.dashboard_data_published(
        _inv("dashboard.data.published", extra_args=["7"], input_file=doc)
    )
    assert fake_service.call_log == [(_DATA_PUBLISHED, {"dashboard_id": 7, "widget_id": _WIDGET})]


# --- dashboard job-by-url ---------------------------------------------------


def test_job_by_url_requires_job_id(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        dashboard_cmd.dashboard_job_by_url(_inv("dashboard.job-by-url", extra_args=["slug"]))
    assert excinfo.value.code == "missing_argument"
    assert fake_service.call_log == []


def test_job_by_url_without_url_is_usage_error(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        dashboard_cmd.dashboard_job_by_url(_inv("dashboard.job-by-url"))
    assert excinfo.value.code == "missing_argument"


def test_job_by_url_forwards_url_and_job_id(fake_service: FakeMammothService) -> None:
    dashboard_cmd.dashboard_job_by_url(_inv("dashboard.job-by-url", extra_args=["slug", "55"]))
    assert fake_service.call_log == [(_JOB_BY_URL, {"url": "slug", "job_id": 55})]


# --- dashboard published-data-by-url ---------------------------------------


def test_published_data_by_url_requires_body(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        dashboard_cmd.dashboard_published_data_by_url(
            _inv("dashboard.published-data-by-url", extra_args=["slug"])
        )
    assert excinfo.value.code == "missing_field"


def test_published_data_by_url_forwards_url_and_body(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    body = {"params": {"widget_id": "00000000-0000-4000-8000-000000000001"}}
    doc = _write_doc(tmp_path, {"body": body})
    dashboard_cmd.dashboard_published_data_by_url(
        _inv("dashboard.published-data-by-url", extra_args=["slug"], input_file=doc)
    )
    assert fake_service.call_log == [(_PUBLISHED_DATA_BY_URL, {"url": "slug", "body": body})]
    # Jobs from /dashboards/url/{url}/... routes are only readable through the
    # URL-scoped job route; the generic GET /jobs/{id} answers 4PERM002.
    assert fake_service.wait_scopes == ["slug"]


def test_published_data_generated_route_waits_through_url_scoped_job(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    fake_service.responses["mammoth.api.dashboards.DashboardsAPI.published_data"] = {"job_id": 313}
    fake_service.job_result = {"completed": 1}
    doc = _write_doc(tmp_path, {"body": {"params": {"descriptor_ids": ["abc"]}}})
    data, _meta = dashboard_generated.generated_dashboard(
        _inv("dashboard.published.data", extra_args=["IuZl5tk5"], input_file=doc)
    )
    assert data == {"completed": 1}
    assert fake_service.wait_scopes == ["IuZl5tk5"]


def test_dashboard_id_routes_wait_without_url_scope(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    body = {"params": {"widgets": [{"widget_id": "00000000-0000-4000-8000-000000000001"}]}}
    doc = _write_doc(tmp_path, {"body": body})
    dashboard_cmd.dashboard_widget_data(
        _inv("dashboard.widget-data", extra_args=["7"], input_file=doc)
    )
    assert fake_service.wait_scopes == []


# --- dashboard widget-data / widget-data-by-url -----------------------------


def test_widget_data_requires_body(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        dashboard_cmd.dashboard_widget_data(_inv("dashboard.widget-data", extra_args=["7"]))
    assert excinfo.value.code == "missing_field"


def test_widget_data_forwards_dashboard_id_and_body(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    body = {"params": {"widgets": [{"widget_id": "00000000-0000-4000-8000-000000000001"}]}}
    doc = _write_doc(tmp_path, {"body": body})
    dashboard_cmd.dashboard_widget_data(
        _inv("dashboard.widget-data", extra_args=["7"], input_file=doc)
    )
    assert fake_service.call_log == [(_WIDGET_DATA, {"dashboard_id": 7, "body": body})]


def test_widget_data_by_url_requires_body(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        dashboard_cmd.dashboard_widget_data_by_url(
            _inv("dashboard.widget-data-by-url", extra_args=["slug"])
        )
    assert excinfo.value.code == "missing_field"


def test_widget_data_by_url_forwards_url_and_body(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    body = {"params": {"widgets": [{"widget_id": "00000000-0000-4000-8000-000000000002"}]}}
    doc = _write_doc(tmp_path, {"body": body})
    dashboard_cmd.dashboard_widget_data_by_url(
        _inv("dashboard.widget-data-by-url", extra_args=["slug"], input_file=doc)
    )
    assert fake_service.call_log == [(_WIDGET_DATA_BY_URL, {"url": "slug", "body": body})]


# --- dashboard source list ---------------------------------------------------


def test_source_list_passes_no_kwargs(fake_service: FakeMammothService) -> None:
    dashboard_cmd.dashboard_source_list(_inv("dashboard.source.list"))
    assert fake_service.call_log == [(_SOURCE_LIST, {})]


def test_create_blank_is_an_ordinary_create_and_needs_no_confirmation(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    # Creating a new dashboard destroys nothing; it is classified like
    # ``project create`` and ``dashboard v3 generate``.
    doc = _write_doc(
        tmp_path,
        {"params": {"dataview_id": 42, "style": "presentation", "title": "Revenue"}},
    )
    dashboard_generated.generated_dashboard(_inv("dashboard.create-blank", input_file=doc))
    assert fake_service.call_log == [
        (
            _CREATE_BLANK,
            {"params": {"dataview_id": 42, "style": "presentation", "title": "Revenue"}},
        )
    ]


def test_generate_sends_the_brief_and_waits_for_the_build(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    # The lean twin of ``dashboard v3 generate``: the SDK's generate_v3 with the brief as given,
    # then the build job's result, with no canvas read and no evaluated numbers.
    brief = {
        "params": {
            "dataview_id": 42,
            "intent": "Revenue by region",
            "format": "presentation",
            "title": "Revenue",
        }
    }
    fake_service.responses[_GENERATE] = {"job": {"id": 41}}
    fake_service.job_result = {"id": 9, "title": "Revenue", "message": "Built it."}
    data, _meta = dashboard_cmd.dashboard_generate(
        _inv("dashboard.generate", input_file=_write_doc(tmp_path, brief))
    )
    assert fake_service.call_log == [(_GENERATE, brief)]
    assert fake_service.wait_log == [{"job": {"id": 41}}]
    assert data == {"id": 9, "title": "Revenue", "message": "Built it."}


def test_create_blank_checks_the_view_itself_when_the_canvas_has_no_profile(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    # A blank canvas has no backend profile until its first bake; the check
    # reads the view (parent recorded by an earlier view command) instead.
    from mammoth_cli.runtime import parents

    parents.remember("default", 4, {42: 84})
    fake_service.responses[_CREATE_BLANK] = {"id": 9}
    fake_service.responses[_CANVAS_GET] = {"canvas": {"dataset": {"dataview_id": 42}}}
    fake_service.responses["mammoth.api.dataviews.DataviewsAPI.get"] = {
        "metadata": [
            {"display_name": "qty", "internal_name": "column_1", "type": "NUMERIC"},
            {"display_name": "price", "internal_name": "column_2", "type": "NUMERIC"},
        ]
    }
    fake_service.responses["mammoth.api.dataviews.DataviewsAPI.get_data"] = {
        "data": [{"column_1": 2, "column_2": None}, {"column_1": 1, "column_2": 4}]
    }
    doc = _write_doc(tmp_path, {"params": {"dataview_id": 42}})
    data, _ = dashboard_generated.generated_dashboard(
        _inv("dashboard.create-blank", input_file=doc, project=94)
    )
    check = data["deliverable_check"]
    assert [w["issue"] for w in check["warnings"]] == ["money_not_shown", "blank_values"]
    assert '"dataset_id": 84' in check["warnings"][0]["fix"]
    assert '{"action": "sync"}' in check["note"]


# --- dashboard update ---------------------------------------------------------


def test_update_requires_patch(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        dashboard_cmd.dashboard_update(_inv("dashboard.update", extra_args=["7"]))
    assert excinfo.value.code == "missing_field"


def test_update_forwards_dashboard_id_and_patch(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    patch = [{"op": "replace", "path": "title", "value": "X"}]
    doc = _write_doc(tmp_path, {"patch": patch})
    dashboard_cmd.dashboard_update(_inv("dashboard.update", extra_args=["7"], input_file=doc))
    assert fake_service.call_log[0] == (_UPDATE, {"dashboard_id": 7, "patch": patch})


def test_a_renamed_board_shows_the_new_title_on_its_canvas(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    # A1315: the record was renamed and the board still showed the old headline.
    fake_service.responses[_CANVAS_GET] = {
        "canvas": {"title": "Old", "display_title": "Old headline", "pages": []},
        "meta": {"sequence": 4},
    }
    patch = [{"op": "replace", "path": "title", "value": "Q3 sales"}]
    doc = _write_doc(tmp_path, {"patch": patch})
    data, _ = dashboard_cmd.dashboard_update(
        _inv("dashboard.update", extra_args=["7"], input_file=doc)
    )
    (save,) = [kwargs for name, kwargs in fake_service.call_log if name == _CANVAS_SAVE]
    params = save["body"]["params"]
    assert params["canvas"]["title"] == params["canvas"]["display_title"] == "Q3 sales"
    assert params["base_sequence"] == 4
    assert data["canvas_title"] == "Q3 sales"


def test_a_board_already_showing_the_title_is_not_saved_again(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    fake_service.responses[_CANVAS_GET] = {
        "canvas": {"title": "Q3 sales", "display_title": "Q3 sales"}
    }
    patch = [{"op": "replace", "path": "title", "value": "Q3 sales"}]
    doc = _write_doc(tmp_path, {"patch": patch})
    dashboard_cmd.dashboard_update(_inv("dashboard.update", extra_args=["7"], input_file=doc))
    assert not [name for name, _ in fake_service.call_log if name == _CANVAS_SAVE]


# --- dashboard action ----------------------------------------------------------


def test_action_requires_action_field(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        dashboard_cmd.dashboard_action(_inv("dashboard.action", extra_args=["7"], yes=True))
    assert excinfo.value.code == "missing_field"
    assert fake_service.call_log == []


def test_action_blocked_without_confirmation(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    doc = _write_doc(tmp_path, {"action": "publish-data"})
    with pytest.raises(CliError) as excinfo:
        dashboard_cmd.dashboard_action(
            _inv("dashboard.action", extra_args=["7"], input_file=doc, output="json")
        )
    assert excinfo.value.code == "confirmation_required"
    assert _ACTION not in [symbol for symbol, _ in fake_service.call_log]


def test_action_proceeds_with_yes_and_forwards_optional_params(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    fake_service.responses[_GET] = {"id": 7, "was_published": True}
    doc = _write_doc(
        tmp_path, {"action": "publish-data", "params_enabled": True, "params_view_id": 3}
    )
    dashboard_cmd.dashboard_action(
        _inv("dashboard.action", extra_args=["7"], input_file=doc, yes=True)
    )
    assert fake_service.call_log[-1] == (
        _ACTION,
        {
            "dashboard_id": 7,
            "action": "publish-data",
            "params_enabled": True,
            "params_view_id": 3,
        },
    )


def test_action_forwards_every_params_field_it_accepts(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    """mammothsdk#499: params_rooms was missing; params_sequence/filter_column were dropped."""
    fake_service.responses[_GET] = {"id": 7, "was_published": True}
    doc = _write_doc(
        tmp_path,
        {
            "action": "publish-presentation",
            "params_rooms": "add",
            "params_sequence": 4,
            "params_filter_column": "region",
        },
    )
    dashboard_cmd.dashboard_action(
        _inv("dashboard.action", extra_args=["7"], input_file=doc, yes=True)
    )
    assert fake_service.call_log[-1] == (
        _ACTION,
        {
            "dashboard_id": 7,
            "action": "publish-presentation",
            "params_rooms": "add",
            "params_sequence": 4,
            "params_filter_column": "region",
        },
    )


@pytest.mark.parametrize(
    ("code", "named"),
    [
        ("4DASH030", ['"params_rooms": "add"', '"params_rooms": "hide"']),
        ("DASHBOARD_PUBLISH_HIDES_IN_ROOMS", ['"params_rooms": "add"']),
        ("4DASH031", ['"hide"']),
    ],
)
def test_a_publish_refused_over_ask_rooms_names_params_rooms(
    fake_service: FakeMammothService, tmp_path: Path, code: str, named: list[str]
) -> None:
    rooms = [{"room_id": 12, "name": "Sales"}]
    fake_service.responses[_GET] = {"id": 7, "was_published": True}
    fake_service.responses[_ACTION] = CliError(
        code="api_error",
        message="Publishing this version would hide the dashboard in an Ask room.",
        exit_status=1,
        details={"backend_code": code, "response_body": {"details": {"rooms": rooms}}},
    )
    doc = _write_doc(tmp_path, {"action": "publish-presentation"})
    with pytest.raises(CliError) as excinfo:
        dashboard_cmd.dashboard_action(
            _inv("dashboard.action", extra_args=["7"], input_file=doc, yes=True)
        )
    hint = excinfo.value.hint or ""
    assert "Ask the person" in hint and "mammoth dashboard action 7" in hint
    for text in named:
        assert text in hint
    assert excinfo.value.details["rooms"] == rooms


# --- dashboard share ------------------------------------------------------------


def test_share_requires_type_of_auth(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        dashboard_cmd.dashboard_share(_inv("dashboard.share", extra_args=["7"], yes=True))
    assert excinfo.value.code == "missing_field"
    assert fake_service.call_log == []


def test_share_blocked_without_confirmation(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    doc = _write_doc(tmp_path, {"type_of_auth": "public"})
    with pytest.raises(CliError) as excinfo:
        dashboard_cmd.dashboard_share(
            _inv("dashboard.share", extra_args=["7"], input_file=doc, output="json")
        )
    assert excinfo.value.code == "confirmation_required"
    assert _SHARE not in [symbol for symbol, _ in fake_service.call_log]


def test_share_proceeds_with_yes_and_forwards_users(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    doc = _write_doc(tmp_path, {"type_of_auth": "mammoth", "users": [{"email": "a@example.com"}]})
    fake_service.responses[_GET] = {"id": 7, "was_published": True}
    dashboard_cmd.dashboard_share(
        _inv("dashboard.share", extra_args=["7"], input_file=doc, yes=True)
    )
    assert (
        _SHARE,
        {
            "dashboard_id": 7,
            "type_of_auth": "mammoth",
            "users": [{"email": "a@example.com"}],
        },
    ) in fake_service.call_log


def test_share_reports_the_share_state_the_route_does_not_return(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    """The route answers 200 with no body, so `dashboard share` said `data: null`
    and the caller could not tell whether the share took (changelog analytics,
    2026-10-15). It reads the board back and reports its share."""
    doc = _write_doc(tmp_path, {"type_of_auth": "public"})
    fake_service.responses[_SHARE] = None
    fake_service.responses[_GET] = {
        "id": 7,
        "was_published": True,
        "share": {"type_of_auth": "public"},
    }
    data, _meta = dashboard_cmd.dashboard_share(
        _inv("dashboard.share", extra_args=["7"], input_file=doc, yes=True)
    )
    assert data == {"dashboard_id": 7, "share": {"type_of_auth": "public"}}
    assert fake_service.call_log[-1][0] == _GET


# --- dashboard cancel-generation / restore / trash ------------------------------


def test_cancel_generation_uses_positional_dashboard_id(
    fake_service: FakeMammothService,
) -> None:
    dashboard_cmd.dashboard_cancel_generation(_inv("dashboard.cancel-generation", extra_args=["7"]))
    assert fake_service.call_log == [(_CANCEL_GENERATION, {"dashboard_id": 7})]


def test_restore_uses_positional_dashboard_id(fake_service: FakeMammothService) -> None:
    dashboard_cmd.dashboard_restore(_inv("dashboard.restore", extra_args=["7"]))
    assert fake_service.call_log == [(_RESTORE, {"dashboard_id": 7})]


def test_trash_uses_positional_dashboard_id(fake_service: FakeMammothService) -> None:
    dashboard_cmd.dashboard_trash(_inv("dashboard.trash", extra_args=["7"]))
    assert fake_service.call_log == [(_TRASH, {"dashboard_id": 7})]


# --- dashboard delete ------------------------------------------------------------


def test_delete_blocked_without_confirmation(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        dashboard_cmd.dashboard_delete(_inv("dashboard.delete", extra_args=["7"], output="json"))
    assert excinfo.value.code == "confirmation_required"
    assert fake_service.call_log == []


def test_delete_read_back_blocked_by_the_edge_is_not_reported_as_deleted(
    fake_service: FakeMammothService,
) -> None:
    """The read before the delete had access, so a JSON 403 afterwards would mean gone. A 403
    page from the network edge proves nothing: the dashboard may still be there."""

    def get(log: list[tuple[str, dict[str, object]]]) -> dict[str, object]:
        if any(symbol == _DELETE for symbol, _ in log):
            raise map_sdk_exception(
                MammothAPIError(
                    "forbidden",
                    status_code=403,
                    method="GET",
                    operation_state="failed",
                    details={"gateway_reply": True, "edge": "cloudfront", "elapsed_ms": 4},
                )
            )
        return {"id": 7}

    fake_service.responses[_GET] = get  # type: ignore[assignment]
    with pytest.raises(CliError) as excinfo:
        dashboard_cmd.dashboard_delete(_inv("dashboard.delete", extra_args=["7"], yes=True))
    assert excinfo.value.code == "delete_unverified"
    assert excinfo.value.details["deleted"] is None


def test_delete_succeeds_when_the_read_back_answers_a_json_403(
    fake_service: FakeMammothService,
) -> None:
    def get(log: list[tuple[str, dict[str, object]]]) -> dict[str, object]:
        if any(symbol == _DELETE for symbol, _ in log):
            raise map_sdk_exception(
                MammothAPIError(
                    "forbidden",
                    status_code=403,
                    method="GET",
                    operation_state="failed",
                    response_body={"detail": "forbidden"},
                )
            )
        return {"id": 7}

    fake_service.responses[_GET] = get  # type: ignore[assignment]
    data, _meta = dashboard_cmd.dashboard_delete(
        _inv("dashboard.delete", extra_args=["7"], yes=True)
    )
    assert data["deleted"] == [7]


def test_delete_without_id_is_usage_error(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        dashboard_cmd.dashboard_delete(_inv("dashboard.delete", yes=True))
    assert excinfo.value.code == "missing_argument"
    assert fake_service.call_log == []


# --- async job handling (review finding #2) --------------------------------
#
# Fifteen dashboard commands return a job *handle* the caller must wait on, but
# were labelled ``not_async`` -- so the CLI returned the raw job object and
# ignored ``--job-timeout``. They are now ``always_wait`` in the manifest and
# the handler resolves the job through ``wait_if_job`` (which honors the
# service's configured job timeout). These tests pin that the handler waits.


def test_restore_resolves_job_handle(fake_service: FakeMammothService) -> None:
    fake_service.responses[_RESTORE] = {"job_id": 55}
    fake_service.job_result = {"status": "success", "resolved": True}
    data, _ = dashboard_cmd.dashboard_restore(_inv("dashboard.restore", extra_args=["7"]))
    assert "wait_if_job" in fake_service.calls
    assert fake_service.wait_log == [{"job_id": 55}]
    assert data == {"status": "success", "resolved": True}


def test_trash_resolves_job_handle(fake_service: FakeMammothService) -> None:
    fake_service.responses[_TRASH] = {"job_id": 9}
    dashboard_cmd.dashboard_trash(_inv("dashboard.trash", extra_args=["7"]))
    assert "wait_if_job" in fake_service.calls
    assert fake_service.wait_log == [{"job_id": 9}]


def test_flipped_dashboard_commands_are_always_wait() -> None:
    """The job-handle-returning dashboard commands are declared ``always_wait``.

    A structural guard on the manifest: these commands must not silently
    regress back to ``not_async`` (which would return a raw job handle).
    """
    from mammoth_cli.manifest.loader import command_by_id

    for command_id in (
        "dashboard.canvas.restore",
        "dashboard.chat.edit",
        "dashboard.data.draft",
        "dashboard.data.published",
        "dashboard.qa.ask",
        "dashboard.restore",
        "dashboard.trash",
        "dashboard.template.apply",
        "dashboard.widget-data",
        "dashboard.style.extract-brand",
    ):
        record = command_by_id(command_id)
        assert record is not None, command_id
        assert record["wait_policy"] == "always_wait", command_id


def test_dashboard_tag_merge_is_destructive_and_target_confirmed() -> None:
    """Merging consumes the source tag and requires exact-target confirmation."""
    from mammoth_cli.manifest.loader import command_by_id

    record = command_by_id("dashboard.tags.merge")
    assert record is not None
    assert record["mutation_class"] == "destructive"
    assert record["confirmation"] == "confirm_target"


_CANVAS_GET = "mammoth.api.dashboards.DashboardsAPI.canvas_get"
_CANVAS_SAVE = "mammoth.api.dashboards.DashboardsAPI.canvas_save"
_REFUSED_MESSAGE = (
    "\n\n_Built: Page added · Bad, Page added · Good. "
    "Couldn’t do: a pie isn't a chart type this data supports._"
)


def _pages_doc(tmp_path: Path) -> str:
    chart = {"title": "Qty", "dim": "product", "measure": "qty", "agg": "sum"}
    return _write_doc(
        tmp_path,
        {
            "body": {
                "params": {
                    "pages": [
                        {"title": "Bad", "charts": [{**chart, "kind": "pie"}]},
                        {"title": "Good", "charts": [{**chart, "kind": "hbar"}]},
                    ]
                }
            }
        },
    )


def test_pages_add_removes_a_new_page_whose_charts_were_all_refused(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    fake_service.responses[_ADD_PAGES] = {
        "added_page_ids": ["p2", "p3"],
        "bake_job_id": 221,
        "message": _REFUSED_MESSAGE,
        "sequence": 2,
    }
    fake_service.responses[_CANVAS_GET] = {
        "canvas": {
            "active_page_id": "p2",
            "title": "probe",
            "pages": [
                {"id": "p1", "title": "Overview", "added": [], "focus": None},
                {"id": "p2", "title": "Bad", "added": [], "focus": None},
                {"id": "p3", "title": "Good", "added": [{"kind": "hbar"}], "focus": None},
            ],
        },
        "meta": {"sequence": 2},
    }
    fake_service.responses[_CANVAS_SAVE] = {"sequence": 3, "bake_job_id": 223}
    data, _ = dashboard_generated.generated_dashboard(
        _inv(
            "dashboard.pages.add",
            extra_args=["7"],
            input_file=_pages_doc(tmp_path),
            yes=True,
            confirm="7",
        )
    )
    assert [symbol for symbol, _ in fake_service.call_log] == [
        _ADD_PAGES,
        _CANVAS_GET,
        _CANVAS_SAVE,
        _CANVAS_GET,  # deliverable_check
        _GET,  # A462: is the layout change published?
    ]
    saved = fake_service.call_log[2][1]
    assert saved["dashboard_id"] == 7
    params = saved["body"]["params"]
    assert params["base_sequence"] == 2
    # The pre-existing blank page stays; only the new, empty page goes.
    assert [page["id"] for page in params["canvas"]["pages"]] == ["p1", "p3"]
    assert params["canvas"]["active_page_id"] == "p1"
    assert data["chart_check"] == {
        "refused": ["a pie isn't a chart type this data supports"],
        "removed_pages": [{"id": "p2", "title": "Bad"}],
    }
    assert data["added_page_ids"] == ["p3"]
    assert (data["sequence"], data["bake_job_id"]) == (3, 223)


def test_pages_add_without_refusals_makes_no_extra_request(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    fake_service.responses[_ADD_PAGES] = {
        "added_page_ids": ["p2", "p3"],
        "bake_job_id": 221,
        "message": "\n\n_Built: Page added · Bad, Page added · Good._",
        "sequence": 2,
    }
    data, _ = dashboard_generated.generated_dashboard(
        _inv(
            "dashboard.pages.add",
            extra_args=["7"],
            input_file=_pages_doc(tmp_path),
            yes=True,
            confirm="7",
        )
    )
    assert [symbol for symbol, _ in fake_service.call_log] == [_ADD_PAGES, _CANVAS_GET, _GET]
    assert data["chart_check"] == {"refused": [], "removed_pages": []}


def test_pages_add_reports_the_fix_when_the_cleanup_save_fails(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    fake_service.responses[_ADD_PAGES] = {
        "added_page_ids": ["p2", "p3"],
        "bake_job_id": 221,
        "message": _REFUSED_MESSAGE,
        "sequence": 2,
    }
    fake_service.responses[_CANVAS_GET] = {
        "canvas": {"pages": [{"id": "p2", "title": "Bad", "added": []}]},
        "meta": {"sequence": 2},
    }
    fake_service.responses[_CANVAS_SAVE] = RuntimeError("conflict")
    data, _ = dashboard_generated.generated_dashboard(
        _inv(
            "dashboard.pages.add",
            extra_args=["7"],
            input_file=_pages_doc(tmp_path),
            yes=True,
            confirm="7",
        )
    )
    check = data["chart_check"]
    assert check["removed_pages"] == []
    assert check["empty_pages"] == [{"id": "p2", "title": "Bad"}]
    assert "dashboard canvas get 7" in check["fix"]
    assert data["bake_job_id"] == 221


# ── BI export (Power BI / Tableau) ───────────────────────────────────────────

_POWERBI_PREFLIGHT = "mammoth.api.dashboards.DashboardsAPI.powerbi_preflight"
_TABLEAU_PREFLIGHT = "mammoth.api.dashboards.DashboardsAPI.tableau_preflight"
_EXPORT_POWERBI = "mammoth.api.dashboards.DashboardsAPI.export_powerbi"
_EXPORT_TABLEAU = "mammoth.api.dashboards.DashboardsAPI.export_tableau"


def _bi_doc(tmp_path: Path, payload: dict[str, object]) -> str:
    return _write_doc(tmp_path, payload)


def _enter_embedded_call() -> object:
    """Make an embedded call current; returns the token for ``embedded.leave``."""
    login = ExplicitLogin(
        api_key=None,
        api_secret=None,
        workspace_id=1,
        api_token="jwt-user",
        server_prefix="app",
        headers={},
    )
    return embedded.enter(embedded.EmbeddedCall(login=login))


def test_bi_preflight_dispatches_powerbi(fake_service: FakeMammothService, tmp_path: Path) -> None:
    doc = _bi_doc(tmp_path, {"target": "powerbi"})
    fake_service.responses[_POWERBI_PREFLIGHT] = {"exportable": True, "figures_total": 4}
    data, _ = dashboard_workbook.dashboard_bi_preflight(
        _inv("dashboard.bi-preflight", extra_args=["42"], input_file=doc)
    )
    assert fake_service.call_log == [(_POWERBI_PREFLIGHT, {"dashboard_id": 42})]
    assert data == {"exportable": True, "figures_total": 4}


def test_bi_preflight_dispatches_tableau(fake_service: FakeMammothService, tmp_path: Path) -> None:
    doc = _bi_doc(tmp_path, {"target": "tableau"})
    fake_service.responses[_TABLEAU_PREFLIGHT] = {"exportable": False, "figures_total": 0}
    data, _ = dashboard_workbook.dashboard_bi_preflight(
        _inv("dashboard.bi-preflight", extra_args=["42"], input_file=doc)
    )
    assert fake_service.call_log == [(_TABLEAU_PREFLIGHT, {"dashboard_id": 42})]
    assert data == {"exportable": False, "figures_total": 0}


def test_bi_preflight_rejects_missing_target_without_a_request(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    doc = _bi_doc(tmp_path, {})
    with pytest.raises(CliError) as excinfo:
        dashboard_workbook.dashboard_bi_preflight(
            _inv("dashboard.bi-preflight", extra_args=["42"], input_file=doc)
        )
    assert excinfo.value.code == "invalid_argument"
    assert fake_service.call_log == []


@pytest.mark.parametrize("bad_input", [{"target": "csv"}, {"target": "powerpoint"}])
def test_bi_preflight_rejects_unknown_target_value_without_a_request(
    fake_service: FakeMammothService, tmp_path: Path, bad_input: dict[str, object]
) -> None:
    """The enum on the required `target` input field (see command_contract's
    ``_S7_ADDITIONAL_INPUT_FIELDS``) is strict-validated before the handler
    even runs, which is stricter than -- and takes precedence over -- the
    handler's own defensive check.
    """
    doc = _bi_doc(tmp_path, bad_input)
    with pytest.raises(CliError) as excinfo:
        dashboard_workbook.dashboard_bi_preflight(
            _inv("dashboard.bi-preflight", extra_args=["42"], input_file=doc)
        )
    assert excinfo.value.code == "invalid_input_field_type"
    assert fake_service.call_log == []


def test_bi_export_writes_file_in_terminal_mode(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    destination = tmp_path / "board.zip"
    doc = _bi_doc(tmp_path, {"target": "powerbi", "output_path": str(destination)})
    fake_service.responses[_EXPORT_POWERBI] = destination
    data, _ = dashboard_workbook.dashboard_bi_export(
        _inv("dashboard.bi-export", extra_args=["42"], input_file=doc)
    )
    assert fake_service.call_log[-1] == (
        _EXPORT_POWERBI,
        {"dashboard_id": 42, "output_path": str(destination)},
    )
    assert data == {"output_path": str(destination)}


def test_bi_export_names_the_figures_it_dropped(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    destination = tmp_path / "board.zip"
    doc = _bi_doc(tmp_path, {"target": "powerbi", "output_path": str(destination)})
    fake_service.responses[_EXPORT_POWERBI] = destination
    fake_service.responses[_POWERBI_PREFLIGHT] = {
        "exportable": True,
        "figures_total": 8,
        "figures_exported": 4,
        "refusals": [{"title": "Map", "reason": "no geo support"}],
    }
    data, _ = dashboard_workbook.dashboard_bi_export(
        _inv("dashboard.bi-export", extra_args=["42"], input_file=doc)
    )
    assert data["output_path"] == str(destination)
    assert data["dropped_figures"] == [{"title": "Map", "reason": "no geo support"}]
    assert data["partial"] is True
    assert data["warnings"][0]["issue"] == "figures_dropped"
    assert "1 of 8" in data["warnings"][0]["detail"]


def test_bi_export_dispatches_tableau_in_terminal_mode(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    doc = _bi_doc(tmp_path, {"target": "tableau"})
    fake_service.responses[_EXPORT_TABLEAU] = Path("dashboard_42_tableau.twbx")
    data, _ = dashboard_workbook.dashboard_bi_export(
        _inv("dashboard.bi-export", extra_args=["42"], input_file=doc)
    )
    assert fake_service.call_log[-1] == (_EXPORT_TABLEAU, {"dashboard_id": 42})
    assert data == {"output_path": "dashboard_42_tableau.twbx"}


@pytest.mark.parametrize(
    "payload",
    [{"target": "powerbi"}, {"target": "tableau"}, {"target": "powerbi", "output_path": "o.zip"}],
)
def test_bi_export_embedded_points_user_to_export_dialog(
    fake_service: FakeMammothService,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    payload: dict[str, object],
) -> None:
    """The export route needs the Authorization header, so a link handed to the
    user's browser 401s: embedded, the command refuses and names the dialog."""
    cwd = tmp_path / "server-cwd"
    cwd.mkdir()
    monkeypatch.chdir(cwd)
    doc = json.dumps(payload)
    token = _enter_embedded_call()
    try:
        with pytest.raises(CliError) as excinfo:
            dashboard_workbook.dashboard_bi_export(
                _inv("dashboard.bi-export", extra_args=["42"], input_file=doc)
            )
    finally:
        embedded.leave(token)

    assert excinfo.value.code == "unsupported_contract"
    assert "Publish" in excinfo.value.message
    assert "Export to Power BI / Export to Tableau" in excinfo.value.message
    assert fake_service.call_log == []
    assert list(cwd.iterdir()) == []


@pytest.mark.parametrize(
    "command_id",
    ["dashboard.assess-pbix", "dashboard.assess-twb", "dashboard.import-workbook"],
)
def test_workbook_upload_commands_point_agent_to_import_page(command_id: str) -> None:
    """These commands take a local workbook file the in-product agent can never
    receive; the manifest must tell the agent to send the user to the import page
    instead of retrying the upload itself."""
    commands = {str(record["command_id"]): record for record in load_commands()}
    restrictions = str(commands[command_id]["known_restrictions"])
    assert "cannot reach the agent" in restrictions
    assert "/workspaces/{workspace_id}/publish/import" in restrictions
    assert "Publish → Import" in restrictions


def test_canvas_restore_hint_points_to_chat_history_for_target_sequence() -> None:
    """Live-eval evidence (T1-D-09): 'I messed up the board, put it back to how
    it was before' -- dashboard.canvas.restore takes a target_sequence but
    nothing told the agent where a valid one comes from. dashboard chat
    history's revisions[] is that version list (sequence/updated_at/
    updated_by_name, oldest first); the restore hint must say so.
    """
    commands = {str(record["command_id"]): record for record in load_commands()}
    restrictions = str(commands["dashboard.canvas.restore"]["known_restrictions"])
    assert "dashboard chat history" in restrictions
    assert "revisions" in restrictions
    assert "target_sequence" in restrictions


def test_chat_history_hint_documents_revisions_field() -> None:
    """revisions[] is real on the wire (extra=allow passthrough -- the pinned
    SDK response model only declares messages/sequence/history_index) but was
    never documented, so an agent had no a-priori reason to look for it."""
    commands = {str(record["command_id"]): record for record in load_commands()}
    restrictions = str(commands["dashboard.chat.history"]["known_restrictions"])
    assert "revisions" in restrictions
    assert "sequence" in restrictions
    assert "canvas restore" in restrictions


def test_bi_export_refuses_an_existing_file_unless_overwrite(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    destination = tmp_path / "board.zip"
    destination.write_bytes(b"old")
    doc = _bi_doc(tmp_path, {"target": "powerbi", "output_path": str(destination)})
    with pytest.raises(CliError) as excinfo:
        dashboard_workbook.dashboard_bi_export(
            _inv("dashboard.bi-export", extra_args=["42"], input_file=doc)
        )
    assert excinfo.value.code == "file_exists"
    assert fake_service.call_log == []
    fake_service.responses[_EXPORT_POWERBI] = destination
    data, _ = dashboard_workbook.dashboard_bi_export(
        _inv("dashboard.bi-export", extra_args=["42"], input_file=doc, overwrite=True)
    )
    assert data["output_path"] == str(destination)


# --- dashboard share: the server's publish precondition, before the dry-run ----------


@pytest.mark.parametrize(
    "users",
    [
        [{"email": "a@example.com"}],
        [{"email": "a@example.com", "role": "dashboard_viewer", "shared": "true"}],
        [{"email": "a@example.com", "role": "dashboard_editor"}, {"email": "b@example.com"}],
    ],
)
def test_sharing_a_viewer_before_publish_is_refused_as_the_server_does(
    users: list[dict[str, str]],
) -> None:
    with pytest.raises(CliError) as excinfo:
        dashboard_cmd.refuse_viewer_share_before_publish(762, "mammoth", users)
    assert excinfo.value.code == "dashboard_not_published"
    assert excinfo.value.hint is not None and "publish-presentation" in excinfo.value.hint


@pytest.mark.parametrize(
    ("type_of_auth", "users"),
    [
        ("public", None),
        ("mammoth", [{"email": "a@example.com", "role": "dashboard_editor"}]),
        ("mammoth", [{"email": "a@example.com", "shared": False}]),
        ("mammoth", None),
    ],
)
def test_a_share_the_server_accepts_before_publish_is_not_refused(
    type_of_auth: str, users: list[dict[str, object]] | None
) -> None:
    dashboard_cmd.refuse_viewer_share_before_publish(762, type_of_auth, users)
