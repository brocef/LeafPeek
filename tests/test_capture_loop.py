"""The capture loop shared by `record` and `collect`."""

from __future__ import annotations

from fakes import FakeClock, FakeGame, fake_platform
from leafpeek.frames import recording
from leafpeek.tools.capture_loop import CaptureLoop


def run(tmp_path, script, passes, present=True):
    clock = FakeClock()
    game = FakeGame(script, present=present, clock=clock)
    with recording.RecordingWriter(tmp_path / "rec") as writer:
        loop = CaptureLoop(fake_platform(game), writer, rate=4, clock=clock, sleep=clock.sleep)
        for _ in range(passes):
            loop.run_once()
    return [e for e in recording.read_entries(tmp_path / "rec")][1:], loop


def test_frames_and_minimised_gaps_are_written_in_order(tmp_path):
    entries, loop = run(tmp_path, ["frame", "minimized", "minimized", "frame"], passes=4)
    assert [e["type"] for e in entries] == ["window_found", "frame", "capture_failure", "capture_failure", "frame"]
    assert loop.status.frames == 2 and loop.status.failures == 2


def test_a_closed_window_is_lost_then_gone_until_found_again(tmp_path):
    entries, _ = run(tmp_path, ["frame", "gone"], passes=4)
    kinds = [(e["type"], e.get("reason")) for e in entries]
    assert kinds[:3] == [("window_found", None), ("frame", None), ("window_lost", None)]
    assert ("capture_failure", "window_gone") in kinds
    assert kinds[-1] == ("frame", None) and ("window_found", None) in kinds[3:]


def test_with_no_window_at_start_nothing_is_written(tmp_path):
    entries, loop = run(tmp_path, [], passes=3, present=False)
    assert entries == [] and loop.status.window is None


def test_passes_are_paced_to_the_rate(tmp_path):
    clock = FakeClock()
    game = FakeGame(clock=clock)
    with recording.RecordingWriter(tmp_path / "rec") as writer:
        loop = CaptureLoop(fake_platform(game), writer, rate=4, clock=clock, sleep=clock.sleep)
        start = clock.now
        for _ in range(8):
            loop.run_once()
    assert abs((clock.now - start) - 8 * 0.25) < 1e-6
