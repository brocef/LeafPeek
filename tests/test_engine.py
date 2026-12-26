"""The engine that programs embed, on made recordings and a fake game."""

from __future__ import annotations

import threading
import time

import numpy as np
import pytest

import waiting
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
    assert engine.wait(10)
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
    assert engine.wait(10)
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
            waiting.held(released, 30, "released was set")

    engine = leafpeek.Engine(frames=Waiting())
    engine.on("value_changed", lambda e: released.wait(30))
    engine.start()
    try:
        started = time.monotonic()
        engine.stop()
        # It did not wait for the capture or the function, held for 30 seconds. `Engine.stop` has limits of its own, 0.8 s each and
        # 3.2 s in all at most; 8 s leaves a busy computer room, and still fails when one of them grows to many seconds.
        assert time.monotonic() - started < 8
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
    assert engine.wait(10)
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
    assert engine.wait(10), "the engine did not reach the recording's end"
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
    assert engine.wait(10)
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
            waiting.held(self.closed, 30, "self.closed was set")  # closing the Mac capture ends a waiting grab with a failure
            return Observation(0.25, frame.window, None, CaptureReason.TIMED_OUT)

        def close(self):
            self.closed.set()

    source = Closing()
    engine = leafpeek.Engine(frames=source)
    sub = engine.subscribe(["capture_paused"])
    engine.start()
    assert source.waiting.wait(10)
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
    from chrome_like import through_browser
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
    assert [n for n in dir(engine.state) if not n.startswith("_")] == ["areas", "new_picture_time", "picture", "picture_time", "reading", "snapshot", "unread"]  # the last picture's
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
    assert (engine.state.picture_time, engine.state.new_picture_time) == (5.25, 0.25)  # a reader can tell that nothing new was seen
    engine.process(Observation(7.0, rise.window, rise.pixels, None))
    assert engine.state.snapshot()["level"].value == 41
    assert engine.state.new_picture_time == 7.0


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


def test_a_picture_that_was_refused_is_not_the_one_a_repeat_means():
    """Nothing was seen of it, so the picture sent again is the last one that was taken, and the engine read that."""
    frames, stopped = leafpeek.PushInput(), threading.Event()
    frames.submit(_shade(1))
    assert not frames.next(stopped).again
    for wrong in (b"GIF89a", b"\x89PNG\r\n\x1a\n" + bytes(40), np.zeros((20, 30), np.uint8)):
        with pytest.raises(ValueError):
            frames.submit(wrong)
        frames.submit(_shade(1), again=True)
        assert frames.next(stopped).again


class Unpacking:
    """Pictures that other threads hand over, each named by one letter, whose unpacking ends when the test says so."""

    def __init__(self, monkeypatch):
        from leafpeek.engine import inputs
        self.frames, self.stopped, self.going = leafpeek.PushInput(), threading.Event(), {}
        monkeypatch.setattr(inputs, "decode_png", self._decode)

    def _decode(self, name):
        begun, end, _, result = self.going[name]
        begun.set()
        waiting.held(end, 10, "the test did not say how the unpacking ends")
        return result[0]

    def begin(self, name):
        def submit():
            try:
                self.frames.submit(name)
            except ValueError:
                result.append("refused")
        result = []
        self.going[name] = begun, _, thread, _ = threading.Event(), threading.Event(), threading.Thread(target=submit), result
        thread.start()
        waiting.held(begun, 10, "the picture did not come to be unpacked")

    def end(self, name, pixels):
        """`pixels` None: it cannot be read."""
        _, end, thread, result = self.going[name]
        result.append(pixels)
        end.set()
        waiting.held(thread, 10, "the picture was not handed over")
        assert result[1:] == (["refused"] if pixels is None else [])

    def shown(self, shade, again=False):
        """Hands one over that is unpacked at once, and what the engine reads then: whether it is a repeat."""
        self.frames.submit(_shade(shade), again=again)
        seen = self.frames.next(self.stopped)
        assert int(seen.pixels[0, 0, 0]) == shade
        return seen.again


@pytest.mark.parametrize("pixels", [None, _shade(2)], ids=["refused", "taken late"])
def test_a_repeat_that_overtakes_its_first_copy_is_new_however_that_one_ends(pixels, monkeypatch):
    unpacking = Unpacking(monkeypatch)
    assert not unpacking.shown(1)
    unpacking.begin(b"a")
    assert not unpacking.shown(2, again=True)
    unpacking.end(b"a", pixels)
    assert unpacking.frames._waiting.empty()
    assert unpacking.shown(2, again=True) and not unpacking.shown(3)


def test_a_repeat_means_the_newest_picture_though_an_older_one_is_still_being_unpacked(monkeypatch):
    unpacking = Unpacking(monkeypatch)
    unpacking.begin(b"a")
    assert not unpacking.shown(2)
    assert unpacking.shown(2, again=True)
    unpacking.end(b"a", _shade(1))
    assert unpacking.shown(2, again=True)


@pytest.mark.parametrize("order", [(b"a", b"b"), (b"b", b"a")])
def test_after_several_that_were_refused_at_once_a_repeat_means_the_last_one_taken(order, monkeypatch):
    unpacking = Unpacking(monkeypatch)
    assert not unpacking.shown(1)
    for name in (b"a", b"b"):
        unpacking.begin(name)
    for name in order:
        unpacking.end(name, None)
    assert unpacking.shown(1, again=True)


def test_submit_returns_the_pixels_it_took_so_that_they_can_be_handed_over_again():
    """Server part 1, section 4: `leafpeek host-process` repeats a picture (`R`) without unpacking it a second time."""
    import cv2
    frames, stopped = leafpeek.PushInput(), threading.Event()
    png = cv2.imencode(".png", _shade(7))[1].tobytes()
    taken = frames.submit(png)
    seen = frames.next(stopped)
    assert np.array_equal(taken, seen.pixels) and not seen.again and not taken.flags.writeable
    frames.submit(taken, again=True)
    repeated = frames.next(stopped)
    assert repeated.again and np.array_equal(repeated.pixels, taken)
    own = _shade(8)
    copy = frames.submit(own)
    own[:] = 0  # the sender's array stays the sender's
    assert int(copy[0, 0, 0]) == 8
    with pytest.raises(ValueError):
        frames.submit(b"GIF89a")


def test_submit_returns_the_pixels_also_when_a_newer_picture_overtook_it():
    frames = leafpeek.PushInput()
    with frames._lock:  # a newer one was unpacked first
        frames._taken = 5
    assert int(frames.submit(_shade(3))[0, 0, 0]) == 3
    assert frames._waiting.empty()


# One picture at a time, for a program that drives the engine itself (leafpeek/host/driven.py).

def test_a_waiting_picture_is_polled_without_waiting(monkeypatch):
    """`poll` gives what `next` would: the picture, nothing, or that the pictures stopped, 3 seconds after the last one."""
    clock = [10.0]
    frames = leafpeek.PushInput(clock=lambda: clock[0], most_waiting=1)
    monkeypatch.setattr(threading.Condition, "wait", lambda self, timeout=None: pytest.fail("it waited"))
    assert frames.poll() is None
    picture = np.zeros((30, 40, 3), np.uint8)
    frames.submit(picture)
    frames.submit(picture + 1)  # with one place, the newer picture replaces the one that waits
    clock[0] = 11.0
    seen = frames.poll()
    assert (seen.time, seen.again, seen.pixels.max()) == (10.0, False, 1) and seen.window.drawing.width == 40
    frames.submit(picture + 1, again=True)
    assert frames.poll().again
    clock[0] = 13.9
    assert frames.poll() is None
    clock[0] = 14.0
    lost = frames.poll()
    assert (lost.time, lost.pixels, lost.reason) == (14.0, None, CaptureReason.STREAM_LOST)
    assert frames.poll() is None  # told once, and again only 3 seconds later


def test_the_engine_takes_one_picture_and_says_a_repeated_error_once(monkeypatch, caplog):
    frames = leafpeek.PushInput()
    engine = leafpeek.Engine(frames=frames)
    problems = engine.subscribe(["problem"])
    handled = []

    def process(seen):
        handled.append(seen.time)
        if len(handled) < 3:
            raise ValueError("a bad picture")

    monkeypatch.setattr(engine, "process", process)
    took = [engine._take(frames.poll)]
    for _ in range(3):
        frames.submit(np.zeros((30, 40, 3), np.uint8))
        took.append(engine._take(frames.poll))
    assert took == [None, False, False, True] and len(handled) == 3
    (problem,) = problems.poll()
    assert (problem.data["text"], problem.time) == ("ValueError: a bad picture", handled[0])
    assert [r.getMessage() for r in caplog.records] == ["the engine could not handle a picture"]


def test_the_engine_pauses_after_an_error(monkeypatch):
    """An input that fails at once each time (a window that cannot be captured, say) would otherwise keep a processor busy."""
    order = []

    class Noted(threading.Event):
        def wait(self, timeout=None):
            order.append(timeout)
            return super().wait(0)  # noted, and not waited for

    class Failing(FrameInput):
        def next(self, stopped):
            order.append("next")
            if order.count("next") == 3:
                return None
            raise OSError("no picture")

    engine = leafpeek.Engine(frames=Failing())
    monkeypatch.setattr(engine, "_stopped", Noted())
    engine.start()
    assert engine.wait(10)
    engine.stop()
    assert order == ["next", 0.1, "next", 0.1, "next"]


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


UI_SIZE = "LeafPeek cannot read the game at this UI Size. Try setting UI Size to Ideal in the game's options."


class Telling:
    """A host that is given pictures a quarter second apart, and what the player is told after each."""

    def __init__(self, folder):
        self.host, self.time = leafpeek.Host(leafpeek.PushInput(), folder, checking=True), 0.0  # `checking`: no plugin runs

    def show(self, pixels, times=1, reason=None, parts=None):
        """What is said after the last of them: the sentences about the status bar, and the notices."""
        from conftest import make_window
        size = (1920, 1080) if pixels is None else (pixels.shape[1], pixels.shape[0])
        for _ in range(times):
            self.time += 0.25
            self.host.engine.process(Observation(self.time, make_window(*size), pixels, reason, parts=parts))
            self.host._step(self.time)
        view = self.host.view()
        return [f"{one['text']} {one['do']}" for entry in view["now"] if entry["panel"] == "status_bar" for one in entry["unread"]], view["notices"]


@pytest.fixture
def telling(tmp_path):
    return Telling(tmp_path)


def test_the_player_is_told_of_the_ui_size_by_one_sentence_after_5_seconds(telling):
    from test_status_bar import _default_window
    from leafpeek.builtin import status_bar
    problems = telling.host.engine.subscribe(("problem", "problem_ended"))
    pixels = _default_window()
    assert telling.show(pixels, 20) == ([], [])
    assert telling.show(pixels, 1) == ([UI_SIZE], [])  # and no notice beside it
    assert telling.show(pixels, 8) == ([UI_SIZE], [])
    assert telling.show(frame_with("level-41", 1920, 1080).pixels) == ([], [])
    assert [(e.kind, dict(e.data)) for e in problems.poll()] == [(kind, {"text": UI_SIZE, "panel": "status_bar"}) for kind in ("problem", "problem_ended")]
    assert status_bar.NOTICE == UI_SIZE  # a plugin is told in the player's words


def test_the_player_is_told_of_the_ui_size_from_a_browser_s_picture_of_the_window_with_its_title_bar(telling):
    from chrome_like import chrome_like
    from test_status_bar import _default_window, _painted_over, _with_title_bar
    pixels = chrome_like(_with_title_bar(_default_window(), 28))
    assert telling.show(pixels, 20) == ([], [])
    assert telling.show(pixels, 1) == ([UI_SIZE], [])
    assert telling.show(_with_title_bar(_painted_over(_default_window()), 28)) == ([], [])


def _without_a_bar(name):
    from cash_shop_screen import cash_shop_screen
    from test_before_play import book, large
    from test_status_bar import _default_window, _painted_over
    return {"map change": lambda: np.zeros((1080, 1920, 3), np.uint8), "covered bar": lambda: _painted_over(_default_window()),
            "screens before play": book, "screens before play, large": lambda: large(book()), "Cash Shop": cash_shop_screen}[name]()


@pytest.mark.parametrize("screen", ["map change", "covered bar", "screens before play", "screens before play, large", "Cash Shop"])
def test_the_player_is_not_told_of_the_ui_size_where_no_bar_is_drawn(telling, screen):
    """Neither from there, nor any longer once such a picture came: what was said before goes with the first."""
    from test_status_bar import _default_window
    pixels = _without_a_bar(screen)
    assert telling.show(pixels, 40) == ([], [])
    assert telling.show(_default_window(), 25) == ([UI_SIZE], [])
    assert telling.show(pixels) == ([], [])
    assert telling.show(pixels, 40) == ([], [])
    assert telling.show(_default_window(), 20) == ([], [])  # the five seconds begin anew


@pytest.mark.parametrize("reason", list(CaptureReason))
def test_the_player_is_not_told_of_the_ui_size_without_a_picture(telling, reason):
    from test_status_bar import _default_window
    assert telling.show(_default_window(), 25) == ([UI_SIZE], [])
    assert telling.show(None, 1, reason) == ([], [])
    assert telling.show(_default_window(), 25) == ([UI_SIZE], [])


def test_leafpeek_events_prints_the_problem_and_its_end(tmp_path):
    import io
    from conftest import make_window
    from test_status_bar import _default_window
    from leafpeek.frames.recording import RecordingWriter
    from leafpeek.platform.base import Frame
    from leafpeek.tools import events
    writer = RecordingWriter(tmp_path / "rec", start=0.0)
    for n, pixels in enumerate([_default_window()] * 20 + [frame_with("level-41", 1920, 1080).pixels]):
        writer.frame(Frame(pixels=pixels, time=n / 4, window=make_window(1920, 1080)))
    writer.close()
    out = io.StringIO()
    assert events.events_of_recording(tmp_path / "rec", out) == 0
    said = [line.split(" s  ", 1)[1] for line in out.getvalue().splitlines() if " s  " in line]
    assert [line for line in said if UI_SIZE in line] == [f"problem: {UI_SIZE}", f"no longer: {UI_SIZE}"]


def test_a_problem_that_names_no_panel_is_still_a_notice(telling):
    telling.host.engine._subscriptions.publish(telling.host.engine._game.report(0.0, "something else"))
    telling.host._step(0.0)
    assert [one["text"] for one in telling.host.view()["notices"]] == ["something else"]
    from test_status_bar import _default_window
    assert [one["text"] for one in telling.show(_default_window(), 25)[1]] == ["something else"]
    assert [one["text"] for one in telling.show(frame_with("level-41", 1920, 1080).pixels)[1]] == ["something else"]


def test_a_picture_sent_in_parts_that_does_not_look_for_the_bar_ends_no_count():
    """The join with pictures sent in parts: `not_looked_for` says nothing of the size."""
    from leafpeek.builtin import status_bar
    from leafpeek.extend import Reading
    count, pixels = status_bar.DisplayModeCount(), np.zeros((1080, 1920, 3), np.uint8)
    for n in range(status_bar.PICTURES):
        for reason in ("not_looked_for", "not_in_its_place", "display_mode_unknown"):
            assert count.seen({"level": Reading.none(reason)}, pixels).readings["level"].reason == reason
        seen = count.seen({"level": Reading.none(status_bar.ANOTHER_SCALE)}, pixels)
    assert seen.began == status_bar.NOTICE and seen.readings["level"].reason == "unsupported_display_mode"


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
