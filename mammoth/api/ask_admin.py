"""Ask analytics, announcements and the assistant."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from mammoth.client import MammothClient


class AskAdminAPI:
    """Ask analytics, announcements and the assistant.

    Also verified answers, usage and Slack, mostly for workspace managers.

    Access via ``client.ask_admin``.
    """

    def __init__(self, client: MammothClient) -> None:
        self._client = client
