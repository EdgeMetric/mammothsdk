"""What an embedded call can run, and so what its discovery commands may show.

A host that embeds the CLI (:mod:`mammoth_cli.embed`) has no profile, run log, shell
or user files. Dispatch refuses the commands that need one, and ``schema list``,
``schema find``, ``capability find``, ``recipe list`` and ``how`` hide them, so an
agent is never offered a command that can only fail.
"""

from __future__ import annotations

import re
from functools import cache
from typing import Any

from mammoth_cli.runtime import embedded
from mammoth_cli.runtime.intent_only import HAND_CRAFT_COMMANDS, refused_here
from mammoth_cli.runtime.local_paths import local_path_commands

# Commands that act on the host machine (login, config, installs, upgrade); an
# embedded call has no profile, keyring or shell to act on.
EMBEDDED_UNAVAILABLE = frozenset(
    {
        "auth.login",
        "auth.logout",
        "auth.switch",
        "config.set",
        "upgrade",
        "skill.install",
        "skill.uninstall",
        "skill.update",
        "skill.agents-md.install",
        "completion.install",
        # Reads a JSON Lines file or the host's stdin.
        "run",
        # Runs many calls at once in the host's process, as one login.
        "bench",
        # Read or write the host's profile, run log or install state.
        "auth.status",
        "config.get",
        "config.list",
        "config.path",
        "log.path",
        "log.tail",
        "history.list",
        "history.show",
        "history.undo",
        "history.resume",
        "skill.list",
        "skill.path",
        # Take a secret from a file or stdin only; an embedded call reads neither.
        "connector.draft.credentials",
        "agent.session.credentials",
        "workflow.link.fire",
        # Write a path on the host's filesystem. The commands that read one are not
        # listed: ``local_path_commands`` derives them from the manifest.
        "view.explore-panel.export-image",
        "support.template.export",
        "support.template.export-dashboard",
    }
)


def refused_embedded(command_id: str) -> bool:
    """Whether this context is an embedded call that cannot run ``command_id``.

    Args:
        command_id: A dotted command id.

    Returns:
        True for a host-machine command or one that reads a local path, inside an
        embedded call; always False on a normal CLI run.
    """
    return embedded.active() and (
        command_id in EMBEDDED_UNAVAILABLE or command_id in local_path_commands()
    )


def _refused(command_id: str) -> bool:
    """Whether this embedded call refuses ``command_id``, for any reason."""
    return refused_embedded(command_id) or refused_here(command_id)


def hidden_embedded(command_id: str | None, server_status: Any = None) -> bool:
    """Whether discovery must leave a command out of this embedded call.

    Args:
        command_id: The command's dotted id, or None when the entry has none.
        server_status: Its manifest ``server_status``.

    Returns:
        True when the call refuses the command (a host-machine command, or a
        dashboard write the app does only through its own builder), or opted out of
        pending ones and the command is pending a server release.
    """
    if embedded.hides_pending() and server_status == "pending":
        return True
    return bool(command_id) and _refused(str(command_id))


def recipe_hidden_embedded(recipe: dict[str, Any]) -> bool:
    """Whether a recipe uses a command this embedded call refuses.

    Args:
        recipe: A recipe from ``recipes.json``.

    Returns:
        True when a command the call cannot run is one of its ``run`` lines or, for a
        recipe with no ``run`` lines, one of its ``steps``. A runnable recipe's steps
        may show how to get its inputs (``file upload``) without running it.
    """
    if recipe.get("run"):
        commands = [line["cmd"].replace(" ", ".") for line in recipe["run"]]
    else:
        commands = [
            step["command_id"] for step in recipe.get("steps", []) if step.get("command_id")
        ]
    return any(_refused(command_id) for command_id in commands)


#: A word before a full stop that does not end the sentence (``e.g. pages.0.added``).
_ABBREVIATION_BEFORE_STOP = re.compile(r"(?:^|[\s(])(?:e\.g|i\.e|vs|cf)$", re.IGNORECASE)
_SENTENCE_END = ".!?"
_OPENING = "{[("
_CLOSING = "}])"


@cache
def _refused_command_pattern() -> re.Pattern[str]:
    """One pattern for every hand-crafting command, as its words or as its dotted id.

    Group 1 is a command written as words (``dashboard canvas save``), group 2 as an id
    (``dashboard.canvas.save``). Both are whole words: ``dashboard canvas save-draft`` and
    ``dashboard.canvas.save.x`` are other names.
    """
    ordered = sorted(HAND_CRAFT_COMMANDS, key=len, reverse=True)
    words = "|".join(" +".join(re.escape(part) for part in name.split(".")) for name in ordered)
    ids = "|".join(re.escape(name) for name in ordered)
    return re.compile(rf"(?<![\w.-])(?:({words})(?![\w-])|({ids})(?![\w-]|\.\w))")


def _names_refused_command(clause: str) -> bool:
    """Whether a clause names a command this embedded call refuses, in either spelling."""
    for match in _refused_command_pattern().finditer(clause):
        words, dotted = match.groups()
        command_id = dotted or ".".join(words.split())
        if refused_here(command_id):
            return True
    return False


def _clauses(text: str) -> list[list[tuple[str, str]]]:
    """Split a text into sentences, each a list of ``(clause, delimiter)`` pairs.

    A sentence ends at ``.``, ``!`` or ``?`` followed by whitespace (or the end), and a clause
    ends at ``;`` followed by whitespace; the delimiter is the punctuation plus the whitespace
    after it, so joining every pair gives back ``text``. Nothing splits inside brackets or
    double quotes (the JSON examples in a note), or after ``e.g.``, ``i.e.``, ``vs.``, ``cf.``.
    """
    sentences: list[list[tuple[str, str]]] = []
    current: list[tuple[str, str]] = []
    start = depth = 0
    quoted = False
    i, size = 0, len(text)
    while i < size:
        char = text[i]
        if quoted:
            if char == "\\":
                i += 1
            elif char == '"':
                quoted = False
        elif char == '"':
            quoted = True
        elif char in _OPENING:
            depth += 1
        elif char in _CLOSING:
            depth = max(0, depth - 1)
        elif depth == 0 and (char == ";" or char in _SENTENCE_END):
            end = i + 1
            while end < size and text[end].isspace():
                end += 1
            spaced = end > i + 1 or end == size
            if spaced and (char == ";" or not _ABBREVIATION_BEFORE_STOP.search(text[:i])):
                current.append((text[start:i], text[i:end]))
                if char != ";":
                    sentences.append(current)
                    current = []
                start = i = end
                continue
        i += 1
    if start < size:
        current.append((text[start:], ""))
    if current:
        sentences.append(current)
    return sentences


def without_refused_commands(text: str) -> str:
    """Drop each clause of a record's text that names a command this embedded call refuses.

    The manifest text is right for a terminal user (``dashboard chat edit`` says to use
    ``dashboard canvas save`` to author a canvas by hand), but an in-product agent that
    follows it gets ``intent_only_dashboards``. Served inside an embedded call, the text
    keeps only the clauses that name no refused command: a sentence, or a ``;`` part of one.
    Everything else stays as written.

    Args:
        text: A record's free text (``known_restrictions``, ``no_readback``, a limitation).

    Returns:
        The text unchanged outside an embedded call, or when it names no refused command.
        Otherwise the kept clauses, an empty string when none is left (callers then leave
        the field out).
    """
    if not embedded.active():
        return text
    sentences = _clauses(text)
    if not any(_names_refused_command(body) for sentence in sentences for body, _ in sentence):
        return text
    kept: list[str] = []
    for sentence in sentences:
        survivors = [
            (body, delimiter) for body, delimiter in sentence if not _names_refused_command(body)
        ]
        if not survivors:
            continue
        # A ``;`` part dropped from the end hands its full stop to the part before it.
        survivors[-1] = (survivors[-1][0], sentence[-1][1])
        kept.append("".join(body + delimiter for body, delimiter in survivors))
    joined = "".join(kept).rstrip()
    if not joined:
        return ""
    return joined + text[len(text.rstrip()) :]


def served_text(value: Any) -> Any:
    """A record's free-text field as an embedded call may be shown it.

    Args:
        value: A record field such as ``known_restrictions``; anything but a string is
            returned as is.

    Returns:
        ``value`` unchanged outside an embedded call. Inside one, the text without the
        clauses that name a refused command (see :func:`without_refused_commands`), or None
        when none is left, so the caller falls back to its default or leaves the field out.
    """
    if isinstance(value, str) and embedded.active():
        return without_refused_commands(value) or None
    return value
