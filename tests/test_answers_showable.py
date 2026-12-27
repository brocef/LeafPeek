"""The book of what of a picture may be shown to somebody else (tools/answers_showable.py): Python still gives its answers."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))


def test_python_gives_the_books_answers():
    import answers_showable as book

    kept = book.BOOK.read_text(encoding="ascii").splitlines()
    now = [one.rstrip("\n") for one in book.lines(book.of_the_book())]
    assert len(kept) == len(now) and [number for number, (one, other) in enumerate(zip(now, kept)) if one != other] == []
