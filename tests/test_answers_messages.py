"""The answer book of the gain messages and the minimap (tools/answers_messages.py): its form, that Python still gives what it says, and the list of tests beside it."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import answers_messages  # noqa: E402

PART = ("test_gain_messages", "test_gain_checks", "test_gain_digits", "test_gain_lit_letters", "test_gain_second_try", "test_names_font",
        "test_minimap", "test_minimap_bottom", "test_minimap_browser")


def test_a_picture_is_the_same_unpacked():
    for pixels in (np.full((11, 300, 3), 8, np.uint8), np.random.default_rng(1).integers(0, 3, (20, 30, 3), np.uint8), np.random.default_rng(1).integers(0, 256, (20, 30, 3), np.uint8)):
        assert (answers_messages.unpacked(json.loads(json.dumps(answers_messages.packed(pixels)))) == pixels).all()


def test_python_still_gives_the_book_s_answers():
    lines = [json.loads(line) for line in answers_messages.BOOK.read_text(encoding="utf-8").splitlines()]
    assert lines[0]["book"] == "functions" and {line["function"] for line in lines[1:]} == answers_messages.ASKED.keys()
    assert answers_messages.check()


def test_every_test_of_this_part_is_in_the_list():
    """`rust/books/tests-messages.md` says of each what became of it in Rust."""
    listed = set(re.findall(r"^\| `(\w+)` \|", (answers_messages.answers.BOOKS / "tests-messages.md").read_text(encoding="utf-8"), re.MULTILINE))
    tests = {name for part in PART for name in re.findall(r"^def (test_\w+)", (ROOT / "tests" / f"{part}.py").read_text(encoding="utf-8"), re.MULTILINE)}
    assert listed == tests
