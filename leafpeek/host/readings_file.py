"""What a report's `readings.json` holds: everything LeafPeek read from the picture saved beside it (docs/recordings.md, "Reports").

Only the collector of development mode writes one (leafpeek/host/collecting.py). Other players' words are left out as text (design
section 14.5): the picture beside the file shows them, but a picture is never committed whole, while text is easy to paste by
mistake."""

from __future__ import annotations

import re
from collections.abc import Callable, Mapping
from datetime import datetime
from typing import Any

import leafpeek
from leafpeek.builtin.player_shop import ROWS
from leafpeek.engine.analysis import NOT_NEEDED
from leafpeek.engine.loop import KeptPicture
from leafpeek.host.plugins import plain

FORMAT = 1
# The value fields that hold other players' words, by value name. Any new reader of another player's text (a party list, chat)
# adds its fields here (design 14.5); the player's own name, gains and items are kept, since reading them is what a report is about.
WITHHELD = {"player_shop": ("title", "seller")}
# Why the Market Analyzer made no check of a hover, or that it did (its `hovers.py` and `under_mouse.py`)
REASONS = frozenset((
    "kept", "checked", "checked_earlier", "row_covered", "page_unknown", "row_unsure", "hold_the_end", "row_above", "window_over", "row_unreadable", "page_unreadable",
    "list_changed", "edge", "mouse_moved", "stats_unread", "stats_unfit", "name_covered", "no_name", "too_small", "one_picture", "no_row_can_be_it", "row_never_seen",
    "needs_no_check", "row_has_its_check"))
AREA_FIELDS = ("x", "y", "width", "height", "reason", "scale")


def readings_file(kept: KeptPicture, about: str, readers: list[str], plugins: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """The contents of `readings.json`, its fields in the order docs/recordings.md gives. `plugins`: what LeafPeek's own plugins say for a report, by their names, of which `_said` takes little."""
    height, width = kept.pixels.shape[:2]
    return {
        "format": FORMAT,
        "about": about,
        "readers": list(readers),
        "created": datetime.now().astimezone().isoformat(timespec="seconds"),
        "leafpeek": leafpeek.__version__,
        "font_set": kept.font_set,
        "pictures_from": kept.pictures_from,
        "picture": {"width": int(width), "height": int(height)},
        "values": _withhold({name: {"value": plain(r.value), "reason": r.reason} for name, r in kept.readings.items()}),
        "completed": _withhold({name: {"value": plain(r.value)} for name, r in kept.completed.items()}),
        "areas": {name: {f: plain(getattr(area, f)) for f in AREA_FIELDS} for name, area in kept.areas.items()},
        "accepted": _withhold({name: {"value": plain(a.value), "seconds_old": round(kept.time - a.read_at, 2), "visible": bool(a.visible)}
                               for name, a in kept.values.items()}),
        "withheld": [f"{name}.{field}" for name, fields in WITHHELD.items() for field in fields],
        "plugins": {name: _said(said, kept.time) for name, said in (plugins or {}).items()},
    }


def _said(said: Any, taken: float) -> dict[str, Any]:
    """Of a plugin's `report` only the fields below, each only where its value is of the kind given there: no text that a plugin made gets through, so no other player's name
    can. `at`, when it saw what it speaks of, on the clock of the saved picture, becomes `seconds_old`: below 0 for a newer picture."""
    if not isinstance(said, Mapping):
        return {}
    at = said.get("at")
    aged = {"seconds_old": round(taken - at, 2)} if type(at) in (int, float) and abs(at) < 1e12 else {}
    return {**aged, **{field: said[field] for field, fits in SAID.items() if field in said and fits(said[field])}}


def _row_numbers(value: Any) -> bool:
    return type(value) is list and len(value) <= ROWS and all(type(row) is int and 1 <= row <= ROWS for row in value)


# What a report takes from a plugin, and what each value must be
SAID: Mapping[str, Callable[[Any], bool]] = {
    "reason": lambda value: type(value) is str and value in REASONS,
    "stats_read": lambda value: type(value) is bool,
    "mouse": lambda value: type(value) is str and value in ("hand", "box", "edge"),
    "page": lambda value: value is None or (type(value) is str and re.fullmatch(r"top|bottom|[0-9]{1,3}", value) is not None),
    "rows_in_question": _row_numbers, "rows_not_read": _row_numbers, "rows_with_text_in_view": _row_numbers,
}


def _withhold(entries: dict[str, dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Each withheld field of a value that is a mapping becomes "withheld", unless nothing was read for it (None)."""
    for name, fields in WITHHELD.items():
        value = entries.get(name, {}).get("value")
        if isinstance(value, Mapping):
            for field in fields:
                if value.get(field) is not None:
                    value[field] = "withheld"
    return entries


def counted(dump: Mapping[str, Any]) -> tuple[int, int]:
    """How many values of a `readings.json` were read, and how many were not. Those that nobody needed count as neither."""
    read = [entry["value"] is not None for entry in dump["values"].values() if entry["reason"] != NOT_NEEDED]
    return sum(read), len(read) - sum(read)
