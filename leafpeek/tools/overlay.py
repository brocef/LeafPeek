"""`leafpeek overlay`: the overlay for a host that runs somewhere else (docs/displays.md).

It reads views on standard input and writes what the player clicks on standard output, one JSON object per line. With `--page` its host is a page in
the player's browser on the same computer, and `leafpeek.host.page_link` brings the views.
"""

from __future__ import annotations

import argparse
import contextlib
import errno
import json
import logging
import sys
import threading
import time
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Any, TextIO

from leafpeek import desktop, platform
from leafpeek.frames import data
from leafpeek.host import logs, page_link
from leafpeek.host.placing import bare, place
from leafpeek.host.screen import Screen
from leafpeek.host.targets import PageTargets, RemoteTargets, Targets
from leafpeek.overlay import Overlay, Shape
from leafpeek.platform import Platform
from leafpeek.platform.base import GameWindow
from leafpeek.tools import ports

log = logging.getLogger("leafpeek")
SETTLES = 2.0  # seconds in which a picture of another size than the window's may still come to fit, before the player is told
SILENT = 5.0  # seconds after a page's last word until its drawings go


class _Drawing:
    """Draws the views that come from somewhere, and logs to `<data folder>/logs/overlay.log`. Where they come from is up to a subclass."""

    def __init__(self, targets: Targets, platform: Platform | None, clock: Callable[[], float], log_words: bool = True) -> None:
        self._drawn: dict[str, Any] | None = None  # the view that the drawing under way shows
        self._notice: str | tuple[str, str] = ""  # why its picture has no place, once that is to be told
        self._clock = clock
        self._settling: float | None = None  # since when the pictures have had another size than the window
        self._logged = False  # whether that was logged
        # The core is elsewhere: the settings window's Configure and Open logs say so, and its last button closes only this overlay.
        self._screen = Screen(self._send, data.leafpeek_folder() / "overlay.json", targets=targets, clock=clock)
        self.overlay = Overlay(self._draw, platform=platform, place=self._place, log_words=log_words)
        # The canvas's own widths, and the mouse read here, on the game's computer: neither comes from the host.
        self._screen.measure, self._screen.pointer = self.overlay.measure, self.overlay.pointer

    def _send(self, message: Any) -> None:
        raise NotImplementedError

    def _place(self, window: GameWindow, scale: float | None) -> GameWindow:
        """Before each drawing: takes the newest view, and says what is drawn and where."""
        raise NotImplementedError

    def _begin(self) -> None:
        """Before the first drawing."""

    def _over(self) -> bool:
        """After each drawing: whether the views have ended."""
        raise NotImplementedError

    def _place_view(self, view: dict[str, Any], window: GameWindow, scale: float | None) -> GameWindow:
        """Where a view's picture lies on the screen (`leafpeek.host.placing`). Without a place it is drawn `bare`, with the reason as the notice."""
        self._drawn = view  # one for the place and the shapes: a newer one can come between them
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

    def run(self, asked: Callable[[], bool] = lambda: False) -> None:
        """Until the views end, the player shuts it down, or `asked()` is true. Meanwhile what is logged is in `<data folder>/logs/overlay.log`, with the
        logs' default sizes (the overlay has no settings of its own), since the core's log is on the computer that runs the core."""
        detach = logs.attach(logs.LogFile(data.data_folder() / "logs" / "overlay.log", *logs.sizes({})))
        log.info("%s", logs.started_line("LeafPeek's overlay"))
        try:
            self._begin()
            self.overlay.run(until=lambda: self._over() or self._screen.shut_down or asked())
            if not self._over():  # else the program at the other end stopped, and nobody reads what is written
                with contextlib.suppress(OSError):
                    self._screen.leave()
        finally:
            log.info("LeafPeek's overlay ended")
            detach()


class Connected(_Drawing):
    """An overlay whose host is at the other end of two streams of lines."""

    def __init__(self, views: Iterable[str], out: TextIO, platform: Platform | None = None, clock: Callable[[], float] = time.monotonic) -> None:
        self._views, self._out = views, out
        self._view: dict[str, Any] | None = None  # the newest, set by the thread that reads them
        self._ended = False
        super().__init__(RemoteTargets(), platform, clock)

    def _send(self, message: Any) -> None:
        print(json.dumps(message), file=self._out, flush=True)

    def _place(self, window: GameWindow, scale: float | None) -> GameWindow:
        view = self._view
        if view is None:  # none has come yet, or the host sent `null`: nothing is drawn
            self._drawn = None
            return window
        return self._place_view(view, window, scale)

    def read(self) -> None:
        """Keeps the newest view, until there are no more."""
        try:
            for line in self._views:
                self._view = json.loads(line)
        finally:
            self._ended = True

    def _begin(self) -> None:
        threading.Thread(target=self.read, daemon=True).start()

    def _over(self) -> bool:
        return self._ended


class JoinFile:
    """The small file that leads the browser on to the address with the one-time code. An address that is handed to the system can appear in a log
    and in the list of running programs; this file's own address holds no code, and only the player can read the file."""

    def __init__(self, folder: Path) -> None:
        self._file, self._there = folder / "overlay-join.html", True  # one may be left from an overlay that was stopped by force

    def write(self, address: str) -> str:
        """Gives the file's own address. Raises OSError."""
        there = json.dumps(address).replace("<", "\\u003c")  # so that nothing in it can end the script
        page_link.write_private(self._file, "<!doctype html>\n<meta charset=\"utf-8\">\n<meta name=\"referrer\" content=\"no-referrer\">\n<title>LeafPeek</title>\n"
                                            f"<script>location.replace({there})</script>\n")
        self._there = True
        return self._file.absolute().as_uri()

    def drop(self) -> None:
        """Deletes it, and what an overlay that was stopped while writing left. Called again until it works: on Windows a program that reads the file
        keeps it for a moment."""
        if not self._there:
            return
        try:
            for file in (self._file, *self._file.parent.glob(f".{self._file.name}.*.tmp")):
                file.unlink(missing_ok=True)
        except OSError:
            return
        self._there = False


class FromPage(_Drawing):
    """An overlay whose host is a page in the player's browser on this computer. What it shows follows from one value (`_state`):

    | | |
    |---|---|
    | code | a one-time code waits, and no page shows anything |
    | waiting | the overlay has a key, and no page has come since it was started |
    | nothing | a page is there and shares no game, or has shown nothing yet |
    | views | drawings |
    | gone | after a view the connection ended, or nothing came for 5 seconds |

    Besides, a page can have another number of the connection, and its key can fail to be saved: each has a notice until a page joins. And the link
    can go deaf: the page that is there still draws, and without its drawings the notice says so from then on."""

    def __init__(self, link: page_link.PageLink, code: page_link.Code | None = None, platform: Platform | None = None, clock: Callable[[], float] = time.monotonic,
                 opener: Callable[[desktop.Target, Callable[[str], object]], object] = desktop.open) -> None:
        self._link, self._code, self._opener = link, code, opener
        self._site = link.address.partition("://")[2]
        self._join = JoinFile(data.leafpeek_folder())
        self._unopened = False  # whether the browser could not be opened
        self._lock = threading.Lock()  # around the five below, which the link's threads set
        self._deaf = False  # whether no connection can come any more
        self._now = "waiting"
        self._view: dict[str, Any] | None = None  # the newest of the page that is there
        self._last = 0.0  # when that page last said that it holds
        self._shows: dict[str, Any] | None = None  # the view that the drawing under way shows, if it shows one
        self._kept: dict[str, Any] | None = None  # the last one that could be drawn, for the settings window's list of plugins
        super().__init__(PageTargets(), platform, clock, log_words=False)

    def _send(self, message: Any) -> None:
        self._link.send(message)

    def heard(self, what: str, value: Any) -> None:
        """What the link tells (`PageLink.start`), from its threads."""
        with self._lock:
            if what == "joined":
                self._now, self._view = "nothing", None
            elif what == "view":
                self._now, self._view, self._last = "views", value, self._clock()
            elif what == "same" and self._view is not None:
                self._now, self._last = "views", self._clock()
            elif what == "nothing":  # only a new view draws again: "same" says then no more than that the page is there
                self._now, self._view = "nothing", None
            elif what == "gone":  # a page that shared nothing may be closed: the tab in which the player joined, for example
                self._now, self._view = "gone" if self._now == "views" else self._now, None
            elif what in ("overlay too old", "page too old", "not saved"):
                self._now = what
            elif what == "deaf":
                self._deaf = True

    def _state(self) -> tuple[str, dict[str, Any] | None]:
        """The state now, with the view to draw when there is one."""
        now = self._clock()
        with self._lock:
            state, view, last, deaf = self._now, self._view, self._last, self._deaf
        if state == "views" and now - last <= SILENT:
            return state, view
        if deaf:
            return "deaf", None
        if state in ("waiting", "nothing") and self._code is not None and not self._code.over(now):
            return "code", None
        return "gone" if state == "views" else state, None

    def _say(self, state: str) -> tuple[str, str]:
        """A state's notice."""
        share = f"Share the game on {self._site} to start."
        return {
            "code": (("Your browser could not be opened. Open the address that stands where you started the overlay.", "warning") if self._unopened
                     else ("Finish in your browser: press Connect the overlay.", "info")),
            "waiting": (f"{share} If the page does not know this overlay, start it with --join.", "info"),
            "nothing": (share, "info"),
            "gone": ("The page in your browser says nothing. Is its tab still open?", "warning"),
            "overlay too old": ("This overlay is too old for the site. The page in your browser, under Overlay, shows the command that updates it.", "warning"),
            "page too old": ("This overlay is newer than the site. Load the page again.", "warning"),
            "not saved": ("The overlay could not save the page's key, so they are not joined. Its log says why.", "bad"),
            "deaf": ("This overlay cannot be reached any more. Close it and start it again.", "bad"),
        }[state]

    def _place(self, window: GameWindow, scale: float | None) -> GameWindow:
        state, view = self._state()
        self._shows = view
        if view is not None:
            return self._place_view(view, window, scale)
        self._settling, self._logged = None, False
        self._drawn, self._notice = self._without_view(window, scale), self._say(state)
        return window

    def _without_view(self, window: GameWindow, scale: float | None) -> dict[str, Any]:
        """The dock and the list of plugins, with nothing that a view said about the game or its host. Without `text_size`, which an old view can
        hold as unknown, so that it is not said again and again; and without `before_play`, since the game may have gone on."""
        found = bare(self._kept, window, scale)
        for old in ("text_size", "before_play"):
            found.pop(old, None)
        return {**found, "notices": [], "notice": "", "plugins": [{**plugin, "problem": ""} for plugin in found["plugins"]]}

    def _draw(self) -> list[Shape]:
        shapes = super()._draw()
        if self._shows:
            self._kept = self._shows
        return shapes

    def _begin(self) -> None:
        self._join.drop()
        if self._code is None:
            print(f"Share the game on {self._site} to start. If the page does not know this overlay, start it with --join. Ctrl+C stops it.", flush=True)
        else:
            self._open_browser(self._code.address(self._link.address))
        self._link.start(self.heard)

    def _open_browser(self, address: str) -> None:
        """Brings the code to the page. It is printed here and logged nowhere."""
        print(f"Your browser opens {self._site}: press Connect the overlay there. If you play in another browser, open this address in it. It works once, and "
              f"for {page_link.CODE_LASTS / 60:.0f} minutes. Ctrl+C stops the overlay.\n{address}", flush=True)
        try:
            leads_on = self._join.write(address)
        except OSError as error:
            log.warning("the file that opens the browser could not be written: %s", error.strerror)
            self._unopened = True
            return
        self._opener(desktop.Target("web", leads_on), self._not_opened)

    def _not_opened(self, why: str) -> None:  # noqa: ARG002 - `leafpeek.desktop` has logged it
        self._unopened = True

    def _over(self) -> bool:
        """Never: the player ends it. Meanwhile the file with the code goes as soon as the code is used or too old."""
        if self._code is None or self._code.over(self._clock()):
            self._join.drop()
        return False

    def run(self, asked: Callable[[], bool] = lambda: False) -> None:
        try:
            super().run(asked)
        finally:
            self._join.drop()
            self._link.close()


def _arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--page", metavar="ADDRESS", help="draw what this page reads in a browser on this computer, such as https://example.org")
    parser.add_argument("--join", action="store_true", help="with --page: join the page anew, as in another browser or when it does not know this overlay any more")
    parser.add_argument("--port", type=int, default=page_link.PORT, help=f"with --page: another port than {page_link.PORT}, where a page looks for the overlay (for tests)")


def _from_page(args: argparse.Namespace) -> FromPage | str:
    """The overlay for `--page`, or the line that says why there is none."""
    try:
        address = page_link.page_address(args.page)
    except ValueError as error:
        return str(error)
    refused = ports.out_of_range(args.port, "leafpeek overlay cannot listen for the page", page_link.PORT)
    if refused:
        return refused
    keys, clock = page_link.Keys(data.leafpeek_folder()), time.monotonic  # one clock for all who ask how old the code is
    code = page_link.Code(clock()) if args.join or keys.get(address) is None else None
    try:
        link = page_link.PageLink(address, keys, args.port, clock, code)
    except ImportError:
        return "leafpeek overlay --page needs the Python package websockets. Install LeafPeek once more as its README says, which brings it."
    except OSError as error:
        if error.errno in (errno.EADDRINUSE, errno.EACCES):  # the second is what Windows says of a port that another program took for itself
            return f"Port {args.port} is taken: LeafPeek's overlay already runs, or another program uses it."
        return f"Port {args.port} cannot be used: {error.strerror or error}."
    try:
        return FromPage(link, code, clock=clock)
    except BaseException:
        link.close()
        raise


def _run(args: argparse.Namespace) -> int:
    try:
        if args.page is not None:
            made = _from_page(args)
        elif args.join:
            made = "leafpeek overlay: --join needs --page and the page's address."
        else:
            made = Connected(sys.stdin, sys.stdout)
        if not isinstance(made, str):
            asked: list[bool] = []  # a plain flag, since a stop request's handler takes no lock (StopRequests.handle)
            requests = platform.stop_requests()
            requests.handle(lambda: asked.append(True))
            try:
                made.run(lambda: bool(asked))
            finally:
                requests.ignore()
            return 0
        print(made, file=sys.stderr)
    except RuntimeError as error:
        print(error, file=sys.stderr)
    return 1


COMMAND = ("overlay", "Show on top of the game what a host somewhere else sends on standard input, or with --page what a page in your browser reads", _arguments, _run)
