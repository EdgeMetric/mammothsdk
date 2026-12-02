"""WorkspacesAPI email-settings requests (mvc-service ``apiv2/email_settings``).

The routes are on the server's release branch and in no pinned spec yet, so the wire shape is
held to the controller instead: GET ``/workspaces/{id}/email-settings`` (``show``), PATCH
``.../kinds/{kind}`` (``enabled``, ``audience``, ``frequency``, ``for_workspace``) and PATCH
``.../setups/{source}/{key}`` (``enabled``).
"""

from __future__ import annotations

from typing import Any

import pytest

from mammoth.client import MammothClient
from mammoth.exceptions import MammothValidationError

from ._loopback import RecordingServer
from ._loopback import client as client  # noqa: F401
from ._loopback import server as server  # noqa: F401

BASE = "/workspaces/1/email-settings"


async def test_get_reads_the_callers_settings_and_can_ask_for_everyone(
    server: RecordingServer, client: MammothClient  # noqa: F811
) -> None:
    await client.workspace.email_settings_get()
    await client.workspace.email_settings_get(show="everyone")
    assert [(r["method"], r["path"], r["query"]) for r in server.requests] == [
        ("GET", BASE, {}),
        ("GET", BASE, {"show": "everyone"}),
    ]


async def test_kind_set_patches_only_what_was_given(
    server: RecordingServer, client: MammothClient  # noqa: F811
) -> None:
    await client.workspace.email_settings_kind_set("pipeline_failed", enabled=False)
    await client.workspace.email_settings_kind_set(
        "pipeline_failed", audience="everyone", frequency="daily", for_workspace=True
    )
    first, second = server.requests
    assert (first["method"], first["path"]) == ("PATCH", f"{BASE}/kinds/pipeline_failed")
    assert first["body"] == {"enabled": False, "for_workspace": False}
    assert second["body"] == {"audience": "everyone", "frequency": "daily", "for_workspace": True}


async def test_setup_set_patches_the_source_and_key(
    server: RecordingServer, client: MammothClient  # noqa: F811
) -> None:
    await client.workspace.email_settings_setup_set("email_update", "42", False)
    request = server.requests[0]
    assert (request["method"], request["path"]) == ("PATCH", f"{BASE}/setups/email_update/42")
    assert request["body"] == {"enabled": False}


@pytest.mark.parametrize(
    "call",
    [
        lambda api: api.email_settings_get(show="all"),
        lambda api: api.email_settings_kind_set("pipeline_failed"),
        lambda api: api.email_settings_kind_set("", enabled=True),
        lambda api: api.email_settings_kind_set("x", audience="nobody"),
        lambda api: api.email_settings_kind_set("x", frequency="hourly"),
        lambda api: api.email_settings_setup_set("newsletter", "1", True),
        lambda api: api.email_settings_setup_set("digest", "", True),
    ],
)
async def test_bad_input_is_refused_before_any_request(
    server: RecordingServer, client: MammothClient, call: Any  # noqa: F811
) -> None:
    with pytest.raises(MammothValidationError):
        await call(client.workspace)
    assert server.requests == []
