"""Windows only: whether a program a plugin starts outside its group (CREATE_BREAKAWAY_FROM_JOB) survives the group's end, by
the flags it was started with and by how soon after its start the group ends (work item
2026-12-17-windows-a-program-a-plugin-starts-outside-its-group-can-end-with-the-group-if-the-group-ends-just-after).

A stand-in plugin is started as LeafPeek starts a plugin: with no console window (CREATE_NO_WINDOW), in a job of its own made by
LeafPeek's `_jobs`, which ends everything in it when closed and lets a program leave. Once it is in its job, it starts a program
with the flags tested and says so. This program then ends the job after the delay tested. The started program writes `started`
as its first line of Python and `alive` one second later; it survived when `alive` is written. Everything goes in a new
temporary folder, deleted at the end. No variant opens a window (CREATE_NEW_CONSOLE would, once a round).
Run with a virtual environment's Python, each round with DETACHED_PROCESS can leave a hidden console in Windows Terminal.

    python tools/measure_breakaway.py [repeats] [delays in ms, comma-separated]

For example `20 10,12,15,20,30`. The defaults are 5 and 0,2,5,10,20,50,100,200.
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
import time
from pathlib import Path

from leafpeek.platform.win import _jobs

CREATE_NO_WINDOW = 0x08000000
CREATE_BREAKAWAY_FROM_JOB = 0x01000000
DETACHED_PROCESS = 0x00000008

FLAGS = {
    "no flags (stays in the group; every one should end)": 0,
    "CREATE_BREAKAWAY_FROM_JOB alone (shares the plugin's hidden console)": CREATE_BREAKAWAY_FROM_JOB,
    "CREATE_BREAKAWAY_FROM_JOB | DETACHED_PROCESS (no console)": CREATE_BREAKAWAY_FROM_JOB | DETACHED_PROCESS,
    "CREATE_BREAKAWAY_FROM_JOB | CREATE_NO_WINDOW (a hidden console of its own)": CREATE_BREAKAWAY_FROM_JOB | CREATE_NO_WINDOW,
}
DELAYS_MS = [0, 2, 5, 10, 20, 50, 100, 200]

CHILD = """
import sys, time
from pathlib import Path
folder = Path(sys.argv[1])
(folder / "started").write_text("")
time.sleep(1)
(folder / "alive").write_text("")
"""

PLUGIN = """
import subprocess, sys
sys.stdin.readline()  # once it is in its job
subprocess.Popen([sys.executable, "-c", sys.argv[1], sys.argv[2]], creationflags=int(sys.argv[3]),
                 stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
print("started", flush=True)
sys.stdin.readline()  # until its job ends it
"""


def one_round(flags: int, delay_ms: int, folder: Path) -> tuple[bool, bool]:
    """Whether the program ran its first line of Python, and whether it was still running a second later."""
    folder.mkdir()
    job = _jobs.new_job()
    try:
        plugin = subprocess.Popen([sys.executable, "-c", PLUGIN, CHILD, str(folder), str(flags)], creationflags=CREATE_NO_WINDOW,
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        _jobs.assign(job, int(plugin._handle))
        plugin.stdin.write("go\n")
        plugin.stdin.flush()
        if plugin.stdout.readline().strip() != "started":
            raise RuntimeError("the stand-in plugin did not start its program")
        end = time.perf_counter() + delay_ms / 1000
        while time.perf_counter() < end:  # a busy wait: a sleep on Windows can be 15 ms late
            pass
        _jobs.terminate(job)
        plugin.wait(10)
    finally:
        _jobs.close(job)
    deadline = time.monotonic() + 3  # the program writes `alive` one second after it starts
    while not (folder / "alive").exists() and time.monotonic() < deadline:
        time.sleep(0.02)
    return (folder / "started").exists(), (folder / "alive").exists()


def main() -> None:
    if sys.platform != "win32":
        raise SystemExit("This measures Windows job objects; run it on Windows.")
    repeats = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    delays = [int(d) for d in sys.argv[2].split(",")] if len(sys.argv) > 2 else DELAYS_MS
    with tempfile.TemporaryDirectory() as temporary:
        number = 0
        for name, flags in FLAGS.items():
            print(name)
            for delay in delays:
                results = []
                for _ in range(repeats):
                    number += 1
                    results.append(one_round(flags, delay, Path(temporary) / str(number)))
                alive = sum(a for _, a in results)
                started_only = sum(s and not a for s, a in results)
                late = f", {started_only} ran Python and then ended" if started_only else ""
                print(f"  group ended {delay:>3} ms after the start: {alive}/{repeats} survived{late}", flush=True)


if __name__ == "__main__":
    main()
