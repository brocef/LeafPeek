"""`leafpeek collect`: guided data collection from a collection guide (milestone 0 spec, "leafpeek collect").

For each step it shows the instructions, waits until the game window has the expected size, asks the player to
confirm the in-game settings it cannot see, then records for the step's duration with a countdown. While a step
records, Return ends it early, `r` then Return redoes it and `s` then Return skips it. One guide gives one
recording, written in the same format as `leafpeek record`.

Frames are sampled as they arrive (only the kept names are remembered, not the pictures), and the samples of a
step attempt are used only if that attempt is not discarded. After the last step, or Ctrl+C, it writes
`samples.jsonl`, pre-fills each sampled frame's label with the step's declared display settings, lists the
recording in the data folder's `collection.yaml` under the guide's set, and prints a summary.
"""

from __future__ import annotations

import argparse
import json
import queue
import sys
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import TextIO

import yaml

from leafpeek.frames import data, labels, sampling
from leafpeek.frames.recording import RecordingWriter
from leafpeek.frames.guide import Guide, GuideError, Step, load
from leafpeek.platform import Platform, UnsupportedPlatform
from leafpeek.platform.base import Frame
from leafpeek.tools.capture_loop import CaptureLoop
from leafpeek.tools.record import read_typed_lines, status_line

DRAFTED_BY = "leafpeek collect"
POLL = 0.1


@dataclass
class Outcome:
    samples: dict[str, list[str]] = field(default_factory=dict)  # step id → sampled frame files, kept attempts only
    skipped: list[str] = field(default_factory=list)
    redone: list[str] = field(default_factory=list)
    interrupted: str | None = None
    failures: int = 0  # capture failures over every attempt, kept or not


class _Interaction:
    def __init__(self, typed: queue.Queue, clock: Callable[[], float], sleep: Callable[[float], None], out: TextIO):
        self.typed, self.clock, self.sleep, self.out = typed, clock, sleep, out

    def say(self, text: str = "") -> None:
        print(text, file=self.out, flush=True)

    def poll(self) -> str | None:
        try:
            return self.typed.get_nowait().strip().lower()
        except queue.Empty:
            return None

    def wait_line(self) -> str:
        while True:
            line = self.poll()
            if line is not None:
                return line
            self.sleep(POLL)

    def drain(self) -> None:
        while self.poll() is not None:
            pass


def _wait_for_window(platform: Platform, step: Step, io: _Interaction) -> None:
    said = None
    while True:
        window = platform.windows.find_game_window()
        if window is None:
            message = "waiting for the game window: open the game"
        elif step.window and (window.drawing.width, window.drawing.height) != step.window:
            message = (f"the game window is {window.drawing.width} × {window.drawing.height}; "
                       f"set it to {step.window[0]} × {step.window[1]}")
        else:
            # Shown at every step, also when it is already right (spec: the tool shows the current size).
            io.say(f"the game window is {window.drawing.width} × {window.drawing.height}: good")
            return
        if message != said:
            io.say(message)
            said = message
        io.sleep(0.5)


def _settings_text(step: Step) -> str:
    f = step.settings["filter"]
    return f"UI Size {step.settings['ui_size'].capitalize()}, filter {'on' if f else 'off' if f is False else 'either'}"


def _run_step(platform: Platform, writer: RecordingWriter, guide: Guide, step: Step, number: int,
              outcome: Outcome, io: _Interaction) -> None:
    attempt = 0
    while True:
        io.say(f"\n=== step {number} of {len(guide.steps)}: {step.id} ===")
        io.say(step.instructions)
        size = f"{step.window[0]} × {step.window[1]}" if step.window else "any size"
        io.say(f"window: {size}{', full screen' if step.full_screen else ''}; settings: {_settings_text(step)}; "
               f"{step.duration:g} s at {step.rate:g} per second")
        _wait_for_window(platform, step, io)
        io.drain()
        io.say("Check the settings above in the game, then press Return to start (s then Return skips this step).")
        if io.wait_line() == "s":
            outcome.skipped.append(step.id)
            io.say(f"skipped {step.id}")
            return
        attempt += 1
        sampler = sampling.make(step.sample, guide.threshold)
        kept: list[str] = []

        def on_frame(frame: Frame, name: str) -> None:
            if sampler.offer(name, frame.pixels):
                kept.append(name)

        writer.entry({"type": "step", "id": step.id, "attempt": attempt, "settings": step.settings,
                      "instructions": step.instructions}, at=io.clock())
        loop = CaptureLoop(platform, writer, step.rate, clock=io.clock, sleep=io.sleep, on_frame=on_frame)
        started, action, last_shown = io.clock(), None, None
        io.say("recording. Return ends early, r then Return redoes, s then Return skips.")
        try:
            while io.clock() - started < step.duration:
                action = io.poll()
                if action is not None:
                    break
                loop.run_once()
                left = int(step.duration - (io.clock() - started) + 0.999)
                if left != last_shown:
                    io.say(f"  {left:3d} s left  {status_line(loop)}")
                    last_shown = left
        except KeyboardInterrupt:
            outcome.failures += loop.status.failures
            writer.entry({"type": "step_end", "id": step.id, "attempt": attempt, "discarded": True,
                          "ended": "interrupted"}, at=io.clock())
            outcome.interrupted = step.id
            raise
        outcome.failures += loop.status.failures
        ended = {None: "time", "": "early", "r": "redo", "s": "skip"}.get(action, "early")
        discarded = ended in ("redo", "skip")
        writer.entry({"type": "step_end", "id": step.id, "attempt": attempt, "discarded": discarded, "ended": ended},
                     at=io.clock())
        if ended == "redo":
            outcome.redone.append(step.id)
            io.say(f"redoing {step.id}")
            continue
        if ended == "skip":
            outcome.skipped.append(step.id)
            io.say(f"skipped {step.id}")
            return
        outcome.samples[step.id] = kept
        io.say(f"step {step.id} done: {len(kept)} samples")
        return


def _list_in_collection(name: str, chosen_set: str) -> None:
    if chosen_set == "none":
        return
    path = data.data_folder() / "collection.yaml"
    listed = (yaml.safe_load(path.read_text(encoding="utf-8")) if path.exists() else None) or {}
    for other in ("building", "checking"):
        if other != chosen_set and name in listed.get(other, []):
            listed[other].remove(name)
    listed.setdefault(chosen_set, [])
    if name not in listed[chosen_set]:
        listed[chosen_set].append(name)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(listed, sort_keys=True), encoding="utf-8", newline="\n")


def collect(platform: Platform, guide_path: Path, name: str | None = None, set_override: str | None = None,
            typed: queue.Queue | None = None, clock: Callable[[], float] = time.monotonic,
            sleep: Callable[[float], None] = time.sleep, out: TextIO = sys.stdout) -> int:
    try:
        guide = load(guide_path)
    except GuideError as error:
        print(f"error: {error}", file=out)
        return 1
    chosen_set = set_override or guide.set
    name = name or f"{Path(guide_path).stem}-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
    path = data.recording_path(name)
    try:
        writer = RecordingWriter(path, notes=f"guide {Path(guide_path).name}: {guide.purpose}",
                                 clock=clock)
    except FileExistsError as error:
        print(f"error: {error}", file=out)
        return 1
    io = _Interaction(typed if typed is not None else queue.Queue(), clock, sleep, out)
    outcome = Outcome()
    io.say(f"guide: {guide.purpose}\nrecording to {path} (set: {chosen_set})")
    try:
        for number, step in enumerate(guide.steps, start=1):
            _run_step(platform, writer, guide, step, number, outcome, io)
    except KeyboardInterrupt:
        io.say(f"\nstopped during {outcome.interrupted or 'a step'}; finished steps are kept.")
    finally:
        writer.close()

    by_step = {s.id: s for s in guide.steps}
    with open(path / "samples.jsonl", "w", encoding="utf-8") as file:
        for step_id, frames in outcome.samples.items():
            for frame in frames:
                file.write(json.dumps({"frame": frame, "step": step_id}) + "\n")
    for step_id, frames in outcome.samples.items():
        labels.prefill(path, frames, by_step[step_id].settings, DRAFTED_BY)
    _list_in_collection(name, chosen_set)

    io.say(f"\nsummary for {name}")
    io.say(f"frames: {writer.frame_count}")
    io.say(f"capture failures: {outcome.failures}")
    for step in guide.steps:
        if step.id in outcome.samples:
            io.say(f"  {step.id}: {len(outcome.samples[step.id])} samples")
    if outcome.skipped:
        io.say(f"skipped: {', '.join(outcome.skipped)}")
    if outcome.redone:
        io.say(f"redone: {', '.join(outcome.redone)}")
    if chosen_set != "none":
        io.say(f"listed in collection.yaml under {chosen_set}")
    return 0


def _add_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("guide", help="a collection guide, such as guides/example.yaml")
    parser.add_argument("--name", help="the recording's name (default: the guide's name and the time)")
    parser.add_argument("--set", dest="set_override", choices=("building", "checking", "none"),
                        help="the collection set, instead of the guide's")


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
        return collect(found, Path(args.guide), args.name, args.set_override, typed)
    finally:
        found.frames.close()


COMMAND = ("collect", "collect data guided by a collection guide", _add_arguments, _run)
