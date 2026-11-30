"""DashboardsAPI view links: wire requests, plain refusals and the shareable address."""

from __future__ import annotations

import pytest

from mammoth.api.dashboards import view_link_share_url
from mammoth.client import MammothClient
from mammoth.exceptions import MammothAPIError, MammothValidationError

from ._loopback import RecordingServer
from ._loopback import client as client  # noqa: F401
from ._loopback import server as server  # noqa: F401


async def test_view_link_calls_hit_the_view_links_routes(
    server: RecordingServer, client: MammothClient  # noqa: F811
) -> None:
    await client.dashboards.view_link_get(12)
    await client.dashboards.view_link_create(12, title="Sales", columns=["Region"], project_id=3)
    await client.dashboards.view_link_settings_set(12, downloads=False, columns=["Region"])
    await client.dashboards.view_link_settings_set(12, all_columns=True)
    got, created, changed, widened = server.requests
    assert (got["method"], got["path"]) == ("GET", "/dashboards/v3/view-links/12")
    assert (created["method"], created["path"], created["query"]) == (
        "POST",
        "/dashboards/v3/view-links/12",
        {"project_id": "3"},
    )
    assert created["body"] == {"params": {"title": "Sales", "columns": ["Region"]}}
    assert (changed["method"], changed["path"]) == ("PUT", "/dashboards/v3/view-links/12/settings")
    assert changed["body"] == {
        "params": {"all_columns": False, "columns": ["Region"], "downloads": False}
    }
    assert widened["body"] == {"params": {"all_columns": True}}


async def test_settings_set_with_nothing_to_change_is_refused_before_any_request(
    server: RecordingServer, client: MammothClient  # noqa: F811
) -> None:
    with pytest.raises(MammothValidationError, match="at least one"):
        await client.dashboards.view_link_settings_set(12)
    assert server.requests == []


@pytest.mark.parametrize(
    ("body", "words"),
    [
        ({"error_code": "4DASH008", "message": "sample"}, "sample data"),
        ({"error_code": "4SUBS101", "details": "view_link_limit"}, "100 view links"),
        ({"error_code": "4SUBS105"}, "over its plan"),
    ],
)
async def test_known_refusals_get_a_plain_message(
    body: dict[str, str],
    words: str,
    server: RecordingServer,  # noqa: F811
    client: MammothClient,  # noqa: F811
) -> None:
    server.answers["POST /dashboards/v3/view-links/12"] = (400, body)
    with pytest.raises(MammothAPIError, match=words) as raised:
        await client.dashboards.view_link_create(12)
    assert raised.value.status_code == 400
    cause = raised.value.__cause__
    assert isinstance(cause, MammothAPIError)
    assert raised.value.details == cause.details  # the plain message keeps the server's details


async def test_an_unknown_refusal_passes_through(
    server: RecordingServer, client: MammothClient  # noqa: F811
) -> None:
    server.answers["POST /dashboards/v3/view-links/12"] = (403, {"error_code": "4AUTH001"})
    with pytest.raises(MammothAPIError) as raised:
        await client.dashboards.view_link_create(12)
    assert "sample data" not in str(raised.value)


@pytest.mark.parametrize(
    "base",
    ["https://app.mammoth.io/api/v2", "https://app.mammoth.io/api/v2/", "https://x.io/api/v3"],
)
def test_share_url_is_on_the_v2_root(base: str) -> None:
    host = base.split("/api")[0]
    assert view_link_share_url(base, "tok en") == f"{host}/api/v2/dashboards/url/tok%20en/share"
