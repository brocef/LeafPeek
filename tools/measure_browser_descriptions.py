"""How well item descriptions are read from a browser's pictures (work item
2026-12-19-item-descriptions-read-them-from-a-browser-s-screen-sharing-at-double-size).

Give it a folder of whole pictures (PNG) as a browser shared them. Each is read as the engine reads a browser's picture. With `--out` it
writes one line of JSON for each: the file, its time (from a `pictures.jsonl` in the folder, else null), why `descriptions` has no value, and each
description's place in the picture at the interface's size, its name, +N and gender, and for equipment its stats, remaining slots, type, attack
speed, requirements, jobs and whether it is at the picture's edge; null for what is not read. **Nothing else is read, so no seller, shop title or
character's name can be written or printed.**

With `--against`, a folder of LeafPeek's own captures of the same moments, it compares each description with the one at the same place, part
by part: right, unread (only the capture has it), wrong, and more (only the browser's picture has it). Every wrong part is printed. The two
pictures of a pair are only nearly of one moment, so descriptions that have none at the same place in the other picture are counted apart and
listed, not called wrong. The exit code is 1 when anything was wrong, and when no description was compared at all. `--names` and `--replace` say which files are the browser's and how a
capture's name is made from a picture's, as in `measure_browser_player_shops.py`.

    .venv/bin/python tools/measure_browser_descriptions.py FOLDER [--against FOLDER] [--names "*-share.png" --replace share exact] [--out FILE]
        [--font-set windows|crossover]

In a Git worktree, put `PYTHONPATH=<worktree>` before the main tree's Python; without it the command stops, as it would test the main tree.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Any

import cv2

import leafpeek
from leafpeek.builtin import descriptions, status_bar
from leafpeek.engine.analysis import analyse
from measure_browser_player_shops import report, times

EXTENSIONS = (status_bar.EXTENSION, descriptions.EXTENSION)  # the status bar tells that the interface is doubled, and where it begins
PARTS = ("name", "stats", "slots", "type", "attack_speed", "requirements", "jobs", "at_edge")


def read(path: Path, browser: bool, font_set: str) -> tuple[str, list[dict[str, Any]]]:
    """Why `descriptions` has no value ("" when it has one), and what is given of each description, the hovered item's first."""
    pixels = cv2.imread(str(path))
    if pixels is None:
        raise SystemExit(f"{path} is not a picture")
    areas: dict[str, Any] = {}
    readings = analyse(pixels, EXTENSIONS, areas, browser=browser, font_set=font_set)
    numbers, whole = readings["equipment_numbers"].value or (), readings["descriptions"].value or ()
    found = []
    for n, one in enumerate(numbers):
        area, kit = areas["descriptions"], whole[n].equipment if whole else None
        found.append({"place": [area.x // area.scale + one.place[0], area.y // area.scale + one.place[1]],
                      "name": None if one.name is None else [one.name, one.improved, one.gender],
                      "stats": None if one.stats is None else [[s.name, s.total, s.added] for s in one.stats], "slots": one.enhancements, "type": one.type,
                      "attack_speed": kit and kit.attack_speed, "requirements": kit and [need for _, need in kit.requirements], "jobs": kit and list(kit.jobs),
                      "at_edge": one.at_edge})
    return readings["descriptions"].reason, found


def compared(name: str, seen: list[dict], exact: list[dict], counts: Counter, wrong: list[str], apart: list[str]) -> None:
    """Adds one pair's parts to `counts`, what is wrong to `wrong`, and the descriptions with none at the same place to `apart`."""
    true = {tuple(one["place"]): one for one in exact}
    for mine in seen:
        other = true.pop(tuple(mine["place"]), None)
        counts["description", "right" if other else "more"] += 1
        if other is None:
            apart.append(f"{name}: one at {mine['place']} only in the browser's picture ({mine['name']})")
            continue
        for part in PARTS:
            a, b = mine[part], other[part]
            verdict = "neither" if a is None and b is None else "unread" if a is None else "more" if b is None else "right" if a == b else "wrong"
            if part == "at_edge" and (mine["name"] is None) != (other["name"] is None) and mine["stats"] is None:
                verdict = "unread"  # where nothing says how wide the box is, it counts as at the edge
            counts[part, verdict] += 1
            if verdict == "wrong":
                wrong.append(f"{name}: {part} {a}, where the capture has {b} (the description at {mine['place']})")
    for place, one in true.items():
        counts["description", "unread"] += 1
        apart.append(f"{name}: one at {list(place)} only in the capture ({one['name']})")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("folder", type=Path)
    parser.add_argument("--against", type=Path, help="LeafPeek's own captures of the same moments")
    parser.add_argument("--names", default="*.png", help="which files of the folder are the pictures to read")
    parser.add_argument("--replace", nargs=2, default=("", ""), metavar=("THIS", "BY"), help="makes a capture's file name from a picture's")
    parser.add_argument("--out", type=Path, help="where to write the readings, one line of JSON for each picture")
    parser.add_argument("--font-set", choices=("windows", "crossover"), default="windows", help="the letters of the computer the game runs on")
    options = parser.parse_args()
    here, used = Path(__file__).resolve().parents[1], Path(leafpeek.__file__).resolve().parents[1]
    if used != here:
        raise SystemExit(f"this would test the LeafPeek in {used}, not the one beside this command; set PYTHONPATH to {here}")
    paths, taken = sorted(options.folder.glob(options.names)), times(options.folder)
    if not paths:
        raise SystemExit(f"no {options.names} in {options.folder}")

    def capture(path: Path) -> Path:
        return options.against / (path.name.replace(*options.replace) if options.replace[0] else path.name)

    if options.against and not any(capture(path).exists() and capture(path).resolve() != path.resolve() for path in paths):
        raise SystemExit(f"no capture in {options.against} belongs to a picture in {options.folder}; see --replace")
    lines, totals, counts, wrong, apart, alone = [], Counter(), Counter(), [], [], 0
    for path in paths:
        reason, found = read(path, True, options.font_set)
        lines.append({"file": path.name, "time": taken.get(path.name), "reason": reason, "descriptions": found})
        totals["pictures"] += 1
        totals[f"pictures {reason}" if reason else "pictures read"] += 1
        totals["descriptions"] += len(found)
        for part, what in (("name", "names"), ("stats", "stats and slots"), ("requirements", "equipment read whole")):
            totals[what] += sum(one[part] is not None for one in found)
        if options.against:
            if (other := capture(path)).exists():
                theirs, exact = read(other, False, options.font_set)
                totals["pairs where one of the two is covered"] += (reason in descriptions.UNSEEN) != (theirs in descriptions.UNSEEN)
                compared(path.name, found, exact, counts, wrong, apart)
            else:
                alone += 1
    if options.out:
        options.out.write_text("".join(json.dumps(line) + "\n" for line in lines), encoding="utf-8", newline="\n")
    print(", ".join(f"{what} {n}" for what, n in totals.items()))
    if options.against:
        print(report(counts) + (f"\n{alone} pictures without a capture" if alone else ""))
        print("\n".join(["descriptions without one at the same place in the other picture:", *apart]) if apart else "every description has its pair")
        if not counts["description", "right"]:
            print("no description was compared, so this shows nothing")
            return 1
        print("\n".join(wrong) or "nothing wrong")
    return 1 if wrong else 0


if __name__ == "__main__":
    raise SystemExit(main())
