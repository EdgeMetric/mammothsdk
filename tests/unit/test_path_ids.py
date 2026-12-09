"""String ids put into a URL path stay one path segment: quoted, and never ``.`` or ``..``.

Through a loopback server, so the path asserted is the one the HTTP client really sent.
"""

from __future__ import annotations

import pytest

from mammoth.api._args import path_id
from mammoth.client import MammothClient
from mammoth.exceptions import MammothValidationError

from ._loopback import RecordingServer
from ._loopback import client as client  # noqa: F401
from ._loopback import server as server  # noqa: F401


async def test_an_ask_id_with_a_query_mark_stays_in_its_segment(
    server: RecordingServer, client: MammothClient  # noqa: F811
) -> None:
    await client.ask_home.today_fact_forget("f?x=1 #2")
    assert [(r["method"], r["path"], r["query"]) for r in server.requests] == [
        ("POST", "/agents/access/today/facts/f%3Fx%3D1%20%232/forget", {}),
    ]


@pytest.mark.parametrize("bad", [".", ".."])
def test_a_dot_segment_is_refused(bad: str) -> None:
    with pytest.raises(MammothValidationError, match="route above it"):
        path_id("fact_id", bad)


@pytest.mark.parametrize("bad", ["abc?x=1", "a/b", "a b", "..", "."])
async def test_a_workflow_draft_id_that_would_leave_its_segment_is_refused(
    server: RecordingServer, client: MammothClient, bad: str  # noqa: F811
) -> None:
    with pytest.raises(MammothValidationError, match="draft_id"):
        await client.workflows.draft_get(bad)
    assert server.requests == []
