"""Embedded (in-product) dashboards are built from the user's intent alone.

The in-product agent passes only what the user asked for to the dashboard
builder (``dashboard v3 generate``, ``dashboard chat edit``). The commands that
let a caller author a canvas or a page by hand stay in the standalone CLI and
fail fast when an embedded call reaches them.
"""

from __future__ import annotations

from typing import Any

from mammoth_cli.errors.envelope import EXIT_USAGE, CliError
from mammoth_cli.runtime import embedded

CODE_INTENT_ONLY_DASHBOARDS = "intent_only_dashboards"

#: Manifest command ids that write a dashboard from hand-made content.
HAND_CRAFT_COMMANDS = frozenset(
    {
        "dashboard.create-blank",
        "dashboard.canvas.save",
        "dashboard.canvas.restore",
        "dashboard.pages.add",
        "dashboard.template.apply",
        "dashboard.template.fit",
        "dashboard.templates.use",
        "dashboard.template.create",
        "dashboard.import-workbook",
        "dashboard.filter.add",
        "dashboard.filter.remove",
    }
)


def refused_here(command_id: str) -> bool:
    """Whether this run refuses ``command_id`` as a hand-crafted dashboard write.

    ``schema find`` leaves such a command out, so an in-product agent is never offered it.

    Args:
        command_id: A manifest command id.

    Returns:
        True when embedded and the command writes a dashboard from hand-made content.
    """
    return embedded.active() and command_id in HAND_CRAFT_COMMANDS


def refuse_hand_crafted_write(command_id: str) -> None:
    """Raise ``intent_only_dashboards`` for a hand-crafting command when embedded."""
    if refused_here(command_id):
        raise CliError(
            code=CODE_INTENT_ONLY_DASHBOARDS,
            message=f"`{command_id.replace('.', ' ')}` is not available here.",
            exit_status=EXIT_USAGE,
            hint=(
                "Pass the user's intent, in their own words, to `dashboard v3 generate` "
                "to build a board or to `dashboard chat edit` to change one."
            ),
            recovery_commands=["mammoth dashboard v3 generate", "mammoth dashboard chat edit"],
        )


def _names_hand_craft(command: str) -> bool:
    """Whether a ``mammoth ...`` command line runs a hand-crafting command."""
    words = command.split()[1:4]
    return any(".".join(words[:size]) in HAND_CRAFT_COMMANDS for size in (2, 3))


def mode_allowed_fixes(warnings: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Drop each ``fix`` the current mode refuses, so advice names only runnable commands.

    In-product, a fix such as ``dashboard create-blank`` fails with
    ``intent_only_dashboards`` (A218); the warning keeps its detail and says to ask
    ``dashboard chat edit`` instead.

    Args:
        warnings: Review warnings, each with an optional ``fix`` command line.

    Returns:
        The warnings, unchanged outside the product.
    """
    if not embedded.active():
        return warnings
    out: list[dict[str, Any]] = []
    for warning in warnings:
        fix = warning.get("fix")
        if isinstance(fix, str) and _names_hand_craft(fix):
            warning = {key: value for key, value in warning.items() if key != "fix"}
            warning["fix_hint"] = (
                "Ask for this change in the user's words with dashboard chat edit."
            )
        out.append(warning)
    return out
