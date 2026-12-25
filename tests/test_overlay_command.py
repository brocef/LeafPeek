"""`leafpeek overlay` with views whose pictures come from a browser ("the game's place", criteria 5 to 10): a made window, a canvas that only remembers, and a clock
that the test moves. Where a picture lies is in tests/test_placing.py."""

from __future__ import annotations

import io
import json
import logging
from dataclasses import replace

import pytest

from fakes import FakeClock, FakeGame, fake_platform
from leafpeek.host.placing import NOTICES, SIZE, UNKNOWN
from leafpeek.overlay import Box, Button, RoundedBox, Text
from leafpeek.platform.base import Size, WindowFinder
from leafpeek.tools.overlay import Connected
from test_host import plugin
from test_overlay import Measuring
from test_placing import RETINA

MARK = "a mark on the game"


class OneWindow(WindowFinder):
    def __init__(self, window, scale):
        self.window, self.scale = window, scale

    def find_game_window(self):
        return self.window

    def refresh(self, window):
        return self.window

    def backing_scale(self, window):
        return self.scale


class Playing:
    """The overlay's end of the command, fed one view at a time."""

    def __init__(self, folder, monkeypatch, window=RETINA, scale=2.0):
        monkeypatch.setenv("LEAFPEEK_DATA", str(folder))
        self.canvas, self.clock, self.windows = Measuring(), FakeClock(), OneWindow(window, scale)
        platform = replace(fake_platform(FakeGame()), windows=self.windows, overlay=lambda: self.canvas)
        self.connected = Connected([], io.StringIO(), platform, self.clock)

    def draws(self, view=None, after=0.0):
        """What is drawn once this view has come, `after` seconds later: the window it is placed on, and the shapes."""
        if view is not None:
            self.connected._views = [json.dumps(view)]
            self.connected.read()
        self.clock.now += after
        self.connected.overlay.step(self.clock.now)
        return self.canvas.shown


def view(picture=(2732, 1592), share="window", areas=None):
    """What a host shows whose one plugin has a card and a mark on the game."""
    tracker = plugin("Tracker", [[("some EXP",)]], [Box(100, 156, 40, 40), Text(100, 200, MARK)])
    return {"picture": list(picture), "scale": 2, "status_bar": None, "areas": areas or {}, "minimap_right": None, "notices": [], "text_size": 1.0, "plugins": [tracker],
            **({} if share == "missing" else {"share": share and {"surface": share}})}


def words(shapes):
    return " ".join(s.text for s in shapes if isinstance(s, Text | Button))


def dock(shapes):
    """The dock's place and size: the surface that holds the button Settings."""
    button = next(s for s in shapes if isinstance(s, Button) and s.text == "Settings")
    return next(s for s in shapes if isinstance(s, RoundedBox) and s.x <= button.x and s.x + s.width >= button.x + button.width and s.y <= button.y <= s.y + s.height)


def test_a_share_that_fits_is_drawn_on_the_window_s_frame_with_everything(tmp_path, monkeypatch):
    window, shapes = Playing(tmp_path, monkeypatch).draws(view())
    assert window.screen == RETINA.frame and window.drawing == Size(2732, 1592)
    assert MARK in words(shapes) and "some EXP" in words(shapes) and any(isinstance(s, Box) and (s.x, s.y) == (100, 156) for s in shapes)


@pytest.mark.parametrize("share, notice", [("monitor", NOTICES["monitor"]), ("browser", NOTICES["browser"]), ("unknown", UNKNOWN)])
def test_any_other_share_leaves_the_dock_and_says_what_to_share(tmp_path, monkeypatch, share, notice):
    """Criterion 9: no shape and no card, and a dock that stands still whatever is read."""
    playing, places = Playing(tmp_path, monkeypatch), []
    for areas in ({}, {"minimap": [0, 0, 700, 400]}, {"inventory": [300, 0, 900, 900], "shop": [0, 0, 2732, 700]}):
        window, shapes = playing.draws(view(share=share, areas=areas), after=10)
        assert window == RETINA and notice in words(shapes) and "Settings" in words(shapes)
        assert MARK not in words(shapes) and "some EXP" not in words(shapes) and not any(isinstance(s, Box) for s in shapes)
        places.append(dock(shapes))
    assert places[0] == places[1] == places[2]
    assert MARK in words(playing.draws(view(), after=1)[1])  # and all is back once the window is shared


def test_a_window_of_another_size_loses_its_drawings_at_once_and_is_told_after_two_seconds(tmp_path, monkeypatch, caplog):
    """Criterion 9a: a window that is being resized does not fit for a moment, which is nothing to say."""
    caplog.set_level(logging.INFO)
    playing, wrong = Playing(tmp_path, monkeypatch), view((2000, 1000))
    logged = lambda: [r.getMessage() for r in caplog.records if "does not fit" in r.getMessage()]  # noqa: E731
    playing.draws(view())
    for after in (0.1, 1.8):
        window, shapes = playing.draws(wrong, after=after)
        assert window == RETINA and MARK not in words(shapes) and "Settings" in words(shapes) and SIZE not in words(shapes)
    assert MARK in words(playing.draws(view(), after=0.05)[1])  # a fitting one in between: the 2 seconds begin anew
    assert SIZE not in words(playing.draws(wrong, after=0.1)[1]) and SIZE not in words(playing.draws(after=1.9)[1]) and logged() == []
    assert SIZE in words(playing.draws(after=0.2)[1]) and SIZE in words(playing.draws(after=30)[1])
    assert logged() == ["the shared picture does not fit the game's window: the picture is 2000×1000, the window with its title bar 1366×796, and the screen's scale 2"]
    playing.draws(view())
    playing.draws(wrong)
    playing.draws(after=3)
    assert len(logged()) == 2


@pytest.mark.parametrize("wrong, told", [
    ({"picture": [1920, 1080], "share": {"surface": "monitor"}}, "KeyError"),  # no `scale` and no `plugins`
    ({"picture": [1920, 1080], "share": {"surface": "window"}}, "KeyError"),
    ({"picture": [1920, 1080]}, "Error"),  # without `share`, as ever
    ({"picture": [1920], "share": {"surface": "window"}}, "TypeError"),
    ({"picture": ["wide", "high"]}, "TypeError"),
])
def test_a_wrong_view_is_told_on_the_game_and_does_not_end_the_overlay(tmp_path, monkeypatch, caplog, wrong, told):
    """A server of somebody's own can send anything."""
    playing = Playing(tmp_path, monkeypatch)
    for _ in range(3):
        _, shapes = playing.draws(wrong, after=3)
        assert len(shapes) == 1 and told in shapes[0].text
    assert caplog.text.count("the overlay's shapes could not be made") == 1  # not at each drawing
    window, shapes = playing.draws(view())
    assert window.screen == RETINA.frame and MARK in words(shapes)


def test_the_log_says_what_the_system_did_not(tmp_path, monkeypatch, caplog):
    caplog.set_level(logging.INFO)
    playing = Playing(tmp_path, monkeypatch, replace(RETINA, frame=None), None)
    playing.draws(view())
    assert SIZE in words(playing.draws(after=3)[1])
    assert "the window with its title bar not known, and the screen's scale not known" in caplog.text


@pytest.mark.parametrize("share", ["missing", None])
def test_pictures_from_no_browser_lie_on_the_drawing_area_as_before(tmp_path, monkeypatch, share):
    """Criterion 10."""
    window, shapes = Playing(tmp_path, monkeypatch).draws(view((2732, 1536), share))
    assert window.screen == RETINA.screen and window.drawing == Size(2732, 1536) and MARK in words(shapes)


def test_a_line_null_after_a_view_clears_the_drawings(tmp_path, monkeypatch):
    playing = Playing(tmp_path, monkeypatch)
    assert MARK in words(playing.draws(view())[1])
    playing.connected._views = ["null"]
    playing.connected.read()
    assert playing.draws()[1] == []
    assert MARK in words(playing.draws(view())[1])


def test_a_view_that_comes_between_the_placing_and_the_shapes_waits_for_the_next_drawing(tmp_path, monkeypatch):
    """Views come on a thread of their own. The shapes of one never lie by the size of another."""
    playing = Playing(tmp_path, monkeypatch)
    playing.draws(view())
    placing, newer = playing.connected.overlay._place, {**view((2732, 1592)), "plugins": []}

    def and_then_one_comes(window, scale):
        placed = placing(window, scale)
        playing.connected._view = newer
        return placed

    playing.connected.overlay._place = and_then_one_comes
    assert MARK in words(playing.draws(after=0.1)[1])
    assert MARK not in words(playing.draws(after=0.1)[1])
