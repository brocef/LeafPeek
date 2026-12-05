"""`leafpeek build-templates`: the status bar's number templates and labels, from labelled frames (design section 10).

The frames must be sharp, at 1×, and labelled. The status bar must be where section 6.2 puts it in the first one, to the pixel,
because its labels ("LV.", "HP", "MP", "EXP") are cut from there.
"""

from __future__ import annotations

import argparse
import json

import cv2
import numpy as np

from leafpeek.builtin import status_bar as bar
from leafpeek.engine.glyphs import TEMPLATES, columns
from leafpeek.frames import data, labels


def spacing(pairs: dict[str, int]) -> dict[str, tuple[int, int]]:
    """Each character's empty columns before and after it, from the gap seen between pairs of characters. Only sums can be seen,
    so one character's `before` is set to 0."""
    before = {next(iter(pairs))[1]: 0}
    after: dict[str, int] = {}
    for _ in range(len(pairs)):
        for (a, b), gap in ((tuple(k), v) for k, v in pairs.items()):
            if b in before:
                after.setdefault(a, gap - before[b])
            if a in after:
                before.setdefault(b, gap - after[a])
    wrong = {k: v for k, v in pairs.items() if after.get(k[0], 99) + before.get(k[1], 99) != v}
    if wrong:
        raise ValueError(f"these gaps between characters do not agree with the others: {wrong}")
    return {c: (before.get(c, 0), after.get(c, 0)) for c in set(before) | set(after)}


def run(args: argparse.Namespace) -> int:
    shapes: dict[str, np.ndarray] = {}
    pairs: dict[str, int] = {}
    levels: dict[str, list[str]] = {}
    for number, name in enumerate(args.frames):
        recording, frame = name.split(":")
        path = data.recording_path(recording)
        pixels = cv2.imread(str(path / "frames" / f"{frame}.png"))
        values = labels.read(path)[f"frames/{frame}.png"]["values"]
        if number == 0:
            x, y = bar.expected_place(pixels.shape)
            for label, (dx, dy, w, h) in bar.LABELS.items():
                cv2.imwrite(str(TEMPLATES / f"{label}.png"), pixels[y + dy:y + dy + h, x + dx:x + dx + w])
        place = bar.StatusBar().locate(pixels)
        texts = {"hp": f"[{values['hp']}/{values['hp_max']}]", "mp": f"[{values['mp']}/{values['mp_max']}]",
                 "exp": f"{values['exp']:,}[{values['exp_percent']:.2f}%]"}
        for area, text in texts.items():
            spec = bar.StatusBar.areas[area]
            ink = bar.number_ink(pixels[place.y + spec.y:place.y + spec.y + spec.height, place.x + spec.x:place.x + spec.x + spec.width])
            runs = columns(ink)
            if len(runs) != len(text):
                raise ValueError(f"{name}: {area} shows {len(runs)} characters, but its label is {text!r}")
            for i, (c, (left, right)) in enumerate(zip(text, runs)):
                if not np.array_equal(shapes.setdefault(c, ink[:, left:right]), ink[:, left:right]):
                    raise ValueError(f"{name}: {c!r} in {area} differs from the one already seen")
                if i and pairs.setdefault(text[i - 1] + c, left - runs[i - 1][1]) != left - runs[i - 1][1]:
                    raise ValueError(f"{name}: the gap in {text[i - 1] + c!r} differs from the one already seen")
        spec = bar.StatusBar.areas["level"]
        tiles = bar.level_tiles(pixels[place.y + spec.y:place.y + spec.y + spec.height, place.x + spec.x:place.x + spec.x + spec.width])
        for c, tile in zip(str(values["level"]), tiles):
            levels[c] = ["".join("#" if p else "." for p in row) for row in tile]
    space = spacing(pairs)
    numbers = {c: {"rows": ["".join("#" if p else "." for p in row) for row in shape], "before": space[c][0], "after": space[c][1]}
               for c, shape in sorted(shapes.items())}
    for file, content in (("numbers", numbers), ("level", dict(sorted(levels.items())))):
        (TEMPLATES / f"{file}.json").write_text(json.dumps(content, indent=1) + "\n", encoding="utf-8")
    print(f"{len(numbers)} number characters and level digits {', '.join(sorted(levels))} written to {TEMPLATES}")
    return 0


def _arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("frames", nargs="+", metavar="RECORDING:FRAME", help="labelled frames, for example m0-smoke:000001")


COMMAND = ("build-templates", "Build the status bar's templates from labelled frames", _arguments, run)
