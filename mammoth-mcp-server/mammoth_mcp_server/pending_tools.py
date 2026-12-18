"""Tools whose CLI commands the production server does not serve yet.

A command the pinned prod spec lacks is `pending` in the CLI's manifest, and an embedded
call refuses it. This module lets the server also stop offering the tool that runs it.
The mark comes from the manifest, so it ends by itself when the spec is re-pinned and
the command leaves `PENDING_SERVER_CHANGE`.
"""

from mammoth_cli.manifest import loader

from .cli_bridge import TOOL_COMMANDS


def is_pending(tool: str) -> bool:
    """Whether every command `tool` runs waits on a server release.

    A tool that runs no CLI command, or one command that is served, is not pending.
    """
    commands = TOOL_COMMANDS.get(tool, ())
    return bool(commands) and all(loader.is_pending_server_release(c) for c in commands)
