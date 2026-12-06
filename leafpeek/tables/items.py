"""Which item a message means. The table holds only items that were seen and looked up (docs/items.md), and nothing is looked up while running."""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import cache
from pathlib import Path

import cv2
import numpy as np


@dataclass(frozen=True)
class Item:
    id: int
    name: str
    category: str
    source: str
    checked: str
    shown_as: str = ""


@cache
def table() -> tuple[Item, ...]:
    return tuple(Item(**entry) for entry in json.loads(Path(__file__).with_name("items.json").read_text(encoding="utf-8"))["items"])


def _matching(shown: str, category: str) -> list[Item]:
    return [item for item in table() if item.category == category and shown in (item.name, item.shown_as)]


def identify(shown: str, category: str) -> Item | None:
    """The item with this name in a message, or None when it is not in the table or could be several."""
    found = _matching(shown, category)
    return found[0] if len(found) == 1 else None


def named(name: str) -> Item | None:
    """The only item with this full name, or None."""
    found = [item for item in table() if item.name == name]
    return found[0] if len(found) == 1 else None


@cache
def _pictures() -> dict[str, str | None]:
    return json.loads(Path(__file__).with_name("pictures.json").read_text(encoding="utf-8"))["pictures"]


def pictured(fingerprint: str) -> str | None:
    """The name of the item with this picture (`leafpeek.builtin.slots`), or None. Pictures that several items share are in the table without a name."""
    return _pictures().get(fingerprint)


def has_picture(fingerprint: str) -> bool:
    """Whether the table has this picture, with or without a name."""
    return fingerprint in _pictures()


# Naming an item in a browser's picture, whose colours are near the game's, never exact (docs/items.md). Measured on Chrome's
# pictures of a doubled interface, halved: an item's own picture differs in at most 13 pixels by more than 32, any other in at least 21
# more; in the simulation of them (tests/browser_like.py, recorded frames) a thin dagger's own differs in 21.
FINGERPRINT = (slice(2, 18), slice(12, 30))  # the part of a slot that `leafpeek.builtin.slots.fingerprint` covers
OFF, SAME, GAP = 32, 30, 15  # a pixel is off by more than OFF; named when the nearest has at most SAME off, and the next at least GAP more


@cache
def _kept() -> tuple[tuple[str, ...], np.ndarray]:
    """The fingerprints of the kept pictures (`item-pictures`), and the pictures."""
    found = sorted(Path(__file__).with_name("item-pictures").glob("*.png"))
    return tuple(path.stem for path in found), np.array([cv2.imread(str(path)) for path in found], np.uint8).reshape(len(found), 32, 32, 3)


def nearest(slot: np.ndarray) -> tuple[str, np.ndarray] | None:
    """The fingerprint and picture of the kept item picture this slot is clearly nearest to, or None. For a browser's pictures only:
    two items whose pictures differ less than a browser's colours do (Fire Boar's Tooth and Wild Boar Tooth) are both left out, but an
    item whose picture is not kept and is that near to a kept one would be taken for it (docs/items.md)."""
    fingerprints, pictures = _kept()
    if len(fingerprints) < 2:
        return None
    off = (np.abs(pictures[:, FINGERPRINT[0], FINGERPRINT[1]].astype(np.int16) - slot[FINGERPRINT].astype(np.int16)).max(axis=-1) > OFF).sum(axis=(1, 2))
    first, second = np.argsort(off, kind="stable")[:2]
    return (fingerprints[first], pictures[first]) if off[first] <= SAME and off[second] - off[first] >= GAP else None
