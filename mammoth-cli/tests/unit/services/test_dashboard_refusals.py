"""Refused-card warnings are one per real miss and say what to do (bug bash 2026-10-15)."""

from __future__ import annotations

import pytest

from mammoth_cli.commands.dashboard.generated import _reflect_not_applied, _with_active_page
from mammoth_cli.errors.envelope import CliError
from mammoth_cli.runtime.verify import with_verify
from mammoth_cli.services.dashboard_pages import (
    CANVAS_GET,
    append_figure,
    generate_substitutions,
    refused_asks,
    refused_notes,
    resolve_page_ref,
)
from mammoth_cli.services.testing import FakeMammothService

_MESSAGE = (
    "Cards: Total Events and Total Pageviews.\n"
    "Couldn't do: SUM_events isn't a measure in this data; "
    "Daily Users - line; Daily Users - line.\n\n"
    "On the board: page 1 - KPI cards (Total Pageviews, Sum Users)"
)


def test_refused_notes_stop_at_the_end_of_the_couldnt_do_paragraph() -> None:
    assert refused_notes(_MESSAGE) == [
        "SUM_events isn't a measure in this data",
        "Daily Users - line",
        "Daily Users - line",
    ]


def test_each_miss_is_warned_once_and_names_the_fallback() -> None:
    warnings = generate_substitutions(None, {}, _MESSAGE)
    details = [w["detail"] for w in warnings]
    assert len(details) == 2
    assert not any("On the board" in d for d in details)
    measure = next(d for d in details if "SUM_events" in d)
    assert "dashboard figure add" in measure and '"measure": "SUM_events"' in measure


def test_changed_false_is_not_applied_and_does_not_echo_the_models_claim() -> None:
    data = {"changed": False, "bake_ok": False, "message": "I added a **Total Events** card."}
    out = _reflect_not_applied("dashboard.chat.edit", data, 744)
    assert out["message"].startswith("NOT APPLIED")
    assert out["model_message"] == "I added a **Total Events** card."
    assert "dashboard figure add 744" in " ".join(out["next_steps"])


def test_a_changed_edit_is_left_alone() -> None:
    data = {"changed": True, "message": "I added a card."}
    assert _reflect_not_applied("dashboard.chat.edit", data, 744) == data


def test_an_ask_that_did_not_land_is_a_warning() -> None:
    """Feedback 4 and 12 (2026-11-24): a refused ask must not read as a finished edit."""
    asks = [
        {"ask": "add a KPI", "status": "applied"},
        {"ask": "make it nicer", "status": "not checked"},
        {"ask": "show every bar", "status": "not done — the reply says it couldn't be"},
        {"ask": "split by key", "status": "held back"},
    ]
    assert [warning["detail"] for warning in refused_asks(asks)] == [
        "show every bar: not done — the reply says it couldn't be",
        "split by key: held back",
    ]
    assert refused_asks(None) == []


def test_an_edit_that_was_not_applied_names_the_route_of_a_second_view() -> None:
    data = {"changed": False, "bake_ok": False, "message": "Done."}
    out = _reflect_not_applied("dashboard.chat.edit", data, 744)
    assert "dashboard pages add 744" in " ".join(out["next_steps"])


def test_a_figure_of_another_source_names_the_pages_route() -> None:
    fake_service = FakeMammothService()
    symbol = "mammoth.api.dashboards.DashboardsAPI.append_figure"
    fake_service.responses[symbol] = CliError(
        code="conflict", message="no", details={"backend_code": "4DASH023"}
    )
    with pytest.raises(CliError) as excinfo:
        append_figure(fake_service, symbol, {"dashboard_id": 3, "dataview_id": 7})
    assert "dashboard pages add 3" in (excinfo.value.hint or "")
    assert '"dataview_id": 7' in (excinfo.value.hint or "")


def test_another_refusal_of_a_figure_keeps_its_own_hint() -> None:
    fake_service = FakeMammothService()
    symbol = "mammoth.api.dashboards.DashboardsAPI.append_figure"
    fake_service.responses[symbol] = CliError(code="conflict", message="no", hint="own")
    with pytest.raises(CliError) as excinfo:
        append_figure(fake_service, symbol, {"dashboard_id": 3, "dataview_id": 7})
    assert excinfo.value.hint == "own"


def test_a_join_ask_is_a_refusal_with_a_code_and_the_cli_route() -> None:
    """mammothsdk#480: the reply is true advice, not an unreliable claim."""
    data = {
        "changed": False,
        "bake_ok": False,
        "message": "Joining tables happens in the data editor.",
        "action": "join_tables",
        "action_args": {"table": "regions", "dataview_id": 9},
    }
    with pytest.raises(CliError) as excinfo:
        _reflect_not_applied("dashboard.chat.edit", data, 1096)
    error = excinfo.value
    assert error.code == "dashboard_chat_join_refused"
    assert error.exit_status == 2
    assert "Joining tables happens in the data editor." in error.message
    assert error.recovery_commands[0].startswith("mammoth view transform join")
    assert error.details["changed"] is False
    assert "dashboard canvas get 1096" in " ".join(error.details["next_steps"])


def test_a_data_source_ask_names_swap_data() -> None:
    data = {"changed": False, "message": "Use the swap.", "action": "swap_data"}
    with pytest.raises(CliError) as excinfo:
        _reflect_not_applied("dashboard.chat.edit", data, 5)
    assert excinfo.value.code == "dashboard_chat_swap_data_refused"
    assert excinfo.value.recovery_commands[0].startswith("mammoth dashboard swap-data 5")


def test_a_question_turn_is_an_answer_not_a_failed_bake() -> None:
    data = {
        "changed": False,
        "bake_ok": False,
        "message": "Bars are capped at 10.",
        "options": ["Show all bars", "Keep the top 10"],
    }
    out = _reflect_not_applied("dashboard.chat.edit", data, 1096)
    assert out["message"] == "Bars are capped at 10."
    assert out["reply_kind"] == "question"
    assert out["status"] == "no_change"
    assert "bake_ok" not in out
    assert out["options"] == ["Show all bars", "Keep the top 10"]
    assert "bake" not in out["note"]


def test_not_applied_shows_the_couldnt_do_note_and_never_claims_a_bake_failure() -> None:
    data = {"changed": False, "bake_ok": False, "message": "ok", "could_not_do": ["no such column"]}
    out = _reflect_not_applied("dashboard.chat.edit", data, 7)
    assert out["message"].startswith("NOT APPLIED: the dashboard was not changed (no such column)")
    assert "bake" not in out["message"]


def test_the_couldnt_do_field_makes_a_landed_edit_partial_with_the_note() -> None:
    verify_data = {"changed": True, "partial": True, "substitution_check": {"notes": ["a", "b"]}}
    assert with_verify(verify_data)["verify"]["reason"] == (
        "part of the request was swapped or dropped: a (and 1 more in warnings)"
    )
    assert with_verify(verify_data)["verify"]["outcome"] == "partial"


_CANVAS = {
    "canvas": {"pages": [{"id": "p2", "title": "Store vs Usual"}, {"id": "p3", "title": "X"}]}
}


def test_a_page_is_found_by_id_or_by_title() -> None:
    assert resolve_page_ref(_CANVAS, "p2", 1) == "p2"
    assert resolve_page_ref(_CANVAS, "p1", 1) == "p1"
    assert resolve_page_ref(_CANVAS, "store vs usual", 1) == "p2"


def test_an_unknown_page_lists_the_pages() -> None:
    with pytest.raises(CliError) as excinfo:
        resolve_page_ref(_CANVAS, "Nope", 1)
    assert excinfo.value.code == "invalid_argument"
    assert [page["id"] for page in excinfo.value.details["pages"]] == ["p1", "p2", "p3"]


def test_a_chat_edit_page_becomes_the_active_page_id() -> None:
    fake_service = FakeMammothService()
    fake_service.responses[CANVAS_GET] = _CANVAS
    kwargs = {"dashboard_id": 3, "page": "Store vs Usual", "body": {"params": {"prompt": "x"}}}
    out = _with_active_page(fake_service, 3, kwargs)
    assert out == {"dashboard_id": 3, "body": {"params": {"prompt": "x", "active_page_id": "p2"}}}


def test_a_chat_edit_without_a_page_is_left_alone_and_reads_no_canvas() -> None:
    fake_service = FakeMammothService()
    kwargs = {"dashboard_id": 3, "body": {"params": {"prompt": "x"}}}
    assert _with_active_page(fake_service, 3, kwargs) == kwargs


def test_a_raw_active_page_id_the_canvas_does_not_list_goes_to_the_server() -> None:
    # The server knows every page id and refuses one that resolves to no page itself.
    fake_service = FakeMammothService()
    fake_service.responses[CANVAS_GET] = _CANVAS
    kwargs = {"dashboard_id": 3, "body": {"params": {"prompt": "x", "active_page_id": "p9"}}}
    assert _with_active_page(fake_service, 3, kwargs) == kwargs


def test_a_page_named_with_page_that_matches_none_is_refused() -> None:
    fake_service = FakeMammothService()
    fake_service.responses[CANVAS_GET] = _CANVAS
    kwargs = {"dashboard_id": 3, "page": "Nope", "body": {"params": {"prompt": "x"}}}
    with pytest.raises(CliError):
        _with_active_page(fake_service, 3, kwargs)
