"""How long one answer's recount of a collection task takes: what the Development plugin's panel (`Panel._recount`) and the
collector (`TaskCollector._note`) do after each result (work item
2026-12-14-development-plugin-the-panel-and-the-collector-re-read-every-result-of-a-task-on-every-answer).

It makes a task folder of generated results in a new temporary folder, never in the data folder, and deletes it at the end.
Each result is a recording with the notes `task t` and the given number of picture lines (no pictures are written: counting
reads only `recording.jsonl` and `about.json`). It prints the first count, which reads every result, and then, as many times
as asked, the count after one more result of the same length is added, which is what each answer to a saved result costs.

    python tools/measure_recount.py <results> <picture lines in each> [repeats]

For example `300 1800`: three hundred recordings of 600 seconds at 3 pictures a second."""

from __future__ import annotations

import json
import sys
import tempfile
import time
from pathlib import Path

from leafpeek.host.collecting import count, newest

FRAME = {"type": "frame", "t": 0.0, "window": 20583, "geometry": {"x": -2560.0, "y": -260.0, "width": 2560, "height": 1440},
         "drawing": {"width": 2560, "height": 1440}, "format": "png", "file": "frames/000001.png"}


def make(results: Path, task: str, numbers: range, frames: int) -> None:
    for i in numbers:
        folder = results / task / f"{task}-{i}"
        folder.mkdir(parents=True)
        lines = [json.dumps({"type": "header", "format": 1, "created": "2026-12-14T10:00:00-05:00", "clock": "monotonic",
                             "platform": sys.platform, "notes": f"task {task}"})]
        lines += [json.dumps(FRAME | {"t": f / 3, "file": f"frames/{f + 1:06}.png"}) for f in range(frames)]
        (folder / "recording.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")


def recount(results: Path) -> tuple[float, int]:
    start = time.perf_counter()
    found = count(results, "t")
    newest(results, "t")
    return time.perf_counter() - start, found


def main() -> None:
    n, frames = int(sys.argv[1]), int(sys.argv[2])
    repeats = int(sys.argv[3]) if len(sys.argv) > 3 else 5
    with tempfile.TemporaryDirectory(prefix="leafpeek-measure-") as tmp:
        results = Path(tmp)
        make(results, "t", range(1, n + 1), frames)
        size = sum(p.stat().st_size for p in (results / "t").glob("*/recording.jsonl"))
        first, found = recount(results)
        assert found == n, f"counted {found} of {n}"
        after = []
        for extra in range(n + 1, n + 1 + repeats):
            make(results, "t", range(extra, extra + 1), frames)
            took, found = recount(results)
            assert found == extra, f"counted {found} of {extra}"
            after.append(took)
        print(f"{n} results of {frames} picture lines ({size / 1e6:.1f} MB of recording.jsonl): first count "
              f"{first * 1000:.1f} ms; each count after one more result {min(after) * 1000:.1f} to {max(after) * 1000:.1f} ms")


if __name__ == "__main__":
    main()
