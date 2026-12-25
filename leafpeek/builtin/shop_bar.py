"""Where the thumb of a player shop's scroll bar is, also while an item's description lies over it, or the mouse is on it (work item
2026-12-25-player-shops-read-the-scroll-bar-through-an-item-description-that-lies-over-it).

The thumb is the part of the bar that moves, and the track is what it moves on. A description's box lets some of what is behind it through, the
same share everywhere: its ground 75 of 255, the light panel behind the item's picture 0.088. So a pixel behind the box has a colour that can
be worked out, and the empty track and the thumb stay apart there by 35 of 255 in brightness under the ground, and by 10 under the panel
(676,000 of the game's own pixels in the four-page shop recorded on 2026-12-25; 495 of Chrome's pictures follow the same numbers).

The rule. Each pixel of the track is asked what it can be: the empty track, or a certain pixel of the thumb, each in plain sight or through the
box. It speaks only where it fits one of the two and not the other: text, the item's picture, the mouse's hand or another window fit neither,
and say nothing. All 187 places of the thumb compete, and one is taken only when enough pixels speak for it (`LEAST`), hardly any against it
(`AGAINST`), every other place explains the picture clearly worse (`AHEAD`), the track shows beside the thumb in every column (`BESIDE`, `COLUMN`), and
one of the bar's two blue arrows is in sight (`ARROW_SEEN`). Otherwise there is no answer. A wrong place is worse than none.

No place is preferred: not those of a known number of pages, nor the one before. And nothing is said here of a list too short to scroll, which
only a grey arrow in plain sight tells (`player_shop._scrolled`)."""

from __future__ import annotations

from functools import cache
from typing import NamedTuple

import cv2
import numpy as np

from leafpeek.engine import colours
from leafpeek.engine.glyphs import TEMPLATES
from leafpeek.engine.kept import kept
from leafpeek.extend import from_browser
from leafpeek.frames import pictures

HEIGHT, WIDTH, ARROW, THUMB = 239, 25, 13, 25  # the bar with both its arrows; an arrow's height; the thumb's height
TRACK, BEGINS = 211, 14  # the track's height, and its first row: one line lies between it and each arrow
PLACES = TRACK - THUMB + 1
# The columns in which the thumb is drawn. In the five on each side of it the track shows beside the thumb, but for the thumb's faint edge.
MIDDLE, SIDES = np.s_[5:20], [0, 1, 2, 3, 4, 20, 21, 22, 23, 24]

# The ways a pixel is seen: the share of it that comes through, and what is added to that (blue, green, red)
PLAIN = 1.0, (0.0, 0.0, 0.0)
GROUND = 75 / 255, (57.2, 9.6, 8.1)
PANEL = 0.0882, (196.3, 182.4, 182.4)
# How far a pixel may be from the colour worked out. In the game's own pictures: none in plain sight, and else what the game's rounding makes.
NEAR_THROUGH = 1.6
# In a browser's pictures, in brightness and in each channel. In plain sight as `player_shop.NEAR_BAR`. Through the box the brightness of 99.9% of
# the pixels is off by at most 1.7 under the ground and 4.2 under the panel.
NEAR_SHARED, NEAR_SHARED_THROUGH = (6, 24), (3.5, 14)

ALIKE = 8  # a pixel of the thumb this near the empty track's colour in each channel tells nothing
# At least so many pixels speak for the thumb. A whole one has 321. The weakest true readings have 113 from a browser and 123 in own
# captures. With 20, one of 96,000 made-up covers gave a wrong place before the columns beside the thumb were asked.
LEAST = 60
AGAINST = 8  # at most one for so many of them speaks for an empty track at the same place
# At every other place the thumb explains the picture worse by so many pixels, where one that it does not explain counts `WORSE` times. The weakest
# true readings have 20, 21 and 27: the thumb's middle rows look much alike, so without its ends it cannot be told from the place beside it.
AHEAD, WORSE = 20, 3
# Beside the thumb, at least one pixel fits the empty track for so many that speak for the thumb.
BESIDE = 3
# And each of the ten columns there shows the track by itself, since other windows draw the same thumb on a track that differs only in one or two of them:
# in 23 and 24, or 24 alone, in the owner's recordings. A letter of the box can have the track's colour by chance, so on each side of a row the five
# columns count only where `ALIKE_IN_A_ROW` of them are seen in the same way, and of these only the pixels seen that way. A column has to fit the
# track in more than this share of the rows that count. Of 262,623 made-up bars of another window under a box, where all else spoke for a place, eight
# had just half and none more; 2,422 passed when a single pixel was enough. That gives up 23 of the 354 pictures of the owner's in which all
# else speaks for the true place: text or the hand lies along most of a column there.
COLUMN, ALIKE_IN_A_ROW = 0.5, 3
# An arrow is told by the pixels that fit the blue one and not the grey one, of 154 that can: it is in sight with so many, and less than
# `ARROW_DOUBT` the other way. One grey arrow, by `GREY_SEEN` pixels, refuses every place.
ARROW_SEEN, ARROW_DOUBT, GREY_SEEN = 100, 15, 60


class Look(NamedTuple):
    """One look of the thumb, in the columns `MIDDLE`, for the counts over all places at once."""
    pixels: np.ndarray  # for each place and each known pixel of the thumb, where the colours found in the track say whether it can be there
    under: np.ndarray  # the same pixels, as places in the track
    telling: int  # the first so many of the known pixels tell the thumb from an empty track


class Range(NamedTuple):
    """The lowest and the highest values that a colour can have: blue, green, red and, from a browser, brightness."""
    low: np.ndarray
    high: np.ndarray


def _picture(name: str) -> np.ndarray:
    return pictures.read(str(TEMPLATES / name), cv2.IMREAD_UNCHANGED)


@cache
def _thumbs() -> tuple[tuple[np.ndarray, np.ndarray], ...]:
    """The thumb's looks, each with its known pixels: as it is drawn, held with the mouse (dark), and with the mouse on it (light). The held one is cut from
    picture 232 of recordings/four-page-shop-2026-12-25, the light one is put together from the 18 different pictures of it there. In
    all of those the hand hides the lower right part, which is see-through here and says nothing."""
    looks = [_picture(f"player-shop-thumb{look}.png") for look in ("", "-held", "-lit")]
    return tuple((look[..., :3], look[..., 3] > 0 if look.shape[-1] == 4 else np.ones(look.shape[:2], bool)) for look in looks)


@cache
def _empty() -> np.ndarray:
    return _picture("player-shop-track.png")[..., :3]


def _ranges(drawn: np.ndarray, way: tuple[float, tuple[float, float, float]], shared: bool) -> Range:
    """What each of these pixels can look like, seen this way."""
    share, added = way
    colour = drawn.astype(np.float64) * share + added
    if not shared:
        near = 0.0 if way is PLAIN else NEAR_THROUGH
        return Range(np.ceil(colour - near).astype(np.float32), np.floor(colour + near).astype(np.float32))
    light, near = NEAR_SHARED if way is PLAIN else NEAR_SHARED_THROUGH
    brightness = colour @ colours.LIGHT
    return Range(np.concatenate([colour - near, brightness[..., None] - light], -1).astype(np.float32),
                 np.concatenate([colour + near, brightness[..., None] + light], -1).astype(np.float32))


@cache
def _in_any_way(which: str, shared: bool) -> Range:
    """The ranges of the empty track's row, or of the four arrows (blue upper and lower, grey upper and lower), in each way: the ways come first."""
    if which == "track":
        drawn = _empty()[0]
    else:
        drawn = np.stack([_picture(f"player-shop-arrows{colour}.png")[..., :3].reshape(2, ARROW, WIDTH, 3) for colour in ("", "-grey")])[..., MIDDLE, :]
    ranges = [_ranges(drawn, way, shared) for way in (PLAIN, GROUND, PANEL)]
    return Range(np.stack([r.low for r in ranges]), np.stack([r.high for r in ranges]))


@cache
def _looks(shared: bool) -> tuple[list[tuple[int, tuple, tuple]], int, tuple[Look, ...]]:
    """The thumb's colours to look for, each as (its number, lowest, highest) once for each way it can be seen; how many numbers there are; and
    the looks. A box is open only while the mouse is on a row, so the two looks under the mouse are looked for in plain sight alone."""
    wanted, looks, count = [], [], 0
    down, across = np.mgrid[:THUMB, :MIDDLE.stop - MIDDLE.start]
    for number, (thumb, known) in enumerate(_thumbs()):
        thumb, known = thumb[:, MIDDLE], known[:, MIDDLE]
        kinds, kind = np.unique(thumb.reshape(-1, 3), axis=0, return_inverse=True)
        for way in (PLAIN, GROUND, PANEL) if number == 0 else (PLAIN,):
            low, high = _ranges(kinds, way, shared)
            wanted += [(count + n, tuple(low[n].tolist()), tuple(high[n].tolist())) for n in range(len(kinds))]
        tells = known & (np.abs(thumb.astype(np.int16) - _empty()[0, MIDDLE]).max(-1) > ALIKE)
        order = np.concatenate([np.flatnonzero(tells), np.flatnonzero(known & ~tells)])
        under = (np.arange(PLACES)[:, None] + down.ravel()[order]) * down.shape[1] + across.ravel()[order]
        looks.append(Look(under + (count + kind.reshape(-1)[order]) * TRACK * down.shape[1], under, int(tells.sum())))
        count += len(kinds)
    return wanted, count, tuple(looks)


def _measured(bar: np.ndarray, shared: bool) -> np.ndarray:
    """The bar's colours, from a browser with each pixel's brightness beside them."""
    seen = bar.astype(np.float32)
    return np.concatenate([seen, seen @ colours.LIGHT.astype(np.float32)[:, None]], -1) if shared else seen


def _fits(seen: np.ndarray, ranges: Range) -> np.ndarray:
    """Which pixels can be what the ranges are of, in each of the ways: the ways come first."""
    return ((seen >= ranges.low) & (seen <= ranges.high)).all(-1)


def _arrow_in_sight(seen: np.ndarray, shared: bool) -> bool:
    """Whether a blue arrow is in sight, plain or through the box, and no grey one is."""
    arrows = np.stack([seen[:ARROW, MIDDLE], seen[-ARROW:, MIDDLE]])
    ranges = _in_any_way("arrows", shared)
    blue, grey = _fits(arrows, ranges).any(0)
    for_blue, for_grey = (blue & ~grey).sum((1, 2)), (grey & ~blue).sum((1, 2))
    return bool(((for_blue >= ARROW_SEEN) & (for_grey < ARROW_DOUBT)).any() and not ((for_grey >= GREY_SEEN) & (for_grey > for_blue)).any())


class _Best(NamedTuple):
    """The place that the most pixels speak for, by `pro` - `WORSE` * `con`."""
    at: int
    look: int
    pro: int  # the pixels there that only the thumb explains
    con: int  # those that only an empty track explains
    beside: tuple[int, ...]  # in each of the columns `SIDES`, how many pixels beside the thumb fit the empty track, in the way that most of their side of the row is seen
    share: float  # the least that any of these columns has of the rows seen on its side


class _Track:
    """What each pixel of the track can be, and what the 187 places of the thumb make of it, all at once."""

    def __init__(self, track: np.ndarray, shared: bool) -> None:
        empty = _in_any_way("track", shared)
        self.empty = _fits(track, Range(empty.low[:, None], empty.high[:, None]))
        self.bare = self.empty[..., MIDDLE].any(0)  # which pixels fit the empty track, in any way
        wanted, count, self.looks = _looks(shared)
        middle, fits = np.ascontiguousarray(track[:, MIDDLE]), np.zeros((count, *self.bare.shape), np.uint8)
        for number, low, high in wanted:
            fits[number] |= cv2.inRange(middle, low, high)
        self.thumbs = [(fits.ravel() > 0)[look.pixels] for look in self.looks]  # for each look: at each place, whether each known pixel of the thumb can be there

    def best(self) -> _Best:
        found = []
        for number, (look, thumb) in enumerate(zip(self.looks, self.thumbs)):
            thumb, bare = thumb[:, :look.telling], self.bare.ravel()[look.under[:, :look.telling]]
            pro, con = np.count_nonzero(thumb & ~bare, axis=1), np.count_nonzero(bare & ~thumb, axis=1)
            at = int(np.argmax((pro - WORSE * con) * 1000 + pro))  # of two alike, the one with more for it
            found.append((int(pro[at] - WORSE * con[at]), int(pro[at]), int(con[at]), number, at))
        _, pro, con, number, at = max(found)
        return _Best(at, number, pro, con, *self.beside(at))

    def beside(self, at: int) -> tuple[tuple[int, ...], float]:
        """`beside` and `share` of a thumb at this place (`_Best`)."""
        ways = self.empty[:, at:at + THUMB, SIDES]
        halves = ways.reshape(len(ways), THUMB, 2, -1)  # the five columns on the left, and those on the right
        alike = np.count_nonzero(halves, axis=-1)
        rows = alike.max(0) >= ALIKE_IN_A_ROW
        fit = np.count_nonzero(np.take_along_axis(halves, alike.argmax(0)[None, ..., None], 0)[0] & rows[..., None], axis=0)
        return tuple(fit.ravel().tolist()), float((fit / np.maximum(np.count_nonzero(rows, axis=0), 1)[:, None]).min())

    def ahead(self, best: _Best) -> int:
        """How much better the thumb at this place explains the whole track than it does at any other place, in any look: the pixels that only this
        one explains, less `WORSE` times those that only the other does."""
        mine = self.bare.copy()
        mine[best.at:best.at + THUMB] = False
        mine.ravel()[self.looks[best.look].under[best.at]] = self.thumbs[best.look][best.at]
        above, below = np.arange(PLACES), np.arange(PLACES) + THUMB
        bare, both = (np.concatenate([[0], np.cumsum(np.count_nonzero(what, axis=1))]) for what in (self.bare, mine & self.bare))  # in the rows before each
        least = []
        for look, thumb in zip(self.looks, self.thumbs):
            theirs = bare[-1] - bare[below] + bare[above] + np.count_nonzero(thumb, axis=1)
            common = both[-1] - both[below] + both[above] + np.count_nonzero(thumb & mine.ravel()[look.under], axis=1)
            ahead = np.count_nonzero(mine) - common - WORSE * (theirs - common)
            least += [ahead[:best.at], ahead[best.at + 1:]]  # the same place in another look is no other place
        return int(np.concatenate(least).min())


@kept(most=12)  # a few windows in some pictures each, 18 KB each
def place(bar: np.ndarray) -> int | None:
    """How far the thumb's top is below the top of its track, 0 to 186, or None when that is not certain. `bar` is the scroll bar with both its
    arrows, 239 rows of 25 pixels."""
    if bar.shape != (HEIGHT, WIDTH, 3):
        return None
    shared = from_browser()
    seen = _measured(bar, shared)
    if not _arrow_in_sight(seen, shared):
        return None
    track = _Track(seen[BEGINS:BEGINS + TRACK], shared)
    best = track.best()
    if best.pro < LEAST or best.con * AGAINST > best.pro:
        return None
    if best.share <= COLUMN or sum(best.beside) * BESIDE < best.pro:
        return None
    return best.at if track.ahead(best) >= AHEAD else None
