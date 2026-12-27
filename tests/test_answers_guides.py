"""The answer book of the collection guides (tools/answers_guides.py): Python still answers as it says."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "tools"))

import answers_guides as book  # noqa: E402


def test_python_answers_as_the_book_says():
    assert book.BOOK.read_text(encoding="utf-8").splitlines() == book.written().splitlines()
