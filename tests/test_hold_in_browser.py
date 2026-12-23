"""Two readers never hold the same part of a browser's storage (web/library/src/reader/hold.ts), asked of a real browser, without Python or a picture.

This needs a Chromium and the built library, and makes or fetches neither: where one is missing, the test is skipped and says what to do."""

from __future__ import annotations

from pathlib import Path

import pytest
from test_reader_in_browser import chromium_or_skip
from test_reader_page_in_browser import played

HERE = Path(__file__).parent
HOLD = HERE.parent / "web" / "library" / "dist" / "reader" / "hold.js"


def test_of_two_readers_one_gets_the_part_and_the_other_is_told(tmp_path):
    """20 pairs that ask in the same moment, each for a part of its own; and a reader that takes the place of one that was ended while it hung."""
    program = chromium_or_skip()
    if not HOLD.is_file():
        pytest.skip("the library is not built: npm ci, then npm run build")
    scripts = {name: (HERE / "reader_page" / name).read_bytes() for name in ("hold.js", "hold-worker.js")}
    seen = played(program, {"index.html": b'<!doctype html><script type="module" src="/hold.js"></script>', "lib/hold.js": HOLD.read_bytes(), **scripts}, tmp_path / "profile")
    one = {"before": False, "during": {"first": ["mine"], "second": ["elsewhere"], "held": True, "free": False, "heard": 1}, "after": ["elsewhere", "mine"]}
    assert seen["races"] == [one] * 20
    assert seen["hang"] == ["mine"]  # it had to wait for the browser, and never said that another tab has it
