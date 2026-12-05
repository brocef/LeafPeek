"""Which typeface and size the game drew a word in (milestone 0, question 7).

Draws the word in each font given, at 9 to 15 pixels and without smoothing, and compares it letter by letter with an area
of a recorded frame. 1 is a perfect match. Each letter may sit one pixel from where it is expected, because text engines
round letter spacing differently. Needs Pillow, which LeafPeek itself does not use:

    uv run --no-project --with pillow --with numpy --with opencv-python-headless python tools/investigate/font_measure.py \\
        RECORDING:FRAME "Quest Helper" 1112,42,100,22 --ink dark --font "/System/Library/Fonts/Supplemental/Arial.ttf"
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path

import cv2
import numpy as np

SIZES = range(9, 16)


def ink_of(area: np.ndarray, ink: str) -> np.ndarray:
    """Which pixels of the area are text: lighter or darker than the rest, yellow, or simply different from the background."""
    grey = area.astype(float).mean(axis=2)
    if ink == "light":
        return (grey > 170).astype(np.float32)
    if ink == "dark":
        return (grey < 90).astype(np.float32)
    if ink == "yellow":
        return ((area[..., 1] > 150) & (area[..., 2] > 150) & (area[..., 0] < 110)).astype(np.float32)
    background = np.median(area.reshape(-1, 3), axis=0)
    return (np.abs(area - background).sum(axis=2) > 90).astype(np.float32)


def score(ink: np.ndarray, text: str, font_path: str, size: int) -> float:
    """How well the word drawn in this font and size matches, at the best position in the area."""
    from PIL import Image, ImageDraw, ImageFont

    font = ImageFont.truetype(font_path, size, layout_engine=ImageFont.Layout.BASIC)

    def draw(letter: str) -> np.ndarray:
        picture = Image.new("1", (40, 40))
        pen = ImageDraw.Draw(picture)
        pen.fontmode = "1"
        pen.text((8, 4), letter, 1, font=font)
        return np.array(picture).astype(np.float32)

    letters = {c: draw(c) for c in set(text) - {" "}}
    rows = np.where(sum(letters.values()).max(axis=1) > 0)[0]
    top, bottom = rows[0], rows[-1] + 1
    ink = np.pad(ink, 6)
    best = 0.0
    for y in range(ink.shape[0] - (bottom - top) + 1):
        strip = ink[y:y + bottom - top]
        for start in range(strip.shape[1]):
            position, matched, total = start, 0.0, 0.0
            for c in text:
                if c != " ":
                    columns = np.where(letters[c].max(axis=0) > 0)[0]
                    letter = letters[c][top:bottom, columns[0]:columns[-1] + 1]
                    options = []
                    for shift in (-1, 0, 1):
                        x = position + columns[0] - 8 + shift
                        if 0 <= x and x + letter.shape[1] <= strip.shape[1]:
                            there = strip[:, x:x + letter.shape[1]]
                            either = np.maximum(there, letter).sum()
                            options.append((np.minimum(there, letter).sum() / either, shift, either))
                    if not options:
                        break
                    agreement, shift, either = max(options)
                    matched, total, position = matched + agreement * either, total + either, position + shift
                position += round(font.getlength(c))
            else:
                best = max(best, float(matched / total))
    return best


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("frame", help="RECORDING:FRAME, for example m0-p2-settings-2026-12-03:000150")
    parser.add_argument("text")
    parser.add_argument("area", help="x,y,width,height around the text")
    parser.add_argument("--ink", choices=("light", "dark", "yellow", "different"), default="light")
    parser.add_argument("--font", action="append", required=True, help="a font file; may be given more than once")
    args = parser.parse_args()
    recording, number = args.frame.split(":")
    x, y, w, h = map(int, args.area.split(","))
    frame = cv2.imread(str(Path(os.environ.get("LEAFPEEK_DATA", Path.home() / "LeafPeekData")) / "recordings" / recording / "frames" / f"{number}.png"))
    ink = ink_of(frame[y:y + h, x:x + w], args.ink)
    found = sorted(((score(ink, args.text, f, s), Path(f).stem, s) for f in args.font for s in SIZES), reverse=True)
    for value, name, size in found[:4]:
        print(f"{name} {size} pixels: {value:.3f}")


if __name__ == "__main__":
    main()
