"""What `leafpeek read` and `leafpeek events` share: following the running game or a recording in the terminal."""

from __future__ import annotations

import argparse
import sys
import time
from collections.abc import Callable
from pathlib import Path
from typing import TextIO

from leafpeek import held
from leafpeek.engine.glyphs import CHOICES, choose_set
from leafpeek.engine.inputs import FrameInput, LocalCapture, Observation, Replay
from leafpeek.frames import data, recording
from leafpeek.platform import Platform, UnsupportedPlatform

Show = Callable[[Observation, float, str], None]  # an observation, the time that counts as 0, and the font set to read it with


class _Sleep:
    def __init__(self, sleep: Callable[[float], None]) -> None:
        self._sleep = sleep

    def wait(self, seconds: float) -> bool:
        self._sleep(seconds)
        return False


def follow_recording(path: Path, show: Show, out: TextIO, font_set: str = "auto") -> int:
    """`font_set` is the setting: `auto` reads with the letters of the computer the recording was made on."""
    return _follow(Replay(path), lambda seen, letters: show(seen, 0.0, letters), out, None, time.monotonic, time.sleep, font_set)


def follow_game(platform: Platform | None, show: Show, out: TextIO, duration: float | None = None,
                clock: Callable[[], float] = time.monotonic, sleep: Callable[[float], None] = time.sleep, font_set: str = "auto",
                rate: int | None = None) -> int:
    """`rate`: pictures a second, or None for the usual number."""
    started, waiting = clock(), False

    def live(seen: Observation, letters: str) -> None:
        nonlocal waiting
        show(seen, started, letters)
        if seen.window is None and not waiting:
            print("waiting for the game window", file=out, flush=True)
        waiting = seen.window is None

    return _follow(LocalCapture(platform, rate, clock), live, out, duration, clock, sleep, font_set)


def _follow(source: FrameInput, show: Callable[[Observation, str], None], out: TextIO, duration: float | None,
            clock: Callable[[], float], sleep: Callable[[float], None], font_set: str = "auto") -> int:
    started, stopped = clock(), _Sleep(sleep)
    try:
        source.open()
        letters = choose_set(font_set, source.pictures_from)  # a recording's computer is known once it is open
        while (duration is None or clock() - started < duration) and (seen := source.next(stopped)) is not None:
            show(seen, letters)
    except KeyboardInterrupt:
        print("\nstopped.", file=out)
    except (recording.RecordingError, FileNotFoundError, PermissionError, UnsupportedPlatform) as error:
        print(f"error: {error}", file=out)
        return 1
    finally:
        source.close()
    return 0


def add_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("recording", nargs="?", help="a recording's name or path (default: the running game, until Ctrl+C)")
    parser.add_argument("--duration", type=float, help="with the running game: stop after this many seconds")
    add_font_set(parser)


def add_font_set(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--font-set", choices=CHOICES, default=None,
                        help="which letters to read the text the operating system draws with, such as names (design section 9): auto, the letters of the computer the"
                             " pictures come from; crossover, a Mac's; windows, Windows' (default: the font_set setting, auto)")


def _core(read: Callable[[Path], dict]) -> dict:
    """The core's settings, or none when another program holds the file: neither value here is worth ending a command for."""
    try:
        return read(data.leafpeek_folder() / "settings" / "core.yaml")
    except held.StillHeld:
        return {}


def font_set_setting(given: str | None) -> str:
    """`--font-set` when given, otherwise the core's `font_set` setting in the LeafPeek folder, and `auto` when it has none or
    an unknown value (which `leafpeek run` reports), or when another program holds the file."""
    if given is not None:
        return given
    from leafpeek.host.settings import read_values  # here, so that the commands that follow pictures do not load the host first

    value = _core(read_values).get("font_set", "auto")
    return value if value in CHOICES else "auto"


def rate_setting() -> int | None:
    """The core's `pictures_per_second` setting in the LeafPeek folder, or None when the player chose none that fits, or
    another program holds the file."""
    from leafpeek.host.settings import core_setting, read_values  # here, as in `font_set_setting`

    name = "pictures_per_second"
    fits, value = core_setting(name).fit(_core(read_values).get(name))
    return value if fits else None
