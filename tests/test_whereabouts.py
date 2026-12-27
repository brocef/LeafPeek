"""Which world and channel the player chose, from the pictures of the screens before play, and for how long that is known: each row of the two tables
in the spec's sections 2 and 4 (work item 2026-12-06-detect-the-server-and-channel-...), with a clock that the test moves."""

from __future__ import annotations

import logging
from dataclasses import replace
from functools import cache
from random import Random
from threading import Event as Stop

import change_channel_screens
import login_screens as screens
import numpy as np
import pytest
import whereabouts_sessions
from cash_shop_screen import cash_shop_screen
from chrome_like import chrome_like
from conftest import make_window
from test_before_play import BLACK, GAME, HEIGHT, RECORDINGS, WIDTH, framed, large
from test_minimap import full
from test_status_bar import frame_with

import leafpeek
from leafpeek.builtin import before_play, cash_shop, world_channel
from leafpeek.builtin.change_channel import ChannelWindow
from leafpeek.engine import whereabouts
from leafpeek.engine.inputs import Observation
from leafpeek.engine.state import Accepted, Event
from leafpeek.engine.whereabouts import Look, Whereabouts, bright
from leafpeek.frames.parts import Parts
from leafpeek.platform.base import CaptureReason
from leafpeek.tools.events import describe

UNKNOWN = (None, None)
PART = Parts(None, False, {"status_bar": (0, HEIGHT - 60, WIDTH, 60)})
ELSEWHERE = np.zeros((1080, 1920, 3), np.uint8)  # a size at which these screens are not known
PLAY_ELSEWHERE = ELSEWHERE.copy()  # the same with the status bar found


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
    return None if book is None else world_channel.read(book)


_PICTURES = {}


class Player:
    """Shows one picture after another, a quarter of a second apart unless said otherwise."""

    def __init__(self, twice=False):
        self.where, self.now, self.said = Whereabouts(twice), 100.0, []

    def show(self, pixels, after=0.25, number=1, reason=None, map=None, window=None, fades=False, **more):
        """`fades`: the status bar is found, though it is dark. `map` is the name on the minimap, and `window` the channel in the window "Change Channel"."""
        self.now += after
        height, width = (HEIGHT, WIDTH) if pixels is None else pixels.shape[:2]
        in_window, window = window, None if number is None else replace(make_window(width, height), id=number)
        known = pixels is None or before_play.book_known(pixels)
        shown = None
        game = fades or pixels is GAME or pixels is PLAY_ELSEWHERE
        if pixels is not None and known and not game:
            _PICTURES[id(pixels)] = pixels
            shown = _shown(id(pixels))
        light = None if pixels is None or more.get("again") else bright(pixels, more.get("parts"))
        look = None if light is None else Look(light, None if map is None else ("Victoria Road", map), None if in_window is None else ChannelWindow("Windia", in_window))
        if self.where.see(Observation(self.now, window, pixels, reason, **more), shown, game, known, pixels is None or before_play.grid_known(pixels), look, pixels is SHOP):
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
    assert player.enters(grid(27, box=True), wait=0.6) == ("Windia", 27)


def test_after_the_ring_with_the_box_the_characters_must_come_in_time(player):
    """0.6 seconds for the channel, so that no refusal and second double click fit in, and 1.25 for the world."""
    assert player.enters(grid(), grid(27, box=True), wait=0.61) == ("Windia", None)
    assert player.enters(grid(), grid(27, box=True), wait=1.25) == ("Windia", None)
    assert player.enters(grid(), grid(27, box=True), wait=1.26) == UNKNOWN


def test_a_refusal_and_another_double_click_between_two_pictures(player):
    """Ring 27 with the box, both gone, 9 with the box, and the characters: about 1.2 seconds."""
    assert player.enters(grid(27, box=True), wait=1.2) == ("Windia", None)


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
    assert player.show(CHARACTERS, 0.5) == ("Windia", 27)
    player.show(grid(27, box=True))
    assert player.show(CHARACTERS, 1.0) == ("Windia", None)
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


def test_time_minimized_counts_against_the_choice(player):
    """The game goes on behind it, so nobody knows what was chosen before it was minimized."""
    player.show(grid(27, box=True))
    player.fails(CaptureReason.MINIMIZED, 0.7)
    assert player.enters(wait=0.7) == UNKNOWN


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
    assert player.enters(wait=0.6) == ("Windia", 27)


@pytest.mark.parametrize("again", [False, True])
def test_a_picture_sent_in_parts_changes_nothing(player, again):
    more = {"parts": PART, "again": again}
    for picture in (grid(27), grid(27, box=True), COMING, CHARACTERS):
        assert player.show(picture, **more) == UNKNOWN
    player.plays()
    for picture in (LOGIN, grid(9), CHARACTERS, GAME):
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
    for picture, name in ((GAME, "Perion"), (BLACK, None), (BLACK, None), (GAME, "Henesys"), (GAME, "Henesys")):
        assert player.show(picture, map=name) == ("Windia", 27)


def test_a_minimized_window_keeps_the_world_alone(player):
    """The player can have clicked another channel just before, and the game goes on behind it."""
    player.plays()
    assert [player.fails(CaptureReason.MINIMIZED) for _ in range(6)] == [("Windia", 27)] * 5 + [WORLD]
    for _ in range(100):
        assert player.fails(CaptureReason.MINIMIZED, 1.0) == WORLD
    assert player.show(GAME, 1.0) == WORLD


@pytest.mark.parametrize("picture", [LOGIN, grid(), ROLLED, COMING], ids=["login", "channels", "scroll", "channels without the scroll"])
def test_the_login_and_the_channels_end_both_at_once(player, picture):
    assert player.plays().show(picture) == UNKNOWN


WORLD = ("Windia", None)


def switches(player, black=5, characters=8, after=0.25):
    """From play to the characters and back, as the owner's PC recorded it twice at 4 pictures a second: 1.5 seconds lie between the last picture of the
    game and the first of the characters, and all of them have their pictures."""
    known = [player.show(BLACK, after) for _ in range(1 + black)]
    known += [player.show(CHARACTERS, after) for _ in range(characters)] + [player.show(UNREAD_SIGN, after)]
    return known + [player.show(picture, after) for picture in (BLACK, BLACK, GAME, GAME)]


def test_another_character_keeps_the_world_and_drops_the_channel(player):
    known = switches(player.plays())
    assert known[:6] == [("Windia", 27)] * 6 and set(known[6:]) == {WORLD}
    assert set(switches(player)) == {WORLD}  # and once more
    assert player.said == [("Windia", 27)]


def test_the_characters_without_a_world_from_before(player):
    player.show(GAME)
    assert set(switches(player)) == {UNKNOWN}


@pytest.mark.parametrize("picture", [LOGIN, ROLLED, grid(), COMING], ids=["login", "scroll", "channels", "channels without the scroll"])
def test_choosing_another_world_after_play_ends_the_world(player, picture):
    """The characters' screen has "Choose another world" and "Back"."""
    switches(player.plays())
    player.show(CHARACTERS)
    assert player.show(picture) == UNKNOWN
    assert player.show(CHARACTERS) == UNKNOWN


@pytest.mark.parametrize("gap, known", [(1.25, WORLD), (1.26, UNKNOWN)])
@pytest.mark.parametrize("before, after", [(GAME, CHARACTERS), (GAME, BLACK), (GAME, UNREAD_SIGN), (BLACK, CHARACTERS)], ids=["game", "game and black", "covered sign", "black"])
def test_pictures_that_stopped_between_play_and_the_characters(player, before, after, gap, known):
    """The login or the channels may have been in sight meanwhile."""
    player.plays().show(before)
    player.show(after, gap)
    assert player.show(CHARACTERS) == known
    assert player.show(GAME) == known


@pytest.mark.parametrize("gap, known", [(1.25, ("Windia", 27)), (1.26, UNKNOWN)])
@pytest.mark.parametrize("at", [[], [UNREAD_SIGN], [BLACK]], ids=["characters", "covered sign", "black"])
@pytest.mark.parametrize("then", [GAME, BLACK, UNREAD_SIGN, CHARACTERS], ids=["game", "black", "covered sign", "characters"])
def test_pictures_that_stop_at_the_characters_end_the_world_sooner(player, at, then, gap, known):
    """"Back", another world and the characters again fit into 5 seconds."""
    player.enters(grid(27, box=True))
    for picture in at:
        player.show(picture)
    if at and at[0] is BLACK and then is CHARACTERS and known != UNKNOWN:
        known = WORLD
    assert player.show(then, gap) == known


def test_the_characters_after_a_switch_have_the_same_limit(player):
    player.plays().show(CHARACTERS)
    assert player.show(CHARACTERS, 1.25) == WORLD
    assert player.fails(CaptureReason.TIMED_OUT, 1.25) == WORLD
    assert player.fails(CaptureReason.TIMED_OUT, 0.25) == UNKNOWN
    assert player.show(GAME) == UNKNOWN


def test_two_times_without_pictures_count_together_until_the_game_is_seen(player):
    player.plays().show(BLACK, 3.0)
    assert player.show(BLACK, 2.0) == WORLD
    assert player.show(BLACK, 1.5) == UNKNOWN
    player = Player().plays()
    for _ in range(3):
        assert player.show(BLACK, 3.0) == WORLD
        assert player.show(GAME) == WORLD
    assert switches(player)[-1] == WORLD  # the game was seen, so what was missed before it no longer counts


def test_minimized_at_the_characters(player):
    """The player can choose nothing meanwhile."""
    player.plays().show(CHARACTERS)
    for _ in range(20):
        player.fails(CaptureReason.MINIMIZED, 1.0)
    assert player.show(CHARACTERS, 1.0) == WORLD


def test_the_characters_seen_again_after_something_else_keep_the_world_alone(player):
    player.enters(grid(27, box=True))
    player.show(BLACK)
    assert player.show(CHARACTERS) == WORLD


def test_pictures_in_parts_are_none_of_these_screens(player):
    """Whole ones come only every 2 to 5 seconds between them, and another world could be chosen meanwhile."""
    player.plays().show(CHARACTERS)
    for _ in range(5):
        assert player.show(BLACK, parts=PART) == WORLD
    assert player.show(BLACK, parts=PART) == UNKNOWN


def test_the_status_bar_in_a_part_is_the_game(player):
    player.plays()
    for _ in range(40):
        assert player.show(GAME, parts=PART) == ("Windia", 27)
    assert switches(player)[-1] == WORLD


def test_the_5_seconds_begin_at_the_last_picture_of_the_game(player):
    """A black picture just before or after a time without pictures can be the way to another world."""
    for gap, known in ((4.5, WORLD), (4.75, UNKNOWN)):
        player.plays().show(BLACK)
        assert player.show(BLACK, gap) == WORLD
        assert player.show(GAME) == known  # 5 seconds after the last picture of the game, or a quarter more
    player.plays().show(BLACK, 4.0)
    for _ in range(4):
        assert player.show(BLACK) == WORLD
    assert player.show(BLACK) == UNKNOWN


def test_long_without_the_status_bar_and_no_picture_missing_keeps_the_world(player):
    """Something covers it, or the screen stays black for long. The channel goes after 1.5 seconds."""
    player.plays()
    assert [player.show(BLACK) for _ in range(7)] == [("Windia", 27)] * 6 + [WORLD]
    for _ in range(100):
        assert player.show(BLACK) == WORLD
    assert player.show(GAME) == WORLD


def test_a_map_change_with_missing_pictures_keeps_the_world(player):
    player.plays()
    for _ in range(3):
        for picture, after in ((BLACK, 0.25), (BLACK, 2.0), (GAME, 0.25), (GAME, 0.25)):
            assert player.show(picture, after)[0] == "Windia"


def minimizes(player, back, seconds=5):
    """Minimizes the window and restores it, with the sizes and times of `m0-interruptions-3-2026-12-02`: on a Mac it is captured while it moves."""
    known = [player.show(np.zeros((797, 1354, 3), np.uint8)), player.fails(CaptureReason.OFF_SCREEN, 0.2)]
    known += [player.fails(CaptureReason.MINIMIZED) for _ in range(seconds * 4)]
    known += [player.show(np.zeros((*size, 3), np.uint8)) for size in ((652, 1039), (796, 1369))]
    return {*known, player.show(back)}


def test_minimizing_the_game_on_a_mac_keeps_the_world(player):
    player.plays()
    assert minimizes(player, GAME) == {("Windia", 27), WORLD}
    for back in (GAME, GAME, BLACK):
        assert minimizes(player, back) == {WORLD}
    assert player.show(GAME) == WORLD


def test_minimizing_the_game_at_the_characters_keeps_what_is_known(player):
    player.enters(grid(27, box=True))
    assert minimizes(player, CHARACTERS) == {("Windia", 27)}
    player.show(GAME)
    player.show(CHARACTERS)
    assert minimizes(player, CHARACTERS) == {WORLD}
    assert minimizes(player, BLACK) == {WORLD}
    assert player.show(GAME) == WORLD


def test_minimizing_for_long_is_no_time_since_the_game(player):
    """The player can do nothing meanwhile, so it does not count towards the 5 seconds."""
    minimizes(player.plays(), BLACK, seconds=60)
    assert player.show(BLACK, 1.5) == WORLD
    assert player.show(GAME) == WORLD


@pytest.mark.parametrize("picture", [ELSEWHERE, PLAY_ELSEWHERE], ids=["no status bar", "status bar"])
@pytest.mark.parametrize("more", [{}, {"parts": PART}], ids=["whole", "in parts"])
def test_a_window_that_stays_at_a_size_without_known_places_loses_the_world(player, picture, more):
    """The player could log out and choose another world there unnoticed. The animation of a minimized window takes less than 1.25 seconds."""
    player.plays()
    assert [player.show(picture, **more) for _ in range(6)] == [("Windia", 27)] * 5 + [UNKNOWN]
    assert player.show(GAME) == UNKNOWN


def test_at_the_characters_such_a_size_has_the_same_limit(player):
    player.enters(grid(27, box=True))
    assert [player.show(ELSEWHERE) for _ in range(6)] == [("Windia", 27)] * 5 + [UNKNOWN]


def test_a_switch_at_a_size_without_known_places_ends_the_world(player):
    player.plays()
    for _ in range(6):
        player.show(PLAY_ELSEWHERE)
    assert player.show(CHARACTERS) == UNKNOWN


def test_a_choice_is_not_kept_over_pictures_of_another_size(player):
    player.show(grid(27, box=True))
    for _ in range(5):
        player.show(ELSEWHERE)
    assert player.show(CHARACTERS) == UNKNOWN


LARGE_GAME, SHOP = np.zeros((1440, 2560, 3), np.uint8), cash_shop_screen()


def test_a_switch_at_2560_by_1440_keeps_the_world(player):
    """Also when the game's size changes on the way."""
    for picture in (large(grid(27)), large(grid(27)), large(COMING), large(CHARACTERS)):
        player.show(picture)
    assert player.known == WORLD
    for picture in (LARGE_GAME, large(CHARACTERS), LARGE_GAME, CHARACTERS, GAME, large(CHARACTERS), GAME):
        assert player.show(picture) == WORLD
    assert player.show(large(grid())) == UNKNOWN


def test_long_without_the_game_at_2560_by_1440_loses_the_world(player):
    """The picture can be a whole screen on which the game now has another size, and its login another place."""
    player.plays().show(LARGE_GAME)
    player.show(GAME)
    assert [player.show(LARGE_GAME) for _ in range(21)] == [WORLD] * 20 + [UNKNOWN]  # 5 seconds, or a quarter more
    player = Player().plays()
    for _ in range(20):
        player.show(LARGE_GAME)
    for _ in range(100):
        player.fails(CaptureReason.MINIMIZED)
    assert player.known[0] == "Windia" and player.show(LARGE_GAME) == UNKNOWN  # the time minimized does not count


def test_the_cash_shop_keeps_the_world_and_not_the_channel(player):
    """Also for a minute. Afterwards the 5 seconds begin anew."""
    player.plays()
    for _ in range(4):
        player.show(LARGE_GAME)
    for _ in range(240):
        assert player.show(SHOP)[0] == "Windia"
    assert player.known == WORLD
    assert [player.show(LARGE_GAME) for _ in range(21)] == [WORLD] * 20 + [UNKNOWN]


def test_a_picture_of_the_cash_shop_that_is_sent_again_does_not_keep_the_world(player):
    """A browser's share that stalls sends it each second, while the player can log in to another world."""
    player.plays()
    for _ in range(12):
        player.show(SHOP)
    assert [player.show(SHOP, after=1, again=True) for _ in range(6)] == [WORLD] * 5 + [UNKNOWN]
    assert player.show(SHOP) == player.show(GAME) == UNKNOWN


def test_a_picture_of_another_size_during_the_visit_does_not_keep_the_world(player):
    """The size cannot be changed in the Cash Shop (the owner, 2026-12-26), so whoever shows another one may have left it."""
    player.plays().show(SHOP)
    assert [player.show(ELSEWHERE)[0] for _ in range(6)] == ["Windia"] * 5 + [None]


def test_the_cash_shop_seen_too_late_does_not_keep_the_world(player):
    player.plays()
    assert player.show(SHOP, after=1.25)[0] == "Windia"
    for _ in range(20):
        player.show(LARGE_GAME)
    assert player.known == WORLD and player.show(SHOP) == UNKNOWN


def test_what_looks_like_the_cash_shop_before_play_keeps_nothing(player):
    player.enters(large(grid(27)), large(grid(27)))
    assert [player.show(SHOP) for _ in range(11)] == [WORLD] * 10 + [UNKNOWN]


def test_missing_pictures_in_the_cash_shop_have_the_same_limit_as_before(player):
    """1.25 seconds, once the status bar was last seen more than 5 seconds ago."""
    player.plays()
    for _ in range(24):
        player.show(SHOP)
    assert player.show(SHOP, after=1.25) == WORLD and player.show(SHOP, after=1.5) == UNKNOWN


@pytest.mark.parametrize("visit", [False, True])
def test_a_share_that_stalls_on_the_status_bar_keeps_the_world_also_after_the_cash_shop(player, visit):
    """A known limit: 40 seconds of the same picture, in which the player can log in to another world. A visit before it changes nothing."""
    player.plays()
    for _ in range(40 if visit else 0):
        player.show(SHOP)
    player.show(LARGE_GAME, fades=True)
    for _ in range(40):
        player.show(LARGE_GAME, after=1.0, again=True, fades=True)
    assert player.show(LARGE_GAME, fades=True)[0] == "Windia"


def test_a_login_after_the_cash_shop_ends_the_world_at_once(player):
    player.plays().show(SHOP)
    assert player.show(large(LOGIN)) == UNKNOWN


def test_another_world_chosen_where_the_screens_are_not_recognised(shown):
    """The game at 1280 x 720 in full screen, stretched to 2560 x 1440, if it draws these screens at their own size: the book stands elsewhere."""
    def stretched(made):
        return made[24:744, 43:1323].repeat(2, 0).repeat(2, 1)
    bar = frame_with("level-42", 1280, 720).pixels.repeat(2, 0).repeat(2, 1)
    assert before_play.book_at(stretched(LOGIN)) is None
    assert shown.show(large(grid(27)), large(grid(27)), large(COMING), large(CHARACTERS), LARGE_GAME, bar, bar).value == "Windia"
    seen = [LARGE_GAME] * 4 + [stretched(LOGIN)] * 8 + [stretched(grid(3, world="Zenith"))] * 12 + [stretched(CHARACTERS)] * 8 + [LARGE_GAME] * 3 + [bar] * 3  # 8.5 seconds
    assert shown.show(*seen) is None and shown.engine.state.snapshot()["level"].value == 42


def test_the_engine_knows_nothing_of_a_size_without_known_places(shown):
    shown.show(grid(27), grid(27, box=True), CHARACTERS)
    assert shown.show(*[np.zeros((1080, 1920, 3), np.uint8)] * 6) is None


def test_one_look_at_a_world_is_not_enough_at_2560_by_1440(player):
    """Also with the box: there is no ring to make one look sure."""
    for picture in (large(grid(27, box=True)), large(COMING), large(CHARACTERS)):
        assert player.show(picture) == UNKNOWN


def test_before_play_a_picture_at_2560_by_1440_that_shows_nothing_known_ends_the_channel(player):
    """The rules in play begin with the game. Until then "Back" and another channel could go unseen."""
    player.enters(grid(27, box=True))
    assert player.show(LARGE_GAME) == WORLD
    assert Player().plays().show(LARGE_GAME) == ("Windia", 27)


def test_from_the_characters_2_and_a_half_seconds_without_the_game_lose_the_world(player):
    """"Back" and another world are near. Black pictures took 1.5 seconds before the game."""
    player.enters(large(grid(27)), large(grid(27)))
    assert [player.show(LARGE_GAME) for _ in range(11)] == [WORLD] * 10 + [UNKNOWN]


def test_made_up_evenings_never_give_a_wrong_world():
    """Any pace, gaps, repeats, parts and sizes. A wrong channel is possible in one known way before play, when no picture catches
    a short look at the characters (the spec's section 9)."""
    found = whereabouts_sessions.count(1, 1500, Whereabouts)
    assert found["wrong world"] == 0 and found["wrong channel in the log"] == 0 and found["wrong channel kept"] <= 1
    assert found["play, world known"] > 0.2 * found["play"] and found["play after a switch, world known"] > 0.1 * found["play after a switch"]


@pytest.mark.parametrize("anywhere", [False, True])
def test_made_up_evenings_at_2560_by_1440_never_give_a_wrong_world_in_play_nor_a_channel(anywhere):
    """Also when the game takes another size inside the picture, where its screens before play are not recognised. Before play the old world can stay
    for a moment then: whoever goes from the game to the characters and "Back" can be in another world within the 5 seconds (2 of 36,000 evenings)."""
    found = whereabouts_sessions.count(2, 1500, Whereabouts, large=True, anywhere=anywhere)
    assert found["wrong world in play"] == found["wrong channel in the log"] == found["channel wrong in a picture of play"] == 0
    assert found["wrong world"] <= 2 and found["play, world known"] > 0.05 * found["play"]


def test_made_up_evenings_whose_size_changes_also_in_the_cash_shop_never_give_a_wrong_world_in_play():
    """There and back, every 15 seconds on average, with visits that end at the login too. Without a share that stalls."""
    found = whereabouts_sessions.count(6, 1500, Whereabouts, large=True, resizes=15.0)
    assert found["wrong world in play"] == found["channel wrong in a picture of play"] == 0 and found["wrong world"] <= 2
    without = whereabouts_sessions.count(6, 1500, Blind, large=True, resizes=15.0)
    assert found["the Cash Shop, world known"] > 1.2 * without["the Cash Shop, world known"]


class Blind(Whereabouts):
    """The rule without the Cash Shop."""

    def see(self, *given):
        return super().see(*given[:6])


class Trusting(Whereabouts):
    """A rule that also takes a picture sent again for the Cash Shop in sight."""

    def see(self, seen, shown, game, known, fills, look, cash_shop):
        entered = super().see(seen, shown, game, known, fills, look, cash_shop)
        if cash_shop and seen.again and self._playing and self.server is not None:
            self._told_at = seen.time
        return entered


def test_made_up_evenings_in_a_share_that_stalls_in_the_cash_shop():
    """For up to a minute, in which the player can log in to another world. The game's own bar sent again gives wrong worlds too, as before."""
    now, before, trusting = (whereabouts_sessions.count(7, 3000, rule, stalls=True, large=True, resizes=60.0, longest=60) for rule in (Whereabouts, Blind, Trusting))
    assert now["wrong world in play"] <= before["wrong world in play"] < trusting["wrong world in play"]
    assert now["wrong world"] <= before["wrong world"]


@pytest.mark.parametrize("large", [False, True])
def test_made_up_evenings_never_give_a_wrong_channel_in_play(large):
    """With portals, changes, refusals, one beside a portal with Up held, the Cash Shop, a covered name or window, and the game minimized right after the
    click. Criterion 20."""
    found = whereabouts_sessions.count(3, 1500, Whereabouts, large=large)
    assert found["channel wrong in a picture of play"] == 0 and found["play, channel known"] > 0.15 * found["play"]


def test_made_up_evenings_in_a_share_that_stalls(monkeypatch):
    """While the player logs in, the page sends the last picture again each second."""
    assert whereabouts_sessions.count(3, 1500, Whereabouts, stalls=True)["channel wrong in a picture of play"] == 0
    monkeypatch.setattr(whereabouts, "NOTHING_NEW", 1000.0)
    assert whereabouts_sessions.count(3, 1500, Whereabouts, stalls=True)["channel wrong in a picture of play"] > 0


@pytest.mark.parametrize("limit", [2.5, 1000.0])
def test_the_made_up_evenings_find_a_longer_time_without_the_game(monkeypatch, limit):
    monkeypatch.setattr(whereabouts, "WITHOUT_GAME", limit)
    assert whereabouts_sessions.count(3, 1500, Whereabouts)["channel wrong in a picture of play"] > 0


def test_a_sign_that_cannot_be_told_keeps_what_was_chosen(player):
    """The screen fades to black, or the hand lies over the sign. Another world cannot be chosen without the scroll in sight."""
    player.enters(grid(27, box=True))
    assert player.show(UNREAD_SIGN) == ("Windia", 27)
    assert player.show(CHARACTERS) == ("Windia", 27)
    player.show(GAME)
    assert player.show(UNREAD_SIGN) == WORLD  # whoever leaves the game may come back on another channel
    assert player.show(CHARACTERS) == WORLD


def test_a_window_that_is_gone_or_another_one_ends_both(player):
    assert player.plays().fails(CaptureReason.WINDOW_GONE, number=None) == UNKNOWN
    assert player.plays().show(GAME, number=2) == UNKNOWN
    player = Player().plays()
    assert player.fails(CaptureReason.MINIMIZED, number=2) == UNKNOWN


@pytest.mark.parametrize("picture", [ELSEWHERE, PLAY_ELSEWHERE], ids=["1920 x 1080", "with the status bar"])
@pytest.mark.parametrize("more", [{}, {"parts": PART}], ids=["whole", "in parts"])
def test_one_picture_of_a_size_without_known_places_keeps_both(player, picture, more):
    assert player.plays().show(picture, **more) == ("Windia", 27)
    assert player.show(GAME) == ("Windia", 27)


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
    for _ in range(10):
        player.fails(CaptureReason.MINIMIZED, 1.0)
    for _ in range(4):
        assert player.fails(CaptureReason.TIMED_OUT, 1.0) == WORLD
    player.fails(CaptureReason.TIMED_OUT, 1.0)
    assert player.fails(CaptureReason.TIMED_OUT, 1.0) == UNKNOWN


def test_a_second_login_gives_its_own(player):
    player.plays()
    player.show(LOGIN)
    assert player.enters(grid(world="Zenith"), grid(9, box=True, world="Zenith")) == ("Zenith", 9)


# Part B, section 12: the channel in play

HERE, THERE = {"map": "Perion"}, {"map": "Henesys"}
KNOWN = ("Windia", 27)
WITHOUT_THE_MINIMAP = Parts(None, False, {"status_bar": (0, HEIGHT - 60, WIDTH, 60)})
WITHOUT_THE_BAR = Parts(None, False, {"minimap": (0, 0, 560, 66)})


@pytest.fixture
def playing(player):
    """On channel 27, in Perion."""
    assert player.plays().show(GAME, **HERE) == KNOWN
    return player


def goes(player, back=THERE, dark=2, after=0.25, **more):
    """The screen turns dark and comes back."""
    for _ in range(dark):
        player.show(BLACK, after)
    return player.show(GAME, after, **back, **more)


def test_the_brightness_of_play():
    assert bright(GAME, None) and not bright(BLACK, None) and not bright(LARGE_GAME, None)
    for share in (0.05, 0.5, 0.88):  # fading: 226 of 255 is the brightest that was seen
        assert not bright((GAME * share).astype(np.uint8), None)
    large_bar = GAME.repeat(2, 0).repeat(2, 1)
    assert bright(large_bar, None) and not bright((large_bar * 0.88).astype(np.uint8), None)
    assert bright(chrome_like(GAME), None) and not bright(chrome_like((GAME * 0.88).astype(np.uint8)), None)


def test_a_part_without_the_status_bar_says_nothing_of_the_brightness():
    assert bright(GAME, WITHOUT_THE_MINIMAP) is True and bright(BLACK, WITHOUT_THE_MINIMAP) is False
    assert bright(BLACK, WITHOUT_THE_BAR) is None and bright(BLACK, Parts(None, False, None)) is False


def test_a_second_login_after_play_is_kept_over_its_black_screen(player):
    """The time since the game was last seen belongs to the play before it."""
    player.show(GAME, **HERE)
    player.show(BLACK)
    player.show(CHARACTERS)
    assert player.enters(grid(27, box=True)) == ("Windia", 27)
    for _ in range(8):
        assert player.show(BLACK) == ("Windia", 27)
    assert player.show(GAME, **HERE) == ("Windia", 27)


def test_since_when_the_channel_cannot_have_changed(player):
    """Also while it is not known, since what is read then holds back to that moment."""
    since = lambda: player.where.since  # noqa: E731
    assert since() is None and player.show(BLACK) == UNKNOWN and since() is None
    player.show(GAME, **HERE)
    begun = player.now
    assert since() == begun
    goes(player)  # another map
    assert since() == begun
    goes(player, THERE)  # the same one
    changed = player.now
    assert since() == changed
    player.show(GAME, 1.0, **THERE, window=18)
    assert player.known == ("Windia", 18) and since() == changed
    player.show(GAME, **THERE, window=18)
    assert since() == changed
    player.show(GAME, **THERE, window=35)  # it changed though no rule saw it, so nobody knows when
    assert player.known == ("Windia", 35) and since() == player.now
    player.fails(CaptureReason.MINIMIZED, 1.5)
    player.show(GAME, **THERE)
    assert since() == player.now
    player.show(CHARACTERS)
    assert since() is None


def test_another_map_keeps_the_channel_and_the_same_one_ends_it(playing):
    assert goes(playing) == KNOWN
    assert goes(playing, HERE) == KNOWN
    assert goes(playing, HERE) == WORLD


@pytest.mark.parametrize("before, after", [(None, "Henesys"), ("Perion", None), (None, None)], ids=["none before", "none after", "none"])
def test_a_map_without_a_name_ends_the_channel(playing, before, after):
    """As with the pointer's hand on the title, where no name reads."""
    for _ in range(2):
        playing.show(GAME, map=before)
    assert goes(playing, {"map": after}) == WORLD


@pytest.mark.parametrize("after, known", [(0.5, KNOWN), (0.51, WORLD)])
def test_a_fade_that_has_just_begun_keeps_the_name_of_the_picture_before(playing, after, known):
    """The picture still counts as bright, but no name reads in it any more."""
    playing.show(GAME, after)
    assert goes(playing) == known


def test_such_a_name_is_never_handed_on_further(playing):
    """At a slow rate a whole portal can hide between two looks."""
    for _ in range(2):
        playing.show(GAME, 0.1)
    assert goes(playing) == WORLD


def test_nor_over_a_dark_picture(playing):
    playing.show(BLACK, 0.1)
    assert playing.show(GAME, 0.1, window=27) == KNOWN
    assert goes(playing) == WORLD


def test_the_same_map_after_such_a_fade_ends_the_channel(playing):
    playing.show(GAME)
    assert goes(playing, HERE) == WORLD


def test_only_the_last_bright_picture_and_the_first_one_count(playing):
    playing.show(GAME)
    playing.show(GAME, **HERE)
    assert goes(playing) == KNOWN
    playing.show(BLACK)
    playing.show(GAME)  # no name in the first one
    assert playing.show(GAME, **HERE) == WORLD


def test_a_first_bright_picture_sent_in_parts_without_the_minimap(playing):
    """Nobody can tell which map it is, and the next one that names it can be after another change."""
    assert goes(playing, {}, parts=WITHOUT_THE_MINIMAP) == WORLD
    assert playing.show(GAME, **THERE) == WORLD


def test_a_picture_that_fades_is_a_dark_one(playing):
    """Though the status bar is found in it, and another name could be read."""
    faded = (GAME * 0.8).astype(np.uint8)
    playing.show(faded, **THERE, fades=True)
    playing.show(faded, **THERE, fades=True)
    assert playing.show(GAME, **HERE) == WORLD


def test_a_bright_picture_without_the_status_bar_is_not_the_game_that_is_back(playing):
    covered = np.full_like(GAME, 255)
    playing.show(BLACK)
    playing.show(covered, **THERE)
    assert playing.known == KNOWN and playing.show(GAME, **HERE) == WORLD


@pytest.mark.parametrize("gap, known", [(1.25, KNOWN), (1.26, WORLD)])
def test_the_time_between_two_looks(playing, gap, known):
    assert playing.show(GAME, gap, **HERE) == known


@pytest.mark.parametrize("more", [{"again": True}, {"parts": WITHOUT_THE_BAR}, {"reason": CaptureReason.MINIMIZED}, {"reason": CaptureReason.TIMED_OUT}],
                         ids=["sent again", "no status bar's place", "minimized", "none"])
def test_what_is_no_look(playing, more):
    """More than 1.25 seconds of any of them end the channel, and the world stays."""
    picture = None if "reason" in more else BLACK if "parts" in more else GAME
    assert [playing.show(picture, **more) for _ in range(6)] == [KNOWN] * 5 + [WORLD]
    assert playing.show(GAME, **HERE) == WORLD


@pytest.mark.parametrize("last, known", [(0.25, KNOWN), (0.26, WORLD)])
def test_the_time_of_what_is_no_look(playing, last, known):
    playing.show(GAME, 1.0, again=True)
    assert playing.show(GAME, last, again=True) == known


@pytest.mark.parametrize("last, known", [(0.25, KNOWN), (0.26, WORLD)])
def test_the_time_without_the_game(playing, last, known):
    """1.5 seconds, or a hundredth more, from the last bright picture to the first."""
    for _ in range(5):
        playing.show(BLACK)
    assert playing.show(GAME, last, **THERE) == known


def test_a_change_beside_a_portal_with_up_held(playing):
    """About 2.0 seconds dark, half a second in Perion that no picture catches, and the portal: another name after 2.5 seconds."""
    for _ in range(3):
        playing.show(BLACK, 0.8)
    assert playing.show(GAME, 0.1, **THERE) == WORLD


def test_the_window_gives_the_channel(playing):
    assert playing.show(GAME, **HERE, window=18) == ("Windia", 18)
    assert playing.where.in_window and playing.where.read_at == playing.now
    assert playing.show(GAME, **HERE) == ("Windia", 18) and not playing.where.in_window
    assert goes(playing, HERE) == WORLD
    assert playing.show(GAME, **HERE, window=35) == ("Windia", 35)


def test_the_window_gives_the_world_too_when_leafpeek_was_started_later(player):
    player.show(GAME, **HERE)
    assert player.show(GAME, **HERE, window=18) == ("Windia", 18)
    assert goes(player) == ("Windia", 18)
    assert set(switches(player)[6:]) == {WORLD}


def test_the_window_replaces_another_known_world(player):
    """As after a login whose screens nobody saw."""
    player.enters(grid(world="Zenith"), grid(9, box=True, world="Zenith"))
    assert player.show(GAME, **HERE) == ("Zenith", 9)
    assert player.show(GAME, **HERE, window=9) == ("Windia", 9) and player.where.since == player.now
    player = Player()
    player.enters(grid(world="Zenith"), grid(world="Zenith"))
    player.show(GAME, **HERE)
    assert player.show(GAME, **HERE, window=9) == ("Windia", 9) and player.where.since == player.now


@pytest.mark.parametrize("picture, more", [(GAME, {"again": True}), (BLACK, {"fades": True}), (PLAY_ELSEWHERE, {})], ids=["sent again", "dark", "another size"])
def test_a_window_that_does_not_count(playing, picture, more):
    assert playing.show(picture, window=18, **more) == KNOWN


def test_from_a_browser_two_new_pictures_of_the_window_must_agree():
    player = Player(twice=True)
    player.show(GAME, **HERE)
    assert player.show(GAME, window=18) == UNKNOWN and player.show(GAME, window=18, again=True) == UNKNOWN
    assert player.show(GAME, window=28) == UNKNOWN
    assert player.show(GAME) == UNKNOWN and player.show(GAME, window=28) == UNKNOWN
    assert player.show(GAME, window=28) == ("Windia", 28)


def test_the_black_screen_before_the_game_ends_nothing(player):
    """For 2.5 seconds; two real logins took 1.26 and 1.52. Also though the status bar is found while the screen still fades in."""
    player.enters(grid(27, box=True))
    for _ in range(8):
        assert player.show(BLACK) == KNOWN
    assert player.show((GAME * 0.5).astype(np.uint8), fades=True) == KNOWN
    assert player.show(GAME) == KNOWN and player.show(GAME, **HERE) == KNOWN


@pytest.mark.parametrize("picture, fades", [(BLACK, False), (np.full_like(GAME, 255), False), ((GAME * 0.8).astype(np.uint8), True)], ids=["black", "status bar covered", "darker"])
def test_when_play_is_never_seen_the_channel_of_the_login_ends(player, picture, fades):
    """Something covers the status bar from the login on, so the rules in play never begin."""
    player.enters(grid(27, box=True))
    assert [player.show(picture, fades=fades) for _ in range(11)] == [KNOWN] * 10 + [WORLD]
    assert player.show(GAME, **HERE) == WORLD


@pytest.mark.parametrize("at", [[], [BLACK]], ids=["characters", "black"])
@pytest.mark.parametrize("last, known", [(0.0, KNOWN), (0.01, WORLD)])
def test_before_play_a_picture_sent_again_holds_the_channel_for_a_short_time(player, at, last, known):
    """A share that gives nothing new sends its last picture again, while the player may choose another channel."""
    player.enters(grid(27, box=True))
    for picture in at:
        player.show(picture)
    still = whereabouts.NOTHING_NEW
    for _ in range(3):
        assert player.show(at[0] if at else CHARACTERS, still / 4, again=True) == KNOWN
    assert player.show(BLACK, still / 4 + last) == known
    assert player.show(GAME, **HERE) == known


def test_time_minimized_is_no_time_with_the_same_picture(player):
    player.enters(grid(27, box=True))
    for _ in range(20):
        player.fails(CaptureReason.MINIMIZED)
    assert player.show(BLACK) == KNOWN


@pytest.mark.parametrize("then", [{}, {"again": True}], ids=["new", "sent again"])
def test_a_ring_that_is_only_sent_again_does_not_count(player, then):
    """Also not with the box in the repeated picture. The world stays."""
    for picture in (grid(27), grid(27), grid(27, box=True)):
        player.show(picture)
    for _ in range(5):
        player.show(grid(27, box=True), 1.0, again=True)
    assert player.show(COMING) == UNKNOWN and player.show(CHARACTERS) == WORLD
    player = Player()
    player.show(grid(27, box=True))
    for _ in range(5):
        player.show(grid(27, box=True), 1.0, again=True)
    player.show(grid(27, box=True), **then)
    assert player.enters() == (UNKNOWN if then else KNOWN)


def test_a_channel_chosen_after_play_is_not_held_to_the_map_of_before(playing):
    for picture in (BLACK, LOGIN):
        playing.show(picture)
    playing.enters(grid(9), grid(9, box=True))
    playing.show(BLACK)
    assert playing.show(GAME, **HERE) == ("Windia", 9)


# In the engine

SAID = "world {}, channel {} chosen at login"


class Shown:
    """An engine that is shown one picture after another."""

    def __init__(self, engine=None):
        self.engine, self.now, self.events = engine or leafpeek.Engine(frames=leafpeek.Replay("none")), 100.0, []

    def show(self, *given, after=0.25, **more):
        for pixels in given:
            self.now += after
            height, width = pixels.shape[:2]
            self.events += self.engine.process(Observation(self.now, make_window(width, height), pixels, None, **more))
        return self.engine.state.snapshot().get("server")

    @property
    def channel(self):
        return self.engine.state.snapshot().get("channel")

    @property
    def told(self):
        return [(e.data["server"], e.data["channel"]) for e in self.events if e.kind == "whereabouts_changed"]


@pytest.fixture
def shown(caplog):
    caplog.set_level(logging.INFO, "leafpeek")
    return Shown()


def test_the_engine_offers_the_world_and_the_channel(shown, caplog):
    assert shown.show(LOGIN, grid(27), grid(27, box=True), COMING) is None
    read_at = shown.now - 0.25
    for picture in (CHARACTERS, BLACK, GAME, GAME):
        assert shown.show(picture) == Accepted("Windia", read_at, False)
        assert shown.channel == Accepted(27, read_at, False)
    assert shown.told == [("Windia", 27)]
    assert caplog.messages.count(SAID.format("Windia", 27)) == 1
    assert shown.show(LOGIN) is None and shown.told[1:] == [(None, None)]


def in_perion(channel=None, clicked=None, under_mouse=None):
    """The game with an open minimap, and with the window "Change Channel" on this channel."""
    pixels = GAME.copy()
    title = full("Victoria Road", "Perion")[:70, :400]
    pixels[:70, :400] = title
    if channel is not None:
        window = change_channel_screens.window(channel, clicked, under_mouse)
        pixels[284:284 + window.shape[0], 402:402 + window.shape[1]] = window
    return pixels


def test_the_engine_reads_the_channel_from_the_window(shown, caplog):
    """The channel is known inside, and the log says it each time the window is opened."""
    plain, open_ = in_perion(), in_perion(28)
    assert shown.show(plain, plain) is None
    assert shown.show(open_, open_, in_perion(28, 18), plain, open_).value == "Windia"
    assert shown.channel == Accepted(28, shown.now, True) and shown.told == [("Windia", 28)]
    shown.show(plain)
    assert shown.channel == Accepted(28, shown.now - 0.25, False)  # out of sight once the window is closed
    assert caplog.messages.count("channel 28, from the change-channel window") == 2
    shown.show(*[BLACK] * 6, plain)
    assert shown.channel is None and shown.told[1:] == [("Windia", None)]
    shown.show(in_perion(18))
    assert shown.told[2:] == [("Windia", 18)]
    assert caplog.messages[-1] == "channel 18, from the change-channel window"


def test_the_engine_keeps_the_channel_while_the_mouse_is_over_another_button(shown, caplog):
    """That picture does not tell the channel, and the log does not say it again."""
    hovered = in_perion(28, under_mouse=5)
    shown.show(in_perion(), hovered)
    assert shown.channel is None
    shown.show(in_perion(28), hovered, in_perion(28), hovered)
    assert shown.channel.value == 28 and shown.told == [("Windia", 28)]
    assert caplog.messages.count("channel 28, from the change-channel window") == 1


def test_a_picture_sent_again_is_no_look_in_the_engine(shown):
    """The first of these went past the engine, as when a newer one overtakes it."""
    shown.show(in_perion())
    shown.show(in_perion(28), again=True)
    assert shown.channel is None
    shown.show(in_perion(28))
    assert shown.channel.value == 28


def test_from_a_browser_the_engine_asks_for_two_pictures_of_the_window():
    shown = Shown(leafpeek.Engine(frames=leafpeek.Replay("none"), browser=True))
    plain, open_ = in_perion(), in_perion(28)
    shown.show(plain, open_, plain, open_)
    assert shown.channel is None
    shown.show(open_)
    assert shown.channel.value == 28


def test_the_event_of_a_loss_names_no_time(shown):
    shown.show(in_perion(28), *[BLACK] * 7)
    lost = [e.data for e in shown.events if e.kind == "whereabouts_changed"][1:]
    assert lost == [{"server": "Windia", "channel": None, "since": None}] and shown.engine._whereabouts.since is not None


def test_the_engine_keeps_the_channel_on_the_way_to_another_map(shown):
    there = GAME.copy()
    there[:70, :400] = full("Victoria Road", "Henesys")[:70, :400]
    shown.show(in_perion(28), BLACK, BLACK, there, BLACK, in_perion())
    assert shown.channel.value == 28 and shown.told == [("Windia", 28)]  # and no event for a portal
    shown.show(BLACK, in_perion())
    assert shown.engine._whereabouts.channel is None


def test_leafpeek_events_names_only_what_changed():
    """An unchanged world is not named again."""
    now = [("Windia", None), ("Windia", 18), ("Windia", None), (None, None), ("Zenith", 9)]
    events = [Event("whereabouts_changed", 1, 1.0, n, {"server": server, "channel": channel, "since": None}, False) for n, (server, channel) in enumerate(now)]
    assert [describe(event, before) for event, before in zip(events, (None, "Windia", "Windia", "Windia", None))] == [
        "world Windia", "channel 18", "the channel is not known any more", "the world is not known any more", "world Zenith, channel 9"]


def test_the_log_says_when_the_channel_could_not_be_told(shown, caplog):
    shown.show(grid(4), grid(4, box=True), COMING, CHARACTERS)
    assert "world Windia, chosen at login; which channel could not be told" in caplog.messages


def test_the_log_says_once_that_a_world_is_not_known(shown, caplog):
    for _ in range(2):
        shown.show(grid(world="Broa"), grid(world="Broa"), COMING, CHARACTERS, GAME)
    assert shown.told == [] and len([m for m in caplog.messages if NOT_KNOWN in m]) == 1


NOT_KNOWN = "does not know this world yet"


def test_the_log_does_not_say_so_when_a_picture_reads_the_name(shown, caplog):
    """In the first real login something covered the name for one picture, 18 seconds before it was read."""
    shown.show(LOGIN, grid(world="Broa"), grid(), grid(world="Broa"), COMING, CHARACTERS, GAME)
    assert not [m for m in caplog.messages if NOT_KNOWN in m]
    shown.show(LOGIN, grid(), ROLLED, grid(world="Broa"), LOGIN)
    assert not [m for m in caplog.messages if NOT_KNOWN in m]


@pytest.mark.parametrize("then", [COMING, CHARACTERS, LOGIN, BLACK, GAME], ids=["characters coming", "characters", "login", "black", "game"])
def test_the_log_says_so_once_the_channels_are_gone(shown, caplog, then):
    shown.show(grid(world="Broa"), grid(world="Broa"), ROLLED)
    shown.engine.process(Observation(shown.now + 0.25, make_window(WIDTH, HEIGHT), BLACK, None, parts=PART))  # a part cannot tell
    assert not [m for m in caplog.messages if NOT_KNOWN in m]
    shown.show(then, then)
    assert len([m for m in caplog.messages if NOT_KNOWN in m]) == 1


def test_another_character_and_its_identity_check_keep_the_world(shown):
    """Every other value is forgotten then. The lower level begins the check, and no name can be read, so after 30 seconds it is another character."""
    shown.show(grid(27), grid(27, box=True), CHARACTERS, frame_with("level-42").pixels, BLACK)
    for _ in range(40):
        assert shown.show(GAME, after=1.0).value == "Windia"
    kinds = [e.kind for e in shown.events]
    assert kinds.count("identity_check_started") == 1 and kinds.count("stint_ended") == 1
    assert shown.engine.state.snapshot()["level"].value == 41
    assert shown.told == [("Windia", 27), ("Windia", None)]  # black, and back without the map's name


def test_a_switch_of_character_says_that_the_channel_is_lost(shown, caplog):
    shown.show(grid(27), grid(27, box=True), CHARACTERS, BLACK, GAME, GAME)
    assert shown.show(*[BLACK] * 6, *[CHARACTERS] * 8, UNREAD_SIGN, BLACK, BLACK, GAME, GAME).value == "Windia"
    assert shown.told == [("Windia", 27), ("Windia", None)] and shown.engine._whereabouts.channel is None
    assert len([m for m in caplog.messages if m.startswith("world ")]) == 1


def test_minimizing_the_game_on_a_mac_says_that_the_channel_is_lost(shown):
    """As `minimizes` above, through the engine."""
    shown.show(grid(27), grid(27, box=True), CHARACTERS, BLACK, GAME, GAME)
    shown.show(np.zeros((797, 1354, 3), np.uint8))
    for reason in [CaptureReason.OFF_SCREEN, *[CaptureReason.MINIMIZED] * 20]:
        shown.now += 0.25
        shown.events += shown.engine.process(Observation(shown.now, None, None, reason))
    assert shown.show(np.zeros((652, 1039, 3), np.uint8), np.zeros((796, 1369, 3), np.uint8), GAME).value == "Windia"
    assert shown.told == [("Windia", 27), ("Windia", None)]


def test_in_play_the_channels_are_not_read(shown, monkeypatch):
    shown.show(GAME)
    monkeypatch.setattr(world_channel, "read", lambda book: pytest.fail("read in play"))
    shown.show(GAME, BLACK, GAME)


def test_at_2560_by_1440_the_engine_gives_the_world_without_the_channel(shown, caplog):
    assert shown.show(large(grid(27)), large(grid(27, box=True)), large(CHARACTERS)).value == "Windia"
    assert shown.engine.state._looked.before_play and shown.told == [("Windia", None)] and shown.engine._whereabouts.channel is None
    assert "world Windia, chosen at login; which channel could not be told" in caplog.messages


LARGE_BAR = frame_with("level-42", 1280, 720).pixels.repeat(2, 0).repeat(2, 1)


@pytest.mark.parametrize("seconds", [6.87, 60.0])
def test_the_engine_keeps_the_world_over_a_visit_to_the_cash_shop(shown, seconds):
    """The recorded visit: dark for 1.05 seconds, the shop for 6.87, and dark for 1.06, at 3.7 pictures a second."""
    visit = [LARGE_GAME] * 4 + [SHOP] * round(seconds / 0.27) + [LARGE_GAME] * 4 + [LARGE_BAR] * 2
    assert shown.show(large(grid(27)), large(grid(27)), large(CHARACTERS), LARGE_GAME, LARGE_BAR).value == "Windia"
    assert shown.show(*visit, after=0.27).value == "Windia" and shown.told == [("Windia", None)] and shown.channel is None


def test_the_cash_shop_is_looked_for_only_when_that_can_matter(shown, monkeypatch):
    asked = []
    monkeypatch.setattr(cash_shop, "in_sight", lambda pixels: bool(asked.append(pixels.shape)))
    shown.show(LARGE_GAME, SHOP)  # no world is known
    shown.show(large(grid(27)), large(grid(27)), large(CHARACTERS), LARGE_BAR)
    shown.show(LARGE_GAME, parts=Parts(None, False, {"status_bar": (0, 660, 1280, 60)}))
    shown.show(SHOP, again=True)
    shown.show(BLACK, GAME)  # at 1366 x 768 the world has no such limit
    assert not asked
    shown.show(LARGE_GAME)
    assert len(asked) == 1


def test_a_browser_s_pictures_give_the_world_and_the_channel_too():
    shown = Shown(leafpeek.Engine(frames=leafpeek.Replay("none"), browser=True))
    for picture in (grid(27), grid(27, box=True), CHARACTERS):
        shown.show(chrome_like(framed(picture)))
    assert shown.told == [("Windia", 27)]


# The owner's recordings, whole and with fewer pictures

NEW, OLD, BLURRED = "login-channel-2026-12-25", "auto-new-level-digit-20261216-130102", "game-restart"


def played(recording, every=1, start=0):
    """The worlds told, and the worlds with their channels that the log named."""
    if not (RECORDINGS / recording).exists():
        pytest.skip("needs the project owner's recordings")
    frames, told, entered, number = leafpeek.Replay(RECORDINGS / recording), [], [], 0
    engine = leafpeek.Engine(frames=frames)
    frames.open()
    while (seen := frames.next(Stop())) is not None:
        if seen.pixels is not None:
            number += 1
            if (number - 1) % every != start:
                continue
        told += [e.data["server"] for e in engine.process(seen) if e.kind == "whereabouts_changed"]
        where = engine._whereabouts
        if where.server is not None and (not entered or entered[-1] != (where.server, where.channel)):
            entered.append((where.server, where.channel))
        assert (found.value if (found := engine.state.snapshot().get("channel")) is not None else None) == where.channel
    return told, entered


@pytest.mark.owner_data  # reads the owner's recordings
@pytest.mark.parametrize("recording, world, channel", [(NEW, "Windia", 27), (OLD, "Windia", 28), (BLURRED, "Windia", None)])
def test_the_real_logins(recording, world, channel, caplog):
    """The labels of the blurred one do not prove the channels, so 36 is not given."""
    caplog.set_level(logging.INFO, "leafpeek")
    told, entered = played(recording)
    assert [w for w in told if w is not None] == [world] and entered[0] == (world, channel)
    assert {c for _, c in entered} <= {channel, None}
    said = [m for m in caplog.messages if m.startswith("world ")]
    assert said == ([SAID.format(world, channel)] if channel else ["world Windia, chosen at login; which channel could not be told"])


@pytest.mark.owner_data  # reads the owner's recordings
@pytest.mark.parametrize("recording, channel", [(NEW, 27), (OLD, 28), (BLURRED, 36)])
@pytest.mark.parametrize("every, start", [(every, start) for every in (2, 4) for start in range(every)])
def test_fewer_pictures_of_the_real_logins_never_give_another_channel(recording, channel, every, start):
    told, entered = played(recording, every, start)
    assert set(told) <= {"Windia", None} and set(entered) <= {("Windia", channel), ("Windia", None)}


@pytest.mark.owner_data  # reads the owner's recordings
@pytest.mark.parametrize("recording, channel", [(NEW, 27), (OLD, 28)])
@pytest.mark.parametrize("every, start", [(1, 0), (2, 1)])
def test_the_real_logins_with_black_pictures_that_are_all_alike(recording, channel, every, start):
    """A browser's page then sends the first one again, up to the first bright picture of the game."""
    if not (RECORDINGS / recording).exists():
        pytest.skip("needs the project owner's recordings")
    frames, engine, black, number = leafpeek.Replay(RECORDINGS / recording), leafpeek.Engine(frames=leafpeek.Replay("none")), False, 0
    frames.open()
    where = engine._whereabouts
    while (seen := frames.next(Stop())) is not None and where.since is None:
        number += seen.pixels is not None
        if seen.pixels is None or (number - 1) % every != start:
            continue
        again = black and seen.pixels.max() < 60
        engine.process(replace(seen, again=again))
        black = seen.pixels.max() < 60
    assert where.since is not None and where.channel == channel


FULL = {"auto-new-level-digit-20261212-195503": True, "auto-new-level-digit-20261213-120948": True, "auto-new-level-digit-20261213-201726": False}


@pytest.mark.owner_data  # reads the owner's recordings
@pytest.mark.parametrize("recording", FULL)
@pytest.mark.parametrize("every, start", [(every, start) for every in (1, 2, 4) for start in range(every)])
def test_the_real_logins_at_2560_by_1440(recording, every, start):
    told, entered = played(recording, every, start)
    assert told == (["Windia"] if FULL[recording] and every == 1 else told[:1]) and set(told) <= {"Windia"} and set(entered) <= {WORLD}
    assert FULL[recording] or not told


@pytest.mark.owner_data  # reads the owner's recordings
@pytest.mark.parametrize("every, start", [(every, start) for every in (1, 2, 4) for start in range(every)])
def test_the_world_stays_over_two_real_changes_of_character(every, start):
    recording = RECORDINGS / "character-switch-there-and-back"
    if not recording.exists():
        pytest.skip("needs the project owner's recordings")
    frames = leafpeek.Replay(recording)
    frames.open()
    engine, number, screens_seen, events = leafpeek.Engine(frames=frames), 0, 0, []
    while (seen := frames.next(Stop())) is not None:
        number += 1
        if number == 1:  # the world chosen before the recording begins
            before = [replace(seen, time=seen.time - after, pixels=large(made)) for after, made in ((1.0, grid()), (0.75, grid()), (0.5, COMING), (0.25, CHARACTERS))]
            for one in before:
                engine.process(one)
        if (number - 1) % every == start:
            events += engine.process(seen)
            screens_seen += engine.state._looked.before_play
            assert engine.state.snapshot()["server"].value == "Windia" and engine._whereabouts.channel is None
    assert screens_seen and not [e for e in events if e.kind == "whereabouts_changed"]


# The recording of two changes of channel (criteria 14, 16 and 17)

def true_channel(n):
    return 28 if n < 50 else 18 if n < 74 else 35


class Read:
    """Everything that the channel in play needs of the recording's pictures, read once, so that they can be shown in many ways."""

    def __init__(self):
        engine = leafpeek.Engine(frames=leafpeek.Replay("none"))
        frames = leafpeek.Replay(change_channel_screens.recording())
        frames.open()
        self.pictures, looks, see = [], [], engine._whereabouts.see
        engine._whereabouts.see = lambda seen, shown, game, known, fills, look, shop: looks.append((game, look)) or see(seen, shown, game, known, fills, look, shop)
        while (seen := frames.next(Stop())) is not None:
            if seen.pixels is not None:
                engine.process(seen)
                self.pictures.append((seen.time, seen.window, *looks[-1]))

    def played(self, numbers, first=None, windows=True, slower=1.0):
        """The channel after each of these pictures. `first`: the channel known at the start. `windows` False: the window is covered all the while."""
        where, given = Whereabouts(), {}
        for n in numbers:
            time, window, game, look = self.pictures[n]
            where.see(Observation(100.0 + time * slower, window, GAME, None), None, game, True, True, look if windows else replace(look, window=None))
            if first is not None and not given:
                where.server, where.channel = "Windia", first
            given[n] = where.channel
        return given


@pytest.fixture(scope="module")
def recorded():
    return Read()


def wrong(given):
    """Bright pictures with a channel that is not the one the character is on."""
    return [n for n, channel in given.items() if n not in change_channel_screens.DARK and channel not in (None, true_channel(n))]


@pytest.mark.owner_data  # reads the owner's recordings
def test_the_whole_recording_of_the_changes(recorded):
    given = recorded.played(range(96))
    assert [given[n] for n in (11, 12, 47, 48, 51, 52, 71, 72, 95)] == [None, 28, 28, None, None, 18, 18, None, None] and not wrong(given)
    assert [n for n in range(1, 96) if given[n] != given[n - 1]] == [12, 48, 52, 72]  # lost 1.52 seconds after the last bright picture, while the screen is still black
    covered = recorded.played(range(96), first=28, windows=False)
    assert [n for n in range(1, 96) if covered[n] != covered[n - 1]] == [48] and covered[0] == 28


@pytest.mark.owner_data  # reads the owner's recordings
def test_fewer_pictures_of_the_changes_never_leave_an_old_channel(recorded):
    ways = [range(start, 96, every) for every in (1, 2, 4) for start in range(every)]
    random = Random(5)
    for _ in range(2000):
        left_out = random.uniform(0.1, 0.7)
        ways.append([n for n in range(96) if random.random() > left_out])
    ways += [[n for n in (27, 31, 35, 39, 43, 49, *range(50, 96, step))] for step in (2, 4)]
    for numbers in ways:
        for windows in (True, False):
            for slower in (1.0, random.uniform(0.77, 1.0)):  # and up to 1.3 times as quick
                assert not wrong(recorded.played(numbers, 28, windows, slower)), (list(numbers), windows, slower)


# The map changes in the stored recordings whose name reads before and after (criterion 19)

PORTALS = {"auto-level-up-20261207-101840": 1, "auto-new-level-digit-20261206-003202": 1, "auto-new-level-digit-20261211-113610": 1, "gains-bright": 2, "gains-bright-2": 1}


@pytest.mark.owner_data  # reads the owner's recordings
@pytest.mark.parametrize("recording", PORTALS)
def test_a_real_change_of_map_keeps_the_channel(recording):
    """At 4 pictures a second, without an event. At 2 and 1 the last bright picture before can be more than 1.5 seconds from the first one after: then it is lost."""
    if not (RECORDINGS / recording).exists():
        pytest.skip("needs the project owner's recordings")
    frames, engine, events, maps = leafpeek.Replay(RECORDINGS / recording), leafpeek.Engine(frames=leafpeek.Replay("none")), [], []
    frames.open()
    where = engine._whereabouts
    while (seen := frames.next(Stop())) is not None:
        found = engine.process(seen)
        if where.server is None and where.since is not None:
            where.server, where.channel = "Windia", 27  # as if chosen before the recording began
        else:
            events += [event for event in found if event.kind == "whereabouts_changed"]
        maps += [where._map] if where._map is not None and where._map not in maps[-1:] else []
    assert len(maps) == 1 + PORTALS[recording] and where.channel == 27 and not events
