"""The answer book of the Market Analyzer's store, prices and page (tools/answers_market_store.py)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import answers_market_asked as asked  # noqa: E402
import answers_market_store as book  # noqa: E402


@pytest.fixture(scope="module")
def lines():
    return book.read()


def test_python_answers_the_made_cases_as_the_book_says(lines):
    known = [line for line in lines if "function" in line or "opening" in line]
    made = list(book.made_here())
    assert len(known) == len(made) > 4_000
    assert [line.get("function", line.get("opening")) for line, now in zip(known, made) if line != now] == []


def test_python_answers_the_runs_by_chance_as_the_book_says(lines):
    runs = [json.loads(line) for line in asked.patched_runs("store").split("\n")[:-1]]
    assert sum("run" in line for line in runs) == len(asked.NEEDED_RUNS["questions"])
    assert book.by_chance(lines) == runs


def test_every_question_and_every_function_is_in_the_book(lines):
    # the store's own listings are asked only by `own_last`; its worlds only by the page, and by a test with a text in the database that no book can hold
    assert {line["ask"] for line in lines if "ask" in line} == set(book.ASKED) - {"own_listings", "worlds"}
    assert {line["do"] for line in lines if "do" in line} == set(book.PAGE)
    assert {line["function"] for line in lines if "function" in line} == set(book.FUNCTIONS)


def test_the_book_in_the_repository_names_only_made_up_ones(lines):
    assert book.strange_names(lines) == 0


def test_a_name_that_is_not_known_as_made_up_is_counted(lines):
    run = next(line for line in lines if "run" in line and line["database"]["rows"].get("visits"))
    changed = {**run, "database": {**run["database"], "rows": {"visits": [[row[0], row[1], "Somebody", *row[3:]] for row in run["database"]["rows"]["visits"]]}}}
    assert book.strange_names([changed]) == 1
