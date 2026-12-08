"""Red-first parity and command-manifest contract tests.

These assert the reviewed manifests are complete and internally consistent.
They are red until the manifests and typed SDK symbols exist.
"""

from __future__ import annotations

import importlib
import shlex
from pathlib import Path

import pytest

from mammoth_cli.commands.schema.examples import runnable_example
from mammoth_cli.manifest.loader import (
    load_commands,
    load_operations,
    load_sdk_methods,
)
from mammoth_cli.services.positionals import positionals_for

CLI_ROOT = Path(__file__).resolve().parent.parent.parent

VALID_DISPOSITIONS = {
    "command",
    "alias",
    "protocol_only",
    "internal_only",
    "deprecated",
    "server_unavailable",
    "unmapped",
}
LIVE_EVIDENCE = {"live_disposable_project", "live_dedicated_external_fixture", "live_read_only"}

# A command whose backing operation(s) are all HTTP GET never mutates
# anything, so `schema find`/`get` and the confirmation gate must treat it as
# `read`/`none` -- not `high_impact`/`confirm_target`, which was the default
# for the entire billing/support command groups regardless of method. Each
# entry here is a documented, narrow exception: a GET-verbed operation that
# nonetheless has a genuine external side effect, or that reveals a secret.
_GET_MUTATION_CLASS_ALLOWLIST: dict[str, str] = {
    "webhook.send-get": (
        "AddDataToWebhookUsingGetMethod is a GET route that adds data to an "
        "external webhook -- a genuine side effect despite the HTTP verb, not "
        "a read."
    ),
}


def _resolve_symbol(symbol: str) -> object | None:
    """Resolve a dotted ``module.Class.attr`` symbol, or return None."""
    parts = symbol.split(".")
    for split in range(len(parts) - 1, 0, -1):
        module_name = ".".join(parts[:split])
        try:
            obj: object = importlib.import_module(module_name)
        except ModuleNotFoundError:
            continue
        try:
            for attr in parts[split:]:
                obj = getattr(obj, attr)
            return obj
        except AttributeError:
            return None
    return None


# --- OpenAPI operation dispositions ---------------------------------------


def test_every_openapi_operation_has_reviewed_disposition() -> None:
    operations = load_operations()
    assert operations, "operation manifest empty"
    for record in operations:
        assert record.get("disposition") in VALID_DISPOSITIONS, record["identity"]
        assert record.get("disposition_reason"), f"missing reason for {record['identity']}"
        assert record.get("reviewed_by"), f"missing reviewer for {record['identity']}"


def test_every_command_disposition_has_typed_sdk_symbol() -> None:
    for record in load_operations():
        if record.get("disposition") != "command":
            continue
        symbol = record.get("sdk_symbol")
        assert symbol, f"command op missing sdk_symbol: {record['identity']}"
        assert _resolve_symbol(symbol) is not None, f"unresolved sdk_symbol {symbol}"


# Non-read commands that make no HTTP call, so they have no operationId.
_LOCAL_COMMAND_ALLOWLIST: dict[str, str] = {
    "auth.login": "no HTTP call: writes the local credential profile",
    "auth.logout": "no HTTP call: removes the local credential profile",
    "auth.switch": "token endpoint call, not an API operation: writes the local credential profile",
    "completion.install": "no HTTP call: writes a shell completion file",
    "config.set": "no HTTP call: writes the local CLI config",
    "context.project.clear": "no HTTP call: clears the saved active project locally",
    "context.project.use": "no HTTP call: saves the active project locally",
    "history.undo": "no HTTP call of its own: runs other typed commands, which name theirs",
    "history.resume": "no HTTP call of its own: runs other typed commands, which name theirs",
    "recipe.run": "no HTTP call of its own: runs other typed commands, which name theirs",
    "skill.agents-md.install": "no HTTP call: writes a local AGENTS.md",
    "skill.install": "no HTTP call: copies the bundled skill to disk",
    "skill.uninstall": "no HTTP call: removes the installed skill from disk",
    "skill.update": "no HTTP call: refreshes the installed skill on disk",
    "upgrade": "no HTTP call to the Mammoth API: runs the package installer",
}

#: Writes whose route is not in the pinned OpenAPI snapshot yet, so they cannot name an
#: operation id. Each entry goes once the pin carries the route (see
#: ``PENDING_SERVER_RELEASE`` in ``scripts/_command_map.py``).
_PENDING_ROUTE_ALLOWLIST: dict[str, str] = {
    **{
        command_id: "the branch-out-to-view routes ship with mvc-service #7701, not merged yet"
        for command_id in ("view.export.branch-view-preview", "view.source.unlink")
    },
    "connector.version.delete": (
        "DELETE .../connector-drafts/versions/{slug}/{version} is on mvc-service release "
        "(#8250), in no pinned spec yet"
    ),
    "workflow.run.start": (
        "POST .../workflows/{id}/run ships with mvc-service feat/workflow-run-route"
    ),
    "workspace.email-settings.kind.set": (
        "PATCH .../email-settings/kinds/{kind} is on mvc-service release, in no pinned spec yet"
    ),
    "workspace.email-settings.setup.set": (
        "PATCH .../email-settings/setups/{source}/{key} is on mvc-service release, in no pinned "
        "spec yet"
    ),
    **{
        command_id: "the view-links routes are on mvc-service release, not in the pin yet"
        for command_id in ("view.share", "view.share.settings.get", "view.share.settings.set")
    },
    **{
        command_id: "the Ask room (preset) routes are on mvc-service release, not in the pin yet"
        for command_id in (
            "room.create",
            "room.delete",
            "room.publish",
            "room.retest",
            "room.unpublish",
            "room.update",
        )
    },
    **{
        command_id: "the room topic and house-rule routes are on mvc-service master, not in the pin"
        for command_id in (
            "topic.create",
            "topic.update",
            "topic.delete",
            "topic.add-table",
            "topic.remove-table",
            "topic.confirm",
            "topic.add-board",
            "topic.remove-board",
            "topic.room.add",
            "topic.room.remove",
            "room.rules.add",
            "room.rules.set",
        )
    },
}


def test_every_remote_write_command_names_its_operation_ids() -> None:
    """A non-read command that calls the API must say which operations it calls."""
    allowed = _LOCAL_COMMAND_ALLOWLIST.keys() | _PENDING_ROUTE_ALLOWLIST.keys()
    # A command whose routes are on server master but not in the pinned spec has no
    # operation id to name yet (``server_status: pending``, from build_server_status.py).
    allowed |= {r["command_id"] for r in load_commands() if r.get("server_status") == "pending"}
    missing = [
        record["command_id"]
        for record in load_commands()
        if record.get("disposition") == "command"
        and record.get("sdk_symbol")
        and record.get("mutation_class") != "read"
        and not record.get("operation_ids")
        and record["command_id"] not in allowed
    ]
    assert not missing, f"non-read commands without operation_ids: {missing}"


def test_manifest_has_no_unknown_openapi_or_sdk_symbols() -> None:
    import json

    snapshot = CLI_ROOT / "spec" / "openapi" / "openapi.json"
    document = json.loads(snapshot.read_text(encoding="utf-8"))
    methods = {"get", "put", "post", "delete", "options", "head", "patch", "trace"}
    snapshot_ids = {
        f"{m.upper()} {p}"
        for p, item in document["paths"].items()
        for m in item
        if m.lower() in methods
    }
    manifest_ids = {record["identity"] for record in load_operations()}
    assert manifest_ids == snapshot_ids, "operation manifest and snapshot disagree"

    for record in load_sdk_methods():
        symbol = record["sdk_symbol"]
        assert _resolve_symbol(symbol) is not None, f"unknown sdk symbol {symbol}"


# --- SDK method parity -----------------------------------------------------


def test_every_public_sdk_method_has_command_or_alias() -> None:
    methods = load_sdk_methods()
    assert methods, "sdk manifest empty"
    for record in methods:
        has_command = bool(record.get("canonical_command"))
        has_alias = bool(record.get("alias_of"))
        # A small reviewed set of SDK-only helpers legitimately have no command
        # (e.g. a forbidden targetless bulk delete, a draft seam, a private
        # resolver). Each must carry a reviewed no_command_reason.
        has_exemption = bool(record.get("no_command_reason"))
        assert (
            has_command or has_alias or has_exemption
        ), f"sdk method has no command, alias, or exemption: {record['sdk_symbol']}"


# --- Command records -------------------------------------------------------


def test_every_command_has_request_and_result_models() -> None:
    commands = load_commands()
    assert commands, "command manifest empty"
    for record in commands:
        if record.get("disposition") == "alias":
            continue
        assert record.get("request_model"), f"{record['command_id']} missing request_model"
        assert record.get("result_model"), f"{record['command_id']} missing result_model"


def test_every_command_has_human_and_agent_examples() -> None:
    for record in load_commands():
        if record.get("disposition") == "alias":
            continue
        assert record.get("human_example"), f"{record['command_id']} missing human_example"
        assert record.get("agent_example"), f"{record['command_id']} missing agent_example"


def test_manifest_positionals_match_the_canonical_source() -> None:
    for record in load_commands():
        if record.get("disposition") == "alias":
            continue
        expected = [
            positional.as_manifest()
            for positional in positionals_for(record["command_id"], record.get("sdk_symbol"))
        ]
        assert record.get("positionals") == expected, record["command_id"]


def test_human_examples_contain_only_required_positional_metavars() -> None:
    for record in load_commands():
        if record.get("disposition") == "alias":
            continue
        positionals = positionals_for(record["command_id"], record.get("sdk_symbol"))
        command_prefix = ["mammoth", *shlex.split(record["command_path"])]
        tokens = shlex.split(record["human_example"])
        assert tokens[: len(command_prefix)] == command_prefix, record["command_id"]
        assert tokens[len(command_prefix) :] == [
            *(positional.metavar for positional in positionals if positional.required),
            "--help",
        ], record["command_id"]


def test_agent_examples_use_concrete_positional_samples_in_declared_order() -> None:
    for record in load_commands():
        if record.get("disposition") == "alias":
            continue
        positionals = positionals_for(record["command_id"], record.get("sdk_symbol"))
        canonical = runnable_example(record, record.get("sdk_symbol"), positionals)
        if canonical is None:
            # Local auth/config/context commands intentionally have no SDK
            # signature; their examples are covered by the general example
            # shape tests rather than the SDK-derived generator.
            continue
        safe_schema_handoff = f"mammoth schema get {record['command_id']}"
        if record["agent_example"] == safe_schema_handoff:
            # A raw request shape that has been deliberately blocked must not
            # be advertised as runnable merely because the SDK signature is
            # mechanically resolvable. The schema lookup is the safe handoff.
            assert str(record.get("known_restrictions", "")).startswith("BLOCKED[")
            continue
        assert record["agent_example"] == canonical, record["command_id"]
        example_tokens = shlex.split(canonical)
        assert not {positional.metavar for positional in positionals}.intersection(
            example_tokens
        ), record["command_id"]


def test_every_command_has_test_ids() -> None:
    for record in load_commands():
        if record.get("disposition") == "alias":
            continue
        assert record.get("unit_tests"), f"{record['command_id']} missing unit_tests"
        assert record.get("contract_tests"), f"{record['command_id']} missing contract_tests"


def test_every_mutation_has_safety_class() -> None:
    valid = {
        "read",
        "benign_mutation",
        "reversible_pipeline",
        "destructive",
        "high_impact",
        "external_effect",
    }
    for record in load_commands():
        if record.get("disposition") == "alias":
            continue
        assert record.get("mutation_class") in valid, record["command_id"]
        assert record.get("confirmation"), f"{record['command_id']} missing confirmation"


def test_every_get_backed_command_is_read_and_unconfirmed() -> None:
    """A GET operation never mutates, so its command must be `read`/`none`.

    Item 11 (tier1 trace): billing.subscription.get, support.workspace.user.list
    and every other billing/support GET command carried `high_impact` +
    `confirm_target`, an entire command-group default applied regardless of
    HTTP method. Reveals a secret (non-empty `secret_fields`, or a
    reveal/export-secret operation id) or a documented allowlist entry are the
    only exceptions.
    """
    method_by_operation = {op["operation_id"]: op.get("method") for op in load_operations()}
    for record in load_commands():
        if record.get("disposition") == "alias":
            continue
        operation_ids = record.get("operation_ids") or []
        if not operation_ids:
            continue
        methods = {method_by_operation.get(op_id) for op_id in operation_ids}
        if methods != {"GET"}:
            continue
        command_id = record["command_id"]
        if command_id in _GET_MUTATION_CLASS_ALLOWLIST:
            continue

        def _reveals_a_secret(op_id: str) -> bool:
            lowered = op_id.casefold()
            return "reveal" in lowered or ("export" in lowered and "secret" in lowered)

        if record.get("secret_fields") or any(_reveals_a_secret(op_id) for op_id in operation_ids):
            continue
        assert record.get("mutation_class") == "read", (
            f"{command_id} is backed only by GET operation(s) {operation_ids} but is "
            f"{record.get('mutation_class')!r}; add it to _GET_MUTATION_CLASS_ALLOWLIST "
            "with a reason if this is a genuine exception."
        )
        assert record.get("confirmation") == "none", (
            f"{command_id} is backed only by GET operation(s) {operation_ids} but requires "
            f"confirmation {record.get('confirmation')!r}."
        )


def test_every_async_operation_has_wait_policy() -> None:
    valid = {"always_wait", "start_or_wait", "returns_job", "not_async"}
    for record in load_commands():
        if record.get("disposition") == "alias":
            continue
        assert record.get("wait_policy") in valid, record["command_id"]


def test_every_list_operation_has_pagination_policy() -> None:
    valid = {"none", "offset", "cursor", "single_page"}
    for record in load_commands():
        if record.get("disposition") == "alias":
            continue
        assert record.get("pagination_policy") in valid, record["command_id"]


def test_every_secret_field_has_transport_and_redaction_policy() -> None:
    for record in load_commands():
        for option in record.get("options", []):
            if option.get("secret"):
                # A secret option must never be an ordinary CLI value.
                env = option.get("env")
                assert (
                    env or option.get("document_conflict") is not None
                ), f"{record['command_id']} secret option {option['name']} lacks safe transport"


def test_command_paths_are_unique() -> None:
    seen: dict[str, str] = {}
    for record in load_commands():
        path = record["command_path"]
        assert path not in seen, f"duplicate command path {path}"
        seen[path] = record["command_id"]


def test_alias_graph_has_no_cycles() -> None:
    by_id = {record["command_id"]: record for record in load_commands()}
    for record in load_commands():
        seen: set[str] = set()
        current = record
        while current.get("disposition") == "alias":
            cid = current["command_id"]
            assert cid not in seen, f"alias cycle at {cid}"
            seen.add(cid)
            target = current.get("alias_of")
            assert target in by_id, f"{cid} aliases unknown {target}"
            current = by_id[target]


def test_live_exemptions_have_reason_and_reviewer() -> None:
    for record in load_commands():
        if record.get("acceptance_evidence") in LIVE_EVIDENCE:
            continue
        assert record.get("live_exemption_reason"), f"{record['command_id']} needs exemption reason"
        assert record.get("reviewed_by"), f"{record['command_id']} needs reviewer"


def test_no_command_has_unresolved_design_fields() -> None:
    markers = {"tbd", "todo", "unknown", "xxx", "???"}
    for record in load_commands():
        for key, value in record.items():
            if isinstance(value, str):
                assert (
                    value.strip().lower() not in markers
                ), f"{record['command_id']}.{key} unresolved"


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-v"]))
