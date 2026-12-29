"""LeafPeek's reader for a page in Rust does what the one in Python does: the same pictures and the same clicks, by the same made-up clock, in a real browser (tests/reader_page/both-worker.js).
Every view, answer, line of the console and file is compared, after each step.

This needs a browser, the built library, cargo, and the downloads of Python's reader, and fetches none of them: where one is missing the test is skipped and says so."""

from __future__ import annotations

import base64
import functools
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path

import numpy as np
import page_answers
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


# In cargo's words, when it may not ask the internet and a package is not on the disk.
NOT_FETCHED = re.compile(r"no matching package named|--offline was specified|you may (be in|wish to retry without) (offline|`--offline`)|unable to update registry", re.IGNORECASE)


@functools.cache
def rust_built(tree=TREE):
    """The files of the reader in Rust, built once for each run of the tests; or why they cannot be, for a reason that is no fault of LeafPeek."""
    if not (shutil.which("cargo") or (Path.home() / ".cargo" / "bin" / "cargo").is_file()):
        return None, "there is no cargo on this computer, which builds the reader in Rust (docs/browser-reader.md)"
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("CARGO_NET_OFFLINE", "true")  # no test reaches the internet, and cargo would ask again and again for minutes
        try:
            return rust_reader.make(tree, build_reader.the_list()), ""
        except build_reader.Stop as stop:
            if 'failed to find tool "clang"' in str(stop):
                return None, "there is no clang on this computer, which builds SQLite for the reader in Rust"
            if not NOT_FETCHED.search(str(stop)):
                raise
            return None, "cargo's packages are not on this computer: run `cargo fetch` in rust/ once (docs/browser-reader.md)"


def rust_or_skip():
    files, why = rust_built()
    if files is None:
        pytest.skip(why)
    return files


@pytest.mark.skipif(not (shutil.which("cargo") or (Path.home() / ".cargo" / "bin" / "cargo").is_file()), reason="there is no cargo on this computer")
def test_without_cargos_packages_the_browser_tests_are_skipped_and_say_what_to_do(tmp_path, monkeypatch):
    monkeypatch.setenv("PATH", str(Path(rust_reader._tool("cargo")).parent), prepend=os.pathsep)  # where rustc is too, which rustup looks for in CARGO_HOME
    monkeypatch.setenv("CARGO_HOME", str(tmp_path / "cargo"))
    monkeypatch.setenv("CARGO_TARGET_DIR", str(tmp_path / "target"))
    rust_built.cache_clear()
    try:
        with pytest.raises(pytest.skip.Exception, match="cargo fetch"):
            rust_or_skip()
    finally:
        rust_built.cache_clear()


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
        "huge.png": png(np.full((4001, 4001, 3), 90, np.uint8)),  # just above the most pixels that LeafPeek takes
        "small.png": png(scene(())[:20, :30]),
    }


def send(**message):
    return {"call": "send", "given": [json.dumps(message)]}


def picture(name, **more):
    return {"picture": f"/{name}.png", **more}


def share(browser, surface="window"):
    return {"call": "shared_from", "given": [browser, surface]}


HANDLE = {"call": "handle"}
SHOWABLE = {"call": "showable"}  # what of the last picture somebody else may see
CLICK = functools.partial(send, type="click", plugin="progression_tracker")

FIRST = [
    {"call": "step"}, SHOWABLE, share(MAC),
    *[picture("shop")] * 3, SHOWABLE, {"call": "again"}, SHOWABLE, picture("npc"), picture("npc"), SHOWABLE, picture("channels"), picture("channels"), SHOWABLE,
    CLICK(id="Start session"), HANDLE, picture("shop"), picture("shop"), picture("more"), picture("more"), picture("description"), picture("description"), SHOWABLE,
    send(type="setting", owner="market_analyzer", name="lookback_days", value=14), HANDLE,
    send(type="setting", owner="market_analyzer", name="lookback_days", value=99), send(type="setting", owner="core", name="pictures_per_second", value=5), HANDLE,
    send(type="turn", plugin="debugger", on=True), HANDLE, picture("more"), send(type="turn", plugin="market_analyzer", on=False), HANDLE, picture("shop"),
    send(type="turn", plugin="market_analyzer", on=True), HANDLE, *[picture("shop")] * 2, send(type="no such"), {"call": "send", "given": ["{"]},
    {"call": "hand", "given": ["market_analyzer", "[1]"]}, {"call": "hand", "given": ["nobody", "[1]"]}, {"call": "hand", "given": ["market_analyzer", "[" * 5000]}, HANDLE,
    picture("huge"), SHOWABLE, {"call": "again"}, picture("shop"), picture("small"), SHOWABLE, picture("nothing"), picture("nothing"), SHOWABLE, {"call": "step", "later": 7000}, {"call": "share_over"}, SHOWABLE, {"call": "again"}, {"call": "step", "later": 60_000},
    share(WINDOWS, "monitor"), *[picture("windows")] * 3, SHOWABLE, picture("shop", later=1), {"call": "again", "later": 30_000}, CLICK(id="End"), HANDLE,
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
    folder.mkdir(exist_ok=True)
    with given_out(files) as page, page.visit(program, folder / "profile", gently=True):
        where, told = page.get(timeout=LIMIT)
    assert where == "/told"
    return told


VERSION = re.compile(r"\bLeafPeek \d+\.\d+\.\d+(-dev)?")
RUNS_ON = re.compile(r"(LeafPeek started), (with Python \S+ on \S+ \(\w+\)|on a web page)$", re.MULTILINE)


PANELS_OF_RUST = ("to_sell", "dragged_item", "character_info")  # those that 0.4 reads and Python does not, in the order in which it names them
SELLER_OR_TITLE = "once it has read the seller's name or the shop's title."  # 0.4 keeps a shop's prices without its seller, and says so
SELLER_ALONE = "once it has read the seller's name."
TABLES_OF_RUST = ("unnamed", "unnamed_rows")  # the shops kept without a seller's name
ANOTHER_PACE = re.compile(r"^# The most pictures read each second.*\n", re.MULTILINE)  # what settings/core.yaml says above `pictures_per_second`


def without_the_version(text):
    """A log or a file without LeafPeek's version and what it runs on, which the first line names, and without what 0.4 has on purpose and Python has not."""
    return ANOTHER_PACE.sub("", RUNS_ON.sub(r"\1", VERSION.sub("LeafPeek", text)).replace("".join(f", {panel}" for panel in PANELS_OF_RUST), ""))


def without_what_is_new(view):
    """The view without what 0.4 has on purpose and Python has not: the other range of `pictures_per_second`, the two panels, and the Debugger's drawing, which
    shows every picture at once (`every_picture`), so that it is a picture ahead of Python's."""
    core = view["declarations"]["core"]
    assert any(one["name"] == "pictures_per_second" for one in core)
    plugins = [{name: value for name, value in one.items() if one["name"] != "debugger" or name not in ("shapes", "panel")} for one in view["plugins"]]
    return {**view, "plugins": plugins, "declarations": {**view["declarations"], "core": [one for one in core if one["name"] != "pictures_per_second"]},
            "not_needed": [panel for panel in view["not_needed"] if panel not in PANELS_OF_RUST]}


def plain(step):
    """A step without what must differ: how long it took, and LeafPeek's version with what it runs on."""
    answer = step["answer"]
    if isinstance(answer, str) and answer[:1] in "{[n\"":
        answer = json.loads(answer)
    if isinstance(answer, dict) and "failed" in answer:  # a call at the wrong time: only the worker's own console gets it, and Python names the kind of error first
        answer["failed"] = answer["failed"].removeprefix("ValueError: ")
    if isinstance(answer, dict) and isinstance(answer.get("view"), str):
        answer["view"] = without_what_is_new(json.loads(answer["view"].replace(SELLER_OR_TITLE, SELLER_ALONE)))
    return {"answer": answer, "lines": [[how, without_the_version(line)] for how, line in step["lines"]], "files": {path: file["size"] if not path.endswith((".log", ".sqlite3", "core.yaml")) else 0 for path, file in step["files"].items()}}


def is_number(value):
    return isinstance(value, int | float) and not isinstance(value, bool)


def told_shortly(wrong):
    """The differences, those at the same kind of place together: how many, and the first one."""
    kinds = {}
    for one in wrong:
        kinds.setdefault(re.sub(r"\d+", "#", re.sub(r"^step \d+, \S+?(?=\.)|: Python .*", "", one, flags=re.DOTALL)), []).append(one)
    return f"{len(wrong)} differences:\n" + "\n".join(f"{len(found)} times: {found[0]}" for found in kinds.values())


def different(one, other, at=""):
    """The places in which two answers differ, each with both values."""
    if isinstance(one, dict) and isinstance(other, dict):
        for name in [*one, *(name for name in other if name not in one)]:
            yield from different(one.get(name, "(missing)"), other.get(name, "(missing)"), f"{at}.{name}")
    elif isinstance(one, list) and isinstance(other, list) and len(one) == len(other):
        for number, (mine, its) in enumerate(zip(one, other)):
            yield from different(mine, its, f"{at}[{number}]")
    elif is_number(one) and is_number(other):
        # A page has only one kind of number, so 5 and 5.0 are the same to it. And Python for the browser gives a time of day with a wrong seventh decimal.
        if abs(one - other) > 1e-6:
            yield f"{at}: Python {one}, Rust {other}"
    elif one != other or type(one) is not type(other):
        yield f"{at}: Python {json.dumps(one)[:300]}, Rust {json.dumps(other)[:300]}"


def rows_of(content, folder):
    """Every row of a database, table by table."""
    path = folder / "one.sqlite3"
    path.write_bytes(content)
    with sqlite3.connect(path) as database:
        found = {name: [list(row) for row in database.execute(f'SELECT * FROM "{name}"')] for (name,) in database.execute("SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name")}
    database.close()
    # Those that 0.4 alone has are left out while they are empty. A row in one is a difference: every shop shown here has a seller that reads
    return {name: rows for name, rows in found.items() if rows or name not in TABLES_OF_RUST}


def kept(run, folder):
    """What the files hold at the end, each in a form that can be compared."""
    found = {}
    for path, file in run["steps"][-1]["files"].items():
        content = base64.b64decode(file["bytes"])
        found[path] = rows_of(content, folder) if path.endswith(".sqlite3") else without_the_version(content.decode("utf-8")).split("\n")
    return found


def the_same(python, rust, steps, folder):
    wrong = []
    for number, (what, theirs, ours) in enumerate(zip(steps, python["steps"], rust["steps"])):
        wrong += [f"step {number}, {what.get('picture') or what['call']}{place}" for place in different(plain(theirs), plain(ours))]
    wrong += [f"at the end, {place}" for place in different(kept(python, folder), kept(rust, folder))]
    return wrong


def firefox_or_skip():
    """Playwright's Firefox. The person's own is never started."""
    usual = {"darwin": Path.home() / "Library" / "Caches", "win32": Path(os.environ.get("LOCALAPPDATA") or Path.home())}.get(sys.platform, Path.home() / ".cache")
    folder = Path(os.environ.get("PLAYWRIGHT_BROWSERS_PATH") or usual / "ms-playwright")
    found = [path for version in sorted(folder.glob("firefox-*"), reverse=True) for path in (version / "firefox/firefox", version / "firefox/firefox.exe", *version.glob("firefox/*.app/Contents/MacOS/firefox"))]
    program = next((path for path in found if path.is_file()), None)
    return program or pytest.skip("Playwright keeps no Firefox on this computer")


def start_firefox(program, profile, address, log=None, more=()):
    """As `chromium.start`: without a window, with a new and empty profile. It reaches this computer alone."""
    profile.mkdir(parents=True)
    only_here = {"network.proxy.type": 1, "network.proxy.http": "127.0.0.1", "network.proxy.http_port": 9, "network.proxy.ssl": "127.0.0.1", "network.proxy.ssl_port": 9, "network.proxy.no_proxies_on": "127.0.0.1"}
    quiet = {"app.update.enabled": False, "browser.shell.checkDefaultBrowser": False, "datareporting.policy.dataSubmissionEnabled": False, "toolkit.telemetry.enabled": False}
    (profile / "user.js").write_text("".join(f"user_pref({json.dumps(name)}, {json.dumps(value)});\n" for name, value in (only_here | quiet).items()), encoding="utf-8")
    return subprocess.Popen([str(program), "-headless", "-no-remote", "-profile", str(profile), address], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=log or subprocess.DEVNULL)


@pytest.mark.parametrize("kind", ["Chromium", "Firefox"])
def test_both_say_and_keep_the_same(tmp_path, monkeypatch, kind):
    program = chromium_or_skip() if kind == "Chromium" else firefox_or_skip()
    if kind == "Firefox":
        monkeypatch.setattr(page_answers.chromium, "start", start_firefox)
    python, rust = played(program, [({"who": who}, FIRST) for who in ("python", "rust")], tmp_path)
    assert python["start"]["format"] == rust["start"]["format"]
    refused = [json.loads(step["answer"])["refused"] for what, step in zip(FIRST, rust["steps"]) if what.get("picture") == "/huge.png"]
    assert len(refused) == 1 and refused[0].startswith("LeafPeek did not take a picture of 4001 × 4001: ")
    wrong = the_same(python, rust, FIRST, tmp_path)
    assert not wrong, told_shortly(wrong)


def test_what_python_kept_is_there_with_rust(tmp_path):
    """A visitor of version 0.3 has files that Python wrote. Both go on with them alike, also while a page checks first."""
    program = chromium_or_skip()
    later = {"start": 5_000_000}
    (python,) = played(program, [({"who": "python"}, FIRST)], tmp_path / "first")
    kept_files = {path: file["bytes"] for path, file in python["steps"][-1]["files"].items() if not path.startswith("logs/")}  # keeping.ts keeps no logs
    runs = [({"who": who, "kept": kept_files, **later, **more}, steps) for steps, more in ((SECOND, {}), (CHECKING, {"checking": True})) for who in ("python", "rust")]
    told = played(program, runs, tmp_path / "second")
    wrong = [place for at in range(0, len(runs), 2) for place in the_same(told[at], told[at + 1], runs[at][1], tmp_path)]
    assert not wrong, told_shortly(wrong)


@pytest.fixture
def in_rust(monkeypatch):
    """The browser tests of Python's reader, given the files of the one in Rust."""
    def given(module):
        monkeypatch.setattr(module, "files_or_skip", rust_or_skip)
        return module
    return given


def test_the_small_page_reads_a_canvas(tmp_path, in_rust):
    import test_reader_page_in_browser as page

    in_rust(page).test_the_small_page_reads_a_canvas_and_shows_what_it_read(tmp_path)


def test_a_picture_for_somebody_else_holds_no_known_name(tmp_path, in_rust):
    import test_reader_in_browser as whole

    in_rust(whole).test_a_picture_for_somebody_else_holds_no_known_name(tmp_path)


def test_a_player_s_files_stay_after_the_browser_was_killed(tmp_path, in_rust):
    import test_kept_in_browser as kept_in_browser

    in_rust(kept_in_browser).test_settings_a_session_and_a_shop_are_there_after_the_browser_was_killed_and_with_another_version(tmp_path)


def test_a_player_s_files_from_python_are_there_with_rust(tmp_path, monkeypatch):
    """The first visit has Python's reader and the second one Rust's, at another address, as after an update of a site."""
    import test_kept_in_browser as kept_in_browser

    (version, _), (_, ours) = files_or_skip(), rust_or_skip()
    another = f"reader/{version}-another/"

    def updated(files):
        for name in [name for name in files if name.startswith(another) and not name.endswith("/refusing-worker.js")]:
            del files[name]
        files.update({another + name: data for name, data in ours.items()})  # the very same dictionary, which the test changes between the visits
        return given_out(files)

    monkeypatch.setattr(kept_in_browser, "given_out", updated)
    kept_in_browser.test_settings_a_session_and_a_shop_are_there_after_the_browser_was_killed_and_with_another_version(tmp_path)


def test_one_reader_takes_the_data_over_from_another(tmp_path, in_rust):
    import test_kept_in_browser as kept_in_browser

    in_rust(kept_in_browser).test_one_reader_takes_the_data_over_from_another_and_no_two_have_them_at_once(tmp_path)
