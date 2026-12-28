"""LeafPeek's whole reader keeps a player's files in the browser (docs/displays.md, "LeafPeek's reader in a page of your own"): in a real browser that is killed, with Python in it and a made picture.
What a kill in the middle of a save does is in tests/test_store_in_browser.py.

This needs a Chromium, the reader's downloads and the built library, and makes or fetches none of them: where one is missing, the test is skipped and says what to do."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from chrome_like import SENDERS
from page_answers import given_out
from parts_pictures import WITH_A_PLAYER_SHOP, scene
from test_reader_in_browser import chromium_or_skip, files_or_skip, png
from test_reader_page_in_browser import played

HERE = Path(__file__).parent
BUILT = HERE.parent / "web" / "library" / "dist"
LIMIT = 180  # seconds for one visit, in which Python is loaded about a dozen times


def told_in_two_visits(program, version, reader, folder, script, limit=LIMIT):
    """What the page with this script tells in each visit. The first one ends with the browser killed, and the second one gets the reader under another version."""
    versions = [version, f"{version}-another"]
    files = {"index.html": b'<!doctype html><script src="/tells.js"></script><script type="module" src="/kept.js"></script>', "kept.js": script,
             "picture.png": png(SENDERS["mac"](scene(WITH_A_PLAYER_SHOP, exp="244,913[75.53%]").repeat(2, 0).repeat(2, 1))),
             **{f"lib/{path.relative_to(BUILT).as_posix()}": path.read_bytes() for path in BUILT.rglob("*.js")},
             **{f"reader/{one}/{name}": data for one in versions for name, data in {**reader, "refusing-worker.js": (HERE / "reader_page/refusing-worker.js").read_bytes()}.items()}}
    told = []
    with given_out(files) as page:
        for visit, wanted in ((1, "/kill"), (2, "/told")):
            files["visit.json"] = json.dumps({"visit": visit, "versions": versions}).encode()
            with page.visit(program, folder / "profile"):
                where, what = page.get(timeout=limit)
            assert where == wanted, what
            told.append(what)
    return told


def test_settings_a_session_and_a_shop_are_there_after_the_browser_was_killed_and_with_another_version(tmp_path):
    (version, reader), program = files_or_skip(), chromium_or_skip()
    if not (BUILT / "reader" / "store.js").is_file():
        pytest.skip("the library is not built: npm ci, then npm run build")
    first, second = told_in_two_visits(program, version, reader, tmp_path, (HERE / "reader_page/kept.js").read_bytes())
    kept = first.pop("stored")
    # Milliseconds. Usually it is about one second, and on a busy computer more: a save that ends while LeafPeek reads a picture seems to have taken that long too, and the pause is ten times that.
    assert first.pop("waited") < 35_000  # the longest pause (keeping.ts), and some time for the save itself
    assert first == {"databases": 0, "nothing": None, "empty": True, "taken": {"taken": True}}
    assert kept["format"] == 1 and kept["listed"] == kept["paths"]
    assert {"settings/plugins/market_analyzer.yaml", "plugin-data/market_analyzer/scans.sqlite3", "plugin-data/progression_tracker/current.json"} <= set(kept["paths"])
    assert not [path for path in kept["paths"] if path.startswith("logs/") or path.endswith("-journal")]
    (off, *off_kept), (again, *again_kept), (still, *still_kept) = second.pop("debugger")
    assert (off, again, still) == (False, False, True)
    assert off_kept == [None, "# Mine\n# Whether LeafPeek starts this plugin. (true or false; default: false)\nstarted: false\n"]
    assert again_kept == still_kept and again_kept[0] is None and again_kept[1].endswith("default: false)\nstarted: true\n")
    assert second == {
        "days": 14, "empty": False, "session": True, "finished": [None, "ended", False], "after": 15, "again": None,
        "refused": {"why": "a made-up full disk", "stage": "ready", "held": True, "days": 15}, "waits": {"held": True, "over": False}, "saved": {"why": None, "stage": "ended", "days": 16},
        "copies": [{"gone": None, "asked": False, "finished": None, "days": 16, "whole": True}] * 2,
        "damaged": {"lost": ["settings/plugins/market_analyzer.yaml"], "stage": "loading", "same": True, "days": second["damaged"]["days"], "finished": None},
        "newer": {"stage": "loading", "state": "off", "finished": None, "same": True},
        "deleted": {"why": "the browser has deleted what was kept, or lost it", "finished": None, "databases": 0, "second": None, "left": None}}
    assert second["damaged"]["days"] not in (14, 15, 16)  # the setting's own value again, since its file was lost


def test_one_reader_takes_the_data_over_from_another_and_no_two_have_them_at_once(tmp_path):
    """With a setting that was changed a moment before, when two ask at once and in either order, after a kill in the middle of a save, and from a reader that still loads."""
    (version, reader), program = files_or_skip(), chromium_or_skip()
    if not (BUILT / "reader" / "store.js").is_file():
        pytest.skip("the library is not built: npm ci, then npm run build")
    files = {"index.html": b'<!doctype html><script type="module" src="/takeover.js"></script>', "takeover.js": (HERE / "reader_page/takeover.js").read_bytes(),
             "visit.json": json.dumps({"version": version}).encode(), **{f"lib/{path.relative_to(BUILT).as_posix()}": path.read_bytes() for path in BUILT.rglob("*.js")},
             **{f"reader/{version}/{name}": data for name, data in {**reader, "noting-worker.js": (HERE / "reader_page/noting-worker.js").read_bytes()}.items()}}
    told = played(program, files, tmp_path / "profile")
    seen, readers = told["seen"], {}
    assert seen.pop("afterAKill") in (18, 19)  # the save that was cut short is there whole or not at all
    order = seen["atOnce"][0]  # when two ask in the same moment, either order is right
    assert order in ("stood in line", "gave them on")
    # How the one that is not left with the data gave way, the setting, and how many hold the data
    assert seen == {"before": [False, "waiting"], "taken": [True, 15], "atOnce": [order, 16, 1], "whileTheFirstWaits": ["stood in line", 17, 1], "onceTheFirstHasThem": ["gave them on", 18, 1],
                    "whileLoading": [True, True]}
    for note in told["notes"]:
        readers.setdefault(note["who"], []).append(note)
    spans = [(notes[0]["at"], notes[-1]["at"], [note["what"] for note in notes]) for notes in readers.values()]
    assert len(spans) == (9 if order == "stood in line" else 10)  # of eleven readers: one that only stood in line never had the data
    for _, _, whats in spans:
        assert whats[0] == "got" and set(whats[1:]) <= {"saves", "saved", "frees"} and "frees" not in whats[:-1]  # it saves only while it has the part
    clocks = 1  # millisecond: each worker's clock is rounded by itself
    spans.sort()
    assert all(before[1] <= after[0] + clocks for before, after in zip(spans, spans[1:]))
