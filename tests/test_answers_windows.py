"""The answer book of the overlay on Windows in Rust (tools/answers_windows.py): Python still gives what it says. No window is opened."""

from __future__ import annotations

import gzip
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Windows only")


def _of_gdi(case: dict) -> bool:
    return case["function"] == "text_widths" or case["arguments"].get("letters") == "gdi"


def test_python_still_gives_the_book_s_answers():
    """Windows' own letters look the same only under the version that the book was written on; under another one they are left out."""
    import answers_windows

    packed = answers_windows.BOOK.read_bytes()
    first, *before = map(json.loads, gzip.decompress(packed).decode().splitlines())
    now_first, *now = map(json.loads, answers_windows.lines())
    assert len(now) == len(before) and len(packed) < 1_000_000
    same_windows = first["windows"] == now_first["windows"]
    assert [(one["function"], one["case"]) for one, other in zip(before, now) if one != other and (same_windows or not _of_gdi(one))] == []
