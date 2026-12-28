"""The books of the Debugger and Party Quester (tools/answers_small_plugins.py): Python still answers so, and their short form loses nothing."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import answers_small_plugins as books  # noqa: E402


@pytest.fixture
def put_back():
    """The check loads both plugins anew. The tests that run after it in the same process hold what was in them before."""
    before = [(vars(module), dict(vars(module))) for module in books.BOOKS.values()]
    yield
    for now, then in before:
        now.clear()
        now.update(then)


@pytest.mark.parametrize("which", books.BOOKS)
def test_python_gives_the_books_answers(which, put_back):
    assert books.check(which)


@pytest.mark.parametrize("old, new", [
    ({"a": 1, "b": [1, 2, {"c": 3}]}, {"a": 1, "b": [1, 2, {"c": 4}]}), ({"a": 1, "b": 2}, {"b": 2}), ({"a": 1}, {"a": 1}), ([1, 2], [1, 2, 3]), (None, {"a": 1}), ({"a": {"x": 1}}, {"a": None}),
    ({"a": 1, "b": 2}, {"b": 2, "a": 1}),  # the order of the keys is kept too
    ({"long": "x" * 50, "a": 1, "b": 2}, {"long": "x" * 50, "b": 2, "a": 1}),
])
def test_a_change_gives_the_new_one_again(old, new):
    assert json.dumps(books.changed(old, books.change(old, new))) == json.dumps(new)


def test_a_number_comes_back_with_every_bit():
    for number in (0.1, 1000.55, 1 / 3, 1e-9, 1e300, 2.0, 0.1 + 0.2, -0.07):
        written = books.answers.written({"n": number})
        assert books.long(json.loads(json.dumps(books.short(written)))) == written
