"""Where the mouse pointer's hand is over a reader's window, found by its pictures (`templates/pointer-hand/`, one per form the
game draws: finger up or curled, thumb in or out, finger leaning, and the hand with the small picture of a computer mouse the
game sometimes draws over its lower right), so that a count it partly covers is left unread.

A reader calls `hand_over` once on its window and gives each slot the part of the shape over it (`slots.count(..., hand=)`). A
hand cut by the window's edge is found by the part inside. In the game's pictures the pointer, once found in one window, is
shared with the others in the same picture (`finds`, `leafpeek.extend._frame`). The mouse picture is known only over the two forms the recordings
show it with (`pointing-thumb-mouse`, `leaning-mouse-red`); over another form, in the game's own pictures where every pixel must
match exactly, that hand is not found, and the colour checks in `slots` remain for it and for any other cover. Work items
2026-12-13-the-test-picture-of-the-pointer-s-hand-is-see-through-where-the-real-hand-is-white-check-counts-under-the and
2026-12-14-find-the-pointer-s-hand-when-the-small-mouse-picture-covers-part-of-it-by-cutting-those-sightings-as-their.
"""

from __future__ import annotations

import functools
from collections.abc import Callable
from functools import cache, lru_cache
from pathlib import Path
from typing import Any

import cv2
import numpy as np

from leafpeek.builtin import slots
from leafpeek.engine.kept import kept
from leafpeek.extend import _frame, from_browser
from leafpeek.frames import pictures

FOLDER = Path(__file__).parent / "templates" / "pointer-hand"
SIZE = 32  # of each form's picture
OUT = SIZE - 1  # how far a placement's top left may lie outside the area
HAND_SEEN = 8  # the fewest of a form's own pixels (the hand's colours, below) inside the area for a find
# In a browser's pictures (`from_browser`) colours are near, not exact. Measured on Chrome's own pictures (51, the inventory and
# shops): where the hand is, 0.992 to 1.000 of a form's pixels inside a window are within NEAR_HAND_PICTURE of its colour in each
# channel; anywhere else at most 0.500. The distance can be wider than `slots.NEAR_HAND` (12), which judges single pixels: here
# most of a whole shape must agree, so single pixels of background near the hand's colours do not make a find.
HAND_SHARE, NEAR_HAND_PICTURE = 0.75, 24
# A flat pale area (grey about 231 to 247) is near enough to the hand's light colours to pass HAND_SHARE with no outline at all,
# so in a browser's pictures a placement also needs this share of its black outline pixels inside the area to be near black.
# Measured on browser copies of the forms pasted over a slot: at least 0.33 where the hand is; 0.0 for the pale area's finds.
OUTLINE_SHARE = 0.25
DARK_LIMIT = 2 * NEAR_HAND_PICTURE  # a browser's outline pixels: every channel at most this (the first, rough test)
# In a browser's pictures, the most placements at which the quick test counts pixels one placement at a time
# (`_by_counting`, `_counted`). Counting at 171 placements took 0.05 ms, at 512 0.13 ms, at 1,446 0.36 ms; one
# correlation over a player shop's counts (281 by 79 placements) 0.19 ms. With more, the tests decide the form.
FEW_TO_COUNT = 1024
# The side of the square blocks in which an area is worked out (`_left_in_block`). With 96 to 160 an NPC shop's window that stays open takes
# the least time, on the Mac and in a browser's WebAssembly; with larger ones less of it stays the same.
BLOCK = 144
# How far from a test's limit a placement's count must be for counting to decide it (`_by_counting`).
SURE = 0.125
SURE_SHARE = 1e-5  # the same for a share: a correlation's error over a form's 354 pixels or more is at most 6e-7, before it is rounded
BLACK, WHITE = (0, 0, 0), (255, 255, 255)
# A form's own pixels are those of the hand's own colours (`slots.HAND_CREAMS` and `slots.HAND_SHADES`). Other colours, such as
# the greys and reds of the mouse picture drawn over two forms, are common in the game's windows (its greys are the interface's),
# so they only count in the full comparison: finding candidates by them would make nearly every place a candidate.
HAND_COLOURS = frozenset(map(tuple, [*slots.HAND_CREAMS.tolist(), *slots.HAND_SHADES.tolist()]))
# Whether, in a browser's pictures, only the forms with nothing drawn over them are searched (a form has something drawn over
# it when it has pixels that are not its own, black or white). A share of a form's pixels is enough there, so the uncovered
# form already finds that hand (about 0.84 of its pixels), and no count beside it was read short in the sweeps (work item
# 2026-12-14-find-the-pointer-s-hand-when-the-small-mouse-picture-covers-part-of-it-by-cutting-those-sightings-as-their);
# searching them too cost a browser's picture 20% to 46% more time.
BROWSER_FORMS_ONLY_UNCOVERED = True
# Whether, in the game's pictures, the pointer found wholly inside the picture in one reader's window is given to the others
# instead of searching them (`finds`). False searches every window alone, as before work item
# 2026-12-14-one-pointer-finder-per-frame-shared-by-slots-shop-rows-descriptions-covered-dot-and-the-level-reader.
SHARE_THE_POINTER = True
# An item being dragged is drawn at half strength beside the hand, which is closed then: down and across from the hand's picture to the item's, as measured in
# 32 pictures of the owner's Windows recording of 2026-12-22 (-5 and -4 down, -5 across, by the item). Its place is taken `AROUND` wider on every side.
DRAGGED, AROUND, CARRIES = (-5, -5), 2, ("closed", "closed-thumb-out")
# How many columns left and right of the inventory's window a hand is looked for whose item reaches a slot. With none, some places of the hand have
# fewer than HAND_SEEN of its pixels in sight while its item lies over a count; with 3 and 15 none has, and these are a pixel more. Both are inside the inventory's own frame.
BESIDE = (4, 16)
_WHOLE = object()  # the key of the note (`leafpeek.extend.Frame.notes`) of the pointer found in a picture: form, top, left


@cache
def _forms() -> tuple[list[tuple[str, np.ndarray, np.ndarray, np.ndarray, dict[tuple[int, int, int], np.ndarray], np.ndarray]],
                      tuple[tuple[int, int, int], ...]]:
    """Per form: its name, where it is solid, its colours, its own pixels (of HAND_COLOURS), where it has each colour, and its
    other pixels (not black, not white, not its own: what is drawn over the hand); and the forms' own colours together."""
    forms, own_colours = [], set()
    for path in sorted(FOLDER.glob("*.png")):
        picture = pictures.read(path, cv2.IMREAD_UNCHANGED)
        solid = picture[..., 3] > 0
        colours = np.ascontiguousarray(picture[..., :3])
        key = [tuple(v) for v in colours.reshape(-1, 3).tolist()]
        own = solid & np.array([c in HAND_COLOURS for c in key]).reshape(solid.shape)
        other = solid & ~own & (colours != 0).any(-1) & (colours != 255).any(-1)
        by_colour = {c: (solid & (colours == c).all(-1)).astype(np.float32) for c in {tuple(v) for v in colours[solid].tolist()}}
        own_colours |= {tuple(v) for v in colours[own].tolist()}
        forms.append((path.stem, solid, colours, own, by_colour, other))
    return forms, tuple(sorted(own_colours))


def _correlated(mask: np.ndarray, part: np.ndarray) -> np.ndarray:
    """At each placement, how many of the part's pixels fall on the mask (both 1 and 0). That is a whole number, and a correlation can be a little off it
    on some computers (at most 0.00018 on Windows), so it is rounded: a count exactly at a limit then passes on every computer."""
    return np.rint(cv2.matchTemplate(mask, part, cv2.TM_CCORR))


def _padded(mask: np.ndarray) -> np.ndarray:
    """The mask (true and false, or 255 and 0), as 1 and 0 in float, with OUT pixels of nothing on every side."""
    found = np.zeros((mask.shape[0] + 2 * OUT, mask.shape[1] + 2 * OUT), np.float32)
    found[OUT:-OUT, OUT:-OUT] = mask != 0
    return found


class _Inside:
    """How many pixels of a part of a form fall inside an area, at each placement (as `cv2.matchTemplate` gives them over the padded area): `[y, x]`, for
    numbers, slices or arrays of both.

    That depends only on how much of the 32 by 32 square is cut off, so the placements of any larger area have the counts of an area of 32 by 32. Only those
    are held, 16 KB; a whole table takes 4 bytes for each placement. There were 27 for each size of area, 20 MB for a shop's window, and an area cut from
    the picture at a description has a new size nearly every time: LeafPeek held 600 MB more after some minutes with the mouse on equipment (2026-12-25)."""

    def __init__(self, counts: np.ndarray, height: int, width: int) -> None:
        self._counts, self.shape = counts, (height + OUT, width + OUT)

    def __getitem__(self, at: tuple[Any, Any]) -> np.ndarray:
        rows, columns = (_as_in_a_small_area(length)[one] for one, length in zip(at, self.shape))
        return self._counts[rows][:, columns] if isinstance(at[0], slice) else self._counts[rows, columns]


@lru_cache(maxsize=64)
def _as_in_a_small_area(placements: int) -> np.ndarray:
    """For each of so many placements along an area, the one along an area of at most SIZE where as much is cut off, at the same end."""
    here = np.arange(placements)
    return np.minimum(here, np.maximum(OUT, here - max(0, placements - OUT - SIZE)))


@lru_cache(maxsize=32)
def _small_inside(height: int, width: int) -> tuple[list[np.ndarray], list[np.ndarray], list[np.ndarray]]:
    """`_inside` for an area of at most SIZE by SIZE."""
    inside, forms = _padded(np.ones((height, width), bool)), _forms()[0]
    return tuple([_correlated(inside, part.astype(np.float32)) for part in parts]
                 for parts in ([form[3] for form in forms], [form[1] for form in forms], [form[4][BLACK] for form in forms]))


def _inside(height: int, width: int) -> tuple[list[_Inside], list[_Inside], list[_Inside]]:
    """Per form and placement, how many of its own pixels, of all its pixels, and of its black outline pixels fall inside an
    area of this size."""
    return tuple([_Inside(counts, height, width) for counts in every] for every in _small_inside(min(height, SIZE), min(width, SIZE)))


def _near(area: np.ndarray, colour: tuple[int, int, int], limit: int) -> np.ndarray:
    """Where the area's colour is within `limit` of this one in each channel: 255 there and 0 elsewhere."""
    low = np.clip(np.array(colour, np.int16) - limit, 0, 255).astype(np.uint8)
    high = np.clip(np.array(colour, np.int16) + limit, 0, 255).astype(np.uint8)
    return cv2.inRange(area, low, high)


def hand_over(area: np.ndarray, dragging: bool = False) -> np.ndarray | None:
    """Where the pointer's hand is over this area (blue, green, red), as a true/false mask of its size, or None when it is not:
    the form placed where `finds` found it (in a browser's pictures, only the best-fitting of placements that overlap), widened by a pixel all round in a browser's pictures, for the blur.
    `dragging`: an item can be dragged here, so the place of one beside a closed hand belongs to the mask too, whether or not there is one."""
    found = finds(area)
    if not found:
        return None
    height, width = area.shape[:2]
    solid = {form[0]: form[1] for form in _forms()[0]}
    mask = np.zeros((height, width), bool)
    for name, top, left in found:
        (y0, y1), (x0, x1) = _overlap(top, height), _overlap(left, width)
        mask[y0:y1, x0:x1] |= solid[name][y0 - top:y1 - top, x0 - left:x1 - left]
        if dragging and name in CARRIES:
            first, before = top + DRAGGED[0] - AROUND, left + DRAGGED[1] - AROUND
            mask[max(0, first):max(0, first + SIZE + 2 * AROUND), max(0, before):max(0, before + SIZE + 2 * AROUND)] = True
    if from_browser():
        mask = cv2.dilate(mask.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    return mask


def hand_dragging(pixels: np.ndarray, top: int, left: int, height: int, width: int, beside: tuple[int, int] = BESIDE, below: int = 0) -> np.ndarray | None:
    """`hand_over` for a window at this place of the picture over whose sides an item can be dragged. The item reaches in from a hand that is outside the
    window but for a few pixels, so the hand is looked for `beside` the window too (so many columns left and right), and so many rows `below` it: no further, since what
    moves behind it would be searched anew each time."""
    before, after = min(beside[0], left), min(beside[1], pixels.shape[1] - left - width)
    mask = hand_over(pixels[top:top + height + below, left - before:left + width + max(0, after)], dragging=True)
    mask = None if mask is None else mask[:height, before:before + width]
    return mask if mask is not None and mask.any() else None


def solid(form: str) -> np.ndarray:
    """Where the picture of this form (`finds`) is the hand and not see-through."""
    return _forms()[0][_index()[form]][1]


def finds(area: np.ndarray) -> list[tuple[str, int, int]]:
    """Each placement of a form that fits this area: the form's name, and its top and left in the area (up to 31 pixels outside).

    The game draws one pointer a picture. In the game's pictures, while `analyse` runs the readers (`leafpeek.extend._frame`),
    once one reader's window is searched and exactly one of the placements found lies wholly inside the picture with every
    pixel the form's own (`_whole`), that is taken as the pointer: every window from then on, the one searched included, gets
    that placement when HAND_SEEN of the form's own pixels fall inside it, as its own search would find that hand, or nothing,
    and is not searched. Over black that can be less than its own search finds, which may add other forms at the hand's place
    whose pixels outside the true form are black like the picture; the pointer's own pixels are all still given, so only
    pixels the hand does not cover are left out. A window searched before keeps what its search found. Accepted limit: a whole
    hand picture that is not the pointer, in a window searched first, would hide the real pointer in a later window; no
    picture the game draws but the pointer is known to hold one, and the replay of every Mac recording found no reading
    changed. Elsewhere (a browser's pictures, a copy, outside `analyse`, SHARE_THE_POINTER False) each area is searched alone
    (`search`). Work item
    2026-12-14-one-pointer-finder-per-frame-shared-by-slots-shop-rows-descriptions-covered-dot-and-the-level-reader."""
    shared = None if from_browser() or not SHARE_THE_POINTER else _frame()
    place = None if shared is None else shared.place(area)
    if place is None:
        return search(area)
    if _WHOLE not in shared.notes:
        found = search(area)
        complete = {(name, top + place[0], left + place[1]) for name, top, left in found
                    if _whole(shared.pixels, name, top + place[0], left + place[1])}
        if len(complete) != 1:
            return found
        shared.notes[_WHOLE] = complete.pop()
    name, top, left = shared.notes[_WHOLE]
    top, left = top - place[0], left - place[1]
    own_inside = _inside(*area.shape[:2])[0][_index()[name]]
    seen = 0 <= top + OUT < own_inside.shape[0] and 0 <= left + OUT < own_inside.shape[1] and own_inside[top + OUT, left + OUT] >= HAND_SEEN - 0.5
    return [(name, top, left)] if seen else []


def _whole(pixels: np.ndarray, name: str, top: int, left: int) -> bool:
    """Whether this placement of the form lies wholly inside the picture with every one of its pixels exactly the form's colour.
    A hand cut by the picture's edge is not taken as the pointer: with only a few of its pixels to compare, a piece of another
    picture could pass for it, and the window holding the real hand would then go unsearched."""
    solid, colours = _forms()[0][_index()[name]][1:3]
    if top < 0 or left < 0 or top + SIZE > pixels.shape[0] or left + SIZE > pixels.shape[1]:
        return False
    return bool((pixels[top:top + SIZE, left:left + SIZE][solid] == colours[solid]).all())


@cache
def _index() -> dict[str, int]:
    """Each form's place in `_forms`, by its name."""
    return {form[0]: n for n, form in enumerate(_forms()[0])}


def search(area: np.ndarray) -> list[tuple[str, int, int]]:
    """Each placement of a form that fits this area (`_searched`)."""
    return list(_searched(area))


@kept(most=6)  # a few windows in two pictures; an NPC shop's is 0.5 MB
def _searched(area: np.ndarray) -> tuple[tuple[str, int, int], ...]:
    """Each placement of a form that fits this area, searched in this area alone.

    A placement fits when at least HAND_SEEN of its own pixels fall inside the area and, in the game's pictures, every pixel of
    it inside the area has exactly its colour; in a browser's pictures, HAND_SHARE of them are within NEAR_HAND_PICTURE of it,
    OUTLINE_SHARE of its black outline pixels are near black, and of placements whose 32 by 32 boxes overlap only the one with
    the largest share is kept (another form fits the blurred hand nearly as well a few pixels away, and its outline would
    reach past the hand); there, the forms with something drawn over them are not searched (BROWSER_FORMS_ONLY_UNCOVERED).
    Two stages. First the candidates: in the game's pictures, where every own pixel inside the area has one of the forms' own
    colours (one correlation per form, only round the placements whose square holds enough of those colours, `_regions`); in a
    browser's pictures, where HAND_SHARE of the own pixels are near one, and then,
    by correlations of black and white too, HAND_SHARE of all the pixels may be. Then each candidate is compared in full."""
    area = np.ascontiguousarray(area)
    height, width = area.shape[:2]
    forms, own_colours = _forms()
    browser = from_browser()
    limit = NEAR_HAND_PICTURE if browser else 0
    own = functools.reduce(cv2.bitwise_or, (_near(area, c, limit) for c in own_colours))
    if cv2.countNonZero(own) < HAND_SEEN:
        return ()
    own_inside, every_inside, outline_inside = _inside(height, width)
    found: list[tuple[str, int, int]] = []
    shared: list[tuple[float, str, int, int]] = []  # a browser's placements, with their share
    if browser:
        near: dict[tuple[int, int, int], np.ndarray] = {}  # each colour's, made when a form with candidates needs it
        rough = _padded(_near(area, BLACK, DARK_LIMIT)), _padded(_near(area, WHITE, limit)), _padded(own)
        fit = _by_counting(area, own, rough, near, own_inside, every_inside, outline_inside)
        if None not in fit.values() and (chosen := _best(sum(fit.values(), []), clearly=True)) is not None:
            return tuple(chosen)
    else:
        exact = _padded(own)
        held, groups, regions = _regions(exact)
        if not regions:
            return ()
    for (name, solid, colours, mine, by_colour, other), own_in, every_in, outline_in in zip(forms, own_inside, every_inside, outline_inside):
        if browser:
            if name in fit:
                shared += _browser_placements(area, rough, near, name, mine, by_colour, own_in, every_in, outline_in)
            continue
        ys, xs = _exact_candidates(exact, held, groups, mine.astype(np.float32), own_in, regions)
        for y, x in zip(ys, xs):  # the game's pictures: every pixel inside the area exactly the form's
            (y0, y1), (x0, x1) = _overlap(y - OUT, height), _overlap(x - OUT, width)
            part = solid[y0 - y + OUT:y1 - y + OUT, x0 - x + OUT:x1 - x + OUT]
            if (area[y0:y1, x0:x1][part] == colours[y0 - y + OUT:y1 - y + OUT, x0 - x + OUT:x1 - x + OUT][part]).all():
                found.append((name, int(y) - OUT, int(x) - OUT))
    return tuple(_best(shared) if browser else found)


def _best(shared: list[tuple[float, str, int, int]], clearly: bool = False) -> list[tuple[str, int, int]] | None:
    """Of a browser's placements whose boxes overlap, the one with the largest share, or the first by name and place of equal ones.
    `clearly`: None when one that is chosen beats an overlapping one by less than SURE_SHARE, so that a correlation that is a little
    off its count could have chosen the other."""
    left, found = sorted(shared, key=lambda placement: (-placement[0], placement[1:])), []
    while left:
        (share, *best), *others = left
        over = [abs(best[1] - other[2]) < SIZE and abs(best[2] - other[3]) < SIZE for other in others]
        if clearly and any(share - other[0] < SURE_SHARE for other, overlaps in zip(others, over) if overlaps):
            return None
        found.append(tuple(best))
        left = [other for other, overlaps in zip(others, over) if not overlaps]
    return found


def _browser_placements(area: np.ndarray, rough: tuple[np.ndarray, np.ndarray, np.ndarray], near: dict[tuple[int, int, int], np.ndarray],
                        name: str, mine: np.ndarray, by_colour: dict[tuple[int, int, int], np.ndarray],
                        own_in: _Inside, every_in: _Inside, outline_in: _Inside) -> list[tuple[float, str, int, int]]:
    """In a browser's pictures, one form's placements that fit the area, each with its share (`search`). `rough`: where the
    area is dark, where it is near white, and where it is near one of the forms' own colours, each padded; `near`: each
    colour's padded mask, made when first needed and kept for the other forms.

    The tests: HAND_SHARE of the form's own pixels near one of the own colours (test 1), then HAND_SHARE of all its pixels by
    the rough masks (test 2), both correlated over the whole area; then, over the box round the candidates left, HAND_SHARE of
    its pixels near their colour and OUTLINE_SHARE of its black outline near black. They decide where counting cannot say what
    they would (`_by_counting`), with the same correlations over the same boxes as before there was a quicker way. Every count
    is a whole number (`_correlated`), so the hands found are the same on any computer."""
    own_got = _correlated(rough[2], mine.astype(np.float32))
    candidates = (own_got >= HAND_SHARE * own_in[:, :] - 0.5) & (own_got >= HAND_SEEN - 0.5)
    if not candidates.any():
        return []
    got = own_got + sum(_correlated(mask, part)
                        for mask, part in zip(rough[:2], (by_colour.get(BLACK), by_colour.get(WHITE))) if part is not None)
    candidates &= got >= HAND_SHARE * every_in[:, :] - 0.5
    if not candidates.any():  # much quicker to ask than to list them
        return []
    ys, xs = np.nonzero(candidates)
    # The share of the form's pixels near their colour, worked out only round the candidates.
    top, bottom, left, right = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    hits = np.zeros((bottom - top, right - left), np.float32)
    for colour, where in by_colour.items():
        these = _correlated(np.ascontiguousarray(_near_mask(area, near, colour)[top:bottom + OUT, left:right + OUT]), where)
        hits += these
        if colour == BLACK:
            outline = these
    return [(float(hits[y - top, x - left] / every), name, int(y) - OUT, int(x) - OUT) for y, x, every, edge in zip(ys, xs, every_in[ys, xs], outline_in[ys, xs])
            if hits[y - top, x - left] >= HAND_SHARE * every - 0.5
            and outline[y - top, x - left] >= OUTLINE_SHARE * edge - 0.5]


# The quicker way. A count is a whole number of pixels, and the limits (a share of a count, less 0.5) fall on quarters; a
# correlation's result is off its count by at most 0.00018 before it is rounded (measured on Windows, where it depends on the box; none on
# the Mac), and a transform's by far less than SURE too. So where a count is more than SURE from a limit, the tests decide as it says, whatever
# box they correlate over. Where it is nearer, which is a count exactly at its limit, only the tests can say, and they are asked.
#
# In browser pictures of shops and the inventory, test 1 leaves a few placements spread over the area (the windows' cream is near
# the hand's colours), and the outline alone leaves some near every text. Together they leave a few tens. As both are needed at
# every placement of every form, they are made together: two masks of the area are transformed once (Fourier), and one transform
# back for each form gives both its counts at every placement, one as the real part and one as the imaginary: 9 transforms for 7
# forms in place of 14 correlations, each of which transforms the area and back. It is done in blocks, whose answers are kept
# (`leafpeek.engine.kept`): figures move in an NPC shop's window in every picture, but not in all of it (work item
# 2026-12-22-read-each-picture-faster-second-round-skip-what-did-not-change-and-make-npc-shops-cheap-enough-for-a-browser).

def _by_counting(area: np.ndarray, its_own: np.ndarray, rough: tuple[np.ndarray, np.ndarray, np.ndarray], near: dict[tuple[int, int, int], np.ndarray],
                 own_inside: list[_Inside], every_inside: list[_Inside], outline_inside: list[_Inside],
                 ) -> dict[str, list[tuple[float, str, int, int]] | None]:
    """What the tests (`_browser_placements`) give for each form that fits somewhere, or None for a form where counting cannot say.
    Test 1 and the outline come first, at every placement; then test 2 and all the pixels are counted at the placements left,
    when they are few (FEW_TO_COUNT). A form that fits nowhere is left out. `its_own`: where the area has one of the forms' own colours."""
    fit: dict[str, list[tuple[float, str, int, int]] | None] = {}
    left = _left(_near(area, BLACK, NEAR_HAND_PICTURE), its_own)
    for (name, _, _, _, by_colour, _), own_in, every_in, outline_in in zip(_forms()[0], own_inside, every_inside, outline_inside):
        if name not in left:
            continue
        ys, xs, outline, own = left[name]
        if len(ys) > FEW_TO_COUNT:
            fit[name] = None
            continue
        own_in, every_in, outline_in = (table[ys, xs] for table in (own_in, every_in, outline_in))
        enough = HAND_SHARE * every_in - 0.5
        # Each test's count, less its limit
        over = [own - (HAND_SHARE * own_in - 0.5), own - (HAND_SEEN - 0.5), outline - (OUTLINE_SHARE * outline_in - 0.5),
                own + sum(_counted(mask, by_colour[colour], ys, xs) for mask, colour in zip(rough[:2], (BLACK, WHITE)) if colour in by_colour) - enough]
        some = over[3] >= -SURE
        if not some.any():
            continue
        ys, xs, over = ys[some], xs[some], [one[some] for one in over]
        hits = sum(_counted(_near_mask(area, near, colour), where, ys, xs) for colour, where in by_colour.items())
        least = np.min([*over, hits - enough[some]], axis=0)
        if (np.abs(least) <= SURE).any():
            fit[name] = None
        elif (passes := least > 0).any():
            fit[name] = [(float(share), name, int(y) - OUT, int(x) - OUT) for share, y, x in zip((hits / every_in[some])[passes], ys[passes], xs[passes])]
    return fit


def _left(dark: np.ndarray, own: np.ndarray) -> dict[str, tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]]:
    """Per form with any, the placements (rows, columns, row by row) where its outline on `dark` and its own pixels on `own` (both 255
    and 0) may pass, and how many of each fall there. It is found block by block, since a part of a window often stays the same."""
    height, width = dark.shape
    dark, own = (cv2.copyMakeBorder(mask, OUT, OUT, OUT, OUT, cv2.BORDER_CONSTANT, value=0) for mask in (dark, own))
    step, found = BLOCK - OUT, {}
    for top in range(0, height + OUT, step):
        for left in range(0, width + OUT, step):
            block = np.s_[top:top + BLOCK, left:left + BLOCK]
            for name, ys, xs, outlines, owns in _left_in_block(dark[block], own[block], height, width, top, left):
                found.setdefault(name, []).append((ys + top, xs + left, outlines, owns))
    joined = {}
    for name, parts in found.items():
        ys, xs, outlines, owns = map(np.concatenate, zip(*parts))
        order = np.lexsort((xs, ys))
        joined[name] = ys[order], xs[order], outlines[order], owns[order]
    return joined


@kept(most=96)  # three NPC shops' windows, 51 KB each
def _left_in_block(dark: np.ndarray, own: np.ndarray, height: int, width: int, top: int, left: int) -> tuple[tuple, ...]:
    """`_left` for the placements from (top, left) in an area of this height and width, as each form's name, rows and columns in the
    block, and counts. The masks are those of the block's pixels, which reach OUT further than its placements."""
    counts, found = _counts_in_block(dark, own), []
    for (name, _, _, _, _, other), own_in, outline_in in zip(_forms()[0], *_inside(height, width)[::2]):
        if BROWSER_FORMS_ONLY_UNCOVERED and other.any():
            continue
        outline, mine = counts(name)
        block = np.s_[top:top + outline.shape[0], left:left + outline.shape[1]]
        may = (outline >= OUTLINE_SHARE * outline_in[block] - 0.5 - SURE) & (mine >= HAND_SHARE * own_in[block] - 0.5 - SURE) \
            & (mine >= HAND_SEEN - 0.5 - SURE)
        if np.count_nonzero(may):  # much quicker to ask than to list them
            ys, xs = np.divmod(np.flatnonzero(may), may.shape[1])  # quicker than np.nonzero, in the same order
            found.append((name, ys, xs, np.rint(outline[ys, xs]), np.rint(mine[ys, xs])))
            for table in found[-1][1:]:
                table.flags.writeable = False
    return tuple(found)


@cache
def _transformed() -> dict[str, tuple[np.ndarray, np.ndarray]]:
    """Per form, its black outline and its own pixels, transformed at BLOCK's size and turned round, for `_counts_in_block`."""
    return {name: (np.conj(_forward(by_colour[BLACK])), np.conj(_forward(mine))) for name, _, _, mine, by_colour, _ in _forms()[0]}


def _forward(part: np.ndarray) -> np.ndarray:
    square = np.zeros((BLOCK, BLOCK), np.float32)
    square[:part.shape[0], :part.shape[1]] = part != 0
    return cv2.dft(square, flags=cv2.DFT_COMPLEX_OUTPUT).view(np.complex64)[..., 0]


def _counts_in_block(dark: np.ndarray, own: np.ndarray) -> Callable[[str], tuple[np.ndarray, np.ndarray]]:
    """For a form's name: at every placement wholly inside these two masks, how many pixels of its outline fall on `dark` and how many of
    its own on `own`, nearly: what two correlations give."""
    rows, columns = dark.shape[0] - OUT, dark.shape[1] - OUT
    its_dark, its_own = _forward(dark), 1j * _forward(own)

    def counts(name: str) -> tuple[np.ndarray, np.ndarray]:
        outline, mine = _transformed()[name]
        back = cv2.dft((its_dark * outline + its_own * mine)[..., None].view(np.float32), flags=cv2.DFT_INVERSE | cv2.DFT_SCALE)
        return back[:rows, :columns, 0], back[:rows, :columns, 1]

    return counts


def _near_mask(area: np.ndarray, near: dict[tuple[int, int, int], np.ndarray], colour: tuple[int, int, int]) -> np.ndarray:
    """Where a browser's area is near this colour, padded: made once a search, when first needed, and kept in `near`."""
    if colour not in near:
        near[colour] = _padded(_near(area, colour, NEAR_HAND_PICTURE))
    return near[colour]


def _counted(mask: np.ndarray, part: np.ndarray, ys: np.ndarray, xs: np.ndarray) -> np.ndarray:
    """At each of these placements, how many of the part's pixels fall on the mask (padded): what `cv2.matchTemplate` gives
    there, counted directly."""
    windows = np.lib.stride_tricks.sliding_window_view(mask, (SIZE, SIZE))[ys, xs]
    return np.einsum("nij,ij->n", windows, part)


@lru_cache(maxsize=32)
def _small_fewest(height: int, width: int) -> np.ndarray:
    """`_fewest_inside` for an area of at most SIZE by SIZE."""
    return np.maximum(np.minimum.reduce(_small_inside(height, width)[0]), HAND_SEEN)


def _fewest_inside(height: int, width: int) -> np.ndarray:
    """Per placement, the fewest own pixels any form has inside an area of this size, and never fewer than HAND_SEEN: the
    fewest pixels of the forms' own colours a placement's 32 by 32 square must hold for any form to fit there."""
    return _Inside(_small_fewest(min(height, SIZE), min(width, SIZE)), height, width)[:, :]


def _regions(exact: np.ndarray) -> tuple[np.ndarray, np.ndarray, list[tuple[int, int, int, int]]]:
    """The cheap first test, in the game's pictures. For each placement, how many of the area's pixels in its 32 by 32 square
    have one of the forms' own colours (`exact` is where they do, padded); each placement's group, numbered from 1 (0 for
    none), of touching placements where that count is at least `_fewest_inside`; and each group's box (top, left, height,
    width), in placements, in the order of its number. A form fits only where every one of
    its own pixels inside the area has one of those colours, so at no placement outside these boxes, and only where the count
    is at least its own pixels inside (`_exact_candidates`). One box sum over the area, instead of a correlation per form over
    all of it: in a shop window of 376 by 461 the search took 10.7 ms, nearly 6 of them those correlations. Work item
    2026-12-14-the-shop-recording-s-50-ms-frame-test-fails-under-load-since-the-pointer-s-hand-search-17-7-ms-a-frame-alone."""
    height, width = exact.shape[0] - OUT, exact.shape[1] - OUT  # placements, as `cv2.matchTemplate` gives them
    held = cv2.boxFilter(exact, -1, (SIZE, SIZE), normalize=False, anchor=(0, 0), borderType=cv2.BORDER_CONSTANT)[:height, :width]
    possible = (held >= _fewest_inside(height - OUT, width - OUT) - 0.5).astype(np.uint8)
    if not possible.any():
        return held, possible, []
    count, groups, stats, _ = cv2.connectedComponentsWithStats(possible)
    return held, groups, [(int(top), int(left), int(tall), int(wide)) for left, top, wide, tall, _ in stats[1:count]]


def _exact_candidates(exact: np.ndarray, held: np.ndarray, groups: np.ndarray, mine: np.ndarray, own_in: _Inside,
                      regions: list[tuple[int, int, int, int]]) -> tuple[np.ndarray, np.ndarray]:
    """The placements (rows, columns, row by row) where every one of the form's own pixels inside the area has one of the own
    colours and HAND_SEEN of them are inside: the same placements a correlation over the whole area would give, looked for
    only in each group's placements (`_regions`; boxes may overlap, so each box is cut to its own group), and correlated only
    in a box where `held` reaches the form's own pixels inside at one of them."""
    rows, columns = [], []
    for number, (top, left, tall, wide) in enumerate(regions, 1):
        box = np.s_[top:top + tall, left:left + wide]
        inside = own_in[box]
        may = (groups[box] == number) & (held[box] >= inside - 0.5) & (inside >= HAND_SEEN - 0.5)
        if not may.any():
            continue
        got = cv2.matchTemplate(exact[top:top + tall + OUT, left:left + wide + OUT], mine, cv2.TM_CCORR)
        ys, xs = np.nonzero(may & (got >= inside - 0.5))
        rows.append(ys + top)
        columns.append(xs + left)
    if not rows:
        return np.empty(0, np.intp), np.empty(0, np.intp)
    ys, xs = np.concatenate(rows), np.concatenate(columns)
    order = np.lexsort((xs, ys))  # row by row, as `np.nonzero` over the whole area gives them
    return ys[order], xs[order]


def _overlap(start: int, length: int) -> tuple[int, int]:
    """The part of a form's 32 pixels, from `start`, that lies within 0 to `length`."""
    return max(start, 0), min(start + SIZE, length)
