"""Lines logged before the core's log opens: kept, so that the log can start with them (the spec's start-up order).

`leafpeek run` and `leafpeek host-process` call `hold()` before they make the `Host`, since making it already logs (a plugin that
cannot be used, a settings file with a problem). `Host.start` calls `release()` with the handler of the core's log, which then gets
every kept line after its own first lines. Kept lines were already printed on standard error, so they are not printed there again.
A line marked `printed` (a log's failure notice, printed when it happened) is kept but not echoed.
"""

from __future__ import annotations

import logging
import sys
import threading

KEPT = 1000  # lines kept at most; later ones are only printed
_lock = threading.Lock()
_held: _Held | None = None


class _Held(logging.Handler):
    def __init__(self, echo: bool) -> None:
        super().__init__()
        self.echo, self.records = echo, []

    def emit(self, record: logging.LogRecord) -> None:
        if len(self.records) < KEPT:
            self.records.append(record)
        if self.echo and not getattr(record, "printed", False):  # a line already printed (logs' failure notice) is not printed again
            try:
                print(self.format(record), file=sys.stderr, flush=True)
            except Exception:
                self.handleError(record)


def hold(echo: bool = True) -> None:
    """Keeps what is logged to the `leafpeek` logger from now until `release()`. With `echo`, each line is also printed on standard
    error at once, as Python prints a warning when nothing else does; without it (when the logging already prints to standard error,
    as `leafpeek host-process`'s does), it is only kept."""
    global _held
    with _lock:
        if _held is None:
            _held = _Held(echo)
            logging.getLogger("leafpeek").addHandler(_held)


def release(handler: logging.Handler | None) -> None:
    """Stops keeping, and gives what was kept to `handler` (or drops it when there is none). Nothing happens when nothing is held."""
    global _held
    with _lock:
        held, _held = _held, None
        if held is None:
            return
        logging.getLogger("leafpeek").removeHandler(held)
    if handler is not None:
        with held.lock:  # a line logged on another thread just before it was taken off is finished first
            records = list(held.records)
        for record in records:
            handler.handle(record)
