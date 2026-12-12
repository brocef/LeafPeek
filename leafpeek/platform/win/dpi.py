"""Display scaling on Windows (spec decision 3).

A program that has not told Windows it handles display scaling is told shrunken sizes and is shown enlarged. LeafPeek must
see the game's own pixels, so:

- `set_process_awareness()` makes the whole process per-monitor-v2 aware. Only LeafPeek's own commands call it, through
  `leafpeek.platform.prepare_process()` in `leafpeek.cli.main()`; a program that embeds LeafPeek keeps its own setting.
- `physical_pixels()` makes the calling thread per-monitor-v2 aware for the calls inside it and then puts the thread's
  setting back, so the finder and the frame source measure in physical pixels whatever the process chose.
"""

from __future__ import annotations

import contextlib
import logging
from collections.abc import Callable, Iterator

log = logging.getLogger("leafpeek.platform.win")
_told = [False]  # the failure of the process setting is logged once
_told_restore = [False]  # and so is a failure to put a thread's setting back


def _set_process() -> bool:
    from leafpeek.platform.win import _system

    return bool(_system.user32().SetProcessDpiAwarenessContext(_system.PER_MONITOR_AWARE_V2))


def set_process_awareness(setter: Callable[[], bool] | None = None) -> bool:
    """Makes the process per-monitor-v2 aware; whether Windows accepted it. Windows accepts this only once, before the
    process makes its first window, so a refusal is not an error: it is logged once, at debug level."""
    try:
        done = bool((setter or _set_process)())
        reason = "Windows refused it"
    except Exception as error:  # noqa: BLE001 - any failure leaves the process as it was, which is not an error
        done, reason = False, str(error)
    if not done and not _told[0]:
        _told[0] = True
        log.debug("the process's display scaling awareness was not set (%s); each call that measures windows sets its own", reason)
    return done


@contextlib.contextmanager
def physical_pixels(setter: Callable[[int], int | None] | None = None) -> Iterator[None]:
    """For the calls inside it, every window size and position this thread is told is in physical pixels. If Windows
    refuses, nothing is measured: an OSError is raised rather than sizes in other units. If putting the thread's setting
    back fails, that is logged (once) and the measurement still stands. `setter` is for tests (SetThreadDpiAwarenessContext)."""
    if setter is None:
        from leafpeek.platform.win import _system

        setter = _system.user32().SetThreadDpiAwarenessContext
        aware = _system.PER_MONITOR_AWARE_V2
    else:
        aware = -4
    previous = setter(aware)
    if not previous:
        raise OSError("Windows refused to measure windows in physical pixels (SetThreadDpiAwarenessContext failed)")
    try:
        yield
    finally:
        if not setter(previous) and not _told_restore[0]:
            _told_restore[0] = True
            log.warning("the thread's display scaling awareness could not be put back after measuring the game's window")
