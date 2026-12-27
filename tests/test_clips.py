"""Recordings that start before the moment that caused them."""

from __future__ import annotations

import json
import re
import threading
from dataclasses import replace

import cv2
import pytest

import waiting as waits  # tests/waiting.py; this file has a `waiting` of its own
from fakes import FakeGame, fake_platform
from leafpeek.engine.analysis import ReadArea, analyse
from leafpeek.engine.inputs import LocalCapture, Observation, Replay
from leafpeek.engine.loop import Engine, Looked
from leafpeek.platform.base import CaptureReason
from leafpeek.frames import data, debug, keeping, recording
from leafpeek.frames.clips import Clips, capture_state
from leafpeek.builtin.status_bar import EXTENSION
from leafpeek.host import logs
from leafpeek.host.diagnostics import Failures, Moments
from test_status_bar import frame_with

LOGIN = data.recording_path("auto-new-level-digit-20261216-130102")  # now: each test gets a data folder of its own


@pytest.fixture
def clips(tmp_path, monkeypatch):
    monkeypatch.setenv("LEAFPEEK_DATA", str(tmp_path))
    time = [0.0]

    class Wait:
        def wait(self, seconds):
            time[0] += seconds

    source = Clips(LocalCapture(fake_platform(FakeGame(clock=lambda: time[0])), clock=lambda: time[0]))
    source.run = lambda seconds: [source.next(Wait()) for _ in range(int(seconds * 4))]
    source.open()
    return source


def saved():
    result = {}
    for path in sorted(data.recordings_folder().iterdir()):
        result[path.name[:-16]] = [e for e in recording.read_entries(path) if e["type"] == "frame"]
    return result


def test_the_seconds_before_and_after_are_saved(clips):
    clips.run(30)
    clips.save("level-up")
    assert clips.saving.startswith("auto-level-up-")
    clips.run(30)
    assert clips.saving == ""
    clips.close()
    frames = saved()["auto-level-up"]
    assert frames[0]["t"] == 0 and frames[-1]["t"] == pytest.approx(25, abs=0.3) and len(frames) == 101


def test_a_second_moment_lengthens_the_recording(clips):
    clips.run(10)
    clips.save("level-up")
    clips.run(10)
    clips.save("died")
    clips.run(30)
    clips.close()
    assert list(saved()) == ["auto-level-up"] and saved()["auto-level-up"][-1]["t"] == pytest.approx(35, abs=0.6)


def test_stopping_early_keeps_what_there_is(clips):
    clips.run(5)
    clips.save("died")
    clips.run(1)
    clips.close()
    assert len(saved()["auto-died"]) == 24
    assert not [t for t in threading.enumerate() if t.name == "leafpeek clip"]


def times(name):
    return [e["t"] for e in saved()[name]]


def quarters(first, last):
    """The times of the pictures from the first to the last, at 4 a second."""
    return pytest.approx([first + n / 4 for n in range(round((last - first) * 4) + 1)])


def test_an_automatic_recording_leaves_out_what_came_before_play(clips):
    """Criterion 12: a level that does not read, 3 seconds after the login."""
    clips.in_play = lambda time: time >= 20
    clips.run(23)
    clips.save("new-level-digit")
    clips.run(30)
    clips.close()
    assert times("auto-new-level-digit") == quarters(0, 17.75)  # the pictures of the seconds 20 to 37.75; a recording counts from its first


def test_an_automatic_recording_that_runs_on_into_a_login_ends_without_it(clips):
    clips.in_play = lambda time: time < 18
    clips.run(15)
    clips.save("died")
    clips.run(30)
    clips.close()
    assert clips.saving == "" and times("auto-died") == quarters(0, 13)  # those of the seconds 4.75 to 17.75


def test_a_picture_goes_into_an_automatic_recording_only_once_it_was_read(clips):
    """The engine asks for the next picture when it has read the one before."""
    read = []
    clips.in_play = lambda time: time in read
    clips.run(1)  # none of these could be handled
    clips.save("level-up")
    clips.run(0.25)
    read.append(clips.latest.time)
    clips.run(0.25)
    clips.close()
    assert times("auto-level-up") == [0]


def test_the_last_picture_is_asked_about_before_the_recording_ends(clips):
    clips.in_play = lambda time: True
    clips.run(5)
    clips.save("died")
    clips.run(1)
    clips.close()
    assert len(times("auto-died")) == 24


def test_an_automatic_recording_with_nothing_of_play_is_not_made(clips):
    clips.in_play = lambda time: False
    clips.run(5)
    clips.save("died")
    clips.run(20)
    clips.close()
    assert not clips.saving and not clips.failed and not data.recordings_folder().exists()


def test_the_time_without_a_picture_is_in_an_automatic_recording(clips):
    script = clips._source._platform.frames.script
    script += ["frame"] * 8 + ["minimized"] + ["frame"] * 7
    clips.in_play = lambda time: True
    clips.run(4)
    clips.save("died")
    clips.close()
    path = next(data.recordings_folder().iterdir())
    kinds = [e["type"] for e in recording.read_entries(path) if e["type"] in ("frame", "capture_failure")]
    assert kinds == ["frame"] * 8 + ["capture_failure"] + ["frame"] * 7


def test_an_automatic_recording_of_nothing_but_times_without_a_picture_is_made(clips):
    clips._source._platform.frames.script += ["frame"] * 4 + ["minimized"] + ["frame"] * 3
    clips.in_play = lambda time: False
    clips.run(2)
    clips.save("died")
    clips.close()
    path = next(data.recordings_folder().iterdir())
    assert [e["type"] for e in recording.read_entries(path) if e["type"] in ("frame", "capture_failure")] == ["capture_failure"]


def test_what_the_player_asks_for_holds_the_screens_before_play_too(clips, tmp_path):
    clips.in_play = lambda time: False
    clips.run(1)
    clips.capture()
    assert clips.capture_to(tmp_path / "one", "for a task", lambda *_: None) == ""
    assert clips.record_to(tmp_path / "task", "for a task", 60, lambda *_: None) == ""
    clips.run(5)
    assert clips.stop_recording()
    clips.run(0.25)
    clips.save("run", until_closed=True)
    clips.run(20)
    clips.close()
    frames = lambda path: [e["t"] for e in recording.read_entries(path) if e["type"] == "frame"]  # noqa: E731
    assert len(times("auto-run")) == 105 and len(times("capture")) == len(frames(tmp_path / "one")) == 1
    assert frames(tmp_path / "task") == quarters(0, 5.25)


def test_everything_recorded_from_now_on_goes_on_with_a_moment_s_recording(clips):
    """`--record` begins while a moment is being saved: from then on nothing is left out, and nothing is there twice."""
    clips.in_play = lambda time: time < 2
    clips.run(2)
    clips.save("died")
    clips.run(1)
    clips.save("run", until_closed=True)
    clips.run(20)
    clips.close()
    found = times("auto-died")
    assert found == sorted(set(found)) and found[:8] == quarters(0, 1.75) and found[8:] == quarters(2.75, 22.75)


@pytest.mark.owner_data  # reads the owner's recordings
def test_a_replayed_login_is_not_in_an_automatic_recording(tmp_path, monkeypatch):
    """The recording of 2026-12-16 that began with 20 pictures of the characters. Its first of play is the 21st."""
    if not LOGIN.exists():
        pytest.skip("needs the project owner's recordings")
    monkeypatch.setenv("LEAFPEEK_DATA", str(tmp_path))
    clips = Clips(Replay(LOGIN))
    engine, never = Engine(frames=clips), threading.Event()
    clips.in_play = engine.state._in_play
    clips.open()
    came = []
    for _ in range(25):
        engine.process(clips.next(never))
        came.append(clips.latest.time)
    clips.save("new-level-digit")
    for _ in range(5):
        engine.process(clips.next(never))
        came.append(clips.latest.time)
    clips.close()
    assert times("auto-new-level-digit") == pytest.approx([time - came[20] for time in came[20:]], abs=0.001)


def test_everything_can_be_recorded_until_the_end(clips):
    clips.run(2)
    clips.save("run", until_closed=True)
    clips.run(20)
    clips.save("level-up")
    clips.run(40)
    clips.close()
    assert list(saved()) == ["auto-run"] and len(saved()["auto-run"]) == 248


def areas_of(pixels):
    areas = {}
    analyse(pixels, [EXTENSION], areas)
    return areas


def test_a_level_that_cannot_be_read_is_noticed_once():
    known = frame_with("level-41").pixels
    unknown = known.copy()
    badge = areas_of(known)["level_badge"]
    tile = unknown[badge.y:badge.y + badge.height, badge.x:badge.x + badge.width // 2]
    tile[:] = tile[::-1].copy()  # a digit it does not know
    known, unknown = areas_of(known), areas_of(unknown)
    assert unknown["level_badge"].reason == "unreadable" and not unknown["exp_text"].reason
    m = Moments()
    assert [m.of([], a, t) for a, t in ((known, 0), (unknown, 1), (unknown, 3), (unknown, 6), (unknown, 7), ({}, 8), (unknown, 9), (unknown, 19))] == [
        [], [], [], ["new-level-digit"], [], [], [], []]
    assert m.of([], known, 20) == m.of([], unknown, 21) == m.of([], known, 23) == m.of([], unknown, 24) == []  # the mouse pointer was on it
    assert m.of([], unknown, 29) == []  # at most one recording in ten minutes
    assert m.of([], unknown, 610) == ["new-level-digit"]
    covered = {**unknown, "exp_text": ReadArea(0, 0, 1, 1, "unreadable")}
    assert Moments().of([], covered, 0) == Moments().of([], covered, 9) == []


def test_a_recording_that_cannot_be_written_ends_and_says_so(clips, monkeypatch):
    def full(*_, **__):
        raise OSError("the disk is full")

    monkeypatch.setattr(recording.RecordingWriter, "frame", full)
    clips.run(1)
    clips.save("run", until_closed=True)
    waits.held(clips._writer, 10, "clips._writer ended")
    assert not clips.saving and "the disk is full" in clips.failed and clips._queue is None


def test_reading_that_fails_for_five_seconds_is_noticed_once():
    good = {n: replace(a, reason="") for n, a in areas_of(frame_with("level-41").pixels).items()}  # the name is painted over in the picture
    bad = {**good, "exp_text": ReadArea(0, 0, 1, 1, "unreadable")}
    f = Failures()
    assert [f.of(a, t) for a, t in ((bad, 0), (bad, 4), (good, 4.5), (bad, 5), (bad, 9))] == [{}] * 5  # not five seconds in a row
    assert f.of(bad, 10) == {"exp_text": "unreadable"}
    assert f.of(bad, 100) == {}  # one picture is enough while it lasts
    f.of(good, 101)
    assert f.of(bad, 102) == {} and f.of(bad, 108) == {"exp_text": "unreadable"}


def test_a_missing_status_bar_is_a_failure_but_a_missing_picture_is_not():
    f = Failures()
    assert f.of({}, 0) == {} and f.of({}, 5) == {"status_bar": "not found"}
    f = Failures()
    assert f.of({}, 0) == f.of(None, 3) == f.of({}, 6) == {}  # None: no picture could be taken, for example of a minimised window


def test_the_failures_of_one_moment_share_a_picture_and_soon_after_there_is_no_other():
    good = {n: replace(a, reason="") for n, a in areas_of(frame_with("level-41").pixels).items()}  # the name is painted over in the picture
    exp, both = ({**good, **{n: ReadArea(0, 0, 1, 1, "unreadable") for n in names}} for names in (["exp_text"], ["exp_text", "hp_text"]))
    f = Failures()
    f.of(exp, 0)
    f.of(both, 1)
    assert set(f.of(both, 5)) == {"exp_text", "hp_text"} and f.of(both, 6) == {}
    f.of(good, 7)
    assert f.of(both, 8) == f.of(both, 14) == {}  # at most one a minute
    assert set(f.of(both, 66)) == {"exp_text", "hp_text"}


def shop_at(failures, times, reason="unreadable", bar=True):
    """The moments among these at which a picture is saved. The shop is open there with this reason, or closed with None."""
    there = {"exp_text": ReadArea(0, 0, 1, 1, "")} if bar else {}
    return [t for t in times if failures.of(there | ({} if reason is None else {"shop": ReadArea(0, 0, 1, 1, reason)}), t).get("shop")]


def test_the_time_in_which_a_panel_is_closed_does_not_count():
    f = Failures()
    assert shop_at(f, [0, 1]) == shop_at(f, range(2, 302), None) == []  # it failed for 2 seconds, up to the picture in which it is closed
    assert shop_at(f, [302, 303]) == shop_at(f, range(304, 600), None) == []  # and for 2 more
    assert shop_at(f, range(600, 620)) == [601]


def test_a_panel_that_is_never_open_for_long_gets_its_picture_too():
    """As an item's details, which are there only while the pointer rests on it."""
    f, saved = Failures(), []
    for begin in range(0, 100, 10):
        saved += shop_at(f, range(begin, begin + 3)) + shop_at(f, range(begin + 3, begin + 10), None)
    assert saved == [12]


def test_a_panel_keeps_its_time_while_the_status_bar_is_away():
    f = Failures()
    assert shop_at(f, [0, 1]) == shop_at(f, range(2, 9), None, bar=False) == []
    assert shop_at(f, [9]) == [9]


def test_a_panel_seen_closed_before_the_status_bar_goes_away_counts_as_closed_until_it_is_seen_again():
    f = Failures()
    assert shop_at(f, [0]) == shop_at(f, [1], None) == shop_at(f, range(2, 51), None, bar=False) == []
    assert shop_at(f, range(51, 60)) == [55]


def test_without_a_picture_of_the_game_a_closed_panel_is_forgotten_too():
    f = Failures()
    assert shop_at(f, [0]) == shop_at(f, [1], None) == [] and f.of(None, 100) == {}
    assert shop_at(f, range(101, 220)) == [106]


def test_a_panel_that_fails_each_time_it_is_open_gets_one_picture_until_it_reads():
    f, saved = Failures(), []
    for begin in range(0, 3600, 120):
        saved += shop_at(f, range(begin, begin + 60)) + shop_at(f, range(begin + 60, begin + 120), None)
    assert saved == [5]
    shop_at(f, [3600], "")
    assert shop_at(f, range(3601, 3620)) == [3606]


def test_a_debug_picture_says_what_failed(clips):
    assert clips.latest is None
    clips.run(1)
    path = debug.save(clips.latest, {"exp_text": "unreadable"})
    assert path.parent == data.data_folder() / "debug"
    assert (cv2.imread(str(path)) == clips.latest.pixels).all()
    about = json.loads(path.with_suffix(".json").read_text(encoding="utf-8"))
    assert about["failed"] == {"exp_text": "unreadable"} and about["size"] == list(clips.latest.pixels.shape[1::-1])
    clips.close()


def test_a_name_that_can_never_be_read_saves_no_pictures_however_often_the_status_bar_goes_away():
    good = {n: replace(a, reason="") for n, a in areas_of(frame_with("level-41").pixels).items()}
    f = Failures()
    for reason, pictures in (("ambiguous", 0), ("unreadable", 1)):
        always = {**good, "name_text": replace(good["name_text"], reason=reason)}
        assert sum(bool(f.of({} if t % 120 == 0 else always, t)) for t in range(1, 3600)) == pictures
        f.of(good, 3600)


def captures():
    return sorted(p.name for p in data.recordings_folder().iterdir() if p.name.startswith("capture-")) if data.recordings_folder().exists() else []


def finish(clips):
    for thread in clips._capturing:
        waits.held(thread, 10, "thread ended")


def test_a_capture_is_a_recording_of_the_newest_picture(clips):
    clips.run(2)
    clips.capture()
    finish(clips)
    (name,) = captures()
    entries = list(recording.read_entries(data.recording_path(name)))
    assert [e["type"] for e in entries] == ["header", "frame"] and "Capture button" in entries[0]["notes"]
    saved_pixels = cv2.imread(str(data.recording_path(name) / entries[1]["file"]))
    assert (saved_pixels == clips.latest.pixels).all() and clips.captured[0] == f"saved {name}"


def test_a_capture_s_note_says_where_it_was_asked_for(clips):
    """The web controls item, review finding 9."""
    clips.run(1)
    clips.capture()
    clips.capture(keeping.PAGE_CAPTURE_NOTE)
    finish(clips)
    notes = [next(iter(recording.read_entries(data.recording_path(name))))["notes"] for name in captures()]
    assert sorted(notes) == sorted([keeping.CAPTURE_NOTE, keeping.PAGE_CAPTURE_NOTE])


def test_what_a_capture_told_is_saving_saved_or_failed():
    assert [capture_state(told) for told in ("", "saving capture-1", "saved capture-1", "capture-1 could not be written: full",
                                             "there is no picture of the game to save")] == ["", "saving", "saved", "failed", "failed"]


def test_captures_in_one_second_have_names_of_their_own(clips, monkeypatch):
    from datetime import datetime

    from leafpeek.frames import clips as module

    class Fixed(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 12, 7, 10, 10, 10, tzinfo=tz)

    monkeypatch.setattr(module, "datetime", Fixed)
    clips.run(1)
    for _ in range(3):
        clips.capture()
    finish(clips)
    first = "capture-20261207-101010"  # the others are built from it, so that test_capture_names.py does not take them for real captures
    assert sorted(captures()) == [first, f"{first}-2", f"{first}-3"]


def test_with_no_picture_nothing_is_captured(clips):
    clips.capture()
    assert captures() == [] and clips.captured[0] == "there is no picture of the game to save"
    clips._kept.append(Observation(0.0, None, None, CaptureReason.WINDOW_GONE))  # only a failure is kept
    clips.capture()
    assert captures() == [] and "no picture" in clips.captured[0]


def test_a_capture_that_cannot_be_written_leaves_nothing_and_says_so(clips, monkeypatch):
    def full(*_, **__):
        raise OSError("the disk is full")

    monkeypatch.setattr(recording.RecordingWriter, "frame", full)
    clips.run(1)
    clips.capture()
    finish(clips)
    assert captures() == [] and "could not be written: the disk is full" in clips.captured[0]


def test_the_overlay_says_what_a_capture_did_for_five_seconds(clips, monkeypatch):
    from leafpeek.host import diagnostics

    now = [1000.0]
    monkeypatch.setattr(diagnostics.time, "monotonic", lambda: now[0])
    watcher = diagnostics.Watcher.__new__(diagnostics.Watcher)
    watcher._clips = clips
    clips.captured = ("saved capture-x", 1000.0)
    assert watcher.notice == ("saved capture-x", "info")
    now[0] += 4.9
    assert watcher.notice == ("saved capture-x", "info")
    now[0] += 0.2
    assert watcher.notice == ("", "info")
    clips.saving = "run"
    assert watcher.notice == ("saving run", "info")
    clips.saving, clips.failed = "", "the recording could not be saved"
    assert watcher.notice == ("the recording could not be saved", "bad")  # the new overlay layout: a failed save is bad
    clips.captured = ("capture-y could not be written: the disk is full", now[0])
    assert watcher.notice == ("capture-y could not be written: the disk is full", "bad")


def test_a_capture_whose_header_cannot_be_written_leaves_nothing(clips, monkeypatch):
    def full(*_, **__):
        raise OSError("the disk is full")

    monkeypatch.setattr(recording.RecordingWriter, "_write", full)
    clips.run(1)
    clips.capture()
    assert captures() == [] and "could not be written: the disk is full" in clips.captured[0]


def test_a_failed_capture_does_not_speak_for_a_later_one_that_took_its_name(clips, monkeypatch):
    from leafpeek.frames import clips as module

    removed, reported = threading.Event(), threading.Event()
    real_frame, real_remove = recording.RecordingWriter.frame, module.shutil.rmtree
    failing = [True]

    def frame(self, *args, **kwargs):
        if failing[0]:
            failing[0] = False
            raise OSError("the disk is full")
        reported.set()
        waits.held(clips._capturing[0], 10, "clips._capturing[0] ended")  # the first one reports while this one is still being written
        return real_frame(self, *args, **kwargs)

    def remove(path, **kwargs):
        real_remove(path, **kwargs)
        removed.set()
        waits.held(reported, 10, "reported was set")  # the second click comes between the removal and the failure's report

    monkeypatch.setattr(recording.RecordingWriter, "frame", frame)
    monkeypatch.setattr(module.shutil, "rmtree", remove)
    clips.run(1)
    clips.capture()
    assert removed.wait(10), "removed was not set in time"
    clips.capture()  # the first one's name is free again, and this one takes it
    finish(clips)
    (name,) = captures()
    assert clips.captured[0] == f"saved {name}"


def test_an_area_picture_holds_only_that_area(clips):
    clips.run(1)
    area = ReadArea(10, 6, 12, 8, "")  # the fake game's pictures are 32 by 24
    path = debug.save_area(clips.latest, area, {"gain_unread": "1"})
    assert (cv2.imread(str(path)) == clips.latest.pixels[6:14, 10:22]).all()
    about = json.loads(path.with_suffix(".json").read_text(encoding="utf-8"))
    assert about["failed"] == {"gain_unread": "1"} and about["area"] == [10, 6, 12, 8]
    clips.close()


class FakeEngine:
    """Only what the watcher asks of the engine."""

    def __init__(self):
        self.pending, self.values = [], {}
        engine = self

        class Subscription:
            def poll(self):
                found, engine.pending = engine.pending, []
                return found

        class State:
            _looked = Looked({"gain_lines": ReadArea(40, 30, 120, 50, "")}, played=True)

            def areas(self):
                return self._looked.areas

            def snapshot(self):
                return engine.values

        self.state, self._subscription = State(), Subscription()

    def subscribe(self, kinds):
        return self._subscription


def test_the_message_area_is_saved_for_an_unknown_item_always_and_for_unread_lines_once_a_minute(clips, monkeypatch):
    from leafpeek.engine.state import Accepted, Event
    from leafpeek.host import diagnostics

    saved, now = [], [1000.0]
    monkeypatch.setattr(diagnostics, "save_picture", lambda seen, failed, area=None, said="", kept=None: area and saved.append((dict(failed), area, said)))  # area pictures only
    monkeypatch.setattr(diagnostics.time, "monotonic", lambda: now[0])
    engine = FakeEngine()
    watcher = diagnostics.Watcher(engine, clips)
    clips.run(1)
    engine.values = {"gain_unread": Accepted((1,), 0.0, True)}
    for _ in range(3):
        watcher.step()
        now[0] += 10
    assert [f for f, *_ in saved] == [{"gain_unread": "1"}] and saved[0][1].width == 120
    assert saved[0][2] == "gain_unread: 1 lines could not be read"  # the core's log gives how many, never the text
    engine.pending = [Event("item_not_in_table", 1, 0.0, 1, {"item": "ur", "count": 1, "category": "Etc"})]
    watcher.step()
    assert saved[-1][0] == {"item_not_in_table": "ur"}  # however soon after the last one
    now[0] += 61
    watcher.step()
    assert len(saved) == 3 and saved[-1][0] == {"gain_unread": "1"}
    engine.values = {"gain_unread": Accepted((), 0.0, True)}
    now[0] += 61
    watcher.step()
    assert len(saved) == 3


@pytest.mark.parametrize("settings, record, saved_kinds", [
    ({}, False, {"level-up", "picture", "message area"}),  # an older host's settings: as before
    ({"record_moments": True, "debug_pictures": True}, False, {"level-up", "picture", "message area"}),
    ({"record_moments": False, "debug_pictures": False}, False, set()),
    ({"record_moments": False, "debug_pictures": False}, True, {"run"}),  # --record records whatever the setting says
    ({"record_moments": True, "debug_pictures": False}, False, {"level-up"}),
])
def test_what_is_saved_by_itself_follows_the_core_s_settings(clips, monkeypatch, settings, record, saved_kinds):
    """Criterion 17: a level-up, reading that fails for 5 seconds, and an item the table does not have."""
    from leafpeek.engine.state import Event
    from leafpeek.host import diagnostics

    saved, now = set(), [1000.0]
    monkeypatch.setattr(diagnostics, "save_picture", lambda seen, failed, area=None, said="", kept=None: saved.add("message area" if area else "picture"))
    monkeypatch.setattr(clips, "save", lambda what, until_closed=False: saved.add(what))
    monkeypatch.setattr(diagnostics.time, "monotonic", lambda: now[0])
    engine = FakeEngine()  # its status bar is never found: reading fails
    watcher = diagnostics.Watcher(engine, clips, record, lambda: settings)
    clips.run(1)
    engine.pending = [Event("level_up", 1, 0.0, 1, {}), Event("item_not_in_table", 1, 0.0, 1, {"item": "ur", "count": 1, "category": "Etc"})]
    for _ in range(7):
        watcher.step()
        now[0] += 1
    assert saved == saved_kinds


def watched(clips, monkeypatch):
    """A watcher with a clock and an engine that the test sets, and what debug pictures it asked for: each picture's time."""
    from leafpeek.host import diagnostics

    asked, now, engine = [], [1000.0], FakeEngine()
    monkeypatch.setattr(diagnostics, "save_picture", lambda seen, failed, area=None, said="", kept=None: asked.append(seen.time))
    monkeypatch.setattr(diagnostics.time, "monotonic", lambda: now[0])
    watcher = diagnostics.Watcher(engine, clips)

    def shows(seconds, areas={}, **looked):
        engine.state._looked = Looked(areas, **looked)
        for _ in range(seconds):
            clips.run(1)
            watcher.step()
            now[0] += 1

    return shows, asked, engine


@pytest.mark.parametrize("looked", [{"before_play": True}, {"before_play": True, "played": True}, {"played": False}], ids=["login", "logged out", "new window"])
def test_no_debug_picture_is_asked_for_before_play(clips, monkeypatch, looked):
    shows, asked, _ = watched(clips, monkeypatch)
    clips.in_play = lambda time: True  # so that only the watcher keeps it from being asked for
    shows(60, **looked)
    assert asked == []
    shows(5, played=True)  # no time from before play counts
    assert asked == []
    shows(1, played=True)
    assert len(asked) == 1


def test_what_failed_before_the_window_s_first_status_bar_is_saved_once_it_shows_play(clips, monkeypatch):
    """No picture from before it may be saved. A failure that lasts must not count as saved then, or it never would be."""
    shows, asked, engine = watched(clips, monkeypatch)
    shop = {"shop": ReadArea(0, 0, 1, 1, "unreadable")}
    play = 8
    clips.in_play = lambda time: time >= play
    shows(play, areas=shop)
    assert asked == []
    shows(6, areas=shop | {"exp_text": ReadArea(0, 0, 1, 1, "")}, played=True)
    assert len(asked) == 1 and asked[0] >= play


def test_a_debug_picture_is_never_the_one_that_the_engine_has_not_read_yet(clips, monkeypatch):
    """It can be the first of the login, while the watcher still knows only of the picture before it."""
    shows, asked, engine = watched(clips, monkeypatch)
    login = 5.5
    clips.in_play = lambda time: time < login
    shows(6, played=True)
    assert asked and max(asked) < login and clips.latest.time >= login


def test_a_debug_picture_and_a_capture_saved_are_in_the_core_s_log_without_read_text(clips, caplog):
    """The logs item: what else the core's log keeps (its step 9)."""
    from leafpeek.host import diagnostics

    caplog.set_level("INFO", "leafpeek")
    clips.run(1)
    before = set(threading.enumerate())
    diagnostics.save_picture(clips.latest, {"gain_unread": "Zqx somebody's words"}, ReadArea(10, 6, 12, 8, ""), "gain_unread: 1 lines could not be read")
    diagnostics.save_picture(clips.latest, {"exp_text": "covered"})
    for thread in set(threading.enumerate()) - before:
        waits.held(thread, 10, "thread ended")
    clips.capture()
    finish(clips)
    said = [r.getMessage() for r in caplog.records]
    assert any(re.fullmatch(r"a debug picture was saved: \S+\.png \(gain_unread: 1 lines could not be read\)", line) for line in said)
    assert any(re.fullmatch(r"a debug picture was saved: \S+\.png \(exp_text covered\)", line) for line in said)
    assert f"the capture {captures()[0]} was saved" in said and not any("Zqx" in line for line in said)
    clips.close()


# The screenshot limit after each capture (its criteria 1, 4, 5, 9 and 11). Old captures are named from parts, in 2026-12-01.

def _old_captures(*seconds, day=20261201):
    from test_keeping import make_capture, name

    for n in seconds:
        make_capture(data.recordings_folder(), name(n, day=day))
    return [name(n, day=day) for n in seconds]


def test_after_a_capture_the_newest_are_kept(clips):
    old = _old_captures(1, 2, 3, 4, 5)
    clips.kept = lambda: 3
    clips.run(1)
    clips.capture()
    finish(clips)
    (new,) = set(captures()) - set(old)
    assert captures() == sorted([old[3], old[4], new]) and clips.captured[0] == f"saved {new}"


def test_the_capture_just_written_is_kept_when_others_are_named_later(clips, caplog):
    caplog.set_level("INFO", "leafpeek")
    later = _old_captures(1, 2, day=20990101)  # as after the clock went back
    clips.kept = lambda: 1
    clips.run(1)
    clips.capture()
    finish(clips)
    (new,) = set(captures()) - set(later)
    assert set(captures()) == {new, later[1]}
    assert any(r.getMessage().startswith(f"kept 1 captures; deleted the oldest: {later[0]}") for r in caplog.records)


def test_a_part_cut_from_a_capture_still_plays_after_the_capture_is_deleted(clips):
    from leafpeek.frames import cutting

    (old,) = _old_captures(1)
    part = data.recordings_folder() / "kept-part"
    cutting.cut(data.recording_path(old), part, 0, 1, "shop", "a part")
    clips.kept = lambda: 1
    clips.run(1)
    clips.capture()
    finish(clips)
    assert not data.recording_path(old).exists()
    entries = list(recording.read_entries(part))
    assert entries[0]["category"] == "shop" and cv2.imread(str(part / entries[1]["file"])) is not None


def test_a_changed_value_deletes_nothing_until_the_next_capture(clips):
    old = _old_captures(*range(1, 16))
    value = [100]
    clips.kept = lambda: value[0]
    clips.run(1)
    clips.capture()
    finish(clips)
    assert len(captures()) == 16
    value[0] = 2
    assert len(captures()) == 16  # nothing happens when the value changes
    clips.capture()
    finish(clips)
    assert len(captures()) == 17 - 10 and not set(old[:10]) & set(captures())  # at most 10 at a time


def test_a_capture_that_cannot_be_deleted_does_not_stop_the_next_or_change_what_the_overlay_says(clips, monkeypatch, caplog):
    from leafpeek.frames import keeping

    caplog.set_level("INFO", "leafpeek")
    old = _old_captures(1, 2, 3)
    replaced = keeping._change

    def change(action, folder, called, new_name=None):
        if called == old[0]:
            raise PermissionError("not allowed")
        return replaced(action, folder, called, new_name)

    monkeypatch.setattr(keeping, "_change", change)
    clips.kept = lambda: 2
    clips.run(1)
    clips.capture()
    finish(clips)
    (new,) = set(captures()) - set(old)
    assert captures() == sorted([old[0], old[2], new]) and clips.captured[0] == f"saved {new}"
    assert [r.getMessage() for r in caplog.records if r.levelname == "WARNING"] == [f"could not delete the oldest captures: {old[0]} (not allowed)"]


def test_an_error_escaping_the_limit_leaves_the_new_capture(clips, monkeypatch, caplog):
    from leafpeek.frames import keeping

    old = _old_captures(1, 2)
    replaced = keeping._change

    def change(action, folder, called, new_name=None):
        if action == "rename":
            raise RuntimeError("a mistake in the limit")
        return replaced(action, folder, called, new_name)

    monkeypatch.setattr(keeping, "_change", change)
    clips.kept = lambda: 1
    clips.run(1)
    clips.capture()
    finish(clips)
    (new,) = set(captures()) - set(old)
    assert set(captures()) == {*old, new} and clips.captured[0] == f"saved {new}"
    assert any("limit" in r.getMessage() and r.exc_info for r in caplog.records)


def test_a_failed_capture_deletes_nothing(clips, monkeypatch):
    old = _old_captures(1, 2, 3)

    def full(*_, **__):
        raise OSError("the disk is full")

    monkeypatch.setattr(recording.RecordingWriter, "frame", full)
    clips.kept = lambda: 1
    clips.run(1)
    clips.capture()
    finish(clips)
    assert captures() == old


def test_a_clips_of_its_own_keeps_the_default():
    from leafpeek.engine.inputs import PushInput

    assert Clips(PushInput()).kept() == 1000


# The debug-picture limit after each picture (its criteria 4, 6 and 9)

def _old_pictures(folder, *seconds, micro=True, day=20261201):
    from test_keeping import make_picture, picture_stem

    for n in seconds:
        make_picture(folder, picture_stem(n, micro=micro, day=day))
    return [picture_stem(n, micro=micro, day=day) for n in seconds]


def _stems(folder):
    return sorted({p.name.rsplit(".", 1)[0] for p in folder.iterdir() if p.is_file()})


def test_after_a_debug_picture_the_newest_two_are_kept(clips):
    from leafpeek.host import diagnostics

    folder = data.data_folder() / "debug"
    oldest = _old_pictures(folder, 1, micro=False)
    old = _old_pictures(folder, 2, 3)
    lone = _old_pictures(folder, 0)  # older than all, but without its .json
    (folder / f"{lone[0]}.json").unlink()
    (folder / "keep").mkdir()
    (folder / "keep" / "x.png").write_bytes(b"x")
    (folder / "notes.txt").write_text("x", encoding="utf-8")
    (folder / "renamed.png").write_bytes(b"x")
    clips.run(1)
    waits.held(diagnostics.save_picture(clips.latest, {"exp_text": "covered"}, kept=lambda: 2), 10, "the picture's thread ended")
    (new,) = set(_stems(folder)) - {*oldest, *old, *lone, "notes", "renamed"}
    assert not (folder / f"{oldest[0]}.png").exists() and not (folder / f"{oldest[0]}.json").exists()
    assert not (folder / f"{old[0]}.png").exists() and not (folder / f"{old[0]}.json").exists()
    for stem in (old[1], new):
        assert (folder / f"{stem}.png").exists() and (folder / f"{stem}.json").exists()
    assert (folder / f"{lone[0]}.png").exists() and (folder / "keep" / "x.png").exists()
    assert (folder / "notes.txt").exists() and (folder / "renamed.png").exists()


def test_the_debug_picture_just_saved_is_kept_when_others_are_named_later(clips):
    from leafpeek.host import diagnostics

    folder = data.data_folder() / "debug"
    later = _old_pictures(folder, 1, 2, day=20990101)
    clips.run(1)
    waits.held(diagnostics.save_picture(clips.latest, {"exp_text": "covered"}, kept=lambda: 1), 10, "the picture's thread ended")
    (new,) = set(_stems(folder)) - set(later)
    assert _stems(folder) == sorted([new, later[1]])


def test_a_changed_value_deletes_no_debug_picture_until_the_next(clips, monkeypatch):
    from leafpeek.engine.state import Event
    from leafpeek.host import diagnostics

    folder = data.data_folder() / "debug"
    _old_pictures(folder, *range(1, 6))
    settings = {"debug_pictures_kept": 100}
    started = []
    real = diagnostics.save_picture
    monkeypatch.setattr(diagnostics, "save_picture", lambda *args, **kwargs: started.append(real(*args, **kwargs)))
    engine = FakeEngine()
    engine.state.areas = lambda: {"gain_lines": ReadArea(2, 2, 12, 8, "")}  # inside the fake game's 32 by 24 pictures
    watcher = diagnostics.Watcher(engine, clips, settings=lambda: settings)
    clips.run(1)

    def one_picture():
        engine.pending = [Event("item_not_in_table", 1, 0.0, 1, {"item": "ur", "count": 1, "category": "Etc"})]  # always saved at once
        watcher.step()
        for thread in started:
            waits.held(thread, 10, "thread ended")

    one_picture()
    assert len(_stems(folder)) == 6
    settings = {"debug_pictures_kept": 2}
    assert len(_stems(folder)) == 6  # nothing happens when the value changes
    one_picture()
    assert len(_stems(folder)) == 2


def test_a_debug_picture_keeps_the_folder_it_was_asked_in(clips, monkeypatch, tmp_path):
    """The folder is worked out when save_picture is called, not on its thread, which a test cannot always join in time."""
    from leafpeek.host import diagnostics

    folder = data.data_folder() / "debug"
    old = _old_pictures(folder, 1, 2)
    other = tmp_path / "other"
    _old_pictures(other / "debug", 1, 2)
    go = threading.Event()
    real = debug.save

    def waiting(*args, **kwargs):
        waits.held(go, 30, "go was set")
        return real(*args, **kwargs)

    monkeypatch.setattr(debug, "save", waiting)
    clips.run(1)
    thread = diagnostics.save_picture(clips.latest, {"exp_text": "covered"}, kept=lambda: 1)
    monkeypatch.setenv("LEAFPEEK_DATA", str(other))
    go.set()
    waits.held(thread, 10, "thread ended")
    assert len(_stems(folder)) == 1 and not set(old) & set(_stems(folder))  # the limit, 1, applied to the first folder: only the new one
    assert len(_stems(other / "debug")) == 2  # untouched


def test_an_automatic_recording_keeps_the_folder_it_was_asked_in(clips, monkeypatch, tmp_path):
    """The recording's folder is worked out when save() is called, not on the writer's thread, which could otherwise see a data
    folder changed in the meantime (a test's ended, for example)."""
    from leafpeek.frames import clips as clips_module

    callers = []
    real = clips_module.data.recording_path

    def noting(name):
        callers.append(threading.current_thread())
        return real(name)

    monkeypatch.setattr(clips_module.data, "recording_path", noting)
    clips.run(1)
    clips.save("x")
    name = clips.saving
    monkeypatch.setenv("LEAFPEEK_DATA", str(tmp_path / "two"))
    with clips._lock:
        clips._finish()
    waits.held(clips._writer, 10, "clips._writer ended")
    assert callers and all(thread is threading.current_thread() for thread in callers), [t.name for t in callers]
    assert (tmp_path / "recordings" / name).is_dir()
    assert not (tmp_path / "two" / "recordings").exists()


# Recording and capturing for a collection task (the Development plugin): results go where the caller says, with its notes.

def _told():
    said = []
    return said, lambda status, text: said.append((status, text))


def _task_path(name="t-1"):
    return data.data_folder() / "tasks" / "t" / name


def _frames(path):
    return [e for e in recording.read_entries(path) if e["type"] == "frame"]


def _notes(path):
    return next(recording.read_entries(path))["notes"]


def test_a_task_capture_is_saved_where_it_is_asked_with_its_notes(clips):
    clips.run(2)
    said, told = _told()
    assert clips.capture_to(_task_path(), "task t", told) == ""
    finish(clips)
    assert len(_frames(_task_path())) == 1 and _notes(_task_path()) == "task t"
    assert said == [("saved", "saved t-1")]
    assert captures() == [] and clips.captured[0] == ""  # the overlay's Capture button is not told


def test_a_task_capture_is_not_counted_by_the_screenshot_limit(clips):
    old = _old_captures(1, 2)
    clips.kept = lambda: 1
    clips.run(1)
    for n in (1, 2, 3):
        clips.capture_to(_task_path(f"t-{n}"), "task t", lambda *_: None)
    finish(clips)
    assert sorted(p.name for p in _task_path().parent.iterdir()) == ["t-1", "t-2", "t-3"]
    assert captures() == old  # no capture of the Capture button was taken, so the limit has not run and both stay


def test_a_task_capture_with_no_picture_is_refused_and_writes_nothing(clips):
    said, told = _told()
    assert clips.capture_to(_task_path(), "task t", told) == "there is no picture of the game to save"
    clips._kept.append(Observation(0.0, None, None, CaptureReason.WINDOW_GONE))  # only a failure is kept
    assert clips.capture_to(_task_path(), "task t", told) == "there is no picture of the game to save"
    finish(clips)
    assert said == [] and not (data.data_folder() / "tasks").exists()


def test_a_task_recording_starts_with_the_newest_picture_and_ends_when_stopped(clips):
    clips.run(10)
    newest = clips.latest.time
    said, told = _told()
    assert clips.record_to(_task_path(), "task t", 120, told) == ""
    assert clips.saving == "t-1"
    clips.run(5)
    assert clips.stop_recording() is True
    clips.run(1)
    assert clips.saving == ""
    waits.held(clips._writer, 10, "clips._writer ended")
    frames = _frames(_task_path())
    assert frames[0]["t"] == 0 and len(frames) == 22  # the newest picture, the 20 of 5 seconds, and the one that ended it
    assert next(recording.read_entries(_task_path()))["notes"] == "task t"
    assert said == [("started", "recording t-1"), ("saved", "saved t-1: 22 pictures")]
    assert clips.stop_recording() is False
    assert newest == 9.75


def test_a_task_recording_ends_by_itself_after_its_longest_with_no_further_requests(clips):
    clips.run(1)
    said, told = _told()
    clips.record_to(_task_path(), "task t", 3, told)
    clips.run(10)
    waits.held(clips._writer, 10, "clips._writer ended")
    frames = _frames(_task_path())
    assert frames[-1]["t"] == pytest.approx(3) and len(frames) == 13
    assert [s for s, _ in said] == ["started", "saved"] and clips.saving == "" and clips._task is False


def test_a_task_recording_is_refused_while_a_moment_is_saved(clips):
    clips.run(1)
    clips.save("level-up")
    name = clips.saving
    said, told = _told()
    assert clips.record_to(_task_path(), "task t", 60, told) == f"another recording is being saved ({name}); try again when it ends"
    assert said == [] and not (data.data_folder() / "tasks").exists()
    clips.close()


def test_a_task_recording_is_refused_while_everything_is_recorded(clips):
    clips.run(1)
    clips.save("run", until_closed=True)
    said, told = _told()
    assert clips.record_to(_task_path(), "task t", 60, told) == (
        "LeafPeek is recording everything (--record); cut the part you need from that recording")
    assert said == [] and not (data.data_folder() / "tasks").exists()
    clips.close()


def test_a_task_recording_is_refused_while_another_task_records(clips):
    clips.run(1)
    clips.record_to(_task_path(), "task t", 600, lambda *_: None)
    said, told = _told()
    assert clips.record_to(_task_path("t-2"), "task t", 60, told) == "another recording is being saved (t-1); try again when it ends"
    assert said == [] and not _task_path("t-2").exists()
    clips.close()


def test_no_moment_is_recorded_while_a_task_recording_runs(clips):
    clips.run(1)
    clips.record_to(_task_path(), "task t", 3, lambda *_: None)
    until = clips._until
    clips.run(1)
    clips.save("level-up")
    clips.save("run", until_closed=True)
    assert clips._until == until and clips.saving == "t-1"
    clips.run(5)
    clips.close()
    assert not data.recordings_folder().exists() or not list(data.recordings_folder().iterdir())
    assert _frames(_task_path())[-1]["t"] == pytest.approx(3)


def test_a_task_recording_that_cannot_be_written_tells_the_task_and_not_the_overlay(clips, monkeypatch):
    def full(*_, **__):
        raise OSError("the disk is full")

    monkeypatch.setattr(recording.RecordingWriter, "frame", full)
    clips.run(1)
    said, told = _told()
    clips.record_to(_task_path(), "task t", 60, told)
    waits.held(clips._writer, 10, "clips._writer ended")
    assert said[0] == ("started", "recording t-1")  # told before it failed, though it failed at once
    assert said[1][0] == "failed" and "the disk is full" in said[1][1] and len(said) == 2
    assert clips.failed == "" and clips.saving == "" and clips._queue is None and clips._task is False


def test_after_a_task_recording_fails_moments_are_recorded_again(clips, monkeypatch):
    def full(*_, **__):
        raise OSError("the disk is full")

    with monkeypatch.context() as patched:
        patched.setattr(recording.RecordingWriter, "frame", full)
        clips.run(1)
        clips.record_to(_task_path(), "task t", 60, lambda *_: None)
        waits.held(clips._writer, 10, "clips._writer ended")
    clips.save("level-up")
    assert clips.saving.startswith("auto-level-up-")
    clips.run(20)
    clips.close()
    assert list(saved()) == ["auto-level-up"]


def test_a_task_recording_that_fails_part_way_keeps_its_pictures_and_names_its_folder_in_the_log(clips, monkeypatch, caplog):
    real, written = recording.RecordingWriter.frame, []

    def fills(self, *rest, **named):
        if len(written) == 3:
            raise OSError("the disk is full")
        written.append(1)
        return real(self, *rest, **named)

    monkeypatch.setattr(recording.RecordingWriter, "frame", fills)
    clips.run(1)
    said, told = _told()
    clips.record_to(_task_path(), "task t", 60, told)
    clips.run(2)
    waits.held(clips._writer, 10, "clips._writer ended")
    assert [s for s, _ in said] == ["started", "failed"]
    assert len(_frames(_task_path())) == 3  # kept, as a moment recording's are
    assert any(str(_task_path()) in r.getMessage() or logs.shown(_task_path()) in r.getMessage() for r in caplog.records
               if "kept" in r.getMessage()), [r.getMessage() for r in caplog.records]


def test_a_task_capture_s_thread_is_noted_under_the_lock(clips):
    noted = []

    class Noting(Clips):
        @property
        def _capturing(self):
            return self.__dict__.get("_capturing_list", [])

        @_capturing.setter
        def _capturing(self, threads):
            noted.append(self._lock.locked())
            self.__dict__["_capturing_list"] = threads

    clips.__class__ = Noting
    clips.run(1)
    noted.clear()
    clips.capture_to(_task_path(), "task t", lambda *_: None)
    clips.capture()
    finish(clips)
    assert noted == [True, True]


def test_the_pictures_come_from_the_computer_of_the_input(tmp_path, monkeypatch):
    import leafpeek.platform
    from leafpeek.engine.inputs import PushInput
    from leafpeek.host.collecting import TaskCollector

    assert Clips(PushInput()).pictures_from is None

    class FromWindows(PushInput):
        pictures_from = "windows"

    clips = Clips(FromWindows())
    assert clips.pictures_from == "windows"
    assert TaskCollector(clips, tmp_path / "tasks").pictures_from == "windows"
    assert TaskCollector(Clips(PushInput()), tmp_path / "tasks").pictures_from is None
    monkeypatch.setattr(leafpeek.platform._platform, "system", lambda: "Windows")
    assert LocalCapture().pictures_from == "windows"  # no capture is opened
    monkeypatch.setattr(leafpeek.platform._platform, "system", lambda: "Darwin")
    assert Clips(LocalCapture()).pictures_from == "mac"
