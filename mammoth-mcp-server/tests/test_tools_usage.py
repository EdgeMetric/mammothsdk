"""`usage_get`: the month's results meter, as Mammoth's subscription route reports it."""

from .helpers import WORKSPACE, a_fake_api, as_caller, call_tool

SUBSCRIPTION = f"/workspaces/{WORKSPACE}/subscription_v1"
# What `results_usage()` returns for a Free workspace that has used 400 of its 1,000 results.
METER = {
    "results_this_month": 400,
    "results_allowance": 1000,
    "pause_point": 1000,
    "stop_at_limit": False,
    "paused": False,
    "pause_reason": None,
    "on_new_terms": True,
    "legacy": False,
    "pricing_launched": True,
}


def test_the_meter_the_server_reports_is_what_the_tool_answers() -> None:
    with a_fake_api() as api, as_caller():
        api.answer("GET", SUBSCRIPTION, {"id": "sub_1", "results_info": METER})
        answer = call_tool("usage_get")

    for field in ("results_this_month", "results_allowance", "pause_point", "stop_at_limit"):
        assert answer[field] == METER[field], field
    assert answer["available"] is True


def test_a_paused_workspace_says_why_it_is_paused() -> None:
    paused = {**METER, "results_this_month": 1000, "paused": True, "pause_reason": "All used."}
    with a_fake_api() as api, as_caller():
        api.answer("GET", SUBSCRIPTION, {"results_info": paused})
        answer = call_tool("usage_get")

    assert answer["paused"] is True
    assert answer["pause_reason"] == "All used."


def test_a_server_with_no_results_meter_says_it_is_not_available_yet() -> None:
    with a_fake_api() as api, as_caller():
        api.answer("GET", SUBSCRIPTION, {"id": "sub_1"})
        absent = call_tool("usage_get")
        api.answers[("GET", SUBSCRIPTION)] = [
            (200, {"results_info": {"on_new_terms": False, "legacy": False}})
        ]
        legacy = call_tool("usage_get")

    for answer in (absent, legacy):
        assert answer["available"] is False
        assert "not available on this server yet" in answer["note"]
        assert "results_this_month" not in answer
