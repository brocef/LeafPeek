"""`leafpeek browser-app`: LeafPeek with its plugins, reading the game from `leafpeek browser-share`, shown on a page on this computer.

It reads the pictures as a browser sends them (`Host(browser=True)`) and draws no overlay. It can be stopped and started again as
often as needed while the game stays shared. Its plugins are the owner's (`<LeafPeek folder>/plugins` and the built-in ones), but everything
they and the host write goes to `<data folder>/browser-app`, so the records of `leafpeek run` are never written from a browser's pictures.
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

from leafpeek import platform
from leafpeek.frames import data
from leafpeek.host.host import Host
from leafpeek.host import web_page
from leafpeek.tools import ports
from leafpeek.tools.browser_share import PORT, SharedInput


def _arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--port", type=int, default=8770, help="the port of the plugins' page on this computer (default 8770)")
    parser.add_argument("--share", default=f"127.0.0.1:{PORT}", help=f"where leafpeek browser-share runs (default 127.0.0.1:{PORT})")


def host_for(data_folder: Path, leafpeek_folder: Path, share: str) -> Host:
    """The host of `browser-app`: reading the share's pictures as a browser's, writing only in `data_folder / "browser-app"` (its
    settings too, as a server's player would), with the player's own plugins from the LeafPeek folder."""
    return Host(SharedInput(share), data_folder / "browser-app", [leafpeek_folder / "plugins"], browser=True)


def _run(args: argparse.Namespace) -> int:
    what = "browser-app cannot show the plugins' page"
    refused = ports.out_of_range(args.port, what, 8770)
    if refused:  # binding such a port raises OverflowError, not OSError
        print(refused, file=sys.stderr)
        return 1
    try:
        server = web_page.listen(args.port)  # first: a port in use stops it before the plugins start or anything is written
    except OSError as error:
        print(ports.in_use(args.port, what, error), file=sys.stderr)
        return 1
    serving = False
    host = stops = None  # the host is set once it has started, so that a host that never started is not stopped
    try:
        made = host_for(data.data_folder(), data.leafpeek_folder(), args.share)
        asked = []  # a stop request's handler takes no lock (platform.base.StopRequests.handle): it only adds to this list
        stops = platform.stop_requests()
        stops.handle(lambda: asked.append(True))  # every way the system asks it to stop lets the plugins save, as host-process does
        made.start()
        host = made
        web_page.start(server, host)  # which says where
        serving = True
        print(f"Reading the game from leafpeek browser-share at {args.share}. Ctrl+C stops; start it again at any time.", flush=True)
        while not asked:
            time.sleep(0.5)
    finally:
        if serving:  # shutdown waits for the server's loop, which never began if the host did not start
            server.shutdown()
        server.server_close()
        if host is not None:
            host.stop()
        if stops is not None:
            stops.ignore()  # nothing is left to save
    return 0


COMMAND = ("browser-app", "LeafPeek and its plugins, reading the game from leafpeek browser-share (docs/displays.md)", _arguments, _run)
