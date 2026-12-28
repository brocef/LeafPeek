"""The answer book of the commands that cut the game's drawing from recordings (tools/answers_cutting.py): Python still answers as it says, and nothing of a computer gets into it."""

from __future__ import annotations

import copy
import gzip
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "tools"))

import answers_cutting as book  # noqa: E402


@pytest.fixture(scope="module")
def cases():
    return book.read()


@pytest.mark.skipif(sys.platform == "win32", reason="the book has what Python answers on a Mac, and on Windows paths, line ends, the words of errors and a few pixels are others; Rust is compared with it on both")
@pytest.mark.parametrize("part", range(4))  # side by side
def test_python_answers_as_the_book_says(cases, part):
    assert list(book.differences(cases[part::4])) == []


def test_the_book_has_the_cases_that_are_made_up_and_is_small(cases):
    assert [case["case"] for case in cases] == [case["case"] for case in book.cases()]
    assert book.BOOK.stat().st_size < 2_000_000


def test_the_book_holds_nothing_of_a_computer():
    text = gzip.decompress(book.BOOK.read_bytes()).decode()
    assert not re.search(r"[A-Za-z]:\\\\|/Users/|/home/|AppData", text)


@pytest.mark.parametrize("name, change", [("learn-pictures, a new item", lambda answer: answer["files"].popitem()), ("cut-pointer-hand, a new form", lambda answer: answer.update(exit=0))])
def test_another_answer_is_told(cases, name, change):
    case = copy.deepcopy(next(case for case in cases if case["case"] == name))
    change(case["answer"])
    assert list(book.differences([case])) == [name]
