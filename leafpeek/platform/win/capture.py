"""Taking pictures of the game's window on Windows (spec decisions 1 to 4; design section 5.3a).

`WinFrameSource` keeps one Windows.Graphics.Capture session per window (`wgc.py`) and turns its newest picture into a
`Frame`. Everything here except the default session factory and window lookup is plain logic, tested on any computer with a
fake session.

**Which picture a grab returns** (spec decision 1, the second rule, chosen by plan step 1): Windows sends a picture only when
the window's contents change, so a window that does not change gets none. The newest picture is returned whatever its age,
as long as it arrived after the window last changed size or position and the session reports no error. A session with no
picture for 10 seconds is stopped and started again once, since a new session always sends a first picture.

**Size** (spec decision 3): the picture must be the size of the window's frame as the Desktop Window Manager reports it. A
picture of another size (a size change under way, or Windows enlarging a program that is not scaling-aware) is never
resized: the grab waits for one of the right size, and otherwise fails naming both sizes.
"""

from __future__ import annotations

import threading
import time
from collections.abc import Callable
from typing import Any

import numpy as np

from leafpeek.platform.base import CaptureReason, CaptureResult, Frame, FrameSource, GameWindow, Rect, Size
from leafpeek.platform.win import windows
from leafpeek.platform.win.session import ACCESS_DENIED, Picture, Replaced, Session, code_text  # noqa: F401 - Replaced is part of this module's interface

SILENCE = 10.0  # seconds without a picture after which a session is started again, once
CLOSE_WAIT = 0.8  # the most close() waits for the session to stop, so that it returns within a second
_SLICE = 0.05  # how long one wait for a picture lasts before the source looks at its closed flag again


def drawing_offset(inside: Rect, frame: Rect) -> tuple[int, int]:
    """Where the drawing area starts inside a picture of the window's frame: the inside's screen position minus the
    frame's. In full screen both are the same (0, 0); in a window the title bar and border are cut off this way."""
    return int(round(inside.x - frame.x)), int(round(inside.y - frame.y))


def cut(buffer: Any, row_length: int, size: Size, offset: tuple[int, int], drawing: Size) -> np.ndarray:
    """The drawing area of a picture in Windows' memory, as a new blue-green-red array that owns its memory. Rows are
    `row_length` bytes apart, which may be more than the width times 4."""
    across, down = offset
    rows = np.frombuffer(buffer, dtype=np.uint8, count=row_length * size.height).reshape(size.height, row_length)
    area = rows[down:down + drawing.height, across * 4:(across + drawing.width) * 4]
    pixels = np.array(area.reshape(drawing.height, drawing.width, 4)[:, :, :3], dtype=np.uint8, order="C", copy=True)
    del rows, area  # no view into Windows' memory may outlive the call
    return pixels


def size_problem(picture: Size, frame: Rect) -> str | None:
    """Why a picture cannot be used as it is, or None: it must have the frame's size."""
    expected = Size(int(round(frame.width)), int(round(frame.height)))
    if picture == expected:
        return None
    return f"the picture is {picture.width} × {picture.height}, but the window's frame is {expected.width} × {expected.height}"


def access_denied(error: BaseException) -> bool:
    """Whether Windows refused capture, for example through its privacy setting for screen capture."""
    text = str(error).lower()
    code = getattr(error, "winerror", None)
    if code is None:
        code = getattr(error, "hresult", None)  # some Windows Runtime errors carry the code only so
    return isinstance(error, PermissionError) or "access is denied" in text or "access denied" in text \
        or code_text(ACCESS_DENIED).lower() in text or (code is not None and int(code) & 0xFFFFFFFF == ACCESS_DENIED)


PERMISSION_DETAIL = ("Windows refused screen capture; check Settings › Privacy & security › Screen capture (or Screenshots) "
                     "and allow desktop apps to capture the screen")


def _default_session(handle: int) -> Session:
    from leafpeek.platform.win.wgc import WgcSession

    return WgcSession(handle)


class WinFrameSource(FrameSource):
    """`session_factory(handle)` starts a capture session for a window; `look(handle)` says what Windows says about the
    window now (`windows.Seen`, or None). Both are for tests; by default they are Windows' own."""

    sees_through_other_windows = True  # Windows.Graphics.Capture pictures the window alone

    def __init__(self, session_factory: Callable[[int], Session] | None = None,
                 look: Callable[[int], windows.Seen | None] | None = None) -> None:
        self._factory = session_factory or _default_session
        self._look = look or windows.WinWindowFinder().look
        self._closed = threading.Event()
        self._lock = threading.Lock()  # the fields below; held only briefly, so close() never waits on a session
        self._starting = threading.Lock()  # one grab at a time starts or restarts the session
        self._session: Session | None = None
        self._handle: int | None = None
        self._geometry: tuple[Rect, Rect | None] | None = None
        self._seen_at = 0.0  # when the window was last seen with its current geometry
        self._changed_at = 0.0  # no picture that arrived before this is used
        self._restarted = False  # a silent session has already been started again

    def grab(self, window: GameWindow, timeout: float) -> CaptureResult:
        if self._closed.is_set():
            return CaptureResult.failed(CaptureReason.FAILED, "the frame source is closed")
        deadline = time.monotonic() + timeout
        try:
            seen = self._look(window.id)
        except OSError as error:  # the window could not be measured in physical pixels
            return CaptureResult.failed(CaptureReason.FAILED, str(error))
        found = windows.reason(seen, window.owner)
        if found is not None:
            return self._no_picture(window.id, found)
        self._note_geometry(window.id, seen)
        try:
            session = self._session_for(window.id)
        except Exception as error:  # noqa: BLE001 - any failure to start is reported with Windows' message
            if access_denied(error):
                return CaptureResult.failed(CaptureReason.PERMISSION_MISSING, PERMISSION_DETAIL)
            return CaptureResult.failed(CaptureReason.FAILED, f"could not start capturing the window: {error}")
        if session is None:
            return CaptureResult.failed(CaptureReason.FAILED, "the frame source is closed")
        frame_rect = seen.frame or seen.inside
        problem, since = None, self._changed_at
        while not self._closed.is_set():
            if session.error is not None:
                reason = CaptureReason.PERMISSION_MISSING if access_denied(RuntimeError(session.error)) else CaptureReason.FAILED
                self._drop(session)
                return CaptureResult.failed(reason, PERMISSION_DETAIL if reason is CaptureReason.PERMISSION_MISSING else session.error)
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                break
            picture = session.newest_after(since, min(_SLICE, remaining))
            if picture is None:
                continue
            problem = size_problem(picture.size, frame_rect)
            if problem is not None:
                since = picture.arrived  # wait for a later picture of the right size
                continue
            try:
                return self._frame(picture, seen, frame_rect, session)
            except Replaced:
                since = picture.arrived
        if self._closed.is_set():
            return CaptureResult.failed(CaptureReason.FAILED, "the frame source is closed")
        try:
            found = windows.reason(self._look(window.id), window.owner)  # the window may have closed or been minimized meanwhile
        except OSError as error:
            return CaptureResult.failed(CaptureReason.FAILED, str(error))
        if found is not None:
            return self._no_picture(window.id, found)
        if problem is not None:
            return CaptureResult.failed(CaptureReason.FAILED, problem)
        return CaptureResult.failed(CaptureReason.TIMED_OUT, f"no picture of the window arrived within {timeout:g} seconds")

    def _frame(self, picture: Picture, seen: windows.Seen, frame_rect: Rect, session: Session) -> CaptureResult:
        current = windows.window_from(seen)
        offset = drawing_offset(seen.inside, frame_rect)
        try:
            pixels = picture.read(lambda buffer, row_length: cut(buffer, row_length, picture.size, offset, current.drawing))
        except Replaced:
            raise
        except Exception as error:  # noqa: BLE001
            if access_denied(error):
                self._drop(session)
                return CaptureResult.failed(CaptureReason.PERMISSION_MISSING, PERMISSION_DETAIL)
            return CaptureResult.failed(CaptureReason.FAILED, f"could not copy the picture: {error}")
        return CaptureResult.of(Frame(pixels=pixels, time=picture.arrived, window=current))

    def _no_picture(self, handle: int, found: tuple[CaptureReason, str]) -> CaptureResult:
        """A grab that ends with a reason (gone, minimized, hidden, off screen). No picture from before it is used later: one
        from before a minimize must not come back as new after the restore. A window that is gone has its session dropped."""
        with self._lock:
            self._changed_at = max(self._changed_at, time.monotonic())
            session = self._session if found[0] is CaptureReason.WINDOW_GONE and self._handle == handle else None
        if session is not None:
            self._drop(session)
        return CaptureResult.failed(*found)

    def _note_geometry(self, handle: int, seen: windows.Seen) -> None:
        """Pictures from before the window last changed size or position are not used. A change is noticed only at a grab,
        so it happened after the previous geometry was last seen; pictures from after that are kept (a picture of the
        wrong size is refused by its size anyway)."""
        geometry, now = (seen.inside, seen.frame), time.monotonic()
        with self._lock:
            if handle == self._handle and geometry != self._geometry:
                self._changed_at = max(self._changed_at, self._seen_at)
            self._geometry, self._seen_at = geometry, now

    def _session_for(self, handle: int) -> Session | None:
        """The running session for the window, started (or started again) if need be. One grab at a time does this, so two
        grabs at once never both start a session."""
        with self._starting:
            return self._start_if_needed(handle)

    def _start_if_needed(self, handle: int) -> Session | None:
        with self._lock:
            old = self._session
            if old is not None and old.last_arrival is not None:
                self._restarted = False  # it has sent a picture: a later silence may start it again, once
            stale = old is not None and (self._handle != handle or old.item_closed)
            silent = old is not None and not stale and not self._restarted and \
                time.monotonic() - (old.last_arrival or old.started) > SILENCE
            if old is not None and not stale and not silent:
                return old
            self._session = None
        if old is not None:
            old.stop()  # finished stopping before the next one starts
        if self._handle != handle:
            with self._lock:
                self._changed_at = 0.0
        new = self._factory(handle)
        with self._lock:
            if self._closed.is_set():
                closed = True
            else:
                closed = False
                self._session, self._handle, self._restarted = new, handle, silent
        if closed:
            new.stop()
            return None
        return new

    def _drop(self, session: Session) -> None:
        with self._lock:
            if self._session is session:
                self._session = None
        session.stop()

    def close(self) -> None:
        """Wakes any waiting grab, which then fails ("the frame source is closed"), and stops the session, waiting at most
        0.8 seconds for it so that this returns within a second."""
        self._closed.set()
        with self._lock:
            session, self._session = self._session, None
        if session is None:
            return
        stopping = threading.Thread(target=session.stop, name="leafpeek-win-capture-stop", daemon=True)
        stopping.start()
        stopping.join(CLOSE_WAIT)
