"""`leafpeek events`: what changes, from a recording or from the running game."""

from __future__ import annotations

import io
from dataclasses import replace

import login_screens
import pytest

from conftest import make_window
from fakes import FakeClock, FakeGame, fake_platform
from leafpeek.builtin.status_bar import EXTENSION
from leafpeek.engine.analysis import analyse
from leafpeek.engine.state import GameState
from leafpeek.frames import data
from leafpeek.frames.recording import RecordingWriter, read_entries
from leafpeek.frames.replay import load_pixels, window_of
from leafpeek.platform.base import CaptureReason, CaptureResult
from leafpeek.tools import events
from test_status_bar import frame_with


def test_events_of_a_recording(tmp_path):
    writer = RecordingWriter(tmp_path / "rec", start=0.0)
    writer.frame(frame_with("level-40", at=1.0))
    writer.frame(frame_with("level-40", at=1.2))
    writer.capture_failure(CaptureReason.MINIMIZED, at=1.5)
    writer.frame(frame_with("level-41", at=2.0))
    writer.frame(frame_with("level-41", at=2.2))
    writer.window_lost(make_window(1366, 768), at=3.0)
    writer.capture_failure(CaptureReason.WINDOW_GONE, at=3.0)
    writer.close()
    out = io.StringIO()
    assert events.events_of_recording(tmp_path / "rec", out) == 0
    text = out.getvalue()
    lines = text.splitlines()
    assert "stint 1 started" in lines[0]
    assert sum("hp 919 → 1381" in line for line in lines) == 1
    assert sum("level 40 → 41" in line for line in lines) == 1
    assert "pictures stopped: minimized" in text and "pictures are back after 0.5 s" in text
    assert "stint 1 ended: window_gone" in text
    assert text.count("ended") == 1


def test_the_world_that_was_chosen_and_that_it_is_not_known_any_more(tmp_path):
    writer, now = RecordingWriter(tmp_path / "rec", start=0.0), 1.0
    for pixels in (login_screens.channels(27), login_screens.channels(27, box=True), login_screens.characters(), login_screens.login()):
        writer.frame(replace(frame_with("level-40", at=now), pixels=pixels))
        now += 0.25
    writer.close()
    out = io.StringIO()
    assert events.events_of_recording(tmp_path / "rec", out) == 0
    assert "world Windia, channel 27\n" in out.getvalue() and out.getvalue().endswith("the world is not known any more\n")


def test_events_of_the_running_game():
    clock, out = FakeClock(), io.StringIO()
    game = FakeGame(clock=clock)
    pictures = iter([frame_with("level-40")])
    game.grab = lambda window, timeout: CaptureResult.of(next(pictures, frame_with("level-41")))
    assert events.events_of_game(fake_platform(game), out, duration=2, clock=clock, sleep=clock.sleep) == 0
    assert "stint 1 started" in out.getvalue() and "level 40 → 41" in out.getvalue()


def test_events_waits_for_the_game():
    clock, out = FakeClock(), io.StringIO()
    events.events_of_game(fake_platform(FakeGame(present=False, clock=clock)), out, duration=1, clock=clock, sleep=clock.sleep)
    assert out.getvalue().splitlines() == ["waiting for the game window"]


SMOKE = data.recording_path("m0-smoke-2026-12-01")


@pytest.mark.owner_data  # reads the owner's recordings
@pytest.mark.skipif(not SMOKE.exists(), reason="needs the project owner's recordings")
def test_a_real_recording_gives_only_changes_that_are_in_its_frames():
    state, seen, last = GameState([EXTENSION]), set(), {}
    for entry in read_entries(SMOKE):
        if entry["type"] != "frame":
            continue
        readings = analyse(load_pixels(SMOKE, entry), [EXTENSION])
        seen |= {(n, r.value) for n, r in readings.items()}
        last.update({n: r.value for n, r in readings.items() if r.value is not None})
        for event in state.observe(entry["t"], window_of(entry), readings):
            if event.kind == "value_changed":
                assert set(event.data["new"].items()) <= seen
    assert {n: a.value for n, a in state.snapshot().items()} == last
