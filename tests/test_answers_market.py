"""The Market Analyzer's answer book (tools/answers_market.py): Python still answers as it says, and a difference is found where it begins."""

from __future__ import annotations

import copy
import sqlite3
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "tools"))

import answers_market as book  # noqa: E402


@pytest.fixture(scope="module")
def evenings():
    return book.read()


def test_python_answers_as_the_book_says(evenings):
    assert evenings
    assert list(book.differences(evenings)) == []


def test_another_answer_is_told_with_its_first_step(evenings):
    evening, steps = copy.deepcopy(next(one for one in evenings if len(one[1]) > 2 and one[1][0]["database"]))
    steps[0]["database"].popitem()
    del steps[2]["message"]["values"]["map"]
    assert [found.split(", step ")[1][:2] for found in book.differences([(evening, steps)])] == ["1:"]


def test_written_again_the_book_is_the_same(evenings, tmp_path):
    book.write(evenings, tmp_path / "again.jsonl.gz")
    assert book.read(tmp_path / "again.jsonl.gz") == evenings  # not the packed bytes, which depend on the computer's zlib


def test_the_fewest_evenings_take_every_branch():
    assert book.fewest([{1, 2}, {1, 2, 3}, set(), {4}, {3, 4}]) == [1, 3]


def test_rows_that_are_gone_or_new_are_told():
    db = sqlite3.connect(":memory:")
    db.execute("create table seen (name text, picture blob)")
    empty = book.contents(db)
    db.execute("insert into seen values ('Opal', x'00ff')")
    one = book.contents(db)
    assert book.changes(empty, one) == {"seen": {"gone": [], "new": [[1, "Opal", {"bytes": "00ff"}]]}}
    assert book.changes(one, empty) == {"seen": {"gone": [[1, "Opal", {"bytes": "00ff"}]], "new": []}}
    assert book.changes(one, one) == {}
    db.close()


@pytest.mark.parametrize("name", ["seller", "title"])
def test_a_name_that_is_not_known_as_made_up_is_refused_and_not_told(evenings, tmp_path, name):
    evening, steps = copy.deepcopy(next(one for one in evenings if one[1][0]["message"]["values"].get("player_shop")))
    steps[0]["message"]["values"]["player_shop"]["value"][name] = "Somebody"
    with pytest.raises(ValueError, match="made-up") as error:
        book.write([(evening, steps)], tmp_path / "book.jsonl.gz")
    assert "Somebody" not in str(error.value) and not list(tmp_path.iterdir())


def test_names_in_the_database_and_players_are_looked_at_too(evenings):
    evening, steps = copy.deepcopy(next(one for one in evenings if one[0]["database"]))
    steps[0]["message"]["values"]["character_name"] = {"value": "Somebody", "read_at": 1.0, "visible": True}
    assert "Somebody" in list(book.names(evening, steps))
    evening["database"]["rows"]["visits"][0] = ["Other body" if isinstance(one, str) else one for one in evening["database"]["rows"]["visits"][0]]
    assert "Other body" in list(book.names(evening, steps))


def test_the_book_in_the_repository_names_only_made_up_ones(evenings):
    for evening, steps in evenings:
        book.refuse_real_names(evening, steps)
