"""How reading goes: the engine's `state.reading` (the view's additions for the web app, criteria 1 to 4, 6, 20 and 21).

Every observation is handed to `Engine.process` with a chosen time on the frame input's clock, so nothing here waits."""

from __future__ import annotations

import numpy as np
import pytest

import leafpeek
from leafpeek.engine.inputs import Observation
from leafpeek.engine.loop import FAILING
from leafpeek.engine.reading_status import WAITING, ReadingStatus
from leafpeek.platform.base import CaptureReason, GameWindow, Rect, Size

WINDOW = GameWindow(1, "MapleStory Worlds", "MapleStory Worlds", Rect(0, 0, 64, 48), Size(64, 48))
BLANK = np.zeros((48, 64, 3), np.uint8)
NOT_BRIEF = (CaptureReason.WINDOW_GONE, CaptureReason.MINIMIZED, CaptureReason.OFF_SCREEN, CaptureReason.PERMISSION_MISSING,
             CaptureReason.STREAM_LOST)


def engine():
    return leafpeek.Engine(frames=leafpeek.Replay("unused"))


def picture(engine, time):
    events = engine.process(Observation(time, WINDOW, BLANK, None))
    return engine.state.reading, events


def none(engine, time, reason):
    events = engine.process(Observation(time, WINDOW, None, reason))
    return engine.state.reading, events


def pictures(engine, per_second, until, start=0.0):
    """Pictures at `per_second` from `start` to `until`, both included; what `reading` was after each, by time."""
    seen = {}
    i = 0
    while (time := start + i / per_second) <= until:
        seen[time] = picture(engine, time)[0]
        i += 1
    return seen


def test_a_new_engine_is_waiting():
    assert engine().state.reading == WAITING == ReadingStatus("waiting", None, None)


def test_the_rate_is_counted_over_five_seconds_once_five_have_passed():
    seen = pictures(engine(), 4, 10.0)
    for time, reading in seen.items():
        assert reading.state == "reading" and reading.reason is None
        if time < 5:
            assert reading.per_second is None, time
        else:
            assert reading.per_second == 4 and type(reading.per_second) is int, time


def test_the_rate_is_rounded_to_the_nearest_whole_number():
    assert pictures(engine(), 10, 6.0)[6.0].per_second == 10
    for count, expected in ((13, 3), (12, 2), (2, 0)):
        reader = engine()
        picture(reader, 0.0)
        for i in reversed(range(count)):  # rising times, the last at 6.0, all of them above 1
            reading, _ = picture(reader, 6.0 - i * (4.9 / count))
        assert reading.per_second == expected, count


def test_a_steady_rate_gives_the_same_record_from_picture_to_picture():
    seen = pictures(engine(), 4, 6.25)
    assert seen[6.0] == seen[6.25]


@pytest.mark.parametrize("reason", NOT_BRIEF)
def test_a_reason_that_is_not_brief_says_no_picture_at_once(reason):
    first = engine()
    assert none(first, 0.0, reason)[0] == ReadingStatus("no_picture", reason, None)
    later = engine()
    assert pictures(later, 4, 6.0)[6.0].per_second == 4
    assert none(later, 6.1, reason)[0] == ReadingStatus("no_picture", reason, None)
    seen = pictures(later, 4, 12.0, start=7.0)  # a new run, counted from its own first picture
    assert all(r.state == "reading" for r in seen.values())
    assert all(r.per_second is None for t, r in seen.items() if t < 12.0) and seen[12.0].per_second == 4


def test_a_brief_failure_inside_a_run_changes_nothing_until_the_notice_is_due():
    """Criterion 20: the page and the engine's own notice change on the same observation."""
    reader = engine()
    after = pictures(reader, 4, 6.0)[6.0]
    assert after == ReadingStatus("reading", None, 4)
    assert none(reader, 6.1, CaptureReason.TIMED_OUT)[0] == after
    assert picture(reader, 6.25)[0] == ReadingStatus("reading", None, 4)  # the run went on: not None
    assert none(reader, 6.5, CaptureReason.FAILED)[0] == after
    reading, events = none(reader, 6.5 + FAILING - 0.25, CaptureReason.FAILED)
    assert reading == after and not [e for e in events if e.kind == "problem"]
    reading, events = none(reader, 6.5 + FAILING, CaptureReason.FAILED)
    assert reading == ReadingStatus("no_picture", CaptureReason.FAILED, None)
    assert any(e.kind == "problem" and "No pictures of the game are arriving" in e.data["text"] for e in events)
    start = 6.5 + FAILING + 1
    seen = pictures(reader, 4, start + 5, start=start)  # a new run
    assert all(r.per_second is None for t, r in seen.items() if t < start + 5) and seen[start + 5].per_second == 4


def test_a_brief_failure_before_any_picture_keeps_waiting_until_the_notice_is_due():
    """Criterion 21."""
    reader = engine()
    assert none(reader, 0.0, CaptureReason.TIMED_OUT)[0] == WAITING
    assert none(reader, FAILING - 0.25, CaptureReason.TIMED_OUT)[0] == WAITING
    assert none(reader, FAILING, CaptureReason.TIMED_OUT)[0] == ReadingStatus("no_picture", CaptureReason.TIMED_OUT, None)


def test_an_observation_whose_handling_raises_changes_nothing(monkeypatch):
    """The picture at 0 fails to be handled, so it is neither shown nor counted: the run starts at 0.25."""
    reader = engine()
    real = reader._game.observe
    calls = []

    def observe(*arguments, **told):
        calls.append(arguments)
        if len(calls) == 1:
            raise RuntimeError("a reader failed")
        return real(*arguments, **told)

    monkeypatch.setattr(reader._game, "observe", observe)
    with pytest.raises(RuntimeError):
        picture(reader, 0.0)
    assert reader.state.reading == WAITING
    seen = pictures(reader, 4, 5.25, start=0.25)
    assert seen[5.0].per_second is None  # it would be 4 had the picture at 0 started the run
    assert seen[5.25].per_second == 4


def test_the_newest_picture_s_time_is_known_until_reading_says_there_is_no_picture():
    reader = engine()
    assert reader.state.picture_time is None
    picture(reader, 10.0)
    assert reader.state.picture_time == 10.0
    picture(reader, 10.25)
    assert reader.state.picture_time == 10.25
    for time, reason in ((11.5, CaptureReason.TIMED_OUT), (11.75, CaptureReason.FAILED), (11.5 + FAILING - 0.25, CaptureReason.FAILED)):
        assert none(reader, time, reason)[0].state == "reading"
        assert reader.state.picture_time == 10.25, time  # a brief failure leaves it, as it leaves `reading`
    assert none(reader, 11.5 + FAILING, CaptureReason.FAILED)[0].state == "no_picture"
    assert reader.state.picture_time is None
    picture(reader, 20.0)
    assert reader.state.picture_time == 20.0


@pytest.mark.parametrize("reason", NOT_BRIEF)
def test_the_newest_picture_s_time_is_gone_at_once_for_a_reason_that_is_not_brief(reason):
    reader = engine()
    picture(reader, 10.0)
    none(reader, 10.25, reason)
    assert reader.state.picture_time is None
    picture(reader, 10.5)
    assert reader.state.picture_time == 10.5
