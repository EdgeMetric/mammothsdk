"""Say so when a new grant's ``can_download`` is not what the caller asked for.

``agent access grant give`` with a ``room_id`` takes the room's own download setting in
place of ``can_download``, and the server may also hold it back for the workspace. The
call still succeeds, so a caller who asked for no downloads would get downloads with no
word of it (mammothsdk#516). One read of the grants shows what was kept.
"""

from __future__ import annotations

from typing import Any

from mammoth_cli.errors.envelope import CliError

GRANTS_LIST_SYMBOL = "mammoth.api.agents.AgentsAPI.access_grants_list"


def with_download_check(service: Any, kwargs: dict[str, Any], data: Any) -> Any:
    """Add ``download_check`` to a grant-give result when ``can_download`` was not kept.

    The check reads the grants list once and compares each new grant's ``can_download``
    with the request's. Its ``notes`` reach ``verify.warnings``. A request that left
    ``can_download`` out, a result with no new grant, or a list that cannot be read adds
    nothing: the grant is already made, so the check never fails the command.

    Args:
        service: The open session service.
        kwargs: The arguments the grant was given with (``can_download``, ``room_id``).
        data: The grant-give result (``grants`` holds the new grant ids).

    Returns:
        ``data`` with a ``download_check`` entry when a new grant reads back with another
        ``can_download`` than the request; otherwise ``data`` unchanged.
    """
    requested = kwargs.get("can_download")
    if not isinstance(requested, bool):
        return data
    result = data.model_dump(mode="json") if hasattr(data, "model_dump") else data
    if not isinstance(result, dict):
        return data
    new_ids = [grant for grant in result.get("grants") or [] if isinstance(grant, int)]
    if not new_ids:
        return data
    try:
        rows = service.call(GRANTS_LIST_SYMBOL)
    except CliError:
        return data
    if not isinstance(rows, list):
        return data
    kept = [
        row["can_download"]
        for row in rows
        if isinstance(row, dict)
        and row.get("id") in new_ids
        and isinstance(row.get("can_download"), bool)
        and row["can_download"] != requested
    ]
    if not kept:
        return data
    note = download_note(requested, kept[0], kwargs.get("room_id"))
    return {
        **result,
        "download_check": {"requested": requested, "granted": kept[0], "notes": [note]},
    }


def download_note(requested: bool, granted: bool, room_id: Any) -> str:
    """Word the warning for a ``can_download`` the server did not keep.

    Args:
        requested: The ``can_download`` the caller sent.
        granted: The ``can_download`` the new grant reads back with.
        room_id: The room the people were invited into, or ``None``.

    Returns:
        One sentence saying what applied instead.
    """
    if room_id is not None:
        allows = "allowed" if granted else "held back"
        return (
            f"can_download ignored: downloads are {allows} for this grant; room {room_id}'s"
            " setting and the workspace's downloads switch apply, not the request"
        )
    return (
        f"can_download not kept: asked for {str(requested).lower()}, "
        f"the grant reads back {str(granted).lower()}"
    )
