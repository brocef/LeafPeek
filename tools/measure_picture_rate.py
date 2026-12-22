"""How often the browser share's pictures arrive, and how the page made them (the 2026-12-18 work item on the browser share's
picture rate).

It reads `leafpeek browser-share` for the given number of seconds, only looking unless given `--take` (the faster-share item, D3:
a program that only looks never sets the page's pace), and prints how many pictures a second
arrived, the gaps between them, and what the page told with each: whether it sent from its worker, whether it was in view, and
its times (from the frame before, drawing, encoding, sending). It writes nothing, and runs at a lower priority. The pictures stay
in memory and are dropped.

    .venv/bin/python tools/measure_picture_rate.py [--share 127.0.0.1:8772] [--seconds 60]
"""

from __future__ import annotations

import argparse
import os
import statistics
import sys
import time
from collections import Counter

from leafpeek.tools.browser_share import PORT, WAIT, latest, why


def _lower_priority() -> None:
    try:
        if os.name == "nt":
            import ctypes
            ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)  # below normal
        else:
            os.nice(10)
    except Exception:
        pass


def _spread(values: list[float]) -> str:
    if not values:
        return "none"
    ordered = sorted(values)
    return (f"median {statistics.median(ordered):.0f}, 10th percentile {ordered[len(ordered) // 10]:.0f}, "
            f"90th percentile {ordered[(len(ordered) * 9) // 10]:.0f}, most {ordered[-1]:.0f}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--share", default=f"127.0.0.1:{PORT}", help="the share's address")
    parser.add_argument("--seconds", type=float, default=60.0)
    parser.add_argument("--take", action="store_true",
                        help="take the pictures as a reader does, which sets the page's pace; by default it only looks")
    args = parser.parse_args()
    _lower_priority()
    arrivals: list[tuple[float, dict]] = []
    share, number = None, 0
    end = time.monotonic() + args.seconds
    while time.monotonic() < end:
        try:
            run, arrived, _, about = latest(args.share, number, watch=not args.take)
        except OSError as error:
            print(why(error, args.share, WAIT + 2), file=sys.stderr)
            return 1
        if run != share:
            share, number = run, 0
        if arrived:
            number = arrived
            arrivals.append((time.monotonic(), about))
    if len(arrivals) < 2:
        print(f"{len(arrivals)} pictures in {args.seconds:.0f} seconds.")
        return 1
    gaps = [(b[0] - a[0]) * 1000 for a, b in zip(arrivals, arrivals[1:])]
    told = [about for _, about in arrivals]
    changed = [about for about in told if not about.get("again")]
    span = arrivals[-1][0] - arrivals[0][0]
    print(f"{len(arrivals)} pictures in {span:.1f} s: {(len(arrivals) - 1) / span:.2f} a second; {len(changed)} changed, "
          f"{len(arrivals) - len(changed)} sent again unchanged.")
    print(f"Gaps between pictures (ms): {_spread(gaps)}.")
    print(f"From the worker: {dict(Counter(str(about.get('worker')) for about in told))}; "
          f"the page in view: {dict(Counter(str(about.get('visible')) for about in told))}.")
    for name in ("frame_gap_ms", "draw_ms", "png_ms", "send_ms"):
        values = [float(about[name]) for about in changed if name in about]
        print(f"{name}: {_spread(values)}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
