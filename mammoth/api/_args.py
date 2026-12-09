"""Argument checks shared by the API sub-clients."""

from __future__ import annotations

from typing import Any
from urllib.parse import quote

from mammoth.exceptions import MammothValidationError

ERR_POSITIVE_ID = "`{0}` must be a positive integer, got {1!r}."
ERR_PATH_ID = "`{0}` must be a non-empty string, got {1!r}."
ERR_DOT_SEGMENT = "`{0}` cannot be {1!r}: it would name the route above it."


def given(**fields: Any) -> dict[str, Any]:
    """Keep only the fields that were given.

    Args:
        **fields: Field names and values.

    Returns:
        The fields whose value is not None.
    """
    return {key: value for key, value in fields.items() if value is not None}


def positive_id(name: str, value: Any) -> int:
    """Check that an id is a positive integer.

    Args:
        name: The argument's name, for the error message.
        value: The id.

    Returns:
        The id.

    Raises:
        MammothValidationError: If the id is not a positive integer (a bool is not one).
    """
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise MammothValidationError(ERR_POSITIVE_ID.format(name, value))
    return value


def path_id(name: str, value: Any) -> str:
    """Check that a string id is not blank and quote it as one URL path segment.

    Args:
        name: The argument's name, for the error message.
        value: The id.

    Returns:
        The id, percent-encoded for use inside a path.

    Raises:
        MammothValidationError: If the id is not a non-blank string, or is ``.`` or ``..``
            (left as they are by quoting, then collapsed by the HTTP client).
    """
    if not isinstance(value, str) or not value.strip():
        raise MammothValidationError(ERR_PATH_ID.format(name, value))
    if value in {".", ".."}:
        raise MammothValidationError(ERR_DOT_SEGMENT.format(name, value))
    return quote(value, safe="")
