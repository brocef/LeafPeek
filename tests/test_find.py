"""Finding a small picture (`leafpeek.engine.find`): the near search's candidates, listed with OpenCV (the large-frames item)."""

from __future__ import annotations

import gc
import tracemalloc
import weakref

import cv2
import numpy as np
import pytest

from leafpeek.engine import find
from leafpeek.engine.find import MOST, Finder, _listed


def numpy_listed(mask):
    return np.nonzero(mask)


@pytest.mark.parametrize("seed", range(5))
def test_the_candidates_are_those_numpy_lists_in_the_same_order(seed):
    mask = (np.random.default_rng(seed).random((90, 130)) < 0.05).astype(np.uint8) * 255
    tops, lefts = _listed(mask)
    want = numpy_listed(mask)
    assert tops.tolist() == want[0].tolist() and lefts.tolist() == want[1].tolist()
    assert tops.dtype == np.intp and lefts.dtype == np.intp


def test_a_mask_that_is_a_view_of_a_larger_picture_is_listed_as_numpy_lists_it():
    whole = (np.random.default_rng(7).random((200, 300)) < 0.05).astype(np.uint8) * 255
    view = whole[13:170:1, 21:260]  # rows of the larger picture: not contiguous
    assert not view.flags.c_contiguous
    tops, lefts = _listed(view)
    want = numpy_listed(view)
    assert tops.tolist() == want[0].tolist() and lefts.tolist() == want[1].tolist()


def test_an_empty_mask_lists_nothing():
    tops, lefts = _listed(np.zeros((40, 50), np.uint8))
    assert len(tops) == len(lefts) == 0 and tops.dtype == np.intp


def picture_with(template, places, size=(120, 160)):
    pixels = np.full((*size, 3), 90, np.uint8)
    for x, y in places:
        pixels[y:y + template.shape[0], x:x + template.shape[1]] = template
    return pixels


TEMPLATE = np.random.default_rng(3).integers(0, 255, (6, 8, 3), np.uint8)


def test_two_places_with_the_same_score_give_the_one_numpy_s_listing_gives(monkeypatch):
    pixels = picture_with(TEMPLATE, [(70, 50), (20, 50), (40, 10)])
    got = Finder(TEMPLATE).near(pixels, 400)
    monkeypatch.setattr(find, "_listed", numpy_listed)
    assert got == Finder(TEMPLATE).near(pixels, 400) == [(20, 50)]  # the smallest score, then the leftmost


def test_more_than_most_candidates_give_no_place(monkeypatch):
    plain = np.full((4, 4, 3), 90, np.uint8)
    pixels = np.full((120, 160, 3), 90, np.uint8)  # every place fits
    assert (120 - 3) * (160 - 3) > MOST
    got = Finder(plain).near(pixels, 400)
    monkeypatch.setattr(find, "_listed", numpy_listed)
    assert got == Finder(plain).near(pixels, 400) == []


def test_no_candidate_at_all_gives_no_place():
    assert Finder(TEMPLATE).near(np.zeros((60, 80, 3), np.uint8) + 250, 400) == []


def test_the_near_search_makes_no_view_that_32_bit_numpy_refuses(monkeypatch):
    # In a browser's WebAssembly, memory is counted in 32 bits: NumPy there refuses a view of 2 GB or more in name, also one that takes no
    # memory, such as every window of a large picture at once.
    def refusing(*args, real=np.lib.stride_tricks.sliding_window_view, **kwargs):
        view = real(*args, **kwargs)
        if view.size * view.itemsize >= 2 ** 31:
            raise ValueError("array is too big")
        return view
    monkeypatch.setattr(np.lib.stride_tricks, "sliding_window_view", refusing)
    template = np.random.default_rng(4).integers(0, 255, (18, 60, 3), np.uint8)
    pixels = np.full((1440, 2560, 3), 90, np.uint8)
    pixels[700:718, 1000:1060] = np.clip(template.astype(int) + 3, 0, 255)
    assert Finder(template).near(pixels, 400) == [(1000, 700)]


def test_the_exact_search_is_left_out_only_where_it_would_find_nothing(monkeypatch):
    searched, places = [], Finder.places
    monkeypatch.setattr(Finder, "places", lambda self, pixels: searched.append(1) or places(self, pixels))
    finder, nearly = Finder(TEMPLATE), np.clip(TEMPLATE.astype(int) + 3, 0, 255).astype(np.uint8)
    none, exact, twice, near = picture_with(TEMPLATE, []), picture_with(TEMPLATE, [(20, 50)]), picture_with(TEMPLATE, [(70, 50), (20, 50)]), picture_with(nearly, [(9, 8)])
    full = np.full((120, 160, 3), 90, np.uint8)  # so many places that the near search gives up
    for pixels in (none, exact, twice, near, exact[:4]):
        assert finder.places_or_near(pixels, 400) == (places(finder, pixels) or finder.near(pixels, 400))
    assert len(searched) == 3  # not where nothing is near, nor in a picture smaller than what is looked for
    assert len(Finder(full[:4, :4]).places_or_near(full, 400)) == (120 - 3) * (160 - 3)
    assert finder.places_or_near(twice, 0) == places(finder, twice) != []  # nothing is under 0, but an exact place is a place


def test_every_colour_looked_for_fits_as_in_range_tells_however_many_there_are(monkeypatch):
    """More colours than the look-up holds at once, asked for in any order, over two pictures in turn, and over pieces of them."""
    monkeypatch.setattr(find, "WHOLE", 1000)
    random = np.random.default_rng(8)
    pictures = [random.integers(0, 256, (60, 80, 3), np.uint8) for _ in range(2)]
    for picture in pictures:
        picture.flags.writeable = False
    ranges = []
    for low, high in random.integers(0, 256, (11, 2, 3)).tolist():
        ranges.append((tuple(map(min, low, high)), tuple(map(max, low, high))))
    ranges += [((0, 0, 0), (255, 255, 255)), ((255, 0, 255), (255, 0, 255))]
    pieces = np.s_[:, :], np.s_[3:50, 7:71], np.s_[::3, ::3]
    for n in random.integers(0, 2 * len(ranges) * len(pieces), 400).tolist():
        picture, colours, piece = pictures[n % 2], ranges[n // 2 % len(ranges)], pieces[n // 2 // len(ranges)]
        assert (find.fitting(picture, colours, piece) == cv2.inRange(np.ascontiguousarray(picture[piece]), *colours)).all()


def test_a_picture_that_can_change_is_looked_up_again(monkeypatch):
    monkeypatch.setattr(find, "WHOLE", 1000)
    picture, colours = np.zeros((60, 80, 3), np.uint8), ((5, 5, 5), (9, 9, 9))
    assert not find.fitting(picture, colours).any()
    picture[:] = 7
    assert find.fitting(picture, colours).all()


def test_a_picture_is_looked_up_once_for_all_its_colours(monkeypatch):
    monkeypatch.setattr(find, "WHOLE", 1000)
    first, second = (np.full((60, 80, 3), value, np.uint8) for value in (7, 8))
    first.flags.writeable = second.flags.writeable = False
    ranges = [((n, 0, 0), (n + 5, 255, 255)) for n in range(4)]
    for colours in ranges:
        find.fitting(first, colours)
    split, times = cv2.split, []
    monkeypatch.setattr(cv2, "split", lambda pixels: times.append(1) or split(pixels))
    for colours in ranges:
        find.fitting(second, colours)
    assert len(times) == 1


def test_with_more_colours_than_are_remembered_a_picture_is_still_looked_up_only_once(monkeypatch):
    """Twelve ranges, asked for in turn, as many pictures one after another: a look-up for each range would take longer than testing it."""
    monkeypatch.setattr(find, "WHOLE", 1000)
    monkeypatch.setattr(find, "_looked_for", ())
    split, times = cv2.split, []
    monkeypatch.setattr(cv2, "split", lambda pixels: times.append(1) or split(pixels))
    random = np.random.default_rng(9)
    ranges = [((n, 0, 0), (n + 60, 90, 90)) for n in range(12)]
    for n in range(6):
        picture = random.integers(0, 256, (60, 80, 3), np.uint8)
        picture.flags.writeable = False
        for colours in ranges:
            assert (find.fitting(picture, colours) == cv2.inRange(picture, *colours)).all()
        assert len(times) == n + 1


def test_the_searches_hold_one_picture_each_and_no_more():
    """What they hold stays outside the limit of an engine's memory, so it needs one of its own: 7 bytes for each pixel of the picture searched
    exactly last, and 4 for each of the one searched nearly last."""
    height, width = 400, 500
    finder, seen = Finder(TEMPLATE), []
    tracemalloc.start()
    try:
        gc.collect()
        find._last = find._fits = None
        before = tracemalloc.get_traced_memory()[0]
        for n in range(8):
            picture = np.full((height, width, 3), n, np.uint8)
            picture.flags.writeable = False
            seen.append(weakref.ref(picture))
            finder.places(picture) if n % 2 else finder.near(picture, 400)  # never both with one picture: then they hold the most
        picture = None
        gc.collect()
        held = tracemalloc.get_traced_memory()[0] - before
    finally:
        tracemalloc.stop()
    assert sum(one() is not None for one in seen) <= 2
    assert (7 + 4) * height * width * 0.9 < held <= (7 + 4) * height * width + 50_000


def exact_places(template, pixels):
    """Every place, looked at one by one."""
    height, width = template.shape[:2]
    return [(x, y) for y in range(pixels.shape[0] - height + 1) for x in range(pixels.shape[1] - width + 1) if (pixels[y:y + height, x:x + width] == template).all()]


@pytest.mark.parametrize("few", [0, 5, 10 ** 9], ids=["the second pixel over the whole picture", "either way", "the second pixel place by place"])
@pytest.mark.parametrize("seed", range(6))
def test_the_exact_search_finds_every_place_however_many_the_first_pixel_leaves(seed, few, monkeypatch):
    """Of three colours, so that its first pixels fit in hundreds of places."""
    monkeypatch.setattr(find, "FEW", few)
    random = np.random.default_rng(seed)
    colours = np.array([(90, 90, 90), (10, 20, 30), (200, 100, 50)], np.uint8)
    template = colours[random.integers(0, 3, (3, 2))]
    pixels = colours[random.integers(0, 3, (60, 80))]
    pixels[20:23, 30:32] = pixels[20:23, 32:34] = pixels[57:60, 78:80] = template
    got = Finder(template).places(pixels)
    assert got == exact_places(template, pixels) and {(30, 20), (32, 20), (78, 57)} <= set(got)


def test_the_second_pixel_is_tested_over_the_whole_picture_only_where_the_first_leaves_many_places(monkeypatch):
    compared, real = [], cv2.compare
    monkeypatch.setattr(cv2, "compare", lambda *given: compared.append(1) or real(*given))
    finder = Finder(TEMPLATE)
    assert finder.places(picture_with(TEMPLATE, [(20, 50)])) == [(20, 50)] and len(compared) == 1
    compared.clear()
    pixels = np.full((120, 160, 3), TEMPLATE[finder._points[0]], np.uint8)
    assert finder.places(pixels) == [] and len(compared) == 2
