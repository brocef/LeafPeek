"""Which world and channel the player chose, from the pictures of the screens before play, and for how long that is known: each row of the two tables
in the spec's sections 2 and 4 (work item 2026-12-06-detect-the-server-and-channel-...), with a clock that the test moves."""

from __future__ import annotations

from dataclasses import replace
from functools import cache

import login_screens as screens
import numpy as np
import pytest
from conftest import make_window
from test_before_play import BLACK, GAME, HEIGHT, WIDTH, large

from leafpeek.builtin import before_play, world_channel
from leafpeek.engine.inputs import Observation
from leafpeek.engine.whereabouts import Whereabouts
from leafpeek.frames.parts import Parts
from leafpeek.platform.base import CaptureReason

UNKNOWN = (None, None)
PART = Parts(None, False, {"status_bar": (0, HEIGHT - 60, WIDTH, 60)})
SMALLER_BOOK = np.zeros((1080, 1920, 3), np.uint8)


@cache
def grid(ring=None, box=False, world="Windia", **more):
    return screens.channels(ring, box, world, **more)


@cache
def characters(sign="characters"):
    return screens.characters(sign)


COMING = characters("channels")  # the characters are there, and the sign still says "Select a world/channel"
CHARACTERS, UNREAD_SIGN, LOGIN, ROLLED = characters(), characters(None), screens.login(), grid(world=None)


@cache
def _shown(number):
    book = before_play.book_at(_PICTURES[number])
    return None if book is None or not before_play.grid_known(book) else world_channel.read(book)


_PICTURES = {}


class Player:
    """Shows one picture after another, a quarter of a second apart unless said otherwise."""

    def __init__(self):
        self.where, self.now, self.said = Whereabouts(), 100.0, []

    def show(self, pixels, after=0.25, number=1, reason=None, **more):
        self.now += after
        height, width = (HEIGHT, WIDTH) if pixels is None else pixels.shape[:2]
        window = None if number is None else replace(make_window(width, height), id=number)
        known = pixels is None or before_play.grid_known(pixels)
        shown = None
        if pixels is not None and known and pixels is not GAME:
            _PICTURES[id(pixels)] = pixels
            shown = _shown(id(pixels))
        if self.where.see(Observation(self.now, window, pixels, reason, **more), shown, pixels is GAME, known):
            self.said.append(self.known)
        return self.known

    def fails(self, reason, after=0.25, **more):
        return self.show(None, after, reason=reason, **more)

    @property
    def known(self):
        return self.where.server, self.where.channel

    def enters(self, *pictures, wait=0.25):
        """These pictures of the channels, then the characters `wait` seconds after the last."""
        for picture in pictures:
            self.show(picture)
        assert self.known == UNKNOWN
        self.show(COMING, wait)
        assert self.known == UNKNOWN  # until the sign says so
        return self.show(CHARACTERS)

    def plays(self):
        assert self.enters(grid(), grid(27), grid(27, box=True)) == ("Windia", 27)
        for picture in (CHARACTERS, BLACK, BLACK, GAME):
            assert self.show(picture) == ("Windia", 27)
        return self


@pytest.fixture
def player():
    return Player()


# Section 2: which channel counts

def test_at_first_nothing_is_known(player):
    assert player.known == UNKNOWN
    assert player.show(GAME) == UNKNOWN  # LeafPeek was started after the game


def test_the_ring_and_the_box_in_one_picture_are_enough(player):
    assert player.enters(grid(27, box=True), wait=1.25) == ("Windia", 27)


def test_after_the_ring_with_the_box_the_characters_must_come_in_time(player):
    assert player.enters(grid(27, box=True), wait=1.26) == UNKNOWN


def test_two_pictures_of_the_ring_are_enough_without_the_box(player):
    assert player.enters(grid(27), grid(27), wait=0.34) == ("Windia", 27)


def test_one_picture_of_the_ring_without_the_box_is_not(player):
    assert player.enters(grid(27)) == UNKNOWN
    assert player.enters(grid(), grid(27)) == ("Windia", None)


def test_after_rings_without_the_box_the_player_may_have_clicked_another(player):
    assert player.enters(grid(27), grid(27), wait=0.4) == ("Windia", None)


def test_the_ring_first_with_the_box_and_then_without_it(player):
    """As in the recording of 16 December."""
    assert player.enters(grid(28, box=True), grid(28)) == ("Windia", 28)


def test_another_ring_begins_anew(player):
    assert player.enters(grid(35), grid(35), grid(27), grid(27)) == ("Windia", 27)
    assert player.enters(grid(35), grid(35), grid(27)) == ("Windia", None)
    assert player.enters(grid(35), grid(27), grid(35)) == ("Windia", None)


def test_27_ringed_twice_and_then_the_box_without_its_ring(player):
    assert player.enters(grid(27), grid(27), grid(box=True)) == ("Windia", None)


def test_27_ringed_and_then_4_double_clicked(player):
    """The box lies over 4's ring, and 27's cell is in sight and empty."""
    assert player.enters(grid(27), grid(27), grid(4, box=True)) == ("Windia", None)


def test_4_ringed_twice_and_then_the_box_over_it(player):
    assert player.enters(grid(4), grid(4), grid(4, box=True)) == ("Windia", None)


@pytest.mark.parametrize("channel", sorted(screens.COVERED))
def test_a_channel_under_the_box_is_known_when_no_picture_catches_the_box(player, channel):
    assert player.enters(grid(channel), grid(channel)) == ("Windia", channel)


def test_a_refusal_after_which_the_characters_come_late(player):
    """The box, the channels without it, and the characters 0.75 seconds later."""
    assert player.enters(grid(27, box=True), grid(27), wait=0.75) == ("Windia", None)


def test_a_refusal_after_which_the_ring_stays_in_sight(player):
    assert player.enters(grid(27, box=True), *[grid(27)] * 20, grid(27, box=True), wait=0.5) == ("Windia", 27)


def test_a_refusal_after_which_another_channel_is_clicked(player):
    assert player.enters(grid(27, box=True), grid(27), grid(9)) == ("Windia", None)
    assert player.enters(grid(27, box=True), grid(27), grid(9, box=True)) == ("Windia", 9)


def test_the_hand_over_the_ring(player):
    assert player.enters(grid(27, hand=(46, 6)), grid(27, box=True, hand=(46, 6))) == ("Windia", 27)


def test_a_picture_in_which_the_ring_cannot_be_told(player):
    assert player.enters(grid(27), grid(27), grid(27, labels=False)) == ("Windia", None)


@pytest.mark.parametrize("between", [ROLLED, grid(27, world="Zenith"), LOGIN, BLACK, GAME, UNREAD_SIGN], ids=["scroll", "another world", "login", "black", "game", "no sign"])
def test_what_drops_the_choice(player, between):
    assert player.enters(grid(27), grid(27, box=True), between) == UNKNOWN


def test_the_scroll_that_comes_back_drops_the_choice(player):
    for picture in (grid(27), grid(27, box=True), COMING):
        player.show(picture)
    assert player.enters(ROLLED) == UNKNOWN
    for picture in (grid(27), grid(27, box=True), COMING):
        player.show(picture)
    assert player.enters(grid()) == UNKNOWN


def test_the_box_of_a_change_of_world_chooses_nothing(player):
    """The box is there too when another world is clicked, with the ring still around a channel of the first."""
    assert player.enters(grid(27), grid(27, box=True), ROLLED, ROLLED, grid(world="Zenith"), grid(world="Zenith")) == ("Zenith", None)
    assert player.enters(grid(27), grid(27, box=True), ROLLED, grid(9, box=True, world="Zenith")) == ("Zenith", 9)


def test_the_characters_with_their_sign_already_changed(player):
    """No picture caught the moment before."""
    player.show(grid(27, box=True))
    assert player.show(CHARACTERS, 1.0) == ("Windia", 27)
    player.show(grid(27, box=True))
    assert player.show(CHARACTERS, 1.3) == UNKNOWN


def test_at_two_pictures_a_second_only_ring_and_box_together_tell_the_channel(player):
    player.show(grid(), 0.5)
    player.show(grid(27), 0.5)
    assert player.show(CHARACTERS, 0.5) == ("Windia", None)
    player.show(grid(), 0.5)
    player.show(grid(27, box=True), 0.5)
    assert player.show(CHARACTERS, 0.5) == ("Windia", 27)


def test_pictures_that_stop_drop_the_choice(player):
    for picture in (grid(27), grid(27, box=True), COMING):
        player.show(picture)
    assert player.show(CHARACTERS, 1.3) == UNKNOWN


# Criterion 7: pictures that are no new look

def test_a_picture_sent_again_is_no_second_one(player):
    player.show(grid(27))
    for _ in range(4):
        player.show(grid(27), again=True)
    assert player.enters() == UNKNOWN
    player.show(grid(27))
    player.show(grid(27), again=True)
    assert player.enters(grid(27)) == ("Windia", 27)


def test_a_picture_sent_again_says_that_the_ring_is_still_there(player):
    player.show(grid(27, box=True))
    player.show(grid(27, box=True), 1.0, again=True)
    assert player.enters(wait=1.0) == ("Windia", 27)


@pytest.mark.parametrize("again", [False, True])
def test_a_picture_sent_in_parts_changes_nothing(player, again):
    more = {"parts": PART, "again": again}
    for picture in (grid(27), grid(27, box=True), COMING, CHARACTERS):
        assert player.show(picture, **more) == UNKNOWN
    player.plays()
    for picture in (LOGIN, grid(9), CHARACTERS, BLACK, GAME):
        assert player.show(picture, **more) == ("Windia", 27)


def test_a_whole_picture_made_of_differences_counts(player):
    player.show(grid(27, box=True), parts=Parts(None, False, None))
    assert player.show(CHARACTERS, parts=Parts(None, False, None)) == ("Windia", 27)


# Section 3: the world

def test_the_world_counts_when_the_last_two_pictures_showed_it(player):
    assert player.enters(grid(world="Zenith")) == UNKNOWN
    assert player.enters(grid(world="Zenith"), grid(world="Zenith")) == ("Zenith", None)
    assert player.enters(grid(), grid(), ROLLED, grid()) == UNKNOWN


def test_a_world_seen_once_and_sent_again_was_seen_once(player):
    player.show(grid())
    player.show(grid(), again=True)
    assert player.enters() == UNKNOWN


def test_the_world_too_must_have_been_there_just_before(player):
    assert player.enters(grid(), grid(), wait=1.26) == UNKNOWN


def test_a_world_that_is_not_known(player):
    assert player.enters(grid(world="Broa"), grid(27, world="Broa"), grid(27, box=True, world="Broa")) == UNKNOWN


def test_when_the_world_was_read(player):
    """At the last picture that showed it."""
    player.enters(grid(27), grid(27, box=True))
    assert player.where.read_at == player.now - 0.5


def test_it_is_said_once_for_each_entry(player):
    player.plays()
    assert player.said == [("Windia", 27)]
    player.enters(grid(), grid())
    assert player.said == [("Windia", 27), ("Windia", None)]
    player.enters(grid())
    assert len(player.said) == 2


# Section 4: how long they are kept

def test_play_and_map_changes_keep_both(player):
    player.plays()
    for picture in (GAME, BLACK, BLACK, GAME, GAME):
        assert player.show(picture, 1.0) == ("Windia", 27)


def test_a_minimized_window_keeps_both(player):
    player.plays()
    for _ in range(100):
        assert player.fails(CaptureReason.MINIMIZED, 1.0) == ("Windia", 27)
    assert player.show(GAME, 1.0) == ("Windia", 27)


@pytest.mark.parametrize("picture", [LOGIN, grid(), ROLLED, COMING], ids=["login", "channels", "scroll", "channels without the scroll"])
def test_the_login_and_the_channels_end_both_at_once(player, picture):
    assert player.plays().show(picture) == UNKNOWN


def test_the_characters_not_reached_from_the_channels_end_both(player):
    assert player.plays().show(CHARACTERS) == UNKNOWN
    assert player.show(GAME) == UNKNOWN


def test_the_characters_seen_again_after_something_else_end_both(player):
    player.enters(grid(27, box=True))
    player.show(BLACK)
    assert player.show(CHARACTERS) == UNKNOWN


def test_a_sign_that_cannot_be_told_keeps_what_was_chosen(player):
    """The screen fades to black, or the hand lies over the sign. Another world cannot be chosen without the scroll in sight."""
    player.enters(grid(27, box=True))
    assert player.show(UNREAD_SIGN) == ("Windia", 27)
    assert player.show(CHARACTERS) == ("Windia", 27)
    player.show(GAME)
    assert player.show(UNREAD_SIGN) == ("Windia", 27)
    assert player.show(CHARACTERS) == UNKNOWN


def test_a_window_that_is_gone_or_another_one_ends_both(player):
    assert player.plays().fails(CaptureReason.WINDOW_GONE, number=None) == UNKNOWN
    assert player.plays().show(GAME, number=2) == UNKNOWN
    player = Player().plays()
    assert player.fails(CaptureReason.MINIMIZED, number=2) == UNKNOWN


@pytest.mark.parametrize("picture", [SMALLER_BOOK, large(CHARACTERS)], ids=["1920 x 1080", "2560 x 1440"])
@pytest.mark.parametrize("more", [{}, {"parts": PART}], ids=["whole", "in parts"])
def test_one_picture_of_a_size_without_known_places_ends_both(player, picture, more):
    assert player.plays().show(picture, **more) == UNKNOWN
    assert player.show(GAME) == UNKNOWN


@pytest.mark.parametrize("reason", [CaptureReason.TIMED_OUT, CaptureReason.FAILED, CaptureReason.OFF_SCREEN, CaptureReason.STREAM_LOST])
def test_without_pictures_the_channel_goes_and_the_world_after_5_seconds(player, reason):
    player.plays()
    assert player.fails(reason, 1.25) == ("Windia", 27)
    assert player.fails(reason, 0.25) == ("Windia", None)
    assert player.fails(reason, 3.5) == ("Windia", None)  # 5 seconds
    assert player.fails(reason, 0.25) == UNKNOWN
    assert player.show(GAME) == UNKNOWN


def test_pictures_that_come_late_without_a_word(player):
    assert player.plays().show(GAME, 1.25) == ("Windia", 27)
    assert player.show(GAME, 1.5) == ("Windia", None)
    assert player.show(GAME, 5.0) == ("Windia", None)
    assert player.show(GAME, 5.25) == UNKNOWN


def test_time_minimized_is_no_time_without_pictures(player):
    player.plays()
    player.fails(CaptureReason.MINIMIZED, 1.0)
    player.fails(CaptureReason.MINIMIZED, 1.0)
    assert player.fails(CaptureReason.TIMED_OUT, 1.0) == ("Windia", 27)
    assert player.fails(CaptureReason.TIMED_OUT, 1.0) == ("Windia", None)


def test_a_second_login_gives_its_own(player):
    player.plays()
    player.show(LOGIN)
    assert player.enters(grid(world="Zenith"), grid(9, box=True, world="Zenith")) == ("Zenith", 9)
