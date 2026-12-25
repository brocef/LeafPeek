"""Finding the panels in a browser's pictures gives the same answers as before it was made faster (work item
2026-12-21-find-the-panels-faster-in-browser-pictures-look-near-where-each-was-last-and-search-for-the-description).

`places_as_before`, `near_as_before`, `spread_as_before` and `near_dots_as_before` are `Finder.places`, `Finder.near`
(`leafpeek/engine/find.py`), `analysis._spread` and `descriptions._near_dots` as they were before that work, copied from commit
ab8539af. Keep them as they are: they are what the searches are compared with."""

from __future__ import annotations

import time
from contextlib import contextmanager

import cv2
import numpy as np
import pytest
from chrome_like import STARTS, through_browser
from conftest import owner_data_folder
from owner_pictures import readable
from test_before_play import book, doubled, large, noise
from test_descriptions_browser import ground, piece, put

from leafpeek import extend
from leafpeek.builtin import before_play, descriptions as d, inventory, minimap, player_shop, shop
from leafpeek.engine import analysis, colours, find
from leafpeek.engine.analysis import analyse
from leafpeek.engine.loop import BUILT_IN_EXTENSIONS
from leafpeek.frames import data


# --- The searches as they were at ab8539af

def places_as_before(finder, pixels):
    """`Finder.places` at ab8539af."""
    height, width = finder._picture.shape
    rows, columns = pixels.shape[0] - height + 1, pixels.shape[1] - width + 1
    if rows <= 0 or columns <= 0:
        return []
    packed = find._packed(pixels)
    possible = np.ones((rows, columns), bool)
    for y, x in finder._points[:2]:
        possible &= packed[y:y + rows, x:x + columns] == finder._picture[y, x]
    tops, lefts = np.divmod(np.flatnonzero(possible), columns)
    for y, x in finder._points[2:]:
        fits = packed[tops + y, lefts + x] == finder._picture[y, x]
        tops, lefts = tops[fits], lefts[fits]
    return [(int(x), int(y)) for y, x in zip(tops, lefts) if (packed[y:y + height, x:x + width] == finder._picture)[finder._only].all()]


def near_as_before(finder, pixels, limit, rough=find.ROUGH):
    """`Finder.near` at ab8539af."""
    height, width = finder._bgr.shape[:2]
    rows, columns = pixels.shape[0] - height + 1, pixels.shape[1] - width + 1
    if rows <= 0 or columns <= 0:
        return []
    pixels = np.ascontiguousarray(pixels)
    possible = None
    for y, x in finder._points[:1 if len(set(finder._bgr[finder._points[0]].tolist())) > 1 else 2]:
        colour = finder._bgr[y, x].astype(int)
        fits = cv2.inRange(pixels[y:y + rows, x:x + columns], np.clip(colour - rough, 0, 255), np.clip(colour + rough, 0, 255))
        possible = fits if possible is None else possible & fits
    tops, lefts = find._listed(possible)
    for y, x in finder._points:
        fits = (np.abs(pixels[tops + y, lefts + x].astype(np.int16) - finder._bgr[y, x]) <= rough).all(axis=-1)
        tops, lefts = tops[fits], lefts[fits]
    if len(tops) > find.MOST:
        return []
    only = finder._only[..., None]
    scores = [float((((pixels[y:y + height, x:x + width].astype(np.int32) - finder._bgr) ** 2) * only).sum()) / (finder._only.sum() * 3)
              for y, x in zip(tops, lefts)]
    near = [(score, int(x), int(y)) for score, y, x in zip(scores, tops, lefts) if score < limit]
    return [min(near)[1:]] if near else []


def spread_as_before(pixels, top, left, down, across):
    """`analysis._spread` at ab8539af."""
    y, x = 2 * max(0, top - 8) + down, 2 * max(0, left) + across
    area = pixels[y:y + 60, x:x + 1120]
    area = area[:area.shape[0] // 2 * 2, :area.shape[1] // 2 * 2].astype(np.int16)
    if not area.size:
        return float("inf")
    blocks = area.reshape(area.shape[0] // 2, 2, area.shape[1] // 2, 2, -1)
    return float(np.abs(blocks - blocks.mean(axis=(1, 3), keepdims=True)).mean())


def near_dots_as_before(pixels):
    """`descriptions._near_dots` at ab8539af, which was given the picture's brightness."""
    light = d._light(pixels)
    low, high = (np.clip(np.array(d.DOT) + sign * d.N_DOT.channel, 0, 255).tolist() for sign in (-1, 1))
    may_be = cv2.inRange(pixels, tuple(low), tuple(high))
    for n, weights in enumerate(colours.SENDERS):
        middle = float(np.array(d.DOT) @ weights)
        fits = cv2.inRange(light[..., n], middle - d.N_DOT.light - 1, middle + d.N_DOT.light + 1)
        either = fits if n == 0 else cv2.bitwise_or(either, fits)
    may_be = cv2.erode(cv2.bitwise_and(may_be, either), d.DOT_SHAPE.astype(np.uint8), borderType=cv2.BORDER_CONSTANT, borderValue=0) > 0
    alone = may_be.copy()
    alone[:, 1:] &= ~may_be[:, :-1]
    alone[:, :-1] &= ~may_be[:, 1:]
    ys, xs = (at - 2 for at in np.nonzero(alone))
    inside = (xs >= d.DOT_AT[0]) & (ys >= d.DOT_AT[1]) & (ys - d.DOT_AT[1] + d.NAME_HEIGHT <= pixels.shape[0])
    ys, xs = ys[inside], xs[inside]
    around = pixels[ys[:, None, None] + np.arange(5)[:, None], xs[:, None, None] + np.arange(5)]
    off, bluer = colours.light_off(around, d.DOT), around[..., 0].astype(np.int16) - around[..., 2]
    fits = (off[:, d.DOT_SHAPE] <= d.N_DOT.light).all(axis=1) & (bluer[:, d.DOT_SHAPE] >= d.DOT_BLUER).all(axis=1)
    fits &= (off[:, ~d.DOT_SHAPE] >= d.AROUND_DOT).sum(axis=1) >= d.FEWEST_AROUND
    return [(x, y) for x, y in zip(xs[fits].tolist(), ys[fits].tolist())
            if d._tinted(pixels[y + d.DOT_MARGIN[0]:y + d.DOT_MARGIN[1], x - d.DOT_AT[0]:x - d.DOT_AT[0] + 2], d.NEAR_TINT).mean() >= d.DOT_TINT]


@contextmanager
def as_before():
    """The four searches as they were, in place of today's, for as long as it lasts."""
    kept = find.Finder.places, find.Finder.near, analysis._spread, d._near_dots
    find.Finder.places, find.Finder.near, analysis._spread, d._near_dots = places_as_before, near_as_before, spread_as_before, near_dots_as_before
    try:
        yield
    finally:
        find.Finder.places, find.Finder.near, analysis._spread, d._near_dots = kept


# --- Made pictures

SIZE = (400, 640)
# Each window's finder, with the limits its panel uses in a browser's pictures
FINDERS = {"inventory": (inventory._title, inventory.NEAR_TITLE, find.ROUGH), "minimap": (minimap._world, minimap.N_WORLD, minimap.WORLD_ROUGH),
           "shop": (shop._coin, shop.NEAR_COIN, find.ROUGH), "player_shop": (player_shop._coin, player_shop.NEAR_COIN, find.ROUGH)}
PIECE = "Dark Pilfer"  # a committed description (test_descriptions_browser.PIECES)


def pasted(pixels, picture, x, y):
    """The picture drawn with its corner at (x, y), the part outside cut off."""
    height, width = picture.shape[:2]
    top, left = max(0, -y), max(0, -x)
    bottom, right = min(height, pixels.shape[0] - y), min(width, pixels.shape[1] - x)
    if bottom > top and right > left:
        pixels[y + top:y + bottom, x + left:x + right] = picture[top:bottom, left:right]
    return pixels


def scene(seed, windows=(), box=None, size=SIZE):
    """A made picture of the game's size: a calm ground, each window's own picture (a finder's) at its place, and a description."""
    pixels = ground(seed, size, colourful=0.4)
    for name, (x, y) in windows:
        pasted(pixels, FINDERS[name][0]()._bgr, x, y)
    if box is not None:
        put(pixels, piece(PIECE), box)
    return pixels


def sent(pixels, start, seed=3):
    seen = through_browser(pixels, *start, seed=seed, noise=1.0)
    seen.flags.writeable = False
    return seen


@pytest.fixture(scope="module")
def made():
    """Made pictures as a browser sends them, at each start: every window at a seeded place, some cut by an edge, and none."""
    rng = np.random.default_rng(5)
    found = []
    for n, start in enumerate(STARTS):
        places = [(name, (int(rng.integers(-20, SIZE[1] - 10)), int(rng.integers(-10, SIZE[0] - 8)))) for name in FINDERS]
        found.append(sent(scene(n, places, box=(int(rng.integers(10, 300)), int(rng.integers(10, 150)))), start))
        found.append(sent(scene(n + 10, [(name, (30 + 150 * i, 40 + 70 * i)) for i, name in enumerate(FINDERS)]), start))
        found.append(sent(scene(n + 20), start))
    return found


@pytest.fixture(autouse=True)
def browser():
    with extend._reading_as(True, "windows"):
        yield


# --- Criterion 1: the same answers

@pytest.mark.parametrize("many", [0, 8000, 10 ** 9])
@pytest.mark.parametrize("name", FINDERS)
def test_near_gives_the_same_place_on_made_pictures(made, name, many, monkeypatch):
    monkeypatch.setattr(find, "MANY", many)
    finder, limit, rough = FINDERS[name][0](), *FINDERS[name][1:]
    for pixels in made:
        for each in (limit, 0, 10 ** 9):
            assert finder.near(pixels, each, rough) == near_as_before(finder, pixels, each, rough)


def test_near_gives_nothing_where_too_many_places_are_left(made, monkeypatch):
    finder = shop._coin()
    pixels = scene(1, [("shop", (40 + 30 * i, 60 + 20 * i)) for i in range(6)])
    assert len(near_as_before(finder, pixels, 10 ** 9)) == 1
    monkeypatch.setattr(find, "MOST", 3)
    assert finder.near(pixels, 10 ** 9) == near_as_before(finder, pixels, 10 ** 9) == []


def test_of_two_equal_places_near_keeps_the_same_one():
    finder = inventory._title()
    pixels = scene(2, [("inventory", (300, 200)), ("inventory", (40, 200)), ("inventory", (200, 60))])
    assert finder.near(pixels, 1) == near_as_before(finder, pixels, 1) == [(40, 200)]


def score(finder, pixels, x, y):
    """A place's score as `Finder.near` worked it out at ab8539af."""
    height, width = finder._bgr.shape[:2]
    part = pixels[y:y + height, x:x + width].astype(np.int32)
    return float((((part - finder._bgr) ** 2) * finder._only[..., None]).sum()) / (finder._only.sum() * 3)


@pytest.mark.parametrize("name", FINDERS)
def test_a_place_exactly_at_the_limit_is_left_out(made, name):
    finder, _, rough = FINDERS[name][0](), *FINDERS[name][1:]
    pixels = made[1]  # every window there, at a known place
    (x, y), = near_as_before(finder, pixels, 10 ** 9, rough)
    at = score(finder, pixels, x, y)
    assert at > 0
    assert finder.near(pixels, at, rough) == near_as_before(finder, pixels, at, rough)
    assert (x, y) not in finder.near(pixels, at, rough)
    above = float(np.nextafter(at, np.inf))
    assert finder.near(pixels, above, rough) == near_as_before(finder, pixels, above, rough) == [(x, y)]


def test_a_place_whose_sample_fits_but_whose_whole_does_not_is_left_out():
    """The pixels outside the sample (every 3rd row and 4th column) and outside the first few that are checked are turned to their
    opposites, so the sample alone scores 0 and the whole far above the limit."""
    finder = inventory._title()
    damaged = finder._bgr.copy()
    keep = np.zeros(damaged.shape[:2], bool)
    keep[::find.SAMPLE[0], ::find.SAMPLE[1]] = True
    for y, x in finder._points:
        keep[y, x] = True
    damaged[~keep] = 255 - damaged[~keep]
    pixels = pasted(scene(3), damaged, 120, 90)
    whole = score(finder, pixels, 120, 90)
    assert whole > 1000
    for limit in (1, whole, whole + 1):
        assert finder.near(pixels, limit) == near_as_before(finder, pixels, limit)
    assert finder.near(pixels, whole + 1) == [(120, 90)]


def test_a_place_whose_difference_is_all_in_the_sample_is_kept_just_under_the_limit():
    """The other way round: the sample alone holds the whole sum, so a place just under the limit is kept only if the sample is
    held to the limit and no more."""
    finder = inventory._title()
    changed = finder._bgr.copy().astype(np.int16)
    sample = np.zeros(changed.shape[:2], bool)
    sample[::find.SAMPLE[0], ::find.SAMPLE[1]] = True
    for y, x in finder._points:
        sample[y, x] = False
    changed[sample] = np.clip(changed[sample] + np.where(changed[sample] > 127, -30, 30), 0, 255)
    pixels = pasted(scene(3), changed.astype(np.uint8), 120, 90)
    whole = score(finder, pixels, 120, 90)
    assert whole > 0
    above = float(np.nextafter(whole, np.inf))
    assert finder.near(pixels, above) == near_as_before(finder, pixels, above) == [(120, 90)]
    assert finder.near(pixels, whole) == near_as_before(finder, pixels, whole)


def test_near_and_places_count_only_the_pixels_that_count():
    rng = np.random.default_rng(7)
    picture = rng.integers(0, 256, (12, 30, 3), np.uint8)
    only = rng.random((12, 30)) < 0.6
    finder = find.Finder(picture, only)
    pixels = scene(4)
    for x, y in ((20, 30), (300, 200), (620, 380)):
        cover = pixels[y:y + 12, x:x + 30]
        cover[only[:cover.shape[0], :cover.shape[1]]] = picture[:cover.shape[0], :cover.shape[1]][only[:cover.shape[0], :cover.shape[1]]]
    for limit in (1, 400, 10 ** 9):
        assert finder.near(pixels, limit) == near_as_before(finder, pixels, limit)
    assert finder.places(pixels) == places_as_before(finder, pixels)
    assert sorted(finder.places(pixels)) == [(20, 30), (300, 200)]


@pytest.mark.parametrize("name", FINDERS)
def test_places_gives_the_same_places(name):
    finder = FINDERS[name][0]()
    height, width = finder._bgr.shape[:2]
    pixels = scene(5, [(name, (10, 20)), (name, (400, 300)), (name, (SIZE[1] - width, SIZE[0] - height)), (name, (600, -3))])
    pixels.flags.writeable = False
    assert finder.places(pixels) == places_as_before(finder, pixels)
    assert len(finder.places(pixels)) == 3
    changed = pixels.copy()
    y, x = finder._points[-1]
    changed[20 + y, 10 + x] = 255 - changed[20 + y, 10 + x]
    assert finder.places(changed) == places_as_before(finder, changed)
    assert len(finder.places(changed)) == 2


@pytest.mark.parametrize("name", FINDERS)
def test_a_picture_smaller_than_the_window_has_no_place(name):
    finder = FINDERS[name][0]()
    height, width = finder._bgr.shape[:2]
    for size in ((height - 1, width + 5), (height + 5, width - 1), (height, width)):
        pixels = np.zeros(size + (3,), np.uint8)
        pasted(pixels, finder._bgr, 0, 0)
        assert finder.places(pixels) == places_as_before(finder, pixels)
        assert finder.near(pixels, 10 ** 9) == near_as_before(finder, pixels, 10 ** 9)


def test_spread_is_the_same_number():
    rng = np.random.default_rng(9)
    for height, width in ((1440, 2560), (1441, 2561), (150, 2300), (80, 700), (3, 5)):
        pixels = rng.integers(0, 256, (height, width, 3), np.uint8)
        rows, columns = pixels[1::2, 1::2].shape[:2]
        pixels[:2 * rows:2, :2 * columns:2] = pixels[1::2, 1::2]  # some blocks nearly even
        for top, left in ((650, 400), (0, 0), (-5, -9), (height // 2 - 3, width // 2 - 500), (height, 0), (0, width)):
            for down, across in STARTS:
                assert analysis._spread(pixels, top, left, down, across) == spread_as_before(pixels, top, left, down, across)
    assert analysis._spread(np.zeros((10, 10, 3), np.uint8), 100, 0, 0, 0) == float("inf")


def boxes_as_before(pixels):
    """`descriptions._near_line_boxes` at 73bf81fc up to its last step, the rows in which a run of white was looked for."""
    light, (height, width), half = d._light(pixels), pixels.shape[:2], d.WIDTH // 2
    columns = np.concatenate([np.zeros((1, len(range(0, width, half))), bool), (light[:, ::half] >= 255 - d.N_LINE.light - 1).any(axis=-1)])
    here, above = columns[1:, :-1] & columns[1:, 1:], columns[:-1, :-1] & columns[:-1, 1:]
    rows = np.flatnonzero((here & ~above).any(axis=1))
    rows = rows[(rows >= -d.JOB_ROWS[0]) & (rows + d.STATS + d.MARK[0] < height)]
    white = np.zeros((len(rows), width + 2), np.int32)
    white[:, 1:-1] = d._is(colours.in_inks(pixels[rows], (d.N_LINE,)), d.WHITE)
    before = np.cumsum(white, axis=1)
    run = (before[:, d.WIDTH:-1] - before[:, :-d.WIDTH - 1] == d.WIDTH) & (white[:, :-d.WIDTH - 1] == 0) & (white[:, d.WIDTH + 1:] == 0)
    return [(int(x), int(rows[n])) for n, x in np.argwhere(run)]


def test_every_white_line_is_still_looked_at(monkeypatch):
    """Every run of white that was found before is found, wherever it begins, also in a row chosen for another run beside it."""
    monkeypatch.setattr(d, "JOBS", {})  # every line whose first stat's mark is there counts as a box
    found = 0
    for seed in range(12):
        rng = np.random.default_rng(seed)
        pixels = np.full((420, 900, 3), (90, 45, 45), np.uint8)
        for n in range(4):
            y, x, wide = 40 + 90 * n, int(rng.integers(0, 900 - d.WIDTH)), d.WIDTH + int(rng.integers(-1, 2)) * (n % 2)
            pixels[y - int(rng.integers(0, 2)) * 3:y + 1, 0:max(0, x - 1)] = 255  # another white area in the same row
            pixels[y, x:x + wide] = np.clip(255 - rng.integers(0, 12, (len(pixels[y, x:x + wide]), 1)), 0, 255)
            pixels[y + d.STATS + d.MARK[0], x + d.MARK[1]:x + d.MARK[2]] = d.CAN
        expected = [(x, y) for x, y in boxes_as_before(pixels)
                    if d._is(colours.in_inks(pixels[y + d.STATS + d.MARK[0]:y + d.STATS + d.MARK[0] + 1, x + d.MARK[1]:x + d.MARK[2]], (d.N_ANY_CAN,)), d.CAN).all()]
        assert d._near_line_boxes(pixels) == expected
        found += len(expected)
    assert found >= 12


@pytest.mark.parametrize("most", [0, 10 ** 9], ids=["whole-picture", "every-third"])
def test_a_dot_is_found_at_every_place_of_the_grid(most, monkeypatch):
    """At each of the 9 ways a place can lie to every third pixel, at the picture's corners, side by side, and among noise: the places the
    exact rules are asked for are those they were asked for before, less only some that are not blue enough or lie in an even area."""
    monkeypatch.setattr(d, "MOST_COLOURED", most)
    rng = np.random.default_rng(5)
    pixels = np.full((66, 92, 3), (90, 45, 45), np.uint8)
    places = [(2 + 7 * (n // 9) + n % 3, 2 + 9 * (n % 9) + n // 3 % 3) for n in range(63)] + [(63, 89), (63, 2), (2, 89)]
    for y, x in [*places, (55, 40), (55, 41)]:  # the last two are side by side
        pixels[y - 2:y + 3, x - 2:x + 3][d.DOT_SHAPE] = d.DOT
    noise = np.where(rng.random((60, 90, 1)) < 0.93, np.array(d.DOT, np.uint8), rng.integers(0, 256, (60, 90, 3), np.uint8))
    grey = np.where(rng.random((60, 90, 1)) < 0.93, np.array((190, 182, 170), np.uint8), np.array(d.DOT, np.uint8))  # as bright, but not blue
    for one in (pixels, noise, grey, pixels[:4], pixels[:, :4], np.full((9, 11, 3), d.DOT, np.uint8)):
        one = np.ascontiguousarray(one)
        may_be = cv2.erode(d._may_be_dot(one), d.DOT_SHAPE.astype(np.uint8), borderType=cv2.BORDER_CONSTANT, borderValue=0) > 0
        before = [(int(y), int(x)) for y, x in np.argwhere(may_be) if not may_be[y, max(0, x - 1):x + 2].sum() > 1]
        blue = [(y, x) for y, x in before if (one[y - 2:y + 3, x - 2:x + 3][d.DOT_SHAPE].astype(int) @ (1, 0, -1) >= d.DOT_BLUER).all()]
        # Where all four corners of the 5 x 5 may be the dot's too, the exact rule for what is beside a dot refuses the place
        ground = np.pad(d._may_be_dot(one) > 0, 2)
        blue = [(y, x) for y, x in blue if not ground[y:y + 5:4, x:x + 5:4].all()]
        got = list(zip(*(at.tolist() for at in d._may_have_dots(one))))
        assert got == sorted(got) and set(blue) <= set(got) <= set(before)
    found = set(zip(*(at.tolist() for at in d._may_have_dots(pixels))))
    assert found == set(places)


def test_white_by_whole_numbers_is_the_line_s_white():
    rng = np.random.default_rng(6)
    for low in (0, 190, 225, 238):
        area = rng.integers(low, 256, (40, 700, 3), np.uint8)
        assert np.array_equal(d._as_white_as_the_line(area), d._is(colours.in_inks(area, (d.N_LINE,)), d.WHITE))
    one_channel = np.full((3, 256, 3), 255, np.uint8)  # each channel alone at every value: the brightest colours that have it
    for channel in range(3):
        one_channel[channel, :, channel] = np.arange(256)
    white = d._as_white_as_the_line(one_channel)
    assert np.array_equal(white, d._is(colours.in_inks(one_channel, (d.N_LINE,)), d.WHITE))
    # Blue counts so little that a pixel can be bright enough with a blue that is too far off. With such a green or red it never is, so neither is asked for.
    assert white[0, 195] and not white[0, 194] and white[2, 195] and not white[2, 194]
    assert d._as_white_as_the_line(np.zeros((0, 5, 3), np.uint8)).shape == (0, 5)


def test_the_description_s_dots_are_the_same(made):
    rng = np.random.default_rng(11)
    pictures = [*made, *(sent(scene(30 + n, box=(40 + 90 * n, 30 + 20 * n)), start) for n, start in enumerate(STARTS)),
                rng.integers(0, 256, (300, 500, 3), np.uint8)]
    for pixels in pictures:
        assert d._near_dots(pixels) == near_dots_as_before(pixels)
    assert sum(bool(near_dots_as_before(pixels)) for pixels in pictures) >= 5


# --- Criterion 2: a panel that moves, closes or opens elsewhere

SEQUENCE = [  # each picture's windows and description box, in the order played
    ([("inventory", (100, 50)), ("minimap", (5, 5))], (300, 120)),
    ([("inventory", (100, 50)), ("minimap", (5, 5))], (320, 140)),
    ([("inventory", (420, 200)), ("minimap", (5, 5)), ("shop", (60, 120))], None),
    ([("minimap", (5, 5)), ("shop", (60, 120))], (200, 60)),
    ([("minimap", (300, 5)), ("player_shop", (30, 220))], None),
    ([("inventory", (420, 200)), ("inventory", (40, 300)), ("player_shop", (30, 220))], (380, 30)),
    ([("inventory", (-10, 330))], None),
    ([], None),
    ([("inventory", (100, 50)), ("minimap", (5, 5)), ("shop", (250, 40))], (60, 200)),
]


@pytest.fixture(scope="module")
def sequence():
    return [sent(scene(40, windows, box), STARTS[n % len(STARTS)]) for n, (windows, box) in enumerate(SEQUENCE)]


def located(pictures):
    panels = analysis.panels_by_name(BUILT_IN_EXTENSIONS)
    return [{name: analysis._locate(panel, pixels) for name, panel in panels.items()} for pixels in pictures]


def test_panels_that_move_close_and_open_elsewhere_are_found_as_before(sequence):
    with as_before():
        before = located(sequence)
    found = located(sequence)
    assert found == before
    assert located(sequence[::-1]) == before[::-1]
    open_ = [{name for name, place in one.items() if isinstance(place, analysis.PanelPlace)} for one in found]
    assert {"inventory", "minimap", "shop", "player_shop", "descriptions"} <= set().union(*open_)
    assert any("inventory" not in one for one in open_) and any("descriptions" not in one for one in open_)


# --- Criterion 3: the owner's pictures from a browser

SHARES = owner_data_folder(data.leafpeek_folder()) / "browser-check"


@pytest.mark.owner_data
def test_the_owner_s_browser_pictures_read_the_same():
    """Every 10th picture, in order. The work item's implement round compared every frame of every share, and whole recordings."""
    if not SHARES.is_dir():
        pytest.skip("needs the owner's pictures from a browser (browser-check in the data folder)")
    names = sorted(path.relative_to(SHARES).as_posix() for path in SHARES.glob("*/*.png"))[::10]
    assert len(names) >= 50
    for name, pixels in readable(SHARES, names):
        with as_before():
            before = analyse(pixels, BUILT_IN_EXTENSIONS, browser=True, font_set="windows")
        assert repr(analyse(pixels, BUILT_IN_EXTENSIONS, browser=True, font_set="windows")) == repr(before), name


# --- Criterion 4: less work, counted without a timer

def test_the_description_search_lists_no_whole_picture_with_numpy(made, monkeypatch):
    pixels, sizes, nonzero = made[0], [], np.nonzero

    def counted(array):
        sizes.append(np.size(array))
        return nonzero(array)

    monkeypatch.setattr(np, "nonzero", counted)
    d.DescriptionPanel().locate(pixels)
    assert all(size < pixels.shape[0] * pixels.shape[1] // 2 for size in sizes), sizes


def left_after_points(finder, pixels, rough):
    """How many places `near_as_before` scores: those left after its pixels."""
    height, width = finder._bgr.shape[:2]
    tops, lefts = np.divmod(np.arange((pixels.shape[0] - height + 1) * (pixels.shape[1] - width + 1)), pixels.shape[1] - width + 1)
    for y, x in finder._points:
        fits = (np.abs(pixels[tops + y, lefts + x].astype(np.int16) - finder._bgr[y, x]) <= rough).all(axis=-1)
        tops, lefts = tops[fits], lefts[fits]
    return len(tops)


def test_near_sums_few_places_in_full(monkeypatch):
    """The title, with every pixel but the few checked first turned to its opposite, again and again: each copy is a place left
    after those pixels, and none is near."""
    finder = inventory._title()
    damaged = 255 - finder._bgr
    for y, x in finder._points:
        damaged[y, x] = finder._bgr[y, x]
    pixels = scene(6)
    height, width = damaged.shape[:2]
    for y in range(0, SIZE[0] - height, height + 3):
        for x in range(0, SIZE[1] - width, width + 4):
            pasted(pixels, damaged, x, y)
    places, sums = [], find._sums

    def counted(pixels, template, only, tops, lefts, every=(1, 1)):
        if every == (1, 1):
            places.append(len(tops))
        return sums(pixels, template, only, tops, lefts, every)

    monkeypatch.setattr(find, "_sums", counted)
    assert finder.near(pixels, inventory.NEAR_TITLE) == near_as_before(finder, pixels, inventory.NEAR_TITLE) == []
    assert left_after_points(finder, pixels, find.ROUGH) > 100
    assert sum(places) <= 16, places


# --- Criterion 5: the time, with generous limits

def best_of_five(work):
    work()
    times = []
    for _ in range(5):
        began = time.perf_counter()
        work()
        times.append(time.perf_counter() - began)
    return min(times)


@pytest.mark.timing
def test_the_spread_is_measured_quickly():
    """About 1.2 ms before this work and 0.4 after it, on the Mac where it was measured; 5 ms only fails on a large slowdown."""
    pixels = np.random.default_rng(12).integers(0, 256, (1440, 2560, 3), np.uint8)
    assert best_of_five(lambda: analysis._spread(pixels, 650, 400, 1, 0)) < 0.005


@pytest.mark.timing
def test_the_description_panel_is_looked_for_quickly():
    """About 7.3 ms before this work and 5.4 after it, on a picture of 1280 x 720 on the Mac where it was measured; 25 ms only
    fails on a large slowdown."""
    pixels = sent(scene(50, [("inventory", (500, 300))], (300, 200), size=(720, 1280)), STARTS[1])
    panel = d.DescriptionPanel()
    assert best_of_five(lambda: panel.locate(pixels)) < 0.025


@pytest.mark.timing
@pytest.mark.parametrize("picture", [book, noise, large, lambda: large(noise()), lambda: doubled(noise())], ids=["the book", "no book", "the book at 2560", "no book at 2560", "no book doubled"])
def test_the_book_before_play_is_looked_for_quickly(picture):
    """At most 1 ms more for a picture without a status bar; about 0.04 ms on the Mac where it was measured. With a status bar it is not looked
    for at all (`test_before_play.test_in_play_the_book_is_not_looked_for`)."""
    pixels = picture()
    assert best_of_five(lambda: before_play.book_at(pixels)) < 0.001
