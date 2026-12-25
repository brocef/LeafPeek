"""The search for the pointer's hand in a browser's pictures (`leafpeek.builtin.pointer.search`) gives the same placements as
before its quick test, in less work (work items 2026-12-21-find-the-pointer-s-hand-faster-in-browser-pictures and
2026-12-22-read-each-picture-faster-second-round-skip-what-did-not-change-and-make-npc-shops-cheap-enough-for-a-browser).

`searched_as_before` is the browser search as it was before that work, copied from `leafpeek/builtin/pointer.py` at commit
60b6d706. Keep it as it is: it is what the search is compared with."""

from __future__ import annotations

import time
from contextlib import contextmanager

import cv2
import kept_pictures
import numpy as np
import pytest
from chrome_like import STARTS, starts, through_browser
from conftest import owner_data_folder
from fakes import pasted
from owner_pictures import readable
from test_inventory import window
from test_player_shop_browser import AT, drawn, row

from leafpeek import extend
from leafpeek.builtin import player_shop, pointer
from leafpeek.engine.analysis import analyse
from leafpeek.engine.loop import BUILT_IN_EXTENSIONS
from leafpeek.frames import data, pictures

# The forms searched in a browser's pictures: those with nothing drawn over them (pointer.BROWSER_FORMS_ONLY_UNCOVERED).
SEARCHED = [form[0] for form in pointer._forms()[0] if not form[5].any()]


def correlated(mask, part):
    """At each placement, how many of the part's pixels fall on the mask."""
    return np.rint(cv2.matchTemplate(mask, part, cv2.TM_CCORR))


def searched_as_before(area):
    """`pointer.search` in a browser's pictures at commit 60b6d706, before the quick test: its browser parts. One thing is changed: the counts are rounded, as they are
    now. Unrounded, a count a little off its whole number chose on Windows between two forms that fit equally well."""
    area = np.ascontiguousarray(area)
    height, width = area.shape[:2]
    forms, own_colours = pointer._forms()
    limit = pointer.NEAR_HAND_PICTURE
    own = np.logical_or.reduce([pointer._near(area, c, limit) for c in own_colours])
    if int(own.sum()) < pointer.HAND_SEEN:
        return []
    own_inside, every_inside, outline_inside = ([table[:, :] for table in tables] for tables in pointer._inside(height, width))
    found, shared, out = [], [], pointer.OUT
    black, white = pointer.BLACK, pointer.WHITE
    near = {}
    rough = (pointer._padded((area <= pointer.DARK_LIMIT).all(-1)), pointer._padded((area >= 255 - limit).all(-1)), pointer._padded(own))
    for (name, solid, colours, mine, by_colour, other), own_in, every_in, outline_in in zip(forms, own_inside, every_inside, outline_inside):
        if pointer.BROWSER_FORMS_ONLY_UNCOVERED and other.any():
            continue
        own_got = correlated(rough[2], mine.astype(np.float32))
        candidates = (own_got >= pointer.HAND_SHARE * own_in - 0.5) & (own_got >= pointer.HAND_SEEN - 0.5)
        if not candidates.any():
            continue
        got = own_got + sum(correlated(mask, part)
                            for mask, part in zip(rough[:2], (by_colour.get(black), by_colour.get(white))) if part is not None)
        candidates &= got >= pointer.HAND_SHARE * every_in - 0.5
        if not candidates.any():
            continue
        ys, xs = np.nonzero(candidates)
        top, bottom, left, right = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        hits = np.zeros((bottom - top, right - left), np.float32)
        for colour, where in by_colour.items():
            if colour not in near:
                near[colour] = pointer._padded(pointer._near(area, colour, limit))
            these = correlated(np.ascontiguousarray(near[colour][top:bottom + out, left:right + out]), where)
            hits += these
            if colour == black:
                outline = these
        shared += [(float(hits[y - top, x - left] / every_in[y, x]), name, int(y) - out, int(x) - out) for y, x in zip(ys, xs)
                   if hits[y - top, x - left] >= pointer.HAND_SHARE * every_in[y, x] - 0.5
                   and outline[y - top, x - left] >= pointer.OUTLINE_SHARE * outline_in[y, x] - 0.5]
    for share, name, top, left in sorted(shared, key=lambda placement: (-placement[0], placement[1:])):
        if all(abs(top - other[1]) >= pointer.SIZE or abs(left - other[2]) >= pointer.SIZE for other in found):
            found.append((name, top, left))
    return found


@pytest.fixture(autouse=True)
def browser():
    token = extend._BROWSER.set(True)
    try:
        yield
    finally:
        extend._BROWSER.reset(token)


def form(name):
    return pictures.read(pointer.FOLDER / f"{name}.png", cv2.IMREAD_UNCHANGED)


def inventory():
    """The inventory's window (`test_inventory.window`) with a few items and counts, cut as its reader gets it."""
    return window({0: "1", 3: "63", 9: "552", 14: "17"})[50:326, 100:274]


def counts_column():
    """A player shop's counts column (`player_shop.COUNTS`), cut from a made shop (`test_player_shop_browser.drawn`), as the
    player shop's reader searches it in a browser's pictures."""
    pixels = drawn(row("Screw", 96, count=12), row("Red Potion", 50, count=300), row("Cat Soul", 6300000))
    return pixels[AT[1]:AT[1] + 400, AT[0]:AT[0] + 512][player_shop.COUNTS]


WINDOWS = {"inventory": inventory, "counts": counts_column}


def sent(pixels, start, seed=0):
    """These pixels as Chrome on Windows sends them from this start."""
    return np.ascontiguousarray(through_browser(pixels, *start, seed=seed, noise=1.0, system="windows"))


def with_hand(clean, name, top, left):
    picture = form(name)
    return pasted(clean, picture[..., :3], picture[..., 3] > 0, top, left)


def made(which, start, places=4, seed=0):
    """The window with no hand, and with each searched form at seeded places from 31 pixels outside its top or left to its far
    edge (so that some are cut by an edge), as sent from this start."""
    clean, rng = WINDOWS[which](), np.random.default_rng(seed)
    height, width = clean.shape[:2]
    out = [sent(clean, start, seed)]
    for name in SEARCHED:
        for _ in range(places):
            top, left = int(rng.integers(-31, height)), int(rng.integers(-31, width))
            out.append(sent(with_hand(clean, name, top, left), start, seed))
    return out


# Criterion 1: the same placements on made pictures

@pytest.mark.parametrize("few", [0, 256, 1_000_000], ids=["always-correlate", "as-set", "always-count"])
@pytest.mark.parametrize("which", list(WINDOWS))
@starts
def test_the_search_finds_what_it_found_before(which, start, few, monkeypatch):
    """With the quick test correlating over the whole area (`few` 0), as set, and counting at every placement."""
    monkeypatch.setattr(pointer, "FEW_TO_COUNT", few, raising=False)
    found = 0
    for n, area in enumerate(made(which, start)):
        expected = searched_as_before(area)
        assert pointer.search(area) == expected, n
        found += bool(expected)
    assert found >= 10  # hands were found often enough for the comparison to mean something


def test_nothing_is_found_where_nothing_was():
    flat = np.full((80, 80, 3), 240, np.uint8)
    areas = [sent(flat, start) for start in STARTS]
    for path in sorted(kept_pictures.FOLDER.glob("*.png"))[::7]:
        picture = np.full((96, 96, 3), 221, np.uint8)
        picture[32:64, 32:64] = pictures.read(path)
        areas.append(sent(picture, STARTS[1]))
    for area in areas:
        assert pointer.search(area) == searched_as_before(area) == []


@contextmanager
def pushed_off_whole_numbers(monkeypatch, by=2e-4):
    """Every `cv2.matchTemplate` result pushed off its whole number by up to `by`, as Windows' OpenCV gives them (at most 1.8e-4 measured).
    The push depends only on the result's shape and the place in it, so a placement gets another push in a result over another
    box. The cached counts of each placement inside an area are cleared
    before and after, so that none made with a push is kept."""
    correlate = cv2.matchTemplate

    def pushed(image, template, method, *rest):
        result = correlate(image, template, method, *rest)
        rows, columns = np.indices(result.shape)
        return result + np.float32(by) * (((rows * 7 + columns * 13 + result.shape[0] * 5 + result.shape[1]) % 3) - 1).astype(np.float32)

    pointer._small_inside.cache_clear()
    pointer._small_fewest.cache_clear()
    monkeypatch.setattr(cv2, "matchTemplate", pushed)
    try:
        yield
    finally:
        monkeypatch.setattr(cv2, "matchTemplate", correlate)
        pointer._small_inside.cache_clear()
        pointer._small_fewest.cache_clear()


@pytest.mark.parametrize("which", list(WINDOWS))
def test_correlations_a_little_off_whole_numbers_change_nothing(which, monkeypatch):
    """What the search as before finds with exact correlations, and so does it with these."""
    areas = made(which, STARTS[0], places=3) + made(which, STARTS[3], places=3, seed=1)
    found = [searched_as_before(area) for area in areas]
    with pushed_off_whole_numbers(monkeypatch):
        assert [pointer.search(area) for area in areas] == found
        assert [searched_as_before(area) for area in areas] == found
    assert sum(map(bool, found)) >= 10


def exactly_at_the_outline_s_limit(monkeypatch):
    """The name of the one form searched from here on, the pointing hand, and areas with it: exactly 18 of its 74 outline pixels are black, the fewest that
    pass, and the others a dark grey. At (20, 20), (3, 40) and (45, 2)."""
    name = "pointing"
    forms, colours = pointer._forms()
    pointer._transformed(), pointer._index()  # kept for the whole run of the tests, so made while every form is known
    monkeypatch.setattr(pointer, "_forms", lambda: ([form for form in forms if form[0] == name], colours))
    picture = form(name)
    outline = (picture[..., 3] > 0) & (picture[..., :3] == 0).all(-1)
    assert outline.sum() == 74
    kept = np.zeros(outline.size, bool)
    kept[np.flatnonzero(outline)[:18]] = True
    picture[..., :3][outline & ~kept.reshape(outline.shape)] = 40
    areas = [pasted(np.full((80, 80, 3), 128, np.uint8), picture[..., :3], picture[..., 3] > 0, top, left) for top, left in ((20, 20), (3, 40), (45, 2))]
    return name, areas


def test_a_hand_exactly_at_the_outline_s_limit_is_decided_as_before(monkeypatch):
    """The pointing hand has 74 outline pixels, so its outline passes at exactly 18 near black (0.25 × 74 − 0.5). Here exactly 18
    are black and the others a dark grey (dark for the rough test, not near black). Each correlation over the whole area is
    made 1e-4 low, and one over a smaller box is not, as Windows' results differ with the box: the search as before checks the
    outline over the box round its candidates, so it finds the hand. The quick test checks it over the whole area, so it must
    not refuse a placement for falling short by so little: its margin (pointer.SURE) is what keeps it. Only that form is
    searched, as the pointing hand with its thumb fits this picture better and would hide it."""
    name, areas = exactly_at_the_outline_s_limit(monkeypatch)
    correlate, whole = cv2.matchTemplate, (80 + pointer.OUT, 80 + pointer.OUT)

    def low_over_the_whole_area(image, template, method, *rest):
        result = correlate(image, template, method, *rest)
        inside = image[pointer.OUT:-pointer.OUT, pointer.OUT:-pointer.OUT].all()  # `_inside`'s count of the area itself
        return result - np.float32(1e-4) if result.shape == whole and not inside else result

    pointer._small_inside.cache_clear()  # it holds each form's counts, in `_forms`'s order
    monkeypatch.setattr(cv2, "matchTemplate", low_over_the_whole_area)
    try:
        found = [searched_as_before(area) for area in areas]
        assert found == [[(name, 20, 20)], [(name, 3, 40)], [(name, 45, 2)]]
        assert [pointer.search(area) for area in areas] == found
    finally:
        monkeypatch.setattr(cv2, "matchTemplate", correlate)
        pointer._small_inside.cache_clear()


def exactly_at_the_limit_of_a_share(monkeypatch, which):
    """The same for HAND_SHARE of the form's `own` pixels, or of `all` its pixels: exactly the fewest that pass are left, and the others are a grey that is
    none of the form's colours. Placed over an edge where that makes the limit a whole number."""
    name, limit = "pointing", lambda count: pointer.HAND_SHARE * count - 0.5
    forms, colours = pointer._forms()
    pointer._transformed(), pointer._index()  # as above
    one = next(form for form in forms if form[0] == name)
    solid, own = one[1], one[3]
    top, left = next((top, left) for top in range(0, -20, -1) for left in range(0, -20, -1) if limit((own if which == "own" else solid)[-top:, -left:].sum()) % 1 == 0)
    monkeypatch.setattr(pointer, "_forms", lambda: ([one], colours))
    shown = np.zeros_like(solid)
    shown[-top:, -left:] = True
    mine, others = np.flatnonzero(own & shown), np.flatnonzero(solid & ~own & shown)
    count = len(mine) if which == "own" else len(mine) + len(others)
    spoilt = int(count - limit(count))
    of_mine = spoilt if which == "own" else len(mine) // 5
    picture = form(name)
    picture[..., :3].reshape(-1, 3)[np.concatenate([mine[:of_mine], others[:spoilt - of_mine]])] = 128
    return name, [pasted(np.full((80, 80, 3), 128, np.uint8), picture[..., :3], solid, top, left)], [[(name, top, left)]]


@pytest.mark.parametrize("limit", ["outline", "own", "all"])
@pytest.mark.parametrize("inside_off", [-2e-4, 0, 2e-4])
@pytest.mark.parametrize("picture_off", [-2e-4, 0, 2e-4])
def test_a_hand_exactly_at_a_limit_is_found_on_every_computer(inside_off, picture_off, limit, monkeypatch):
    """Whatever small error a computer's correlations have, in the counts inside the area and in the picture's own: counts are whole numbers, and are rounded."""
    if limit == "outline":
        name, areas = exactly_at_the_outline_s_limit(monkeypatch)
        expected = [[(name, 20, 20)], [(name, 3, 40)], [(name, 45, 2)]]
    else:
        name, areas, expected = exactly_at_the_limit_of_a_share(monkeypatch, limit)
    correlate = cv2.matchTemplate

    def a_little_off(image, template, method, *rest):
        inside = image[pointer.OUT:-pointer.OUT, pointer.OUT:-pointer.OUT].all()  # `_inside`'s count of the area itself
        return correlate(image, template, method, *rest) + np.float32(inside_off if inside else picture_off)

    pointer._small_inside.cache_clear()
    monkeypatch.setattr(cv2, "matchTemplate", a_little_off)
    try:
        assert [pointer.search(area) for area in areas] == expected
    finally:
        monkeypatch.setattr(cv2, "matchTemplate", correlate)
        pointer._small_inside.cache_clear()


def test_two_forms_that_fit_equally_well_are_told_apart_by_the_tests_themselves():
    """Where counting cannot tell what a correlation that is a little off would choose, nothing is chosen (`pointer._best`)."""
    near = [(0.9, "open", 10, 10), (0.9 - pointer.SURE_SHARE / 2, "closed", 12, 10), (0.8, "leaning", 80, 10)]
    assert pointer._best(near, clearly=True) is None
    assert pointer._best(near) == [("open", 10, 10), ("leaning", 80, 10)]
    apart = [(0.9, "open", 10, 10), (0.9, "closed", 10 + pointer.SIZE, 10)]
    assert pointer._best(apart, clearly=True) == pointer._best(apart) == [("closed", 42, 10), ("open", 10, 10)]
    lost = [(0.9, "open", 10, 10), (0.7, "closed", 12, 10), (0.7, "leaning", 14, 10)]  # equal, but neither would be chosen
    assert pointer._best(lost, clearly=True) == [("open", 10, 10)]


@pytest.mark.parametrize("which", list(WINDOWS))
def test_the_transform_s_counts_are_the_correlations(which):
    area = made(which, STARTS[1], places=1)[1][:pointer.BLOCK - 2 * pointer.OUT, :pointer.BLOCK - 2 * pointer.OUT]
    dark = pointer._padded(pointer._near(area, pointer.BLACK, pointer.NEAR_HAND_PICTURE))
    own = pointer._padded((area > 200).all(-1))
    counts = pointer._counts_in_block(dark, own)
    for name, _, _, mine, by_colour, _ in pointer._forms()[0]:
        outline, ours = counts(name)
        for got, mask, part in ((outline, dark, by_colour[pointer.BLACK]), (ours, own, mine.astype(np.float32))):
            exact = np.rint(cv2.matchTemplate(mask, part, cv2.TM_CCORR))
            assert np.abs(got - exact).max() < pointer.SURE / 10, name


def test_a_window_with_a_hand_over_it_needs_no_correlation(monkeypatch):
    """Counting decides it; before, each form that fitted nearly was correlated in every colour."""
    area = sent(with_hand(inventory(), "pointing", 60, 60), STARTS[0])
    expected = pointer.search(area)
    monkeypatch.setattr(cv2, "matchTemplate", lambda *_: pytest.fail("a correlation was made"))
    assert pointer.search(area) == expected == [("pointing", 60, 60)]


# Criterion 2: a hand that moves far between pictures

def test_a_hand_that_moves_far_is_found_where_it_is_in_each_picture():
    """The hand at the inventory's far corners, outside it, and back: each picture's placements are the copy's, in either order,
    so nothing is kept from one picture to the next."""
    clean = inventory()
    height, width = clean.shape[:2]
    places = [(10, 10), (height - 20, width - 20), (-31, -31), (10, width - 12), (height - 12, 10), None, (height + 5, 0), (40, 60)]
    sequence = []
    for n, place in enumerate(places):
        name = SEARCHED[n % len(SEARCHED)]
        pixels = clean if place is None or place[0] >= height else with_hand(clean, name, *place)
        sequence.append(sent(pixels, STARTS[n % len(STARTS)], seed=n))
    expected = [searched_as_before(area) for area in sequence]
    assert [pointer.search(area) for area in sequence] == expected
    assert [pointer.search(area) for area in reversed(sequence)] == expected[::-1]
    assert sum(map(bool, expected)) >= 4 and not expected[5]


# Criterion 3: the owner's pictures from a browser

# The owner's browser pictures in which a hand was found when the work item's spec was measured (80 of 546).
WITH_HAND = ["20261205-210557/025.png", "20261205-210557/030.png", "20261205-211038/001.png", "20261206-105303/001.png",
             "20261206-105303/005.png", "20261206-105303/010.png", "20261206-105314/001.png", "20261206-105314/005.png",
             "20261206-105314/010.png", *(f"player-shops-20261219-123426/{n:03}.png" for n in (87, 202, 241, 250, 262, 274, 282, 287, 291,
                                                                                                298, 302, 315, 326, 333, 346, 361, 370, 381, 386, 396))]
SHARES = owner_data_folder(data.leafpeek_folder()) / "browser-check"


@pytest.mark.owner_data
def test_the_owner_s_browser_pictures_give_the_same_placements(monkeypatch):
    """A sample: the pictures above with a hand, and every 20th of the rest. Every area `analyse` hands to the search is
    compared with the copy. The work item's implement round compared all 697 areas of all 546 pictures."""
    if not SHARES.is_dir():
        pytest.skip("needs the owner's pictures from a browser (browser-check in the data folder)")
    every = sorted(path.relative_to(SHARES).as_posix() for path in SHARES.glob("*/*.png"))
    names = sorted({*WITH_HAND, *every[::20]} & set(every))
    searched, search = [], pointer.search

    def kept(area):
        found = search(area)
        searched.append((np.array(area), found))
        return found

    monkeypatch.setattr(pointer, "search", kept)
    for _, pixels in readable(SHARES, names):
        analyse(pixels, BUILT_IN_EXTENSIONS, browser=True, font_set="windows")
    monkeypatch.setattr(pointer, "search", search)
    assert len(searched) >= 50
    assert [found for _, found in searched] == [searched_as_before(area) for area, _ in searched]
    # A computer with other shares than the ones named above has only the sample's hands
    assert sum(bool(found) for _, found in searched) >= max(1, min(20, len(set(WITH_HAND) & set(every))))


# Criterion 4: less work, counted without a timer

@starts
def test_a_counts_column_with_no_hand_needs_at_most_two_correlations_a_form(start, monkeypatch):
    """Before the quick test this made 94 to 121 correlations; the size's own counts (`pointer._inside`) are made once, before."""
    area = sent(counts_column(), start)
    pointer.search(area)
    calls, correlate = [], cv2.matchTemplate

    def counted(*arguments):
        calls.append(arguments[0].shape)
        return correlate(*arguments)

    monkeypatch.setattr(cv2, "matchTemplate", counted)
    assert pointer.search(area) == []
    assert len(calls) <= 2 * len(SEARCHED), len(calls)


def test_counting_one_placement_gives_the_correlation_s_count():
    rng = np.random.default_rng(3)
    for name, _, _, mine, by_colour, _ in pointer._forms()[0]:
        mask = pointer._padded(rng.random((int(rng.integers(1, 60)), int(rng.integers(1, 60)))) < 0.4)
        for part in (mine.astype(np.float32), by_colour[pointer.BLACK]):
            whole = cv2.matchTemplate(mask, part, cv2.TM_CCORR)
            ys, xs = np.nonzero(np.ones(whole.shape, bool))
            assert np.array_equal(pointer._counted(mask, part, ys, xs), np.rint(whole[ys, xs])), name


# Criterion 5: the time, with a generous limit

@pytest.mark.timing
def test_a_counts_column_is_searched_quickly():
    """About 6.5 ms before the quick test and 3 ms after it, on the Mac where it was measured; 20 ms only fails on a large
    slowdown. The best of five runs is timed, so that a busy computer does not fail it by chance."""
    area = sent(counts_column(), STARTS[1])
    pointer.search(area)
    times = []
    for _ in range(5):
        began = time.perf_counter()
        pointer.search(area)
        times.append(time.perf_counter() - began)
    assert min(times) < 0.02
