"""Writes Python's answers for the Rust trial, picture by picture (the form is in the spec of the work item
2026-12-27-rust-trial-status-bar-and-npc-shop). Rust then has to give the same.

    python tools/answers.py draw        makes the pictures again (rust/books/pictures); only when they are to change
    python tools/answers.py made        reads them, and some of tests/fixtures: rust/books/made.jsonl
    python tools/answers.py functions   the hard functions, with cases at their limits: rust/books/functions.jsonl
    python tools/answers.py kept        reads the pictures of the data folder: rust-books/kept.jsonl there, and timing.jsonl, the list for the timing
    python tools/answers.py check       says whether Python still gives the answers of made.jsonl and functions.jsonl, and writes nothing

Nothing is remembered from one picture to the next. The data folder's pictures show other players' names, so its books stay there and only counts are printed."""

from __future__ import annotations

import argparse
import base64
import dataclasses
import enum
import hashlib
import json
import platform
import struct
import sys
import time
from collections.abc import Container, Iterable, Iterator, Mapping, Set
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from itertools import chain
from pathlib import Path
from typing import Any

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(Path(__file__).resolve().parent)]  # this tree's LeafPeek, and the tools beside this file

import answer_functions  # noqa: E402
import leafpeek  # noqa: E402
from leafpeek.builtin import shop, status_bar  # noqa: E402
from leafpeek.engine.analysis import ReadArea, UnreadPart, analyse, decided_start  # noqa: E402
from leafpeek.frames import data, pictures  # noqa: E402

BOOKS = ROOT / "rust" / "books"
FORMAT = 1
EXTENSIONS = (status_bar.EXTENSION, shop.EXTENSION)
LETTERS = {"mac": "crossover", "windows": "windows"}
WORKERS = 6
SMALLEST = (cv2.IMWRITE_PNG_COMPRESSION, 9, cv2.IMWRITE_PNG_FILTER, cv2.IMWRITE_PNG_FILTER_PAETH)  # of the ways to pack a picture that were tried
RUN, TIMED = 12, 60  # the pictures for the timing: runs of so many that follow each other, and so many of each way
Job = tuple[str, str, bool, str]  # the root of the pictures, the path below it, through a browser or not, and whose letters


def written(what: Any) -> Any:
    """A value as the books hold it."""
    if what is None or isinstance(what, (bool, str)):
        return what
    if isinstance(what, enum.Enum):
        return what.name
    if isinstance(what, int):
        return int(what)
    if isinstance(what, float):
        return {"f64": struct.pack(">d", what).hex()}
    if isinstance(what, np.generic):
        return written(what.item())
    if isinstance(what, np.ndarray):
        kind = what.dtype.str[1:]
        plain = np.ascontiguousarray(what).astype(f"<{kind}")
        return {"array": base64.b64encode(plain.tobytes()).decode("ascii"), "shape": list(what.shape), "kind": kind}
    if dataclasses.is_dataclass(what) and not isinstance(what, type):
        return {field.name: written(getattr(what, field.name)) for field in dataclasses.fields(what)}
    if isinstance(what, Mapping):
        return {str(key): written(value) for key, value in what.items()}
    if isinstance(what, (list, tuple)):
        return [written(one) for one in what]
    if isinstance(what, Set):
        return sorted((written(one) for one in what), key=json.dumps)
    raise TypeError(f"the books have no form for {type(what).__name__}")


def read_back(what: Any) -> Any:
    """What `written` wrote: numbers, texts, lists and arrays. An object stays one."""
    if isinstance(what, list):
        return [read_back(one) for one in what]
    if not isinstance(what, dict):
        return what
    if what.keys() == {"f64"}:
        return struct.unpack(">d", bytes.fromhex(what["f64"]))[0]
    if what.keys() == {"array", "shape", "kind"}:
        return np.frombuffer(base64.b64decode(what["array"]), f"<{what['kind']}").reshape(what["shape"]).copy()
    return {key: read_back(value) for key, value in what.items()}


def line(what: Mapping[str, Any]) -> str:
    return json.dumps(what, ensure_ascii=False, separators=(",", ":")) + "\n"


def head(book: str) -> str:
    return line({"book": book, "format": FORMAT, "leafpeek": leafpeek.__version__, "python": platform.python_version(), "numpy": np.__version__, "opencv": cv2.__version__})


def said(pixels: np.ndarray, browser: bool, letters: str) -> dict[str, Any]:
    """What Python reads in a picture, in the book's form."""
    areas: dict[str, ReadArea] = {}
    unread: list[UnreadPart] = []
    readings = analyse(pixels, EXTENSIONS, areas, browser=browser, font_set=letters, unread=unread)
    scale = 1 if decided_start(pixels, status_bar.EXTENSION.panels[0]).start is None else 2
    return {"scale": scale, "readings": {value: {"value": written(reading.value), "reason": reading.reason} for value, reading in readings.items()},
            "areas": written(areas), "unread": written(unread)}


def answer(job: Job) -> str | None:
    """The line of one picture, or None when the file is no picture."""
    root, name, browser, letters = job
    path = Path(root) / name
    pixels = pictures.read(path)
    if pixels is None:
        return None
    return line({"picture": name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "browser": browser, "letters": letters, **said(pixels, browser, letters)})


def answers(jobs: Iterable[Job]) -> Iterator[str]:
    """The lines of these pictures in their order, read by several processes."""
    with ProcessPoolExecutor(WORKERS, initializer=cv2.setNumThreads, initargs=(1,)) as workers:
        yield from (one for one in workers.map(answer, jobs, chunksize=8) if one is not None)


def fixtures() -> list[str]:
    """The pictures of tests/fixtures in which something of the two panels is read, and each twentieth of the others."""
    found = []
    for n, path in enumerate(sorted((ROOT / "tests" / "fixtures").rglob("*.png"))):
        if path.name.endswith(".untracked.png"):
            continue
        pixels = pictures.read(path)
        if pixels is None:
            continue
        if n % 20 == 0 or any(reading.value is not None for reading in analyse(pixels, EXTENSIONS).values()):
            found.append(path.relative_to(ROOT).as_posix())
    return found


def made_jobs() -> Iterator[Job]:
    """Every made picture as it came, and as if it had come the other way; each fifth also with the other computer's letters. Those at a limit only as they
    came, since they are made for that."""
    root = str(ROOT)
    for n, path in enumerate(sorted((BOOKS / "pictures").glob("*.png"))):
        name, (*_, how, system) = path.relative_to(ROOT).as_posix(), path.stem.split("-")
        browser, letters = how == "sent", LETTERS[system]
        yield root, name, browser, letters
        if path.name.startswith("limit-"):
            continue
        yield root, name, not browser, letters
        if n % 5 == 0:
            yield root, name, browser, next(other for other in LETTERS.values() if other != letters)
    for n, name in enumerate(fixtures()):
        yield root, name, False, "windows" if "/windows/" in name else "crossover"


def made_lines() -> Iterator[str]:
    yield head("analyse")
    yield from answers(made_jobs())


def functions_lines() -> Iterator[str]:
    yield head("functions")
    numbers: dict[str, int] = {}
    for function, name, arguments in answer_functions.cases():
        numbers[function] = numbers.get(function, 0) + 1
        yield line({"function": function, "case": name or numbers[function], "arguments": written(arguments), "answer": written(answer_functions.ASKED[function](**arguments))})


def write(path: Path, lines: Iterable[str]) -> int:
    """Writes the book and gives the number of its answers."""
    path.parent.mkdir(parents=True, exist_ok=True)
    count = -1
    with open(path, "w", encoding="utf-8", newline="\n") as book:
        for one in lines:
            book.write(one)
            count += 1
    return count


def draw() -> None:
    import answer_limits
    import answer_pictures

    folder = BOOKS / "pictures"
    folder.mkdir(parents=True, exist_ok=True)
    before = {path.name for path in folder.glob("*.png")}

    def store(one: tuple[str, np.ndarray]) -> str:
        (folder / f"{one[0]}.png").write_bytes(cv2.imencode(".png", one[1], SMALLEST)[1].tobytes())
        return f"{one[0]}.png"

    with ThreadPoolExecutor(WORKERS) as workers:  # OpenCV packs several pictures at once
        now = set(workers.map(store, chain(answer_pictures.made(), answer_limits.chosen(BOOKS / "limits.json"))))
    for old in before - now:
        (folder / old).unlink()
    print(f"{len(now)} pictures, {sum(path.stat().st_size for path in folder.glob('*.png')) / 1e6:.1f} MB")


def kept() -> None:
    from compare_reader import kept_pictures

    folder = data.leafpeek_folder()
    sets, books = kept_pictures(folder), folder / "rust-books"
    timing: list[dict[str, Any]] = []
    for one in sets[:2]:  # chosen as for the measurement of 2026-12-27: five runs, spread over the set
        step, last = max(RUN, len(one.pictures) // 5), None
        for path, computer in [found for start in range(0, len(one.pictures), step) for found in one.pictures[start:start + RUN]][:TIMED]:
            timing.append({"picture": path.relative_to(folder).as_posix(), "browser": one.browser, "letters": LETTERS[computer], "new": path.parent != last})
            last = path.parent
    print(f"timing: {write(books / 'timing.jsonl', [line({'list': 'timing', 'format': FORMAT}), *map(line, timing)])} pictures")
    jobs = dict.fromkeys((str(folder), path.relative_to(folder).as_posix(), one.browser, LETTERS[computer]) for one in sets for path, computer in one.pictures)
    count = write(books / "kept.jsonl", (part for lines in ([head("analyse")], answers(jobs)) for part in lines))
    print(f"kept: {count} answers from {len(jobs)} pictures")


def told(name: str, count: int, differ: int) -> bool:
    print(f"{name}: {count} answers, {differ} differ")
    return not differ


def lines_of(name: str) -> list[str]:
    """The book's answers. Its first line, which says the versions, is left out."""
    return (BOOKS / name).read_text(encoding="utf-8").splitlines(keepends=True)[1:]


def functions_apart(without: Container[str] = ()) -> list[str]:
    """The cases of functions.jsonl to which this computer's Python gives another answer, each from the book's own arguments. `without`: functions not asked."""
    found = []
    for one in map(json.loads, lines_of("functions.jsonl")):
        if one["function"] in without:
            continue
        now = answer_functions.ASKED[one["function"]](**read_back(one["arguments"]))
        if not answer_functions.same(one["function"], now, read_back(one["answer"])):
            found.append(f"{one['function']} {one['case']}")
    return found


def check() -> bool:
    """Whether Python gives the books' answers here."""
    old, new = lines_of("made.jsonl"), list(made_lines())[1:]
    made = told("made.jsonl", len(old), abs(len(old) - len(new)) + sum(one != other for one, other in zip(old, new)))
    apart = functions_apart()
    if apart:
        print(*apart, sep="\n")
    return told("functions.jsonl", len(lines_of("functions.jsonl")), len(apart)) and made


def main() -> int:
    asked = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    asked.add_argument("what", choices=("draw", "made", "functions", "kept", "check"))
    what, start = asked.parse_args().what, time.monotonic()
    fine = True
    if what == "draw":
        draw()
    elif what == "made":
        print(f"made: {write(BOOKS / 'made.jsonl', made_lines())} answers")
    elif what == "functions":
        print(f"functions: {write(BOOKS / 'functions.jsonl', functions_lines())} answers")
    elif what == "kept":
        kept()
    else:
        fine = check()
    print(f"{time.monotonic() - start:.0f} s")
    return 0 if fine else 1


if __name__ == "__main__":
    raise SystemExit(main())
