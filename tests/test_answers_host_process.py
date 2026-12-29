"""Python's own tests of `leafpeek host-process`, run once more against Rust's (tools/answers_host_process.py; rust/books/tests-host-plugins.md)."""

from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

import test_host_process
from leafpeek import platform

ROOT = Path(__file__).parents[1]
RUST = ROOT / "rust" / "target" / "debug" / ("leafpeek-dev.exe" if sys.platform == "win32" else "leafpeek-dev")
PROGRAM = RUST.with_name(RUST.name.replace("leafpeek-dev", "leafpeek"))
FILES = [f"tests/test_host_process{more}.py" for more in ("", "_less", "_server")]
OTHERS = ("time_zone or times_are_in"  # the time zone belongs to the program `leafpeek`, not to this process
          # Version 0.4 differs on purpose, and Python leaves with 0.4.1: it has two panels more that are not needed, and it tells the Debugger of every picture in a
          # message that the Debugger in Python, which this test starts, does not know
          " or it_reads_only_what_the_plugins_that_are_on_need or never_uses_the_items_learned_on_the_computer")


@pytest.mark.skipif(not RUST.exists(), reason="the Rust program is not built: cargo build -p leafpeek-dev")
def test_python_s_own_tests_of_the_process_hold_for_rust():
    path = os.pathsep.join([str(ROOT), str(ROOT / "tools")])
    done = subprocess.run([sys.executable, "-m", "pytest", "-n", "0", "-q", "-p", "answers_host_process", "-k", f"not ({OTHERS})", *FILES],
                          cwd=ROOT, env={**os.environ, "PYTHONPATH": path, "PYTHONUTF8": "1"}, capture_output=True, text=True, encoding="utf-8")
    assert done.returncode == 0, done.stdout[-6000:] + done.stderr[-2000:]
    compared = re.search(r"compared with Rust: (\d+) messages, (\d+) questions, (\d+) pictures read, (\d+) programs", done.stdout)
    assert compared and all(int(count) > 20 for count in compared.groups()), done.stdout[-2000:]


@pytest.mark.skipif(not PROGRAM.exists(), reason="the Rust program is not built: cargo build -p leafpeek")
def test_a_player_s_host_in_rust_never_uses_the_items_learned_on_the_computer_it_runs_on(tmp_path, monkeypatch):
    """With the program that players have, whose Debugger is in Rust too. The run above leaves this test out."""
    def started(folder, stderr, more):
        environment = {**os.environ, "LEAFPEEK_DATA": str(folder / "data")}
        return platform.processes().start([str(PROGRAM), "host-process", str(folder / "player"), *more], stdin=-1, stdout=-1, stderr=stderr, env=environment, stoppable=True)

    monkeypatch.setattr(test_host_process, "start", started)
    test_host_process.test_a_player_s_host_never_uses_the_items_learned_on_the_computer_it_runs_on(tmp_path)
