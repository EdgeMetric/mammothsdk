"""The wire each room topic (Build > Topics) and room house-rule SDK call sends.

Runs against the loopback server that records every request, so the route and body are
checked as sent.
"""

from __future__ import annotations

import pytest

from mammoth.client import MammothClient
from mammoth.exceptions import MammothValidationError

from ._loopback import RecordingServer
from ._loopback import client as client  # noqa: F401
from ._loopback import server as server  # noqa: F401

TOPICS = "/agents/access/topics"
PRESETS = "/agents/access/presets"


def _sent(server: RecordingServer) -> list[tuple[str, str, object]]:
    return [(r["method"], r["path"], r["body"] or None) for r in server.requests]


async def test_topic_reads_use_the_topic_routes(
    server: RecordingServer, client: MammothClient  # noqa: F811
) -> None:
    server.answers[f"GET {TOPICS}"] = [{"id": 4, "name": "Sales"}]

    topics = await client.agents.topic_list()
    await client.agents.topic_get(4)
    await client.agents.topic_tables(4)
    await client.agents.topic_room_list(7)

    assert topics == [{"id": 4, "name": "Sales"}]
    assert [(m, p) for m, p, _ in _sent(server)] == [
        ("GET", TOPICS),
        ("GET", f"{TOPICS}/4"),
        ("GET", f"{TOPICS}/4/tables"),
        ("GET", f"{PRESETS}/7/topics"),
    ]


async def test_topic_create_sends_only_the_fields_given(
    server: RecordingServer, client: MammothClient  # noqa: F811
) -> None:
    await client.agents.topic_create("Sales", [11, 12], room_ids=[7])

    assert _sent(server) == [
        ("POST", TOPICS, {"name": "Sales", "file_ids": [11, 12], "room_ids": [7]})
    ]


@pytest.mark.parametrize(("name", "file_ids"), [(" ", [1]), ("Sales", [])])
async def test_topic_create_refuses_a_blank_name_or_no_tables_before_sending(
    server: RecordingServer, client: MammothClient, name: str, file_ids: list[int]  # noqa: F811
) -> None:
    with pytest.raises(MammothValidationError):
        await client.agents.topic_create(name, file_ids)
    assert server.requests == []


async def test_a_rename_sends_the_name_only(
    server: RecordingServer, client: MammothClient  # noqa: F811
) -> None:
    # A1184: the server keeps what is not sent; nothing is read and put back.
    await client.agents.topic_update(4, name="Sales EU")
    assert _sent(server) == [("PUT", f"{TOPICS}/4", {"name": "Sales EU"})]


async def test_topic_update_refuses_no_change_before_sending(
    server: RecordingServer, client: MammothClient  # noqa: F811
) -> None:
    with pytest.raises(MammothValidationError, match="topic"):
        await client.agents.topic_update(4)
    assert server.requests == []


async def test_topic_writes_use_the_topic_routes(
    server: RecordingServer, client: MammothClient  # noqa: F811
) -> None:
    await client.agents.topic_add_table(4, 11, asked="Revenue by region?")
    await client.agents.topic_remove_table(4, 11, drop_boards=True)
    await client.agents.topic_confirm(4)
    await client.agents.topic_add_board(4, 9, add_tables=True)
    await client.agents.topic_remove_board(4, 9)
    await client.agents.topic_room_add(4, 7)
    await client.agents.topic_room_remove(4, 7)
    await client.agents.topic_delete(4)

    assert _sent(server) == [
        ("PUT", f"{TOPICS}/4/tables", {"file_id": 11, "use": True, "asked": "Revenue by region?"}),
        ("PUT", f"{TOPICS}/4/tables", {"file_id": 11, "use": False, "drop_boards": True}),
        ("POST", f"{TOPICS}/4/tables/confirm", None),
        ("POST", f"{TOPICS}/4/dashboards", {"dashboard_id": 9, "add_tables": True}),
        ("DELETE", f"{TOPICS}/4/dashboards/9", None),
        ("PUT", f"{TOPICS}/4/rooms/7", None),
        ("DELETE", f"{TOPICS}/4/rooms/7", None),
        ("DELETE", f"{TOPICS}/4", None),
    ]


async def test_room_rules_are_read_and_one_is_added_without_a_whole_list_save(
    server: RecordingServer, client: MammothClient  # noqa: F811
) -> None:
    # mammothsdk#514: a read-append-PUT wiped two rooms' rules.
    server.answers[f"GET {PRESETS}/7/rules"] = [{"id": "r1", "text": "Say EUR"}]
    server.answers[f"POST {PRESETS}/7/rules/add"] = [{"id": "r1"}, {"id": "r2"}]

    rules = await client.agents.room_rules(7)
    after = await client.agents.room_rule_add(7, "  Round   to whole  euros ")

    assert rules == [{"id": "r1", "text": "Say EUR"}]
    assert after == [{"id": "r1"}, {"id": "r2"}]
    assert _sent(server) == [
        ("GET", f"{PRESETS}/7/rules", None),
        ("POST", f"{PRESETS}/7/rules/add", {"text": "Round to whole euros"}),
    ]
    assert not [r for r in server.requests if r["method"] == "PUT"]


async def test_a_rule_too_short_is_refused_before_sending(
    server: RecordingServer, client: MammothClient  # noqa: F811
) -> None:
    with pytest.raises(MammothValidationError, match="rule"):
        await client.agents.room_rule_add(7, " a ")
    assert server.requests == []
