"""The Windows frame source's own logic (spec decisions 1 to 4), with a fake capture session and made-up pictures, so it
runs on any computer."""

from __future__ import annotations

import threading
import time

import numpy as np
import pytest

import waiting
from leafpeek.platform.base import CaptureReason, GameWindow, Rect, Size
from leafpeek.platform.win import capture
from leafpeek.platform.win.capture import WinFrameSource, cut, drawing_offset, size_problem
from leafpeek.platform.win.windows import GAME_CLASS, Seen

# A window on the screen: its frame (what a capture pictures) and its inside (the drawing area), 8 pixels of border and a
# 31-pixel title bar, as measured on Windows 11 in plan step 4.
FRAME = Rect(100, 100, 1016, 739)
INSIDE = Rect(108, 131, 1000, 700)


class FakePicture:
    def __init__(self, width, height, arrived=None, row_length=None, colour=(10, 20, 30)):
        self.size = Size(width, height)
        self.arrived = time.monotonic() if arrived is None else arrived
        self.row_length = row_length or width * 4
        rows = np.full((height, self.row_length), 255, dtype=np.uint8)  # padding bytes are 255
        pixels = rows[:, : width * 4].reshape(height, width, 4)
        pixels[:, :] = (*colour, 255)
        self.data = rows
        self.reads = 0

    def mark(self, x, y, colour):
        self.data[y, x * 4: x * 4 + 3] = colour

    def read(self, use):
        self.reads += 1
        with memoryview(self.data) as view:
            return use(view.cast("B"), self.row_length)


class FakeSession:
    """A capture session. `held_stop`: `stop` does not return until it is set. `when_waiting`: called once, the first time a grab
    waits for a picture, so that a test makes something happen during the wait instead of after a fixed time."""

    def __init__(self, handle, pictures=(), held_stop=None, when_waiting=None):
        self.handle, self.pictures, self.held_stop, self.when_waiting = handle, list(pictures), held_stop, when_waiting
        self.started, self.item_closed, self.error, self.stopped = time.monotonic(), False, None, False
        self.changed = threading.Condition()

    @property
    def last_arrival(self):
        return max((p.arrived for p in self.pictures), default=None)

    def deliver(self, picture):
        with self.changed:
            self.pictures.append(picture)
            self.changed.notify_all()

    def newest_after(self, since, timeout):
        def later():
            return [p for p in self.pictures if p.arrived > since]

        with self.changed:
            if not later() and self.when_waiting is not None:
                happen, self.when_waiting = self.when_waiting, None
                happen()  # during the wait: a picture may arrive, or the window change
            self.changed.wait_for(later, timeout)
            found = later()
            return max(found, key=lambda p: p.arrived) if found else None

    def stop(self):
        if self.held_stop is not None:
            waiting.held(self.held_stop, 10, "the test let the session stop")
        self.stopped = True


class Sessions:
    """The factory: makes fake sessions and remembers them. `next_pictures` go into the next session made."""

    def __init__(self, error=None, held_stop=None):
        self.made, self.error, self.held_stop, self.next_pictures, self.when_waiting = [], error, held_stop, [], None

    def __call__(self, handle):
        if self.error is not None:
            raise self.error
        session = FakeSession(handle, self.next_pictures, self.held_stop, self.when_waiting)
        self.next_pictures, self.when_waiting = [], None
        self.made.append(session)
        return session


class Window:
    """What Windows says about each handle; a test changes it as the window changes."""

    def __init__(self):
        self.state = {1: seen(1)}

    def __call__(self, handle):
        return self.state.get(handle)


def seen(handle=1, inside=INSIDE, frame=FRAME, minimized=False, cloaked=False, on_monitor=True, window_class=GAME_CLASS):
    return Seen(handle, window_class, "MapleStory", True, minimized, cloaked, inside, on_monitor, frame)


def game(handle=1, inside=INSIDE):
    return GameWindow(id=handle, owner=GAME_CLASS, title="MapleStory", screen=inside, drawing=Size(int(inside.width), int(inside.height)))


@pytest.fixture
def setup():
    sessions, window = Sessions(), Window()
    source = WinFrameSource(session_factory=sessions, look=window)
    yield source, sessions, window
    source.close()


def test_the_drawing_area_starts_at_the_inside_minus_the_frame():
    assert drawing_offset(INSIDE, FRAME) == (8, 31)
    assert drawing_offset(Rect(0, 0, 2560, 1440), Rect(0, 0, 2560, 1440)) == (0, 0)
    assert drawing_offset(Rect(-2552, 31, 1000, 700), Rect(-2560, 0, 1016, 739)) == (8, 31)


def test_cut_honours_a_row_length_longer_than_the_width_and_owns_its_pixels():
    picture = FakePicture(20, 10, row_length=20 * 4 + 64)
    picture.mark(3, 2, (1, 2, 3))
    picture.mark(19, 9, (7, 8, 9))
    pixels = picture.read(lambda buffer, row_length: cut(buffer, row_length, picture.size, (3, 2), Size(17, 8)))
    assert pixels.shape == (8, 17, 3) and pixels.dtype == np.uint8
    assert tuple(pixels[0, 0]) == (1, 2, 3) and tuple(pixels[7, 16]) == (7, 8, 9) and tuple(pixels[1, 1]) == (10, 20, 30)
    assert pixels.flags.owndata and pixels.flags.c_contiguous
    assert 255 not in pixels  # neither the padding nor the alpha channel


def test_a_picture_must_have_the_frame_s_size():
    assert size_problem(Size(1016, 739), FRAME) is None
    assert size_problem(Size(1270, 924), FRAME) == "the picture is 1270 × 924, but the window's frame is 1016 × 739"


def test_a_grab_gives_the_drawing_area_of_the_newest_picture(setup):
    source, sessions, _ = setup
    old, new = FakePicture(1016, 739, arrived=time.monotonic() - 1), FakePicture(1016, 739)
    new.mark(8, 31, (1, 2, 3))
    sessions.next_pictures = [old, new]
    result = source.grab(game(), 10.0)
    assert result.frame is not None and result.frame.pixels.shape == (700, 1000, 3)
    assert tuple(result.frame.pixels[0, 0]) == (1, 2, 3) and result.frame.time == new.arrived
    assert result.frame.window.screen == INSIDE and old.reads == 0


def test_the_newest_picture_is_returned_whatever_its_age(setup):
    source, sessions, _ = setup
    sessions.next_pictures = [FakePicture(1016, 739, arrived=time.monotonic() - 60)]
    assert source.grab(game(), 10.0).frame is not None


def test_a_picture_from_before_a_size_or_position_change_is_never_returned(setup):
    source, sessions, window = setup
    sessions.next_pictures = [FakePicture(1016, 739)]
    first = source.grab(game(), 10.0).frame
    assert first is not None
    waiting.until(lambda: time.monotonic() > first.time, 10, "the clock moved on from the picture's time")  # Windows' clock ticks every 15.6 ms
    window.state[1] = seen(inside=Rect(208, 131, 1000, 700), frame=Rect(200, 100, 1016, 739))  # moved
    result = source.grab(game(), 0.2)
    assert result.reason is CaptureReason.TIMED_OUT
    sessions.made[0].deliver(FakePicture(1016, 739))
    result = source.grab(game(), 10.0)
    assert result.frame is not None and result.frame.window.screen == Rect(208, 131, 1000, 700)


def test_a_picture_of_the_old_size_is_not_used_and_the_grab_waits_for_one_of_the_new_size(setup):
    source, sessions, window = setup
    sessions.next_pictures = [FakePicture(1016, 739)]
    source.grab(game(), 0.5)
    window.state[1] = seen(inside=Rect(108, 131, 1200, 800), frame=Rect(100, 100, 1216, 839))
    session = sessions.made[0]
    session.deliver(FakePicture(1016, 739))  # arrived after the change was noticed, but of the old size
    session.when_waiting = lambda: session.deliver(FakePicture(1216, 839))
    result = source.grab(game(inside=Rect(108, 131, 1200, 800)), 10.0)
    assert result.frame is not None and result.frame.pixels.shape == (800, 1200, 3)


def test_a_picture_replaced_before_it_could_be_read_gives_way_to_the_newer_one(setup):
    source, sessions, _ = setup

    class Gone(FakePicture):
        def read(self, use):
            raise capture.Replaced("the picture was replaced before it could be read")

    first = Gone(1016, 739, arrived=time.monotonic() - 1)
    sessions.next_pictures = [first]
    sessions.when_waiting = lambda: sessions.made[0].deliver(FakePicture(1016, 739))
    result = source.grab(game(), 10.0)
    assert result.frame is not None and result.frame.time > first.arrived


def test_a_picture_whose_size_never_fits_fails_naming_both_sizes(setup):
    source, sessions, _ = setup
    sessions.next_pictures = [FakePicture(1270, 924)]
    result = source.grab(game(), 0.2)
    assert result.reason is CaptureReason.FAILED and "1270 × 924" in result.detail and "1016 × 739" in result.detail


@pytest.mark.parametrize("state, expected", [
    (None, CaptureReason.WINDOW_GONE),
    (seen(window_class="Notepad"), CaptureReason.WINDOW_GONE),
    (seen(minimized=True, inside=Rect(0, 0, 0, 0)), CaptureReason.MINIMIZED),
    (seen(cloaked=True), CaptureReason.OFF_SCREEN),
    (seen(on_monitor=False), CaptureReason.OFF_SCREEN),
])
def test_the_reason_table_is_checked_before_any_session_starts(setup, state, expected):
    source, sessions, window = setup
    window.state[1] = state
    assert source.grab(game(), 0.2).reason is expected and sessions.made == []


@pytest.mark.parametrize("state, expected", [(None, CaptureReason.WINDOW_GONE), (seen(minimized=True), CaptureReason.MINIMIZED)])
def test_a_window_closed_or_minimized_during_a_wait_gives_that_reason_not_timed_out(setup, state, expected):
    source, sessions, window = setup
    sessions.when_waiting = lambda: window.state.__setitem__(1, state)
    assert source.grab(game(), 0.3).reason is expected


def test_no_picture_in_time_is_timed_out(setup):
    source, _, _ = setup
    result = source.grab(game(), 0.1)
    assert result.reason is CaptureReason.TIMED_OUT


def test_a_closed_source_fails_at_once(setup):
    source, _, _ = setup
    source.close()
    before = time.monotonic()
    result = source.grab(game(), 5.0)
    assert result.reason is CaptureReason.FAILED and "closed" in result.detail and time.monotonic() - before < 5.0 / 2  # not the grab's limit


def test_close_returns_within_a_second_while_a_grab_waits(setup):
    """Told from a close that waits for the grab, which would take 10 s. The second itself is measured with a real window, in
    tests/platform_contract: here a busy computer alone could take that long."""
    source, sessions, _ = setup
    results, waits = [], threading.Event()
    sessions.when_waiting = waits.set
    grabbing = threading.Thread(target=lambda: results.append(source.grab(game(), 10.0)))
    grabbing.start()
    assert waits.wait(10), "the grab did not wait for a picture"
    before = time.monotonic()
    source.close()
    waiting.held(grabbing, 4.0, "the waiting grab ended once the source was closed")
    # The grab sees the close only at the end of one wait of _SLICE; the 4 s limit alone would not notice it raised to 3 s
    assert capture._SLICE < 1 and time.monotonic() - before < 4.0
    assert results and results[0].reason is CaptureReason.FAILED and "closed" in results[0].detail


def test_close_returns_within_a_second_when_the_session_takes_two_seconds_to_stop():
    """It waits CLOSE_WAIT, less than a second, and not the 10 s for which the session may be held."""
    let_stop = threading.Event()
    sessions = Sessions(held_stop=let_stop)  # a session that takes as long to stop as the test says
    source = WinFrameSource(session_factory=sessions, look=Window())
    sessions.next_pictures = [FakePicture(1016, 739)]
    assert source.grab(game(), 10.0).frame is not None
    before = time.monotonic()
    source.close()
    assert capture.CLOSE_WAIT < 1 and time.monotonic() - before < 4.0
    let_stop.set()
    stopping = [t for t in threading.enumerate() if t.name == "leafpeek-win-capture-stop"]
    for thread in stopping:
        waiting.held(thread, 10, "thread ended")
    assert sessions.made[0].stopped


def test_windows_refusing_capture_gives_permission_missing_until_a_session_starts():
    sessions = Sessions(error=OSError("Access is denied. (0x80070005)"))
    source = WinFrameSource(session_factory=sessions, look=Window())
    for _ in range(2):
        result = source.grab(game(), 0.2)
        assert result.reason is CaptureReason.PERMISSION_MISSING and "Privacy" in result.detail
    sessions.error = None
    sessions.next_pictures = [FakePicture(1016, 739)]
    assert source.grab(game(), 10.0).frame is not None
    source.close()


def test_a_session_reporting_access_denied_gives_permission_missing(setup):
    source, sessions, _ = setup
    source.grab(game(), 0.05)
    sessions.made[0].error = "Access is denied."
    assert source.grab(game(), 0.2).reason is CaptureReason.PERMISSION_MISSING


def test_any_other_failure_to_start_is_failed_with_windows_message():
    source = WinFrameSource(session_factory=Sessions(error=RuntimeError("no graphics device")), look=Window())
    result = source.grab(game(), 0.2)
    assert result.reason is CaptureReason.FAILED and "no graphics device" in result.detail
    source.close()


def test_a_grab_for_another_window_stops_the_old_session(setup):
    source, sessions, window = setup
    source.grab(game(1), 0.05)
    window.state[2] = seen(2)
    source.grab(game(2), 0.05)
    assert [s.handle for s in sessions.made] == [1, 2] and sessions.made[0].stopped and not sessions.made[1].stopped


def test_a_session_whose_window_closed_is_replaced_on_the_next_grab_for_the_same_handle(setup):
    source, sessions, _ = setup
    source.grab(game(), 0.05)
    sessions.made[0].item_closed = True  # Windows reused the handle for a new game window
    sessions.next_pictures = [FakePicture(1016, 739)]
    assert source.grab(game(), 10.0).frame is not None
    assert len(sessions.made) == 2 and sessions.made[0].stopped


def test_a_silent_session_is_started_again_once(setup, monkeypatch):
    monkeypatch.setattr(capture, "SILENCE", 0.05)
    source, sessions, _ = setup
    def silence_passes():  # time passing is the behaviour; SILENCE is lowered to 0.05 s
        since = time.monotonic()
        waiting.until(lambda: time.monotonic() - since > capture.SILENCE * 2, 10, "SILENCE passed")

    source.grab(game(), 0.01)
    silence_passes()
    source.grab(game(), 0.01)  # silent for longer than SILENCE: started again
    silence_passes()
    source.grab(game(), 0.01)  # still silent: not again
    assert len(sessions.made) == 2 and sessions.made[0].stopped
    sessions.made[1].deliver(FakePicture(1016, 739, arrived=time.monotonic() - 1))
    silence_passes()
    source.grab(game(), 0.01)  # it sent a picture, then fell silent again: started again
    assert len(sessions.made) == 3


# Review round 1, fixes 3, 4, 5, 7 and 8.

def test_two_grabs_at_once_start_one_session():
    made, started = [], threading.Event()

    def slow_factory(handle):
        started.set()
        time.sleep(0.2)  # long enough for the other grab to arrive while this one starts the session
        session = FakeSession(handle, [FakePicture(1016, 739)])
        made.append(session)
        return session

    source = WinFrameSource(session_factory=slow_factory, look=Window())
    results = []
    threads = [threading.Thread(target=lambda: results.append(source.grab(game(), 10.0))) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        waiting.held(thread, 15, "thread ended")  # longer than a grab may wait
    source.close()
    assert len(made) == 1
    assert [r.frame is not None for r in results] == [True, True]


def test_after_a_minimize_and_restore_the_picture_from_before_is_not_returned(setup):
    source, sessions, window = setup
    old = FakePicture(1016, 739, colour=(1, 1, 1))
    sessions.next_pictures = [old]
    assert source.grab(game(), 10.0).frame is not None
    window.state[1] = seen(minimized=True)
    assert source.grab(game(), 0.2).reason is CaptureReason.MINIMIZED
    window.state[1] = seen()  # restored, at the same place and size
    result = source.grab(game(), 0.2)
    assert result.frame is None and result.reason is CaptureReason.TIMED_OUT  # the old picture is not new
    sessions.made[0].deliver(FakePicture(1016, 739, colour=(2, 2, 2)))
    assert tuple(source.grab(game(), 10.0).frame.pixels[0, 0]) == (2, 2, 2)


def test_a_session_whose_window_is_gone_is_stopped(setup):
    source, sessions, window = setup
    sessions.next_pictures = [FakePicture(1016, 739)]
    assert source.grab(game(), 10.0).frame is not None
    del window.state[1]
    assert source.grab(game(), 0.2).reason is CaptureReason.WINDOW_GONE
    assert sessions.made[0].stopped


def test_a_window_that_cannot_be_measured_fails_the_grab_without_raising():
    def look(handle):
        raise OSError("Windows refused to measure windows in physical pixels")

    source = WinFrameSource(session_factory=Sessions(), look=look)
    result = source.grab(game(), 0.2)
    source.close()
    assert result.reason is CaptureReason.FAILED and "physical pixels" in result.detail


def test_access_denied_is_recognised_in_every_form_windows_gives_it():
    from leafpeek.platform.win.session import described

    signed, unsigned = -2147024891, 0x80070005
    assert capture.access_denied(PermissionError())
    assert capture.access_denied(OSError("Access is denied."))
    assert capture.access_denied(RuntimeError(f"copying the picture failed ({capture.code_text(signed)})"))
    assert capture.access_denied(RuntimeError(f"copying the picture failed ({capture.code_text(unsigned)})"))
    error = OSError("copying the picture failed")
    error.winerror = signed
    assert capture.access_denied(error)
    assert capture.access_denied(RuntimeError(described(error)))  # the session keeps the code in its text
    assert not capture.access_denied(OSError("copying the picture failed (0x887A0005)"))  # the device was removed
    only_hresult = RuntimeError("the capture could not start")  # review round 2, fix 4: the code only as .hresult
    only_hresult.hresult = signed
    assert capture.access_denied(only_hresult)


def test_an_access_denied_copy_gives_permission_missing(setup):
    source, sessions, _ = setup

    class Refused(FakePicture):
        def read(self, use):
            error = OSError(f"copying the picture failed ({capture.code_text(-2147024891)})")
            raise error

    sessions.next_pictures = [Refused(1016, 739)]
    assert source.grab(game(), 10.0).reason is CaptureReason.PERMISSION_MISSING
