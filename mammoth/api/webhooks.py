"""
Webhooks API client for managing webhook datasets in Mammoth.

Webhook datasets are HTTP endpoints that receive data into the platform.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from ..exceptions import MammothValidationError
from ..models.webhooks import WebhookAddEvery, WebhookMode

if TYPE_CHECKING:
    from ..client import MammothClient

_list = list  # Alias to avoid shadowing by method name

ERR_WEBHOOK_ID_POSITIVE = "`webhook_id` must be a positive integer, got {0}."


class WebhooksAPI:
    """Client for managing webhook datasets.

    Access via client.webhooks:
        webhooks = client.webhooks.list()
        webhook = client.webhooks.create(name="My Webhook", mode=WebhookMode.REPLACE)
        client.webhooks.update(webhook_id, mode=WebhookMode.COMBINE)
        client.webhooks.delete(webhook_id)
        client.webhooks.send_data(webhook_uri, {"col1": "val1"})
    """

    def __init__(self, client: MammothClient) -> None:
        self._client = client

    def _ws(self) -> int:
        return self._client.workspace_id

    def _proj(self) -> int:
        proj = getattr(self._client, "project_id", None)
        if proj is None:
            raise ValueError("project_id must be set on the client using client.set_project_id()")
        return proj

    async def list(
        self,
        limit: int = 50,
        offset: int = 0,
    ) -> _list[dict[str, Any]]:
        """List webhook datasets.

        Args:
            limit: Maximum number of results to return.
            offset: Number of results to skip.

        Returns:
            List of webhook dicts.
        """
        params: dict[str, Any] = {"limit": limit, "offset": offset}
        response = await self._client._request_json(
            "GET",
            f"/workspaces/{self._ws()}/projects/{self._proj()}/webhooks",
            params=params,
        )
        return response.get("webhooks", response if isinstance(response, _list) else [])

    async def create(
        self,
        name: str = "Generic Webhook",
        mode: str | WebhookMode = "replace",
        folder_resource_id: str | None = None,
        origins: str = "*",
        is_secure: bool = False,
        add_every: str | WebhookAddEvery | None = None,
    ) -> dict[str, Any]:
        """Create a webhook dataset.

        Args:
            name: Name of the webhook.
            mode: Data ingestion mode — "replace" or "combine".
            folder_resource_id: Optional folder to place the webhook in.
            origins: Allowed CORS origins (default "*").
            is_secure: Whether to generate a secret for authentication.
            add_every: How often the rows waiting are added: ``every_5_min``, ``hourly``,
                ``daily`` or ``by_hand``. Left out, the server uses ``every_5_min``.

        Returns:
            Dict with created webhook info.
        """
        mode_str = mode.value if isinstance(mode, WebhookMode) else mode
        payload: dict[str, Any] = {
            "name": name,
            "mode": mode_str,
            "origins": origins,
            "is_secure": is_secure,
        }
        if folder_resource_id is not None:
            payload["folder_resource_id"] = folder_resource_id
        if add_every is not None:
            payload["add_every"] = (
                add_every.value if isinstance(add_every, WebhookAddEvery) else add_every
            )
        return await self._client._request_json(
            "POST",
            f"/workspaces/{self._ws()}/projects/{self._proj()}/webhooks",
            json=payload,
        )

    async def get(self, webhook_id: int) -> dict[str, Any]:
        """Get webhook details.

        Args:
            webhook_id: ID of the webhook.

        Returns:
            Dict with webhook details.
        """
        return await self._client._request_json(
            "GET",
            f"/workspaces/{self._ws()}/projects/{self._proj()}/webhooks/{webhook_id}",
        )

    async def update(
        self,
        webhook_id: int,
        mode: str | WebhookMode | None = None,
        origins: str | None = None,
        is_secure: bool | None = None,
        add_every: str | WebhookAddEvery | None = None,
        json_columns: bool | None = None,
    ) -> dict[str, Any]:
        """Update a webhook using JSON Patch format.

        Args:
            webhook_id: ID of the webhook.
            mode: New data ingestion mode.
            origins: New allowed CORS origins.
            is_secure: Whether the webhook requires a secret.
            add_every: How often the rows waiting are added to the dataset: ``every_5_min``,
                ``hourly``, ``daily`` or ``by_hand``. The server gives a new webhook
                ``every_5_min``; a webhook made before that setting existed reads ``daily``.
            json_columns: Whether the pushed JSON's keys become columns of the dataset's view.
                The server turns it on for a new webhook; an older one has it off.

        Returns:
            Dict with updated webhook info.
        """
        patch: _list[dict[str, Any]] = []
        if mode is not None:
            mode_str = mode.value if isinstance(mode, WebhookMode) else mode
            patch.append({"op": "replace", "path": "mode", "value": mode_str})
        if origins is not None:
            patch.append({"op": "replace", "path": "origins", "value": origins})
        if is_secure is not None:
            patch.append({"op": "replace", "path": "is_secure", "value": is_secure})
        if add_every is not None:
            every = add_every.value if isinstance(add_every, WebhookAddEvery) else add_every
            patch.append({"op": "replace", "path": "add_every", "value": every})
        if json_columns is not None:
            patch.append({"op": "replace", "path": "json_columns", "value": json_columns})
        return await self._client._request_json(
            "PATCH",
            f"/workspaces/{self._ws()}/projects/{self._proj()}/webhooks/{webhook_id}",
            json={"patch": patch},
        )

    async def deliveries(self, webhook_id: int) -> dict[str, Any]:
        """Read what reached a webhook: the last pushes taken or turned away.

        Sends ``GET .../webhooks/{webhook_id}/deliveries``. The log is short (the last 50
        pushes, kept 30 days) and is the way to find out why a sender's pushes do not
        arrive.

        Args:
            webhook_id: ID of the webhook.

        Returns:
            Dict with ``last_received_at``, ``today`` (``accepted`` and ``rejected``
            counts) and ``recent``: a list of ``{at, accepted, reason, preview, test}``.
            ``reason`` is ``wrong_secret`` or ``origin_not_allowed`` for a push turned away.
        """
        return await self._client._request_json(
            "GET",
            f"/workspaces/{self._ws()}/projects/{self._proj()}/webhooks/{webhook_id}/deliveries",
        )

    async def delete(self, webhook_id: int) -> dict[str, Any]:
        """Delete a webhook.

        Args:
            webhook_id: ID of the webhook.

        Returns:
            Dict with deletion result.
        """
        return await self._client._request_json(
            "DELETE",
            f"/workspaces/{self._ws()}/projects/{self._proj()}/webhooks/{webhook_id}",
        )

    async def send_data(self, webhook_uri: str, data: dict[str, Any]) -> dict[str, Any]:
        """Send data to a webhook via POST.

        Args:
            webhook_uri: The webhook URI path (e.g. "nHC1zIl97JzgDMopgcfpOgLV").
            data: Data payload to send.

        Returns:
            Dict with the API response.
        """
        return await self._client._request_json(
            "POST",
            f"/webhooks/data/{webhook_uri}",
            json=data,
        )

    async def send_data_get(
        self,
        webhook_uri: str,
        params: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Send data to a webhook via GET query parameters.

        Args:
            webhook_uri: The webhook URI path (e.g. "nHC1zIl97JzgDMopgcfpOgLV").
            params: Data as query parameters.

        Returns:
            Dict with the API response.
        """
        return await self._client._request_json(
            "GET",
            f"/webhooks/data/{webhook_uri}",
            params=params,
            # This compatibility route ingests data despite its GET wire
            # method.  A lost response therefore has an unknown outcome and
            # must not be treated as a replay-safe read.
            operation_effect="mutation",
        )

    async def test_row(self, webhook_id: int) -> dict[str, Any]:
        """Push a sample row to a webhook with its own secret, as a sender would.

        The row waits like any push. Refresh the dataset to add it now. It is counted in
        the webhook's recent deliveries, marked as a test.

        Args:
            webhook_id: ID of the webhook.

        Returns:
            Dict with ``last_received_at``, ``today`` (``accepted`` and ``rejected``
            counts) and ``recent`` (each ``accepted``, ``at``, ``preview``, ``reason``
            and ``test``).

        Raises:
            MammothValidationError: ``webhook_id`` is not positive.
        """
        if webhook_id <= 0:
            raise MammothValidationError(ERR_WEBHOOK_ID_POSITIVE.format(webhook_id))
        return await self._client._request_json(
            "POST",
            f"/workspaces/{self._ws()}/projects/{self._proj()}/webhooks/{webhook_id}/test-row",
        )
