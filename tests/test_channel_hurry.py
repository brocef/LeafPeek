"""About 8 pictures a second while "Select a world/channel" is shown, and the player's own pace before and after it (work item 2026-12-06-detect-the-server-
and-channel-..., the spec's section 8a and criterion 13), with a capture and a clock that the test moves."""

from __future__ import annotations

import pytest
import yaml
from fakes import FakeClock, FakeGame, fake_platform
from test_before_play import BLACK, GAME, HEIGHT, WIDTH, large
from test_picture_rate import Waits, choose
from test_whereabouts import CHARACTERS, COMING, LOGIN, grid

import leafpeek
from leafpeek.engine.inputs import CHANNEL_RATE, SEARCH, LocalCapture, PushInput
from leafpeek.frames import data
from leafpeek.frames.clips import Clips
from leafpeek.host import early
from leafpeek.platform.base import CaptureReason, CaptureResult, Frame
from leafpeek.tools import run

CHANNELS = grid()


class Login(FakeGame):
    """The running game with what its window shows now: a picture, "gone", or the reason why there is no picture."""

    def __init__(self, clock):
        super().__init__(clock=clock)
        self.size, self.shows = (WIDTH, HEIGHT), GAME

    def _state(self):
        return "gone" if isinstance(self.shows, str) else "frame"

    def find_game_window(self):
        return None if self._state() == "gone" else super().find_game_window()

    def grab(self, window, timeout):
        if isinstance(self.shows, CaptureReason):
            return CaptureResult.failed(self.shows)
        if isinstance(self.shows, Exception):
            raise self.shows
        return CaptureResult.of(Frame(pixels=self.shows, time=self.clock(), window=window))


class Capture:
    """An engine on a capture of that game, taking one picture after another as its thread does."""

    def __init__(self, rate=None, wrap=lambda frames: frames):
        self.clock = FakeClock()
        self.game, self.stopped = Login(self.clock), Waits(self.clock)
        self.own = LocalCapture(fake_platform(self.game), rate, self.clock)
        self.frames = wrap(self.own)
        self.engine = leafpeek.Engine(frames=self.frames)

    def show(self, *shown):
        """How long LeafPeek waited before it took each of these."""
        before = len(self.stopped.kept)
        for self.game.shows in shown:
            self.engine._take(lambda: self.frames.next(self.stopped))
        return self.stopped.kept[before:]


@pytest.fixture(params=["alone", "with clips"])
def capture(request):
    return Capture(wrap=Clips if request.param == "with clips" else lambda frames: frames)


def test_pictures_come_twice_as_often_while_the_channels_are_shown(capture):
    """The first wait after a picture is chosen by what that picture shows."""
    assert CHANNEL_RATE == 8
    capture.show(GAME)
    assert capture.show(LOGIN, CHANNELS) == [0.25, 0.25]
    assert capture.show(CHANNELS, grid(27), grid(27, box=True), COMING, CHARACTERS) == [0.125] * 5
    assert capture.show(CHARACTERS, BLACK, GAME, GAME) == [0.25] * 4


def test_the_world_and_the_channel_are_known_at_that_pace(capture):
    capture.show(LOGIN, CHANNELS, grid(27), grid(27), COMING, CHARACTERS, GAME)
    assert (capture.engine._whereabouts.server, capture.engine._whereabouts.channel) == ("Windia", 27)


@pytest.mark.parametrize("rate, before, during", [(1, 1.0, 0.125), (5, 0.2, 0.125), (8, 0.125, 0.125), (10, 0.1, 0.1)])
def test_the_player_s_own_pace_holds_before_and_after_and_a_faster_one_during(capture, rate, before, during):
    capture.own.set_rate(rate)
    capture.show(LOGIN)
    assert capture.show(LOGIN, CHANNELS, CHANNELS, CHARACTERS, CHARACTERS, GAME) == [before, before, during, during, before, before]


def test_a_program_s_own_faster_pace_stays():
    capture = Capture(rate=10)
    capture.show(LOGIN)
    assert capture.show(CHANNELS, CHANNELS, GAME, GAME) == [0.1] * 4


@pytest.mark.parametrize("rate, during, after", [(1, 0.125, 1.0), (2, 0.125, 0.5), (10, 0.1, 0.1)])
def test_a_pace_chosen_meanwhile_holds_afterwards(capture, rate, during, after):
    capture.show(LOGIN, CHANNELS, CHANNELS)
    capture.frames.set_rate(rate)
    capture.show(CHANNELS)
    assert capture.show(CHANNELS, CHARACTERS) == [during] * 2
    assert capture.show(CHARACTERS, GAME) == [after] * 2


@pytest.mark.parametrize("other", [LOGIN, CHARACTERS, BLACK, GAME], ids=["login", "characters", "black", "game"])
def test_it_ends_with_the_first_picture_that_shows_something_else(capture, other):
    capture.show(CHANNELS, CHANNELS)
    assert capture.show(other, other) == [0.125, 0.25]


def test_a_picture_of_a_size_that_is_not_known_ends_it(capture):
    capture.show(CHANNELS, CHANNELS)
    assert capture.show(CHANNELS[:-8], CHANNELS[:-8]) == [0.125, 0.25]


def test_a_window_that_is_gone_ends_it_and_is_searched_for_as_seldom_as_ever(capture):
    capture.show(CHANNELS, CHANNELS)
    assert capture.show("gone", "gone", GAME, GAME) == [0.125, SEARCH, SEARCH, 0.25]


def test_a_search_is_never_hurried():
    """Also when the engine has not said yet that the window is gone."""
    capture = Capture()
    capture.show("gone")
    capture.own.hurry(8)
    assert capture.show("gone") == [SEARCH]


def test_a_minimized_window_ends_it_and_the_channels_begin_it_again(capture):
    capture.show(CHANNELS, CHANNELS)
    assert capture.show(CaptureReason.MINIMIZED, CaptureReason.MINIMIZED, CHANNELS, CHANNELS) == [0.125, 0.25, 0.25, 0.125]


def test_a_brief_failure_does_not_end_it_and_a_long_one_does(capture):
    capture.show(CHANNELS, CaptureReason.TIMED_OUT)
    assert capture.show(CHANNELS, CaptureReason.FAILED) == [0.125] * 2
    waits = capture.show(*[CaptureReason.FAILED] * 30)
    assert waits == [0.125] * 24 + [0.25] * 6  # 3 seconds, after which LeafPeek says that no pictures arrive
    assert capture.show(CHANNELS, CHANNELS) == [0.25, 0.125]


def test_an_error_ends_it(capture):
    """Else a picture that always fails would be tried twice as often for ever."""
    capture.show(CHANNELS, CHANNELS)
    capture.show(OSError("the picture was lost"))
    assert capture.show(CHANNELS, CHANNELS) == [0.25, 0.125]


def test_after_an_error_a_brief_failure_does_not_begin_it_again(capture):
    """The channels were last seen before the error, and only a new picture of them counts."""
    capture.show(CHANNELS, CHANNELS)
    capture.show(OSError("the picture was lost"))
    assert capture.show(CaptureReason.FAILED, CaptureReason.TIMED_OUT, CHANNELS, CHANNELS) == [0.25, 0.25, 0.25, 0.125]


class Told(PushInput):
    """An input that notes what the engine asks of it."""

    def __init__(self, then=lambda: None):
        super().__init__()
        self.asked, self.then = [], then

    def hurry(self, rate):
        if rate is not None:
            self.then()
        self.asked.append(rate)


def handle(engine, *shown):
    for pixels in shown:
        engine._frames.submit(pixels)
        engine._take(engine._frames.poll)


def test_the_engine_asks_when_the_screen_begins_and_ends_and_not_at_each_picture():
    engine = leafpeek.Engine(frames=Told())
    handle(engine, GAME, LOGIN, CHANNELS, grid(27), grid(27, box=True), COMING, CHARACTERS, GAME, CHANNELS, CHANNELS, LOGIN)
    assert engine._frames.asked == [8, None, 8, None]


def test_at_2560_by_1440_it_never_asks():
    """The world is read there without more pictures, and the channel never."""
    engine = leafpeek.Engine(frames=Told())
    handle(engine, *(large(p) for p in (LOGIN, grid(27), grid(27, box=True), COMING, CHARACTERS)))
    assert engine._frames.asked == [] and engine.state.snapshot()["server"].value == "Windia"


def test_it_ends_when_leafpeek_stops():
    capture = Capture()
    capture.show(CHANNELS, CHANNELS)
    capture.engine.stop()
    assert capture.own._hurried is None


def test_a_stop_while_the_first_picture_of_the_channels_is_read_ends_it_too():
    """`stop` comes from another thread, here just before the input is told."""
    frames = Told(lambda: engine.stop())
    engine = leafpeek.Engine(frames=frames)
    handle(engine, CHANNELS)
    assert frames.asked[-1] is None


def test_pictures_handed_over_or_recorded_keep_their_pace():
    """Those of a browser too. They have nothing that could be hurried."""
    for frames in (PushInput(), leafpeek.Replay("none")):
        before = dict(vars(frames))
        frames.hurry(8)
        assert vars(frames) == before and frames.usual_rate is None


def test_the_player_s_setting_stays_in_the_file_and_on_the_displays(tmp_path, monkeypatch):
    """One changed on the page meanwhile is written, and holds afterwards."""
    monkeypatch.setenv("LEAFPEEK_DATA", str(tmp_path / "leafpeek"))
    monkeypatch.delenv("LEAFPEEK_DEVELOPMENT", raising=False)
    capture = Capture(wrap=Clips)
    try:
        host, _, _ = run.build(capture.frames, False, data.leafpeek_folder(), data.data_folder())
        capture.engine = host.engine

        def said():
            return host.view()["settings"]["pictures_per_second"], yaml.safe_load(host.settings_file("core").read_text(encoding="utf-8"))["pictures_per_second"]

        capture.show(LOGIN, CHANNELS)
        assert capture.show(CHANNELS, CHANNELS) == [0.125] * 2 and said() == (4, "auto")
        choose(host, 2)
        assert capture.show(CHANNELS, CHANNELS) == [0.125] * 2 and said() == (2, 2)
        capture.show(CHARACTERS)
        assert capture.show(CHARACTERS, GAME) == [0.5] * 2 and said() == (2, 2)
    finally:
        early.release(None)


def test_the_kept_seconds_hold_twice_as_many_pictures_and_no_more():
    """10 seconds of them, as ever. The pictures are only counted here, so all are one."""
    capture = Capture(wrap=Clips)
    capture.show(*[CHANNELS] * 200)
    assert len(capture.frames._kept) == 81
    capture.show(*[GAME] * 60)
    assert len(capture.frames._kept) == 41
