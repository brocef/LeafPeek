"""One search for the pointer's hand a picture, shared by the readers' windows (`leafpeek.extend._frame`, `pointer.finds`; work
item 2026-12-14-one-pointer-finder-per-frame-shared-by-slots-shop-rows-descriptions-covered-dot-and-the-level-reader)."""

from __future__ import annotations

from contextlib import contextmanager

import numpy as np
import pytest
from fakes import hand, pasted

from leafpeek import extend
from leafpeek.builtin import pointer
from leafpeek.engine.analysis import analyse
from leafpeek.extend import AreaSpec, Extension, PanelDefinition, PanelPlace, Reader, Reading

HEIGHT, WIDTH = 160, 300
A = (slice(20, 120), slice(20, 120))  # two windows side by side, as two readers are given them
B = (slice(20, 120), slice(120, 280))


def picture(form="open", top=40, left=40):
    """The interface's grey with the hand's form pasted, its top left at (top, left)."""
    colours, where = hand(form)
    return pasted(np.full((HEIGHT, WIDTH, 3), 221, np.uint8), colours, where, top, left)


@contextmanager
def read_as_analyse(pixels, browser=False):
    """The picture as `analyse` gives it to the readers while they run, and how often a window is searched."""
    pixels = pixels.copy()
    pixels.flags.writeable = False
    searched = []
    alone = pointer.search

    def counted(area):
        searched.append(area.shape)
        return alone(area)

    tokens = extend._FRAME.set(extend.Frame(pixels)), extend._BROWSER.set(browser)
    pointer.search = counted
    try:
        yield pixels, searched
    finally:
        pointer.search = alone
        extend._BROWSER.reset(tokens[1])
        extend._FRAME.reset(tokens[0])


def same(one, other):
    return (one is None and other is None) or (one is not None and other is not None and np.array_equal(one, other))


def test_a_piece_of_the_picture_knows_its_place_and_a_copy_does_not():
    frame = extend.Frame(np.zeros((50, 60, 3), np.uint8))
    assert frame.place(frame.pixels[7:20, 11:40]) == (7, 11)
    assert frame.place(frame.pixels) == (0, 0)
    assert frame.place(frame.pixels[49:, 59:]) == (49, 59)
    assert frame.place(frame.pixels[7:20, 11:40].copy()) is None
    assert frame.place(frame.pixels[::2, ::2]) is None  # not a plain piece: another step between its rows
    assert frame.place(frame.pixels[3:9, 4:9, 0]) is None
    assert frame.place(np.zeros((5, 5, 3), np.uint8)) is None
    assert frame.place(frame.pixels[..., :1]) is None  # one channel: the same steps, but not a piece of the colour picture
    assert extend._frame() is None  # outside `analyse`


def test_a_piece_of_a_wider_picture_past_this_one_s_edge_has_no_place():
    """The picture can itself be a piece of a wider array. A piece of the wider array that starts inside this picture's memory
    but lies past its right or bottom edge is not a piece of this picture."""
    wider = np.zeros((50, 80, 3), np.uint8)
    frame = extend.Frame(wider[:40, :60])
    assert frame.place(wider[5:10, 10:20]) == (5, 10)
    assert frame.place(wider[5:10, 62:70]) is None  # starts at row 5, past the right edge
    assert frame.place(wider[5:10, 55:65]) is None  # crosses the right edge
    assert frame.place(wider[38:45, 0:10]) is None  # crosses the bottom edge


def test_a_window_searched_after_the_pointer_was_found_is_not_searched():
    pixels = picture()
    alone_a, alone_b = pointer.hand_over(pixels[A]), pointer.hand_over(pixels[B])
    assert alone_a is not None and alone_b is None
    with read_as_analyse(pixels) as (pixels, searched):
        assert same(pointer.hand_over(pixels[A]), alone_a)
        assert same(pointer.hand_over(pixels[B]), alone_b)
        assert len(searched) == 1


@pytest.mark.parametrize("form", ["open", "pointing", "leaning-mouse-red"])
def test_the_next_window_gets_the_part_of_the_hand_its_own_search_would_find(form):
    """The hand across the two windows' border, at every column, either window first, on the interface's grey: each answer is
    the one its own search gives, also where fewer than HAND_SEEN of the hand's own pixels are inside it (then none). On grey
    no other form fits where the hand is; on black, other forms can, and the answers differ (the next test)."""
    for left in range(120 - 32, 121):
        pixels = picture(form, 50, left)
        alone_a, alone_b = pointer.hand_over(pixels[A]), pointer.hand_over(pixels[B])
        for first, second, alone_first, alone_second in ((A, B, alone_a, alone_b), (B, A, alone_b, alone_a)):
            with read_as_analyse(pixels) as (seen, searched):
                assert same(pointer.hand_over(seen[first]), alone_first), left
                assert same(pointer.hand_over(seen[second]), alone_second), left
                assert len(searched) == (1 if alone_first is not None else 2), left


def mask_of(placements, shape):
    """The mask `hand_over` makes of these placements in an area of this size."""
    solid = {form[0]: form[1] for form in pointer._forms()[0]}
    mask = np.zeros(shape, bool)
    for name, top, left in placements:
        (y0, y1), (x0, x1) = pointer._overlap(top, shape[0]), pointer._overlap(left, shape[1])
        mask[y0:y1, x0:x1] |= solid[name][y0 - top:y1 - top, x0 - left:x1 - left]
    return mask if placements else None


@pytest.mark.parametrize("form", ["pointing", "pointing-thumb", "open", "leaning-mouse-red"])
def test_on_black_each_window_gets_the_pointer_s_part_of_what_its_own_search_finds(form):
    """On black, a window's own search can also find other forms where the hand is: their pixels outside the true form are
    black, like the picture there. Once the pointer is known, a window, the first searched included, gets only the pointer:
    a mask that is part of its own search's, the true form's own part of it unchanged. The pixels it lacks are the picture's
    own black, not the hand's, so no digit the hand hides goes unmarked."""
    differs = False
    for left in range(120 - 32, 121):
        pixels = pasted(np.zeros((HEIGHT, WIDTH, 3), np.uint8), *hand(form), 50, left)
        for first, second in ((A, B), (B, A)):
            with read_as_analyse(pixels) as (seen, searched):
                for window in (first, second):
                    own = pointer.search(seen[window])
                    true = mask_of([p for p in own if p[0] == form], seen[window].shape[:2])
                    shared = pointer.hand_over(seen[window])
                    assert same(shared, true), (left, window)
                    alone = mask_of(own, seen[window].shape[:2])
                    if shared is not None:
                        assert not (shared & ~alone).any(), (left, window)
                    differs |= not same(shared, alone)
    if form.startswith("pointing"):
        assert differs  # the case this test is for: some window's own search found more than the pointer


def test_on_black_the_first_window_too_gets_only_the_pointer():
    """The window whose search finds the pointer answers by the same rule as the later ones (`pointer.finds`)."""
    pixels = pasted(np.zeros((HEIGHT, WIDTH, 3), np.uint8), *hand("pointing"), 40, 95)
    alone = pointer.finds(pixels[B])
    assert ("pointing", 20, -25) in alone and len(alone) > 1
    with read_as_analyse(pixels) as (seen, searched):
        assert pointer.finds(seen[B]) == [("pointing", 20, -25)]
        assert pointer.finds(seen[A]) == [("pointing", 20, 75)]
        assert len(searched) == 1


def test_a_hand_cut_by_the_picture_s_edge_is_not_shared():
    """Only a hand wholly inside the picture is taken as the pointer: a few pixels at the edge could be another picture's."""
    pixels = picture("open", -10, 30)
    with read_as_analyse(pixels) as (pixels, searched):
        assert pointer.hand_over(pixels[0:100, 20:120]) is not None
        pointer.hand_over(pixels[B])
        assert len(searched) == 2


def test_every_window_is_searched_in_a_browser_s_pictures_and_in_copies():
    for browser in (True, False):
        with read_as_analyse(picture()) as (pixels, searched):
            token = extend._BROWSER.set(browser)
            try:
                pointer.hand_over(pixels[A] if browser else pixels[A].copy())
                pointer.hand_over(pixels[B] if browser else pixels[B].copy())
            finally:
                extend._BROWSER.reset(token)
            assert len(searched) == 2


def test_sharing_can_be_turned_off():
    with read_as_analyse(picture()) as (pixels, searched):
        pointer.SHARE_THE_POINTER = False
        try:
            pointer.hand_over(pixels[A])
            pointer.hand_over(pixels[B])
        finally:
            pointer.SHARE_THE_POINTER = True
        assert len(searched) == 2


def test_a_second_whole_hand_in_a_later_window_is_not_looked_for():
    """The accepted limit (`pointer.finds`): the game draws one pointer, so once a window holds a whole hand, a later window is
    not searched, and a second whole hand there is not found. No picture the game draws but the pointer is known to hold one."""
    colours, where = hand("open")
    pixels = pasted(picture("open", 40, 40), colours, where, 40, 200)
    assert pointer.hand_over(pixels[B]) is not None
    with read_as_analyse(pixels) as (pixels, searched):
        assert pointer.hand_over(pixels[A]) is not None
        assert pointer.hand_over(pixels[B]) is None
        assert len(searched) == 1


def test_two_whole_hands_share_nothing():
    """The game draws one pointer; a window whose search finds two whole hands does not say which, so nothing is shared."""
    colours, where = hand("open")
    pixels = pasted(picture("open", 40, 40), colours, where, 40, 200)
    with read_as_analyse(pixels) as (pixels, searched):
        both = pixels[20:120, 20:280]
        assert len(pointer.finds(both)) == 2
        pointer.hand_over(pixels[B])
        assert len(searched) == 2


class _Whole(PanelDefinition):
    name, areas = "test.whole", {"left": AreaSpec(20, 20, 100, 100), "right": AreaSpec(120, 20, 160, 100)}

    def locate(self, pixels):
        return PanelPlace(0, 0)


class _Window(Reader):
    panel = "test.whole"

    def __init__(self, area):
        self.name, self.area, self.produces = f"test.{area}", area, (f"test.{area}",)

    def read(self, area):
        shared = extend._frame()
        return {self.produces[0]: Reading.of((shared.place(area), pointer.hand_over(area) is not None))}


def test_analyse_gives_its_readers_the_picture_and_one_search():
    readers = [_Window("left"), _Window("right")]
    searched, alone = [], pointer.search
    pointer.search = lambda area: searched.append(area.shape) or alone(area)
    try:
        found = analyse(picture(), [Extension("test", panels=[_Whole()], readers=readers)])
    finally:
        pointer.search = alone
    assert found["test.left"].value == ((20, 20), True) and found["test.right"].value == ((20, 120), False)
    assert len(searched) == 1
    assert extend._frame() is None


def test_a_doubled_interface_shares_through_the_halved_picture():
    """At scale 2 the readers' areas are pieces of the halved copy `analyse` makes, and the frame is that copy."""
    interface = np.full((720, 700, 3), 221, np.uint8)
    interface[:HEIGHT, :WIDTH] = picture()
    doubled = np.repeat(np.repeat(interface, 2, axis=0), 2, axis=1)
    readers = [_Window("left"), _Window("right")]
    searched, alone = [], pointer.search
    pointer.search = lambda area: searched.append(area.shape) or alone(area)
    try:
        areas = {}
        found = analyse(doubled, [Extension("test", panels=[_Whole()], readers=readers)], areas=areas)
    finally:
        pointer.search = alone
    assert areas["test.left"].scale == 2
    assert found["test.left"].value == ((20, 20), True) and found["test.right"].value == ((20, 120), False)
    assert len(searched) == 1
