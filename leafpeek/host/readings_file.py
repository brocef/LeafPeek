"""What a report's `readings.json` holds: everything LeafPeek read from the picture saved beside it (docs/recordings.md, "Reports").

Only the collector of development mode writes one (leafpeek/host/collecting.py). Other players' words are left out as text (design
section 14.5): the picture beside the file shows them, but a picture is never committed whole, while text is easy to paste by
mistake."""

from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime
from typing import Any

import leafpeek
from leafpeek.engine.analysis import NOT_NEEDED
from leafpeek.engine.loop import KeptPicture
from leafpeek.host.plugins import plain

FORMAT = 1
# The value fields that hold other players' words, by value name. Any new reader of another player's text (a party list, chat)
# adds its fields here (design 14.5); the player's own name, gains and items are kept, since reading them is what a report is about.
WITHHELD = {"player_shop": ("title", "seller")}
AREA_FIELDS = ("x", "y", "width", "height", "reason", "scale")


def readings_file(kept: KeptPicture, about: str, readers: list[str], plugins: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """The contents of `readings.json`, its fields in the order docs/recordings.md gives. `plugins`: what each plugin says for a report, by its name."""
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
        "plugins": {name: _aged(said, kept.time) for name, said in (plugins or {}).items()},
    }


def _aged(said: Any, taken: float) -> Any:
    """A plugin's report with `seconds_old` in the place of `at`, when it saw what it speaks of, on the clock of the saved picture; below 0 for a newer picture."""
    if not isinstance(said, Mapping) or not isinstance(said.get("at"), (int, float)):
        return said
    return {"seconds_old": round(taken - said["at"], 2), **{name: value for name, value in said.items() if name != "at"}}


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
