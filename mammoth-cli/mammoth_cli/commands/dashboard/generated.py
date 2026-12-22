"""The manifest-driven handler for dashboard commands with no logic of their own."""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any

from mammoth.api import agents as agents_api
from mammoth.api import dashboards as dashboards_api
from mammoth.api import workflow_describe, workflow_triggers
from mammoth.exceptions import MammothValidationError
from pydantic import ValidationError

from mammoth_cli.commands.dashboard._common import (
    _bound_document,
    _generated_positionals,
    _meta,
    _resolve_job,
    _symbol,
)
from mammoth_cli.commands.registry import HandlerResult
from mammoth_cli.commands.view.upload import view_profiles
from mammoth_cli.commands.workflow import SAVE_AWAITED, await_built_workflow
from mammoth_cli.context import profiles
from mammoth_cli.errors.envelope import (
    CODE_INVALID_ARGUMENT,
    CODE_MISSING_FIELD,
    CODE_SDK_SYMBOL_UNRESOLVED,
    EXIT_USAGE,
    CliError,
    not_available_embedded_error,
)
from mammoth_cli.manifest.loader import command_by_id
from mammoth_cli.output.normalize import REDACTED, Revealed, normalize
from mammoth_cli.runtime import embedded, parents
from mammoth_cli.runtime.confirm import (
    POLICY_NONE,
    enforce_confirmation,
)
from mammoth_cli.runtime.dryrun import DryRunStop
from mammoth_cli.runtime.input_loader import refuse_inline_secrets
from mammoth_cli.runtime.intent_only import mode_allowed_fixes
from mammoth_cli.runtime.invocation import Invocation
from mammoth_cli.runtime.reveal import (
    NO_REVEAL_EMBEDDED,
    ONCE_ONLY_SECRETS,
    REVEAL_COMMANDS,
    SECRET_OUTPUT_FIELDS,
)
from mammoth_cli.runtime.session import open_service, resolved_project
from mammoth_cli.services.app_env import APP_ENV_SET, take_plain, with_env_options
from mammoth_cli.services.argspec import arg_spec
from mammoth_cli.services.board_style_write import (
    pop_style_choice,
    save_board_style,
    sync_canvas_title,
)
from mammoth_cli.services.board_values import TILE_ROW_CAP, board_values, dashboard_link
from mammoth_cli.services.canvas_save import (
    LAYOUT_WRITES,
    check_polarity,
    publish_pending_warning,
    refreshed_note,
    table_count_warning,
    unpinned_table_warning,
    with_fresh_tables,
)
from mammoth_cli.services.command_contract import bind_command_inputs
from mammoth_cli.services.dashboard_figures import (
    bake_error_problem,
    canvas_figure_problems,
)
from mammoth_cli.services.dashboard_pages import (
    check_added_pages,
    check_page_specs,
    generate_substitutions,
    other_source_step,
    page_substitutions,
    refused_asks,
    refused_warning,
    resolve_page_ref,
)
from mammoth_cli.services.dashboard_review import (
    CANVAS_GET,
    NEW_COLUMN_NOTE,
    columns_not_on_dashboard,
    has_profiles,
    reporting_month,
    review,
)
from mammoth_cli.services.dashboard_review import _profiles as _review_profiles
from mammoth_cli.services.draft_report import (
    EACH_REPORTED,
    PREVIEW_COMMAND,
    with_each_reports,
    with_preview_cap,
)
from mammoth_cli.services.grant_download import with_download_check
from mammoth_cli.services.mapping import map_sdk_exception
from mammoth_cli.services.published_descriptors import resolve_descriptor_ids
from mammoth_cli.services.read_memo import forget, remember
from mammoth_cli.services.unknown_outcome import settle_unknown_outcome
from mammoth_cli.services.workflow_run_wait import (
    RUN_STARTS,
    RUN_WAIT,
    settle_run,
    settle_wait,
    take_no_wait,
    with_default_wait,
)

#: The fields of a workflow clock (``workflow schedule set`` input, ``schedule`` of a build).
_SCHEDULE_FIELDS = (
    "frequency",
    "interval",
    "by_week_day",
    "by_month_day",
    "start_at",
    "start_now",
    "until",
)

#: Rules the SDK method enforces before sending, run by the handler too: a dry run stops
#: at the SDK symbol, so without this it would accept input the real run refuses.
_SDK_RULES: dict[str, Callable[[dict[str, Any]], object]] = {
    "agent.access.grant.give": lambda k: agents_api.check_grant_give(
        k.get("emails") or [], str(k.get("level") or ""), k.get("items") or []
    ),
    "agent.access.grant.update": lambda k: agents_api.check_grant_update(
        k.get("level"), k.get("items"), k.get("can_download")
    ),
    "agent.access.request.create": lambda k: agents_api.check_request_create(
        str(k.get("kind") or ""), str(k.get("text") or "")
    ),
    "agent.access.request.resolve": lambda k: agents_api.check_request_resolve(
        str(k.get("status") or "")
    ),
    "agent.access.settings.update": lambda k: agents_api.check_settings_update(k),
    "agent.turn.rate": lambda k: agents_api.check_rating(
        str(k.get("rating") or ""), k.get("comment")
    ),
    "dashboard.embed.lifetime.set": lambda k: dashboards_api.check_token_ttl(k.get("token_ttl")),
    "workflow.run.start": lambda k: workflow_triggers.check_callback_url(k.get("callback_url")),
    "workflow.schedule.set": lambda k: workflow_triggers.schedule_body(
        **{f: k[f] for f in _SCHEDULE_FIELDS if f in k}
    ),
    "workflow.describe.start": lambda k: workflow_describe.describe_body(
        str(k.get("text") or ""), dataset_ids=k.get("dataset_ids")
    ),
    "workflow.describe.build": lambda k: workflow_describe.build_body(
        k.get("spec"), str(k.get("destination_name") or ""), schedule=k.get("schedule")
    ),
}


#: What the confirmation (and its refusal) names, where the command id alone would hide
#: the consequence. Formatted with the command's positionals.
_CONFIRM_ACTIONS: dict[str, str] = {
    "agent.access.grant.give": "invite people to ask the agent about projects (they are emailed)",
    "agent.access.grant.revoke": "revoke agent access grant {grant_id} (the person loses access)",
    "room.create": "make an Ask room (the API calls it a preset); it starts as a draft",
    "room.delete": (
        "delete Ask room {room_id} (people given it keep their access; the room cannot be restored)"
    ),
    "room.publish": "make Ask room {room_id} live (people given it as a draft are emailed)",
    "room.retest": "ask Ask room {room_id} its test questions again",
    "room.unpublish": "put Ask room {room_id} back to draft (it closes to everyone given it)",
    "room.rules.set": (
        "replace all the house rules of Ask room {room_id} (a rule left out is deleted)"
    ),
    "room.update": "change Ask room {room_id} (a data change moves the access of everyone in it)",
    "agent.access.request.resolve": (
        "close agent access request {request_id} for good (irreversible: it cannot be reopened "
        "and the requester is told)"
    ),
    "agent.access.settings.update": "change the AI Agent settings of the whole workspace",
    "support.plan.update-entitlements": (
        "change the entitlements of plan {plan_id} (applies to every workspace on that plan)"
    ),
}


#: Commands whose ``--confirm`` target is the workspace, not a positional.
_WORKSPACE_TARGETED = frozenset({"agent.access.settings.update"})


#: Commands whose job handle names what the job's results are (descriptor ids,
#: columns, the drilled level); the answer carries the handle and the results.
_HANDLE_KEPT = frozenset(
    {
        "dashboard.figure.drill",
        "dashboard.figure.rows",
        "dashboard.published.drill",
        "dashboard.published.rows",
        # The bake job's result does not name the chart; the handle's dashboard_id does.
        "dashboard.live-chart.create",
    }
)


#: Commands whose input carries a secret: a file or stdin only.
_SECRET_INPUT = frozenset({"app.embed-session.create", "workflow.link.fire"})


def _check_sdk_rules(command_id: str, kwargs: dict[str, Any]) -> None:
    rule = _SDK_RULES.get(command_id)
    if rule is None:
        return
    try:
        rule(kwargs)
    except MammothValidationError as exc:
        raise map_sdk_exception(exc) from exc


def generated_dashboard(invocation: Invocation) -> HandlerResult:
    """Dispatch a generated dashboard command through its reviewed manifest.

    Positionals have already been typed by the shared positional resolver and
    structured input is recursively validated by :meth:`Invocation.load_input`.
    The manifest remains authoritative for both the backing SDK method and the
    mutation confirmation policy.
    """
    record = command_by_id(invocation.command_id)
    if record is None:
        raise CliError(
            code=CODE_SDK_SYMBOL_UNRESOLVED,
            message=f"No command manifest exists for '{invocation.command_id}'.",
            exit_status=EXIT_USAGE,
        )

    if invocation.command_id in _SECRET_INPUT:
        refuse_inline_secrets(invocation.input_file)
    invocation, no_wait = take_no_wait(invocation)
    invocation, plain = take_plain(invocation)
    document = _bound_document(invocation)
    positionals = _generated_positionals(invocation)
    kwargs = bind_command_inputs(invocation.command_id, document, **positionals)
    if invocation.command_id == APP_ENV_SET:
        kwargs = with_env_options(kwargs, plain=plain)
    if invocation.command_id in RUN_STARTS:
        kwargs = with_default_wait(invocation.command_id, kwargs, no_wait=no_wait)

    # ``style_id`` / ``mode`` set the new board's look after it is created (mammothsdk#419);
    # they are not arguments of the SDK call.
    style = pop_style_choice(kwargs) if invocation.command_id == "dashboard.create-blank" else {}

    # The generated contract treats named request bodies as opaque mappings;
    # AddPages has a release-level minItems constraint that must be enforced
    # before confirmation or transport.
    if invocation.command_id == "dashboard.pages.add" and "body" in kwargs:
        from mammoth.models.dashboards import AddPagesSpec

        try:
            kwargs["body"] = AddPagesSpec.model_validate(kwargs["body"]).model_dump(
                mode="json", exclude_none=True
            )
        except ValidationError as exc:
            raise CliError(
                code=CODE_INVALID_ARGUMENT,
                message=f"Invalid add-pages request: {exc}",
                exit_status=EXIT_USAGE,
            ) from exc
        check_page_specs(kwargs["body"].get("params", {}).get("pages", []))

    spec = arg_spec(_symbol(invocation))
    if spec is not None:
        missing = [
            field.name for field in spec.fields if field.required and field.name not in kwargs
        ]
        if missing:
            field = missing[0]
            raise CliError(
                code=CODE_MISSING_FIELD,
                message=f"This command requires the '{field}' input field.",
                exit_status=EXIT_USAGE,
                hint=f"Pass it via --input, for example: --input '{{\"{field}\": ...}}'.",
            )

    _check_sdk_rules(invocation.command_id, kwargs)
    _require_reveal_for_once_only_secret(invocation, kwargs)
    if (
        invocation.project is not None
        and spec is not None
        and "project_id" not in kwargs
        and any(field.name == "project_id" for field in spec.fields)
    ):
        # ``--project`` names the project a new board belongs to (live-chart create,
        # template apply, v3 generate); without it the server picks the source's.
        kwargs["project_id"] = invocation.project

    policy = str(record.get("confirmation") or POLICY_NONE)
    target = next((str(value) for value in positionals.values()), None)
    action = _CONFIRM_ACTIONS.get(invocation.command_id, invocation.command_id.replace(".", " "))
    action = action.format(**positionals)
    if invocation.command_id not in _WORKSPACE_TARGETED:
        enforce_confirmation(invocation, policy=policy, action=action, target=target)

    with open_service(invocation) as (service, auth):
        if invocation.command_id in _WORKSPACE_TARGETED:
            # The target is the workspace itself, known only once the session is open.
            enforce_confirmation(
                invocation, policy=policy, action=action, target=str(auth.workspace_id)
            )
        if invocation.command_id == "connector.draft.discard":
            # Discarding twice is harmless, so a lost reply is settled by one read of the draft.
            data = settle_unknown_outcome(
                service,
                lambda: service.call(_symbol(invocation), **kwargs),
                noun="connector draft",
                resource_id=positionals["draft_id"],
                read_symbol=DRAFT_GET_SYMBOL,
                read_kwargs={"draft_id": positionals["draft_id"]},
                applied=lambda _record: False,  # a draft that still reads was not discarded
                done_status="discarded",
            )
        else:
            if invocation.command_id == "dashboard.chat.edit":
                kwargs = _with_active_page(service, positionals["dashboard_id"], kwargs)
            save_notes: list[dict[str, Any]] = []
            if invocation.command_id == "dashboard.canvas.save":
                kwargs, save_notes = _canvas_save_checks(service, positionals, kwargs)
            turned: dict[str, list[str]] = {}
            if invocation.command_id == "dashboard.published.data":
                kwargs, turned = resolve_descriptor_ids(service, positionals["url"], kwargs)
            try:
                data = service.call(_symbol(invocation), **kwargs)
            except DryRunStop as stop:
                if save_notes:
                    stop.record["warnings"] = save_notes
                raise
            data = _with_warnings(data, save_notes)
            if turned:
                dumped = _dump_model(data)
                data = {**dumped, "figure_keys": turned} if isinstance(dumped, dict) else data
        handle = data.model_dump(mode="json") if hasattr(data, "model_dump") else data
        data = _resolve_job(service, invocation, data)
        if invocation.command_id in RUN_STARTS:
            data = settle_run(positionals["workflow_id"], data, waited=bool(kwargs.get("wait")))
        elif invocation.command_id == RUN_WAIT:
            data = settle_wait(positionals["workflow_id"], positionals["run_id"], data)
        if style:
            data = _with_style_saved(service, data, _created_id(data), style)
        if invocation.command_id in _HANDLE_KEPT and isinstance(handle, dict):
            # The job's results are keyed by descriptor id; the handle says which
            # descriptor is the rows, the count or the drilled level, so keep both.
            data = {**handle, **data} if isinstance(data, dict) else data
        if invocation.command_id in SAVE_AWAITED:
            data = await_built_workflow(invocation, service, data)
        if invocation.command_id == "dashboard.pages.add" and "body" in kwargs:
            requested = kwargs["body"].get("params", {}).get("pages", [])
            data = check_added_pages(service, positionals["dashboard_id"], requested, data)
            data = _await_bake(service, data)
        data = _with_draft_reports(invocation.command_id, service, positionals, kwargs, data)
        if invocation.command_id == "agent.access.grant.give":
            data = with_download_check(service, kwargs, data)
        if invocation.command_id in _REVIEWED_COMMANDS:
            data = _with_deliverable_check(invocation, service, auth, positionals, data, kwargs)
        if invocation.command_id in _VALUED_COMMANDS:
            data = _with_board_values(service, auth, positionals, data)
        if invocation.command_id in LAYOUT_WRITES and _changed_layout(data):
            pending = publish_pending_warning(service, positionals["dashboard_id"])
            data = _with_warnings(data, [pending] if pending else [])
        forget(service)
    if invocation.reveal_secrets and invocation.command_id in REVEAL_COMMANDS:
        data = Revealed(normalize(data, redact_secrets=False))
    elif isinstance(data, dict) and invocation.command_id in SECRET_OUTPUT_FIELDS:
        data = {
            key: REDACTED if key in SECRET_OUTPUT_FIELDS[invocation.command_id] and value else value
            for key, value in data.items()
        }
    return data, _meta(invocation, auth.workspace_id)


def _require_reveal_for_once_only_secret(invocation: Invocation, kwargs: dict[str, Any]) -> None:
    """Refuse, before anything is sent, a call whose credential would be lost or leaked.

    Masked, a credential shown once is lost (a run's ``callback_secret``, a new tools key);
    revealed inside the Mammoth app, a key lands in the chat transcript.

    Args:
        invocation: The command invocation.
        kwargs: The bound SDK arguments.

    Raises:
        CliError: ``--reveal`` is given inside the app for a command that may not reveal
            there, or the call would return a once-only credential and ``--reveal`` is not
            given.
    """
    if (
        invocation.reveal_secrets
        and invocation.command_id in NO_REVEAL_EMBEDDED
        and embedded.active()
    ):
        raise not_available_embedded_error(f"{invocation.command_id.replace('.', ' ')} --reveal")
    if invocation.command_id not in ONCE_ONLY_SECRETS or invocation.reveal_secrets:
        return
    field = ONCE_ONLY_SECRETS[invocation.command_id]
    if field is not None and kwargs.get(field) is None:
        return
    reason = f"A {field}" if field else "This command"
    raise CliError(
        code=CODE_MISSING_FIELD,
        message=f"{reason} needs --reveal: the secret in its answer is shown only once.",
        exit_status=EXIT_USAGE,
        hint="Nothing was sent. Run it again with --reveal and save the secret.",
    )


def _canvas_save_checks(
    service: Any, positionals: dict[str, Any], kwargs: dict[str, Any]
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Refresh the canvas's table item ids and warn about a board over its table cap.

    Args:
        service: The session service.
        positionals: The command's positionals (``dashboard_id``).
        kwargs: The bound ``canvas_save`` arguments.

    Returns:
        The arguments to send, and the warnings to report with the result.
    """
    check_polarity(kwargs)
    notes: list[dict[str, Any]] = []
    too_many = table_count_warning(kwargs)
    if too_many is not None:
        notes.append(too_many)
    kwargs, changed = with_fresh_tables(service, positionals["dashboard_id"], kwargs)
    if changed:
        notes.append(
            {"issue": "table_refreshed", "changed": changed, "detail": refreshed_note(changed)}
        )
    unpinned = unpinned_table_warning(kwargs, positionals["dashboard_id"])
    if unpinned is not None:
        notes.append(unpinned)
    return kwargs, notes


def _with_warnings(data: Any, notes: list[dict[str, Any]]) -> Any:
    """Return ``data`` with ``notes`` added to its ``warnings`` list.

    A typed SDK response is dumped first: a real ``canvas_save`` returns a model, and
    the notes would otherwise be dropped.
    """
    if not notes:
        return data
    data = _dump_model(data)
    if not isinstance(data, dict):
        return data
    previous = data.get("warnings")
    return {**data, "warnings": [*(previous if isinstance(previous, list) else []), *notes]}


def _changed_layout(data: Any) -> bool:
    """Whether a layout write changed the board (a chat edit can change nothing)."""
    return isinstance(data, dict) and data.get("changed") is not False


def _with_active_page(service: Any, dashboard_id: Any, kwargs: dict[str, Any]) -> dict[str, Any]:
    """Name the page in view for a chat edit, from ``page`` or ``params.active_page_id``.

    An edit sees only the page in view, which is page 1 unless the request says
    otherwise. A page title or id is resolved against the board's canvas.

    Args:
        service: The session service.
        dashboard_id: The board.
        kwargs: The bound SDK arguments; may carry the CLI-only ``page``.

    Returns:
        ``kwargs`` without ``page``, with ``body.params.active_page_id`` set when a page
        was named.

    Raises:
        CliError: When the page matches none (or more than one) of the board's pages.
    """
    out = {key: value for key, value in kwargs.items() if key != "page"}
    body_in = out.get("body")
    body: dict[str, Any] = body_in if isinstance(body_in, dict) else {}
    params_in = body.get("params")
    params: dict[str, Any] = params_in if isinstance(params_in, dict) else {}
    named = kwargs.get("page")
    reference = named or params.get("active_page_id")
    if reference is None:
        return out
    canvas_doc = _dump_model(service.call(CANVAS_GET, dashboard_id=dashboard_id))
    try:
        page_id = resolve_page_ref(canvas_doc, reference, dashboard_id)
    except CliError:
        if named:
            raise
        # A raw active_page_id the canvas does not list goes to the server as given: the
        # server knows every page id and refuses one that resolves to no page itself.
        return out
    return {**out, "body": {**body, "params": {**params, "active_page_id": page_id}}}


def _created_id(data: Any) -> Any:
    """The id of the board a create answered with, or None."""
    data = _dump_model(data)
    return data.get("id") if isinstance(data, dict) else None


def _with_style_saved(
    service: Any,
    data: Any,
    dashboard_id: Any,
    choice: dict[str, str],
    title: str | None = None,
) -> dict[str, Any]:
    """Set the board's theme and mode, wait for the bake and say what it now wears.

    The write that came before already happened, so a style that cannot be set is reported
    in ``style_error`` with the command that retries it, not raised (mammothsdk#419).

    Args:
        service: The session service.
        data: The result of the write before it.
        dashboard_id: The board to restyle.
        choice: ``style_id`` and/or ``mode`` from :func:``pop_style_choice``.
        title: A new board title to set on the canvas in the same save (A1315).

    Returns:
        ``data`` with ``style``, the saved ``sequence`` and ``bake`` added.
    """
    data = _dump_model(data)
    out: dict[str, Any] = dict(data) if isinstance(data, dict) else {}
    if not isinstance(dashboard_id, int):
        out["style_error"] = "the result names no dashboard id, so the style was not set."
        return out
    try:
        saved = save_board_style(service, dashboard_id, choice, title)
    except CliError as error:
        out["style_error"] = error.message
        out["style_fix"] = f"mammoth dashboard update {dashboard_id} --input '{json.dumps(choice)}'"
        return out
    baked: dict[str, Any] = _await_bake(service, {**out, **saved})
    return baked


def _with_canvas_title(service: Any, data: Any, dashboard_id: int, title: str) -> dict[str, Any]:
    """Put a renamed board's new title on its canvas and wait for the bake (A1315).

    The rename already happened, so a canvas that cannot be saved is reported in
    ``title_error`` with the command that retries it, not raised.

    Args:
        service: The session service.
        data: The result of the patch.
        dashboard_id: The board renamed.
        title: The new title.

    Returns:
        ``data`` with ``canvas_title``, the saved ``sequence`` and ``bake`` added, or
        ``title_error`` and ``title_fix``.
    """
    data = _dump_model(data)
    out: dict[str, Any] = dict(data) if isinstance(data, dict) else {}
    try:
        saved = sync_canvas_title(service, dashboard_id, title)
    except CliError as error:
        patch = [{"op": "replace", "path": "/title", "value": title}]
        out["title_error"] = (
            f"The board was renamed but its canvas still shows the old title: {error.message}"
        )
        out["title_fix"] = (
            f"mammoth dashboard update {dashboard_id} --input '{json.dumps({'patch': patch})}'"
        )
        return out
    if not saved:
        return out
    baked: dict[str, Any] = _await_bake(service, {**out, **saved})
    return baked


def _await_bake(service: Any, data: Any) -> Any:
    """Wait for the bake an add-pages answer started, and say how it went in ``bake``.

    The canvas read that checks the new pages ran while the bake was still going, so a
    healthy add read as ``bake_ok: false`` (mammothsdk#406). ``bake`` is ``done``,
    ``failed`` (the bake job's error follows in ``bake_error``) or ``pending`` when
    the wait ran out.

    Args:
        service: The session service.
        data: The add-pages result.

    Returns:
        ``data`` with ``bake`` set, unchanged when it names no bake job.
    """
    data = _dump_model(data)
    if not isinstance(data, dict) or not isinstance(data.get("bake_job_id"), int):
        return data
    try:
        service.wait_if_job({"job_id": data["bake_job_id"]})
    except CliError as error:
        if error.code == "timeout":
            return {**data, "bake": "pending"}
        return {**data, "bake": "failed", "bake_error": error.message}
    return {**data, "bake": "done"}


def _with_draft_reports(
    command_id: str,
    service: Any,
    positionals: dict[str, Any],
    kwargs: dict[str, Any],
    data: Any,
) -> Any:
    """Route a connector draft read to its sample report (:mod:`...services.draft_report`)."""
    if command_id in EACH_REPORTED:
        return with_each_reports(_dump_model(data))
    if command_id == PREVIEW_COMMAND:
        return with_preview_cap(
            service,
            positionals["draft_id"],
            positionals["source_id"],
            kwargs.get("limit"),
            _dump_model(data),
        )
    return data


DRAFT_GET_SYMBOL = "mammoth.api.connector_drafts.ConnectorDraftsAPI.get"

#: Board-building steps whose result carries the evaluated card/tile numbers.
_VALUED_COMMANDS = frozenset({"dashboard.v3.generate", "dashboard.chat.edit"})


def _with_board_values(
    service: Any,
    auth: Any,
    positionals: dict[str, Any],
    data: Any,
    row_cap: int | None = TILE_ROW_CAP,
) -> Any:
    """Add ``dashboard_link`` and each KPI card's and tile's evaluated number.

    The result of a build/edit is definitions; the agent must see the numbers
    it is about to report (a rate that reads 21.9% where the data says 14.9%).
    """
    data = _dump_model(data)
    if not isinstance(data, dict):
        return data
    dashboard_id = positionals.get("dashboard_id") or data.get("id")
    if not isinstance(dashboard_id, int):
        return {**data, "values": {"unavailable": "the result names no dashboard id"}}
    values = board_values(service, dashboard_id, row_cap)
    style = values.pop("style", None)
    out = {
        **data,
        "dashboard_link": dashboard_link(auth.base_url, auth.workspace_id, dashboard_id),
        "values": values,
    }
    if style:
        out["style"] = style
    return out


def _dump_model(value: Any) -> Any:
    return value.model_dump(mode="json") if hasattr(value, "model_dump") else value


#: Authoring steps whose result carries ``deliverable_check``.
_REVIEWED_COMMANDS = frozenset(
    {
        "dashboard.create-blank",
        "dashboard.canvas.save",
        "dashboard.pages.add",
        "dashboard.v3.generate",
        "dashboard.chat.edit",
    }
)


def _with_deliverable_check(
    invocation: Invocation,
    service: Any,
    auth: Any,
    positionals: dict[str, Any],
    data: Any,
    kwargs: dict[str, Any] | None = None,
) -> Any:
    """Add ``deliverable_check`` (money shown? blanks decided?) to an authoring result.

    One canvas read; advice only, so a failed read leaves the result as it was.
    The same read also catches a figure the board cannot draw (an unknown column,
    a sum over text, a bake error) and any chart the server swapped or dropped; those
    set ``bake_ok``/``partial`` so ``verify`` reports the write as not clean.
    """
    if hasattr(data, "model_dump"):
        data = data.model_dump(mode="json")
    if not isinstance(data, dict):
        return data
    dashboard_id = positionals.get("dashboard_id") or data.get("id")
    data = _reflect_not_applied(invocation.command_id, data, dashboard_id)
    if not isinstance(dashboard_id, int):
        return {
            **data,
            "deliverable_check": {
                "checked": False,
                "warnings": [],
                "error": "the result names no dashboard id, so no canvas was read",
            },
        }
    try:
        canvas = service.call(CANVAS_GET, dashboard_id=dashboard_id)
        # The board's numbers (next step of a build or edit) read the same canvas.
        remember(service, CANVAS_GET, {"dashboard_id": dashboard_id}, canvas)
        canvas_doc = _dump_model(canvas)
        warnings = mode_allowed_fixes(
            _deliverable_warnings(invocation, service, auth, dashboard_id, canvas_doc)
        )
    except Exception as exc:  # noqa: BLE001 -- advice must never fail the authoring step
        error = f"{type(exc).__name__}: {exc}"
        return {
            **data,
            "deliverable_check": {"checked": False, "warnings": [], "error": error},
        }
    check: dict[str, Any] = {"checked": True, "warnings": warnings}
    if warnings:
        check["note"] = (
            "Fix these before you report the dashboard as done, or say in your "
            "report why not."
            + (
                " " + NEW_COLUMN_NOTE.replace("DASHBOARD_ID", str(dashboard_id))
                if any("fix" in warning for warning in warnings)
                else ""
            )
        )
    return {
        **data,
        "deliverable_check": check,
        **_authoring_problems(invocation, data, canvas_doc, kwargs or {}),
    }


CODE_CHAT_JOIN_REFUSED = "dashboard_chat_join_refused"
CODE_CHAT_SWAP_DATA_REFUSED = "dashboard_chat_swap_data_refused"
#: Chat-edit actions that hand the ask to another route: action -> (error code, what to run).
_HANDED_OFF_ASKS: dict[str, tuple[str, str]] = {
    "join_tables": (
        CODE_CHAT_JOIN_REFUSED,
        'mammoth view transform join BOARD_VIEW_ID --dry-run --input \'{"foreign_view": '
        'OTHER_VIEW_ID, "join_type": "LEFT", "on": [{"left": "KEY", "right": "KEY"}], '
        '"select": ["COLUMN"]}\'',
    ),
    "swap_data": (
        CODE_CHAT_SWAP_DATA_REFUSED,
        'mammoth dashboard swap-data DASHBOARD_ID --input \'{"body": {"params": '
        '{"dataview_id": VIEW_ID}}}\'',
    ),
}


def _refuse_handed_off_ask(command_id: str, data: dict[str, Any], dashboard_id: Any) -> None:
    """Raise a stable error when the chat edit declined the ask and named another route.

    The server answers a table-combine or data-source ask with a fixed reply, no change
    and an ``action``. That is a refusal, not a failed edit: the reply is true and the
    ask belongs to a CLI command.

    Args:
        command_id: The command that produced ``data``.
        data: The chat edit result.
        dashboard_id: The board the edit named.

    Raises:
        CliError: ``dashboard_chat_join_refused`` or ``dashboard_chat_swap_data_refused``,
            with the server's reply and the CLI route that does what was asked.
    """
    action = data.get("action")
    if command_id != "dashboard.chat.edit" or data.get("changed") is not False:
        return
    route = _HANDED_OFF_ASKS.get(action) if isinstance(action, str) else None
    if route is None:
        return
    code, command = route
    target = dashboard_id if dashboard_id is not None else "DASHBOARD_ID"
    command = command.replace("DASHBOARD_ID", str(target))
    reply = data.get("message") if isinstance(data.get("message"), str) else ""
    steps = [f"Find the board's source view: mammoth dashboard canvas get {target}"]
    if action == "join_tables":
        steps.append(
            "Join in the pipeline of the view the board reads; the board's columns refresh "
            "from it. One dashboard reads one dataview, so the join must happen in that view"
        )
    error = CliError(
        code=code,
        message=(
            "The dashboard chat declined this ask on purpose and changed nothing: "
            + (reply or f"it hands '{action}' to another route")
        ),
        exit_status=EXIT_USAGE,
        hint=f"Run the CLI route instead: {command}",
        details={
            "action": action,
            "action_args": data.get("action_args"),
            "reply": reply,
            "changed": False,
            "next_steps": steps,
        },
        recovery_commands=[command],
    )
    raise error


def _reflect_not_applied(
    command_id: str, data: dict[str, Any], dashboard_id: Any
) -> dict[str, Any]:
    """A chat edit that reports ``changed: false`` says why nothing changed.

    A refusal that names another route raises first (:func:`_refuse_handed_off_ask`).
    A turn that asked a question or answered with ``options`` is a reply, not a
    failure: its message stays and the result says the assistant answered. Any other
    ``changed: false`` was not applied, whatever its message says: the model's own
    ``message`` ("I added a Total Events card") describes what it meant to do, so it
    is kept as ``model_message`` and the ``message`` says plainly that nothing was
    applied, with the fallback that works. ``bake_ok`` is only the unset default on
    a turn that changed nothing, so it is never reported as a failed bake.
    """
    if command_id != "dashboard.chat.edit" or data.get("changed") is not False:
        return data
    _refuse_handed_off_ask(command_id, data, dashboard_id)
    claim = data.get("message")
    options = data.get("options")
    if isinstance(options, list) and options and not data.get("could_not_do"):
        answered = {k: v for k, v in data.items() if k != "bake_ok"}
        return {
            **answered,
            "reply_kind": "question",
            # The read-back settles it: nothing was asked to change, so nothing failed.
            "status": "no_change",
            "note": (
                "No change: the assistant answered or asked back. Pick one of `options` "
                "and send it as the next prompt with dashboard chat edit."
            ),
        }
    target = dashboard_id if dashboard_id is not None else "DASHBOARD_ID"
    notes = [n for n in data.get("could_not_do") or [] if isinstance(n, str) and n]
    out = {
        **data,
        "message": (
            "NOT APPLIED: the dashboard was not changed"
            + (f" ({'; '.join(notes)})" if notes else "")
            + ". The assistant's reply below describes what it intended, not what happened."
        ),
        "next_steps": [
            f"Read the board: mammoth dashboard get {target}",
            f"Add the card directly: mammoth dashboard figure add {target} --input "
            '\'{"dataview_id": VIEW_ID, "figure": {"kind": "kpi", "measure": '
            '"COLUMN", "agg": "sum"}}\'',
            other_source_step(target, "VIEW_ID"),
        ],
    }
    if isinstance(claim, str):
        out["model_message"] = claim
    return out


def _authoring_problems(
    invocation: Invocation, data: dict[str, Any], canvas_doc: Any, kwargs: dict[str, Any]
) -> dict[str, Any]:
    """Fields that make ``verify`` report a figure that failed or was swapped as not clean."""
    command_id = invocation.command_id
    params = (kwargs.get("body") or {}).get("params") or {}
    broken: list[dict[str, Any]] = []
    partial: list[dict[str, Any]] = []
    if command_id in {"dashboard.canvas.save", "dashboard.pages.add"}:
        broken = canvas_figure_problems(canvas_doc)
        # A bake still running has not failed; its last error may be the previous bake's.
        bake = bake_error_problem(canvas_doc) if data.get("bake") != "pending" else None
        if bake is not None:
            broken.append(bake)
        if data.get("bake") == "failed":
            broken.append(
                {"issue": "bake_error", "detail": f"the bake failed: {data.get('bake_error')}"}
            )
    if command_id == "dashboard.pages.add":
        profiles = [p["name"] for p in _canvas_profiles(canvas_doc)]
        refused = (data.get("chart_check") or {}).get("refused") or []
        partial = page_substitutions(
            params.get("pages") or [], data.get("added_page_ids"), canvas_doc, refused, profiles
        )
        partial += [
            {
                "issue": "page_dropped",
                "requested": {"page": removed.get("title")},
                "used": None,
                "detail": f"page '{removed.get('title')}' got no charts and was removed.",
            }
            for removed in (data.get("chart_check") or {}).get("removed_pages") or []
        ]
    elif command_id == "dashboard.v3.generate":
        partial = generate_substitutions(params.get("intent"), canvas_doc, data.get("message"))
    elif command_id == "dashboard.chat.edit":
        partial = generate_substitutions(None, canvas_doc, data.get("message"))
        if not partial:
            # The structured twin of the reply's "Couldn't do" paragraph.
            partial = [
                refused_warning(note)
                for note in dict.fromkeys(data.get("could_not_do") or [])
                if isinstance(note, str) and note
            ]
        partial += refused_asks(data.get("asks"))
    extra: dict[str, Any] = {}
    if broken:
        extra["bake_ok"] = False
        extra["figure_check"] = {
            "problems": broken,
            "notes": [str(problem["detail"]) for problem in broken],
        }
    if partial:
        extra["partial"] = True
        extra["substitution_check"] = {
            "problems": partial,
            "notes": [str(problem["detail"]) for problem in partial],
        }
    if broken or partial:
        previous = data.get("warnings")
        extra["warnings"] = [*(previous if isinstance(previous, list) else []), *broken, *partial]
    return extra


def _canvas_profiles(canvas_doc: Any) -> list[dict[str, Any]]:
    return _review_profiles(canvas_doc) if isinstance(canvas_doc, dict) else []


def _deliverable_warnings(
    invocation: Invocation,
    service: Any,
    auth: Any,
    dashboard_id: int,
    canvas_doc: Any = None,
) -> list[dict[str, Any]]:
    """Read the canvas (and its view) once and return the review's warnings."""
    if canvas_doc is None:
        canvas_doc = _dump_model(service.call(CANVAS_GET, dashboard_id=dashboard_id))
    source = (canvas_doc.get("canvas") or {}).get("dataset") or {}
    view_id = source.get("dataview_id")
    profile = invocation.profile or profiles.get_selected()
    dataset_id = (
        parents.lookup(profile, auth.workspace_id, view_id) if isinstance(view_id, int) else None
    )
    current = (
        view_profiles(service, dataset_id, view_id, resolved_project(invocation))
        if isinstance(view_id, int) and dataset_id is not None
        else None
    )
    scope = reporting_month(canvas_doc, dashboard_id)
    if not has_profiles(canvas_doc):
        return scope + review(canvas_doc, dataset_id, current)
    stale = columns_not_on_dashboard(canvas_doc, current, dashboard_id)
    return (
        scope
        + stale
        + [
            warning
            for warning in review(canvas_doc, dataset_id)
            # On a stale board the money advice is the rebuild, not a new column.
            if not (stale and warning["issue"] in {"money_not_shown", "unit_price_summed"})
        ]
    )
