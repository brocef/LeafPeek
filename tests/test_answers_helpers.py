"""The book of the helpers and of the tables of maps and equipment (tools/answers_helpers.py): Python still answers so, and it holds no player's name."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import answers_helpers as book  # noqa: E402

from leafpeek.plugin import State, Value  # noqa: E402


def test_python_gives_the_book_s_answers():
    """In the book are the steps of the cases, so the tests that they came from need not run again."""
    lines = book.BOOK.read_text(encoding="utf-8").splitlines()[1:]
    assert len(lines) > 500
    for text in lines:
        said = json.loads(text)
        found = json.loads(json.dumps(book.ASKED[said["function"]](**said["arguments"])))
        assert found == said["answer"], (said["function"], said["case"])


def test_a_seller_who_is_not_made_up_is_refused():
    with pytest.raises(SystemExit):
        book.shop_of({"seller": "Somebody", "title": "Shop"}, [])
    with pytest.raises(SystemExit):
        book.shop_of({"seller": "Ann", "title": "Somebody's shop"}, [])


def test_the_changes_of_a_state_give_the_state_again():
    """Also the order of the values, a value that is null, and one that is gone."""
    states = [State(1.0, {"exp": Value(5, 1.0, True), "map": Value(None, 0.5, False)}, {}, picture_time=1.0), State(2.0, {"exp": Value(5, 2.0, True)}, {}, picture_time=2.0),
              State(3.0, {"map": Value("A", 2.0, True), "exp": Value(6, 3.0, True)}, {}, picture_time=3.0), State(4.1, {}, {}, picture_time=None)]
    short, held = book.States({"exp", "map"}, ()), book.Held([])
    for state in states:
        what, *changed = json.loads(json.dumps(short.step(state, whole=True)))
        if what == "anew":
            held.now.clear()
        again = held.take(changed)
        assert (again.time, again.picture_time, list(again.values.items())) == (state.time, state.picture_time, list(state.values.items()))


def test_a_number_comes_back_with_every_bit():
    for number in (0.1, 1000.55, 1 / 3, 1e-9, 1e300, 2.0, 0.1 + 0.2, -0.07, float("inf"), 7, None):
        assert book.read_back(json.loads(json.dumps(book.short(number)))) == number
