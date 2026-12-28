"""Python's own tests of `leafpeek host-process`, run once more against Rust's (tools/answers_host_process.py; rust/books/tests-host-plugins.md)."""

from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
RUST = ROOT / "rust" / "target" / "debug" / ("leafpeek-dev.exe" if sys.platform == "win32" else "leafpeek-dev")
FILES = [f"tests/test_host_process{more}.py" for more in ("", "_less", "_server")]
OTHERS = "time_zone or times_are_in"  # the time zone belongs to the program `leafpeek`, not to this process


@pytest.mark.skipif(not RUST.exists(), reason="the Rust program is not built: cargo build -p leafpeek-dev")
def test_python_s_own_tests_of_the_process_hold_for_rust():
    path = os.pathsep.join([str(ROOT), str(ROOT / "tools")])
    done = subprocess.run([sys.executable, "-m", "pytest", "-n", "0", "-q", "-p", "answers_host_process", "-k", f"not ({OTHERS})", *FILES],
                          cwd=ROOT, env={**os.environ, "PYTHONPATH": path, "PYTHONUTF8": "1"}, capture_output=True, text=True, encoding="utf-8")
    assert done.returncode == 0, done.stdout[-6000:] + done.stderr[-2000:]
    compared = re.search(r"compared with Rust: (\d+) messages, (\d+) questions, (\d+) pictures read, (\d+) programs", done.stdout)
    assert compared and all(int(count) > 20 for count in compared.groups()), done.stdout[-2000:]
