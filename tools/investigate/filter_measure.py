"""Measures whether the game's filter can be imitated by drawing 1× artwork (findings question 5).

    .venv/bin/python tools/investigate/filter_measure.py --one-x RECORDING:FRAME --plain RECORDING:FRAME --filtered RECORDING:FRAME

The three frames must show the same level and EXP: a 1× frame, then frames enlarged by the same amount with the filter
off (--plain) and on (--filtered). The "LV." badge and the EXP numbers are cut from the 1× frame, enlarged with and
without the reference project's sharpening model, and compared with the real frames. The spec's rule: the filter can be
imitated when the sharpened drawing matches the filtered frame within 0.02 of how well the plain drawing matches the
unfiltered one.
"""

from __future__ import annotations

import argparse

import cv2
import numpy as np

from layout_measure import AREA_HEIGHT, AREA_WIDTH, Layout, measure, read_frame

SHARP_SIGMA, SHARP_AMOUNT = 0.55, 1.1  # the reference project's model of the filter (level_ocr.py, glyphs.py)
MARGIN = 0.02
AREAS = {"LV. badge": (293, 741, 27, 19), "EXP numbers": (746, 736, 84, 13)}  # in a 1366 × 768 frame
SHIFTS = np.arange(-1.0, 1.01, 0.125)  # the fit is refined by up to a pixel each way


def draw(one_x: np.ndarray, layout: Layout, box: tuple[int, int, int, int], dx: float = 0.0, dy: float = 0.0,
         sharpen: bool = False) -> np.ndarray:
    """What the model says the frame shows in `box` (x, y, width, height), from the 1× frame."""
    left, above = (one_x.shape[1] - AREA_WIDTH) / 2, one_x.shape[0] - AREA_HEIGHT
    x, y, w, h = box
    s, pad = layout.scale, 8  # extra pixels around the box, so its edges are blurred with what is really there
    # Pixel centres: frame pixel i is at i + 0.5, which is 1× position (i + 0.5 - area edge) / scale + offset.
    back = np.float64([[1 / s, 0, (x - pad + 0.5 - layout.x - dx) / s + left - 0.5],
                       [0, 1 / s, (y - pad + 0.5 - layout.y - dy) / s + above - 0.5]])
    drawn = cv2.warpAffine(one_x.astype(np.float32), back, (w + 2 * pad, h + 2 * pad),
                           flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
    if sharpen:
        blurred = cv2.GaussianBlur(drawn, (0, 0), SHARP_SIGMA * s, borderType=cv2.BORDER_REPLICATE)
        drawn = np.clip(drawn + SHARP_AMOUNT * (drawn - blurred), 0, 255)
    return drawn[pad:pad + h, pad:pad + w]


def similarity(a: np.ndarray, b: np.ndarray) -> float:
    """Normalised cross-correlation: 1 for pictures that differ only in brightness and contrast."""
    a, b = a.astype(np.float64).ravel(), b.astype(np.float64).ravel()
    a, b = a - a.mean(), b - b.mean()
    size = np.sqrt((a * a).sum() * (b * b).sum())
    return float((a * b).sum() / size) if size else 0.0


def score(frame: np.ndarray, one_x: np.ndarray, layout: Layout, area: tuple[int, int, int, int], sharpen: bool) -> float:
    """How well the model matches the frame in one area, at the best position within a pixel."""
    left, above = (one_x.shape[1] - AREA_WIDTH) / 2, one_x.shape[0] - AREA_HEIGHT
    x, y, w, h = area
    s = layout.scale
    box = (round(layout.x + s * (x - left)), round(layout.y + s * (y - above)), round(s * w), round(s * h))
    real = frame[box[1]:box[1] + box[3], box[0]:box[0] + box[2]]
    if real.shape[:2] != (box[3], box[2]):
        raise ValueError("the area is partly outside the frame")
    return max(similarity(real, draw(one_x, layout, box, dx, dy, sharpen)) for dx in SHIFTS for dy in SHIFTS)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for name in ("one-x", "plain", "filtered"):
        parser.add_argument(f"--{name}", required=True, metavar="RECORDING:FRAME")
    args = parser.parse_args()
    one_x, plain, filtered = read_frame(args.one_x), read_frame(args.plain), read_frame(args.filtered)
    layout = measure(plain, one_x)
    if layout is None:
        print("error: the status bar was not found in the --plain frame")
        return 1
    print(f"scale {layout.scale:.4f}")
    print("area | plain drawing, filter off | sharpened drawing, filter on | plain drawing, filter on | can be imitated")
    for name, area in AREAS.items():
        off = score(plain, one_x, layout, area, sharpen=False)
        on = score(filtered, one_x, layout, area, sharpen=True)
        wrong = score(filtered, one_x, layout, area, sharpen=False)
        print(f"{name} | {off:.4f} | {on:.4f} | {wrong:.4f} | {'yes' if on >= off - MARGIN else 'no'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
