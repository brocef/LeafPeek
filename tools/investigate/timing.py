"""How long captures took at each window size, from recordings (findings question 8).

    .venv/bin/python tools/investigate/timing.py RECORDING [RECORDING ...]
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

from leafpeek.frames import data, recording


def times(paths: list[Path]) -> dict[tuple[int, int], list[float]]:
    """Capture times in seconds by drawing size. Frames recorded before captures were timed are left out."""
    found: dict[tuple[int, int], list[float]] = {}
    for path in paths:
        for e in recording.read_entries(path):
            if e["type"] == "frame" and "took" in e:
                found.setdefault((e["drawing"]["width"], e["drawing"]["height"]), []).append(e["took"])
    return found


def main() -> int:
    print("window | captures | median | mean | 95% at or under | slowest")
    for (width, height), took in sorted(times([data.recording_path(n) for n in sys.argv[1:]]).items()):
        ms = 1000 * np.array(took)
        print(f"{width} × {height} | {len(ms)} | {np.median(ms):.1f} ms | {ms.mean():.1f} ms | "
              f"{np.percentile(ms, 95):.1f} ms | {ms.max():.1f} ms")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
