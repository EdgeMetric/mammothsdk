"""``app env set``: the value from stdin when it is ``-``, and ``--plain`` for a non-secret.

A variable is a secret unless ``--plain`` says otherwise. A key typed on the command line lands
in shell history, so ``-`` reads the value from standard input instead.
"""

from __future__ import annotations

import sys
from dataclasses import replace
from typing import Any

from mammoth_cli.errors.envelope import (
    CODE_INVALID_INPUT,
    EXIT_USAGE,
    CliError,
    not_available_embedded_error,
)
from mammoth_cli.runtime import embedded
from mammoth_cli.runtime.invocation import Invocation

#: The command that sets a variable.
APP_ENV_SET = "app.env.set"
#: The flag that makes the variable plain: shown by ``app env list``, not hidden.
PLAIN_FLAG = "--plain"
#: The value that means "read it from standard input".
STDIN_VALUE = "-"


def take_plain(invocation: Invocation) -> tuple[Invocation, bool]:
    """Take :data:`PLAIN_FLAG` off a command line, before its ids are read.

    Args:
        invocation: The command as typed.

    Returns:
        The invocation without the flag, and whether the flag was given.
    """
    if invocation.command_id != APP_ENV_SET or PLAIN_FLAG not in invocation.extra_args:
        return invocation, False
    kept = [arg for arg in invocation.extra_args if arg != PLAIN_FLAG]
    return replace(invocation, extra_args=kept), True


def with_env_options(kwargs: dict[str, Any], *, plain: bool) -> dict[str, Any]:
    """The SDK arguments of ``app env set``, with the value read and the secrecy settled.

    Args:
        kwargs: The bound SDK arguments (``app_id``, ``name``, ``value``).
        plain: Whether :data:`PLAIN_FLAG` was given.

    Returns:
        *kwargs* with ``value`` read from stdin when it was ``-``, and ``is_secret`` false
        with ``--plain``.

    Raises:
        CliError: ``invalid_input`` (exit 2) when ``-`` finds no value on stdin;
            ``not_available_embedded`` when ``-`` is given inside the Mammoth app.
    """
    out = {**kwargs, **({"is_secret": False} if plain else {})}
    if out.get("value") != STDIN_VALUE:
        return out
    if embedded.active():
        raise not_available_embedded_error("app env set NAME -")
    value = sys.stdin.read().rstrip("\r\n")
    if not value:
        raise CliError(
            code=CODE_INVALID_INPUT,
            message="app env set NAME - read no value: standard input was empty.",
            exit_status=EXIT_USAGE,
            hint='Pipe the value in, for example: printf %s "$KEY" | mammoth app env set '
            "APP_ID NAME -",
        )
    return {**out, "value": value}
