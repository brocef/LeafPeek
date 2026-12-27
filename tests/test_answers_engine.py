"""The books of the engine (tools/answers_engine.py, tools/answers_engine_runs.py): Python still answers so."""

from __future__ import annotations

import json
import random
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import answers_engine as book  # noqa: E402
import answers_engine_runs as runs  # noqa: E402

FUNCTIONS = ("engine_state", "engine_group", "engine_need", "engine_whereabouts", "engine_before_play", "engine_asking", "engine_rate", "engine_display", "engine_learner", "engine_learned",
             "engine_pointing", "engine_samples")


def cases(file: Path) -> list[dict]:
    return [json.loads(text) for text in file.read_text(encoding="utf-8").splitlines()[1:]]


@pytest.mark.parametrize("function", FUNCTIONS)
def test_python_gives_the_book_s_answers(function):
    """In the book are the steps of the cases, so the tests that they came from need not run again."""
    asked = [case for case in cases(book.BOOK) if case["function"] == function]
    assert asked
    for case in asked:
        found = json.loads(json.dumps(book.ASKED[function](**case["arguments"])))
        assert book.plain(found) == book.plain(case["answer"]), case["case"]


def test_the_whole_engine_gives_the_book_s_answers():
    """The first run of each way in which pictures come; the tool's `check` asks for all of them."""
    first = {(run["browser"], run["from"]): run for run in reversed(cases(runs.BOOK))}
    assert len(first) > 2
    for run in first.values():
        assert json.loads(json.dumps(runs.answers(run, ROOT))) == run["answer"], run["case"]


def test_what_a_random_run_was_told_is_told_again_from_its_steps():
    """`made` chooses each step by what the engine answered before; the steps alone must give the same."""
    (browser, system), scenes = sorted(runs.made_scenes().items())[0]
    run = runs.made("a run", random.Random(1), scenes, ROOT, browser, system, 8)
    assert runs.answers(run, ROOT) == run["answer"]
