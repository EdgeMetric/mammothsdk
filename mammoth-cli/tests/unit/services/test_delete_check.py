"""The shared table of gone codes and the 403 rule, on plain data (no service, no fakes)."""

from __future__ import annotations

from typing import Any

import pytest
from mammoth.exceptions import MammothAPIError

from mammoth_cli.errors.envelope import EXIT_API, EXIT_AUTH, EXIT_NOT_FOUND, CliError
from mammoth_cli.services.delete_check import (
    _RECHECK_ATTEMPTS,
    GONE_BACKEND_CODES,
    _is_forbidden,
    _is_gone,
    _is_removing,
    _still_there,
    ensure_deleted,
    listed_ids,
)
from mammoth_cli.services.mapping import map_sdk_exception
from mammoth_cli.services.testing import FakeMammothService


def _forbidden() -> CliError:
    return CliError(
        code="authorization_required",
        message="denied",
        exit_status=EXIT_AUTH,
        details={"status_code": 403},
    )


def test_the_table_covers_automation_and_dashboard_codes() -> None:
    assert GONE_BACKEND_CODES["4AUTO005"][0] == "automation"
    assert GONE_BACKEND_CODES["4DASH001"][0] == "dashboard"
    assert GONE_BACKEND_CODES["4DSET001"][0] == "dataset"


@pytest.mark.parametrize("backend_code", sorted(GONE_BACKEND_CODES))
def test_a_gone_backend_code_reads_back_as_deleted(backend_code: str) -> None:
    error = CliError(
        code="api_error", message="x", exit_status=EXIT_API, details={"backend_code": backend_code}
    )
    assert _is_gone(error)


def test_a_403_is_gone_only_when_the_caller_vouches_for_it() -> None:
    assert _is_gone(_forbidden(), forbidden_means_gone=True)
    assert not _is_gone(_forbidden())
    assert not _is_gone(_forbidden(), forbidden_means_gone=False)


def test_the_generic_permission_code_follows_the_same_rule() -> None:
    error = CliError(
        code="permission_denied",
        message="no",
        exit_status=EXIT_AUTH,
        details={"backend_code": "4PERM002"},
    )
    assert _is_gone(error, forbidden_means_gone=True)
    assert not _is_gone(error)


def test_a_not_found_error_maps_to_the_same_code_the_read_back_accepts() -> None:
    error = map_sdk_exception(
        MammothAPIError(
            "Bad Request",
            status_code=400,
            method="GET",
            operation_state="failed",
            response_body={"error_code": "4AUTO005", "message": "No automation found"},
        )
    )
    assert error.code == "resource_not_found" and error.exit_status == EXIT_NOT_FOUND
    assert _is_gone(error)


@pytest.mark.parametrize(
    "record",
    [
        {"id": 7, "status": "trashed"},
        {"id": 7, "is_trashed": True},
        {"automation": {"id": 7, "deleted": True}},
        {},
    ],
)
def test_a_trashed_or_empty_read_counts_as_deleted(record: dict[str, Any]) -> None:
    assert not _still_there(record, 7)


def test_a_live_record_is_still_there() -> None:
    assert _still_there({"id": 7, "status": "active"}, 7)


def test_listed_ids_reads_the_ids_of_a_list_response_as_text() -> None:
    assert listed_ids({"datasets": [{"id": 7}, {"id": "8"}, {"name": "x"}]}, "datasets") == {
        "7",
        "8",
    }
    assert listed_ids({}, "datasets") == set()
    assert listed_ids("nope", "datasets") == set()


def test_a_deleting_record_is_removing_and_not_yet_gone() -> None:
    assert _is_removing({"id": 7, "status": "Deleting"})
    assert _still_there({"id": 7, "status": "deleting"}, 7)
    assert not _is_removing({"id": 7, "status": "ready"})


_READ = "mammoth.api.dashboards.DashboardsAPI.get"


def _read_back_error(*, edge: bool) -> CliError:
    """What the read-back raises for a 403, mapped from the SDK error as the service does.

    Args:
        edge: True for the CDN's own page (the SDK marks it ``gateway_reply``); False for the
            API's JSON 403.

    Returns:
        The mapped error.
    """
    return map_sdk_exception(
        MammothAPIError(
            "forbidden",
            status_code=403,
            method="GET",
            operation_state="failed",
            details={"gateway_reply": True, "edge": "cloudfront", "elapsed_ms": 4} if edge else {},
            response_body={} if edge else {"detail": "forbidden"},
        )
    )


def test_a_403_page_from_the_edge_is_neither_forbidden_nor_gone() -> None:
    edge = _read_back_error(edge=True)

    assert edge.details["status_code"] == 403
    assert not _is_forbidden(edge)
    assert not _is_gone(edge, forbidden_means_gone=True)


def test_the_apis_json_403_is_still_forbidden_and_gone_when_the_caller_vouches() -> None:
    refused = _read_back_error(edge=False)

    assert _is_forbidden(refused)
    assert _is_gone(refused, forbidden_means_gone=True)
    assert not _is_gone(refused)


def test_a_delete_read_back_the_edge_blocked_is_unverified_not_deleted(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Even for a caller that vouches for a 403 (``dashboard delete``): the edge's page proves
    nothing, so the read-back is repeated, and when every one is blocked the delete is
    reported as not verified."""
    monkeypatch.setattr("mammoth_cli.services.delete_check.time.sleep", lambda _s: None)
    service = FakeMammothService()
    service.responses[_READ] = _read_back_error(edge=True)

    with pytest.raises(CliError) as excinfo:
        ensure_deleted(
            service,
            noun="dashboard",
            resource_id=7,
            read_symbol=_READ,
            read_kwargs={"dashboard_id": 7},
            responses=({},),
            forbidden_means_gone=True,
        )

    error = excinfo.value
    assert error.code == "delete_unverified"
    assert error.details["deleted"] is None
    assert error.details["gateway_reply"] is True
    assert "network edge" in error.message
    assert "permission" not in error.message and "refused (403)" not in error.message
    assert service.calls == [_READ] * _RECHECK_ATTEMPTS


def test_a_read_back_the_edge_blocked_once_is_read_again(monkeypatch: pytest.MonkeyPatch) -> None:
    """A read seconds after an edge block usually gets through: its answer decides."""
    monkeypatch.setattr("mammoth_cli.services.delete_check.time.sleep", lambda _s: None)
    gone = map_sdk_exception(
        MammothAPIError(
            "Not Found",
            status_code=404,
            method="GET",
            operation_state="failed",
            response_body={"message": "No dashboard found"},
        )
    )
    answers = iter([_read_back_error(edge=True), gone])

    def read(_log: object) -> None:
        raise next(answers)

    service = FakeMammothService()
    service.responses[_READ] = read

    ensure_deleted(
        service,
        noun="dashboard",
        resource_id=7,
        read_symbol=_READ,
        read_kwargs={"dashboard_id": 7},
        responses=({},),
    )

    assert service.calls == [_READ, _READ]


def test_a_delete_read_back_the_api_refused_with_json_is_gone_when_the_caller_vouches() -> None:
    service = FakeMammothService()
    service.responses[_READ] = _read_back_error(edge=False)

    ensure_deleted(
        service,
        noun="dashboard",
        resource_id=7,
        read_symbol=_READ,
        read_kwargs={"dashboard_id": 7},
        responses=({},),
        forbidden_means_gone=True,
    )
