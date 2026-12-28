"""What recordings of the window "To sell" show, picture by picture. It keeps item names alone, no player's name and no picture.

It reads with LeafPeek 0.3 in Python, so it runs only on a tree that still has it, as this branch does. <tree> is that tree's top folder:

    PYTHONPATH=<tree> <Python with LeafPeek's packages> pictures.py <the folder with the recordings> <a recording's name> ...
        prints counts only, of any recordings, and writes nothing: rule.counts_only says what they mean
        On Windows copy this file and rule.py into a folder with a short path first: from a path of some 300 letters Python does not find rule.py.
    ... pictures.py --write <the folder with the recordings>
        writes facts.jsonl beside this file, from the owner's three recordings
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import cv2
import numpy as np

import leafpeek
from leafpeek import extend
from leafpeek.builtin import pointer, slots
from leafpeek.builtin.descriptions import TIPS
from leafpeek.engine.analysis import analyse, corner, interface
from leafpeek.engine.loop import BUILT_IN_EXTENSIONS

import rule

EMPTY = np.array([213, 223, 225])  # an empty slot, as blue, green, red
# Where the dragged item is drawn: rows and columns from the closed hand's picture. Where the game draws its interface doubled, the hand and the item are
# rounded apart, each by one pixel at most, when the mouse stands on an odd pixel
ITEM = {1: [(-4, -5)], 2: [(-4, -5), (-5, -5), (-4, -6), (-5, -6)]}
LEAST = 30  # pixels to compare
CORNERS = [(0, 0, (190, 201, 206)), (0, 31, (190, 201, 206)), (31, 0, (190, 201, 206)), (31, 31, (213, 223, 225))]  # of a slot: row, column, colour
HAND = np.argwhere(pointer.solid("closed"))
SHOWN = 20, (4, 5)  # where a description draws its item, doubled: rows, and columns, from the reader's corner
WINDOW = (232, 142)
# The template's pieces, one below the other: the height, the width, and the place in the window. The first two always look the same
PIECES = {"title": (13, 42, 7, 7), "box": (14, 72, 25, 93), "items": (13, 82, 10, 33), "price_item": (13, 64, 10, 53), "bundles": (13, 82, 10, 33), "price_bundle": (13, 64, 10, 53)}


def pieces():
    file, top, found = cv2.imread(str(Path(leafpeek.__file__).parent / "builtin/templates/to-sell.png")), 0, {}
    for name, (height, width, _, _) in PIECES.items():
        found[name] = file[top:top + height, :width]
        top += height
    return found


def own(slot):
    """The item's own pixels: not the empty colour or a shadow on it, and not in the rows of the count."""
    seen = slot.astype(float)
    times = (seen / EMPTY).mean(2)
    mask = ~((np.abs(seen - times[..., None] * EMPTY).max(2) <= 1.5) & (times >= 0.4) & (times <= 1.001))
    mask[20:] = mask[:2] = False
    mask[:, :2] = mask[:, 30:] = False
    return mask


def fits(picture, top, left, slot, places):
    """Whether the slot's item fits at one of the places; None where that is not known for one of them and it fits at no other."""
    found = [fits_at(picture, top, left, slot, place) for place in places]
    return True if True in found else None if None in found else False


def fits_at(picture, top, left, slot, place):
    """Whether every one of the item's pixels can be half this item over something, with the closed hand at this place; None with too few pixels."""
    y, x = top + place[0], left + place[1]
    if min(y, x) < 0 or y + 32 > picture.shape[0] or x + 32 > picture.shape[1]:
        return None
    mask = own(slot)
    for row, column in HAND - place:
        if 0 <= row < 32 and 0 <= column < 32:
            mask[row, column] = False
    if mask.sum() < LEAST:
        return None
    behind = 2 * picture[y:y + 32, x:x + 32].astype(int) - slot.astype(int)
    return bool(((behind >= -1) & (behind <= 256)).all(2)[mask].all())


def in_sight(picture, x, y):
    """Whether nothing lies over the slot, not even a cooldown's band: its four corners have their own colours, which no item reaches."""
    return all((picture[y + row, x + column] == colour).all() for row, column, colour in CORNERS)


def found(picture, piece):
    ys, xs = np.where(cv2.matchTemplate(picture, piece, cv2.TM_SQDIFF) < 200)
    return [(int(x), int(y)) for y, x in zip(ys, xs) if (picture[y:y + piece.shape[0], x:x + piece.shape[1]] == piece).all()]


class Looks:
    """The different pictures of items that were dragged, by number."""

    def __init__(self):
        self.all = []

    def number(self, slot):
        mask = own(slot)
        look = np.where(mask[..., None], slot, 0)
        for number, (_, other) in enumerate(self.all):
            if (look == other).all():
                return number
        self.all.append((mask, look))
        return len(self.all) - 1

    def shown(self, icons):
        return [number for number, (mask, look) in enumerate(self.all) if any((icon[mask] == look[mask]).all() for icon in icons)]


def facts(given, pieces, looks, letters):
    """The picture's facts, and the item's picture in its description, to be compared once all looks are known."""
    areas, icons = {}, []
    values = analyse(given, BUILT_IN_EXTENSIONS, areas, font_set=letters)
    some = next(iter(areas.values()), None)
    picture = given if some is None else interface(given, some)
    at = {name: corner(area) for name, area in areas.items()}
    with extend._reading_as(False, letters):
        hands = pointer.finds(picture)
    hand = hands[0] if len(hands) == 1 else None
    fact = {"window": None, "bundle": None, "hand": hand[0] if hand else None, "mouse": None, "tab": None, "part": None, "description": None, "slots": None, "rows": None}
    corners = {name: [(x - PIECES[name][2], y - PIECES[name][3]) for x, y in found(picture, piece)] for name, piece in pieces.items()}
    window = corners["title"] or corners["box"]
    if len(window) == 1:
        fact["window"] = window[0]
        item, bundle = (window[0] in corners[one] or window[0] in corners[other] for one, other in (("items", "price_item"), ("bundles", "price_bundle")))
        fact["bundle"] = bundle if item != bundle else None
    inventory, shop = values["inventory"].value, values["player_shop"].value
    if shop:
        fact["rows"] = [row and row.name for row in shop.rows]
    if inventory:
        fact["tab"], fact["part"] = inventory.tab, values["inventory_part"].value

    def slot_at(point):
        if point is None or "inventory" not in at:
            return None
        column, row = (point[0] - at["inventory"][0]) // 36, (point[1] - at["inventory"][1] - 44) // 34
        return 5 * row + column if 0 <= row < 6 and 0 <= column < 5 else None

    if hand and hand[0] in TIPS:
        fact["mouse"] = slot_at((hand[2] + TIPS[hand[0]][0], hand[1] + TIPS[hand[0]][1]))
    if values["descriptions"].reason != "not_open":
        numbers = values["equipment_numbers"].value
        fact["description"] = {"name": None, "improved": 0, "boxed": None, "slot": None, "edge": True, "numbers": None}
        if values["descriptions"].value:
            one, (left, top) = values["descriptions"].value[0], at["descriptions"]
            mouse = numbers and numbers[0].mouse
            boxed = inventory is not None and inventory.tab in ("equip", "deco") or one.id is not None and 2_070_000 <= one.id <= 2_079_999
            fact["description"] = {"name": one.name, "improved": one.improved, "boxed": boxed, "slot": slot_at(mouse and (left + mouse[0], top + mouse[1])),
                                   "edge": one.at_edge or not numbers or numbers[0].at_edge, "numbers": numbers and str((numbers[0].stats, numbers[0].enhancements))}
            icons = [picture[top + SHOWN[0]:top + SHOWN[0] + 64:2, left + column:left + column + 64:2] for column in SHOWN[1]]
            icons = [icon for icon in icons if icon.shape == (32, 32, 3)]
    elif inventory and hand and hand[0] == "closed":
        # For each slot: the number of its look where it fits, "covered" where that is not known, or nothing where it does not fit
        _, top, left = hand
        fact["slots"] = {}
        for number in range(30):
            x, y = at["inventory"][0] + number % 5 * 36, at["inventory"][1] + 44 + number // 5 * 34
            slot = picture[y:y + 32, x:x + 32]
            under = x + 34 >= left - 6 and x <= left + 34 and y + 34 >= top - 6 and y <= top + 34
            under = under or slot.shape != (32, 32, 3) or not in_sight(picture, x, y)
            if not under and slots.is_empty(slot):
                continue
            fit = None if under else fits(picture, top, left, slot, ITEM[some.scale])
            if fit is not False:
                fact["slots"][number] = "covered" if fit is None else looks.number(slot)
    return fact, icons


def read(folder, names):
    looks, found, parts = Looks(), [], pieces()
    for name in names:
        lines = [json.loads(line) for line in (folder / name / "recording.jsonl").read_text(encoding="utf-8").splitlines()]
        letters = "windows" if lines[0].get("platform") == "windows" else "crossover"
        for line in lines:
            if line["type"] == "frame":
                fact, icons = facts(cv2.imread(str(folder / name / line["file"])), parts, looks, letters)
                found.append(({"recording": name, "picture": int(Path(line["file"]).stem), "time": line["t"], **fact}, icons))
    for fact, icons in found:
        if fact["description"]:
            fact["description"]["shows"] = looks.shown(icons)
    return [json.loads(json.dumps(fact)) for fact, _ in found]


if __name__ == "__main__":
    if sys.argv[1] == "--write":
        with open(Path(__file__).with_name("facts.jsonl"), "w", encoding="utf-8") as out:
            out.writelines(json.dumps(fact) + "\n" for fact in read(Path(sys.argv[2]), rule.OWNERS))
    else:
        rule.counts_only(read(Path(sys.argv[1]), sys.argv[2:]))
