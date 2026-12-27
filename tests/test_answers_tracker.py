"""The answer book of the Progression Tracker (tools/answers_tracker.py): Python still gives what it says. In a program of its own, since the tool loads the
counting rule with its one loop over a set in the order of the names, which no other test shall see."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent


def test_python_still_gives_the_book_s_answers():
    """Each fifth sequence; `python tools/answers_tracker.py check` asks them all."""
    done = subprocess.run([sys.executable, str(ROOT / "tools" / "answers_tracker.py"), "check", "--every", "5"], capture_output=True, text=True, encoding="utf-8", timeout=300)
    assert done.returncode == 0, done.stdout + done.stderr


def test_the_book_is_small_enough():
    book = ROOT / "rust" / "books" / "tracker.jsonl"
    assert book.stat().st_size < 2_000_000
