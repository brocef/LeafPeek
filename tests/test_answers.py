"""The answer books of the Rust trial (tools/answers.py): the form of their values, and that Python still gives what they say."""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import answers  # noqa: E402
from leafpeek.builtin.shop import ShopItem  # noqa: E402


def book(name: str) -> list[dict]:
    return [json.loads(line) for line in (answers.BOOKS / name).read_text(encoding="utf-8").splitlines()]


def test_values_have_the_form_of_the_spec():
    assert answers.written(1.5) == {"f64": "3ff8000000000000"} and answers.written(np.float64(-0.0)) == {"f64": "8000000000000000"}
    assert answers.written((1, None, True, "a")) == [1, None, True, "a"]
    assert answers.written(ShopItem("Leaf", 11, place=(1, 2, 3, 4))) == {"name": "Leaf", "price": 11, "count": None, "id": None, "place": [1, 2, 3, 4]}
    assert answers.written(np.array([[1, 258]], np.int32)) == {"array": "AQAAAAIBAAA=", "shape": [1, 2], "kind": "i4"}
    with pytest.raises(TypeError):
        answers.written(object())


def test_the_book_is_of_the_pictures_beside_it():
    first, *lines = book("made.jsonl")
    assert (first["book"], first["format"]) == ("analyse", answers.FORMAT)
    said = {line["picture"]: line["sha256"] for line in lines}
    assert {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in said} == said
    # `story-*` are the made screens of the engine's runs (tools/answers_engine_runs.py), used as whole stories
    beside = {path.relative_to(ROOT).as_posix() for path in (answers.BOOKS / "pictures").glob("*.png") if not path.name.startswith("story-")}
    assert beside <= said.keys()


def test_python_still_gives_the_book_s_answers():
    """Each fifteenth picture; `python tools/answers.py check` asks them all."""
    for line in book("made.jsonl")[1::15]:
        assert json.loads(answers.answer((str(ROOT), line["picture"], line["browser"], line["letters"]))) == line


def test_python_still_gives_the_functions_answers():
    assert {json.loads(line)["function"] for line in answers.lines_of("functions.jsonl")} == answers.answer_functions.ASKED.keys()
    assert answers.functions_apart() == []


def test_only_five_functions_may_differ_and_no_further_than_the_two_computers_do():
    one = np.full((2, 2), 10, np.uint8)
    for function in answers.answer_functions.ASKED:
        assert answers.answer_functions.same(function, one, one.copy())
        assert answers.answer_functions.same(function, one, one + np.uint8(1)) == (function in ("resized", "drawn_badge"))
        assert not answers.answer_functions.same(function, one, one + np.uint8(4)) and not answers.answer_functions.same(function, one, one.astype(np.int32))
    score = np.array([0.5], np.float32)
    assert answers.answer_functions.same("matched", score, score + np.float32(0.00005)) and not answers.answer_functions.same("matched", score, score + np.float32(0.0001))
    assert not answers.answer_functions.same("mean", 0.5, np.nextafter(0.5, 1).item())
