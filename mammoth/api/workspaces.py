"""Workspaces API client for cross-workspace operations in Mammoth.

Covers workspace creation, invite acceptance, AI/LLM helpers scoped to a
workspace (expression checking, unified LLM tasks), split-testing segments,
app usage / storage breakdown reporting, and workspace-user management
(invite, remove, update role). This is a thin typed wrapper over the REST
endpoints — no confirmation prompts or business logic live here; that
belongs to callers (e.g. the CLI).

.. note::

    An existing, distinct sub-client ``mammoth.api.workspace.WorkspaceAPI``
    (singular) already covers single-workspace CRUD (get/update/delete/
    reactivate) and per-user detail lookups. This module is a separate,
    additional surface and does not replace it.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any
from urllib.parse import quote

from mammoth.exceptions import MammothValidationError

if TYPE_CHECKING:
    from mammoth.client import MammothClient

_list = list  # Alias to avoid shadowing by method name

# ── Validation error constants ────────────────────────────────────────────────

ERR_TOKEN_EMPTY = "`token` must be a non-empty string."
ERR_TASK_TYPE_EMPTY = "`task_type` must be a non-empty string."
ERR_USER_ID_POSITIVE = "`user_id` must be a positive integer, got {0}."
ERR_EMAIL_IDS_EMPTY = "`email_ids` must be a non-empty list of email addresses."
ERR_SEGMENT_PATCH_EMPTY = "`patch` must be a non-empty list of patch operations."
ERR_USER_PATCHES_EMPTY = "`patches` must be a non-empty list of patch operations."
ERR_INVITE_IDS_EMPTY = "`invite_ids` must be a non-empty list of invite ids."
ERR_INVITE_ID_POSITIVE = "invite ids must be positive integers, got {0!r}."
ERR_INVITE_ROLE_EMPTY = "`role` must be a non-empty string."
ERR_EMAIL_SHOW_INVALID = "`show` must be 'mine' or 'everyone', got {0!r}."
ERR_EMAIL_KIND_EMPTY = "`kind` must be a non-empty string."
ERR_EMAIL_KIND_CHANGE_EMPTY = "give at least one of `enabled`, `audience` or `frequency`."
ERR_EMAIL_AUDIENCE_INVALID = "`audience` must be one of creator, editors, everyone; got {0!r}."
ERR_EMAIL_FREQUENCY_INVALID = "`frequency` must be 'every' or 'daily', got {0!r}."
ERR_EMAIL_SOURCE_INVALID = (
    "`source` must be one of digest, alert, email_update, automation, retention; got {0!r}."
)
ERR_EMAIL_KEY_EMPTY = "`key` must be a non-empty string."
ERR_EMAIL_GROUP_EMPTY = "An email group needs a `name` and at least one email."
ERR_EMAIL_GROUP_CHANGE_EMPTY = "Give `name`, `emails` or both to change an email group."
ERR_EMAIL_GROUP_IDS_EMPTY = "`group_ids` must name at least one email group."

#: What the email-settings routes accept (mvc-service ``api.email_settings``).
EMAIL_SHOW_VALUES = ("mine", "everyone")
EMAIL_AUDIENCES = ("creator", "editors", "everyone")
EMAIL_FREQUENCIES = ("every", "daily")
EMAIL_SETUP_SOURCES = ("digest", "alert", "email_update", "automation", "retention")


class WorkspacesAPI:
    """Client for cross-workspace operations (invites, LLM tasks, usage
    reporting, split-test segments, and workspace-user management).

    Wired onto :class:`~mammoth.client.MammothClient` by the client itself;
    see the client's attribute docs for the exact access name.

    Example (assuming an ``api`` instance bound to a client)::

        await api.accept_invite("invite_token")
        await api.create({"name": "New workspace"})
        usage = await api.app_usage()
        await api.user_add(["a@example.com"])
    """

    def __init__(self, client: MammothClient) -> None:
        self._client = client

    def _ws(self) -> int:
        return self._client.workspace_id

    # ── Invites & creation ───────────────────────────────────────────────────

    async def accept_invite(self, token: str) -> dict[str, Any]:
        """Accept a pending workspace invite.

        Args:
            token: Non-empty invite token.

        Returns:
            Dict with the acceptance result.

        Raises:
            MammothValidationError: If ``token`` is empty.
        """
        if not token:
            raise MammothValidationError(ERR_TOKEN_EMPTY)
        return await self._client._request_json("POST", "/accept-invite", json={"token": token})

    async def create(self, body: dict[str, Any]) -> dict[str, Any]:
        """Create a new workspace.

        Args:
            body: Workspace creation payload (e.g. ``{"name": "..."}``).

        Returns:
            Dict with the created workspace info.
        """
        return await self._client._request_json("POST", "/workspaces", json=body)

    # ── AI / LLM helpers ─────────────────────────────────────────────────────

    async def check_expression(self, body: dict[str, Any]) -> dict[str, Any]:
        """Ask the AI assistant to check/validate an expression.

        Args:
            body: Check-expression request payload.

        Returns:
            Dict with the check result.
        """
        return await self._client._request_json(
            "POST", f"/workspaces/{self._ws()}/ai/check-expression", json=body
        )

    async def llm_task(self, task_type: str, params: dict[str, Any]) -> dict[str, Any]:
        """Submit a unified LLM task (rename columns, generate dataset, generate summary).

        Args:
            task_type: Task type — one of ``"rename_columns"``,
                ``"generate_dataset"``, ``"generate_summary"``.
            params: Task-specific parameter dict (shape depends on ``task_type``).

        Returns:
            Dict with the job response for the submitted LLM task.

        Raises:
            MammothValidationError: If ``task_type`` is empty.
        """
        if not task_type:
            raise MammothValidationError(ERR_TASK_TYPE_EMPTY)
        body = {"type": task_type, "params": params}
        return await self._client._request_json("POST", f"/workspaces/{self._ws()}/llm", json=body)

    # ── Reporting ────────────────────────────────────────────────────────────

    async def app_usage(self, fields: str | None = None) -> dict[str, Any]:
        """Get app usage stats for the workspace.

        Args:
            fields: Comma-separated list of fields to include.

        Returns:
            Dict with app usage details.
        """
        params: dict[str, Any] = {}
        if fields is not None:
            params["fields"] = fields
        return await self._client._request_json(
            "GET", f"/workspaces/{self._ws()}/app-usage", params=params or None
        )

    async def home_summary(self) -> dict[str, Any]:
        """Get the workspace Home read: usage snapshot, health issues, suggestions.

        The same deterministic read the Home screen shows; it is not a chat
        turn and changes nothing.

        Returns:
            Dict with ``usage_summary``, ``health_issues`` (each with
            ``issue_type``, ``severity``, ``occurrence_count`` and
            ``available_actions``) and ``suggestions``.
        """
        return await self._client._request_json("GET", f"/workspaces/{self._ws()}/home")

    async def storage_breakdown(
        self, limit: int | None = None, offset: int | None = None
    ) -> dict[str, Any]:
        """Get a breakdown of storage usage for the workspace.

        Args:
            limit: Maximum number of results.
            offset: Number of results to skip.

        Returns:
            Dict with the storage breakdown.
        """
        params: dict[str, Any] = {}
        if limit is not None:
            params["limit"] = limit
        if offset is not None:
            params["offset"] = offset
        return await self._client._request_json(
            "GET", f"/workspaces/{self._ws()}/storage-breakdown", params=params or None
        )

    # ── Split-test segments ──────────────────────────────────────────────────

    async def segment_list(self) -> dict[str, Any]:
        """List split-test segments for the workspace.

        Returns:
            Dict with the segments list.
        """
        return await self._client._request_json("GET", f"/workspaces/{self._ws()}/split-segments")

    async def segment_update(self, patch: _list[dict[str, Any]]) -> dict[str, Any]:
        """Update split-test segments via JSON-patch operations.

        Args:
            patch: Non-empty list of patch ops, each shaped like
                ``{"op": "add", "path": "segments", "value": "Beta"}``.

        Returns:
            Dict with the updated segments.

        Raises:
            MammothValidationError: If ``patch`` is empty.
        """
        if not patch:
            raise MammothValidationError(ERR_SEGMENT_PATCH_EMPTY)
        return await self._client._request_json(
            "PATCH",
            f"/workspaces/{self._ws()}/split-segments",
            json={"patch": patch},
        )

    # ── Workspace users ──────────────────────────────────────────────────────

    async def user_add(
        self,
        email_ids: _list[str],
        projects: _list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """Invite one or more users to the workspace.

        Args:
            email_ids: Non-empty list of email addresses to invite.
            projects: Optional list of ``{"project_id": int, "role": str}``
                dicts granting project-level roles to the invited users.

        Returns:
            Dict with the invite result.

        Raises:
            MammothValidationError: If ``email_ids`` is empty.
        """
        if not email_ids:
            raise MammothValidationError(ERR_EMAIL_IDS_EMPTY)
        invite: dict[str, Any] = {"email_ids": email_ids}
        if projects is not None:
            invite["projects"] = projects
        return await self._client._request_json(
            "POST",
            f"/workspaces/{self._ws()}/users",
            json={"invite": invite},
        )

    async def user_remove(self, user_id: int) -> dict[str, Any]:
        """Remove a single user from the workspace.

        Args:
            user_id: ID of the user (must be > 0).

        Returns:
            Dict with the removal result.

        Raises:
            MammothValidationError: If ``user_id`` is not a positive integer.
        """
        if user_id <= 0:
            raise MammothValidationError(ERR_USER_ID_POSITIVE.format(user_id))
        return await self._client._request_json(
            "DELETE", f"/workspaces/{self._ws()}/users/{user_id}"
        )

    async def user_remove_batch(
        self,
        ids: str | None = None,
        invite_ids: str | None = None,
    ) -> dict[str, Any]:
        """Remove multiple users and/or pending invites from the workspace.

        Args:
            ids: Comma-separated list of user IDs to remove.
            invite_ids: Comma-separated list of invite IDs to remove.

        Returns:
            Dict with the removal result.
        """
        params: dict[str, Any] = {}
        if ids is not None:
            params["ids"] = ids
        if invite_ids is not None:
            params["invite_ids"] = invite_ids
        return await self._client._request_json(
            "DELETE",
            f"/workspaces/{self._ws()}/users",
            params=params or None,
        )

    async def user_update_batch(self, patches: _list[dict[str, Any]]) -> dict[str, Any]:
        """Update workspace users via JSON-patch operations.

        Supports role changes, invite resend, and invite role removal, e.g.
        ``{"op": "replace", "path": "role", "value": "1,workspace_member"}``.

        Args:
            patches: Non-empty list of patch ops.

        Returns:
            Dict with the update result.

        Raises:
            MammothValidationError: If ``patches`` is empty.
        """
        if not patches:
            raise MammothValidationError(ERR_USER_PATCHES_EMPTY)
        return await self._client._request_json(
            "PATCH",
            f"/workspaces/{self._ws()}/users",
            json={"patches": patches},
        )

    # ── Workspace invites ────────────────────────────────────────────────────

    async def invite_list(self, project_id: int | None = None) -> dict[str, Any]:
        """List the workspace's pending invites, each with its invite id.

        ``GET /workspaces/{id}/users`` returns invites only when asked with
        ``invited=true``; the member list (``WorkspaceAPI.list_users``) never
        includes them.

        Args:
            project_id: Keep only invites that grant a role on this project.

        Returns:
            Dict ``{"invites": [...]}``; each invite has ``id``, ``email``,
            ``status``, ``role``, ``invited_at`` and ``user_roles``.
        """
        params: dict[str, Any] = {"invited": True, "limit": 1}
        if project_id is not None:
            params["project_id"] = project_id
        response = await self._client._request_json(
            "GET", f"/workspaces/{self._ws()}/users", params=params
        )
        return {"invites": response.get("invites") or []}

    async def invite_resend(self, invite_ids: _list[int]) -> dict[str, Any]:
        """Send the invitation email again for pending invites.

        Args:
            invite_ids: Non-empty list of invite ids (from :meth:`invite_list`).

        Returns:
            Dict with the update result.

        Raises:
            MammothValidationError: If ``invite_ids`` is empty.
        """
        return await self._invite_patch("command", "invite_resend", _invite_ids_csv(invite_ids))

    async def invite_revoke(self, invite_ids: _list[int]) -> dict[str, Any]:
        """Revoke pending invites (the invite row is kept, marked revoked).

        Args:
            invite_ids: Non-empty list of invite ids (from :meth:`invite_list`).

        Returns:
            Dict with the update result.

        Raises:
            MammothValidationError: If ``invite_ids`` is empty.
        """
        return await self._invite_patch("remove", "invite", _invite_ids_csv(invite_ids))

    async def invite_role_update(self, invite_id: int, role: str) -> dict[str, Any]:
        """Change the workspace role a pending invite will grant.

        Args:
            invite_id: Invite id (from :meth:`invite_list`).
            role: ``workspace_member``, ``workspace_admin``, ``workspace_owner``
                or ``workspace_guest``.

        Returns:
            Dict with the update result.

        Raises:
            MammothValidationError: If ``invite_id`` is not positive or ``role`` is empty.
        """
        if isinstance(invite_id, bool) or invite_id <= 0:
            raise MammothValidationError(ERR_INVITE_ID_POSITIVE.format(invite_id))
        if not role:
            raise MammothValidationError(ERR_INVITE_ROLE_EMPTY)
        return await self._invite_patch(
            "replace", "invite_role", {"invite_id": invite_id, "new_role": role}
        )

    async def invite_delete(self, invite_ids: _list[int]) -> dict[str, Any]:
        """Delete pending invites outright and free their seats.

        Args:
            invite_ids: Non-empty list of invite ids (from :meth:`invite_list`).

        Returns:
            Dict with the removal result.

        Raises:
            MammothValidationError: If ``invite_ids`` is empty.
        """
        return await self.user_remove_batch(invite_ids=_invite_ids_csv(invite_ids))

    # ── Email notifications (Settings > Emails) ──────────────────────────────

    async def email_settings_get(self, show: str | None = None) -> dict[str, Any]:
        """Read every automatic email the caller gets or set up.

        Args:
            show: ``"mine"`` (the default) lists the caller's own set-up emails;
                ``"everyone"`` lists every set-up email in the workspace and needs
                a workspace admin.

        Returns:
            Dict ``{is_admin, billing_email, kinds, setups}``. Each kind has ``key``,
            ``group``, ``required``, ``enabled`` (for the caller), ``workspace_enabled``
            (the workspace default), ``audience``, ``frequency`` and ``last_sent_at``;
            each set-up email has ``source``, ``key``, ``name``, ``enabled``,
            ``cadence``, ``recipients`` and its owner.

        Raises:
            MammothValidationError: If ``show`` is not ``mine`` or ``everyone``.
            MammothAPIError: If the API request fails (403 for ``everyone`` without admin).
        """
        params: dict[str, Any] | None = None
        if show is not None:
            if show not in EMAIL_SHOW_VALUES:
                raise MammothValidationError(ERR_EMAIL_SHOW_INVALID.format(show))
            params = {"show": show}
        return await self._client._request_json(
            "GET", f"/workspaces/{self._ws()}/email-settings", params=params
        )

    async def email_settings_kind_set(
        self,
        kind: str,
        enabled: bool | None = None,
        audience: str | None = None,
        frequency: str | None = None,
        for_workspace: bool = False,
    ) -> dict[str, Any]:
        """Switch one of Mammoth's own emails, for the caller or the workspace.

        Args:
            kind: The email kind's key, from :meth:`email_settings_get` (for example
                ``pipeline_failed``). Required kinds (billing, deletion warnings) cannot
                be switched off.
            enabled: Turn the email on or off.
            audience: Who gets it: ``creator``, ``editors`` or ``everyone``. Only pipeline
                and export failures take it; needs a workspace admin.
            frequency: ``every`` or ``daily``. Same restrictions as ``audience``.
            for_workspace: Change the workspace default instead of the caller's own
                switch. Needs a workspace admin.

        Returns:
            The caller's settings after the change, as :meth:`email_settings_get` returns.

        Raises:
            MammothValidationError: If nothing is given to change, or a value is not allowed.
            MammothAPIError: If the API request fails.
        """
        if not kind:
            raise MammothValidationError(ERR_EMAIL_KIND_EMPTY)
        if enabled is None and audience is None and frequency is None:
            raise MammothValidationError(ERR_EMAIL_KIND_CHANGE_EMPTY)
        if audience is not None and audience not in EMAIL_AUDIENCES:
            raise MammothValidationError(ERR_EMAIL_AUDIENCE_INVALID.format(audience))
        if frequency is not None and frequency not in EMAIL_FREQUENCIES:
            raise MammothValidationError(ERR_EMAIL_FREQUENCY_INVALID.format(frequency))
        body: dict[str, Any] = {"for_workspace": for_workspace}
        if enabled is not None:
            body["enabled"] = enabled
        if audience is not None:
            body["audience"] = audience
        if frequency is not None:
            body["frequency"] = frequency
        return await self._client._request_json(
            "PATCH",
            f"/workspaces/{self._ws()}/email-settings/kinds/{quote(kind, safe='')}",
            json=body,
        )

    async def email_settings_setup_set(
        self, source: str, key: str, enabled: bool
    ) -> dict[str, Any]:
        """Switch an email someone set up (a digest, alert, email update, automation or
        retention email) on or off.

        Args:
            source: One of ``digest``, ``alert``, ``email_update``, ``automation``,
                ``retention``; the ``source`` of a set-up email in :meth:`email_settings_get`.
            key: The set-up email's ``key``.
            enabled: True to send it, False to stop it.

        Returns:
            The caller's settings after the change, as :meth:`email_settings_get` returns.

        Raises:
            MammothValidationError: If ``source`` or ``key`` is not allowed.
            MammothAPIError: If the API request fails (403 unless the caller owns the
                email or is a workspace admin).
        """
        if source not in EMAIL_SETUP_SOURCES:
            raise MammothValidationError(ERR_EMAIL_SOURCE_INVALID.format(source))
        if not key:
            raise MammothValidationError(ERR_EMAIL_KEY_EMPTY)
        return await self._client._request_json(
            "PATCH",
            f"/workspaces/{self._ws()}/email-settings/setups/{source}/{quote(str(key), safe='')}",
            json={"enabled": enabled},
        )

    # ── Email groups (saved invite lists) ────────────────────────────────────

    async def email_group_list(self) -> dict[str, Any]:
        """List the workspace's email groups: saved lists of emails to invite together.

        Returns:
            Dict ``{items}``; each group has ``id``, ``name``, ``emails``, ``can_edit``,
            ``uses``, ``last_used_at`` and who made it.
        """
        return await self._client._request_json("GET", f"/workspaces/{self._ws()}/email-groups")

    async def email_group_create(self, name: str, emails: _list[str]) -> dict[str, Any]:
        """Save a list of emails as a group, to invite them together later.

        Args:
            name: The group's name.
            emails: The group's email addresses.

        Returns:
            The new group, as :meth:`email_group_list` lists it.

        Raises:
            MammothValidationError: If ``name`` or ``emails`` is empty.
        """
        if not name or not emails:
            raise MammothValidationError(ERR_EMAIL_GROUP_EMPTY)
        return await self._client._request_json(
            "POST",
            f"/workspaces/{self._ws()}/email-groups",
            json={"name": name, "emails": list(emails)},
        )

    async def email_group_update(
        self, group_id: int, name: str | None = None, emails: _list[str] | None = None
    ) -> dict[str, Any]:
        """Rename an email group or replace its emails.

        Only future invites change: nobody's access moves with the group.

        Args:
            group_id: The group's id, from :meth:`email_group_list`.
            name: The new name.
            emails: The full new list of emails.

        Returns:
            The group after the change.

        Raises:
            MammothValidationError: If neither ``name`` nor ``emails`` is given.
        """
        if name is None and emails is None:
            raise MammothValidationError(ERR_EMAIL_GROUP_CHANGE_EMPTY)
        body: dict[str, Any] = {}
        if name is not None:
            body["name"] = name
        if emails is not None:
            body["emails"] = list(emails)
        return await self._client._request_json(
            "PATCH", f"/workspaces/{self._ws()}/email-groups/{int(group_id)}", json=body
        )

    async def email_group_delete(self, group_id: int) -> dict[str, Any]:
        """Delete an email group. Invites already sent stay.

        Args:
            group_id: The group's id, from :meth:`email_group_list`.

        Returns:
            An empty dict (the server answers 204).
        """
        return await self._client._request_json(
            "DELETE", f"/workspaces/{self._ws()}/email-groups/{int(group_id)}"
        )

    async def email_group_mark_used(
        self, group_ids: _list[int], where: str | None = None
    ) -> dict[str, Any]:
        """Record that an invite used these email groups (it orders the groups by use).

        Args:
            group_ids: The groups the invite used.
            where: Where the invite was sent from, as free text.

        Returns:
            An empty dict (the server answers 204).

        Raises:
            MammothValidationError: If ``group_ids`` is empty.
        """
        if not group_ids:
            raise MammothValidationError(ERR_EMAIL_GROUP_IDS_EMPTY)
        body: dict[str, Any] = {"group_ids": [int(g) for g in group_ids]}
        if where is not None:
            body["where"] = where
        return await self._client._request_json(
            "POST", f"/workspaces/{self._ws()}/email-groups/used", json=body
        )

    async def _invite_patch(self, op: str, path: str, value: Any) -> dict[str, Any]:
        return await self.user_update_batch([{"op": op, "path": path, "value": value}])


def _invite_ids_csv(invite_ids: _list[int]) -> str:
    """Comma-separated invite ids, as the invite routes take them."""
    if not invite_ids:
        raise MammothValidationError(ERR_INVITE_IDS_EMPTY)
    for raw in invite_ids:
        if isinstance(raw, bool) or not str(raw).isdigit() or int(raw) <= 0:
            raise MammothValidationError(ERR_INVITE_ID_POSITIVE.format(raw))
    return ",".join(str(int(raw)) for raw in invite_ids)
