"""The answer book of `leafpeek check-rules` (leafpeek/tools/rules.py and rust_rules.py) for the Rust program.

    python tools/answers_rules.py write           the book anew: what the tests of the rules ask, with Python's answers
    python tools/answers_rules.py check           does Python still answer as the book says?
    python tools/answers_rules.py random N FILE   N further cases, put together by chance, into FILE

The book is `rust/books/rules.jsonl`. Its first line is {"book": "rules", "format": 1}. Every other line is a line of source with the names found in it,
{"line": ..., "python": whether it is Python, "names": [...]}, or a folder that was looked through, {"files": {path: text}, "below": the folder in it that was
given, "found": [[path, line, name, what is wrong], ...]}. All of it is made up; the forbidden names stand in it because they are what is looked for."""

from __future__ import annotations

import argparse
import json
import random
import sys
import tempfile
from collections.abc import Iterable, Iterator
from pathlib import Path
from typing import Any
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT)]

from leafpeek.tools import rules, rust_rules  # noqa: E402

BOOK = ROOT / "rust/books/rules.jsonl"
LARGEST = 20_000  # letters in all files of a folder: a test's copy of all of LeafPeek stays out
Case = dict[str, Any]


def of_line(line: str, python: bool) -> Case:
    return {"line": line, "python": python, "names": rules._found(line, python)}


def _found(root: Path, below: str) -> list[list[Any]]:
    return [[match.path.relative_to(root).as_posix(), match.line, match.name, match.wrong] for match in rules.scan(root / below)]


def of_folder(files: dict[str, str], below: str) -> Case:
    with tempfile.TemporaryDirectory() as made:
        root = Path(made).resolve() / "case"
        for name, text in files.items():
            (root / name).parent.mkdir(parents=True, exist_ok=True)
            (root / name).write_bytes(text.encode("utf-8", "surrogateescape"))
        return {"files": files, "below": below, "found": _found(root, below)}


def recorded() -> list[Case]:
    """What the tests of the rules ask, each once."""
    import pytest

    asked: dict[str, Case] = {}
    find, scan = rules._found, rules.scan
    inside: list[bool] = []

    def keep(case: Case) -> None:
        asked.setdefault(json.dumps(case, sort_keys=True), case)

    def finding(text: str, python: bool) -> list[str]:
        if not inside:
            keep({"line": text, "python": python})
        return find(text, python)

    def scanning(folder: Path) -> list[rules.Match]:
        root = Path(folder).resolve()
        if root.is_relative_to(Path(tempfile.gettempdir()).resolve()) or "pytest" in str(root):
            above = next((one for one in [root, *root.parents] if one.parent.name.startswith("pytest-")), root)
            files = {path.relative_to(above).as_posix(): path.read_bytes().decode("utf-8", "surrogateescape") for path in sorted(above.rglob("*")) if path.is_file()}
            if sum(map(len, files.values())) < LARGEST:
                keep({"files": files, "below": root.relative_to(above).as_posix()})
        inside.append(True)
        try:
            return scan(folder)
        finally:
            inside.pop()

    with mock.patch.object(rules, "_found", finding), mock.patch.object(rules, "scan", scanning):
        code = pytest.main(["-q", "-n", "0", "-p", "no:cacheprovider", str(ROOT / "tests/test_rules.py"), str(ROOT / "tests/test_rust_rules.py")])
    if code:
        raise SystemExit("the tests of the rules fail, so there is no book")
    return [answered(case) for case in asked.values()]


def answered(case: Case) -> Case:
    return of_line(case["line"], case["python"]) if "line" in case else of_folder(case["files"], case["below"])


GLUE = ["", " ", "  ", "\t", "(", ")", "[", "]", "{", "}", '"', "'", "=", ",", ";", ":", "::", ".", "/", "\\", "#", "!", "_", "A", "W", "x", "1", "é", "ſ", "K", "\u2028", "\n", '"""', "//", "/*", "*/", "r#\"", "\"#",
        "import ", "from ", " as ", "name=", "args=", "/bin/", "/usr/bin/", "ps", "std", "core", "net", "os", "unix", "include!", "path", "cfg_attr(", "Command::new(", "extern", "fn ", "b", "u", "rb"]
TOML = ["[", "]", "[[", "]]", "=", ".", ",", "{", "}", '"', "'", '"""', "'''", "\n", "\r\n", " ", "\t", "#", "\\", "\\u0041", "\\n", "true", "false", "1", "1.5", "a", "a.b", "é", "-", "_", "\x01",
        "[a]", "[a.b]", "[[a]]", "a = 1", "b.c = 2", 'x = "1"', "workspace = true", 'path = "../.."', 'package = "enigo"', "[dependencies]", "[packages]", "[network]"]


def by_chance(number: int, seed: int = 1) -> Iterator[Case]:
    draw, known = random.Random(seed), [json.loads(line) for line in BOOK.read_text(encoding="utf-8").splitlines()[1:]]
    lines, folders = [one["line"] for one in known if "line" in one], [one for one in known if "files" in one and "Cargo.toml" in one["files"]]
    words = [*rules.FORBIDDEN_NAMES, *rules.IMPORTED_PACKAGES, *rust_rules.NAMES]

    def changed(text: str, with_: list[str]) -> str:
        for _ in range(draw.randint(1, 4)):
            at, to = sorted(draw.randint(0, len(text)) for _ in range(2))
            text = text[:at] + draw.choice(with_) + text[draw.choice((at, at, at, min(to, at + 3))):]
        return text

    for _ in range(number):
        if draw.random() < 0.7:
            line = changed(draw.choice(lines), GLUE) if draw.random() < 0.6 else "".join(draw.choice(draw.choice((GLUE, GLUE, words))) for _ in range(draw.randint(1, 12)))
            yield of_line(line, draw.random() < 0.7)
            continue
        case = draw.choice(folders)
        files = dict(case["files"])
        name = draw.choice([name for name in files if name.endswith((".toml", ".lock", ".rs"))])
        files[name] = changed(files[name], TOML if not name.endswith(".rs") else [*GLUE, *words])
        yield of_folder(files, case["below"])


def write(cases: Iterable[Case], path: Path = BOOK) -> None:
    lines = [{"book": "rules", "format": 1}, *cases]
    path.write_text("".join(json.dumps(line, ensure_ascii=True, separators=(",", ":")) + "\n" for line in lines), encoding="utf-8", newline="\n")


def differences() -> list[int]:
    lines = [json.loads(line) for line in BOOK.read_text(encoding="utf-8").splitlines()]
    return [number for number, case in enumerate(lines[1:], start=1) if answered(case) != case]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("do", choices=("write", "check", "random"))
    parser.add_argument("number", nargs="?", type=int, default=1000)
    parser.add_argument("file", nargs="?", type=Path)
    args = parser.parse_args()
    if args.do == "write":
        write(recorded())
    elif args.do == "random":
        write(by_chance(args.number), args.file)
        return 0
    found = differences()
    print(f"{len(BOOK.read_text(encoding='utf-8').splitlines()) - 1} cases, different: {found}")
    return bool(found)


if __name__ == "__main__":
    sys.exit(main())
