"""How well the EXP, meso and item messages are read from a browser's pictures (the 2026-12-18 work item on gain messages from a
browser's pictures).

Give it a folder of pictures kept from `leafpeek browser-share` (numbered PNGs, and `pictures.json` with each one's time, as kept
on 2026-12-18). Each picture is read as the engine reads a browser's picture of a doubled interface, with the windows letters. It
prints:
- how many line places end in a bracket, and how many of them are read, by kind and by strength;
- every item read, with picture, place, name and count, to be checked by eye (item names only: no player's name is printed);
- how long reading the message area takes, the first picture apart, as that one draws the item names;
- what the `gains` helper tells over the pictures at their own times, and how far the status bar's EXP rose.

It writes only inside the folder it is given: `gain-reads.json`, and with `--sheets` pictures of the white lines it did not read as
EXP or mesos, labelled with what it read, in `gain-sheets/`. Those show the game's own picture and stay in the data folder.

    .venv/bin/python tools/measure_browser_gains.py FOLDER [--sheets]
"""

from __future__ import annotations

import argparse
import contextlib
import json
import time
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

import cv2
import numpy as np

from leafpeek import extend
from leafpeek.builtin import gain_messages, status_bar
from leafpeek.builtin.gain_messages import LINES, PITCH, ROWS, GainLines
from leafpeek.engine.analysis import analyse, corner, interface
from leafpeek.helpers.gains import Gains

EXTENSIONS = (status_bar.EXTENSION, gain_messages.EXTENSION)
FONT_SET = "windows"


def pictures(folder: Path) -> list[tuple[str, float, Path]]:
    """The kept pictures in order: their number, when they arrived, and their file."""
    times = {f"{p['number']:06d}": p["at"] for p in json.loads((folder / "pictures.json").read_text(encoding="utf-8"))}
    return [(path.stem, times[path.stem], path) for path in sorted(folder.glob("0*.png")) if path.stem in times]


def message_area(pixels: np.ndarray) -> tuple[np.ndarray | None, int | None]:
    """The message area at the interface's normal size, as the reader sees it, and the status bar's EXP; or None for either."""
    areas: dict = {}
    found = analyse(pixels, EXTENSIONS, areas, browser=True, font_set=FONT_SET)
    exp = found["exp"].value if "exp" in found else None
    area = areas.get("gain_lines")
    if area is None:
        return None, exp
    x, y = corner(area)
    return interface(pixels, area)[y:y + area.height // area.scale, x:x + area.width // area.scale], exp


@contextlib.contextmanager
def as_browser():
    """Reading as the engine does for a browser's picture with the windows letters."""
    browser, letters = extend._BROWSER.set(True), extend._FONT_SET.set(FONT_SET)
    try:
        yield
    finally:
        extend._FONT_SET.reset(letters)
        extend._BROWSER.reset(browser)


def bracket_strength(line: np.ndarray) -> float | None:
    """How strong the line's last bracket is, or None when nothing like a bracket with its shadow ends the line."""
    with as_browser():
        letters = gain_messages.font()
        bracket = letters.draw(")", width=gain_messages.WIDTH, start=gain_messages.WIDTH - letters.advance(")"))
    light = line[..., 1:].min(axis=-1)
    shadow = gain_messages._shadow(bracket)
    level = float(light[bracket].mean())
    return None if level < 60 or light[shadow].mean() > level - 40 else level / 255


def read_area(area: np.ndarray) -> tuple[dict, float]:
    """The reader's values for one area, read as from a browser with the windows letters, and the seconds it took."""
    with as_browser():
        began = time.perf_counter()
        found = GainLines().read(area)
        return found, time.perf_counter() - began


class _Value:
    def __init__(self, value, at: float) -> None:
        self.value, self.read_at, self.visible = value, at, True


@dataclass
class Measured:
    rows: list[dict] = field(default_factory=list)  # each line place ending in a bracket: picture, place, level, colour, read
    seconds: list[float] = field(default_factory=list)  # reading each picture's message area, in order
    told: Counter = field(default_factory=Counter)  # what the helper told: events by kind, and EXP, mesos and items summed
    exp_rise: int = 0  # how far the status bar's EXP rose, summed over the pictures

    def items(self) -> list[tuple[str, int, str, int]]:
        """Each item read: picture, place, name, count."""
        return [(r["picture"], r["place"], r["read"][2], r["read"][1]) for r in self.rows if r["read"] and r["read"][0] == "item"]

    def exp_pairs(self) -> Counter:
        """EXP and party EXP amounts read one above the other in a picture."""
        at = {(r["picture"], r["place"]): r["read"] for r in self.rows if r["read"]}
        return Counter((read[1], at[(picture, place - 1)][1]) for (picture, place), read in at.items()
                       if read[0] == "exp" and at.get((picture, place - 1), [None])[0] == "party_exp")


def measure(folder: Path, out: Path | None = None) -> Measured:
    """Reads every kept picture in the folder in order, and writes `gain-reads.json` in `out`, when given."""
    measured, exps, helper = Measured(), [], Gains()

    def emit(kind: str, **values) -> None:
        measured.told[kind] += 1
        if kind == "mesos_gained":
            measured.told["mesos"] += values["amount"]
        elif kind == "exp_received":
            measured.told["exp"] += values["amount"]
        elif kind == "item_gained":
            measured.told["items"] += values["count"]

    for number, at, path in pictures(folder):
        area, exp = message_area(cv2.imread(str(path)))
        exps.append(exp)
        if area is None:
            continue
        found, took = read_area(area)
        measured.seconds.append(took)
        lines = found["gain_lines"].value
        helper.on_observation([], {"gain_lines": _Value(lines, at)}, emit)
        pixels = area.astype(float)
        for place, top in enumerate(range(PITCH * (LINES - 1), -1, -PITCH)):
            line = pixels[top:top + ROWS]
            level = bracket_strength(line)
            if level is None:
                continue
            read = lines[place]
            colour = "yellow" if line[..., 0].mean() < 0.6 * line[..., 1:].min(axis=-1).mean() else "white"
            measured.rows.append({"picture": number, "place": place, "level": round(level, 2), "colour": colour,
                                  "read": None if read is None else [read.kind, read.amount, read.item, read.category]})
    measured.exp_rise = sum(max(0, b - a) for a, b in zip(exps, exps[1:]) if a is not None and b is not None)
    if out is not None:
        (out / "gain-reads.json").write_text(json.dumps(measured.rows, indent=1), encoding="utf-8", newline="\n")
    return measured


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("folder", type=Path)
    parser.add_argument("--sheets", action="store_true", help="write labelled pictures of the white lines not read as EXP or mesos")
    options = parser.parse_args()
    measured = measure(options.folder, options.folder)
    rows = measured.rows
    kinds = Counter(r["read"][0] if r["read"] else ("unread" if r["level"] >= 0.6 else "unread, fainter than 0.6") for r in rows)
    print(f"pictures with the message area {len(measured.seconds)}, line places ending in a bracket {len(rows)}")
    for kind, n in kinds.most_common():
        print(f"  {n:5d}  {kind}")
    print("items read (picture/place: count x name):")
    for picture, place, name, count in measured.items():
        print(f"  {picture}/{place}: {count} x {name}")
    print("EXP and party EXP read one above the other:", dict(measured.exp_pairs()))
    if measured.seconds:
        later = np.array(measured.seconds[1:] or measured.seconds) * 1000
        print(f"reading the area: first picture {measured.seconds[0] * 1000:.0f} ms; the rest median {np.median(later):.1f} ms,"
              f" 95 % {np.percentile(later, 95):.1f} ms, most {later.max():.1f} ms")
    print(f"status bar's EXP rose {measured.exp_rise}; the helper told {dict(measured.told)}")
    if options.sheets:
        write_sheets(options.folder, rows)


def write_sheets(folder: Path, rows: list[dict]) -> None:
    """Pictures of the white lines at strength 0.6 or more not read as EXP or mesos, 20 to a sheet, each labelled with its read."""
    out = folder / "gain-sheets"
    out.mkdir(exist_ok=True)
    chosen = [r for r in rows if r["colour"] == "white" and r["level"] >= 0.6 and (not r["read"] or r["read"][0] == "item")]
    for sheet in range(0, len(chosen), 20):
        parts = []
        for r in chosen[sheet:sheet + 20]:
            area, _ = message_area(cv2.imread(str(folder / f"{r['picture']}.png")))
            top = PITCH * (LINES - 1) - PITCH * r["place"]
            part = cv2.resize(area[max(0, top - 1):top + ROWS + 1], None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST)
            label = np.zeros((16, part.shape[1], 3), np.uint8)
            text = f"{r['picture']}/{r['place']} {r['level']:.2f}: " + (f"{r['read'][1]} x {r['read'][2]}" if r["read"] else "-")
            cv2.putText(label, text, (2, 12), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 255, 0), 1)
            parts += [label, part]
        cv2.imwrite(str(out / f"sheet-{sheet // 20:02d}.png"), np.vstack(parts))
    print(f"{len(chosen)} lines in {out}")


if __name__ == "__main__":
    main()
