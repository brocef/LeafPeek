"""One Windows.Graphics.Capture session of one window, through PyWinRT (spec decision 1; design section 5.3a).

Windows.Graphics.Capture pictures a window alone, at its own size, and sees through windows on top of it. A session fills a
small "frame pool" of picture buffers on the graphics card. This module keeps only the newest picture, on the card, closing
the one it replaces, and copies a picture into ordinary memory only when a grab asks for it.

Found in plan step 1 (2026-12-12, Windows 11 build 26300):

- `create_for_window` makes the capture item from the window handle; PyWinRT's `create_direct3d11_device()` makes the
  Direct3D 11 device the frame pool needs.
- Windows sends a picture only when the window's contents change; a new session always sends a first one.
- Copying through `SoftwareBitmap.create_copy_from_surface_async` takes about 21 ms at 2560 x 1440. The bitmap's memory is
  Windows'; PyWinRT refuses to release it while a view of it is still held, so `read` lets no view outlive the call.
- Stopping a session takes a few milliseconds; a session must have finished stopping before the next one starts.

Only these Windows Runtime classes are used: GraphicsCaptureItem, GraphicsCaptureSession, Direct3D11CaptureFramePool,
Direct3D11CaptureFrame, the Direct3D 11 interop, SoftwareBitmap and ApiInformation. `winrt` is imported only inside
functions, so this module imports on any computer.
"""

from __future__ import annotations

import threading
import time
from collections.abc import Callable
from typing import Any

import numpy as np

from leafpeek.platform.base import Size
from leafpeek.platform.win.session import Replaced, code_text, described

BUFFERS = 2  # the frame pool's buffers: the newest picture held, and one for Windows to fill
SESSION_TYPE = "Windows.Graphics.Capture.GraphicsCaptureSession"
COPY_WAIT = 2.0  # the most a copy into ordinary memory may take


class Held:
    """A picture held from the frame pool. Closing it gives its buffer back to Windows; if it is being read just then, it is
    closed when the read ends, so a read never sees its buffer taken away."""

    def __init__(self, frame: Any, size: Size, arrived: float) -> None:
        self.frame, self.size, self.arrived = frame, size, arrived
        self._lock = threading.Lock()
        self._readers = 0
        self._closing = False

    def close(self) -> None:
        with self._lock:
            self._closing = True
            if self._readers:
                return
        self.frame.close()

    def read(self, use: Callable[[Any, int], np.ndarray]) -> np.ndarray:
        with self._lock:
            if self._closing:
                raise Replaced("the picture was replaced before it could be read")
            self._readers += 1
        try:
            return copy_out(self.frame, use)
        finally:
            with self._lock:
                self._readers -= 1
                close = self._closing and not self._readers
            if close:
                self.frame.close()


class Newest:
    """What the frame pool's `FrameArrived` handler does, kept apart from Windows so that tests give it fakes: keeps the
    newest picture and closes the one it replaces; when a picture's size differs from the size the pool was made with, it
    makes the pool again at the new size and drops that picture, so the next fills a buffer of the right size."""

    def __init__(self, size: Size, recreate: Callable[[Size], None], clock: Callable[[], float] = time.monotonic) -> None:
        self.pool_size, self._recreate, self._clock = size, recreate, clock
        self.changed = threading.Condition()
        self.newest: Held | None = None
        self.last_arrival: float | None = None
        self._arriving = threading.Lock()  # one picture at a time, even if Windows calls from two threads
        self._dropped = False  # after drop(), nothing more is published

    def arrived(self, frame: Any) -> None:
        with self._arriving:
            now = self._clock()
            content = frame.content_size
            size = Size(int(content.width), int(content.height))
            with self.changed:
                dropped = self._dropped
            if dropped:
                frame.close()
                return
            if size != self.pool_size:
                # The window's size changed: the held picture has the old size, and so may pictures still on their way
                # from buffers of the old size. None of them is published; the pool is made again at the new size.
                self.pool_size = size
                frame.close()
                with self.changed:
                    old, self.newest = self.newest, None
                if old is not None:
                    old.close()
                self._recreate(size)
                return
            held = Held(frame, size, now)
            with self.changed:
                if self._dropped:  # dropped while this picture was being looked at
                    old, held = held, None
                else:
                    old, self.newest, self.last_arrival = self.newest, held, now
                    self.changed.notify_all()
            if old is not None:
                old.close()

    def newest_after(self, since: float, timeout: float) -> Held | None:
        with self.changed:
            self.changed.wait_for(lambda: self.newest is not None and self.newest.arrived > since, timeout)
            newest = self.newest
        return newest if newest is not None and newest.arrived > since else None

    def drop(self) -> None:
        """Gives the held picture back, and publishes none that arrives later."""
        with self.changed:
            old, self.newest, self._dropped = self.newest, None, True
            self.changed.notify_all()
        if old is not None:
            old.close()


def copy_out(frame: Any, use: Callable[[Any, int], np.ndarray]) -> np.ndarray:
    """Copies the picture into ordinary memory and calls `use(buffer, row_length)` on it; no view of Windows' memory is
    kept after it returns."""
    from winrt.windows.foundation import AsyncStatus
    from winrt.windows.graphics.imaging import BitmapBufferAccessMode, SoftwareBitmap

    operation = SoftwareBitmap.create_copy_from_surface_async(frame.surface)
    bitmap = None
    try:
        done = threading.Event()
        operation.completed = lambda *_: done.set()
        if operation.status == AsyncStatus.STARTED and not done.wait(COPY_WAIT):
            operation.cancel()
            raise TimeoutError(f"copying the picture took more than {COPY_WAIT:g} seconds")
        if operation.status != AsyncStatus.COMPLETED:
            raise copy_failed(operation.error_code)
        bitmap = operation.get_results()
        return _read(bitmap, use, BitmapBufferAccessMode.READ)
    finally:
        try:
            close = getattr(operation, "close", None)  # the operation's IAsyncInfo.Close, where PyWinRT offers it
            if close is not None:
                close()
        finally:
            if bitmap is not None:
                bitmap.close()  # released even if closing the operation failed


def copy_failed(error_code: Any) -> OSError:
    """The error for a copy that Windows refused or that failed. PyWinRT gives the code as a number (an `int` subclass,
    decimal when printed); it is kept as the error's `winerror` and written in Windows' form, so that access_denied()
    recognises 0x80070005."""
    code = int(error_code)
    error = OSError(f"copying the picture failed ({code_text(code)})")
    error.winerror = code
    return error


def _read(bitmap: Any, use: Callable[[Any, int], np.ndarray], read_mode: Any) -> np.ndarray:
    """Calls `use` on the bitmap's pixels; no view of them outlives the call."""
    buffer = bitmap.lock_buffer(read_mode)
    try:
        plane = buffer.get_plane_description(0)
        reference = buffer.create_reference()
        try:
            with memoryview(reference) as view:
                start = plane.start_index
                return use(view[start:start + plane.stride * plane.height], plane.stride)
        finally:
            reference.close()
    finally:
        buffer.close()


class WgcSession:
    """One running capture of one window (the `Session` that `capture.WinFrameSource` uses)."""

    def __init__(self, handle: int) -> None:
        from winrt.windows.foundation.metadata import ApiInformation
        from winrt.windows.graphics.capture import Direct3D11CaptureFramePool
        from winrt.windows.graphics.capture.interop import create_for_window
        from winrt.windows.graphics.directx import DirectXPixelFormat
        from winrt.windows.graphics.directx.direct3d11.interop import create_direct3d11_device

        self.started = time.monotonic()
        self.item_closed = False
        self.error: str | None = None
        self._format = DirectXPixelFormat.B8_G8_R8_A8_UINT_NORMALIZED
        self._stopped = False
        self._stop_lock = threading.Lock()
        self._item = self._device = self._pool = self._session = None
        self._closed_token = self._arrived_token = None
        self._newest: Newest | None = None
        try:
            self._item = create_for_window(handle)
            self._device = create_direct3d11_device()
            size = Size(int(self._item.size.width), int(self._item.size.height))
            self._pool = Direct3D11CaptureFramePool.create_free_threaded(self._device, self._format, BUFFERS, self._item.size)
            self._newest = Newest(size, self._recreate)
            self._session = self._pool.create_capture_session(self._item)
            self._session.is_cursor_capture_enabled = False
            if ApiInformation.is_property_present(SESSION_TYPE, "IsBorderRequired"):
                self._session.is_border_required = False  # no yellow border around the game while LeafPeek watches
            self._closed_token = self._item.add_closed(self._on_closed)
            self._arrived_token = self._pool.add_frame_arrived(self._on_arrived)
            self._session.start_capture()
        except BaseException:
            try:
                self.stop()  # whatever was made is released
            except Exception:  # noqa: BLE001 - the start-up error is the one reported, so access_denied() sees it
                pass
            raise

    @property
    def last_arrival(self) -> float | None:
        return self._newest.last_arrival if self._newest is not None else None

    def newest_after(self, since: float, timeout: float) -> Held | None:
        return self._newest.newest_after(since, timeout) if self._newest is not None else None

    def _on_arrived(self, pool: Any, _: Any) -> None:
        try:
            frame = pool.try_get_next_frame()
            if frame is not None:
                self._newest.arrived(frame)
        except Exception as error:  # noqa: BLE001 - kept, with its Windows error code, for the next grab to report
            self.error = described(error)

    def _on_closed(self, *_: Any) -> None:
        self.item_closed = True

    def _recreate(self, size: Size) -> None:
        from winrt.windows.graphics import SizeInt32

        self._pool.recreate(self._device, self._format, BUFFERS, SizeInt32(size.width, size.height))

    def stop(self) -> None:
        """Stops the capture and frees the frame pool, the device and the held picture. It has finished stopping when this
        returns. Each step is tried even if one before it fails; the first failure is raised at the end. Also used to
        release what was made when starting fails part way."""
        with self._stop_lock:
            if self._stopped:
                return
            self._stopped = True
        steps = [
            lambda: self._arrived_token is not None and self._pool.remove_frame_arrived(self._arrived_token),
            lambda: self._closed_token is not None and self._item.remove_closed(self._closed_token),
            lambda: self._session is not None and self._session.close(),
            lambda: self._newest is not None and self._newest.drop(),  # after the session: nothing more is published
            lambda: self._pool is not None and self._pool.close(),
            lambda: self._device is not None and self._device.close(),  # the item has nothing to close
        ]
        first: BaseException | None = None
        for step in steps:
            try:
                step()
            except Exception as error:  # noqa: BLE001 - the rest must still be released
                first = first or error
        if first is not None:
            raise first
