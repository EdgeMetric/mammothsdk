"""Ask topics, people in rooms, grants and the room data map."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from mammoth.client import MammothClient


class AskPeopleAPI:
    """Ask topics, people in rooms, grants and the room data map.

    Access via ``client.ask_people``.
    """

    def __init__(self, client: MammothClient) -> None:
        self._client = client
