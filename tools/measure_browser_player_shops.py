"""How well player shops are read from a browser's pictures (work item
2026-12-19-player-shops-read-them-from-a-browser-s-screen-sharing-at-double-size).

Give it a folder of whole pictures (PNG) as a browser shared them. Each is read as the engine reads a browser's picture. For each it
writes one line of JSON: the file, its time (from a `pictures.jsonl` in the folder with a "file" and a "time" on each line, else null),
whether a player's shop was found, its rows (item, count, per bundle, price, sold; null for one not read), what is said of the unread
ones, the scroll bar's place, whether the list's first and last rows are in sight (with the place at 0 and both in sight, the list is
too short to scroll), whether the title and the seller were read, and whether the shop is the player's own. **No seller, title or
character's name is ever written or printed**, since they are other players' names.

With `--against`, a folder of LeafPeek's own captures of the same moments, it compares the two part by part: right, unread (only the
capture has it), wrong, and more (only the browser's picture has it). Every wrong row is printed, and for a wrong title or seller only
the file. The exit code is 1 when anything was wrong. It may be the same folder: a capture has the picture's file name, or, where the
names differ, `--names` says which files are the browser's and `--replace` how a capture's name is made from a picture's, such as
`--names "*-share.png" --replace share exact`. With `--own-capture` the folder itself holds own captures.

    .venv/bin/python tools/measure_browser_player_shops.py FOLDER [--against FOLDER] [--out FILE] [--font-set windows|crossover]
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import cv2

from leafpeek.builtin import player_shop, status_bar
from leafpeek.builtin.player_shop import PlayerShop
from leafpeek.engine.analysis import analyse
from leafpeek.plugin import same_name

EXTENSIONS = (status_bar.EXTENSION, player_shop.EXTENSION)


def read(path: Path, browser: bool, font_set: str) -> tuple[PlayerShop | None, bool | None]:
    """The shop in one picture, and whether it is the player's own (None when either name is not read)."""
    pixels = cv2.imread(str(path))
    if pixels is None:
        raise SystemExit(f"{path} is not a picture")
    found = analyse(pixels, EXTENSIONS, browser=browser, font_set=font_set)
    shop = found["player_shop"].value
    return shop, None if shop is None else same_name(shop.seller, found["character_name_folded"].value)


def row(found: player_shop.PlayerShopRow | None) -> list | None:
    return None if found is None else [found.name, found.count, found.per_bundle, found.price, found.sold]


def times(folder: Path) -> dict[str, float]:
    """When each picture was taken, where the folder says."""
    listed = folder / "pictures.jsonl"
    lines = [json.loads(line) for line in listed.read_text(encoding="utf-8").splitlines() if line.strip()] if listed.exists() else []
    return {line["file"]: line["time"] for line in lines if "file" in line and "time" in line}


def told(name: str, time: float | None, shop: PlayerShop | None, own: bool | None) -> dict[str, Any]:
    """What may be written of a reading: everything but the names of players and what they wrote."""
    if shop is None:
        return {"file": name, "time": time, "shop": False}
    return {"file": name, "time": time, "shop": True, "rows": [row(r) for r in shop.rows], "covered": list(shop.covered), "scroll": shop.scroll_position,
            "first_row_visible": shop.first_row_visible, "last_row_visible": shop.last_row_visible,
            "title_read": shop.title is not None, "seller_read": shop.seller is not None, "own": own}


def compared(name: str, seen: PlayerShop | None, exact: PlayerShop | None, counts: Counter, wrong: list[str]) -> None:
    """Adds one picture's parts to `counts`, and what is wrong to `wrong`, without any player's words."""
    def part(kind: str, mine: Any, true: Any, say: str) -> None:
        verdict = "neither" if mine is None and true is None else "unread" if mine is None else "more" if true is None else "right" if mine == true else "wrong"
        counts[kind, verdict] += 1
        if verdict == "wrong":
            wrong.append(f"{name}: {say}")

    part("window", seen and True, exact and True, "")
    if seen is None or exact is None:
        return
    if len(seen.rows) != len(exact.rows):
        counts["list", "wrong"] += 1
        wrong.append(f"{name}: {len(seen.rows)} rows, where the capture has {len(exact.rows)} (the list may have changed between the two)")
    for n, (mine, true) in enumerate(zip(seen.rows, exact.rows)):
        part("rows", row(mine), row(true), f"row {n + 1}: {row(mine)}, where the capture has {row(true)}")
    part("scroll bar", seen.scroll_position, exact.scroll_position, f"scroll bar {seen.scroll_position}, capture {exact.scroll_position}")
    part("title", seen.title, exact.title, "the title")
    part("seller", seen.seller, exact.seller, "the seller")


def report(counts: Mapping[tuple[str, str], int]) -> str:
    kinds = dict.fromkeys(kind for kind, _ in counts)
    return "\n".join(f"{kind:11}" + "".join(f"{verdict} {counts.get((kind, verdict), 0):<6}" for verdict in ("right", "unread", "wrong", "more", "neither"))
                     for kind in kinds)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("folder", type=Path)
    parser.add_argument("--against", type=Path, help="LeafPeek's own captures of the same moments")
    parser.add_argument("--names", default="*.png", help="which files of the folder are the pictures to read")
    parser.add_argument("--replace", nargs=2, default=("", ""), metavar=("THIS", "BY"), help="makes a capture's file name from a picture's")
    parser.add_argument("--out", type=Path, help="where to write the readings, one line of JSON for each picture")
    parser.add_argument("--font-set", choices=("windows", "crossover"), default="windows", help="the letters of the computer the game runs on")
    parser.add_argument("--own-capture", action="store_true", help="the folder holds LeafPeek's own captures, not a browser's pictures")
    options = parser.parse_args()
    paths, taken = sorted(options.folder.glob(options.names)), times(options.folder)
    if not paths:
        raise SystemExit(f"no {options.names} in {options.folder}")

    def capture(path: Path) -> Path:
        return options.against / (path.name.replace(*options.replace) if options.replace[0] else path.name)

    if options.against and not any(capture(path).exists() and capture(path).resolve() != path.resolve() for path in paths):
        raise SystemExit(f"no capture in {options.against} belongs to a picture in {options.folder}; see --replace")
    lines, counts, wrong, totals, alone = [], Counter(), [], Counter(), 0
    for path in paths:
        shop, own = read(path, not options.own_capture, options.font_set)
        lines.append(told(path.name, taken.get(path.name), shop, own))
        totals["pictures"] += 1
        if shop is not None:
            totals["with a player's shop"] += 1
            totals["rows read"] += sum(r is not None for r in shop.rows)
            totals["rows not read"] += sum(r is None for r in shop.rows)
            for said, what in ((shop.title, "titles"), (shop.seller, "sellers"), (shop.scroll_position, "scroll bars")):
                totals[f"{what} read"] += said is not None
            totals["the player's own shop"] += own is True
        if options.against:
            if (other := capture(path)).exists():
                compared(path.name, shop, read(other, False, options.font_set)[0], counts, wrong)
            else:
                alone += 1
    if options.out:
        options.out.write_text("".join(json.dumps(line) + "\n" for line in lines), encoding="utf-8", newline="\n")
    print(", ".join(f"{what} {n}" for what, n in totals.items()))
    if options.against:
        print(report(counts) + (f"\n{alone} pictures without a capture" if alone else ""))
        print("\n".join(wrong) or "nothing wrong")
    return 1 if wrong else 0


if __name__ == "__main__":
    raise SystemExit(main())
