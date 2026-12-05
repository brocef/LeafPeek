"""`leafpeek items`: the items that are known, and those still to look up (docs/items.md)."""

from __future__ import annotations

import argparse

from leafpeek.frames import data
from leafpeek.tables import items
from leafpeek.tables.seen import SeenItems


def _run(args: argparse.Namespace) -> int:
    for item in sorted(items.table(), key=lambda i: i.name):
        print(f"{item.id:6}  {item.category:8} {item.name:24} {item.source}")
    print("Source of the numbers: NiaDB, at the page beside each item.")
    seen = SeenItems(data.data_folder() / "items")
    waiting = seen.waiting()
    print(f"\nto look up: {len(waiting)}")
    for shown, category, at in waiting:
        print(f"        {category:8} {shown:20} first seen {at[:16].replace('T', ' ')}")
    print(f"\npictures without a name: {len(seen.unnamed())}")
    for path in seen.unnamed():
        print(f"        {path}")
    return 0


COMMAND = ("items", "list the items that are known, and those still to look up", lambda parser: None, _run)
