"""Writes what the commands answer that make LeafPeek's own tables and letters. `leafpeek-dev` then has to answer the same.

    python tools/answers_making.py write   runs Python's commands on made-up files and writes rust/books/making.jsonl.gz
    python tools/answers_making.py check   says whether Python still answers so, and writes nothing

The book is JSON, a line for each case, packed with gzip; the first line is {"book": "making", "format": 1}. Every other line has

- `case`, a name, and `command`, the words behind `leafpeek-dev`; {folder} in them stands for the case's folder, which is empty at first;
- `files`: what is put there, by path: {"text": ...}, {"hex": ...}, {"copy": a file of this repository}, or {"folder": true}. `gone`: what is deleted after that.
  `git`: a folder in which Git then makes a repository of all that is there, with one commit by nobody on 1 January 2027;
- `answer`: `exit`, the code; `out` and `errors`, what is printed; and `files`, every file there that is new or changed, by path: its text, or null for one
  that is gone.

`--into` names the folder that a command writes into; Python's commands always write into the repository, so here it is set for them."""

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
from collections.abc import Iterable, Iterator, Mapping
from pathlib import Path
from typing import Any
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(Path(__file__).resolve().parent)]

import answers_making_made as made  # noqa: E402
from leafpeek import cli  # noqa: E402
from leafpeek.tools import tables  # noqa: E402

BOOK = ROOT / "rust" / "books" / "making.jsonl.gz"
NOBODY = {f"GIT_{who}_{what}": value for who in ("AUTHOR", "COMMITTER") for what, value in (("NAME", "Nobody"), ("EMAIL", "nobody@example.com"), ("DATE", "2027-01-01T12:00:00Z"))}


def git(folder: Path) -> None:
    for words in (["init", "--quiet"], ["add", "."], ["commit", "--quiet", "-m", "made"]):
        subprocess.run(["git", "-C", str(folder), "-c", "init.defaultBranch=main", "-c", "commit.gpgsign=false", "-c", "core.autocrlf=false", *words], check=True, env={**os.environ, **NOBODY})


def lay(case: Mapping[str, Any], folder: Path) -> None:
    for name, what in case.get("files", {}).items():
        path = folder / name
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
def into(folder: Path | None) -> Iterator[None]:
    """Python's commands write there."""
    with contextlib.ExitStack() as stack:
        if folder is not None:
            stack.enter_context(mock.patch.object(tables, "TABLES", folder))
            stack.enter_context(mock.patch.object(tables.update, "__defaults__", (folder, "items.json")))
        yield


def answered(case: Mapping[str, Any]) -> dict[str, Any]:
    with tempfile.TemporaryDirectory() as temporary:
        folder = Path(temporary).resolve() / "case"
        folder.mkdir()
        lay(case, folder)
        before = held(folder)
        words = [word.replace("{folder}", str(folder)) for word in case["command"]]
        place = None
        if "--into" in words:
            at = words.index("--into")
            place = Path(words[at + 1])
            del words[at:at + 2]
        out, errors, here = io.StringIO(), io.StringIO(), os.getcwd()
        os.chdir(folder)  # in no copy of LeafPeek (leafpeek/own_tree.py)
        try:
            with into(place), contextlib.redirect_stdout(out), contextlib.redirect_stderr(errors), mock.patch.dict(os.environ, {"LEAFPEEK_DATA": str(folder / "data"), "COLUMNS": "80"}):
                try:
                    code = cli.main(words)
                except SystemExit as end:
                    if isinstance(end.code, str):
                        print(end.code, file=sys.stderr)
                    code = 1 if isinstance(end.code, str) else end.code
        finally:
            os.chdir(here)
        after = held(folder)
        plain = lambda text: text.replace(str(folder), "{folder}")  # noqa: E731
        changed = {name: plain(data.decode()) if not name.endswith(".png") else data.hex() for name, data in after.items() if before.get(name) != data} | {name: None for name in before if name not in after}
        return {"exit": code, "out": plain(out.getvalue()), "errors": plain(errors.getvalue()), "files": changed}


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
