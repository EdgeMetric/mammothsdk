"""``--dry-run``: resolve a command completely, then stop before its request.

A dry run does everything a real run does up to the network call that the
command exists for — input admission, parent resolution, display-name checks,
condition compilation, argument coercion — and then raises :class:`DryRunStop`
instead of invoking the SDK method. The executor turns that into a success
envelope describing the call that would have been made.

The gate is a small callable installed on the production service by
:func:`mammoth_cli.runtime.session.open_service`. It classifies each SDK call
the handler makes:

- the command's own manifest ``sdk_symbol`` (or, for View-backed commands,
  the View method of that symbol) → stop and report;
- a symbol some ``read`` command is backed by → let it through, so the
  resolution the report depends on really happened;
- anything else → stop and report it as an undeclared write, so a dry run
  can never mutate through a side path.
"""

from __future__ import annotations

import dataclasses
from collections.abc import Callable, Mapping
from enum import Enum
from functools import lru_cache
from typing import Any

from mammoth.api.automations import (
    ERR_AUTOMATION_ID_POSITIVE,
    build_automation_create_body,
    build_automation_patch_ops,
)
from mammoth.api.workflow_triggers import parse_link
from mammoth.condition import CompoundCondition, Condition, NotCondition
from mammoth.exceptions import MammothValidationError

from mammoth_cli.errors.envelope import EXIT_USAGE, CliError
from mammoth_cli.manifest.loader import command_by_id, load_commands, load_operations

Gate = Callable[..., None]

NOTE_OWN = "No request was sent for this operation; the reads needed to resolve it did run."
DATAVIEW_GET = "mammoth.api.dataviews.DataviewsAPI.get"
#: The manifest ``mutation_class`` that marks a command as irreversible: the
#: only class whose commands the manifest describes as permanent (no undo).
IRREVERSIBLE_CLASS = "destructive"

#: What a dry run tells the reader about itself: it is a preview, so nothing ran, and
#: whoever holds it (a person, an approval card) must approve or cancel it first.
HINT_PENDING = (
    "Nothing ran: this is a preview. The user must approve it to run it, or cancel it; "
    "do not report it as done."
)

NOTE_UNDECLARED = (
    "Stopped before an SDK call the command's manifest does not declare; nothing was sent for it."
)


CODE_DRY_RUN_UNSUPPORTED = "dry_run_unsupported"

#: Local commands that change the host's profile, shell or install. They never open a
#: service, so a dry run of one would just be the real run.
NO_DRY_RUN = frozenset(
    {
        "auth.login",
        "auth.logout",
        "auth.switch",
        "completion.install",
        "config.set",
        "context.project.clear",
        "context.project.use",
        "skill.agents-md.install",
        "skill.install",
        "skill.uninstall",
        "skill.update",
        "upgrade",
    }
)


def refuse_unsupported_dry_run(command_id: str) -> None:
    """Raise ``dry_run_unsupported`` for a command that cannot be previewed."""
    if command_id in NO_DRY_RUN:
        raise CliError(
            code=CODE_DRY_RUN_UNSUPPORTED,
            message=f"`{command_id.replace('.', ' ')}` has no --dry-run: it would really run.",
            exit_status=EXIT_USAGE,
            hint="Drop --dry-run to run it, or use `mammoth schema get` to read its contract.",
        )


class DryRunStop(Exception):
    """Raised by the gate at the point a real run would send the request."""

    def __init__(self, record: dict[str, Any]) -> None:
        super().__init__("dry run")
        self.record = record


@lru_cache(maxsize=1)
def _read_symbols() -> frozenset[str]:
    return frozenset(
        str(record["sdk_symbol"])
        for record in load_commands()
        if record.get("mutation_class") == "read" and record.get("sdk_symbol")
    )


@lru_cache(maxsize=1)
def _get_only_symbols() -> frozenset[str]:
    """SDK symbols every manifest record of which is a read made only of ``GET`` operations.

    A read-class command can still be a ``POST`` (``activity export`` starts an export,
    ``view data query`` posts its query), and a ``POST`` may start work that sending twice
    would repeat. A symbol with no mapped operation, or one the operation table does not
    know, is not vouched for.
    """
    methods = {str(op["operation_id"]): str(op["method"]) for op in load_operations()}
    verdicts: dict[str, bool] = {}
    for record in load_commands():
        symbol = record.get("sdk_symbol")
        if not symbol:
            continue
        ids = record.get("operation_ids") or []
        safe = (
            record.get("mutation_class") == "read"
            and bool(ids)
            and all(methods.get(str(op_id)) == "GET" for op_id in ids)
        )
        verdicts[str(symbol)] = verdicts.get(str(symbol), True) and safe
    return frozenset(symbol for symbol, safe in verdicts.items() if safe)


def is_get_symbol(symbol: str) -> bool:
    """True when ``symbol`` is a read that the manifest ties to ``GET`` operations only.

    The test for replaying a call after a stale-cache 404: a read that is not a ``GET``
    (``activity export``) might start a job, so it is never sent twice.
    """
    return symbol == DATAVIEW_GET or symbol in _get_only_symbols()


def _read_view_methods() -> frozenset[str]:
    return frozenset(
        symbol.rsplit(".", 1)[1]
        for symbol in _read_symbols()
        if symbol.startswith("mammoth.view.") or symbol.startswith("mammoth._mixins.")
    )


def jsonable(value: Any) -> Any:
    """Render resolved SDK arguments for the report without leaking objects."""
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, Mapping):
        return {str(key): jsonable(item) for key, item in value.items()}
    if isinstance(value, (list, tuple, set, frozenset)):
        return [jsonable(item) for item in value]
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, (Condition, CompoundCondition, NotCondition)):
        return str(value)  # no dict form; the readable text is what a confirm card shows
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        # an SDK spec (``ConversionSpec``): its fields, not its repr
        fields = ((f.name, getattr(value, f.name)) for f in dataclasses.fields(value))
        return {name: jsonable(item) for name, item in fields if item is not None}
    model_dump = getattr(value, "model_dump", None)
    if callable(model_dump):  # an SDK request model (pydantic)
        return jsonable(model_dump(mode="json", exclude_none=True))
    to_dict = getattr(value, "to_dict", None)
    if callable(to_dict):
        try:
            return jsonable(to_dict())
        except Exception:  # pragma: no cover - defensive; fall through to repr
            return repr(value)
    view_id = getattr(value, "id", None)
    if type(value).__name__ == "View" and isinstance(view_id, int):
        return {"view_id": view_id, "dataset_id": getattr(value, "dataset_id", None)}
    return repr(value)


class DryRunGate:
    """The callable the service runs before each SDK call, plus the calls a handler skipped.

    A handler that makes a write before its main call (``file upload`` sets the update
    method, then uploads) skips that write under ``--dry-run`` and records it with
    :func:`plan_call`; the report then lists it beside the call the gate stops at.

    Attributes:
        planned: The would-be calls recorded so far, in order.
    """

    def __init__(self, check: Callable[..., None], planned: list[dict[str, Any]]) -> None:
        self._check = check
        self.planned = planned

    def __call__(self, *args: Any, **kwargs: Any) -> None:
        self._check(*args, **kwargs)


def plan_call(service: Any, symbol: str, arguments: dict[str, Any]) -> None:
    """Record a write this command would make first, without making it, under a dry run.

    Args:
        service: The SDK service; one without a dry-run gate ignores the call.
        symbol: The SDK symbol the write would call.
        arguments: The arguments it would receive.
    """
    gate = getattr(service, "gate", None)
    if isinstance(gate, DryRunGate):
        gate.planned.append({"sdk_symbol": symbol, "arguments": jsonable(arguments)})


@dataclasses.dataclass(frozen=True)
class SdkPreview:
    """What a dry run does at the SDK call a command exists for, beyond naming it.

    A real run validates its inputs inside the SDK method and sends a body that method
    builds; the gate stops before the method, so without this the dry run would pass
    inputs the real call refuses and show builder defaults the server never receives.

    Attributes:
        check: Raises the SDK's own error for arguments the real call would refuse.
        body: Renders the request body the SDK method would send; ``None`` keeps the
            generic rendering of the arguments.
    """

    check: Callable[[dict[str, Any]], None]
    body: Callable[[dict[str, Any]], dict[str, Any]] | None = None


def _automation_create_body(arguments: dict[str, Any]) -> dict[str, Any]:
    """Validate and build the body ``AutomationsAPI.create`` posts, with the SDK's builder."""
    return build_automation_create_body(
        arguments.get("name", ""),
        arguments.get("description", ""),
        arguments.get("tasks") or [],
        arguments.get("conditions"),
        arguments.get("condition_mode", "and"),
    )


def _check_automation_create(arguments: dict[str, Any]) -> None:
    """Run the validation ``AutomationsAPI.create`` runs before it sends anything."""
    _automation_create_body(arguments)


def _check_automation_update(arguments: dict[str, Any]) -> None:
    """Run the validation ``AutomationsAPI.update`` runs before it sends anything."""
    automation_id = arguments.get("automation_id")
    if isinstance(automation_id, int) and automation_id <= 0:
        raise MammothValidationError(ERR_AUTOMATION_ID_POSITIVE.format(automation_id))
    if "patch" not in arguments and any(
        field in arguments for field in ("add_datasets", "remove_datasets")
    ):
        # A dataset change: the command reads the automation and builds the patch itself, so
        # there is nothing to validate until it has (the patch it builds is checked then).
        return
    build_automation_patch_ops(arguments.get("patch") or [])


def _check_link_fire(arguments: dict[str, Any]) -> None:
    """Refuse a malformed link, as the real call does (``parse_link`` never echoes it).

    The real call also refuses a link of another server; a dry run has no server to compare.
    """
    parse_link(str(arguments.get("link", "")))


def _link_fire_body(arguments: dict[str, Any]) -> dict[str, Any]:
    """The link is the credential: a report names the workflow, never the secret."""
    workflow_id, _secret = parse_link(str(arguments.get("link", "")))
    return {"workflow_id": workflow_id, "link": "<hidden>"}


def _env_set_body(arguments: dict[str, Any]) -> dict[str, Any]:
    """The value may be a key: a report names the variable, never its value."""
    return {**arguments, "value": "<hidden>"}


#: SDK symbol -> its dry-run preview. Register a symbol here to have its SDK-side
#: validation run, and its real request body shown, on a dry run; one entry covers
#: every command backed by that symbol.
SDK_PREVIEWS: dict[str, SdkPreview] = {
    "mammoth.api.automations.AutomationsAPI.create": SdkPreview(
        _check_automation_create, _automation_create_body
    ),
    "mammoth.api.automations.AutomationsAPI.update": SdkPreview(_check_automation_update),
    "mammoth.api.workflow_triggers.WorkflowTriggersAPI.link_fire": SdkPreview(
        _check_link_fire, _link_fire_body
    ),
    "mammoth.api.apps.AppsAPI.env_set": SdkPreview(lambda _arguments: None, _env_set_body),
}


def make_gate(command_id: str) -> DryRunGate:
    """Return the gate for ``command_id`` (see the module docstring)."""
    record = command_by_id(command_id) or {}
    own_symbol = str(record.get("sdk_symbol") or "")
    own_method = own_symbol.rsplit(".", 1)[-1] if own_symbol else ""
    mutation_class = record.get("mutation_class")
    # A CLI-composed command (project ensure, ...) is backed by a CLI function
    # and reaches the SDK through whichever writes it needs; those are its own.
    composed = own_symbol.startswith("mammoth_cli.")
    # The target-name read is a read whichever command asked for it.
    reads = _read_symbols() | {DATAVIEW_GET}
    view_reads = _read_view_methods()
    planned: list[dict[str, Any]] = []

    def stop(symbol: str, arguments: dict[str, Any], *, own: bool, **scope: Any) -> None:
        preview = SDK_PREVIEWS.get(symbol)
        shown: Any = arguments
        if preview is not None:
            preview.check(arguments)  # the refusals a real run raises inside the SDK method
            if preview.body is not None:
                shown = {"body": preview.body(arguments)}
        earlier = {"earlier_calls": list(planned)} if planned else {}
        raise DryRunStop(
            {
                "dry_run": True,
                "ran": False,
                "pending": True,
                "hint": HINT_PENDING,
                "command": command_id.replace(".", " "),
                "mutation_class": mutation_class,
                "irreversible": mutation_class == IRREVERSIBLE_CLASS,
                "would_call": {
                    "sdk_symbol": symbol,
                    **{key: value for key, value in scope.items() if value is not None},
                    "arguments": jsonable(shown),
                },
                "note": NOTE_OWN if own else NOTE_UNDECLARED,
                **earlier,
            }
        )

    def gate(
        symbol: str,
        arguments: dict[str, Any],
        *,
        view_id: int | None = None,
        dataset_id: int | None = None,
    ) -> None:
        if view_id is not None:
            # A View-backed call: ``symbol`` is the View method name.
            if symbol == own_method:
                stop(own_symbol, arguments, own=True, view_id=view_id, dataset_id=dataset_id)
            if symbol in view_reads:
                return
            stop(f"View.{symbol}", arguments, own=False, view_id=view_id, dataset_id=dataset_id)
        if symbol == own_symbol:
            stop(symbol, arguments, own=True)
        if symbol in reads:
            return
        stop(symbol, arguments, own=composed)

    return DryRunGate(gate, planned)
