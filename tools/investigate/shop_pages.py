"""What a recording of a player's shop shows page by page: the scroll bar's thumb, the rows and the pointer's hand. For work item
2026-12-13-market-analyzer-count-every-page-of-a-shop-whose-pages-show-the-same-items-telling-the-pages-apart-by-the.

    .venv/bin/python tools/investigate/shop_pages.py RECORDING [--font-set windows|crossover]

It prints one line for each picture: its time, its file, the thumb's place (0 to 186, or "-" when not read), how many rows were
read, the rows as letters, a short hash of the page and where the pointer's hand is over the shop window. Each letter stands
for one kind of row (item, bundle and price), lower case when the row is sold, "?" for a row not read and "." for an empty
place. The list of letters, with the item, bundle and price of each, is printed at the end, then a summary:

- stays: two or more pictures in a row with the same thumb place and the same rows, every one read (the spec's "taking a page");
- the moves between stays, with the thumb places and pointer places seen while the list moved;
- the thumb places held, the steps between them, and whether they are 0, 186 and even steps between;
- for each two neighbouring places, which scrolls of 1 to 5 rows would lead from the upper page to the lower one;
- how many rows the Market Analyzer says the shop lists, in all and for each letter (the newest visit, when there are several).

**It never prints a seller's name, a shop's title or any player's name**: only whether the shop is the player's own.
"""

from __future__ import annotations

import argparse
import hashlib
from collections import Counter
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

from leafpeek.builtin import player_shop, pointer, status_bar
from leafpeek.builtin.player_shop import ARROW, ARROWS, PITCH, ROW_PLACE, ROWS, SCROLL_END, TRACK, PlayerShop
from leafpeek.engine.analysis import ReadArea, analyse
from leafpeek.frames import data, recording
from leafpeek.plugin import same_name
from leafpeek.plugins.market_analyzer.visits import Visits

EXTENSIONS = (status_bar.EXTENSION, player_shop.EXTENSION)
NEAR = 1  # how far a held thumb place may be from an even step, in pixels (the spec's "within one pixel")

Kind = tuple[str, int, int]  # item, per bundle, price: what the spec compares rows by


@dataclass(frozen=True)
class Row:
    kind: Kind
    count: int
    sold: bool


@dataclass(frozen=True)
class Seen:
    """What one picture shows, without any player's name. `rows` is None when no player's shop was found."""

    time: float
    file: str
    rows: tuple[Row | None, ...] | None = None  # the visible rows, top to bottom; None for one not read
    thumb: int | None = None
    last_visible: bool | None = None
    pointer: str = "-"  # where the pointer's hand is over the shop window
    own: bool | None = None

    @property
    def whole(self) -> bool:
        """Whether the thumb and every row were read."""
        return self.rows is not None and self.thumb is not None and all(r is not None for r in self.rows)

    def page(self) -> str:
        """A short hash of the rows, counts included; the same rows at the same places give the same hash."""
        said = repr([None if r is None else (r.kind, r.count, r.sold) for r in self.rows or ()])
        return hashlib.sha1(said.encode()).hexdigest()[:6]


class Letters:
    """One letter for each kind of row, in the order first seen: A to Z, then AA, AB and so on."""

    def __init__(self) -> None:
        self.kinds: dict[Kind, str] = {}

    def of(self, kind: Kind) -> str:
        if kind not in self.kinds:
            n, name = len(self.kinds), ""
            while True:
                name = chr(ord("A") + n % 26) + name
                n = n // 26 - 1
                if n < 0:
                    break
            self.kinds[kind] = name
        return self.kinds[kind]

    def page(self, seen: Seen) -> str:
        """The rows as letters, separated where a letter has two characters."""
        shown = ["?" if r is None else self.of(r.kind).lower() if r.sold else self.of(r.kind) for r in seen.rows or ()]
        shown += ["."] * (ROWS - len(shown)) if seen.rows is not None and len(seen.rows) < ROWS else []
        return ("" if all(len(s) == 1 for s in shown) else " ").join(shown)


def place_of_hand(window: np.ndarray) -> str:
    """Where the pointer's hand is over the window, by the tip of its finger (its topmost pixel): on the rows, the bar's up or down
    arrow, the bar's track, elsewhere in the window, or "-" when it is not found there."""
    mask = pointer.hand_over(window)
    if mask is None:
        return "-"
    ys, xs = np.nonzero(mask)
    y = int(ys.min())
    x = int(xs[ys == y].min())
    bar_x, track_top, bar_width, track_height = TRACK
    # The rest of the hand may lie over the bar while its finger is beside it (m0-p2-dell-2-2026-12-03, pictures 304 and 305).
    over_bar = " (hand over the bar)" if mask[ARROWS[0]:ARROWS[1] + ARROW, bar_x:bar_x + bar_width].any() else ""
    if bar_x <= x < bar_x + bar_width:
        if ARROWS[0] <= y < ARROWS[0] + ARROW:
            return f"up arrow {x},{y}"
        if ARROWS[1] <= y < ARROWS[1] + ARROW:
            return f"down arrow {x},{y}"
        if track_top <= y < track_top + track_height:
            return f"track {x},{y}"
    left, top, width, _ = ROW_PLACE
    if left <= x < left + width and top <= y < top + ROWS * PITCH:
        return f"rows {x},{y}{over_bar}"
    return f"window {x},{y}{over_bar}"


def window_of(pixels: np.ndarray, area: ReadArea) -> np.ndarray:
    """The shop window's area at the interface's own size, as the reader saw it."""
    cut = pixels[area.y:area.y + area.height, area.x:area.x + area.width]
    return np.ascontiguousarray(cut[::area.scale, ::area.scale])


def seen_of(time: float, file: Path, font_set: str) -> Seen:
    pixels = cv2.imread(str(file))
    if pixels is None:
        raise SystemExit(f"{file} is not a picture")
    areas: dict[str, ReadArea] = {}
    found = analyse(pixels, EXTENSIONS, areas, font_set=font_set)
    shop: PlayerShop | None = found["player_shop"].value
    if shop is None:
        return Seen(time, file.name)
    rows = tuple(None if r is None else Row((r.name, r.per_bundle, r.price), r.count, r.sold) for r in shop.rows)
    hand = place_of_hand(window_of(pixels, areas["player_shop"])) if "player_shop" in areas else "-"
    return Seen(time, file.name, rows, shop.scroll_position, shop.last_row_visible, hand,
                same_name(shop.seller, found["character_name_folded"].value))


def line(seen: Seen, letters: Letters) -> str:
    start = f"{seen.time:7.2f} s  {seen.file}"
    if seen.rows is None:
        return f"{start}  no shop"
    read = sum(r is not None for r in seen.rows)
    thumb = "-" if seen.thumb is None else seen.thumb
    counts = ",".join("?" if r is None else str(r.count) for r in seen.rows)
    last = {True: "yes", False: "no", None: "?"}[seen.last_visible]
    return (f"{start}  thumb {thumb:>3}  rows {read}/{len(seen.rows)}  {letters.page(seen):8}  counts {counts:14}  page {seen.page()}"
            f"  last row in sight {last:3}  hand {seen.pointer}")


@dataclass(frozen=True)
class Stay:
    first: int  # index of its first picture
    last: int  # index of its last picture

    def of(self, seen: Sequence[Seen]) -> Seen:
        return seen[self.first]


def stays(seen: Sequence[Seen]) -> list[Stay]:
    """Runs of two or more pictures in a row, with different times, whose thumb and rows were all read and are the same."""
    found: list[Stay] = []
    start = 0
    for n in range(1, len(seen) + 1):
        if n < len(seen) and seen[n].whole and seen[start].whole and (seen[n].thumb, seen[n].rows) == (seen[start].thumb, seen[start].rows):
            continue
        if n - start >= 2 and seen[start].whole and seen[n - 1].time != seen[start].time:
            found.append(Stay(start, n - 1))
        start = n
    return found


def shifts(upper: Sequence[Row | None], lower: Sequence[Row | None]) -> list[int]:
    """The scrolls of 1 to 5 rows that would lead from the upper page to the lower one: the upper page's last rows are the lower
    one's first, compared by item, bundle and price."""
    up, down = [r and r.kind for r in upper], [r and r.kind for r in lower]
    return [s for s in range(1, ROWS) if len(up) == ROWS and up[s:] == down[:ROWS - s]]


def runs(said: Iterable[str], between: str = " ") -> str:
    """The words in order, each run of one word written once with how many times it came: "0 0 0 93" is "0 x3 93"."""
    out: list[list] = []
    for word in said:
        if out and out[-1][0] == word:
            out[-1][1] += 1
        else:
            out.append([word, 1])
    return between.join(word if n == 1 else f"{word} x{n}" for word, n in out)


def even(places: Sequence[int]) -> bool:
    """Whether the places are 0, SCROLL_END and even steps between them, each within NEAR pixels."""
    if len(places) < 2 or places[0] != 0 or places[-1] != SCROLL_END:
        return False
    steps = len(places) - 1
    return all(abs(p - SCROLL_END * k / steps) <= NEAR for k, p in enumerate(places))


def listed(seen: Sequence[Seen], letters: Letters) -> list[str]:
    """How many rows the Market Analyzer says the shop lists. The seller is given to it as "shop"."""
    title = "\nlisted by the Market Analyzer:"
    if any(s.own for s in seen):
        return [f"{title} not said, since the player's own shop is counted another way"]
    visits, visit = Visits(), None
    for s in seen:
        rows = [r and {"name": r.kind[0], "per_bundle": r.kind[1], "price": r.kind[2], "count": r.count, "sold": r.sold} for r in s.rows or ()]
        visits.see(None if s.rows is None else {"seller": "shop", "rows": rows, "scroll_position": s.thumb}, {}, s.time)
        visit = visits.open or visit
    if visit is None:
        return [f"{title} no shop"]
    found = Counter(visit.rows)
    found.update(visit.more)
    by_letter: dict[str, Counter] = {}
    for row, times in found.items():
        by_letter.setdefault(letters.of((row.name, row.per_bundle, row.price)), Counter())[row.sold] += times
    out = [f"{title} {sum(found.values())} rows ({sum(times for row, times in found.items() if row.sold)} sold)"]
    return out + [f"  {letter:2}: {by_letter[letter][False]} in stock, {by_letter[letter][True]} sold" for letter in letters.kinds.values() if letter in by_letter]


def summary(seen: Sequence[Seen], letters: Letters) -> list[str]:
    out = []
    shops = [s for s in seen if s.rows is not None]
    out.append(f"pictures {len(seen)}, with a player's shop {len(shops)}, thumb not read {sum(s.thumb is None for s in shops)},"
               f" some row not read {sum(any(r is None for r in s.rows or ()) for s in shops)}")
    owns = sorted({str(s.own) for s in shops})
    out.append(f"the player's own shop: {', '.join(owns) or '-'} (True, False, or None when a name was not read)")
    held = stays(seen)
    out.append(f"\nstays ({len(held)}):")
    for n, stay in enumerate(held):
        s = stay.of(seen)
        out.append(f"  {n + 1:2}. pictures {seen[stay.first].file}-{seen[stay.last].file} ({stay.last - stay.first + 1}),"
                   f" {seen[stay.first].time:.2f}-{seen[stay.last].time:.2f} s, thumb {s.thumb:3}, {letters.page(s)}, page {s.page()}")
    out.append("\nmoves between stays (thumb places, then hand places, of the pictures between):")
    for before, after in zip(held, held[1:]):
        between = seen[before.last + 1:after.first]
        thumbs = runs(("no shop" if s.rows is None else "-" if s.thumb is None else str(s.thumb)) for s in between) or "none"
        hands = runs((s.pointer for s in seen[before.last:after.first + 1]), "; ")
        out.append(f"  {before.of(seen).thumb} -> {after.of(seen).thumb}: thumbs between {thumbs}; hand {hands}")
    places: dict[int, list[str]] = {}
    for stay in held:
        places.setdefault(stay.of(seen).thumb, []).append(stay.of(seen).page())
    order = sorted(places)
    out.append(f"\nthumb places held: {' '.join(map(str, order)) or 'none'}; steps {' '.join(str(b - a) for a, b in zip(order, order[1:])) or '-'};"
               f" 0, {SCROLL_END} and even steps between: {'yes' if even(order) else 'no'}")
    for place in order:
        pages = dict.fromkeys(places[place])
        out.append(f"  {place:3}: seen in {len(places[place])} stays, {len(pages)} different page(s): {' '.join(pages)}")
    rows_at = {stay.of(seen).thumb: stay.of(seen).rows for stay in held}
    for upper, lower in zip(order, order[1:]):
        fits = shifts(rows_at[upper] or (), rows_at[lower] or ())
        out.append(f"  {upper} to {lower}: scrolls of 1 to 5 rows that fit: {' '.join(map(str, fits)) or 'none'}")
    out += listed(seen, letters)
    out.append("\nletters:")
    for kind, letter in letters.kinds.items():
        out.append(f"  {letter:2} {kind[0]}, {kind[1]} per bundle, {kind[2]:,} mesos")
    return out


def frames(path: Path) -> Iterable[tuple[float, Path]]:
    for entry in recording.read_entries(path):
        if entry["type"] == "frame":
            yield entry["t"], path / entry["file"]


def font_set_of(path: Path) -> str:
    header = next(iter(recording.read_entries(path)))
    return "windows" if header.get("platform") == "windows" else "crossover"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("recording", help="a recording's name or path")
    parser.add_argument("--font-set", choices=("windows", "crossover"), help="the letters of the computer the game ran on (default: from the recording)")
    options = parser.parse_args()
    path = data.recording_path(options.recording)
    font_set = options.font_set or font_set_of(path)
    letters, seen = Letters(), []
    for time, file in frames(path):
        seen.append(seen_of(time, file, font_set))
        print(line(seen[-1], letters), flush=True)
    print("\n" + "\n".join(summary(seen, letters)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
