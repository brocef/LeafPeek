"""Measures whether the "LV." badge can be told at a scale LeafPeek does not read (work item
2026-12-18-tell-a-covered-status-bar-from-an-unsupported-display-setting). It only reads pictures and prints numbers.

    <python> tools/measure_status_bar_scales.py [--browser] [--made-default] FOLDER_OR_PICTURE ...

For every PNG picture under the paths (a recording's `frames/`, a task result, a folder of pictures) it prints one line per kind
of picture, with how many there were, and the best score of the badge enlarged to each scale the picture's size can give under
UI Size Default (smoothed, and smoothed with the filter), in the place the interface would put it there:
- "bar read": the status bar is found today (at normal size, doubled, or above a black bar);
- "covered": one of the HP, MP and EXP labels is found today, but not the badge;
- "nothing": nothing is found today; this is where the new check would run;
- "bar painted over": a copy of each picture whose bar is read, with the bottom rows replaced by the rows above them;
- "made Default": with --made-default, each 1× picture enlarged smoothly to 1920 x 1080 and 1920 x 1200 heights, as UI Size
  Default would draw it (a stand-in for real Default pictures, not one).
With --browser the pictures are read as a browser's. The best score of each kind is printed with its picture and scale, and the
time the check takes per picture.
"""

from __future__ import annotations

import argparse
import statistics
import sys
import time
from collections import defaultdict
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from leafpeek.builtin import status_bar  # noqa: E402
from leafpeek.engine.analysis import analyse  # noqa: E402
from leafpeek.frames import pictures  # noqa: E402

# Every size the game offers, windowed or as a full-screen resolution (the reference project's GAME_SIZES).
GAME_SIZES = ((800, 600), (1024, 768), (1280, 720), (1366, 768), (1920, 1080), (1920, 1200), (2560, 1440), (2560, 1600),
              (2732, 1536), (3840, 2160))


def scales(width: int, height: int) -> list[tuple[float, float, float]]:
    """Each (scale, badge x, badge y) UI Size Default can give in a picture of this size: windowed at the picture's own size, or
    in full screen at a resolution stretched by the smaller of the two ratios and centred. Scales LeafPeek reads (1, 2) are left out."""
    found = {}
    for w, h in ((width, height), *GAME_SIZES):
        if w > width or h > height:
            continue
        stretch = min(width / w, height / h)
        scale = stretch * max(1.0, h / 768)
        if abs(scale - 1) < 0.01 or abs(scale - 2) < 0.01:
            continue
        bottom = (height + h * stretch) / 2
        x = width / 2 - 512 * scale + 125 * scale
        found[round(scale, 4)] = (scale, x, bottom - 24 * scale)
    return list(found.values())


def badge(scale: float, filtered: bool) -> np.ndarray:
    label = status_bar._label("lv")
    size = (max(1, round(label.shape[1] * scale)), max(1, round(label.shape[0] * scale)))
    drawn = cv2.resize(label, size, interpolation=cv2.INTER_LINEAR).astype(np.float32)
    if filtered:  # design 6.2: the picture plus 1.1 times its difference from a copy blurred by 0.55 x scale
        blurred = cv2.GaussianBlur(drawn, (0, 0), 0.55 * scale)
        drawn = drawn + 1.1 * (drawn - blurred)
    return np.clip(drawn, 0, 255).astype(np.uint8)


def best(pixels: np.ndarray) -> tuple[float, float, str]:
    """The best score over the picture's Default scales, its scale, and whether smoothed or filtered."""
    height, width = pixels.shape[:2]
    top = (0.0, 0.0, "")
    for scale, x, y in scales(width, height):
        near = max(4, round(3 * scale))
        for filtered in (False, True):
            drawn = badge(scale, filtered)
            h, w = drawn.shape[:2]
            left, up = max(0, round(x) - near), max(0, round(y) - near)
            part = pixels[up:round(y) + h + near, left:round(x) + w + near]
            if part.shape[0] < h or part.shape[1] < w:
                continue
            score = float(cv2.minMaxLoc(cv2.matchTemplate(part, drawn, cv2.TM_CCOEFF_NORMED))[1])
            if score > top[0]:
                top = (score, scale, "filtered" if filtered else "smoothed")
    return top


def kind(pixels: np.ndarray, browser: bool) -> str:
    areas = {}
    reading = analyse(pixels, [status_bar.EXTENSION], areas, browser=browser)["level"]
    if reading.reason == "covered":
        return "covered"
    return "bar read" if any(name in areas for name in ("level_badge", "exp_text", "level")) or reading.reason != "unsupported_display_mode" else "nothing"


def main(arguments: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("paths", nargs="+")
    parser.add_argument("--browser", action="store_true")
    parser.add_argument("--made-default", action="store_true")
    given = parser.parse_args(arguments)
    files = sorted({p for path in map(Path, given.paths) for p in ([path] if path.is_file() else path.rglob("*.png"))})
    scores, times = defaultdict(list), []
    for file in files:
        pixels = pictures.read(str(file))
        if pixels is None or pixels.ndim != 3:
            continue
        what = kind(pixels, given.browser)
        started = time.perf_counter()
        scores[what].append((*best(pixels), file))
        times.append((time.perf_counter() - started) * 1000)
        if what == "bar read":
            painted = pixels.copy()
            rows = max(60, pixels.shape[0] // 12)
            painted[-rows:] = painted[-2 * rows:-rows]
            if kind(painted, given.browser) != "bar read":
                scores["bar painted over"].append((*best(painted), file))
        if given.made_default and pixels.shape[0] <= 768:
            for height in (1080, 1200):
                ratio = height / pixels.shape[0]
                made = cv2.resize(pixels, (round(pixels.shape[1] * ratio), height), interpolation=cv2.INTER_LINEAR)
                scores[f"made Default {height}"].append((*best(made), file))
    print(f"{len(files)} pictures; the check took {statistics.median(times):.2f} ms a picture (median), {max(times):.2f} at most")
    for what, found in sorted(scores.items()):
        values = sorted(score for score, *_ in found)
        top = max(found, key=lambda entry: entry[0])
        print(f"{what}: {len(found)} pictures; best {values[-1]:.3f} at {top[1]:.4f}x {top[2]} ({top[3].parent.parent.name}/{top[3].name}); "
              f"worst {values[0]:.3f}; median {statistics.median(values):.3f}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
