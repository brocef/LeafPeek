"""The commands' answer book (tools/answers_commands.py): Python still answers as it says, another answer is told, and nothing private gets into it."""

from __future__ import annotations

import copy
import gzip
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "tools"))

import answers_commands as book  # noqa: E402
import answers_commands_made as made  # noqa: E402

PARTS = 6


@pytest.fixture(scope="module")
def cases():
    return book.read()


@pytest.mark.parametrize("part", range(PARTS))  # side by side
def test_python_answers_as_the_book_says(cases, part):
    assert list(book.differences(cases[part::PARTS])) == []


def test_the_book_has_the_cases_that_are_made_up_and_is_small(cases):
    assert [{name: what for name, what in case.items() if name != "answer"} for case in cases] == list(made.cases())
    assert book.BOOK.stat().st_size < 2_000_000


def test_the_book_holds_nothing_of_a_computer_or_a_player(cases):
    text = gzip.decompress(book.BOOK.read_bytes()).decode()
    assert not re.search(r"[A-Za-z]:[\\/](?!/)|/Users/|/home/|AppData", text)
    for case in cases:
        book.refuse_names(case)


def test_a_seller_who_is_not_made_up_is_refused(cases):
    case = copy.deepcopy(next(case for case in cases if case["case"] == "price"))
    rows = case["files"][made.DATABASE]["database"]["rows"]
    table = next(name for name, found in rows.items() if "Shop A" in str(found))
    rows[table] = [["Somebody" if value == "Shop A" else value for value in row] for row in rows[table]]
    with pytest.raises(ValueError, match="1 names of sellers"):
        book.refuse_names(case)


@pytest.mark.parametrize("name, change, told", [
    ("version", lambda answer: answer.update(exit=1), "exit"), ("record", lambda answer: answer["files"].popitem(), "files"),
    ("doctor", lambda answer: answer["out"].pop(), "out"), ("overlay --join without a page", lambda answer: answer.pop("err"), "err"),
    ("recording info, no-lines", lambda answer: answer.pop("fails"), "fails")])
def test_another_answer_is_told(cases, name, change, told):
    case = copy.deepcopy(next(case for case in cases if case["case"] == name))
    change(case["answer"])
    assert list(book.differences([case])) == [f"{name}: {told}"]


def test_a_case_that_would_open_a_port_stops_the_book():
    with pytest.raises(book.Started):
        book.answered({"case": "run", "command": ["run"]})


def test_written_again_the_book_is_the_same(cases, tmp_path):
    some = [case for case in made.cases() if case["command"][:1] in (["doctor"], ["record"], ["check-rules"])]
    book.write(some, tmp_path / "book.gz")
    names = {case["case"] for case in some}
    assert book.read(tmp_path / "book.gz") == [case for case in cases if case["case"] in names]
