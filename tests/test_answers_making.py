"""The answer book of the commands that make tables and letters (tools/answers_making.py): Python still answers as it says, and nothing of a computer gets into it."""

from __future__ import annotations

import copy
import gzip
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "tools"))

import answers_making as book  # noqa: E402
import answers_making_made as made  # noqa: E402

PARTS = 8


@pytest.fixture(scope="module")
def cases():
    return book.read()


@pytest.mark.skipif(sys.platform == "win32", reason="the book has what Python answers on a Mac, and on Windows paths, line ends, the words of errors and a few pixels are others; Rust is compared with it on both")
@pytest.mark.parametrize("part", range(PARTS))  # side by side
def test_python_answers_as_the_book_says(cases, part):
    assert list(book.differences(cases[part::PARTS])) == []


def test_the_book_has_the_cases_that_are_made_up_and_is_small(cases):
    assert [{name: what for name, what in case.items() if name != "answer"} for case in cases] == list(made.cases())
    assert book.BOOK.stat().st_size < 2_500_000


def test_the_book_holds_nothing_of_a_computer(cases):
    text = gzip.decompress(book.BOOK.read_bytes()).decode()
    assert not re.search(r"[A-Za-z]:\\\\|/Users/|/home/|AppData", text)


@pytest.mark.parametrize("name, change", [
    ("what titles teach 1", lambda answer: answer.update(stop="another")), ("collect, a whole guide", lambda answer: answer["files"].popitem()),
    ("minimap-font, two letters", lambda answer: answer.update(out="")), ("build-templates, frame 2 alone", lambda answer: answer.update(exit=3))])
def test_another_answer_is_told(cases, name, change):
    case = copy.deepcopy(next(case for case in cases if case["case"] == name))
    change(case["answer"])
    assert list(book.differences([case])) == [name]
