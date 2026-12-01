"""Handlers for the ``workspace`` command family.

None of these commands are project-scoped: every handler resolves an
authenticated service and dispatches to the public SDK method named by the
command's reviewed manifest ``sdk_symbol``, using the generic
:meth:`~mammoth_cli.services.protocol.MammothService.call` seam. A handful of
commands target a single, specific workspace (``get``, ``delete``,
``reactivate``, ``update``); for those, the workspace id comes from the first
CLI positional when given, and is otherwise left unset so the SDK falls back
to the client's own workspace. All other required fields (tokens, bodies,
patch lists, email lists) come from the strict ``--input`` document.
"""

from __future__ import annotations

import dataclasses
from typing import Any

from mammoth_cli.commands.dashboard.generated import generated_dashboard
from mammoth_cli.commands.registry import HandlerResult
from mammoth_cli.errors.envelope import (
    CODE_INVALID_ARGUMENT,
    CODE_MISSING_ARGUMENT,
    CODE_MISSING_FIELD,
    CODE_OUTCOME_UNKNOWN,
    CODE_SDK_SYMBOL_UNRESOLVED,
    EXIT_USAGE,
    CliError,
)
from mammoth_cli.manifest.loader import command_by_id
from mammoth_cli.output.normalize import Revealed, normalize
from mammoth_cli.runtime.confirm import (
    POLICY_CONFIRM_TARGET,
    POLICY_PROMPT_OR_YES,
    POLICY_YES_ALWAYS,
    enforce_confirmation,
)
from mammoth_cli.runtime.invocation import Invocation
from mammoth_cli.runtime.session import open_service


def _symbol(invocation: Invocation) -> str:
    """Return the reviewed backing SDK symbol for this command."""
    record = command_by_id(invocation.command_id)
    if record is None or not record.get("sdk_symbol"):
        raise CliError(
            code=CODE_SDK_SYMBOL_UNRESOLVED,
            message=f"No SDK symbol is recorded for '{invocation.command_id}'.",
            exit_status=EXIT_USAGE,
        )
    return str(record["sdk_symbol"])


def _string_positional(invocation: Invocation) -> str | None:
    """Return the first positional argument, or None if absent."""
    return invocation.extra_args[0] if invocation.extra_args else None


def _require_string_positional(invocation: Invocation, name: str) -> str:
    """Return the first positional argument, or raise a usage error."""
    value = _string_positional(invocation)
    if not value:
        raise CliError(
            code=CODE_MISSING_ARGUMENT,
            message=f"This command requires a {name} argument.",
            exit_status=EXIT_USAGE,
            hint=f"Pass the {name} as a positional argument.",
        )
    return value


def _int_positional(invocation: Invocation, name: str) -> int | None:
    """Parse the first positional argument as an int, or return None if absent."""
    if not invocation.extra_args:
        return None
    raw = invocation.extra_args[0]
    try:
        return int(raw)
    except ValueError as exc:
        raise CliError(
            code=CODE_INVALID_ARGUMENT,
            message=f"The {name} argument '{raw}' is not an integer.",
            exit_status=EXIT_USAGE,
        ) from exc


def _require_int_positional(invocation: Invocation, name: str) -> int:
    """Parse the first positional argument as an int, or raise a usage error."""
    value = _int_positional(invocation, name)
    if value is None:
        raise CliError(
            code=CODE_MISSING_ARGUMENT,
            message=f"This command requires a {name} argument.",
            exit_status=EXIT_USAGE,
            hint=f"Pass the {name} as a positional argument.",
        )
    return value


def _require_field(document: dict[str, Any] | None, field: str) -> Any:
    """Return a required field from the ``--input`` document, or raise usage."""
    if document is None or field not in document:
        raise CliError(
            code=CODE_MISSING_FIELD,
            message=f"This command requires the '{field}' input field.",
            exit_status=EXIT_USAGE,
            hint=f"Pass it via --input, for example: --input '{{\"{field}\": ...}}'.",
        )
    return document[field]


def _forward_optional(
    document: dict[str, Any], kwargs: dict[str, Any], fields: tuple[str, ...]
) -> None:
    """Copy each present field from ``document`` into ``kwargs`` under the same name."""
    for field in fields:
        if field in document:
            kwargs[field] = document[field]


def _meta(invocation: Invocation, workspace_id: int) -> dict[str, Any]:
    """Build the common envelope metadata for a workspace command (no project scope)."""
    return {
        "profile": invocation.profile,
        "workspace_id": workspace_id,
        "project_id": None,
    }


def workspace_accept_invite(invocation: Invocation) -> HandlerResult:
    """Accept a pending workspace invite using a token from ``--input``."""
    document = invocation.load_input()
    token = _require_field(document, "token")
    with open_service(invocation) as (service, auth):
        data = service.call(_symbol(invocation), token=token)
    return data, _meta(invocation, auth.workspace_id)


def workspace_app_usage(invocation: Invocation) -> HandlerResult:
    """Report app usage stats for the current workspace."""
    document = invocation.load_input() or {}
    kwargs: dict[str, Any] = {}
    _forward_optional(document, kwargs, ("fields",))
    with open_service(invocation) as (service, auth):
        data = service.call(_symbol(invocation), **kwargs)
    return data, _meta(invocation, auth.workspace_id)


def workspace_home(invocation: Invocation) -> HandlerResult:
    """Read the Home summary: usage snapshot, health issues and suggestions."""
    with open_service(invocation) as (service, auth):
        data = service.call(_symbol(invocation))
    return data, _meta(invocation, auth.workspace_id)


def workspace_check_expression(invocation: Invocation) -> HandlerResult:
    """Ask the AI assistant to check an expression. Payload comes from ``--input``."""
    document = invocation.load_input()
    body = _require_field(document, "body")
    with open_service(invocation) as (service, auth):
        data = service.call(_symbol(invocation), body=body)
    return data, _meta(invocation, auth.workspace_id)


def workspace_create(invocation: Invocation) -> HandlerResult:
    """Create a new workspace. Payload comes from the ``body`` input field."""
    document = invocation.load_input()
    body = _require_field(document, "body")
    with open_service(invocation) as (service, auth):
        data = service.call(_symbol(invocation), body=body)
    return data, _meta(invocation, auth.workspace_id)


def workspace_delete(invocation: Invocation) -> HandlerResult:
    """Delete a workspace. High-impact: ``--yes --confirm WORKSPACE_ID``."""
    explicit = _int_positional(invocation, "workspace id")
    with open_service(invocation) as (service, auth):
        target_id = explicit if explicit is not None else auth.workspace_id
        enforce_confirmation(
            invocation,
            policy=POLICY_CONFIRM_TARGET,
            action=f"delete workspace {target_id}",
            target=str(target_id),
        )
        kwargs: dict[str, Any] = {}
        if explicit is not None:
            kwargs["workspace_id"] = explicit
        data = service.call(_symbol(invocation), **kwargs)
    return data, _meta(invocation, auth.workspace_id)


def workspace_get(invocation: Invocation) -> HandlerResult:
    """Get one workspace by id (positional), or the client's own workspace.

    ``--input`` may name the ``fields`` to return, as ``workspace list`` takes them.
    """
    explicit = _int_positional(invocation, "workspace id")
    document = invocation.load_input() or {}
    kwargs: dict[str, Any] = {}
    if explicit is not None:
        kwargs["workspace_id"] = explicit
    if document.get("fields") is not None:
        kwargs["fields"] = str(document["fields"])
    with open_service(invocation) as (service, auth):
        data = service.call(_symbol(invocation), **kwargs)
    return data, _meta(invocation, auth.workspace_id)


def workspace_list(invocation: Invocation) -> HandlerResult:
    """List accessible workspaces."""
    document = invocation.load_input() or {}
    kwargs: dict[str, Any] = {"limit": int(document.get("limit", 100))}
    if document.get("fields") is not None:
        kwargs["fields"] = str(document["fields"])
    with open_service(invocation) as (service, auth):
        data = service.call(_symbol(invocation), **kwargs)
    return data, _meta(invocation, auth.workspace_id)


def workspace_llm_task(invocation: Invocation) -> HandlerResult:
    """Submit a unified LLM task. ``task_type`` and ``params`` come from ``--input``."""
    document = invocation.load_input()
    task_type = _require_field(document, "task_type")
    params = _require_field(document, "params")
    with open_service(invocation) as (service, auth):
        data = service.call(_symbol(invocation), task_type=task_type, params=params)
    return data, _meta(invocation, auth.workspace_id)


def workspace_oauth_client_create(invocation: Invocation) -> HandlerResult:
    """Create an OAuth client through the generated path, revealing its secret.

    The API returns ``client_secret`` exactly once; masking it would make a
    confidential client unusable, so the result is shown unredacted, the same
    way ``client-app create`` shows its token.
    """
    data, meta = generated_dashboard(invocation)
    return Revealed(normalize(data, redact_secrets=False)), meta


def workspace_reactivate(invocation: Invocation) -> HandlerResult:
    """Reactivate a deactivated workspace. High-impact: ``--yes --confirm WORKSPACE_ID``."""
    explicit = _int_positional(invocation, "workspace id")
    with open_service(invocation) as (service, auth):
        target_id = explicit if explicit is not None else auth.workspace_id
        enforce_confirmation(
            invocation,
            policy=POLICY_CONFIRM_TARGET,
            action=f"reactivate workspace {target_id}",
            target=str(target_id),
        )
        kwargs: dict[str, Any] = {}
        if explicit is not None:
            kwargs["workspace_id"] = explicit
        data = service.call(_symbol(invocation), **kwargs)
    return data, _meta(invocation, auth.workspace_id)


def workspace_segment_list(invocation: Invocation) -> HandlerResult:
    """List split-test segments for the workspace."""
    with open_service(invocation) as (service, auth):
        data = service.call(_symbol(invocation))
    return data, _meta(invocation, auth.workspace_id)


def workspace_segment_update(invocation: Invocation) -> HandlerResult:
    """Update split-test segments. ``patch`` comes from ``--input``."""
    document = invocation.load_input()
    patch = _require_field(document, "patch")
    with open_service(invocation) as (service, auth):
        data = service.call(_symbol(invocation), patch=patch)
    return data, _meta(invocation, auth.workspace_id)


def workspace_storage_breakdown(invocation: Invocation) -> HandlerResult:
    """Report a breakdown of storage usage for the workspace."""
    document = invocation.load_input() or {}
    kwargs: dict[str, Any] = {}
    _forward_optional(document, kwargs, ("limit", "offset"))
    with open_service(invocation) as (service, auth):
        data = service.call(_symbol(invocation), **kwargs)
    return data, _meta(invocation, auth.workspace_id)


def workspace_export_hosts_get(invocation: Invocation) -> HandlerResult:
    """Read the hosts this workspace's custom export destinations may send to."""
    with open_service(invocation) as (service, auth):
        data = service.call(_symbol(invocation))
    return data, _meta(invocation, auth.workspace_id)


def workspace_export_hosts_set(invocation: Invocation) -> HandlerResult:
    """Set the hosts custom export destinations may send to. High-impact: always needs ``--yes``.

    ``restricted`` (true: only ``hosts`` are allowed; false: any host is) and ``hosts`` come
    from ``--input``. The whole policy is replaced, so read it first with
    ``workspace export-hosts get``. Workspace admins only.
    """
    document = invocation.load_input()
    restricted = _require_field(document, "restricted")
    kwargs: dict[str, Any] = {"restricted": restricted}
    assert document is not None
    _forward_optional(document, kwargs, ("hosts",))
    with open_service(invocation) as (service, auth):
        enforce_confirmation(
            invocation,
            policy=POLICY_YES_ALWAYS,
            action=f"set the export host policy of workspace {auth.workspace_id}",
        )
        data = service.call(_symbol(invocation), **kwargs)
    return data, _meta(invocation, auth.workspace_id)


def workspace_email_settings_get(invocation: Invocation) -> HandlerResult:
    """Read the automatic emails you get or set up. ``show: everyone`` (admins) lists all.

    The answer lists each kind of Mammoth email (``kinds``: whether you and the workspace
    get it) and each email someone set up (``setups``: digests, alerts, email updates,
    automation and retention emails, with their recipients).
    """
    document = invocation.load_input() or {}
    kwargs: dict[str, Any] = {}
    _forward_optional(document, kwargs, ("show",))
    with open_service(invocation) as (service, auth):
        data = service.call(_symbol(invocation), **kwargs)
    return data, _meta(invocation, auth.workspace_id)


def workspace_email_settings_kind_set(invocation: Invocation) -> HandlerResult:
    """Switch one of Mammoth's emails (kind is the positional) for you or the workspace.

    ``enabled``, ``audience`` and ``frequency`` come from ``--input``. Your own switch asks
    first (or takes ``--yes``); ``for_workspace: true`` changes the default for everyone,
    needs a workspace admin and always needs ``--yes``.
    """
    kind = _require_string_positional(invocation, "email kind")
    document = invocation.load_input()
    if not document or not {"enabled", "audience", "frequency"} & document.keys():
        raise CliError(
            code=CODE_MISSING_FIELD,
            message="This command needs at least one of 'enabled', 'audience' or 'frequency'.",
            exit_status=EXIT_USAGE,
            hint="Pass it via --input, for example: --input '{\"enabled\": false}'.",
        )
    kwargs: dict[str, Any] = {"kind": kind}
    _forward_optional(document, kwargs, ("enabled", "audience", "frequency", "for_workspace"))
    for_workspace = kwargs.get("for_workspace") is True
    with open_service(invocation) as (service, auth):
        enforce_confirmation(
            invocation,
            policy=POLICY_YES_ALWAYS if for_workspace else POLICY_PROMPT_OR_YES,
            action=(
                f"change the workspace default of the '{kind}' email for everyone"
                if for_workspace
                else f"change your '{kind}' email setting"
            ),
        )
        data = service.call(_symbol(invocation), **kwargs)
    return data, _meta(invocation, auth.workspace_id)


def workspace_email_settings_setup_set(invocation: Invocation) -> HandlerResult:
    """Switch an email someone set up on or off: ``SOURCE KEY`` are the positionals.

    ``enabled`` (true or false) comes from ``--input``. Only the email's owner or a
    workspace admin can do it. Asks first, or takes ``--yes``.
    """
    if len(invocation.extra_args) < 2:
        raise CliError(
            code=CODE_MISSING_ARGUMENT,
            message="This command requires a source and a key argument.",
            exit_status=EXIT_USAGE,
            hint="Pass them as in `mammoth workspace email-settings setup set digest 12`; "
            "`mammoth workspace email-settings get` lists each email's source and key.",
        )
    source, key = invocation.extra_args[0], invocation.extra_args[1]
    document = invocation.load_input()
    enabled = _require_field(document, "enabled")
    with open_service(invocation) as (service, auth):
        enforce_confirmation(
            invocation,
            policy=POLICY_PROMPT_OR_YES,
            action=f"switch the {source} email {key} {'on' if enabled else 'off'}",
        )
        data = service.call(_symbol(invocation), source=source, key=key, enabled=enabled)
    return data, _meta(invocation, auth.workspace_id)


def workspace_update(invocation: Invocation) -> HandlerResult:
    """Patch workspace settings. High-impact: ``--yes --confirm WORKSPACE_ID``."""
    explicit = _int_positional(invocation, "workspace id")
    document = invocation.load_input()
    patches = _require_field(document, "patches")
    with open_service(invocation) as (service, auth):
        target_id = explicit if explicit is not None else auth.workspace_id
        enforce_confirmation(
            invocation,
            policy=POLICY_CONFIRM_TARGET,
            action=f"update workspace {target_id}",
            target=str(target_id),
        )
        kwargs: dict[str, Any] = {"patches": patches}
        if explicit is not None:
            kwargs["workspace_id"] = explicit
        data = service.call(_symbol(invocation), **kwargs)
    return data, _meta(invocation, auth.workspace_id)


def workspace_user_add(invocation: Invocation) -> HandlerResult:
    """Invite one or more users to the workspace. High-impact: ``--yes``."""
    document = invocation.load_input()
    email_ids = _require_field(document, "email_ids")
    kwargs: dict[str, Any] = {"email_ids": email_ids}
    assert document is not None
    _forward_optional(document, kwargs, ("projects",))
    enforce_confirmation(
        invocation, policy=POLICY_YES_ALWAYS, action=f"invite {email_ids} to the workspace"
    )
    with open_service(invocation) as (service, auth):
        try:
            data = service.call(_symbol(invocation), **kwargs)
        except CliError as error:
            if error.code not in _INVITE_UNSETTLED_CODES:
                raise
            raise _settle_invites(service, error, email_ids) from error
    return data, _meta(invocation, auth.workspace_id)


#: Error codes after which some invites may already have been sent: the server invites
#: as many addresses as it has seats before it fails on the rest.
_INVITE_UNSETTLED_CODES = frozenset({"conflict", CODE_OUTCOME_UNKNOWN})

_INVITE_LIST_SYMBOL = "mammoth.api.workspaces.WorkspacesAPI.invite_list"


def _settle_invites(service: Any, error: CliError, email_ids: object) -> CliError:
    """The error of a failed ``workspace user add``, saying which invites are pending.

    A refused or lost invite request does not prove nothing was sent, so the pending
    invites are read back once and compared with the requested addresses.

    Args:
        service: The open service.
        error: The error the invite call raised.
        email_ids: The requested addresses, as given in ``--input``.

    Returns:
        The same error with a message and details naming the invites that are pending and
        those that are not; the original error when the pending invites cannot be read.
    """
    requested = [str(email) for email in email_ids] if isinstance(email_ids, list) else []
    try:
        listed = service.call(_INVITE_LIST_SYMBOL)
    except CliError:
        return error
    invites = listed.get("invites") if isinstance(listed, dict) else None
    if not requested or not isinstance(invites, list):
        return error
    pending_emails = {
        str(invite.get("email", "")).lower() for invite in invites if isinstance(invite, dict)
    }
    sent = [email for email in requested if email.lower() in pending_emails]
    missing = [email for email in requested if email.lower() not in pending_emails]
    note = (
        f"{len(sent)} of {len(requested)} invites are pending after this request failed "
        f"({error.message}). They were sent and not rolled back; {len(missing)} were not sent."
    )
    return dataclasses.replace(
        error,
        message=note,
        hint=(
            "Run `mammoth workspace invite list` to see the pending invites. Invite only the "
            "addresses in `not_invited` once the workspace has seats for them."
        ),
        details={**error.details, "invited_pending": sent, "not_invited": missing},
        recovery_commands=["mammoth workspace invite list"],
    )


def workspace_user_get(invocation: Invocation) -> HandlerResult:
    """Get one workspace user by id (positional), in the client's own workspace."""
    user_id = _require_string_positional(invocation, "user id")
    with open_service(invocation) as (service, auth):
        data = service.call(_symbol(invocation), user_id=user_id)
    return data, _meta(invocation, auth.workspace_id)


#: The backend field set that includes each user's roles and status.
_USER_LIST_FIELDS = "__full"


def workspace_user_list(invocation: Invocation) -> HandlerResult:
    """List users in the client's own workspace, with their roles and status.

    Asks for the backend's ``__full`` field set unless ``--input`` names another,
    so each user carries ``user_roles`` and ``status``. An explicit ``--project``
    keeps only that project's members (a saved default project does not).
    """
    document = invocation.load_input() or {}
    kwargs: dict[str, Any] = {"fields": _USER_LIST_FIELDS}
    _forward_optional(document, kwargs, ("fields",))
    if invocation.project is not None:
        kwargs["project_id"] = invocation.project
    with open_service(invocation) as (service, auth):
        data = service.call(_symbol(invocation), **kwargs)
    return data, _meta(invocation, auth.workspace_id)


def workspace_user_remove(invocation: Invocation) -> HandlerResult:
    """Remove a single user from the workspace. Prompt or ``--yes`` required."""
    user_id = _require_int_positional(invocation, "user id")
    enforce_confirmation(
        invocation,
        policy=POLICY_PROMPT_OR_YES,
        action=f"remove user {user_id} from the workspace",
    )
    with open_service(invocation) as (service, auth):
        data = service.call(_symbol(invocation), user_id=user_id)
    return data, _meta(invocation, auth.workspace_id)


def workspace_user_remove_batch(invocation: Invocation) -> HandlerResult:
    """Remove several users and/or pending invites. Prompt or ``--yes`` required."""
    document = invocation.load_input() or {}
    kwargs: dict[str, Any] = {}
    _forward_optional(document, kwargs, ("ids", "invite_ids"))
    if not kwargs:
        raise CliError(
            code=CODE_MISSING_FIELD,
            message="Provide at least one of 'ids' or 'invite_ids' to remove.",
            exit_status=EXIT_USAGE,
            hint="Pass fields via --input.",
        )
    enforce_confirmation(
        invocation,
        policy=POLICY_PROMPT_OR_YES,
        action="remove users or invites from the workspace",
    )
    with open_service(invocation) as (service, auth):
        data = service.call(_symbol(invocation), **kwargs)
    return data, _meta(invocation, auth.workspace_id)


def workspace_user_update(invocation: Invocation) -> HandlerResult:
    """Update a user's role. High-impact: ``--yes --confirm USER_ID``."""
    user_id = _require_string_positional(invocation, "user id")
    document = invocation.load_input()
    patches = _require_field(document, "patches")
    enforce_confirmation(
        invocation,
        policy=POLICY_CONFIRM_TARGET,
        action=f"update user {user_id}",
        target=user_id,
    )
    with open_service(invocation) as (service, auth):
        data = service.call(_symbol(invocation), user_id=user_id, patches=patches)
    return data, _meta(invocation, auth.workspace_id)


def workspace_user_update_batch(invocation: Invocation) -> HandlerResult:
    """Update workspace users via JSON-patch operations. High-impact: ``--yes --confirm WS``."""
    document = invocation.load_input()
    patches = _require_field(document, "patches")
    with open_service(invocation) as (service, auth):
        enforce_confirmation(
            invocation,
            policy=POLICY_CONFIRM_TARGET,
            action=f"update users of workspace {auth.workspace_id}",
            target=str(auth.workspace_id),
        )
        data = service.call(_symbol(invocation), patches=patches)
    return data, _meta(invocation, auth.workspace_id)


def workspace_invite_list(invocation: Invocation) -> HandlerResult:
    """List pending invites with their invite ids; ``project_id`` narrows to one project."""
    document = invocation.load_input() or {}
    kwargs: dict[str, Any] = {}
    _forward_optional(document, kwargs, ("project_id",))
    with open_service(invocation) as (service, auth):
        data = service.call(_symbol(invocation), **kwargs)
    return data, _meta(invocation, auth.workspace_id)


def _invite_ids_call(invocation: Invocation) -> HandlerResult:
    document = invocation.load_input()
    invite_ids = _require_field(document, "invite_ids")
    with open_service(invocation) as (service, auth):
        data = service.call(_symbol(invocation), invite_ids=invite_ids)
    return data, _meta(invocation, auth.workspace_id)


def workspace_invite_resend(invocation: Invocation) -> HandlerResult:
    """Send the invitation email again. ``invite_ids`` from ``--input``."""
    return _invite_ids_call(invocation)


def workspace_invite_revoke(invocation: Invocation) -> HandlerResult:
    """Revoke pending invites. Prompt or ``--yes`` required."""
    enforce_confirmation(
        invocation, policy=POLICY_PROMPT_OR_YES, action="revoke pending workspace invites"
    )
    return _invite_ids_call(invocation)


def workspace_invite_delete(invocation: Invocation) -> HandlerResult:
    """Delete pending invites and free their seats. Prompt or ``--yes`` required."""
    enforce_confirmation(
        invocation, policy=POLICY_PROMPT_OR_YES, action="delete pending workspace invites"
    )
    return _invite_ids_call(invocation)


def workspace_invite_update_role(invocation: Invocation) -> HandlerResult:
    """Change the role a pending invite grants. ``--yes`` required."""
    document = invocation.load_input()
    invite_id = _require_field(document, "invite_id")
    role = _require_field(document, "role")
    enforce_confirmation(
        invocation, policy=POLICY_YES_ALWAYS, action=f"change the role of invite {invite_id}"
    )
    with open_service(invocation) as (service, auth):
        data = service.call(_symbol(invocation), invite_id=invite_id, role=role)
    return data, _meta(invocation, auth.workspace_id)
