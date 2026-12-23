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
from collections.abc import Iterable
from typing import Any, TextIO

from leafpeek.frames import data
from leafpeek.host import logs
from leafpeek.host.screen import Screen
from leafpeek.host.targets import RemoteTargets
from leafpeek.overlay import Overlay, Shape
from leafpeek.platform import Platform

log = logging.getLogger("leafpeek")


class Connected:
    """An overlay whose host is at the other end of two streams of lines."""

    def __init__(self, views: Iterable[str], out: TextIO, platform: Platform | None = None) -> None:
        self._views, self._out = views, out
        self._view: dict[str, Any] | None = None
        self._ended = False
        # The core is elsewhere: the settings window's Configure and Open logs say so, and its last button closes only this overlay.
        self._screen = Screen(self._send, data.leafpeek_folder() / "overlay.json", targets=RemoteTargets())
        self.overlay = Overlay(self._draw, platform=platform, picture=lambda: self._view["picture"] if self._view else None)
        # The canvas's own widths, and the mouse read here, on the game's computer: neither comes from the host.
        self._screen.measure, self._screen.pointer = self.overlay.measure, self.overlay.pointer

    def _send(self, message: Any) -> None:
        print(json.dumps(message), file=self._out, flush=True)

    def _draw(self) -> list[Shape]:
        return self._screen.shapes(self._view) if self._view else []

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
