"""The overlay's answer book (tools/answers_overlay.py): Python still gives its answers, and the random cases are well formed."""

from __future__ import annotations

import gzip
import json
import random
import sys
import unicodedata
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import answers_overlay as book  # noqa: E402

LETTERS = "16.0.0"  # the version of Unicode with which the book was written; another Python can have another


@pytest.mark.skipif(sys.platform == "win32", reason="the book has what Python answers on a Mac, and on Windows paths, line ends, the words of errors and a few pixels are others; Rust is compared with it on both")
def test_python_gives_the_books_answers():
    if unicodedata.unidata_version != LETTERS:
        pytest.skip(f"this Python has Unicode {unicodedata.unidata_version}, and the book was written with {LETTERS}")
    kept, now = gzip.decompress(book.BOOK.read_bytes()).decode().splitlines()[1:], book.book().splitlines()[1:]
    assert len(kept) == len(now)
    assert [json.loads(old)["case"] for old, new in zip(kept, now, strict=True) if old != new] == []


@pytest.mark.parametrize("part", book.PARTS)
def test_random_cases_can_be_asked(part):
    lines = list(book.lines(book.PARTS[part].random_cases(random.Random(5), 4)))
    assert len(lines) == 5
    assert all(json.loads(line)["function"] in book.ASKED for line in lines[1:])
