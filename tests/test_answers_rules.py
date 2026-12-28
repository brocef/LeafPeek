"""The answer book of `leafpeek check-rules` for the Rust program (`tools/answers_rules.py`)."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools"))

import answers_rules  # noqa: E402


def test_python_still_gives_the_book_s_answers():
    assert answers_rules.differences() == []
