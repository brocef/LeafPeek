"""Which item a message means. The table holds only items that were seen and looked up (docs/items.md), and nothing is looked up while running."""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import cache
from pathlib import Path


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
