"""Handlers for the ``browse`` command family (resource discovery, read-only).

Every browse operation is a read: it dispatches through the generic
:meth:`~mammoth_cli.services.protocol.MammothService.call` seam to the public
SDK method named by the command's reviewed manifest ``sdk_symbol``. Commands
that take a ``project_id`` parameter resolve it from ``--project`` or the
active project (never from a positional); a command's own resource id (for
example ``folder_id``) comes from the first CLI positional. The workspace id
is never forwarded explicitly -- the SDK client already carries it.
"""

from __future__ import annotations

from typing import Any

from mammoth_cli.commands.registry import HandlerResult
from mammoth_cli.errors.envelope import (
    CODE_INVALID_ARGUMENT,
    CODE_MISSING_ARGUMENT,
    CODE_MISSING_FIELD,
    CODE_RESOURCE_NOT_FOUND,
    CODE_SDK_SYMBOL_UNRESOLVED,
    EXIT_USAGE,
    CliError,
)
from mammoth_cli.manifest.loader import command_by_id
from mammoth_cli.runtime.invocation import Invocation
from mammoth_cli.runtime.session import open_service, require_project, resolved_project
from mammoth_cli.services.folder_ids import FolderIds

#: The route's resource types are datasource, dataview, label, file_object, report and webhook;
#: these are the names a caller reaches for instead.
_RESOURCE_TYPE_ALIASES = {
    "dataset": "datasource",
    "folder": "label",
    "view": "dataview",
    "file": "file_object",
}
#: A parent is always a folder, which the route names ``label``.
_PARENT_TYPE_ALIASES = {"folder": "label"}
#: The detail tiers ``fields`` takes on the resources v2 routes; a column list is refused there.
_FIELD_TIERS = ("minimal", "standard", "full")


def canonical_resource_type(value: str) -> str:
    """``value`` (one type, or several joined by commas) with each alias as the route's name."""
    return ",".join(
        _RESOURCE_TYPE_ALIASES.get(part.strip(), part.strip()) for part in value.split(",")
    )


def _canonical_resource_inputs(kwargs: dict[str, Any]) -> None:
    """Name ``resource_type`` and ``parent_type`` as the route does, and check ``fields``.

    The resources v2 routes refuse ``folder`` (they say ``label``) and any ``fields`` but a
    detail tier, each with a bare 400 the caller cannot act on.

    Args:
        kwargs: The call's keyword arguments, changed in place.

    Raises:
        CliError: ``invalid_argument`` when ``fields`` is not one of the detail tiers.
    """
    if isinstance(kwargs.get("resource_type"), str):
        kwargs["resource_type"] = canonical_resource_type(kwargs["resource_type"])
    parent_type = kwargs.get("parent_type")
    if isinstance(parent_type, str):
        kwargs["parent_type"] = _PARENT_TYPE_ALIASES.get(parent_type.strip(), parent_type)
    fields = kwargs.get("fields")
    if fields is not None and fields not in _FIELD_TIERS:
        raise CliError(
            code=CODE_INVALID_ARGUMENT,
            message=f"'fields' is a detail level, one of {', '.join(_FIELD_TIERS)}; "
            f"got {fields!r}.",
            exit_status=EXIT_USAGE,
            hint="Pass 'fields': 'full' for every attribute of each resource; "
            "it does not pick columns.",
            details={"field": "fields", "accepted": list(_FIELD_TIERS)},
        )


def ancestors_needs_a_folder(error: CliError) -> CliError:
    """``error`` (the 404 for an id that is no folder) as a message saying what to pass."""
    return CliError(
        code=error.code,
        message="browse ancestors needs a FOLDER id; this id is not a folder.",
        exit_status=error.exit_status,
        hint=(
            "A dataset or view has no ancestors of its own: run `mammoth browse resource "
            "dataset ID` (or `dataview ID`) and pass the parent_resource_id it returns."
        ),
        details=error.details,
    )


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
    """Parse the first positional argument as an int, or raise ``missing_argument``."""
    value = _int_positional(invocation, name)
    if value is None:
        raise CliError(
            code=CODE_MISSING_ARGUMENT,
            message=f"This command requires a {name} argument.",
            exit_status=EXIT_USAGE,
            hint=f"Pass the {name} as a positional argument.",
        )
    return value


def _meta(invocation: Invocation, workspace_id: int, project_id: int | None) -> dict[str, Any]:
    """Build the common envelope metadata for a browse command."""
    return {
        "profile": invocation.profile,
        "workspace_id": workspace_id,
        "project_id": project_id,
    }


def _forward_optional(
    document: dict[str, Any], kwargs: dict[str, Any], fields: tuple[str, ...]
) -> None:
    """Copy each field present in ``document`` into ``kwargs`` unchanged."""
    for field in fields:
        if field in document:
            kwargs[field] = document[field]


#: The id a dataset or a view is known by elsewhere in the CLI; a hit's ``id`` is its tree id.
_OBJECT_ID_KEYS = {"datasource": "dataset_id", "dataview": "view_id"}


def _with_object_ids(data: Any) -> Any:
    """Name the id a command takes: ``dataset_id`` / ``view_id`` beside the tree ``id``."""
    rows = data.get("resources") if isinstance(data, dict) else None
    if not isinstance(rows, list):
        return data
    named = [
        (
            {**row, key: row.get("object_id")}
            if isinstance(row, dict) and (key := _OBJECT_ID_KEYS.get(str(row.get("resource_type"))))
            else row
        )
        for row in rows
    ]
    return {**data, "resources": named}


def browse_folder(invocation: Invocation) -> HandlerResult:
    """Browse resources inside one folder of the active project.

    The folder id is the first positional argument; the project id comes
    from ``--project`` or the active project.
    """
    project_id = require_project(invocation)
    folder_id = _require_int_positional(invocation, "folder id")
    document = invocation.load_input() or {}
    kwargs: dict[str, Any] = {"folder_id": folder_id, "project_id": project_id}
    _forward_optional(document, kwargs, ("level", "fields"))
    with open_service(invocation) as (service, auth):
        folders = FolderIds(service)
        kwargs["folder_id"] = folders.label(project_id, folder_id)
        data = folders.open_data(service.call(_symbol(invocation), **kwargs), project_id)
    return data, _meta(invocation, auth.workspace_id, project_id)


def browse_project(invocation: Invocation) -> HandlerResult:
    """Browse the contents of the active project (datasets, folders)."""
    project_id = require_project(invocation)
    document = invocation.load_input() or {}
    kwargs: dict[str, Any] = {"project_id": project_id}
    _forward_optional(
        document, kwargs, ("fields", "name", "browse_type", "sort", "offset", "limit")
    )
    with open_service(invocation) as (service, auth):
        data = FolderIds(service).open_data(service.call(_symbol(invocation), **kwargs), project_id)
    return data, _meta(invocation, auth.workspace_id, project_id)


def browse_root(invocation: Invocation) -> HandlerResult:
    """Browse resources across all workspaces the caller has access to."""
    document = invocation.load_input() or {}
    kwargs: dict[str, Any] = {}
    _forward_optional(
        document,
        kwargs,
        (
            "fields",
            "name",
            "browse_type",
            "created_at",
            "updated_at",
            "sort",
            "offset",
            "limit",
            "ids",
            "include_hidden",
            "level",
            "permissions",
        ),
    )
    with open_service(invocation) as (service, auth):
        data = FolderIds(service).open_data(service.call(_symbol(invocation), **kwargs), None)
    return data, _meta(invocation, auth.workspace_id, resolved_project(invocation))


def browse_workspace(invocation: Invocation) -> HandlerResult:
    """Browse all resources in the active workspace (projects, datasets, folders)."""
    document = invocation.load_input() or {}
    kwargs: dict[str, Any] = {}
    _forward_optional(document, kwargs, ("level", "fields", "limit"))
    with open_service(invocation) as (service, auth):
        data = FolderIds(service).open_data(service.call(_symbol(invocation), **kwargs), None)
    return data, _meta(invocation, auth.workspace_id, resolved_project(invocation))


def browse_resources(invocation: Invocation) -> HandlerResult:
    """List one project's resources a cursor page at a time (resources v2)."""
    project_id = require_project(invocation)
    document = invocation.load_input() or {}
    kwargs: dict[str, Any] = {"project_id": project_id}
    _forward_optional(
        document,
        kwargs,
        (
            "parent_type",
            "parent_id",
            "resource_type",
            "search",
            "cursor",
            "limit",
            "sort",
            "fields",
        ),
    )
    _canonical_resource_inputs(kwargs)
    with open_service(invocation) as (service, auth):
        data = FolderIds(service).open_data(service.call(_symbol(invocation), **kwargs), project_id)
    return _with_object_ids(data), _meta(invocation, auth.workspace_id, project_id)


def browse_resource(invocation: Invocation) -> HandlerResult:
    """Get one resource of the active project: type, then id, as positionals."""
    project_id = require_project(invocation)
    resource_type = invocation.positional("resource_type")
    object_id = invocation.positional("object_id")
    if not resource_type or object_id is None:
        raise CliError(
            code=CODE_MISSING_ARGUMENT,
            message="This command requires a resource type and a resource id.",
            exit_status=EXIT_USAGE,
            hint="Pass the type, then the id: mammoth browse resource dataset 123.",
        )
    with open_service(invocation) as (service, auth):
        folders = FolderIds(service)
        resource_type = canonical_resource_type(str(resource_type))
        if resource_type == "label":
            object_id = folders.label(project_id, int(object_id))
        data = service.call(
            _symbol(invocation),
            resource_type=str(resource_type),
            object_id=int(object_id),
            project_id=project_id,
        )
        data = folders.open_data(data, project_id)
    return data, _meta(invocation, auth.workspace_id, project_id)


def browse_ancestors(invocation: Invocation) -> HandlerResult:
    """Get the folder path (root first) down to a folder of the active project."""
    project_id = require_project(invocation)
    resource_id = _require_int_positional(invocation, "resource id")
    with open_service(invocation) as (service, auth):
        try:
            found = service.call(
                _symbol(invocation), resource_id=resource_id, project_id=project_id
            )
        except CliError as exc:
            if exc.code != CODE_RESOURCE_NOT_FOUND:
                raise
            raise ancestors_needs_a_folder(exc) from exc
        data = FolderIds(service).open_data(found, project_id)
    return data, _meta(invocation, auth.workspace_id, project_id)


def browse_search(invocation: Invocation) -> HandlerResult:
    """Search resources across every project of the workspace (resources v2).

    ``resource_type`` ``dataset`` means the route's ``datasource``, ``folder`` its ``label``.
    Each dataset hit
    carries ``dataset_id`` and each view hit ``view_id``: pass those, never the tree ``id``.
    """
    document = invocation.load_input() or {}
    kwargs: dict[str, Any] = {}
    _forward_optional(
        document, kwargs, ("search", "resource_type", "cursor", "limit", "sort", "fields")
    )
    _canonical_resource_inputs(kwargs)
    with open_service(invocation) as (service, auth):
        data = FolderIds(service).open_data(service.call(_symbol(invocation), **kwargs), None)
    return _with_object_ids(data), _meta(invocation, auth.workspace_id, None)


def browse_resources_bulk(invocation: Invocation) -> HandlerResult:
    """Get many resources of the active project by type and id in one go (resources v2)."""
    project_id = require_project(invocation)
    document = invocation.load_input() or {}
    if "items" not in document:
        raise CliError(
            code=CODE_MISSING_FIELD,
            message="This command requires the 'items' input field.",
            exit_status=EXIT_USAGE,
            hint='Pass pairs via --input, for example: --input \'{"items": [["dataview", 42]]}\'.',
        )
    with open_service(invocation) as (service, auth):
        folders = FolderIds(service)
        items = [list(item) for item in document["items"]]
        open_ids = [int(item[1]) for item in items if item[0] == "label"]
        label_ids = iter(folders.labels(project_id, open_ids))
        items = [[item[0], next(label_ids)] if item[0] == "label" else item for item in items]
        data = folders.open_data(
            service.call(_symbol(invocation), items=items, project_id=project_id), project_id
        )
    return {"resources": data}, _meta(invocation, auth.workspace_id, project_id)
