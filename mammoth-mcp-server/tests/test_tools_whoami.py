"""`whoami`: who a connection acts as and what it may touch, as Mammoth says it."""

from .helpers import WORKSPACE, FakeApi, a_fake_api, as_caller, call_tool

PERSON = {"id": 41, "email": "ana@example.com", "first_name": "Ana", "last_name": "Rao"}


def _mammoth_says(api: FakeApi, **scope: object) -> None:
    api.answer("GET", "/workspaces/current", {"id": WORKSPACE, **scope})
    api.answer("GET", "/self", PERSON)
    api.answer(
        "GET", f"/workspaces/{WORKSPACE}/subscription_v1", {"current_plan_new": {"name": "Pro"}}
    )


def test_a_read_only_connection_pinned_to_projects_says_so_with_exactly_those_ids() -> None:
    with a_fake_api() as api, as_caller(project_ids=[3, 9]):
        _mammoth_says(api, read_only=True, projects=[3, 9], project=3, connection="Claude")
        answer = call_tool("whoami")

    assert answer["read_only"] is True
    assert answer["project_ids"] == [3, 9]
    assert answer["connection"] == "Claude"


def test_a_full_connection_says_it_is_not_read_only_and_not_limited_to_projects() -> None:
    with a_fake_api() as api, as_caller():
        _mammoth_says(api, read_only=False)
        answer = call_tool("whoami")

    assert answer["read_only"] is False
    assert answer["project_ids"] is None
    assert answer["person"] == PERSON
    assert answer["workspace_id"] == WORKSPACE


def test_the_plan_is_the_one_mammoth_names_for_the_workspace() -> None:
    with a_fake_api() as api, as_caller():
        _mammoth_says(api)
        answer = call_tool("whoami")

    assert answer["plan"] == "Pro"


def test_a_workspace_with_no_plan_answers_without_one_instead_of_failing() -> None:
    with a_fake_api() as api, as_caller():
        _mammoth_says(api)
        api.answers[("GET", f"/workspaces/{WORKSPACE}/subscription_v1")] = [
            (400, {"message": "no plan"})
        ]
        answer = call_tool("whoami")

    assert answer["plan"] is None
    assert answer["read_only"] is False


def test_the_plan_name_comes_from_the_subscription_route_not_the_chargebee_one() -> None:
    with a_fake_api() as api, as_caller():
        _mammoth_says(api)
        api.answer("GET", f"/workspaces/{WORKSPACE}/chargebee-plan", {"plan": "Old Chargebee"})
        answer = call_tool("whoami")

    assert answer["plan"] == "Pro"
    assert not api.sent("GET", f"/workspaces/{WORKSPACE}/chargebee-plan")
