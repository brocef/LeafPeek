"""How well the status bar can be read from pictures like those a browser shares (docs/findings-browser-pictures.md).

Chrome shares windows as NV12: brightness for every pixel, colour once per 2 x 2 block, in BT.709's reduced ("limited") range. This turns recorded pictures into
such pictures, with the colour blocks lined up with the game's doubled pixels or one pixel off, and reads the status bar from them three ways:

- today's readers, unchanged;
- after a repair: the game's doubled pixels are found by brightness alone, and each is rebuilt from its 2 x 2 block (brightness exact, colour averaged);
- after the repair, with brightness alone deciding which pixels are lettering, at a limit given here (patched in only while measuring).

Written before the package's own readers told numbers and level tiles by brightness (`status_bar.brightness`); they now do, so the first two
ways already include that. The third differs in its limits, in having no colour test for level digits, and in not clearing the EXP bar's
bright edge from the numbers' ink.

A value counts as right when it equals what today's readers read from the original picture. Whole pictures stay in the data folder; only numbers are printed.

    .venv/bin/python tools/measure_tolerant_reading.py RECORDING [RECORDING ...] [--every 10]
"""

from __future__ import annotations

import argparse
import contextlib
from collections import Counter

import numpy as np

from leafpeek.builtin import status_bar
from leafpeek.engine.analysis import analyse
from leafpeek.engine.glyphs import columns
from leafpeek.engine.loop import BUILT_IN_EXTENSIONS
from leafpeek.frames import data, recording
from leafpeek.frames.replay import load_pixels

VALUES = ("level", "exp", "exp_percent", "hp", "mp", "character_name", "job")
TO_YUV = np.array([[0.2126, 0.7152, 0.0722], [-0.1146, -0.3854, 0.5], [0.5, -0.4542, -0.0458]])  # BT.709, from red-green-blue
FROM_YUV = np.linalg.inv(TO_YUV)


def to_yuv(bgr: np.ndarray) -> np.ndarray:
    return (bgr[..., ::-1].astype(np.float64) / 255) @ TO_YUV.T


def from_yuv(yuv: np.ndarray) -> np.ndarray:
    return np.clip(np.round((yuv @ FROM_YUV.T) * 255), 0, 255).astype(np.uint8)[..., ::-1]


def browser_like(bgr: np.ndarray, down: int = 0, across: int = 0) -> np.ndarray:
    """As NV12 in BT.709 limited range: brightness kept per pixel in 219 steps, colour averaged over 2 x 2 blocks that start `down` and `across` pixels in."""
    # Chrome takes the colour of a block's left column only, as `tests/chrome_like.py` does. The average stays here because the numbers in
    # docs/findings-browser-pictures.md were measured with it; new measurements should use the tests' helper.
    yuv = to_yuv(bgr)
    y = np.round(16 + 219 * yuv[..., 0])
    height, width = y.shape
    colour = []
    for plane in (yuv[..., 1], yuv[..., 2]):
        padded = np.pad(128 + 224 * plane, ((down, (down + height) % 2), (across, (across + width) % 2)), mode="edge")
        blocks = padded.reshape(padded.shape[0] // 2, 2, padded.shape[1] // 2, 2).mean(axis=(1, 3)).round()
        colour.append(np.repeat(np.repeat(blocks, 2, 0), 2, 1)[down:down + height, across:across + width])
    return from_yuv(np.stack([(y - 16) / 219, (colour[0] - 128) / 224, (colour[1] - 128) / 224], -1))


def repaired(bgr: np.ndarray) -> np.ndarray:
    """The game's pixels at the size the core reads: the doubled pixels found by brightness alone (the calibration), each rebuilt from its 2 x 2 block."""
    luma = to_yuv(bgr)[..., 0]
    height = luma.shape[0]
    bar = luma[height - 48 - height % 2:]  # the status bar, starting at an even row so that its phase is the picture's

    def repeats(down: int, across: int) -> float:
        """How often a block of 2 x 2 starting there has one brightness."""
        block = bar[down:, across:]
        block = block[:block.shape[0] // 2 * 2, :block.shape[1] // 2 * 2].reshape(block.shape[0] // 2, 2, block.shape[1] // 2, 2)
        return float((block.max(axis=(1, 3)) - block.min(axis=(1, 3)) < 0.01).mean())

    best = max(((d, a) for d in (0, 1) for a in (0, 1)), key=lambda s: repeats(*s))
    down, across = best
    part = bgr[down:, across:]
    part = part[:part.shape[0] // 2 * 2, :part.shape[1] // 2 * 2].astype(np.float64)
    return np.round(part.reshape(part.shape[0] // 2, 2, part.shape[1] // 2, 2, 3).mean(axis=(1, 3))).astype(np.uint8)


_luma = status_bar.brightness


@contextlib.contextmanager
def brightness_lettering(threshold: float):
    """Numbers and level tiles decided by brightness alone, at the given limit, only while measuring."""
    number_ink, level_tiles = status_bar.number_ink, status_bar.level_tiles

    def tiles(area: np.ndarray) -> list[np.ndarray]:
        """As status_bar.level_tiles, but with digits told by brightness alone."""
        if columns(_luma(area) > 100) != [(0, 11), (12, 23)]:
            return []
        white = _luma(area) > threshold
        return [white[:, 0:11], white[:, 12:23]]

    status_bar.number_ink = lambda area: _luma(area) > threshold
    status_bar.level_tiles = tiles
    try:
        yield
    finally:
        status_bar.number_ink, status_bar.level_tiles = number_ink, level_tiles


def values(pixels: np.ndarray) -> dict[str, object]:
    readings = analyse(pixels, BUILT_IN_EXTENSIONS)
    return {name: readings[name].value for name in VALUES}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("recordings", nargs="+")
    parser.add_argument("--every", type=int, default=10, help="use every n-th picture (default 10)")
    parser.add_argument("--threshold", type=float, nargs="+", default=[150, 180, 210], help="brightness thresholds to try for lettering")
    args = parser.parse_args()
    tally: dict[str, Counter] = {}
    pictures = 0
    for name in args.recordings:
        path = data.recording_path(name)
        frames = [e for e in recording.read_entries(path) if e.get("type") == "frame"][::args.every]
        for entry in frames:
            original = load_pixels(path, entry)
            if original.shape[0] < 1440:
                continue
            truth = values(original)
            if all(v is None for v in truth.values()):
                continue
            pictures += 1
            kinds = {}
            for offset, (down, across) in {"lined up": (0, 0), "one pixel off": (1, 1)}.items():
                shared = browser_like(original, down, across)
                kinds[f"{offset}: today's readers"] = lambda p=shared: values(p)
                fixed = repaired(shared)
                kinds[f"{offset}: repaired"] = lambda p=fixed: values(p)
                for threshold in args.threshold:
                    def lettering(p=fixed, t=threshold):
                        with brightness_lettering(t):
                            return values(p)
                    kinds[f"{offset}: repaired, brightness > {threshold:g}"] = lettering
            for kind, read in kinds.items():
                found = read()
                counts = tally.setdefault(kind, Counter())
                for value in VALUES:
                    if truth[value] is None:
                        continue
                    counts[value, "right" if found[value] == truth[value] else "not read" if found[value] is None else "wrong"] += 1
        print(f"{name}: {len(frames)} pictures looked at", flush=True)
    print(f"\n{pictures} pictures at 2560 x 1440 or more with something read in the original\n")
    print(f"| Picture | {' | '.join(VALUES)} |\n|---|{'---|' * len(VALUES)}")
    for kind, counts in tally.items():
        cells = []
        for value in VALUES:
            total = sum(counts[value, r] for r in ("right", "wrong", "not read"))
            cells.append(f"{counts[value, 'right'] / total:.0%} right, {counts[value, 'wrong'] / total:.0%} wrong" if total else "—")
        print(f"| {kind} | {' | '.join(cells)} |")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
