"""The screens before play: the book behind the login, the channels and the characters, and the flag the engine makes of it."""

from __future__ import annotations

from dataclasses import replace

import cv2
import numpy as np
import pytest
from chrome_like import chrome_like, windows_like

import leafpeek
from leafpeek.builtin import before_play
from leafpeek.engine.inputs import Observation
from leafpeek.frames import data, pictures
from leafpeek.frames.parts import Parts
from leafpeek.platform.base import CaptureReason
from conftest import make_window
from test_status_bar import frame_with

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


def large(pixels=None):
    """As the game draws it at 2560 x 1440: the same book, enlarged and smoothed. The four places are where the owner's pictures from Windows have them."""
    return cv2.resize(book() if pixels is None else pixels, (2560, 1440), interpolation=cv2.INTER_LINEAR)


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


def alike(likeness, seed=5):
    """The made-up picture with each mark mixed with noise, so that its correlation with the real mark is `likeness`."""
    made, random = noise(), np.random.default_rng(seed)
    for (x, y, w, h), mark in zip(PLACES, before_play.marks()):
        own = mark.astype(float) - mark.mean()
        own /= np.linalg.norm(own)
        other = random.normal(size=mark.shape)
        other -= other.mean()
        other -= np.vdot(other, own) * own  # nothing of the mark is left in it
        other /= np.linalg.norm(other)
        mixed = likeness * own + np.sqrt(1 - likeness ** 2) * other
        made[y:y + h, x:x + w] = np.clip(128 + 25 * mixed / mixed.std(), 0, 255).round().astype(np.uint8)[..., None]
    return made


@pytest.mark.parametrize("likeness, is_book", [(0.95, True), (0.92, True), (0.88, False), (0.8, False), (0.65, False)])
def test_how_alike_the_marks_must_be(likeness, is_book):
    """0.9: the book reached 0.992 in every stored picture, and another picture's best single mark 0.705."""
    assert (before_play.book_at(alike(likeness)) is not None) is is_book


@pytest.mark.parametrize("change", [lambda p: p[..., 0], lambda p: p[..., :1], lambda p: np.dstack([p, p[..., 0]]), lambda p: p.astype(np.float64), lambda p: p.astype(np.uint16)],
                         ids=["grey", "one channel", "four channels", "float64", "uint16"])
def test_what_is_no_colour_picture_of_whole_bytes_is_no_book_and_stops_nothing(change):
    """A program may hand such a picture to the engine, which then gives no values, as for any picture without a status bar."""
    made = change(book())
    assert before_play.book_at(made) is None
    assert Shown().show(made) == (False, False)


def test_a_fading_book_is_still_the_book():
    assert before_play.book_at((book() * 0.4).astype(np.uint8)) is not None


@pytest.mark.parametrize("width, height, known", [
    (1366, 768, True), (1366, 796, True), (1366, 808, True), (2732, 1536, True), (2732, 1592, True),
    (2560, 1440, True), (2560, 1480, True), (5120, 2880, True), (5120, 2936, True),
    (1366, 767, False), (1366, 809, False), (1367, 768, False), (1024, 768, False), (1920, 1080, False), (2560, 1439, False), (2560, 1481, False),
    (2732, 1537, False), (2732, 1618, False), (800, 600, False), (1, 1, False),
])
def test_the_sizes_whose_places_were_measured(width, height, known):
    pixels = np.zeros((height, width, 3), np.uint8)
    assert before_play.book_known(pixels) is known
    assert before_play.grid_known(pixels) is (known and width in (1366, 2732))  # what a reader with places at 1366 x 768 asks


def test_the_book_at_2560_by_1440_is_given_as_it_came():
    """Not made smaller to 1366 x 768, so a reader that needs those places must ask `grid_known`."""
    made = large()
    assert before_play.book_at(made) is made
    assert before_play.book_at(chrome_like(framed(made))).shape == (1468, 2560, 3)
    assert before_play.book_at(chrome_like(doubled(made))).shape == (1440, 2560, 3)


@pytest.mark.parametrize("covered", range(4))
def test_at_2560_by_1440_too_one_mark_may_be_covered_and_not_two(covered):
    assert before_play.book_at(large(book(without=[covered]))) is not None
    assert before_play.book_at(large(book(without=[covered, (covered + 1) % 4]))) is None
    assert before_play.book_at(large(noise())) is None


def test_each_size_is_looked_at_with_its_own_places():
    """1366 x 768 doubled is 2732 x 1536, near 2560 x 1440: the places of the one do not find the book of the other."""
    assert before_play.book_at(doubled(book())[-1440:, :2560]) is None
    assert before_play.book_at(cv2.copyMakeBorder(large(), 96, 0, 0, 172, cv2.BORDER_CONSTANT)) is None  # 2732 x 1536
    assert before_play.book_at(doubled(book())).shape == (HEIGHT, WIDTH, 3)


@pytest.mark.parametrize("picture", [noise, lambda: large(noise()), lambda: doubled(noise())], ids=["1366 x 768", "2560 x 1440", "doubled"])
def test_only_small_pieces_are_made_smaller_unless_the_book_is_found(picture, monkeypatch):
    pixels, sizes, resize = picture(), [], cv2.resize
    before_play.book_at(pixels)  # the marks are enlarged once, and kept
    monkeypatch.setattr(before_play.cv2, "resize", lambda source, *more, **named: sizes.append(source.size) or resize(source, *more, **named))
    assert before_play.book_at(pixels) is None
    assert all(size < 200_000 for size in sizes)


@pytest.mark.parametrize("width, height", [(1920, 1080), (1367, 768), (1366, 809)])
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


@pytest.mark.owner_data  # reads the owner's recordings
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


@pytest.mark.owner_data  # reads the owner's recordings
def test_the_real_screens_enlarged_to_2560_by_1440():
    """No picture of the book at that size is on the Mac; the 69 that the places were measured in are on the owner's Windows PC."""
    assert before_play.book_at(large(real("login-channel-2026-12-25", 60))) is not None
    assert before_play.book_at(large(real("login-channel-2026-12-25", 123))) is None


# From pictures to the flag: each row of the spec's table (section 2), with a clock that the test moves

BOOK, OTHER, GAME = book(), noise(), frame_with("level-41").pixels
BLACK = np.zeros_like(BOOK)


class Shown:
    """An engine that is shown one observation after another."""

    def __init__(self):
        self.engine, self.now = leafpeek.Engine(frames=leafpeek.Replay("none")), 100.0

    def show(self, pixels, after=0.25, reason=None, number=1, **more):
        self.now += after
        height, width = (HEIGHT, WIDTH) if pixels is None else pixels.shape[:2]
        window = None if number is None else replace(make_window(width, height), id=number)
        self.engine.process(Observation(self.now, window, pixels, reason, **more))
        looked = self.engine.state._looked
        return looked.before_play, looked.played

    def fails(self, reason, **more):
        return self.show(None, reason=reason, **more)


@pytest.fixture
def shown():
    return Shown()


def test_at_first_nothing_is_known(shown):
    looked = shown.engine.state._looked
    assert (looked.before_play, looked.played) == (False, False)


def test_one_picture_of_the_book_is_enough_and_so_is_one_of_the_game(shown):
    assert shown.show(BOOK) == (True, False)
    assert shown.show(GAME) == (False, True)
    assert shown.show(BOOK) == (True, True)  # logged out
    assert shown.show(GAME) == (False, True)


def test_a_status_bar_that_is_covered_is_the_game(shown):
    covered = GAME.copy()
    x, y = (WIDTH - 1024) // 2 + 125, HEIGHT - 24
    covered[y:y + 13, x:x + 27] = 0  # the badge
    shown.show(BOOK)
    assert shown.show(covered) == (False, True)
    assert "level_badge" not in shown.engine.state.areas()


def test_a_level_that_does_not_read_is_the_game(shown):
    """Its badge shows where the status bar is."""
    unread = GAME.copy()
    x, y = (WIDTH - 1024) // 2 + 125, HEIGHT - 24
    unread[y:y + 13, x + 27:x + 62] = 0  # the digits beside the badge
    shown.show(BOOK)
    assert shown.show(unread) == (False, True)
    assert shown.engine.state.areas()["level_badge"].reason == "unreadable"


def test_something_else_ends_it_after_two_seconds(shown):
    shown.show(BOOK)
    assert [shown.show(BLACK, 0.5)[0] for _ in range(5)] == [True, True, True, True, False]


def test_one_picture_of_something_else_is_not_enough_however_late(shown):
    shown.show(BOOK)
    assert shown.show(OTHER, 60)[0]
    assert not shown.show(OTHER, 2)[0]


def test_the_book_between_them_starts_the_two_seconds_anew(shown):
    shown.show(BOOK)
    assert all(shown.show(pixels, 1.5)[0] for pixels in (BLACK, BLACK, BOOK, BLACK, BLACK))


def test_the_book_at_2560_by_1440_begins_it(shown):
    assert shown.show(large()) == (True, False)


def test_time_without_a_picture_is_not_time_of_something_else(shown):
    shown.show(BOOK)
    shown.show(BLACK)
    assert shown.fails(CaptureReason.MINIMIZED, after=60) == (True, False)
    assert shown.show(BLACK, 60)[0]
    assert shown.show(BLACK, 1.75)[0]
    assert not shown.show(BLACK)[0]


def test_something_else_does_not_begin_it(shown):
    shown.show(GAME)
    assert {shown.show(BLACK, 1) for _ in range(5)} == {(False, True)}


@pytest.mark.parametrize("reason", [CaptureReason.MINIMIZED, CaptureReason.TIMED_OUT, CaptureReason.OFF_SCREEN, CaptureReason.STREAM_LOST])
def test_without_a_picture_all_stays(shown, reason):
    shown.show(GAME)
    assert shown.fails(reason) == (False, True)
    shown.show(BOOK)
    assert shown.fails(reason) == (True, True)


def test_a_window_that_is_gone_begins_anew(shown):
    shown.show(GAME)
    shown.show(BOOK)
    assert shown.fails(CaptureReason.WINDOW_GONE, number=None) == (False, False)


@pytest.mark.parametrize("next_one", [OTHER, None], ids=["a picture", "no picture yet"])
def test_a_window_that_was_replaced_begins_anew(shown, next_one):
    shown.show(GAME)
    shown.show(BOOK)
    assert shown.show(next_one, number=2, reason=CaptureReason.MINIMIZED if next_one is None else None) == (False, False)


PART = Parts(None, False, {"status_bar": (0, HEIGHT - 60, WIDTH, 60)})


@pytest.mark.parametrize("how", [{"parts": PART}, {"parts": PART, "again": True}], ids=["parts", "parts again"])
def test_only_the_game_counts_in_a_picture_sent_in_parts(shown, how):
    assert shown.show(BOOK, **how) == (False, False)
    shown.show(BOOK)
    assert {shown.show(OTHER, 3, **how) for _ in range(3)} == {(True, False)}
    assert shown.show(GAME, **how) == (False, True)


def test_a_whole_picture_sent_again_can_begin_and_end_it(shown):
    """After a login that came in parts, whose book was not looked for, the reader wishes for the whole picture, and the page sends the same one whole."""
    assert shown.show(BOOK, parts=PART) == (False, False)
    assert shown.show(BOOK, again=True) == (True, False)
    assert shown.show(GAME, again=True) == (False, True)


def test_a_picture_sent_again_is_no_second_picture_of_something_else(shown):
    shown.show(BOOK)
    shown.show(OTHER)
    assert {shown.show(OTHER, 3, again=True) for _ in range(3)} == {(True, False)}
    shown.show(BOOK)
    assert {shown.show(OTHER, 3, again=True) for _ in range(3)} == {(True, False)}
    assert shown.show(OTHER)[0]  # the first new one


def test_a_difference_of_the_whole_picture_is_a_whole_picture(shown):
    assert shown.show(BOOK, parts=Parts(None, False, None)) == (True, False)


def test_play_is_told_only_of_the_last_picture(shown):
    """What recordings that LeafPeek makes by itself ask."""
    state = shown.engine.state
    assert not state._in_play(0.0)
    shown.show(BLACK)
    assert not state._in_play(shown.now)  # the window has not shown a status bar yet
    shown.show(GAME)
    assert state._in_play(shown.now) and not state._in_play(shown.now - 0.25)
    shown.show(BLACK)
    assert state._in_play(shown.now)  # a map change
    shown.show(BOOK)
    assert not state._in_play(shown.now)
    shown.show(BLACK)
    assert not state._in_play(shown.now)
    shown.show(GAME)
    at = shown.now
    shown.fails(CaptureReason.TIMED_OUT)
    assert not state._in_play(at)


def test_in_play_the_book_is_not_looked_for(shown, monkeypatch):
    asked = []
    monkeypatch.setattr(before_play, "book_at", lambda pixels: asked.append(1))
    shown.show(GAME)
    assert not asked
    shown.show(OTHER)
    assert asked
