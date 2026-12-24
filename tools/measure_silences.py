"""How long a player at the most gives no sign of themselves, over recordings: for "the Progression Tracker pauses by itself while the player is away".

    python tools/measure_silences.py [--away SECONDS] RECORDING...

Each RECORDING is the name of a recording in the data folder, or its folder. Each unbroken stretch of it is measured by itself with `leafpeek.helpers.presence`, as the
tracker uses it. Prints the longest time without a sign, with every sign and with those alone that are read whatever the player has turned on (the status bar and the gain
messages), how often each sign came, and for how long the player was taken to be away with so many SECONDS (60, half of what the tracker takes).
Only seconds and the signs' fixed words: no name, no map and no other text read from the game. The recordings are only read."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

import cv2

from leafpeek.engine.inputs import FrameInput, Observation
from leafpeek.engine.loop import Engine
from leafpeek.frames import data, pictures
from leafpeek.helpers import BUILT_IN
from leafpeek.helpers.presence import GAP, Presence
from leafpeek.host.plugins import areas_for_plugins, plain
from leafpeek.platform.base import GameWindow, Rect, Size
from leafpeek.plugin import Area, Event, State, Value

ALWAYS = "exp", "hp", "mp"  # the values that are read whatever is turned on; the gain messages come as events


class Recorded(FrameInput):
    def __init__(self, system: str) -> None:
        self.pictures_from = system

    def next(self, stopped):
        return None


class Measured:
    """One choice of signs."""

    def __init__(self, away_after: float, every_sign: bool) -> None:
        self.away_after, self.every_sign, self.longest, self.away, self.count = away_after, every_sign, 0.0, 0.0, Counter()

    def begin(self, time: float) -> None:
        self.presence, self.since = Presence(time, self.away_after), time

    def take(self, events: list[Event], state: State, step: float) -> None:
        if not self.every_sign:
            state = State(state.time, {name: value for name, value in state.values.items() if name in ALWAYS}, {}, picture_time=state.picture_time)
        for silence in [*map(self.presence.hear, events), self.presence.see(state)]:
            if silence is not None:
                self.count[silence.sign] += 1
                self.since = silence.end
        self.longest = max(self.longest, state.time - self.since)
        self.away += step if self.presence.away_since is not None else 0


def measure(folder: Path, away_after: float) -> str:
    lines = [json.loads(line) for line in (folder / "recording.jsonl").read_text(encoding="utf-8").splitlines()]
    system = next(line.get("platform", "windows") for line in lines if line["type"] == "header")
    kinds = {"every sign": Measured(away_after, True), "status bar and messages": Measured(away_after, False)}
    engine = last = None
    seconds, number = 0.0, 0
    for line in (line for line in lines if line["type"] == "frame"):
        pixels, now = pictures.read(str(folder / line["file"])), line["t"]
        if pixels is None:
            continue
        begins = last is None or not 0 <= now - last <= GAP
        if begins:
            engine, last = Engine(Recorded(system), helpers=BUILT_IN), now
            for one in kinds.values():
                one.begin(now)
        height, width = pixels.shape[:2]
        told = engine.process(Observation(now, GameWindow(1, "", "", Rect(0, 0, width, height), Size(width, height)), pixels, None))
        events = [] if begins else [Event(event.kind, event.stint, event.time, event.sequence, event.data) for event in told]
        values, looked = engine.state._of_one_picture()
        state = State(now, {name: Value(plain(value.value), value.read_at, value.visible) for name, value in values.items()},
                      {name: Area(**area) for name, area in areas_for_plugins(looked.areas).items()}, picture_time=now)
        for one in kinds.values():
            one.take(events, state, now - last)
        seconds, last, number = seconds + now - last, now, number + 1
    return f"{folder.name}: {seconds:.0f} s, {number} pictures\n" + "\n".join(
        f"  {kind}: longest without one {one.longest:.1f} s, away for {one.away:.0f} s; " + ", ".join(f"{sign} {count}" for sign, count in one.count.most_common())
        for kind, one in kinds.items())


def main() -> None:
    parser = argparse.ArgumentParser(description="The longest time without a sign of the player, over recordings.")
    parser.add_argument("--away", type=float, default=60.0, metavar="SECONDS")
    parser.add_argument("recording", nargs="+")
    cv2.setNumThreads(1)
    given = parser.parse_args()
    for name in given.recording:
        print(measure(Path(data.recording_path(name)), given.away), flush=True)


if __name__ == "__main__":
    main()
