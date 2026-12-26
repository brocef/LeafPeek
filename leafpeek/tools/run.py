"""`leafpeek run`: reads the running game, runs the plugins, and shows them on a web page on this computer; with `--overlay`, also
on top of the game (design section 12.5)."""

from __future__ import annotations

import argparse
import logging
import os
import sys
import time
from collections.abc import Callable
from pathlib import Path

from leafpeek import platform
from leafpeek.engine.inputs import LocalCapture
from leafpeek.frames import data, keeping
from leafpeek.frames.clips import Clips
from leafpeek.host import early, logs
from leafpeek.host.collecting import TaskCollector
from leafpeek.host.diagnostics import Watcher
from leafpeek.host.host import Host
from leafpeek.host.item_icons import ItemIcons
from leafpeek.host.own_controls import OwnControls
from leafpeek.host.screen import Screen
from leafpeek.host.targets import LocalTargets
from leafpeek.overlay import Overlay
from leafpeek.tools import ports
from leafpeek.tools.following import add_font_set


def _arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--overlay", action="store_true", help="also draw on top of the game what the plugins draw, with the Settings and Hide buttons")
    parser.add_argument("--port", type=int, default=PAGE_PORT, help=f"the port of the plugins' page on this computer (default {PAGE_PORT})")
    parser.add_argument("--record", action="store_true", help="also record everything until it stops (about 300 MB a minute)")
    # Before the page was always shown, --page asked for it. It is still accepted, so that older commands and notes keep working,
    # and it changes nothing. It is left out of --help, where a flag that does nothing would only confuse.
    parser.add_argument("--page", action="store_true", help=argparse.SUPPRESS)
    add_font_set(parser)


PAGE_PORT = 8770
DEVELOPMENT = Path(__file__).resolve().parents[1] / "devtools"  # leafpeek/devtools: the Development plugin, left out of a packaged release
TASKS = DEVELOPMENT.parents[1] / "tasks"  # the repository's collection tasks, beside the leafpeek package
log = logging.getLogger("leafpeek")


def _development(clips: Clips, folder: Path) -> dict[str, object]:
    """What `Host` is given in development mode, which LEAFPEEK_DEVELOPMENT=1 turns on (design section 12.5): the Development
    plugin's folder, and a collector whose results go to `folder / "tasks"`. Read once, at start."""
    value = os.environ.get("LEAFPEEK_DEVELOPMENT", "")
    if value == "":
        return {}
    if value != "1":
        log.warning("LEAFPEEK_DEVELOPMENT is %r; only 1 turns development mode on", value)
        return {}
    if not TASKS.is_dir():  # not a copy of the repository: a packaged release, say
        log.warning("LEAFPEEK_DEVELOPMENT is 1, but there is no tasks folder at %s, so development mode is off: it is only for a copy "
                    "of LeafPeek's repository", logs.shown(TASKS))
        return {}
    log.info("development mode is on: the Development plugin can record and capture for the tasks in %s", logs.shown(TASKS))
    return {"development": DEVELOPMENT, "collector": TaskCollector(clips, folder / "tasks")}


def build(clips: Clips, record: bool, leafpeek: Path, folder: Path, font_set: str | None = None,
          page: str = "") -> tuple[Host, Watcher, Screen]:
    """The host, the watcher of what is saved by itself, and what the overlay shows. The settings, `overlay.json` and the player's own
    plugins are in the LeafPeek folder; everything collected is in the data folder `folder`. `font_set` (`--font-set`), when
    given, is used instead of the `font_set` setting. `page` is the address of the web page, for the settings window's button."""
    icons = ItemIcons(folder / "item-icons")
    host = Host(clips, folder, [leafpeek / "plugins"], settings_folder=leafpeek / "settings", local=True,
                font_set=font_set, icons=icons, reads=(), **_development(clips, folder))
    clips.kept = lambda: host.core_settings.get("screenshots_kept", keeping.default("screenshots_kept"))  # asked after each capture
    clips.in_play = host.engine.state._in_play  # what is recorded by itself holds nothing from before play
    return host, Watcher(host.engine, clips, record, lambda: host.core_settings), Screen(host.send, leafpeek / "overlay.json", clips.capture,
                                                                                            targets=LocalTargets(host, page), pixels=icons.pixels)


def tidy(host: Host) -> None:
    """Applies the screenshot and debug-picture limits to what is already in the data folder, at start. After `host.start()`, so that
    what is deleted reaches the core's log. Never raises."""
    values = host.core_settings
    keeping.at_start(host.folder, keeping.current(lambda: values.get("screenshots_kept"), "screenshots_kept"),
                     keeping.current(lambda: values.get("debug_pictures_kept"), "debug_pictures_kept"))


STEP = 0.1  # seconds between two steps of the loop without the overlay: the overlay's own pace (leafpeek/overlay.py)


def between_steps() -> None:
    """The pause between two steps of the loop without the overlay. The loop's work is to poll the engine at a steady pace, as the
    overlay's loop does, so this is that pace and not a wait for something to happen. A stop request interrupts the sleep, and its
    handler runs at once; the loop sees it at the next step."""
    time.sleep(STEP)


def _tell(notice: tuple[str, str], told: str) -> str:
    """Prints a failed save once on the console, where there is no overlay to show it. Gives what is now told."""
    text, tone = notice
    if tone != "bad":
        return ""
    if text != told:
        print(f"LeafPeek: {text}", file=sys.stderr)
    return text


def watch(watcher: Watcher, until: Callable[[], bool]) -> None:
    """The loop without the overlay: calls `until`, which does a step as in the overlay's loop, until it is true."""
    told = ""
    while not until():
        told = _tell(watcher.notice, told)
        between_steps()


def _plugins(host: Host) -> str:
    """What the console says of the plugins at the start: those that run, and those that are off."""
    plugins = host.view()["plugins"]
    on, off = (", ".join(p["title"] for p in plugins if p["on"] is wanted) for wanted in (True, False))
    return f"Running with {on or 'no plugin'}." + (f" Turned off: {off}." if off else "")


def play(record: bool = False, started: Callable[[Host], object] = lambda host: None, font_set: str | None = None,
         overlay: bool = True, page: str = "", controls: OwnControls | None = None) -> int:
    """Runs everything until Ctrl+C, or Shut down on the overlay or on the page. `started` is called with the running host, for more displays.
    `font_set` is `--font-set`. `page` is the address `started` serves the web page at; with it the settings window has Open web UI. With `overlay`, what the plugins draw is drawn on top of the game; without it, nothing is, and the
    program's own loop steps the Watcher, which saves what is saved by itself. `controls` are LeafPeek's own controls on the page, which
    this gives what they work on, and whose requests its loop carries out. Returns an exit code."""
    early.hold()  # what is logged before the core's log opens is kept for it
    logs.catch_uncaught()
    clips = Clips(LocalCapture())
    host, watcher, screen = build(clips, record, data.leafpeek_folder(), data.data_folder(), font_set, page)
    if controls is not None:
        controls.attach(host, LocalTargets(host), clips)
    try:
        if overlay:
            drawn = Overlay(lambda: screen.shapes(host.view(), [watcher.notice]))
            screen.measure, screen.pointer = drawn.measure, drawn.pointer  # the canvas's own widths, and the mouse read on this computer
        host.start()
    except (PermissionError, RuntimeError) as error:
        print(error, file=sys.stderr)
        return 1
    running = _plugins(host)
    if overlay:
        print(f"{running} Ctrl+C, or Shut down in the settings window (the Settings button at the top of the game), stops it.")
    elif controls is not None:
        print(f"{running} Ctrl+C, or Shut down on the page's Controls, stops it.")
    else:
        print(f"{running} Ctrl+C stops it.")
    asked: list[bool] = []  # a stop request's handler takes no lock, not even an Event's (StopRequests.handle): a plain flag
    requests = platform.stop_requests()

    def step() -> bool:
        """One step of either loop; whether LeafPeek was asked to stop."""
        watcher.step()
        if controls is not None:
            controls.step()
        return bool(asked) or (controls is not None and controls.stopping)

    try:
        tidy(host)  # before the loop, which is what saves captures and debug pictures
        started(host)
        requests.handle(lambda: asked.append(True))  # Ctrl+C or Ctrl+Break in the console, SIGTERM, or another program asking
        if overlay:
            drawn.run(until=lambda: step() or screen.shut_down)
        else:
            watch(watcher, until=step)
    finally:
        if controls is not None:
            controls.stop()  # before the host: what the page sends from now on is refused, not lost, and its view says why
        host.stop()
        requests.ignore()  # stopping is under way, or done: another request changes nothing
    return 0


def _run(args: argparse.Namespace) -> int:
    from leafpeek.host import web_page  # here, so that importing leafpeek.cli stays light (tests/test_cli_openblas.py)

    what = "LeafPeek cannot show its page"
    refused = ports.out_of_range(args.port, what, PAGE_PORT)
    if refused:  # binding such a port raises OverflowError, not OSError: said here in one line instead
        print(refused, file=sys.stderr)
        return 1
    try:
        server = web_page.listen(args.port)  # first: a port in use stops LeafPeek before any plugin starts
    except OSError as error:
        print(ports.in_use(args.port, what, error), file=sys.stderr)
        return 1
    serving: list[bool] = []
    controls = OwnControls("leafpeek run")

    def started(host: Host) -> None:
        web_page.start(server, host, controls)  # which says where
        serving.append(True)
    try:
        return play(args.record, started, args.font_set, overlay=args.overlay, page=web_page.address(server), controls=controls)
    finally:  # after the host has stopped, so that until then the page can say that LeafPeek is shutting down
        if serving:  # shutdown waits for the server's loop, which never began if the host did not start
            server.shutdown()
        server.server_close()


COMMAND = ("run", "Read the running game, run the plugins and show them on a web page on this computer; --overlay also draws on top of the game",
           _arguments, _run)
