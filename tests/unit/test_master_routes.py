"""The SDK methods for the server-master routes send the route, query and body the server takes.

Dashboard drill, rows, describe-a-chart and workspace chart types; automation watched
folders, file routing and run history; connector drafts. Each call goes through a
loopback server, so the request on the wire is what is checked.
"""

from __future__ import annotations

import base64
from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Any

import pytest

from mammoth.api import connector_drafts
from mammoth.client import MammothClient
from mammoth.exceptions import MammothAPIError, MammothValidationError

from ._loopback import RecordingServer
from ._loopback import client as client  # noqa: F401
from ._loopback import server as server  # noqa: F401

PROJECT = "/workspaces/1/projects/25654"
DRAFTS = f"{PROJECT}/connector-drafts"
AUTOMATIONS = f"{PROJECT}/automations"
DRILL = {"params": {"figure": "p1:add:t-1", "path": [{"key": "West"}]}}
ROWS = {"params": {"figure": "p1:add:t-1", "key": "West"}}
RECIPE = {"params": {"describe": "Revenue by region as bars"}}
CHART_TYPE = {"params": {"name": "Bullet", "recipe": {"mark": "bar"}, "needs": []}}

Call = Callable[[MammothClient], Awaitable[Any]]

# (id, call, method, path, query, body); body None means no JSON body was sent.
CASES: list[tuple[str, Call, str, str, dict[str, str], object]] = [
    (
        "figure-drill",
        lambda c: c.dashboards.figure_drill(7, DRILL),
        "POST",
        "/dashboards/7/drill",
        {},
        DRILL,
    ),
    (
        "published-drill",
        lambda c: c.dashboards.published_drill("abc", DRILL),
        "POST",
        "/dashboards/url/abc/drill",
        {},
        DRILL,
    ),
    (
        "figure-rows",
        lambda c: c.dashboards.figure_rows(7, ROWS),
        "POST",
        "/dashboards/7/rows",
        {},
        ROWS,
    ),
    (
        "published-rows",
        lambda c: c.dashboards.published_rows("abc", ROWS),
        "POST",
        "/dashboards/url/abc/rows",
        {},
        ROWS,
    ),
    (
        "figure-recipe",
        lambda c: c.dashboards.figure_recipe(7, RECIPE),
        "POST",
        "/dashboards/7/figure-recipe",
        {},
        RECIPE,
    ),
    (
        "chart-type-list",
        lambda c: c.dashboards.chart_type_list(),
        "GET",
        "/dashboards/v3/chart-types",
        {},
        None,
    ),
    (
        "chart-type-create",
        lambda c: c.dashboards.chart_type_create(CHART_TYPE),
        "POST",
        "/dashboards/v3/chart-types",
        {},
        CHART_TYPE,
    ),
    (
        "chart-type-delete",
        lambda c: c.dashboards.chart_type_delete("4"),
        "DELETE",
        "/dashboards/v3/chart-types/4",
        {},
        None,
    ),
    (
        "watched-folders",
        lambda c: c.automations.watched_folders(),
        "GET",
        f"{AUTOMATIONS}/folders",
        {},
        None,
    ),
    (
        "runs",
        lambda c: c.automations.runs(12, limit=5),
        "GET",
        f"{AUTOMATIONS}/12/runs",
        {"limit": "5"},
        None,
    ),
    (
        "preview-routes",
        lambda c: c.automations.preview_routes(30, names=["a.csv"], draft={"position": 0}),
        "POST",
        f"{AUTOMATIONS}/route-preview",
        {},
        {"folder_resource_id": 30, "names": ["a.csv"], "draft": {"position": 0}},
    ),
    (
        "set-route-order",
        lambda c: c.automations.set_route_order(30, [12, 11]),
        "PUT",
        f"{AUTOMATIONS}/route-order",
        {},
        {"folder_resource_id": 30, "automation_ids": [12, 11]},
    ),
    (
        "add-run-file-anyway",
        lambda c: c.automations.add_run_file_anyway(44),
        "POST",
        f"{AUTOMATIONS}/run-files/44/add-anyway",
        {},
        None,
    ),
    (
        "draft-list",
        lambda c: c.connector_drafts.list(status="all"),
        "GET",
        DRAFTS,
        {"status": "all"},
        None,
    ),
    (
        "draft-create",
        lambda c: c.connector_drafts.create(connector_key="hubspot", title="Deals"),
        "POST",
        DRAFTS,
        {},
        {"origin": "connections", "connector_key": "hubspot", "title": "Deals"},
    ),
    (
        "draft-known-sources",
        lambda c: c.connector_drafts.known_sources(),
        "GET",
        f"{DRAFTS}/known-sources",
        {},
        None,
    ),
    (
        "connection-tables",
        lambda c: c.connector_drafts.connection_tables("conn-1"),
        "GET",
        f"{DRAFTS}/connection-tables",
        {"connection_key": "conn-1"},
        None,
    ),
    ("draft-get", lambda c: c.connector_drafts.get(9), "GET", f"{DRAFTS}/9", {}, None),
    (
        "draft-update",
        lambda c: c.connector_drafts.update(9, title="Deals", echo="note"),
        "PATCH",
        f"{DRAFTS}/9",
        {},
        {"title": "Deals", "echo": "note"},
    ),
    ("draft-discard", lambda c: c.connector_drafts.discard(9), "DELETE", f"{DRAFTS}/9", {}, None),
    (
        "draft-browse",
        lambda c: c.connector_drafts.browse(9, folder="root/sub"),
        "GET",
        f"{DRAFTS}/9/browse",
        {"folder": "root/sub"},
        None,
    ),
    (
        "draft-fill",
        lambda c: c.connector_drafts.fill(9, "region", dataset_id=5, key_columns=["id"]),
        "POST",
        f"{DRAFTS}/9/fill",
        {},
        {"column": "region", "dataset_id": 5, "key_columns": ["id"]},
    ),
    (
        "draft-open",
        lambda c: c.connector_drafts.open(9, "ref-1", "Sales"),
        "POST",
        f"{DRAFTS}/9/open",
        {},
        {"ref": "ref-1", "name": "Sales"},
    ),
    (
        "draft-read-tables",
        lambda c: c.connector_drafts.read_tables(9),
        "POST",
        f"{DRAFTS}/9/read-tables",
        {},
        None,
    ),
    (
        "draft-save",
        lambda c: c.connector_drafts.save(9, "daily", dataset_name="Deals"),
        "POST",
        f"{DRAFTS}/9/save",
        {},
        {"refresh": "daily", "dataset_name": "Deals"},
    ),
    (
        "draft-sources",
        lambda c: c.connector_drafts.sources(9),
        "GET",
        f"{DRAFTS}/9/sources",
        {},
        None,
    ),
    (
        "agent-today",
        lambda c: c.agents.access_today(),
        "GET",
        "/agents/access/today",
        {},
        None,
    ),
    (
        "draft-spec",
        lambda c: c.connector_drafts.spec(9),
        "GET",
        f"{DRAFTS}/9/spec",
        {},
        None,
    ),
    (
        "draft-version-spec",
        lambda c: c.connector_drafts.version_spec("school_ab12", 3),
        "GET",
        f"{DRAFTS}/versions/school_ab12/3/spec",
        {},
        None,
    ),
    (
        "draft-version-spec-slug-is-quoted",
        lambda c: c.connector_drafts.version_spec("a b", 1),
        "GET",
        f"{DRAFTS}/versions/a%20b/1/spec",
        {},
        None,
    ),
    (
        "connector-version-list",
        lambda c: c.connector_drafts.version_list("school_ab12"),
        "GET",
        f"{DRAFTS}/versions/school_ab12",
        {},
        None,
    ),
    (
        "connector-version-by-code",
        lambda c: c.connector_drafts.version_by_code(42),
        "GET",
        f"{DRAFTS}/versions/by-code/42",
        {},
        None,
    ),
    (
        "draft-save-tables",
        lambda c: c.connector_drafts.save(
            9, tables=[{"source_id": " s3 ", "dataset_name": "Pokemon"}]
        ),
        "POST",
        f"{DRAFTS}/9/save",
        {},
        {"refresh": "manual", "tables": [{"source_id": "s3", "dataset_name": "Pokemon"}]},
    ),
    (
        "draft-join-candidates",
        lambda c: c.connector_drafts.join_candidates(9, "s2"),
        "GET",
        f"{DRAFTS}/9/sources/s2/join-candidates",
        {},
        None,
    ),
    (
        "draft-preview-source",
        lambda c: c.connector_drafts.preview_source(9, "s1", limit=3),
        "POST",
        f"{DRAFTS}/9/sources/s1/preview",
        {},
        {"limit": 3},
    ),
]


@pytest.mark.parametrize(
    ("call", "method", "path", "query", "body"),
    [case[1:] for case in CASES],
    ids=[case[0] for case in CASES],
)
async def test_each_route_is_sent_as_the_server_takes_it(
    server: RecordingServer,
    client: MammothClient,
    call: Call,
    method: str,
    path: str,
    query: dict[str, str],
    body: object,
) -> None:
    await call(client)

    (request,) = server.requests
    assert (request["method"], request["path"], request["query"]) == (method, path, query)
    assert request["body"] == body


async def test_a_sample_file_goes_up_as_base64_under_its_own_name(
    server: RecordingServer, client: MammothClient, tmp_path: Path
) -> None:
    sample = tmp_path / "wanted.csv"
    sample.write_bytes(b"region,sales\nWest,10\n")

    await client.connector_drafts.sample(9, sample)

    (request,) = server.requests
    assert request["path"] == f"{DRAFTS}/9/sample"
    assert request["body"] == {
        "file_name": "wanted.csv",
        "content_base64": base64.b64encode(b"region,sales\nWest,10\n").decode(),
    }


async def test_a_sample_over_the_server_limit_is_refused_before_sending(
    server: RecordingServer,
    client: MammothClient,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(connector_drafts, "SAMPLE_MAX_BASE64", 8)
    sample = tmp_path / "big.csv"
    sample.write_bytes(b"0123456789")

    with pytest.raises(MammothValidationError, match="too big"):
        await client.connector_drafts.sample(9, sample)
    assert server.requests == []


async def test_deletes_answer_what_they_removed(
    server: RecordingServer, client: MammothClient
) -> None:
    server.answers[f"DELETE {DRAFTS}/9"] = (204, None)
    server.answers["DELETE /dashboards/v3/chart-types/4"] = (204, None)
    server.answers[f"DELETE {DRAFTS}/versions/school/2"] = (204, None)

    assert await client.connector_drafts.discard(9) == {"draft_id": 9, "discarded": True}
    assert await client.dashboards.chart_type_delete("4") == {
        "chart_type_id": "4",
        "deleted": True,
    }
    assert await client.connector_drafts.version_delete("school", 2) == {
        "connector_slug": "school",
        "version": 2,
        "deleted": True,
    }
    assert server.requests[-1]["method"] == "DELETE"


@pytest.mark.parametrize(
    ("call", "message"),
    [
        (lambda c: c.connector_drafts.fill(9, "region"), "exactly one"),
        (lambda c: c.connector_drafts.fill(9, "r", file_object_id=1, dataset_id=2), "exactly one"),
        (lambda c: c.connector_drafts.update(9), "at least one"),
        (lambda c: c.connector_drafts.get(0), "positive"),
        (lambda c: c.connector_drafts.spec(0), "positive"),
        (lambda c: c.connector_drafts.version_spec(" ", 1), "connector_slug"),
        (lambda c: c.connector_drafts.version_spec("a/b", 1), "without '/'"),
        (lambda c: c.connector_drafts.version_spec("school", 0), "version"),
        (lambda c: c.connector_drafts.version_list("a/b"), "without '/'"),
        (lambda c: c.connector_drafts.version_by_code(0), "code_id"),
        (lambda c: c.connector_drafts.version_delete("school", 0), "version"),
        (lambda c: c.connector_drafts.version_delete("", 2), "connector_slug"),
        (
            lambda c: c.connector_drafts.save(9, tables=[{"source_id": "s3"}]),
            "dataset_name",
        ),
        (
            lambda c: c.connector_drafts.save(
                9,
                tables=[
                    {"source_id": "s3", "dataset_name": "a"},
                    {"source_id": "s3", "dataset_name": "b"},
                ],
            ),
            "each source once",
        ),
        (lambda c: c.connector_drafts.list(status="old"), "status"),
        (lambda c: c.connector_drafts.create(origin="cli"), "origin"),
        (lambda c: c.connector_drafts.create(kind="ftp"), "kind"),
        (lambda c: c.connector_drafts.save(9, "hourly"), "refresh"),
        (lambda c: c.connector_drafts.preview_source(9, "s1", limit=0), "between 1 and 100"),
        (lambda c: c.automations.runs(12, limit=101), "between 0 and 100"),
        (lambda c: c.automations.runs(0), "positive"),
        (lambda c: c.automations.set_route_order(30, []), "at least one"),
        (lambda c: c.dashboards.figure_rows(0, ROWS), "positive"),
        (lambda c: c.connector_drafts.sample(9, "/nonexistent/sample.csv"), "readable"),
    ],
)
async def test_bad_arguments_are_refused_before_sending(
    server: RecordingServer, client: MammothClient, call: Call, message: str
) -> None:
    with pytest.raises(MammothValidationError, match=message):
        await call(client)
    assert server.requests == []


_DRAFT = {"id": 9, "session_id": "sess-1", "kind": "rest", "request_text": "pull deals"}


async def test_a_draft_with_request_text_sends_it_as_the_first_agent_turn(
    server: RecordingServer, client: MammothClient  # noqa: F811
) -> None:
    server.answers[f"POST {DRAFTS}"] = (201, _DRAFT)
    server.answers["POST /agents/chat"] = (202, {"session_id": "sess-1", "turn_id": "t1"})

    draft = await client.connector_drafts.create(request_text="pull deals")

    create, chat = server.requests
    assert chat["path"] == "/agents/chat"
    assert chat["body"]["message"] == "pull deals"
    assert chat["body"]["session_id"] == "sess-1"
    assert chat["body"]["agent_key"] == "mammoth_assistant"
    assert chat["body"]["client_context"] == {"connector_draft": {"id": 9}}
    assert draft["first_turn"]["turn_id"] == "t1"
    assert draft["next"] == "mammoth agent session messages sess-1"
    assert create["body"]["request_text"] == "pull deals"


async def test_a_draft_sends_no_turn_without_request_text_or_when_told_not_to(
    server: RecordingServer, client: MammothClient  # noqa: F811
) -> None:
    server.answers[f"POST {DRAFTS}"] = (201, _DRAFT)

    await client.connector_drafts.create(connector_key="hubspot")
    await client.connector_drafts.create(request_text="pull deals", start=False)

    assert [r["path"] for r in server.requests] == [DRAFTS, DRAFTS]


async def test_a_refused_first_turn_keeps_the_draft_and_says_so(
    server: RecordingServer, client: MammothClient  # noqa: F811
) -> None:
    server.answers[f"POST {DRAFTS}"] = (201, _DRAFT)
    server.answers["POST /agents/chat"] = (403, {"message": "no agent access"})

    draft = await client.connector_drafts.create(request_text="pull deals")

    assert draft["id"] == 9 and "first_turn" not in draft
    assert "first_turn_error" in draft and draft["next"] == "mammoth connector draft get 9"


@pytest.mark.parametrize(
    "call",
    [
        lambda c: c.connector_drafts.spec(9),
        lambda c: c.connector_drafts.version_spec("school", 2),
    ],
    ids=["draft", "version"],
)
async def test_a_server_without_the_spec_route_says_so(
    server: RecordingServer, client: MammothClient, call: Call
) -> None:
    server.answers[f"GET {DRAFTS}/9/spec"] = (404, {"detail": "Not Found"})
    server.answers[f"GET {DRAFTS}/versions/school/2/spec"] = (404, {"detail": "Not Found"})

    with pytest.raises(MammothAPIError, match="does not serve the connector spec read yet") as err:
        await call(client)

    assert err.value.status_code == 404


@pytest.mark.parametrize(
    ("path", "call", "code"),
    [
        (f"{DRAFTS}/9/spec", lambda c: c.connector_drafts.spec(9), "4CDFT001"),
        (
            f"{DRAFTS}/versions/school/2/spec",
            lambda c: c.connector_drafts.version_spec("school", 2),
            "4CDFT004",
        ),
    ],
    ids=["draft", "version"],
)
async def test_a_missing_spec_keeps_the_servers_own_error(
    server: RecordingServer, client: MammothClient, path: str, call: Call, code: str
) -> None:
    server.answers[f"GET {path}"] = (
        404,
        {"error_code": code, "message": "No AI-built connector spec found"},
    )

    with pytest.raises(MammothAPIError) as err:
        await call(client)

    assert "does not serve" not in str(err.value)
    assert err.value.response_body["error_code"] == code
