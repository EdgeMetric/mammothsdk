"""Resolved command contracts used by the M2 binding pilot.

The command manifest describes policy and the public SDK signature describes
the callable fields.  This module joins those two existing sources into one
small, immutable description for the commands that have migrated to the
contract pilot.  It intentionally does not replace the manifest or the SDK
coercion layer: domain handlers still own transformations such as compiling a
condition and expanding upload positionals.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, replace
from functools import cache
from types import MappingProxyType
from typing import Any, Literal, cast

from mammoth_cli.manifest.loader import command_by_id, load_commands
from mammoth_cli.services.argspec import ArgSpec, FieldSpec, arg_spec
from mammoth_cli.services.input_fields import (
    TASK_COUNT_FIELD,
    accepts_resource_dataset,
    accepts_task_count_precondition,
    excluded_input_fields,
    handler_owned_fields,
    is_closed_zero_input,
)
from mammoth_cli.services.openapi_types import openapi_body_schema_for
from mammoth_cli.services.positional_spec import PositionalSpec
from mammoth_cli.services.positionals import resolve_positionals
from mammoth_cli.services.type_system import is_opaque_mapping, json_schema


class ContractBindingError(ValueError):
    """Raised when a supplied input has no declared contract destination."""


def _freeze(value: Any) -> Any:
    """Recursively freeze JSON-shaped metadata used by a contract."""
    if isinstance(value, dict):
        return MappingProxyType({str(key): _freeze(item) for key, item in value.items()})
    if isinstance(value, list):
        return tuple(_freeze(item) for item in value)
    return value


def thaw_contract_metadata(value: Any) -> Any:
    """Return a JSON-library-compatible copy of frozen contract metadata."""
    if isinstance(value, Mapping):
        return {str(key): thaw_contract_metadata(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [thaw_contract_metadata(item) for item in value]
    return value


def _record_policy(record: Mapping[str, Any], key: str, default: Any = None) -> Any:
    """Read a manifest policy value without allowing mutable record leakage."""
    value = record.get(key, default)
    return _freeze(value) if isinstance(value, (dict, list)) else value


@dataclass(frozen=True)
class ResolvedCommandContract:
    """The immutable binding and policy description for one command.

    ``fields`` contains only fields accepted from the input document.  A
    positional or authenticated context value is represented separately in
    ``context_bindings`` and therefore cannot be supplied by a JSON document.
    ``adapter_inputs`` documents fields whose value is deliberately consumed
    or transformed by a domain adapter before the SDK call.
    """

    command_id: str
    sdk_symbol: str | None
    fields: tuple[FieldSpec, ...]
    positionals: tuple[PositionalSpec, ...]
    input_bindings: Mapping[str, str]
    adapter_inputs: frozenset[str]
    context_bindings: Mapping[str, str]
    input_schema: Mapping[str, Any] | None
    extensibility: str
    mutation_class: str | None
    confirmation: str | None
    wait_policy: str | None
    result_model: str | None
    capability_identity: tuple[str, ...]

    @property
    def accepted_fields(self) -> tuple[FieldSpec, ...]:
        """The accepted input fields, in SDK signature order."""
        return self.fields

    @property
    def accepted_field_names(self) -> frozenset[str]:
        """Names admitted from a structured input document.

        This is deliberately exposed by the resolved contract instead of
        requiring callers to rebuild a set from SDK introspection. Admission,
        schema discovery and binding therefore share the same post-filtered
        field set (including positional/context exclusions).
        """
        return frozenset(field.name for field in self.fields)

    @property
    def declared_input_names(self) -> frozenset[str]:
        """Input names with an explicit binding or adapter consumption rule."""
        return self.accepted_field_names | self.adapter_inputs

    @property
    def accepts_extra(self) -> bool:
        """Whether the SDK callable declares a ``**kwargs`` extension point."""
        return self.extensibility != "closed"

    @property
    def sdk_keyword_bindings(self) -> Mapping[str, str]:
        """Explicit name used by callers that distinguish input from SDK bindings."""
        return self.input_bindings

    @property
    def effects(self) -> str | None:
        """Manifest effect/mutation classification."""
        return self.mutation_class

    @property
    def wait_behavior(self) -> str | None:
        """Manifest async wait policy."""
        return self.wait_policy

    @property
    def result_contract(self) -> str | None:
        """Public result model name associated with the command."""
        return self.result_model

    @property
    def capability_id(self) -> tuple[str, ...]:
        """Stable OpenAPI capability identity for the command."""
        return self.capability_identity

    def bind(self, document: Mapping[str, Any] | None = None, **context: Any) -> dict[str, Any]:
        """Bind input fields and explicit context to SDK keyword names.

        A positional/context value wins over a same-named fallback input.  The
        caller supplies transformed adapter values explicitly; this method only
        verifies that every document key has a declared destination and copies
        it to the SDK keyword selected by this contract.
        """
        values = dict(document or {})
        # A bound invocation can be passed through a second domain adapter
        # (for example a generated dashboard handler adds its positional
        # resource and then calls this helper once more).  Context values are
        # not admitted from the request document, but once they have crossed
        # the contract boundary they are safe and must remain idempotent.
        bound_context_names = set(self.context_bindings) & set(values)
        unknown = sorted(set(values) - self.declared_input_names - bound_context_names)
        if unknown and self.extensibility == "closed":
            raise ContractBindingError(
                f"Input field(s) have no declared binding for '{self.command_id}': "
                f"{', '.join(unknown)}"
            )
        bound: dict[str, Any] = {
            self.input_bindings.get(name, name): value
            for name, value in values.items()
            if name not in bound_context_names
        }
        for name in bound_context_names:
            destination = self.context_bindings[name]
            bound[destination] = values[name]
        undeclared_context = sorted(set(context) - set(self.context_bindings))
        if undeclared_context:
            raise ContractBindingError(
                f"Context field(s) have no declared binding for '{self.command_id}': "
                f"{', '.join(undeclared_context)}"
            )
        for name, value in context.items():
            context_destination = self.context_bindings.get(name)
            # The explicit context check above makes this assertion a useful
            # guard if the implementation changes the mapping representation.
            assert context_destination is not None
            bound[context_destination] = value
        return bound


def _input_schema(
    command_id: str,
    record: Mapping[str, Any],
    fields: tuple[FieldSpec, ...],
    positionals: tuple[PositionalSpec, ...],
) -> Mapping[str, Any] | None:
    """Build the contract's closed input schema from its fields."""
    if not fields:
        return MappingProxyType(
            {
                "type": "object",
                "properties": MappingProxyType({}),
                "required": (),
                "additionalProperties": False,
            }
        )
    properties: dict[str, Any] = {}
    operation_ids = tuple(str(item) for item in record.get("operation_ids", ()))
    body_schema = openapi_body_schema_for(operation_ids)
    for field in fields:
        if field.name == "body" and is_opaque_mapping(field.annotation) and body_schema is not None:
            properties[field.name] = body_schema
        else:
            properties[field.name] = json_schema(field.annotation, field.name)
    fallbacks = {item.falls_back_to_field for item in positionals if item.falls_back_to_field}
    schema: dict[str, Any] = {
        "type": "object",
        "properties": properties,
        "required": [
            field.name for field in fields if field.required and field.name not in fallbacks
        ],
        "additionalProperties": False,
    }
    if command_id == "batch.create-spec":
        properties = cast(dict[str, Any], schema["properties"])
        schema["oneOf"] = [
            {
                "required": ["source_id", "mapping"],
                "properties": properties,
                "additionalProperties": False,
            },
            {
                "required": ["file_id"],
                "properties": properties,
                "additionalProperties": False,
            },
        ]
    return cast(Mapping[str, Any], _freeze(schema))


# These are the first reviewed domain adapters.  Keeping the catalog explicit
# makes a dropped field visible in tests instead of silently forwarding every
# SDK argument by reflection.  The resolver remains generic for discovery.
_PILOT_ADAPTER_INPUTS: dict[str, frozenset[str]] = {
    "file.upload": frozenset({"files"}),
    "view.transform.math": frozenset({"condition"}),
    "view.transform.lookup": frozenset(),
    "dashboard.source.list": frozenset(),
}

# Local commands do not have a public SDK signature to introspect.  They still
# need the same closed admission contract as API-backed commands: otherwise a
# bespoke handler can accidentally accept an arbitrary document (or silently
# ignore a misspelled field) while discovery reports no useful request shape.
# Keep this catalog explicit and deliberately boring.  Command-specific
# conversions remain in the named handlers, while these fields are the only
# values that may cross the structured-input boundary.
_LOCAL_CONTRACT_FIELDS: dict[str, tuple[FieldSpec, ...]] = {
    "project.ensure": (FieldSpec("name", required=False, annotation=str),),
    "doctor": (FieldSpec("wait", required=False, annotation=int, default=0),),
    "resolve": (FieldSpec("all_projects", required=False, annotation=bool, default=False),),
    "dataset.find": (FieldSpec("all_projects", required=False, annotation=bool, default=False),),
    "dataset.definition.add": (
        FieldSpec("term", required=True, annotation=str),
        FieldSpec("definition", required=True, annotation=str),
    ),
    "schema.get": (FieldSpec("full", required=False, annotation=bool, default=False),),
    "schema.list": (
        FieldSpec("family", required=False, annotation=str | None, default=None),
        FieldSpec("full", required=False, annotation=bool, default=False),
    ),
    "auth.login": (
        FieldSpec("api_token", required=True, annotation=str),
        FieldSpec("server_prefix", required=False, annotation=str | None, default=None),
    ),
    "completion.install": (
        FieldSpec("shell", required=False, annotation=str | None, default=None),
    ),
    "completion.show": (FieldSpec("shell", required=False, annotation=str | None, default=None),),
    "skill.install": (
        FieldSpec("agents", required=False, annotation=list[str] | None, default=None),
        FieldSpec("scope", required=False, annotation=str, default="user"),
        FieldSpec("force", required=False, annotation=bool, default=False),
    ),
    "log.path": (),
    "log.tail": (
        FieldSpec("days", required=False, annotation=int, default=1),
        FieldSpec("limit", required=False, annotation=int, default=50),
        FieldSpec("errors_only", required=False, annotation=bool, default=False),
        FieldSpec("command_id", required=False, annotation=str | None, default=None),
        FieldSpec("run_id", required=False, annotation=str | None, default=None),
    ),
    "history.list": (
        FieldSpec("limit", required=False, annotation=int, default=20),
        FieldSpec("undoable_only", required=False, annotation=bool, default=False),
    ),
    "history.show": (),
    "history.undo": (FieldSpec("force", required=False, annotation=bool, default=False),),
    "history.resume": (
        FieldSpec("from_line", required=False, annotation=int | None, default=None),
    ),
    "recipe.list": (),
    "recipe.run": (
        FieldSpec("inputs", required=False, annotation=dict[str, Any] | None, default=None),
    ),
    "skill.list": (),
    "skill.show": (FieldSpec("file", required=False, annotation=str | None, default=None),),
    "skill.agents-md.install": (
        FieldSpec("path", required=False, annotation=str | None, default=None),
    ),
    "skill.path": (
        FieldSpec("agents", required=False, annotation=list[str] | None, default=None),
        FieldSpec("scope", required=False, annotation=str, default="user"),
    ),
    "skill.uninstall": (
        FieldSpec("agents", required=False, annotation=list[str] | None, default=None),
        FieldSpec("scope", required=False, annotation=str, default="user"),
    ),
    "skill.update": (
        FieldSpec("agents", required=False, annotation=list[str] | None, default=None),
        FieldSpec("scope", required=False, annotation=str, default="user"),
        FieldSpec("force", required=False, annotation=bool, default=False),
    ),
    # Period-analysis composites over view data aggregate (view_drivers.py,
    # view_forecast.py); the
    # condition takes aggregate's own condition shape.
    "view.data.drivers": (
        FieldSpec("measure", required=True, annotation=dict[str, Any]),
        FieldSpec("date_column", required=True, annotation=str),
        FieldSpec("compare", required=True, annotation=list[Any]),
        FieldSpec("by", required=True, annotation=list[str]),
        FieldSpec("conditions", required=False, annotation=dict[str, Any] | None, default=None),
    ),
    "view.data.forecast": (
        FieldSpec("measure", required=True, annotation=dict[str, Any]),
        FieldSpec("date_column", required=True, annotation=str),
        FieldSpec(
            "unit", required=False, annotation=Literal["month", "quarter", "week"], default="month"
        ),
        FieldSpec("periods", required=False, annotation=int, default=1),
        FieldSpec("conditions", required=False, annotation=dict[str, Any] | None, default=None),
    ),
}


@cache
def _release_batch_spec_fields() -> tuple[FieldSpec, ...]:
    """The accepted batch-spec fields; built on first use so the batch models stay unloaded."""
    from mammoth.models.batches import (
        ColumnIdMapping,
        ColumnNameMapping,
        NewDsDetails,
        ProjectedSourceColumn,
    )

    return (
        FieldSpec("source_id", required=False, annotation=int | None, default=None),
        FieldSpec(
            "mapping",
            required=False,
            annotation=list[ColumnNameMapping] | list[ColumnIdMapping] | None,
            default=None,
        ),
        FieldSpec("validate_only", required=False, annotation=bool, default=False),
        FieldSpec("delete_source_ds", required=False, annotation=bool, default=False),
        FieldSpec("replace", required=False, annotation=bool | None, default=None),
        FieldSpec("new_ds_details", required=False, annotation=NewDsDetails | None, default=None),
        FieldSpec("file_id", required=False, annotation=int | None, default=None),
        FieldSpec(
            "projected_source_schema",
            required=False,
            annotation=list[ProjectedSourceColumn] | None,
            default=None,
        ),
    )


# view.data.compare's own handler never calls its manifest sdk_symbol directly
# -- it runs view.data.aggregate's own handler once per view and joins
# client-side (see mammoth_cli.commands.view.view_data_compare). The manifest
# still names that symbol so discovery is accurate, but the accepted document
# fields are authored here rather than introspected, minus view.data.aggregate's
# own dataset_id override (compare has no per-view dataset positional) and its
# async-wait fields (compare's wait_policy is not_async).
_VIEW_DATA_COMPARE_FIELDS = (
    FieldSpec("aggregations", required=False, annotation=list[Any] | None, default=None),
    FieldSpec("group_by", required=False, annotation=list[Any] | None, default=None),
    FieldSpec("metric", required=False, annotation=dict[str, Any] | None, default=None),
    FieldSpec("condition", required=False, annotation=dict[str, Any] | None, default=None),
    FieldSpec("sequence", required=False, annotation=int | None, default=None),
    FieldSpec("limit", required=False, annotation=int | None, default=None),
)

# view.data.profile's handler is a CLI composite: it asks the backend for
# whole-view aggregates (DataviewsAPI.aggregate, named in the manifest so
# discovery has an SDK anchor) and never forwards these fields to it. The
# accepted document fields are authored here.
_VIEW_DATA_PROFILE_FIELDS = (
    FieldSpec("target", required=False, annotation=str | None, default=None),
    FieldSpec("columns", required=False, annotation=list[str] | None, default=None),
    FieldSpec("top", required=False, annotation=int, default=5),
    FieldSpec("limit", required=False, annotation=int, default=50),
)

# view.variants.create is a CLI composite over view create (clone_from) and
# view transform filter; its document fields are authored here.
_VIEW_VARIANTS_CREATE_FIELDS = (
    FieldSpec("from_view", required=True, annotation=int),
    FieldSpec("column", required=True, annotation=str),
    FieldSpec("values", required=True, annotation=list[str | int | float]),
    FieldSpec("name_template", required=False, annotation=str | None, default=None),
)

# view.transform.update-column and view.transform.first-name are CLI one-call ops over
# view.transform.math (existing_column) and view.transform.substring (first-word regex);
# their document fields are authored here.
_VIEW_UPDATE_COLUMN_FIELDS = (
    FieldSpec("column", required=True, annotation=str),
    FieldSpec("expression", required=True, annotation=str),
)
# view.transform.batch: each step is {"op", "input"}; ``input`` is that op's own document, bound
# by the op's contract, so it is not repeated here.
_VIEW_TRANSFORM_BATCH_FIELDS = (FieldSpec("steps", required=True, annotation=list[dict[str, Any]]),)
_VIEW_FIRST_NAME_FIELDS = (
    FieldSpec("column", required=True, annotation=str),
    FieldSpec("new_column", required=False, annotation=str | None, default=None),
    FieldSpec("existing_column", required=False, annotation=str | None, default=None),
)

# view.conditional-format.create: ``rule`` (raw body) stays accepted; the typed fields build one
# rule per column (per-cell threshold) or one row rule (see
# mammoth_cli.services.conditional_format). ``rule`` is therefore optional here -- the handler
# requires one form or the other.
_VIEW_CF_CREATE_FIELDS = (
    FieldSpec("dataset_id", required=True, annotation=int),
    FieldSpec("rule", required=False, annotation=dict[str, Any] | None, default=None),
    FieldSpec("columns", required=False, annotation=list[str] | None, default=None),
    FieldSpec("operator", required=False, annotation=str | None, default=None),
    FieldSpec("value", required=False, annotation=Any, default=None),
    FieldSpec("color", required=False, annotation=str | None, default=None),
    FieldSpec("name", required=False, annotation=str | None, default=None),
    FieldSpec(
        "applies_to", required=False, annotation=Literal["row", "columns"] | None, default=None
    ),
    FieldSpec("match", required=False, annotation=Literal["any", "all"] | None, default=None),
)

# dashboard.filter.add/remove are CLI composites over canvas get + canvas save
# (DashboardsAPI.canvas_save is named in the manifest as the SDK anchor); the
# canvas body is built by the handler, so the document carries only the filter.
_DASHBOARD_FILTER_ADD_FIELDS = (
    FieldSpec("field", required=True, annotation=str),
    FieldSpec(
        "control",
        required=False,
        annotation=Literal["multi", "dropdown", "chips", "search", "range", "motion"] | None,
        default=None,
    ),
    FieldSpec("label", required=False, annotation=str | None, default=None),
    FieldSpec("default", required=False, annotation=list[str] | None, default=None),
)
_DASHBOARD_FILTER_REMOVE_FIELDS = (FieldSpec("field", required=True, annotation=str),)

# The remaining S1 commands are intentionally closed zero-input commands.  A
# command may still receive ordinary positional/context values; those are
# represented by ``positionals`` and never become structured-input keys.
_LOCAL_COMMANDS = frozenset(
    {
        "auth.login",
        "auth.logout",
        "auth.status",
        "auth.switch",
        "calc",
        "bench",
        "capabilities",
        "capability.find",
        "capability.get",
        "capability.list",
        "completion.install",
        "completion.show",
        "config.get",
        "config.list",
        "config.path",
        "config.set",
        "context.project.clear",
        "context.project.status",
        "context.project.use",
        "context.show",
        "dataset.column-stats",
        "dataset.columns",
        "dataset.definition.add",
        "dataset.definition.list",
        "dataset.definition.remove",
        "dataset.find",
        "dataset.search",
        "dataset.schema-diff",
        "doctor",
        "project.check",
        "project.ensure",
        "resolve",
        "run",
        "folder.find",
        "how",
        "link",
        "history.list",
        "history.show",
        "history.undo",
        "history.resume",
        "recipe.list",
        "recipe.run",
        "log.path",
        "log.tail",
        "schema.find",
        "schema.get",
        "schema.list",
        "skill.agents-md.install",
        "skill.install",
        "skill.list",
        "skill.path",
        "skill.show",
        "skill.uninstall",
        "skill.update",
        "upgrade",
        "version",
        "view.data.drivers",
        "view.data.forecast",
    }
)

# C2/S2 is the first API-backed family migrated after the local/auth pilot.
# Keep the route set explicit: a family is not considered migrated merely
# because a manifest record happens to have an SDK signature.  The S2 handlers
# consume ``Invocation.bound_input`` and therefore use this same contract for
# admission, schema discovery, and SDK-bound values.
S2_COMMANDS = frozenset(
    {
        "addon.connector.add",
        "addon.connector.remove",
        "addon.storage.add",
        "addon.storage.remove",
        "addon.user.add",
        "addon.user.remove",
        "annotation.comment.add",
        "annotation.create",
        "annotation.delete",
        "annotation.list",
        "annotation.update",
        "browse.ancestors",
        "browse.folder",
        "browse.project",
        "browse.resource",
        "browse.resources",
        "browse.root",
        "browse.search",
        "browse.workspace",
        "dataset.bulk-delete",
        "dataset.bulk-update",
        "dataset.create",
        "dataset.create-from-pdf",
        "dataset.data",
        "dataset.delete",
        "dataset.file-settings.get",
        "dataset.file-settings.undo",
        "dataset.file-settings.update",
        "dataset.get",
        "dataset.list",
        "dataset.refresh",
        "dataset.rename",
        "dataset.restore",
        "dataset.trash",
        "dataset.update",
        "file.bulk-delete",
        "file.delete",
        "file.extract-sheets",
        "file.get",
        "file.list",
        "file.set-password",
        "file.update",
        "file.upload",
        "file.upload-folder",
        "folder.bulk-delete",
        "folder.create",
        "folder.delete",
        "folder.get",
        "folder.list",
        "folder.move",
        "folder.root",
        "folder.trash",
        "folder.update",
        "notification.delete",
        "notification.delete-batch",
        "notification.list",
        "notification.update",
        "notification.update-batch",
        "project.bulk-delete",
        "project.bulk-update",
        "project.checkpoint.list",
        "project.create",
        "project.data-check.list",
        "project.delete",
        "project.get",
        "project.list",
        "project.memory.add",
        "project.memory.list",
        "project.memory.remove",
        "project.needs-attention",
        "project.pending-changes",
        "project.publish-credentials",
        "project.resource-dependencies",
        "project.resource-status",
        "project.sample-flow",
        "project.update",
        "project.user.add",
        "project.user.remove",
        "project.user.update",
        "trash.add",
        "trash.list",
        "trash.restore",
        "workspace.accept-invite",
        "workspace.app-usage",
        "workspace.check-expression",
        "workspace.create",
        "workspace.delete",
        "workspace.get",
        "workspace.home",
        "workspace.list",
        "workspace.llm-task",
        "workspace.reactivate",
        "workspace.storage-breakdown",
        "workspace.update",
        "workspace.user.add",
        "workspace.user.get",
        "workspace.user.list",
        "workspace.user.remove",
        "workspace.user.remove-batch",
        "workspace.user.update",
        "workspace.user.update-batch",
    }
)

# ``ViewExport`` destination helpers intentionally expose ``**kwargs`` for
# legacy trigger controls.  The CLI keeps those helpers typed and closed at
# its boundary so discovery and strict admission show the reviewed destination
# shape instead of an unbounded dictionary.
_SPECIAL_EXPORT_REQUIRED: dict[str, frozenset[str]] = {
    "view.export.dataset": frozenset(),
    "view.export.managed-s3": frozenset(),
    "view.export.live-link": frozenset(),
    "view.export.azure-blob": frozenset(
        {"storage_account_name", "tenant_id", "client_id", "client_secret", "container_name"}
    ),
    "view.export.bigquery": frozenset({"selected_profile", "selected_identity", "table"}),
    "view.export.elasticsearch": frozenset({"host", "username", "password", "index"}),
    "view.export.email": frozenset({"emails"}),
    "view.export.ftp": frozenset({"domain", "directory", "file", "username", "password"}),
    "view.export.mssql": frozenset({"host", "port", "database", "table", "username", "password"}),
    "view.export.mysql": frozenset({"host", "port", "database", "table", "username", "password"}),
    "view.export.onedrive": frozenset({"tenant_id", "client_id", "client_secret", "user_id"}),
    "view.export.postgres": frozenset(
        {"host", "port", "database", "table", "username", "password"}
    ),
    "view.export.powerbi": frozenset({"username", "password", "client_id", "dataset", "table"}),
    "view.export.redshift": frozenset(
        {"host", "port", "database", "table", "username", "password"}
    ),
    "view.export.rest": frozenset({"base_url", "endpoint_path"}),
    "view.export.sftp": frozenset({"host", "username"}),
    "view.export.sharepoint": frozenset({"tenant_id", "client_id", "client_secret", "site_url"}),
    "view.export.tableau": frozenset({"server_url", "token_name", "token_secret"}),
}
_SPECIAL_EXPORT_COMMON: dict[str, Any] = {
    "dataset_id": int,
    "trigger_type": Any,
    "run_immediately": bool,
    "validate_only": bool,
    "end_of_pipeline": bool,
    "additional_properties": dict[str, Any],
    "condition": Any,
}


def _special_export_fields(command_id: str, spec: ArgSpec | None) -> tuple[FieldSpec, ...] | None:
    required = _SPECIAL_EXPORT_REQUIRED.get(command_id)
    if required is None:
        return None
    declared = list(spec.fields if spec is not None else ())
    declared_names = {field.name for field in declared}
    for name, annotation in _SPECIAL_EXPORT_COMMON.items():
        if name not in declared_names:
            declared.append(FieldSpec(name=name, required=False, annotation=annotation))
    return tuple(declared)


# These family sets are derived from the checked-in command manifest rather
# than copied from the workbook.  They make the admission boundary closed for
# the completed C2 slices while leaving S5 (exports/connectors) available for
# its owner to migrate independently. S7 publishes its shared catalog below;
# its command handlers remain owned by that worker.
# The prefixes are intentionally narrow and the resulting counts are asserted
# by the route-ledger tests.
S3_COMMANDS = frozenset(
    record["command_id"]
    for record in load_commands()
    if str(record["command_id"]).startswith("view.")
    and not str(record["command_id"]).startswith("view.export.")
    and not str(record["command_id"]).startswith(
        ("view.checkpoint.", "view.draft.", "view.pipeline.", "view.task.", "view.version.")
    )
)
S4_COMMANDS = frozenset(
    record["command_id"]
    for record in load_commands()
    if str(record["command_id"]).split(".", 1)[0]
    in {"batch", "job", "parameter", "snippet", "workflow"}
    or str(record["command_id"]).startswith(
        ("view.checkpoint.", "view.draft.", "view.pipeline.", "view.task.", "view.version.")
    )
)
S6_COMMANDS = frozenset(
    record["command_id"]
    for record in load_commands()
    if str(record["command_id"]).split(".", 1)[0] in {"dashboard", "report", "template"}
)
#: Commands in the S7 families that came with the server master routes of 2026-12-08, after
#: the S7 cohort was frozen. Their SDK methods take no extra keywords, so their input is
#: closed without the cohort.
_AFTER_S7_COHORT = frozenset(
    {
        "agent.access.alert.create",
        "agent.access.alert.delete",
        "agent.access.alert.draft",
        "agent.access.alert.list",
        "agent.access.alert.pause",
        "agent.access.alert.preview",
        "agent.access.alert.update",
        "agent.access.analytics.get",
        "agent.access.analytics.unanswered.dismiss",
        "agent.access.analytics.unanswered.restore",
        "agent.access.analytics.unanswered.tell-mammoth",
        "agent.access.analytics.unanswered.try",
        "agent.access.analytics.unanswered.try-get",
        "agent.access.analytics.unanswered.wait-for-data",
        "agent.access.announcement.auto",
        "agent.access.announcement.change",
        "agent.access.announcement.create",
        "agent.access.announcement.dismiss",
        "agent.access.announcement.dismiss-mine",
        "agent.access.announcement.list",
        "agent.access.announcement.mine",
        "agent.access.announcement.reach",
        "agent.access.announcement.send",
        "agent.access.announcement.stop",
        "agent.access.ask-data.discovery",
        "agent.access.ask-data.files",
        "agent.access.ask-data.folders",
        "agent.access.ask-data.get",
        "agent.access.ask-data.save",
        "agent.access.ask-data.table-change",
        "agent.access.ask-data.tables",
        "agent.access.ask-data.tables-confirm",
        "agent.access.ask-data.welcome",
        "agent.access.asked.dismiss-proposal",
        "agent.access.asked.get",
        "agent.access.asked.unverify",
        "agent.access.asked.verify",
        "agent.access.assistant.digest",
        "agent.access.assistant.forget-fact",
        "agent.access.assistant.get",
        "agent.access.assistant.keep-fact",
        "agent.access.assistant.main-room",
        "agent.access.assistant.person.brief",
        "agent.access.assistant.person.brief-update",
        "agent.access.assistant.person.cancel-email-move",
        "agent.access.assistant.person.digest",
        "agent.access.assistant.person.get",
        "agent.access.assistant.person.main-room",
        "agent.access.assistant.person.move-email",
        "agent.access.assistant.person.preview-block",
        "agent.access.assistant.person.summary-email",
        "agent.access.assistant.person.summary-email-test",
        "agent.access.assistant.person.undo-change",
        "agent.access.assistant.switch",
        "agent.access.assistant.updates",
        "agent.access.canvas.addables",
        "agent.access.canvas.create",
        "agent.access.canvas.delete",
        "agent.access.canvas.figure-add",
        "agent.access.canvas.get",
        "agent.access.canvas.list",
        "agent.access.canvas.objects-save",
        "agent.access.canvas.rename",
        "agent.access.canvas.snippet-add",
        "agent.access.canvas.star",
        "agent.access.canvas.stars",
        "agent.access.canvas.tile-add",
        "agent.access.chart-excel",
        "agent.access.chat.chart.edit",
        "agent.access.chat.chart.list",
        "agent.access.chat.chart.undo",
        "agent.access.chat.share-people",
        "agent.access.chat.share.get",
        "agent.access.chat.share.refresh",
        "agent.access.chat.share.set",
        "agent.access.explore-list.get",
        "agent.access.explore-list.save",
        "agent.access.explore.cards",
        "agent.access.explore.display",
        "agent.access.explore.download",
        "agent.access.explore.files",
        "agent.access.explore.highlights",
        "agent.access.explore.preview",
        "agent.access.explore.questions",
        "agent.access.file-reach",
        "agent.access.first-visit.prepare",
        "agent.access.grant.move-room",
        "agent.access.grant.previous",
        "agent.access.grant.remove-room",
        "agent.access.grant.reset-to-preset",
        "agent.access.grant.send-invite",
        "agent.access.grant.welcome-draft",
        "agent.access.invite-preview",
        "agent.access.main-room.get",
        "agent.access.main-room.pick",
        "agent.access.menu.get",
        "agent.access.menu.save",
        "agent.access.my-agent.get",
        "agent.access.my-agent.guess",
        "agent.access.my-agent.prepare",
        "agent.access.my-agent.tile.add",
        "agent.access.my-agent.tile.add-verified",
        "agent.access.my-agent.tile.list",
        "agent.access.my-agent.undo",
        "agent.access.my-agent.update",
        "agent.access.offer.answer",
        "agent.access.offer.next",
        "agent.access.pin.add",
        "agent.access.pin.list",
        "agent.access.pin.remove",
        "agent.access.pin.unwatch",
        "agent.access.pin.watch",
        "agent.access.report.act",
        "agent.access.report.list",
        "agent.access.room-map",
        "agent.access.room.dashboard-hidden",
        "agent.access.room.dashboards",
        "agent.access.room.engagement",
        "agent.access.room.invite-ask",
        "agent.access.room.invite-cancel",
        "agent.access.room.people",
        "agent.access.room.split.get",
        "agent.access.room.split.set",
        "agent.access.room.split.values",
        "agent.access.rules.get",
        "agent.access.rules.save",
        "agent.access.slack.disconnect",
        "agent.access.slack.get",
        "agent.access.slack.link-code",
        "agent.access.slack.resolve-waiting",
        "agent.access.start-over",
        "agent.access.start-screen.chart",
        "agent.access.today.ask",
        "agent.access.today.asks.about",
        "agent.access.today.asks.get",
        "agent.access.today.asks.ideas",
        "agent.access.today.asks.request",
        "agent.access.today.asks.reset",
        "agent.access.today.asks.reword",
        "agent.access.today.asks.save",
        "agent.access.today.asks.skip",
        "agent.access.today.block.check",
        "agent.access.today.block.explore",
        "agent.access.today.block.follow-ups",
        "agent.access.today.block.preview",
        "agent.access.today.block.suggest",
        "agent.access.today.fact.forget",
        "agent.access.today.issue.get",
        "agent.access.today.issue.list",
        "agent.access.today.seen",
        "agent.access.usage",
        "agent.access.welcome",
        "agent.access.your-data",
        "agent.session.connector-handoff.cancel",
        "agent.session.connector-handoff.continue",
        "agent.session.connector-handoff.create",
        "agent.session.connector-handoff.get",
        "agent.session.workflow.keep-tables",
        "agent.session.workflow.list",
        "agent.session.workflow.say",
        "agent.session.workflow.set",
        "agent.turn.need",
        "automation.receipts.email.allow",
        "automation.receipts.email.get",
        "automation.receipts.email.leave-out",
        "automation.receipts.email.make",
        "automation.receipts.list",
        "automation.receipts.summary",
        "automation.run-file.add-checked",
        "automation.run-file.check",
        "automation.run-file.leave-out",
        "automation.schedulable-export.list",
        "automation.schedulable-export.set-destination",
        "support.beta.feature.set",
        "support.beta.list",
        "support.beta.workspace.add",
        "support.beta.workspace.remove",
        "support.notification.editors.set",
        "support.notification.list",
        "support.notification.posthog-key.remove",
        "support.notification.posthog-key.set",
        "support.notification.route.save",
        "support.notification.sends",
        "support.notification.slack-token.remove",
        "support.notification.slack-token.set",
        "support.notification.test",
        "support.notification.tools-key.create",
        "support.workflow-template.review",
        "support.workflow-template.review-list",
        "support.workspace.ai.get",
        "support.workspace.ai.report",
        "support.workspace.ai.set",
        "support.workspace.cancel-deletion",
        "support.workspace.delete-now",
        "support.workspace.user-activity",
        "user.agent-email.ask.get",
        "user.agent-email.ask.set",
        "user.agent-email.get",
        "user.agent-email.set-workspace",
        "user.join-request.create",
        "user.join-suggestion.get",
        "user.verification-email.send",
    }
)

# S7 owns these remaining families.  Exporting the manifest-derived inventory
# here keeps the shared interface available to its worker without claiming
# that this slice has admitted or bound those handlers yet.
S7_COMMANDS = frozenset(
    record["command_id"]
    for record in load_commands()
    if str(record["command_id"]).split(".", 1)[0]
    in {
        "activity",
        "agent",
        "ai",
        "automation",
        "billing",
        "client-app",
        "schedule",
        "token",
        "support",
        "user",
    }
    # The S7 ledger is a frozen 104-route cohort.  REL-480 and ``automation run`` (#486) were
    # added later and have their own focused tests; do not silently change this cohort
    # denominator when new bindings land.
    and str(record["command_id"]) not in {"ai.retention.condition", "automation.run"}
    and str(record["command_id"]) not in _AFTER_S7_COHORT
)

#: Fields the SDK method requires but the handler does not: another input stands in for them
#: or the handler has a default. Listed as required, they told callers to send ``patch`` beside
#: ``add_datasets``, which the handler then refuses.
_OPTIONAL_IN_HANDLER: dict[str, frozenset[str]] = {
    "automation.create": frozenset({"description"}),
    "automation.update": frozenset({"patch"}),
    "dashboard.figure.add": frozenset({"dataview_id", "figure"}),
    # ``style_id`` / ``mode`` alone restyle the board; ``patch`` is needed only without them.
    "dashboard.update": frozenset({"patch"}),
    "view.export.update": frozenset({"patches"}),
}

#: Fields the SDK method defaults but the handler refuses to run without: shown as required.
_REQUIRED_BY_HANDLER: dict[str, frozenset[str]] = {
    "ai.suggestion.list": frozenset({"suggestion_type", "params"}),
    "batch.bulk-delete": frozenset({"ids"}),
    "dataset.bulk-delete": frozenset({"dataset_ids"}),
    "folder.bulk-delete": frozenset({"folder_ids"}),
    "project.user.add": frozenset({"role"}),
    "view.conditional-format.delete-all": frozenset({"rule_id"}),
    "view.task.update": frozenset({"task_spec"}),
}

# A small number of S7 SDK methods intentionally expose a ``**kwargs``
# extension point.  The CLI still keeps their input boundary closed: these
# are the reviewed filter/profile fields that the corresponding public API
# accepts.  Keeping the declarations here makes schema generation, strict
# admission, and handler binding agree instead of treating every arbitrary
# keyword as valid.
_S7_ADDITIONAL_INPUT_FIELDS: dict[str, tuple[FieldSpec, ...]] = {
    # The page the edit is made on, by id or title; the handler sends it as
    # ``body.params.active_page_id``. Without it an edit sees page 1 only.
    "dashboard.chat.edit": (
        FieldSpec("page", required=False, annotation=str | None, default=None),
    ),
    # The parent as ``folder list`` shows it; the handler turns it into the label id.
    "folder.create": (
        FieldSpec("parent_resource_id", required=False, annotation=int | str | None, default=None),
    ),
    # Choices over the delete plan (``workflow delete``); ``trash`` names the plan keys exactly.
    "workflow.delete": (
        FieldSpec("keep_inputs", required=False, annotation=bool | None, default=None),
        FieldSpec("trash_inputs", required=False, annotation=bool | None, default=None),
        FieldSpec("keep_steps", required=False, annotation=bool | None, default=None),
    ),
    # Instead of ``patch``: the handler reads the automation and writes the changed dataset
    # list back as a ``details`` patch (``automation update`` docstring).
    "automation.update": (
        FieldSpec("add_datasets", required=False, annotation=list[int] | None, default=None),
        FieldSpec("remove_datasets", required=False, annotation=list[int] | None, default=None),
        # Instead of ``patch``: the schedule fields to change (``automation_schedule``).
        FieldSpec("schedule", required=False, annotation=dict[str, Any] | None, default=None),
    ),
    # Instead of ``patches``: the fields to change on the stored export (``export_update``).
    "view.export.update": (
        FieldSpec("save_as_mode", required=False, annotation=str | None, default=None),
        FieldSpec(
            "target_properties", required=False, annotation=dict[str, Any] | None, default=None
        ),
        FieldSpec(
            "additional_properties", required=False, annotation=dict[str, Any] | None, default=None
        ),
        FieldSpec("condition", required=False, annotation=dict[str, Any] | None, default=None),
        FieldSpec("trigger_type", required=False, annotation=str | None, default=None),
        FieldSpec("handler_type", required=False, annotation=str | None, default=None),
        FieldSpec("end_of_pipeline", required=False, annotation=bool | None, default=None),
        FieldSpec("sequence", required=False, annotation=int | None, default=None),
        FieldSpec("run_immediately", required=False, annotation=bool | None, default=None),
        FieldSpec("schedule", required=False, annotation=dict[str, Any] | None, default=None),
        FieldSpec("send_window", required=False, annotation=dict[str, Any] | None, default=None),
    ),
    # The share password is read from this file by the handler (the SDK's own ``password``
    # is never an input: a password on the command line lands in shell history).
    # The board's look, set on its canvas after the create / patch (``board_style_write``).
    "dashboard.create-blank": (
        FieldSpec("style_id", required=False, annotation=str | None, default=None),
        FieldSpec("mode", required=False, annotation=str | None, default=None),
    ),
    "dashboard.update": (
        FieldSpec("style_id", required=False, annotation=str | None, default=None),
        FieldSpec("mode", required=False, annotation=str | None, default=None),
    ),
    "dashboard.share": (
        FieldSpec("password_file", required=False, annotation=str | None, default=None),
    ),
    # ``file upload`` handler reads both and strips them before the SDK call:
    # ``mode`` picks replace|add for an existing dataset, ``sheets`` the workbook sheets.
    "file.upload": (
        FieldSpec("mode", required=False, annotation=str | None, default=None),
        FieldSpec("sheets", required=False, annotation=list[str] | None, default=None),
    ),
    # Published-dashboard jobs are readable only through the URL-scoped job
    # route; ``job wait`` polls it when the dashboard URL slug is given.
    "job.wait": (FieldSpec("dashboard_url", required=False, annotation=str | None, default=None),),
    # The GET data route has no server-side page size; the CLI trims the row
    # list so a read-back costs a screen of tokens, not the whole view.
    "view.data.get": (
        FieldSpec("limit", required=False, annotation=int, default=50),
        FieldSpec("offset", required=False, annotation=int, default=0),
        FieldSpec("columns", required=False, annotation=list[str] | None, default=None),
        FieldSpec("with_row_ids", required=False, annotation=bool, default=False),
    ),
    # The dataview GET takes a server-side projection: "__min", "__standard",
    # "__full" or a comma-separated field list.
    "view.get": (FieldSpec("fields", required=False, annotation=str | None, default=None),),
    # ``order_by`` (result labels, ``"Total desc"``) and ``top`` rank the groups on the
    # backend; ``text_date_format`` settles a day/month-ambiguous TEXT date column.
    "view.data.aggregate": (
        FieldSpec("order_by", required=False, annotation=list[Any] | None, default=None),
        FieldSpec("top", required=False, annotation=int | None, default=None),
        FieldSpec("text_date_format", required=False, annotation=str | None, default=None),
    ),
    # ``key_columns`` is turned into ``ignore_columns`` (every other column) by the handler.
    "view.transform.discard-duplicates": (
        FieldSpec("key_columns", required=False, annotation=list[str] | None, default=None),
    ),
    # ``range`` adds the exact earliest and latest value of the explored column.
    "view.data.explore": (
        FieldSpec("text_date_format", required=False, annotation=str | None, default=None),
        FieldSpec("range", required=False, annotation=bool, default=False),
    ),
    "view.data.query": (
        FieldSpec("text_date_format", required=False, annotation=str | None, default=None),
        FieldSpec("with_row_ids", required=False, annotation=bool, default=False),
    ),
    # ``names`` returns up to 500 bare ``{id, name}`` rows in one call; ``full`` returns the raw
    # ``{id, name}`` list instead of the summaries; ``name`` keeps
    # only datasets whose name contains it (case-insensitive) and drops the column lists.
    "dataset.list": (
        FieldSpec("full", required=False, annotation=bool, default=False),
        FieldSpec("name", required=False, annotation=str | None, default=None),
        FieldSpec("names", required=False, annotation=bool, default=False),
    ),
    # ``view list`` records are trimmed to the brief shape; ``full`` keeps
    # them. ``dataset_offset`` resumes the no-DATASET_ID, every-dataset-in-
    # the-project walk (item G) at a later dataset index.
    "view.list": (
        FieldSpec("full", required=False, annotation=bool, default=False),
        FieldSpec("dataset_offset", required=False, annotation=int, default=0),
        FieldSpec("all_columns", required=False, annotation=bool, default=False),
    ),
    "activity.list": (
        FieldSpec("project_id", required=False, annotation=int | None, default=None),
        FieldSpec("workspace_id", required=False, annotation=int | None, default=None),
        FieldSpec("categories", required=False, annotation=list[Any] | None, default=None),
        FieldSpec("activities", required=False, annotation=list[Any] | None, default=None),
        FieldSpec("resource_id", required=False, annotation=Any, default=None),
        FieldSpec("result", required=False, annotation=str | None, default=None),
        FieldSpec("start_time", required=False, annotation=str | None, default=None),
        FieldSpec("end_time", required=False, annotation=str | None, default=None),
        FieldSpec("origin", required=False, annotation=str | None, default=None),
        FieldSpec("user_ids", required=False, annotation=list[Any] | None, default=None),
        FieldSpec("parent_id", required=False, annotation=int | None, default=None),
        FieldSpec("search_text", required=False, annotation=str | None, default=None),
    ),
    "activity.export": (
        FieldSpec("workspace_id", required=False, annotation=int | None, default=None),
        FieldSpec("start_time", required=False, annotation=str | None, default=None),
        FieldSpec("end_time", required=False, annotation=str | None, default=None),
        FieldSpec("categories", required=False, annotation=list[Any] | None, default=None),
        FieldSpec("activities", required=False, annotation=list[Any] | None, default=None),
        FieldSpec("user_ids", required=False, annotation=list[Any] | None, default=None),
    ),
    # The typed rename: the handler builds the one ``replace`` on ``name``; the
    # SDK's free-form ``patch_data`` is handler-owned and never offered.
    "view.update": (FieldSpec("name", required=True, annotation=str),),
    # The endpoint's own params: ``page`` is {"id"} or {"new_title"}; the handler maps
    # it onto the SDK's page_id / page_new_title.
    # Or ``intent`` (and optional ``kind``) in place of ``figure``: the handler sends
    # it through the figure-intent route, where the server picks the chart.
    "dashboard.figure.add": (
        FieldSpec("dataview_id", required=False, annotation=int | None, default=None),
        FieldSpec("figure", required=False, annotation=dict[str, Any] | None, default=None),
        FieldSpec("intent", required=False, annotation=str | None, default=None),
        FieldSpec("kind", required=False, annotation=str | None, default=None),
        FieldSpec("banded", required=False, annotation=dict[str, Any] | None, default=None),
        FieldSpec("page", required=False, annotation=dict[str, Any] | None, default=None),
    ),
    # The edits to the saved cards, in order; the handler applies them and writes the panel.
    "view.explore-panel.edit": (
        FieldSpec("edits", required=True, annotation=list[dict[str, Any]]),
    ),
    # The card to add and where it goes: an existing board or a new blank one.
    "view.explore-panel.add-to-dashboard": (
        FieldSpec("card", required=True, annotation=str),
        FieldSpec("dashboard_id", required=False, annotation=int | None, default=None),
        FieldSpec("new_dashboard_title", required=False, annotation=str | None, default=None),
        FieldSpec("page", required=False, annotation=dict[str, Any] | None, default=None),
    ),
    # The card to draw and where the SVG goes; the style is the engine's saved style, or none.
    "view.explore-panel.export-image": (
        FieldSpec("card", required=True, annotation=str),
        FieldSpec("output_path", required=False, annotation=str | None, default=None),
        FieldSpec("style_id", required=False, annotation=str | None, default=None),
    ),
    "user.preference.update": (
        # PreferencesPatchRequest: replace ops on dotted paths rooted at
        # GLOBAL or WORKSPACE_PREFERENCES.
        FieldSpec("patch", required=False, annotation=list[Any] | None, default=None),
    ),
    # ``target`` picks which of the two backing SDK methods the handler calls
    # (powerbi_preflight/tableau_preflight, export_powerbi/export_tableau); it
    # is CLI-side dispatch, never forwarded into either SDK call, so neither
    # signature can introspect it.
    "dashboard.bi-preflight": (
        FieldSpec("target", required=True, annotation=Literal["powerbi", "tableau"]),
    ),
    "dashboard.bi-export": (
        FieldSpec("target", required=True, annotation=Literal["powerbi", "tableau"]),
    ),
    # A database export drops and recreates its destination table, now and on
    # every pipeline run; ``replace_table`` is the CLI-side acknowledgement
    # (never forwarded to the SDK call, so its signature cannot introspect it).
    **{
        f"view.export.{route}": (
            FieldSpec("replace_table", required=False, annotation=bool, default=False),
        )
        for route in ("postgres", "mysql", "mssql", "redshift", "bigquery", "publish-db")
    },
    # An append that leaves destination columns unfilled needs them named in
    # ``blank_columns`` (CLI-side acknowledgement, never forwarded to the SDK).
    "batch.create": (
        FieldSpec("blank_columns", required=False, annotation=list[str] | None, default=None),
    ),
    # A dataset send also takes ``add_columns``: the CLI-side yes to a send that brings
    # columns its existing target lacks, which the backend adds (never forwarded to the SDK).
    "view.export.dataset": (
        FieldSpec("blank_columns", required=False, annotation=list[str] | None, default=None),
        FieldSpec("add_columns", required=False, annotation=bool, default=False),
    ),
    # user.update previously pinned name/email here as a guess, from when
    # UserProfileAPI.update took **fields and so had nothing introspectable.
    # The SDK method is now typed (first_name, last_name -- the backend's
    # real SelfPatchData path values), so its own signature is the source of
    # truth and this override is gone rather than fixed to match: keeping a
    # hardcoded shadow of a typed signature is exactly how it drifted wrong
    # the first time.
}
CONTRACT_BOUND_COMMANDS = frozenset(
    S2_COMMANDS | S3_COMMANDS | S4_COMMANDS | S6_COMMANDS | S7_COMMANDS
)

# The four reviewed adapter shapes remain separately named for compatibility
# with existing pilot tests and release notes.
PILOT_COMMANDS = frozenset(_PILOT_ADAPTER_INPUTS)
LOCAL_COMMANDS = _LOCAL_COMMANDS


@cache
def resolve_command_contract(command_id: str) -> ResolvedCommandContract | None:
    """Resolve and cache an immutable contract for a manifest command."""
    record = command_by_id(command_id)
    if record is None:
        return None
    symbol = str(record["sdk_symbol"]) if record.get("sdk_symbol") else None
    spec: ArgSpec | None = arg_spec(symbol) if symbol else None
    positions = tuple(resolve_positionals(command_id))
    is_local = command_id in _LOCAL_COMMANDS
    excluded = (
        frozenset()
        if is_local
        else excluded_input_fields(command_id) | handler_owned_fields(command_id)
    )
    special_fields = _special_export_fields(command_id, spec)
    if command_id == "batch.create-spec":
        special_fields = _release_batch_spec_fields()
    elif command_id == "view.data.compare":
        special_fields = _VIEW_DATA_COMPARE_FIELDS
    elif command_id == "view.data.profile":
        special_fields = _VIEW_DATA_PROFILE_FIELDS
    elif command_id == "view.variants.create":
        special_fields = _VIEW_VARIANTS_CREATE_FIELDS
    elif command_id == "view.transform.update-column":
        special_fields = _VIEW_UPDATE_COLUMN_FIELDS
    elif command_id == "view.transform.first-name":
        special_fields = _VIEW_FIRST_NAME_FIELDS
    elif command_id == "view.transform.batch":
        special_fields = _VIEW_TRANSFORM_BATCH_FIELDS
    elif command_id == "dashboard.filter.add":
        special_fields = _DASHBOARD_FILTER_ADD_FIELDS
    elif command_id == "dashboard.filter.remove":
        special_fields = _DASHBOARD_FILTER_REMOVE_FIELDS
    elif command_id in ("view.conditional-format.create", "view.conditional-format.replace"):
        special_fields = _VIEW_CF_CREATE_FIELDS
    elif command_id == "dashboard.filter.list":
        special_fields = ()
    local_fields = _LOCAL_CONTRACT_FIELDS.get(command_id, ()) if is_local else None
    fields = tuple(
        field
        for field in (
            local_fields
            if local_fields is not None
            else (
                special_fields
                if special_fields is not None
                else (spec.fields if spec is not None else ())
            )
        )
        if field.name not in excluded
    )
    # Transform handlers accept the exact parent dataset as resource context.
    # Invocation.prepare_input removes this field only while validating the
    # SDK-shaped document, then restores it for the handler/service boundary;
    # expose it in discovery so agents can provide the same safe binding they
    # can already use at runtime.
    if accepts_resource_dataset(command_id) and "dataset_id" not in {
        field.name for field in fields
    }:
        fields += (FieldSpec("dataset_id", required=False, annotation=int | None, default=None),)
    if accepts_task_count_precondition(command_id) and TASK_COUNT_FIELD not in {
        field.name for field in fields
    }:
        fields += (
            FieldSpec(TASK_COUNT_FIELD, required=False, annotation=int | None, default=None),
        )
    additional_fields = _S7_ADDITIONAL_INPUT_FIELDS.get(command_id, ())
    declared_names = {field.name for field in fields}
    fields += tuple(field for field in additional_fields if field.name not in declared_names)
    optional = _OPTIONAL_IN_HANDLER.get(command_id, frozenset())
    needed = _REQUIRED_BY_HANDLER.get(command_id, frozenset())
    if optional or needed:
        fields = tuple(
            (
                replace(field, required=field.name in needed)
                if field.name in optional | needed
                else field
            )
            for field in fields
        )
    bindings = MappingProxyType({field.name: field.name for field in fields})
    # Positionals fill SDK parameters only when they are not dual-sourced.  A
    # fallback positional stays an input binding and is overlaid by ``bind``
    # when its caller supplies the explicit positional value.
    context_values = {item.name: item.fills_sdk_param or item.name for item in positions}
    # Transform target parents are resource identity, not View method
    # arguments. Invocation admits this field around normal SDK validation so
    # the service can resolve the exact parent; declaring it as context keeps
    # the subsequent shared bind idempotent after that protected preflight.
    if accepts_resource_dataset(command_id):
        context_values["dataset_id"] = "dataset_id"
    if accepts_task_count_precondition(command_id):
        context_values[TASK_COUNT_FIELD] = TASK_COUNT_FIELD
    context = MappingProxyType(context_values)
    extensibility = (
        "closed"
        if is_local or command_id in CONTRACT_BOUND_COMMANDS or special_fields is not None
        else (
            "closed"
            if is_closed_zero_input(command_id)
            else "open" if spec is None or spec.accepts_extra else "closed"
        )
    )
    schema = (
        None if extensibility == "open" else _input_schema(command_id, record, fields, positions)
    )
    return ResolvedCommandContract(
        command_id=command_id,
        sdk_symbol=symbol,
        fields=fields,
        positionals=positions,
        input_bindings=bindings,
        adapter_inputs=_PILOT_ADAPTER_INPUTS.get(command_id, frozenset()),
        context_bindings=context,
        input_schema=schema,
        extensibility=extensibility,
        mutation_class=record.get("mutation_class"),
        confirmation=record.get("confirmation"),
        wait_policy=record.get("wait_policy"),
        result_model=record.get("result_model"),
        capability_identity=tuple(str(item) for item in record.get("operation_ids", ())),
    )


def bind_command_inputs(
    contract_command_id: str,
    document: Mapping[str, Any] | None = None,
    **context: Any,
) -> dict[str, Any]:
    """Resolve a command contract and bind its supplied values."""
    contract = resolve_command_contract(contract_command_id)
    if contract is None:
        raise ContractBindingError(f"No command contract exists for '{contract_command_id}'.")
    return contract.bind(document, **context)


# Short aliases make the pilot's call sites read naturally while retaining one
# canonical public resolver name for schema/tests.
resolved_command_contract = resolve_command_contract
bind_inputs = bind_command_inputs
