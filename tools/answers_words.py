"""Writes what Python says to the words behind `leafpeek`, for the Rust program (rust/leafpeek): rust/books/words.jsonl.

    python tools/answers_words.py write              the book
    python tools/answers_words.py check              says whether Python still gives the book's answers, and writes nothing
    python tools/answers_words.py random 5000 FILE   so many rows of words made by chance

A line holds the words, the terminal's width, and what came of them: the values, or the exit code with everything printed. No command is run. The commands
that only LeafPeek's own developers use are left out, since in Rust they are in `leafpeek-dev`."""

from __future__ import annotations

import argparse
import contextlib
import io
import os
import random
import struct
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(Path(__file__).resolve().parent)]  # this tree's LeafPeek, and the tools beside this file

import leafpeek  # noqa: E402
from answers import FORMAT, line  # noqa: E402
from leafpeek import cli  # noqa: E402

BOOK = ROOT / "rust" / "books" / "words.jsonl"
OURS = ("collect", "tables", "label", "build-templates", "minimap-font", "description-font")
WIDTHS = (80, 24, 45, 60, 120, 200)

ALONE = ["", "-h", "--help", "--version", "--vers", "--v", "--", "nothing", "-x", "--unknown", "run", "Run"]
WRONG = ["--port", "--port x", "--port=", "--port=5", "--port 5", "--port -5", "--port -.5", "--port 1_0", "--port _1", "--port 1__0", "--port 99999999999999999999", "--port +7", "--p 5",
         "--port 1 2", "extra", "extra --port 5 more", "-h", "-hx", "-h=1", "--help=1", "--he", "-", "-- --port", "--port 5 --port 6", "-p5"]
CASES = {
    "run": [*WRONG, "", "--overlay", "--over", "--overlay=1", "--page", "--record --overlay --port 70000", "--font-set", "--font-set mac", "--font-set windows", "--font-set=auto", "--f crossover"],
    "overlay": [*WRONG, "", "--page https://example.org", "--page", "--join", "--page https://example.org --join --port 0", "--page=a=b"],
    "read": ["", "a", "a b", "--duration 5", "--duration x", "--duration nan", "--duration 1e3 a", "a --duration .5", "--duration -1", "--duration 1_0.5", "--duration inf", "--font-set x", "-- -a", "-a", "-h"],
    "events": ["", "a", "--duration 5 a --font-set windows", "-h"],
    "record": ["", "a", "a --rate 2", "a --rate two", "a --note hello --duration 3", "--note", "a --note=", "-h", "a --rate=-1", "a --r 3"],
    "recording": ["", "-h", "nothing", "info", "info a", "info -h", "list", "list a", "list -h", "moments", "moments a", "moments -h", "cut", "cut a", "cut a b", "cut a b --end 5", "cut a b --end 5 --category x",
                  "cut a b --end 5 --category x --start 1 --notes n", "cut --end 5 a --category x b", "cut -h", "describe a", "describe a --category x", "describe -h", "task-folders", "task-folders --task-files t",
                  "task-folders -h", "info a --unknown", "--unknown info a", "cut a b --end x --category y"],
    "items": ["", "--find x", "--find", "--find= x", "-h", "x"],
    "price": ["", "-h", "a", "a --stats", "a --stats STR+3", "a --stats STR+3 DEX+1 --asking 1,000", "--stats STR+3 -- a", "--stats STR+3 a", "a --stats STR+3 --asking x,", "a --stats STR+3 --good -20 --bad 5",
              "a --stats STR+3 --gender X", "a --stats STR+3 --gender F --id 7 --days 3 --slots-left 2 --data d", "a --stats STR+3 --d 3", "a --stats STR+3 --days 1.5", "a --stats STR+3 --stats DEX+1"],
    "doctor": ["", "--save x", "--save", "-h", "--font-set windows"],
    "check-rules": ["", "a", "a b", "-h", "./a//b/./c/", ".", "https://example.org"],
    "browser-check": ["", "--seconds 5 --shared --share a:1", "--sha a", "--share a", "--shared=1", "-h"],
    "browser-share": ["", "--network", "--network a", "--network a b --port 5 --network c", "-h"],
    "browser-app": ["", "--network", "--network a", "--network a b --network", "--network -- a", "--network -- a b", "-h"],
    "host-process": ["", "a", "a --plugins b --plugins c", "a --log-file-kb 9", "a --log-file-kb 10", "a --log-file-kb 102400", "a --log-file-kb 102401", "a --log-files-kept x", "a --log-files-kept 0", "a --log 3",
                     "a --log-files-kept 21", "a --checking --less --browser", "-h"],
}
ODD = [["run", "a b"], ["run", "-a b"], ["run", "--port", "it's"], ["run", "--port", " 5 "], ["run", "--port", 'both \' and "'], ["price", "a", "--stats", ""], ["run", ""], ["items", "--find", "–é\u200b"],
       ["run", "--port", "é\u200b\n"], ["--", "run"], ["--", "run", "--port", "5"], ["run", "--", "--", "a"], ["recording", "--", "info", "a"], ["recording", "info", "--", "--", "a"], ["-hrun"], ["--port", "run"],
       ["price", "--", "a", "--stats", "STR+3"], ["check-rules", ""], ["x", "--unknown"], ["--unknown", "run", "--other"], ["--unknown", "run", "more", "-h"], ["recording", "cut", "a", "--", "b", "--end", "5"]]


def said(value: Any) -> Any:
    if isinstance(value, float):
        return {"f64": struct.pack(">d", value).hex()}
    if isinstance(value, (list, tuple)):
        return [said(one) for one in value]
    if isinstance(value, int) and not isinstance(value, bool):
        return {"whole": str(value)}  # a number may be longer than a book's reader takes
    return str(value) if isinstance(value, Path) else value


def parser() -> argparse.ArgumentParser:
    """Python's own, without the commands that are for LeafPeek's developers alone."""
    every = cli._commands
    try:
        cli._commands = lambda: [command for command in every() if command[0] not in OURS]
        return cli.build_parser()
    finally:
        cli._commands = every


def answer(made: argparse.ArgumentParser, words: list[str], width: int) -> dict[str, Any]:
    os.environ["COLUMNS"] = str(width)
    output, errors = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
        try:
            given = vars(made.parse_args(words))
        except SystemExit as end:
            return {"code": end.code, "output": output.getvalue(), "errors": errors.getvalue()}
    given.pop("run", None)  # the function that would do the command's work
    return {"given": {name: said(given[name]) for name in sorted(given)}}


def cases() -> Iterator[tuple[list[str], int]]:
    for words in ALONE:
        yield words.split(), 80
    for command, all_words in CASES.items():
        for words in all_words:
            yield [command, *words.split()], 80
    for words in ODD:
        yield words, 80
    for width in WIDTHS[1:]:
        yield ["-h"], width
        yield ["recording", "cut", "-h"], width
        yield ["recording", "cut"], width
        for command in CASES:
            yield [command, "-h"], width


def by_chance(count: int, seed: int = 1) -> Iterator[tuple[list[str], int]]:
    """Words that belong to one command or to another, in any order."""
    chance = random.Random(seed)
    pieces = sorted({word for all_words in CASES.values() for words in all_words for word in words.split()} | {word for words in ODD for word in words} | {"-h", "--", "-"})
    for _ in range(count):
        words = chance.choices(pieces, k=chance.randrange(1, 7))
        if chance.random() < 0.9:
            command = chance.choice(list(CASES))
            own = [word for text in CASES[command] for word in text.split()]
            words = [command] + [chance.choice(own) if own and chance.random() < 0.8 else word for word in words]
        yield words, chance.choice(range(10, 150))


def lines(given: Iterator[tuple[list[str], int]]) -> Iterator[str]:
    made = parser()
    yield line({"book": "words", "format": FORMAT, "leafpeek": leafpeek.__version__})
    for words, width in given:
        yield line({"words": words, "width": width, "answer": answer(made, words, width)})


def main() -> int:
    asked = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    asked.add_argument("what", choices=("write", "check", "random"))
    asked.add_argument("count", nargs="?", type=int)
    asked.add_argument("file", nargs="?", type=Path)
    given = asked.parse_args()
    if given.what == "random":
        if given.count is None or given.file is None:
            asked.error("random needs a number and a file")
        given.file.write_text("".join(lines(by_chance(given.count))), encoding="utf-8", newline="\n")
        return 0
    book = "".join(lines(cases()))
    if given.what == "write":
        BOOK.write_text(book, encoding="utf-8", newline="\n")
        print(f"{book.count(chr(10)) - 1} cases, {len(book) / 1e6:.2f} MB")
        return 0
    old, new = BOOK.read_text(encoding="utf-8").split("\n")[1:], book.split("\n")[1:]
    different = abs(len(old) - len(new)) + sum(one != other for one, other in zip(old, new))
    print(f"{different} cases differ")
    return 1 if different else 0


if __name__ == "__main__":
    raise SystemExit(main())
