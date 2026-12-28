"""Python still gives the answers of the book with which Rust's page server, overlay link, icons, logs and words are compared (tools/answers_server.py)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.skipif(sys.platform == "win32", reason="the cases have paths, links and time zones as a Mac writes them")
def test_python_still_gives_the_answers_of_the_book(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "tools"))
    import answers_server

    made = "".join(answers_server.lines(answers_server.cases())).splitlines()[1:]  # the first line names LeafPeek's version
    kept = answers_server.BOOK.read_text(encoding="ascii").splitlines()[1:]
    assert len(made) == len(kept)
    assert not [number for number, (one, other) in enumerate(zip(made, kept), 1) if one != other]


def test_the_book_stays_small():
    assert (ROOT / "rust/books/server.jsonl").stat().st_size < 2_000_000
