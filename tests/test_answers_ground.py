"""The book of what a plugin draws (tools/answers_ground.py): Python still gives its answers, and every part, shape and odd value has its case."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import answers_ground as book  # noqa: E402
import answers_ground_cases as made  # noqa: E402
from leafpeek.host import ui_parts  # noqa: E402


@pytest.mark.skipif(sys.platform == "win32", reason="the book has what Python answers on a Mac, and on Windows paths, line ends, the words of errors and a few pixels are others; Rust is compared with it on both")
def test_python_gives_the_books_answers():
    kept = book.BOOK.read_text(encoding="ascii").splitlines()[1:]
    now = list(book.lines(made.cases()))[1:]
    assert len(kept) == len(now)
    different = [number for number, (one, other) in enumerate(zip(now, kept), 1) if one.rstrip("\n") != other]
    assert not different


def test_every_part_shape_and_field_is_among_the_whole_ones():
    parts = json.dumps(made.PARTS)
    assert {part["type"] for part in made.PARTS if "type" in part} == set(ui_parts.PARTS)
    assert {shape["shape"] for shape in made.SHAPES} == {*ui_parts.SHAPES, *ui_parts.OLD_SHAPES}
    assert all(f'"{field}"' in parts for field in ui_parts.VALUE_FIELDS)


def test_a_change_leaves_the_first_one_as_it_was():
    first = {"a": [1, {"b": 2}]}
    assert made.with_change(first, ("a", 1, "b"), 3) == {"a": [1, {"b": 3}]}
    assert made.with_change(first, ("a", 0), drop=True) == {"a": [{"b": 2}]}
    assert first == {"a": [1, {"b": 2}]}
