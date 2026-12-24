"""Two readers never hold the same part of a browser's storage (web/library/src/reader/hold.ts), also when one takes it from the other: asked of a real browser, without Python or a picture.

This needs a Chromium and the built library, and makes or fetches neither: where one is missing, the test is skipped and says what to do."""

from __future__ import annotations

from pathlib import Path

import pytest
from test_reader_in_browser import chromium_or_skip
from test_reader_page_in_browser import played

HERE = Path(__file__).parent
BUILT = HERE.parent / "web" / "library" / "dist" / "reader"
HOLD = BUILT / "hold.js"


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


def test_a_part_goes_from_one_to_the_next_with_all_that_was_saved_and_no_two_have_it_at_once(tmp_path):
    """20 rounds: two ask for the part of one that saves without a pause, and the one that gets it is killed while it saves."""
    program = chromium_or_skip()
    if not HOLD.is_file():
        pytest.skip("the library is not built: npm ci, then npm run build")
    scripts = {name: (HERE / "reader_page" / name).read_bytes() for name in ("takes.js", "takes-worker.js")}
    built = {f"lib/{path.name}": path.read_bytes() for path in BUILT.glob("*.js")}  # all: one that another loads and is not there leaves the page waiting
    rounds = played(program, {"index.html": b'<!doctype html><script type="module" src="/takes.js"></script>', **built, **scripts}, tmp_path / "profile")
    assert len(rounds) == 20
    clocks = 1  # millisecond: each worker's clock is rounded by itself
    for first, winner, loser, last in rounds:
        assert [note["what"] for note in loser] == ["elsewhere"]
        assert first[-1]["what"] == "frees" and winner[-1]["what"] == "saves"  # one let go by itself, and one was killed
        for before, after in ((first, winner), (winner, last)):
            got = after[0]
            assert got["what"] == "got" and before[-1]["at"] <= got["at"] + clocks  # each save of the one before had begun and ended by then
            begins, ends = ([note["at"] for note in before if note["what"] == what] for what in ("saves", "saved"))
            assert min(end - begin for begin, end in zip(begins, ends)) > clocks  # so no save could overlap unseen
            confirmed, begun = (max(note["number"] for note in before if note["what"] == what) for what in ("saved", "saves"))
            assert confirmed <= after[1]["number"]  # no save that was confirmed is lost
            if before is first:  # it let go by itself. The one that is killed can have saved more than it noted: its last notes go with it when the page is slow
                assert after[1]["number"] <= begun
        assert winner[1]["number"] == first[-2]["number"]
