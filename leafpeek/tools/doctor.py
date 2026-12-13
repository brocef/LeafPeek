"""`leafpeek doctor`: checks that capture works, in plain words (milestone 0 spec, "leafpeek doctor")."""

from __future__ import annotations

import argparse
import sys
import time
from collections.abc import Callable
from pathlib import Path
from typing import TextIO

from leafpeek.engine.glyphs import FONT_SETS, choose_set
from leafpeek.frames import data
from leafpeek.frames.recording import RecordingWriter
from leafpeek.platform import Platform, UnsupportedPlatform, here
from leafpeek.tools.following import add_font_set, font_set_setting

TIMED_CAPTURES = 20


def doctor(platform: Platform, out: TextIO = sys.stdout, save: Path | None = None,
           clock: Callable[[], float] = time.monotonic, font_set: str = "auto") -> int:
    """`save` keeps the first capture as a recording, made only once there is a picture to keep. Its time 0 is just
    before that capture, so its entries are in time order. `font_set` is the setting, or `--font-set`: the letters the game's
    pictures would be read with are said."""
    missing = platform.permissions.missing()
    if missing:
        print(f"screen recording: not allowed. {missing}", file=out)
        return 1
    print("screen recording: allowed", file=out)
    window = platform.windows.find_game_window()
    if window is None:
        print("no game window found: open MapleStory Classic World and run this again", file=out)
        return 1
    s = window.screen
    print(f"game window: {window.owner!r}, title {window.title!r}, identifier {window.id}", file=out)
    print(f"screen position: ({s.x:g}, {s.y:g}), size {s.width:g} × {s.height:g} (title bar left out)", file=out)
    scale = platform.windows.backing_scale(window)
    print(f"screen backing scale: {scale:g}" if scale else "screen backing scale: unknown", file=out)
    print(f"drawing size: {window.drawing.width} × {window.drawing.height}", file=out)
    letters = choose_set(font_set, here())
    print(f"font set: {letters} ({'forced' if font_set in FONT_SETS else 'the letters of this computer'})", file=out)
    started = clock()
    result = platform.frames.grab(window, timeout=5)
    if result.frame is None:
        print(f"capture: no picture ({result.reason.value}{': ' + result.detail if result.detail else ''})", file=out)
        return 1
    if save is not None:
        try:
            writer = RecordingWriter(save, notes="leafpeek doctor", clock=clock, start=started)
        except FileExistsError as error:
            print(f"error: {error}", file=out)
            return 1
        writer.window_found(window, at=started)
        writer.frame(result.frame)
        writer.close()
    h, w = result.frame.pixels.shape[:2]
    matches = (w, h) == (window.drawing.width, window.drawing.height)
    print(f"captured: {w} × {h} ({'matches' if matches else 'does NOT match the drawing size'})", file=out)
    times = []
    for _ in range(TIMED_CAPTURES):
        started = clock()
        platform.frames.grab(window, timeout=5)
        times.append(clock() - started)
    print(f"{TIMED_CAPTURES} captures: mean {1000 * sum(times) / len(times):.1f} ms, slowest {1000 * max(times):.1f} ms",
          file=out)
    if save is not None:
        print(f"saved {save}", file=out)
    return 0 if matches else 1


def _add_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--save", metavar="NAME", help="save the captured frame as a recording with this name")
    add_font_set(parser)


def _run(args: argparse.Namespace) -> int:
    from leafpeek import platform

    try:
        found = platform.current()
    except UnsupportedPlatform as error:
        print(f"error: {error}")
        return 1
    try:
        return doctor(found, save=data.recording_path(args.save) if args.save else None, font_set=font_set_setting(args.font_set))
    finally:
        found.frames.close()


COMMAND = ("doctor", "check permissions, the game window and capture", _add_arguments, _run)
