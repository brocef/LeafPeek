"""The answer book of several LeafPeeks on one database (tools/answers_market_together.py)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import answers_market as evenings  # noqa: E402
import answers_market_together as book  # noqa: E402

PARTS = 8


@pytest.fixture(scope="module")
def them():
    return book.read(book.BOOK)


@pytest.mark.parametrize("part", range(PARTS))
def test_python_answers_as_the_book_says(them, part):
    assert list(book.differences(them[part::PARTS])) == []


def test_another_answer_is_told_with_its_first_step(them):
    evening, steps = them[0]
    changed = [{**step, "database": {}} if step.get("database") else step for step in steps]
    first = next(number for number, step in enumerate(steps, 1) if step.get("database"))
    assert list(book.differences([(evening, changed)])) == [f"{evening['together']}, step {first}: database"]


def test_the_book_in_the_repository_names_only_made_up_ones(them):
    for evening, steps in them:
        evenings.refuse_real_names({"evening": evening["together"], "database": None}, [step for step in steps if "message" in step])
