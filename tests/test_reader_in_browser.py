"""LeafPeek's reader reads the same in a browser as on the desktop, with the files that a web page gets (tools/build_reader.py).

This needs the build step's downloads and a Chromium on this computer, and fetches neither: where one is missing the comparison is skipped, and
the reason says what to do. Where LEAFPEEK_READER_DOWNLOADS says that the downloads are there, and they are not, it fails."""

from __future__ import annotations

import base64
import json
import os
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler
from pathlib import Path

import cv2
import numpy as np
import pytest
from chrome_like import SENDERS, moved
from parts_pictures import PANELS, SHOP_AT, WITH_A_DESCRIPTION, WITH_A_PLAYER_SHOP, WITH_AN_NPC_SHOP, WITH_THE_CHANNELS, paste, scene
from shop_bar import bar, under

TREE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TREE / "tools"))

import build_reader  # noqa: E402
from browser_reading import chromium, reading  # noqa: E402

from leafpeek.builtin import player_shop  # noqa: E402
from leafpeek.host import quiet_server  # noqa: E402



def with_its_bar_under_a_description(pixels):
    """The thumb on a middle page, seen through a real description's box."""
    paste(pixels, under(bar(93), 91), (SHOP_AT[0] + player_shop.TRACK[0], SHOP_AT[1] + player_shop.ARROWS[0]))
    return pixels


SCENES = {
    "a player shop": scene(WITH_A_PLAYER_SHOP, exp="244,913[75.53%]"),
    "an NPC shop": scene(WITH_AN_NPC_SHOP, exp="244,913[75.53%]"),
    "the channels": scene(WITH_THE_CHANNELS, exp="244,963[75.55%]"),
    "a description": scene(WITH_A_DESCRIPTION, exp="245,013[75.56%]"),
    "a player shop's bar under a description": with_its_bar_under_a_description(scene(WITH_A_PLAYER_SHOP, exp="245,013[75.56%]")),
    "a player shop again": scene(WITH_A_PLAYER_SHOP, exp="245,013[75.56%]", messages=("You received EXP (+100)",)),
}


def first_pixels_right(pixels):
    """Doubled, and above the status bar only the first pixel of each block of four is right. So it reads only where the browser's OpenCV takes that one for "nearest",
    as `leafpeek.engine.analysis._every_other` needs."""
    full = pixels.repeat(2, 0).repeat(2, 1)
    above = full[:-2 * 60]
    wrong = 255 - above
    wrong[::2, ::2] = above[::2, ::2]
    above[:] = wrong
    return full


# How the pictures are sent, by what the engine is told of them: whether a browser shares them, and whose letters they show.
WAYS = {
    "as they are": (False, "mac", lambda pixels: pixels),
    "doubled": (False, "mac", lambda pixels: pixels.repeat(2, 0).repeat(2, 1)),
    "doubled, with the first pixels right alone": (False, "mac", first_pixels_right),
    "from Chrome on a Mac, a row off": (True, "mac", lambda pixels: SENDERS["mac"](moved(pixels.repeat(2, 0).repeat(2, 1), 1, 0))),
    "from Chrome on Windows": (True, "windows", lambda pixels: SENDERS["windows"](pixels.repeat(2, 0).repeat(2, 1))),
}


def png(pixels):
    well, data = cv2.imencode(".png", pixels, [cv2.IMWRITE_PNG_COMPRESSION, 1])
    assert well
    return data.tobytes()


def files_or_skip():
    listed, folder = build_reader.the_list(), build_reader.downloads_folder()
    if build_reader.missing(listed["downloads"], folder):
        tell = pytest.fail if os.environ.get("LEAFPEEK_READER_DOWNLOADS") else pytest.skip
        tell(f"the reader's downloads are not in {folder}. To fetch them once (20 MB): python tools/build_reader.py --download-only")
    return build_reader.make(TREE, build_reader.tracked(TREE), listed, folder)


def chromium_or_skip():
    if (found := chromium.program()) is None:
        pytest.skip("there is no Chromium, Chrome or Edge on this computer. LEAFPEEK_CHROMIUM can name one.")
    return found


def test_the_browser_reads_what_the_desktop_reads(tmp_path):
    """Every kind of panel, sent in five ways, to one browser: starting it takes the longest. Values, reasons, areas, accepted values and events."""
    (version, files), program = files_or_skip(), chromium_or_skip()
    listed = {package["name"]: package["version"] for package in build_reader.the_list()["packages"]}
    wrong = []
    with chromium.Browser(program, version, files, tmp_path / "profile") as browser:
        assert browser.versions == {"Python": listed["Python"], "NumPy": listed["numpy"], "OpenCV": listed["opencv-python"].rsplit(".", 1)[0], "PyYAML": listed["pyyaml"]}
        assert browser.plugins == {"debugger": "", "market_analyzer": "", "party_quester": "", "progression_tracker": ""}, "leafpeek.zip lacks something that the host or a plugin needs"
        for way, (shared, computer, sent) in WAYS.items():
            desktop, seen, events = reading.Reader(shared, computer), set(), ""
            for n, (name, pixels) in enumerate(SCENES.items()):
                picture = png(sent(pixels))
                ours, theirs = desktop.read(picture), browser.read(picture, shared, computer, new=n == 0)
                wrong += [f"{name}, {way}: {what} is {ours.get(what)} on the desktop and {theirs.get(what)} in the browser" for what in reading.differences(ours, theirs)]
                seen |= {what.removeprefix("value ") for what, text in ours.items() if what.startswith("value ") and text != "None"}
                events += ours["events"]
                assert ("scroll_position=93" in ours["value player_shop"]) == ("under a description" in name), f"{name}, {way}: the place was not read, so nothing was compared of it"
            wanted = {"exp", "hp", "level", "mp", "inventory_part", *PANELS.values()}
            if computer == "windows":  # the made pictures hold a Mac's letters, by which these two are not found there
                wanted -= {"descriptions", "map"}
            else:
                assert "exp_progress" in events, f"{way}: no progress was told"
            assert wanted <= seen, f"{way}: {', '.join(sorted(wanted - seen))} not read at all, so nothing was compared of it"
    assert not wrong, "\n".join(wrong)


def test_a_picture_for_somebody_else_holds_no_known_name(tmp_path):
    """Pixel for pixel from the whole reader: the worker's canvas, Python's places and the page. What is made of two pictures that differ in the names alone is the same."""
    import test_showable as showable
    from test_reader_page_in_browser import played

    (version, files), program = files_or_skip(), chromium_or_skip()
    built = TREE / "web" / "library" / "dist"
    if not (built / "reader" / "covering.js").is_file():
        pytest.skip("the library is not built: npm ci, then npm run build")
    pictures = {f"{names}.png": showable.sent(showable.game((showable.an_inventory(), (560, 250)), (showable.a_shop(names), showable.SHOP), names=names), ("mac", "double")) for names in (showable.ONE, showable.OTHER)}
    asked = [["/1.png", "window"], ["/2.png", "window"], ["/1.png", "monitor"]]
    given = {"index.html": b'<!doctype html><script type="module" src="/taken.js"></script>', "taken.js": (Path(__file__).parent / "reader_page/taken.js").read_bytes(),
             "what.json": json.dumps({"worker": f"/reader/{version}/worker.js", "pictures": asked}).encode(), **{name: png(pixels) for name, pixels in pictures.items()},
             **{f"lib/{path.relative_to(built).as_posix()}": path.read_bytes() for path in built.rglob("*.js")}, **{f"reader/{version}/{name}": data for name, data in files.items()}}
    one, other, whole_screen = played(program, given, tmp_path / "profile")
    assert whole_screen["taken"] is False and whole_screen["why"] == "not a window"
    for made in (one, other):
        assert (made["taken"], made["found"], made["level"]) == (True, True, 41) and made["waited"] >= 1000
    shown = [[cv2.imdecode(np.frombuffer(base64.b64decode(made[which]), np.uint8), cv2.IMREAD_COLOR) for which in ("covered", "nearlyWhole")] for made in (one, other)]
    assert [int((mine != theirs).any(axis=-1).sum()) for mine, theirs in zip(*shown)] == [0, 0]
    assert (pictures["1.png"] != pictures["2.png"]).any()
    for made, expected in zip(shown[0], showable.both(pictures["1.png"])[0]):  # the same parts as on the desktop, whatever the canvas does to their colours
        assert made.shape == expected.shape and ((made == showable.s.COVER).all(axis=-1) == (expected == showable.s.COVER).all(axis=-1)).mean() > 0.9999
        assert np.abs(made.astype(int) - expected).max() <= 6


def test_one_other_value_is_found_and_named():
    ours = reading.Reader(False, "mac").read(png(SCENES["a player shop"]))
    theirs = dict(ours)
    assert reading.differences(ours, theirs) == []
    theirs["value exp"] = theirs["value exp"].replace("244913", "244918")
    del theirs["area exp_text"]
    assert reading.differences(ours, theirs) == ["area exp_text", "value exp"]


def test_without_the_downloads_the_reason_names_the_command(monkeypatch, tmp_path):
    monkeypatch.delenv("LEAFPEEK_READER_DOWNLOADS", raising=False)
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    with pytest.raises(pytest.skip.Exception, match="python tools/build_reader.py --download-only"):
        files_or_skip()


def test_a_named_folder_without_the_downloads_is_an_error(monkeypatch, tmp_path):
    monkeypatch.setenv("LEAFPEEK_READER_DOWNLOADS", str(tmp_path))
    with pytest.raises((pytest.fail.Exception, pytest.skip.Exception), match="python tools/build_reader.py --download-only") as said:
        files_or_skip()
    assert said.type is pytest.fail.Exception  # a skip that is not caught would only skip this test


def test_without_a_chromium_the_reason_names_the_variable(monkeypatch):
    monkeypatch.delenv("LEAFPEEK_CHROMIUM", raising=False)
    monkeypatch.setattr(chromium, "_playwright_s", list)
    monkeypatch.setattr(chromium, "_installed", lambda: [Path("/not/there")])
    with pytest.raises(pytest.skip.Exception, match="LEAFPEEK_CHROMIUM can name one"):
        chromium_or_skip()


def test_a_named_chromium_that_is_not_there_is_an_error(monkeypatch, tmp_path):
    monkeypatch.setenv("LEAFPEEK_CHROMIUM", str(tmp_path / "chrome"))
    with pytest.raises(chromium.Failed, match="which does not exist"):
        chromium.program()


def test_playwright_s_newest_browser_without_a_window_comes_first(monkeypatch, tmp_path):
    monkeypatch.setenv("PLAYWRIGHT_BROWSERS_PATH", str(tmp_path))
    monkeypatch.delenv("LEAFPEEK_CHROMIUM", raising=False)
    wanted = ["chromium_headless_shell-1255/chrome-headless-shell-mac-arm64/chrome-headless-shell", "chromium_headless_shell-987/chrome-headless-shell-win64/chrome-headless-shell.exe",
              "chromium-1300/chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing", "chromium-1255/chrome-linux/chrome"]
    for name in (*wanted, "firefox-1572/firefox/firefox", "chromium-1255/chrome-linux/chrome_crashpad_handler"):
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).touch()
    assert [path.relative_to(tmp_path).as_posix() for path in chromium._playwright_s()] == wanted
    assert chromium.program() == tmp_path / wanted[0]


def test_a_browser_that_ends_is_told_at_once(tmp_path):
    """Python stands in for a browser: it does not know the first option, and ends."""
    with pytest.raises(chromium.Failed, match="the browser ended with exit code"):
        chromium.Browser(Path(sys.executable), "1-0", {}, tmp_path)


def test_a_browser_that_says_nothing_fails_after_the_limit(tmp_path, monkeypatch):
    """A program that waits for ever stands in for a browser. It is ended too."""
    started, start = [], subprocess.Popen

    def silent(command, **more):
        started.append(start([sys.executable, "-c", "import threading; threading.Event().wait()"], **more))
        return started[0]

    monkeypatch.setattr(subprocess, "Popen", silent)
    with pytest.raises(chromium.Failed, match="did not answer within 0.2 seconds"):
        chromium.Browser(Path("a browser"), "1-0", {}, tmp_path, limit=0.2)
    assert started[0].poll() is not None


@pytest.fixture
def tool(monkeypatch):
    monkeypatch.syspath_prepend(str(TREE / "tools"))
    import compare_reader

    return compare_reader


@pytest.mark.parametrize(("kept", "changed", "code", "told"), [
    (True, {}, 0, ""),
    (True, {"value exp": "Secretname"}, 1, "recorded: 2 differences"),
    (False, {}, 1, "recorded: nothing was compared, from 0 pictures"),
])
def test_the_command_ends_well_only_when_all_sets_were_read_the_same(tool, monkeypatch, tmp_path, capsys, kept, changed, code, told):
    class Alike:
        """In place of the browser: reads as the desktop does, but for what is changed."""
        versions = {}

        def __init__(self, *_):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *_):
            pass

        def read(self, data, browser, computer, new):
            if new:
                self.reader = reading.Reader(browser, computer)
            return self.reader.read(data) | changed

    path = tmp_path / "one.png"
    path.write_bytes(png(SCENES["a player shop"]))
    monkeypatch.setattr(tool.build_reader, "make", lambda *_: ("1-0", {}))
    monkeypatch.setattr(chromium, "program", lambda: Path("a browser"))
    monkeypatch.setattr(chromium, "Browser", Alike)
    monkeypatch.setattr(tool, "kept_pictures", lambda folder: [tool.Set("recorded", False, [(path, "mac")] * 2 if kept else [])])
    assert tool.main([]) == code
    out = capsys.readouterr()
    assert told in out.err and "Secretname" not in out.out + out.err


def test_the_kept_pictures_are_compared_and_only_counts_are_told(tool, tmp_path):
    """A made-up data folder: a share from a Mac, one from Windows, a folder that no browser made, and two recordings. One value, one area and the events
    are changed on the browser's side."""
    picture = png(SCENES["a player shop"])
    for folder, says in (("browser-check/one", {"about.json": '{"browser": "Google Chrome 158 on MacIntel"}'}), ("browser-check/two", {"pictures.jsonl": '{"about": {"browser": "Edge 159 on Win32"}}\n{}\n'}),
                         ("browser-check/own", {}), ("recordings/Secretname", {"recording.jsonl": '{"type": "header", "platform": "windows"}\n'}), ("recordings/other", {"recording.jsonl": "{}"})):
        pictures = tmp_path / folder / ("frames" if "recordings" in folder else "")
        pictures.mkdir(parents=True)
        for name in ("Secretname-1.png", "Secretname-2.png"):
            (pictures / name).write_bytes(picture)
        for name, text in says.items():
            (tmp_path / folder / name).write_text(text, encoding="utf-8")
    shared, recorded, again = tool.kept_pictures(tmp_path)
    assert [(path.parent.name, computer) for path, computer in shared.pictures] == [("one", "mac")] * 2 + [("two", "windows")] * 2
    assert sorted(computer for _, computer in recorded.pictures) == ["mac", "mac", "windows", "windows"] and again.pictures == recorded.pictures
    assert (shared.browser, recorded.browser, again.browser) == (True, False, True)
    assert [path.name for path, _ in tool.kept_pictures(tmp_path, most=2)[1].pictures] == ["Secretname-1.png", "Secretname-1.png"], "spread over all"

    engines, given = [], []

    def in_browser(data, browser, computer, new):
        given.append((browser, computer, new))
        if new:
            engines.append(reading.Reader(browser, computer))
        found = engines[-1].read(data)
        return found | {"value exp": "Secretname", "events": "Secretname"} | ({"area exp_text": "Secretname"} if len(given) == 1 else {})

    counts = tool.compare(recorded, in_browser)
    assert given == [(False, computer, new) for _, computer in recorded.pictures[::2] for new in (True, False)]
    told = list(tool.lines(recorded.name, counts))
    values = [text for computer in ("mac", "windows") for name, text in reading.Reader(False, computer).read(picture).items() if name.startswith("value ") and text != "None"]
    assert told[0] == f"recorded: 4 pictures, {2 * len(values)} values read" and len(values) > 10
    assert told[1:] == ["  different, value: 4 (exp 4)", "  different, reason: 0", "  different, area: 1 (exp_text 1)", "  different, accepted: 0", "  different, events: 4", "  different, unread: 0"]
    assert "Secretname" not in "\n".join(told)


STARTS = """
import sys, threading
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from browser_reading import chromium
browser = chromium.start(Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4], log=sys.stdout.buffer)
Path(sys.argv[5]).write_text(str(browser.pid), encoding="utf-8")
threading.Event().wait()
"""


@pytest.mark.skipif(sys.platform != "win32", reason="only Windows ends a program's programs with it (tools/browser_reading/chromium.py, `start`)")
def test_a_browser_ends_with_the_program_that_started_it_even_when_that_one_is_killed(tmp_path):
    """As the workers of a parallel test run are when one of them fails badly: no `finally` of theirs runs then."""
    asked = threading.Event()

    class Asked(BaseHTTPRequestHandler):
        def do_GET(self):
            asked.set()
            self.send_error(404)

        def log_message(self, *_):
            pass

    server = quiet_server.bound(0, Asked)
    serving = threading.Thread(target=server.serve_forever)
    serving.start()
    number = tmp_path / "browser.txt"
    starter = subprocess.Popen([sys.executable, "-c", STARTS, str(TREE / "tools"), str(chromium_or_skip()), str(tmp_path / "profile"),
                                f"http://127.0.0.1:{server.server_port}/", str(number)], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE)
    try:
        assert asked.wait(60)
        starter.kill()
        starter.communicate(timeout=20)  # the browser holds the other end of this pipe too, so it closes when both have ended
    finally:
        starter.kill()
        if number.exists():  # nothing is left to end, unless the test fails
            subprocess.run(["taskkill", "/F", "/T", "/PID", number.read_text(encoding="utf-8")], capture_output=True, timeout=30)
        starter.communicate(timeout=20)
        server.shutdown()
        serving.join()
        server.server_close()
