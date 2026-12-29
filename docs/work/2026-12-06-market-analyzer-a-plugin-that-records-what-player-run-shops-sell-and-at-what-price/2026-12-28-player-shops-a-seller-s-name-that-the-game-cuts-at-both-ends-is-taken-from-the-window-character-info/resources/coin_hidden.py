"""How often something hides the coin of a player's shop while another mark of the same window still stands at its place. Prints counts only.

Run in the repository's top folder with version 0.3's Python: PYTHONPATH=. .venv/bin/python <this file> <a folder of recordings> [mac | windows]
The marks are SELLER INFO and the two arrows of the scroll bar. Each is looked for where the shop had it in the last picture with its coin, in the same
recording. A picture counts by every pixel of a mark, as the game draws it."""
import json
import sys
from collections import Counter
from pathlib import Path

import cv2
import numpy as np

from leafpeek.engine.analysis import _every_other, _scale

COIN = 110, 132
TEMPLATES = Path("leafpeek/builtin/templates")


def drawn(path):
    found = cv2.imread(str(path))
    assert found is not None, path
    return found


coin = drawn(TEMPLATES / "player-shop.png")
info = drawn(Path("tests/fixtures/character-info/button-seller-info.png"))
arrows = [drawn(TEMPLATES / name) for name in ("player-shop-arrows.png", "player-shop-arrows-grey.png")]
MARKS = {"SELLER INFO": [(142, 60, info)], "upper arrow": [(204, 154, a[:13]) for a in arrows], "lower arrow": [(204, 380, a[13:]) for a in arrows]}


def stands(picture, corner, mark):
    left, top, its = corner[0] + mark[0], corner[1] + mark[1], mark[2]
    if left < 0 or top < 0:
        return False
    part = picture[top:top + its.shape[0], left:left + its.shape[1]]
    return part.shape == its.shape and bool((part == its).all())


def coins(picture):
    rows, columns = np.nonzero(cv2.matchTemplate(picture, coin, cv2.TM_SQDIFF) < 1000)
    return [(int(x) - COIN[0], int(y) - COIN[1]) for y, x in zip(rows, columns) if stands(picture, (int(x), int(y)), (0, 0, coin))]


count, by_mark, shops, runs = Counter(), Counter(), set(), []
for folder in sorted(Path(sys.argv[1]).iterdir()):
    book = folder / "recording.jsonl"
    if not book.exists():
        continue
    corner, run, system = None, None, None
    for line in book.read_text().splitlines():
        event = json.loads(line)
        system = event.get("platform") if event["type"] == "header" else system
        if event["type"] != "frame" or system != (sys.argv[2] if len(sys.argv) > 2 else "mac"):
            continue
        picture = cv2.imread(str(folder / event["file"]))
        if picture is None:
            continue
        picture = _every_other(picture) if _scale(picture) == 2 else picture
        count["pictures"] += 1
        its = [corner] if corner and stands(picture, corner, (*COIN, coin)) else coins(picture)
        if len(its) == 1:
            if run:
                runs.append((*run, "shop again"))
            corner, run = its[0], None
            shops.add(folder.name)
            count["with the coin"] += 1
            count["of these, with SELLER INFO"] += stands(picture, corner, MARKS["SELLER INFO"][0])
            count["of these, with a second mark"] += any(stands(picture, corner, one) for looks in MARKS.values() for one in looks)
        elif len(its) > 1:
            count["two coins"] += 1
        elif corner:
            seen = [name for name, looks in MARKS.items() if any(stands(picture, corner, one) for one in looks)]
            if seen:
                count["no coin, a second mark in its place"] += 1
                by_mark[" + ".join(seen)] += 1
                run = (folder.name, (run[1] if run else 0) + 1)
            else:
                count["no coin and no mark, after a shop"] += 1
                if run:
                    runs.append((*run, "nothing left"))
                corner, run = None, None
    if run:
        runs.append((*run, "end of the recording"))

print(dict(count), f"recordings with a shop: {len(shops)}", sep="\n")
print("which marks stood:", dict(by_mark))
print("times in a row:", len(runs), "in", len({one[0] for one in runs}), "recordings; lengths and what came next:", [one[1:] for one in runs])
