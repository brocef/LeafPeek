"""`leafpeek run`: reads the running game, runs the plugins, and shows on top of the game what they draw (design section 12.5)."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Callable

from leafpeek.engine.inputs import LocalCapture
from leafpeek.frames import data
from leafpeek.frames.clips import Clips
from leafpeek.host.diagnostics import Watcher
from leafpeek.host.host import Host
from leafpeek.host.screen import Screen
from leafpeek.overlay import Overlay


def _arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--record", action="store_true", help="also record everything until it stops (about 300 MB a minute)")
    parser.add_argument("--page", action="store_true", help=f"also show the plugins on a web page on this computer, http://127.0.0.1:{PAGE_PORT}")


PAGE_PORT = 8770


def play(record: bool = False, started: Callable[[Host], object] = lambda host: None) -> int:
    """Runs everything until Ctrl+C, or the overlay's button for shutting down. `started` is called with the running host, for more displays. Returns an exit code."""
    leafpeek, folder, clips = data.leafpeek_folder(), data.data_folder(), Clips(LocalCapture())
    host = Host(clips, folder, [leafpeek / "plugins"])
    watcher, screen = Watcher(host.engine, clips, record), Screen(host.send, leafpeek / "overlay.json", clips.capture)
    try:
        overlay = Overlay(lambda: screen.shapes(host.view(), watcher.notice))
        host.start()
    except (PermissionError, RuntimeError) as error:
        print(error, file=sys.stderr)
        return 1
    print(f"Running with {', '.join(p['title'] for p in host.view()['plugins'])}. Ctrl+C, or Shut down at the top of the game, stops it.")
    try:
        started(host)
        overlay.run(until=lambda: watcher.step() or screen.shut_down)  # a step answers None
    finally:
        host.stop()
    return 0


def _run(args: argparse.Namespace) -> int:
    if not args.page:
        return play(args.record)
    from leafpeek.host.web_page import serve

    def started(host: Host) -> None:
        serve(host, PAGE_PORT)  # which says where
    return play(args.record, started)


COMMAND = ("run", "Read the running game, and show on top of it what the plugins draw", _arguments, _run)
