"""What a player's logs and pages may say about the computer that LeafPeek runs on: nothing (server part 1, spec section 6)."""

from __future__ import annotations

import json
import logging
import platform
import re
import time
from pathlib import Path

import cv2
import numpy as np
import pytest

import leafpeek
import waiting
from leafpeek.engine.inputs import PushInput
from leafpeek.host import logs
from leafpeek.host.hide import Hide
from leafpeek.host.host import Host
from system_help import unwritable

UNIX = Hide([("/data/accounts/17", "<folder>"), ("/data/accounts/17/home", "~"), ("/srv/my plugins", "<plugins>"), ("/srv/o'neil", "<plugins 2>"),
             ("/opt/v/lib/python3.14/site-packages/leafpeek", "leafpeek"), ("/opt/v/lib/python3.14/site-packages", "<python>"),
             ("/opt/v", "<python>"), ("/", "everything"), ("/usr/local", "<python>")])
AT_HOME = Hide([("/Users/op/lp-secret/17", "<folder>"), ("/Users/op/lp-secret/plugins", "<plugins>"), ("/Users/op", "~")])
WINDOWS = Hide([("C:\\Users\\Jane Doe\\LP", "<folder>"), ("C:\\Users\\Jane Doe", "~"), ("\\\\srv\\share\\pl", "<plugins>"), ("C:\\", "everything")])

BOTH = [  # a text, and what it becomes in every line, a plugin's own ones too
    (UNIX, "settings in /data/accounts/17/settings, data in /data/accounts/17", "settings in <folder>/settings, data in <folder>"),
    (UNIX, "(its log is /data/accounts/17/logs/plugins/a.log)", "(its log is <folder>/logs/plugins/a.log)"),
    (UNIX, 'File "/opt/v/lib/python3.14/site-packages/leafpeek/host/host.py", line 3', 'File "leafpeek/host/host.py", line 3'),
    (UNIX, 'File "/opt/v/lib/python3.14/site-packages/cv2/x.py", line 3', 'File "<python>/cv2/x.py", line 3'),
    (UNIX, "in /data/accounts/17.", "in <folder>."),
    (UNIX, "'/srv/my plugins/p/main.py'", "'<plugins>/p/main.py'"),
    (UNIX, "\"/srv/o'neil/p/main.py\"", '"<plugins 2>/p/main.py"'),
    (UNIX, "file:///srv/my%20plugins/p/main.py", "file:<plugins>/p/main.py"),
    (UNIX, "f=%2Fsrv%2Fmy%20plugins%2Fp", "f=<plugins>%2Fp"),
    (UNIX, "//data//accounts//17//x", "<folder>//x"),
    (UNIX, "/DATA/Accounts/17/x", "<folder>/x"),
    (UNIX, "path=/data/accounts/17/x [/data/accounts/17/y]", "path=<folder>/x [<folder>/y]"),
    (UNIX, "/private/data/accounts/17/x /System/Volumes/Data/data/accounts/17", "<folder>/x <folder>"),
    (AT_HOME, "(its log is ~/lp-secret/17/logs/plugins/a.log)", "(its log is <folder>/logs/plugins/a.log)"),
    (AT_HOME, "~op/lp-secret/17/x ~/lp-secret/plugins/a", "<folder>/x <plugins>/a"),
    (AT_HOME, "/Users/op/x.log", "~/x.log"),
    (WINDOWS, r"in C:\Users\Jane Doe\LP\logs\x.log now", r"in <folder>\logs\x.log now"),
    (WINDOWS, r"[WinError 2] 'C:\\Users\\Jane Doe\\LP\\x.log'", r"[WinError 2] '<folder>\\x.log'"),
    (WINDOWS, r"c:/users/jane doe/lp/x.log", r"<folder>/x.log"),
    (WINDOWS, r"\\?\C:\Users\Jane Doe\LP\x.log", r"<folder>\x.log"),
    (WINDOWS, r"~\LP\x.log", r"<folder>\x.log"),
    (WINDOWS, "at \\\\srv\\share\\pl\\a\\main.py", r"at <plugins>\a\main.py"),
    (WINDOWS, r"at '\\\\srv\\share\\pl\\a\\main.py'", r"at '<plugins>\\a\\main.py'"),
    (WINDOWS, r"\\?\UNC\srv\share\pl\a", r"<plugins>\a"),
]
OWN = [  # the same in LeafPeek's own lines only; a plugin's own line stays as it is
    (UNIX, "/data/accounts/170/x and /data/accounts/17.old/y", "…/x and …/y"),
    (UNIX, "[Errno 2] No such file: '/srv/a b/c.bin'", "[Errno 2] No such file: '…/c.bin'"),
    (UNIX, "could not start: '/nonexistent/prog'; starting", "could not start: '…/prog'; starting"),
    (UNIX, "Jo's Tracker could not start: [Errno 2] No such file or directory: '/opt/operator/bin/prog'",
     "Jo's Tracker could not start: [Errno 2] No such file or directory: '…/prog'"),
    (UNIX, "Jo's Tracker could not start: [Errno 2] No such file or directory: '/opt/operator name/bin/prog'",
     "Jo's Tracker could not start: [Errno 2] No such file or directory: '…/prog'"),
    (UNIX, "PermissionError: [Errno 13] \"/opt/o'neil/bin/prog\"", 'PermissionError: [Errno 13] "…/prog"'),
    (UNIX, "/opt/o'neil/bin/prog", "…/prog"),
    (UNIX, "'/opt/o'neil/my bin/prog'", "'…/prog'"),
    (UNIX, r"""'/opt/o\'neil "x" y/bin/prog'""", "'…/prog'"),
    (UNIX, "at file:///opt/operator/x.py", "at file:…/x.py"),
    (UNIX, "path=/opt/operator/x.py", "path=…/x.py"),
    (UNIX, "'path=/opt/operator name/x.py'", "'path=…/x.py'"),
    (UNIX, "[/opt/operator/x.py] (/opt/operator/x.py)", "[…/x.py] (…/x.py)"),
    (UNIX, "cc -I/opt/operator/include", "cc -I…/include"),
    (UNIX, "/opt/operator(1)/x,y/z.py, then", "…/z.py, then"),
    (UNIX, "'/opt/operator name/bin/pr … (cut)", "'…/pr … (cut)"),  # no closing quote: to the end of the line
    (UNIX, "the engine: “/opt/operator name/x”", "the engine: “…/x”"),
    (UNIX, "~/private/x.log", "…/x.log"),
    (UNIX, "[Errno 13] Permission denied: '/data/accounts'", "[Errno 13] Permission denied: '…'"),  # it holds the player's folder
    (AT_HOME, "~/lp-secret: no", "…: no"),
    (UNIX, "/Users/jane, /home/jane/ and C:\\Users\\jane", "…, … and …"),
    (UNIX, "OpenCV(5.1.0) /Users/runner/work/o/color.hpp:98: error: (-15:Bad", "OpenCV …/color.hpp:98: error: (-15:Bad"),
    (UNIX, "/usr/local/operator/x", "…/x"),
    (UNIX, "/usr/lib/python3.14", "…/python"),
    (WINDOWS, r"'D:\\Games\\my x\\y.exe'", "'…/y.exe'"),
    (WINDOWS, r"at D:\Games\x\y.exe and \\other\share\q\r.py x", "at …/y.exe and …/r.py x"),
    (WINDOWS, r"\\?\D:\Games\y.exe", "…/y.exe"),
    (WINDOWS, r"D:/Games/y.exe", "…/y.exe"),
]
KEPT = ["HP/MP", "3 / 4", "12/22 /10", "https://a.b/c", "https://a.b/python3/c", "see https://a.b/c/d?e=/f/g, then", "http://127.0.0.1:8000/a/b", "wss://a/b/c", "settings/core.yaml", "a/b/c/d",
        "EXP 1,234 (5.6%)", "1/2/3", "leafpeek/host/host.py", "<folder>/logs/plugins/a.log", "…/c.bin", "./a/b", "it's 5/6 of don't", "", "/", "'/'", "\\", "Jo's Tracker's drawing",
        "and/or", "~5/10"]


@pytest.mark.parametrize("hide, text, wanted", BOTH)
def test_known_folders_are_written_by_name_in_every_line(hide, text, wanted):
    assert hide(text, theirs=True) == wanted


@pytest.mark.parametrize("hide, text, wanted", OWN)
def test_other_paths_keep_their_last_part_in_leafpeek_s_own_lines(hide, text, wanted):
    assert hide(text) == wanted
    assert hide(text, theirs=True) == text


@pytest.mark.parametrize("text", KEPT)
def test_ordinary_words_and_web_addresses_stay(text):
    for hide in (UNIX, AT_HOME, WINDOWS):
        assert hide(text) == text == hide(text, theirs=True)


def test_a_web_address_whose_computer_is_called_like_a_folder_stays():
    hide = Hide([("/data", "<folder>")])
    assert hide("https://data/x and /data/x") == "https://data/x and <folder>/x"


def test_a_folder_s_name_is_found_however_its_letters_are_written():
    hide = Hide([("/srv/José plugins", "<plugins>")])
    for written in ("/srv/José plugins", "/srv/Jose\u0301 plugins", ascii("/srv/José plugins")[1:-1], json.dumps("/srv/José plugins")[1:-1], "/srv/Jos%C3%A9%20plugins"):
        assert hide(f"at {written}/a.py", theirs=True) == "at <plugins>/a.py", written


def test_a_folder_is_also_found_where_its_links_lead(tmp_path):
    real = tmp_path / "real"
    real.mkdir()
    try:
        (tmp_path / "link").symlink_to(real, target_is_directory=True)
    except OSError:
        pytest.skip("links cannot be made here")
    hide = Hide([(tmp_path / "link", "<folder>")])
    assert hide(f"{tmp_path / 'link' / 'x'} {real.resolve() / 'x'}", theirs=True).replace("\\", "/") == "<folder>/x <folder>/x"


def test_the_legend_says_which_folder_each_name_stands_for():
    assert "<folder> is /data/accounts/17" in UNIX.legend() and "<plugins 2> is /srv/o'neil" in UNIX.legend()


HOSTILE = ["/", "\\", "/a", "'/", "'/a ", "\"/a'", "'/a", "C:", "C:\\", "/ ", "~", "~a", "~/", "a/", "'", "https://", "http:", "<folder>", "%2F", "/a\n", "(/a", "/data/accounts/",
           "/private", "OpenCV(5", "python3", "'x", "-I/", "\\\\?\\", "/a,", "“/a "]


@pytest.mark.timing
@pytest.mark.parametrize("piece", HOSTILE)
def test_the_time_stays_in_proportion_to_the_text(piece):
    """A player's words can be quoted in a line, so no text may take long (spec section 6)."""
    def seconds(letters):
        text = (piece * (letters // len(piece) + 1))[:letters]
        start = time.perf_counter()
        for hide in (UNIX, WINDOWS):
            hide(text), hide("x" + text)
        return time.perf_counter() - start

    short = min(seconds(100_000) for _ in range(3))
    long = min(seconds(200_000) for _ in range(3))
    assert long < 2 and long < max(3.5 * short, 0.05)


# A host that hides, and one that does not.

TIME = r"\d{4}-\d\d-\d\d \d\d:\d\d:\d\d\.\d{3} [+-]\d{4}"
TELLS = """
import sys
from leafpeek.plugin import Plugin, Row
plugin, problems = Plugin(), []
plugin.on("problem")(lambda event: problems.append(event.data["text"]))
plugin.data(lambda: {"problems": problems})
print("mine: " + __file__ + " and '/opt/other/x'", file=sys.stderr, flush=True)
plugin.draw(lambda state: [Row("here")])
plugin.run()
"""


def make_plugin(folder, name, program="", title=None, command="[python, main.py]", more=""):
    place = folder / name
    place.mkdir(parents=True)
    (place / "plugin.yaml").write_text(f"title: {json.dumps(title or name)}\ncommand: {command}\n{more}", encoding="utf-8")
    (place / "main.py").write_text(program, encoding="utf-8")
    return place


def core_log(host):
    return (host.logs / "core.log").read_text(encoding="utf-8")


def test_the_first_line_of_a_hiding_host_s_log_says_nothing_of_the_computer_and_standard_error_has_all(tmp_path, capfd):
    """C15 in part."""
    host = Host(PushInput(), tmp_path / "player", [tmp_path / "more"], hide_computer=True)
    host.start()
    host.stop()
    found = core_log(host).splitlines()
    assert re.fullmatch(rf"{TIME} INFO host\.host: LeafPeek {re.escape(leafpeek.__version__)} started", found[0])
    assert not any("settings in" in line for line in found) and str(tmp_path) not in core_log(host)
    told = capfd.readouterr().err
    assert logs.started_line() in told and platform.python_version() in told
    assert f"settings in {tmp_path / 'player' / 'settings'}, data in {tmp_path / 'player'}" in told
    assert f"<folder> is {tmp_path / 'player'}" in told and f"<plugins> is {tmp_path / 'more'}" in told


def test_a_host_that_does_not_hide_writes_the_two_lines_it_writes_today(tmp_path, capfd):
    """C19: `leafpeek run`, `browser-app` and `overlay`."""
    host = Host(PushInput(), tmp_path / "player")
    host.start()
    logging.getLogger("leafpeek").warning("in '/opt/other/x' and %s", tmp_path)
    host.stop()
    found = core_log(host).splitlines()
    assert found[0].endswith(logs.started_line()) and found[1].endswith(Host.where(tmp_path / "player" / "settings", tmp_path / "player"))
    assert any(line.endswith(f"in '/opt/other/x' and {logs._home_as_tilde(str(tmp_path))}") for line in found)
    assert "started, with" not in capfd.readouterr().err


def test_the_engine_s_errors_are_cleaned_for_the_player_and_whole_for_the_operator(tmp_path, capfd):
    """C17: in the log's traceback, the view's notice, and the event that a plugin such as the Debugger draws. A plugin's own lines keep their words."""
    make_plugin(tmp_path / "more", "tells", TELLS, more="events: [problem]\n")
    frames = PushInput()
    host = Host(frames, tmp_path / "player", [tmp_path / "more"], hide_computer=True)
    raised = [lambda: cv2.cvtColor(np.empty((0, 0, 3), np.uint8), cv2.COLOR_BGR2GRAY), lambda: open("/srv/a b/c.bin")]

    def process(seen):
        raised[0]()

    host.engine.process = process
    host.start()
    try:
        def problems():
            return next(p["data"] for p in host.view()["plugins"] if p["name"] == "tells") or {"problems": []}

        frames.submit(np.zeros((20, 20, 3), np.uint8))
        waiting.until(lambda: len(problems()["problems"]) == 1 and "color" in host.view()["notice"], 20, "the plugin did not get the first problem; a view has no event")
        first = host.view()["notice"]
        raised.pop(0)
        frames.submit(np.zeros((20, 20, 3), np.uint8))
        waiting.until(lambda: len(problems()["problems"]) == 2 and "c.bin" in host.view()["notice"], 20, "the plugin did not get the second problem; a view has no event")
        second, told = host.view()["notice"], problems()["problems"]
    finally:
        host.stop()
    assert "OpenCV …/color" in first and cv2.__version__ not in first and "'…/c.bin'" in second
    assert told == [first, second]
    log = core_log(host)
    assert 'File "leafpeek/engine/loop.py"' in log and "'…/c.bin'" in log and "/srv/a b" not in log and "OpenCV(" not in log and str(tmp_path) not in log
    everything = capfd.readouterr().err
    assert "/srv/a b/c.bin" in everything and f"OpenCV({cv2.__version__}" in everything and str(Path(leafpeek.__file__).parent / "engine" / "loop.py") in everything
    own = (host.logs / "plugins" / "tells.log").read_text(encoding="utf-8")
    assert re.search(r"\| mine: <plugins>[\\/]tells[\\/]main\.py and '/opt/other/x'", own)


def test_a_cleaned_traceback_is_never_what_standard_error_prints(tmp_path):
    """Python keeps a traceback's text in the record, for the next handler: whichever comes first, each writes its own."""
    try:
        open("/srv/a b/c.bin")
    except OSError as error:
        record = logging.LogRecord("leafpeek", logging.ERROR, __file__, 1, "failed", None, (type(error), error, error.__traceback__))
    cleaned, whole = logs.Lines(hide=Hide([])), logging.Formatter()
    assert "/srv/a b" not in cleaned.format(record) and "/srv/a b/c.bin" in whole.format(record) and "/srv/a b" not in cleaned.format(record)


def test_a_path_across_the_end_of_a_long_line_is_shortened_before_the_cut():
    """C18: no half of a path is left."""
    text = "x" * (logs.LONGEST - 12) + " '/opt/operator name/bin/prog'"
    line = logs.Lines(hide=Hide([])).format(logging.LogRecord("leafpeek", logging.INFO, __file__, 1, text, None, None))
    assert "/opt" not in line and "operator" not in line


def test_a_settings_file_s_error_is_cleaned_in_the_view(tmp_path):
    settings = tmp_path / "player" / "settings"
    settings.mkdir(parents=True)
    with unwritable(settings):
        host = Host(PushInput(), tmp_path / "player", hide_computer=True)
        host.start()
        try:
            notice = host.view()["notice"]
        finally:
            host.stop()
    assert "could not be saved" in notice and str(tmp_path) not in notice and str(tmp_path.resolve()) not in notice
    assert "<folder>" in notice
