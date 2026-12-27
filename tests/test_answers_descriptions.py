"""The answer book of the reader of descriptions (tools/answers_descriptions.py): that Python still gives what it says, and that it holds what it should."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import answers_descriptions  # noqa: E402

CASES = [json.loads(line) for line in answers_descriptions.BOOK.read_text(encoding="utf-8").splitlines()[1:]]


def test_python_still_gives_the_book_s_answers():
    """Every fifth picture here, and everything without one; `python tools/answers_descriptions.py check` asks all of them."""
    pictures = [one for one in CASES if "picture" in one["arguments"]]
    asked = [one for one in CASES if "picture" not in one["arguments"]] + pictures[::5]
    assert [one["case"] for one in asked if not answers_descriptions.now(one)] == []


def test_the_book_has_each_way_in_which_a_picture_comes():
    ways = {(one["arguments"]["letters"], sent[0] if (sent := one["arguments"]["picture"]["sent"]) else None) for one in CASES if one["function"] == "described"}
    assert ways == {(letters, system) for letters in ("crossover", "windows") for system in (None, "mac", "windows")}


def test_the_book_stays_small():
    assert answers_descriptions.BOOK.stat().st_size < 2_000_000
