"""``client.appends.finish`` and ``append`` against a real local HTTP server.

The pure helpers (``schema_mismatches``, ``refuse_override``) are tested on plain data in
``test_appends.py``. These tests hold the wiring: ``finish`` must read the target's pending
batches off the batch listing and report a held-back file as ``append_failed``, and
``append`` must refuse ``override_target_schema`` before anything is uploaded.
"""

from __future__ import annotations

import asyncio
import time
from typing import Any

import pytest

from mammoth.appends import EFFECTS
from mammoth.client import MammothClient
from mammoth.exceptions import MammothValidationError

from ._loopback import RecordingServer
from ._loopback import client as client  # noqa: F401
from ._loopback import server as server  # noqa: F401

DATASET = "/workspaces/1/projects/25654/datasets/77"
BATCHES = f"{DATASET}/batches"
OLD_BATCH = {"id": 1, "name": "", "source": {"file_name": "first.csv"}}


def _plan(mode: str = "add") -> dict[str, Any]:
    return {
        "target": 77,
        "update_method": {"mode": mode, "effect": EFFECTS[mode]},
        "mode_changed": False,
        "rows_before": 6,
        "batch_ids_before": [1],
        "held_back_before": [],
    }


def _held_back(dataset_id: int, target: int = 77) -> dict[str, Any]:
    return {
        "dataset_id": dataset_id,
        "name": "orders.csv",
        "additional_data": {"schema_mismatch": True, "schema_mismatch_target_ds_id": target},
    }


def _script(
    server: RecordingServer,
    *,
    batches: list[dict[str, Any]],
    pending: list[dict[str, Any]],
    mode: str = "combine",
    rows: int = 6,
) -> None:
    server.answers[f"GET {DATASET}"] = {
        "id": 77,
        "status": "ready",
        "stats": {"row_count": rows},
        "configurations": {"schema_properties": {"data_addition_mode": mode}},
    }
    server.answers[f"GET {BATCHES}"] = {"batches": batches, "pending_batches": pending}


async def test_finish_reports_a_file_the_server_held_back_as_append_failed(
    server: RecordingServer, client: MammothClient  # noqa: F811
) -> None:
    _script(server, batches=[OLD_BATCH], pending=[_held_back(900)])

    report = await client.appends.finish(
        _plan(), ["orders.csv"], [900], wait_seconds=5, poll_seconds=0.01
    )

    assert report["append_failed"] is True
    assert report["failure"] == "schema_mismatch"
    assert report["kept_dataset_ids"] == [900]
    assert "900" in report["reason"]
    assert "deletes it too" in report["reason"]
    assert "900" in report["next_step"]
    assert report["rows_added"] == 0
    assert report["batch_ids"] == []
    assert "append_pending" not in report
    # It read the target's batch listing, which is where the flag sits.
    assert any(r["path"] == BATCHES for r in server.requests)


async def test_finish_reads_the_flag_from_the_pending_batches_not_the_dataset(
    server: RecordingServer, client: MammothClient  # noqa: F811
) -> None:
    # Same dataset read, no flag on the pending batches: nothing landed, nothing failed,
    # so the wait ends pending rather than as a mismatch.
    _script(server, batches=[OLD_BATCH], pending=[])

    report = await client.appends.finish(
        _plan(), ["orders.csv"], [900], wait_seconds=0.2, poll_seconds=0.01
    )

    assert report.get("append_pending") is True
    assert "append_failed" not in report
    assert "failure" not in report


async def test_finish_ignores_a_flag_that_names_another_dataset(
    server: RecordingServer, client: MammothClient  # noqa: F811
) -> None:
    _script(server, batches=[OLD_BATCH], pending=[_held_back(900, target=78)])

    report = await client.appends.finish(
        _plan(), ["orders.csv"], [900], wait_seconds=0.2, poll_seconds=0.01
    )

    assert "append_failed" not in report
    assert report.get("append_pending") is True


async def test_finish_does_not_report_a_held_back_file_the_dataset_already_had(
    server: RecordingServer, client: MammothClient  # noqa: F811
) -> None:
    plan = {**_plan(), "held_back_before": [900]}
    _script(server, batches=[OLD_BATCH], pending=[_held_back(900)])

    report = await client.appends.finish(
        plan, ["orders.csv"], [900], wait_seconds=0.2, poll_seconds=0.01
    )

    assert "append_failed" not in report


async def test_finish_reports_a_landed_batch_when_nothing_was_held_back(
    server: RecordingServer, client: MammothClient  # noqa: F811
) -> None:
    new_batch = {"id": 2, "name": "", "source": {"file_name": "orders.csv"}}
    _script(server, batches=[OLD_BATCH, new_batch], pending=[], rows=9)

    report = await client.appends.finish(
        _plan(), ["orders.csv"], [900], wait_seconds=5, poll_seconds=0.01
    )

    assert report["batch_ids"] == [2]
    assert report["rows_added"] == 3
    assert "append_failed" not in report
    assert "append_pending" not in report


async def test_append_refuses_override_target_schema_under_add_before_uploading(
    server: RecordingServer, client: MammothClient, tmp_path: Any  # noqa: F811
) -> None:
    _script(server, batches=[OLD_BATCH], pending=[], mode="combine")
    path = tmp_path / "orders.csv"
    path.write_text("a,b\n1,2\n")

    with pytest.raises(MammothValidationError, match="override_target_schema"):
        await client.appends.append(path, dataset_id=77, override_target_schema=True)

    assert [r["method"] for r in server.requests if r["method"] != "GET"] == []


async def test_finish_never_reports_zero_rows_when_the_batch_is_listed_but_the_count_is_stale(
    server: RecordingServer, client: MammothClient  # noqa: F811
) -> None:
    new_batch = {"id": 2, "name": "", "source": {"file_name": "orders.csv"}}
    _script(server, batches=[OLD_BATCH, new_batch], pending=[])

    report = await client.appends.finish(
        _plan(), ["orders.csv"], [900], wait_seconds=0.2, poll_seconds=0.01
    )

    # The batch is listed but the dataset still reads 6 rows: pending, not "0 rows added".
    assert report.get("append_pending") is True
    assert report["batch_ids"] == [2]


async def test_finish_keeps_polling_until_the_row_count_moves(
    server: RecordingServer, client: MammothClient  # noqa: F811
) -> None:
    new_batch = {"id": 2, "name": "", "source": {"file_name": "orders.csv"}}
    _script(server, batches=[OLD_BATCH, new_batch], pending=[])
    waiting = asyncio.create_task(
        client.appends.finish(_plan(), ["orders.csv"], [900], wait_seconds=5, poll_seconds=0.01)
    )
    await asyncio.sleep(0.15)
    _script(server, batches=[OLD_BATCH, new_batch], pending=[], rows=10)

    report = await waiting

    assert report["rows_after"] == 10
    assert report["rows_added"] == 4
    assert "append_pending" not in report


def _counted(batch_id: int, rows: int) -> dict[str, Any]:
    return {"id": batch_id, "name": "", "row_count": rows, "source": {"file_name": "orders.csv"}}


async def test_finish_settles_a_replace_with_the_same_row_count_without_waiting(
    server: RecordingServer, client: MammothClient  # noqa: F811
) -> None:
    _script(server, batches=[OLD_BATCH, _counted(2, 6)], pending=[], mode="replace")

    started = time.monotonic()
    report = await client.appends.finish(
        _plan("replace"), ["orders.csv"], [900], wait_seconds=5, poll_seconds=0.01
    )

    assert time.monotonic() - started < 2
    assert report["rows_added"] == 0
    assert report["rows_after"] == 6
    assert "append_pending" not in report


async def test_finish_settles_a_replace_without_batch_counts_after_one_more_read(
    server: RecordingServer, client: MammothClient  # noqa: F811
) -> None:
    new_batch = {"id": 2, "name": "", "source": {"file_name": "orders.csv"}}
    _script(server, batches=[OLD_BATCH, new_batch], pending=[], mode="replace")

    started = time.monotonic()
    report = await client.appends.finish(
        _plan("replace"), ["orders.csv"], [900], wait_seconds=5, poll_seconds=0.01
    )

    assert time.monotonic() - started < 2
    assert "append_pending" not in report
    assert report["batch_ids"] == [2]


async def test_finish_settles_a_zero_row_file_at_once(
    server: RecordingServer, client: MammothClient  # noqa: F811
) -> None:
    _script(server, batches=[OLD_BATCH, _counted(2, 0)], pending=[])

    started = time.monotonic()
    report = await client.appends.finish(
        _plan(), ["orders.csv"], [900], wait_seconds=5, poll_seconds=0.01
    )

    assert time.monotonic() - started < 2
    assert report["rows_added"] == 0
    assert "append_pending" not in report


async def test_finish_keeps_polling_an_add_whose_first_read_is_short_of_the_batch_count(
    server: RecordingServer, client: MammothClient  # noqa: F811
) -> None:
    _script(server, batches=[OLD_BATCH, _counted(2, 4)], pending=[])
    waiting = asyncio.create_task(
        client.appends.finish(_plan(), ["orders.csv"], [900], wait_seconds=5, poll_seconds=0.01)
    )
    await asyncio.sleep(0.15)
    _script(server, batches=[OLD_BATCH, _counted(2, 4)], pending=[], rows=10)

    report = await waiting

    assert report["rows_added"] == 4
    assert "append_pending" not in report


async def test_finish_keeps_polling_a_replace_while_the_dataset_holds_more_than_the_batch(
    server: RecordingServer, client: MammothClient  # noqa: F811
) -> None:
    # The batch has 6 rows but the dataset still reads 10: the old rows are not gone yet.
    # Replace needs exactly the batch's rows, so this must not settle on `rows >= batch`.
    _script(server, batches=[OLD_BATCH, _counted(2, 6)], pending=[], mode="replace", rows=10)

    report = await client.appends.finish(
        _plan("replace"), ["orders.csv"], [900], wait_seconds=0.3, poll_seconds=0.01
    )

    assert report.get("append_pending") is True


async def test_finish_reads_the_dataset_again_before_it_settles_a_replace_without_counts(
    server: RecordingServer, client: MammothClient  # noqa: F811
) -> None:
    new_batch = {"id": 2, "name": "", "source": {"file_name": "orders.csv"}}
    _script(server, batches=[OLD_BATCH, new_batch], pending=[], mode="replace")
    reads_before = len([r for r in server.requests if r["path"] == DATASET])

    report = await client.appends.finish(
        _plan("replace"), ["orders.csv"], [900], wait_seconds=5, poll_seconds=0.01
    )

    reads = len([r for r in server.requests if r["path"] == DATASET]) - reads_before
    assert "append_pending" not in report
    # One read sees the batch listed; a settle needs one more after it.
    assert reads >= 2


def _replaced_plan() -> dict[str, Any]:
    plan = _plan("replace")
    plan["mode_changed"] = True
    plan["update_method"]["previous_mode"] = "add"
    return plan


def _mode_writes(server: RecordingServer) -> list[Any]:
    return [
        r["body"]["patch"]["value"]["data_addition_mode"]
        for r in server.requests
        if r["method"] == "PATCH"
    ]


async def test_a_replace_upload_puts_the_old_mode_back_once_its_rows_land(
    server: RecordingServer, client: MammothClient  # noqa: F811
) -> None:
    # A307: a mode asked for applies to that upload only.
    _script(server, batches=[OLD_BATCH], pending=[], mode="replace")
    plan = _replaced_plan()
    report = await client.appends.put_mode_back(plan, {"update_method": plan["update_method"]})
    assert _mode_writes(server) == ["combine"]
    assert report["update_method"]["restored_to"] == "add"


async def test_a_pending_upload_keeps_its_mode_and_says_how_to_put_it_back(
    server: RecordingServer, client: MammothClient  # noqa: F811
) -> None:
    plan = _replaced_plan()
    report = await client.appends.put_mode_back(
        plan, {"update_method": plan["update_method"], "append_pending": True}
    )
    assert _mode_writes(server) == []
    kept = report["update_method"]["kept"]
    assert "not landed yet" in kept
    assert 'dataset update-method set 77 --input \'{"mode": "add"}\' --yes' in kept


async def test_an_upload_that_did_not_change_the_mode_writes_nothing(
    server: RecordingServer, client: MammothClient  # noqa: F811
) -> None:
    report = {"update_method": {"mode": "add"}}
    assert await client.appends.put_mode_back(_plan(), report) is report
    assert _mode_writes(server) == []
