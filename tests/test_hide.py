"""What a player's logs and pages may say about the computer that LeafPeek runs on: nothing (server part 1, spec section 6)."""

from __future__ import annotations

import json
import time

import pytest

from leafpeek.host.hide import Hide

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
