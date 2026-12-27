"""LeafPeek's reader for a page in Rust does what the one in Python does: the same pictures and the same clicks, by the same made-up clock, in a real browser (tests/reader_page/both-worker.js).
Every view, answer, line of the console and file is compared, after each step.

This needs a browser, the built library, cargo, and the downloads of Python's reader, and fetches none of them: where one is missing the test is skipped and says so."""

from __future__ import annotations

import base64
import functools
import json
import re
import shutil
import sqlite3
import sys
from pathlib import Path

import pytest
from chrome_like import SENDERS, moved
from page_answers import given_out
from parts_pictures import WITH_A_DESCRIPTION, WITH_A_PLAYER_SHOP, WITH_AN_NPC_SHOP, WITH_THE_CHANNELS, scene
from test_reader_in_browser import chromium_or_skip, files_or_skip, png

HERE = Path(__file__).parent
TREE = HERE.parent
BUILT = TREE / "web" / "library" / "dist"
sys.path.insert(0, str(TREE / "tools"))

import build_reader  # noqa: E402
import rust_reader  # noqa: E402

LIMIT = 300  # seconds for one browser, which loads Python several times
MAC, WINDOWS = "Google Chrome 159 on MacIntel", "Microsoft Edge 159 on Win32"


@functools.cache
def rust_or_skip():
    """The files of the reader in Rust, built once for each run of the tests."""
    if not (shutil.which("cargo") or (Path.home() / ".cargo" / "bin" / "cargo").is_file()):
        pytest.skip("there is no cargo on this computer, which builds the reader in Rust (CONTRIBUTING.md)")
    return rust_reader.make(TREE, build_reader.the_list())


def doubled(pixels):
    return pixels.repeat(2, 0).repeat(2, 1)


def pictures():
    mac = lambda shown, **more: png(SENDERS["mac"](moved(doubled(scene(shown, **more)), 1, 0)))  # noqa: E731
    return {
        "shop.png": mac(WITH_A_PLAYER_SHOP, exp="244,913[75.53%]"),
        "npc.png": mac(WITH_AN_NPC_SHOP, exp="244,913[75.53%]"),
        "channels.png": mac(WITH_THE_CHANNELS, exp="244,963[75.55%]"),
        "description.png": mac(WITH_A_DESCRIPTION, exp="245,013[75.56%]"),
        "more.png": mac(WITH_A_PLAYER_SHOP, exp="245,013[75.56%]", messages=("You received EXP (+100)",)),
        "windows.png": png(SENDERS["windows"](doubled(scene(WITH_A_PLAYER_SHOP, exp="245,113[75.57%]")))),
        "nothing.png": png(doubled(scene(()))),
        "small.png": png(scene(())[:20, :30]),
    }


def send(**message):
    return {"call": "send", "given": [json.dumps(message)]}


def picture(name, **more):
    return {"picture": f"/{name}.png", **more}


def share(browser, surface="window"):
    return {"call": "shared_from", "given": [browser, surface]}


HANDLE = {"call": "handle"}
CLICK = functools.partial(send, type="click", plugin="progression_tracker")

FIRST = [
    {"call": "step"}, {"call": "showable", "given": []}, share(MAC),
    *[picture("shop")] * 3, {"call": "again"}, picture("npc"), picture("npc"), picture("channels"), picture("channels"),
    CLICK(id="Start session"), HANDLE, picture("shop"), picture("shop"), picture("more"), picture("more"), picture("description"), picture("description"),
    send(type="setting", owner="market_analyzer", name="lookback_days", value=14), HANDLE,
    send(type="setting", owner="core", name="pictures_per_second", value=9), send(type="setting", owner="core", name="pictures_per_second", value=5), HANDLE,
    send(type="turn", plugin="debugger", on=True), HANDLE, picture("more"), send(type="turn", plugin="market_analyzer", on=False), HANDLE, picture("shop"),
    send(type="turn", plugin="market_analyzer", on=True), HANDLE, *[picture("shop")] * 2, send(type="no such"), {"call": "send", "given": ["{"]},
    {"call": "hand", "given": ["market_analyzer", "[1]"]}, {"call": "hand", "given": ["nobody", "[1]"]}, {"call": "hand", "given": ["market_analyzer", "[" * 5000]}, HANDLE,
    picture("small"), picture("nothing"), picture("nothing"), {"call": "step", "later": 7000}, {"call": "share_over"}, {"call": "again"}, {"call": "step", "later": 60_000},
    share(WINDOWS, "monitor"), *[picture("windows")] * 3, picture("shop", later=1), {"call": "again", "later": 30_000}, CLICK(id="End"), HANDLE,
    {"call": "step", "later": 11_000}, {"call": "close", "withBytes": True},
]
SECOND = [{"call": "step"}, share(MAC), *[picture("shop")] * 2, picture("more"), CLICK(id="Start session"), HANDLE, {"call": "step", "later": 2000}, {"call": "close", "withBytes": True}]
CHECKING = [{"call": "step"}, share(MAC), *[picture("shop")] * 2, {"call": "begin"}, {"call": "begin"}, picture("shop"), {"call": "close", "withBytes": True}]


def played(program, runs, folder, start=None):
    """What each step gave, for each run. Everything lies in one folder, since the worker may load nothing from elsewhere."""
    if not (BUILT / "reader" / "rust.js").is_file():
        pytest.skip("the library is not built: npm ci, then npm run build")
    (_, theirs), (_, ours) = files_or_skip(), rust_or_skip()
    files = {"index.html": b'<!doctype html><script type="module" src="/both.js"></script>', "both.js": (HERE / "reader_page/both.js").read_bytes(), **pictures(),
             "what.json": json.dumps({"worker": "/reader/1-0/both-worker.js", "runs": [{"start": first, "steps": steps} for first, steps in runs]}).encode()}
    inside = {**theirs, rust_reader.FILE: ours[rust_reader.FILE], "both-worker.js": (HERE / "reader_page/both-worker.js").read_bytes(),
              **{f"lib/{path.relative_to(BUILT).as_posix()}": path.read_bytes() for path in BUILT.rglob("*.js")}}
    # python.js and rust.js look beside the worker's own file
    files |= {f"reader/1-0/{name}": data for name, data in inside.items()}
    with given_out(files) as page, page.visit(program, folder / "profile", gently=True):
        where, told = page.get(timeout=LIMIT)
    assert where == "/told"
    return told


VERSION = re.compile(r"\b0\.\d+\.\d+(-dev)?\b")
SYSTEM = re.compile(r"(LeafPeek \S+)(, .*)?$")


def plain(step):
    """A step without what must differ: how long it took, and LeafPeek's version with what it runs on."""
    answer = step["answer"]
    if isinstance(answer, str) and answer[:1] in "{[n\"":
        answer = json.loads(answer)
    if isinstance(answer, dict) and isinstance(answer.get("view"), str):
        answer["view"] = json.loads(answer["view"])
    return {"answer": answer, "lines": step["lines"], "files": {path: file["size"] if not path.endswith((".log", ".sqlite3")) else 0 for path, file in step["files"].items()}}


def different(one, other, at=""):
    """The places in which two answers differ, each with both values."""
    if isinstance(one, dict) and isinstance(other, dict):
        for name in [*one, *(name for name in other if name not in one)]:
            yield from different(one.get(name, "(missing)"), other.get(name, "(missing)"), f"{at}.{name}")
    elif isinstance(one, list) and isinstance(other, list) and len(one) == len(other):
        for number, (mine, its) in enumerate(zip(one, other)):
            yield from different(mine, its, f"{at}[{number}]")
    elif one != other or type(one) is not type(other):
        yield f"{at}: Python {json.dumps(one)[:300]}, Rust {json.dumps(other)[:300]}"


def rows_of(content, folder):
    """Every row of a database, table by table."""
    path = folder / "one.sqlite3"
    path.write_bytes(content)
    with sqlite3.connect(path) as database:
        found = {name: database.execute(f'SELECT * FROM "{name}"').fetchall() for (name,) in database.execute("SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name")}
    database.close()
    return found


def kept(run, folder):
    """What the files hold at the end, each in a form that can be compared."""
    found = {}
    for path, file in run["steps"][-1]["files"].items():
        content = base64.b64decode(file["bytes"])
        found[path] = rows_of(content, folder) if path.endswith(".sqlite3") else content.decode("utf-8")
    return found


def the_same(python, rust, steps, folder):
    wrong = []
    for number, (what, theirs, ours) in enumerate(zip(steps, python["steps"], rust["steps"])):
        wrong += [f"step {number}, {what.get('picture') or what['call']}{place}" for place in different(plain(theirs), plain(ours))]
    wrong += [f"at the end, {place}" for place in different(kept(python, folder), kept(rust, folder))]
    return wrong


def test_both_say_and_keep_the_same(tmp_path):
    program = chromium_or_skip()
    python, rust = played(program, [({"who": who}, FIRST) for who in ("python", "rust")], tmp_path)
    assert python["start"]["format"] == rust["start"]["format"]
    wrong = the_same(python, rust, FIRST, tmp_path)
    assert not wrong, f"{len(wrong)} differences:\n" + "\n".join(wrong[:60])
