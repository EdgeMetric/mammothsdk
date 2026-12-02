"""``view share``: the public link of a view, and what its readers get."""

from __future__ import annotations

import time
from typing import Any

from mammoth.api.dashboards import view_link_share_url

from mammoth_cli.commands.registry import HandlerResult
from mammoth_cli.commands.view._common import (
    _meta,
    _require_int_positional_at,
    _symbol,
    _verified_dataset_id,
)
from mammoth_cli.commands.view.columns import _dataview_metadata
from mammoth_cli.errors.envelope import (
    CODE_INVALID_ARGUMENT,
    CODE_MISSING_FIELD,
    CODE_NOT_AVAILABLE,
    EXIT_USAGE,
    CliError,
)
from mammoth_cli.runtime.confirm import POLICY_PROMPT_OR_YES, enforce_confirmation
from mammoth_cli.runtime.invocation import Invocation
from mammoth_cli.runtime.session import open_service, require_project, resolved_project

#: How many times to ask again while the server bakes a new link, and the pause between asks.
_READY_ATTEMPTS = 10
_READY_PAUSE_SECONDS = 3.0

_SETTINGS_FIELDS = ("columns", "all_columns", "downloads", "up_to_date")
_CREATE_FIELDS = ("title", "columns", "dataset_id")
_GET_SYMBOL = "mammoth.api.dashboards.DashboardsAPI.view_link_get"
_CREATE_SYMBOL = "mammoth.api.dashboards.DashboardsAPI.view_link_create"
_SETTINGS_SYMBOL = "mammoth.api.dashboards.DashboardsAPI.view_link_settings_set"


def _with_url(link: dict[str, Any], base_url: str) -> dict[str, Any]:
    """Add the full shareable address (``share_url``) to a view link when it has a token."""
    token = link.get("url")
    if isinstance(token, str) and token:
        return {**link, "share_url": view_link_share_url(base_url, token)}
    return link


def _refuse_unknown(document: dict[str, Any], allowed: tuple[str, ...]) -> None:
    """Refuse input fields the command does not take, naming the ones it does."""
    unknown = sorted(set(document) - set(allowed) - {"view_id"})
    if unknown:
        raise CliError(
            code=CODE_INVALID_ARGUMENT,
            message=f"Unknown input field(s): {', '.join(unknown)}.",
            exit_status=EXIT_USAGE,
            hint=f"This command takes: {', '.join(allowed)}.",
        )


def _column_list(value: Any) -> list[str]:
    """Check that ``columns`` is a non-empty list of display names."""
    if not isinstance(value, list) or not value or not all(isinstance(c, str) for c in value):
        raise CliError(
            code=CODE_INVALID_ARGUMENT,
            message="'columns' must be a non-empty list of column display names.",
            exit_status=EXIT_USAGE,
            hint='Example: --input \'{"columns": ["Region", "Amount"]}\'; to show every column '
            "use all_columns true.",
        )
    return list(value)


def _resolve_display_names(
    service: Any,
    invocation: Invocation,
    view_id: int,
    document: dict[str, Any],
    names: list[str],
    project_id: int,
) -> list[str]:
    """Match the given column names to the view's display names, ignoring case.

    Args:
        service: The open SDK service.
        invocation: The running command.
        view_id: The view.
        document: The input document (may carry ``dataset_id``).
        names: The names the caller gave.
        project_id: The project of the view.

    Returns:
        The names as the view spells them.

    Raises:
        CliError: ``invalid_argument`` naming each column the view does not have.
    """
    dataset_id = _verified_dataset_id(service, invocation, view_id, document)
    shown = [
        str(c["display_name"])
        for c in _dataview_metadata(service, dataset_id, view_id, project_id)
        if isinstance(c.get("display_name"), str)
    ]
    by_lower = {name.lower(): name for name in shown}
    missing = [n for n in names if n.lower() not in by_lower]
    if missing:
        raise CliError(
            code=CODE_INVALID_ARGUMENT,
            message=f"View {view_id} has no column named {', '.join(repr(m) for m in missing)}.",
            exit_status=EXIT_USAGE,
            hint="Columns: " + (", ".join(shown) or "none read") + ". Names are display names.",
        )
    return [by_lower[n.lower()] for n in names]


def _refuse_sample_data(link: dict[str, Any], view_id: int) -> None:
    """Stop before any write when the view reads sample data."""
    if link.get("sample_data"):
        raise CliError(
            code=CODE_NOT_AVAILABLE,
            message=f"View {view_id} reads sample data, so it cannot get a public link.",
            exit_status=EXIT_USAGE,
            hint="Swap in your own data, then run the command again.",
        )


def _where(project_id: int | None) -> dict[str, Any]:
    """The ``project_id`` keyword for the create call, or nothing when no project is set."""
    return {} if project_id is None else {"project_id": project_id}


def view_share(invocation: Invocation) -> HandlerResult:
    """Create the public link of a view, or return the one it has.

    A link that is already live is returned without a prompt. Otherwise the command
    asks first (``--yes`` skips it): anyone holding the link can explore the view's rows.
    """
    view_id = _require_int_positional_at(invocation, 0, "view id")
    document = invocation.load_input() or {}
    _refuse_unknown(document, _CREATE_FIELDS)
    with open_service(invocation) as (service, auth):
        project_id = resolved_project(invocation)
        current = service.call(_GET_SYMBOL, view_id=view_id)
        _refuse_sample_data(current, view_id)
        if current.get("exists") and "columns" in document:
            raise CliError(
                code=CODE_INVALID_ARGUMENT,
                message=f"View {view_id} already has a link; 'columns' only applies to a new one.",
                exit_status=EXIT_USAGE,
                hint=f"Change them with: mammoth view share settings set {view_id} --input "
                '\'{"columns": ["Region"]}\' --yes',
            )
        already_live = bool(current.get("exists") and current.get("live"))
        if already_live and current.get("settled", True):
            return _with_url(current, auth.base_url), _meta(
                invocation, auth.workspace_id, project_id
            )
        kwargs: dict[str, Any] = {"view_id": view_id, **_where(project_id)}
        if "title" in document:
            kwargs["title"] = str(document["title"])
        if "columns" in document:
            kwargs["columns"] = _resolve_display_names(
                service,
                invocation,
                view_id,
                document,
                _column_list(document["columns"]),
                require_project(invocation),
            )
        scope = (
            f"only the columns {', '.join(kwargs['columns'])}"
            if kwargs.get("columns")
            else "every column, except those the server holds back as personal"
        )
        if not already_live:
            enforce_confirmation(
                invocation,
                policy=POLICY_PROMPT_OR_YES,
                action=(
                    f"make view {view_id} public: anyone with the link can open and explore its "
                    f"rows ({scope})"
                ),
            )
        link = service.call(_CREATE_SYMBOL, **kwargs)
        for _ in range(_READY_ATTEMPTS - 1):
            if link.get("ready"):
                break
            time.sleep(_READY_PAUSE_SECONDS)
            link = service.call(_CREATE_SYMBOL, view_id=view_id, **_where(project_id))
    return _with_url(link, auth.base_url), _meta(invocation, auth.workspace_id, project_id)


def view_share_settings_get(invocation: Invocation) -> HandlerResult:
    """Read the settings of a view's public link (read-only)."""
    view_id = _require_int_positional_at(invocation, 0, "view id")
    with open_service(invocation) as (service, auth):
        link = service.call(_symbol(invocation), view_id=view_id)
    return _with_url(link, auth.base_url), _meta(invocation, auth.workspace_id, None)


def view_share_settings_set(invocation: Invocation) -> HandlerResult:
    """Change what readers of a view's public link get; always asks first.

    Settings are the visible columns, downloads and whether the link follows the view.
    ``--yes`` skips the prompt.
    """
    view_id = _require_int_positional_at(invocation, 0, "view id")
    document = invocation.load_input() or {}
    _refuse_unknown(document, (*_SETTINGS_FIELDS, "dataset_id"))
    if not any(field in document for field in _SETTINGS_FIELDS):
        raise CliError(
            code=CODE_MISSING_FIELD,
            message="Give at least one setting to change.",
            exit_status=EXIT_USAGE,
            hint=f"Fields: {', '.join(_SETTINGS_FIELDS)}. Example: --input "
            "'{\"downloads\": false}' --yes",
        )
    for flag in ("all_columns", "downloads", "up_to_date"):
        if flag in document and not isinstance(document[flag], bool):
            raise CliError(
                code=CODE_INVALID_ARGUMENT,
                message=f"'{flag}' must be true or false.",
                exit_status=EXIT_USAGE,
            )
    with open_service(invocation) as (service, auth):
        project_id = require_project(invocation) if "columns" in document else None
        current = service.call(_GET_SYMBOL, view_id=view_id)
        if not current.get("exists"):
            raise CliError(
                code=CODE_NOT_AVAILABLE,
                message=f"View {view_id} has no public link yet.",
                exit_status=EXIT_USAGE,
                hint=f"Make it first: mammoth view share {view_id} --yes",
            )
        kwargs: dict[str, Any] = {
            key: document[key]
            for key in ("all_columns", "downloads", "up_to_date")
            if key in document
        }
        if "columns" in document:
            assert project_id is not None
            kwargs["columns"] = _resolve_display_names(
                service,
                invocation,
                view_id,
                document,
                _column_list(document["columns"]),
                project_id,
            )
        changes = ", ".join(f"{k}={v}" for k, v in kwargs.items())
        enforce_confirmation(
            invocation,
            policy=POLICY_PROMPT_OR_YES,
            action=f"change the public link of view {view_id} ({changes}); readers see the change",
        )
        link = service.call(_symbol(invocation), view_id=view_id, **kwargs)
    return _with_url(link, auth.base_url), _meta(invocation, auth.workspace_id, project_id)
