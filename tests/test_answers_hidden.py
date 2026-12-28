"""The answer book of hidden groups of drawings (tools/answers_hidden.py): Python still sends its messages, and leaves what it says."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_python_gives_the_messages_of_the_book():
    """In a program of its own, since the generator listens to every Analyzer from then on."""
    done = subprocess.run([sys.executable, str(ROOT / "tools" / "answers_hidden.py"), "check"], capture_output=True, text=True, encoding="utf-8", cwd=ROOT)
    assert done.returncode == 0, done.stdout + done.stderr
