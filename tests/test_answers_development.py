"""The Development plugin's answer book (tools/answers_development.py): Python still answers as it says, and it is small."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "tools"))

import answers_development as book  # noqa: E402


def test_python_answers_as_the_book_says():
    assert json.loads(json.dumps(list(book.made()))) == book.read()
    assert book.BOOK.stat().st_size < 500_000
