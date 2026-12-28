"""Writes Python's answers for the settings, the plugins and their processes. The Rust host then has to give the same.

    python tools/answers_host_plugins.py write           answers the cases of rust/books/host-plugins.jsonl.gz anew
    python tools/answers_host_plugins.py add <file>      puts the cases of a file into that book: of answers_host_harvest.py, or made up by `random`
    python tools/answers_host_plugins.py check           says whether Python still gives the answers of that book, and writes nothing
    python tools/answers_host_plugins.py random <count> [--seed 1] [--to <file>]   made-up cases in great number, for a book outside the repository

A line is `{"function": <name>, "case": <what it is about>, "arguments": {…}, "answer": …}`. `leafpeek-dev plugins <book>` compares.

How a value from YAML stands in the book: null, true and a text as they are; `{"whole": "12"}`, `{"f64": <bits>}`, `{"date": …}`, `{"time": …}`; a list as
`{"list": <its number>, "of": […]}` and a mapping as `{"map": <its number>, "of": [[name, value], …]}`, numbered as they are met, and `{"again": <number>}`
for one that was met before. Half a letter, which Rust's texts cannot hold, becomes U+FFFD.
A file's content is a text, or `{"hex": …}` when it is no UTF-8.
What PyYAML reads and Rust refuses on purpose (rust/yaml/src/lib.rs) stands as an error named NotRead, and what it does
otherwise with an empty or damaged settings file as Rust does it (answers_host_wanted.py)."""

from __future__ import annotations

import argparse
import contextlib
import dataclasses
import datetime
import gzip
import json
import random
import re
import struct
import sys
import tempfile
from collections.abc import Iterable, Iterator
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(Path(__file__).resolve().parent)]  # this tree's LeafPeek, and the tools beside this file

import yaml  # noqa: E402

import answers_host_running as plugins  # noqa: E402
from answers_host_wanted import as_in_rust  # noqa: E402
import leafpeek  # noqa: E402
from leafpeek import platform  # noqa: E402
from leafpeek.host import settings  # noqa: E402

BOOK = ROOT / "rust" / "books" / "host-plugins.jsonl.gz"
FORMAT = 1
Case = tuple[str, str, dict[str, Any]]  # the function, what the case is about, the arguments


class NotRead(yaml.YAMLError):
    """What PyYAML reads and Rust refuses on purpose."""


TAGS = ("!!str", "!!int", "!!float", "!!bool", "!!null")


class Loader(yaml.SafeLoader):
    """PyYAML's, but for what `rust/yaml/src/lib.rs` lists: it stops at other tags than TAGS, at %TAG and at a merging name; whole pairs of codes are
    their letter and halves are U+FFFD; and what ends PyYAML with an error of its own is a ValueError."""

    def fetch_tag(self) -> None:
        length = 0
        while self.peek(length) not in "\0 \t\r\n\x85\u2028\u2029":
            length += 1
        if self.prefix(length) not in TAGS or self.peek(length) == "\t":
            raise NotRead
        super().fetch_tag()

    def scan_tag_directive_value(self, start_mark: Any) -> Any:
        raise NotRead

    def construct_scalar(self, node: yaml.Node) -> str:
        return text(super().construct_scalar(node))

    def construct_yaml_bool(self, node: yaml.Node) -> Any:
        try:
            return super().construct_yaml_bool(node)
        except KeyError:
            raise ValueError(f"{self.construct_scalar(node)!r} is neither true nor false") from None

    def _number(self, node: yaml.Node, read: Any) -> Any:
        try:
            return read(node)
        except IndexError:
            raise ValueError(f"{self.construct_scalar(node)!r} is no number") from None
        except OverflowError as error:  # a fraction in very many sixtieths
            raise ValueError(str(error)) from None

    def construct_yaml_int(self, node: yaml.Node) -> Any:
        return self._number(node, super().construct_yaml_int)

    def construct_yaml_float(self, node: yaml.Node) -> Any:
        return self._number(node, super().construct_yaml_float)

    def flatten_mapping(self, node: yaml.MappingNode) -> None:
        if any(name.tag == "tag:yaml.org,2002:merge" for name, _ in node.value):
            raise NotRead
        super().flatten_mapping(node)


for _tag in ("bool", "int", "float"):
    Loader.add_constructor(f"tag:yaml.org,2002:{_tag}", getattr(Loader, f"construct_yaml_{_tag}"))


def text(value: str) -> str:
    """The text as Rust can hold it."""
    return re.sub("[\ud800-\udbff][\udc00-\udfff]|[\ud800-\udfff]", lambda found: found[0].encode("utf-16", "surrogatepass").decode("utf-16") if len(found[0]) == 2 else "\ufffd", value)


def held(value: Any, seen: dict[int, int]) -> Any:
    """A value from YAML as the book holds it."""
    if value is None or isinstance(value, bool):
        return value
    if isinstance(value, str):
        return text(value)
    if isinstance(value, int):
        try:
            return {"whole": str(value)}
        except ValueError:  # more digits than Python writes
            return {"whole": "too long"}
    if isinstance(value, float):
        return {"f64": struct.pack(">d", value).hex() if value == value else "nan"}
    if isinstance(value, datetime.datetime):
        return {"time": str(value)}
    if isinstance(value, datetime.date):
        return {"date": str(value)}
    if id(value) in seen:
        return {"again": seen[id(value)]}
    number = seen[id(value)] = len(seen)
    if isinstance(value, dict):
        return {"map": number, "of": [[held(name, seen), held(one, seen)] for name, one in value.items()]}
    return {"list": number, "of": [held(one, seen) for one in value]}


def error(problem: Exception) -> dict[str, Any]:
    if isinstance(problem, (NotRead, RecursionError)):
        return {"error": type(problem).__name__}
    mark = getattr(problem, "problem_mark", None)
    return {"error": type(problem).__name__, "text": text(str(problem)), "problem": getattr(problem, "problem", None), "line": None if mark is None else mark.line}


def yaml_round(arguments: dict[str, Any]) -> Any:
    """What a text holds, and how it is written again."""
    try:
        value = yaml.load(arguments["text"], Loader)
    except (yaml.YAMLError, ValueError, RecursionError, OverflowError) as problem:
        return error(problem)
    answer = {"holds": held(value, {})}
    try:
        answer["written"] = yaml.safe_dump(value, allow_unicode=True, default_flow_style=False, sort_keys=False, width=arguments["width"])
    except (yaml.YAMLError, ValueError) as problem:
        answer["written"] = {"error": type(problem).__name__}
    return answer


def content(data: bytes) -> Any:
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return {"hex": data.hex()}


def of_content(given: Any) -> bytes:
    return given.encode("utf-8") if isinstance(given, str) else bytes.fromhex(given["hex"])


def plain(value: Any) -> Any:
    return held(value, {})


def one_setting(one: settings.Setting) -> dict[str, Any]:
    return {**{name: plain(getattr(one, name)) for name in ("name", "type", "default", "description", "minimum", "maximum", "restart", "local")}, "allowed": one.allowed(), "comment": one.comment()}


def declared(arguments: dict[str, Any]) -> Any:
    """What a block of declarations gives."""
    found, problems = settings.declarations(yaml.safe_load(arguments["text"]), "tester", arguments["core"])
    return {"found": [one_setting(one) for one in found], "problems": problems}


def grouped(arguments: dict[str, Any]) -> Any:
    found, problems = settings.groups(yaml.safe_load(arguments["text"]), "tester")
    return {"found": [[one.name, one.description, one.shown] for one in found], "problems": list(problems)}


def excerpted(arguments: dict[str, Any]) -> Any:
    return settings.excerpt(yaml.safe_load(arguments["text"]))


def parsed(arguments: dict[str, Any]) -> Any:
    found, why = settings.parse(of_content(arguments["content"]))
    return why if found is None else plain(found)


class At(datetime.datetime):
    """The time of day in the names of copies."""

    @classmethod
    def now(cls, tz: Any = None) -> datetime.datetime:
        return datetime.datetime(2026, 12, 27, 17, 45, 0)


def file_steps(arguments: dict[str, Any]) -> Any:
    """What a settings file does, step by step, while other programs change it, hold it and refuse it. The steps are in `random_steps`."""
    declared = settings.declarations(yaml.safe_load(arguments["settings"]), "tester", core=True)[0]
    declared = [dataclasses.replace(one, automatic=one.name in arguments["automatic"]) for one in declared]
    if arguments["on"] is not None:
        declared = settings.for_plugin(arguments["on"], declared)
    state: dict[str, Any] = {"held": 0, "refused": False, "stuck": 0, "unmovable": False, "unwritable": False, "at_pause": [], "at_write": []}
    answers, pauses, told = [], [], {}
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "settings" / "one.yaml"
        real_read, real_write = Path.read_bytes, Path.write_bytes

        def put(given: Any) -> None:
            if given is None:
                path.unlink(missing_ok=True)
            else:
                path.parent.mkdir(exist_ok=True)
                real_write(path, of_content(given))

        def read(self: Path) -> bytes:
            if self == path and path.exists() and (state["held"] or state["refused"]):
                state["held"] = max(0, state["held"] - 1)
                raise PermissionError("refused")
            return real_read(self)

        def write(self: Path, data: bytes) -> int:
            if state["unwritable"]:
                raise PermissionError("the disk is full")
            if state["at_write"]:
                put(state["at_write"].pop(0))
            return real_write(self, data)

        def replace(source: Path, target: Path) -> None:
            if state["stuck"]:
                state["stuck"] -= 1
                raise PermissionError("in use")
            source.replace(target)

        def move(source: Path, target: Path) -> None:
            if state["unmovable"]:
                raise PermissionError("stays")
            moved(source, target)

        def pause(seconds: float) -> None:
            pauses.append(seconds)
            if state["at_pause"]:
                put(state["at_pause"].pop(0))

        moved = settings._move
        with plugins.put_in(Path, "read_bytes", read), plugins.put_in(Path, "write_bytes", write), plugins.put_in(settings, "_move", move), plugins.put_in(settings, "datetime", At), plugins.put_in(settings.time, "sleep", pause), \
                plugins.put_in(platform, "may_not_read", lambda path, last: state["refused"]), as_in_rust():
            file = settings.File(path, "settings/one.yaml", "one", declared, replace, pause, turned_off_once=arguments["turned_off_once"])
            for step in arguments["steps"]:
                what, given = step[0], step[1:]
                changed: dict[str, Any] = {}
                problems: list[str] = []
                if what == "file":
                    put(given[0])
                elif what == "state":
                    state[given[0]] = list(given[1]) if isinstance(given[1], list) else given[1]
                elif what == "open":
                    problems = file.open(given[0])
                elif what == "check":
                    changed, problems = file.check(given[0])
                elif what == "set":
                    changed, problems = file.set(given[0], file.by_name[given[0]].fit(yaml.safe_load(given[1]))[1])
                elif what == "finish":
                    problems = file.finish()
                else:
                    changed = {name: value for name, value in settings.read_values(path).items() if not isinstance(value, (dict, list, datetime.date)) and value is not None and isinstance(name, str)} \
                        if not state["held"] else {}
                now = {one.name: content(real_read(one)) for one in sorted(path.parent.iterdir())} if path.parent.exists() else {}
                answers.append({"changed": plain(changed)["of"], "problems": problems, "values": plain(file.values)["of"], "unsaved": sorted(file.unsaved), "waits": file.waits, "held_back": file.held_back,
                                "undeclared": plain({name: value for name in ("old", "a") if isinstance(value := file.undeclared.get(name), (bool, int, float, str))})["of"],
                                "pauses": [str(one) for one in pauses], "files": "as before" if now == told else now})
                told = now
                pauses.clear()
    return answers


FUNCTIONS = {"yaml": yaml_round, "declarations": declared, "groups": grouped, "excerpt": excerpted, "parse": parsed, "file": file_steps,
             "manifests": lambda arguments: plugins.manifests(arguments, of_content), "drawing": plugins.drawing, "plugins": plugins.running}


# Made-up cases

SCALARS = ("a", "on", "Yes", "no", "null", "~", "1", "0", "-0", "010", "08", "0x1F", "0b101", "1_000", "1:30", "-1:30:59", "1:60", "1.5", "1.", ".5", "-.5", "+.5", "1e3", "1.0e+3", "1.5e3",
           "1:30.5", ".inf", "-.INF", ".nan", "=", "<<", "2026-12-27", "2026-1-2", "2026-12-27 01:02:03", "2026-12-27T1:02:03.5+05:30", "2026-12-27 01:02:03Z", "2026-12-27 01:02:03 -5", "2026-02-30",
           "é", "名前", "😀", "a b", "a  b", " a", "a ", "a: b", "a:b", "a #b", "a#b", "'", '"', "it's", '"q"', "-", "- a", "?", "? a", ":", "...", "---", "--- a", "%a", "@a", "`a", "!a", "&a", "*a",
           "|", ">", "{", "}", "[", "]", ",", "", "\\", "\t", "a\tb", "a\nb", "a\n\nb", "\n", "a\n", "a \nb", "a\n b", "\r", "\x07", "\x85", "a\u2028b", "\ufeff", "\xa0", "word " * 30, "x" * 130, "1" * 25,
           "very long text with 'quotes' and: signs " * 4, "é " * 60, "\U0010ffff", "\ufffe")
PIECES = ("- ", "-", "? ", ": ", ":", "\n", "\n  ", "\n    ", "\n- ", " ", "  ", "#c", " # c\n", "[", "]", "{", "}", ", ", ",", "'", '"', "&a ", "&b ", "*a", "*b", "|\n", ">\n", "|-\n  ", ">+\n  ", "|2\n",
          "|1-\n", "---\n", "--- ", "...\n", "%YAML 1.1\n", "%YAML 1.1\n--- ", "%YAML 2.0\n", "%YAML 1", "%X y\n", "%TAG ! x\n", "!!str ", "!!int ", "!!float ", "!!bool ", "!!null ", "!!set ", "! ", "=: ", "08", "0o17", "maybe", '"\\ud83c\\udf41"', '"\\ud83c"', "\\udf41", "\\U0001f341", "a", "b: ", "a: ", "a:\n", "1", "yes", "x y", "\t", "\\n", "\\x41", "\\u00e9", "\\", "\r\n", "\x85", "\u2028", "\ufeff", "é", "<<: ", "''", "0")


def value(chance: random.Random, depth: int, made: list[Any]) -> Any:
    kind = chance.random()
    if made and kind < 0.08:
        return chance.choice(made)
    if depth == 0 or kind < 0.5:
        return chance.choice((chance.choice(SCALARS), chance.choice(SCALARS), "".join(chance.choices("ab '\"\n:#-é\\ ", k=chance.randrange(12))), chance.randrange(-10**9, 10**9), chance.uniform(-1e6, 1e6),
                              chance.random() * 10.0 ** chance.randrange(-320, 308), None, True, False, datetime.date(2026, 1, chance.randrange(1, 29)),
                              datetime.datetime(2026, 1, 2, 3, 4, 5, chance.choice((0, 1200)), chance.choice((None, datetime.UTC)))))
    found: Any = [] if chance.random() < 0.5 else {}
    made.append(found)
    for _ in range(chance.randrange(5)):
        if isinstance(found, list):
            found.append(value(chance, depth - 1, made))
        else:
            found[value(chance, 0, [])] = value(chance, depth - 1, made)
    return found


def changed(chance: random.Random, one: str) -> str:
    """The text with a few pieces put in, taken out or doubled."""
    for _ in range(chance.randrange(1, 4)):
        start = chance.randrange(len(one) + 1)
        end = min(len(one), start + chance.randrange(4))
        one = one[:start] + chance.choice((chance.choice(PIECES), chance.choice(SCALARS), "", one[start:end] * 2)) + one[end:]
    return one


def random_yaml(chance: random.Random, files: list[str]) -> Case:
    way = chance.randrange(5)
    if way == 0:
        given = "".join(chance.choices(PIECES, k=chance.randrange(1, 14)))
    elif way == 1:
        lines = chance.choice(files).splitlines(keepends=True)
        start = chance.randrange(len(lines))
        given = changed(chance, "".join(lines[start:start + chance.randrange(1, 12)]))
    elif way == 2:
        given = chance.choice(("{}", "- {}", "a: {}", "{}: 1", "[{}, 2]", "{{a: {}}}", "'{}'", '"{}"', "|\n  {}", ">-\n  {}")).format(chance.choice(SCALARS))
    else:
        given = yaml.safe_dump(value(chance, 4, []), allow_unicode=chance.random() < 0.8, default_flow_style=chance.choice((False, True, None)), sort_keys=False, width=chance.choice((20, 80, 1_000_000)),
                               default_style=chance.choice((None, None, "'", '"', "|", ">")), indent=chance.choice((2, 4)))
        if way == 4:
            given = changed(chance, given)
    return "yaml", "random", {"text": given, "width": chance.choice((20, 80, 1_000_000))}


DECLARED = """rows: {type: integer, default: 7, minimum: 1, maximum: 30, description: Rows shown.}
scale: {type: number, default: 1.5, minimum: 0.5, description: How large.}
enabled: {type: boolean, default: true, description: Whether it works.}
greeting: {type: text, default: '', description: What it says.}
folder: {type: text, default: a folder, description: Where it lies., restart: true}
"""
VALUES = {"rows": ("1", "7", "30", "12"), "scale": ("0.5", "2", "0.7934999999999999", "1.23456789012345", "0.1", "0.6", "1.0e+20", "123456789012.5", "123456789013.5"), "enabled": ("true", "false"),
          "greeting": ("hi", "''", "'on'", "'a: b'", '"two\\nlines"', "é"), "folder": ("auto", "/a b", "'1'"), "started": ("true", "false")}
OF_FILE = ("rows: 7", "rows: 99", "rows: 7.0", "rows: on", "rows: 0x1F", "rows: 12", "rows: auto", "scale: 2", "scale: 1e3", "scale: .inf", "scale: 0.25", "scale: 1.5", "enabled: yes", "enabled: 'yes'", "enabled: 1",
           "greeting: no", "greeting: hello", "greeting: ''", "greeting: 2026-12-27", "greeting: [1, {a: 2026-12-27, 2026-12-27: 1}]", "folder: auto", "folder: /x", "folder:", "started: true", "started: false",
           "started: on", "started : TRUE", "'started': true", "old: 5", "old: [&x [1], *x]", "a: 'text'", "1: one", "# my comment", "rows: 5\nrows: 6", "bad: [", "a: b: c", "\t", "old: 0.1", "started: maybe")


def one_file(chance: random.Random) -> Any:
    kind = chance.random()
    if kind < 0.06:
        return None
    if kind < 0.12:
        return chance.choice(("", "\ufeffrows: 3\n", {"hex": "ff00"}, "null", "[1]", "text", "rows: " + "9" * 4301, "rows: 0x" + "f" * 4000, "a: " + "[" * 100 + "]" * 100, "a: " + "[" * 99 + "]" * 99, "a: &a [*a]"))
    lines = chance.sample(OF_FILE, chance.randrange(1, 7))
    if chance.random() < 0.4:
        default = chance.choice(("true", "true", "false"))
        lines = [f"# Whether LeafPeek starts this plugin. (true or false; default: {default})", chance.choice(("started: true", "started: true", "started: false", "started:   on", "started: 'true'", "started: {a: 1}")),
                 *[line for line in lines if "started" not in line]]
    if chance.random() < 0.3:
        lines = [*lines, "rows: 5", "scale: 1.0", "enabled: false", "greeting: x", "folder: y"]
    return chance.choice(("\n", "\n", "\r\n")).join([*lines, ""])


def random_steps(chance: random.Random) -> Case:
    """A file's life. Steps: `file` another program writes it (null: deletes it), `state` how it is refused from now on (for so many reads, writes or pauses), the others are the calls of `File`."""
    on = chance.choice((None, True, False, False))
    names = [name for name in VALUES if name != "started" or on is not None]
    steps: list[list[Any]] = [["file", one_file(chance)]] if chance.random() < 0.8 else []
    if chance.random() < 0.2:
        steps.append(["state", "held", chance.choice((1, 3, 6, 20))])
    now = 0.0
    steps.append(["open", chance.choice((1, 6, 6))])
    for _ in range(chance.randrange(1, 9)):
        kind = chance.random()
        if kind < 0.25:
            steps.append(["file", one_file(chance)])
        elif kind < 0.45:
            steps.append(["state", *chance.choice((("held", 1), ("held", 5), ("held", 7), ("held", 40), ("held", 0), ("refused", True), ("refused", False), ("stuck", 1), ("stuck", 3), ("stuck", 0), ("unmovable", True), ("unmovable", False),
                                                   ("unwritable", True), ("unwritable", False)))])
        elif kind < 0.5:
            steps.append(["state", chance.choice(("at_pause", "at_write")), [one_file(chance)]])
        elif kind < 0.75:
            name = chance.choice(names)
            steps.append(["set", name, chance.choice([value for value in VALUES[name] if value != "0.1"])])
        elif kind < 0.8:
            steps.append(["values"])
        for _ in range(chance.choice((0, 1, 2, 2))):
            now += chance.choice((0.5, 1.0, 1.0, 1.5))
            steps.append(["check", now])
    steps.append(["finish"])
    return "file", "random", {"settings": DECLARED, "on": on, "automatic": chance.choice(([], ["folder"])), "turned_off_once": on is False and chance.random() < 0.7, "steps": steps}


ENTRIES = ("type: integer", "type: number", "type: text", "type: boolean", "type: choice", "type: [a]", "default: 5", "default: 1.5", "default: true", "default: ''", "default: x", "default: [1, 2]", "default: 2026-12-27",
           "minimum: 1", "minimum: 9.5", "minimum: -1.0", "minimum: x", "maximum: 5", "maximum: 9.5", "maximum: 1e+20", "maximum: .inf", "maximum: 0x" + "f" * 400, "maximum: 0x" + "f" * 4000, "description: Some.",
           "description: ' Some. '", "description: 'a\n\n  b'", "description: ''", "description: 5", "description: " + "x" * 120, "description: " + "x" * 121, "description: " + "x" * 200, "description: " + "x" * 201,
           "restart: true", "restart: 1", "local: true", "local: no", "longest: 3", "on: 1", "2026-12-27: 1", "1.5: 1", "null: 2", "shown: false", "shown: 1", "default: " + "[" * 99 + "]" * 99, "default: " + "[" * 98 + "]" * 98)
NAMES = ("rows", "scale", "a_1", "1a", "on", "'on'", "Y", "'Null'", "started", "shown", "x" * 40, "x" * 41, "1", "0", "1.0", "~", "2026-12-27", "é", "'a b'", "A", "''", "a-b", "0x" + "f" * 4000, "_a", "2.5")


def random_declared(chance: random.Random) -> Case:
    while True:
        found = declared_once(chance)
        with contextlib.suppress(yaml.YAMLError):
            yaml.safe_load(found[2]["text"])
            return found


def declared_once(chance: random.Random) -> Case:
    lines = []
    for name in chance.sample(NAMES, chance.randrange(1, 5)) if chance.random() < 0.8 else [f"n{number}" for number in range(10)]:
        found = [] if chance.random() < 0.3 else ["type: integer", "default: 5", "description: Some."]
        found = [one for one in found if chance.random() < 0.9] + chance.sample(ENTRIES, chance.choice((0, 0, 1, 1, 2, 3)))
        lines.append(("? " + name + "\n:" if len(name) > 1000 else f"{name}:") + ("\n  " + "\n  ".join(found) if found else chance.choice((" 5", " []", " {}", ""))))
    whole = "\n".join(lines) if chance.random() < 0.95 else chance.choice(("[]", "[1]", "0", "5", "''", "a", "null", "false", "0.0", "2026-12-27"))
    if chance.random() < 0.3:
        return "groups", "random", {"text": whole.replace("  type: integer\n", "").replace("  default: 5\n", "")}
    return "declarations", "random", {"text": whole, "core": chance.random() < 0.5}


def random_excerpt(chance: random.Random) -> Case:
    one: list[Any] = []
    return "excerpt", "random", {"text": yaml.safe_dump(value(chance, chance.randrange(5), one), allow_unicode=True)}


def random_cases(count: int, seed: int, kinds: list[str]) -> Iterator[Case]:
    chance = random.Random(seed)
    files = [path.read_text("utf-8") for path in [ROOT / "leafpeek" / "host" / "settings.yaml", ROOT / "leafpeek" / "reasons.yaml", *sorted((ROOT / "leafpeek" / "plugins").glob("*/plugin.yaml"))]]
    ways = {"yaml": lambda: random_yaml(chance, files), "declared": lambda: random_declared(chance), "excerpt": lambda: random_excerpt(chance), "file": lambda: random_steps(chance),
            "manifests": lambda: plugins.random_manifests(chance), "drawing": lambda: plugins.random_drawing(chance), "plugins": lambda: plugins.random_running(chance)}
    for _ in range(count):
        yield ways[chance.choice(kinds)]()


def read(file: Path) -> str:
    data = file.read_bytes()
    return (gzip.decompress(data) if file.suffix == ".gz" else data).decode("utf-8")


def cases(file: Path) -> Iterator[Case]:
    """The cases of a book, or of a file that `answers_host_harvest.py` wrote: the book is its own list of what is asked."""
    for line in filter(None, read(file).split("\n")):  # not `splitlines`, which also ends a line at U+2028
        one = json.loads(line)
        if "function" in one:
            yield one["function"], one["case"], one["arguments"]


def each_once(found: Iterable[Case]) -> Iterator[Case]:
    seen = set()
    for one in found:
        text = json.dumps([one[0], one[2]])
        if text not in seen:
            seen.add(text)
            yield one


def lines(found: Iterable[Case]) -> Iterator[str]:
    yield json.dumps({"book": "host-plugins", "format": FORMAT, "leafpeek": leafpeek.__version__, "pyyaml": yaml.__version__}) + "\n"
    for function, case, arguments in found:
        whole = {"function": function, "case": case, "arguments": arguments, "answer": FUNCTIONS[function](arguments)}
        line = json.dumps(whole, ensure_ascii=False, separators=(",", ":"))
        if any("\ud800" <= letter <= "\udfff" for letter in line):  # half letters cannot be written as they are
            line = json.dumps(whole, separators=(",", ":"))
        yield line + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("what", choices=("write", "check", "random", "add"))
    parser.add_argument("count", nargs="?", default="10000", help="how many; for `add` the file with the cases")
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--to", type=Path)
    parser.add_argument("--kinds", default="yaml,declared,excerpt,file,manifests,drawing,plugins")
    given = parser.parse_args()
    if given.what == "random":
        if given.to is None:
            parser.error("random needs --to")
        with given.to.open("w", encoding="utf-8", newline="\n") as file:
            file.writelines(lines(random_cases(int(given.count), given.seed, given.kinds.split(","))))
        return 0
    before = read(BOOK) if BOOK.exists() else ""
    known = list(cases(BOOK)) if before else []
    if given.what == "add":
        known = list(each_once([*known, *cases(Path(given.count))]))
    now = "".join(lines(known))
    if given.what in ("write", "add"):
        BOOK.write_bytes(gzip.compress(now.encode("utf-8"), 9, mtime=0))
        return 0
    same = before == now
    print("Python still answers so." if same else "Python answers otherwise now.")
    return 0 if same else 1


if __name__ == "__main__":
    sys.exit(main())
