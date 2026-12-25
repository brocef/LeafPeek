"""The overlay before play: minimized by itself, apart from the player's own Hide (docs/design.md, section 12.5)."""

from __future__ import annotations

import time

import pytest
from test_host import Display, plugin
from test_overlay_command import MARK, Playing, view as sent_view, words

from leafpeek.overlay import Box, Button, Dialog

PICTURE = (1366, 768)


@pytest.fixture
def screen():
    return Display([plugin("One", [[("Go", "go")]], [Box(1, 2, 3, 4)])])


def said(shapes):
    """What is drawn, without what its buttons do, which is made anew at each drawing."""
    return [(type(s).__name__, s.x, s.y, s.text, s.dot if hasattr(s, "dot") else None) if isinstance(s, Button) else s for s in shapes]


def buttons(shapes):
    return [s.text for s in shapes if isinstance(s, Button)]


class Game:
    """What the view says of the screen the game shows, and the player's clicks there."""

    def __init__(self, screen):
        self.screen = screen

    def shapes(self, before, notice=""):
        self.screen.view["before_play"] = before
        return self.screen.now(notice, PICTURE)

    def small(self, before):
        """Whether only the grip and Show are drawn."""
        return buttons(self.shapes(before)) == ["", "Show"]

    def press(self, text, before):
        self.shapes(before)
        self.screen.press(text, PICTURE)


@pytest.fixture
def game(screen):
    return Game(screen)


@pytest.mark.parametrize("notice", ["", "a warning"])
def test_before_play_it_looks_as_after_hide(game, notice):
    hidden = Game(Display([plugin("One", [[("Go", "go")]], [Box(1, 2, 3, 4)])]))
    hidden.press("Hide", False)
    assert said(game.shapes(True, notice)) == said(hidden.shapes(False, notice))
    assert game.small(True) and not game.small(False)


@pytest.mark.parametrize("given", [{}, {"before_play": False}, {"before_play": None}, {"before_play": "yes"}], ids=str)
def test_only_true_means_before_play(screen, given):
    """A host that does not say it gives what it gave before."""
    screen.view |= given
    assert "Settings" in buttons(screen.now(picture=PICTURE)) and not screen.minimized


def test_show_opens_it_for_this_time_only(game):
    game.press("Show", True)
    assert said(game.shapes(True)) == said(game.shapes(False))
    assert game.small(True)  # the next time


def test_hide_makes_it_small_again_and_leaves_play_as_it_is(game):
    game.press("Show", True)
    game.press("Hide", True)
    assert game.small(True) and not game.small(False)


def test_what_the_player_hid_in_play_can_be_opened_before_play_and_is_hidden_again_after_it(game):
    game.press("Hide", False)
    assert game.small(True)
    game.press("Show", True)
    assert not game.small(True)
    assert game.small(False)
    assert game.small(True)


def test_hide_all_drawings_before_play_hides_nothing_in_play(game):
    game.press("Show", True)
    game.press("Hide all drawings", True)
    assert game.small(True) and game.screen.window(PICTURE) is None
    assert not game.small(False)


def test_the_settings_window_is_closed_when_it_is_minimized_by_itself(game):
    game.press("Settings", False)
    assert game.screen.window(PICTURE) is not None
    assert game.small(True)
    assert not [s for s in game.shapes(False) if isinstance(s, Dialog)]


def test_a_settings_window_opened_before_play_goes_with_what_the_player_hid(game):
    game.press("Hide", False)
    game.press("Show", True)
    game.press("Settings", True)
    assert game.small(False)
    game.press("Show", False)
    assert game.screen.window(PICTURE) is None


def test_a_settings_window_opened_before_play_stays_in_play(game):
    game.press("Show", True)
    game.press("Settings", True)
    assert [s for s in game.shapes(False) if isinstance(s, Dialog)]


def test_a_countdown_for_a_capture_goes_on(monkeypatch):
    now, taken = [100.0], []
    monkeypatch.setattr(time, "monotonic", lambda: now[0])
    game = Game(Display([], capture=lambda: taken.append(1), chosen={"delay": 3}))
    game.press("Capture", False)
    now[0] += 2
    assert game.small(True) and not taken
    now[0] += 1
    game.shapes(True)
    assert taken == [1]


def test_it_stays_small_while_the_game_s_window_is_resized(tmp_path, monkeypatch):
    playing = Playing(tmp_path, monkeypatch)
    assert MARK in words(playing.draws(sent_view())[1])
    for picture in ((2732, 1592), (2000, 1000)):  # the second does not fit the window for a moment
        shapes = playing.draws({**sent_view(picture), "before_play": True}, after=0.1)[1]
        assert buttons(shapes) == ["", "Show"]
