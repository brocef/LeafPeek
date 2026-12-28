"""Writes what the commands answer that make LeafPeek's own tables and letters. `leafpeek-dev` then has to answer the same.

    python tools/answers_making.py write   runs Python's commands on made-up files and writes rust/books/making.jsonl.gz
    python tools/answers_making.py check   says whether Python still answers so, and writes nothing

The book is JSON, a line for each case, packed with gzip; the first line is {"book": "making", "format": 1}. Every other line has

- `case`, a name, and `command`, the words behind `leafpeek-dev`; {folder} in them stands for the case's folder, which is empty at first;
- `files`: what is put there, by path: {"text": ...}, {"hex": ...}, {"copy": a file of this repository}, {"copies": a folder of it}, or {"folder": true}. `gone`: what is deleted after that.
  `git`: a folder in which Git then makes a repository of all that is there, with one commit by nobody on 1 January 2027;
- `answer`: `exit`, the code; `out` and `errors`, what is printed; and `files`, every file there that is new or changed, by path: its text, a
  picture's `size` (its height and width) and `pixels`, or null for one that is gone.

`--copy` names the copy of the repository in which a command works; Python's commands always work in their own, so here it is set for them.

A line with `collect` in place of `command` plays that command (tools/answers_making_collect.py). A line with `learn` in place of `command` is about what lines of ink teach (tools/answers_making_letters.py says what it holds)."""

from __future__ import annotations

import contextlib
import gzip
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Callable, Iterable, Iterator, Mapping
from pathlib import Path
from typing import Any
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tests"), str(ROOT), str(Path(__file__).resolve().parent)]  # the tests first, for their conftest.py

import answers_making_collect  # noqa: E402
import answers_making_letters  # noqa: E402
import answers_making_made as made  # noqa: E402
import cv2  # noqa: E402
import numpy as np  # noqa: E402
from leafpeek import cli  # noqa: E402
from leafpeek.engine import glyphs  # noqa: E402
from leafpeek.tools import build_templates, description_font, minimap_font, tables  # noqa: E402

BOOK = ROOT / "rust" / "books" / "making.jsonl.gz"
NOBODY = {f"GIT_{who}_{what}": value for who in ("AUTHOR", "COMMITTER") for what, value in (("NAME", "Nobody"), ("EMAIL", "nobody@example.com"), ("DATE", "2027-01-01T12:00:00Z"))}


def git(folder: Path) -> None:
    for words in (["init", "--quiet"], ["add", "."], ["commit", "--quiet", "-m", "made"]):
        subprocess.run(["git", "-C", str(folder), "-c", "init.defaultBranch=main", "-c", "commit.gpgsign=false", "-c", "core.autocrlf=false", *words], check=True, env={**os.environ, **NOBODY})


def lay(case: Mapping[str, Any], folder: Path) -> None:
    for name, what in case.get("files", {}).items():
        path = folder / name
        if "copies" in what:
            shutil.copytree(ROOT / what["copies"], path, dirs_exist_ok=True)
            continue
        if "folder" in what:
            path.mkdir(parents=True, exist_ok=True)
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(what["text"].encode() if "text" in what else bytes.fromhex(what["hex"]) if "hex" in what else (ROOT / what["copy"]).read_bytes())
    for name in case.get("gone", ()):
        shutil.rmtree(folder / name) if (folder / name).is_dir() else (folder / name).unlink()
    if "git" in case:
        git(folder / case["git"])


def held(folder: Path) -> dict[str, bytes]:
    return {path.relative_to(folder).as_posix(): path.read_bytes() for path in sorted(folder.rglob("*")) if path.is_file() and ".git" not in path.parts}


@contextlib.contextmanager
def working_in(copy: Path) -> Iterator[None]:
    """Python's commands work in this copy of LeafPeek. The readers go on with the letters of the real one, as those of a program that is built do."""
    templates, there = copy / "leafpeek" / "builtin" / "templates", copy / "leafpeek" / "tables"

    def with_templates(name: str) -> Callable[..., Any]:
        real = getattr(glyphs, name)

        def there_alone(*arguments: Any, **more: Any) -> Any:
            with mock.patch.object(glyphs, "TEMPLATES", templates):
                return real(*arguments, **more)

        return there_alone

    with contextlib.ExitStack() as stack:
        stack.enter_context(mock.patch.object(tables, "TABLES", there))
        stack.enter_context(mock.patch.object(tables.update, "__defaults__", (there, "items.json")))
        for tool in (minimap_font, description_font):
            for name in ("overlaid", "overlay_path", "write_letters"):
                stack.enter_context(mock.patch.object(tool, name, with_templates(name)))
        stack.enter_context(mock.patch.object(build_templates, "TEMPLATES", templates))
        stack.enter_context(mock.patch.object(description_font, "FIXTURES", copy / "tests" / "fixtures"))
        yield


def pixels_of(data: bytes) -> dict[str, Any] | None:
    pixels = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
    return None if pixels is None else {"size": list(pixels.shape[:2]), "pixels": pixels.tobytes().hex()}


def outcome(folder: Path, before: Mapping[str, bytes], code: Any, out: str, errors: str) -> dict[str, Any]:
    after = held(folder)
    plain = lambda text: text.replace(str(folder), "{folder}")  # noqa: E731
    changed: dict[str, Any] = {name: None for name in before if name not in after}
    for name, data in after.items():
        old = before.get(name)
        if name.endswith(".png"):  # Python and Rust pack the same picture differently
            if old != data and (old is None or pixels_of(old) != pixels_of(data)):
                changed[name] = pixels_of(data)
        elif old != data:
            text = plain(data.decode())
            if name.endswith("/recording.jsonl"):
                header, entries = text.split("\n", 1)
                text = f"{json.loads(header)['notes']}\n{entries}"
            changed[name] = text
    return {"exit": code, "out": plain(out), "errors": plain(errors), "files": changed}


def answered(case: Mapping[str, Any]) -> dict[str, Any]:
    if "learn" in case:
        return answers_making_letters.answered(case)
    with tempfile.TemporaryDirectory() as temporary:
        folder = Path(temporary).resolve() / "case"
        folder.mkdir()
        lay(case, folder)
        before = held(folder)
        environment = mock.patch.dict(os.environ, {"LEAFPEEK_DATA": str(folder / "data"), "COLUMNS": "80"})
        if "collect" in case:
            with environment:
                return outcome(folder, before, *answers_making_collect.played(case, folder))
        words = [word.replace("{folder}", str(folder)) for word in case["command"]]
        at = words.index("--copy")
        copy = Path(words[at + 1])
        del words[at:at + 2]
        out, errors, here = io.StringIO(), io.StringIO(), os.getcwd()
        os.chdir(folder)  # in no copy of LeafPeek (leafpeek/own_tree.py)
        try:
            with working_in(copy), contextlib.redirect_stdout(out), contextlib.redirect_stderr(errors), environment:
                try:
                    code = cli.main(words)
                except SystemExit as end:
                    if isinstance(end.code, str):
                        print(end.code, file=sys.stderr)
                    code = 1 if isinstance(end.code, str) else end.code
        finally:
            os.chdir(here)
        return outcome(folder, before, code, out.getvalue(), errors.getvalue())


def read(path: Path = BOOK) -> list[dict[str, Any]]:
    with gzip.open(path, "rt", encoding="utf-8") as file:
        return [json.loads(line) for line in file][1:]


def write(cases: Iterable[Mapping[str, Any]], path: Path = BOOK) -> None:
    lines: list[Any] = [{"book": "making", "format": 1}, *({**case, "answer": answered(case)} for case in cases)]
    text = "".join(json.dumps(line, ensure_ascii=False, separators=(",", ":")) + "\n" for line in lines)
    path.write_bytes(gzip.compress(text.encode(), 9, mtime=0))


def differences(cases: Iterable[Mapping[str, Any]]) -> Iterator[str]:
    for case in cases:
        if json.loads(json.dumps(answered(case))) != case["answer"]:
            yield case["case"]


def main() -> int:
    if sys.argv[1:] == ["write"]:
        write(made.cases())
        return 0
    if sys.argv[1:] == ["check"]:
        wrong = list(differences(read()))
        print("\n".join(wrong) or "Python answers as the book says")
        return 1 if wrong else 0
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
