"""The answer book of the screens before play, the window "Change Channel" and the Cash Shop (tools/answers_before_play.py)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import answers_before_play as made  # noqa: E402
import login_screens  # noqa: E402


def test_python_still_gives_the_book_s_answers():
    """Each fifth case; `python tools/answers_before_play.py check` asks them all."""
    lines = made.BOOK.read_text(encoding="utf-8").splitlines()[1:]
    assert {json.loads(line)["function"] for line in lines} == made.ASKED.keys()
    assert [one for one in map(made.differs, lines[::5]) if one is not None] == []


def test_the_book_is_what_the_tool_writes():
    """Its cases and their arguments; the answers can differ in the last digits from one computer to another."""
    lines = made.BOOK.read_text(encoding="utf-8").splitlines()[1:]
    assert [(one["function"], one["case"]) for one in map(json.loads, lines)] == [(function, name) for function, name, _ in made.cases()]


def test_the_drawings_show_what_the_tests_pictures_show():
    """The same screens, drawn by steps here and by the tests' own helper there; only the noise around them is another."""
    for ring, box in ((None, False), (9, False), (13, True)):
        assert made.screen(made.drawn(made.channels(ring, box))) == made.screen(login_screens.channels(ring, box))


def test_a_changed_answer_is_told():
    line = json.loads(next(one for one in made.BOOK.read_text(encoding="utf-8").splitlines() if '"function":"box_over"' in one))
    assert made.differs(json.dumps(line)) is None
    assert made.differs(json.dumps({**line, "answer": not line["answer"]})) == f"box_over: {line['case']}"


def test_a_piece_is_as_much_alike_as_was_asked():
    mark = np.random.default_rng(1).integers(0, 256, (20, 30), np.uint8)
    for wanted in (0.4, 0.9, 0.97):
        assert abs(made._score(made.likeness(mark, wanted), mark) - wanted) < made.NEAR / 2
