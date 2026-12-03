"""``dashboard canvas save`` keeps the board's current tables, warns about the table cap, and
says when readers still see the last published layout (A462, A967, A1201)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from mammoth_cli.commands.dashboard import generated as dashboard_generated
from mammoth_cli.errors.envelope import CliError
from mammoth_cli.runtime.dryrun import DryRunStop
from mammoth_cli.runtime.invocation import Invocation
from mammoth_cli.services.canvas_save import table_count_warning
from mammoth_cli.services.testing import FakeMammothService
from mammoth_cli.testing import login_default_profile

_API = "mammoth.api.dashboards.DashboardsAPI."
_CANVAS_GET = _API + "canvas_get"
_CANVAS_SAVE = _API + "canvas_save"
_DASHBOARD_GET = _API + "get"


@pytest.fixture(autouse=True)
def _env_auth(isolated_cli_config: Path) -> None:
    login_default_profile()


def _save(tmp_path: Path, canvas: dict[str, Any], **overrides: Any) -> Any:
    path = tmp_path / "in.json"
    path.write_text(json.dumps({"body": {"params": {"canvas": canvas}}}), encoding="utf-8")
    invocation = Invocation(  # type: ignore[arg-type]
        command_id="dashboard.canvas.save",
        extra_args=["7"],
        input_file=str(path),
        yes=True,
        **overrides,
    )
    return dashboard_generated.generated_dashboard(invocation)[0]


def _sent_canvas(fake_service: FakeMammothService) -> dict[str, Any]:
    (call,) = [kwargs for name, kwargs in fake_service.call_log if name == _CANVAS_SAVE]
    return dict(call["body"]["params"]["canvas"])


def test_a_canvas_read_before_a_sync_is_saved_on_the_current_table(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    fake_service.responses[_CANVAS_GET] = {
        "canvas": {"dataset": {"dataview_id": 42, "table_item_id": 900}, "pages": []}
    }
    stale = {"dataset": {"dataview_id": 42, "table_item_id": 800}, "pages": []}
    data = _save(tmp_path, stale)
    assert _sent_canvas(fake_service)["dataset"] == {"dataview_id": 42, "table_item_id": 900}
    (note,) = [w for w in data["warnings"] if w["issue"] == "table_refreshed"]
    assert note["changed"] == [{"dataview_id": 42, "from": 800, "to": 900}]


def test_a_page_on_its_own_table_is_refreshed_and_a_new_view_is_left_alone(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    fake_service.responses[_CANVAS_GET] = {
        "canvas": {
            "dataset": {"dataview_id": 42, "table_item_id": 900},
            "pages": [{"id": "p2", "dataset": {"dataview_id": 43, "table_item_id": 901}}],
        }
    }
    canvas = {
        "dataset": {"dataview_id": 44, "table_item_id": 700},
        "pages": [{"id": "p2", "dataset": {"dataview_id": 43, "table_item_id": 801}}],
    }
    _save(tmp_path, canvas)
    sent = _sent_canvas(fake_service)
    # A re-point onto view 44 is the caller's choice; page p2's view is synced.
    assert sent["dataset"] == {"dataview_id": 44, "table_item_id": 700}
    assert sent["pages"][0]["dataset"] == {"dataview_id": 43, "table_item_id": 901}


def test_a_page_on_a_view_the_board_does_not_read_names_pages_add(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    # A1045: the CLI cannot make the table_item_id such a page needs.
    fake_service.responses[_CANVAS_GET] = {
        "canvas": {"dataset": {"dataview_id": 42, "table_item_id": 900}, "pages": []}
    }
    canvas = {
        "dataset": {"dataview_id": 42, "table_item_id": 900},
        "pages": [{"id": "p2", "dataset": {"dataview_id": 77}}],
    }
    with pytest.raises(DryRunStop) as stop:
        _save(tmp_path, canvas, dry_run=True)
    (warning,) = stop.value.record["warnings"]
    assert warning["issue"] == "table_not_pinned"
    assert warning["views"] == [77]
    assert "dashboard pages add 7" in warning["detail"]


def test_more_than_five_tables_is_warned_on_the_dry_run(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    pages = [{"id": f"p{i}", "dataset": {"dataview_id": i, "table_item_id": i}} for i in range(6)]
    canvas = {"dataset": {"dataview_id": 0, "table_item_id": 0}, "pages": pages}
    with pytest.raises(DryRunStop) as stop:
        _save(tmp_path, canvas, dry_run=True)
    (warning,) = stop.value.record["warnings"]
    assert warning["issue"] == "too_many_tables"
    assert "reads 6 tables" in warning["detail"]


def test_five_tables_is_not_warned() -> None:
    pages = [{"dataset": {"dataview_id": i}} for i in range(5)]
    canvas = {"dataset": {"dataview_id": 0}, "pages": pages}
    assert table_count_warning({"body": {"params": {"canvas": canvas}}}) is None


def test_a_published_board_says_readers_see_the_last_published_layout(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    fake_service.responses[_DASHBOARD_GET] = {
        "was_published": True,
        "auto_publish": True,
        "is_publish_presentation_pending": True,
    }
    data = _save(tmp_path, {"pages": []})
    (warning,) = [w for w in data["warnings"] if w["issue"] == "layout_not_published"]
    assert warning["detail"].startswith("Readers still see the last published layout")
    assert "dashboard action 7" in warning["command"]
    assert "publish-presentation" in warning["command"]


def test_a_board_never_published_gets_no_publish_warning(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    fake_service.responses[_DASHBOARD_GET] = {
        "was_published": False,
        "is_publish_presentation_pending": True,
    }
    data = _save(tmp_path, {"pages": []})
    assert not [w for w in data.get("warnings") or [] if w["issue"] == "layout_not_published"]


def test_an_old_polarity_value_is_refused_with_the_allowed_ones(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    canvas = {"pages": [{"id": "p1", "focus": {"kpis": [{"field": "Cost", "polarity": "down"}]}}]}
    with pytest.raises(CliError) as excinfo:
        _save(tmp_path, canvas)
    assert excinfo.value.details["allowed"] == ["normal", "inverse"]
    assert excinfo.value.details["invalid"] == ["canvas.pages.0.focus.kpis.0.polarity='down'"]
    assert not [name for name, _ in fake_service.call_log if name == _CANVAS_SAVE]


_PUBLISHED_CANVAS = _API + "published_canvas"
_PUBLISHED_DATA = _API + "published_data"


def _published_data(tmp_path: Path, ids: list[str]) -> Any:
    path = tmp_path / "data.json"
    path.write_text(json.dumps({"body": {"params": {"descriptor_ids": ids}}}), encoding="utf-8")
    invocation = Invocation(  # type: ignore[arg-type]
        command_id="dashboard.published.data", extra_args=["abc"], input_file=str(path), yes=True
    )
    return dashboard_generated.generated_dashboard(invocation)[0]


def _published(fake_service: FakeMammothService) -> None:
    fake_service.responses[_PUBLISHED_CANVAS] = {
        "meta": {
            "figures": {
                "p1:kpi:total_sales": {"descriptors": {"value": "d-1", "previous": "d-2"}},
                "p1:tile:by_region": {"descriptors": {"rows": "d-3"}},
            }
        }
    }


def test_published_data_takes_a_figure_key(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    _published(fake_service)
    data = _published_data(tmp_path, ["total_sales", "d-3"])
    (call,) = [kwargs for name, kwargs in fake_service.call_log if name == _PUBLISHED_DATA]
    assert call["body"]["params"]["descriptor_ids"] == ["d-1", "d-2", "d-3"]
    assert data["figure_keys"] == {"total_sales": ["d-1", "d-2"]}


def test_published_data_names_the_ids_for_an_unknown_one(
    fake_service: FakeMammothService, tmp_path: Path
) -> None:
    _published(fake_service)
    with pytest.raises(CliError) as excinfo:
        _published_data(tmp_path, ["revenue"])
    assert excinfo.value.details["unknown"] == ["revenue"]
    assert excinfo.value.details["figures"]["p1:tile:by_region"] == ["d-3"]
    assert not [name for name, _ in fake_service.call_log if name == _PUBLISHED_DATA]
