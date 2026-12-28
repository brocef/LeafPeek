"""What several parts of the overlay's book share: a made measure of text, shapes as JSON, and made parts of a plugin."""

from __future__ import annotations

import dataclasses
import random
from typing import Any

import numpy as np

from leafpeek import overlay
from leafpeek.host import overlay_layout as layout


def measure(text: str, size: float, *, face: str, weight: int) -> float:
    """How wide a text is drawn, by a rule that every computer follows alike: letters differ, and a heavier weight is wider. Whole numbers until the last step."""
    units = sum(6 if face == "mono" else 3 + ord(letter) % 6 for letter in text) * (1000 + weight)
    return units * size / 14000


def told(action: Any, *given: Any) -> Any:
    """What a button does. The cases give functions that only tell what they were asked."""
    return action(*given) if callable(action) else action


USUAL = {"opacity": 1, "border_opacity": 1, "border_width": 1, "ring_width": 1, "dash": 0, "line": 0, "large": 0, "small": 0, "weight": 500}


def shape(one: Any) -> dict[str, Any]:
    """A shape with every number as a fraction, so that 5 and 5.0 are written alike. What is empty or as usual is left out, to keep the book short."""
    found: dict[str, Any] = {"kind": type(one).__name__}
    for field in dataclasses.fields(one):
        value = getattr(one, field.name)
        if field.name in ("contents", "drawn"):
            value = shapes(value)
        elif field.name == "action":
            value = told(value)
        elif field.name == "drag":
            value = None if value is None else [one if isinstance(one, str) else float(one) for one in told(value, 1.0, 2.0, True)]
        elif field.name == "wheel":
            value = told(value, 0)
        elif field.name == "pixels":
            value = [*value.shape[:2], *map(int, value[0, 0])]
        elif isinstance(value, str) and field.name in ("colour", "fill", "border", "ring", "background"):
            value = value.lower()
        elif isinstance(value, (int, float)) and not isinstance(value, bool):
            value = float(value)
        if value is None or value in (False, "", []) and not isinstance(value, float) or value == USUAL.get(field.name):
            continue
        found[field.name] = value
    return found


def shapes(given: Any) -> list[dict[str, Any]]:
    return [shape(one) for one in given]


def rect(one: layout.Rect | None) -> list[float] | None:
    return None if one is None else [float(one.x), float(one.y), float(one.width), float(one.height)]


def icon(item: int) -> np.ndarray | None:
    """A made picture of an item, whose size follows from its number; none for each fifth, as while an icon is not there yet. Two items have a picture that is one pixel wide or high."""
    if item in (9001, 9002):
        return np.full((100, 1, 4) if item == 9001 else (1, 100, 4), 7, np.uint8)
    return None if item % 5 == 0 else np.full((10 + item % 31, 12 + item % 23, 4), item % 256, np.uint8)


WORDS = ["Orange Mushroom", "a", "", "EXP", "1,234", "Red Snail Shell", "mesos per hour", "Supercalifragilisticexpialidocious-and-more-of-it", "日本語のとても長い名前", "é", "e\u0301clair", "🍁", "Lv. 30", "×", "next level in 2 h 14 min",
         "Work Gloves (scroll for ATT 60%) — the seller's own price", "of", "the", "Kerning City", "…", "a\u00a0b", "x\ty\nz", "W" * 70, "i" * 30, "Zakum Helmet", "The party quester's timer runs while the map is open and stops at the exit"]
TONES = ["neutral", "neutral", "neutral", "good", "bad", "warning", "info", "remembered", "unknown", "above", "below", "accent", "odd"]
MARKS = ["auto", "auto", "up", "down", "none", "sideways"]
COLOURS = ["#ff8800", "#00FF7f", "red", None]


def words(chance: random.Random, most: int = 4) -> str:
    return " ".join(chance.choices(WORDS, k=chance.randrange(1, most + 1)))


def maybe(chance: random.Random, found: dict[str, Any], share: float, **fields: Any) -> None:
    """Each field with this chance. A function gives its value only then."""
    for name, value in fields.items():
        if chance.random() < share:
            found[name] = value() if callable(value) else value


def value(chance: random.Random) -> Any:
    kind = chance.randrange(9)
    if kind == 0:
        return words(chance)
    number = chance.choice([0, 7, 1234, 999_999, 1_380_000, 2.5, 0.125, 1e9, -17])
    found: dict[str, Any] = [{"text": words(chance, 2)}, {"number": number, "decimals": chance.randrange(4)}, {"price": abs(number), "approx": chance.random() < 0.3},
                             {"price_range": [abs(number), abs(number) * 2 + 1], "approx": chance.random() < 0.3}, {"time": 1_780_000_000 - chance.randrange(400_000) + chance.choice([0, 0.5])},
                             {"button": {"text": words(chance, 2), "id": f"b{chance.randrange(9)}"}}, {"spark": [1, 2, 3, 2]}, {"text": words(chance, 6)}][kind - 1]
    maybe(chance, found, 0.25, unit=lambda: chance.choice(["mesos", "%", "", words(chance)]), tone=lambda: chance.choice(TONES), strength=lambda: chance.randrange(4), mark=lambda: chance.choice(MARKS),
          chip=True, item=lambda: chance.randrange(1, 5000), note=lambda: words(chance, 2))
    maybe(chance, found, 0.5, time_form=lambda: chance.choice(["age", "clock"]))
    return found


def part(chance: random.Random, depth: int = 1) -> dict[str, Any]:
    kind = chance.choice(["row"] * 5 + ["pairs", "pairs", "stat", "stat", "stat", "progress", "notice", "table", "table", "table", "chart", "chips", "input", "new kind"] + ["section"] * (depth < 3))
    found: dict[str, Any] = {"type": kind}
    maybe(chance, found, 0.35, tone=lambda: chance.choice(TONES))
    if kind == "row":
        found["pieces"] = [{"button": words(chance, 2), "id": f"r{chance.randrange(9)}"} if chance.random() < 0.25 else {"text": words(chance, chance.choice([1, 2, 8]))} for _ in range(chance.randrange(5))]
        maybe(chance, found, 0.3, mono=True, mark=lambda: chance.choice(MARKS), colour=lambda: chance.choice(COLOURS), wrap=True)
    elif kind == "pairs":
        found["pairs"] = [{"label": words(chance, 3), "value": value(chance)} for _ in range(chance.randrange(5))]
    elif kind == "stat":
        found |= {"label": words(chance, 2), "value": value(chance)}
    elif kind == "progress":
        found |= {"label": words(chance, 2), "fraction": chance.choice([0, 0.25, 1, 0.999, None])}
        maybe(chance, found, 0.5, text=lambda: words(chance, 2))
    elif kind == "notice":
        found["text"] = words(chance, 12)
    elif kind == "table":
        columns = chance.choice([1, 2, 3, 3, 4, 5, 12])
        found["columns"] = [chance.choice(["", "Item", "Price", words(chance, 2)]) for _ in range(columns)]
        items = chance.random() < 0.4
        found["rows"] = []
        for _ in range(chance.choice([0, 1, 2, 5, 9, 12])):
            row: dict[str, Any] = {"cells": [value(chance) for _ in range(chance.choice([columns, columns, columns - 1, columns + 1]))]}
            if items and row["cells"]:
                row["cells"][0] = {"text": words(chance, 2), "item": chance.randrange(1, 5000)}
            maybe(chance, row, 0.3, id=lambda: f"t{chance.randrange(99)}", tone=lambda: chance.choice(TONES))
            found["rows"].append(row)
        maybe(chance, found, 0.5, title=lambda: words(chance, 3), empty=lambda: chance.choice(["Nothing yet", ""]))
        if chance.random() < 0.3:
            found |= {"id": "paged", "total": len(found["rows"]) + chance.randrange(30), "offset": 0}
    elif kind == "section":
        found |= {"title": words(chance, 2), "folded": chance.random() < 0.3, "parts": [part(chance, depth + 1) for _ in range(chance.randrange(4))]}
    elif kind == "chart":
        found |= {"series": [], "title": words(chance)}
    elif kind == "chips":
        found["choices"] = [{"id": "a", "text": "A"}]
    elif kind == "input":
        found |= {"id": "i", "button": "Go"}
    return found
