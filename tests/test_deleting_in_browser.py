"""What LeafPeek keeps in a browser can be deleted (web/library/src/reader/store.ts), also while a reader saves or hangs, asked of a real browser, without Python or a picture.

This needs a Chromium and the built library, and makes or fetches neither: where one is missing, the test is skipped and says what to do."""

from __future__ import annotations

from pathlib import Path

import pytest
from test_reader_in_browser import chromium_or_skip
from test_reader_page_in_browser import played

HERE = Path(__file__).parent
READER = HERE.parent / "web" / "library" / "dist" / "reader"


def test_what_is_kept_can_be_counted_and_deleted_while_others_use_it(tmp_path):
    program = chromium_or_skip()
    if not (READER / "silent.js").is_file():
        pytest.skip("the library is not built: npm ci, then npm run build")
    scripts = {name: (HERE / "reader_page" / name).read_bytes() for name in ("deleting.js", "deleting-worker.js")}
    seen = played(program, {"index.html": b'<!doctype html><script type="module" src="/deleting.js"></script>', **{f"lib/{path.name}": path.read_bytes() for path in READER.glob("*.js")}, **scripts}, tmp_path / "profile")
    had, copy = "leafpeek-had:cut off", "leafpeek:cut off"
    assert seen["left"] == {"saved": [[had, copy], [copy]], "emptied": [[copy], [copy]], "lists": [[0, 0], [0, 0]], "only": [[had], []], "begins": None, "after": [[copy], [copy]]}  # nothing says any more that something was deleted
    before = [{"part": "both", "bytes": 7}, {"part": "empty", "bytes": None}, {"part": "first only", "bytes": 7}, {"part": "second only", "bytes": 7}]  # two copies count once
    assert seen["there"] == {"none": [], "before": before, "after": [], "lost": ["deleted"] * 5, "names": [["other"], []]}
    assert seen["saves"] == {"lost": "deleted", "after": []}  # its later saves made no new database
    assert seen["hangs"] == {"before": False, "after": []}  # it waited, and went on once the reader was ended
