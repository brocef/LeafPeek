"""`leafpeek overlay`: the overlay for a host that runs somewhere else (docs/displays.md).

With `--app ADDRESS` it asks `leafpeek browser-app` on another computer of the home network for its view and posts what the player
clicks to it (`AppSource`). Otherwise it reads views on standard input and writes what the player clicks on standard output, one
JSON object per line (`Lines`).
"""

from __future__ import annotations

import argparse
import logging
import sys
import threading
import time
from collections.abc import Callable, Iterable
from typing import Any, TextIO

from leafpeek import desktop
from leafpeek.frames import data
from leafpeek.host import logs
from leafpeek.host.screen import Screen
from leafpeek.overlay import Overlay, Shape
from leafpeek.platform import Platform
from leafpeek.tools.overlay_sources import AppSource, Lines, Source, app_address

log = logging.getLogger("leafpeek")
CLOSING_WITHIN = 6.0  # seconds `close` waits for a source that can be stopped; a safety net that logs, never a wait that is needed


class Connected:
    """An overlay whose host is somewhere else: its views come from a `Source`, and the player's messages go back through it. Given
    anything else, `views` are lines of JSON (standard input) and the messages are written to `out` as lines (`Lines`)."""

    def __init__(self, views: Source | Iterable[str], out: TextIO | None = None, platform: Platform | None = None, *,
                 opener: Callable[[desktop.Target, Callable[[str], object]], object] | None = None,
                 clock: Callable[[], float] = time.monotonic) -> None:
        self.source = views if isinstance(views, Source) else Lines(views, out)
        self._view: dict[str, Any] | None = None
        self._thread: threading.Thread | None = None
        self.handed: Callable[[dict[str, Any]], object] = lambda view: None  # called after each new view is kept (tests wait on it)
        # The core is elsewhere: the source's targets say where Configure and Open logs lead, and the last button closes only this overlay.
        self._screen = Screen(self.source.send, data.leafpeek_folder() / "overlay.json", targets=self.source.targets(), opener=opener,
                              clock=clock)
        self.source.report = self._screen.report
        self.overlay = Overlay(self._draw, platform=platform, picture=lambda: self._view["picture"] if self._view else None)
        # The canvas's own widths, and the mouse read here, on the game's computer: neither comes from the host.
        self._screen.measure, self._screen.pointer = self.overlay.measure, self.overlay.pointer

    def _keep(self, view: dict[str, Any]) -> None:
        self._view = view
        self.handed(view)

    def _draw(self) -> list[Shape]:
        view = self.source.drawable(self._view)
        return self._screen.shapes(view, notices=self.source.notices()) if view else []

    def read(self) -> None:
        """Keeps the newest view, until there are no more (or the source is closed), on the caller's thread."""
        self.source.run(self._keep)

    def start(self) -> None:
        """Reads the views on a thread of its own."""
        self._thread = threading.Thread(target=self.read, name="overlay-views", daemon=True)
        self._thread.start()

    def close(self) -> None:
        """Asks the source to stop, and waits for it where it can be stopped (standard input cannot be cut off)."""
        self.source.close()
        if self._thread is not None and self.source.stops:
            self._thread.join(CLOSING_WITHIN)
            if self._thread.is_alive():
                log.warning("the overlay's connection did not end within %g seconds of closing", CLOSING_WITHIN)

    def run(self) -> None:
        """Until the views end or the player shuts it down. Meanwhile what is logged is in `<data folder>/logs/overlay.log`, with the
        logs' default sizes (the overlay has no settings of its own), since the core's log is on the computer that runs the core."""
        detach = logs.attach(logs.LogFile(data.data_folder() / "logs" / "overlay.log", *logs.sizes({})))
        log.info("%s", logs.started_line("LeafPeek's overlay"))
        try:
            self.start()
            self.overlay.run(until=lambda: self.source.ended or self._screen.shut_down)
        finally:
            self.close()
            log.info("LeafPeek's overlay ended")
            detach()


def _arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--app", metavar="ADDRESS", help="the address browser-app printed on another computer, such as "
                        "http://192.168.1.20:8770; without it, views come on standard input")


def _run(args: argparse.Namespace) -> int:
    if args.app is not None:
        try:
            address = app_address(args.app)  # first: nothing is made or opened for an address that is refused
        except ValueError as refused:
            print(refused, file=sys.stderr)
            return 1
    try:
        if args.app is not None:
            Connected(AppSource(address)).run()
        else:
            Connected(sys.stdin, sys.stdout).run()
    except RuntimeError as error:
        print(error, file=sys.stderr)
        return 1
    return 0


COMMAND = ("overlay", "Show on top of the game what LeafPeek elsewhere reads: from browser-app with --app, otherwise on standard input",
           _arguments, _run)
