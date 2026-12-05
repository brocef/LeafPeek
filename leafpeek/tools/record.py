"""`leafpeek record`: free-form recording of the game window (milestone 0 spec, "leafpeek record")."""

from __future__ import annotations

import argparse
import queue
import sys
import threading
import time
from collections.abc import Callable
from pathlib import Path
from typing import TextIO

from leafpeek.frames import data
from leafpeek.frames.recording import RecordingWriter
from leafpeek.platform import Platform, UnsupportedPlatform
from leafpeek.tools.capture_loop import CaptureLoop


def status_line(loop: CaptureLoop) -> str:
    s = loop.status
    if s.window is None:
        where = "waiting for the game window" if not s.seen_window else "the game window is gone; waiting for it"
    else:
        where = f"drawing size {s.window.drawing.width} × {s.window.drawing.height}"
        if s.last_reason is not None:
            where += f", no picture: {s.last_reason.value}"
    return f"frames: {s.frames}  failures: {s.failures}  {where}"


def read_typed_lines(into: queue.Queue) -> None:
    """Puts each line typed on standard input into the queue (runs on its own thread)."""
    for line in sys.stdin:
        into.put(line.rstrip("\n"))


def record(platform: Platform, path: Path, rate: float = 4, duration: float | None = None, notes: str = "",
           typed: queue.Queue | None = None, clock: Callable[[], float] = time.monotonic,
           sleep: Callable[[float], None] = time.sleep, out: TextIO = sys.stdout) -> int:
    try:
        writer = RecordingWriter(path, notes=notes, clock=clock)
    except FileExistsError as error:
        print(f"error: {error}", file=out)
        return 1
    loop = CaptureLoop(platform, writer, rate, clock=clock, sleep=sleep)
    started = clock()
    last_status = None
    print(f"recording to {path}. Type a note and press Return to mark a moment; Ctrl+C stops.", file=out)
    try:
        while duration is None or clock() - started < duration:
            while typed is not None and not typed.empty():
                text = typed.get().strip()
                if text:
                    writer.note(text, at=clock())
            loop.run_once()
            if last_status is None or clock() - last_status >= 1.0:
                print(status_line(loop), file=out, flush=True)
                last_status = clock()
    except KeyboardInterrupt:
        print("\nstopped.", file=out)
    finally:
        writer.close()
    print(status_line(loop), file=out)
    print(f"saved {path}", file=out)
    return 0


def _add_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("name", help="the recording's name in the data folder, or a path for it")
    parser.add_argument("--rate", type=float, default=4, help="pictures per second, at most 10 (default 4)")
    parser.add_argument("--duration", type=float, help="stop after this many seconds (default: until Ctrl+C)")
    parser.add_argument("--note", default="", help="a note stored in the recording's header")


def _run(args: argparse.Namespace) -> int:
    from leafpeek import platform

    try:
        found = platform.current()
    except UnsupportedPlatform as error:
        print(f"error: {error}")
        return 1
    missing = found.permissions.missing()
    if missing:
        print(missing)
        return 1
    typed: queue.Queue = queue.Queue()
    threading.Thread(target=read_typed_lines, args=(typed,), daemon=True).start()
    try:
        return record(found, data.recording_path(args.name), args.rate, args.duration, args.note, typed)
    finally:
        found.frames.close()


COMMAND = ("record", "record the game window to a recording", _add_arguments, _run)
