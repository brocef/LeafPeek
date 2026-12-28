"""Writes Python's answers for the overlay's layout, its settings and what a player's logs hide. Rust has to give the same
(`leafpeek-dev overlay rust/books/overlay.jsonl`).

    python tools/answers_overlay.py write            the book: rust/books/overlay.jsonl.gz, gzip in UTF-8
    python tools/answers_overlay.py check            whether Python still gives the answers of the book; writes nothing
    python tools/answers_overlay.py random PART N FILE [SEED]   N more cases of one part from a random generator, into a file that is not kept

The parts lie in tools/answers_overlay_parts/, each with `ASKED` (its functions by name), `cases()` for the book and `random_cases(chance, count)`."""

from __future__ import annotations

import argparse
import gzip
import importlib
import json
import random
import sys
from collections.abc import Iterable, Iterator
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tests"), str(ROOT), str(Path(__file__).resolve().parent)]  # the tests' texts, before the root: both have a conftest.py; this tree's LeafPeek; the tools beside this file

import leafpeek  # noqa: E402

BOOK = ROOT / "rust" / "books" / "overlay.jsonl.gz"
FORMAT = 1
PARTS = {name: importlib.import_module(f"answers_overlay_parts.{name}") for name in ("hiding", "drawing", "places", "choices", "program", "pieces", "looks", "limits")}
ASKED = {function: asked for part in PARTS.values() for function, asked in part.ASKED.items()}


def line(what: Any) -> str:
    return json.dumps(what, separators=(",", ":")) + "\n"


def lines(given: Iterable[tuple[str, str, dict[str, Any]]]) -> Iterator[str]:
    yield line({"book": "overlay", "format": FORMAT, "leafpeek": leafpeek.__version__})
    for function, name, arguments in given:
        yield line({"function": function, "case": name, "arguments": arguments, "answer": ASKED[function](**arguments)})


def book() -> str:
    return "".join(lines(case for part in PARTS.values() for case in part.cases()))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("what", choices=("write", "check", "random"))
    parser.add_argument("part", nargs="?", choices=PARTS)
    parser.add_argument("count", nargs="?", type=int)
    parser.add_argument("file", nargs="?", type=Path)
    parser.add_argument("seed", nargs="?", type=int, default=1)
    given = parser.parse_args()
    if given.what == "random":
        if given.file is None:
            parser.error("random needs a part, a number and a file")
        with given.file.open("w", encoding="ascii", newline="\n") as file:
            file.writelines(lines(PARTS[given.part].random_cases(random.Random(given.seed), given.count)))
        return 0
    now = book()
    if given.what == "write":
        BOOK.write_bytes(packed := gzip.compress(now.encode(), 9, mtime=0))  # without the time, so that the same cases give the same file
        print(f"{now.count(chr(10)) - 1} cases, {len(packed) / 1e6:.2f} MB")
        return 0
    kept = gzip.decompress(BOOK.read_bytes()).decode().splitlines()[1:]
    fresh = now.splitlines()[1:]
    different = [number for number, (one, other) in enumerate(zip(fresh, kept, strict=False), 1) if one != other]
    print(f"{len(fresh)} cases now, {len(kept)} in the book; {len(different)} differ{': ' + ', '.join(map(str, different[:10])) if different else ''}")
    return 1 if different or len(fresh) != len(kept) else 0


if __name__ == "__main__":
    raise SystemExit(main())
