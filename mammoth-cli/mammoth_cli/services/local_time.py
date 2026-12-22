"""Timestamps from the backend are naive UTC; show them with an explicit offset."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any


def local_time(stamp: Any) -> str | None:
    """A timestamp (UTC if it has no offset) as ISO in this machine's timezone."""
    if not isinstance(stamp, str):
        return None
    try:
        moment = datetime.fromisoformat(stamp)
    except ValueError:
        return stamp
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=UTC)
    return moment.astimezone().isoformat(timespec="seconds")


def as_utc(value: Any) -> datetime | None:
    """A backend timestamp as an aware datetime.

    Args:
        value: An ISO timestamp string; one without an offset is UTC.

    Returns:
        The moment with its offset, or None when ``value`` is missing or not a timestamp.
    """
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=UTC)


def utc_time(stamp: Any) -> str | None:
    """A backend timestamp as ISO-8601 UTC ending in ``Z``.

    Args:
        stamp: An ISO timestamp string; one without an offset is UTC.

    Returns:
        The same moment in UTC, or None when ``stamp`` is missing or not a timestamp.
    """
    moment = as_utc(stamp)
    return moment.astimezone(UTC).isoformat().replace("+00:00", "Z") if moment else None
