"""tools/answers_in_browser.py: that the made-up pictures for the browser tests in Node (tests/browser/) are still those that Python draws. What Python's reader answers to them is compared by its `check`, which needs a browser."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))


@pytest.mark.skipif(sys.platform != "darwin", reason="they were drawn on a Mac, and OpenCV gives other last digits elsewhere")
def test_the_kept_pictures_are_those_that_python_draws():
    import answers_in_browser

    assert answers_in_browser.drawn_otherwise() == []
