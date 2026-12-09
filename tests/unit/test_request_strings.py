"""``_request_strings``: an answer that must be a list of strings, held to that shape.

Through a loopback server and ``AskHomeAPI.today_asks_ideas`` (spec: an array of strings).
"""

from __future__ import annotations

from typing import Any

import pytest

from mammoth.client import MammothClient
from mammoth.exceptions import MammothAPIError

from ._loopback import RecordingServer
from ._loopback import client as client  # noqa: F401
from ._loopback import server as server  # noqa: F401

IDEAS = "/agents/access/today/asks/ideas"


@pytest.mark.parametrize("answer", [["Top regions?", "Sales by month"], []])
async def test_a_list_of_strings_comes_back_as_it_is(
    server: RecordingServer, client: MammothClient, answer: list[str]  # noqa: F811
) -> None:
    server.answers[f"GET {IDEAS}"] = (200, answer)  # a bare [] would be read as unscripted
    assert await client.ask_home.today_asks_ideas(room_id=7) == answer
    assert server.wire[0]["headers"]["X-Mammoth-Ask-Room"] == "7"


@pytest.mark.parametrize(
    ("answer", "received"), [({"ideas": ["a"]}, "dict"), ([{"text": "a"}], "list")]
)
async def test_any_other_shape_is_an_api_error(
    server: RecordingServer, client: MammothClient, answer: Any, received: str  # noqa: F811
) -> None:
    server.answers[f"GET {IDEAS}"] = answer
    with pytest.raises(MammothAPIError, match="Expected a list of strings") as raised:
        await client.ask_home.today_asks_ideas()
    assert raised.value.details["received_type"] == received
