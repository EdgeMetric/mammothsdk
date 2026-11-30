"""The wire each Ask room (API: preset) SDK call sends, and the room fields of access calls.

Runs against the loopback server that records every request, so the route, body and
``X-Mammoth-Ask-Room`` header are checked as sent.
"""

from __future__ import annotations

import pytest

from mammoth.client import MammothClient
from mammoth.exceptions import MammothValidationError

from ._loopback import RecordingServer
from ._loopback import client as client  # noqa: F401
from ._loopback import server as server  # noqa: F401

PRESETS = "/agents/access/presets"
ITEMS = [{"project_id": 3, "file_ids": [5]}]


async def test_room_reads_use_the_preset_routes(
    server: RecordingServer, client: MammothClient  # noqa: F811
) -> None:
    server.answers[f"GET {PRESETS}"] = [{"id": 7, "name": "Sales"}]
    server.answers[f"GET {PRESETS}/7/dashboards"] = [{"id": 2, "state": "ready"}]

    rooms = await client.agents.room_list()
    await client.agents.room_get(7)
    await client.agents.room_test(7)
    await client.agents.room_tables(7)
    boards = await client.agents.room_boards(7)

    assert rooms == [{"id": 7, "name": "Sales"}]
    assert boards == [{"id": 2, "state": "ready"}]
    assert [(r["method"], r["path"]) for r in server.requests] == [
        ("GET", PRESETS),
        ("GET", f"{PRESETS}/7"),
        ("GET", f"{PRESETS}/7/test"),
        ("GET", f"{PRESETS}/7/tables"),
        ("GET", f"{PRESETS}/7/dashboards"),
    ]


async def test_room_create_sends_only_the_fields_given(
    server: RecordingServer, client: MammothClient  # noqa: F811
) -> None:
    await client.agents.room_create("Sales", items=ITEMS, starters=["How are sales?"])

    assert server.requests[0]["method"] == "POST"
    assert server.requests[0]["path"] == PRESETS
    assert server.requests[0]["body"] == {
        "name": "Sales",
        "items": ITEMS,
        "starters": ["How are sales?"],
    }


async def test_room_create_refuses_a_blank_name_before_sending(
    server: RecordingServer, client: MammothClient  # noqa: F811
) -> None:
    with pytest.raises(MammothValidationError, match="name"):
        await client.agents.room_create("  ")
    assert server.requests == []


async def test_room_update_reads_the_room_and_puts_it_back_with_the_change(
    server: RecordingServer, client: MammothClient  # noqa: F811
) -> None:
    server.answers[f"GET {PRESETS}/7"] = {
        "id": 7,
        "name": "Sales",
        "items": [
            {
                "project_id": 3,
                "project_name": "P",
                "file_ids": [5],
                "file_names": ["f"],
                "folder_ids": None,
                "hidden": {"5": ["ssn"]},
                "views": {},
            }
        ],
        "can_download": False,
        "allow_explore": True,
        "starters": ["Q1"],
        "blocks": [{"id": "b1", "about": "Revenue", "shape": "words"}],
        "explore": [5],
        "canvases": [{"id": 11, "name": "c"}],
        "people": 2,
    }

    await client.agents.room_update(7, name="Sales EU")

    assert [(r["method"], r["path"]) for r in server.requests] == [
        ("GET", f"{PRESETS}/7"),
        ("PUT", f"{PRESETS}/7"),
    ]
    assert server.requests[1]["body"] == {
        "name": "Sales EU",
        "items": [{"project_id": 3, "file_ids": [5], "hidden": {"5": ["ssn"]}, "views": {}}],
        "can_download": False,
        "allow_explore": True,
        "starters": ["Q1"],
        "blocks": [{"id": "b1", "about": "Revenue", "shape": "words"}],
        "explore": [5],
        "canvas_ids": [11],
    }


async def test_room_update_refuses_no_change_before_sending(
    server: RecordingServer, client: MammothClient  # noqa: F811
) -> None:
    with pytest.raises(MammothValidationError, match="room"):
        await client.agents.room_update(7)
    assert server.requests == []


async def test_room_writes_use_the_preset_routes(
    server: RecordingServer, client: MammothClient  # noqa: F811
) -> None:
    await client.agents.room_delete(7)
    await client.agents.room_retest(7)
    await client.agents.room_publish(7)
    await client.agents.room_unpublish(7)

    assert [(r["method"], r["path"]) for r in server.requests] == [
        ("DELETE", f"{PRESETS}/7"),
        ("POST", f"{PRESETS}/7/test"),
        ("POST", f"{PRESETS}/7/publish"),
        ("POST", f"{PRESETS}/7/unpublish"),
    ]


async def test_room_suggested_blocks_and_try_block_post_the_data(
    server: RecordingServer, client: MammothClient  # noqa: F811
) -> None:
    block = {"about": "Revenue by month", "shape": "chart"}
    server.answers[f"POST {PRESETS}/suggested-blocks"] = [block]

    blocks = await client.agents.room_suggested_blocks(ITEMS, name="Sales", boards=["Revenue"])
    await client.agents.room_try_block(ITEMS, block, room_id=7)

    assert blocks == [block]
    assert server.requests[0]["path"] == f"{PRESETS}/suggested-blocks"
    assert server.requests[0]["body"] == {"items": ITEMS, "name": "Sales", "boards": ["Revenue"]}
    assert server.requests[1]["path"] == f"{PRESETS}/try-block"
    assert server.requests[1]["body"] == {"items": ITEMS, "block": block, "room_id": 7}


async def test_room_suggested_blocks_and_try_block_refuse_empty_data(
    server: RecordingServer, client: MammothClient  # noqa: F811
) -> None:
    with pytest.raises(MammothValidationError, match="items"):
        await client.agents.room_suggested_blocks([])
    with pytest.raises(MammothValidationError, match="items"):
        await client.agents.room_try_block([], {"about": "x"})
    assert server.requests == []


async def test_access_today_sends_the_room_header_only_when_given(
    server: RecordingServer, client: MammothClient  # noqa: F811
) -> None:
    await client.agents.access_today()
    await client.agents.access_today(room_id=7)

    headers = [{k.lower(): v for k, v in dict(w["headers"]).items()} for w in server.wire]  # type: ignore[call-overload]
    assert "x-mammoth-ask-room" not in headers[0]
    assert headers[1]["x-mammoth-ask-room"] == "7"
    assert all("x-workspace-id" not in h for h in headers)


async def test_grant_give_into_a_room_sends_preset_id(
    server: RecordingServer, client: MammothClient  # noqa: F811
) -> None:
    await client.agents.access_grant_give(
        ["a@example.com"], "ask", ITEMS, room_id=7, room_name="Sales"
    )

    assert server.requests[0]["body"] == {
        "emails": ["a@example.com"],
        "level": "ask",
        "items": ITEMS,
        "preset_id": 7,
        "room_name": "Sales",
    }
