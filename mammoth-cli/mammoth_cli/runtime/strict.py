"""Strict argument and input validation shared by every command.

The generic Typer leaf accepts unknown options and surplus positionals so that
handlers can read their own positionals from ``ctx.args``. That permissiveness
must not reach the user: a misspelled option, a surplus positional token, or an
unknown or mistyped request-document key has to fail loudly instead of being
silently ignored or mis-executed.

This module centralizes three checks, all driven by the command's reviewed
backing SDK signature (see :mod:`mammoth_cli.services.argspec`) and its
derived positional shape (see :mod:`mammoth_cli.services.positionals`):

* :func:`validate_extra_args` rejects any trailing token that looks like an
  option — the generic leaf never declares command-specific options, so any
  ``-``/``--`` token in ``ctx.args`` is by definition unrecognized — and
  rejects any positional token beyond the command's accepted positional count,
  so a surplus argument (for example a stray second id) is refused instead of
  being silently dropped on the floor.
* :func:`validate_input_fields` rejects any ``--input`` document key the
  backing method cannot accept, then coerces each recognized key's value to
  its annotated scalar type (``bool``/``int``/``float``) in place, so a
  mistyped field fails cleanly instead of reaching the SDK as a raw string or
  being blanket-``bool()``-ed into the wrong truth value.

Commands with no resolvable signature remain extensible by default.  The one
intentional exception is the local ``config.get`` command: it is a reviewed
closed, zero-input contract (its key is a positional), so an ``--input``
document must be rejected explicitly.  This keeps that M2 contract honest
without taking away the compatibility escape hatch used by genuinely bespoke
or not-yet-backed commands.
"""

from __future__ import annotations

import difflib
import math
import re
from collections.abc import Iterable, Mapping
from typing import Any

from mammoth_cli.errors.envelope import EXIT_USAGE, CliError
from mammoth_cli.runtime.compact import FULL_FLAG, FULL_FLAG_COMMANDS
from mammoth_cli.runtime.no_wait import NO_WAIT_COMMANDS, NO_WAIT_FLAG
from mammoth_cli.runtime.reveal import REVEAL_COMMANDS, REVEAL_FLAG
from mammoth_cli.services.argspec import FieldSpec
from mammoth_cli.services.board_values import ALL_ROWS_FLAG
from mammoth_cli.services.command_contract import (
    resolve_command_contract,
    thaw_contract_metadata,
)
from mammoth_cli.services.field_enums import field_enum, match_choice
from mammoth_cli.services.input_fields import is_closed_zero_input
from mammoth_cli.services.positionals import resolve_positionals
from mammoth_cli.services.type_system import TypeValidationError, is_opaque_mapping, validate_value

_OPTION_PREFIX = "-"
#: A negative number (``-5``, ``-0.25``, ``-1e3``) is a value, not an option.
NEGATIVE_NUMBER = re.compile(r"^-(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$")

#: Flags a few commands take in place of the ``--input`` field of the same name.
COMMAND_FLAGS: dict[str, frozenset[str]] = {
    "schema.get": frozenset({"--full"}),
    # Keep going after a failed line instead of stopping at the first.
    "run": frozenset({"--continue"}),
    # The compacted dashboard writes: --full returns the whole response.
    **{command_id: frozenset({FULL_FLAG}) for command_id in FULL_FLAG_COMMANDS},
    "schema.find": frozenset({"--unsupported", FULL_FLAG}),
    # The new name may be given as --name VALUE: Click binds VALUE to the second positional and
    # leaves the flag here (mammothsdk#322).
    "dataset.rename": frozenset({"--name"}),
    # A non-secret variable: `app env list` shows its value.
    "app.env.set": frozenset({"--plain"}),
    # Every row of each tile, not the first ten (A1283).
    "dashboard.get": frozenset({ALL_ROWS_FLAG}),
    # A once-shown credential is masked unless --reveal asks for it.
    **{command_id: frozenset({REVEAL_FLAG}) for command_id in REVEAL_COMMANDS},
    # Start the run and return at once instead of waiting for it to end.
    **{command_id: frozenset({NO_WAIT_FLAG}) for command_id in NO_WAIT_COMMANDS},
}

#: Commands whose trailing tokens are another command line, checked when that command runs.
PASSTHROUGH_COMMANDS = frozenset({"bench"})

CODE_UNKNOWN_OPTION = "unknown_option"
CODE_UNEXPECTED_ARGUMENT = "unexpected_argument"
SCHEMA_GET = "schema.get"
CODE_UNKNOWN_INPUT_FIELD = "unknown_input_field"
CODE_INVALID_INPUT_FIELD_TYPE = "invalid_input_field_type"

#: Names an agent reaches for that are not a command's own field: ``{command id: {alias: field}}``.
#: Applied before the unknown-field check, so every caller of :func:`validate_input_fields`
#: (a command's ``--input``, a ``view transform batch`` step) accepts them.
INPUT_ALIASES: dict[str, dict[str, str]] = {
    "view.transform.sort": {"sort_by": "order_by"},
    "view.transform.limit-rows": {"limit": "n"},
    "view.data.query": {"filter": "condition"},
    "view.export.download": {"format": "file_type"},
    "view.data.explore": {"top": "limit"},
}
_SORT_COMMAND = "view.transform.sort"
_SORT_DIRECTIONS = frozenset({"asc", "desc"})

# Case-insensitive string tokens accepted for a boolean ``--input`` field.
# Deliberately explicit: a boolean field must never be coerced with a blanket
# ``bool(str)``, which treats any non-empty string (including ``"false"``) as
# true.
_TRUE_STRINGS = frozenset({"true", "1", "yes", "y", "on"})
_FALSE_STRINGS = frozenset({"false", "0", "no", "n", "off"})


def _unknown_option_hint(command_id: str, token: str) -> tuple[str, dict[str, Any]]:
    """Name the accepted form when an unknown ``--option`` matches a real field.

    Generic leaves take no per-field options, so ``--name`` on ``project
    create`` is a guess at the positional ``name`` and ``--dataset-id`` on a
    view command is a guess at the ``dataset_id`` input field. Saying which
    lets a caller fix the call without a schema round-trip.
    """
    guessed = token.lstrip(_OPTION_PREFIX).split("=", 1)[0].replace("-", "_")
    command = command_id.replace(".", " ")
    if guessed:
        for position, spec in enumerate(resolve_positionals(command_id)):
            if spec.name == guessed:
                return (
                    f"'{guessed}' is positional argument {position + 1} of '{command}', "
                    f"not an option: mammoth {command} {guessed.upper()}.",
                    {"positional": guessed},
                )
        contract = resolve_command_contract(command_id)
        if contract is not None and any(
            field.name == guessed for field in contract.accepted_fields
        ):
            return (
                f"'{guessed}' is an --input field of '{command}', not an option: "
                f"pass --input '{{\"{guessed}\": VALUE}}' after the positional arguments.",
                {"input_field": guessed},
            )
    from mammoth_cli.app.usage import _global_option_flags
    from mammoth_cli.services.suggest import option_suggestion

    known = sorted(_global_option_flags()[0] | COMMAND_FLAGS.get(command_id, frozenset()))
    suggestion = option_suggestion(token, known)
    if suggestion is not None:
        return suggestion["hint"], {"did_you_mean": suggestion["flag"]}
    return f"Run 'mammoth {command} --help' to list its options and input fields.", {}


def validate_extra_args(command_id: str, extra_args: Iterable[str]) -> None:
    """Reject unrecognized options and surplus positional tokens.

    Args:
        command_id: The manifest command id being invoked.
        extra_args: The trailing tokens Typer collected for the command.

    Raises:
        CliError: ``unknown_option`` with :data:`EXIT_USAGE` when a token begins
            with ``-`` (and is not the bare ``-`` stdin sentinel), since the
            generic leaf declares no command-specific options for it to match.
            ``unexpected_argument`` with :data:`EXIT_USAGE` when there are more
            positional tokens than the command's derived positional count (see
            :func:`mammoth_cli.services.positionals.resolve_positionals`), so a
            surplus id is refused instead of silently ignored.
    """
    if command_id in PASSTHROUGH_COMMANDS:
        return
    flags = COMMAND_FLAGS.get(command_id, frozenset())
    tokens = [token for token in extra_args if token not in flags]
    for token in tokens:
        if (
            token.startswith(_OPTION_PREFIX)
            and token != _OPTION_PREFIX
            and not NEGATIVE_NUMBER.match(token)
        ):
            hint, hint_details = _unknown_option_hint(command_id, token)
            raise CliError(
                code=CODE_UNKNOWN_OPTION,
                message=f"Unknown option '{token}' for '{command_id.replace('.', ' ')}'.",
                exit_status=EXIT_USAGE,
                hint=hint,
                details={"option": token, **hint_details},
            )

    max_positionals = len(resolve_positionals(command_id))
    # 'schema get' takes ids separated by spaces as well as by ',' or ';' (an agent that
    # was told the comma form still writes the space form), or a command as typed.
    if len(tokens) > max_positionals and command_id != SCHEMA_GET:
        surplus = tokens[max_positionals:]
        raise CliError(
            code=CODE_UNEXPECTED_ARGUMENT,
            message=(
                f"'{command_id.replace('.', ' ')}' accepts at most {max_positionals} "
                f"positional argument(s); got {len(tokens)} (surplus: "
                f"{', '.join(surplus)})."
            ),
            exit_status=EXIT_USAGE,
            hint=_surplus_hint(command_id),
            details={"surplus": surplus, "max_positionals": max_positionals},
        )


def _surplus_hint(command_id: str) -> str:
    """Name the input field that takes several values when the last positional has one."""
    positionals = resolve_positionals(command_id)
    field = positionals[-1].falls_back_to_field if positionals else None
    if field and field.endswith("s"):
        return (
            f"This command takes one positional; pass several values with "
            f"--input '{{\"{field}\": [...]}}'. Check 'mammoth schema get {command_id}'."
        )
    return "Check the command schema with 'mammoth schema get'."


def _expected_phrase(expected: str) -> str:
    """Return ``expected`` with the article it needs ("an integer", "one of [...]")."""
    if expected.startswith(("a ", "an ", "one of ", "null")):
        return expected
    return f"{'an' if expected[:1].lower() in 'aeiou' else 'a'} {expected}"


def _invalid_field_type_error(
    command_id: str,
    field: str,
    value: Any,
    expected: str,
    *,
    accepted: list[Any] | None = None,
    did_you_mean: str | None = None,
) -> CliError:
    command = command_id.replace(".", " ")
    if accepted:
        shown = ", ".join(str(item) for item in accepted)
        suggestion = f" Did you mean {did_you_mean!r}?" if did_you_mean else ""
        return CliError(
            code=CODE_INVALID_INPUT_FIELD_TYPE,
            message=(
                f"Input field '{field}' for '{command}' must be one of: {shown}; "
                f"got {value!r}.{suggestion}"
            ),
            exit_status=EXIT_USAGE,
            hint=(
                f"Use one of: {shown}. Case does not matter. "
                f"'mammoth schema get {command_id}' lists every field."
            ),
            details={
                "field": field,
                "expected_type": expected,
                "accepted": list(accepted),
                "did_you_mean": did_you_mean,
            },
            recovery_commands=[_schema_command(command_id)],
        )
    if expected == "a required field":
        message = f"Input field '{field}' for '{command}' is required."
        hint = f"Add '{field}'; 'mammoth schema get {command_id}' lists every field."
    elif expected == "a declared field":
        message = f"Input field '{field}' is not a field of '{command}'."
        hint = f"Remove '{field}'; 'mammoth schema get {command_id}' lists every field."
    else:
        message = f"Input field '{field}' for '{command}' must be {_expected_phrase(expected)}."
        hint = f"Check '{field}' against 'mammoth schema get {command_id}'."
    return CliError(
        code=CODE_INVALID_INPUT_FIELD_TYPE,
        message=message,
        exit_status=EXIT_USAGE,
        hint=hint,
        details={"field": field, "expected_type": expected},
        recovery_commands=[_schema_command(command_id)],
    )


def _coerce_bool(value: Any, *, command_id: str, field: str) -> bool:
    """Coerce a ``--input`` value to bool, never via a blanket ``bool(str)``."""
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        lowered = value.strip().lower()
        if lowered in _TRUE_STRINGS:
            return True
        if lowered in _FALSE_STRINGS:
            return False
    raise _invalid_field_type_error(command_id, field, value, "boolean")


def _coerce_int(value: Any, *, command_id: str, field: str) -> int:
    if isinstance(value, bool):
        raise _invalid_field_type_error(command_id, field, value, "integer")
    if isinstance(value, int):
        return value
    if isinstance(value, float) and value.is_integer():
        return int(value)
    if isinstance(value, str):
        try:
            return int(value.strip())
        except ValueError:
            raise _invalid_field_type_error(command_id, field, value, "integer") from None
    raise _invalid_field_type_error(command_id, field, value, "integer")


def _coerce_float(value: Any, *, command_id: str, field: str) -> float:
    if isinstance(value, bool):
        raise _invalid_field_type_error(command_id, field, value, "number")
    if isinstance(value, (int, float)):
        result = float(value)
        if math.isfinite(result):
            return result
        raise _invalid_field_type_error(command_id, field, value, "number")
    if isinstance(value, str):
        try:
            result = float(value.strip())
            if math.isfinite(result):
                return result
        except ValueError:
            pass
    raise _invalid_field_type_error(command_id, field, value, "number")


def _relax_numeric_oneof(schema: Any) -> Any:
    """Turn ``oneOf: [number, integer, ...]`` into ``anyOf`` throughout ``schema``.

    The backend's generated schemas declare numeric fields (``threshold`` on a
    data check, for one) as ``oneOf`` over ``number`` and ``integer``. An
    integral value satisfies both branches, so strict ``oneOf`` rejects
    exactly the values the backend accepts (``5`` fails, ``0.5`` passes).
    The intent is clearly "any of these"; validate it that way.
    """
    if isinstance(schema, list):
        return [_relax_numeric_oneof(item) for item in schema]
    if not isinstance(schema, dict):
        return schema
    relaxed: dict[str, Any] = {}
    for key, value in schema.items():
        if key == "oneOf" and isinstance(value, list):
            types = {b.get("type") for b in value if isinstance(b, dict)}
            if {"number", "integer"} <= types:
                relaxed["anyOf"] = _relax_numeric_oneof(value)
                continue
        relaxed[key] = _relax_numeric_oneof(value)
    return relaxed


def _coerce_document_fields(
    command_id: str,
    document: dict[str, Any],
    fields_by_name: dict[str, FieldSpec],
    input_schema: Mapping[str, Any] | None,
) -> None:
    """Recursively validate/coerce recognized fields in place."""
    for key in document:
        field = fields_by_name.get(key)
        if field is None:
            continue
        if (
            key == "body"
            and is_opaque_mapping(field.annotation)
            and input_schema is not None
            and (body_schema := input_schema.get("properties", {}).get("body")) is not None
        ):
            from jsonschema import ValidationError, validate  # type: ignore[import-untyped]

            try:
                validate(document[key], _relax_numeric_oneof(thaw_contract_metadata(body_schema)))
            except ValidationError as error:
                path = ".".join(str(part) for part in error.absolute_path)
                field_path = f"body.{path}" if path else "body"
                raise _invalid_field_type_error(
                    command_id,
                    field_path,
                    error.instance,
                    "a value matching the declared schema",
                ) from None
            continue
        registered = field_enum(command_id, key)
        if registered is not None and document[key] is not None:
            canonical, suggestion = match_choice(document[key], registered)
            if canonical is None:
                raise _invalid_field_type_error(
                    command_id,
                    key,
                    document[key],
                    f"one of {list(registered)!r}",
                    accepted=list(registered),
                    did_you_mean=suggestion,
                )
            document[key] = canonical
        try:
            document[key] = validate_value(document[key], field.annotation, key)
        except TypeValidationError as error:
            raise _invalid_field_type_error(
                command_id,
                error.path,
                error.value,
                error.expected,
                accepted=error.accepted,
                did_you_mean=error.did_you_mean,
            ) from None


#: Commands whose request nests the payload: name the nesting on a wrong key.
_UNKNOWN_FIELD_HINTS: dict[str, str] = {
    "dashboard.canvas.save": (
        "Accepted field: body. Wrap the canvas: "
        '{"body": {"params": {"canvas": CANVAS}}}, where CANVAS is data.canvas '
        "from 'mammoth dashboard canvas get DASHBOARD_ID', edited. An --input file "
        "takes the same wrapped document."
    ),
}


#: A field an agent passes to a command that does not take it, but another command does:
#: ``{command id: {field: hint naming that command}}``.
_FIELD_ELSEWHERE: dict[str, dict[str, str]] = {
    "view.data.get": {
        "condition": (
            "view data get reads rows unfiltered. To read the rows matching a condition, run "
            "mammoth view data query VIEW_ID --input "
            '\'{"condition": CONDITION, "limit": N}\'.'
        ),
    },
    "dataset.list": {
        "folder_ids": (
            "dataset list has no folder filter. To list one folder's datasets, run "
            "mammoth browse resources --input "
            '\'{"parent_type": "folder", "parent_id": FOLDER_ID, "resource_type": "dataset"}\'.'
        ),
    },
}


def _schema_command(command_id: str) -> str:
    """The command that lists every field of ``command_id``."""
    return f"mammoth schema get {command_id}"


def _nearest_fields(unknown: list[str], accepted: list[str]) -> dict[str, str]:
    """For each unknown key, the closest accepted field; a key with none close is left out."""
    nearest = {key: difflib.get_close_matches(key, accepted, n=1) for key in unknown}
    return {key: close[0] for key, close in nearest.items() if close}


def _unknown_field_hint(command_id: str, document: dict[str, Any], accepted: list[str]) -> str:
    """Name the fix for an unknown ``--input`` key, with the caller's own value."""
    if command_id in _UNKNOWN_FIELD_HINTS:
        return _UNKNOWN_FIELD_HINTS[command_id]
    elsewhere = _FIELD_ELSEWHERE.get(command_id, {})
    for key in sorted(document):
        if key in elsewhere and key not in accepted:
            return elsewhere[key]
    if "project_id" in document and "project_id" not in accepted:
        return (
            "project_id is not an --input field; put --project "
            f"{document['project_id']} after the command: "
            f"mammoth {command_id.replace('.', ' ')} ... --project {document['project_id']} "
            "(or omit it to use the active project)."
        )
    return f"Accepted fields: {', '.join(accepted) or '(none)'}."


def _sort_entry(entry: Any) -> Any:
    """``"col"``, ``"col desc"`` or ``{"column", "order"}`` as ``[col, DIR]``; else unchanged."""
    if isinstance(entry, dict) and isinstance(entry.get("column"), str):
        direction = str(entry.get("order") or entry.get("direction") or "asc").upper()
        return [entry["column"], direction]
    if not isinstance(entry, str):
        return entry
    words = entry.split()
    if len(words) > 1 and words[-1].lower() in _SORT_DIRECTIONS:
        return [" ".join(words[:-1]), words[-1].upper()]
    return [" ".join(words), "ASC"]


#: ``dashboard v3 generate`` wants ``{"body": {"params": {...}}}``; these are the params an
#: agent writes at the top level instead.
_GENERATE_COMMAND = "dashboard.v3.generate"
_GENERATE_PARAMS = ("intent", "dataview_id", "title", "format")


#: ``dashboard create-blank`` wants ``{"params": {...}}``; the params written at the top level.
_CREATE_BLANK_COMMAND = "dashboard.create-blank"
_CREATE_BLANK_PARAMS = ("dataview_id", "title")


def _nest_generate_params(document: dict[str, Any]) -> None:
    """Move top-level ``intent``/``dataview_id``/``title``/``format`` into ``body.params``."""
    flat = [key for key in _GENERATE_PARAMS if key in document]
    if not flat or "body" in document:
        return
    document["body"] = {"params": {key: document.pop(key) for key in flat}}


def _nest_create_blank_params(document: dict[str, Any]) -> None:
    """Move top-level ``dataview_id``/``title`` into ``params`` (A1201).

    Args:
        document: The ``dashboard create-blank`` input; changed in place. A document that
            already has ``params`` is left alone, so the strict check still names a stray key.
    """
    flat = [key for key in _CREATE_BLANK_PARAMS if key in document]
    if not flat or "params" in document:
        return
    document["params"] = {key: document.pop(key) for key in flat}


def apply_input_aliases(command_id: str, document: dict[str, Any]) -> None:
    """Rename an aliased key to the command's own field, in place; refuse both together.

    ``sort`` also takes its entries as strings (see :func:`_sort_entry`), and one string alone.
    """
    for alias, field in INPUT_ALIASES.get(command_id, {}).items():
        if alias not in document:
            continue
        if field in document:
            raise CliError(
                code=CODE_INVALID_INPUT_FIELD_TYPE,
                message=f"Give '{field}' or its alias '{alias}', not both.",
                exit_status=EXIT_USAGE,
                hint=f"Use '{field}'.",
                details={"field": field, "alias": alias},
            )
        document[field] = document.pop(alias)
    if command_id == _GENERATE_COMMAND:
        _nest_generate_params(document)
    if command_id == _CREATE_BLANK_COMMAND:
        _nest_create_blank_params(document)
    entries = document.get("order_by")
    if command_id == _SORT_COMMAND and isinstance(entries, str):
        entries = [entries]
    if command_id == _SORT_COMMAND and isinstance(entries, list):
        document["order_by"] = [_sort_entry(entry) for entry in entries]


#: Commands with one input field that must be a JSON boolean (no "true" string coercion).
_STRICT_BOOL_FIELDS = {"dashboard.archive": "archived", "support.billing.refund": "full"}


def validate_input_fields(command_id: str, document: dict[str, Any] | None) -> None:
    """Reject unknown ``--input`` keys, then coerce known keys to their type.

    Args:
        command_id: The manifest command id being invoked.
        document: The parsed ``--input`` mapping, or None when none was given.
            Mutated in place: each recognized scalar-typed field's value is
            replaced with its coerced form, so callers that read ``document``
            after this returns (every handler does, via
            :meth:`mammoth_cli.runtime.invocation.Invocation.load_input`) see
            the coerced value.

    Raises:
        CliError: ``unknown_input_field`` with :data:`EXIT_USAGE` when a key is
            not a parameter of the command's backing method.
            ``invalid_input_field_type`` with :data:`EXIT_USAGE` when a
            recognized field's value cannot be coerced to its annotated
            ``bool``/``int``/``float`` type. No-op when the command has no
            resolvable signature (except for an explicitly reviewed closed
            zero-input command) or the method accepts arbitrary keyword
            arguments.
    """
    if document is None:
        return
    apply_input_aliases(command_id, document)
    # ArchiveDashboard's OpenAPI body is a strict boolean set-state field;
    # unlike ordinary CLI convenience scalars, string coercion would change
    # the wire contract (and make ``"false"`` truthy).
    # ``support billing refund``'s ``full`` is the same: a refund is full only on a JSON true.
    strict_bool = _STRICT_BOOL_FIELDS.get(command_id)
    if strict_bool and strict_bool in document:
        if type(document[strict_bool]) is not bool:
            raise _invalid_field_type_error(
                command_id, strict_bool, document[strict_bool], "boolean"
            )
    contract = resolve_command_contract(command_id)
    if contract is None:
        return
    if contract.accepts_extra:
        return
    # Admission is owned by the resolved contract.  Do not reconstruct the
    # accepted set from the raw SDK symbol here: positional/context exclusions
    # and explicitly reviewed adapter inputs are contract decisions.
    fields_by_name = {field.name: field for field in contract.accepted_fields}
    unknown = sorted(key for key in document if key not in fields_by_name)
    if unknown:
        raise CliError(
            code=CODE_UNKNOWN_INPUT_FIELD,
            message=(
                f"Unknown input field(s) for '{command_id.replace('.', ' ')}': "
                f"{', '.join(unknown)}. "
                f"Accepted fields: {', '.join(sorted(fields_by_name)) or '(none)'}."
            ),
            exit_status=EXIT_USAGE,
            hint=_unknown_field_hint(command_id, document, sorted(fields_by_name)),
            details={
                "unknown": unknown,
                "accepted": sorted(fields_by_name),
                "did_you_mean": _nearest_fields(unknown, sorted(fields_by_name)),
            },
            recovery_commands=[_schema_command(command_id)],
        )
    if is_closed_zero_input(command_id) and document == {}:
        raise CliError(
            code=CODE_UNKNOWN_INPUT_FIELD,
            message=(
                f"This command does not declare structured input fields for "
                f"'{command_id.replace('.', ' ')}'."
            ),
            exit_status=EXIT_USAGE,
            hint="Remove --input or check the command schema.",
            details={"unknown": unknown, "accepted": sorted(fields_by_name)},
        )
    _coerce_document_fields(
        command_id,
        document,
        fields_by_name,
        contract.input_schema,
    )
