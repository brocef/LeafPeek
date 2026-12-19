"""`leafpeek read`: what LeafPeek reads from a recording or from the running game, printed whenever it changes."""

from __future__ import annotations

import argparse
import sys
import time
from collections.abc import Callable
from pathlib import Path
from typing import TextIO

from leafpeek.builtin.status_bar import EXTENSION, DisplayModeCount
from leafpeek.engine.analysis import analyse
from leafpeek.engine.loop import GONE
from leafpeek.engine.inputs import Observation
from leafpeek.extend import Reading
from leafpeek.frames import data
from leafpeek.platform import Platform
from leafpeek.tools.following import Show, add_arguments, follow_game, follow_recording, font_set_setting


def describe(readings: dict[str, Reading]) -> str:
    """One line for a person. A value that could not be read is "unknown"."""
    reasons = {r.reason for r in readings.values()}
    if reasons == {"display_mode_unknown"}:
        return "no status bar found: it may be covered, or the game is not showing it"
    if reasons == {"unsupported_display_mode"}:
        return "the status bar is drawn at a size LeafPeek cannot read: set UI Size to Ideal in the game's options"

    def show(name: str, text: str = "{}") -> str:
        value = readings[name].value
        return "unknown" if value is None else text.format(value)

    return (f"level {show('level')}  EXP {show('exp', '{:,}')} ({show('exp_percent', '{:.2f}%')})  "
            f"HP {show('hp')}/{show('hp_max')}  MP {show('mp')}/{show('mp_max')}  "
            f"name {show('character_name')}  job {show('job')}")


class _Printer:
    """Prints a line only when it differs from the last one."""

    def __init__(self, out: TextIO) -> None:
        self.out, self.last = out, ""

    def show(self, at: float, text: str) -> None:
        if text != self.last:
            print(f"{at:7.1f} s  {text}" if at >= 0 else text, file=self.out, flush=True)
            self.last = text


def _show(out: TextIO) -> Show:
    printer = _Printer(out)
    # The pictures in a row at a scale LeafPeek does not read, as the engine counts them (design 6.2). The advice itself is the
    # engine's; this line gives the short one, so the system does not matter.
    count = DisplayModeCount("")

    def show(seen: Observation, start: float, font_set: str) -> None:
        if seen.pixels is not None:
            printer.show(seen.time - start, describe(count.seen(analyse(seen.pixels, [EXTENSION], font_set=font_set), seen.pixels).readings))
        else:
            if seen.reason in GONE:  # the engine's count starts again then too
                count.clear()
            if seen.window is not None:
                printer.show(-1, f"no picture: {seen.reason.value}")

    return show


def read_recording(path: Path, out: TextIO = sys.stdout, font_set: str = "auto") -> int:
    return follow_recording(path, _show(out), out, font_set)


def read_game(platform: Platform | None = None, out: TextIO = sys.stdout, duration: float | None = None,
              clock: Callable[[], float] = time.monotonic, sleep: Callable[[float], None] = time.sleep, font_set: str = "auto") -> int:
    return follow_game(platform, _show(out), out, duration, clock, sleep, font_set)


def _run(args: argparse.Namespace) -> int:
    font_set = font_set_setting(args.font_set)
    if args.recording:
        return read_recording(data.recording_path(args.recording), font_set=font_set)
    return read_game(duration=args.duration, font_set=font_set)


COMMAND = ("read", "Show the level, EXP, HP, MP, name and job read from the game or a recording", add_arguments, _run)
