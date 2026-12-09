"""User Profile API client for managing user profiles in Mammoth."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from ..exceptions import MammothValidationError

if TYPE_CHECKING:
    from ..client import MammothClient

ERR_CODE_EMPTY = "`code` must be a non-empty string."
ERR_ADDRESS_EMPTY = "`address` must be a non-empty email address."


class UserProfileAPI:
    """Client for managing user profile and settings.

    Access via client.user_profile::

        profile = await client.user_profile.get()
        await client.user_profile.update(first_name="New Name")
    """

    def __init__(self, client: MammothClient) -> None:
        self._client = client

    async def get(self) -> dict[str, Any]:
        """Get current user profile.

        Returns:
            Dict with user profile information.
        """
        return await self._client._request_json("GET", "/self")

    async def update(
        self, *, first_name: str | None = None, last_name: str | None = None
    ) -> dict[str, Any]:
        """Update the current user's own display name.

        The endpoint (``PATCH /self``) takes a JSON-Patch-shaped body
        (``{"patch": [{"op": "replace", "path": ..., "value": ...}]}``), not a
        flat field dict, so this builds that envelope from the given name
        parts. There is no ``email`` path on this endpoint's accepted
        ``path`` values (``first_name``, ``last_name``, ``password``,
        ``mfa``) -- an email change is out of scope here.

        Args:
            first_name: New first name.
            last_name: New last name.

        Returns:
            Dict with the updated profile.

        Raises:
            MammothValidationError: Neither ``first_name`` nor ``last_name``
                was given.
        """
        operations = [
            {"op": "replace", "path": path, "value": value}
            for path, value in (("first_name", first_name), ("last_name", last_name))
            if value is not None
        ]
        if not operations:
            raise MammothValidationError("Provide first_name and/or last_name to update.")
        return await self._client._request_json("PATCH", "/self", json={"patch": operations})

    async def get_preferences(self) -> dict[str, Any]:
        """Get user preferences.

        Returns:
            Dict with user preferences.
        """
        return await self._client._request_json("GET", "/preferences")

    async def update_preferences(
        self, patch: list[dict[str, Any]] | None = None, **prefs: Any
    ) -> dict[str, Any]:
        """Update user preferences.

        The route takes ``{"patch": [{"op": "replace", "path": ..., "value": ...}]}``
        where ``path`` is a dot-separated preference path rooted at ``GLOBAL``
        or ``WORKSPACE_PREFERENCES`` (for example
        ``GLOBAL.PREFERENCES.TOP_TABS``). Keyword arguments are turned into
        ``replace`` operations on the given path.

        Args:
            patch: Explicit patch operations.
            **prefs: ``path=value`` shortcuts, each becoming a ``replace``.

        Returns:
            Dict with updated preferences.
        """
        operations = list(patch or [])
        operations.extend(
            {"op": "replace", "path": path, "value": value} for path, value in prefs.items()
        )
        if not operations:
            raise MammothValidationError("Provide `patch` operations or path=value preferences.")
        return await self._client._request_json("PATCH", "/preferences", json={"patch": operations})

    async def connected_apps(self) -> dict[str, Any]:
        """List the apps the signed-in user has authorised.

        Returns:
            Dict ``{"result": [...]}``; each entry has ``id`` (the grant id that
            :meth:`revoke_connected_app` takes), ``client_name``, ``workspace_id``,
            ``project_id`` (None means all projects) and ``created_at``.
        """
        return await self._client._request_json("GET", "/self/oauth-grants")

    async def revoke_connected_app(self, oauth_grant_id: int) -> dict[str, Any]:
        """Disconnect one authorised app, so its tokens stop working.

        Args:
            oauth_grant_id: ID of the grant, as listed by :meth:`connected_apps`.

        Returns:
            Empty dict on success (the server answers 204).
        """
        return await self._client._request_json("DELETE", f"/self/oauth-grants/{oauth_grant_id}")

    # ── Agent email (the agent answers the person's mail) ────────────────────

    async def agent_email_get(self) -> dict[str, Any]:
        """Read the caller's linked email addresses and where the agent answers them.

        Returns:
            Dict with ``inbound_address`` (where to send mail), ``addresses`` (each with
            ``address`` and ``linked_at``), ``pending`` addresses waiting for a link code,
            and the ``workspace_id``/``workspace_name`` and ``project_id``/``project_name``
            the agent answers in.
        """
        return await self._client._request_json("GET", "/self/agent-email")

    async def agent_email_workspace_set(
        self, workspace_id: int, project_id: int | None = None
    ) -> dict[str, Any]:
        """Answer the caller's mail in another workspace and project.

        Args:
            workspace_id: The workspace the agent answers in.
            project_id: The project in it. Leave out to let the server pick.

        Returns:
            The caller's agent-email profile, as :meth:`agent_email_get` reads it.
        """
        body: dict[str, Any] = {"workspace_id": int(workspace_id)}
        if project_id is not None:
            body["project_id"] = int(project_id)
        return await self._client._request_json("PATCH", "/self/agent-email", json=body)

    async def agent_email_address_add(self, address: str) -> dict[str, Any]:
        """Email a link code to another address of the caller's.

        The address is linked once the code is confirmed with :meth:`agent_email_link`.

        Args:
            address: The email address to link.

        Returns:
            Dict ``{sent}``.

        Raises:
            MammothValidationError: If ``address`` is empty.
        """
        if not address:
            raise MammothValidationError(ERR_ADDRESS_EMPTY)
        return await self._client._request_json(
            "POST", "/self/agent-email/addresses", json={"address": address}
        )

    async def agent_email_link_preview(self, code: str) -> dict[str, Any]:
        """Show what following a link code would do. Changes nothing.

        Args:
            code: The link code from the email.

        Returns:
            Dict ``{valid, address, held, reason}``; ``reason`` is ``expired``, ``used`` or
            ``other_user`` when the code is not valid.

        Raises:
            MammothValidationError: If ``code`` is empty.
        """
        if not code:
            raise MammothValidationError(ERR_CODE_EMPTY)
        return await self._client._request_json(
            "POST", "/self/agent-email/link-preview", json={"code": code}
        )

    async def agent_email_link(
        self, code: str, workspace_id: int, project_id: int | None = None
    ) -> dict[str, Any]:
        """Link the code's address, answering in the workspace and project picked.

        Args:
            code: The link code from the email.
            workspace_id: The workspace the agent answers this address in.
            project_id: The project in it. Leave out to let the server pick.

        Returns:
            The caller's agent-email profile, as :meth:`agent_email_get` reads it.

        Raises:
            MammothValidationError: If ``code`` is empty.
        """
        if not code:
            raise MammothValidationError(ERR_CODE_EMPTY)
        body: dict[str, Any] = {"code": code, "workspace_id": int(workspace_id)}
        if project_id is not None:
            body["project_id"] = int(project_id)
        return await self._client._request_json("POST", "/self/agent-email/link", json=body)

    async def agent_email_unlink(self, address: str) -> dict[str, Any]:
        """Stop answering mail from one of the caller's addresses.

        Args:
            address: A linked address, from :meth:`agent_email_get`.

        Returns:
            The caller's agent-email profile after the change.

        Raises:
            MammothValidationError: If ``address`` is empty.
        """
        if not address:
            raise MammothValidationError(ERR_ADDRESS_EMPTY)
        return await self._client._request_json(
            "POST", "/self/agent-email/unlink", json={"address": address}
        )

    async def agent_email_ask_get(self) -> dict[str, Any]:
        """Read which workspace the caller's mail to ask@ is answered in.

        Returns:
            Dict with ``address``, ``chosen``, ``workspace_id`` and the ``workspaces`` to
            pick from (each with ``id``, ``name`` and ``rooms``).
        """
        return await self._client._request_json("GET", "/self/agent-email/ask")

    async def agent_email_ask_set(self, workspace_id: int) -> dict[str, Any]:
        """Answer the caller's new mail to ask@ in another workspace.

        Args:
            workspace_id: The workspace to answer in, from :meth:`agent_email_ask_get`.

        Returns:
            The ask@ home, as :meth:`agent_email_ask_get` reads it.
        """
        return await self._client._request_json(
            "PUT", "/self/agent-email/ask", json={"workspace_id": int(workspace_id)}
        )

    async def agent_email_signer_preview(self, code: str) -> dict[str, Any]:
        """Show the held mail a company-signed email code would answer. Changes nothing.

        Args:
            code: The code from the confirmation email.

        Returns:
            Dict ``{valid, address, subject, received_at, reason}``.

        Raises:
            MammothValidationError: If ``code`` is empty.
        """
        if not code:
            raise MammothValidationError(ERR_CODE_EMPTY)
        return await self._client._request_json(
            "POST", "/self/agent-email/signer-preview", json={"code": code}
        )

    async def agent_email_signer_confirm(self, code: str, yes: bool) -> dict[str, Any]:
        """Confirm (or deny) that held company-signed mail was the caller's.

        Args:
            code: The code from the confirmation email.
            yes: True confirms the mail was theirs; False denies it.

        Returns:
            Dict ``{confirmed}``.

        Raises:
            MammothValidationError: If ``code`` is empty.
        """
        if not code:
            raise MammothValidationError(ERR_CODE_EMPTY)
        return await self._client._request_json(
            "POST", "/self/agent-email/signer", json={"code": code, "yes": bool(yes)}
        )

    # ── Joining a workspace at the caller's company ──────────────────────────

    async def join_suggestion_get(self) -> dict[str, Any]:
        """Read the workspace at the caller's company they may ask to join.

        The server never names the workspace or its members.

        Returns:
            Dict ``{domain, people, request}`` (``request`` is the pending ask, if any), or an
            empty dict when there is nothing to offer (the server answers 204).
        """
        return await self._client._request_json("GET", "/self/join-suggestion")

    async def join_request_create(self) -> dict[str, Any]:
        """Ask the workspace from :meth:`join_suggestion_get` to let the caller in.

        Safe to repeat: a pending request is returned as it is. Fails with 404 when there is
        nothing to offer.

        Returns:
            Dict ``{id, status}``.
        """
        return await self._client._request_json("POST", "/self/join-requests")

    async def verification_email_send(self) -> dict[str, Any]:
        """Send the email-confirmation link again, at most once a minute.

        Returns:
            Dict ``{status}``: ``sent``, or ``already_confirmed`` when nothing was sent.
        """
        return await self._client._request_json("POST", "/self/verification-email")
