"""What a player's logs and pages may say about the computer that LeafPeek runs on: nothing (server part 1, spec section 6)."""

from __future__ import annotations

import ctypes
import json
import logging
import platform
import re
import time
from pathlib import Path
from urllib.parse import quote, urlencode

import cv2
import numpy as np
import pytest

import leafpeek
import waiting
from leafpeek.engine.inputs import PushInput
from leafpeek.engine.state import Event
from leafpeek.host import logs
from leafpeek.host.hide import Hide
from leafpeek.host.host import Host
from system_help import unwritable
from written_paths import names, undoubled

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
    (UNIX, "/opt/v/lib/python314.zip /opt/v/bin/python3.14: no", "<python>/lib/python <python>/bin/python: no"),
    (UNIX, "in /data/accounts/17.", "in <folder>."),
    (UNIX, "'/srv/my plugins/p/main.py'", "'<plugins>/p/main.py'"),
    (UNIX, "\"/srv/o'neil/p/main.py\"", '"<plugins 2>/p/main.py"'),
    (UNIX, "file:///srv/my%20plugins/p/main.py", "file:<plugins>/p/main.py"),
    (UNIX, "f=%2Fsrv%2Fmy%20plugins%2Fp", "f=<plugins>%2Fp"),
    (UNIX, "//data//accounts//17//x", "<folder>//x"),
    (UNIX, "/DATA/Accounts/17/x", "<folder>/x"),
    (UNIX, "path=/data/accounts/17/x [/data/accounts/17/y]", "path=<folder>/x [<folder>/y]"),
    (UNIX, "/private/data/accounts/17/x /System/Volumes/Data/data/accounts/17", "<folder>/x <folder>"),
    (UNIX, "tried: '/System/Volumes/Preboot/Cryptexes/OS/data/accounts/17/x.so' (no such file)", "tried: '<folder>/x.so' (no such file)"),
    (UNIX, "'/System/Volumes/Preboot/Cryptexes/OS/private/data/accounts/17/x.so'", "'<folder>/x.so'"),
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
    (UNIX, r"""'/opt/\'"operator/bin/prog'; no""", "'…/prog'; no"),
    (WINDOWS, r"'D:\\operator\\x\\' and 'y'", "'…/x' and 'y'"),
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


# What can stand right before a path though it ends in a letter or a point: a line break, tab or colour code, as itself or written out by a program that
# quotes a text, and a way up (`..`).
COLOURS = ["\x1b[35m", "\x1b[0m", "\x1b[m", "\x1b[1;38;2;255;255;255;48;2;100;100;100m", "\x1b[2K", "\x1b(B"]
SIGNS = ["\n", "\t", "\r", "\r\n", "\n\n", "\0", "\x07", "\x0b", "\x85", "\xa0", "\u2028", "\u3000", "\ufeff", "\n\t", *COLOURS]
QUOTED = {"as it is": str, "quoted": repr, "quoted twice": lambda text: repr(repr(text)), "ascii": ascii, "JSON": json.dumps, "JSON twice": lambda text: json.dumps(json.dumps(text)),
          "bytes": lambda text: repr(text.encode()), "octal": lambda text: text.replace("\x1b", "\\033"), "shell": lambda text: text.replace("\x1b", "\\e"),
          "in an address": lambda text: quote(text, safe="/"), "quoted in an address": lambda text: quote(repr(text), safe="")}


@pytest.mark.parametrize("sign", SIGNS, ids=ascii)
@pytest.mark.parametrize("way", QUOTED)
def test_a_known_folder_is_found_after_an_escaped_line_break_or_a_colour_code(way, sign):
    """Review round 1, point 2: `x\\n/data/17/a`, where the letter `n` stands before the path."""
    for hide, folder in ((UNIX, "/data/accounts/17"), (UNIX, "/srv/my plugins"), (AT_HOME, "/Users/op"), (AT_HOME, "~/lp-secret/17"), (WINDOWS, "C:\\Users\\Jane Doe\\LP")):
        text = QUOTED[way](f"x{sign}{folder}/a")
        for found in (hide(text, theirs=True), hide(text)):
            assert not re.search("accounts|plugins/|my.{1,3}plugins|Users|secret|Jane", found), (text, found)


@pytest.mark.parametrize("sign", SIGNS, ids=ascii)
@pytest.mark.parametrize("way", ["as it is", "quoted", "quoted twice", "ascii", "JSON", "JSON twice"])
def test_another_path_is_shortened_there_and_ordinary_words_stay(way, sign):
    found = UNIX(QUOTED[way](f"x{sign}/opt/secret/place/file"))
    assert "secret" not in found and "place" not in found and ("…/file" in found or way == "JSON twice")  # there the end is not seen, and more is hidden
    for word in ("HP/MP", "3 / 4", "https://a.b/c/d", "settings/core.yaml", "a/b/c/d"):
        for before in ("", "x", "see "):
            text = QUOTED[way](f"{before}{sign}{word}")
            assert UNIX(text) == text == UNIX(text, theirs=True)


QUOTES = {"repr": repr, "ascii": ascii, "JSON": json.dumps, "JSON with its letters": lambda text: json.dumps(text, ensure_ascii=False)}
OFTEN = Hide([("D:\\Srv Data\\zelda k\\17", "<folder>"), ("D:\\Émilie\\Zoë\\new", "<plugins>"), ("\\\\nashost\\zeldashare\\lp", "<plugins 2>"), ("D:\\o'neil\\x64", "<plugins 3>"),
              ("C:\\Users\\zelda", "~"), ("C:\\Users\\zelda\\deep\\lp", "<plugins 4>")])


@pytest.mark.parametrize("times", range(8))
@pytest.mark.parametrize("quoted", QUOTES)
def test_a_known_windows_folder_is_found_however_often_it_was_quoted(quoted, times):
    """Each quoting doubles its backslashes: an error's text has a path quoted once, a plugin that writes it as JSON makes it twice, and a line that
    quotes that three times. A letter in code or a quote inside a name is known up to four times."""
    for folder, name in OFTEN._given + [("~\\deep\\lp", "<plugins 4>")]:
        if times > 4 and re.search("[^ -~]|'", folder):
            continue
        for around in ("{}", "denied: {} x", "File {}, line 3"):
            text = around.format(folder + r"\web\a.txt")
            for _ in range(times):
                text = QUOTES[quoted](text)
            for found in (OFTEN(text, theirs=True, longest=100_000), OFTEN(text, longest=100_000)):
                assert not re.search("zelda|srv data|nashost|milie|Zo|neil|deep", found, re.IGNORECASE), (text, found)
            assert name in OFTEN(text, theirs=True, longest=100_000)


@pytest.mark.parametrize("text", ["D:\\Srv Data\\zelda k\\170", "D:\\Srv Data\\zelda\\17", "D:\\Srv\\Data\\zelda k\\17", "D:\\Srv Data\\zelda k17", "x\\\\\\\\Srv Data\\zelda k\\17", "D:\\\\\\\\"])
def test_many_backslashes_make_no_folder_of_another(text):
    for _ in range(4):
        assert OFTEN(text, theirs=True) == text
        text = json.dumps(text)


@pytest.mark.parametrize("text, wanted", [("../../Users/op/x", "../..~/x"), ("a/../Users/op/lp-secret/17/x", "a/..<folder>/x"),
                                          ("x/Users/op/y", "x/Users/op/y"), ("/srv/copy/Users/op/y", "/srv/copy/Users/op/y"), ("./Users/op/y", "./Users/op/y")])
def test_a_known_folder_is_found_after_a_way_up_and_not_inside_a_longer_path(text, wanted):
    assert AT_HOME(text, theirs=True) == wanted


@pytest.mark.parametrize("text, wanted", [
    ("dlopen(/opt/v/lib/python3.14/site-packages/numpy/_core/_m.cpython-314-darwin.so, 0x2)", "dlopen(<python>/numpy/_core/_m.cpython, 0x2)"),
    ("/opt/v/lib/python3.14/site-packages/a/__pycache__/m.cpython-314.pyc", "<python>/a/__pycache__/m.cpython"),
    ("/opt/v/lib/python3.14/site-packages/a/m.cpython-314-x86_64-linux-gnu.so", "<python>/a/m.cpython"),
    ("/opt/v/lib/python3.14/site-packages/a/m.cp314-win_amd64.pyd", "<python>/a/m.cp"),
    ("/opt/v/lib/python3.14/config-3.14-darwin/x", "<python>/lib/python/config/x"),
    ("/srv/my plugins/p/__pycache__/main.cpython-314.pyc", "<plugins>/p/__pycache__/main.cpython"),
    ("/data/accounts/17/python3.14/x", "<folder>/python/x"),
])
def test_python_s_version_and_the_system_go_from_the_names_of_files_in_known_folders(text, wanted):
    """Review round 1, point 3: in every line, a plugin's own too."""
    assert UNIX(text, theirs=True) == wanted == UNIX(text)
    assert UNIX("I use python3.14 and cpython-314", theirs=True) == "I use python3.14 and cpython-314"


def test_a_web_address_whose_computer_is_called_like_a_folder_stays():
    hide = Hide([("/data", "<folder>")])
    assert hide("https://data/x and /data/x") == "https://data/x and <folder>/x"


def test_a_folder_s_name_is_found_however_its_letters_are_written():
    hide = Hide([("/srv/José plugins", "<plugins>")])
    for written in ("/srv/José plugins", "/srv/Jose\u0301 plugins", ascii("/srv/José plugins")[1:-1], json.dumps("/srv/José plugins")[1:-1], "/srv/Jos%C3%A9%20plugins"):
        assert hide(f"at {written}/a.py", theirs=True) == "at <plugins>/a.py", written


ODD = "/srv/it's \"José\" [1]/x{y}"  # both kinds of quote, so Python escapes one of them


@pytest.mark.parametrize("written", [repr(ODD), ascii(ODD), json.dumps(ODD), json.dumps(ODD, ensure_ascii=False), repr(ODD.encode()), repr(repr(ODD.encode())), json.dumps(repr(ODD)), Path(ODD).as_uri() if ODD == str(Path(ODD)) else ODD,
                                     quote(ODD, safe=""), urlencode({"f": ODD}), "…" + ODD])
def test_a_folder_with_quotes_in_its_name_is_found_in_every_form(written):
    found = Hide([(ODD, "<plugins>")])(f"at {written} now", theirs=True)
    assert "<plugins>" in found and "Jos" not in found


def test_a_folder_that_looks_like_a_disk_elsewhere_is_one():
    assert Hide([("/C:", "<folder>")])("/C:/x", theirs=True) == "<folder>/x"


def test_a_windows_folder_is_found_in_an_address():
    assert WINDOWS("f=" + quote("\\\\srv\\share\\pl\\x", safe=""), theirs=True) == "f=<plugins>%5Cx"
    assert WINDOWS("f=" + quote("C:\\Users\\Jane Doe\\LP\\x", safe=""), theirs=True) == "f=<folder>%5Cx"


@pytest.mark.parametrize("beside", ["/Users/op{y}/secret/x", "/Users/op+1/secret/x", "/Users/op(1)/secret/x", "/Users/op@home/secret/x"])
def test_a_folder_beside_a_known_one_is_not_taken_for_it(beside):
    assert AT_HOME(f"'{beside}'") == "'…/x'"


def test_a_code_after_a_known_folder_ends_it_and_the_rest_is_shortened_in_leafpeek_s_own_lines():
    """`op%20b` can be the folder `op b`, or `op` and a word. The known folder is hidden either way, and what follows still tells no more than its last part."""
    assert AT_HOME("'/Users/op%20b/secret/x'") == "'~…/x'"
    for code in ("%20", "%2520", "%252520"):
        assert UNIX(f"/data/accounts/17{code}b/secret/x, no") == "<folder>…/x, no"


def test_a_home_folder_seen_only_in_the_others_is_hidden_too():
    """The launcher gives a player's process a `HOME` of its own; Python and LeafPeek may still be in the operator's."""
    hide = Hide([("/data/17", "<folder>"), ("/Users/op/tools/python", "<python>"), ("/data/17/home", "~")])
    assert hide("/Users/op/other/x /Users/op/tools/python/y", theirs=True) == "~/other/x <python>/y"
    hide = Hide([("D:\\17", "<folder>"), ("C:\\Users\\op\\tools\\python", "<python>")])
    assert hide(r"C:\Users\op\x", theirs=True) == r"~\x"


def test_a_quote_is_found_however_far_before_the_path_it_stands():
    assert UNIX(f"'--{'long' * 30}=/opt/operator name/x'") == f"'--{'long' * 30}=…/x'"


def test_a_line_that_was_cut_ends_without_half_a_folder():
    """Of a plugin's very long line only the start is read. Known folders become shorter there, so its end can come into the log."""
    text = "/data/accounts/17/x " * 500
    text = text[:8000 - 8000 % 20 + 12]
    record = logs.line(text, theirs=True, cut=True)
    assert "/data" not in logs.Lines(plain=True, hide=UNIX).format(record)


# A known folder in a code (a web address, JSON): looked for in a decoded copy of the text.

@pytest.mark.parametrize("text, wanted", [
    ("https://a.b/c?folder=%2Fdata%2Faccounts%2F17&v=1", "https://a.b/c?folder=<folder>&v=1"),
    ("https://a.b/c?folder=/data/accounts/17&v=1", "https://a.b/c?folder=<folder>&v=1"),
    ("https://a.b/c?q=%22%2Fdata%2Faccounts%2F17%2Fx%22", "https://a.b/c?q=%22<folder>%2Fx%22"),
    ("u=file%3A%2F%2F%2Fdata%2Faccounts%2F17", "u=file%3A<folder>"),
    ("e=in+%2Fdata%2Faccounts%2F17+now#top", "e=in+<folder>+now#top"),
    ("e=%2Fdata%2Faccounts%2F17#top", "e=<folder>#top"),
    ("e=in%20%2Fdata%2Faccounts%2F17%20now", "e=in%20<folder>%20now"),
    ("u=%252Fdata%252Faccounts%252F17%252Fx", "u=<folder>%252Fx"),
    ("u=%2522%25252Fdata%25252Faccounts%25252F17", "u=%2522<folder>"),
    ("u=%ZZ%FF%2Fdata%2Faccounts%2F17%2F%ZZ%", "u=%ZZ%FF<folder>%2F%ZZ%"),
    ("u=%22%2Fsrv%2Fmy%20plugins%2Fp%22 %22%2Fsrv%2Fmy+plugins", "u=%22<plugins>%2Fp%22 %22<plugins>"),
    (r"\u300c/data/accounts/17/x\u300d", r"\u300c<folder>/x\u300d"),
    (r"\ufffd/data/accounts/17", r"\ufffd<folder>"),
    (r"\\u300c/data/accounts/17", r"\\u300c<folder>"),
    (r"\u002fdata\u002faccounts\u002f17", "<folder>"),
    (r"q=%5Cu300c%2Fdata%2Faccounts%2F17", "q=%5Cu300c<folder>"),
    ("/data/accounts/17/a %22%2Fdata%2Faccounts%2F17%2Fb /srv/my plugins/c", "<folder>/a %22<folder>%2Fb <plugins>/c"),
    # Plain slashes, and a code right after the folder: Python's `quote` leaves the slashes as they are.
    ("https://a.b/?q=%22/data/accounts/17%22", "https://a.b/?q=%22<folder>%22"),
    ("/data/accounts/17%20now", "<folder>%20now"),
    ("in%20/data/accounts/17.%20Now", "in%20<folder>.%20Now"),
    ("/data/accounts/17%2520now", "<folder>%2520now"),
    ("q=%22/data/accounts/17%22&v=1", "q=%22<folder>%22&v=1"),
    ("q=%22/data/accounts/17&v%5B%5D=1", "q=%22<folder>&v%5B%5D=1"),
    (r"\u300c/data/accounts/17%20b", r"\u300c<folder>%20b"),
])
def test_a_known_folder_is_found_in_a_code(text, wanted):
    assert UNIX(text, theirs=True) == wanted == UNIX(text)


def test_a_known_folder_is_found_after_a_sign_written_as_bytes():
    text = repr("「/data/accounts/17/x".encode())
    assert UNIX(text, theirs=True) == r"b'\xe3\x80\x8c<folder>/x'"
    assert "accounts" not in UNIX(text)  # step 2 takes the bytes for a Windows path


@pytest.mark.parametrize("name", ["/srv/日本語 🎮 \"x\"/José", "/srv/it's [1]/x{y}"])
@pytest.mark.parametrize("written", [lambda text: quote(f'"{text}/a"', safe=""), lambda text: quote(json.dumps({"p": text}), safe=""), lambda text: urlencode({"q": f"“{text}”", "v": 1}),
                                     lambda text: quote(quote(f'"{text}/a"', safe=""), safe=""), lambda text: json.dumps(f"「{text}/a」"), lambda text: json.dumps(quote(f'"{text}/a"'))])
def test_a_folder_with_odd_letters_is_found_in_a_code(name, written):
    found = Hide([(name, "<plugins>")])(f"at {written(name)} now", theirs=True)
    assert "<plugins>" in found and not re.search("srv|Jos|E6|u65e5|日|it.{1,9}s", found), found


@pytest.mark.parametrize("written", [lambda text: quote(f'"{text}"', safe=""), lambda text: quote(json.dumps(text), safe=""), lambda text: json.dumps(f"「{text}"), lambda text: "「".encode("unicode_escape").decode() + text])
def test_a_windows_folder_is_found_in_a_code(written):
    for folder, name in (("C:\\Users\\Jane Doe\\LP", "<folder>"), ("\\\\srv\\share\\pl", "<plugins>")):
        found = WINDOWS(f"at {written(folder)} now", theirs=True)
        assert name in found and not re.search("Jane|srv", found), found


@pytest.mark.parametrize("text", ["100% of 5%/6% and %2F%2f", "https://a.b/%22c%2Fd?e=%7B%22f%22%3A1%7D&g=1", "%2Fdata%2Faccounts%2F170%2Fx", "%22%2Fdata%2Faccounts%2F17.old", "%22%2Fdata%2Faccounts%2F17%26co",
                                  "%22%2Fdata%2Faccounts", "x%2Fdata%2Faccounts%2F17", "/data/accounts/17%30", "%22/data/accounts/17%2Eold%22", "%22/data/accounts/17%26co", "%22/data/accounts/17+1%22",
                                  r"\u65e5/data/accounts/17", r"/srv/caf\xe9/data/accounts/17", r"\n/data/accounts/17+1/x",
                                  r"\u300cab\ufffd \x41 \ud83c", "%", "%2", "%25", "%2525252525", "\\", "\\u12"])
def test_a_text_in_a_code_without_a_known_folder_stays(text):
    assert UNIX(text, theirs=True) == text


@pytest.mark.parametrize("part", ["apps", "bob", "etc", "files", "new", "raw", "tools", "v2", "0ld", "0"])
@pytest.mark.parametrize("written", [json.dumps, ascii, lambda text: json.dumps(json.dumps(text)), lambda text: quote(json.dumps(text), safe="")], ids=["JSON", "ascii", "JSON twice", "JSON in an address"])
def test_a_windows_folder_whose_parts_begin_like_a_code_is_found_after_a_sign_in_code(written, part):
    """`\\\\apps` in JSON is a slash and `apps`, and not the code `\\a`."""
    for folder in (f"D:\\{part}\\{part}", f"\\\\srv\\{part}"):
        text = written(f"「{folder}\\x")
        found = Hide([(folder, "<folder>")])(text, theirs=True)
        assert "<folder>" in found and part not in found.replace("<folder>", "").replace("u300c", ""), (text, found)


@pytest.mark.parametrize("sign", "&+#;=")
def test_a_folder_with_a_sign_that_divides_an_address_is_found_in_one(sign):
    hide = Hide([(f"/srv/a{sign}b", "<folder>")])
    assert hide(f"%22/srv/a{sign}b/z%22", theirs=True) == "%22<folder>/z%22"
    assert hide(f"u=%2Fsrv%2Fa{sign}b%2Fz", theirs=True) == "u=<folder>%2Fz"


def test_no_half_of_a_folder_is_left_where_two_ways_of_reading_overlap():
    """The text itself shows the home folder; only the copy shows that the path goes on into the player's."""
    assert AT_HOME(r"/Users/op\u002flp-secret\u002f17/x", theirs=True) == "<folder>/x"
    assert AT_HOME("/Users/op%252Flp-secret%252F17/x", theirs=True) == "<folder>/x"


# No text of any length is cleaned whole (review round 1, point 1). Below, folders stand at every place where a text can be cut.

LONG_NAMES = Hide([("/srv/ops/日本語 🎮 \"x\"/17", "<folder>"), ("/srv/ops/plugs", "<plugins>")])


@pytest.mark.parametrize("kind", ["theirs", "theirs, cut", "a message", "a traceback", "a text of the view"])
@pytest.mark.parametrize("written", [str, ascii, lambda text: repr(repr(text.encode())), lambda text: quote(text, safe=""), lambda text: quote(quote(quote(text, safe=""), safe=""), safe=""),
                                     lambda text: quote(json.dumps(text)[1:-1], safe=""), lambda text: quote(quote(repr(repr(text.encode())), safe=""), safe="")],
                         ids=["plain", "ascii", "bytes twice", "address", "address, three times", "JSON in an address", "bytes twice in an address, twice"])
def test_a_long_text_is_cut_with_no_half_of_a_known_folder_left(kind, written):
    folder = written("/srv/ops/日本語 🎮 \"x\"/17/x")
    for sign in (" ", "\\n"):
        piece = folder + sign
        for before in range(0, len(piece), 1 if len(piece) < 60 else 7):
            text = sign + "y" * before + sign + piece * (120_000 // len(piece))
            if kind == "theirs, cut":
                found = logs.Lines(plain=True, hide=LONG_NAMES).format(logs.line(text[:8000], theirs=True, cut=True))
            elif kind == "theirs":
                found = logs.Lines(plain=True, hide=LONG_NAMES).format(logs.line(text, theirs=True))
            elif kind == "a message":
                found = logs.Lines(hide=LONG_NAMES).format(logging.LogRecord("leafpeek", logging.INFO, "x.py", 1, text, None, None))
            elif kind == "a traceback":
                record = logging.LogRecord("leafpeek", logging.INFO, "x.py", 1, "", None, None)
                record.exc_text = text
                found = logs.Lines(hide=LONG_NAMES).format(record)
            else:
                found = LONG_NAMES(text)
            assert not re.search("srv|ops|%E6|%25E6|25E6|日|xe6|u65e5", found), (before, found[-300:])
            assert "<folder>" in found and found.endswith(" … (cut)") and len(found) < 45_000


@pytest.mark.parametrize("before", ["/System/Volumes/Data", "/System/Volumes/Preboot/Cryptexes/OS", "/System/Volumes/Preboot/Cryptexes/OS/private"])
@pytest.mark.parametrize("written", [str, lambda text: quote(quote(text, safe=""), safe="").replace("%252F", "%2F%2F")], ids=["plain", "address"])
def test_a_folder_at_the_cut_is_left_out_with_what_a_mac_puts_before_it(before, written):
    """Review round 2, point 2: the letters allowed for a folder have room for this too."""
    piece = written(f"{before}/data/17")
    hide = Hide([("/data/17", "<folder>")])
    for left in range(len(piece) + 1):  # so many letters of the piece stand before the cut
        text = "y" * (1999 - left) + " " + piece + " " + "z" * 5000
        assert re.fullmatch(r"y+ (<folder>)? … \(cut\)", hide(text, theirs=True)), left


def test_the_error_of_a_library_that_cannot_be_loaded_names_no_known_folder(tmp_path):
    """Review round 2, point 2: a Mac's own words, which name each place it looked in."""
    folder = tmp_path / "operator plugs"
    folder.mkdir()
    (folder / "x.so").write_text("not a library", encoding="utf-8")
    with pytest.raises(OSError) as raised:
        ctypes.CDLL(str(folder / "x.so"))
    for text in (str(raised.value), repr(raised.value)):
        found = Hide([(folder, "<plugins>")])(text, theirs=True)
        assert "operator" not in found and "/System" not in found and ("<plugins>" in found or "operator" not in text)


def test_only_the_start_of_a_long_text_is_cleaned(monkeypatch):
    """Counted, not timed: how much of a text each way of cleaning reads."""
    read = []
    once = Hide._shortened
    monkeypatch.setattr(Hide, "_shortened", lambda self, text: read.append(len(text)) or once(self, text))
    huge = "/a" * 1_000_000
    record = logging.LogRecord("leafpeek", logging.ERROR, __file__, 1, "%s", (huge,), (ValueError, ValueError(huge), None))
    logs.Lines(hide=UNIX).format(record)
    UNIX(huge)
    assert len(read) == 3 and max(read) <= 40_000
    assert huge in logging.Formatter().format(record)  # standard error has all of it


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


HOSTILE = ["/", "\\", "/a", "'/", "'/a ", "\"/a'", "'/a", "C:", "C:\\", "/ ", "~", "~a", "~/", "<python>/", "<python>/python3", "/opt/v/", "a/", "'", "https://", "http:", "<folder>", "%2F", "/a\n", "(/a", "/data/accounts/",
           "/private", "OpenCV(5", "python3", "'x", "-I/", "\\\\?\\", "/a,", "“/a ",
           "\\n", "\\n/", "'\\n", "'\\nab c", "\\\\n", "\\x1b[", "\x1b[1;", "..", "../", "%0A", "\\xe2", "config-3.", "\\n/data/accounts/17/x ",
           "%", "%25", "%2525", "%22", "%2", "%FF", "%E3%80", "%E3%80%8C/", "%22%2Fdata%2Faccounts%2F17%2Fx", "%252F", "%5Cu300c%2F", "%5C", "\\u300c", "\\u300c/", "\\u30", "\\xe3\\x80", "\\x", "&", "&a", "/data/accounts/17&a",
           "%22%2Fdata%2Faccounts%2F", "\\u002f", "\\\\u002fdata", "+%2F",
           "/data/accounts/17%20", "%22/data/accounts/17&", "<folder>%20", "~%20", "~%20b", "\\u300cD:\\\\", "%22&\\u300c/data/accounts/17%20"]


def grows_in_proportion(seconds, short, long, most, limit=1):
    """Fails when the long text takes over `most` times as long as the short one, or `limit` seconds. The short one is timed right before and right after
    the long one, since a computer can change its speed from one moment to the next. Again only when the computer was busy, or the text is really slow."""
    said = []
    for _ in range(3):
        before, taken, after = seconds(short), seconds(long), seconds(short)
        if taken < limit and taken < max(most * min(before, after), 0.05):
            return
        said.append(f"{taken:.3f} s for {long} letters, between {before:.3f} and {after:.3f} s for {short}")
    raise AssertionError("; ".join(said))


def test_a_computer_that_changes_its_speed_does_not_fail_a_text_whose_time_is_in_proportion():
    slower = iter([1, 2, 2, 2, 2, 2, 2, 2, 2])  # half as fast from the first long text on, as once seen on Windows
    grows_in_proportion(lambda letters: letters / 1e6 * next(slower), 20_000, 40_000, 3.5)


@pytest.mark.parametrize("speeds", [[1] * 9, [1, 1, 2] * 3, [2, 1, 1] * 3])
def test_a_time_that_grows_with_the_square_is_found_whatever_the_speed(speeds):
    slower = iter(speeds)
    with pytest.raises(AssertionError, match="s for 40000 letters"):
        grows_in_proportion(lambda letters: (letters / 1e5) ** 2 * next(slower), 20_000, 40_000, 3.5)


@pytest.mark.timing
@pytest.mark.parametrize("piece", HOSTILE)
def test_the_time_stays_in_proportion_to_the_text(piece):
    """A player's words can be quoted in a line, so no text may take long (spec section 6). The longer text is as long as any that is ever read."""
    def seconds(letters):
        text = (piece * (letters // len(piece) + 1))[:letters]
        start = time.perf_counter()
        for hide in (UNIX, WINDOWS):
            hide(text, longest=letters), hide("x" + text, longest=letters + 1)  # all of it, though LeafPeek reads only the start
        return time.perf_counter() - start

    grows_in_proportion(seconds, 20_000, logs.TRACE, 3.5)


RUNS = {"one run": lambda start, sign, letters: start + sign * letters, "many short runs": lambda start, sign, letters: (start + sign * 30) * (letters // (len(start) + 30))}


@pytest.mark.timing
@pytest.mark.parametrize("sign", ["\\", "/", "%5C"])
@pytest.mark.parametrize("start", ["C:", "C:\\Users", "\\\\srv", "/data"])
@pytest.mark.parametrize("runs", RUNS)
def test_long_runs_of_slashes_take_no_longer_in_proportion(runs, start, sign):
    """Between two parts of a folder any number may stand."""
    def seconds(letters):
        text = RUNS[runs](start, sign, letters)[:letters]
        begun = time.perf_counter()
        for hide in (UNIX, WINDOWS):
            hide(text, longest=letters)
        return time.perf_counter() - begun

    grows_in_proportion(seconds, 25_000, 100_000, 7, limit=3)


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
    assert not any("settings in" in line for line in found) and not names(core_log(host), tmp_path)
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
    raised = [lambda: cv2.cvtColor(np.empty((0, 0, 3), np.uint8), cv2.COLOR_BGR2GRAY), lambda: open("/srv/a b/c.bin", "rb")]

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
    assert 'File "leafpeek/engine/loop.py"' in undoubled(log).replace("\\", "/") and "'…/c.bin'" in log and "/srv/a b" not in log and "OpenCV(" not in log and not names(log, tmp_path)
    everything = capfd.readouterr().err
    assert "/srv/a b/c.bin" in everything and f"OpenCV({cv2.__version__}" in everything and str(Path(leafpeek.__file__).parent / "engine" / "loop.py") in everything
    own = (host.logs / "plugins" / "tells.log").read_text(encoding="utf-8")
    assert re.search(r"\| mine: <plugins>[\\/]tells[\\/]main\.py and '/opt/other/x'", own)


TELLS_BOTH = """
from leafpeek.plugin import Plugin
plugin, told = Plugin(), []
plugin.on("problem")(lambda event: told.append(["problem", event.data["text"]]))
plugin.on("problem_ended")(lambda event: told.append(["problem_ended", event.data["text"]]))
plugin.data(lambda: {"told": told})
plugin.run()
"""


def test_the_end_of_a_problem_has_the_same_cleaned_text_as_the_problem(tmp_path):
    """A plugin knows by the text which problem has ended, and neither may name this computer's folders."""
    make_plugin(tmp_path / "more", "tells", TELLS_BOTH, more="events: [problem, problem_ended]\n")
    host = Host(PushInput(), tmp_path / "player", [tmp_path / "more"], hide_computer=True)
    host.start()
    try:
        def told():
            return (next(p["data"] for p in host.view()["plugins"] if p["name"] == "tells") or {"told": []})["told"]

        text = f"cannot open '{tmp_path / 'player' / 'c.bin'}'"
        host.engine._subscriptions.publish([Event(kind, 0, 1.0, n, {"text": text}) for n, kind in enumerate(("problem", "problem_ended"), 1)])
        waiting.until(lambda: len(told()) == 2, 20, "the plugin did not get both events; a view has no event")
        found = told()
    finally:
        host.stop()
    assert [kind for kind, _ in found] == ["problem", "problem_ended"] and found[0][1] == found[1][1]
    assert "c.bin" in found[0][1] and str(tmp_path) not in found[0][1]


FAILS_TO_DRAW = """
from leafpeek.plugin import Plugin
plugin = Plugin()
plugin.draw(lambda state: open(__file__ + ".missing"))
plugin.run()
"""
DRAWS_PATHS = """
from leafpeek.plugin import Button, Chips, Choice, Plugin, Row, Table
plugin = Plugin()
plugin.draw(lambda state: [Row(__file__, Button("one", print, id=__file__)), Table([__file__], [[__file__]]),
                           Chips([Choice(__file__ + "2", "two")], chosen=__file__ + "2")])
plugin.run()
"""


@pytest.mark.parametrize("hides", [True, False])
def test_a_plugin_s_panel_names_no_known_folder_when_its_drawing_fails_or_shows_one(tmp_path, hides):
    """Ids stay as they are, since a click sends them back. On the player's own computer an error stays whole, for the plugin's author."""
    for name, program in (("fails", FAILS_TO_DRAW), ("draws", DRAWS_PATHS)):
        make_plugin(tmp_path / "more", name, program)
    frames = PushInput()
    host = Host(frames, tmp_path / "player", [tmp_path / "more"], hide_computer=hides)
    host.start()
    try:
        def panels():
            return {p["name"]: p["panel"] for p in host.view()["plugins"] if p["name"] in ("fails", "draws")}

        frames.submit(np.zeros((20, 20, 3), np.uint8))
        waiting.until(lambda: all(panels().values()), 20, "the plugins did not draw; a view has no event")
        found = panels()
    finally:
        host.stop()
    file = str(tmp_path / "more" / "draws" / "main.py")
    shown = file.replace(str(tmp_path / "more"), "<plugins>") if hides else file
    row, table, chips = found["draws"]
    assert row["pieces"][0]["text"] == shown == table["columns"][0] == table["rows"][0]["cells"][0]
    assert row["pieces"][1]["id"] == file and chips["chosen"] == file + "2" == chips["choices"][0]["id"]
    error = found["fails"][0]["pieces"][0]["text"]
    assert error.startswith("FileNotFoundError: ") and "main.py.missing" in error
    assert (not names(error, tmp_path) and "<plugins>" in error) if hides else repr(str(tmp_path / "more" / "fails" / "main.py.missing")) in error


def test_a_cleaned_traceback_is_never_what_standard_error_prints(tmp_path):
    """Python keeps a traceback's text in the record, for the next handler: whichever comes first, each writes its own."""
    try:
        open("/srv/a b/c.bin", "rb")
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
    assert "could not be saved" in notice and not names(notice, tmp_path) and not names(notice, tmp_path.resolve())
    assert "<folder>" in notice


# The search for leaks: a real host process, made to fail in many ways (C15, C16).

MARK = "operatorsecret"
# This test's own idea of an absolute path: one with `/`, one with a drive, and one of a network share, whose backslashes may be doubled. Doubled ones
# inside a path (`<folder>\\\\logs`, as an error quotes it) do not begin one.
A_PATH = re.compile(r"(?<![\w.~…<>])(?:/[^\s/'\"<>:]+){2,}|(?<!\w)[A-Za-z]:[\\/][^\s'\"<>:]*|(?<![\w.~…<>\\/)])\\{2,}\w[^\s'\"<>:]*")


def leaks(text):
    """What in a text tells about the computer."""
    from leafpeek.platform import system_details
    python = platform.python_version()
    told = [MARK, python, cv2.__version__, system_details(), platform.version()]
    short = ".".join(python.split(".")[:2])
    if re.search(rf"(?<!\d){re.escape(short)}(?!\d)", text):  # alone, since "3.14" is also in a time of day such as 00:02:43.140
        told.insert(0, short)
    release = platform.release()
    if not release.isdigit():
        told.append(release)
    elif re.search(rf"{platform.system()}[\W_]{{0,3}}{release}(?!\d)", text, re.IGNORECASE):  # Windows' is "11", which is also a time of day or a line's number
        told.insert(0, found := f"{platform.system()} {release}")
        text += found
    return [word for word in told if word.casefold() in text.casefold()] + A_PATH.findall(text)


@pytest.mark.parametrize("text, wanted", [
    (r"denied: 'C:\\Srv\\x\\a.txt'", [r"C:\\Srv\\x\\a.txt"]), (r"at D:\Srv\x, line 3", [r"D:\Srv\x,"]), ("at D:/Srv/x", ["D:/Srv/x"]), (r"'\\srv\share\x'", [r"\\srv\share\x"]),
    (r"x=\\\\srv\\share", [r"\\\\srv\\share"]), ("at /srv/x/y", ["/srv/x/y"]), (r"'<folder>\\logs\\core.log' and <plugins 2>\\\\page\\\\web", []),
    (r"settings\\plugins\\a.yaml", []), (r"…\\prog", []), ("2026-11-11 11:11:11.111 -0500 INFO: line 11, column 11", []),
    ("2026-12-23 00:02:43.140 -0500 INFO: started", []), ("lib/python3.14 is missing", ["3.14"]), ("Python 3.14.", ["3.14"])])
def test_the_search_knows_paths_that_were_quoted_and_no_time_of_day(monkeypatch, text, wanted):
    monkeypatch.setattr(platform, "release", lambda: "11")
    monkeypatch.setattr(platform, "system", lambda: "Windows")
    monkeypatch.setattr(platform, "python_version", lambda: "3.14.2")
    assert leaks(text) == wanted


@pytest.mark.parametrize("text", ["Windows-11 (X)", "on Windows 11.", "Windows-11-10.0.1", "windows11"])
def test_the_search_knows_windows_release(monkeypatch, text):
    monkeypatch.setattr(platform, "release", lambda: "11")
    monkeypatch.setattr(platform, "system", lambda: "Windows")
    assert "Windows 11" in leaks(text)


def player_s_logs(folder):
    return {str(path.relative_to(folder)): path.read_text(encoding="utf-8") for path in (folder / "logs").rglob("*") if path.is_file()}


def failing_plugins(tmp_path):
    """Two folders with plugins that fail, each in its own way, and the full path of the program that is missing."""
    one, two = tmp_path / f"plugs-{MARK}", tmp_path / f"my {MARK} plugs"
    missing = tmp_path / f"{MARK} tools" / "bin" / "prog"
    make_plugin(one, "tracker", title="Jo's Tracker", command=json.dumps([str(missing)]))
    make_plugin(one, "apostrophes", title="Jo's '/x y/", command=json.dumps([str(missing)]))
    make_plugin(one, "core", "")
    make_plugin(two, "crashes", "import json\njson.loads('{')\n")
    (two / "broken").mkdir()
    (two / "broken" / "plugin.yaml").write_text("title: [\n", encoding="utf-8")
    make_plugin(two, "page", "import sys\nfor line in sys.stdin: pass\n")
    (two / "page" / "web" / "index.html").mkdir(parents=True)  # a page that cannot be read
    return one, two, missing


def test_the_search_finds_what_a_host_that_does_not_hide_tells(tmp_path):
    host = Host(PushInput(), tmp_path / MARK / "17")
    host.start()
    host.stop()
    found = leaks("".join(player_s_logs(tmp_path / MARK / "17").values()))
    assert MARK in found and platform.python_version() in found and any(MARK in str(path) for path in found[1:])


def test_a_host_process_tells_its_player_nothing_of_the_computer_and_the_operator_everything(tmp_path):
    from test_host_process import end
    from leafpeek import platform as platforms
    from leafpeek.host.process import message, read_message
    import os, subprocess, sys, threading

    home = tmp_path / f"home-{MARK}"
    player = home / f"kept {MARK}" / "17"
    one, two, missing = failing_plugins(tmp_path)
    (player / "settings" / "plugins" / "crashes.yaml").mkdir(parents=True)  # a settings file that cannot be read
    (player / "items").mkdir()
    (player / "items" / "seen.json").write_text("{", encoding="utf-8")
    errors = tmp_path / "errors.txt"
    environment = {**os.environ, "LEAFPEEK_DATA": str(tmp_path / "data"), "HOME": str(home), "USERPROFILE": str(home)}
    with errors.open("wb") as told:
        program = platforms.processes().start([sys.executable, "-m", "leafpeek", "host-process", str(player), "--plugins", str(one), "--plugins", str(two)],
                                              stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=told, env=environment, stoppable=True)
    shown, page = {}, []

    def read():
        """Until every plugin that fails has said so, and the page was asked for and refused."""
        while (one := read_message(program.stdout)) is not None:
            content = json.loads(one[1])
            if one[0] == b"G":
                page.append(content)
            elif one[0] == b"V":
                shown.update({(plugin["name"], plugin["problem"]): None for plugin in content["plugins"] if plugin["problem"]} | {("notice", n["text"]): None for n in content["notices"]})
            if page and {"tracker", "apostrophes", "crashes", "notice"} <= {who for who, _ in shown}:
                return

    try:
        program.stdin.write(message(b"G", b'{"id": 1, "plugin": "page"}'))
        program.stdin.flush()
        reader = threading.Thread(target=read, daemon=True)
        reader.start()
        waiting.held(reader, 30, "the plugins failed and the page was refused")
        program.stdin.close()
        rest = threading.Thread(target=program.stdout.read, daemon=True)
        rest.start()
        assert program.wait(15) == 0
    finally:
        end(program)
    texts = {f"{who} in a view": text for who, text in shown} | {"the answer to G": page[0]["problem"]} | player_s_logs(player)
    assert {where: leaks(text) for where, text in texts.items() if leaks(text)} == {}
    everything = "\n".join(texts.values())
    core = texts[str(Path("logs") / "core.log")]
    # Windows' error for a program that is missing does not say which one, so there is no path to shorten
    unnamed = sys.platform == "win32"
    for wanted in ("Jo's Tracker could not start", "…", "[WinError 2]" if unnamed else "prog'", "<plugins 2>", "<folder>", f'File "leafpeek{os.sep}', "is damaged", "names the core's settings", "cannot be used"):
        assert wanted in everything, wanted
    assert re.fullmatch(rf"{TIME} INFO host\.host: LeafPeek {re.escape(leafpeek.__version__)} started", core.splitlines()[0])
    assert "index.html" in page[0]["problem"] and page[0]["id"] == 1
    assert "<plugins 2>" in texts[str(Path("logs") / "plugins" / "crashes.log")]  # a plugin's own traceback still names its file
    whole = errors.read_text(encoding="utf-8")
    for wanted in (*(() if unnamed else (repr(str(missing)),)), str(player), str(two), logs.started_line(), f"<folder> is {player}", "crashes.yaml"):
        assert wanted in whole, wanted


# Where LeafPeek asks about the computer (C20). A new place is a new way to tell a player: add it here with the reason why it cannot.

ASKS = {
    ("frames/recording.py", "system_details"): "the header of a recording, which a host process never makes",
    ("host/logs.py", "system_details"): "the first line, which a host that hides prints on standard error only",
    ("host/logs.py", "version_info"): "the same line",
    ("tools/label.py", "getuser"): "who labels pictures, in a command of its own",
}
NAMES = {"system_details", "version_info", "hexversion", "implementation", "gethostname", "getfqdn", "getuser", "getlogin", "uname", "node", "python_version", "mac_ver", "win32_ver"}


def asked_about_the_computer(source):
    import ast
    found = set()
    for node in ast.walk(ast.parse(source)):
        name = node.attr if isinstance(node, ast.Attribute) else node.name if isinstance(node, ast.alias) else None
        if name in NAMES or name == "version" and isinstance(node.value, ast.Name) and node.value.id in ("sys", "platform"):
            found.add(name)
        if name == "__version__" and isinstance(node.value, ast.Name) and node.value.id != "leafpeek":
            found.add(f"{node.value.id}.__version__")
    return found


def test_the_places_that_ask_about_the_computer_are_the_known_ones():
    package = Path(leafpeek.__file__).parent
    found = {(path.relative_to(package).as_posix(), name) for path in package.rglob("*.py") for name in asked_about_the_computer(path.read_text(encoding="utf-8"))
             if path.relative_to(package).parts[0] != "platform"}
    assert found == set(ASKS)


def test_the_check_of_those_places_sees_each_way_of_asking():
    for source in ("import sys\nsys.version", "import socket\nsocket.gethostname()", "from getpass import getuser", "import cv2\ncv2.__version__", "import sys\nsys.version_info[:2]"):
        assert asked_about_the_computer(source), source
    assert not asked_about_the_computer("import leafpeek\nleafpeek.__version__\nx.version")
