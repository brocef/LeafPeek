"""What LeafPeek keeps in a browser can be deleted (web/library/src/reader/store.ts), also while a reader saves or hangs, asked of a real browser, without Python or a picture.

This needs a Chromium and the built library, and makes or fetches neither: where one is missing, the test is skipped and says what to do."""

from __future__ import annotations

from pathlib import Path

import pytest
from test_reader_in_browser import chromium_or_skip
from test_reader_page_in_browser import played

HERE = Path(__file__).parent
STORE = HERE.parent / "web" / "library" / "dist" / "reader" / "store.js"


def test_what_is_kept_can_be_counted_and_deleted_while_others_use_it(tmp_path):
    program = chromium_or_skip()
    if not STORE.is_file():
        pytest.skip("the library is not built: npm ci, then npm run build")
    scripts = {name: (HERE / "reader_page" / name).read_bytes() for name in ("deleting.js", "deleting-worker.js")}
    seen = played(program, {"index.html": b'<!doctype html><script type="module" src="/deleting.js"></script>', "lib/store.js": STORE.read_bytes(), **scripts}, tmp_path / "profile")
    assert seen["there"] == {"none": [], "both": [{"part": "empty", "bytes": None}, {"part": "two files", "bytes": 7}], "after": [], "lost": ["deleted", "deleted"], "others": ["other"]}
    assert seen["saves"] == {"lost": "deleted", "after": []}  # its later saves made no new database
    assert seen["hangs"] == {"before": False, "after": []}  # it waited, and went on once the reader was ended
