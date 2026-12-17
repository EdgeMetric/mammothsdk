"""The first answer of a tool that deletes: what goes with it, and nothing changed.

`delete_views` was the first to ask. A tool that deletes answers its first call
with what the delete would take, changes nothing, and does it on a second call
that passes `confirmed`. The model shows the user the list, and asks.
"""

from .sdk import JsonValue

GOES_WITH = "goes_with_them"
DELETED = "deleted"
NEXT_STEP = "next_step"
ASK = (
    "Nothing was deleted yet. Show the user what goes with it, under goes_with_them, and"
    " ask. When they agree, call again with confirmed=true."
)


def ask_first(goes_with: dict[str, JsonValue]) -> dict[str, JsonValue]:
    """The answer to a delete that was not confirmed: nothing deleted, and what would go.

    Args:
        goes_with: What the delete would take, by kind.

    Returns:
        `deleted` empty, `goes_with_them` and `next_step`.
    """
    return {DELETED: [], GOES_WITH: goes_with, NEXT_STEP: ASK}
