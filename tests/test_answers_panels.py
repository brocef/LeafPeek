"""The answer book of the status bar and the NPC shop in the tests' own pictures: Python still gives its answers, and it holds what it says it holds."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import answers_panels  # noqa: E402


def test_python_still_gives_the_answers():
    assert answers_panels.check()


def test_every_picture_is_in_the_book_and_small_and_none_shows_a_name():
    lines = [json.loads(line) for line in answers_panels.BOOK.read_text(encoding="utf-8").splitlines()[1:]]
    assert len(lines) >= 40 and all(map(answers_panels.is_own, lines))
    pictures = list(answers_panels.PICTURES.glob("*.png"))
    assert {path.relative_to(ROOT).as_posix() for path in pictures} == {line["picture"] for line in lines}
    assert max(path.stat().st_size for path in pictures) <= answers_panels.LARGEST
