"""Handlers for the ``agent`` command family (workspace-scoped).

The backing SDK methods never accept a ``project_id`` or ``workspace_id``
keyword argument — a chat scope names its own target (project, dataset, and so
on) and sessions are identified by an opaque ``session_id`` — so handlers here
never forward either explicitly, even though the active project id is still
reported in the envelope metadata. Handlers dispatch through the generic
:meth:`~mammoth_cli.services.protocol.MammothService.call` seam to the public
SDK method named by the command's reviewed manifest ``sdk_symbol``.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Any

from mammoth_cli.commands.connector import answer_credential_card, credential_card_input
from mammoth_cli.commands.registry import HandlerResult
from mammoth_cli.errors.envelope import (
    CODE_API_ERROR,
    CODE_INVALID_ARGUMENT,
    CODE_MISSING_ARGUMENT,
    CODE_MISSING_FIELD,
    CODE_RESOURCE_NOT_FOUND,
    CODE_SDK_SYMBOL_UNRESOLVED,
    CODE_USER_CONTROL,
    EXIT_USAGE,
    CliError,
)
from mammoth_cli.manifest.loader import command_by_id
from mammoth_cli.runtime import embedded
from mammoth_cli.runtime.confirm import POLICY_PROMPT_OR_YES, enforce_confirmation
from mammoth_cli.runtime.invocation import Invocation
from mammoth_cli.runtime.session import open_service, resolved_project
from mammoth_cli.services.command_contract import bind_command_inputs
from mammoth_cli.services.mapping import is_missing_route_error


def _symbol(invocation: Invocation) -> str:
    """Return the reviewed backing SDK symbol for this command.

    Args:
        invocation: The current command's resolved global options.

    Returns:
        The dotted SDK symbol recorded in the command's manifest entry.

    Raises:
        CliError: ``sdk_symbol_unresolved`` when no symbol is recorded.
    """
    record = command_by_id(invocation.command_id)
    if record is None or not record.get("sdk_symbol"):
        raise CliError(
            code=CODE_SDK_SYMBOL_UNRESOLVED,
            message=f"No SDK symbol is recorded for '{invocation.command_id}'.",
            exit_status=EXIT_USAGE,
        )
    return str(record["sdk_symbol"])


def _bound_document(invocation: Invocation) -> dict[str, Any]:
    """Return admitted input after the shared S7 contract binding boundary."""
    return bind_command_inputs(invocation.command_id, invocation.load_input() or {})


def _string_positional(invocation: Invocation) -> str | None:
    """Return the first positional argument, or None if absent.

    Args:
        invocation: The current command's resolved global options.

    Returns:
        The first extra argument, or None when none was given.
    """
    return invocation.extra_args[0] if invocation.extra_args else None


def _require_string_positional(invocation: Invocation, name: str) -> str:
    """Return the first positional argument, raising when absent.

    Args:
        invocation: The current command's resolved global options.
        name: A human-readable name for the argument, used in error messages.

    Returns:
        The first extra argument.

    Raises:
        CliError: ``missing_argument`` when no positional was given.
    """
    value = _string_positional(invocation)
    if value is None:
        raise CliError(
            code=CODE_MISSING_ARGUMENT,
            message=f"This command requires a {name} argument.",
            exit_status=EXIT_USAGE,
            hint=f"Pass the {name} as a positional argument.",
        )
    return value


def _require_field(document: dict[str, Any] | None, field: str) -> Any:
    """Return a required field from the ``--input`` document, or raise usage.

    Args:
        document: The parsed ``--input`` document, or None when absent.
        field: The required field name.

    Returns:
        The field's value.

    Raises:
        CliError: ``missing_field`` when the document is absent or lacks
            ``field``.
    """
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
    """Copy every admitted input field into ``kwargs`` unchanged.

    Args:
        document: The parsed ``--input`` document.
        kwargs: The keyword-argument mapping being built for the SDK call.
        fields: The optional field names to forward when present.
    """
    for field, value in document.items():
        if field in kwargs and field not in fields:
            continue
        kwargs[field] = value


def _meta(invocation: Invocation, workspace_id: int, project_id: int | None) -> dict[str, Any]:
    """Build the common envelope metadata for an agent command.

    Args:
        invocation: The current command's resolved global options.
        workspace_id: The authenticated workspace id.
        project_id: The active project id, or None when not resolved.

    Returns:
        The envelope metadata mapping.
    """
    return {
        "profile": invocation.profile,
        "workspace_id": workspace_id,
        "project_id": project_id,
    }


#: Seconds ``agent chat`` waits for the reply when the input gives no ``wait``.
CHAT_WAIT_SECONDS = 120


def agent_chat(invocation: Invocation) -> HandlerResult:
    """Send a chat message to an agent and wait for its reply.

    ``message``/``scope`` are required. The request key the server needs is made
    here, never asked of the user. ``wait`` (seconds, default 120) bounds how long
    the command waits for the reply; ``0`` returns as soon as the turn starts. The reply is
    the one this turn wrote. When the server moves a long turn to a background run, the wait follows
    that run until it ends or ``wait`` runs out (mammothsdk#417); if no answer has landed by then,
    ``reply`` is null, ``background`` is true and ``next`` names the command that reads it.
    """
    document = _bound_document(invocation)
    message = _require_field(document, "message")
    scope = _require_field(document, "scope")
    assert document is not None
    kwargs: dict[str, Any] = {"message": message, "scope": scope}
    _forward_optional(
        document, kwargs, ("agent_key", "session_id", "client_context", "selection", "intelligence")
    )
    wait = document.get("wait", CHAT_WAIT_SECONDS)
    kwargs["wait"] = wait or None
    with open_service(invocation) as (service, auth):
        data = service.call(_symbol(invocation), **kwargs)
    return data, _meta(invocation, auth.workspace_id, resolved_project(invocation))


def agent_session_delete(invocation: Invocation) -> HandlerResult:
    """Delete one agent session by id. Prompt or ``--yes`` required."""
    session_id = _require_string_positional(invocation, "session id")
    enforce_confirmation(
        invocation, policy=POLICY_PROMPT_OR_YES, action=f"delete agent session {session_id}"
    )
    with open_service(invocation) as (service, auth):
        data = service.call(_symbol(invocation), session_id=session_id)
    return data, _meta(invocation, auth.workspace_id, resolved_project(invocation))


def agent_session_list(invocation: Invocation) -> HandlerResult:
    """List agent sessions. All fields are optional and come from ``--input``.

    The profile's workspace is always sent as ``workspace_id``, so the list holds only that
    workspace's chats (the server lists every workspace's chats when it is absent). A
    ``workspace_id`` in the input document is rejected: switch workspaces with ``--profile``.
    """
    document = _bound_document(invocation)
    kwargs: dict[str, Any] = {}
    _forward_optional(document, kwargs, ("agent_key", "limit", "offset", "include_shared"))
    with open_service(invocation) as (service, auth):
        data = service.call(_symbol(invocation), workspace_id=auth.workspace_id, **kwargs)
    return data, _meta(invocation, auth.workspace_id, resolved_project(invocation))


def agent_session_messages(invocation: Invocation) -> HandlerResult:
    """Get the messages of one agent session by id."""
    session_id = _require_string_positional(invocation, "session id")
    with open_service(invocation) as (service, auth):
        data = service.call(_symbol(invocation), session_id=session_id)
    waiting = _awaiting_plan_approval(session_id, data.get("plan"))
    if waiting is not None:
        data = {**data, "awaiting_plan_approval": waiting}
    return data, _meta(invocation, auth.workspace_id, resolved_project(invocation))


def agent_session_credentials(invocation: Invocation) -> HandlerResult:
    """Answer a credential card in an ordinary agent chat: test the key and connect.

    A built-in connector (SFTP, a database) opened from a chat shows the same "Test and
    connect" card as a connector draft's chat, but has no draft (mammothsdk#508). The
    newest open card is answered unless the input gives ``widget_id``.

    Args:
        invocation: The parsed command; positional 0 is the session id.

    Returns:
        The check's outcome with the chat and card ids, and the command metadata.

    Raises:
        CliError: On inline credentials, a missing field, no --yes, or a chat with no
            open card.
    """
    session_id = _require_string_positional(invocation, "session id")
    document = credential_card_input(
        invocation, action=f"test and connect the key card of agent chat {session_id}"
    )
    with open_service(invocation) as (service, auth):
        widget_id, outcome = answer_credential_card(
            invocation, service, session_id, document, chat=f"Agent chat {session_id}"
        )
    data = {"session_id": session_id, "widget_id": widget_id, "outcome": outcome}
    return data, _meta(invocation, auth.workspace_id, resolved_project(invocation))


def _awaiting_plan_approval(session_id: str, plan: dict[str, Any] | None) -> dict[str, Any] | None:
    """The proposed steps and the commands that decide them, or None when none wait."""
    proposed = [
        {"n": step["n"], "title": step.get("title")}
        for step in (plan or {}).get("steps", [])
        if step.get("status") == "proposed"
    ]
    if not proposed:
        return None
    return {
        "plan_id": plan["plan_id"] if plan else None,
        "proposed_steps": proposed,
        "approve": f"mammoth agent plan approve {session_id} --yes",
        "skip": f"mammoth agent plan skip {session_id} N",
        "discard": f"mammoth agent plan discard {session_id}",
        "note": "Typing 'Run it' as a chat message does not approve the plan.",
    }


def agent_session_set_visibility(invocation: Invocation) -> HandlerResult:
    """Set an agent session's visibility. ``visibility`` comes from ``--input``."""
    session_id = _require_string_positional(invocation, "session id")
    document = _bound_document(invocation)
    visibility = _require_field(document, "visibility")
    with open_service(invocation) as (service, auth):
        data = service.call(_symbol(invocation), session_id=session_id, visibility=visibility)
    return data, _meta(invocation, auth.workspace_id, resolved_project(invocation))


def _require_session(invocation: Invocation) -> str:
    """Return the agent chat session id, raising when none was given.

    An embedded call gets the embedding chat's session as ``--session`` from
    :func:`mammoth_cli.embed.invoke`; outside that, the caller passes it.

    Raises:
        CliError: ``missing_argument`` when no session id is set.
    """
    if not invocation.session:
        raise CliError(
            code=CODE_MISSING_ARGUMENT,
            message="This command requires a session id.",
            exit_status=EXIT_USAGE,
            hint="Pass --session SESSION_ID (see 'mammoth agent session list').",
        )
    return invocation.session


def _session_call(invocation: Invocation, **ids: str) -> HandlerResult:
    """Call this command's SDK method on the session plus any extra ids."""
    session_id = _require_session(invocation)
    with open_service(invocation) as (service, auth):
        data = service.call(_symbol(invocation), session_id=session_id, **ids)
    return data, _meta(invocation, auth.workspace_id, resolved_project(invocation))


def agent_action_list(invocation: Invocation) -> HandlerResult:
    """List the changes one agent chat session made."""
    return _session_call(invocation)


def agent_action_delete(invocation: Invocation) -> HandlerResult:
    """Delete one object the chat created, by action id. Prompt or ``--yes`` required."""
    action_id = _require_string_positional(invocation, "action id")
    enforce_confirmation(
        invocation, policy=POLICY_PROMPT_OR_YES, action=f"delete what agent action {action_id} made"
    )
    return _session_call(invocation, action_id=action_id)


def agent_run_status(invocation: Invocation) -> HandlerResult:
    """Show the current run of one agent chat session."""
    return _session_call(invocation)


def agent_run_list(invocation: Invocation) -> HandlerResult:
    """List the runs of one agent chat session."""
    return _session_call(invocation)


def _refuse_embedded_run_control() -> None:
    """Refuse a run button pressed from inside an agent session (an embedded call).

    Raises:
        CliError: ``user_control`` when the call is embedded.
    """
    if embedded.active():
        raise CliError(
            code=CODE_USER_CONTROL,
            message="these are the user's run controls; a waiting run resumes by itself",
            exit_status=EXIT_USAGE,
            hint="Carry on without it: a run waiting on a job or a time resumes on its own.",
        )


def _is_refused_run(error: CliError) -> bool:
    """True when the server answered 4xx for the run id; a 5xx or a missing route is not that."""
    if error.code not in (CODE_API_ERROR, CODE_RESOURCE_NOT_FOUND) or is_missing_route_error(error):
        return False
    status = (error.details or {}).get("status_code")
    return isinstance(status, int) and 400 <= status < 500


def _run_session_call(invocation: Invocation, run_id: str) -> HandlerResult:
    """Call this run command's SDK method; a refused run id names the run and the session."""
    try:
        return _session_call(invocation, run_id=run_id)
    except CliError as error:
        if not _is_refused_run(error):
            raise
        raise replace(
            error,
            message=(
                f"Run {run_id} was refused in chat session {invocation.session}: {error.message}"
            ),
            hint=(
                "RUN_ID comes from 'mammoth agent run status --session SESSION_ID' "
                "(or agent run list) of the same session."
            ),
        ) from error


def _run_control(invocation: Invocation) -> HandlerResult:
    """Pause, resume, stop or extend one run of a chat; needs RUN_ID and --session SESSION_ID.

    These are the user's run buttons: an agent session (an embedded call) is refused.
    """
    _refuse_embedded_run_control()
    return _run_session_call(invocation, _require_string_positional(invocation, "run id"))


agent_run_pause = agent_run_resume = agent_run_stop = agent_run_extend = _run_control


def agent_run_units_set(invocation: Invocation) -> HandlerResult:
    """Report the objects one plan step of a run will work on, as queued units."""
    run_id = _require_string_positional(invocation, "run id")
    document = _bound_document(invocation)
    kwargs = {field: _require_field(document, field) for field in ("step", "kind", "units")}
    return _session_call(invocation, run_id=run_id, **kwargs)


def agent_turn_cancel(invocation: Invocation) -> HandlerResult:
    """Stop one turn of an agent chat session (the session's owner only)."""
    return _session_call(invocation, turn_id=_require_string_positional(invocation, "turn id"))


def agent_run_retry(invocation: Invocation) -> HandlerResult:
    """Retry one failed or stopped run as a new run; it starts paid model work."""
    _refuse_embedded_run_control()
    run_id = _require_string_positional(invocation, "run id")
    enforce_confirmation(
        invocation, policy=POLICY_PROMPT_OR_YES, action=f"retry agent run {run_id}"
    )
    return _run_session_call(invocation, run_id)


def agent_run_units_list(invocation: Invocation) -> HandlerResult:
    """List one page of the units a run's steps do; the filters come from ``--input``."""
    run_id = _require_string_positional(invocation, "run id")
    document = _bound_document(invocation)
    kwargs = {field: document[field] for field in ("step", "state", "cursor") if field in document}
    return _session_call(invocation, run_id=run_id, **kwargs)


def agent_run_instance_list(invocation: Invocation) -> HandlerResult:
    """List the agents of one run: the main agent, its workers and recon helpers."""
    return _session_call(invocation, run_id=_require_string_positional(invocation, "run id"))


def agent_run_instance_messages(invocation: Invocation) -> HandlerResult:
    """List the messages one agent of a run sent or received."""
    return _session_call(
        invocation,
        run_id=invocation.positional("run_id"),
        instance_id=invocation.positional("instance_id"),
    )


def agent_run_instance_transcript(invocation: Invocation) -> HandlerResult:
    """Show the model messages of one agent of a run, credentials redacted."""
    return _session_call(
        invocation,
        run_id=invocation.positional("run_id"),
        instance_id=invocation.positional("instance_id"),
    )


def agent_message_set_request_kind(invocation: Invocation) -> HandlerResult:
    """Correct the request kind a reply answered. ``request_kind`` comes from ``--input``."""
    document = _bound_document(invocation)
    return _session_call(
        invocation,
        message_id=invocation.positional("message_id"),
        request_kind=_require_field(document, "request_kind"),
    )


def agent_plan_edit_proposal(invocation: Invocation) -> HandlerResult:
    """Rename or remove one item of a plan's waiting proposal; the fields come from ``--input``."""
    document = _bound_document(invocation)
    kwargs = {field: _require_field(document, field) for field in ("plan_id", "action", "key")}
    if "name" in document:
        kwargs["name"] = document["name"]
    return _session_call(invocation, **kwargs)


def _plan_decision(invocation: Invocation, **extra: Any) -> HandlerResult:
    """Run an approve, skip or discard on the chat named by the positional session id.

    The chat's agent, scope and project are read from the session; ``--input`` may give
    ``scope`` to override it and ``wait`` (seconds to wait for the turn, default 120, ``0``
    returns at once).
    """
    _refuse_embedded_run_control()
    session_id = _require_string_positional(invocation, "session id")
    document = _bound_document(invocation)
    with open_service(invocation) as (service, auth):
        wait = document.get("wait", CHAT_WAIT_SECONDS) or None
        data = service.call(
            _symbol(invocation),
            session_id=session_id,
            scope=document.get("scope"),
            wait=wait,
            **extra,
        )
    return data, _meta(invocation, auth.workspace_id, resolved_project(invocation))


def agent_plan_approve(invocation: Invocation) -> HandlerResult:
    """Approve (Run it) the chat's current plan. Prompt or ``--yes`` required."""
    session_id = _require_string_positional(invocation, "session id")
    enforce_confirmation(
        invocation,
        policy=POLICY_PROMPT_OR_YES,
        action=f"approve the plan of agent session {session_id} and start the work",
    )
    return _plan_decision(invocation)


def agent_plan_skip(invocation: Invocation) -> HandlerResult:
    """Skip one proposed step of the chat's current plan."""
    if len(invocation.extra_args) < 2:
        raise CliError(
            code=CODE_MISSING_ARGUMENT,
            message="This command requires a step number argument.",
            exit_status=EXIT_USAGE,
            hint="Pass the plan step number after the session id.",
        )
    raw = str(invocation.extra_args[1])
    if not raw.isdigit() or int(raw) < 1:
        raise CliError(
            code=CODE_INVALID_ARGUMENT,
            message=f"The step number must be a positive whole number, got {raw!r}.",
            exit_status=EXIT_USAGE,
            hint="Use the n of a proposed step shown by 'mammoth agent session messages'.",
        )
    return _plan_decision(invocation, n=int(raw))


def agent_plan_discard(invocation: Invocation) -> HandlerResult:
    """Discard every proposed step of the chat's current plan. Prompt or ``--yes`` required."""
    session_id = _require_string_positional(invocation, "session id")
    enforce_confirmation(
        invocation,
        policy=POLICY_PROMPT_OR_YES,
        action=f"discard the plan of agent session {session_id}",
    )
    return _plan_decision(invocation)
