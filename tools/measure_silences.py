"""How long a player at the most gives no sign of themselves, over recordings: for "the Progression Tracker pauses by itself while the player is away".

    python tools/measure_silences.py RECORDING...

Each RECORDING is the name of a recording in the data folder, or its folder. Prints for each the longest time in seconds without each sign, and without any,
and how often the player's yellow dot was found on the open minimap. Only codes and times: no name, no map and no other text read from the game.
The recordings are only read. The signs are those of the item's spec, decision 1, but for another page of a shop."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

import cv2
import numpy as np

from leafpeek.engine.inputs import FrameInput, Observation
from leafpeek.engine.loop import Engine
from leafpeek.frames import data, pictures
from leafpeek.platform.base import GameWindow, Rect, Size

YELLOWS = (34, 238, 255), (68, 221, 255)  # blue, green, red, as `pictures.read` gives them
CORNER = 420, 330  # interface pixels from the picture's top left in which the open minimap is looked for
BREAK = 3.0  # seconds between two pictures after which the count begins again


class Recorded(FrameInput):
    def __init__(self, system: str) -> None:
        self.pictures_from = system

    def next(self, stopped):
        return None


def dots(pixels: np.ndarray, scale: int) -> list[tuple[float, float]]:
    """The middles of the yellow dots in the picture's corner, in interface pixels."""
    corner = pixels[:CORNER[1] * scale:scale, :CORNER[0] * scale:scale].astype(np.int16)
    yellow = np.logical_or.reduce([np.abs(corner - colour).max(axis=2) <= 12 for colour in YELLOWS])
    count, _, found, middles = cv2.connectedComponentsWithStats(yellow.astype(np.uint8), connectivity=8)
    return [tuple(middles[i]) for i in range(1, count) if 12 <= found[i][4] <= 60 and max(found[i][2], found[i][3]) <= 9]


def signs(old: dict, new: dict, before: set[str], after: set[str]) -> set[str]:
    """What of the newer picture is a sign, by its values and open panels against the ones before."""
    both = {name for name in old.keys() & new.keys() if old[name].visible and new[name].visible}
    found = {name for name in ("gain_lines", "map", "descriptions") if name in both and old[name].value != new[name].value}
    if "exp" in both and new["exp"].value > old["exp"].value:
        found.add("exp")
    if "mp" in both and new["mp"].value < old["mp"].value:
        found.add("mp falls")
    if (before ^ after) - {"gain_messages", "minimap", "status_bar"}:
        found.add("window")
    return found


def measure(folder: Path) -> str:
    lines = [json.loads(line) for line in (folder / "recording.jsonl").read_text(encoding="utf-8").splitlines()]
    system = next(line.get("platform", "windows") for line in lines if line["type"] == "header")
    kinds = "exp", "mp falls", "gain_lines", "map", "window", "descriptions", "dot", "any", "any but dot"
    longest, count, dotted = dict.fromkeys(kinds, 0.0), Counter(), Counter()
    engine = last = since = place = None
    seconds = 0.0
    for line in (line for line in lines if line["type"] == "frame"):
        pixels, now = pictures.read(str(folder / line["file"])), line["t"]
        if pixels is None:
            continue
        if last is None or not 0 <= now - last[0] < BREAK:
            engine, last, since, place = Engine(Recorded(system)), None, dict.fromkeys(kinds, now), None
        height, width = pixels.shape[:2]
        engine.process(Observation(now, GameWindow(1, "", "", Rect(0, 0, width, height), Size(width, height)), pixels, None))
        values, looked = engine.state._of_one_picture()
        panels, scale = set(looked.areas), max((area.scale for area in looked.areas.values()), default=1)
        seen = set() if last is None else signs(last[1], values, last[2], panels)
        yellow = dots(pixels, scale)
        dotted[min(len(yellow), 2)] += 1
        if len(yellow) == 1:
            if place is not None and max(abs(yellow[0][0] - place[0]), abs(yellow[0][1] - place[1])) >= 0.9:
                seen.add("dot")
            place = yellow[0]
        seconds += 0 if last is None else now - last[0]
        seen |= ({"any"} if seen else set()) | ({"any but dot"} if seen - {"dot"} else set())
        for kind in kinds:
            longest[kind] = max(longest[kind], now - since[kind])
            if kind in seen:
                since[kind], count[kind] = now, count[kind] + 1
        last = now, dict(values), panels
    return (f"{folder.name}: {seconds:.0f} s, {sum(dotted.values())} pictures; one dot in {dotted[1]}, none in {dotted[0]}, more in {dotted[2]}\n"
            + "\n".join(f"  {kind:13} {count[kind]:5} times, longest without {longest[kind]:6.1f} s" for kind in kinds))


def main() -> None:
    parser = argparse.ArgumentParser(description="The longest time without a sign of the player, over recordings.")
    parser.add_argument("recording", nargs="+")
    cv2.setNumThreads(1)
    for name in parser.parse_args().recording:
        print(measure(Path(data.recording_path(name))), flush=True)


if __name__ == "__main__":
    main()
