"""The Market Analyzer's book of hard evenings (tools/answers_market_held.py): Python still answers as it says."""

from __future__ import annotations

import copy
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "tools"))

import answers_market_held as book  # noqa: E402


@pytest.fixture(scope="module")
def evenings():
    return book.read()


@pytest.mark.parametrize("part", range(4))
def test_python_answers_as_the_book_says(evenings, part):
    assert evenings[part::4] and list(book.differences(evenings[part::4])) == []


def test_every_way_to_hold_the_database_is_there_and_every_seller_that_it_refuses(evenings):
    steps = [step for _, them in evenings for step in them]
    assert {step["held"] for step in steps} == {None, *book.HOLDS}
    assert {evening["refuses"] for evening, _ in evenings} == {None, "Seller A", "Seller B"}
    said = "\n".join(line for step in steps for line in step["log"])
    for words in ("could not be saved yet", "cannot be read at the moment", "can be read again", "could not be kept", "IntegrityError: ", "OperationalError: "):
        assert words in said


def test_another_answer_is_told_with_its_first_step(evenings):
    evening, steps = copy.deepcopy(next(one for one in evenings if one[1][1]["held"] is None))
    steps[1]["log"] = ["something else"]
    assert [found.split(", step ")[1] for found in book.differences([(evening, steps)])] == ["2: log"]


def test_of_a_log_only_the_last_error_is_kept():
    first = 'Traceback (most recent call last):\n  File "a.py", line 1, in b\n    c()\nsqlite3.IntegrityError: one\n'
    second = 'Traceback (most recent call last):\n  File "a.py", line 2, in b\n    d()\n    ~^^\nValueError: two\n'
    link = "\nThe above exception was the direct cause of the following exception:\n\n"
    assert book.said(f"before\n{first}after\n") == ["before", "IntegrityError: one", "after"]
    assert book.said(first + link + second) == ["ValueError: two"]
