"""What `leafpeek read` and `leafpeek events` share: following the running game or a recording in the terminal."""

from __future__ import annotations

import argparse
import sys
import time
from collections.abc import Callable
from pathlib import Path
from typing import TextIO

from leafpeek.engine.inputs import FrameInput, LocalCapture, Observation, Replay
from leafpeek.frames import recording
from leafpeek.platform import Platform, UnsupportedPlatform

Show = Callable[[Observation, float], None]  # an observation, and the time that counts as 0


class _Sleep:
    def __init__(self, sleep: Callable[[float], None]) -> None:
        self._sleep = sleep

    def wait(self, seconds: float) -> bool:
        self._sleep(seconds)
        return False


def follow_recording(path: Path, show: Show, out: TextIO) -> int:
    return _follow(Replay(path), lambda seen: show(seen, 0.0), out, None, time.monotonic, time.sleep)


def follow_game(platform: Platform | None, show: Show, out: TextIO, duration: float | None = None,
                clock: Callable[[], float] = time.monotonic, sleep: Callable[[float], None] = time.sleep) -> int:
    started, waiting = clock(), False

    def live(seen: Observation) -> None:
        nonlocal waiting
        show(seen, started)
        if seen.window is None and not waiting:
            print("waiting for the game window", file=out, flush=True)
        waiting = seen.window is None

    return _follow(LocalCapture(platform, clock=clock), live, out, duration, clock, sleep)


def _follow(source: FrameInput, show: Callable[[Observation], None], out: TextIO, duration: float | None,
            clock: Callable[[], float], sleep: Callable[[float], None]) -> int:
    started, stopped = clock(), _Sleep(sleep)
    try:
        source.open()
        while (duration is None or clock() - started < duration) and (seen := source.next(stopped)) is not None:
            show(seen)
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
