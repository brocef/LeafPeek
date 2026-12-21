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

from functools import cache, lru_cache
from pathlib import Path

import cv2
import numpy as np

from leafpeek.builtin import slots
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
# (`_browser_placements`, `_counted`). Counting at 171 placements took 0.05 ms, at 512 0.13 ms, at 1,446 0.36 ms; one
# correlation over a player shop's counts (281 by 79 placements) 0.19 ms.
FEW_TO_COUNT = 256
# How far below a test's limit a placement's count must be for the quick test to rule it out (`_may_pass`).
SURE = 0.125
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


def _padded(mask: np.ndarray) -> np.ndarray:
    """The mask, as float, with OUT pixels of nothing on every side."""
    return np.pad(mask.astype(np.float32), OUT)


@lru_cache(maxsize=32)  # window sizes are few; a size from elsewhere must not grow it without end
def _inside(height: int, width: int) -> tuple[list[np.ndarray], list[np.ndarray], list[np.ndarray]]:
    """Per form and placement, how many of its own pixels, of all its pixels, and of its black outline pixels fall inside an
    area of this size."""
    inside = _padded(np.ones((height, width), bool))
    forms = _forms()[0]
    own = [cv2.matchTemplate(inside, form[3].astype(np.float32), cv2.TM_CCORR) for form in forms]
    every = [cv2.matchTemplate(inside, form[1].astype(np.float32), cv2.TM_CCORR) for form in forms]
    outline = [cv2.matchTemplate(inside, form[4][BLACK], cv2.TM_CCORR) for form in forms]
    return own, every, outline


def _near(area: np.ndarray, colour: tuple[int, int, int], limit: int) -> np.ndarray:
    """Where the area's colour is within `limit` of this one in each channel."""
    low = np.clip(np.array(colour, np.int16) - limit, 0, 255).astype(np.uint8)
    high = np.clip(np.array(colour, np.int16) + limit, 0, 255).astype(np.uint8)
    return cv2.inRange(area, low, high) > 0


def hand_over(area: np.ndarray) -> np.ndarray | None:
    """Where the pointer's hand is over this area (blue, green, red), as a true/false mask of its size, or None when it is not:
    the form placed where `finds` found it (in a browser's pictures, only the best-fitting of placements that overlap), widened by a pixel all round in a browser's pictures, for the blur."""
    found = finds(area)
    if not found:
        return None
    height, width = area.shape[:2]
    solid = {form[0]: form[1] for form in _forms()[0]}
    mask = np.zeros((height, width), bool)
    for name, top, left in found:
        (y0, y1), (x0, x1) = _overlap(top, height), _overlap(left, width)
        mask[y0:y1, x0:x1] |= solid[name][y0 - top:y1 - top, x0 - left:x1 - left]
    if from_browser():
        mask = cv2.dilate(mask.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    return mask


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
    own = np.logical_or.reduce([_near(area, c, limit) for c in own_colours])
    if int(own.sum()) < HAND_SEEN:
        return []
    own_inside, every_inside, outline_inside = _inside(height, width)
    found: list[tuple[str, int, int]] = []
    shared: list[tuple[float, str, int, int]] = []  # a browser's placements, with their share
    if browser:
        near: dict[tuple[int, int, int], np.ndarray] = {}  # each colour's, made when a form with candidates needs it
        way = {"outline first": True}  # how the quick test begins for the forms left (`_browser_placements`)
        rough = (_padded((area <= DARK_LIMIT).all(-1)), _padded((area >= 255 - limit).all(-1)), _padded(own))
    else:
        exact = _padded(own)
        held, groups, regions = _regions(exact)
        if not regions:
            return []
    for (name, solid, colours, mine, by_colour, other), own_in, every_in, outline_in in zip(forms, own_inside, every_inside, outline_inside):
        if browser and BROWSER_FORMS_ONLY_UNCOVERED and other.any():
            continue
        if browser:
            shared += _browser_placements(area, rough, near, way, name, mine, by_colour, own_in, every_in, outline_in)
            continue
        ys, xs = _exact_candidates(exact, held, groups, mine.astype(np.float32), own_in, regions)
        for y, x in zip(ys, xs):  # the game's pictures: every pixel inside the area exactly the form's
            (y0, y1), (x0, x1) = _overlap(y - OUT, height), _overlap(x - OUT, width)
            part = solid[y0 - y + OUT:y1 - y + OUT, x0 - x + OUT:x1 - x + OUT]
            if (area[y0:y1, x0:x1][part] == colours[y0 - y + OUT:y1 - y + OUT, x0 - x + OUT:x1 - x + OUT][part]).all():
                found.append((name, int(y) - OUT, int(x) - OUT))
    for share, name, top, left in sorted(shared, key=lambda placement: (-placement[0], placement[1:])):
        if all(abs(top - other[1]) >= SIZE or abs(left - other[2]) >= SIZE for other in found):
            found.append((name, top, left))
    return found


def _browser_placements(area: np.ndarray, rough: tuple[np.ndarray, np.ndarray, np.ndarray], near: dict[tuple[int, int, int], np.ndarray],
                        way: dict[str, bool], name: str, mine: np.ndarray, by_colour: dict[tuple[int, int, int], np.ndarray],
                        own_in: np.ndarray, every_in: np.ndarray, outline_in: np.ndarray) -> list[tuple[float, str, int, int]]:
    """In a browser's pictures, one form's placements that fit the area, each with its share (`search`). `rough`: where the
    area is dark, where it is near white, and where it is near one of the forms' own colours, each padded; `near`: each
    colour's padded mask, made when first needed and kept for the other forms; `way`: whether the quick test still begins
    with the outline, kept for the other forms.

    The tests, as they were before the quick test: HAND_SHARE of the form's own pixels near one of the own colours (test 1),
    then HAND_SHARE of all its pixels by the rough masks (test 2), both correlated over the whole area; then, over the box
    round the candidates left, HAND_SHARE of its pixels near their colour and OUTLINE_SHARE of its black outline near black.
    They are made below unchanged, with the same correlations over the same boxes, for every form the quick test does not
    rule out, so they decide every placement as before.

    In browser pictures of player shops and the inventory, tests 1 and 2 leave a few placements spread over the area (the
    windows' cream is near the hand's colours), so each colour was correlated over most of it, and the outline then ruled out
    nearly every form. So the quick test begins with the outline over the whole area, and counts the other tests at the few
    placements left (`_may_pass_by_outline`): one correlation, or two, instead of three and the box's. Once a form passes it,
    the hand is likely there, and most of the other forms fit it too (45 of 56 in the browser pictures with the hand over the
    inventory), so for them the quick test would only add work: they go through the tests alone. Work item
    2026-12-21-find-the-pointer-s-hand-faster-in-browser-pictures."""
    mine = mine.astype(np.float32)
    own_got = None
    if way["outline first"]:
        passes, own_got = _may_pass_by_outline(area, rough, near, mine, by_colour, own_in, every_in, outline_in)
        if not passes:
            return []
        way["outline first"] = False
    if own_got is None:
        own_got = cv2.matchTemplate(rough[2], mine, cv2.TM_CCORR)
    candidates = (own_got >= HAND_SHARE * own_in - 0.5) & (own_got >= HAND_SEEN - 0.5)
    if not candidates.any():
        return []
    got = own_got + sum(cv2.matchTemplate(mask, part, cv2.TM_CCORR)
                        for mask, part in zip(rough[:2], (by_colour.get(BLACK), by_colour.get(WHITE))) if part is not None)
    candidates &= got >= HAND_SHARE * every_in - 0.5
    if not candidates.any():  # nearly always: much quicker to ask than to list them
        return []
    ys, xs = np.nonzero(candidates)
    # The share of the form's pixels near their colour, worked out only round the candidates.
    top, bottom, left, right = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    hits = np.zeros((bottom - top, right - left), np.float32)
    for colour, where in by_colour.items():
        these = cv2.matchTemplate(np.ascontiguousarray(_near_mask(area, near, colour)[top:bottom + OUT, left:right + OUT]), where, cv2.TM_CCORR)
        hits += these
        if colour == BLACK:
            outline = these
    return [(float(hits[y - top, x - left] / every_in[y, x]), name, int(y) - OUT, int(x) - OUT) for y, x in zip(ys, xs)
            if hits[y - top, x - left] >= HAND_SHARE * every_in[y, x] - 0.5
            and outline[y - top, x - left] >= OUTLINE_SHARE * outline_in[y, x] - 0.5]


# The quick test. It rules a placement out only when its count falls short of a test's limit by more than SURE. A count is a
# whole number of pixels, and the limits (a share of a count, less 0.5) fall on quarters; a correlation's result is off its
# count by at most 6e-5 (measured on Windows, where it depends on the box; none on the Mac). So a placement ruled out is one
# the tests refuse, whatever box they correlate over, and the quick test rules out every placement they refuse.

def _may_pass_by_outline(area: np.ndarray, rough: tuple[np.ndarray, np.ndarray, np.ndarray], near: dict[tuple[int, int, int], np.ndarray],
                         mine: np.ndarray, by_colour: dict[tuple[int, int, int], np.ndarray], own_in: np.ndarray, every_in: np.ndarray,
                         outline_in: np.ndarray) -> tuple[bool, np.ndarray | None]:
    """Whether a placement may pass every test (`_browser_placements`), beginning with the outline over the whole area; and
    test 1's correlation when it was made, which is the tests' own. Test 1 is counted at the placements the outline leaves
    (`_counted`) when they are few (FEW_TO_COUNT), and correlated over the whole area otherwise; then test 2 and the last two
    are counted at the placements left, if few."""
    outlined = cv2.matchTemplate(_near_mask(area, near, BLACK), by_colour[BLACK], cv2.TM_CCORR) >= OUTLINE_SHARE * outline_in - 0.5 - SURE
    outlined &= own_in >= HAND_SEEN - 0.5  # a placement with fewer of the form's own pixels inside fails test 1
    own_got = None
    if np.count_nonzero(outlined) <= FEW_TO_COUNT:  # much quicker to ask than to list them
        ys, xs = np.nonzero(outlined)
        got = _counted(rough[2], mine, ys, xs)
        may = (got >= HAND_SHARE * own_in[ys, xs] - 0.5 - SURE) & (got >= HAND_SEEN - 0.5 - SURE)
        ys, xs, got = ys[may], xs[may], got[may]
    else:
        own_got = cv2.matchTemplate(rough[2], mine, cv2.TM_CCORR)
        outlined &= (own_got >= HAND_SHARE * own_in - 0.5 - SURE) & (own_got >= HAND_SEEN - 0.5 - SURE)
        if np.count_nonzero(outlined) > FEW_TO_COUNT:
            return True, own_got
        ys, xs = np.nonzero(outlined)
        got = own_got[ys, xs]
    parts = (by_colour.get(BLACK), by_colour.get(WHITE))
    got = got + sum(_counted(mask, part, ys, xs) for mask, part in zip(rough[:2], parts) if part is not None)  # test 2
    may = got >= HAND_SHARE * every_in[ys, xs] - 0.5 - SURE
    return bool(may.any()) and _may_pass(area, near, by_colour, ys[may], xs[may], every_in, outline_in), own_got


def _may_pass(area: np.ndarray, near: dict[tuple[int, int, int], np.ndarray], by_colour: dict[tuple[int, int, int], np.ndarray],
              ys: np.ndarray, xs: np.ndarray, every_in: np.ndarray, outline_in: np.ndarray) -> bool:
    """Whether a placement at these rows and columns may pass the last two tests (`_browser_placements`): its outline, then
    its pixels near their colour, counted at each (`_counted`)."""
    outlined = _counted(_near_mask(area, near, BLACK), by_colour[BLACK], ys, xs) >= OUTLINE_SHARE * outline_in[ys, xs] - 0.5 - SURE
    ys, xs = ys[outlined], xs[outlined]
    if not len(ys):
        return False
    hits = sum(_counted(_near_mask(area, near, colour), where, ys, xs) for colour, where in by_colour.items())
    return bool((hits >= HAND_SHARE * every_in[ys, xs] - 0.5 - SURE).any())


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
def _fewest_inside(height: int, width: int) -> np.ndarray:
    """Per placement, the fewest own pixels any form has inside an area of this size, and never fewer than HAND_SEEN: the
    fewest pixels of the forms' own colours a placement's 32 by 32 square must hold for any form to fit there."""
    return np.maximum(np.minimum.reduce(_inside(height, width)[0]), HAND_SEEN)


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


def _exact_candidates(exact: np.ndarray, held: np.ndarray, groups: np.ndarray, mine: np.ndarray, own_in: np.ndarray,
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
