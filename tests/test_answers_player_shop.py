"""The answer book of a player's shop for the Rust reader (`tools/answers_player_shop.py`)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))

import answers  # noqa: E402
import answers_player_shop  # noqa: E402


@pytest.mark.skipif(sys.platform == "win32", reason="the book has what Python answers on a Mac, and on Windows paths, line ends, the words of errors and a few pixels are others; Rust is compared with it on both")
def test_python_still_gives_the_book_s_answers():
    """Each third case; `python tools/answers_player_shop.py check` asks them all."""
    assert answers_player_shop.apart(every=3) == []


def test_the_book_asks_every_function_and_is_small():
    asked = {json.loads(line)["function"] for line in answers.lines_of(answers_player_shop.BOOK.name)}
    assert asked == answers_player_shop.ASKED.keys()
    assert answers_player_shop.BOOK.stat().st_size < 2_000_000
