"""`leafpeek record` and `leafpeek doctor` against the fake platform."""

from __future__ import annotations

import io
import queue

from fakes import FakeClock, FakeGame, fake_platform
from leafpeek.frames import recording
from leafpeek.tools import doctor, record


def test_record_captures_for_the_duration_and_writes_typed_notes(tmp_path):
    clock = FakeClock()
    game = FakeGame(clock=clock)
    notes = queue.Queue()
    notes.put("jumped off the ledge")
    out = io.StringIO()
    code = record.record(fake_platform(game), tmp_path / "rec", rate=4, duration=2, notes="test run",
                         typed=notes, clock=clock, sleep=clock.sleep, out=out)
    assert code == 0
    entries = list(recording.read_entries(tmp_path / "rec"))
    assert entries[0]["notes"] == "test run"
    assert sum(e["type"] == "frame" for e in entries) == 8
    assert any(e["type"] == "note" and e["text"] == "jumped off the ledge" for e in entries)
    assert "frames: 8" in out.getvalue()


def test_record_waits_without_a_window_and_says_so(tmp_path):
    clock = FakeClock()
    out = io.StringIO()
    record.record(fake_platform(FakeGame(present=False, clock=clock)), tmp_path / "rec", rate=4, duration=1,
                  clock=clock, sleep=clock.sleep, out=out)
    assert [e["type"] for e in recording.read_entries(tmp_path / "rec")] == ["header"]
    assert "waiting for the game window" in out.getvalue()


def test_record_refuses_an_existing_recording(tmp_path):
    (tmp_path / "rec").mkdir()
    out = io.StringIO()
    assert record.record(fake_platform(FakeGame()), tmp_path / "rec", rate=4, duration=1, out=out) == 1
    assert "already exists" in out.getvalue()


def test_record_stops_cleanly_on_ctrl_c(tmp_path):
    clock = FakeClock()

    def sleep(seconds):
        clock.sleep(seconds)
        if clock.now > 1001.0:
            raise KeyboardInterrupt

    out = io.StringIO()
    assert record.record(fake_platform(FakeGame(clock=clock)), tmp_path / "rec", rate=4, duration=None,
                         clock=clock, sleep=sleep, out=out) == 0
    assert sum(e["type"] == "frame" for e in recording.read_entries(tmp_path / "rec")) >= 4


def test_doctor_passes_when_a_frame_has_the_drawing_size():
    out = io.StringIO()
    assert doctor.doctor(fake_platform(FakeGame()), out=out) == 0
    text = out.getvalue()
    assert "screen recording: allowed" in text
    assert "drawing size: 32 × 24" in text and "captured: 32 × 24 (matches)" in text
    assert "20 captures" in text


def test_doctor_fails_and_explains_without_permission():
    out = io.StringIO()
    assert doctor.doctor(fake_platform(FakeGame(permitted=False)), out=out) == 1
    assert "allow Screen Recording" in out.getvalue()


def test_doctor_fails_without_a_window():
    out = io.StringIO()
    assert doctor.doctor(fake_platform(FakeGame(present=False)), out=out) == 1
    assert "no game window" in out.getvalue()


def test_doctor_saves_only_when_asked(tmp_path):
    out = io.StringIO()
    doctor.doctor(fake_platform(FakeGame()), out=out, save=tmp_path / "doc")
    assert sum(e["type"] == "frame" for e in recording.read_entries(tmp_path / "doc")) == 1


def test_doctor_fails_on_a_size_mismatch():
    # The window says 32 × 24 but the picture comes back 40 × 30 (plan step 9).
    out = io.StringIO()
    assert doctor.doctor(fake_platform(FakeGame(script=[(40, 30)])), out=out) == 1
    assert "captured: 40 × 30 (does NOT match the drawing size)" in out.getvalue()


def test_doctor_saves_its_frame_in_time_order(tmp_path):
    # Review round 1, finding 1: the recording was started after the capture, so the frame's time was negative.
    clock = FakeClock()
    game = FakeGame(clock=clock)
    grab = game.grab

    def slow_grab(window, timeout):
        clock.sleep(0.05)  # each capture takes time, as real ones do
        return grab(window, timeout)

    game.grab = slow_grab
    assert doctor.doctor(fake_platform(game), out=io.StringIO(), save=tmp_path / "doc", clock=clock) == 0
    entries = list(recording.read_entries(tmp_path / "doc"))[1:]
    times = [e["t"] for e in entries]
    assert [e["type"] for e in entries] == ["window_found", "frame"]
    assert times == sorted(times) and times[0] >= 0


def test_doctor_refuses_an_existing_save_name(tmp_path):
    (tmp_path / "doc").mkdir()
    out = io.StringIO()
    assert doctor.doctor(fake_platform(FakeGame()), out=out, save=tmp_path / "doc") == 1
    assert "already exists" in out.getvalue()


def test_doctor_saves_nothing_when_there_is_no_picture(tmp_path):
    # Review round 2: a failed capture left a recording without a picture, so the same name was then refused.
    game = FakeGame(script=["minimized"])
    out = io.StringIO()
    assert doctor.doctor(fake_platform(game), out=out, save=tmp_path / "doc") == 1
    assert "no picture (minimized)" in out.getvalue()
    assert not (tmp_path / "doc").exists()
    assert doctor.doctor(fake_platform(game), out=io.StringIO(), save=tmp_path / "doc") == 0


def test_recorded_frames_say_how_long_their_capture_took(tmp_path):
    # Milestone 0 part 2, plan step A: question 8 is answered from recordings.
    clock = FakeClock()
    game = FakeGame(clock=clock)
    grab = game.grab

    def slow_grab(window, timeout):
        clock.sleep(0.05)
        return grab(window, timeout)

    game.grab = slow_grab
    record.record(fake_platform(game), tmp_path / "r", rate=4, duration=1, clock=clock, sleep=clock.sleep,
                  out=io.StringIO())
    frames = [e for e in recording.read_entries(tmp_path / "r") if e["type"] == "frame"]
    assert frames and all(e["took"] == 0.05 for e in frames)
