"""The engine that programs embed, on made recordings and a fake game."""

from __future__ import annotations

import threading
import time

import numpy as np
import pytest

import leafpeek
from fakes import FakeGame, fake_platform
from leafpeek.engine.inputs import FrameInput, LocalCapture, Observation
from leafpeek.frames.recording import RecordingError, RecordingWriter
from leafpeek.platform.base import CaptureReason, CaptureResult
from test_status_bar import frame_with
from test_subscriptions import wait_until


def record(path, *names):
    with RecordingWriter(path, start=0.0) as writer:
        for i, name in enumerate(names):
            writer.frame(frame_with(name, at=0.25 * i))
    return path


def events_of(path):
    engine = leafpeek.Engine(frames=leafpeek.Replay(path))
    sub = engine.subscribe(["stint_started", "value_changed"])
    engine.start()
    assert engine.wait(5)
    engine.stop()
    return [(e.kind, e.sequence, e.time, str(dict(e.data))) for e in sub.poll()]


def test_the_example_in_the_design(tmp_path):
    engine = leafpeek.Engine(frames=leafpeek.Replay(record(tmp_path / "rec", "level-40", "level-41", "level-41")))
    levels = []

    @engine.on("value_changed:level")
    def level(event):
        levels.append(event.data["new"]["level"])

    sub = engine.subscribe(["value_changed:hp"])
    engine.start()
    assert engine.wait(5)
    engine.stop()
    assert levels == [40, 41]
    assert [e.data["new"]["hp"] for e in sub.poll()] == [919, 1381]
    state = engine.state.snapshot()
    assert (state["exp"].value, state["exp"].visible) == (244913, True)


def test_two_engines_at_once_give_the_same_events_as_each_alone(tmp_path):
    paths = [record(tmp_path / "a", "level-40", "level-41", "level-41"), record(tmp_path / "b", "level-41", "level-41", "level-40")]
    alone = [events_of(p) for p in paths]
    together = [None, None]
    threads = [threading.Thread(target=lambda i=i: together.__setitem__(i, events_of(paths[i]))) for i in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert together == alone and alone[0] != alone[1]


def test_the_running_game_is_followed():
    game = FakeGame(clock=time.monotonic)
    game.grab = lambda window, timeout: CaptureResult.of(frame_with("level-41"))
    engine = leafpeek.Engine(frames=LocalCapture(fake_platform(game), rate=50))
    engine.start()
    wait_until(lambda: "level" in engine.state.snapshot())
    engine.stop()
    assert engine.state.snapshot()["level"].value == 41


def test_a_missing_permission_is_explained_at_the_start():
    with pytest.raises(PermissionError):
        leafpeek.Engine(frames=LocalCapture(fake_platform(FakeGame(permitted=False)))).start()


def test_stop_returns_soon_while_a_capture_is_waiting():
    released = threading.Event()  # set when the test ends, so that its waiting thread ends too (conftest.py joins it)

    class Waiting(FrameInput):
        def next(self, stopped):
            released.wait(30)

    engine = leafpeek.Engine(frames=Waiting())
    engine.on("value_changed", lambda e: released.wait(30))
    engine.start()
    try:
        started = time.monotonic()
        engine.stop()
        assert time.monotonic() - started < 2
        assert all(t.daemon for t in threading.enumerate() if t.name.startswith("leafpeek"))
    finally:
        released.set()


def test_an_error_gives_a_problem_event_and_the_engine_carries_on():
    frames = [frame_with("level-40"), None, None, frame_with("level-41")]

    class Faulty(FrameInput):
        def next(self, stopped):
            if not frames:
                return None
            frame = frames.pop(0)
            if frame is None:
                raise OSError("the picture was lost")
            return Observation(time.monotonic(), frame.window, frame.pixels, None)

    engine = leafpeek.Engine(frames=Faulty())
    sub = engine.subscribe(["problem", "value_changed:job"])
    engine.start()
    assert engine.wait(5)
    engine.stop()
    events = sub.poll()
    assert [e.kind for e in events] == ["value_changed", "problem"]
    assert "the picture was lost" in events[1].data["text"]
    assert engine.state.snapshot()["hp"].value == 1381


def test_a_recording_gives_its_failures_too(tmp_path):
    with RecordingWriter(tmp_path / "rec", start=0.0) as writer:
        writer.frame(frame_with("level-41", at=0.0))
        writer.capture_failure(CaptureReason.MINIMIZED, at=0.25)
        writer.frame(frame_with("level-41", at=0.5))
        writer.window_lost(frame_with("level-41").window, at=1.0)
    engine = leafpeek.Engine(frames=leafpeek.Replay(tmp_path / "rec"))
    sub = engine.subscribe(["capture_paused", "capture_resumed", "stint_ended"])
    engine.start()
    engine.wait(5)
    engine.stop()
    assert [e.kind for e in sub.poll()] == ["capture_paused", "capture_resumed", "stint_ended"]


def test_pictures_that_keep_failing_are_explained_once():
    window = frame_with("level-41").window
    engine = leafpeek.Engine(frames=leafpeek.Replay("unused"))
    sub = engine.subscribe(["problem"])
    for i in range(40):
        engine.process(Observation(0.25 * i, window, None, CaptureReason.TIMED_OUT))
    problem, = sub.poll()
    assert problem.time == 3.0 and "another program" in problem.data["text"]
    engine.process(Observation(11.0, window, frame_with("level-41").pixels, None))
    for i in range(20):
        engine.process(Observation(12 + 0.25 * i, window, None, CaptureReason.MINIMIZED))
    assert sub.poll() == []  # a minimised game is no problem


def test_helpers_run_in_the_engine(tmp_path):
    engine = leafpeek.Engine(frames=leafpeek.Replay(record(tmp_path / "rec", "level-40", "level-41", "level-41")), helpers=["level_ups", "exp_progress"])
    sub = engine.subscribe(["level_up", "exp_progress", "value_changed:level"])
    engine.start()
    assert engine.wait(5)
    engine.stop()
    events = sub.poll()
    assert [e.kind for e in events] == ["value_changed", "value_changed", "level_up", "exp_progress"]
    assert (events[2].data["old"], events[2].data["new"]) == (40, 41)


def test_a_function_can_stop_the_engine(tmp_path):
    engine, after = leafpeek.Engine(frames=leafpeek.Replay(record(tmp_path / "rec", "level-41"))), []

    @engine.on("stint_started")
    def stop(event):
        engine.stop()
        after.append(event.kind)

    engine.start()
    wait_until(lambda: after == ["stint_started"])


def test_stopping_while_a_picture_is_taken_changes_nothing():
    class Closing(FrameInput):
        def __init__(self):
            self.closed, self.waiting, self.first = threading.Event(), threading.Event(), True

        def next(self, stopped):
            frame = frame_with("level-41")
            if self.first:
                self.first = False
                return Observation(0.0, frame.window, frame.pixels, None)
            self.waiting.set()
            self.closed.wait(5)  # closing the Mac capture ends a waiting grab with a failure
            return Observation(0.25, frame.window, None, CaptureReason.TIMED_OUT)

        def close(self):
            self.closed.set()

    source = Closing()
    engine = leafpeek.Engine(frames=source)
    sub = engine.subscribe(["capture_paused"])
    engine.start()
    assert source.waiting.wait(2)
    engine.stop()
    assert sub.poll() == [] and engine.state.snapshot()["hp"].visible


def test_a_recording_that_does_not_exist_is_refused_at_the_start(tmp_path):
    with pytest.raises(RecordingError):
        leafpeek.Engine(frames=leafpeek.Replay(tmp_path / "mistyped")).start()


def test_an_engine_runs_once(tmp_path):
    engine = leafpeek.Engine(frames=leafpeek.Replay(record(tmp_path / "rec", "level-41")))
    engine.start()
    engine.stop()
    with pytest.raises(RuntimeError, match="make a new one"):
        engine.start()


def test_an_engine_told_its_pictures_come_from_a_browser_reads_them_as_such():
    frame = frame_with("level-41")
    for browser in (True, False):
        engine = leafpeek.Engine(frames=leafpeek.Replay("unused"), browser=browser)
        engine.process(Observation(0.0, frame.window, frame.pixels, None))
        assert engine.state.areas() and all(area.browser is browser for area in engine.state.areas().values())


def test_host_process_passes_browser_to_its_host_and_engine(tmp_path):
    import argparse
    from leafpeek.host import process
    from leafpeek.host.host import Host
    parser = argparse.ArgumentParser()
    process._arguments(parser)
    assert parser.parse_args([str(tmp_path), "--browser"]).browser is True
    assert parser.parse_args([str(tmp_path)]).browser is False
    assert Host(leafpeek.Replay("unused"), tmp_path, browser=True).engine._browser is True


# Items another program learned, used for a browser's pictures (`Engine(learned=FOLDER)`)

def _unknown_item_from_a_browser(at=0.0):
    """An inventory with one item LeafPeek does not know, as a browser sends it; and the item's picture."""
    from test_inventory import through_browser
    from test_learning import inventory_with, made
    return Observation(at, frame_with("level-41").window, through_browser(inventory_with(made(1))), None), made(1)


def _named_in(engine, seen):
    engine.process(seen)
    return [slot.name for slot in engine.state.snapshot()["inventory"].value.slots if not slot.empty]


def _learn_item(folder, picture, name):
    from leafpeek.builtin import slots
    from leafpeek.tables.seen import SeenItems
    known = SeenItems(folder)
    known.picture(slots.fingerprint(picture), picture, name)
    known.save()


def test_an_item_another_program_learns_meanwhile_is_named_in_the_next_picture(tmp_path):
    seen, picture = _unknown_item_from_a_browser()
    engine = leafpeek.Engine(frames=leafpeek.PushInput(), browser=True, learned=tmp_path / "items", keep_last_picture=True)
    assert _named_in(engine, seen) == [None]
    _learn_item(tmp_path / "items", picture, "Odd Leaf")
    later = Observation(0.25, seen.window, seen.pixels, None)
    assert _named_in(engine, later) == ["Odd Leaf"]
    kept = engine._kept  # what a report shows: the name is told apart from what the reader read
    assert {s.name for s in kept.readings["inventory"].value.slots} == {None}
    assert "Odd Leaf" in {s.name for s in kept.completed["inventory"].value.slots}


@pytest.mark.parametrize("told", [{"browser": True}, {"learned": "items"}], ids=["no folder named", "not a browser's pictures"])
def test_learned_items_are_used_only_for_a_browser_s_pictures_and_only_when_their_folder_is_named(tmp_path, monkeypatch, told):
    from test_inventory import TITLE
    monkeypatch.chdir(tmp_path)
    seen, picture = _unknown_item_from_a_browser()
    _learn_item(tmp_path / "items", picture, "Odd Leaf")
    if "browser" not in told:  # its title exactly, so that the inventory is found by the rules for exact pictures
        seen.pixels[50:50 + TITLE.shape[0], 100:100 + TITLE.shape[1]] = TITLE
    assert "Odd Leaf" not in _named_in(leafpeek.Engine(frames=leafpeek.PushInput(), **told), seen)


def test_learned_items_that_cannot_be_used_do_not_stop_the_reading(tmp_path, monkeypatch, caplog):
    from leafpeek.tables.seen import LearnedPictures
    seen, picture = _unknown_item_from_a_browser()
    _learn_item(tmp_path, picture, "Odd Leaf")
    monkeypatch.setattr(LearnedPictures, "refresh", lambda self: 1 / 0)
    engine = leafpeek.Engine(frames=leafpeek.PushInput(), browser=True, learned=tmp_path)
    assert _named_in(engine, seen) == [None] and _named_in(engine, Observation(0.25, seen.window, seen.pixels, None)) == [None]
    assert len([r for r in caplog.records if "learned items" in r.getMessage()]) == 1


def _keeping_engine(clock=None, **more):
    frames = leafpeek.PushInput() if clock is None else leafpeek.PushInput(clock=lambda: clock[0])
    return leafpeek.Engine(frames=frames, keep_last_picture=True, **more)


def _seen(at=0.0, name="level-41"):
    frame = frame_with(name, at=at)
    return Observation(at, frame.window, frame.pixels, None)


def test_the_kept_picture_holds_what_was_read_from_it():
    from leafpeek.engine.analysis import analyse
    from leafpeek.engine.loop import BUILT_IN_EXTENSIONS
    clock = [0.5]
    engine = _keeping_engine(clock)
    seen = _seen()
    engine.process(seen)
    kept = engine._kept_picture()
    assert kept.pixels is seen.pixels and kept.time == 0.0 and kept.window == seen.window
    assert dict(kept.readings) == analyse(seen.pixels, BUILT_IN_EXTENSIONS, None, False, engine.font_set())
    assert kept.readings["level"].value == 41
    assert kept.areas["level_badge"] == engine.state.areas()["level_badge"]
    assert kept.font_set == engine.font_set() and kept.values is engine.state.snapshot()
    assert engine._newest_picture_age() == 0.5


def test_a_moment_without_a_picture_keeps_it_until_the_window_goes_or_two_seconds_pass():
    clock = [0.0]
    engine = _keeping_engine(clock)
    engine.process(_seen(0.0))
    kept = engine._kept_picture()
    clock[0] = 1.0
    engine.process(Observation(1.0, None, None, CaptureReason.TIMED_OUT))
    assert engine._kept_picture() is kept
    engine.process(Observation(1.2, None, None, CaptureReason.MINIMIZED))
    assert engine._kept_picture() is None and engine._newest_picture_age() is None
    clock[0] = 3.0
    engine.process(_seen(3.0))
    assert engine._kept_picture() is not None
    engine.process(Observation(5.5, None, None, CaptureReason.TIMED_OUT))
    assert engine._kept is None and engine._newest_picture_age() == 0.0  # the clock of the test stayed at 3


def test_nothing_is_kept_before_the_first_picture_or_by_default():
    assert _keeping_engine()._kept_picture() is None
    engine = leafpeek.Engine(frames=leafpeek.PushInput())
    engine.process(_seen())
    assert engine._kept_picture() is None and engine._newest_picture_age() is None
    assert [n for n in dir(engine.state) if not n.startswith("_")] == ["areas", "picture", "picture_time", "reading", "snapshot"]  # the last picture's
    # time and `reading`: for displays, the web app among them


def test_a_stalled_engine_never_hands_out_an_old_picture():
    """The age is counted on the frame input's clock from when the picture was taken, for dropping it and for saying how old."""
    clock = [10.0]
    engine = _keeping_engine(clock)
    engine.process(_seen(10.0))
    clock[0] = 12.0
    assert engine._kept_picture() is not None  # exactly 2 seconds old is still fresh
    clock[0] = 12.5
    assert engine._kept_picture() is None and engine._kept is None
    clock[0] = 10.0
    assert engine._kept_picture() is None and engine._newest_picture_age() == 0.0


def test_stopping_the_engine_drops_the_kept_picture():
    engine = _keeping_engine()
    engine.process(_seen())
    engine.stop()
    assert engine._kept_picture() is None and engine._newest_picture_age() is None


def test_an_analysis_that_ends_after_stop_keeps_nothing():
    """Stop may come while a picture is being read: what that reading ends with is not kept."""
    engine = _keeping_engine()
    engine.stop()
    engine.process(_seen())
    assert engine._kept_picture() is None and engine._kept is None and engine._newest_picture_age() is None


def test_each_input_tells_the_time_on_its_own_clock(tmp_path):
    from leafpeek.engine.inputs import LocalCapture
    from leafpeek.frames.clips import Clips
    assert leafpeek.PushInput(clock=lambda: 7.0).now() == 7.0
    assert LocalCapture(clock=lambda: 8.0).now() == 8.0 and Clips(LocalCapture(clock=lambda: 9.0)).now() == 9.0
    replay = leafpeek.Replay(record(tmp_path / "rec", "level-40", "level-41"))
    replay.open()
    replay.next(threading.Event())
    replay.next(threading.Event())
    assert replay.now() == 0.25


def _shade(shade):
    return np.full((20, 30, 3), shade, np.uint8)


def test_pictures_handed_over_wait_four_deep_by_default_and_the_oldest_goes():
    frames = leafpeek.PushInput()
    for shade in range(1, 7):
        frames.submit(_shade(shade))
    stopped = threading.Event()
    assert [int(frames.next(stopped).pixels[0, 0, 0]) for _ in range(4)] == [3, 4, 5, 6]


def test_with_one_waiting_a_newer_picture_replaces_the_one_that_waits():
    """The picture rate item, D5: an engine slower than the pictures reads the newest, never one that waited."""
    frames = leafpeek.PushInput(most_waiting=1)
    stopped = threading.Event()
    frames.submit(_shade(1))
    assert int(frames.next(stopped).pixels[0, 0, 0]) == 1
    for shade in (2, 3, 4):  # arrive while the engine reads picture 1
        frames.submit(_shade(shade))
    assert int(frames.next(stopped).pixels[0, 0, 0]) == 4
    assert frames._waiting.empty()


def test_a_picture_marked_as_sent_again_confirms_nothing():
    """The repeated-picture item: the browser share sends its last picture again while the game stands still, marked as such.
    It is no second reading; the same pixels unmarked are one, since two real pictures of a game standing still can be alike."""
    engine = leafpeek.Engine(extensions=[leafpeek.builtin.status_bar.EXTENSION])
    first, rise = frame_with("level-40"), frame_with("level-41")  # a level that rises is held until a second reading agrees
    engine.process(Observation(0.0, first.window, first.pixels, None))
    engine.process(Observation(0.25, rise.window, rise.pixels, None))
    for i in range(5):
        engine.process(Observation(1.25 + i, rise.window, rise.pixels, None, again=True))
    assert engine.state.snapshot()["level"].value == 40
    assert engine.state.snapshot()["hp"].read_at == 5.25  # a value that is not held is still current
    engine.process(Observation(7.0, rise.window, rise.pixels, None))
    assert engine.state.snapshot()["level"].value == 41


def test_a_picture_sent_again_is_new_when_the_engine_never_read_the_one_it_repeats():
    """Review round 1, finding 1: `again` reaches the engine only when it took the picture repeated before."""
    from leafpeek.engine.inputs import PushInput
    one, two = (np.full((20, 30, 3), shade, np.uint8) for shade in (1, 2))
    stopped = threading.Event()
    frames = PushInput(most_waiting=1)
    frames.submit(one)
    frames.submit(two)
    frames.submit(two, again=True)  # replaces the unread picture 2
    seen = frames.next(stopped)
    assert int(seen.pixels[0, 0, 0]) == 2 and not seen.again
    frames.submit(two, again=True)  # the engine read picture 2 now
    assert frames.next(stopped).again
    frames.submit(two, again=True)
    assert frames.next(stopped).again  # a repeat of a repeat of what it read
    frames.submit(one)
    frames.submit(one, again=True)
    frames.submit(two, again=True)  # mark from the sender, but what it repeats was never read
    assert not frames.next(stopped).again


def test_a_picture_sent_again_that_overtakes_its_first_copy_is_new():
    """Review round 1, finding 1: the first copy is unpacked more slowly and dropped, as `number < _taken`."""
    from leafpeek.engine.inputs import PushInput
    frames = PushInput()
    frames.submit(np.full((20, 30, 3), 1, np.uint8))
    stopped = threading.Event()
    frames.next(stopped)
    with frames._lock:  # picture 2 has its number; its repeat arrives and is queued before picture 2 is unpacked
        frames._arrived += 1
        frames._shown = frames._arrived
    frames.submit(np.full((20, 30, 3), 2, np.uint8), again=True)
    assert not frames.next(stopped).again


# The status bar drawn at a scale LeafPeek does not read (work item
# 2026-12-18-tell-a-covered-status-bar-from-an-unsupported-display-setting).

def _pictures(engine, pixels, times, start=0.0):
    """Gives the engine the same picture `times` times, a quarter second apart; the events, and the readings `GameState` saw."""
    from conftest import make_window
    window, events, seen = make_window(pixels.shape[1], pixels.shape[0]), [], []
    observe = engine._game.observe
    engine._game.observe = lambda time, window, readings, **more: seen.append(dict(readings)) or observe(time, window, readings, **more)
    for n in range(times):
        events += engine.process(Observation(start + n / 4, window, pixels, None))
    engine._game.observe = observe
    return events, seen


def _reasons(seen):
    return [seen_once["level"].reason for seen_once in seen]


def test_a_covered_or_absent_status_bar_is_never_called_unsupported():
    from test_status_bar import _painted_over
    for pixels in (np.zeros((768, 1366, 3), np.uint8), _painted_over(frame_with("level-41").pixels)):
        events, seen = _pictures(leafpeek.Engine(frames=leafpeek.PushInput()), pixels, 25)
        assert set(_reasons(seen)) == {"display_mode_unknown"} and not [e for e in events if e.kind.startswith("problem")]


def test_a_status_bar_at_another_scale_is_called_unsupported_from_the_20th_picture_and_its_end_is_said():
    from test_status_bar import _default_window
    engine, pixels = leafpeek.Engine(frames=leafpeek.PushInput()), _default_window()
    events, seen = _pictures(engine, pixels, 19)
    assert _reasons(seen) == ["display_mode_unknown"] * 19 and not [e for e in events if e.kind.startswith("problem")]
    _, between = _pictures(engine, np.zeros_like(pixels), 1, 5.0)  # nothing found: neither adds nor clears
    assert _reasons(between) == ["display_mode_unknown"]
    events, seen = _pictures(engine, pixels, 3, 6.0)
    assert _reasons(seen) == ["unsupported_display_mode"] * 3
    told = [e.data["text"] for e in events if e.kind == "problem"]
    assert told == ["LeafPeek cannot read the game at this UI Size. Try setting UI Size to Ideal in the game's options."]
    assert {r.reason for seen_once in seen for r in seen_once.values()} & {"another_scale"} == set()
    small = frame_with("level-41", 1920, 1080)  # the bar at its normal size, in a picture of the same size
    events, seen = _pictures(engine, small.pixels, 1, 8.0)
    assert [(e.kind, e.data["text"]) for e in events if e.kind.startswith("problem")] == [("problem_ended", told[0])]
    assert seen[0]["level"].value == 41


def test_the_window_gone_ends_the_notice():
    from test_status_bar import _default_window
    engine = leafpeek.Engine(frames=leafpeek.PushInput())
    _pictures(engine, _default_window(), 20)
    events = engine.process(Observation(10.0, None, None, CaptureReason.WINDOW_GONE))
    assert [e.kind for e in events if e.kind.startswith("problem")] == ["problem_ended"]


def test_the_host_s_notice_shows_the_problem_until_its_end(tmp_path):
    from test_status_bar import _default_window
    host = leafpeek.Host(leafpeek.PushInput(), tmp_path)
    _pictures(host.engine, _default_window(), 20)
    for event in host._events.poll():
        host._noticed(event)
    assert host.view()["notices"] == [{"text": "LeafPeek cannot read the game at this UI Size. Try setting UI Size to Ideal in the "
                                                "game's options.", "tone": "warning"}]
    _pictures(host.engine, frame_with("level-41", 1920, 1080).pixels, 1, 6.0)
    for event in host._events.poll():
        host._noticed(event)
    assert host.view()["notices"] == []


def test_a_newer_problem_is_not_ended_by_the_end_of_another(tmp_path):
    from leafpeek.engine.state import Event
    from types import MappingProxyType
    host = leafpeek.Host(leafpeek.PushInput(), tmp_path)
    host._noticed(Event("problem", 1, 0.0, 1, MappingProxyType({"text": "newer"})))
    host._noticed(Event("problem_ended", 1, 0.0, 2, MappingProxyType({"text": "older"})))
    assert host._notice == "newer"


@pytest.mark.parametrize("reason", list(CaptureReason))
def test_the_notice_stands_after_a_moment_without_a_picture(tmp_path, reason):
    """Whatever the reason a picture was missing, the notice stands again once the pictures show the same setting: at once when the
    count was kept (the host clears its notice at `capture_resumed`, so the problem is given again after it), after 20 pictures
    when the window went."""
    from test_status_bar import _default_window
    host, pixels = leafpeek.Host(leafpeek.PushInput(), tmp_path), _default_window()
    text = "LeafPeek cannot read the game at this UI Size. Try setting UI Size to Ideal in the game's options."
    events, _ = _pictures(host.engine, pixels, 20)
    window = frame_with("level-41", 1920, 1080).window
    events += host.engine.process(Observation(5.0, None if reason is CaptureReason.WINDOW_GONE else window, None, reason))
    more, seen = _pictures(host.engine, pixels, 21, 6.0)
    for event in events + more:
        host._noticed(event)
    assert host._notice == text and seen[-1]["level"].reason == "unsupported_display_mode"
    kept = [e.kind for e in more if e.kind in ("capture_resumed", "problem")]
    assert kept in (["capture_resumed", "problem"], ["problem"], [])  # given again only after the notice was cleared, or anew


def test_the_game_s_sizes_are_the_platform_layer_s():
    """Work item 2026-12-18-tell-a-covered-status-bar-from-an-unsupported-display-setting: the status bar keeps its own copy of the
    list, since a reader does not import the platform layer; the Mac's module imports on every system."""
    from leafpeek.builtin import status_bar
    from leafpeek.platform.mac.windows import GAME_SIZES
    assert status_bar.GAME_SIZES == GAME_SIZES


def test_a_notice_whose_picture_failed_is_given_at_the_next_picture(monkeypatch):
    """The reviewer's finding 1: when a step after the count raises on the 20th picture, nothing of it is passed on; the notice
    is then given at the next picture, and its end likewise."""
    from test_status_bar import _default_window
    engine, pixels = leafpeek.Engine(frames=leafpeek.PushInput()), _default_window()
    _pictures(engine, pixels, 19)
    name = engine._name
    monkeypatch.setattr(engine, "_name", lambda *given: 1 / 0)
    with pytest.raises(ZeroDivisionError):
        engine.process(Observation(5.0, frame_with("level-41", 1920, 1080).window, pixels, None))
    monkeypatch.setattr(engine, "_name", name)
    events, _ = _pictures(engine, pixels, 1, 6.0)
    assert [e.kind for e in events if e.kind.startswith("problem")] == ["problem"]
    monkeypatch.setattr(engine, "_name", lambda *given: 1 / 0)
    with pytest.raises(ZeroDivisionError):
        engine.process(Observation(7.0, frame_with("level-41", 1920, 1080).window, frame_with("level-41", 1920, 1080).pixels, None))
    monkeypatch.setattr(engine, "_name", name)
    events, _ = _pictures(engine, np.zeros_like(pixels), 1, 8.0)
    assert [e.kind for e in events if e.kind.startswith("problem")] == ["problem_ended"]
