"""What a player may see of a text (leafpeek/host/hide.py), and the search patterns of that file one by one."""

from __future__ import annotations

import ast
import functools
import json
import random
import re
from collections.abc import Iterator
from pathlib import Path, PurePosixPath
from types import SimpleNamespace
from typing import Any
from urllib.parse import quote, quote_plus

from leafpeek.host import hide

Case = tuple[str, str, dict[str, Any]]
Folders = list[list[str]]  # each folder, its name, and where its links lead when that is elsewhere

UNIX: Folders = [["/data/accounts/17", "<folder>"], ["/data/accounts/17/home", "~"], ["/srv/my plugins", "<plugins>"], ["/srv/o'neil", "<plugins 2>"],
                 ["/opt/v/lib/python3.14/site-packages/leafpeek", "leafpeek"], ["/opt/v/lib/python3.14/site-packages", "<python>"], ["/opt/v", "<python>"], ["/", "everything"],
                 ["/usr/local", "<python>"]]
AT_HOME: Folders = [["/Users/op/lp-secret/17", "<folder>"], ["/Users/op/lp-secret/plugins", "<plugins>"], ["/Users/op", "~"]]
WINDOWS: Folders = [["C:\\Users\\Jane Doe\\LP", "<folder>"], ["C:\\Users\\Jane Doe", "~"], ["\\\\srv\\share\\pl", "<plugins>"], ["C:\\", "everything"]]
OFTEN: Folders = [["D:\\Srv Data\\zelda k\\17", "<folder>"], ["D:\\Émilie\\Zoë\\new", "<plugins>"], ["\\\\nashost\\zeldashare\\lp", "<plugins 2>"], ["D:\\o'neil\\x64", "<plugins 3>"],
                  ["C:\\Users\\zelda", "~"], ["C:\\Users\\zelda\\deep\\lp", "<plugins 4>"]]
ODD: Folders = [["/srv/it's \"José\" [1]/x{y}", "<plugins>"], ["/srv/ops/日本語 🎮 \"x\"/17", "<folder>"], ["/srv/a&b", "<plugins 2>"], ["/srv/a+b/c=d;e#f", "<plugins 3>"],
                ["/srv/Straße Kelvin\u212a ſ İı/x", "<plugins 4>"], ["/C:", "<python>"], ["/srv/tab\there\nline\\back\x7f\u200b\u00a0", "<plugins 5>"]]
LINKED: Folders = [["/private/var/lp/17", "<folder>", "/private/var/real/17"], ["/tmp/plugs", "<plugins>", "/private/tmp/plugs"], ["/home/op/tools/python", "<python>"],
                   ["/var/lp/17", "again"], ["/var/lp/17/home", "~", "/Users/Other/home"]]
SETS = {"unix": UNIX, "at home": AT_HOME, "windows": WINDOWS, "often": OFTEN, "odd": ODD, "linked": LINKED, "none": []}


def _place(real: dict[str, str]) -> type:
    """Stands for `Path` in hide.py: only follows the links that the case has, so that every computer gives the same."""
    class Place:
        def __init__(self, folder: Any) -> None:
            self.folder = str(folder)

        def __str__(self) -> str:
            return self.folder

        def resolve(self) -> str:
            if self.folder not in real:
                raise OSError
            return real[self.folder]

    return Place


@functools.lru_cache(maxsize=None)
def _made(folders: str) -> hide.Hide:
    given = json.loads(folders)
    usual, hide.Path = hide.Path, _place({one[0]: one[2] for one in given if len(one) > 2})  # type: ignore[misc]
    try:
        return hide.Hide([(folder, name) for folder, name, *_ in given])
    finally:
        hide.Path = usual  # type: ignore[misc]


def _hide(folders: Folders, text: str, theirs: bool, longest: int, cut: bool) -> list[Any]:
    made = _made(json.dumps(folders))
    # A byte that is no letter is half a letter in Python. None can be left in an answer, since what is shown is always a part of the text itself.
    return [made(text, theirs, longest), *made.start(text, theirs, longest, cut)]


PATTERNS = ["_AFTER", "_NEXT", "_OPENED", "_BARE", "_OPENCV", "_ESCAPED", "_NAMED", "_PYTHON", "_IN_ADDRESS", "_IN_JSON"]


def _patterns(folders: Folders) -> dict[str, re.Pattern[str]]:
    found = {name: getattr(hide, name) for name in PATTERNS} | {f"_CLOSED {opening}": pattern for opening, pattern in hide._CLOSED.items()}
    known = _made(json.dumps(folders))._known
    return found if known is None else found | {"known": known}


def _hide_patterns(folders: Folders) -> dict[str, Any]:
    made = _made(json.dumps(folders))
    return {"patterns": {name: pattern.pattern for name, pattern in sorted(_patterns(folders).items())}, "longest": made.longest, "legend": made.legend()}


def _hide_for_host(folder: str, plugins: list[str], package: str, program: list[str], home: str | None) -> str:
    def told_home() -> str:
        if home is None:
            raise RuntimeError
        return home

    place = _place({})
    place.home = staticmethod(told_home)  # type: ignore[attr-defined]
    usual = {name: getattr(hide, name) for name in ("Path", "PACKAGE", "sys", "sysconfig")}
    paths = iter(program[4:])
    stands = {"Path": place, "PACKAGE": PurePosixPath(package), "sys": SimpleNamespace(**dict(zip(("prefix", "base_prefix", "exec_prefix", "executable"), program, strict=False))),
              "sysconfig": SimpleNamespace(get_path=lambda name: next(paths))}
    try:
        for name, one in stands.items():
            setattr(hide, name, one)
        return hide.Hide.for_host(folder, plugins).legend()  # type: ignore[arg-type]
    finally:
        for name, one in usual.items():
            setattr(hide, name, one)


def _pattern(pattern: str, any_case: bool, groups: int, text: str) -> list[Any]:
    """Every place of the pattern in the text, each time with the places of its groups."""
    found = re.compile(pattern, re.IGNORECASE if any_case else 0).finditer(text)
    return [[None if one.start(group) < 0 else list(one.span(group)) for group in range(groups + 1)] for one in found]


ASKED = {"hide": _hide, "hide_patterns": _hide_patterns, "hide_for_host": _hide_for_host, "pattern": _pattern}

# ---------------------------------------------------------------------------------------------------------------------------- the cases

WAYS = {"plain": str, "repr": repr, "repr twice": lambda text: repr(repr(text)), "ascii": ascii, "JSON": json.dumps, "JSON twice": lambda text: json.dumps(json.dumps(text)),
        "JSON with letters": lambda text: json.dumps(text, ensure_ascii=False), "bytes": lambda text: repr(text.encode()), "bytes twice": lambda text: repr(repr(text.encode())),
        "address": lambda text: quote(text, safe="/"), "whole address": lambda text: quote(text, safe=""), "address of a form": quote_plus,
        "address twice": lambda text: quote(quote(text, safe=""), safe=""), "address three times": lambda text: quote(quote(quote(text, safe=""), safe=""), safe=""),
        "JSON in an address": lambda text: quote(json.dumps(text), safe=""), "address in JSON": lambda text: json.dumps(quote(text)), "capitals": str.upper, "small": str.lower}


# Small patterns with what those of hide.py are made of, on texts in which each letter tried counts.
SMALL = [r"a*ab", r"a*ba", r"a*+b", r"a++a", r"a{2,3}a", r"a{2,3}+a", r"[ab]*b[ab]", r"(a+)(b*)b", r"(?:a|ab)*+b", r"(?:ab|a)++b", r"(?:a|ab)*b", r"(?P<one>a)?b(?(one)a|b)", r"(b)?(?P<two>a)?b(?(two)b|a)", r"(?<=a)b", r"(?<!a)b+", r"a(?=b)",
         r"a(?!b)", r"\bab?", r"[a-b]+\Z", r"[^b]b", r"\x61+", r"(?P<one>a+)(?P<two>b)?", r"(?:a{2})+", r"(?:ab){1,2}a"]


def _tests_texts() -> list[str]:
    """Every text that stands in tests/test_hide.py."""
    tree = ast.parse((Path(__file__).parents[2] / "tests" / "test_hide.py").read_text(encoding="utf-8"))
    texts = {node.value for node in ast.walk(tree) if isinstance(node, ast.Constant) and isinstance(node.value, str)}
    return sorted(text for text in texts if not any("\ud800" <= letter <= "\udfff" for letter in text))


def _case(name: str, folders: Folders, text: str, theirs: bool, longest: int = hide.LONGEST, cut: bool = False) -> Case:
    return "hide", name, {"folders": folders, "text": text, "theirs": theirs, "longest": longest, "cut": cut}


def cases() -> Iterator[Case]:
    for name, folders in SETS.items():
        yield "hide_patterns", name, {"folders": folders}
    for name, home, program in (("a server", "/home/op", ["/opt/v", "/usr", "/opt/v", "/opt/v/bin/python3", "/usr/lib/python3", "", "/opt/v/lib", "/opt/v/lib"]),
                                ("no home", None, ["/usr", "/usr", "/usr", "/usr/bin/python3", "/usr/lib/a", "/usr/lib/a", "/usr/lib/b", "/usr/lib/b"])):
        for plugins in ([], ["/srv/a"], ["/srv/a", "/srv/b", "/srv/c"]):
            yield "hide_for_host", f"{name}, {len(plugins)} plugins", {"folder": "/data/17", "plugins": plugins, "package": "/opt/lp/leafpeek", "program": program, "home": home}
    chance = random.Random(5)
    whole = " ".join("".join(chance.choice("aab") for _ in range(chance.randrange(1, 9))) for _ in range(120))
    for pattern in SMALL:
        for text in (whole, "aaaab", "baba"):
            yield "pattern", pattern, {"pattern": pattern, "any_case": False, "groups": re.compile(pattern).groups, "text": text}
    texts = _tests_texts()
    for number, text in enumerate(texts):
        if len(text) > 300:
            continue
        yield _case(f"text {number}", chance.choice([UNIX, UNIX, AT_HOME, WINDOWS, OFTEN]), text, number % 3 == 0)
    for name, folders in SETS.items():
        for number, (folder, *_) in enumerate(folders):
            for way, written in WAYS.items():
                for around in ("at {}/a b/c.txt now", "'\n{}'"):
                    if chance.random() < 0.6:
                        yield _case(f"{name} {number}, {way}", folders, written(around.format(folder)), chance.random() < 0.5)
    for left in range(0, 60, 3):  # so many letters of the folder stand before the cut
        for cut in (False, True):
            text = "y" * (100 - left) + " /System/Volumes/Data/data/accounts/17/x /srv/my%20plugins " + "z" * 700
            yield _case(f"cut {left}", UNIX, text, left % 2 == 0, 100, cut)
    for name, _, arguments in list(random_cases(chance, 400)):
        yield name, "random", arguments


PIECES = ["/", "\\", "\\\\", "//", "%2F", "%5C", "%252F", "%", "%25", "%20", "%22", "%C3%A9", "%FF", "\\n", "\\\\n", "\\x1b[", "\x1b[1;35m", "\\u001b", "\\033", "\\e", "\\u300c", "\\ud83c\\udf41", "\\ud83c",
          "\\U0001f341", "\\U0001F600", "\\xe3\\x80\\x8c", "\\xe9", "\\x0a", "..", ".", "~", "~op", "'", '"', "\\'", '\\"', "`", "“", "”", "‘", "’", "«", "»", " ", "\n", "\t", "\u2028", "\xa0", "(", ")", "[", "]", "{", "}",
          "<", ">", "|", ",", ";", ":", "=", "&", "&v=", "+", "#", "-I", "-", "@", "$", "!", "^", "*", "?", "\\\\?\\", "\\\\?\\UNC\\", "C:", "D:", "C%3A", "https://", "http:/", "wss://", "file:///", "<folder>", "<python>",
          "<plugins 2>", "leafpeek", "python3.14", "cpython-314-darwin.so", "cp314-win_amd64", "config-3.14-", "OpenCV(5.1.0)", "a", "b", "x.py", "5", "17", "é", "e\u0301", "日", "🍁", "\u212a", "ſ", "İ", "ı", "ß", "K", "S", "i",
          "\ufeff", "\u3000", "\x85", "\x00", "\x1c", "private", "/private", "/System/Volumes/Data", "/System/Volumes/Preboot/Cryptexes/OS", "Users", "home", "usr", "local", "accounts", "data", "\\u002f", "\\x2f"]


def _text(chance: random.Random, folders: Folders, tests: list[str]) -> str:
    """Pieces that the patterns look for, in any order, among them whole folders and parts of them in every way of writing."""
    found = []
    for _ in range(chance.randrange(1, 9)):
        kind = chance.random()
        if folders and kind < 0.3:
            folder = chance.choice(folders)[0]
            if chance.random() < 0.3:
                at = chance.randrange(len(folder))
                folder = folder[at:] if chance.random() < 0.5 else folder[:at]
            found.append(chance.choice(list(WAYS.values()))(folder + chance.choice(["", "/x", "\\x", " b/c", ".", "0"])))
        elif kind < 0.4:
            found.append(chance.choice(tests))
        else:
            found += chance.choices(PIECES, k=chance.randrange(1, 5))
    text = "".join(found)
    if chance.random() < 0.15:
        text = chance.choice(list(WAYS.values()))(text)
    if chance.random() < 0.05:
        text = chance.choice(PIECES) * chance.randrange(5, 60) + text
    return text


def random_cases(chance: random.Random, count: int) -> Iterator[Case]:
    tests = [text for text in _tests_texts() if len(text) < 120]
    for number in range(count):
        folders = chance.choice(list(SETS.values()))
        text = _text(chance, folders, tests)
        if number % 2:
            pattern = chance.choice(list(_patterns(folders).values()))
            yield "pattern", f"random {number}", {"pattern": pattern.pattern, "any_case": bool(pattern.flags & re.IGNORECASE), "groups": pattern.groups, "text": text}
        else:
            longest = chance.choice([hide.LONGEST, hide.LONGEST, chance.randrange(1, 200)])
            yield _case(f"random {number}", folders, text, chance.random() < 0.5, longest, chance.random() < 0.2)
