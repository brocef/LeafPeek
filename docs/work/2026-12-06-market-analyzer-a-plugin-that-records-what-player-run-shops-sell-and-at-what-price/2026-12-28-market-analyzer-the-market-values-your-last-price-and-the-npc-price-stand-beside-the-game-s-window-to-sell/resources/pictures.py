"""What the three recordings of the window "To sell" show, picture by picture, written to facts.jsonl beside this file. It holds no player's name.

Reads with LeafPeek 0.3 in Python, so it runs only on a tree that still has it (commit 6741c2d93 does), from that tree's folder:
    PYTHONPATH=<tree> <Python with LeafPeek's packages> pictures.py <the folder with the recordings>
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

from leafpeek import extend
from leafpeek.builtin import pointer
from leafpeek.engine.analysis import analyse
from leafpeek.engine.loop import BUILT_IN_EXTENSIONS

NAMES = ("to-sell-items", "to-sell-bundle", "to-sell-equipment")
EMPTY = np.array([213, 223, 225])  # an empty slot, as blue, green, red
ITEM = (-4, -5)  # where the dragged item is drawn: rows and columns from the closed hand's picture
LEAST = 30  # pixels to compare
HAND = np.argwhere(pointer.solid("closed"))
# Pieces of the window: place from its corner. The first two always look the same.
PIECES = {"title": (7, 7, 42, 13), "box": (25, 93, 72, 14), "items": (10, 33, 82, 13), "price_item": (10, 53, 64, 13)}


def own(slot):
    """The item's own pixels: not the empty colour or a shadow on it, and not in the rows of the count."""
    seen = slot.astype(float)
    times = (seen / EMPTY).mean(2)
    mask = ~((np.abs(seen - times[..., None] * EMPTY).max(2) <= 1.5) & (times >= 0.4) & (times <= 1.001))
    mask[20:] = mask[:2] = False
    mask[:, :2] = mask[:, 30:] = False
    return mask


def share(picture, top, left, slot):
    """The share of the item's pixels that can be half this item over something, with the closed hand at this place; None with too few pixels."""
    y, x = top + ITEM[0], left + ITEM[1]
    if min(y, x) < 0 or y + 32 > picture.shape[0] or x + 32 > picture.shape[1]:
        return None
    mask = own(slot)
    for row, column in HAND - ITEM:
        if 0 <= row < 32 and 0 <= column < 32:
            mask[row, column] = False
    if mask.sum() < LEAST:
        return None
    behind = 2 * picture[y:y + 32, x:x + 32].astype(int) - slot.astype(int)
    return float((((behind >= -1) & (behind <= 256)).all(2) & mask).sum() / mask.sum())


def found(picture, piece):
    ys, xs = np.where(cv2.matchTemplate(picture, piece, cv2.TM_SQDIFF) < 200)
    return [(int(x), int(y)) for y, x in zip(ys, xs) if (picture[y:y + piece.shape[0], x:x + piece.shape[1]] == piece).all()]


def facts(picture, pieces):
    areas = {}
    values = analyse(picture, BUILT_IN_EXTENSIONS, areas)
    with extend._reading_as(False, "crossover"):
        hands = pointer.finds(picture)
    fact = {"window": None, "bundle": None, "hand": hands[0] if hands else None, "description": None, "fits": None, "covered": []}
    corners = {name: [(x - PIECES[name][0], y - PIECES[name][1]) for x, y in found(picture, piece)] for name, piece in pieces.items()}
    window = corners["title"] or corners["box"]
    if window:
        fact["window"], fact["bundle"] = window[0], not (corners["items"] or corners["price_item"])
    inventory, descriptions, numbers = (values[name].value for name in ("inventory", "descriptions", "equipment_numbers"))
    if descriptions:
        slot = None
        if numbers and numbers[0].mouse and "inventory" in areas:
            column = (areas["descriptions"].x + numbers[0].mouse[0] - areas["inventory"].x) // 36
            row = (areas["descriptions"].y + numbers[0].mouse[1] - areas["inventory"].y - 44) // 34
            slot = 5 * row + column if 0 <= row < 6 and 0 <= column < 5 else None
        fact["description"] = {"name": descriptions[0].name, "improved": descriptions[0].improved, "slot": slot}
    elif inventory and hands and hands[0][0] == "closed":
        _, top, left = hands[0]
        fact["fits"] = []
        for number in range(30):
            x, y = areas["inventory"].x + number % 5 * 36, areas["inventory"].y + 44 + number // 5 * 34
            if x + 34 >= left - 6 and x <= left + 34 and y + 34 >= top - 6 and y <= top + 34:
                fact["covered"].append(number)
            elif share(picture, top, left, picture[y:y + 32, x:x + 32]) == 1:
                fact["fits"].append(number)
    return fact


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    sample = cv2.imread(str(folder / "to-sell-items/frames/000047.png"))  # the window stands at (567, 313) there, with the box off
    pieces = {name: sample[313 + y:313 + y + height, 567 + x:567 + x + width] for name, (x, y, width, height) in PIECES.items()}
    with open(Path(__file__).with_name("facts.jsonl"), "w") as out:
        for name in NAMES:
            for line in (folder / name / "recording.jsonl").read_text().splitlines():
                frame = json.loads(line)
                if frame["type"] == "frame":
                    fact = facts(cv2.imread(str(folder / name / frame["file"])), pieces)
                    out.write(json.dumps({"recording": name, "picture": int(Path(frame["file"]).stem), "time": frame["t"], **fact}) + "\n")
