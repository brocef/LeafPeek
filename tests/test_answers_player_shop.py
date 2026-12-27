"""The answer book of a player's shop for the Rust reader (`tools/answers_player_shop.py`)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))

import answers  # noqa: E402
import answers_player_shop  # noqa: E402


def test_python_still_gives_the_book_s_answers():
    """Each third case; `python tools/answers_player_shop.py check` asks them all."""
    assert answers_player_shop.apart(every=3) == []


def test_the_book_asks_every_function_and_is_small():
    asked = {json.loads(line)["function"] for line in answers.lines_of(answers_player_shop.BOOK.name)}
    assert asked == answers_player_shop.ASKED.keys()
    assert answers_player_shop.BOOK.stat().st_size < 2_000_000
