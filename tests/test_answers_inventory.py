"""The answer book of the inventory for the Rust version (tools/answers_inventory.py): Python still gives what it says."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import answers  # noqa: E402
import answers_inventory  # noqa: E402


def test_python_still_gives_the_book_s_answers():
    assert answers_inventory.apart() == []


def test_the_book_has_each_function_that_the_tool_knows():
    """But for the pictures as Chrome sends them: OpenCV's last digits are part of those, so they are compared on one computer alone."""
    assert {json.loads(line)["function"] for line in answers.lines_of(answers_inventory.BOOK.name)} == answers_inventory.ASKED.keys() - {"as_sent"}
