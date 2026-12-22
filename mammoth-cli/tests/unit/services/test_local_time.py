"""Backend timestamps shown in UTC."""

from __future__ import annotations

import pytest

from mammoth_cli.services.local_time import utc_time


@pytest.mark.parametrize(
    ("stamp", "expected"),
    [
        ("2026-12-22T10:00:00", "2026-12-22T10:00:00Z"),
        ("2026-12-22T10:00:00.250000Z", "2026-12-22T10:00:00.250000Z"),
        ("2026-12-22T15:30:00+05:30", "2026-12-22T10:00:00Z"),
        ("not a time", None),
        ("", None),
        (None, None),
        (1766397600, None),
    ],
)
def test_utc_time(stamp: object, expected: str | None) -> None:
    assert utc_time(stamp) == expected
