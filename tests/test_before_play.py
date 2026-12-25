"""The screens before play: the book behind the login, the channels and the characters."""

from __future__ import annotations

import cv2
import numpy as np
import pytest
from chrome_like import chrome_like, windows_like

from leafpeek.builtin import before_play
from leafpeek.frames import data, pictures

WIDTH, HEIGHT = 1366, 768
PLACES = before_play.PLACES[WIDTH, HEIGHT]


def noise(width=WIDTH, height=HEIGHT, seed=1):
    return np.random.default_rng(seed).integers(0, 256, (height, width, 3), np.uint8)


def book(width=WIDTH, height=HEIGHT, without=()):
    """A made-up picture: the four marks on noise, except those named by their number, which are painted over."""
    made = noise(width, height)
    for number, ((x, y, w, h), mark) in enumerate(zip(PLACES, before_play.marks())):
        made[y:y + h, x:x + w] = 90 if number in without else mark[..., None]
    return made


def framed(pixels, rows=28):
    """With a title bar above, as a browser sends the window."""
    return np.vstack([np.full((rows, pixels.shape[1], 3), 200, np.uint8), pixels])


def doubled(pixels):
    return pixels.repeat(2, 0).repeat(2, 1)


def test_the_book_is_found_and_given_at_its_normal_size():
    made = book()
    found = before_play.book_at(made)
    assert np.array_equal(found, made)


def test_noise_is_no_book():
    assert before_play.book_at(noise()) is None


@pytest.mark.parametrize("value", [0, 3, 128, 255])
def test_a_picture_of_one_colour_is_no_book(value):
    assert before_play.book_at(np.full((HEIGHT, WIDTH, 3), value, np.uint8)) is None


@pytest.mark.parametrize("covered", range(4))
def test_one_mark_may_be_covered(covered):
    assert before_play.book_at(book(without=[covered])) is not None


@pytest.mark.parametrize("covered", [(0, 1), (0, 2), (0, 3), (1, 2), (1, 3), (2, 3)])
def test_two_covered_marks_are_too_many(covered):
    assert before_play.book_at(book(without=covered)) is None


@pytest.mark.parametrize("send", [chrome_like, windows_like])
def test_the_book_is_found_in_a_browser_s_pictures(send):
    assert before_play.book_at(send(book())).shape == (HEIGHT, WIDTH, 3)
    assert before_play.book_at(send(framed(book()))).shape == (HEIGHT + 28, WIDTH, 3)
    assert before_play.book_at(send(doubled(book()))).shape == (HEIGHT, WIDTH, 3)
    assert before_play.book_at(send(doubled(framed(book())))).shape == (HEIGHT + 28, WIDTH, 3)


def test_a_fading_book_is_still_the_book():
    assert before_play.book_at((book() * 0.4).astype(np.uint8)) is not None


@pytest.mark.parametrize("width, height, known", [
    (1366, 768, True), (1366, 796, True), (1366, 808, True), (2732, 1536, True), (2732, 1592, True),
    (1366, 767, False), (1366, 809, False), (1367, 768, False), (1024, 768, False), (1920, 1080, False), (2560, 1440, False),
    (2732, 1537, False), (2732, 1618, False), (800, 600, False), (1, 1, False),
])
def test_the_sizes_whose_places_were_measured(width, height, known):
    assert before_play.known_size(np.zeros((height, width, 3), np.uint8)) is known


@pytest.mark.parametrize("width, height", [(1920, 1080), (2560, 1440), (1367, 768), (1366, 809)])
def test_at_another_size_the_book_is_not_looked_for(width, height):
    """Also where the marks stand at the very same places, or the whole book is drawn larger."""
    assert before_play.book_at(book(width, height)) is None
    assert before_play.book_at(cv2.resize(book(), (width, height))) is None


# The real screens, where the owner's recordings are

RECORDINGS = data.recording_path("login-channel-2026-12-25").parent  # now: each test gets a data folder of its own


def real(recording, number):
    file = RECORDINGS / recording / "frames" / f"{number:06d}.png"
    if not file.exists():
        pytest.skip("needs the project owner's recordings")
    return pictures.read(file)


@pytest.mark.parametrize("recording, number, is_book", [
    ("login-channel-2026-12-25", 1, True), ("login-channel-2026-12-25", 60, True), ("login-channel-2026-12-25", 117, True), ("login-channel-2026-12-25", 123, False),
    ("auto-new-level-digit-20261216-130102", 1, True), ("auto-new-level-digit-20261216-130102", 21, False),
    ("game-restart", 517, False), ("game-restart", 518, True), ("game-restart", 552, False),
])
def test_the_real_screens(recording, number, is_book):
    pixels = real(recording, number)
    assert (before_play.book_at(pixels) is not None) is is_book
    for sent in (chrome_like(pixels), chrome_like(framed(pixels)), chrome_like(doubled(pixels))):
        assert (before_play.book_at(sent) is not None) is is_book
