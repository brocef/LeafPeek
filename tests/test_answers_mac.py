"""The answer book of the Mac's part of LeafPeek in Rust (tools/answers_mac.py): Python still gives what it says. Nothing is opened, and no picture of the
screen is taken."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "tools"))

pytestmark = pytest.mark.skipif(sys.platform != "darwin", reason="Mac only")


def _has_letters(case: dict) -> bool:
    return case["function"] == "text_widths" or case["function"] == "drawn" and any(f'"shape": "{kind}"' in json.dumps(case) for kind in ("Text", "Button"))


@pytest.mark.filterwarnings("ignore::RuntimeWarning")  # pictures without neighbours to compare, whose share NumPy calls "not a number"
def test_python_still_gives_the_book_s_answers():
    """Letters look the same only under the macOS that the book was written on; under another one they are left out."""
    import answers_mac

    first, *before = map(json.loads, answers_mac.BOOK.read_text(encoding="utf-8").splitlines())
    now_first, *now = map(json.loads, answers_mac.lines())
    assert len(now) == len(before) and answers_mac.BOOK.stat().st_size < 2_000_000
    same_macos = first["macos"] == now_first["macos"]
    apart = [(one["function"], one["case"]) for one, other in zip(before, now) if one != other and (same_macos or not _has_letters(one))]
    assert not apart
