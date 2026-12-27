"""`leafpeek browser-app`: LeafPeek with its plugins, reading the game from `leafpeek browser-share`, shown on a page on this computer.

It reads the pictures as a browser sends them (`Host(browser=True)`) and draws no overlay. It can be stopped and started again as
often as needed while the game stays shared. Its plugins are the owner's (`<LeafPeek folder>/plugins` and the built-in ones), but everything
they and the host write goes to `<data folder>/browser-app`, so the records of `leafpeek run` are never written from a browser's pictures.
The items that `leafpeek run` learned (`<data folder>/items`) are read, to name them here too, and nothing there is ever changed.
With `--network`, the share may be on another computer of the home network, and that computer (and any other named) may open the
plugins' page too (docs/displays.md, "From another computer on the home network").
"""

from __future__ import annotations

import argparse
import sys
import time
from collections.abc import Callable
from pathlib import Path

from leafpeek import platform
from leafpeek.frames import data
from leafpeek.host.host import Host
from leafpeek.host.item_icons import ItemIcons
from leafpeek.host import quiet_server, web_page
from leafpeek.host.own_controls import OwnControls
from leafpeek.host.targets import LocalTargets
from leafpeek.tools import ports
from leafpeek.tools.browser_share import PORT, SharedInput


def _arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--port", type=int, default=8770, help="the port of the plugins' page on this computer (default 8770)")
    parser.add_argument("--share", default=f"127.0.0.1:{PORT}", help=f"where leafpeek browser-share runs (default 127.0.0.1:{PORT})")
    parser.add_argument("--network", nargs="*", action="extend", default=None, metavar="ADDRESS",
                        help="also let these computers on the home network open the plugins' page, with no password; the computer "
                             "--share names is let in without being named (docs/displays.md)")


def tell(line: str) -> None:
    """Prints a line from the reader's thread in one write, so that no other output lands inside it."""
    sys.stdout.write(line + "\n")
    sys.stdout.flush()


def host_for(data_folder: Path, leafpeek_folder: Path, share: str, tell: Callable[[str], object] | None = None) -> Host:
    """The host of `browser-app`: reading the share's pictures as a browser's, writing only in `data_folder / "browser-app"` (its
    settings too, as a server's player would), with the player's own plugins from the LeafPeek folder. The items `leafpeek run` learned on this
    computer (`data_folder / "items"`) are only read. Items' icons are kept in `data_folder / "item-icons"`, which `leafpeek run` uses too:
    they are not the player's, and the same for everyone. `tell` is given why the
    share cannot be read (`SharedInput`)."""
    return Host(SharedInput(share, tell=tell), data_folder / "browser-app", [leafpeek_folder / "plugins"], browser=True,
                learned=data_folder / "items", icons=ItemIcons(data_folder / "item-icons"), reads=())


def between_steps() -> None:
    """The pause between two steps of the loop, which looks whether it was asked to stop and does what the page asked. A stop request
    interrupts it."""
    time.sleep(0.5)


def _run(args: argparse.Namespace) -> int:
    what = "browser-app cannot show the plugins' page"
    refused = ports.out_of_range(args.port, what, 8770)
    if refused:  # binding such a port raises OverflowError, not OSError
        print(refused, file=sys.stderr)
        return 1
    peers: tuple[str, ...] = ()
    if args.network is not None:
        try:
            peers = quiet_server.network_list(args.network, "browser-app cannot start", share=args.share)
        except ValueError as wrong:
            print(wrong, file=sys.stderr)
            return 1
    try:
        server = web_page.listen(args.port, peers)  # first: a port in use stops it before the plugins start or anything is written
    except OSError as error:
        print(ports.in_use(args.port, what, error), file=sys.stderr)
        return 1
    serving = False
    controls = OwnControls("leafpeek browser-app")
    host = stops = None  # the host is set once it has started, so that a host that never started is not stopped
    try:
        made = host_for(data.data_folder(), data.leafpeek_folder(), args.share, tell)
        asked = []  # a stop request's handler takes no lock (platform.base.StopRequests.handle): it only adds to this list
        stops = platform.stop_requests()
        stops.handle(lambda: asked.append(True))  # every way the system asks it to stop lets the plugins save, as host-process does
        made.start()
        host = made
        controls.attach(host, LocalTargets(host))  # no captures: it keeps no pictures
        web_page.start(server, host, controls)  # which says where
        serving = True
        print(f"Reading the game from leafpeek browser-share at {args.share}. Ctrl+C stops; start it again at any time.", flush=True)
        while not (asked or controls.stopping):
            between_steps()
            controls.step()
    finally:  # as `leafpeek run` ends: the page is told, the host stops, and only then does the server close
        controls.stop()
        try:
            if host is not None:
                host.stop()
        finally:
            if serving:  # shutdown waits for the server's loop, which never began if the host did not start
                server.shutdown()
            server.server_close()
            if stops is not None:
                stops.ignore()  # nothing is left to save
    return 0


COMMAND = ("browser-app", "LeafPeek and its plugins, reading the game from leafpeek browser-share (docs/displays.md)", _arguments, _run)
