"""Measures where the game lays out its interface and how much it enlarges it (findings question 4).

    .venv/bin/python tools/investigate/layout_measure.py RECORDING --one-x RECORDING:FRAME

The status bar's fixed artwork (the "LV." badge and the HP, MP and EXP labels) is cut from a 1× frame, 1366 × 768,
and found again in frames of RECORDING at a range of scales. A straight line through where the pieces were found gives
the scale and position of the 1024 × 768 interface area. Every fourth frame is measured, and a line is printed whenever the
layout changes, with each resolution and UI Size that design section 6.2 predicts there, in a window or in full screen.
Nothing cut from a frame is saved.
"""

from __future__ import annotations

import argparse
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import cv2
import numpy as np

from leafpeek.frames import data, recording
from leafpeek.platform.mac.windows import GAME_SIZES

AREA_WIDTH, AREA_HEIGHT = 1024, 768  # the interface area at 1× (design section 6.2)
# The artwork's places in a 1366 × 768 frame: x, y, width, height.
ANCHORS = {"LV.": (293, 741, 27, 19), "HP": (500, 736, 18, 13), "MP": (609, 736, 20, 13), "EXP": (722, 736, 24, 13)}
SCALES = np.arange(0.9, 2.3, 0.02)
MATCHED = 0.8  # normalised cross-correlation at or above this counts as found
EVERY = 4  # one frame in this many is measured, since one takes most of a second
SCALE_NEAR, PLACE_NEAR = 0.005, 4  # how far a measurement may be from a prediction that fits it; places in pixels
MOVED = 0.9  # pixels; a layout that moved by this much is another one, so that a shift by one pixel shows (findings question 3)
FEWEST_FRAMES = 4  # a window size seen in fewer frames is the window animating (part 1), not a setting


@dataclass(frozen=True)
class Layout:
    scale: float
    x: float  # where the interface area's left edge is in the frame
    y: float  # where its top edge is
    score: float  # the worst match among the pieces found
    found: tuple[str, ...]


def enlarge(picture: np.ndarray, scale: float) -> np.ndarray:
    return picture if scale == 1 else cv2.resize(picture, None, fx=scale, fy=scale, interpolation=cv2.INTER_LINEAR)


def cut(frame: np.ndarray, place: tuple[int, int, int, int]) -> np.ndarray:
    x, y, w, h = place
    return frame[y:y + h, x:x + w]


def _best(region: np.ndarray, piece: np.ndarray, scales: np.ndarray) -> tuple[float, float, tuple[int, int]]:
    best = (-1.0, 1.0, (0, 0))
    for scale in scales:
        drawn = enlarge(piece, float(scale))
        if drawn.shape[0] > region.shape[0] or drawn.shape[1] > region.shape[1]:
            continue
        _, score, _, at = cv2.minMaxLoc(cv2.matchTemplate(region, drawn, cv2.TM_CCOEFF_NORMED))
        if score > best[0]:
            best = (float(score), float(scale), at)
    return best


def measure(frame: np.ndarray, one_x: np.ndarray, anchors: dict[str, tuple[int, int, int, int]] = ANCHORS) -> Layout | None:
    """The interface area's scale and position in a frame, or None when too little of the status bar is found."""
    frame, one_x = (cv2.cvtColor(picture, cv2.COLOR_BGR2GRAY) for picture in (frame, one_x))
    top = frame.shape[0] * 3 // 4
    region = frame[top:]
    # The scale is first taken from the widest pieces together, then each piece is searched near it.
    first = max((_best(region, cut(one_x, place), SCALES) for place in anchors.values()), key=lambda found: found[0])
    near = np.arange(first[1] - 0.04, first[1] + 0.041, 0.01)
    left, above = (one_x.shape[1] - AREA_WIDTH) / 2, one_x.shape[0] - AREA_HEIGHT
    places, scores = {}, {}
    for name, place in anchors.items():
        score, _, at = _best(region, cut(one_x, place), near)
        if score >= MATCHED:
            places[name] = (place[0] - left, place[1] - above, at[0], at[1] + top)
            scores[name] = score
    if len(places) < 2:
        return None
    points = np.array(list(places.values()), dtype=float)
    if np.ptp(points[:, 0]) == 0:
        return None
    scale, x = np.polyfit(points[:, 0], points[:, 2], 1)  # the pieces are in a row, so only x gives the scale
    y = float(np.mean(points[:, 3] - scale * points[:, 1]))
    return Layout(float(scale), float(x), y, min(scores.values()), tuple(places))


def predicted(width: int, height: int, ui_size: str, resolution: tuple[int, int] | None = None) -> Layout:
    """Design section 6.2, for a frame's size and the game's resolution (the frame's own size when not given, as in a window).

    In full screen the game's picture is stretched to the frame, keeping its shape, and centred. Default enlarges the interface by
    the resolution's height ÷ 768, never below 1×, and by the stretch; Ideal goes in whole steps by the stretched picture's height."""
    across, down = resolution or (width, height)
    stretch = min(width / across, height / down)
    tall = down * stretch
    scale = stretch * max(1.0, down / AREA_HEIGHT) if ui_size == "default" else (2.0 if tall >= 1440 else 1.0)
    return Layout(scale, (width - AREA_WIDTH * scale) / 2, (height + tall) / 2 - AREA_HEIGHT * scale, 1.0, ())


def _near(one: Layout, other: Layout, pixels: float) -> bool:
    return abs(one.scale - other.scale) <= SCALE_NEAR and max(abs(one.x - other.x), abs(one.y - other.y)) <= pixels


def fitting(found: Layout, width: int, height: int) -> list[str]:
    """Every resolution and UI Size whose prediction is near what was found, with the predicted scale. Some cannot be told apart."""
    names = []
    for size in GAME_SIZES:
        if size[0] > width or size[1] > height:
            continue
        full_screen = "" if size == (width, height) else " full screen"
        for ui_size in ("default", "ideal"):
            want = predicted(width, height, ui_size, size)
            if _near(found, want, PLACE_NEAR):
                names.append(f"{size[0]} × {size[1]}{full_screen}, {ui_size.capitalize()}: {want.scale:.4f}")
    return names


def layouts(path: Path, frames: list[dict[str, Any]], one_x: np.ndarray) -> Iterator[tuple[dict[str, Any], Layout | None]]:
    """The first frame entry of each layout among frames of one size, and the layout (None when the status bar is not found)."""
    last: list[Layout | None] = []
    for entry in frames[::EVERY]:
        found = measure(cv2.imread(str(path / entry["file"])), one_x)
        if last and (found is last[0] or (found and last[0] and _near(found, last[0], MOVED))):
            continue
        last = [found]
        yield entry, found


def groups(path: Path) -> Iterator[tuple[str, dict[str, Any], tuple[int, int], list[dict[str, Any]]]]:
    """(step, its settings, drawing size, frame entries) for each step and drawing size, without discarded steps."""
    entries = list(recording.read_entries(path))
    discarded = {(e["id"], e["attempt"]) for e in entries if e["type"] == "step_end" and e["discarded"]}
    found: dict[tuple, list[dict[str, Any]]] = {}
    settings: dict[str, dict[str, Any]] = {}
    step: tuple[str, int] | None = None
    for e in entries:
        if e["type"] == "step":
            step = (e["id"], e["attempt"])
            settings[e["id"]] = e["settings"]
        elif e["type"] == "step_end":
            step = None
        elif e["type"] == "frame" and "file" in e and step not in discarded:
            found.setdefault((step[0] if step else "", e["drawing"]["width"], e["drawing"]["height"]), []).append(e)
    for (name, width, height), frames in found.items():
        if len(frames) >= FEWEST_FRAMES:
            yield name, settings.get(name, {}), (width, height), frames


def read_frame(text: str) -> np.ndarray:
    """A frame named as RECORDING:FRAME, such as example-20261202-142230:000041."""
    name, _, number = text.rpartition(":")
    path = data.recording_path(name) / "frames" / f"{number}.png"
    picture = cv2.imread(str(path))
    if picture is None:
        raise SystemExit(f"error: no frame at {path}")
    return picture


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("recording")
    parser.add_argument("--one-x", required=True, metavar="RECORDING:FRAME", help="a 1366 × 768 frame with a clear status bar")
    args = parser.parse_args()
    one_x = read_frame(args.one_x)
    path = data.recording_path(args.recording)
    print("step | frame size | frame | scale | area's left, top | worst match | what fits, with its predicted scale")
    for name, _, (width, height), frames in groups(path):
        for entry, found in layouts(path, frames, one_x):
            seen = (f"{found.scale:.4f} | {found.x:.1f}, {found.y:.1f} | {found.score:.3f} | "
                    f"{'; '.join(fitting(found, width, height)) or 'nothing'}" if found else "status bar not found | | |")
            print(f"{name or '-'} | {width} × {height} | {entry['file']} | {seen}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
