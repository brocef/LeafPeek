"""How many equipment descriptions in a folder of pictures give their stats and slots, and whether those fit the item tables (the work
item 2026-12-19-market-analyzer-record-the-price-of-a-piece-of-equipment-only-after-its-stats-and-upgrade-slots-were-read, section 5).

Give it LeafPeek's own captures: a folder of PNG pictures, one picture, or a recording's name. A browser's pictures give nothing. Each
different description is printed once, with:
- its item, when the name reads and is in the tables;
- its stats, as total and what was added, and its remaining slots;
- whether they fit: the item named, or, without a name, how many items of the tables they fit;
- or, when they do not read, which of its parts did not.

Only item names and the game's own words are printed, no file name and no player's name. Pictures are named by their number in the
order of their file names. It writes nothing.

    .venv/bin/python tools/read_equipment_numbers.py FOLDER [--font-set windows]
"""

from __future__ import annotations

import argparse
import hashlib
import sys
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from functools import cache
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # the LeafPeek of the tree this file is in
from leafpeek import extend  # noqa: E402
from leafpeek.builtin import descriptions  # noqa: E402
from leafpeek.builtin.descriptions import EquipmentNumbers  # noqa: E402
from leafpeek.engine.analysis import analyse, corner, interface  # noqa: E402
from leafpeek.engine.glyphs import tool_font_set  # noqa: E402
from leafpeek.frames import pictures  # noqa: E402
from leafpeek.plugins.market_analyzer import groups  # noqa: E402
from leafpeek.tables import equipment, items, straight  # noqa: E402
from leafpeek.tools.description_font import _pictures  # noqa: E402

ONLY_TYPE = "shows only its Type"
TEXT_COLOURS = (descriptions.WHITE, descriptions.CREAM, descriptions.MORE, descriptions.LESS)


@dataclass
class Seen:
    first: int  # the number of the first picture that shows it
    text: str
    kind: str  # "fits", "does not fit", "not in the tables", "not read" or ONLY_TYPE
    times: int = 0


@cache
def _labels() -> set[str]:
    return {"Type", "Attack Speed", "Remaining Enhancements", *groups.LEFT_OUT, *(stat for e in equipment.every() for stat in e.stats)}


def word(label: str) -> str:
    """A line's label when the game's tables have it; any other line could name a player, so its text is never printed."""
    return label if label in _labels() else "another line"


def fit(found: EquipmentNumbers) -> tuple[str, str]:
    """Whether the numbers fit the tables, as a kind of `Seen`, and the same in words."""
    stats = [(s.name, s.total, s.added) for s in found.stats]
    kind = equipment.kind_of_type(found.type)
    if found.name is None:
        fitting = {e.name for e in equipment.every() if (kind is None or e.kind == kind) and groups.misfit(e, stats, found.enhancements) is None}
        return ("fits", f"fit {len(fitting)} item{'s' * (len(fitting) != 1)}") if fitting else ("does not fit", "fit NO item of the tables")
    records = equipment.of(found.name, found.gender, kind)
    if not records:
        return "not in the tables", "the tables have no stats for it"
    why = [groups.misfit(record, stats, found.enhancements) for record in records]
    if None not in why:
        return "does not fit", f"do NOT fit it: {why[0]}" if all(word(s[0]) == s[0] for s in stats) else "do NOT fit it: a line the tables do not have"
    left = [record.slots for record, reason in zip(records, why) if reason is None]
    return "fits", "fit it, " + ("all slots left" if found.enhancements in left else "some slots used" if None not in left else "its number of slots is not known")


def unread(box: np.ndarray) -> list[str] | None:
    """The parts of an equipment description that do not read, [ONLY_TYPE] for one with no other line, or None for another item's."""
    found = descriptions._stat_tops(box)
    if found is None or not found[1]:
        return None
    line, tops = found
    labels, parts = [], []
    for number, top in enumerate(tops, 1):
        area = box[top:top + descriptions.HEIGHT, 8:descriptions.WIDTH]
        one = descriptions._parts(area)
        labels.append(one[2].rstrip(":") if one else "")
        if descriptions._line(area) is None:
            parts.append(f"line {number} ({word(labels[-1]) if labels[-1] else 'its name'})")
    if labels == ["Type"]:
        return [ONLY_TYPE]
    (top, step), (left, right) = descriptions.ROW, descriptions.NUMBER
    parts += [f"the {name} requirement" for i, name in enumerate(descriptions.REQUIREMENTS)
              if descriptions._requirement(box[line + top + step * i:line + top + step * i + 7, left:right]) is None]
    if descriptions._jobs(box[line + descriptions.JOB_ROWS[0]:line + descriptions.JOB_ROWS[1]]) is None:
        parts.append("the jobs")
    return parts + ["the last line"] * ("Remaining Enhancements" not in labels)


def ink(box: np.ndarray) -> str:
    """What tells one unread description from another: where its text is."""
    part = box[:360, :descriptions.WIDTH]
    return hashlib.sha256(np.packbits(descriptions._is(part, *TEXT_COLOURS)).tobytes()).hexdigest()


def read(paths: Iterable[Path], font_set: str) -> tuple[dict[tuple, Seen], int, int]:
    """The different descriptions of equipment, the number of pictures, and how many showed a description that is covered or has no dot."""
    seen: dict[tuple, Seen] = {}
    count = covered = 0
    for count, path in enumerate(paths, 1):
        pixels, areas = pictures.read(str(path)), {}
        reading = analyse(pixels, [descriptions.EXTENSION], areas, font_set=font_set)["equipment_numbers"]
        covered += reading.reason in descriptions.UNSEEN
        for found in reading.value or ():
            key, entry = described(pixels, areas["descriptions"], found, font_set)
            if key is not None:
                seen.setdefault(key, Seen(count, *entry)).times += 1
    return seen, count, covered


def described(pixels: np.ndarray, area, found: EquipmentNumbers, font_set: str) -> tuple[tuple | None, tuple[str, str]]:
    """What tells this description from others, and its text and kind; no key for an item that is not equipment."""
    known = found.name is not None and items.known(found.name)
    name = "name not read" if found.name is None else "name not in the tables"
    if known:
        name = straight(found.name) + (f" ({found.gender})" if found.gender else "") + (f" (+{found.improved})" if found.improved else "")
    if found.stats is not None:
        kind, words = fit(found)
        stats = ", ".join(f"{word(s.name)} {s.total}" + (f" ({s.added:+})" if s.added else "") for s in found.stats) or "no stats"
        return (name, found.type, found.stats, found.enhancements), (f"{name}: {stats}; {found.enhancements} slots left; numbers {words}", kind)
    left, top = corner(area)
    box = interface(pixels, area)[top + found.place[1]:, left + found.place[0]:]
    with extend._reading_as(False, font_set):
        parts = unread(box)
    if parts is None:
        return None, ("", "")
    if parts == [ONLY_TYPE]:
        return (name, ink(box)), (f"{name}: {ONLY_TYPE}", ONLY_TYPE)
    return (name, ink(box)), (f"{name}: NOT READ: {', '.join(parts) or 'a part that is covered'}", "not read")


def main(arguments: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("source", help="a folder of PNG pictures, one picture, or a recording's name")
    parser.add_argument("--font-set", choices=("crossover", "windows"), help="the letters to read with: windows for pictures from Windows")
    args = parser.parse_args(arguments)
    try:
        font_set = tool_font_set(args.font_set)
    except ValueError as refusal:
        parser.error(str(refusal))
    seen, count, covered = read(_pictures(args.source), font_set)
    if not count:
        print("No pictures there.")
        return 2
    for number, one in enumerate(seen.values(), 1):
        print(f"{number:3}. {one.text} [{one.times} time{'s' * (one.times != 1)}, first in picture {one.first}]")
    kinds = [one.kind for one in seen.values()]
    with_stats = len(kinds) - kinds.count(ONLY_TYPE)
    print(f"{count} pictures, {covered} with a description that is covered or has no dot")
    print(f"{with_stats} different descriptions with stats: {with_stats - kinds.count('not read')} read, of which {kinds.count('fits')} fit the tables, "
          f"{kinds.count('does not fit')} do not, {kinds.count('not in the tables')} are not in them; {kinds.count('not read')} not read")
    print(f"{kinds.count(ONLY_TYPE)} more show only a Type")
    return 0


if __name__ == "__main__":
    sys.exit(main())
