"""``dashboard published data`` takes figure keys as well as descriptor ids (A1201).

The route wants the descriptor ids a bake wrote (``meta.figures[KEY].descriptors``), and
answers 404 for anything else, a figure key included. One read of the published canvas
turns a figure key into its descriptor ids, and an id that is neither names the ones
that exist.
"""

from __future__ import annotations

import copy
from collections.abc import Mapping
from typing import Any

from mammoth_cli.errors.envelope import CODE_INVALID_ARGUMENT, EXIT_USAGE, CliError

PUBLISHED_CANVAS = "mammoth.api.dashboards.DashboardsAPI.published_canvas"

#: The figures an unknown-id refusal lists, at most.
_LISTED = 20


def _dump(value: Any) -> Any:
    return value.model_dump(mode="json") if hasattr(value, "model_dump") else value


def _figures(canvas_doc: Any) -> dict[str, list[str]]:
    """Map each figure key to its descriptor ids, from ``meta.figures``."""
    meta = canvas_doc.get("meta") if isinstance(canvas_doc, Mapping) else None
    figures = meta.get("figures") if isinstance(meta, Mapping) else None
    out: dict[str, list[str]] = {}
    for key, entry in (figures or {}).items() if isinstance(figures, Mapping) else []:
        descriptors = entry.get("descriptors") if isinstance(entry, Mapping) else None
        if isinstance(descriptors, Mapping) and descriptors:
            out[str(key)] = [str(did) for did in descriptors.values()]
    return out


def _by_short_key(figures: dict[str, list[str]]) -> dict[str, list[str]]:
    """Map the last part of each ``page:kind:key`` figure key, when only one figure has it."""
    seen: dict[str, list[str]] = {}
    clashes: set[str] = set()
    for key, ids in figures.items():
        short = key.rsplit(":", 1)[-1]
        if short in seen:
            clashes.add(short)
        seen[short] = ids
    return {short: ids for short, ids in seen.items() if short not in clashes}


def resolve_descriptor_ids(
    service: Any, url: str, kwargs: dict[str, Any]
) -> tuple[dict[str, Any], dict[str, list[str]]]:
    """Turn figure keys in ``body.params.descriptor_ids`` into descriptor ids.

    Args:
        service: The session service.
        url: The published board's URL slug.
        kwargs: The bound ``published_data`` arguments.

    Returns:
        The arguments to send, and ``{figure key: [descriptor ids]}`` for each key turned.

    Raises:
        CliError: ``invalid_argument`` when an entry is neither a descriptor id nor a figure
            key of the published board; it lists the figures and their ids.
    """
    body = kwargs.get("body")
    params = body.get("params") if isinstance(body, Mapping) else None
    requested = params.get("descriptor_ids") if isinstance(params, Mapping) else None
    if not isinstance(requested, list) or not requested:
        return kwargs, {}
    try:
        figures = _figures(_dump(service.call(PUBLISHED_CANVAS, url=url)))
    except CliError:
        # Unreadable (not published yet, say): the data call reports that itself.
        return kwargs, {}
    if not figures:
        return kwargs, {}
    known = {did for ids in figures.values() for did in ids}
    short = _by_short_key(figures)
    ids: list[str] = []
    turned: dict[str, list[str]] = {}
    unknown: list[str] = []
    for entry in map(str, requested):
        if entry in known:
            ids.append(entry)
        elif entry in figures or entry in short:
            turned[entry] = figures.get(entry) or short[entry]
            ids.extend(turned[entry])
        else:
            unknown.append(entry)
    if unknown:
        listed = dict(list(figures.items())[:_LISTED])
        raise CliError(
            code=CODE_INVALID_ARGUMENT,
            message=(
                f"Not a descriptor id or figure key of this published board: {', '.join(unknown)}."
            ),
            exit_status=EXIT_USAGE,
            hint=(
                "Pass descriptor ids from meta.figures[KEY].descriptors, or the figure KEY "
                f"itself: mammoth dashboard published canvas {url}"
            ),
            details={"unknown": unknown, "figures": listed},
            recovery_commands=[f"mammoth dashboard published canvas {url}"],
        )
    if not turned:
        return kwargs, {}
    sent = copy.deepcopy(kwargs)
    sent["body"]["params"]["descriptor_ids"] = list(dict.fromkeys(ids))
    return sent, turned
