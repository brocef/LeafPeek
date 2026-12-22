"""The interface's size is found by halving only the pieces of a picture that the status bar is looked for in (`analysis._Halved`): the
same answer as by halving the whole picture at each start."""

from __future__ import annotations

import numpy as np
import pytest
from chrome_like import STARTS
from test_status_bar import frame_with

from leafpeek.builtin.status_bar import StatusBar
from leafpeek.engine import analysis
from leafpeek.extend import PanelPlace


@pytest.mark.parametrize("start", STARTS)
def test_a_piece_is_cut_from_the_whole_halved_picture(start):
    rng = np.random.default_rng(1)
    pixels = rng.integers(0, 256, (301, 420, 3), np.uint8)
    whole, pieces = analysis._halved(pixels, *start), analysis._Halved(pixels, *start)
    assert pieces.shape == whole.shape and np.array_equal(pieces.whole(), whole)
    for _ in range(200):
        top, bottom = (int(n) for n in rng.integers(-20, 190, 2))
        left, right = (int(n) for n in rng.integers(-20, 250, 2))
        for piece in (np.s_[top:bottom, left:right], np.s_[:, left:right]):
            assert np.array_equal(pieces[piece], whole[piece]) and pieces[piece].shape == whole[piece].shape


def as_before(pixels, panel):
    """`analysis._doubled` at 73bf81fc."""
    found = []
    for start in analysis.STARTS:
        halved = analysis._halved(pixels, *start)
        halved.flags.writeable = False
        place = analysis._locate(panel, halved)
        if isinstance(place, PanelPlace):
            found.append((start, halved, place))
    if not found:
        return None
    place = found[0][2]
    start, halved, _ = min(found, key=lambda one: analysis._spread(pixels, place.y, place.x, *one[0]))
    return halved, start, analysis._locate(panel, halved)


def test_the_size_and_the_bar_are_found_as_before(monkeypatch):
    wholes, halved = [], analysis._halved
    clean = frame_with("level-41", 1280, 720).pixels
    covered, high, none = clean.copy(), np.zeros_like(clean), np.full_like(clean, 90)
    covered[690:, 240:290] = 90  # the badge alone
    high[:640] = clean[80:]  # black bars, as in full screen
    for one, seen in ((clean, True), (covered, False), (high, True), (none, False)):
        for start in STARTS:
            pixels = np.pad(one.repeat(2, 0).repeat(2, 1), ((start[0], 2 - start[0]), (start[1], 2 - start[1]), (0, 0)), mode="edge")
            pixels = np.clip(pixels.astype(int) + np.random.default_rng(2).integers(-2, 3, pixels.shape), 0, 255).astype(np.uint8)
            expected = as_before(pixels, StatusBar())
            assert (expected is not None) is seen
            wholes.clear()
            with monkeypatch.context() as patch:
                patch.setattr(analysis, "_halved", lambda part, *at: wholes.append(part.size) or halved(part, *at))
                got = analysis._doubled(pixels, StatusBar())
            if expected is None:
                assert got is None and not any(size == pixels.size for size in wholes)
                continue
            assert np.array_equal(got[0], expected[0]) and got[1:] == expected[1:] and got[1] == start
            assert not got[0].flags.writeable
            assert sum(wholes) < 1.5 * pixels.size  # it was four times the picture


def test_a_panel_that_looks_at_the_whole_picture_is_given_it():
    class Bar(StatusBar):
        _asks_for_pieces = False

        def locate(self, pixels):
            assert isinstance(pixels, np.ndarray) and not pixels.flags.writeable
            return super().locate(pixels.copy())

    clean = frame_with("level-41", 1280, 720).pixels
    pixels = clean.repeat(2, 0).repeat(2, 1)
    assert analysis._doubled(pixels, Bar())[1:] == analysis._doubled(pixels, StatusBar())[1:]
