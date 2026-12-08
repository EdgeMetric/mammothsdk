"""Ask rooms (the API calls a room a preset), for owners and builders."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from mammoth.client import MammothClient


class AskRoomsAPI:
    """Ask rooms (the API calls a room a preset), for owners and builders.

    Room setup, dashboards, menus, rules, alerts, invites and tests.

    Access via ``client.ask_rooms``.
    """

    def __init__(self, client: MammothClient) -> None:
        self._client = client
