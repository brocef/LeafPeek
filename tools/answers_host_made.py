"""The made-up cases of the host's answer books (tools/answers_host.py): what is given. The answers are Python's."""

from __future__ import annotations

import json
import re
import zlib
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from answers_host import as_json

ROOT = Path(__file__).resolve().parent.parent
OLD = ROOT / "rust/books/old-settings"  # what 0.1.0, 0.2.0 and 0.3.0 wrote at their first start, made by running each one's own code
Case = dict[str, Any]


def _case(name: str, do: str, **given: Any) -> Case:
    return {"case": name, "do": do, "given": given}


def _text(text: str) -> dict[str, str]:
    return {"text": text}


# --- Settings ---

# How YAML 1.1 reads these is PyYAML's own: `y` is text, `on` is true, `1:30` is 90, `1e3` is text and `1.0e+3` a number.
SCALARS = """yes no on off Yes NO On OFF y n Y N true false True FALSE tRUE null Null NULL ~ nULL "yes" 'no' "true" 'on' "" ''
0 1 7 30 31 -1 +7 -0 007 0o17 017 08 0x1F 0xg 0b101 0b2 1_000 _1 1__0 1:30 1:30:15 1:75 -1:30 190:20:30.15 12345678901234567890 9007199254740993
1.0 7.0 .5 5. 1. -1.5 +1.5 1e3 1E3 1.0e3 1.0e+3 1.5E-2 1_0.5 .inf -.inf +.inf .Inf .INF inf .nan .NaN nan 1.7976931348623157e+308 1.0e+400 0.1 0.30000000000000004 1.25 2.50 2.51 0.49 1,5
2024-02-29 2024-02-30 2024-2-9 2024-13-01 2024-02-29T12:30:45Z 2024-02-29T12:30:45+09:00 2024-02-29T25:00:00Z 12:30 0000-01-01
auto Auto "auto" windows crossover [] {} [1,2] [yes,no] {a:1} {"a":1} {on:off} = << - ? : [ ] { } , # & * ! | > % @ ` & &a *a !!str !!int !!str\\ 12 !!int\\ "12" !!float\\ 3 !!bool\\ "yes" !!binary\\ aGk= !!set\\ {a}
!!int\\ x !!int\\ "" !!float\\ "" !!float\\ x !!bool\\ x !!bool !!float !!timestamp !!timestamp\\ x !!binary\\ x !!null\\ x !!seq\\ x !!map\\ x !!set\\ x !!omap\\ [a:\\ 1] !!pairs\\ [a:\\ 1] !!python/none !leaf\\ x é 日本 🍁 "\\u00e9" "\\x41" 'it''s' "a\\nb" a\\ b "a:\\ b" a:\\ b a\\ #b "a\\ #b" a#b C:/Data C:\\\\Data "C:\\\\Data" "C:\\Data" 'C:\\Data' //server/share ~/Data -x --- ... "unended 'unended""".replace("\n", " ")


def _scalars() -> list[str]:
    """Split at spaces; `\\ ` is a space within one."""
    return [one.replace("\0", " ").replace("\\\\", "\\") for one in SCALARS.replace("\\ ", "\0").split(" ")]


TEXTS = ["", " ", "yes", "No", "on", "OFF", "y", "n", "true", "null", "~", "auto", "1", "007", "0x1F", "1.5", "1e3", "1.0e+3", ".inf", ".nan", "1:30", "1_000", "2024-02-29", "2024-02-29T12:30:45Z", "=", "<<",
         "a", "a b", " a", "a ", "a: b", "a:b", "a #b", "a#b", "#a", "- a", "-a", "-", "?", "? a", ":", ": a", ",", "[a]", "{a}", "a, b", "&a", "*a", "!a", "|", ">", "%a", "@a", "`a", "'a'", '"a"', "it's", 'say "x"',
         "a'b\"c", "a\nb", "a\n", "\na", "\n", "a\n\nb", "a\tb", "\t", "a\\b", "C:\\Data\\New", "C:/Data", "é", "日本語", "🍁", "a\u00a0b", "a\u2028b", "a\u0085b", "a\ufeffb", "a\x00b", "a\x07b", "a\x1bb", "a\x7fb", "a\u200bb",
         "---", "--- a", "...", "...a", "a:", "a: ", "a\r\nb", "key: [x", "x" * 300, "word " * 60, "x " * 80 + "y: z", "{version}", "%TAG", "a ' b", "a\\nb", "null ", "0", "-0", "+1", "1.", ".5", "0b1", "0o7", "08", "1e-3", "12e03",
         "!!str a", "a !b", "\\", "/", "<a>", "a|b", "a>b", "a&b", "a*b", "a%b", "a@b", "a`b", "a=b", "a~b", "~a", "yes ", "Yes!", "[", "]", "{", "}", "a]", "a}", "a,b", "a[b", "\u0301", "e\u0301", "\ud7ff", "\ue000", "\ufffd"]
NUMBERS = [0.5, 0.7934999999999999, 0.1 + 0.2, 0.30000000000000004, 1.0, 2.0, 2, 1, 1.25, 1.2345678901234567, 0.6666666666666666, 2.4999999999999996, 0.5000000000000001, 1.0000000000001, 1.00000000000001, 2.5]
FREE = [0.0, -0.0, 1e-5, 1e-7, 1.5e-10, 123456789.123, 1234567890123.4567, 1e15, 1e16, 1e17, 1.5e300, 5e-324, -0.1, 1e22, 123456789012345680.0, 0.1, 100000.0, 1e100, 0.00001234567890123456, 3, -7, 10**18]

TESTER = """\
sw: {type: boolean, default: false, description: A switch.}
count: {type: integer, default: 3, minimum: 1, maximum: 30, description: A whole number.}
size: {type: number, default: 1, minimum: 0.5, maximum: 2.5, description: A number.}
word: {type: text, default: plain, description: A text.}
"""
FREELY = """\
whole: {type: integer, default: 0, description: Any whole number.}
number: {type: number, default: 0.25, description: Any number.}
low: {type: number, default: 5, minimum: 0.3, description: Not below.}
high: {type: integer, default: 5, maximum: 10, description: Not above.}
empty: {type: text, default: "", description: Empty at first.}
"""
TRIES: list[Any] = [None, True, False, "", "text", "1", {"int": "0"}, {"int": "1"}, {"int": "30"}, {"int": "31"}, {"int": "-1"}, {"int": "10"}, {"int": "11"}, {"int": "1" + "0" * 400}, {"float": "1.0"}, {"float": "0.5"},
                    {"float": "0.3"}, {"float": "0.29999999999999993"}, {"float": "2.5"}, {"float": "2.5000000000000004"}, {"float": "7.5"}, {"float": "inf"}, {"float": "-inf"}, {"float": "nan"}, {"float": "-0.0"}, {"float": "1e+300"}]


def _tester(file: Any, steps: list[Any], block: str = TESTER, **more: Any) -> Case:
    return {"yaml": block, "on": True, "label": "settings/plugins/tester.yaml", "title": "Tester", "file": file, "steps": steps} | more


OPEN, FINISH = {"do": "open"}, {"do": "finish"}


def _set(name: str, value: Any, **more: Any) -> Any:
    kind = {int: "int", float: "float"}.get(type(value))
    return {"do": "set", "name": name, "value": value if kind is None else {kind: str(value) if kind == "int" else repr(value)}} | more


def _change(text: str, at: float) -> list[Any]:
    """Another program saves the file; two looks a second apart then take it in."""
    return [{"do": "write", "file": _text(text)}, {"do": "check", "at": at}, {"do": "check", "at": at + 1}]


ALL = "started: true\nsw: true\ncount: 7\nsize: 1.5\nword: here\n"
RATES = {"usual_rate": 4, "label": "settings/core.yaml", "title": "LeafPeek's core"}
TITLES = {"debugger": "Debugger", "market_analyzer": "Market Analyzer", "progression_tracker": "Progression Tracker", "party_quester": "Party Quester"}


def _owner(name: str) -> Case:
    return dict(RATES) if name == "core" else {"plugin": name, "label": f"settings/plugins/{name}.yaml", "title": TITLES[name]}


def _old_files() -> Iterator[Case]:
    """What each version wrote at its first start, and the same as players change it."""
    for owner in ("core", *TITLES):
        yield _case(f"no file yet, {owner}", "file", **_owner(owner), file=None, steps=[OPEN, {"do": "check", "at": 1}, OPEN, FINISH])
    for version in ("0.1.0", "0.2.0", "0.3.0"):
        for path in sorted((OLD / version).rglob("*.yaml")):
            text, owner = path.read_bytes().decode(), path.stem
            flips = [(re.sub(r"(?m)^(\w+: )(true|false)$", lambda one: one[1] + ("false" if one[2] == "true" else "true"), text), "every switch the other way"),
                     (re.sub(r"(?m)^(\w+: )(-?\d+)$", lambda one: one[1] + str(int(one[2]) + 1), text), "every whole number one more"),
                     (re.sub(r"(?m)^(\w+: )(-?\d+)$", r"\g<1>\g<2>.5", text), "every whole number with a half"),
                     (re.sub(r"(?m)^(\w+: )true$", r"\1yes", re.sub(r"(?m)^(\w+: )false$", r"\1Off", text)), "yes and off"),
                     (re.sub(r"(?m)^(\w+: ).*$", r"\g<1>99999999", text), "far too large"),
                     (re.sub(r"(?m)^(\w+:).*$", r"\1", text), "nothing after the names"),
                     (re.sub(r"(?m)^#.*\n", "", text), "without its comments"),
                     (text.replace("\n", "\r\n"), "with Windows line ends"),
                     ("\ufeff" + text, "with Notepad's mark"),
                     (re.sub(r"(?m)^started: true$", "started: false", text), "not started"),
                     (re.sub(r"(?m)^started: true$", 'started:   "true"', text), "started as text"),
                     (re.sub(r"(?m)^started: true$", "'started': true", text), "started in quotes"),
                     (re.sub(r"(?m)^started: true$", "started : True  # mine", text), "started with a comment of the player's"),
                     (text + "mine: [1, two, 3.0]\nshown: false\n", "with names of the player's own"),
                     (text[:len(text) // 2], "cut in the middle"),
                     (text.replace(": ", ":"), "without spaces")]
            more = [_set("started", True), _set("started", False)] if owner != "core" else [_set("record_moments", False), _set("log_file_kb", 2048), _set("font_set", "windows")]
            if owner == "core" and version != "0.1.0":
                more += [_set("pictures_per_second", 5), *_change(text, 5), _set("pictures_per_second", 4)]
            yield _case(f"{version}, {owner}", "file", **_owner(owner), file=_text(text), steps=[OPEN, {"do": "check", "at": 1}, *more, FINISH])
            for changed, what in flips:
                if changed != text:
                    yield _case(f"{version}, {owner}, {what}", "file", **_owner(owner), file=_text(changed), steps=[OPEN, more[0]])
            yield _case(f"{version}, {owner}, saved again while LeafPeek runs", "file", **_owner(owner), file=None, steps=[OPEN, *_change(text, 1), more[0]])


STRANGE = {
    "empty": "", "only a comment": "# nothing\n", "only spaces": "   \n\n", "null": "null\n", "a list": "- started: true\n- 2\n", "a text": "hello\n", "a number": "12\n", "two documents": "a: 1\n---\nb: 2\n",
    "one document with its marks": "---\nstarted: true\n...\n", "a tab": "started:\ttrue\n", "indented with a tab": "a:\n\tb: 1\n", "a name twice": "count: 4\ncount: 5\nstarted: true\n", "in JSON": '{"started": false, "count": 9, "word": "x"}\n',
    "names in quotes": '"started": false\n\'count\': 9\n', "a name with a space": "my name: 1\ncount: 9\n", "names that are no text": "1: one\n2.5: two\non: three\noff: four\nnull: five\n2024-02-29: six\ntrue: seven\ncount: 9\n",
    "a list as a name": "[1, 2]: x\ncount: 9\n", "a mapping as a name": "{a: 1}: x\n", "a question mark": "? count\n: 9\n? other\n", "no space after the colon": "count:9\nstarted: true\n", "indented all over": "  started: true\n  count: 9\n",
    "indented wrongly": "started: true\n  count: 9\n", "a bracket never closed": "started: true\nother: [1, 2\ncount: 9\n", "a quote never closed": 'word: "abc\ncount: 9\n', "an unknown word before a value": "word: !mine x\n", "a word of Python's": "word: !!python/object:os.system x\n",
    "one list twice": "a: &x [1, 2]\nb: *x\nc: *x\ncount: 9\n", "a mapping twice": "a: &x {p: 1}\nb: *x\n", "merged": "base: &x {p: 1, q: 2}\nmine:\n  <<: *x\n  q: 3\ncount: 9\n", "merged at the top": "<<: {count: 9, sw: true}\nword: x\n",
    "a list that holds itself": "a: &x [1, *x]\ncount: 9\n", "a mapping that holds itself": "a: &x\n  b: *x\ncount: 9\n", "an anchor that nobody knows": "a: *nobody\n", "a long text": f"word: {'x' * 5000}\nother: {'y ' * 300}\n",
    "text over lines": "word: |\n  one\n  two\nother: >\n  three\n  four\n\n  five\nmore: >-\n  six\n  seven\nplain: a\n  b\n", "text over lines, all marks": "a: |+\n  x\n\nb: |2\n   y\nc: >1-\n  z\n", "a control character": "word: a\x07b\n",
    "a mark within": "count: 9\n\ufeffstarted: true\n", "old line ends": "started: true\rcount: 9\r", "mixed line ends": "started: true\r\ncount: 9\nsw: yes\r\n", "lists 100 deep": "a: " + "[" * 99 + "]" * 99 + "\ncount: 9\n", "lists 101 deep": "a: " + "[" * 100 + "]" * 100 + "\n",
    "lists far too deep": "a: " + "[" * 3000 + "]" * 3000 + "\n", "a number of 4300 digits": f"a: {'9' * 4300}\ncount: 9\n", "a number of 4301 digits": f"a: {'9' * 4301}\ncount: 9\n", "a hexadecimal number too long": f"a: 0x{'f' * 4000}\n",
    "a long hexadecimal number": f"a: 0x{'f' * 300}\n", "extras of every kind": "a: 1\nb: 1.0\nc: yes\nd: 'yes'\ne: null\nf: 2024-02-29\ng: 2024-02-29 12:30:45.5\nh: !!binary aGVsbG8=\ni: !!set {x}\nj: [1, [2, {k: v}], []]\nk: {}\nl: 1e3\nm: 0x10\nn: 1:30\no: .inf\np: .nan\nq: 0.1\nr: 2024-02-29T12:30:45+09:00\n",
    "a list and a mapping where a number belongs": "count: [1, 2, 3]\nsize: {a: 1}\nsw: [yes]\nword: [a, b]\n", "a long wrong value": f"count: {'z' * 300}\nsize: [{', '.join(['1'] * 100)}]\n", "a wrong value with an odd name in it": "count: {2024-02-29: 1}\nsize: {on: 1}\n",
    "percent and directives": "%YAML 1.1\n---\ncount: 9\n", "an unknown YAML": "%YAML 3.0\n---\ncount: 9\n", "an unknown directive": "%MINE x\n---\ncount: 9\n", "a comment without a space": "count: 9# nine\nword: a # b\n", "no line end at the end": "started: false\ncount: 9",
    "billions from a few lines": "a: &a [1, 1, 1, 1, 1, 1, 1, 1, 1]\n" + "".join(f"{b}: &{b} [{', '.join([f'*{a}'] * 9)}]\n" for a, b in zip("abcd", "bcde")).replace("e: &e", "count: &e")}


def _hand_written() -> Iterator[Case]:
    for name, text in STRANGE.items():
        if name == "billions from a few lines":  # what is read of it would fill the book: only what is said of it
            text = text.replace("b: &b", "count: &b").split("c: &c")[0]
        yield _case(f"parse, {name}", "parse", **_text(text))
        yield _case(f"file, {name}", "file", **_tester(_text(text), [OPEN, _set("count", 11), FINISH]))
        yield _case(f"file, {name}, while it runs", "file", **_tester(_text(ALL), [OPEN, *_change(text, 1), _set("count", 11), *_change(ALL, 4)]))
    for name, data in {"Latin-1": "word: caf\u00e9\n".encode("latin-1"), "UTF-16 with its mark": "count: 9\n".encode("utf-16"), "zeros": bytes(20), "half a letter": b"word: \xe6\x97\ncount: 9\n",
                       "half a pair": b"word: \xed\xa0\x80\n", "a mark alone": b"\xef\xbb\xbf", "two marks": b"\xef\xbb\xbf\xef\xbb\xbfcount: 9\n"}.items():
        yield _case(f"parse, {name}", "parse", hex=data.hex())
        yield _case(f"file, {name}", "file", **_tester({"hex": data.hex()}, [OPEN, _set("count", 11), FINISH]))
    for number, spelled in enumerate(_scalars(), 1):
        text = f"started: true\nsw: {spelled}\ncount: {spelled}\nsize: {spelled}\nword: {spelled}\nextra: {spelled}\n"
        yield _case(f"every setting is {spelled} ({number})", "file", **_tester(_text(text), [OPEN, _set("sw", True)]))
        yield _case(f"parse one value, {spelled} ({number})", "parse", **_text(f"a: {spelled}\n"))
        yield _case(f"parse a name, {spelled} ({number})", "parse", **_text(f"{spelled}: 1\n"))


def _by_displays() -> Iterator[Case]:
    for number, text in enumerate(TEXTS, 1):
        yield _case(f"a display sets a text ({number})", "file", **_tester(_text(ALL), [OPEN, _set("word", text), OPEN]))
    for number, value in enumerate(NUMBERS, 1):
        yield _case(f"a display sets a number ({number})", "file", **_tester(_text(ALL), [OPEN, _set("size", value), OPEN, _set("sw", False)]))
    for number, value in enumerate(FREE, 1):
        steps = [OPEN, *([_set("whole", value)] if isinstance(value, int) else []), _set("number", value), OPEN]
        yield _case(f"a display sets any number ({number})", "file", **_tester(None, steps, FREELY))
        yield _case(f"a file has any number ({number})", "file", **_tester(_text(f"number: {value!r}\nother: {value!r}\nlow: {value!r}\n"), [OPEN, _set("empty", "x")], FREELY))


def _with_others() -> Iterator[Case]:
    """Other programs that change, hold, empty or delete the file."""
    check = lambda at: {"do": "check", "at": at}  # noqa: E731
    write, hold, free = lambda text: {"do": "write", "file": _text(text)}, {"do": "hold"}, {"do": "let go"}  # noqa: E731
    delete, refuse, allow = {"do": "delete"}, {"do": "refuse"}, {"do": "allow"}
    other = ALL.replace("count: 7", "count: 8")
    broken = "count: [\n"
    for name, first, steps in (
            ("taken in after two equal looks", ALL, [OPEN, check(1), write(other), check(1.5), check(2), check(2.9), check(3)]),
            ("still being written", ALL, [OPEN, write(other[:20]), check(1), write(other), check(2), check(3)]),
            ("changed and changed back", ALL, [OPEN, write(other), check(1), write(ALL), check(2), check(3)]),
            ("deleted", ALL, [OPEN, delete, check(1), check(2)]), ("deleted, off", ALL.replace("started: true", "started: false"), [OPEN, delete, check(1), check(2)]),
            ("deleted, then set", ALL, [OPEN, delete, _set("count", 9)]), ("deleted and written again", ALL, [OPEN, delete, check(1), write(other), check(2), check(3)]),
            ("broken while it runs", ALL, [OPEN, write(broken), check(1), check(2), check(3), _set("count", 9), _set("count", 10)]),
            ("broken while it runs, then mended", ALL, [OPEN, write(broken), check(1), check(2), write(other), check(3), check(4)]),
            ("broken at the start, then mended", broken, [OPEN, write(other), check(1), check(2), _set("sw", False)]), ("broken at the start, then set", broken, [OPEN, _set("sw", True), _set("count", 9)]),
            ("broken at the start, then deleted", broken, [OPEN, delete, check(1), check(2)]), ("broken twice", broken, [OPEN, _set("sw", True), write(broken + "#"), _set("sw", False)]),
            ("changed in the file, then another setting at a display", ALL, [OPEN, write(other), _set("size", 2.0)]), ("changed in both, the same setting", ALL, [OPEN, write(other), _set("count", 9)]),
            ("changed in both, to the same value", ALL, [OPEN, write(other), _set("count", 8)]), ("changed in both, a text", ALL, [OPEN, write(ALL.replace("here", "'over there'")), _set("word", "nowhere")]),
            ("changed in both, wrong in the file", ALL, [OPEN, write(ALL.replace("count: 7", "count: 99")), _set("count", 9)]),
            ("saved by another program just before", ALL, [OPEN, _set("count", 9, meanwhile=_text(other)), check(1), check(2), check(3)]),
            ("saved by another program just before, another setting", ALL, [OPEN, _set("size", 2.0, meanwhile=_text(other)), check(1), check(2), check(3)]),
            ("broken by another program just before", ALL, [OPEN, _set("size", 2.0, meanwhile=_text(broken)), check(1), check(2), check(3)]),
            ("held at the start", ALL, [hold, OPEN, check(1), free, check(2), check(3)]), ("held at the start, set meanwhile", ALL, [hold, OPEN, _set("count", 9), _set("word", "new"), check(1), free, check(2), check(3)]),
            ("held at the start until the end", ALL, [hold, OPEN, _set("count", 9), FINISH]), ("held at the start, free at the end", ALL, [hold, OPEN, _set("count", 9), free, FINISH]),
            ("held while it runs, no file before", None, [OPEN, hold, _set("count", 9), free, check(1), check(2)]), ("held at the start, broken", broken, [hold, OPEN, _set("count", 9), free, check(1), check(2), check(3)]),
            ("held while it runs", ALL, [OPEN, hold, _set("count", 9), check(1), _set("count", 10), _set("sw", False), free, check(2), check(3), check(4)]),
            ("held while it runs, changed too", ALL, [OPEN, hold, _set("count", 9), free, write(other), check(1), check(2), check(3)]), ("held while it runs until the end", ALL, [OPEN, hold, _set("count", 9), _set("word", "x"), FINISH]),
            ("held only while it is looked at", ALL, [OPEN, hold, check(1), free, check(2)]), ("cannot be replaced", ALL, [OPEN, refuse, _set("count", 9), check(1), _set("sw", False), allow, check(2), check(3)]),
            ("cannot be replaced until the end", ALL, [OPEN, refuse, _set("count", 9), FINISH]), ("cannot be replaced, free at the end", ALL, [OPEN, refuse, _set("count", 9), allow, FINISH]),
            ("cannot be written at the start", None, [refuse, OPEN, check(1), allow, _set("count", 9)]), ("cannot be written at the start, names missing", "count: 9\n", [refuse, OPEN, allow, _set("sw", True)]),
            ("broken, and cannot be replaced", broken, [OPEN, refuse, _set("count", 9), allow, check(1), check(2), check(3)]), ("emptied, then set", ALL, [OPEN, write(""), _set("count", 9), check(1), write(other), check(2), check(3)]),
            ("emptied, looked at twice", ALL, [OPEN, write(""), check(1), check(2)]), ("empty at the start", "", [OPEN, check(1)]), ("set to what it is", ALL, [OPEN, _set("count", 7), _set("size", 1.5)]),
            ("set many times", ALL, [OPEN, *(_set("count", number) for number in (1, 30, 2)), *(_set("size", value) for value in (0.5, 2.5, 0.7934999999999999)), check(1), check(2)]),
            ("a number of the player's is kept as it is written", ALL.replace("1.5", "0.7934999999999999"), [OPEN, _set("count", 9), _set("size", 0.7934999999999999)])):
        yield _case(f"others: {name}", "file", **_tester(None if first is None else _text(first), steps))
    old = "# Whether LeafPeek starts this plugin. (true or false; default: true)\nstarted: {}\nsw: true\ncount: 7\nsize: 1.5\nword: here\n"
    for value in ("true", "false", "yes", "'true'", "TRUE", "1", "[true]", ""):
        given = _tester(_text(old.format(value)), [OPEN, _set("started", True), OPEN, *_change(old.format(value), 1)]) | {"on": False, "turned_off_once": True}
        yield _case(f"turned off once, started is {value or 'nothing'}", "file", **given)
        yield _case(f"turned off once, started is {value or 'nothing'}, on at first", "file", **given | {"on": True})


DECLARED = {
    "none": "", "null": "null", "a list": "[a, b]", "a text": "text", "every type": TESTER, "without limits": FREELY,
    "the marks": "a: {type: boolean, default: yes, description: A., restart: true, local: true}\nb: {type: boolean, default: no, description: B., local: on}\nc: {type: boolean, default: no, description: C., local: 1}\n",
    "words of YAML as names": "\n".join(f"{one}: {{type: boolean, default: no, description: Word.}}" for one in ("on", "Off", "null", "~", "'on'", "'Yes'", "'n'", "y", "'null'", "1", "1.5", "2024-02-29", "started", "shown", "ok")),
    "odd names": "\n".join(f"{one!r}: {{type: boolean, default: no, description: Name.}}" for one in ("A", "aB", "a-b", "a b", "_a", "1a", "a1", "a_", "é", "", "a" * 40, "a" * 41)),
    "odd types": "\n".join(f"{name}: {{type: {kind}, default: 1, description: Type.}}" for name, kind in zip("abcdefgh", ("int", "Integer", "null", "[integer]", "number", "float", "yes", "integer"))),
    "defaults that do not fit": "\n".join(f"{name}: {{type: {kind}, default: {value}, description: Default., {limits}}}" for name, kind, value, limits in (
        ("a", "boolean", "1", ""), ("b", "integer", "1.0", ""), ("c", "integer", "0", "minimum: 1"), ("d", "number", "2.6", "maximum: 2.5"), ("e", "text", "no", ""), ("f", "text", "null", ""), ("g", "number", ".inf", ""), ("h", "number", "'1'", ""),
        ("i", "integer", "2024-02-29", ""), ("j", "boolean", "[]", ""), ("k", "text", "'no'", ""), ("l", "number", "3", "minimum: 3, maximum: 3"))),
    "limits": "\n".join(f"{name}: {{type: {kind}, default: 1, description: Limits., {limits}}}" for name, kind, limits in (
        ("a", "integer", "minimum: 1.0"), ("b", "integer", "maximum: yes"), ("c", "number", "minimum: .nan"), ("d", "number", "maximum: .inf"), ("e", "number", "minimum: '1'"), ("f", "integer", "minimum: 3, maximum: 2"), ("g", "integer", "minimum: null"),
        ("h", "number", "minimum: -1.5, maximum: 1000000000000000"), ("i", "number", "maximum: 1.0e+15"), ("j", "number", "maximum: 1.0e+14"), ("k", "number", "minimum: 0.1, maximum: 1.0e+300"), ("l", "integer", f"maximum: 1{'0' * 400}"), ("m", "number", f"maximum: 1{'0' * 400}"))),
    "limits of others": "a: {type: boolean, default: no, description: A., minimum: 1}\nb: {type: text, default: x, description: B., maximum: 1}\n",
    "what is missing": "a: {default: 1, description: A.}\nb: {type: integer, description: B.}\nc: {type: integer, default: 1}\nd: {}\ne: null\nf: 3\ng: [type, integer]\nh: {type: integer, default: null, description: H.}\n",
    "descriptions": "\n".join(f"{name}: {{type: boolean, default: no, description: {json.dumps(text)}}}" for name, text in zip("abcdefghi", ("", "  ", " around ", "two\nlines", "end\n", "x" * 200, "x" * 201, "é 日本 🍁", "a: b # c"))) + "\nz: {type: boolean, default: no, description: 5}\n",
    "names that no setting has": "a: {type: boolean, default: no, description: A., minimun: 1, choices: [x]}\nb: {type: boolean, default: no, description: B., on: 1}\nc: {type: boolean, default: no, description: C., 1: 1}\n",
    "holds itself": "a: &x {type: boolean, default: *x, description: A.}\nb: {type: boolean, default: no, description: B.}\n", "too deep": "a: {type: text, default: " + "[" * 100 + "]" * 100 + ", description: A.}\n",
    "a number too long": f"a: {{type: integer, default: 0x{'f' * 4000}, description: A.}}\n? 0x{'f' * 4000}\n: {{type: integer, default: 1, description: B.}}\n"}
GROUPS = {
    "none": "", "a list": "[a, b]", "a text": "x", "two": "shops: {description: The shops.}\nbags: {description: The bags., shown: false}\n", "shown in words": "a: {description: A., shown: off}\nb: {description: B., shown: 0}\nc: {description: C., shown: 'no'}\n",
    "too many": "\n".join(f"g{number}: {{description: Group {number}.}}" for number in range(1, 11)), "a wrong one among many": "\n".join(f"g{number}: {{description: {'Group' if number != 3 else '5'}}}" for number in range(1, 10)),
    "names": "\n".join(f"{one}: {{description: Name.}}" for one in ("on", "'on'", "A", "started", "shown", "1", "null", "a b", "a" * 40, "a" * 41)), "descriptions": f"a: {{description: {'x' * 120}}}\nb: {{description: {'x' * 121}}}\nc: {{}}\nd: null\ne: {{description: ' '}}\nf: {{description: \"a\\nb\"}}\n",
    "other names in one": "a: {description: A., default: yes}\nb: {description: B., on: yes}\n", "a number too long": f"? 0x{'f' * 4000}\n: {{description: B.}}\n"}


def settings() -> list[Case]:
    found = [_case(f"declarations, {name}{', of the core' if core else ''}", "declarations", yaml=text, owner="core" if core else "tester", core=core, tries=TRIES) for name, text in DECLARED.items() for core in (False, True)]
    found.append(_case("declarations of the core itself", "declarations", yaml=(ROOT / "leafpeek/host/settings.yaml").read_text(encoding="utf-8"), owner="core", core=True, tries=TRIES))
    found += [_case(f"groups, {name}", "groups", yaml=text, owner="tester") for name, text in GROUPS.items()]
    return [*found, *_old_files(), *_hand_written(), *_by_displays(), *_with_others()]


# --- The plugin protocol ---

def _shared(name: str) -> list[Any]:
    """The cases that every host's tests use."""
    return json.loads((ROOT / f"tests/ui_parts/{name}.json").read_text(encoding="utf-8"))["cases"]


def _panel(*parts: Any, **more: Any) -> Any:
    return {"type": "draw", "shapes": [], "panel": list(parts), "data": None} | more


LINE = {"shape": "line", "x1": 0, "y1": 0, "x2": 1, "y2": 1}


def _old_rows(rows: int, pieces: int) -> list[Any]:
    return [{"parts": [{"text": "x"}] * pieces, "colour": "#ffe060"}] * rows


def _cell_table(cells: int) -> Any:
    return {"type": "table", "columns": ["c"], "rows": [{"cells": ["x"]}] * cells}


# Each limit as it is reached and as it is passed by one.
LIMITS = {"shapes": (2000, lambda n: _panel(shapes=[{"shape": "outline", "x": 0, "y": 0, "width": 1, "height": 1}] * n)),
          "panel entries": (1500, lambda n: _panel(*[{"type": "row", "pieces": []}] * n)),
          "chart points": (4000, lambda n: _panel({"type": "chart", "series": [{"name": "", "points": [[0, 0]] * n}]})),
          "letters": (20000, lambda n: _panel({"type": "row", "pieces": [{"text": "x" * min(500, n - at)} for at in range(0, n, 500)]})),
          "letters of two bytes": (20000, lambda n: _panel({"type": "row", "pieces": [{"text": "é" * min(500, n - at)} for at in range(0, n, 500)]})),
          "letters beyond the first 65,536": (20000, lambda n: _panel({"type": "row", "pieces": [{"text": "🍁" * min(500, n - at)} for at in range(0, n, 500)]})),
          "ids": (200, lambda n: _panel(*[{"type": "input", "id": str(number), "button": ""} for number in range(n)])),
          "buttons in rows": (30, lambda n: _panel({"type": "row", "pieces": [{"button": "", "id": str(number)} for number in range(n)]})),
          "old rows of one piece": (2000, lambda n: _panel(*_old_rows(n, 1))), "an old row of many pieces": (2000, lambda n: _panel(*_old_rows(1, n))),
          "old rows without pieces": (2000, lambda n: _panel(*_old_rows(n, 0))), "shapes with old rows": (1000, lambda n: _panel(*_old_rows(1000, 1), shapes=[LINE] * n)),
          "rows of a table": (749, lambda n: _panel(_cell_table(n))), "columns": (12, lambda n: _panel({"type": "table", "columns": ["c"] * n, "rows": []})),
          "one text": (500, lambda n: _panel({"type": "notice", "text": "x" * n})), "one id": (500, lambda n: _panel({"type": "input", "id": "x" * n, "button": ""})),
          "a button's text": (40, lambda n: _panel({"type": "input", "id": "x", "button": "b" * n})), "data": (200_000, lambda n: _panel(data="x" * (n - 2))), "data of two bytes a letter": (100_000, lambda n: _panel(data="é" * (n - 1))),
          "numbers of a spark": (200, lambda n: _panel({"type": "stat", "label": "", "value": "", "spark": [1] * n})),
          "sections": (3, lambda n: _panel(_sections(n)))}


def _sections(depth: int) -> Any:
    part: Any = {"type": "notice", "text": "x"}
    for _ in range(depth):
        part = {"type": "section", "title": "s", "parts": [part]}
    return part


PUT: list[Any] = [None, True, 0, -1, 1.5, 2 ** 53, 1e300, "", "word", "x" * 501, [], [1], {}, {"text": "x"}]


def _places(value: Any, at: tuple[Any, ...] = ()) -> Iterator[tuple[Any, ...]]:
    if at:
        yield at
    for name, one in value.items() if isinstance(value, dict) else enumerate(value) if isinstance(value, list) else ():
        yield from _places(one, (*at, name))


def _kind_of_place(message: Any, at: tuple[Any, ...]) -> tuple[Any, ...]:
    """The place without its numbers, and with the types of the parts on the way: two alike need to be looked at only once."""
    found: list[Any] = []
    for one in at:
        if isinstance(message, dict) and at[0] != "data":
            found.append(message.get("type", message.get("shape")))
        message = message[one]
        found.append("*" if isinstance(one, int) else one)
    return tuple(found)


def _altered() -> Iterator[Case]:
    """Every field of every accepted drawing, once with each of a few wrong or odd values, once left out, and once with an unknown name beside it."""
    seen = set()
    for case in _shared("valid"):
        for at in _places(case["message"]):
            kind = _kind_of_place(case["message"], at)
            if kind in seen or at[0] == "type" or at[0] == "data" and len(at) > 1:
                continue
            seen.add(kind)
            name, given = f"{case['name']}: {'.'.join(map(str, at))}", {"of": f"valid, {case['name']}", "at": list(at)}
            for number, put in enumerate(PUT, 1):
                yield _case(f"{name}, other {number}", "changed", **given, put=put)
            if not isinstance(at[-1], int):
                yield _case(f"{name}, left out", "changed", **given)
            value: Any = case["message"]
            for one in at:
                value = value[one]
            if isinstance(value, dict):
                yield _case(f"{name}, an unknown name in it", "changed", of=given["of"], at=[*at, "unknown"], put=1)


def _more_drawings() -> Iterator[Case]:
    for name, message in {"nothing at all": {}, "not an object": [1], "a text": "draw", "no panel": {"shapes": []}, "no shapes": {"panel": []}, "both empty": {"shapes": [], "panel": []}, "a panel that is an object": {"shapes": [], "panel": {}},
                          "web panel": _panel(web_panel=[{"type": "notice", "text": "w"}]), "an empty web panel": _panel(web_panel=[]), "a wrong web panel": _panel(web_panel=[{"type": "notice"}]), "a web panel that is a text": _panel(web_panel="x"),
                          "overview": _panel(overview=[{"type": "stat", "label": "a", "value": 1}]), "a wrong overview": _panel(overview=[1]), "unknown names beside it": _panel(more=1, web=[1]),
                          "a line without a colour": _panel(shapes=[LINE]), "an item that LeafPeek knows": _panel({"type": "table", "columns": ["Item"], "rows": [{"cells": [{"text": "Red Potion", "item": "Red Potion"}]}, {"cells": [{"text": "x", "item": "No Such Thing"}]}]})}.items():
        yield _case(f"drawing, {name}", "draw", message=message)
    for second in (-62_135_596_800, 253_402_300_799, -62_135_596_801, 253_402_300_800):
        yield _case(f"drawing, a time of {second}", "draw", message=_panel({"type": "stat", "label": "When", "value": {"time": second}}))
    notice = {"type": "notice", "text": "x"}
    for name, when in {"shown": {"shops": True}, "hidden": {"shops": False}, "two": {"shops": True, "bags": False}, "unknown": {"other": True}, "no group": {}, "a list": ["shops"], "no switch": {"shops": 1}, "null": None}.items():
        yield _case(f"drawing, when {name}", "draw", message=_panel(notice | {"when": when}, shapes=[LINE | {"when": when}]), groups=["shops", "bags"])
        yield _case(f"drawing, when {name}, deeper", "draw", message=_panel({"type": "section", "title": "s", "parts": [notice | {"when": when}]}), groups=["shops", "bags"])
        yield _case(f"drawing, when {name}, in a web panel", "draw", message=_panel(web_panel=[notice | {"when": when}]), groups=["shops", "bags"])
    for name, explains in {"one": [{"at": 0, "of": [["shop", "prices", "covered"]]}], "facts": [{"at": 1, "of": [["shop", "prices", "covered", {"row": 3, "name": "x"}]]}], "a place twice": [{"at": 0, "of": [["a", "b", "c"]]}, {"at": 0, "of": [["a", "b", "d"], ["a", "b", "c"]]}],
                           "nothing": [], "past the panel": [{"at": 2, "of": []}], "before it": [{"at": -1, "of": []}], "two words": [{"at": 0, "of": [["a", "b"]]}], "five": [{"at": 0, "of": [["a", "b", "c", {}, 1]]}], "a number": [{"at": 0, "of": [["a", 1, "c"]]}],
                           "half a fact": [{"at": 0, "of": [["a", "b", "c", {"row": 1.5}]]}], "a true fact": [{"at": 0, "of": [["a", "b", "c", {"row": True}]]}], "facts in a list": [{"at": 0, "of": [["a", "b", "c", [1]]]}], "no of": [{"at": 0}], "an object": {"at": 0}}.items():
        yield _case(f"drawing, explains {name}", "draw", message=_panel(notice, notice, explains=explains))


def _draw_line(text: str) -> dict[str, str]:
    return _text(json.dumps({"type": "draw", "shapes": [], "panel": [{"type": "notice", "text": text}]}, ensure_ascii=False))


def _lines_written() -> Iterator[Case]:
    step = lambda at: {"step": at}  # noqa: E731
    ends = '"}]}'
    begins = '{"type":"draw","shapes":[],"panel":[{"type":"notice","text":"'
    for name, line in {"no JSON": "hello", "empty": "", "a number": "5", "a list": "[]", "no type": "{}", "a type that is no text": '{"type": 5}', "an unknown type": '{"type": "later", "x": 1}', "cut": '{"type": "draw", "shapes": [',
                       "two on a line": '{"type":"later"} {"type":"later"}', "spaces around": '  {"type": "draw", "shapes": [], "panel": []}  ', "a carriage return": '{"type": "draw", "shapes": [], "panel": []}\r', "Notepad's mark": '\ufeff{"type": "draw", "shapes": [], "panel": []}',
                       "a comma too many": '{"type": "draw", "shapes": [], "panel": [],}', "single quotes": "{'type': 'draw'}", "a name twice": '{"type": "later", "type": "draw", "shapes": [], "panel": []}', "a comment": '{"type": "draw", "shapes": [], "panel": []} // x',
                       "NaN in its data": '{"type":"draw","shapes":[],"panel":[],"data":NaN}', "Infinity in its data": '{"type":"draw","shapes":[],"panel":[],"data":[-Infinity]}', "1e999 in its data": '{"type":"draw","shapes":[],"panel":[],"data":1e999}',
                       "NaN in a number": '{"type":"draw","shapes":[],"panel":[{"type":"stat","label":"a","value":NaN}]}', "1e999 in a place": '{"type":"draw","shapes":[{"shape":"line","x1":1e999,"y1":0,"x2":1,"y2":1}],"panel":[]}',
                       "half a letter": '{"type":"draw","shapes":[],"panel":[{"type":"notice","text":"\\ud83c"}]}', "half a letter in its data": '{"type":"draw","shapes":[],"panel":[],"data":"\\udf41"}', "both halves": '{"type":"draw","shapes":[],"panel":[{"type":"notice","text":"\\ud83c\\udf41"}]}',
                       "a zero in a text": '{"type":"draw","shapes":[],"panel":[{"type":"notice","text":"a\\u0000b"}]}', "a control character as it is": '{"type":"draw","shapes":[],"panel":[{"type":"notice","text":"a\tb"}]}', "a number of 400 digits": '{"type":"draw","shapes":[],"panel":[],"data":1' + "0" * 400 + "}",
                       "a number of 5000 digits": '{"type":"draw","shapes":[],"panel":[],"data":1' + "0" * 5000 + "}", "a number that is written oddly": '{"type":"draw","shapes":[],"panel":[],"data":[1.0,1e2,-0,-0.0,1E-7,100000000000000000000]}', "deep in its data": '{"type":"draw","shapes":[],"panel":[],"data":' + "[" * 200 + "]" * 200 + "}",
                       "sections without an end": '{"type":"draw","shapes":[],"panel":' + '[{"type":"section","title":"s","parts":' * 50 + "[]" + "}]" * 50 + "}", "a collect": '{"type":"collect","do":"start","task":"made up"}', "a collect with half a letter": '{"type":"collect","do":"\\ud83c"}'}.items():
        yield _case(f"line, {name}", "lines", lines=[step(1.0), _draw_line("good"), _text(line), step(2.0), _draw_line("good again")])
    for name, data in {"not UTF-8": b'{"type":"draw","shapes":[],"panel":[{"type":"notice","text":"\xe9"}]}', "UTF-16": '{"type":"draw","shapes":[],"panel":[]}'.encode("utf-16"), "half a pair in bytes": b'{"type":"later","x":"\xed\xa0\x80"}', "zeros": bytes(8)}.items():
        yield _case(f"line, {name}", "lines", lines=[step(1.0), _draw_line("good"), {"hex": data.hex()}, step(2.0), _draw_line("good again")])
    long = 1_000_000 - len(begins) - len(ends)
    for name, times in {"the longest": long - 1, "one byte too long": long, "far too long": long * 2}.items():
        yield _case(f"line, {name}", "lines", lines=[step(1.0), _draw_line("good"), {"start": '{"type":"later","x":"' + " " * (len(begins) - 21), "fill": "x", "times": times, "end": '"  }'}, _draw_line("good again")])
    yield _case("line, a long draw", "lines", lines=[step(1.0), {"start": begins, "fill": "x", "times": 501, "end": ends}, {"start": begins, "fill": "x", "times": long, "end": ends}])
    yield _case("two drawings are checked for each step, and of more the newest", "lines", lines=[_draw_line("before any step"), step(1.0), *(_draw_line(str(number)) for number in range(1, 6)), step(2.0), _draw_line("6"), step(2.1), step(3.0)])
    yield _case("refused, refused otherwise, and good again", "lines", lines=[step(1.0), _draw_line("x" * 501), _text("?"), _text('{"type":"draw"}'), step(2.0), _draw_line("good")])


PLUGIN = "title: Tester\ncommand: [python, main.py]\n"
MANIFESTS = {
    "the least": PLUGIN, "everything": PLUGIN + "short_title: Test\nevents: [level_up, value_changed:level]\non: false\nreads: [inventory, shop]\nsettings:\n  sw: {type: boolean, default: yes, description: A switch.}\ngroups:\n  shops: {description: The shops.}\n",
    "empty": "", "a list": "- a\n", "no YAML": "title: [\n", "no title": "command: [python, main.py]\n", "a title that YAML reads as false": "title: off\ncommand: [python, main.py]\n", "a number as title": "title: 12\ncommand: [python, main.py]\n", "a title of 1.50": "title: 1.50\ncommand: [python, main.py]\n",
    "a list as title": "title: [a]\ncommand: [python, main.py]\n", "a date as title": "title: 2024-02-29\ncommand: [python, main.py]\n", "no command": "title: T\n", "a text as command": "title: T\ncommand: python main.py\n", "an empty command": "title: T\ncommand: []\n",
    "numbers and switches in the command": "title: T\ncommand: [tester, 1, 2.0, yes, 0x10]\n", "a list in the command": "title: T\ncommand: [tester, [a]]\n", "null in the command": "title: T\ncommand: [tester, null]\n", "python in capitals": "title: T\ncommand: [Python, python]\n",
    "events as a text": PLUGIN + "events: level_up\n", "events with a number": PLUGIN + "events: [1, on]\n", "no events": PLUGIN + "events: []\n", "events of null": PLUGIN + "events:\n",
    "on: no": PLUGIN + "on: no\n", "'on': false": PLUGIN + "'on': false\n", "yes: false": PLUGIN + "yes: false\n", "both kinds of on": PLUGIN + "on: true\n'on': false\n", "on: 0": PLUGIN + "on: 0\n", "on: 'no'": PLUGIN + "on: 'no'\n", "on of nothing": PLUGIN + "on:\n",
    "a short title of 16 letters": PLUGIN + f"short_title: {'x' * 16}\n", "a short title of 17 letters": PLUGIN + f"short_title: {'x' * 17}\n", "a number as short title": PLUGIN + "short_title: 5\n", "an empty short title": PLUGIN + "short_title: ''\n",
    "reads all": PLUGIN + "reads: all\n", "reads nothing": PLUGIN + "reads: []\n", "reads of null": PLUGIN + "reads:\n", "reads something unknown": PLUGIN + "reads: [inventory, attic]\n", "reads a text": PLUGIN + "reads: inventory\n", "reads a number": PLUGIN + "reads: [1]\n",
    "events that need panels": PLUGIN + "reads: []\nevents: [new_item, exp_gained, meso_gained, item_gained, level_up]\n", "settings as a list": PLUGIN + "settings: [a]\n", "a wrong setting": PLUGIN + "settings: {a: {type: int}, b: {type: integer, default: 1, description: B.}}\n",
    "settings of null": PLUGIN + "settings:\n", "groups as a list": PLUGIN + "groups: [a]\n", "a wrong group": PLUGIN + "groups: {a: 1, b: {description: B.}}\n", "it says that it collects": PLUGIN + "collects: true\n", "names that nobody knows": PLUGIN + "author: Hero A\nversion: 1\n",
    "Notepad's mark": "\ufeff" + PLUGIN, "Windows line ends": PLUGIN.replace("\n", "\r\n"), "a list that holds itself": "title: T\ncommand: &x [python, *x]\n", "a short title of letters beyond the first 65,536": PLUGIN + f"short_title: {'🍁' * 16}\n"}


def _sent() -> Iterator[Case]:
    state = {"picture_time": 1.0, "new_picture_time": 1.0, "values": {"level": {"value": 41, "read_at": 1.0, "visible": True}, "map": {"value": {"street": "Hidden Street", "name": "Free Market <1>", "id": None}, "read_at": 0.5, "visible": False}},
             "areas": {"exp_text": {"x": 747, "y": 737, "width": 106, "height": 12, "reason": "", "scale": 1}}, "scale": 1, "text_size": 1.0, "unread": [{"reader": "hp", "part": "digits", "code": "covered", "facts": {"digit": 2}, "place": [1, 2, 3, 4]}]}
    show = lambda at, **more: {"do": "state", "at": at, "state": state} | more  # noqa: E731
    event = lambda number, kind="level_up", **more: {"do": "event", "event": {"kind": kind, "stint": 1, "time": float(number), "sequence": number, "data": {"old": 40, "new": 41} if kind == "level_up" else {}} | more}  # noqa: E731
    click, waits = {"do": "click", "with": ["x"]}, {"wait": True}
    collect = _text('{"type": "collect", "do": "start"}')
    for name, given in {
            "from its start to its end": {"steps": [show(1.0), event(1), show(1.2), click, {"do": "input", "with": ["search", "日本 \"x\"\n🍁"]}, {"do": "page", "with": ["newest", 20]}, {"do": "hand", "with": [{"a": [1, 2.0, None]}]}, {"do": "settings", "settings": {"sw": False, "size": 1.0}}, show(1.4)]},
            "nothing before its first step": {"steps": [click, {"do": "settings", "settings": {"sw": False}}, event(1), show(1.0)]}, "only the newest state": {"steps": [show(1.0), show(1.2, **waits), show(1.4, **waits), show(1.6)]},
            "the state after everything else": {"steps": [show(1.0), show(1.2, **waits), click | waits, event(1) | waits, show(1.4)]}, "ten messages wait, and no more clicks": {"steps": [show(1.0), click | {"times": 15}, click]},
            "settings always go": {"steps": [show(1.0), click | {"times": 12} | waits, {"do": "settings", "settings": {"sw": True}}]}, "events it did not ask for": {"steps": [show(1.0), event(1, "death"), event(2), show(1.2)]},
            "one of a value": {"events": ["value_changed:level"], "steps": [show(1.0), event(1, "value_changed", data={"new": {"level": 41}, "old": {"level": 40}}), event(2, "value_changed", data={"new": {"mp": 1}, "old": {"mp": 2}}), show(1.2)]},
            "more than a hundred events wait": {"steps": [show(1.0), *(event(number) | waits for number in range(1, 121)), show(1.2, **waits), show(1.4), show(1.6)]},
            "turned off and on": {"steps": [show(1.0), {"do": "turn", "on": False}, event(1), click, show(1.2), {"do": "turn", "on": True}, event(2), show(1.4), show(1.6)]},
            "it may collect": {"collects": True, "pictures_from": "windows", "steps": [show(1.0), {"do": "line", "line": collect}]}, "it may collect, from an unknown computer": {"collects": True, "pictures_from": "linux", "steps": [show(1.0)]},
            "it may not collect": {"steps": [show(1.0), {"do": "line", "line": collect}, show(1.2)]}, "off at first": {"settings": {"started": False, "sw": True}, "steps": [show(1.0), event(1), {"do": "turn", "on": True}, show(1.2)]}}.items():
        yield _case(f"sent, {name}", "sent", **{"settings": {"started": True, "sw": True, "size": 1.5}, "events": ["level_up"], "collects": False} | given)


def plugin_protocol() -> list[Case]:
    found = [_case(f"valid, {case['name']}", "draw", message=case["message"]) for case in _shared("valid")]
    found += [_case(f"refused, {case['name']}", "draw", message=as_json(case["message"])) for case in _shared("refused")]
    found += [_case(f"limit, {name}, {'passed' if extra else 'reached'}", "draw", message=make(most + extra)) for name, (most, make) in LIMITS.items() for extra in (0, 1)]
    return [*found, *_more_drawings(), *_altered(), *_lines_written(), *(_case(f"plugin.yaml, {name}", "manifest", file=_text(text)) for name, text in MANIFESTS.items()), *_sent()]


# --- host-process ---

PICTURE = "rust/books/pictures/sent-000-sent-windows.png"
DOUBLED = "rust/books/pictures/sent-double-010-sent-windows.png"
CLICK = {"type": "click", "plugin": "market_analyzer", "id": "x"}


def _png(width: int, height: int, shade: int) -> str:
    """A PNG of one shade, in hexadecimal, not compressed, so that every computer writes the same."""
    part = lambda kind, data: len(data).to_bytes(4, "big") + kind + data + zlib.crc32(kind + data).to_bytes(4, "big")  # noqa: E731
    raw = (b"\0" + bytes([shade]) * 3 * width) * height
    return (b"\x89PNG\r\n\x1a\n" + part(b"IHDR", width.to_bytes(4, "big") + height.to_bytes(4, "big") + b"\x08\x02\0\0\0") + part(b"IDAT", zlib.compress(raw, 0)) + part(b"IEND", b"")).hex()


def _in(kind: str, content: Any = None, **more: Any) -> dict[str, Any]:
    return {"kind": kind} | ({} if content is None else {"content": content} if isinstance(content, dict) and content.keys() <= {"text", "hex"} and content else {"json": content}) | more


def _asked(ask: Any, message: Any) -> dict[str, Any]:
    return {"kind": "M", "json": {"ask": ask, "message": message}}


STEP = {"do": "step"}


def _timed(steps: list[Any]) -> list[Any]:
    return [{"at": 100.0 + number / 2} | step for number, step in enumerate(steps)]


def _settings_messages() -> list[Any]:
    said = lambda owner, name, value: _in("M", {"type": "setting", "owner": owner, "name": name, "value": value})  # noqa: E731
    return [said("market_analyzer", "good_deal_percent", value) for value in (-10, 5, -10.5, "x", None, True, 10 ** 30)] + [
        said("core", "font_set", "windows"), said("core", "font_set", "comic"), said("core", "font_set", 5), said("core", "record_moments", True), said("core", "nothing", 1), said("nobody", "started", True), said(5, "started", True), said("debugger", 5, True),
        said("debugger", "started", True), said("debugger", "started", "yes"), said("debugger", "shown", True), said("market_analyzer", "lookback_days", 3), _in("M", {"type": "setting", "owner": "core", "name": "font_set"}), _in("M", {"type": "setting"})]


def _parts(session: Any) -> Iterator[Case]:
    """What a page sends that was told where the panels are: a first whole, then only differences, in whole and in the places asked for. The interface is sent at
    normal size: of a doubled one, every second pixel of every second row (`exact`) or the mean of each four, and with a whole the true pixels of the lowest rows, as a check."""
    import cv2
    import numpy as np

    png = lambda pixels: cv2.imencode(".png", pixels)[1].tobytes()  # noqa: E731
    places = ([245, 681, 573, 39], [966, 480, 314, 98])  # as the `W` after the full-size picture names them, under the number 2
    for name, picture, doubled, exact in (("normal size", PICTURE, False, False), ("doubled", DOUBLED, True, False), ("doubled, halved in another way than it says", DOUBLED, True, True)):
        pixels = cv2.imread(str(ROOT / picture))
        first = pixels
        if doubled:
            wider = pixels.astype(np.uint16)
            first = ((wider[::2, ::2] + wider[::2, 1::2] + wider[1::2, ::2] + wider[1::2, 1::2] + 2) >> 2).astype(np.uint8)
        other = first.copy()
        other[690:700, 320:360] //= 2  # within the status bar
        inside = np.zeros(first.shape, bool)
        for left, top, width, height in places:
            inside[top:top + height, left:left + width] = True
        wide = pixels.shape[1]
        strip = png(pixels[-128:, (wide - 1584) // 2:(wide + 1584) // 2]) if doubled else b""

        def sent(number: int, new: Any, old: Any = None, asked: int | None = None, doubled: bool = doubled, exact: bool = exact) -> dict[str, Any]:
            difference = new if old is None else new - old  # modulo 256
            check = strip if old is None else b""  # noqa: B023 - used at once
            head = json.dumps({"picture": number, "on": None if old is None else zlib.crc32(np.ascontiguousarray(old)), "start": [0, 0] if doubled else None, "exact": exact, "places": asked, "strip": len(check)}).encode()
            return _in("H", {"hex": (len(head).to_bytes(4, "big") + head + png(difference if asked is None else np.where(inside, difference, 0).astype(np.uint8)) + check).hex()})  # noqa: B023

        head = json.dumps({"picture": 5}).encode()
        again = _in("R", {"hex": (len(head).to_bytes(4, "big") + head).hex()})
        steps = [{"kind": "P", "picture": picture, "head": {"picture": 1}}, STEP, sent(2, first), STEP, sent(3, other, first), STEP, sent(4, first, other, 2), STEP, sent(5, other, first, 2), STEP, sent(5, other, other, 2), STEP, again, STEP,
                 sent(6, first, first), sent(6, first, other, 2), STEP, sent(6, first), STEP, sent(7, other, first, 99), STEP]
        yield session(f"a first whole, a whole and parts, {name}", steps[:6] if exact else steps, {"less": True})


def _sessions() -> Iterator[Case]:
    session = lambda name, steps, options=None, **more: _case(name, "session", options=options or {}, steps=_timed(steps), **more)  # noqa: E731
    yield session("nothing comes", [STEP, STEP])
    yield session("pictures, one again, and a dark one", [STEP, {"kind": "P", "picture": PICTURE}, STEP, _in("R"), STEP, STEP, _in("P", {"hex": _png(30, 20, 9)}), STEP, _in("R"), STEP, {"kind": "P", "picture": PICTURE}, STEP])
    yield session("a doubled picture", [{"kind": "P", "picture": DOUBLED}, STEP, _in("R"), STEP])
    yield session("a browser's picture", [_in("B", {"browser": "Google Chrome 159 on Win32", "surface": "window", "ask": 1}), {"kind": "P", "picture": PICTURE}, STEP, STEP], {"browser": True})
    yield session("pictures that are refused", [_in("R"), _in("P", _text("GIF89a")), _in("P", _text("")), _in("P", {"hex": _png(30, 20, 9)[:60]}), _in("R"), _in("P", {"hex": _png(30, 20, 9)}), _in("R"), _in("R", _text("x")), STEP, _in("P", _text("x")), _in("R")])
    yield session("asked messages", [_asked(ask, CLICK) for ask in (0, 7, 2 ** 53 - 1, 2 ** 53, True, False, None, 5.0, -1, "5", [1], 10 ** 40)] + [_asked(4, one) for one in (None, [], 5, "x", {}, {"type": "start"}, CLICK | {"plugin": "nobody"}, {"message": 1}, CLICK)]
                  + [_in("M", {"message": CLICK}), _in("M", {"ask": 3}), _in("M", {"ask": 3, "message": CLICK, "more": 1}), _in("M", {"ask": 3, "massage": CLICK}), _asked(4, CLICK), STEP])
    nested = lambda depth: _in("M", _text('{"ask": 3, "message": ' + "[" * depth + "]" * depth + "}"))  # noqa: E731
    yield session("JSON that is not taken", [_in(kind, _text(text)) for kind in "MSBG" for text in ("", "x", "[1", "NaN", '{"ask": NaN}', '{"ask": -Infinity}', '{"ask": 1e999}', '{"ask": 1, "ask": 2}', "'x'", "\ufeff{}", "null", "[]", "5", '"x"', "{}")]
                  + [_in("M", {"hex": "fffeff"}), _in("G", {"hex": "7b22e9"}), nested(98), nested(99), nested(100), _in("M", _text('{"x": "' + "[" * 200 + '"}')), _in("M", _text('{"x": "\\"' + "[" * 200 + '"}')), _in("M", _text("]" * 5 + "[" * 104))])
    yield session("what a display does", [STEP, *(_in("M", one) for one in (
        CLICK, CLICK | {"id": ""}, CLICK | {"id": 5}, CLICK | {"id": "x" * 500}, CLICK | {"id": "x" * 501}, {"type": "click", "plugin": "market_analyzer"}, CLICK | {"plugin": 5}, CLICK | {"ask": 5}, CLICK | {"ask": 5, "message": 1},
        {"type": "input", "plugin": "market_analyzer", "id": "search", "text": "Red Potion"}, {"type": "input", "plugin": "market_analyzer", "id": "search", "text": ""}, {"type": "input", "plugin": "market_analyzer", "id": "search"}, {"type": "input", "plugin": "market_analyzer", "id": "search", "text": "x" * 501},
        {"type": "input", "plugin": "market_analyzer", "id": "search", "text": "x" * 5000}, *({"type": "page", "plugin": "market_analyzer", "id": "newest", "offset": one} for one in (0, 20, -1, 1.0, True, None, 2 ** 53 - 1, 2 ** 53)))), STEP,
        *(_in("M", {"type": "text_size", "size": size}) for size in (1.5, 0.1, 9, 0, 1000, 999.9, -1, True, "1", None)), _in("M", {"type": "text_size"}), STEP, *(_in("M", {"type": "icons", "ids": ids}) for ids in ([2000000], [], [0], [True], ["1"], 5, None, list(range(1, 501)), list(range(1, 502)))),
        _in("M", {"type": "control", "do": "shut_down"}), _in("M", {"type": 5}), _in("M", _text('{"type": "click", "plugin": "market_analyzer", "id": "\\ud83c"}')), _in("M", CLICK | {"plugin": "é" * 3000}), _asked(1, CLICK | {"plugin": "é" * 3000}), STEP])
    yield session("settings from a display", [STEP, *_settings_messages(), STEP, STEP])
    yield session("every setting's message, each with its step", [one for message in _settings_messages() for one in (message, STEP)])
    turn = lambda plugin, on: _in("M", {"type": "turn", "plugin": plugin, "on": on})  # noqa: E731
    yield session("plugins turned on and off", [STEP, turn("market_analyzer", False), STEP, turn("market_analyzer", False), STEP, turn("debugger", True), STEP, turn("debugger", False), turn("market_analyzer", True), STEP, turn("party_quester", False), turn("progression_tracker", False), turn("market_analyzer", False), STEP,
                                                turn("nobody", True), turn("debugger", 1), turn("debugger", None), STEP])
    draw = lambda plugin, line: {"do": "line", "plugin": plugin, "line": line}  # noqa: E731
    valid = {case["name"]: case["message"] for case in _shared("valid")}
    yield session("what plugins draw", [STEP, *(one for message in list(valid.values())[:8] for one in (draw("market_analyzer", _text(json.dumps(message, ensure_ascii=False))), STEP)), draw("market_analyzer", _text("?")), STEP, draw("progression_tracker", _draw_line("another")), STEP,
                                        draw("market_analyzer", _draw_line("good again")), STEP, _in("M", {"type": "turn", "plugin": "market_analyzer", "on": False}), STEP])
    yield session("pages", [_in("G", one) for one in ({"plugin": "debugger", "id": 7}, {"plugin": "market_analyzer", "id": None}, {"plugin": "progression_tracker"}, {"plugin": "party_quester", "id": {"a": [1]}}, {"plugin": "nobody", "id": 8}, {"plugin": 5, "id": 8}, {"plugin": [1], "id": 8}, {"id": 8}, {"plugin": None}, {"plugin": "../debugger", "id": 1}, {"plugin": "core", "id": 1})]
                  + [_in("G", _text('{"plugin": "debugger", "id": "\\ud83c"}')), _in("G", _text('{"plugin": "debugger", "id": 1' + "0" * 400 + "}"))])
    yield session("checking, then Start", [STEP, {"kind": "P", "picture": PICTURE}, STEP, _in("M", CLICK), turn("debugger", True), STEP, _in("S", {}), _in("S", {"ask": "x"}), _in("S", {"ask": 1, "more": 1}), _in("S", {"ask": 1}), STEP, _in("S", {"ask": 2}), STEP], {"checking": True})
    yield session("Start without checking", [_in("S", {"ask": 1}), STEP])
    yield session("what the share page says", [_in("B", one) for one in ({"browser": "Safari 19 on MacIntel", "surface": "window", "ask": 0}, {"browser": "x" * 5000, "ask": 1}, {"browser": 5, "ask": 2}, {"browser": None}, {}, {"ask": True}, {"surface": 5}, [1], None, {"browser": "Chrome on Linux", "extra": 1, "ask": 3})] + [STEP], {"browser": True})
    head = {"picture": 1, "on": None, "start": None, "exact": False, "places": None, "strip": 0}
    difference = lambda at, png="", **more: _in("H", {"hex": (len(text := json.dumps(head | {"picture": at} | more).encode()).to_bytes(4, "big") + text).hex() + png})  # noqa: E731
    small = _png(30, 20, 9)
    numbered = lambda number, png=small: _in("P", {"hex": (len(text := json.dumps({"picture": number}).encode()).to_bytes(4, "big") + text).hex() + png})  # noqa: E731
    again = lambda number, rest="": _in("R", {"hex": (len(text := json.dumps({"picture": number}).encode()).to_bytes(4, "big") + text).hex() + rest})  # noqa: E731
    yield session("only what changed", [STEP, numbered(1), STEP, again(1), STEP, again(2), again(1), numbered(3), STEP, again(3, "00"), numbered(3), difference(4, small), STEP, difference(5, small, on=0), difference(6, small), difference(6, small, on=zlib.crc32(bytes([9]) * 1800)), STEP, again(6), STEP], {"less": True})
    yield session("only what changed, of the game", [{"kind": "P", "picture": PICTURE, "head": {"picture": 1}}, STEP, STEP, again(1), STEP, {"kind": "P", "picture": DOUBLED, "head": {"picture": 2}}, STEP, STEP], {"less": True})
    yield from _parts(session)
    yield session("differences that are refused", [difference(1, small, **one) for one in ({"on": "x"}, {"on": -1}, {"on": 2 ** 32}, {"start": [0, 2]}, {"start": [0]}, {"start": 1}, {"exact": True}, {"exact": 1}, {"places": 1}, {"places": 0, "on": 1}, {"strip": 1}, {"strip": -1}, {"strip": 10 ** 6, "start": [0, 0]}, {"more": 1}, {"start": [0, 0]}, {"start": [0, 0], "exact": True, "strip": 5})]
                  + [difference(one, small) for one in (-1, 1.5, None, True, 2 ** 53, "1")] + [_in("H"), _in("H", {"hex": "00000000"}), _in("H", {"hex": "ffffffff7b7d"}), _in("H", {"hex": "000000027b7d"}), _in("H", {"hex": "0000000178"}), difference(1), difference(1, small[:-8]), difference(1, small + "00"), difference(1, "ff" + small[2:]), _in("P", {"hex": small}), _in("R")], {"less": True})
    for name, step in {"H without --less": _in("H", _text("x")), "an unknown kind": _in("X"), "a kind that is no letter": {"raw": {"hex": "00000001ff"}}, "no kind": {"raw": {"hex": "00000000"}}, "too large": {"raw": {"hex": "0640000050"}}, "one byte above the largest": {"raw": {"hex": "0400000150"}},
                       "cut in its length": {"raw": {"hex": "0000"}}, "cut in its content": {"raw": {"hex": "000000104d7b"}}, "cut after its length": {"raw": {"hex": "00000010"}}, "a lower-case kind": _in("m", CLICK)}.items():
        yield session(f"it ends: {name}", [_in("M", CLICK), step])
    yield session("a kind without content", [{"raw": {"hex": "000000014d"}}, {"raw": {"hex": "0000000147"}}, {"raw": {"hex": "0000000142"}}, {"raw": {"hex": "0000000153"}}, {"raw": {"hex": "0000000150"}}])
    old = {"core.yaml": _text((OLD / "0.1.0/core.yaml").read_text(encoding="utf-8")), **{f"plugins/{path.name}": _text(path.read_text(encoding="utf-8")) for path in sorted((OLD / "0.1.0/plugins").iterdir())}}
    yield session("settings of 0.1.0 are there", [STEP, _in("M", {"type": "setting", "owner": "core", "name": "font_set", "value": "windows"}), STEP], settings=old)
    changed = {"core.yaml": _text("text_size: 1.7\nfont_set: comic\n"), "plugins/market_analyzer.yaml": _text("shown: no\nstarted: yes\ngood_deal_percent: 99999\nlookback_days: 7\n"), "plugins/debugger.yaml": _text("count: [\n"), "plugins/progression_tracker.yaml": _text("started: false\nshown: 0.5\n")}
    yield session("strange settings are there", [STEP, STEP, _in("M", {"type": "setting", "owner": "debugger", "name": "started", "value": True}), STEP, *[{"at": 200.0} | STEP]], settings=changed)


def host_process() -> list[Case]:
    found = list(_sessions())
    page, wrong = _in("G", {"plugin": "debugger", "id": 1}), _in("M", CLICK | {"plugin": "nobody"})
    for name, arguments, given in (
            ("its input closes at once", ["--checking"], []), ("a few answers, then its input closes", ["--checking"], [page, wrong, _asked(1, CLICK), _in("P", _text("x"))]), ("with its plugins", [], [page, _asked(1, CLICK)]),
            ("Start, twice", ["--checking"], [_in("S", {"ask": 1}), _in("S", {"ask": 2})]), ("only what changed", ["--checking", "--less"], [_in("R"), _in("H")]), ("an unknown kind, and nothing after it", ["--checking"], [_in("X"), page]), ("a cut message", ["--checking"], [page, {"raw": {"hex": "000000104d7b"}}]),
            ("a message too large", ["--checking"], [{"raw": {"hex": "0640000050"}}]), ("an unknown argument", ["--faster"], []), ("a log's size that is too small", ["--checking", "--log-file-kb", "9"], []), ("a log's size that is no number", ["--checking", "--log-files-kept", "three"], []),
            ("sizes for its logs", ["--checking", "--browser", "--log-file-kb", "10", "--log-files-kept", "0"], [page])):
        found.append(_case(f"program: {name}", "program", arguments=arguments, input=given))
    return found


CASES = {"settings": settings, "plugin-protocol": plugin_protocol, "host-process": host_process}
