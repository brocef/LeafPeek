"""`leafpeek overlay`: the overlay for a host that runs somewhere else (docs/displays.md).

It reads views on standard input and writes what the player clicks on standard output, one JSON object per line.
"""

from __future__ import annotations

import argparse
import contextlib
import json
import logging
import sys
import threading
import time
from collections.abc import Callable, Iterable
from typing import Any, TextIO

from leafpeek.frames import data
from leafpeek.host import logs
from leafpeek.host.placing import bare, place
from leafpeek.host.screen import Screen
from leafpeek.host.targets import RemoteTargets
from leafpeek.overlay import Overlay, Shape
from leafpeek.platform import Platform
from leafpeek.platform.base import GameWindow

log = logging.getLogger("leafpeek")
SETTLES = 2.0  # seconds in which a picture of another size than the window's may still come to fit, before the player is told


class Connected:
    """An overlay whose host is at the other end of two streams of lines."""

    def __init__(self, views: Iterable[str], out: TextIO, platform: Platform | None = None, clock: Callable[[], float] = time.monotonic) -> None:
        self._views, self._out = views, out
        self._view: dict[str, Any] | None = None  # the newest, set by the thread that reads them
        self._drawn: dict[str, Any] | None = None  # the one that the drawing under way shows
        self._notice = ""  # why its picture has no place, once that is to be told
        self._clock = clock
        self._settling: float | None = None  # since when the pictures have had another size than the window
        self._logged = False  # whether that was logged
        self._ended = False
        # The core is elsewhere: the settings window's Configure and Open logs say so, and its last button closes only this overlay.
        self._screen = Screen(self._send, data.leafpeek_folder() / "overlay.json", targets=RemoteTargets(), clock=clock)
        self.overlay = Overlay(self._draw, platform=platform, place=self._place)
        # The canvas's own widths, and the mouse read here, on the game's computer: neither comes from the host.
        self._screen.measure, self._screen.pointer = self.overlay.measure, self.overlay.pointer

    def _send(self, message: Any) -> None:
        print(json.dumps(message), file=self._out, flush=True)

    def _place(self, window: GameWindow, scale: float | None) -> GameWindow:
        """Before each drawing: takes the newest view, and says where its picture lies on the screen (`leafpeek.host.placing`)."""
        view = self._drawn = self._view  # once for the place and the shapes: a newer one can come between them
        if view is None:
            return window
        placed = place(window, scale, view)
        self._notice = placed.notice
        if placed.notice:
            self._drawn = bare(view, window, scale)
        if not placed.settling:
            self._settling, self._logged = None, False
            return placed.window
        now = self._clock()
        self._settling = now if self._settling is None else self._settling
        if now - self._settling < SETTLES:
            self._notice = ""
        elif not self._logged:  # one line from a player's log then tells what is wrong
            self._logged = True
            frame = f"{window.frame.width:g}×{window.frame.height:g}" if window.frame is not None else "not known"
            log.info("the shared picture does not fit the game's window: the picture is %d×%d, the window with its title bar %s, and the screen's scale %s",
                     *view["picture"], frame, f"{scale:g}" if scale is not None else "not known")
        return placed.window

    def _draw(self) -> list[Shape]:
        return self._screen.shapes(self._drawn, self._notice) if self._drawn else []

    def read(self) -> None:
        """Keeps the newest view, until there are no more."""
        try:
            for line in self._views:
                self._view = json.loads(line)
        finally:
            self._ended = True

    def run(self) -> None:
        """Until the views end or the player shuts it down. Meanwhile what is logged is in `<data folder>/logs/overlay.log`, with the
        logs' default sizes (the overlay has no settings of its own), since the core's log is on the computer that runs the core."""
        detach = logs.attach(logs.LogFile(data.data_folder() / "logs" / "overlay.log", *logs.sizes({})))
        log.info("%s", logs.started_line("LeafPeek's overlay"))
        try:
            threading.Thread(target=self.read, daemon=True).start()
            self.overlay.run(until=lambda: self._ended or self._screen.shut_down)
            if not self._ended:  # else the program at the other end stopped, and nobody reads what is written
                with contextlib.suppress(OSError):
                    self._screen.leave()
        finally:
            log.info("LeafPeek's overlay ended")
            detach()


def _run(args: argparse.Namespace) -> int:
    try:
        Connected(sys.stdin, sys.stdout).run()
    except RuntimeError as error:
        print(error, file=sys.stderr)
        return 1
    return 0


COMMAND = ("overlay", "Show on top of the game what a host somewhere else sends on standard input", lambda parser: None, _run)
