"""`leafpeek build-templates`: the status bar's number templates and labels, from labelled frames (design section 10).

The frames must be sharp, at 1×, and labelled. The status bar must be where section 6.2 puts it in the first one, to the pixel,
because its labels ("LV.", "HP", "MP", "EXP") are cut from there.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

from leafpeek.frames import pictures
from leafpeek.builtin import status_bar as bar
from leafpeek.engine.glyphs import TEMPLATES, columns
from leafpeek.extend import PanelPlace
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
        raise Refused(f"these gaps between characters do not agree with the others: {wrong}")
    return {c: (before.get(c, 0), after.get(c, 0)) for c in set(before) | set(after)}


def _rows(tile: np.ndarray) -> list[str]:
    return ["".join("#" if p else "." for p in row) for row in tile]


def add_levels(frames: list[str]) -> int:
    """Adds the level digits shown in these labelled frames to `level.json`, keeping every digit already there. A frame of a
    doubled interface (1440 or more tall, with no status bar at its own size) is halved when its level badge is an exact double. Writes nothing if anything is
    wrong: an unchecked label, a badge that does not fit the label, or a digit unlike the stored one."""
    path = TEMPLATES / "level.json"
    levels: dict[str, list[str]] = json.loads(path.read_text(encoding="utf-8"))
    added, confirmed = set(), set()
    for name in frames:
        folder, frame = _frame(name)
        label = labels.read(folder).get(f"frames/{frame}.png")
        if label is None or label["values"].get("level") is None:
            raise Refused(f"{name}: no label with the level")
        if not label["checked_by"]:
            raise Refused(f"{name}: its label has not been checked by a person")
        pixels = _picture(name, folder, frame)
        spec = bar.StatusBar.areas["level"]
        place = bar.StatusBar().locate(pixels)
        if not isinstance(place, PanelPlace) and pixels.shape[0] >= 1440:  # no bar at the frame's own size: a doubled interface?
            half = np.ascontiguousarray(pixels[::2, ::2])
            place = bar.StatusBar().locate(half)
            if not isinstance(place, PanelPlace):
                raise Refused(f"{name}: no status bar at the frame's own size, nor in the halved picture")
            x, y = place.x + spec.x, place.y + spec.y
            badge = pixels[2 * y:2 * (y + spec.height), 2 * x:2 * (x + spec.width)]
            if not np.array_equal(badge, half[y:y + spec.height, x:x + spec.width].repeat(2, 0).repeat(2, 1)):
                raise Refused(f"{name}: the level badge is not an exact double, so it cannot be halved without changing it")
            pixels = half
        if not isinstance(place, PanelPlace):
            raise Refused(f"{name}: no status bar")
        digits = str(label["values"]["level"])
        tiles = bar.level_tiles(pixels[place.y + spec.y:place.y + spec.y + spec.height, place.x + spec.x:place.x + spec.x + spec.width])
        if len(tiles) != len(digits):
            raise Refused(f"{name}: the badge shows {len(tiles)} tiles, but the label's level is {digits}")
        for c, tile in zip(digits, tiles):
            rows = _rows(tile)
            if c in levels and levels[c] != rows:
                raise Refused(f"{name}: the {c!r} differs from the one already stored")
            (confirmed if c in levels else added).add(c)
            levels[c] = rows
    path.write_text(json.dumps(dict(sorted(levels.items())), indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"level digits added: {', '.join(sorted(added)) or 'none'}; confirmed: {', '.join(sorted(confirmed - added)) or 'none'}")
    return 0


NEEDED = ("hp", "hp_max", "mp", "mp_max", "exp", "exp_percent", "level")  # the values the full build draws on


class Refused(ValueError):
    """Why the templates cannot be built from these frames; nothing has been written."""


def _frame(name: str) -> tuple[Path, str]:
    """The recording's folder and the frame's number, from RECORDING:FRAME."""
    recording, colon, frame = name.rpartition(":")
    if not colon or not recording or not frame:
        raise Refused(f"{name}: name each frame as RECORDING:FRAME, for example auto-session-20261204-105026:000123")
    return data.recording_path(recording), frame


def _picture(name: str, folder: Path, frame: str) -> np.ndarray:
    pixels = pictures.read(str(folder / "frames" / f"{frame}.png"))
    if pixels is None:
        raise Refused(f"{name}: no such frame ({folder / 'frames' / f'{frame}.png'})")
    return pixels


def run(args: argparse.Namespace) -> int:
    try:
        return add_levels(args.frames) if getattr(args, "levels_only", False) else _build(args.frames)
    except Refused as refusal:
        print(f"build-templates: {refusal}; nothing was written", file=sys.stderr)
        return 1


def _build(frames: list[str]) -> int:
    if not frames:
        raise Refused("no frames given")
    shapes: dict[str, np.ndarray] = {}
    pairs: dict[str, int] = {}
    stored: dict[str, list[str]] = json.loads((TEMPLATES / "level.json").read_text(encoding="utf-8"))
    levels = dict(stored)  # digits the frames do not show are kept (some were added with --levels-only)
    for number, name in enumerate(frames):
        path, frame = _frame(name)
        pixels = _picture(name, path, frame)
        label = labels.read(path).get(f"frames/{frame}.png")
        if label is None:
            raise Refused(f"{name}: no label")
        values = label["values"]
        missing = [value for value in NEEDED if values.get(value) is None]
        if missing:
            raise Refused(f"{name}: its label has no {', '.join(missing)}")
        if (values.get("exp_format") or "number_and_percent") != "number_and_percent":
            raise Refused(f"{name}: its label's exp_format is {values['exp_format']!r}; only frames showing the EXP number and percentage can be used")
        if number == 0:  # written at the end, once every frame has been checked
            x, y = bar.expected_place(pixels.shape)
            cut = {label: pixels[y + dy:y + dy + h, x + dx:x + dx + w] for label, (dx, dy, w, h) in bar.LABELS.items()}
        place = bar.StatusBar().locate(pixels)
        if not isinstance(place, PanelPlace):
            raise Refused(f"{name}: no status bar")
        texts = {"hp": f"[{values['hp']}/{values['hp_max']}]", "mp": f"[{values['mp']}/{values['mp_max']}]",
                 "exp": f"{values['exp']:,}[{values['exp_percent']:.2f}%]"}
        for area, text in texts.items():
            spec = bar.StatusBar.areas[area]
            ink = bar.number_ink(pixels[place.y + spec.y:place.y + spec.y + spec.height, place.x + spec.x:place.x + spec.x + spec.width])
            runs = columns(ink)
            if len(runs) != len(text):
                raise Refused(f"{name}: {area} shows {len(runs)} characters, but its label is {text!r}")
            for i, (c, (left, right)) in enumerate(zip(text, runs)):
                if not np.array_equal(shapes.setdefault(c, ink[:, left:right]), ink[:, left:right]):
                    raise Refused(f"{name}: {c!r} in {area} differs from the one already seen")
                if i and pairs.setdefault(text[i - 1] + c, left - runs[i - 1][1]) != left - runs[i - 1][1]:
                    raise Refused(f"{name}: the gap in {text[i - 1] + c!r} differs from the one already seen")
        spec = bar.StatusBar.areas["level"]
        tiles = bar.level_tiles(pixels[place.y + spec.y:place.y + spec.y + spec.height, place.x + spec.x:place.x + spec.x + spec.width])
        digits = str(values["level"])
        if len(tiles) != len(digits):
            raise Refused(f"{name}: the badge shows {len(tiles)} tiles, but the label's level is {digits}")
        for c, tile in zip(digits, tiles):
            rows = _rows(tile)
            if levels.setdefault(c, rows) != rows:
                raise Refused(f"{name}: the level digit {c!r} differs from the one {'stored' if c in stored else 'already seen'}")
    space = spacing(pairs)
    numbers = {c: {"rows": ["".join("#" if p else "." for p in row) for row in shape], "before": space[c][0], "after": space[c][1]}
               for c, shape in sorted(shapes.items())}
    for label, picture in cut.items():
        pictures.write(TEMPLATES / f"{label}.png", picture)  # raises OSError rather than leave a template unwritten
    for file, content in (("numbers", numbers), ("level", dict(sorted(levels.items())))):
        (TEMPLATES / f"{file}.json").write_text(json.dumps(content, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(numbers)} number characters and level digits {', '.join(sorted(levels))} written to {TEMPLATES}")
    return 0


ARTWORK = ("Everything this writes is the game's artwork (the status bar's digits, its labels and the level badge's digits), which is"
           " the same however the game is run, so it writes the shared files from any computer and takes no font set (design section"
           " 9). A change to these files made from Windows pictures must pass the Mac identity check (docs/recordings.md, \"A new"
           " level digit\") before it is merged.")


def _arguments(parser: argparse.ArgumentParser) -> None:
    parser.epilog = ARTWORK
    parser.add_argument("--levels-only", action="store_true",
                        help="only add the level digits these frames show to the stored ones; frames of a doubled interface are halved")
    parser.add_argument("frames", nargs="+", metavar="RECORDING:FRAME", help="labelled frames, for example m0-smoke:000001")


COMMAND = ("build-templates", "Build the status bar's templates from labelled frames", _arguments, run)
