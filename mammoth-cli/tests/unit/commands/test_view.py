"""Unit tests for the sub-client-backed ``view`` command handlers."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from mammoth_cli.commands import view as view_cmd
from mammoth_cli.commands.view import aggregate as view_aggregate
from mammoth_cli.commands.view._common import DATASET_META_FIELDS, VIEW_META_FIELDS
from mammoth_cli.commands.view_profile import view_data_profile
from mammoth_cli.context.resolver import ExplicitLogin
from mammoth_cli.errors.envelope import CliError
from mammoth_cli.runtime import embedded
from mammoth_cli.runtime.invocation import Invocation
from mammoth_cli.services.testing import FakeMammothService
from mammoth_cli.testing import login_default_profile

_VIEW_LIST = "mammoth.api.dataviews.DataviewsAPI.list"
_DATASETS_LIST_ALL = "mammoth.api.datasets.DatasetsAPI.list_all"
_ACTIVE_USER_LIST = "mammoth.api.dataviews.DataviewsAPI.active_users"
_ACTIVE_USER_MARK = "mammoth.api.dataviews.DataviewsAPI.mark_active"
_BULK_DELETE = "mammoth.api.dataviews.DataviewsAPI.bulk_delete"
_PARAMETER_CONTEXT = "mammoth.api.dataviews.DataviewsAPI.parameter_context"
_PREVIEW = "mammoth.api.dataviews.DataviewsAPI.preview"
_DATAVIEW_GET = "mammoth.api.dataviews.DataviewsAPI.get"
_DATASET_GET = "mammoth.api.datasets.DatasetsAPI.get"
_RESTORE = "mammoth.api.dataviews.DataviewsAPI.restore"
_TRASH = "mammoth.api.dataviews.DataviewsAPI.trash"
_UPDATE = "mammoth.api.dataviews.DataviewsAPI.update"
_DATA_GET = "mammoth.api.dataviews.DataviewsAPI.get_data"
_DATA_QUERY = "mammoth.api.dataviews.DataviewsAPI.query_data"
_DATA_AGGREGATE = "mammoth.api.dataviews.DataviewsAPI.aggregate"
_DATA_EXPLORE = "mammoth.api.dataviews.DataviewsAPI.explore"
_EXPORTABLE_GET = "mammoth.api.dataviews.DataviewsAPI.get_exportable_config"
_EXPORTABLE_APPLY = "mammoth.api.dataviews.DataviewsAPI.apply_exportable_config"
_FIND_DATASET = "mammoth.api.pipeline.PipelineAPI.find_dataset_for_dataview"
_CF_CREATE = "mammoth.api.dataviews.DataviewsAPI.conditional_format_create"
_CF_DELETE_ALL = "mammoth.api.dataviews.DataviewsAPI.conditional_format_delete"
_CF_LIST = "mammoth.api.dataviews.DataviewsAPI.conditional_format_list"
_CF_UPDATE = "mammoth.api.dataviews.DataviewsAPI.conditional_format_update"

_CKPT_CREATE = "mammoth.api.checkpoints.CheckpointsAPI.create"
_CKPT_DELETE = "mammoth.api.checkpoints.CheckpointsAPI.delete"
_CKPT_GET = "mammoth.api.checkpoints.CheckpointsAPI.get"
_CKPT_LIST = "mammoth.api.checkpoints.CheckpointsAPI.list"
_CKPT_UPDATE = "mammoth.api.checkpoints.CheckpointsAPI.update"

_DC_CREATE = "mammoth.api.data_checks.DataChecksAPI.create"
_DC_DELETE = "mammoth.api.data_checks.DataChecksAPI.delete"
_DC_GET = "mammoth.api.data_checks.DataChecksAPI.get"
_DC_LIST = "mammoth.api.data_checks.DataChecksAPI.list"
_DC_UPDATE = "mammoth.api.data_checks.DataChecksAPI.update"

_DERIV_CREATE = "mammoth.api.derivatives.DerivativesAPI.create"
_DERIV_DATA = "mammoth.api.derivatives.DerivativesAPI.data"
_DERIV_DELETE = "mammoth.api.derivatives.DerivativesAPI.delete"
_DERIV_LIST = "mammoth.api.derivatives.DerivativesAPI.list"
_DERIV_UPDATE = "mammoth.api.derivatives.DerivativesAPI.update"

_VER_APPLY = "mammoth.api.pipeline_versions.PipelineVersionsAPI.apply"
_VER_DELETE = "mammoth.api.pipeline_versions.PipelineVersionsAPI.delete"
_VER_GET = "mammoth.api.pipeline_versions.PipelineVersionsAPI.get"
_VER_LIST = "mammoth.api.pipeline_versions.PipelineVersionsAPI.list"
_VER_UPDATE = "mammoth.api.pipeline_versions.PipelineVersionsAPI.update"

_AI_GEN_DATA = "mammoth.api.ai.AIAPI.generate_data"
_AI_GEN_INFO = "mammoth.api.ai.AIAPI.get_data_gen_info"
_AI_PROFILE = "mammoth.api.ai.AIAPI.generate_profile"

_DRAFT_COMMAND = "mammoth.api.pipeline.PipelineAPI.command"
_PIPE_EDIT = "mammoth.api.pipeline.PipelineAPI.edit_pipeline"
_PIPE_GET = "mammoth.api.pipeline.PipelineAPI.get_pipeline"
_PIPE_ITEMS = "mammoth.api.pipeline.PipelineAPI.items"
_PIPE_ITEMS_ALL = "mammoth.api.pipeline.PipelineAPI.items_all"
_PIPE_RERUN = "mammoth.api.pipeline.PipelineAPI.rerun"
_PIPE_WAIT = "mammoth.api.pipeline.PipelineAPI.wait_for_pipeline"

_TASK_ADD = "mammoth.api.pipeline.PipelineAPI.add_task"
_TASK_DELETE = "mammoth.api.pipeline.PipelineAPI.delete_task"
_TASK_GET = "mammoth.api.pipeline.PipelineAPI.get_task"
_TASK_LIST = "mammoth.api.pipeline.PipelineAPI.list_tasks"
_TASK_PREVIEW = "mammoth.api.pipeline.PipelineAPI.preview_task"
_TASK_UPDATE = "mammoth.api.pipeline.PipelineAPI.update_task"

_EXPORT_CREATE = "mammoth.api.exports.ExportsAPI.create"
_EXPORT_CSV = "mammoth.api.exports.ExportsAPI.to_csv"
_EXPORT_CSV_URL = "mammoth.api.exports.ExportsAPI.to_csv_url"
_EXPORT_DELETE = "mammoth.api.exports.ExportsAPI.delete"
_EXPORT_GET = "mammoth.api.exports.ExportsAPI.get"
_EXPORT_LIST = "mammoth.api.exports.ExportsAPI.list"
_EXPORT_PUBLISH_DB = "mammoth.api.exports.ExportsAPI.publish_db"
_EXPORT_PUBLISH_DB_UPDATE = "mammoth.api.exports.ExportsAPI.publish_db_update"
_EXPORT_UPDATE = "mammoth.api.exports.ExportsAPI.update"

_VALID_EXPORT_SPEC = {
    "DATAVIEW_ID": 7,
    "handler_type": "csv_file",
    "trigger_type": "none",
    "target_properties": {},
    "additional_properties": {},
    "run_immediately": True,
}


@pytest.fixture(autouse=True)
def _env_auth(isolated_cli_config: Path) -> None:
    """Authenticate every test with a saved default profile."""
    login_default_profile()


#: `fields` values the read-meta lookup sends to name the dataset and view a read used.
_META_LOOKUP_FIELDS = (VIEW_META_FIELDS, DATASET_META_FIELDS)


#: The read a download makes after writing, for the date formats it wrote (#15).
_FORMATS_READ = (_DATAVIEW_GET, {"dataset_id": 9, "dataview_id": 7, "project_id": None})


def _without_meta(
    call_log: list[tuple[str, dict[str, object]]],
) -> list[tuple[str, dict[str, object]]]:
    """The calls a handler made for its own work, minus the source-name lookups."""
    return [
        c
        for c in call_log
        if not (c[0] in (_DATAVIEW_GET, _DATASET_GET) and c[1].get("fields") in _META_LOOKUP_FIELDS)
    ]


def _inv(command_id: str, **overrides: object) -> Invocation:
    return Invocation(command_id=command_id, **overrides)  # type: ignore[arg-type]


def _doc(tmp_path: Path, payload: dict[str, object]) -> str:
    doc = tmp_path / "in.json"
    doc.write_text(json.dumps(payload), encoding="utf-8")
    return str(doc)


# ── view.list / view.bulk-delete ───────────────────────────────────────────


def test_view_list_requires_project(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        view_cmd.view_list(_inv("view.list", extra_args=["9"]))
    assert excinfo.value.code == "project_required"


def test_view_list_without_dataset_id_walks_every_dataset_in_the_project(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    """Item G: an agent's first move is often `view list` before it has any
    dataset id yet. It must not fail outright; it lists across the project."""
    fake_service.responses[_DATASETS_LIST_ALL] = {
        "datasets": [{"id": 9, "name": "a"}, {"id": 10, "name": "b"}]
    }
    fake_service.responses[_VIEW_LIST] = {"dataviews": [{"id": 501, "name": "v"}]}
    doc = _doc(tmp_path, {"full": True})
    data, _ = view_cmd.view_list(_inv("view.list", project=180, input_file=doc))
    assert data["dataviews"] == [
        {"id": 501, "name": "v", "dataset_id": 9},
        {"id": 501, "name": "v", "dataset_id": 10},
    ]
    assert data["datasets_visited"] == 2
    assert "next_dataset_offset" not in data
    dataset_calls = [c for c in _without_meta(fake_service.call_log) if c[0] == _VIEW_LIST]
    assert [c[1]["dataset_id"] for c in dataset_calls] == [9, 10]


def test_view_list_without_dataset_id_pages_past_the_view_floor(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    """Once enough views have been collected, later datasets are deferred to
    a resumable `dataset_offset`, never silently dropped."""
    fake_service.responses[_DATASETS_LIST_ALL] = {"datasets": [{"id": 9}, {"id": 10}, {"id": 11}]}
    fake_service.responses[_VIEW_LIST] = {
        "dataviews": [{"id": i} for i in range(view_cmd._VIEW_LIST_ALL_DATASETS_MIN_VIEWS)]
    }
    data, _ = view_cmd.view_list(_inv("view.list", project=180))
    assert data["datasets_visited"] == 1
    assert data["next_dataset_offset"] == 1

    doc = _doc(tmp_path, {"dataset_offset": 1})
    data, _ = view_cmd.view_list(_inv("view.list", project=180, input_file=doc))
    assert data["datasets_visited"] == 1
    assert data["next_dataset_offset"] == 2
    resumed_calls = [c for c in _without_meta(fake_service.call_log) if c[0] == _VIEW_LIST]
    # Each walk reads its first wave of datasets together, from where it starts.
    assert [c[1]["dataset_id"] for c in resumed_calls] == [9, 10, 11, 10, 11]


def test_view_list_without_dataset_id_caps_the_datasets_read_per_call(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    """Datasets holding no views still cost a request each: the walk stops at a
    fixed number and says where to resume."""
    cap = view_cmd._VIEW_LIST_ALL_DATASETS_MAX_VISITS
    fake_service.responses[_DATASETS_LIST_ALL] = {"datasets": [{"id": i} for i in range(cap + 10)]}
    fake_service.responses[_VIEW_LIST] = {"dataviews": []}
    doc = _doc(tmp_path, {"full": True})
    data, _ = view_cmd.view_list(_inv("view.list", project=180, input_file=doc))
    view_calls = [c for c in _without_meta(fake_service.call_log) if c[0] == _VIEW_LIST]
    assert len(view_calls) == cap
    assert data["datasets_visited"] == cap
    assert data["next_dataset_offset"] == cap


def test_view_list_passes_dataset_and_project(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    doc = _doc(tmp_path, {"full": True})
    view_cmd.view_list(_inv("view.list", project=180, extra_args=["9"], input_file=doc))
    assert _without_meta(fake_service.call_log) == [
        (_VIEW_LIST, {"dataset_id": 9, "project_id": 180})
    ]


def test_view_list_forwards_limit_sort(fake_service: FakeMammothService, tmp_path: Path) -> None:
    doc = _doc(tmp_path, {"limit": 10, "sort": "(name:asc)", "full": True})
    view_cmd.view_list(_inv("view.list", project=180, extra_args=["9"], input_file=doc))
    assert _without_meta(fake_service.call_log) == [
        (_VIEW_LIST, {"dataset_id": 9, "project_id": 180, "limit": 10, "sort": "(name:asc)"})
    ]


def test_bulk_delete_requires_dataview_ids(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        view_cmd.view_bulk_delete(_inv("view.bulk-delete", project=180, extra_args=["9"], yes=True))
    assert excinfo.value.code == "missing_field"


def test_bulk_delete_blocked_without_confirmation(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    doc = _doc(tmp_path, {"dataview_ids": [1, 2]})
    with pytest.raises(CliError) as excinfo:
        view_cmd.view_bulk_delete(
            _inv("view.bulk-delete", project=180, extra_args=["9"], input_file=doc, output="json")
        )
    assert excinfo.value.code == "confirmation_required"
    assert _without_meta(fake_service.call_log) == []


def test_bulk_delete_proceeds_with_yes(fake_service: FakeMammothService, tmp_path: Path) -> None:
    doc = _doc(tmp_path, {"dataview_ids": [1, 2]})
    view_cmd.view_bulk_delete(
        _inv("view.bulk-delete", project=180, extra_args=["9"], input_file=doc, yes=True)
    )
    assert _without_meta(fake_service.call_log) == [
        (_BULK_DELETE, {"dataset_id": 9, "dataview_ids": [1, 2], "project_id": 180})
    ]


# ── dataset_id + dataview_id (project-scoped) ──────────────────────────────


def test_active_user_list_passes_ids(fake_service: FakeMammothService) -> None:
    view_cmd.view_active_user_list(
        _inv("view.active-user.list", project=180, extra_args=["7", "9"])
    )
    assert _without_meta(fake_service.call_log) == [
        (_ACTIVE_USER_LIST, {"dataset_id": 9, "dataview_id": 7, "project_id": 180})
    ]


def test_active_user_list_requires_view_id(fake_service: FakeMammothService) -> None:
    # The view id is the only required positional now; the dataset is optional
    # and resolved from the view when omitted.
    with pytest.raises(CliError) as excinfo:
        view_cmd.view_active_user_list(_inv("view.active-user.list", project=180, extra_args=[]))
    assert excinfo.value.code == "missing_argument"


def test_active_user_mark_passes_ids(fake_service: FakeMammothService) -> None:
    view_cmd.view_active_user_mark(
        _inv("view.active-user.mark", project=180, extra_args=["7", "9"])
    )
    assert _without_meta(fake_service.call_log) == [
        (_ACTIVE_USER_MARK, {"dataset_id": 9, "dataview_id": 7, "project_id": 180})
    ]


def test_parameter_context_passes_ids(fake_service: FakeMammothService) -> None:
    view_cmd.view_parameter_context(
        _inv("view.parameter-context", project=180, extra_args=["7", "9"])
    )
    assert _without_meta(fake_service.call_log) == [
        (_PARAMETER_CONTEXT, {"dataset_id": 9, "dataview_id": 7, "project_id": 180})
    ]


def test_preview_passes_ids_with_default_rows(fake_service: FakeMammothService) -> None:
    # Preview fetches the display-name map first (drives relabel and the
    # show-every-column default), then previews with the default 50 rows. With
    # the fake returning no metadata, the column count is unknown so no cols cap
    # is sent (the endpoint keeps its own default).
    view_cmd.view_preview(_inv("view.preview", project=180, extra_args=["7", "9"]))
    assert _without_meta(fake_service.call_log) == [
        (_DATAVIEW_GET, {"dataset_id": 9, "dataview_id": 7, "project_id": 180}),
        (_PREVIEW, {"dataset_id": 9, "dataview_id": 7, "project_id": 180, "rows": 50}),
    ]


def test_preview_forwards_rows_cols(fake_service: FakeMammothService, tmp_path: Path) -> None:
    doc = _doc(tmp_path, {"rows": 5, "cols": 3})
    view_cmd.view_preview(_inv("view.preview", project=180, extra_args=["7", "9"], input_file=doc))
    assert _without_meta(fake_service.call_log) == [
        (_DATAVIEW_GET, {"dataset_id": 9, "dataview_id": 7, "project_id": 180}),
        (_PREVIEW, {"dataset_id": 9, "dataview_id": 7, "project_id": 180, "rows": 5, "cols": 3}),
    ]


def test_preview_trims_unheaded_system_value_from_positional_rows(
    fake_service: FakeMammothService,
) -> None:
    """Keep array rows aligned when the backend appends its identity value."""
    fake_service.responses[_DATAVIEW_GET] = {
        "metadata": [
            {"internal_name": "column_1", "display_name": "name"},
            {"internal_name": "column_2", "display_name": "amount"},
        ]
    }
    fake_service.responses[_PREVIEW] = {
        "columns": ["column_1", "column_2"],
        "data": [["A", "10", 987654321]],
    }
    data, _ = view_cmd.view_preview(_inv("view.preview", project=180, extra_args=["7", "9"]))
    assert data == {"columns": ["name", "amount"], "data": [["A", "10"]]}


def test_preview_trims_unheaded_system_value_from_real_rows_shape(
    fake_service: FakeMammothService,
) -> None:
    """Handle the live preview envelope's ``columns`` plus ``rows`` keys."""
    fake_service.responses[_DATAVIEW_GET] = {
        "metadata": [
            {"internal_name": "column_1", "display_name": "name"},
            {"internal_name": "column_2", "display_name": "amount"},
        ]
    }
    fake_service.responses[_PREVIEW] = {
        "columns": ["column_1", "column_2"],
        "rows": [["A", "10", 987654321]],
    }
    data, _ = view_cmd.view_preview(_inv("view.preview", project=180, extra_args=["7", "9"]))
    assert data == {"columns": ["name", "amount"], "rows": [["A", "10"]]}


def test_preview_preserves_unknown_multiple_extra_values(
    fake_service: FakeMammothService,
) -> None:
    """Do not silently discard more than the one known identity value."""
    fake_service.responses[_DATAVIEW_GET] = {
        "metadata": [
            {"internal_name": "column_1", "display_name": "name"},
            {"internal_name": "column_2", "display_name": "amount"},
        ]
    }
    fake_service.responses[_PREVIEW] = {
        "columns": ["column_1", "column_2"],
        "data": [["A", "10", 987654321, "unexpected"]],
    }
    data, _ = view_cmd.view_preview(_inv("view.preview", project=180, extra_args=["7", "9"]))
    assert data == {
        "columns": ["name", "amount"],
        "data": [["A", "10", 987654321, "unexpected"]],
    }


def test_preview_defaults_cols_to_column_count(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    # When metadata is available, the preview requests exactly the real column
    # count so every column shows (system columns like ``hash`` are excluded).
    fake_service.responses[_DATAVIEW_GET] = {
        "metadata": [
            {"internal_name": "column_1", "display_name": "a"},
            {"internal_name": "column_2", "display_name": "b"},
            {"internal_name": "column_3", "display_name": "revenue"},
        ]
    }
    view_cmd.view_preview(_inv("view.preview", project=180, extra_args=["7", "9"]))
    assert _without_meta(fake_service.call_log)[-1] == (
        _PREVIEW,
        {"dataset_id": 9, "dataview_id": 7, "project_id": 180, "rows": 50, "cols": 3},
    )


def test_restore_passes_ids(fake_service: FakeMammothService) -> None:
    view_cmd.view_restore(_inv("view.restore", project=180, extra_args=["7", "9"]))
    assert _without_meta(fake_service.call_log) == [
        (_RESTORE, {"dataset_id": 9, "dataview_id": 7, "project_id": 180})
    ]


def test_trash_passes_ids(fake_service: FakeMammothService) -> None:
    view_cmd.view_trash(_inv("view.trash", project=180, extra_args=["7", "9"]))
    assert _without_meta(fake_service.call_log) == [
        (_TRASH, {"dataset_id": 9, "dataview_id": 7, "project_id": 180})
    ]


def test_update_rejects_missing_patch_data_without_dispatch(
    fake_service: FakeMammothService,
) -> None:
    with pytest.raises(CliError) as excinfo:
        view_cmd.view_update(_inv("view.update", project=180, extra_args=["7", "9"]))
    assert excinfo.value.code == "unsupported_contract"
    assert excinfo.value.details["blocker"] == "B09 DATAVIEW_INPUT_UNTYPED"
    assert _without_meta(fake_service.call_log) == []


def test_update_rejects_raw_patch_without_dispatch(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    doc = _doc(tmp_path, {"patch_data": [{"op": "replace", "path": "/name", "value": "x"}]})
    with pytest.raises(CliError) as excinfo:
        view_cmd.view_update(
            _inv("view.update", project=180, extra_args=["7", "9"], input_file=doc)
        )
    assert excinfo.value.code in {"unsupported_contract", "unknown_input_field"}
    assert _without_meta(fake_service.call_log) == []


def test_data_get_passes_ids(fake_service: FakeMammothService) -> None:
    view_cmd.view_data_get(_inv("view.data.get", project=180, extra_args=["7", "9"]))
    assert _without_meta(fake_service.call_log) == [
        (_DATAVIEW_GET, {"dataset_id": 9, "dataview_id": 7, "project_id": 180}),
        (_DATA_GET, {"dataset_id": 9, "dataview_id": 7, "project_id": 180}),
    ]


def test_data_get_forwards_timeout_poll_interval(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    doc = _doc(tmp_path, {"timeout": 30, "poll_interval": 1})
    view_cmd.view_data_get(
        _inv("view.data.get", project=180, extra_args=["7", "9"], input_file=doc)
    )
    assert _without_meta(fake_service.call_log) == [
        (_DATAVIEW_GET, {"dataset_id": 9, "dataview_id": 7, "project_id": 180}),
        (
            _DATA_GET,
            {
                "dataset_id": 9,
                "dataview_id": 7,
                "project_id": 180,
                "timeout": 30,
                "poll_interval": 1,
            },
        ),
    ]


def test_data_get_relabels_and_drops_system_columns(
    fake_service: FakeMammothService,
) -> None:
    # Data rows come back keyed by internal ids plus the system ``hash`` column;
    # the handler relabels to display names and drops ``hash``.
    fake_service.responses["mammoth.api.dataviews.DataviewsAPI.get"] = {
        "row_count": 1,
        "metadata": [
            {"internal_name": "column_1", "display_name": "store"},
            {"internal_name": "column_2", "display_name": "revenue"},
        ],
    }
    fake_service.responses[_DATA_GET] = {
        "data": [{"column_1": "A", "column_2": "10", "hash": "deadbeef"}]
    }
    data, _ = view_cmd.view_data_get(_inv("view.data.get", project=180, extra_args=["7", "9"]))
    assert data.pop("column_checks")["rows_checked"] == 1
    assert data == {
        "data": [{"store": "A", "revenue": "10"}],
        "duplicates": {
            "exact_duplicate_rows": 0,
            "rows_checked": 1,
            "row_count": 1,
            "scope": "every row of the view",
        },
        "rows_returned": 1,
        "rows_total_in_page": 1,
        "paging": {
            "offset": 0,
            "limit": 50,
            "count": 1,
            "next_offset": None,
            "next_command": None,
            "previous_offset": None,
            "previous_command": None,
        },
        "truncated": False,
    }


def test_data_get_uses_renamed_column_names(fake_service: FakeMammothService) -> None:
    # A rename lives in display_properties.COLUMN_NAMES; metadata keeps the
    # pipeline's name. Rows must carry the name the user sees.
    fake_service.responses["mammoth.api.dataviews.DataviewsAPI.get"] = {
        "metadata": [
            {"internal_name": "column_1", "display_name": "store"},
            {"internal_name": "column_2", "display_name": "rev"},
        ],
        "display_properties": {"COLUMN_NAMES": {"column_2": "Revenue"}},
    }
    fake_service.responses[_DATA_GET] = {"data": [{"column_1": "A", "column_2": "10"}]}
    data, _ = view_cmd.view_data_get(_inv("view.data.get", project=180, extra_args=["7", "9"]))
    assert data["data"] == [{"store": "A", "Revenue": "10"}]


def test_data_get_offset_reads_a_later_page_through_the_query_route(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    fake_service.responses["mammoth.api.dataviews.DataviewsAPI.get"] = {
        "metadata": [{"internal_name": "column_1", "display_name": "n", "type": "NUMERIC"}]
    }
    fake_service.responses["mammoth.api.dataviews.DataviewsAPI.query_data"] = {
        "data": [{"column_1": 36}, {"column_1": 37}]
    }
    doc = tmp_path / "in.json"
    doc.write_text('{"offset": 35, "limit": 2}', encoding="utf-8")
    data, _ = view_cmd.view_data_get(
        _inv("view.data.get", project=180, extra_args=["7", "9"], input_file=str(doc))
    )
    query = [c for c in _without_meta(fake_service.call_log) if c[0].endswith("query_data")]
    assert query == [
        (
            "mammoth.api.dataviews.DataviewsAPI.query_data",
            {"dataset_id": 9, "dataview_id": 7, "project_id": 180, "offset": 36, "limit": 2},
        )
    ]
    assert data["data"] == [{"n": 36}, {"n": 37}]


def test_data_get_adds_column_warnings(fake_service: FakeMammothService) -> None:
    fake_service.responses["mammoth.api.dataviews.DataviewsAPI.get"] = {
        "metadata": [{"internal_name": "column_1", "display_name": "price", "type": "TEXT"}]
    }
    fake_service.responses[_DATA_GET] = {
        "data": [{"column_1": v} for v in ("1.5", "2", "3", "4", "N/A")]
    }
    data, _ = view_cmd.view_data_get(_inv("view.data.get", project=180, extra_args=["7", "9"]))
    assert [w["issue"] for w in data["column_warnings"]] == ["numbers_stored_as_text"]
    assert "convert-type 7" in data["column_warnings"][0]["fix"]


def _duplicates_read(
    fake_service: FakeMammothService, rows: list[dict[str, Any]], view_rows: int | None = None
) -> None:
    fake_service.responses["mammoth.api.dataviews.DataviewsAPI.get"] = {
        "row_count": len(rows) if view_rows is None else view_rows,
        "metadata": [{"internal_name": "column_1", "display_name": "n", "type": "NUMERIC"}],
    }
    fake_service.responses[_DATA_GET] = {"data": rows}
    fake_service.responses["mammoth.api.dataviews.DataviewsAPI.query_data"] = {"data": rows}


def test_data_get_says_positively_that_no_row_is_duplicated(
    fake_service: FakeMammothService,
) -> None:
    _duplicates_read(fake_service, [{"column_1": n} for n in range(50)])
    data, _ = view_cmd.view_data_get(_inv("view.data.get", project=180, extra_args=["7", "9"]))
    assert data["duplicates"] == {
        "exact_duplicate_rows": 0,
        "rows_checked": 50,
        "row_count": 50,
        "scope": "every row of the view",
    }
    assert "column_warnings" not in data


def test_data_get_counts_exact_duplicates_over_the_whole_view(
    fake_service: FakeMammothService,
) -> None:
    _duplicates_read(fake_service, [{"column_1": n % 4} for n in range(10)])
    data, _ = view_cmd.view_data_get(_inv("view.data.get", project=180, extra_args=["7", "9"]))
    assert data["duplicates"]["exact_duplicate_rows"] == 6
    assert data["duplicates"]["row_count"] == 10


def test_a_page_shorter_than_the_view_is_not_called_every_row(
    fake_service: FakeMammothService,
) -> None:
    # 410 rows in the view, the route's first page holds 400: no "every row" claim (#335).
    _duplicates_read(fake_service, [{"column_1": n} for n in range(400)], view_rows=410)
    data, _ = view_cmd.view_data_get(_inv("view.data.get", project=180, extra_args=["7", "9"]))
    facts = data["duplicates"]
    assert facts["scope"] == "this page only" and "row_count" not in facts
    assert "discard-duplicates 7" in facts["table_wide_check"]


def test_a_later_page_names_the_table_wide_duplicate_check(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    _duplicates_read(fake_service, [{"column_1": n} for n in range(2)])
    doc = tmp_path / "in.json"
    doc.write_text('{"offset": 36, "limit": 2}', encoding="utf-8")
    data, _ = view_cmd.view_data_get(
        _inv("view.data.get", project=180, extra_args=["7", "9"], input_file=str(doc))
    )
    facts = data["duplicates"]
    assert facts["scope"] == "this page only" and "row_count" not in facts
    assert facts["exact_duplicate_rows_in_page"] == 0 and facts["rows_checked"] == 2
    assert "discard-duplicates 7" in facts["table_wide_check"]
    assert "--dry-run" in facts["table_wide_check"]


def test_join_check_reports_match_rate_and_unmatched_keys() -> None:
    before = {"row_count": 40, "columns": {"column_1": "cust_ref"}, "rows": []}
    after = {
        "row_count": 40,
        "columns": {"column_1": "cust_ref", "column_9": "name"},
        "rows": [{"cust_ref": "C1", "name": "Acme"}, {"cust_ref": "C99", "name": None}],
    }
    doc = {"on": [{"left": "cust_ref", "right": "id"}]}
    check = view_cmd.with_join_check({"status": "done"}, before, after, doc)["join_check"]
    assert check["columns_added"] == ["name"]
    assert (check["unmatched_rows"], check["match_rate"]) == (1, 0.5)
    assert check["unmatched_keys"] == ["C99"]
    assert any("found no match" in n for n in check["notes"])
    assert any("first 2 rows only" in n for n in check["notes"])


def test_join_check_counts_the_whole_view_when_the_sample_all_matched() -> None:
    before = {"row_count": 201910, "columns": {"column_1": "Customer ID"}, "rows": []}
    after = {
        "row_count": 201910,
        "columns": {"column_1": "Customer ID", "column_9": "First invoice"},
        "rows": [{"Customer ID": "16348", "First invoice": "05-Oct-2010"}],
        "unmatched_total": 53313,
    }
    doc = {"on": [{"left": "Customer ID", "right": "Customer ID"}]}
    check = view_cmd.with_join_check({}, before, after, doc)["join_check"]
    assert (check["unmatched_rows"], check["rows_checked"]) == (53313, 201910)
    assert check["match_rate"] == 0.736
    assert any("53313 of 201910 rows found no match" in n for n in check["notes"])
    assert not any("first" in n for n in check["notes"])


def _overlap(**fields: Any) -> dict[str, Any]:
    """A join key-overlap preview that ran (``join_dry_run_preview``'s shape)."""
    return {
        "checked": True,
        "unmatched_keys": [],
        "right_rows_checked": 0,
        "right_match_rate": None,
        "right_unmatched_rows": 0,
        "right_unmatched_key_count": 0,
        "right_unmatched_keys": [],
        **fields,
    }


def test_join_check_lists_unmatched_keys_past_the_first_page() -> None:
    """mammothsdk#381 item 4: unmatched_keys was [] with 3,399 unmatched rows."""
    before = {"row_count": 70000, "columns": {"column_1": "School"}, "rows": []}
    after = {
        "row_count": 70000,
        "columns": {"column_1": "School", "column_9": "Region"},
        "rows": [{"School": "S0001", "Region": "North"}],
        "unmatched_total": 3399,
    }
    doc = {"join_type": "LEFT", "on": [{"left": "School", "right": "Code"}]}
    right = _overlap(unmatched_keys=["S0150", "S0151"])
    check = view_cmd.with_join_check({}, before, after, doc, right)["join_check"]
    assert check["unmatched_rows"] == 3399
    assert check["unmatched_keys"] == ["S0150", "S0151"]


def test_outer_join_rows_from_keys_only_the_other_view_has_are_not_repeats() -> None:
    """mammothsdk#381 item 4: OUTER's right-only rows were reported as a repeating key."""
    cols = {"column_1": "k"}
    doc = {"join_type": "OUTER", "on": [{"left": "k", "right": "k"}]}
    only_right = view_cmd.with_join_check(
        {},
        {"row_count": 300, "columns": cols},
        {"row_count": 320, "columns": cols},
        doc,
        _overlap(right_unmatched_rows=20, right_unmatched_key_count=20),
    )["join_check"]
    assert any(
        "20 of the 20 added rows are keys only the other view has" in n for n in only_right["notes"]
    )
    assert not any("repeat" in n for n in only_right["notes"])
    both = view_cmd.with_join_check(
        {},
        {"row_count": 300, "columns": cols},
        {"row_count": 325, "columns": cols},
        doc,
        _overlap(right_unmatched_rows=20, right_unmatched_key_count=20),
    )["join_check"]
    assert any(n.startswith("5 rows come from a key that repeats") for n in both["notes"])


def test_join_preview_looks_up_the_other_views_dataset(
    fake_service: FakeMammothService,
) -> None:
    """mammothsdk#381 item 4: with foreign_view alone the overlap never ran."""
    from mammoth_cli.commands.view_ops.transforms import _join_preview

    fake_service.responses["mammoth.api.pipeline.PipelineAPI.find_dataset_for_dataview"] = 55
    fake_service.responses["mammoth.api.dataviews.DataviewsAPI.aggregate"] = {
        "data": [{"group_0": "S1", "agg_0": 2}]
    }
    doc = {"foreign_view": 707, "on": [{"left": "k", "right": "k"}]}
    preview = _join_preview(fake_service, _inv("view.transform.join", project=180), 9, 7, doc)
    assert preview["checked"] is True
    assert ("mammoth.api.pipeline.PipelineAPI.find_dataset_for_dataview", {"dataview_id": 707}) in (
        fake_service.call_log
    )


def test_join_check_flags_repeated_and_dropped_rows() -> None:
    cols = {"column_1": "k"}
    grew = view_cmd.with_join_check(
        {}, {"row_count": 10, "columns": cols}, {"row_count": 14, "columns": cols}, {}
    )["join_check"]
    assert any("added 4 rows" in n for n in grew["notes"])
    shrank = view_cmd.with_join_check(
        {}, {"row_count": 10, "columns": cols}, {"row_count": 7, "columns": cols}, {}
    )["join_check"]
    assert any("3 rows had no match and were dropped" in n for n in shrank["notes"])


def test_data_get_trims_rows_to_the_limit(fake_service: FakeMammothService, tmp_path: Path) -> None:
    fake_service.responses["mammoth.api.dataviews.DataviewsAPI.get"] = {
        "metadata": [{"internal_name": "column_1", "display_name": "n"}]
    }
    fake_service.responses[_DATA_GET] = {"data": [{"column_1": i} for i in range(120)]}
    data, _ = view_cmd.view_data_get(_inv("view.data.get", project=180, extra_args=["7", "9"]))
    assert (data["rows_returned"], data["rows_total_in_page"], data["truncated"]) == (50, 120, True)
    assert len(data["data"]) == 50

    doc = _doc(tmp_path, {"limit": 0, "sequence": 3})
    data, _ = view_cmd.view_data_get(
        _inv("view.data.get", project=180, extra_args=["7", "9"], input_file=doc)
    )
    assert len(data["data"]) == 120 and data["truncated"] is False
    data_calls = [
        kwargs for symbol, kwargs in _without_meta(fake_service.call_log) if symbol == _DATA_GET
    ]
    assert data_calls[-1]["sequence"] == 3


def test_data_query_passes_ids(fake_service: FakeMammothService) -> None:
    view_cmd.view_data_query(_inv("view.data.query", project=180, extra_args=["7", "9"]))
    assert _without_meta(fake_service.call_log) == [
        (_DATAVIEW_GET, {"dataset_id": 9, "dataview_id": 7, "project_id": 180}),
        (_DATA_QUERY, {"dataset_id": 9, "dataview_id": 7, "project_id": 180}),
    ]


def test_exportable_config_get_passes_view_and_explicit_dataset(
    fake_service: FakeMammothService,
) -> None:
    view_cmd.view_exportable_config_get(
        _inv("view.exportable-config.get", project=180, extra_args=["7", "9"])
    )
    assert _without_meta(fake_service.call_log) == [
        (_EXPORTABLE_GET, {"dataset_id": 9, "dataview_id": 7, "project_id": 180})
    ]


def test_exportable_config_rejects_nonpositive_ids_before_service(
    fake_service: FakeMammothService,
) -> None:
    for args in (["0"], ["7", "0"], ["7", "-1"]):
        with pytest.raises(CliError):
            view_cmd.view_exportable_config_get(
                _inv("view.exportable-config.get", project=180, extra_args=args)
            )
    assert _without_meta(fake_service.call_log) == []


def test_exportable_config_apply_requires_exact_confirmation(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    doc = _doc(tmp_path, {"config": {"tasks": []}})
    for confirm in (None, "8"):
        with pytest.raises(CliError):
            view_cmd.view_exportable_config_apply(
                _inv(
                    "view.exportable-config.apply",
                    project=180,
                    extra_args=["7", "9"],
                    input_file=doc,
                    no_input=True,
                    yes=True,
                    confirm=confirm,
                )
            )
    assert _without_meta(fake_service.call_log) == []


def test_exportable_config_apply_passes_exact_confirmation(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    doc = _doc(tmp_path, {"config": {"tasks": []}, "is_paste_mode": True})
    view_cmd.view_exportable_config_apply(
        _inv(
            "view.exportable-config.apply",
            project=180,
            extra_args=["7", "9"],
            input_file=doc,
            no_input=True,
            yes=True,
            confirm="7",
        )
    )
    assert _without_meta(fake_service.call_log) == [
        (
            _EXPORTABLE_APPLY,
            {
                "dataset_id": 9,
                "dataview_id": 7,
                "items": None,
                "config": {"tasks": []},
                "project_id": 180,
                "is_paste_mode": True,
            },
        )
    ]


def test_data_query_forwards_filters(fake_service: FakeMammothService, tmp_path: Path) -> None:
    # The data route takes the backend condition shape with internal column
    # names (forwarding the CLI spec verbatim fails the job with "A clause can
    # only have one key"); display names in ``columns`` are mapped the same way.
    fake_service.responses[_DATAVIEW_GET] = {
        "metadata": [
            {"internal_name": "column_1", "display_name": "a", "type": "TEXT"},
            {"internal_name": "column_2", "display_name": "b", "type": "NUMERIC"},
        ]
    }
    doc = _doc(
        tmp_path,
        {
            "sequence": 1,
            "offset": 10,
            "limit": 100,
            "columns": ["a", "b"],
            "condition": {"column": "b", "operator": ">", "value": 3},
            "sort": "(a:asc)",
        },
    )
    view_cmd.view_data_query(
        _inv("view.data.query", project=180, extra_args=["7", "9"], input_file=doc)
    )
    assert _without_meta(fake_service.call_log) == [
        (_DATAVIEW_GET, {"dataset_id": 9, "dataview_id": 7, "project_id": 180}),
        (
            _DATA_QUERY,
            {
                "dataset_id": 9,
                "dataview_id": 7,
                "project_id": 180,
                "sequence": 1,
                "offset": 10,
                "limit": 100,
                "columns": ["column_1", "column_2"],
                "condition": {"column_2": {"GT": {"VALUE": 3}}},
                "sort": "(a:asc)",
            },
        ),
    ]


def test_data_query_rejects_an_unknown_operator(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    doc = _doc(tmp_path, {"condition": {"column": "a", "operator": "GREATER", "value": 1}})
    with pytest.raises(CliError) as excinfo:
        view_cmd.view_data_query(
            _inv("view.data.query", project=180, extra_args=["7", "9"], input_file=doc)
        )
    assert excinfo.value.code == "invalid_condition"
    assert _without_meta(fake_service.call_log)[-1][0] != _DATA_QUERY


def test_data_query_offset_is_one_based_and_zero_is_refused(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    # A1283: offset 0 did not start at the first row.
    doc = _doc(tmp_path, {"offset": 0})
    with pytest.raises(CliError) as excinfo:
        view_cmd.view_data_query(
            _inv("view.data.query", project=180, extra_args=["7", "9"], input_file=doc)
        )
    assert "1-based" in excinfo.value.message
    assert _without_meta(fake_service.call_log)[-1][0] != _DATA_QUERY


def test_data_get_resolves_dataset_from_view_when_omitted(
    fake_service: FakeMammothService,
) -> None:
    # Only the view id is given: the dataset is resolved from the view via the
    # public pipeline resolver, then forwarded to the SDK call.
    fake_service.responses[_FIND_DATASET] = 9
    view_cmd.view_data_get(_inv("view.data.get", project=180, extra_args=["7"]))
    assert _without_meta(fake_service.call_log) == [
        (_FIND_DATASET, {"dataview_id": 7}),
        (_DATAVIEW_GET, {"dataset_id": 9, "dataview_id": 7, "project_id": 180}),
        (_DATA_GET, {"dataset_id": 9, "dataview_id": 7, "project_id": 180}),
    ]


def test_preview_resolves_dataset_from_view_when_omitted(
    fake_service: FakeMammothService,
) -> None:
    fake_service.responses[_FIND_DATASET] = 9
    view_cmd.view_preview(_inv("view.preview", project=180, extra_args=["7"]))
    assert _without_meta(fake_service.call_log) == [
        (_FIND_DATASET, {"dataview_id": 7}),
        (_DATAVIEW_GET, {"dataset_id": 9, "dataview_id": 7, "project_id": 180}),
        (_PREVIEW, {"dataset_id": 9, "dataview_id": 7, "project_id": 180, "rows": 50}),
    ]


def test_data_query_dataset_from_input_field_skips_resolution(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    # A ``dataset_id`` --input field is honored and skips the browse lookup.
    doc = _doc(tmp_path, {"dataset_id": 9, "limit": 5})
    view_cmd.view_data_query(_inv("view.data.query", project=180, extra_args=["7"], input_file=doc))
    assert _without_meta(fake_service.call_log) == [
        (_DATAVIEW_GET, {"dataset_id": 9, "dataview_id": 7, "project_id": 180}),
        (_DATA_QUERY, {"dataset_id": 9, "dataview_id": 7, "project_id": 180, "limit": 5}),
    ]


# ── view.data.aggregate ─────────────────────────────────────────────────────


def test_data_aggregate_pivot_group_by_and_sum(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    fake_service.responses[_DATAVIEW_GET] = {
        "metadata": [
            {"internal_name": "column_1", "display_name": "Channel", "type": "TEXT"},
            {"internal_name": "column_2", "display_name": "Spend", "type": "NUMERIC"},
        ]
    }
    fake_service.responses[_DATA_AGGREGATE] = {
        "data": [{"group_0": "Email", "agg_0": 120}, {"group_0": "Search", "agg_0": 80}]
    }
    doc = _doc(
        tmp_path,
        {
            "group_by": ["Channel"],
            "aggregations": [{"column": "Spend", "function": "SUM", "as_name": "Total Spend"}],
        },
    )
    data = view_cmd.view_data_aggregate(
        _inv("view.data.aggregate", project=180, extra_args=["7", "9"], input_file=doc)
    )[0]
    assert _without_meta(fake_service.call_log) == [
        (_DATAVIEW_GET, {"dataset_id": 9, "dataview_id": 7, "project_id": 180}),
        (
            _DATA_AGGREGATE,
            {
                "dataset_id": 9,
                "dataview_id": 7,
                "project_id": 180,
                "aggregations": [
                    {"function": "SUM", "as_name": "Total Spend", "column": "column_2"}
                ],
                "group_by": ["column_1"],
            },
        ),
    ]
    assert data["data"] == [
        {"Channel": "Email", "Total Spend": 120},
        {"Channel": "Search", "Total Spend": 80},
    ]


def test_data_aggregate_group_by_buckets_a_date_by_month(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    """A trend is a count per month: group_by takes {column, truncate} for a DATE."""
    fake_service.responses[_DATAVIEW_GET] = {
        "metadata": [
            {"internal_name": "column_3", "display_name": "inspection_date", "type": "DATE"}
        ]
    }
    fake_service.responses[_DATA_AGGREGATE] = {"data": [{"group_0": "2024-01-01", "agg_0": 1500}]}
    doc = _doc(
        tmp_path,
        {
            "group_by": [{"column": "inspection_date", "truncate": "MONTH"}],
            "aggregations": [{"function": "COUNT", "as_name": "inspections"}],
        },
    )
    data = view_cmd.view_data_aggregate(
        _inv("view.data.aggregate", project=180, extra_args=["7", "9"], input_file=doc)
    )[0]
    (grouped,) = [c for c in _without_meta(fake_service.call_log) if "group_by" in c[1]]
    assert grouped[1]["group_by"] == [{"column": "column_3", "truncate": "MONTH"}]
    assert data["data"] == [{"inspection_date": "2024-01-01", "inspections": 1500}]


def test_data_aggregate_pivot_count_no_group_by(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    doc = _doc(tmp_path, {"aggregations": [{"function": "COUNT"}]})
    view_cmd.view_data_aggregate(
        _inv("view.data.aggregate", project=180, extra_args=["7", "9"], input_file=doc)
    )
    assert _without_meta(fake_service.call_log) == [
        (_DATAVIEW_GET, {"dataset_id": 9, "dataview_id": 7, "project_id": 180}),
        (
            _DATA_AGGREGATE,
            {
                "dataset_id": 9,
                "dataview_id": 7,
                "project_id": 180,
                "aggregations": [{"function": "COUNT", "as_name": "COUNT"}],
            },
        ),
    ]


def test_a_count_of_a_column_says_it_counts_rows_blanks_included(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    # The backend's COUNT is count(*) whatever column it names (A217).
    fake_service.responses[_DATAVIEW_GET] = {
        "metadata": [{"internal_name": "column_2", "display_name": "Email", "type": "TEXT"}]
    }
    doc = _doc(tmp_path, {"aggregations": [{"column": "Email", "function": "COUNT"}]})
    data, _ = view_cmd.view_data_aggregate(
        _inv("view.data.aggregate", project=180, extra_args=["7", "9"], input_file=doc)
    )
    assert "COUNT counts rows, blank cells in 'Email' included" in data["count_note"]
    assert '"column": "Email", "operator": "IS_NOT_EMPTY"' in data["count_note"]


def test_a_count_with_no_column_carries_no_count_note(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    doc = _doc(tmp_path, {"aggregations": [{"function": "COUNT"}]})
    data, _ = view_cmd.view_data_aggregate(
        _inv("view.data.aggregate", project=180, extra_args=["7", "9"], input_file=doc)
    )
    assert "count_note" not in data


def test_data_aggregate_metric(fake_service: FakeMammothService, tmp_path: Path) -> None:
    fake_service.responses[_DATAVIEW_GET] = {
        "metadata": [{"internal_name": "column_2", "display_name": "Spend", "type": "NUMERIC"}]
    }
    doc = _doc(tmp_path, {"metric": {"column": "Spend", "function": "SUM", "as_name": "Total"}})
    view_cmd.view_data_aggregate(
        _inv("view.data.aggregate", project=180, extra_args=["7", "9"], input_file=doc)
    )
    assert _without_meta(fake_service.call_log) == [
        (_DATAVIEW_GET, {"dataset_id": 9, "dataview_id": 7, "project_id": 180}),
        (
            _DATA_AGGREGATE,
            {
                "dataset_id": 9,
                "dataview_id": 7,
                "project_id": 180,
                "metric": {"function": "SUM", "as_name": "Total", "column": "column_2"},
            },
        ),
    ]


def test_data_aggregate_metric_min_max_on_a_date_points_to_explore(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    """A METRIC is a number: MAX of a DATE fails in the backend (COALESCE with 0), so the
    CLI refuses it up front and names the explore call that gives the latest date."""
    fake_service.responses[_DATAVIEW_GET] = {
        "metadata": [
            {"internal_name": "column_3", "display_name": "inspection_date", "type": "DATE"}
        ]
    }
    doc = _doc(tmp_path, {"metric": {"column": "inspection_date", "function": "MAX"}})
    with pytest.raises(CliError) as excinfo:
        view_cmd.view_data_aggregate(
            _inv("view.data.aggregate", project=180, extra_args=["7", "9"], input_file=doc)
        )
    assert excinfo.value.code == "invalid_arguments"
    assert "view data explore 7 inspection_date" in (excinfo.value.hint or "")
    assert [name for name, _ in _without_meta(fake_service.call_log)] == [_DATAVIEW_GET]


def test_data_aggregate_metric_count_on_a_date_is_allowed(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    fake_service.responses[_DATAVIEW_GET] = {
        "metadata": [
            {"internal_name": "column_3", "display_name": "inspection_date", "type": "DATE"}
        ]
    }
    doc = _doc(tmp_path, {"metric": {"column": "inspection_date", "function": "DISTINCT_COUNT"}})
    view_cmd.view_data_aggregate(
        _inv("view.data.aggregate", project=180, extra_args=["7", "9"], input_file=doc)
    )
    assert _without_meta(fake_service.call_log)[-1][0] == _DATA_AGGREGATE


def test_data_aggregate_forwards_condition_sequence_and_limit(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    fake_service.responses[_DATAVIEW_GET] = {
        "metadata": [{"internal_name": "column_2", "display_name": "Spend", "type": "NUMERIC"}]
    }
    doc = _doc(
        tmp_path,
        {
            "metric": {"column": "Spend", "function": "SUM"},
            "condition": {"column": "Spend", "operator": ">", "value": 0},
            "sequence": 3,
            "limit": 10,
        },
    )
    view_cmd.view_data_aggregate(
        _inv("view.data.aggregate", project=180, extra_args=["7", "9"], input_file=doc)
    )
    call = _without_meta(fake_service.call_log)[-1][1]
    assert call["condition"] == {"column_2": {"GT": {"VALUE": 0}}}
    assert call["sequence"] == 3
    assert call["limit"] == 10


def test_data_aggregate_requires_exactly_one_of_aggregations_or_metric(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    for payload in ({}, {"group_by": ["Channel"], "metric": {"function": "COUNT"}}):
        doc = _doc(tmp_path, payload)
        with pytest.raises(CliError) as excinfo:
            view_cmd.view_data_aggregate(
                _inv("view.data.aggregate", project=180, extra_args=["7", "9"], input_file=doc)
            )
        assert excinfo.value.code == "invalid_arguments"
    assert _without_meta(fake_service.call_log) == []


def test_data_aggregate_resolves_dataset_from_view_when_omitted(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    fake_service.responses[_FIND_DATASET] = 9
    doc = _doc(tmp_path, {"metric": {"function": "COUNT"}})
    view_cmd.view_data_aggregate(
        _inv("view.data.aggregate", project=180, extra_args=["7"], input_file=doc)
    )
    assert _without_meta(fake_service.call_log)[0] == (_FIND_DATASET, {"dataview_id": 7})


# ── view.data.compare ───────────────────────────────────────────────────────
#
# These monkeypatch view_cmd.view_data_aggregate directly rather than driving
# FakeMammothService: aggregate's own SDK wiring (dataset resolution, column
# relabeling, ...) is already covered by its own tests above, and
# FakeMammothService programs one static response per SDK symbol, which
# cannot return different rows for the two views compare must join. This
# isolates compare's actual new logic: the join, the exact Decimal delta, and
# the fail-loud behavior on an unmatched key.


def test_data_compare_joins_pivot_rows_and_computes_exact_delta(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """T2-WPP-W8's exact evidence: 2,063,664 - 1,917,815 is 145,849, not 45,849."""
    responses = {
        7: {"data": [{"Campaign": "A", "Spend": 2063664}, {"Campaign": "B", "Spend": 10}]},
        9: {"data": [{"Campaign": "A", "Spend": 1917815}, {"Campaign": "B", "Spend": 10}]},
    }

    def fake_aggregate(invocation: Invocation) -> tuple[dict[str, object], dict[str, object]]:
        return responses[int(invocation.extra_args[0])], {"profile": None}

    monkeypatch.setattr(view_aggregate, "view_data_aggregate", fake_aggregate)
    doc = _doc(
        tmp_path,
        {
            "group_by": ["Campaign"],
            "aggregations": [{"column": "Spend", "function": "SUM", "as_name": "Spend"}],
        },
    )
    data = view_cmd.view_data_compare(
        _inv("view.data.compare", project=180, extra_args=["7", "9"], input_file=doc)
    )[0]
    assert data["data"] == [
        {"Campaign": "A", "Spend_a": "2063664", "Spend_b": "1917815", "Spend_delta": "145849"},
        {"Campaign": "B", "Spend_a": "10", "Spend_b": "10", "Spend_delta": "0"},
    ]


def test_data_compare_reports_keys_present_in_only_one_view(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    responses = {
        7: {"data": [{"Campaign": "A", "Spend": 100}, {"Campaign": "B", "Spend": 5}]},
        9: {"data": [{"Campaign": "A", "Spend": 90}, {"Campaign": "C", "Spend": 7}]},
    }

    def fake_aggregate(invocation: Invocation) -> tuple[dict[str, object], dict[str, object]]:
        return responses[int(invocation.extra_args[0])], {}

    monkeypatch.setattr(view_aggregate, "view_data_aggregate", fake_aggregate)
    doc = _doc(
        tmp_path,
        {
            "group_by": ["Campaign"],
            "aggregations": [{"column": "Spend", "function": "SUM", "as_name": "Spend"}],
        },
    )
    data = view_cmd.view_data_compare(
        _inv("view.data.compare", project=180, extra_args=["7", "9"], input_file=doc)
    )[0]
    assert data["data"] == [
        {"Campaign": "A", "Spend_a": "100", "Spend_b": "90", "Spend_delta": "10"}
    ]
    assert data["matched"] == 1
    assert data["only_in_first"] == {"count": 1, "rows": [{"Campaign": "B", "Spend": 5}]}
    assert data["only_in_second"] == {"count": 1, "rows": [{"Campaign": "C", "Spend": 7}]}


def test_data_compare_caps_the_unmatched_rows_but_counts_them_all(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    total = view_aggregate.COMPARE_UNMATCHED_CAP + 5
    responses = {
        7: {"data": [{"Campaign": f"c{n}", "Spend": n} for n in range(total)]},
        9: {"data": []},
    }

    def fake_aggregate(invocation: Invocation) -> tuple[dict[str, object], dict[str, object]]:
        return responses[int(invocation.extra_args[0])], {}

    monkeypatch.setattr(view_aggregate, "view_data_aggregate", fake_aggregate)
    doc = _doc(
        tmp_path,
        {
            "group_by": ["Campaign"],
            "aggregations": [{"column": "Spend", "function": "SUM", "as_name": "Spend"}],
        },
    )
    data = view_cmd.view_data_compare(
        _inv("view.data.compare", project=180, extra_args=["7", "9"], input_file=doc)
    )[0]
    only_first = data["only_in_first"]
    assert only_first["count"] == total
    assert len(only_first["rows"]) == view_aggregate.COMPARE_UNMATCHED_CAP
    assert only_first["truncated"] is True
    assert data["data"] == []


def test_data_compare_metric_only_is_a_single_row(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    responses = {
        7: {"data": [{"Total": 500}]},
        9: {"data": [{"Total": 300}]},
    }

    def fake_aggregate(invocation: Invocation) -> tuple[dict[str, object], dict[str, object]]:
        return responses[int(invocation.extra_args[0])], {}

    monkeypatch.setattr(view_aggregate, "view_data_aggregate", fake_aggregate)
    doc = _doc(tmp_path, {"metric": {"column": "Spend", "function": "SUM", "as_name": "Total"}})
    data = view_cmd.view_data_compare(
        _inv("view.data.compare", project=180, extra_args=["7", "9"], input_file=doc)
    )[0]
    assert data["data"] == [{"Total_a": "500", "Total_b": "300", "Total_delta": "200"}]


# ── view.data.explore ───────────────────────────────────────────────────────


def test_data_explore_date_column_buckets_by_level(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    fake_service.responses[_DATAVIEW_GET] = {
        "metadata": [{"internal_name": "column_1", "display_name": "Signup Date", "type": "DATE"}]
    }
    # Sorting and the local percentage are computed inside DataviewsAPI.explore
    # itself (see tests/unit/test_api_subclients.py); the fake service returns
    # this canned, already-processed shape verbatim, and the handler's own job
    # is only column resolution, kwarg building, and display-name relabeling.
    fake_service.responses[_DATA_EXPLORE] = {
        "data": [
            {"group_0": "2024-01-01", "agg_0": 10, "percentage": 25.0},
            {"group_0": "2024-02-01", "agg_0": 30, "percentage": 75.0},
        ]
    }
    doc = _doc(tmp_path, {"level": "MONTH"})
    data = view_cmd.view_data_explore(
        _inv("view.data.explore", project=180, extra_args=["7", "Signup Date", "9"], input_file=doc)
    )[0]
    assert _without_meta(fake_service.call_log) == [
        (_DATAVIEW_GET, {"dataset_id": 9, "dataview_id": 7, "project_id": 180}),
        (
            _DATA_EXPLORE,
            {
                "dataset_id": 9,
                "dataview_id": 7,
                "project_id": 180,
                "column": "column_1",
                "column_type": "DATE",
                "level": "MONTH",
            },
        ),
    ]
    assert data["data"] == [
        {"bucket": "2024-01-01", "count": 10, "percentage": 25.0},
        {"bucket": "2024-02-01", "count": 30, "percentage": 75.0},
    ]


def test_data_explore_numeric_column_defaults_level_to_auto(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    fake_service.responses[_DATAVIEW_GET] = {
        "metadata": [{"internal_name": "column_2", "display_name": "Spend", "type": "NUMERIC"}]
    }
    fake_service.responses[_DATA_EXPLORE] = {"data": [{"group_0": 100, "agg_0": 5}]}
    doc = _doc(tmp_path, {})
    view_cmd.view_data_explore(
        _inv("view.data.explore", project=180, extra_args=["7", "Spend", "9"], input_file=doc)
    )
    assert _without_meta(fake_service.call_log)[-1] == (
        _DATA_EXPLORE,
        {
            "dataset_id": 9,
            "dataview_id": 7,
            "project_id": 180,
            "column": "column_2",
            "column_type": "NUMERIC",
        },
    )


def _explore_args(call_log: list[tuple[str, dict[str, object]]]) -> dict[str, object]:
    """Arguments of the explore call itself (a TEXT column also makes a variant-hint read)."""
    return [c for c in call_log if c[0] == _DATA_EXPLORE][-1][1]


def test_data_explore_text_column_forwards_no_limit_by_default(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    # No 'limit' input field means DataviewsAPI.explore's own default (20)
    # applies; the handler must not inject one itself.
    fake_service.responses[_DATAVIEW_GET] = {
        "metadata": [{"internal_name": "column_3", "display_name": "Channel", "type": "TEXT"}]
    }
    doc = _doc(tmp_path, {})
    view_cmd.view_data_explore(
        _inv("view.data.explore", project=180, extra_args=["7", "Channel", "9"], input_file=doc)
    )
    assert "limit" not in _explore_args(fake_service.call_log)


def test_data_explore_text_column_forwards_explicit_limit(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    fake_service.responses[_DATAVIEW_GET] = {
        "metadata": [{"internal_name": "column_3", "display_name": "Channel", "type": "TEXT"}]
    }
    doc = _doc(tmp_path, {"limit": 1})
    view_cmd.view_data_explore(
        _inv("view.data.explore", project=180, extra_args=["7", "Channel", "9"], input_file=doc)
    )
    assert _explore_args(fake_service.call_log)["limit"] == 1


def test_data_explore_metric_adds_second_aggregate(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    fake_service.responses[_DATAVIEW_GET] = {
        "metadata": [
            {"internal_name": "column_1", "display_name": "Channel", "type": "TEXT"},
            {"internal_name": "column_2", "display_name": "Spend", "type": "NUMERIC"},
        ]
    }
    fake_service.responses[_DATA_EXPLORE] = {
        "data": [{"group_0": "Email", "agg_0": 2, "agg_1": 120, "percentage": 100.0}]
    }
    doc = _doc(
        tmp_path, {"metric": {"column": "Spend", "function": "SUM", "as_name": "Total Spend"}}
    )
    data = view_cmd.view_data_explore(
        _inv("view.data.explore", project=180, extra_args=["7", "Channel", "9"], input_file=doc)
    )[0]
    assert _explore_args(fake_service.call_log)["metric"] == {
        "function": "SUM",
        "as_name": "Total Spend",
        "column": "column_2",
    }
    assert data["data"] == [
        {"bucket": "Email", "count": 2, "percentage": 100.0, "Total Spend": 120}
    ]


def test_data_explore_forwards_condition_and_sequence(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    fake_service.responses[_DATAVIEW_GET] = {
        "metadata": [{"internal_name": "column_2", "display_name": "Spend", "type": "NUMERIC"}]
    }
    doc = _doc(
        tmp_path,
        {
            "condition": {"column": "Spend", "operator": ">", "value": 0},
            "sequence": 3,
            "sort": "count_asc",
            "offset": 20,
        },
    )
    view_cmd.view_data_explore(
        _inv("view.data.explore", project=180, extra_args=["7", "Spend", "9"], input_file=doc)
    )
    call = _without_meta(fake_service.call_log)[-1][1]
    assert call["condition"] == {"column_2": {"GT": {"VALUE": 0}}}
    assert call["sequence"] == 3
    assert call["sort"] == "count_asc"
    assert call["offset"] == 20


def test_data_explore_rejects_non_integer_limit(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    fake_service.responses[_DATAVIEW_GET] = {
        "metadata": [{"internal_name": "column_3", "display_name": "Channel", "type": "TEXT"}]
    }
    doc = _doc(tmp_path, {"limit": "many"})
    with pytest.raises(CliError) as excinfo:
        view_cmd.view_data_explore(
            _inv("view.data.explore", project=180, extra_args=["7", "Channel", "9"], input_file=doc)
        )
    assert excinfo.value.code == "invalid_input_field_type"


def test_data_explore_resolves_dataset_from_view_when_omitted(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    fake_service.responses[_FIND_DATASET] = 9
    doc = _doc(tmp_path, {})
    view_cmd.view_data_explore(
        _inv("view.data.explore", project=180, extra_args=["7", "Channel"], input_file=doc)
    )
    assert _without_meta(fake_service.call_log)[0] == (_FIND_DATASET, {"dataview_id": 7})


def test_active_user_list_resolves_dataset_from_view_when_omitted(
    fake_service: FakeMammothService,
) -> None:
    # Sub-resource commands are view-first too: with only the view id, the
    # dataset is resolved from the view before the SDK call.
    fake_service.responses[_FIND_DATASET] = 9
    view_cmd.view_active_user_list(_inv("view.active-user.list", project=180, extra_args=["7"]))
    assert _without_meta(fake_service.call_log) == [
        (_FIND_DATASET, {"dataview_id": 7}),
        (_ACTIVE_USER_LIST, {"dataset_id": 9, "dataview_id": 7, "project_id": 180}),
    ]


def test_checkpoint_get_resolves_dataset_from_view_when_omitted(
    fake_service: FakeMammothService,
) -> None:
    # A three-id command (view, sub id, optional dataset): with the dataset
    # omitted, it is resolved from the view and the checkpoint id stays second.
    fake_service.responses[_FIND_DATASET] = 9
    view_cmd.view_checkpoint_get(_inv("view.checkpoint.get", project=180, extra_args=["7", "3"]))
    assert _without_meta(fake_service.call_log) == [
        (_FIND_DATASET, {"dataview_id": 7}),
        (_CKPT_GET, {"dataset_id": 9, "dataview_id": 7, "checkpoint_id": 3, "project_id": 180}),
    ]


@pytest.mark.parametrize(
    ("handler", "command_id", "extra_args"),
    [
        (view_cmd.view_trash, "view.trash", ["7"]),
        (view_cmd.view_derivative_delete, "view.derivative.delete", ["7", "3"]),
        (view_cmd.view_active_user_mark, "view.active-user.mark", ["7"]),
    ],
)
def test_non_read_commands_refuse_parent_discovery(
    fake_service: FakeMammothService, handler, command_id: str, extra_args: list[str]
) -> None:
    # Only reads may fall back to the project-wide browse-and-probe resolver.
    # A mutation, export, or delete without the exact parent fails closed
    # before the resolver or the SDK is called, and names the read to run.
    fake_service.responses[_FIND_DATASET] = 9
    with pytest.raises(CliError) as excinfo:
        handler(_inv(command_id, project=180, extra_args=extra_args, yes=True))
    error = excinfo.value
    assert error.code == "missing_argument"
    assert error.exit_status == 2
    assert error.recovery_commands == ["mammoth view get 7 --project 180"]
    assert _without_meta(fake_service.call_log) == []


def test_non_read_command_with_exact_parent_skips_discovery(
    fake_service: FakeMammothService,
) -> None:
    view_cmd.view_trash(_inv("view.trash", project=180, extra_args=["7", "9"]))
    assert _without_meta(fake_service.call_log) == [
        (_TRASH, {"dataset_id": 9, "dataview_id": 7, "project_id": 180}),
    ]


def test_conditional_format_create_requires_rule(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        view_cmd.view_conditional_format_create(
            _inv("view.conditional-format.create", project=180, extra_args=["7", "9"])
        )
    assert excinfo.value.code == "missing_field"


def test_conditional_format_create_forwards_rule(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    doc = _doc(tmp_path, {"rule": {"color": "red"}})
    view_cmd.view_conditional_format_create(
        _inv("view.conditional-format.create", project=180, extra_args=["7", "9"], input_file=doc)
    )
    assert _without_meta(fake_service.call_log) == [
        (
            _CF_CREATE,
            {"dataset_id": 9, "dataview_id": 7, "rule": {"color": "red"}, "project_id": 180},
        )
    ]


def test_conditional_format_delete_all_requires_rule_id(
    fake_service: FakeMammothService,
) -> None:
    # The release route deletes one rule per call and needs rule_id.
    with pytest.raises(CliError) as excinfo:
        view_cmd.view_conditional_format_delete_all(
            _inv("view.conditional-format.delete-all", project=180, extra_args=["9", "7"], yes=True)
        )
    assert excinfo.value.code == "missing_field"
    assert _without_meta(fake_service.call_log) == []


def test_conditional_format_delete_all_blocked_without_confirmation(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    doc = _doc(tmp_path, {"rule_id": "rule-1"})
    with pytest.raises(CliError) as excinfo:
        view_cmd.view_conditional_format_delete_all(
            _inv(
                "view.conditional-format.delete-all",
                project=180,
                extra_args=["9", "7"],
                output="json",
                input_file=doc,
            )
        )
    assert excinfo.value.code == "confirmation_required"
    assert _without_meta(fake_service.call_log) == []


def test_conditional_format_delete_all_proceeds_with_yes(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    doc = _doc(tmp_path, {"rule_id": "rule-1"})
    view_cmd.view_conditional_format_delete_all(
        _inv(
            "view.conditional-format.delete-all",
            project=180,
            extra_args=["7", "9"],
            yes=True,
            input_file=doc,
        )
    )
    assert _without_meta(fake_service.call_log) == [
        (
            _CF_DELETE_ALL,
            {"dataset_id": 9, "dataview_id": 7, "rule_id": "rule-1", "project_id": 180},
        )
    ]


def test_conditional_format_list_passes_ids(fake_service: FakeMammothService) -> None:
    view_cmd.view_conditional_format_list(
        _inv("view.conditional-format.list", project=180, extra_args=["7", "9"])
    )
    assert _without_meta(fake_service.call_log) == [
        (_CF_LIST, {"dataset_id": 9, "dataview_id": 7, "project_id": 180})
    ]


def test_conditional_format_update_requires_rule(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        view_cmd.view_conditional_format_update(
            _inv("view.conditional-format.update", project=180, extra_args=["7", "9"])
        )
    assert excinfo.value.code == "missing_field"


def test_conditional_format_update_forwards_rule(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    doc = _doc(tmp_path, {"rule": {"color": "blue"}})
    view_cmd.view_conditional_format_update(
        _inv("view.conditional-format.update", project=180, extra_args=["7", "9"], input_file=doc)
    )
    assert _without_meta(fake_service.call_log) == [
        (
            _CF_UPDATE,
            {"dataset_id": 9, "dataview_id": 7, "rule": {"color": "blue"}, "project_id": 180},
        )
    ]


# ── checkpoints ─────────────────────────────────────────────────────────────


def test_checkpoint_create_requires_body(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        view_cmd.view_checkpoint_create(
            _inv("view.checkpoint.create", project=180, extra_args=["7", "9"])
        )
    assert excinfo.value.code == "missing_field"


def test_checkpoint_create_passes_body(fake_service: FakeMammothService, tmp_path: Path) -> None:
    body = {"checkpoint_name": "cp1", "checkpoint_type": "alert"}
    doc = _doc(tmp_path, {"body": body})
    view_cmd.view_checkpoint_create(
        _inv("view.checkpoint.create", project=180, extra_args=["7", "9"], input_file=doc)
    )
    assert _without_meta(fake_service.call_log) == [
        (
            _CKPT_CREATE,
            {"dataset_id": 9, "dataview_id": 7, "body": body, "project_id": 180},
        )
    ]


def test_checkpoint_delete_blocked_without_confirmation(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        view_cmd.view_checkpoint_delete(
            _inv("view.checkpoint.delete", project=180, extra_args=["7", "3", "9"], output="json")
        )
    assert excinfo.value.code == "confirmation_required"
    assert _without_meta(fake_service.call_log) == []


def test_checkpoint_delete_proceeds_with_yes(fake_service: FakeMammothService) -> None:
    view_cmd.view_checkpoint_delete(
        _inv("view.checkpoint.delete", project=180, extra_args=["7", "3", "9"], yes=True)
    )
    assert _without_meta(fake_service.call_log) == [
        (_CKPT_DELETE, {"dataset_id": 9, "dataview_id": 7, "checkpoint_id": 3, "project_id": 180})
    ]


def test_checkpoint_delete_requires_checkpoint_id(fake_service: FakeMammothService) -> None:
    # With only the view id present, the required checkpoint id (second
    # positional) is missing.
    with pytest.raises(CliError) as excinfo:
        view_cmd.view_checkpoint_delete(
            _inv("view.checkpoint.delete", project=180, extra_args=["7"], yes=True)
        )
    assert excinfo.value.code == "missing_argument"


def test_checkpoint_get_passes_ids(fake_service: FakeMammothService) -> None:
    view_cmd.view_checkpoint_get(
        _inv("view.checkpoint.get", project=180, extra_args=["7", "3", "9"])
    )
    assert _without_meta(fake_service.call_log) == [
        (_CKPT_GET, {"dataset_id": 9, "dataview_id": 7, "checkpoint_id": 3, "project_id": 180})
    ]


def test_checkpoint_get_forwards_fields(fake_service: FakeMammothService, tmp_path: Path) -> None:
    doc = _doc(tmp_path, {"fields": "id,name"})
    view_cmd.view_checkpoint_get(
        _inv("view.checkpoint.get", project=180, extra_args=["7", "3", "9"], input_file=doc)
    )
    assert _without_meta(fake_service.call_log) == [
        (
            _CKPT_GET,
            {
                "dataset_id": 9,
                "dataview_id": 7,
                "checkpoint_id": 3,
                "project_id": 180,
                "fields": "id,name",
            },
        )
    ]


def test_checkpoint_list_forwards_filters(fake_service: FakeMammothService, tmp_path: Path) -> None:
    doc = _doc(tmp_path, {"fields": "id", "sort": "(id:asc)", "sequence": "1", "status": "ok"})
    view_cmd.view_checkpoint_list(
        _inv("view.checkpoint.list", project=180, extra_args=["7", "9"], input_file=doc)
    )
    assert _without_meta(fake_service.call_log) == [
        (
            _CKPT_LIST,
            {
                "dataset_id": 9,
                "dataview_id": 7,
                "project_id": 180,
                "fields": "id",
                "sort": "(id:asc)",
                "sequence": "1",
                "status": "ok",
            },
        )
    ]


def test_checkpoint_update_requires_body(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        view_cmd.view_checkpoint_update(
            _inv("view.checkpoint.update", project=180, extra_args=["7", "3", "9"])
        )
    assert excinfo.value.code == "missing_field"


def test_checkpoint_update_passes_body(fake_service: FakeMammothService, tmp_path: Path) -> None:
    body = {"patches": [{"op": "replace", "path": "approve"}]}
    doc = _doc(tmp_path, {"body": body})
    view_cmd.view_checkpoint_update(
        _inv("view.checkpoint.update", project=180, extra_args=["7", "3", "9"], input_file=doc)
    )
    assert _without_meta(fake_service.call_log) == [
        (
            _CKPT_UPDATE,
            {
                "dataset_id": 9,
                "dataview_id": 7,
                "checkpoint_id": 3,
                "body": body,
                "project_id": 180,
            },
        )
    ]


# ── data checks ──────────────────────────────────────────────────────────────


def test_data_check_create_requires_body(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        view_cmd.view_data_check_create(
            _inv("view.data-check.create", project=180, extra_args=["7", "9"])
        )
    assert excinfo.value.code == "missing_field"


def test_data_check_create_passes_body(fake_service: FakeMammothService, tmp_path: Path) -> None:
    body = {
        "name": "not null",
        "checks": [{"check_type": "null_percentage", "config": {"column": "a", "condition": "lt"}}],
    }
    doc = _doc(tmp_path, {"body": body})
    view_cmd.view_data_check_create(
        _inv("view.data-check.create", project=180, extra_args=["7", "9"], input_file=doc)
    )
    assert _without_meta(fake_service.call_log) == [
        (
            _DC_CREATE,
            {"dataset_id": 9, "dataview_id": 7, "body": body, "project_id": 180},
        )
    ]


def test_data_check_delete_blocked_without_confirmation(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        view_cmd.view_data_check_delete(
            _inv("view.data-check.delete", project=180, extra_args=["7", "3", "9"], output="json")
        )
    assert excinfo.value.code == "confirmation_required"
    assert _without_meta(fake_service.call_log) == []


def test_data_check_delete_proceeds_with_yes(fake_service: FakeMammothService) -> None:
    view_cmd.view_data_check_delete(
        _inv("view.data-check.delete", project=180, extra_args=["7", "3", "9"], yes=True)
    )
    assert _without_meta(fake_service.call_log) == [
        (_DC_DELETE, {"dataset_id": 9, "dataview_id": 7, "data_check_id": 3, "project_id": 180})
    ]


def test_data_check_get_forwards_fields(fake_service: FakeMammothService, tmp_path: Path) -> None:
    doc = _doc(tmp_path, {"fields": "id"})
    view_cmd.view_data_check_get(
        _inv("view.data-check.get", project=180, extra_args=["7", "3", "9"], input_file=doc)
    )
    assert _without_meta(fake_service.call_log) == [
        (
            _DC_GET,
            {
                "dataset_id": 9,
                "dataview_id": 7,
                "data_check_id": 3,
                "project_id": 180,
                "fields": "id",
            },
        )
    ]


def test_data_check_list_passes_ids(fake_service: FakeMammothService) -> None:
    view_cmd.view_data_check_list(_inv("view.data-check.list", project=180, extra_args=["7", "9"]))
    assert _without_meta(fake_service.call_log) == [
        (_DC_LIST, {"dataset_id": 9, "dataview_id": 7, "project_id": 180})
    ]


def test_data_check_update_requires_body(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        view_cmd.view_data_check_update(
            _inv("view.data-check.update", project=180, extra_args=["7", "3", "9"])
        )
    assert excinfo.value.code == "missing_field"


def test_data_check_update_passes_body(fake_service: FakeMammothService, tmp_path: Path) -> None:
    body = {"patches": [{"op": "replace", "path": "enable"}]}
    doc = _doc(tmp_path, {"body": body})
    view_cmd.view_data_check_update(
        _inv("view.data-check.update", project=180, extra_args=["7", "3", "9"], input_file=doc)
    )
    assert _without_meta(fake_service.call_log) == [
        (
            _DC_UPDATE,
            {
                "dataset_id": 9,
                "dataview_id": 7,
                "data_check_id": 3,
                "body": body,
                "project_id": 180,
            },
        )
    ]


# ── derivatives ───────────────────────────────────────────────────────────


def test_derivative_create_requires_body(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        view_cmd.view_derivative_create(
            _inv("view.derivative.create", project=180, extra_args=["7", "9"])
        )
    assert excinfo.value.code == "missing_field"


def test_derivative_create_passes_body(fake_service: FakeMammothService, tmp_path: Path) -> None:
    body = {
        "param": {
            "METRIC": {
                "AS": "Total",
                "EXPRESSION": [{"TYPE": "FUNCTION", "VALUE": {"ARGUMENT": "a", "FUNCTION": "SUM"}}],
            }
        },
        "display_properties": {},
    }
    doc = _doc(tmp_path, {"body": body})
    view_cmd.view_derivative_create(
        _inv("view.derivative.create", project=180, extra_args=["7", "9"], input_file=doc)
    )
    assert _without_meta(fake_service.call_log) == [
        (
            _DERIV_CREATE,
            {"dataset_id": 9, "dataview_id": 7, "body": body, "project_id": 180},
        )
    ]


_METRIC_BODY = {
    "param": {
        "METRIC": {
            "AS": "Sum of amount",
            "EXPRESSION": [{"TYPE": "FUNCTION", "VALUE": {"ARGUMENT": "a", "FUNCTION": "SUM"}}],
        }
    }
}


def test_metric_derivative_create_without_display_properties_sends_the_card(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    doc = _doc(tmp_path, {"body": _METRIC_BODY})
    result, _ = view_cmd.view_derivative_create(
        _inv("view.derivative.create", project=180, extra_args=["7", "9"], input_file=doc)
    )
    sent = _without_meta(fake_service.call_log)[0][1]["body"]
    assert sent["display_properties"]["type"] == "metric"
    assert sent["display_properties"]["info"] == {"title": "Sum of amount"}
    assert sent["param"] == _METRIC_BODY["param"]
    assert result["card"] is True


def test_metric_derivative_create_keeps_explicit_display_properties(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    explicit = {"type": "metric", "info": {"title": "Mine"}}
    doc = _doc(tmp_path, {"body": {**_METRIC_BODY, "display_properties": explicit}})
    view_cmd.view_derivative_create(
        _inv("view.derivative.create", project=180, extra_args=["7", "9"], input_file=doc)
    )
    assert _without_meta(fake_service.call_log)[0][1]["body"]["display_properties"] == explicit


def test_derivative_create_with_empty_display_properties_reports_no_card(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    doc = _doc(tmp_path, {"body": {**_METRIC_BODY, "display_properties": {}}})
    result, _ = view_cmd.view_derivative_create(
        _inv("view.derivative.create", project=180, extra_args=["7", "9"], input_file=doc)
    )
    assert _without_meta(fake_service.call_log)[0][1]["body"]["display_properties"] == {}
    assert result["card"] is False


def test_derivative_data_requires_body(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        view_cmd.view_derivative_data(
            _inv("view.derivative.data", project=180, extra_args=["7", "3", "9"])
        )
    assert excinfo.value.code == "missing_field"


def test_derivative_data_passes_body(fake_service: FakeMammothService, tmp_path: Path) -> None:
    doc = _doc(tmp_path, {"body": {"filter": "x"}})
    view_cmd.view_derivative_data(
        _inv("view.derivative.data", project=180, extra_args=["7", "3", "9"], input_file=doc)
    )
    assert _without_meta(fake_service.call_log) == [
        (
            _DERIV_DATA,
            {
                "dataset_id": 9,
                "dataview_id": 7,
                "derivative_id": 3,
                "body": {"filter": "x"},
                "project_id": 180,
            },
        )
    ]


def test_derivative_delete_blocked_without_confirmation(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        view_cmd.view_derivative_delete(
            _inv("view.derivative.delete", project=180, extra_args=["7", "3", "9"], output="json")
        )
    assert excinfo.value.code == "confirmation_required"
    assert _without_meta(fake_service.call_log) == []


def test_derivative_delete_proceeds_with_yes(fake_service: FakeMammothService) -> None:
    view_cmd.view_derivative_delete(
        _inv("view.derivative.delete", project=180, extra_args=["7", "3", "9"], yes=True)
    )
    assert _without_meta(fake_service.call_log) == [
        (_DERIV_DELETE, {"dataset_id": 9, "dataview_id": 7, "derivative_id": 3, "project_id": 180})
    ]


def test_derivative_list_passes_ids(fake_service: FakeMammothService) -> None:
    view_cmd.view_derivative_list(_inv("view.derivative.list", project=180, extra_args=["7", "9"]))
    assert _without_meta(fake_service.call_log) == [
        (_DERIV_LIST, {"dataset_id": 9, "dataview_id": 7, "project_id": 180})
    ]


def test_derivative_update_requires_body(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        view_cmd.view_derivative_update(
            _inv("view.derivative.update", project=180, extra_args=["7", "3", "9"])
        )
    assert excinfo.value.code == "missing_field"


def test_derivative_update_passes_body(fake_service: FakeMammothService, tmp_path: Path) -> None:
    body = {
        "patches": [
            {
                "op": "replace",
                "path": "param",
                "value": {
                    "METRIC": {
                        "AS": "Total",
                        "EXPRESSION": [
                            {"TYPE": "FUNCTION", "VALUE": {"ARGUMENT": "a", "FUNCTION": "SUM"}}
                        ],
                    }
                },
            }
        ]
    }
    doc = _doc(tmp_path, {"body": body})
    view_cmd.view_derivative_update(
        _inv("view.derivative.update", project=180, extra_args=["7", "3", "9"], input_file=doc)
    )
    assert _without_meta(fake_service.call_log) == [
        (
            _DERIV_UPDATE,
            {
                "dataset_id": 9,
                "dataview_id": 7,
                "derivative_id": 3,
                "body": body,
                "project_id": 180,
            },
        )
    ]


# ── pipeline versions ────────────────────────────────────────────────────


def test_version_apply_passes_ids(fake_service: FakeMammothService) -> None:
    view_cmd.view_version_apply(_inv("view.version.apply", project=180, extra_args=["7", "3", "9"]))
    assert _without_meta(fake_service.call_log) == [
        (_VER_APPLY, {"dataset_id": 9, "dataview_id": 7, "version_id": 3, "project_id": 180})
    ]
    # Applying rebuilds the pipeline in a job: the handler returns once it finished.
    assert "wait_if_job" in fake_service.calls


def test_version_delete_blocked_without_confirmation(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        view_cmd.view_version_delete(
            _inv("view.version.delete", project=180, extra_args=["7", "3", "9"], output="json")
        )
    assert excinfo.value.code == "confirmation_required"
    assert _without_meta(fake_service.call_log) == []


def test_version_delete_proceeds_with_yes(fake_service: FakeMammothService) -> None:
    view_cmd.view_version_delete(
        _inv("view.version.delete", project=180, extra_args=["7", "3", "9"], yes=True)
    )
    assert _without_meta(fake_service.call_log) == [
        (_VER_DELETE, {"dataset_id": 9, "dataview_id": 7, "version_id": 3, "project_id": 180})
    ]


def test_version_get_forwards_fields(fake_service: FakeMammothService, tmp_path: Path) -> None:
    doc = _doc(tmp_path, {"fields": "id"})
    view_cmd.view_version_get(
        _inv("view.version.get", project=180, extra_args=["7", "3", "9"], input_file=doc)
    )
    assert _without_meta(fake_service.call_log) == [
        (
            _VER_GET,
            {
                "dataset_id": 9,
                "dataview_id": 7,
                "version_id": 3,
                "project_id": 180,
                "fields": "id",
            },
        )
    ]


def test_version_list_forwards_filters(fake_service: FakeMammothService, tmp_path: Path) -> None:
    doc = _doc(
        tmp_path, {"fields": "id", "sort": "(id:asc)", "limit": 10, "offset": 0, "name": "v1"}
    )
    view_cmd.view_version_list(
        _inv("view.version.list", project=180, extra_args=["7", "9"], input_file=doc)
    )
    assert _without_meta(fake_service.call_log) == [
        (
            _VER_LIST,
            {
                "dataset_id": 9,
                "dataview_id": 7,
                "project_id": 180,
                "fields": "id",
                "sort": "(id:asc)",
                "limit": 10,
                "offset": 0,
                "name": "v1",
            },
        )
    ]


def test_version_update_requires_body(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        view_cmd.view_version_update(
            _inv("view.version.update", project=180, extra_args=["7", "3", "9"])
        )
    assert excinfo.value.code == "missing_field"


def test_version_update_passes_body(fake_service: FakeMammothService, tmp_path: Path) -> None:
    body = {"patches": [{"op": "replace", "path": "name"}]}
    doc = _doc(tmp_path, {"body": body})
    view_cmd.view_version_update(
        _inv("view.version.update", project=180, extra_args=["7", "3", "9"], input_file=doc)
    )
    assert _without_meta(fake_service.call_log) == [
        (
            _VER_UPDATE,
            {
                "dataset_id": 9,
                "dataview_id": 7,
                "version_id": 3,
                "body": body,
                "project_id": 180,
            },
        )
    ]


# ── ai (no project scope) ──────────────────────────────────────────────────


def test_ai_generate_data_requires_prompt(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        view_cmd.view_ai_generate_data(_inv("view.ai.generate-data", extra_args=["7"]))
    assert excinfo.value.code == "missing_field"


def test_ai_generate_data_passes_prompt_no_project(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    doc = _doc(tmp_path, {"prompt": "make data"})
    view_cmd.view_ai_generate_data(_inv("view.ai.generate-data", extra_args=["7"], input_file=doc))
    assert _without_meta(fake_service.call_log) == [
        (_AI_GEN_DATA, {"dataview_id": 7, "prompt": "make data"})
    ]


def test_ai_generate_data_forwards_optional(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    doc = _doc(
        tmp_path,
        {"prompt": "make data", "no_of_rows": 20, "columns": ["a"], "dataset_id": 9},
    )
    view_cmd.view_ai_generate_data(_inv("view.ai.generate-data", extra_args=["7"], input_file=doc))
    assert _without_meta(fake_service.call_log) == [
        (
            _AI_GEN_DATA,
            {
                "dataview_id": 7,
                "prompt": "make data",
                "no_of_rows": 20,
                "columns": ["a"],
                "dataset_id": 9,
            },
        )
    ]


def test_ai_generation_info_passes_dataview_id(fake_service: FakeMammothService) -> None:
    view_cmd.view_ai_generation_info(_inv("view.ai.generation-info", extra_args=["7"]))
    assert _without_meta(fake_service.call_log) == [(_AI_GEN_INFO, {"dataview_id": 7})]


def test_ai_generation_info_forwards_dataset_id(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    doc = _doc(tmp_path, {"dataset_id": 9})
    view_cmd.view_ai_generation_info(
        _inv("view.ai.generation-info", extra_args=["7"], input_file=doc)
    )
    assert _without_meta(fake_service.call_log) == [
        (_AI_GEN_INFO, {"dataview_id": 7, "dataset_id": 9})
    ]


def test_ai_profile_passes_dataview_id(fake_service: FakeMammothService) -> None:
    view_cmd.view_ai_profile(_inv("view.ai.profile", extra_args=["7"]))
    assert _without_meta(fake_service.call_log) == [(_AI_PROFILE, {"dataview_id": 7})]


def test_ai_profile_forwards_action(fake_service: FakeMammothService, tmp_path: Path) -> None:
    doc = _doc(tmp_path, {"dataset_id": 9, "action": "data_quality"})
    view_cmd.view_ai_profile(_inv("view.ai.profile", extra_args=["7"], input_file=doc))
    assert _without_meta(fake_service.call_log) == [
        (_AI_PROFILE, {"dataview_id": 7, "dataset_id": 9, "action": "data_quality"})
    ]


# ── draft.command ───────────────────────────────────────────────────────────


def test_draft_command_requires_command(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        view_cmd.view_draft_command(_inv("view.draft.command", extra_args=["7"]))
    assert excinfo.value.code == "missing_field"


def test_draft_command_passes_command(fake_service: FakeMammothService, tmp_path: Path) -> None:
    doc = _doc(tmp_path, {"command": "enter"})
    view_cmd.view_draft_command(_inv("view.draft.command", extra_args=["7"], input_file=doc))
    assert _without_meta(fake_service.call_log) == [
        (_DRAFT_COMMAND, {"dataview_id": 7, "command": "enter"})
    ]


def test_draft_command_forwards_dataset_id(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    doc = _doc(tmp_path, {"command": "enter", "dataset_id": 9})
    view_cmd.view_draft_command(_inv("view.draft.command", extra_args=["7"], input_file=doc))
    assert _without_meta(fake_service.call_log) == [
        (_DRAFT_COMMAND, {"dataview_id": 7, "command": "enter", "dataset_id": 9})
    ]


# ── pipeline.* (no project scope) ───────────────────────────────────────────


def test_pipeline_edit_requires_patches(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        view_cmd.view_pipeline_edit(_inv("view.pipeline.edit", extra_args=["7"]))
    assert excinfo.value.code == "missing_field"


def test_pipeline_edit_passes_patches_then_waits(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    # After applying patches, the handler blocks on the pipeline until it settles
    # (run/reset patches are async) and returns that terminal state.
    doc = _doc(tmp_path, {"patches": [{"op": "remove", "path": "/x"}]})
    view_cmd.view_pipeline_edit(_inv("view.pipeline.edit", extra_args=["7"], input_file=doc))
    assert _without_meta(fake_service.call_log) == [
        (_PIPE_EDIT, {"dataview_id": 7, "patches": [{"op": "remove", "path": "/x"}]}),
        (_PIPE_WAIT, {"dataview_id": 7}),
    ]


def test_pipeline_edit_forwards_dataset_id_to_wait(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    doc = _doc(tmp_path, {"patches": [{"op": "run"}], "dataset_id": 9})
    view_cmd.view_pipeline_edit(_inv("view.pipeline.edit", extra_args=["7"], input_file=doc))
    assert _without_meta(fake_service.call_log) == [
        (_PIPE_EDIT, {"dataview_id": 7, "patches": [{"op": "run"}], "dataset_id": 9}),
        (_PIPE_WAIT, {"dataview_id": 7, "dataset_id": 9}),
    ]


def test_pipeline_edit_gives_a_valueless_run_patch_the_null_value_the_server_requires(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    """mammothsdk#410: ``{"op": "command", "path": "run"}`` was a 400 without ``"value": null``."""
    doc = _doc(
        tmp_path,
        {
            "patches": [
                {"op": "command", "path": "run"},
                {"op": "command", "path": "reset", "value": None},
                {"op": "replace", "path": "auto_run", "value": True},
            ],
            "dataset_id": 9,
        },
    )
    view_cmd.view_pipeline_edit(
        _inv("view.pipeline.edit", extra_args=["7"], input_file=doc, yes=True, confirm="7")
    )
    sent = next(
        kwargs for symbol, kwargs in _without_meta(fake_service.call_log) if symbol == _PIPE_EDIT
    )
    assert sent["patches"] == [
        {"op": "command", "path": "run", "value": None},
        {"op": "command", "path": "reset", "value": None},
        {"op": "replace", "path": "auto_run", "value": True},
    ]


def test_pipeline_run_sends_the_run_patch_with_a_null_value(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    doc = _doc(tmp_path, {"dataset_id": 9})
    view_cmd.view_pipeline_run(_inv("view.pipeline.run", extra_args=["7"], input_file=doc))
    assert (
        _PIPE_EDIT,
        {
            "dataview_id": 7,
            "patches": [{"op": "command", "path": "run", "value": None}],
            "dataset_id": 9,
        },
    ) in _without_meta(fake_service.call_log)


def test_pipeline_get_passes_dataview_id(fake_service: FakeMammothService) -> None:
    view_cmd.view_pipeline_get(_inv("view.pipeline.get", extra_args=["7"]))
    assert _without_meta(fake_service.call_log) == [(_PIPE_GET, {"dataview_id": 7})]


def test_pipeline_get_hints_the_exact_command_when_draft_is_dirty(
    fake_service: FakeMammothService,
) -> None:
    # WPP/T3 evidence: an agent that only reads 'view pipeline get' had no
    # way to notice an unsubmitted draft was holding back pending changes.
    fake_service.responses[_PIPE_GET] = {"draft_mode": "dirty", "auto_run": True}
    data, _ = view_cmd.view_pipeline_get(_inv("view.pipeline.get", extra_args=["7"]))
    assert data["hint"] == (
        "This view has an unsubmitted draft with pending changes; run "
        "'mammoth view draft submit 7' to apply them."
    )


def test_pipeline_get_hints_the_exact_command_when_auto_run_is_off(
    fake_service: FakeMammothService,
) -> None:
    fake_service.responses[_PIPE_GET] = {"draft_mode": "off", "auto_run": False}
    data, _ = view_cmd.view_pipeline_get(_inv("view.pipeline.get", extra_args=["7"]))
    assert data["hint"] == (
        "Auto-run is off for this pipeline; new tasks will not compute "
        "automatically. Run 'mammoth view pipeline rerun 7' to compute pending "
        "tasks now."
    )


def test_pipeline_get_has_no_hint_when_clean_and_auto_run(
    fake_service: FakeMammothService,
) -> None:
    fake_service.responses[_PIPE_GET] = {"draft_mode": "off", "auto_run": True}
    data, _ = view_cmd.view_pipeline_get(_inv("view.pipeline.get", extra_args=["7"]))
    assert "hint" not in data


def test_pipeline_items_forwards_filters(fake_service: FakeMammothService, tmp_path: Path) -> None:
    doc = _doc(
        tmp_path,
        {
            "fields": "id",
            "limit": 10,
            "offset": 0,
            "sort": "(id:asc)",
            "sequence": 1,
            "status": "ok",
        },
    )
    view_cmd.view_pipeline_items(_inv("view.pipeline.items", extra_args=["7"], input_file=doc))
    assert _without_meta(fake_service.call_log) == [
        (
            _PIPE_ITEMS,
            {
                "dataview_id": 7,
                "fields": "id",
                "limit": 10,
                "offset": 0,
                "sort": "(id:asc)",
                "sequence": 1,
                "status": "ok",
            },
        )
    ]


def test_pipeline_items_all_requires_parent_and_forwards_bounds(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    doc = _doc(tmp_path, {"dataset_id": 9, "limit": 2, "max_pages": 3, "status": "success"})
    view_cmd.view_pipeline_items_all(
        _inv("view.pipeline.items-all", extra_args=["7"], input_file=doc)
    )
    assert _without_meta(fake_service.call_log) == [
        (
            _PIPE_ITEMS_ALL,
            {"dataview_id": 7, "dataset_id": 9, "limit": 2, "max_pages": 3, "status": "success"},
        )
    ]


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("dataset_id", 0),
        ("dataset_id", -1),
        ("dataset_id", True),
        ("limit", 0),
        ("max_pages", 0),
        ("max_pages", 1001),
    ],
)
def test_pipeline_items_all_rejects_invalid_bounds_before_request(
    fake_service: FakeMammothService, tmp_path: Path, field: str, value: object
) -> None:
    payload: dict[str, object] = {"dataset_id": 9, field: value}
    doc = _doc(tmp_path, payload)
    expected = "dataset_id" if field == "dataset_id" else field
    with pytest.raises(CliError, match=expected):
        view_cmd.view_pipeline_items_all(
            _inv("view.pipeline.items-all", extra_args=["7"], input_file=doc)
        )
    assert _without_meta(fake_service.call_log) == []


def test_pipeline_rerun_passes_dataview_id(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    doc = _doc(tmp_path, {"dataset_id": 9})
    view_cmd.view_pipeline_rerun(_inv("view.pipeline.rerun", extra_args=["7"], input_file=doc))
    assert (_PIPE_RERUN, {"dataview_id": 7, "dataset_id": 9}) in _without_meta(
        fake_service.call_log
    )


def test_pipeline_rerun_forwards_from_sequence(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    fake_service.responses[_DATAVIEW_GET] = {"row_count": 5}
    doc = _doc(tmp_path, {"from_sequence": 2, "dataset_id": 9})
    data, _meta = view_cmd.view_pipeline_rerun(
        _inv("view.pipeline.rerun", extra_args=["7"], input_file=doc)
    )
    assert (_PIPE_RERUN, {"dataview_id": 7, "from_sequence": 2, "dataset_id": 9}) in (
        _without_meta(fake_service.call_log)
    )
    assert data["row_check"] == {"rows_before": 5, "rows_after": 5}


def test_pipeline_rerun_with_processing_status_settles_to_done(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    fake_service.responses[_PIPE_RERUN] = {"status": "processing"}
    fake_service.responses[_DATAVIEW_GET] = {"row_count": 5}
    doc = _doc(tmp_path, {"dataset_id": 9})
    data, _meta = view_cmd.view_pipeline_rerun(
        _inv("view.pipeline.rerun", extra_args=["7"], input_file=doc)
    )
    assert data["status"] == "done"


def test_pipeline_rerun_without_dataset_id_requires_the_exact_parent(
    fake_service: FakeMammothService,
) -> None:
    with pytest.raises(CliError) as excinfo:
        view_cmd.view_pipeline_rerun(_inv("view.pipeline.rerun", extra_args=["7"]))
    assert excinfo.value.code == "missing_argument"
    assert _without_meta(fake_service.call_log) == []


def test_pipeline_rerun_without_dataset_id_settles_via_remembered_parent(
    fake_service: FakeMammothService,
) -> None:
    """No explicit ``dataset_id`` -- but a prior view command already
    remembered this view's parent dataset, so the settle step must still
    run rather than leaving ``status: processing`` as the final result.

    ``FakeMammothService`` has no ``_workspace_id`` (only the real SDK
    service sets it), so the resolver's own workspace key is ``None`` here
    -- matching that, not the profile's real workspace id, is what makes
    the lookup hit in this test double.
    """
    from mammoth_cli.runtime import parents

    parents.remember("default", None, {7: 9})
    fake_service.responses[_PIPE_RERUN] = {"status": "processing"}
    fake_service.responses[_DATAVIEW_GET] = {"row_count": 5}
    data, _meta = view_cmd.view_pipeline_rerun(_inv("view.pipeline.rerun", extra_args=["7"]))
    assert data["status"] == "done"
    assert data["row_check"] == {"rows_before": 5, "rows_after": 5}


def test_pipeline_rerun_without_dataset_id_and_unresolvable_reports_unverified(
    fake_service: FakeMammothService,
) -> None:
    """No explicit ``dataset_id`` and no remembered parent -- the parent
    truly cannot be resolved (a mutation command refuses project-wide
    discovery). The raw ``processing`` status is forwarded unchanged, and
    ``with_verify`` must never report that as verified.
    """
    from mammoth_cli.runtime.verify import with_verify

    data = {"status": "processing"}
    verified = with_verify(data)
    assert verified["verify"]["verified"] is False
    assert verified["verify"]["reason"] == (
        "the change was accepted but has not finished; read the view before building on it"
    )


def test_pipeline_wait_forwards_timeout(fake_service: FakeMammothService, tmp_path: Path) -> None:
    doc = _doc(tmp_path, {"timeout": 60, "poll_interval": 5})
    view_cmd.view_pipeline_wait(_inv("view.pipeline.wait", extra_args=["7"], input_file=doc))
    assert _without_meta(fake_service.call_log) == [
        (_PIPE_WAIT, {"dataview_id": 7, "timeout": 60, "poll_interval": 5})
    ]


# ── task.* (no project scope) ───────────────────────────────────────────────


def test_task_add_requires_task_spec(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        view_cmd.view_task_add(_inv("view.task.add", extra_args=["7"]))
    assert excinfo.value.code == "missing_field"


def test_task_add_passes_task_spec(fake_service: FakeMammothService, tmp_path: Path) -> None:
    doc = _doc(tmp_path, {"task_spec": {"kind": "filter"}, "dataset_id": 9})
    view_cmd.view_task_add(_inv("view.task.add", extra_args=["7"], input_file=doc))
    assert _without_meta(fake_service.call_log) == [
        (_TASK_ADD, {"dataview_id": 7, "task_spec": {"kind": "filter"}, "dataset_id": 9}),
        (_TASK_LIST, {"dataview_id": 7, "dataset_id": 9}),
    ]


def test_task_add_rejects_a_task_that_failed_at_run_time(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    """A GEN_AI step can fail after the backend accepts and binds the task --
    a workspace AI quota outage, for example -- leaving the column blank
    while ``has_error`` stays false and ``pipeline_state`` reads ready. Only
    the task's own ``transform_status`` (``__full`` fields) shows it.
    """
    long_ago = (datetime.now(UTC) - timedelta(hours=1)).isoformat()
    just_now = datetime.now(UTC).isoformat()
    fake_service.responses[_TASK_LIST] = {
        "tasks": [
            {"id": 3, "sequence": 1, "created_at": long_ago, "transform_status": "DONE"},
            {"id": 9, "sequence": 2, "created_at": just_now, "transform_status": "ERROR"},
        ]
    }
    doc = _doc(tmp_path, {"task_spec": {"kind": "gen_ai"}, "dataset_id": 9})
    with pytest.raises(CliError) as excinfo:
        view_cmd.view_task_add(_inv("view.task.add", extra_args=["7"], input_file=doc))
    assert excinfo.value.code == "task_runtime_error"
    assert excinfo.value.details["task_id"] == 9
    assert excinfo.value.details["transform_status"] == "ERROR"
    assert (
        "mammoth view task get 7 9 --input '{\"dataset_id\": 9}'" in excinfo.value.recovery_commands
    )
    # The API does not expose the failure reason -- do not claim it does.
    assert excinfo.value.hint is not None
    assert "does not expose" in excinfo.value.hint
    assert "AI quota" in excinfo.value.hint


def test_task_add_does_not_reject_a_pipeline_with_a_pre_existing_error_on_a_later_step(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    """A step already in ERROR before this call (the pipeline's last step,
    by sequence) must not fail every later add just because it sorts last.
    """
    long_ago = (datetime.now(UTC) - timedelta(hours=1)).isoformat()
    just_now = datetime.now(UTC).isoformat()
    fake_service.responses[_TASK_LIST] = {
        "tasks": [
            {"id": 9, "sequence": 3, "created_at": just_now, "transform_status": "DONE"},
            {"id": 2, "sequence": 5, "created_at": long_ago, "transform_status": "ERROR"},
        ]
    }
    doc = _doc(tmp_path, {"task_spec": {"kind": "filter"}, "dataset_id": 9})
    view_cmd.view_task_add(_inv("view.task.add", extra_args=["7"], input_file=doc))


def test_task_add_checks_the_task_this_call_created_not_the_last_step(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    """A task inserted mid-pipeline is not the highest-sequence task."""
    long_ago = (datetime.now(UTC) - timedelta(hours=1)).isoformat()
    just_now = datetime.now(UTC).isoformat()
    fake_service.responses[_TASK_LIST] = {
        "tasks": [
            {"id": 9, "sequence": 1, "created_at": just_now, "transform_status": "ERROR"},
            {"id": 3, "sequence": 2, "created_at": long_ago, "transform_status": "DONE"},
        ]
    }
    doc = _doc(tmp_path, {"task_spec": {"kind": "gen_ai"}, "dataset_id": 9})
    with pytest.raises(CliError) as excinfo:
        view_cmd.view_task_add(_inv("view.task.add", extra_args=["7"], input_file=doc))
    assert excinfo.value.details["task_id"] == 9


def test_task_add_accepts_a_task_that_finished_cleanly(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    fake_service.responses[_TASK_LIST] = {
        "tasks": [
            {
                "id": 3,
                "sequence": 1,
                "created_at": datetime.now(UTC).isoformat(),
                "transform_status": "DONE",
            }
        ]
    }
    doc = _doc(tmp_path, {"task_spec": {"kind": "filter"}, "dataset_id": 9})
    view_cmd.view_task_add(_inv("view.task.add", extra_args=["7"], input_file=doc))


def test_task_delete_blocked_without_confirmation(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        view_cmd.view_task_delete(_inv("view.task.delete", extra_args=["7", "3"], output="json"))
    assert excinfo.value.code == "confirmation_required"
    assert _without_meta(fake_service.call_log) == []


def test_task_delete_proceeds_with_yes(fake_service: FakeMammothService, tmp_path: Path) -> None:
    doc = _doc(tmp_path, {"dataset_id": 9})
    view_cmd.view_task_delete(
        _inv("view.task.delete", extra_args=["7", "3"], input_file=doc, yes=True)
    )
    assert (_TASK_DELETE, {"dataview_id": 7, "task_id": 3, "dataset_id": 9}) in _without_meta(
        fake_service.call_log
    )


def test_task_delete_with_dataset_id_settles_processing_to_done(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    """``view task delete`` can return ``status: processing`` right away
    (evidence: ``{"status":"processing","type_of_modification":"discard_rule"}``);
    with the parent dataset known, it must settle like every other view
    write, never leaving ``processing`` as the final result.
    """
    fake_service.responses[_TASK_DELETE] = {
        "status": "processing",
        "type_of_modification": "discard_rule",
    }
    fake_service.responses[_DATAVIEW_GET] = {"row_count": 20}
    doc = _doc(tmp_path, {"dataset_id": 9})
    data, _meta = view_cmd.view_task_delete(
        _inv("view.task.delete", extra_args=["7", "3"], yes=True, input_file=doc)
    )
    assert data["status"] == "done"
    assert data["row_check"] == {"rows_before": 20, "rows_after": 20}
    assert (_PIPE_WAIT, {"dataview_id": 7, "dataset_id": 9, "timeout": 60.0}) in (
        _without_meta(fake_service.call_log)
    )


def test_task_delete_with_dataset_id_surfaces_a_pipeline_runtime_error(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    fake_service.responses[_TASK_DELETE] = {
        "status": "processing",
        "type_of_modification": "discard_rule",
    }
    fake_service.responses[_DATAVIEW_GET] = {"row_count": 20}
    fake_service.responses[_PIPE_GET] = {"state": "ready", "execution_state": "runtime_error"}
    doc = _doc(tmp_path, {"dataset_id": 9})
    data, _meta = view_cmd.view_task_delete(
        _inv("view.task.delete", extra_args=["7", "3"], yes=True, input_file=doc)
    )
    assert data["status"] == "failed"
    assert data["pipeline_error"]["execution_state"] == "runtime_error"


def test_task_delete_without_dataset_id_requires_the_exact_parent(
    fake_service: FakeMammothService,
) -> None:
    """No known parent dataset: a delete refuses project-wide discovery."""
    with pytest.raises(CliError) as excinfo:
        view_cmd.view_task_delete(_inv("view.task.delete", extra_args=["7", "3"], yes=True))
    assert excinfo.value.code == "missing_argument"
    assert _without_meta(fake_service.call_log) == []


def test_task_delete_without_dataset_id_settles_via_remembered_parent(
    fake_service: FakeMammothService,
) -> None:
    """The real failing call (``view task delete 3165 1595``, no dataset id)
    had a remembered parent from an earlier ``view get`` -- settle must use
    it instead of leaving ``status: processing`` as the final result.

    ``FakeMammothService`` has no ``_workspace_id`` (only the real SDK
    service sets it), so the resolver's own workspace key is ``None`` here
    -- matching that, not the profile's real workspace id, is what makes
    the lookup hit in this test double.
    """
    from mammoth_cli.runtime import parents

    parents.remember("default", None, {7: 9})
    fake_service.responses[_TASK_DELETE] = {"status": "processing"}
    fake_service.responses[_DATAVIEW_GET] = {"row_count": 20}
    data, _meta = view_cmd.view_task_delete(
        _inv("view.task.delete", extra_args=["7", "3"], yes=True)
    )
    assert data["status"] == "done"
    assert data["row_check"] == {"rows_before": 20, "rows_after": 20}


def test_task_delete_without_dataset_id_and_unresolvable_reports_unverified(
    fake_service: FakeMammothService,
) -> None:
    """No remembered parent either -- the settle step is skipped, and
    ``with_verify`` must report the leftover ``processing`` as unverified
    rather than the caller silently building on a write that has not
    actually finished.
    """
    from mammoth_cli.runtime.verify import with_verify

    verified = with_verify({"status": "processing"})
    assert verified["verify"]["verified"] is False
    assert verified["verify"]["reason"] == (
        "the change was accepted but has not finished; read the view before building on it"
    )


def test_task_delete_with_dataset_id_records_unreadable_row_count_before_error(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    """``_row_count_now``'s read can itself fail (e.g. the view was deleted
    between the write and the settle check) -- that must be recorded, never
    silently swallowed into a plain ``rows_before: None``.
    """
    fake_service.responses[_TASK_DELETE] = {"status": "processing"}
    fake_service.responses[_DATAVIEW_GET] = CliError(
        code="resource_not_found", message="dataview 7 not found"
    )
    doc = _doc(tmp_path, {"dataset_id": 9})
    data, _meta = view_cmd.view_task_delete(
        _inv("view.task.delete", extra_args=["7", "3"], yes=True, input_file=doc)
    )
    assert data["row_check"]["rows_before"] is None
    assert data["row_check"]["rows_before_error"] == "CliError: dataview 7 not found"


def test_task_get_passes_ids(fake_service: FakeMammothService) -> None:
    view_cmd.view_task_get(_inv("view.task.get", extra_args=["7", "3"]))
    assert _without_meta(fake_service.call_log) == [(_TASK_GET, {"dataview_id": 7, "task_id": 3})]


def test_task_list_first_page_says_offset_zero(fake_service: FakeMammothService) -> None:
    """Bug bash 2026-10-15: the first page echoed ``offset: 50`` (the server's value)."""
    fake_service.responses["mammoth.api.pipeline.PipelineAPI.list_tasks"] = {
        "tasks": [{"id": 1}],
        "limit": 50,
        "offset": 50,
        "next": "",
    }
    data, _ = view_cmd.view_task_list(_inv("view.task.list", extra_args=["7"]))
    assert data["offset"] == 0
    assert data["limit"] == 50 and data["tasks"] == [{"id": 1}]


def test_task_list_passes_dataview_id(fake_service: FakeMammothService) -> None:
    view_cmd.view_task_list(_inv("view.task.list", extra_args=["7"]))
    assert _without_meta(fake_service.call_log) == [(_TASK_LIST, {"dataview_id": 7})]


def test_task_preview_requires_task_spec(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        view_cmd.view_task_preview(_inv("view.task.preview", extra_args=["7"]))
    assert excinfo.value.code == "missing_field"


def test_task_preview_passes_task_spec(fake_service: FakeMammothService, tmp_path: Path) -> None:
    doc = _doc(tmp_path, {"task_spec": {"kind": "math"}})
    view_cmd.view_task_preview(_inv("view.task.preview", extra_args=["7"], input_file=doc))
    assert _without_meta(fake_service.call_log) == [
        (_TASK_PREVIEW, {"dataview_id": 7, "task_spec": {"kind": "math"}})
    ]


def test_task_preview_passes_sample_size(fake_service: FakeMammothService, tmp_path: Path) -> None:
    doc = _doc(tmp_path, {"task_spec": {"kind": "math"}, "sample_size": 20})
    view_cmd.view_task_preview(_inv("view.task.preview", extra_args=["7"], input_file=doc))
    assert _without_meta(fake_service.call_log) == [
        (_TASK_PREVIEW, {"dataview_id": 7, "task_spec": {"kind": "math"}, "sample_size": 20})
    ]


def test_task_update_requires_task_spec(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        view_cmd.view_task_update(_inv("view.task.update", extra_args=["7", "3"]))
    assert excinfo.value.code == "missing_field"


def test_task_update_passes_task_spec(fake_service: FakeMammothService, tmp_path: Path) -> None:
    doc = _doc(tmp_path, {"task_spec": {"kind": "sort"}, "dataset_id": 9})
    view_cmd.view_task_update(_inv("view.task.update", extra_args=["7", "3"], input_file=doc))
    assert (
        _TASK_UPDATE,
        {"dataview_id": 7, "task_id": 3, "task_spec": {"kind": "sort"}, "dataset_id": 9},
    ) in _without_meta(fake_service.call_log)


def test_task_update_with_dataset_id_settles_processing_to_done(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    fake_service.responses[_TASK_UPDATE] = {"status": "processing"}
    fake_service.responses[_DATAVIEW_GET] = {"row_count": 12}
    doc = _doc(tmp_path, {"task_spec": {"kind": "sort"}, "dataset_id": 9})
    data, _meta = view_cmd.view_task_update(
        _inv("view.task.update", extra_args=["7", "3"], input_file=doc)
    )
    assert data["status"] == "done"
    assert data["row_check"] == {"rows_before": 12, "rows_after": 12}


#: The real refusal body (view task delete, 19 Nov, trimmed): HTTP 202, ``status: error``,
#: error_code 7010 naming the later step that reads this step's columns.
_REFUSAL_7010 = {
    "status": "error",
    "error_code": 7010,
    "error_info": {
        "error_code": 7010,
        "column_to_dependencies_dict": {
            "c_wvtfz_1015999_4f69": {
                "tasks": [
                    {"dataview_id": 7, "sequence": 22, "param": {"TASK_KEY": "SQL"}},
                ]
            },
            "c_wvtfz_1015999_731b": {
                "tasks": [
                    {"dataview_id": 7, "sequence": 22, "param": {"TASK_KEY": "SQL"}},
                ]
            },
        },
    },
    "future_id": None,
    "has_error": None,
    "type_of_modification": "discard_rule",
}


@pytest.mark.parametrize(
    ("command_id", "handler", "action", "symbol", "doc_body"),
    [
        ("view.task.delete", "view_task_delete", "delete", _TASK_DELETE, {"dataset_id": 9}),
        (
            "view.task.update",
            "view_task_update",
            "update",
            _TASK_UPDATE,
            {"dataset_id": 9, "task_spec": {"kind": "sort"}},
        ),
    ],
)
def test_task_write_refused_by_the_server_fails_even_with_a_busy_pipeline(
    fake_service: FakeMammothService,
    tmp_path: Path,
    command_id: str,
    handler: str,
    action: str,
    symbol: str,
    doc_body: dict[str, Any],
) -> None:
    """Famly-1 (19 Nov): a 7010 refusal with the pipeline still busy from an earlier
    change read ``outcome: pending`` and exited 0. The refusal decides it: exit 1,
    the server's error and the dependent step, and no pipeline wait at all.
    """
    fake_service.responses[symbol] = dict(_REFUSAL_7010)
    fake_service.responses[_DATAVIEW_GET] = {"row_count": 3875}
    fake_service.responses[_PIPE_WAIT] = CliError(
        code="timeout", message="The view pipeline did not finish before the timeout."
    )
    doc = _doc(tmp_path, doc_body)
    with pytest.raises(CliError) as excinfo:
        getattr(view_cmd, handler)(
            _inv(command_id, extra_args=["7", "3"], yes=True, input_file=doc)
        )
    error = excinfo.value
    assert error.exit_status == 1
    assert error.code == "api_error"
    assert f"refused to {action} task 3 of view 7 (error 7010)" in error.message
    assert "step 22 (SQL) of view 7" in error.message
    assert error.hint is not None and "mammoth view task list 7" in error.hint
    assert error.details["dependent_steps"] == ["step 22 (SQL) of view 7"]
    assert _PIPE_WAIT not in [call[0] for call in fake_service.call_log]


def test_task_delete_accepted_with_a_busy_pipeline_stays_pending(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    """An accepted delete whose pipeline is still running keeps the pending result (exit 0)."""
    from mammoth_cli.runtime.dispatch import verify_exit_status
    from mammoth_cli.runtime.verify import with_verify

    fake_service.responses[_TASK_DELETE] = {
        "status": "processing",
        "type_of_modification": "discard_rule",
    }
    fake_service.responses[_DATAVIEW_GET] = {"row_count": 20}
    fake_service.responses[_PIPE_WAIT] = CliError(
        code="timeout", message="The view pipeline did not finish before the timeout."
    )
    doc = _doc(tmp_path, {"dataset_id": 9})
    data, _meta = view_cmd.view_task_delete(
        _inv("view.task.delete", extra_args=["7", "3"], yes=True, input_file=doc)
    )
    assert data["pipeline_error"]["execution_state"] == "unfinished"
    verified = with_verify(data)
    assert verified["verify"]["outcome"] == "pending"
    assert verify_exit_status(verified) == 0


def _refused_delete(
    fake_service: FakeMammothService, tmp_path: Path, response: dict[str, Any]
) -> CliError:
    """The error of a ``view task delete`` on view 7 that the server answers with *response*."""
    fake_service.responses[_TASK_DELETE] = response
    fake_service.responses[_DATAVIEW_GET] = {"row_count": 3875}
    doc = _doc(tmp_path, {"dataset_id": 9})
    with pytest.raises(CliError) as excinfo:
        view_cmd.view_task_delete(
            _inv("view.task.delete", extra_args=["7", "3"], yes=True, input_file=doc)
        )
    return excinfo.value


def _refusal(**by_kind: list[dict[str, Any]]) -> dict[str, Any]:
    """A 7010 refusal whose one column is read by *by_kind* (tasks, derivatives)."""
    info = {"error_code": 7010, "column_to_dependencies_dict": {"c_1": by_kind}}
    return {**_REFUSAL_7010, "error_info": info}


def test_a_refusal_for_a_derivative_names_it_and_no_steps(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    metric = {"category": "metric", "id": 41, "internal_name": "m_1", "display_name": "Total"}
    card = {"category": "group", "id": 42, "display_properties": {"info": {"title": "By region"}}}
    unnamed = {"category": "group", "id": 43, "display_properties": None}
    error = _refused_delete(
        fake_service, tmp_path, _refusal(derivatives=[metric, card, unnamed, metric])
    )
    named = ['derivative 41 ("Total")', 'derivative 42 ("By region")', "derivative 43"]
    assert error.details["dependent_derivatives"] == named
    assert error.details["dependent_steps"] == []
    assert all(name in error.message for name in named)
    assert error.hint is not None and "view derivative list 7" in error.hint
    assert "task list" not in error.hint and "steps" not in error.hint


def test_a_refusal_for_steps_of_another_view_points_at_that_view(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    tasks = [{"dataview_id": 99, "sequence": 4, "param": {"TASK_KEY": "JOIN"}}]
    error = _refused_delete(fake_service, tmp_path, _refusal(tasks=tasks))
    assert error.details["dependent_steps"] == ["step 4 (JOIN) of view 99"]
    assert error.hint is not None and "'mammoth view task list 99'" in error.hint
    assert "task list 7" not in error.hint and "derivative" not in error.hint


def test_a_refusal_for_both_names_both(fake_service: FakeMammothService, tmp_path: Path) -> None:
    tasks = [{"dataview_id": 7, "sequence": 4, "param": {}}]
    error = _refused_delete(fake_service, tmp_path, _refusal(tasks=tasks, derivatives=[{"id": 41}]))
    assert "step 4 of view 7, derivative 41." in error.message
    assert error.hint is not None and "task list 7" in error.hint
    assert "derivative list 7" in error.hint


@pytest.mark.parametrize(
    "where",
    [
        {"message": "Step in use."},
        {"error": "Step in use."},
        {"error_info": {"message": "Step in use."}},
    ],
)
def test_a_refusal_prints_the_server_s_own_message(
    fake_service: FakeMammothService, tmp_path: Path, where: dict[str, Any]
) -> None:
    error = _refused_delete(fake_service, tmp_path, {"status": "error", "error_code": 5, **where})
    assert error.message == (
        "The server refused to delete task 3 of view 7 (error 5). Server: Step in use."
    )


def test_a_refusal_lists_steps_in_order_and_every_view(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    tasks = [
        {"dataview_id": view, "sequence": sequence, "param": {}}
        for view, sequence in [(99, 4), (7, 10), (7, 2)]
    ]
    error = _refused_delete(fake_service, tmp_path, _refusal(tasks=tasks))
    assert error.details["dependent_steps"] == [
        "step 2 of view 7",
        "step 10 of view 7",
        "step 4 of view 99",
    ]
    assert error.hint is not None
    assert "'mammoth view task list 7', 'mammoth view task list 99'" in error.hint


def test_an_error_code_without_a_failure_status_is_not_a_refusal(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    fake_service.responses[_TASK_DELETE] = {"status": "processing", "error_code": 7010}
    fake_service.responses[_DATAVIEW_GET] = {"row_count": 20}
    fake_service.responses[_PIPE_WAIT] = CliError(code="timeout", message="Not finished.")
    doc = _doc(tmp_path, {"dataset_id": 9})
    data, _meta = view_cmd.view_task_delete(
        _inv("view.task.delete", extra_args=["7", "3"], yes=True, input_file=doc)
    )
    assert data["pipeline_error"]["execution_state"] == "unfinished"


# ── export.* ────────────────────────────────────────────────────────────────


def test_export_create_requires_export_spec(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        view_cmd.view_export_create(
            _inv("view.export.create", project=180, extra_args=["7"], yes=True)
        )
    assert excinfo.value.code == "missing_field"


def test_export_create_blocked_without_confirmation(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    doc = _doc(tmp_path, {"export_spec": _VALID_EXPORT_SPEC})
    with pytest.raises(CliError) as excinfo:
        view_cmd.view_export_create(
            _inv(
                "view.export.create",
                project=180,
                extra_args=["7"],
                input_file=doc,
                output="json",
            )
        )
    assert excinfo.value.code == "confirmation_required"
    assert _without_meta(fake_service.call_log) == []


def test_export_create_proceeds_with_yes(fake_service: FakeMammothService, tmp_path: Path) -> None:
    doc = _doc(tmp_path, {"export_spec": _VALID_EXPORT_SPEC, "dataset_id": 9})
    view_cmd.view_export_create(
        _inv("view.export.create", project=180, extra_args=["7"], input_file=doc, yes=True)
    )
    assert _without_meta(fake_service.call_log) == [
        (
            _EXPORT_CREATE,
            {
                "dataview_id": 7,
                "export_spec": _VALID_EXPORT_SPEC,
                "project_id": 180,
                "dataset_id": 9,
            },
        )
    ]


def test_export_csv_passes_dataview_id_no_project(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    doc = _doc(tmp_path, {"dataset_id": 9})
    view_cmd.view_export_csv(_inv("view.export.csv", extra_args=["7"], input_file=doc))
    assert _without_meta(fake_service.call_log) == [
        (_EXPORT_CSV, {"dataview_id": 7, "dataset_id": 9}),
        _FORMATS_READ,
    ]


def test_export_csv_forwards_output_path(fake_service: FakeMammothService, tmp_path: Path) -> None:
    doc = _doc(tmp_path, {"output_path": "/tmp/out.csv", "timeout": 60, "dataset_id": 9})
    view_cmd.view_export_csv(_inv("view.export.csv", extra_args=["7"], input_file=doc))
    assert _without_meta(fake_service.call_log) == [
        (
            _EXPORT_CSV,
            {"dataview_id": 7, "output_path": "/tmp/out.csv", "timeout": 60, "dataset_id": 9},
        ),
        _FORMATS_READ,
    ]


def test_export_download_names_the_date_formats_it_wrote(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    """NetSuite friction 11-03 (#15): an export wrote DATE columns as DD/MM/YYYY (their display
    format) and a comparison against ISO aggregates silently matched 0 rows."""
    fake_service.responses[_DATAVIEW_GET] = {
        "metadata": [
            {"display_name": "Term", "internal_name": "column_3", "type": "DATE"},
            {"display_name": "Opened", "internal_name": "column_4", "type": "DATE"},
            {"display_name": "Code", "internal_name": "column_5", "type": "TEXT"},
        ],
        "display_properties": {
            "FORMAT_INFO": {
                "column_3": {"date_format": "%d/%m/%Y"},
                "column_4": {"date_format": "%Y-%m-%d"},
                "column_5": {"date_format": "%d/%m/%Y"},
            }
        },
    }
    doc = _doc(tmp_path, {"dataset_id": 9, "output_path": str(tmp_path / "out.csv")})

    result, _ = view_cmd.view_export_download(
        _inv("view.export.download", extra_args=["7"], input_file=doc)
    )

    assert result["date_formats"] == {"Term": "%d/%m/%Y"}
    assert "Term as %d/%m/%Y" in result["date_note"]


def _enter_embedded_call() -> object:
    """Make an embedded call current; returns the token for ``embedded.leave``."""
    login = ExplicitLogin(
        api_key=None,
        api_secret=None,
        api_token="jwt-user",
        server_prefix="app",
        headers={},
    )
    return embedded.enter(embedded.EmbeddedCall(login=login))


def test_export_csv_embedded_returns_download_url_and_writes_no_file(
    fake_service: FakeMammothService, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Embedded, the CSV export must never touch the host process's disk --
    it hands back the signed URL instead (see mammoth_cli/embed.py)."""
    cwd = tmp_path / "server-cwd"
    cwd.mkdir()
    monkeypatch.chdir(cwd)
    fake_service.responses[_EXPORT_CSV_URL] = {
        "url": "https://signed.example/file.csv",
        "trigger_id": None,
        "job_id": 9001,
    }
    token = _enter_embedded_call()
    try:
        data, _ = view_cmd.view_export_csv(_inv("view.export.csv", extra_args=["7"]))
    finally:
        embedded.leave(token)

    assert data == {"download_url": "https://signed.example/file.csv"}
    assert _without_meta(fake_service.call_log) == [(_EXPORT_CSV_URL, {"dataview_id": 7})]
    assert list(cwd.iterdir()) == []


def test_export_csv_embedded_rejects_output_path(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    doc = json.dumps({"output_path": str(tmp_path / "out.csv")})
    token = _enter_embedded_call()
    try:
        with pytest.raises(CliError) as excinfo:
            view_cmd.view_export_csv(_inv("view.export.csv", extra_args=["7"], input_file=doc))
    finally:
        embedded.leave(token)

    assert excinfo.value.code == "unsupported_contract"
    assert _without_meta(fake_service.call_log) == []
    assert not (tmp_path / "out.csv").exists()


def test_export_delete_blocked_without_confirmation(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        view_cmd.view_export_delete(
            _inv("view.export.delete", project=180, extra_args=["7", "3"], output="json")
        )
    assert excinfo.value.code == "confirmation_required"
    assert _without_meta(fake_service.call_log) == []


def test_export_delete_proceeds_with_yes(fake_service: FakeMammothService, tmp_path: Path) -> None:
    doc = _doc(tmp_path, {"dataset_id": 9})
    view_cmd.view_export_delete(
        _inv("view.export.delete", project=180, extra_args=["7", "3"], input_file=doc, yes=True)
    )
    assert _without_meta(fake_service.call_log) == [
        (_EXPORT_DELETE, {"dataview_id": 7, "export_id": 3, "project_id": 180, "dataset_id": 9})
    ]


def test_export_get_passes_ids(fake_service: FakeMammothService) -> None:
    view_cmd.view_export_get(_inv("view.export.get", project=180, extra_args=["7", "3"]))
    assert _without_meta(fake_service.call_log) == [
        (_EXPORT_GET, {"dataview_id": 7, "export_id": 3, "project_id": 180})
    ]


def test_export_list_passes_dataview_id_no_project(fake_service: FakeMammothService) -> None:
    view_cmd.view_export_list(_inv("view.export.list", extra_args=["7"]))
    assert _without_meta(fake_service.call_log) == [(_EXPORT_LIST, {"dataview_id": 7})]


def test_export_list_passes_explicit_dataset_without_discovery(
    fake_service: FakeMammothService,
) -> None:
    view_cmd.view_export_list(_inv("view.export.list", extra_args=["7", "9"]))
    assert _without_meta(fake_service.call_log) == [
        (_EXPORT_LIST, {"dataview_id": 7, "dataset_id": 9})
    ]


def test_export_list_forwards_filters(fake_service: FakeMammothService, tmp_path: Path) -> None:
    doc = _doc(tmp_path, {"limit": 10, "offset": 0, "status": "executed"})
    view_cmd.view_export_list(_inv("view.export.list", extra_args=["7"], input_file=doc))
    assert _without_meta(fake_service.call_log) == [
        (_EXPORT_LIST, {"dataview_id": 7, "limit": 10, "offset": 0, "status": "executed"})
    ]


def test_export_publish_db_requires_odbc_type(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    doc = _doc(tmp_path, {"target_properties": {"host": "x"}})
    with pytest.raises(CliError) as excinfo:
        view_cmd.view_export_publish_db(
            _inv(
                "view.export.publish-db",
                project=180,
                extra_args=["7"],
                input_file=doc,
                yes=True,
            )
        )
    assert excinfo.value.code == "missing_field"


def test_export_publish_db_blocked_without_confirmation(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    doc = _doc(tmp_path, {"odbc_type": "postgres", "target_properties": {"host": "x"}})
    with pytest.raises(CliError) as excinfo:
        view_cmd.view_export_publish_db(
            _inv(
                "view.export.publish-db",
                project=180,
                extra_args=["7"],
                input_file=doc,
                output="json",
            )
        )
    assert excinfo.value.code == "confirmation_required"
    assert _without_meta(fake_service.call_log) == []


def test_export_publish_db_proceeds_with_yes(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    doc = _doc(
        tmp_path,
        {
            "odbc_type": "postgres",
            "target_properties": {"host": "x", "table": "sales"},
            "dataset_id": 9,
            "replace_table": True,
        },
    )
    view_cmd.view_export_publish_db(
        _inv("view.export.publish-db", project=180, extra_args=["7"], input_file=doc, yes=True)
    )
    assert _without_meta(fake_service.call_log) == [
        (
            _EXPORT_PUBLISH_DB,
            {
                "dataview_id": 7,
                "odbc_type": "postgres",
                "target_properties": {"host": "x", "table": "sales"},
                "project_id": 180,
                "dataset_id": 9,
            },
        )
    ]


def test_export_publish_db_update_requires_patch(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        view_cmd.view_export_publish_db_update(
            _inv("view.export.publish-db-update", project=180, extra_args=["7"], yes=True)
        )
    assert excinfo.value.code == "missing_field"


def test_export_publish_db_update_proceeds_with_yes(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    doc = _doc(
        tmp_path,
        {"patch": [{"op": "replace", "path": "/host", "value": "y"}], "dataset_id": 9},
    )
    view_cmd.view_export_publish_db_update(
        _inv(
            "view.export.publish-db-update",
            project=180,
            extra_args=["7"],
            input_file=doc,
            yes=True,
        )
    )
    assert _without_meta(fake_service.call_log) == [
        (
            _EXPORT_PUBLISH_DB_UPDATE,
            {
                "dataview_id": 7,
                "patch": [{"op": "replace", "path": "/host", "value": "y"}],
                "project_id": 180,
                "dataset_id": 9,
            },
        )
    ]


def test_export_update_requires_patches(fake_service: FakeMammothService) -> None:
    with pytest.raises(CliError) as excinfo:
        view_cmd.view_export_update(
            _inv("view.export.update", project=180, extra_args=["7", "3"], yes=True)
        )
    assert excinfo.value.code == "missing_field"


def test_export_update_blocked_without_confirmation(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    doc = _doc(tmp_path, {"patches": [{"op": "remove", "path": "/x"}]})
    with pytest.raises(CliError) as excinfo:
        view_cmd.view_export_update(
            _inv(
                "view.export.update",
                project=180,
                extra_args=["7", "3"],
                input_file=doc,
                output="json",
            )
        )
    assert excinfo.value.code == "confirmation_required"
    assert _without_meta(fake_service.call_log) == []


def test_export_update_refuses_patches_next_to_fields_it_would_drop(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    """mammothsdk#381 item 3: save_as_mode next to patches was dropped unread."""
    doc = _doc(
        tmp_path,
        {
            "patches": [{"op": "replace", "path": "params", "value": {}}],
            "save_as_mode": "APPEND_TO_DS",
        },
    )
    with pytest.raises(CliError) as excinfo:
        view_cmd.view_export_update(
            _inv("view.export.update", project=180, extra_args=["7", "3"], input_file=doc, yes=True)
        )
    assert excinfo.value.code == "invalid_argument"
    assert "'save_as_mode'" in excinfo.value.message
    assert (
        excinfo.value.hint
        == """To change those fields, drop 'patches': --input '{"save_as_mode": "APPEND_TO_DS"}'."""
    )
    assert _without_meta(fake_service.call_log) == []


def test_export_update_proceeds_with_yes(fake_service: FakeMammothService, tmp_path: Path) -> None:
    doc = _doc(
        tmp_path,
        {"patches": [{"op": "remove", "path": "/x"}], "skip_validation": True, "dataset_id": 9},
    )
    view_cmd.view_export_update(
        _inv(
            "view.export.update",
            project=180,
            extra_args=["7", "3"],
            input_file=doc,
            yes=True,
        )
    )
    assert _without_meta(fake_service.call_log) == [
        (
            _EXPORT_UPDATE,
            {
                "dataview_id": 7,
                "export_id": 3,
                "patches": [{"op": "remove", "path": "/x"}],
                "project_id": 180,
                "skip_validation": True,
                "dataset_id": 9,
            },
        )
    ]


_STORED_EXPORT = {
    "id": 3,
    "dataview_id": 7,
    "sequence": 4,
    "end_of_pipeline": True,
    "handler_type": "internal_dataset",
    "trigger_type": "pipeline",
    "target_properties": {"TARGET_DS_ID": 55, "SAVE_AS_DS_MODE": "APPEND_TO_DS"},
    "additional_properties": {},
    "condition": {},
}


def _update_export(
    fake_service: FakeMammothService, tmp_path: Path, payload: dict[str, Any]
) -> dict[str, Any]:
    """Run ``view export update`` on a stored pinned export; the kwargs of the PATCH call."""
    fake_service.responses[_EXPORT_GET] = _STORED_EXPORT
    view_cmd.view_export_update(
        _inv(
            "view.export.update",
            project=180,
            extra_args=["7", "3"],
            input_file=_doc(tmp_path, {**payload, "dataset_id": 9}),
            yes=True,
        )
    )
    symbol, kwargs = fake_service.call_log[-1]
    assert symbol == _EXPORT_UPDATE
    return kwargs


def test_export_update_command_patch_needs_no_value(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    kwargs = _update_export(fake_service, tmp_path, {"patches": [{"op": "command", "path": "run"}]})

    assert kwargs["patches"] == [{"op": "command", "path": "run", "value": None}]
    assert [symbol for symbol, _ in fake_service.call_log] == [_EXPORT_UPDATE]


def test_export_update_mode_alone_keeps_the_send_pinned_to_the_pipeline_end(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    kwargs = _update_export(fake_service, tmp_path, {"save_as_mode": "REPLACE_IN_DS"})

    (patch,) = kwargs["patches"]
    assert patch["op"] == "replace"
    assert patch["path"] == "params"
    spec = patch["value"]
    assert spec["target_properties"] == {"TARGET_DS_ID": 55, "SAVE_AS_DS_MODE": "REPLACE_IN_DS"}
    assert spec["handler_type"] == "internal_dataset"
    assert spec["DATAVIEW_ID"] == 7
    # sequence null is what pins an export to the end of the pipeline.
    assert spec["sequence"] is None
    assert spec["end_of_pipeline"] is True


def test_export_update_replace_params_with_the_sequence_from_get_stays_pinned(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    rebuilt = {**_STORED_EXPORT, "run_immediately": False, "DATAVIEW_ID": 7}
    kwargs = _update_export(
        fake_service,
        tmp_path,
        {"patches": [{"op": "replace", "path": "params", "value": rebuilt}]},
    )

    spec = kwargs["patches"][0]["value"]
    assert spec["sequence"] is None
    assert spec["end_of_pipeline"] is True


def test_export_update_unpins_only_when_the_caller_asks(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    kwargs = _update_export(fake_service, tmp_path, {"end_of_pipeline": False})

    spec = kwargs["patches"][0]["value"]
    assert spec["end_of_pipeline"] is False
    assert spec["sequence"] == 4


def test_pipeline_items_all_accepts_trailing_parent_positional(
    fake_service: FakeMammothService,
) -> None:
    # The schema advertises DATAVIEW_ID [DATASET_ID]; the trailing positional
    # used to be ignored and the command then demanded the input field.
    view_cmd.view_pipeline_items_all(_inv("view.pipeline.items-all", extra_args=["7", "9"]))
    assert _without_meta(fake_service.call_log) == [
        (_PIPE_ITEMS_ALL, {"dataview_id": 7, "dataset_id": 9})
    ]


def test_pipeline_items_all_rejects_conflicting_parents(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    doc = _doc(tmp_path, {"dataset_id": 10})
    with pytest.raises(CliError) as excinfo:
        view_cmd.view_pipeline_items_all(
            _inv("view.pipeline.items-all", extra_args=["7", "9"], input_file=doc)
        )
    assert excinfo.value.code == "ambiguous_resource_identity"
    assert _without_meta(fake_service.call_log) == []


def test_view_list_trims_records_unless_full(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    record = {
        "id": 45,
        "ds_id": 9,
        "name": "v",
        "status": "ready",
        "row_count": 6,
        "dependencies_info": {"dependees": {"45": {}}},
        "display_properties": {},
    }
    fake_service.responses[_VIEW_LIST] = {"dataviews": [record], "next": None}
    data, _ = view_cmd.view_list(_inv("view.list", project=180, extra_args=["9"]))
    (summary,) = data["dataviews"]
    assert (summary["id"], summary["name"], summary["dataset_id"]) == (45, "v", 9)
    assert summary["rows"] == 6
    assert "dependencies_info" not in summary
    doc = _doc(tmp_path, {"full": True})
    data, _ = view_cmd.view_list(_inv("view.list", project=180, extra_args=["9"], input_file=doc))
    assert data["dataviews"] == [record]
    assert "full" not in _without_meta(fake_service.call_log)[-1][1]


def test_data_get_with_swapped_ids_says_which_is_which(fake_service: FakeMammothService) -> None:
    # `view data get DATASET VIEW`: 7 is really a view of dataset 9.
    not_found = CliError(code="resource_not_found", message="missing", exit_status=5)
    fake_service.responses[_DATAVIEW_GET] = not_found
    fake_service.responses[_FIND_DATASET] = 7
    with pytest.raises(CliError) as excinfo:
        view_cmd.view_data_get(_inv("view.data.get", project=180, extra_args=["7", "9"]))
    assert excinfo.value.code == "invalid_argument"
    assert "mammoth view data get 9 7" in (excinfo.value.hint or "")


def test_data_get_offset_page_reports_the_views_row_count_as_paging_total(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    fake_service.responses[_DATAVIEW_GET] = {
        "name": "v",
        "row_count": 1316,
        "metadata": [{"internal_name": "column_1", "display_name": "n", "type": "NUMERIC"}],
    }
    fake_service.responses[_DATA_QUERY] = {
        "data": [{"column_1": "1"}],
        "paging": {"count": 1, "limit": 1, "offset": 1, "total": 0},
    }
    doc = _doc(tmp_path, {"offset": 1, "limit": 1})
    data, _ = view_cmd.view_data_get(
        _inv("view.data.get", project=180, extra_args=["7", "9"], input_file=doc)
    )
    assert data["paging"]["total"] == 1316


# -- currency: a figure's unit comes from its column's format, never a guess ----------


def _money_view(currency: str | None) -> dict[str, object]:
    formats = {"column_2": {"currency_symbol": currency}} if currency is not None else {}
    return {
        "metadata": [
            {"internal_name": "column_1", "display_name": "store", "type": "TEXT"},
            {"internal_name": "column_2", "display_name": "revenue", "type": "NUMERIC"},
        ],
        "display_properties": {"FORMAT_INFO": formats},
    }


def test_aggregate_with_no_currency_on_the_column_says_plain_numbers(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    fake_service.responses[_DATAVIEW_GET] = _money_view(None)
    fake_service.responses[_DATA_AGGREGATE] = {"data": [{"agg_0": 301984.11}]}
    doc = _doc(tmp_path, {"aggregations": [{"column": "revenue", "function": "SUM"}]})

    data = view_cmd.view_data_aggregate(
        _inv("view.data.aggregate", project=180, extra_args=["7", "9"], input_file=doc)
    )[0]

    assert data["currency"] == {"SUM_revenue": None}
    assert "plain numbers" in data["currency_note"]
    assert [symbol for symbol, _ in _without_meta(fake_service.call_log)] == [
        _DATAVIEW_GET,
        _DATA_AGGREGATE,
    ]


def test_aggregate_names_the_currency_its_column_sets(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    fake_service.responses[_DATAVIEW_GET] = _money_view("₹")
    fake_service.responses[_DATA_AGGREGATE] = {"data": [{"agg_0": 34895.31}]}
    doc = _doc(tmp_path, {"metric": {"column": "revenue", "function": "SUM", "as_name": "Revenue"}})

    data = view_cmd.view_data_aggregate(
        _inv("view.data.aggregate", project=180, extra_args=["7", "9"], input_file=doc)
    )[0]

    assert data["currency"] == {"Revenue": "₹"}
    assert "currency_note" not in data


def test_a_count_carries_no_currency(fake_service: FakeMammothService, tmp_path: Path) -> None:
    fake_service.responses[_DATAVIEW_GET] = _money_view("₹")
    fake_service.responses[_DATA_AGGREGATE] = {"data": [{"group_0": "Pune", "agg_0": 3}]}
    doc = _doc(
        tmp_path,
        {"group_by": ["store"], "aggregations": [{"column": "revenue", "function": "COUNT"}]},
    )

    data = view_cmd.view_data_aggregate(
        _inv("view.data.aggregate", project=180, extra_args=["7", "9"], input_file=doc)
    )[0]

    assert "currency" not in data


def test_explore_metric_says_plain_numbers_when_no_currency_is_set(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    fake_service.responses[_DATAVIEW_GET] = _money_view(None)
    fake_service.responses[_DATA_EXPLORE] = {
        "data": [{"group_0": "Pune", "agg_0": 2, "agg_1": 1756.0, "percentage": 100.0}]
    }
    doc = _doc(tmp_path, {"metric": {"column": "revenue", "function": "SUM"}})

    data = view_cmd.view_data_explore(
        _inv("view.data.explore", project=180, extra_args=["7", "store", "9"], input_file=doc)
    )[0]

    assert data["currency"] == {"SUM_revenue": None}
    assert "plain numbers" in data["currency_note"]


# -- paging: 0-based offset, no gaps or overlaps across pages ------------------------


def test_export_list_pages_without_gaps_or_overlaps(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    rows = [{"id": i} for i in range(8)]

    def respond(log: list[Any]) -> dict[str, Any]:
        kw = log[-1][1]
        # The route echoes the NEXT offset and leaves next empty.
        return {
            "exports": rows[kw["offset"] : kw["offset"] + kw["limit"]],
            "offset": 99,
            "next": "",
        }

    fake_service.responses[_EXPORT_LIST] = respond
    seen: list[Any] = []
    offset: int | None = 0
    while offset is not None:
        doc = _doc(tmp_path, {"offset": offset, "limit": 3})
        data, _ = view_cmd.view_export_list(
            _inv("view.export.list", extra_args=["7"], input_file=doc)
        )
        seen += data["exports"]
        assert data["paging"]["offset"] == offset
        offset = data["paging"]["next_offset"]
    assert seen == rows


def test_export_list_last_page_has_null_next_and_previous_is_exact(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    fake_service.responses[_EXPORT_LIST] = {"exports": [{"id": 1}], "offset": 99, "next": ""}
    doc = _doc(tmp_path, {"offset": 4, "limit": 3})
    data, _ = view_cmd.view_export_list(_inv("view.export.list", extra_args=["7"], input_file=doc))
    assert data["paging"]["next_command"] is None
    assert data["paging"]["previous_offset"] == 1
    assert '"offset": 1' in data["paging"]["previous_command"]
    assert "offset" not in {k for k in data if k != "paging"}


def test_export_list_refuses_a_negative_offset(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    doc = _doc(tmp_path, {"offset": -1})
    with pytest.raises(CliError) as excinfo:
        view_cmd.view_export_list(_inv("view.export.list", extra_args=["7"], input_file=doc))
    assert excinfo.value.code == "invalid_argument"


def test_data_get_offset_is_zero_based_and_pages_chain_exactly(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    rows = [{"column_1": i} for i in range(7)]
    fake_service.responses[_DATAVIEW_GET] = {
        "row_count": 7,
        "metadata": [{"internal_name": "column_1", "display_name": "n", "type": "NUMERIC"}],
    }
    seen: list[Any] = []
    offset: int | None = 0
    while offset is not None:

        def respond(log: list[Any]) -> dict[str, Any]:
            kw = log[-1][1]
            return {"data": rows[kw["offset"] - 1 : kw["offset"] - 1 + kw["limit"]]}

        fake_service.responses[_DATA_QUERY] = respond
        doc = _doc(tmp_path, {"offset": offset, "limit": 3})
        data, _ = view_cmd.view_data_get(
            _inv("view.data.get", project=180, extra_args=["7", "9"], input_file=doc)
        )
        seen += [r["n"] for r in data["data"]]
        offset = data["paging"]["next_offset"]
    assert seen == list(range(7))
    assert data["paging"]["previous_offset"] == 3


def test_export_csv_refuses_an_existing_file_and_names_overwrite(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    existing = tmp_path / "out.csv"
    existing.write_text("keep me", encoding="utf-8")
    doc = _doc(tmp_path, {"output_path": str(existing), "dataset_id": 9})
    with pytest.raises(CliError) as excinfo:
        view_cmd.view_export_csv(_inv("view.export.csv", extra_args=["7"], input_file=doc))
    assert excinfo.value.code == "file_exists"
    assert excinfo.value.recovery_commands[0].endswith("--overwrite")
    assert fake_service.call_log == []
    assert existing.read_text(encoding="utf-8") == "keep me"


def test_export_csv_replaces_an_existing_file_with_overwrite(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    existing = tmp_path / "out.csv"
    existing.write_text("old", encoding="utf-8")
    doc = _doc(tmp_path, {"output_path": str(existing), "dataset_id": 9})
    view_cmd.view_export_csv(
        _inv("view.export.csv", extra_args=["7"], input_file=doc, overwrite=True)
    )
    assert _without_meta(fake_service.call_log)[0][0] == _EXPORT_CSV


def test_data_get_reads_the_dataview_once_and_the_two_metadata_reads_together(
    fake_service: FakeMammothService, monkeypatch: pytest.MonkeyPatch
) -> None:
    """One dataview GET serves the envelope and the relabelling; it runs with the dataset GET."""
    batches: list[list[str]] = []
    real = fake_service.call_many

    def spy(calls: Any) -> list[Any]:
        batches.append([symbol for symbol, _kwargs in calls])
        return real(calls)

    monkeypatch.setattr(fake_service, "call_many", spy)
    fake_service.responses[_DATAVIEW_GET] = {
        "name": "V",
        "row_count": 1,
        "metadata": [{"internal_name": "column_1", "display_name": "store", "type": "TEXT"}],
    }
    fake_service.responses[_DATA_GET] = {"data": [{"column_1": "A"}]}
    data, meta = view_cmd.view_data_get(_inv("view.data.get", project=180, extra_args=["7", "9"]))
    assert fake_service.calls.count(_DATAVIEW_GET) == 1
    assert batches == [[_DATAVIEW_GET, _DATASET_GET]]
    assert data["data"] == [{"store": "A"}]
    assert meta["view"] == {
        "id": 7,
        "name": "V",
        "row_count": 1,
        "updated_at": None,
        "data_updated_at": None,
    }


@pytest.mark.parametrize("command", ["get", "aggregate", "profile"])
def test_data_reads_say_when_the_dataset_and_view_were_updated(
    fake_service: FakeMammothService, tmp_path: Path, command: str
) -> None:
    """``meta`` carries the server's timestamps in UTC, with or without an offset (#573)."""
    fake_service.responses[_DATAVIEW_GET] = {
        "name": "V",
        "row_count": 1,
        "metadata": [{"internal_name": "column_1", "display_name": "store", "type": "TEXT"}],
        "updated_at": "2026-12-20T10:00:00.250000",
        "data_updated_at": "2026-12-21T10:00:00Z",
    }
    fake_service.responses[_DATASET_GET] = {
        "dataset": {"id": 9, "name": "D", "updated_at": "2026-12-22T15:30:00+05:30"}
    }
    payload: dict[str, object] = {}
    if command == "aggregate":
        payload["aggregations"] = [{"function": "COUNT"}]
    handler = {
        "get": view_cmd.view_data_get,
        "aggregate": view_cmd.view_data_aggregate,
        "profile": view_data_profile,
    }[command]
    _, meta = handler(
        _inv(
            f"view.data.{command}",
            project=180,
            extra_args=["7", "9"],
            input_file=_doc(tmp_path, payload),
        )
    )
    assert meta["dataset"]["updated_at"] == "2026-12-22T10:00:00Z"
    assert meta["view"]["updated_at"] == "2026-12-20T10:00:00.250000Z"
    assert meta["view"]["data_updated_at"] == "2026-12-21T10:00:00Z"
    asked = [c[1] for c in fake_service.call_log if c[0] == _DATASET_GET]
    # Literal, not the constants: a timestamp dropped from either must fail here.
    assert [c["fields"] for c in asked] == ["id,name,stats,updated_at"]
    view_fields = [c[1].get("fields") for c in fake_service.call_log if c[0] == _DATAVIEW_GET]
    if command == "get":
        assert view_fields == [None]
    else:
        assert "id,name,row_count,updated_at,data_updated_at" in view_fields


def test_view_list_without_dataset_id_reads_datasets_in_waves(
    fake_service: FakeMammothService, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A project-wide listing reads the views of several datasets at once, not one
    dataset after another; the order of the result is unchanged."""
    ids = list(range(1, 8))
    fake_service.responses[_DATASETS_LIST_ALL] = {"datasets": [{"id": i} for i in ids]}
    fake_service.responses[_VIEW_LIST] = {"dataviews": [{"id": 1}]}
    batches: list[list[int]] = []
    real_call_many = fake_service.call_many

    def recording_call_many(calls: Any) -> list[Any]:
        batches.append([kwargs["dataset_id"] for _symbol, kwargs in calls])
        return real_call_many(calls)

    monkeypatch.setattr(fake_service, "call_many", recording_call_many)
    doc = _doc(tmp_path, {"full": True})
    data, _ = view_cmd.view_list(_inv("view.list", project=180, input_file=doc))
    assert batches == [[1, 2, 3, 4, 5], [6, 7]]
    assert [v["dataset_id"] for v in data["dataviews"]] == ids
    assert data["datasets_visited"] == 7


def test_view_list_without_dataset_id_raises_a_read_error_in_order(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    """A dataset whose views cannot be read fails the walk, as a one-by-one read did."""
    fake_service.responses[_DATASETS_LIST_ALL] = {"datasets": [{"id": 9}, {"id": 10}]}
    fake_service.responses[_VIEW_LIST] = CliError(code="resource_not_found", message="gone")
    doc = _doc(tmp_path, {"full": True})
    with pytest.raises(CliError) as excinfo:
        view_cmd.view_list(_inv("view.list", project=180, input_file=doc))
    assert excinfo.value.code == "resource_not_found"


# ── view.data.aggregate MEDIAN ──────────────────────────────────────────────

_TICKETS = {
    "metadata": [
        {"internal_name": "column_1", "display_name": "Priority", "type": "TEXT"},
        {"internal_name": "column_2", "display_name": "Reply minutes", "type": "NUMERIC"},
    ]
}
#: One COUNT per (Priority, Reply minutes) value, as the backend groups them;
#: a blank reply time is a None group.
_REPLY_COUNTS = {
    "data": [
        {"group_0": "Urgent", "group_1": 10, "agg_0": 1},
        {"group_0": "Urgent", "group_1": 23, "agg_0": 1},
        {"group_0": "Urgent", "group_1": 40, "agg_0": 1},
        {"group_0": "Urgent", "group_1": None, "agg_0": 2},
        {"group_0": "High", "group_1": 100, "agg_0": 1},
        {"group_0": "High", "group_1": 161, "agg_0": 1},
        {"group_0": "High", "group_1": None, "agg_0": 1},
        {"group_0": "Normal", "group_1": None, "agg_0": 3},
    ]
}


def _median_read(
    fake_service: FakeMammothService, tmp_path: Path, payload: dict[str, object]
) -> Any:
    fake_service.responses[_DATAVIEW_GET] = _TICKETS
    fake_service.responses[_DATA_AGGREGATE] = _REPLY_COUNTS
    doc = _doc(tmp_path, payload)
    return view_cmd.view_data_aggregate(
        _inv("view.data.aggregate", project=180, extra_args=["7", "9"], input_file=doc)
    )[0]


def test_data_aggregate_median_per_group_leaves_blank_values_out(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    """Counting the 2 blank Urgent rows would put the middle at 40, not 23."""
    data = _median_read(
        fake_service,
        tmp_path,
        {
            "group_by": ["Priority"],
            "aggregations": [{"column": "Reply minutes", "function": "MEDIAN", "as_name": "Med"}],
        },
    )
    assert data["data"] == [
        {"Priority": "Urgent", "Med": 23},
        {"Priority": "High", "Med": 130.5},
        {"Priority": "Normal", "Med": None},
    ]
    assert "Med: 6" in data["median_note"]
    (call,) = [c[1] for c in _without_meta(fake_service.call_log) if c[0] == _DATA_AGGREGATE]
    assert call["aggregations"] == [{"function": "COUNT", "as_name": "n"}]
    assert call["group_by"] == ["column_1", "column_2"]


def test_data_aggregate_median_metric_covers_the_whole_view(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    fake_service.responses[_DATAVIEW_GET] = _TICKETS
    fake_service.responses[_DATA_AGGREGATE] = {
        "data": [
            {"group_0": 161, "agg_0": 1},
            {"group_0": None, "agg_0": 6},
            {"group_0": 10, "agg_0": 2},
            {"group_0": 40, "agg_0": 1},
        ]
    }
    doc = _doc(tmp_path, {"metric": {"column": "Reply minutes", "function": "median"}})
    data = view_cmd.view_data_aggregate(
        _inv("view.data.aggregate", project=180, extra_args=["7", "9"], input_file=doc)
    )[0]
    # 10, 10, 40, 161: the middle two average to 25; the 6 blank rows are left out.
    assert data["data"] == [{"MEDIAN_Reply minutes": 25}]
    (call,) = [c[1] for c in _without_meta(fake_service.call_log) if c[0] == _DATA_AGGREGATE]
    assert call["group_by"] == ["column_2"]


def test_data_aggregate_median_ranks_groups_locally(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    data = _median_read(
        fake_service,
        tmp_path,
        {
            "group_by": ["Priority"],
            "aggregations": [{"column": "Reply minutes", "function": "MEDIAN", "as_name": "Med"}],
            "order_by": ["Med desc"],
            "top": 1,
        },
    )
    assert data["data"] == [{"Priority": "High", "Med": 130.5}]


@pytest.mark.parametrize(
    "aggregations",
    [
        [
            {"column": "Reply minutes", "function": "MEDIAN"},
            {"column": "Reply minutes", "function": "AVG"},
        ],
        [{"column": "Priority", "function": "MEDIAN"}],
    ],
    ids=["mixed-with-avg", "text-column"],
)
def test_data_aggregate_median_it_cannot_answer_exactly_is_refused_before_any_query(
    fake_service: FakeMammothService, tmp_path: Path, aggregations: list[dict[str, str]]
) -> None:
    with pytest.raises(CliError) as excinfo:
        _median_read(fake_service, tmp_path, {"aggregations": aggregations})
    assert excinfo.value.code == "invalid_arguments"
    assert "MEDIAN" in excinfo.value.message
    assert _DATA_AGGREGATE not in [name for name, _ in _without_meta(fake_service.call_log)]


def test_data_aggregate_median_grouped_by_a_date_part_is_refused_before_any_query(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    """A 'part' on a real DATE column is bucketed in the CLI too, so MEDIAN refuses it."""
    fake_service.responses[_DATAVIEW_GET] = {
        "metadata": [
            *_TICKETS["metadata"],
            {"internal_name": "column_3", "display_name": "Opened", "type": "DATE"},
        ]
    }
    doc = _doc(
        tmp_path,
        {
            "group_by": [{"column": "Opened", "part": "weekday"}],
            "aggregations": [{"column": "Reply minutes", "function": "MEDIAN"}],
        },
    )
    with pytest.raises(CliError) as excinfo:
        view_cmd.view_data_aggregate(
            _inv("view.data.aggregate", project=180, extra_args=["7", "9"], input_file=doc)
        )
    assert excinfo.value.code == "invalid_arguments"
    assert "date 'part'" in excinfo.value.message
    assert _DATA_AGGREGATE not in [name for name, _ in _without_meta(fake_service.call_log)]


def _metric_call(fake_service: FakeMammothService, tmp_path: Path, function: str) -> Any:
    fake_service.responses[_DATAVIEW_GET] = {
        "metadata": [{"internal_name": "column_2", "display_name": "Spend", "type": "TEXT"}]
    }
    doc = _doc(tmp_path, {"metric": {"column": "Spend", "function": function}})
    view_cmd.view_data_aggregate(
        _inv("view.data.aggregate", project=180, extra_args=["7", "9"], input_file=doc)
    )
    return _without_meta(fake_service.call_log)[-1][1]["metric"]


@pytest.mark.parametrize("spelling", ["COUNT_DISTINCT", "count_distinct", "Distinct_Count"])
def test_data_aggregate_count_distinct_is_an_alias_of_distinct_count(
    fake_service: FakeMammothService, tmp_path: Path, spelling: str
) -> None:
    metric = _metric_call(fake_service, tmp_path, spelling)
    assert metric["function"] == "DISTINCT_COUNT"
    assert metric["as_name"] == "DISTINCT_COUNT_Spend"


def test_data_aggregate_refuses_an_unknown_function_before_any_call(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    with pytest.raises(CliError) as excinfo:
        _metric_call(fake_service, tmp_path, "MODE")
    assert excinfo.value.code == "invalid_arguments"
    assert "'MODE'" in excinfo.value.message
    assert "SUM, COUNT, AVG, MIN, MAX, STDDEV, DISTINCT_COUNT, MEDIAN" in (excinfo.value.hint or "")
    assert not [c for c in fake_service.call_log if c[0] == _DATA_AGGREGATE]


def test_task_add_returns_the_internal_names_the_server_gave_its_new_columns(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    """F-1209: a lookup inserted with SEQUENCE_NUMBER named its column column_rsitekey01;
    the server replaced it (column_j1t2efxcxg), so the next step's add failed 'Column(s)
    not found' and the real name was only readable from a later step. task add now reads
    the stored task back and names the server's internal names."""
    fake_service.responses[_TASK_ADD] = {"status": "done"}
    fake_service.responses[_TASK_LIST] = {
        "tasks": [
            {
                "id": 41,
                "sequence": 1,
                "created_at": datetime.now(UTC).isoformat(),
                "transform_status": "DONE",
                "params": {
                    "LOOKUP": {"AS": {"COLUMN": "Site key", "INTERNAL_NAME": "column_j1t2efxcxg"}},
                    "SEQUENCE_NUMBER": 1,
                },
            }
        ]
    }
    spec = {
        "LOOKUP": {"AS": {"COLUMN": "Site key", "INTERNAL_NAME": "column_rsitekey01"}},
        "SEQUENCE_NUMBER": 1,
    }
    doc = _doc(tmp_path, {"task_spec": spec, "dataset_id": 9})
    data, _meta = view_cmd.view_task_add(_inv("view.task.add", extra_args=["7"], input_file=doc))
    assert data["task_id"] == 41
    assert data["created_columns"] == [{"column": "Site key", "internal_name": "column_j1t2efxcxg"}]
    assert data["renamed_internal_names"] == {"column_rsitekey01": "column_j1t2efxcxg"}


def test_task_add_lists_a_splits_created_columns_in_task_order(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    """A caller maps created_columns back to a split's outputs by position, so they come
    back in the order the task lists them, not reversed."""
    outputs = [
        {"COLUMN": name, "INTERNAL_NAME": f"column_{name.lower()}", "TYPE": "TEXT"}
        for name in ("A", "B", "C")
    ]
    fake_service.responses[_TASK_ADD] = {"status": "done"}
    fake_service.responses[_TASK_LIST] = {
        "tasks": [
            {
                "id": 42,
                "sequence": 1,
                "created_at": datetime.now(UTC).isoformat(),
                "transform_status": "DONE",
                "params": {"SPLIT": {"SOURCE": "column_x", "AS": outputs}},
            }
        ]
    }
    doc = _doc(tmp_path, {"task_spec": {"SPLIT": {"SOURCE": "column_x"}}, "dataset_id": 9})
    data, _meta = view_cmd.view_task_add(_inv("view.task.add", extra_args=["7"], input_file=doc))
    assert [c["column"] for c in data["created_columns"]] == ["A", "B", "C"]


def test_task_add_says_so_when_the_added_task_cannot_be_identified(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    """No task in the list at or after the add: task_id and created_columns cannot be read,
    and a note says so rather than leaving them silently out."""
    fake_service.responses[_TASK_ADD] = {"status": "done"}
    fake_service.responses[_TASK_LIST] = {"tasks": []}
    doc = _doc(tmp_path, {"task_spec": {"kind": "filter"}, "dataset_id": 9})
    data, _meta = view_cmd.view_task_add(_inv("view.task.add", extra_args=["7"], input_file=doc))
    assert "task_id" not in data and "created_columns" not in data
    assert "could not be identified" in data["note"]
