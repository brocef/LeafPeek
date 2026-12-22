"""What reading fewer pictures a second costs the readers (the 2026-12-21 faster-share item, M1).

It reads native recordings in the data folder through the engine, with the built-in readers and helpers: every picture, one picture
in 2 (each of the 2 starts), and one in 4 (each of the 4 starts); the starts are averaged. A recording at 4 pictures a second so
compares 4, 2 and 1 a second; one at 8 a second (the item's M4) compares 8, 4 and 2. It prints, for each recording:

- the gain messages told (EXP, mesos, items), how far the status bar's EXP rose in the pictures read, and the EXP told beyond that
  rise, which is what a message told twice would add (where the status bar reads; the same amount told twice in a row is no sign
  of it, since killing the same monster again gives the same EXP); for mesos and items there is nothing to check them against, so
  a reading that tells more of them than a reading of more pictures is the sign to look for;
- the seconds from the last picture that read the first map's name (in the reading of every picture) to the first that reads a new one;
- the distinct shop rows read (NPC and player shops), and the distinct item names read in descriptions.

A recording of a doubled interface (2,000 pixels wide or more) is first made as Chrome on a Mac sends it (`tests/chrome_like.py`) and
read as a browser's picture, as `browser-app` reads it; one of the normal size is read as it is, since most readers do not read a
browser's pictures at that size (docs/compatibility.md). Only counts, seconds and item names are printed; no player's name. It
writes nothing, learns no item, and runs at a lower priority.

    .venv/bin/python tools/measure_fewer_pictures.py RECORDING [RECORDING ...]
"""

from __future__ import annotations

import argparse
import os
import statistics
import sys
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tests"))  # for chrome_like, the tests' Chrome

from chrome_like import chrome_like  # noqa: E402

from leafpeek import Engine  # noqa: E402
from leafpeek.engine.inputs import Observation  # noqa: E402
from leafpeek.frames import data, recording, replay  # noqa: E402
from leafpeek.helpers import BUILT_IN  # noqa: E402

SCHEDULES = {"every picture": 1, "one in 2": 2, "one in 4": 4}
DOUBLED = 2000  # pictures at least this wide show a doubled interface


@dataclass
class Read:
    """What one engine told over a recording, reading one picture in `step` from `start`."""

    step: int
    start: int
    engine: Engine
    gains: list[tuple[float, str, object]] = field(default_factory=list)  # when, kind, amount (or item and count)
    exps: list[int] = field(default_factory=list)  # the status bar's EXP, as accepted after each picture
    maps: list[tuple[float, str | None]] = field(default_factory=list)  # the map's name after each picture, None when none
    shop_rows: set = field(default_factory=set)
    described: set = field(default_factory=set)

    def take(self, at: float, window, pixels) -> None:
        for event in self.engine.process(Observation(at, window, pixels, None)):
            if event.kind in ("exp_received", "mesos_gained"):
                self.gains.append((event.time, event.kind, event.data["amount"]))
            elif event.kind == "item_gained":
                self.gains.append((event.time, event.kind, (event.data["item"], event.data["count"])))
        values = self.engine.state.snapshot()
        exp = values.get("exp")
        if exp is not None and exp.visible and isinstance(exp.value, int):
            self.exps.append(exp.value)
        found = values.get("map")
        self.maps.append((at, getattr(found.value, "name", None) if found is not None and found.visible else None))
        shop = values.get("shop")
        if shop is not None and shop.visible and shop.value is not None:
            self.shop_rows |= {("shop", row.name, row.price) for row in (*shop.value.stock, *shop.value.own) if row is not None}
        own = values.get("player_shop")
        if own is not None and own.visible and own.value is not None:
            self.shop_rows |= {("player shop", row.name, row.price, row.count) for row in own.value.rows if row is not None}
        told = values.get("descriptions")
        if told is not None and told.visible and told.value:
            self.described |= {d.name for d in told.value if getattr(d, "name", None)}

    def told(self) -> dict[str, float]:
        kinds = Counter(kind for _, kind, _ in self.gains)
        exp = sum(a for _, k, a in self.gains if k == "exp_received")
        rise = exp_rise(self.exps)
        return {"EXP messages": kinds["exp_received"],
                "EXP told": exp,
                "EXP rise seen": rise,
                "EXP told beyond the rise": max(0, exp - rise) if rise else 0,
                "meso messages": kinds["mesos_gained"],
                "mesos told": sum(a for _, k, a in self.gains if k == "mesos_gained"),
                "items told": sum(a[1] for _, k, a in self.gains if k == "item_gained"),
                "shop rows read": len(self.shop_rows),
                "items described": len(self.described)}


def exp_rise(exps: list[int]) -> int:
    return sum(max(0, b - a) for a, b in zip(exps, exps[1:]))


def map_seconds(every: Read, read: Read) -> float | None:
    """Seconds from the last picture that read the first map's name, in the reading of every picture, to the first picture of
    `read` that reads another; None without a change of map."""
    names = [(at, name) for at, name in every.maps if name is not None]
    if not names:
        return None
    first = names[0][1]
    later = [at for at, name in names if name != first]
    if not later:
        return None
    left = max(at for at, name in names if name == first and at < later[0])
    new = [at for at, name in read.maps if name is not None and name != first and at > left]
    return new[0] - left if new else None


def _lower_priority() -> None:
    try:
        if os.name == "nt":
            import ctypes
            ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)  # below normal
        else:
            os.nice(10)
    except Exception:
        pass


def measure(path: Path) -> None:
    frames = [entry for entry in recording.read_entries(path) if entry["type"] == "frame"]
    if len(frames) < 4:
        print(f"{path.name}: {len(frames)} pictures, too few.")
        return
    gaps = [b["t"] - a["t"] for a, b in zip(frames, frames[1:])]
    first = replay.load_pixels(path, frames[0])
    browser = first.shape[1] >= DOUBLED
    reads = {name: [Read(step, start, Engine(helpers=BUILT_IN, browser=browser)) for start in range(step)]
             for name, step in SCHEDULES.items()}
    for number, entry in enumerate(frames):
        pixels = first if number == 0 else replay.load_pixels(path, entry)
        if browser:
            pixels = chrome_like(pixels)
        window = replay.window_of(entry)
        for each in reads.values():
            for read in each:
                if number % read.step == read.start:
                    read.take(entry["t"], window, pixels)
    every = reads["every picture"][0]
    print(f"{path.name}: {len(frames)} pictures, {statistics.median(gaps):.3f} s apart (median), "
          f"{'doubled, read as Chrome on a Mac sends it' if browser else 'normal size, read as recorded'}; "
          f"the status bar's EXP rose {exp_rise(every.exps)} over every picture.")
    for name, each in reads.items():
        told = [read.told() for read in each]
        averaged = {key: statistics.mean(t[key] for t in told) for key in told[0]}
        seconds = [s for s in (map_seconds(every, read) for read in each) if s is not None]
        shown = ", ".join(f"{key} {value:g}" for key, value in averaged.items())
        print(f"  {name} ({len(each)} start{'s' if len(each) > 1 else ''}): {shown}"
              + (f", seconds to the new map's name {statistics.mean(seconds):.2f}" if seconds else ""), flush=True)
    items = sorted({str(a[0]) for _, k, a in every.gains if k == "item_gained"} | every.described)
    if items:
        print(f"  items told or described (every picture): {', '.join(items)}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("recordings", nargs="+", help="names in the data folder's recordings, or paths")
    args = parser.parse_args()
    _lower_priority()
    for name in args.recordings:
        path = Path(name) if Path(name).is_dir() else data.data_folder() / "recordings" / name
        if not path.is_dir():
            print(f"{name}: no such recording.")
            continue
        measure(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
