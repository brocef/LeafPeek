"""Writes Python's answers for the settings, the plugins and their processes. The Rust host then has to give the same.

    python tools/answers_host_plugins.py write           writes rust/books/host-plugins.jsonl
    python tools/answers_host_plugins.py check           says whether Python still gives the answers of that book, and writes nothing
    python tools/answers_host_plugins.py random <count> [--seed 1] [--to <file>]   made-up cases in great number, for a book outside the repository

A line is `{"function": <name>, "case": <what it is about>, "arguments": {…}, "answer": …}`. `leafpeek-dev plugins <book>` compares.

How a value from YAML stands in the book: null, true and a text as they are; `{"whole": "12"}`, `{"f64": <bits>}`, `{"date": …}`, `{"time": …}`; a list as
`{"list": <its number>, "of": […]}` and a mapping as `{"map": <its number>, "of": [[name, value], …]}`, numbered as they are met, and `{"again": <number>}`
for one that was met before. Half a letter, which Rust's texts cannot hold, becomes U+FFFD.
What PyYAML reads and Rust refuses on purpose (rust/yaml/src/lib.rs) stands as an error named NotRead."""

from __future__ import annotations

import argparse
import datetime
import json
import random
import struct
import sys
from collections.abc import Iterable, Iterator
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(Path(__file__).resolve().parent)]  # this tree's LeafPeek, and the tools beside this file

import yaml  # noqa: E402

import leafpeek  # noqa: E402

BOOK = ROOT / "rust" / "books" / "host-plugins.jsonl"
FORMAT = 1
Case = tuple[str, str, dict[str, Any]]  # the function, what the case is about, the arguments


class NotRead(yaml.YAMLError):
    """What PyYAML reads and Rust refuses on purpose."""


class Loader(yaml.SafeLoader):
    """PyYAML's, but that it stops where Rust does: at a tag, a directive and a merging name."""

    def fetch_tag(self) -> None:
        raise NotRead

    def fetch_directive(self) -> None:
        raise NotRead

    def flatten_mapping(self, node: yaml.MappingNode) -> None:
        if any(name.tag == "tag:yaml.org,2002:merge" for name, _ in node.value):
            raise NotRead
        super().flatten_mapping(node)


def text(value: str) -> str:
    return "".join("\ufffd" if "\ud800" <= letter <= "\udfff" else letter for letter in value)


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
    if "\\u" not in arguments["text"] and "\\U" not in arguments["text"]:  # half letters are written in another way
        try:
            answer["written"] = yaml.safe_dump(value, allow_unicode=True, default_flow_style=False, sort_keys=False, width=arguments["width"])
        except (yaml.YAMLError, ValueError) as problem:
            answer["written"] = {"error": type(problem).__name__}
    return answer


FUNCTIONS = {"yaml": yaml_round}


# Made-up cases

SCALARS = ("a", "on", "Yes", "no", "null", "~", "1", "0", "-0", "010", "08", "0x1F", "0b101", "1_000", "1:30", "-1:30:59", "1:60", "1.5", "1.", ".5", "-.5", "+.5", "1e3", "1.0e+3", "1.5e3",
           "1:30.5", ".inf", "-.INF", ".nan", "=", "<<", "2026-12-27", "2026-1-2", "2026-12-27 01:02:03", "2026-12-27T1:02:03.5+05:30", "2026-12-27 01:02:03Z", "2026-12-27 01:02:03 -5", "2026-02-30",
           "é", "名前", "😀", "a b", "a  b", " a", "a ", "a: b", "a:b", "a #b", "a#b", "'", '"', "it's", '"q"', "-", "- a", "?", "? a", ":", "...", "---", "--- a", "%a", "@a", "`a", "!a", "&a", "*a",
           "|", ">", "{", "}", "[", "]", ",", "", "\\", "\t", "a\tb", "a\nb", "a\n\nb", "\n", "a\n", "a \nb", "a\n b", "\r", "\x07", "\x85", "a\u2028b", "\ufeff", "\xa0", "word " * 30, "x" * 130, "1" * 25,
           "very long text with 'quotes' and: signs " * 4, "é " * 60, "\U0010ffff", "\ufffe")
PIECES = ("- ", "-", "? ", ": ", ":", "\n", "\n  ", "\n    ", "\n- ", " ", "  ", "#c", " # c\n", "[", "]", "{", "}", ", ", ",", "'", '"', "&a ", "&b ", "*a", "*b", "|\n", ">\n", "|-\n  ", ">+\n  ", "|2\n",
          "|1-\n", "---\n", "--- ", "...\n", "%YAML 1.1\n", "!!str ", "! ", "a", "b: ", "a: ", "a:\n", "1", "yes", "x y", "\t", "\\n", "\\x41", "\\u00e9", "\\", "\r\n", "\x85", "\u2028", "\ufeff", "é", "<<: ", "''", "0")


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


def random_cases(count: int, seed: int) -> Iterator[Case]:
    chance = random.Random(seed)
    files = [path.read_text("utf-8") for path in [ROOT / "leafpeek" / "host" / "settings.yaml", ROOT / "leafpeek" / "reasons.yaml", *sorted((ROOT / "leafpeek" / "plugins").glob("*/plugin.yaml"))]]
    for _ in range(count):
        yield random_yaml(chance, files)


def cases() -> Iterator[Case]:
    yield from ()


def lines(found: Iterable[Case]) -> Iterator[str]:
    yield json.dumps({"book": "host-plugins", "format": FORMAT, "leafpeek": leafpeek.__version__, "pyyaml": yaml.__version__}) + "\n"
    for function, case, arguments in found:
        yield json.dumps({"function": function, "case": case, "arguments": arguments, "answer": FUNCTIONS[function](arguments)}, ensure_ascii=False, separators=(",", ":")) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("what", choices=("write", "check", "random"))
    parser.add_argument("count", type=int, nargs="?", default=10_000)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--to", type=Path)
    given = parser.parse_args()
    if given.what == "random":
        if given.to is None:
            parser.error("random needs --to")
        with given.to.open("w", encoding="utf-8", newline="\n") as file:
            file.writelines(lines(random_cases(given.count, given.seed)))
        return 0
    now = "".join(lines(cases()))
    if given.what == "write":
        BOOK.write_text(now, "utf-8", newline="\n")
        return 0
    same = BOOK.read_text("utf-8") == now
    print("Python still answers so." if same else "Python answers otherwise now.")
    return 0 if same else 1


if __name__ == "__main__":
    sys.exit(main())
