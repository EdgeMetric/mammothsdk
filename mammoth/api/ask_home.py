"""The caller's own Ask home."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from mammoth.client import MammothClient


class AskHomeAPI:
    """The caller's own Ask home.

    The Today page and its asks, My agent, pins, offers, menus and rules.

    Access via ``client.ask_home``.
    """

    def __init__(self, client: MammothClient) -> None:
        self._client = client
