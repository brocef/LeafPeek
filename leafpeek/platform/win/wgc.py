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
from leafpeek.platform.win.session import Replaced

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

    def arrived(self, frame: Any) -> None:
        now = self._clock()
        content = frame.content_size
        size = Size(int(content.width), int(content.height))
        if size != self.pool_size:
            self.pool_size = size
            frame.close()
            self._recreate(size)
            return
        held = Held(frame, size, now)
        with self.changed:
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
        with self.changed:
            old, self.newest = self.newest, None
            self.changed.notify_all()
        if old is not None:
            old.close()


def copy_out(frame: Any, use: Callable[[Any, int], np.ndarray]) -> np.ndarray:
    """Copies the picture into ordinary memory and calls `use(buffer, row_length)` on it; no view of Windows' memory is
    kept after it returns."""
    from winrt.windows.foundation import AsyncStatus
    from winrt.windows.graphics.imaging import BitmapBufferAccessMode, SoftwareBitmap

    operation = SoftwareBitmap.create_copy_from_surface_async(frame.surface)
    done = threading.Event()
    operation.completed = lambda *_: done.set()
    if operation.status == AsyncStatus.STARTED and not done.wait(COPY_WAIT):
        operation.cancel()
        raise TimeoutError(f"copying the picture took more than {COPY_WAIT:g} seconds")
    if operation.status != AsyncStatus.COMPLETED:
        raise OSError(f"copying the picture failed ({operation.error_code})")
    bitmap = operation.get_results()
    try:
        buffer = bitmap.lock_buffer(BitmapBufferAccessMode.READ)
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
    finally:
        bitmap.close()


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
        self._stopped = False
        self._stop_lock = threading.Lock()
        self._session.start_capture()

    @property
    def last_arrival(self) -> float | None:
        return self._newest.last_arrival

    def newest_after(self, since: float, timeout: float) -> Held | None:
        return self._newest.newest_after(since, timeout)

    def _on_arrived(self, pool: Any, _: Any) -> None:
        try:
            frame = pool.try_get_next_frame()
            if frame is not None:
                self._newest.arrived(frame)
        except Exception as error:  # noqa: BLE001 - kept for the next grab to report
            self.error = str(error) or type(error).__name__

    def _on_closed(self, *_: Any) -> None:
        self.item_closed = True

    def _recreate(self, size: Size) -> None:
        from winrt.windows.graphics import SizeInt32

        self._pool.recreate(self._device, self._format, BUFFERS, SizeInt32(size.width, size.height))

    def stop(self) -> None:
        """Stops the capture and frees the frame pool. It has finished stopping when this returns."""
        with self._stop_lock:
            if self._stopped:
                return
            self._stopped = True
        try:
            self._pool.remove_frame_arrived(self._arrived_token)
            self._item.remove_closed(self._closed_token)
        finally:
            self._session.close()
            self._pool.close()
            self._newest.drop()
