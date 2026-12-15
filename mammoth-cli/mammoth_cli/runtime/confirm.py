"""Enforce a command's reviewed confirmation policy before a mutation runs.

Every command manifest carries a ``confirmation`` policy. This guard turns that
policy plus the invocation's ``--yes`` / ``--confirm`` flags and the terminal
state into a decision: proceed, prompt, or raise a stable
:class:`~mammoth_cli.errors.envelope.CliError`. An autonomous agent satisfies
every policy noninteractively with reviewed flags; a human at a TTY may confirm
a normal deletion with a prompt. Prompts occur only on a real TTY and never in
``--no-input`` or machine-output (``json``/``ndjson``) mode.
"""

from __future__ import annotations

import sys
from collections.abc import Callable
from functools import partial

import typer

from mammoth_cli.errors.envelope import (
    CODE_CONFIRMATION_DECLINED,
    CODE_CONFIRMATION_REQUIRED,
    EXIT_USAGE,
    CliError,
)
from mammoth_cli.output.policy import MACHINE_OUTPUTS
from mammoth_cli.runtime import embedded
from mammoth_cli.runtime.invocation import Invocation

POLICY_NONE = "none"
POLICY_PROMPT_OR_YES = "prompt_or_yes"
POLICY_CONFIRM_TARGET = "confirm_target"
POLICY_YES_ALWAYS = "yes_always"

Prompter = Callable[[str], bool]


def _required_error(action: str, *, target: str | None, need_target: bool) -> CliError:
    # No recovery_commands: the only remedy is to re-run THIS command with an
    # extra flag, and the required flags are stated in the hint. A recovery
    # command here could only be a non-executable placeholder (the original
    # argv is not reconstructable at this layer), and the recovery_commands
    # contract is that every entry is a runnable command.
    if need_target and target is not None:
        flags = f"--yes --confirm {target}"
    else:
        flags = "--yes"
    return CliError(
        code=CODE_CONFIRMATION_REQUIRED,
        message=f"This command needs explicit confirmation to {action}.",
        exit_status=EXIT_USAGE,
        hint=(
            f"Re-run the same command with {flags}."
            if embedded.active()
            else f"Re-run the same command with {flags}, or run it interactively at a terminal."
        ),
    )


#: Commands whose handler confirm-targets something that is NOT a positional argument although
#: their manifest does not say ``confirm_target``. The pre-check below would wrongly refuse their
#: real ``--confirm`` value, so they are compared only by :func:`enforce_confirmation`.
_CONFIRMS_NON_POSITIONAL = {
    "automation.create": (
        "a retention task that deletes unattended confirms 'unattended-delete'; otherwise "
        "its handler compares --confirm with the name positional"
    ),
    "automation.update": (
        "a patch that may make a retention task delete unattended confirms 'unattended-delete'; "
        "otherwise its handler compares --confirm with the automation id"
    ),
    "batch.create-spec": "only when delete_source_ds is set: confirms input.source_id",
    "user.delete": "confirms the workspace id, not a positional",
}


def refuse_mismatched_confirm(invocation: Invocation) -> None:
    """Refuse a ``--confirm`` that names none of the command's positional targets.

    Runs before the handler (so before any API call) for every command except those that
    confirm a target which is not a positional (see :data:`_CONFIRMS_NON_POSITIONAL`). ``--confirm``
    only means something if it equals the id being acted on; one that does not is a
    typo or a stale value, and is never silently ignored. A command with no
    positional target has nothing to compare with here; ``confirm_target`` commands
    are compared against their own target in :func:`enforce_confirmation`.
    """
    from mammoth_cli.manifest.loader import command_by_id

    confirm = invocation.confirm
    record = command_by_id(invocation.command_id) or {}
    if record.get("confirmation") == POLICY_CONFIRM_TARGET or (
        invocation.command_id in _CONFIRMS_NON_POSITIONAL
    ):
        # Compared against the real target (a project, workspace or input id that need not be
        # a positional) by enforce_confirmation, still before any API call.
        return
    targets = [
        str(token).strip() for token in invocation.extra_args if not str(token).startswith("-")
    ]
    if confirm is None or not targets or str(confirm).strip() in targets:
        return
    raise CliError(
        code="confirmation_target_mismatch",
        message=(
            f"--confirm {confirm} does not match the target ({', '.join(targets)}), "
            "so nothing was changed."
        ),
        exit_status=EXIT_USAGE,
        hint=f"Pass --confirm {targets[0]}, or drop --confirm if --yes is enough.",
    )


def enforce_confirmation(
    invocation: Invocation,
    *,
    policy: str,
    action: str,
    target: str | None = None,
    is_tty: bool | None = None,
    prompt: Prompter | None = None,
    default: bool = False,
) -> None:
    """Enforce ``policy`` for one mutating command, or raise.

    Args:
        invocation: The current command's resolved global options (``yes``,
            ``confirm``, ``no_input``, ``output``).
        policy: The manifest confirmation policy: ``none``, ``prompt_or_yes``,
            ``yes_always``, or ``confirm_target``.
        action: A short phrase naming the action, used in the prompt and error
            (for example ``"delete project 180"``).
        target: The exact string the user must pass to ``--confirm`` under the
            ``confirm_target`` policy.
        is_tty: Whether standard input is an interactive terminal. Defaults to
            ``sys.stdin.isatty()``; injectable for tests.
        prompt: The yes/no prompt function. Defaults to :func:`typer.confirm`;
            injectable for tests.
        default: The answer the default prompt takes when the user just presses
            Enter. Destructive commands keep ``False``; only a safe, expected
            action such as ``upgrade`` passes ``True``. Ignored when ``prompt``
            is injected.

    Raises:
        CliError: ``confirmation_required`` when a needed flag is absent and no
            prompt is possible; ``confirmation_declined`` when an interactive
            prompt is answered no; ``confirmation_target_mismatch`` when
            ``--confirm`` does not equal ``target``.
    """
    if policy == POLICY_NONE:
        return
    if invocation.dry_run:
        # Nothing is sent under --dry-run, so there is nothing to confirm; the
        # report names the confirmation the real run will need.
        return

    tty = sys.stdin.isatty() if is_tty is None else is_tty
    machine = invocation.output in MACHINE_OUTPUTS
    can_prompt = tty and not invocation.no_input and not machine
    ask = prompt if prompt is not None else partial(typer.confirm, default=default)

    if policy == POLICY_CONFIRM_TARGET:
        if not invocation.yes:
            raise _required_error(action, target=target, need_target=True)
        if invocation.confirm != target:
            raise CliError(
                code="confirmation_target_mismatch",
                message=f"--confirm must exactly equal the target to {action}.",
                exit_status=EXIT_USAGE,
                hint=f"Pass --confirm {target}." if target is not None else None,
            )
        return

    if (
        policy in (POLICY_YES_ALWAYS, POLICY_PROMPT_OR_YES)
        and target is not None
        and invocation.confirm is not None
        and invocation.confirm != target
    ):
        raise CliError(
            code="confirmation_target_mismatch",
            message=f"--confirm must exactly equal the target to {action}.",
            exit_status=EXIT_USAGE,
            hint=f"Pass --confirm {target}.",
        )

    if policy == POLICY_YES_ALWAYS:
        if invocation.yes:
            return
        raise _required_error(action, target=target, need_target=False)

    # POLICY_PROMPT_OR_YES
    if invocation.yes:
        return
    if can_prompt:
        if ask(f"Confirm: {action}?"):
            return
        raise CliError(
            code=CODE_CONFIRMATION_DECLINED,
            message=f"Declined to {action}.",
            exit_status=EXIT_USAGE,
        )
    raise _required_error(action, target=target, need_target=False)
