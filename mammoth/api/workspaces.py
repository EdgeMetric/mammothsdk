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

import warnings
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
WARN_SEGMENTS_REMOVED = (
    "The server no longer has split-test segments (/split-segments answers 404 since Split.io "
    "was removed); segment_list and segment_update will be removed."
)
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
ERR_ROLE_NAME_EMPTY = "`name` must be a non-empty string."
ERR_ROLE_SCOPE_INVALID = "The role scope must be 'workspace' or 'project', got {0!r}."
ERR_ROLE_CHANGE_EMPTY = "Give `name`, `description` or `capabilities` to change a role."
ERR_VIEW_TEMPLATE_NAME_EMPTY = "A view template needs a non-empty `name`."
ERR_VIEW_TEMPLATE_VISIBILITY = "`visibility` must be 'workspace' or 'private', got {0!r}."
ERR_JOIN_DECISION_INVALID = "`decision` must be 'let_in' or 'decline', got {0!r}."

#: What the email-settings routes accept (mvc-service ``api.email_settings``).
EMAIL_SHOW_VALUES = ("mine", "everyone")
EMAIL_AUDIENCES = ("creator", "editors", "everyone")
EMAIL_FREQUENCIES = ("every", "daily")
EMAIL_SETUP_SOURCES = ("digest", "alert", "email_update", "automation", "retention")
ROLE_SCOPES = ("workspace", "project")
VIEW_TEMPLATE_VISIBILITIES = ("workspace", "private")
JOIN_REQUEST_DECISIONS = ("let_in", "decline")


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

    async def accept_invite(self, token: str, landing_path: str | None = None) -> dict[str, Any]:
        """Accept a pending workspace invite.

        Args:
            token: Non-empty invite token.
            landing_path: Where a new account's one-time sign-in link lands, e.g.
                ``/workspaces/12/agent``. Without it no link is made.

        Returns:
            Dict with the acceptance result; ``login_url`` holds the one-time sign-in
            link when ``landing_path`` was given for a new account.

        Raises:
            MammothValidationError: If ``token`` is empty.
        """
        if not token:
            raise MammothValidationError(ERR_TOKEN_EMPTY)
        body: dict[str, Any] = {"token": token}
        if landing_path:
            body["landing_path"] = landing_path
        return await self._client._request_json("POST", "/accept-invite", json=body)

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

        Deprecated: the server removed split-test segments, so this call answers 404.

        Returns:
            Dict with the segments list.
        """
        warnings.warn(WARN_SEGMENTS_REMOVED, DeprecationWarning, stacklevel=2)
        return await self._client._request_json("GET", f"/workspaces/{self._ws()}/split-segments")

    async def segment_update(self, patch: _list[dict[str, Any]]) -> dict[str, Any]:
        """Update split-test segments via JSON-patch operations.

        Deprecated: the server removed split-test segments, so this call answers 404.

        Args:
            patch: Non-empty list of patch ops, each shaped like
                ``{"op": "add", "path": "segments", "value": "Beta"}``.

        Returns:
            Dict with the updated segments.

        Raises:
            MammothValidationError: If ``patch`` is empty.
        """
        warnings.warn(WARN_SEGMENTS_REMOVED, DeprecationWarning, stacklevel=2)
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

    # ── Custom roles ─────────────────────────────────────────────────────────

    async def role_list(
        self, role_scope: str | None = None, fields: str | None = None
    ) -> dict[str, Any]:
        """List the workspace's roles: the system roles and its custom ones.

        Args:
            role_scope: Only roles of this scope: ``"workspace"`` or ``"project"``.
            fields: Comma-separated fields to return (default
                ``id,name,description,is_system,scope_resource_id,scope``).

        Returns:
            Dict ``{roles}``; each role has ``id``, ``name``, ``description``,
            ``is_system``, ``scope`` and, when asked for, ``capabilities``.

        Raises:
            MammothValidationError: If ``role_scope`` is not ``workspace`` or ``project``.
        """
        if role_scope is not None and role_scope not in ROLE_SCOPES:
            raise MammothValidationError(ERR_ROLE_SCOPE_INVALID.format(role_scope))
        params: dict[str, Any] = {}
        if role_scope is not None:
            params["role_scope"] = role_scope
        if fields is not None:
            params["fields"] = fields
        return await self._client._request_json(
            "GET", f"/workspaces/{self._ws()}/roles", params=params or None
        )

    async def role_create(
        self,
        name: str,
        scope: str,
        description: str | None = None,
        capabilities: _list[str] | None = None,
    ) -> dict[str, Any]:
        """Create a custom role. Needs the ``create_custom_roles`` capability.

        Args:
            name: The role's name (1 to 50 characters).
            scope: ``"workspace"`` or ``"project"``: where the role applies.
            description: What the role is for.
            capabilities: The capabilities the role grants, such as ``get_activity_log``.
                Which ones are allowed depends on ``scope``.

        Returns:
            The new role.

        Raises:
            MammothValidationError: If ``name`` is empty or ``scope`` is not
                ``workspace`` or ``project``.
        """
        if not name:
            raise MammothValidationError(ERR_ROLE_NAME_EMPTY)
        if scope not in ROLE_SCOPES:
            raise MammothValidationError(ERR_ROLE_SCOPE_INVALID.format(scope))
        body: dict[str, Any] = {"name": name, "scope": scope}
        if description is not None:
            body["description"] = description
        if capabilities is not None:
            body["capabilities"] = list(capabilities)
        return await self._client._request_json(
            "POST", f"/workspaces/{self._ws()}/roles", json=body
        )

    async def role_update(
        self,
        role_id: int,
        name: str | None = None,
        description: str | None = None,
        capabilities: _list[str] | None = None,
    ) -> dict[str, Any]:
        """Change a custom role's name, description or capabilities.

        Needs the ``update_custom_roles`` capability. Only fields you pass change.

        Args:
            role_id: The role's id, from :meth:`role_list`.
            name: The new name.
            description: The new description (``""`` clears it).
            capabilities: The full new list of capabilities.

        Returns:
            The role after the change.

        Raises:
            MammothValidationError: If no field to change is given.
        """
        patches: _list[dict[str, Any]] = []
        for path, value in (
            ("name", name),
            ("description", description),
            ("capabilities", None if capabilities is None else list(capabilities)),
        ):
            if value is not None:
                patches.append({"op": "replace", "path": path, "value": value})
        if not patches:
            raise MammothValidationError(ERR_ROLE_CHANGE_EMPTY)
        return await self._client._request_json(
            "PATCH", f"/workspaces/{self._ws()}/roles/{int(role_id)}", json={"patches": patches}
        )

    async def role_delete(self, role_id: int) -> dict[str, Any]:
        """Delete a custom role and the permissions it granted.

        Needs the ``delete_custom_roles`` capability.

        Args:
            role_id: The role's id, from :meth:`role_list`.

        Returns:
            An empty dict (the server answers 204).
        """
        return await self._client._request_json(
            "DELETE", f"/workspaces/{self._ws()}/roles/{int(role_id)}"
        )

    # ── View templates (saved pipeline steps) ────────────────────────────────

    async def view_template_list(self, dataview_id: int | None = None) -> dict[str, Any]:
        """List the view templates the caller can use: the workspace's and their own private ones.

        Args:
            dataview_id: A view to fit the templates to. Each template then carries how many
                of its columns that view has, and the best fit comes first.

        Returns:
            Dict ``{items}``; each template has ``id``, ``name``, ``columns``, ``joins``,
            ``visibility``, ``can_edit``, ``fit`` and who made it.
        """
        params = {"dataview_id": int(dataview_id)} if dataview_id is not None else None
        return await self._client._request_json(
            "GET", f"/workspaces/{self._ws()}/view-templates", params=params
        )

    async def view_template_get(self, template_id: int) -> dict[str, Any]:
        """Read one view template with its config (the saved steps).

        Args:
            template_id: The template's id, from :meth:`view_template_list`.

        Returns:
            The template, with ``config``.
        """
        return await self._client._request_json(
            "GET", f"/workspaces/{self._ws()}/view-templates/{int(template_id)}"
        )

    async def view_template_create(
        self,
        name: str,
        dataview_id: int | None = None,
        version_id: int | None = None,
        config: dict[str, Any] | None = None,
        visibility: str | None = None,
    ) -> dict[str, Any]:
        """Save steps as a view template.

        Give ``dataview_id`` to save the view's current steps, ``dataview_id`` and
        ``version_id`` to save a saved version of it, or ``config`` to save an imported file.

        Args:
            name: The template's name (1 to 120 characters).
            dataview_id: The view whose steps to save.
            version_id: A saved version of that view.
            config: A template config, as read from another template.
            visibility: ``"workspace"`` (the default) or ``"private"`` (only the caller).

        Returns:
            The new template.

        Raises:
            MammothValidationError: If ``name`` is empty or ``visibility`` is unknown.
        """
        if not name:
            raise MammothValidationError(ERR_VIEW_TEMPLATE_NAME_EMPTY)
        if visibility is not None and visibility not in VIEW_TEMPLATE_VISIBILITIES:
            raise MammothValidationError(ERR_VIEW_TEMPLATE_VISIBILITY.format(visibility))
        body: dict[str, Any] = {"name": name}
        if dataview_id is not None:
            body["dataview_id"] = int(dataview_id)
        if version_id is not None:
            body["version_id"] = int(version_id)
        if config is not None:
            body["config"] = config
        if visibility is not None:
            body["visibility"] = visibility
        return await self._client._request_json(
            "POST", f"/workspaces/{self._ws()}/view-templates", json=body
        )

    async def view_template_delete(self, template_id: int) -> dict[str, Any]:
        """Delete a view template. Views it was applied to keep their steps.

        Args:
            template_id: The template's id, from :meth:`view_template_list`.

        Returns:
            An empty dict (the server answers 204).
        """
        return await self._client._request_json(
            "DELETE", f"/workspaces/{self._ws()}/view-templates/{int(template_id)}"
        )

    async def view_template_check(
        self,
        dataview_id: int,
        template_id: int | None = None,
        config: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Check how a template's columns and joins would land on a view. Changes nothing.

        Give ``template_id`` or ``config`` to name the template.

        Args:
            dataview_id: The view to check against.
            template_id: A saved template, from :meth:`view_template_list`.
            config: A template config, instead of a saved template.

        Returns:
            Dict with ``columns`` (each with its ``match`` in the view and whether it is
            ``exact`` or ``close``), ``joins``, ``join_options`` and ``created_columns``.
        """
        body: dict[str, Any] = {"dataview_id": int(dataview_id)}
        if template_id is not None:
            body["template_id"] = int(template_id)
        if config is not None:
            body["config"] = config
        return await self._client._request_json(
            "POST", f"/workspaces/{self._ws()}/view-templates/check", json=body
        )

    async def view_template_apply(
        self,
        dataview_id: int,
        template_id: int | None = None,
        config: dict[str, Any] | None = None,
        columns: dict[str, str] | None = None,
        joins: dict[str, int] | None = None,
    ) -> dict[str, Any]:
        """Add a template's steps to the end of a view. Starts an async job.

        Run :meth:`view_template_check` first to see the picks the template needs.

        Args:
            dataview_id: The view to add the steps to.
            template_id: A saved template, from :meth:`view_template_list`.
            config: A template config, instead of a saved template.
            columns: The view column to use for each template column, by name.
            joins: The view (its ``dataview_id``) to use for each template join, by ref.

        Returns:
            Dict with the ``job``; poll it with the jobs API.
        """
        body: dict[str, Any] = {"dataview_id": int(dataview_id)}
        if template_id is not None:
            body["template_id"] = int(template_id)
        if config is not None:
            body["config"] = config
        if columns is not None:
            body["columns"] = dict(columns)
        if joins is not None:
            body["joins"] = {ref: int(view) for ref, view in joins.items()}
        return await self._client._request_json(
            "POST", f"/workspaces/{self._ws()}/view-templates/apply", json=body
        )

    # ── Join requests (people asking to join) ────────────────────────────────

    async def join_request_list(self) -> dict[str, Any]:
        """List the people asking to join the workspace, newest first. Owners and admins only.

        Returns:
            Dict ``{join_requests}``; each has ``id``, ``created_at`` and the ``user``
            (``id``, ``name``, ``email``). Answered requests are not listed.
        """
        return await self._client._request_json("GET", f"/workspaces/{self._ws()}/join-requests")

    async def join_request_settings_get(self) -> dict[str, Any]:
        """Read whether people at the company may ask to join the workspace.

        Returns:
            Dict ``{enabled}``.
        """
        return await self._client._request_json(
            "GET", f"/workspaces/{self._ws()}/join-requests/settings"
        )

    async def join_request_settings_set(self, enabled: bool) -> dict[str, Any]:
        """Turn asking to join on or off for the workspace.

        Args:
            enabled: True lets people ask to join; False stops new requests.

        Returns:
            Dict ``{enabled}``, as it is now.
        """
        return await self._client._request_json(
            "PUT",
            f"/workspaces/{self._ws()}/join-requests/settings",
            json={"enabled": bool(enabled)},
        )

    async def join_request_decide(self, join_request_id: int, decision: str) -> dict[str, Any]:
        """Let a person in or decline them. The first answer counts for every admin.

        Letting in adds the person as a member and emails them. A second answer to the same
        request is refused with a 409.

        Args:
            join_request_id: The request's id, from :meth:`join_request_list`.
            decision: ``"let_in"`` or ``"decline"``.

        Returns:
            Dict ``{id, status}``.

        Raises:
            MammothValidationError: If ``decision`` is not ``let_in`` or ``decline``.
        """
        if decision not in JOIN_REQUEST_DECISIONS:
            raise MammothValidationError(ERR_JOIN_DECISION_INVALID.format(decision))
        return await self._client._request_json(
            "POST",
            f"/workspaces/{self._ws()}/join-requests/{int(join_request_id)}/decision",
            json={"decision": decision},
        )

    # ── AI settings, what the workspace built, own project ───────────────────

    async def ai_get(self) -> dict[str, Any]:
        """Read the workspace's AI settings. Any member can read them.

        Only Mammoth sets the mode (through the support route).

        Returns:
            Dict with ``mode`` (``on``, ``off`` or ``locked_off``), ``changed_by``,
            ``changed_at``, ``ai_steps`` (what turning AI off would stop), the 30-day
            request and people counts and ``digest_recipients``.
        """
        return await self._client._request_json("GET", f"/workspaces/{self._ws()}/ai")

    async def built_summary(self) -> dict[str, Any]:
        """Count what the workspace has built across all its projects.

        Returns:
            Dict ``{dashboards, workflows, tables}``.
        """
        return await self._client._request_json("GET", f"/workspaces/{self._ws()}/built-summary")

    async def own_project(self) -> dict[str, Any]:
        """Give the caller a project of their own, when they hold none in the workspace.

        Does nothing for guests or for members who already hold a project.

        Returns:
            Dict ``{created, project_id}``.
        """
        return await self._client._request_json("POST", f"/workspaces/{self._ws()}/own-project")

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
