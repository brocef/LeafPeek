"""The answer book of `leafpeek check-rules` for the Rust program (`tools/answers_rules.py`)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools"))

import answers_rules  # noqa: E402


@pytest.mark.skipif(sys.platform == "win32", reason="the book has what Python answers on a Mac, and on Windows paths, line ends, the words of errors and a few pixels are others; Rust is compared with it on both")
def test_python_still_gives_the_book_s_answers():
    assert answers_rules.differences() == []
