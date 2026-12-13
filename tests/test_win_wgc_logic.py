"""What the Windows capture session does with each picture (spec decision 1, review 1), with a fake frame pool and fake
pictures, so it runs on any computer."""

from __future__ import annotations

import threading
import time
from types import SimpleNamespace

import pytest

from leafpeek.platform.base import Size
from leafpeek.platform.win.session import Replaced
from leafpeek.platform.win.wgc import Held, Newest


class FakeFrame:
    def __init__(self, width, height):
        self.content_size = SimpleNamespace(width=width, height=height)
        self.closed = 0

    def close(self):
        self.closed += 1


class Clock:
    def __init__(self):
        self.now = 100.0

    def __call__(self):
        self.now += 1.0
        return self.now


def newest(size=Size(1016, 739)):
    recreated = []
    return Newest(size, recreated.append, clock=Clock()), recreated


def test_the_newest_picture_is_kept_and_the_one_it_replaces_is_closed():
    keeper, recreated = newest()
    first, second = FakeFrame(1016, 739), FakeFrame(1016, 739)
    keeper.arrived(first)
    assert keeper.newest.frame is first and first.closed == 0
    keeper.arrived(second)
    assert keeper.newest.frame is second and first.closed == 1 and second.closed == 0 and recreated == []
    assert keeper.last_arrival == keeper.newest.arrived


def test_a_picture_of_another_size_makes_the_pool_again_at_that_size_and_the_old_size_is_no_longer_offered():
    keeper, recreated = newest()
    keeper.arrived(FakeFrame(1016, 739))
    before = keeper.newest
    larger = FakeFrame(1216, 839)
    keeper.arrived(larger)
    # Review round 1, fix 6: the picture of the old size is given back at once, not offered to a later grab.
    assert recreated == [Size(1216, 839)] and larger.closed == 1 and keeper.newest is None and before.frame.closed == 1
    late = FakeFrame(1016, 739)  # from a buffer of the old size, still on its way: the pool is made again for it, not published
    keeper.arrived(late)
    assert keeper.newest is None and late.closed == 1 and recreated == [Size(1216, 839), Size(1016, 739)]
    following = FakeFrame(1016, 739)
    keeper.arrived(following)
    assert keeper.newest.frame is following and following.closed == 0


def test_nothing_is_published_after_a_drop():
    keeper, _ = newest()
    keeper.drop()
    frame = FakeFrame(1016, 739)
    keeper.arrived(frame)
    assert keeper.newest is None and frame.closed == 1 and keeper.newest_after(0.0, 0.0) is None


def test_stopping_a_session_releases_everything_even_when_one_step_fails():
    from leafpeek.platform.win.wgc import WgcSession

    closed = []

    class Part:
        def __init__(self, name, fails=False):
            self.name, self.fails = name, fails

        def close(self):
            closed.append(self.name)
            if self.fails:
                raise OSError(f"{self.name} could not be closed")

        def remove_frame_arrived(self, token):
            closed.append("handler")

        def remove_closed(self, token):
            closed.append("closed handler")

    session = WgcSession.__new__(WgcSession)  # its parts made up, without Windows
    session._stopped, session._stop_lock = False, threading.Lock()
    session._item, session._device, session._pool = Part("item"), Part("device"), Part("pool")
    session._session = Part("session", fails=True)
    session._arrived_token = session._closed_token = 1
    keeper, _ = newest()
    held = FakeFrame(1016, 739)
    keeper.arrived(held)
    session._newest = keeper
    with pytest.raises(OSError, match="session could not be closed"):
        session.stop()
    assert closed == ["handler", "closed handler", "session", "pool", "device"] and held.closed == 1
    session.stop()  # a second stop does nothing
    assert closed == ["handler", "closed handler", "session", "pool", "device"]


def test_a_session_that_fails_part_way_through_starting_releases_what_it_made():
    from leafpeek.platform.win.wgc import WgcSession

    session = WgcSession.__new__(WgcSession)
    session._stopped, session._stop_lock = False, threading.Lock()
    session._item = session._session = session._newest = None
    session._arrived_token = session._closed_token = None
    released = []
    session._device = SimpleNamespace(close=lambda: released.append("device"))
    session._pool = SimpleNamespace(close=lambda: released.append("pool"))
    session.stop()  # what __init__ calls when a step after the pool fails
    assert released == ["pool", "device"]


def test_newest_after_waits_for_a_picture_later_than_the_one_asked_after():
    keeper, _ = newest()
    keeper.arrived(FakeFrame(1016, 739))
    seen = keeper.newest
    assert keeper.newest_after(0.0, 0.0) is seen
    assert keeper.newest_after(seen.arrived, 0.05) is None
    threading.Timer(0.05, lambda: keeper.arrived(FakeFrame(1016, 739))).start()
    later = keeper.newest_after(seen.arrived, 1.0)
    assert later is not None and later.arrived > seen.arrived


def test_dropping_closes_the_held_picture():
    keeper, _ = newest()
    frame = FakeFrame(1016, 739)
    keeper.arrived(frame)
    keeper.drop()
    assert keeper.newest is None and frame.closed == 1


def test_a_picture_replaced_while_it_is_read_is_closed_only_when_the_read_ends(monkeypatch):
    from leafpeek.platform.win import wgc

    frame = FakeFrame(4, 2)
    held = Held(frame, Size(4, 2), time.monotonic())
    during = []

    def copy_out(f, use):
        held.close()  # a newer picture arrives during the read
        during.append(frame.closed)
        return use(b"\0" * 32, 16)

    monkeypatch.setattr(wgc, "copy_out", copy_out)
    held.read(lambda buffer, row_length: None)
    assert during == [0] and frame.closed == 1


def test_a_picture_replaced_before_its_read_starts_says_so():
    frame = FakeFrame(4, 2)
    held = Held(frame, Size(4, 2), time.monotonic())
    held.close()
    with pytest.raises(Replaced):
        held.read(lambda buffer, row_length: None)
    assert frame.closed == 1


# Review round 2, fix 5: the real code paths, with made-up winrt modules in place of Windows' (so these run on any computer).

def fake_winrt(monkeypatch, modules):
    """Puts made-up modules in sys.modules for each dotted name given (and its parents), with the given attributes."""
    import sys
    import types

    for name, attributes in modules.items():
        parts = name.split(".")
        for i in range(1, len(parts) + 1):
            prefix = ".".join(parts[:i])
            if prefix not in modules and not isinstance(sys.modules.get(prefix), types.ModuleType):
                monkeypatch.setitem(sys.modules, prefix, types.ModuleType(prefix))
        module = types.ModuleType(name)
        for key, value in attributes.items():
            setattr(module, key, value)
        monkeypatch.setitem(sys.modules, name, module)


class Status:
    STARTED, COMPLETED, ERROR = 1, 2, 3


class RefusedCopy:
    """A copy Windows refused: its error code is a number, printed in decimal, as PyWinRT gives it."""

    def __init__(self):
        self.status, self.error_code, self.closed, self.completed = Status.ERROR, -2147024891, 0, None

    def close(self):
        self.closed += 1


def test_a_copy_refused_by_windows_raises_an_error_access_denied_recognises(monkeypatch):
    from leafpeek.platform.win import capture, wgc

    operation = RefusedCopy()
    fake_winrt(monkeypatch, {
        "winrt.windows.foundation": {"AsyncStatus": Status},
        "winrt.windows.graphics.imaging": {"BitmapBufferAccessMode": SimpleNamespace(READ=0),
                                           "SoftwareBitmap": SimpleNamespace(create_copy_from_surface_async=lambda surface: operation)},
    })
    with pytest.raises(OSError) as raised:
        wgc.copy_out(SimpleNamespace(surface=object()), lambda buffer, row_length: None)
    assert capture.access_denied(raised.value) and "0x80070005" in str(raised.value) and operation.closed == 1


def test_the_bitmap_is_released_even_when_closing_the_copy_fails(monkeypatch):
    from leafpeek.platform.win import wgc

    released = []

    class Done(RefusedCopy):
        def __init__(self):
            super().__init__()
            self.status = Status.COMPLETED

        def get_results(self):
            return SimpleNamespace(lock_buffer=lambda mode: (_ for _ in ()).throw(OSError("no buffer")),
                                   close=lambda: released.append("bitmap"))

        def close(self):
            raise OSError("the operation could not be closed")

    fake_winrt(monkeypatch, {
        "winrt.windows.foundation": {"AsyncStatus": Status},
        "winrt.windows.graphics.imaging": {"BitmapBufferAccessMode": SimpleNamespace(READ=0),
                                           "SoftwareBitmap": SimpleNamespace(create_copy_from_surface_async=lambda surface: Done())},
    })
    with pytest.raises(OSError):
        wgc.copy_out(SimpleNamespace(surface=object()), lambda buffer, row_length: None)
    assert released == ["bitmap"]


def starting(monkeypatch, refuse_session=True, failing_close=False):
    """Made-up winrt for WgcSession.__init__: the item, device and pool are made, then making the capture session fails
    with access denied. Returns what was closed."""
    closed = []

    class Closable:
        def __init__(self, name):
            self.name = name

        def close(self):
            closed.append(self.name)
            if failing_close:
                raise OSError(f"{self.name} could not be closed")

    class Pool(Closable):
        def create_capture_session(self, item):
            error = OSError("Access is denied.")
            error.winerror = -2147024891
            raise error

    item = SimpleNamespace(size=SimpleNamespace(width=1016, height=739))
    fake_winrt(monkeypatch, {
        "winrt.windows.foundation.metadata": {"ApiInformation": SimpleNamespace(is_property_present=lambda *a: True)},
        "winrt.windows.graphics.capture": {
            "Direct3D11CaptureFramePool": SimpleNamespace(create_free_threaded=lambda *a: Pool("pool"))},
        "winrt.windows.graphics.capture.interop": {"create_for_window": lambda handle: item},
        "winrt.windows.graphics.directx": {"DirectXPixelFormat": SimpleNamespace(B8_G8_R8_A8_UINT_NORMALIZED=87)},
        "winrt.windows.graphics.directx.direct3d11.interop": {"create_direct3d11_device": lambda: Closable("device")},
    })
    return closed


def test_starting_a_session_that_fails_part_way_releases_what_it_made_and_raises_the_start_up_error(monkeypatch):
    from leafpeek.platform.win import capture
    from leafpeek.platform.win.wgc import WgcSession

    closed = starting(monkeypatch)
    with pytest.raises(OSError) as raised:
        WgcSession(1234)
    assert sorted(closed) == ["device", "pool"] and capture.access_denied(raised.value)


def test_a_clean_up_that_fails_does_not_hide_the_start_up_error(monkeypatch):
    from leafpeek.platform.win import capture
    from leafpeek.platform.win.wgc import WgcSession

    closed = starting(monkeypatch, failing_close=True)
    with pytest.raises(OSError) as raised:
        WgcSession(1234)
    assert "Access is denied" in str(raised.value) and capture.access_denied(raised.value)
    assert sorted(closed) == ["device", "pool"]  # each still tried
