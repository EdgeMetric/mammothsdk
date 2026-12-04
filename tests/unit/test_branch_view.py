"""Branch out to a view (``internal_view``, mammothsdk#452, mvc-service #7701): each call is
sent as the server takes it, on a loopback server."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

import pytest

from mammoth.client import MammothClient
from mammoth.exceptions import MammothValidationError

from ._loopback import RecordingServer
from ._loopback import client as client  # noqa: F401
from ._loopback import server as server  # noqa: F401

VIEW = "/workspaces/1/projects/25654/datasets/7/dataviews/101"
EXPORTS = f"{VIEW}/pipeline/exports"

Call = Callable[[MammothClient], Awaitable[Any]]


async def test_a_branch_into_an_existing_view_sends_its_id_and_columns(
    server: RecordingServer, client: MammothClient  # noqa: F811
) -> None:
    server.answers[f"POST {EXPORTS}"] = {"trigger_id": 55}

    await client.exports.to_view(
        101, target_dataview_id=202, selected_columns=["col_a", " col_b ", "col_a"], dataset_id=7
    )

    (request,) = server.requests
    assert (request["method"], request["path"]) == ("POST", EXPORTS)
    body = request["body"]
    assert body["handler_type"] == "internal_view"
    assert body["DATAVIEW_ID"] == 101 and body["end_of_pipeline"] is True
    assert body["target_properties"] == {
        "TARGET_DATAVIEW_ID": 202,
        "SELECTED_COLUMNS": ["col_a", "col_b"],
    }


async def test_a_branch_into_a_new_view_sends_its_name_and_no_selection(
    server: RecordingServer, client: MammothClient  # noqa: F811
) -> None:
    server.answers[f"POST {EXPORTS}"] = {"trigger_id": 55}

    await client.exports.to_view(101, new_view_name="West only", dataset_id=7)

    (request,) = server.requests
    assert request["body"]["target_properties"] == {"NEW_VIEW_NAME": "West only"}


async def test_an_update_keeps_the_target_and_step_and_changes_the_columns(
    server: RecordingServer, client: MammothClient  # noqa: F811
) -> None:
    server.answers[f"GET {EXPORTS}/55"] = {
        "id": 55,
        "handler_type": "internal_view",
        "trigger_type": "pipeline",
        "sequence": 3,
        "end_of_pipeline": False,
        "target_properties": {"TARGET_DATAVIEW_ID": 202, "SELECTED_COLUMNS": ["col_a"]},
        "condition": {"x": 1},
    }

    await client.exports.to_view_update(101, 55, selected_columns=["col_b"], dataset_id=7)

    read, edit = server.requests
    assert (read["method"], edit["method"], edit["path"]) == ("GET", "PATCH", f"{EXPORTS}/55")
    (patch,) = edit["body"]["patches"]
    assert (patch["op"], patch["path"]) == ("replace", "params")
    value = patch["value"]
    assert value["TRIGGER_ID"] == 55 and value["sequence"] == 3
    assert value["end_of_pipeline"] is False and value["condition"] == {"x": 1}
    assert value["target_properties"] == {"TARGET_DATAVIEW_ID": 202, "SELECTED_COLUMNS": ["col_b"]}


async def test_an_update_with_no_columns_sends_every_column(
    server: RecordingServer, client: MammothClient  # noqa: F811
) -> None:
    server.answers[f"GET {EXPORTS}/55"] = {
        "handler_type": "internal_view",
        "target_properties": {"TARGET_DATAVIEW_ID": 202, "SELECTED_COLUMNS": ["col_a"]},
    }

    await client.exports.to_view_update(101, 55, dataset_id=7)

    (patch,) = server.requests[1]["body"]["patches"]
    assert patch["value"]["target_properties"] == {"TARGET_DATAVIEW_ID": 202}


async def test_an_update_of_another_kind_of_export_is_refused_before_the_edit(
    server: RecordingServer, client: MammothClient  # noqa: F811
) -> None:
    server.answers[f"GET {EXPORTS}/55"] = {"handler_type": "s3", "target_properties": {}}

    with pytest.raises(MammothValidationError, match="not a branch out to a view"):
        await client.exports.to_view_update(101, 55, selected_columns=["col_b"], dataset_id=7)
    assert [r["method"] for r in server.requests] == ["GET"]


@pytest.mark.parametrize(
    ("call", "method", "path", "body"),
    [
        (
            lambda c: c.exports.branch_view_preview(
                101,
                202,
                selected_columns=["col_a"],
                sequence=2,
                end_of_pipeline=False,
                dataset_id=7,
            ),
            "POST",
            f"{EXPORTS}/branch-view-preview",
            {
                "target_dataview_id": 202,
                "end_of_pipeline": False,
                "sequence": 2,
                "selected_columns": ["col_a"],
            },
        ),
        (lambda c: c.exports.view_source(101, dataset_id=7), "GET", f"{VIEW}/source", None),
        (
            lambda c: c.exports.view_source_unlink(101, dataset_id=7),
            "DELETE",
            f"{VIEW}/source",
            None,
        ),
    ],
    ids=["preview", "source", "unlink"],
)
async def test_each_route_is_sent_as_the_server_takes_it(
    server: RecordingServer,
    client: MammothClient,  # noqa: F811
    call: Call,
    method: str,
    path: str,
    body: object,
) -> None:
    await call(client)

    (request,) = server.requests
    assert (request["method"], request["path"], request["body"]) == (method, path, body)


@pytest.mark.parametrize(
    ("call", "message"),
    [
        (lambda c: c.exports.to_view(101, dataset_id=7), "exactly one"),
        (
            lambda c: c.exports.to_view(101, target_dataview_id=2, new_view_name="x", dataset_id=7),
            "exactly one",
        ),
        (
            lambda c: c.exports.to_view(
                101, target_dataview_id=2, selected_columns=[], dataset_id=7
            ),
            "selected_columns",
        ),
        (
            lambda c: c.exports.branch_view_preview(101, 2, selected_columns=[" "], dataset_id=7),
            "selected_columns",
        ),
    ],
)
async def test_bad_arguments_are_refused_before_sending(
    server: RecordingServer, client: MammothClient, call: Call, message: str  # noqa: F811
) -> None:
    with pytest.raises(MammothValidationError, match=message):
        await call(client)
    assert server.requests == []
