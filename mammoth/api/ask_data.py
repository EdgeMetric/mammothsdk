"""The caller's data for Ask, Explore files and canvases."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from mammoth.client import MammothClient


class AskDataAPI:
    """The caller's data for Ask, Explore files and canvases.

    Also shared chats, alerts and scheduled reports.

    Access via ``client.ask_data``.
    """

    def __init__(self, client: MammothClient) -> None:
        self._client = client
