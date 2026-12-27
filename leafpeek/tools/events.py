"""`leafpeek events`: what changes in the game, from a recording or from the running game."""

from __future__ import annotations

import argparse
import sys
import time
from collections.abc import Callable
from pathlib import Path
from typing import TextIO

from leafpeek.engine.inputs import Observation
from leafpeek.engine.loop import Engine
from leafpeek.engine.state import Event
from leafpeek.frames import data
from leafpeek.helpers import whereabouts
from leafpeek.platform import Platform
from leafpeek.tools.following import Show, add_arguments, follow_game, follow_recording, font_set_setting, rate_setting


def describe(event: Event, world: str | None = None) -> str:
    """`world`: the one known before an event `whereabouts_changed`."""
    d = event.data
    if event.kind == "value_changed":
        old = d["old"] or {}
        changed = [f"{n} {v}" if d["first"] else f"{n} {old[n]} → {v}" for n, v in d["new"].items() if d["first"] or old[n] != v]
        return ", ".join(changed) + (" (after a gap)" if d["across_gap"] else "")
    return {
        "stint_started": lambda: f"stint {event.stint} started",
        "stint_ended": lambda: f"stint {event.stint} ended: {d['reason']}",
        "game_window_found": lambda: f"game window found, {d['size'][0]} × {d['size'][1]}",
        "game_window_lost": lambda: "game window lost",
        "capture_paused": lambda: f"pictures stopped: {d['reason']}",
        "capture_resumed": lambda: f"pictures are back after {d['length']:.1f} s",
        "identity_check_started": lambda: "checking whether this is still the same character",
        "identity_check_ended": lambda: f"check finished: {d['outcome'].replace('_', ' ')}",
        "whereabouts_changed": lambda: whereabouts.said(d, world),
        "problem": lambda: f"problem: {d['text']}",
        "problem_ended": lambda: f"no longer: {d['text']}",
    }[event.kind]()


def _show(out: TextIO) -> Show:
    engine, world = Engine(), None

    def show(seen: Observation, start: float, font_set: str) -> None:
        nonlocal world
        for event in engine.process(seen, font_set):
            print(f"{event.time - start:7.1f} s  {describe(event, world)}", file=out, flush=True)
            if event.kind == "whereabouts_changed":
                world = event.data["server"]

    return show


def events_of_recording(path: Path, out: TextIO = sys.stdout, font_set: str = "auto") -> int:
    return follow_recording(path, _show(out), out, font_set)


def events_of_game(platform: Platform | None = None, out: TextIO = sys.stdout, duration: float | None = None,
                   clock: Callable[[], float] = time.monotonic, sleep: Callable[[float], None] = time.sleep, font_set: str = "auto",
                   rate: int | None = None) -> int:
    return follow_game(platform, _show(out), out, duration, clock, sleep, font_set, rate)


def _run(args: argparse.Namespace) -> int:
    font_set = font_set_setting(args.font_set)
    if args.recording:
        return events_of_recording(data.recording_path(args.recording), font_set=font_set)
    return events_of_game(duration=args.duration, font_set=font_set, rate=rate_setting())


COMMAND = ("events", "Show what changes in the game, or in a recording, as it happens", add_arguments, _run)
