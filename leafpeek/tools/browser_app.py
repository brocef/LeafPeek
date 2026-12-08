"""`leafpeek browser-app`: LeafPeek with its plugins, reading the game from `leafpeek browser-share`, shown on a page on this computer.

It reads the pictures as a browser sends them (`Host(browser=True)`) and draws no overlay. It can be stopped and started again as
often as needed while the game stays shared. Its plugins are the owner's (`<LeafPeek folder>/plugins` and the built-in ones), but everything
they and the host write goes to `<data folder>/browser-app`, so the records of `leafpeek run` are never written from a browser's pictures.
"""

from __future__ import annotations

import argparse
import signal
import threading
from pathlib import Path

from leafpeek.frames import data
from leafpeek.host.host import Host
from leafpeek.host.web_page import serve
from leafpeek.tools.browser_share import PORT, SharedInput


def _arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--port", type=int, default=8770, help="the port of the plugins' page on this computer (default 8770)")
    parser.add_argument("--share", default=f"127.0.0.1:{PORT}", help=f"where leafpeek browser-share runs (default 127.0.0.1:{PORT})")


def host_for(data_folder: Path, leafpeek_folder: Path, share: str) -> Host:
    """The host of `browser-app`: reading the share's pictures as a browser's, writing only in `data_folder / "browser-app"` (its
    settings too, as a server's player would), with the player's own plugins from the LeafPeek folder."""
    return Host(SharedInput(share), data_folder / "browser-app", [leafpeek_folder / "plugins"], browser=True)


def _run(args: argparse.Namespace) -> int:
    host = host_for(data.data_folder(), data.leafpeek_folder(), args.share)
    stop = threading.Event()
    for number in (signal.SIGINT, signal.SIGTERM):  # both let the plugins save, as host-process does
        signal.signal(number, lambda *_: stop.set())
    host.start()
    server = None
    try:
        server = serve(host, args.port)
        print(f"Reading the game from leafpeek browser-share at {args.share}. Ctrl+C stops; start it again at any time.", flush=True)
        while not stop.wait(0.5):
            pass
    finally:
        if server is not None:
            server.shutdown()
            server.server_close()
        host.stop()
        for number in (signal.SIGINT, signal.SIGTERM):  # nothing is left to save
            signal.signal(number, signal.SIG_IGN)
    return 0


COMMAND = ("browser-app", "LeafPeek and its plugins, reading the game from leafpeek browser-share (docs/displays.md)", _arguments, _run)
