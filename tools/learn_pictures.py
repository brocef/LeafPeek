"""Adds the pictures of items to leafpeek/tables/pictures.json, from the names beside them in recorded NPC shops.

    .venv/bin/python tools/learn_pictures.py RECORDING ...

It prints what it added, and the pictures in the inventory that are still unknown, which have to be named by eye (docs/items.md).
It also keeps the picture of every item in the table in leafpeek/tables/item-pictures, named by its fingerprint, for reading
browser pictures, whose colours are near the game's but not exact (docs/items.md). A picture with the mouse pointer's hand over it is
not kept: the hand can lie over the item's corner and leave its fingerprint the same.

It writes into the tree it is in, so it refuses when the `leafpeek` it imports is another tree's, as the shared `.venv`'s is for a
Git worktree, and prints the command to run instead (CONTRIBUTING.md, "Commands that rewrite LeafPeek's own files").
"""

from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import cv2
import numpy as np

from leafpeek import own_tree
from leafpeek.builtin import inventory, pointer, shop, slots
from leafpeek.engine.analysis import _scale
from leafpeek.extend import PanelPlace
from leafpeek.frames import data
from leafpeek.tables import items, straight

TABLE = Path(__file__).parent.parent / "leafpeek/tables/pictures.json"
PICTURES = TABLE.with_name("item-pictures")
OFTEN = 3  # pictures in which a fingerprint must be seen, since the mouse may cover it in one


def frames(name: str):
    """Each frame of a recording at the interface's normal size: halved, every other pixel, exactly when the engine halves it, that is when
    `_scale` finds the interface an exact double. A tall frame with the interface at normal size is kept whole."""
    for path in sorted((data.recording_path(name) / "frames").iterdir()):
        pixels = cv2.imread(str(path))
        if pixels is not None:
            yield path.name, np.ascontiguousarray(pixels[::2, ::2]) if _scale(pixels) == 2 else pixels


def one_item(shown: str, known: str) -> bool:
    """Whether a shop row's name, whole or shortened, is this known one. One of them can have a curly apostrophe and the other a
    straight one: the known names are partly typed by hand."""
    shown, known = straight(shown), straight(known)
    return shown == known or shown.endswith("...") and known.startswith(shown[:-3])


def main(names: list[str]) -> None:
    own_tree.refuse_script(__file__, names)
    table = json.loads(TABLE.read_text(encoding="utf-8"))
    seen: dict[str, Counter] = defaultdict(Counter)
    unknown: dict[str, list] = defaultdict(list)
    pictures: dict[str, np.ndarray] = {}  # the first picture of each fingerprint without the pointer's hand over it, 32 x 32
    under_hand: set[str] = set()  # the fingerprints seen with the hand over the picture

    def keep(fingerprint: str, picture: np.ndarray, hand: np.ndarray | None) -> None:
        """`hand`: where the pointer's hand is over this picture, or None when it is not in the window."""
        if hand is not None and hand.any():
            under_hand.add(fingerprint)
        else:
            pictures.setdefault(fingerprint, picture.copy())

    for recording in names:
        for frame, pixels in frames(recording):
            place = shop.ShopWindow().locate(pixels)
            if isinstance(place, PanelPlace):
                window = pixels[place.y:place.y + 376, place.x:place.x + 461]
                over = pointer.hand_over(window)
                for side in (shop.STOCK, shop.OWN):
                    for row, item in enumerate(shop._rows(window, side)):
                        if item:
                            picture = shop.slot(window, side, row)[2:2 + slots.SIZE, 2:2 + slots.SIZE]
                            seen[item.name][slots.fingerprint(picture)] += 1
                            keep(slots.fingerprint(picture), picture, None if over is None else shop.slot(over, side, row)[2:2 + slots.SIZE, 2:2 + slots.SIZE])
            place = inventory.InventoryWindow().locate(pixels)
            if isinstance(place, PanelPlace):
                window = pixels[place.y:place.y + 276, place.x:place.x + 184]
                tab, over = inventory._tab(window), pointer.hand_dragging(pixels, place.y, place.x, *window.shape[:2])
                for number in range(inventory.COLUMNS * inventory.ROWS if tab else 0):
                    row, column = divmod(number, inventory.COLUMNS)
                    x, y = inventory.FIRST[0] + column * inventory.PITCH[0], inventory.FIRST[1] + row * inventory.PITCH[1]
                    picture = window[y:y + slots.SIZE, x:x + slots.SIZE]
                    if picture.shape[:2] == (slots.SIZE, slots.SIZE) and not slots.is_empty(picture):
                        unknown[slots.fingerprint(picture)].append((recording, frame, tab, number))
                        keep(slots.fingerprint(picture), picture, None if over is None else over[y:y + slots.SIZE, x:x + slots.SIZE])
    for name, prints in sorted(seen.items()):
        fingerprint, times = prints.most_common(1)[0]
        picture = pictures.get(fingerprint)  # None when the hand is in every one
        if times < OFTEN or "Scroll: " in name or picture is not None and items.scroll_picture(picture):  # every scroll of one tier shares a picture
            print("left out:", name, times)
        elif picture is None and fingerprint not in table["pictures"]:  # the hand may lie over the part the fingerprint covers
            print("left out, the pointer's hand is in every picture:", name, times)
        elif fingerprint not in table["pictures"]:
            table["pictures"][fingerprint] = name
            print("added:", name)
        elif (known := table["pictures"][fingerprint]) is not None and not one_item(name, known):
            print("SAME PICTURE, so neither is named:", name, "and", table["pictures"][fingerprint])
            table["pictures"][fingerprint] = None
    TABLE.write_text(json.dumps(table, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    PICTURES.mkdir(exist_ok=True)
    for fingerprint, picture in pictures.items():
        kept = PICTURES / f"{fingerprint}.png"
        if fingerprint in table["pictures"] and not kept.exists():
            cv2.imwrite(str(kept), picture)
            print("picture kept:", table["pictures"][fingerprint] or fingerprint)
    for fingerprint in sorted(under_hand - pictures.keys()):
        if fingerprint in table["pictures"] and not (PICTURES / f"{fingerprint}.png").exists():
            print("picture left out, the pointer's hand is in every one:", table["pictures"][fingerprint] or fingerprint)
    for fingerprint, where in sorted(unknown.items(), key=lambda entry: -len(entry[1])):
        if fingerprint not in table["pictures"] and len(where) >= OFTEN:
            print("unknown:", fingerprint, len(where), *where[0])


if __name__ == "__main__":
    main(sys.argv[1:])
