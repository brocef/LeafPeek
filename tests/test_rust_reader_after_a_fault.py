"""What follows when LeafPeek in Rust breaks off in the middle of a call in a browser, where such a fault ends the call at once and cleans nothing up (rust/web/src/page_exports.rs).

The program is the very one that is given out. Nothing in it is made for these tests: it is broken from outside (tests/reader_page/breaks.mjs), at a moment at which it asks JavaScript for something.
In Node it is broken at every such moment of a step, and in Chromium the whole reader runs in its worker, with the browser's own storage.

This needs the built library and cargo; and Node or a Chromium. Where one is missing the test is skipped and says so."""

from __future__ import annotations

import base64
import json
import re
import shutil
import sqlite3
import subprocess
from pathlib import Path

import cv2
import pytest
from chrome_like import SENDERS, moved
from page_answers import given_out
from parts_pictures import WITH_A_PLAYER_SHOP, scene
from test_reader_in_browser import chromium_or_skip, png
from test_rust_reader_in_browser import BUILT, CLICK, HANDLE, MAC, doubled, picture, rust_or_skip, send, share

HERE = Path(__file__).parent
LIMIT = 300  # seconds
RESTARTED = json.loads(re.search(r'RESTARTED = (".*");', (HERE.parent / "web/library/src/reader/broke.ts").read_text(encoding="utf-8"))[1])
PLACE = re.compile(r"LeafPeek broke at web/src/page_exports\.rs:\d+:\d+\.")  # and not a word of what the program itself says of the fault
SETTINGS, SESSION, RECORDS = "settings/plugins/market_analyzer.yaml", "plugin-data/progression_tracker/current.json", "plugin-data/market_analyzer/scans.sqlite3"

DAYS = send(type="setting", owner="market_analyzer", name="lookback_days", value=14)
BEFORE = [{"call": "step"}, share(MAC), *[picture("shop")] * 3, DAYS, HANDLE, CLICK(id="Start session"), HANDLE, picture("shop")]
# `most`: at about so many of the step's moments it is broken. `first` comes before the step
STEPS = {
    "a picture": {"step": [picture("more")], "most": 8},
    "a click": {"step": [CLICK(id="Pause"), HANDLE], "most": 8},
    "a setting": {"step": [send(type="setting", owner="market_analyzer", name="lookback_days", value=21), HANDLE], "most": 16},
    "a commit": {"first": [picture("shop", later=1000)] * 8, "step": [picture("shop", later=1000)], "most": 100},
}
AFTER = [share(MAC), {"call": "step"}, *[picture("shop")] * 3]


def built_or_skip():
    if not (BUILT / "reader" / "broke.js").is_file():
        pytest.skip("the library is not built: npm ci, then npm run build")
    return rust_or_skip()


def made_pictures():
    return {name: SENDERS["mac"](moved(doubled(scene(WITH_A_PLAYER_SHOP, **more)), 1, 0))
            for name, more in {"shop": {"exp": "244,913[75.53%]"}, "more": {"exp": "245,013[75.56%]", "messages": ("You received EXP (+100)",)}}.items()}


def rows_of(content, folder):
    """Every row of the records, once SQLite itself has found the file whole."""
    path = folder / "records.sqlite3"
    path.write_bytes(base64.b64decode(content))
    database = sqlite3.connect(path)
    try:
        assert database.execute("PRAGMA integrity_check").fetchall() == [("ok",)]
        return {name: database.execute(f'SELECT * FROM "{name}"').fetchall() for (name,) in database.execute("SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name")}
    finally:
        database.close()


def plugin(view, name):
    return next(one for one in view["plugins"] if one["name"] == name)


def test_in_node_whenever_it_breaks_its_files_are_whole_and_it_goes_on_with_them(tmp_path):
    node = shutil.which("node") or pytest.skip("there is no Node on this computer")
    _, files = built_or_skip()
    (tmp_path / "leafpeek.wasm").write_bytes(files["leafpeek.wasm"])
    raw = {}
    for name, pixels in made_pictures().items():
        (tmp_path / name).write_bytes(cv2.cvtColor(pixels, cv2.COLOR_BGR2RGBA).tobytes())
        raw[f"/{name}.png"] = {"file": str(tmp_path / name), "width": pixels.shape[1], "height": pixels.shape[0]}
    what, answer = tmp_path / "what.json", tmp_path / "answer.json"
    what.write_text(json.dumps({"wasm": str(tmp_path / "leafpeek.wasm"), "library": str(BUILT), "pictures": raw, "before": BEFORE, "steps": STEPS, "after": AFTER, "hows": ["panic", "stack"]}), encoding="utf-8")
    done = subprocess.run([node, str(HERE / "reader_page" / "broken-node.mjs"), str(what), str(answer)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8", timeout=LIMIT)
    assert done.returncode == 0, done.stdout
    goes_on(json.loads(answer.read_text(encoding="utf-8")), tmp_path)


def files_of_a_page(files, script, **more):
    """What a page with this script gets: the reader's files with the test's own workers beside them, and the library."""
    inside = {**files, **{path.name: path.read_bytes() for path in map((HERE / "reader_page").joinpath, ("breaks.mjs", "broken.mjs", "broken-worker.js", "breaking-worker.js"))},
              **{f"lib/{path.relative_to(BUILT).as_posix()}": path.read_bytes() for path in BUILT.rglob("*.js")}}
    return {"index.html": b'<!doctype html><script src="/tells.js"></script><script type="module" src="/page.js"></script>', "page.js": script,
            **{f"reader/1-0/{name}": data for name, data in inside.items()}, **{name: data for name, data in inside.items() if name.startswith("lib/")}, **more}


def told_by(program, files, folder):
    with given_out(files) as page, page.visit(program, folder / "profile", gently=True):
        where, told = page.get(timeout=LIMIT)
    assert where == "/told", told
    return told


IN_A_WORKER = b"""const tell = (address, what) => fetch(address, { method: "POST", body: JSON.stringify(what) });
const what = await (await fetch("/what.json")).json(), pictures = Object.fromEntries(await Promise.all(what.pictures.map(async (name) => [name, await (await fetch(name)).blob()])));
const worker = new Worker("/reader/1-0/broken-worker.js", { type: "module" });
worker.onmessage = ({ data }) => (data.told ? tell("/told", data.told) : tell("/failed", data.failed));
worker.postMessage({ ...what, pictures });
"""


def test_in_chromium_whenever_it_breaks_its_files_are_whole_and_it_goes_on_with_them(tmp_path):
    (_, files), program = built_or_skip(), chromium_or_skip()
    pictures = {f"{name}.png": png(pixels) for name, pixels in made_pictures().items()}
    what = {"pictures": [f"/{name}" for name in pictures], "before": BEFORE, "steps": STEPS, "after": AFTER, "hows": ["panic"]}
    goes_on(told_by(program, files_of_a_page(files, IN_A_WORKER, **pictures, **{"what.json": json.dumps(what).encode()}), tmp_path), tmp_path)


def test_a_page_s_reader_starts_again_by_itself_and_ends_with_a_last_save_when_it_breaks_each_time(tmp_path):
    (_, files), program = built_or_skip(), chromium_or_skip()
    seen = told_by(program, files_of_a_page(files, (HERE / "reader_page" / "broken.js").read_bytes(), **{"picture.png": png(made_pictures()["shop"])}), tmp_path)
    lines = seen.pop("lines")
    broke = [line for line in lines if "LeafPeek broke" in line]
    assert len(broke) == 2 and all(PLACE.fullmatch(line.removeprefix("Error: ")) for line in broke)
    told = "\n".join(lines) + json.dumps(seen)
    assert "panicked" not in told and "borrow" not in told  # the words of the fault itself, which could hold what was read
    assert seen["answer"] == {"taken": True}  # it broke when it did what was clicked
    going = {"stage": "ready", "sharing": True, "restarted": True, "keeping": "on", "state": "connected", "notices": [{"text": RESTARTED, "tone": "warning"}], "days": 14}
    assert (seen["picture"], seen["click"]) == (going, going)
    assert (seen["finished"], seen["after"]) == ([None, "ended", 14], 14)
    failed = seen["failed"]
    assert PLACE.fullmatch(failed.pop("why")) and PLACE.fullmatch(seen["over"])
    assert failed == {"stage": "failed", "faults": 4, "days": 21}  # three new starts, and then no more
    assert (seen["save"], seen["saveOfAFile"]) == ({**going, "days": 21}, {**going, "days": 28})  # it breaks over a save as over anything else
    assert seen["atItsEnd"] == {"told": True, "stage": "ready", "held": False, "days": 28, "faults": 3}  # the player is told, what was written is saved, and another tab can go on
    assert seen["afterwards"] == [None, "ended"]


KEPT = [["plugin-data/market_analyzer/large.bin", 3_000_000], *([f"plugin-data/a_plugin/{number}.json", 300] for number in range(1500))]  # nearly as many files as are kept


def test_in_node_its_files_can_be_read_wherever_the_browser_gives_it_no_more_memory(tmp_path):
    node = shutil.which("node") or pytest.skip("there is no Node on this computer")
    _, files = built_or_skip()
    (tmp_path / "leafpeek.wasm").write_bytes(files["leafpeek.wasm"])
    pixels = made_pictures()["shop"]
    (tmp_path / "shop").write_bytes(cv2.cvtColor(pixels, cv2.COLOR_BGR2RGBA).tobytes())
    what, answer = tmp_path / "what.json", tmp_path / "answer.json"
    what.write_text(json.dumps({"wasm": str(tmp_path / "leafpeek.wasm"), "library": str(BUILT), "picture": {"file": str(tmp_path / "shop"), "width": pixels.shape[1], "height": pixels.shape[0]},
                                "files": KEPT, "windows": list(range(250, 1500, 20)), "rooms": [700], "steps": ["picture", "setting", "click", "walk"]}), encoding="utf-8")
    done = subprocess.run([node, str(HERE / "reader_page" / "full.mjs"), str(what), str(answer)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8", timeout=LIMIT)
    assert done.returncode == 0, done.stdout
    told = json.loads(answer.read_text(encoding="utf-8"))
    for name, least in (("windows", 40), ("full", 40)):
        broke = [one for one in told[name] if one["fault"]]
        assert len(broke) >= least and {one["fault"] for one in broke} == {"Broke: LeafPeek broke (unreachable)."}
        assert [one for one in broke if one["lost"] or one["count"] <= len(KEPT)] == []
        if name == "windows":  # where the files themselves leave room for LeafPeek, it goes on with them
            assert [one for one in broke if one["anew"]] == []
    assert {one["step"] for one in told["full"] if one["fault"]} == {"picture", "setting", "click", "walk"}


def goes_on(told, tmp_path):
    """What must hold after each fault: the files are those from before the step or after it, and LeafPeek goes on with the player's data."""
    assert set(told) == set(STEPS)
    changes = {"a picture": set(), "a click": {SESSION}, "a setting": {SETTINGS}, "a commit": {RECORDS}}
    rows = {}

    def records(content):
        if content not in rows:
            rows[content] = rows_of(content, tmp_path)
        return rows[content]

    for name, found in told.items():
        before, after = ({path: content for path, content in found[when].items() if not path.startswith("logs/")} for when in ("before", "after"))
        assert {path for path in after if after[path] != before.get(path)} == changes[name], name
        faults = found["faults"]
        assert len([one for one in faults if one["fault"]]) >= min(len(faults) / 2, 8)
        states = set()
        for one in faults:
            where = f"{name}, {one['how']} at {one['at']} ({one['name']})"
            if one["how"] == "panic":
                assert one["fault"]["kind"] == "Broke" and PLACE.fullmatch(one["fault"]["words"]), where
            elif one["fault"]:  # where nothing more needed the stack it went on
                assert one["fault"] == {"kind": "Broke", "words": "LeafPeek broke (memory access out of bounds)."}, where
            assert one["again"] == one["fault"], where  # the reason stays the reason
            for path, content in one["files"].items():
                if path.startswith("logs/") or path.endswith((".tmp", ".new")):  # the last two: whole, and nobody reads them
                    continue
                if path == RECORDS:
                    states.add(content == after[RECORDS])
                    assert records(content) in (records(before[RECORDS]), records(after[RECORDS])), where
                else:
                    assert content in (before.get(path), after.get(path)), (where, path)
            assert set(before) <= set(one["files"]) and one["same"], where
            view = one["view"]
            assert view["values"]["level"]["value"] == 41 and one["problems"] == [], where
            kept = base64.b64decode(one["files"][SETTINGS]).decode()
            assert f"lookback_days: {plugin(view, 'market_analyzer')['settings']['lookback_days']}\n" in kept and ("lookback_days: 14\n" in kept or name == "a setting"), where
            assert ("Resume" in json.dumps(plugin(view, "progression_tracker"))) == (SESSION in one["files"]), where
            assert not [line for line in one["lines"] if " ERROR " in line or " WARNING " in line], where
        if name == "a commit":
            assert states == {False, True}  # broken before the file was replaced, and after
