"""Compares the reader in Rust with LeafPeek's Python, in a browser and on the desktop, and tells how large the WebAssembly file is.

    python rust/web/measure/measure.py books <book.jsonl> --pictures <folder>
    python rust/web/measure/measure.py functions <functions.jsonl>
    python rust/web/measure/measure.py limits <book.jsonl> --pictures <folder>
    python rust/web/measure/measure.py time <list.jsonl> --pictures <folder> --where browser --rounds 5
    python rust/web/measure/measure.py size

`books` reads an answer book's pictures in a browser, and `functions` works out a book of single functions there. `limits` tells
how near the scores of the search for the status bar come to their limits. `time` lets Python and Rust take turns on the same pictures, on one thread. A list has lines in
the form of an answer book, of which only the picture, `browser` and `letters` are used. The pictures can show other players' names, so nothing that
was read is ever printed: only counts, numbers of pictures (their place in the list, from 1), and times.

It builds what it needs with cargo, takes Pyodide from the downloads of tools/build_reader.py, and fetches nothing."""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import os
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
from collections import defaultdict
from collections.abc import Callable, Iterator, Mapping
from contextlib import contextmanager
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
RUST = HERE.parents[1]
TREE = RUST.parent
sys.path[:0] = [str(TREE), str(TREE / "tools"), str(HERE)]

import build_reader  # noqa: E402
import cv2  # noqa: E402
import numpy as np  # noqa: E402
from browser_reading import chromium  # noqa: E402

WASM = "wasm32-unknown-unknown"
WAYS = {"without remembering": False, "remembering": True}
Read = Callable[[Path | bytes, Mapping[str, Any]], dict[str, Any]]


def cargo(*words: str) -> None:
    program = shutil.which("cargo") or str(Path.home() / ".cargo" / "bin" / "cargo")
    subprocess.run([program, "build", "--release", "--quiet", *words], cwd=RUST, check=True)


def built_for_the_web(*more: str) -> bytes:
    """As rust/.cargo/config.toml says."""
    cargo("-p", "leafpeek-web", "--target", WASM, *more)
    return (target() / WASM / "release" / "leafpeek_web.wasm").read_bytes()


def target() -> Path:
    return Path(os.environ.get("CARGO_TARGET_DIR") or RUST / "target")


def listed(file: Path) -> list[dict[str, Any]]:
    """The lines with a picture, each with the panels that the first line of the file names, if it names any."""
    lines = [json.loads(line) for line in file.read_text(encoding="utf-8").splitlines() if line.strip()]
    panels = {"panels": lines[0]["panels"]} if lines and "panels" in lines[0] else {}
    if not (found := [{**line, **panels} for line in lines if "picture" in line]):
        raise SystemExit("the list names no picture")
    return found


def how_of(line: Mapping[str, Any]) -> dict[str, Any]:
    """How the picture of a line is to be read."""
    return {name: line[name] for name in ("browser", "letters", "panels") if name in line}


def words_for(lines: list[dict[str, Any]]) -> tuple[str, ...]:
    """What cargo is told besides: only the program with the feature `proof` can be told which panels to read."""
    return ("--features", "proof") if "panels" in lines[0] else ()


@contextmanager
def in_a_browser(*more: str) -> Iterator[Read]:
    """`more`: other words for cargo. Reads pictures in a Chromium with an empty profile. One worker holds both readers, so both get the same canvas."""
    if (program := chromium.program()) is None:
        raise SystemExit("There is no Chromium, Chrome or Edge on this computer. LEAFPEEK_CHROMIUM can name one.")
    version, files = build_reader.make(TREE, build_reader.tracked(TREE), build_reader.the_list(), build_reader.downloads_folder())
    files = {**files, "rust.wasm": without_names(built_for_the_web(*more)), "rust-reader.js": (HERE.parent / "reader.js").read_bytes()}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        served = Path(folder) / "served"  # the page of tools/browser_reading, with the worker and the Python file of this folder
        served.mkdir()
        shutil.copy(chromium.HERE / "page.html", served)
        shutil.copy(HERE / "worker.js", served)
        shutil.copy(HERE / "reading.py", served)
        chromium.HERE = served
        with chromium.Browser(program, version, files, Path(folder) / "profile") as browser:
            print(f"browser: {browser.versions}", file=sys.stderr, flush=True)

            def read(path: Path, how: Mapping[str, Any]) -> dict[str, Any]:
                browser._pictures.put((path if isinstance(path, bytes) else path.read_bytes(), json.dumps(how)))
                return json.loads(browser._answer())

            yield read


@contextmanager
def on_the_desktop() -> Iterator[Read]:
    """Reads with Python in this program and with Rust in another one, which waits while Python reads."""
    import reading

    cv2.setNumThreads(1)
    cargo("-p", "leafpeek-dev")
    program = target() / "release" / f"leafpeek-dev{'.exe' if os.name == 'nt' else ''}"
    print(f"desktop: {reading.versions()}", file=sys.stderr, flush=True)
    with subprocess.Popen([program, "answer"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, encoding="utf-8") as rust:
        assert rust.stdin and rust.stdout

        def by_rust(path: Path, how: Mapping[str, Any]) -> dict[str, Any]:
            rust.stdin.write(json.dumps({"picture": str(path), **how}) + "\n")
            rust.stdin.flush()
            told = json.loads(rust.stdout.readline())
            if "failed" in told:
                raise chromium.Failed(told["failed"])
            return {"milliseconds": 1000 * told["seconds"], "steps": {name: 1000 * one for name, one in told["steps"].items()}, **({"answer": told["answer"]} if "answer" in told else {})}

        def read(path: Path, how: Mapping[str, Any]) -> dict[str, Any]:
            pixels = cv2.imdecode(np.frombuffer(path.read_bytes(), np.uint8), cv2.IMREAD_COLOR)
            return {who: by_rust(path, how) if who == "rust" else reading.read(pixels, how) for who in how["order"]}

        yield read
        rust.stdin.close()


def differences(one: Mapping[str, Any], other: Mapping[str, Any]) -> set[str]:
    """What differs between two answers: "readings hp", "areas hp_text", "unread". The interface's size stands in the areas."""
    found = {part for part in ("unread",) if one[part] != other[part]}
    return found | {f"{part} {name}" for part in ("readings", "areas") for name in one[part].keys() | other[part].keys() if one[part].get(name) != other[part].get(name)}


def books(book: Path, pictures: Path, python_too: bool) -> bool:
    """Whether the browser reads what the book says. `python_too`: also with LeafPeek's Python there."""
    lines, differ, values = listed(book), defaultdict(list), 0
    order = ["rust", *(["python"] if python_too else [])]
    with in_a_browser(*words_for(lines)) as read:
        for number, line in enumerate(lines, 1):
            told = read(pictures / line["picture"], {**how_of(line), "order": order, "remember": False, "answer": True})
            values += sum(one["value"] is not None for one in line["readings"].values())
            for who in order:
                for what in differences(line, told[who]["answer"]):
                    differ[f"{who}, {what}"].append(number)
    print(f"{len(lines)} pictures compared, {values} values that Python read on the desktop")
    for what, numbers in sorted(differ.items()):
        print(f"different, {what}: {len(numbers)} ({', '.join(map(str, numbers[:10]))}{', …' if len(numbers) > 10 else ''})")
    print("no difference" if not differ and values else "nothing was compared" if not values else "")
    return not differ and values > 0


def functions_there(book: Path) -> bool:
    """Whether the single functions give in a browser what the book says, as near as the spec asks. The checksum is that of `leafpeek-dev functions`."""
    counts: dict[str, dict[str, float]] = defaultdict(lambda: {"equal": 0, "allowed": 0, "different": 0, "not asked": 0, "off": 0.0})
    answers = hashlib.sha256()
    with in_a_browser("--features", "proof") as read:
        for number, line in enumerate(book.read_bytes().splitlines()[1:], 1):
            told = read(line, {"compare": True})
            if "failed" in told:
                raise chromium.Failed(f"case {number}: {told['failed']}")
            of = counts[told["function"]]
            of[told["verdict"]] += 1
            of["off"] = max(of["off"], float("inf") if told["off"] is None else told["off"])
            answers.update(told["answer"].encode() + b"\n")
            if told["why"]:
                print(f"case {number}, {told['function']}: {told['why']}")
    for name, of in sorted(counts.items()):
        print(f"{name}: {of['equal']} equal, {of['allowed']} allowed, {of['different']} different, {of['not asked']} not asked; by {of['off']:.1e} at most")
    print(f"checksum of Rust's answers: {answers.hexdigest()}")
    return bool(counts) and not any(of["different"] or of["not asked"] for of in counts.values())


def times(lines: list[dict[str, Any]], pictures: Path, where: str, rounds: int) -> dict[str, Any]:
    """For each way and each of the two: the milliseconds of a picture, as a mean over the list, and of that the median of the rounds. In every
    round and picture the other one begins, so that neither always finds the processor's memory as the other left it. Where a line says `new`, another
    recording begins, and what was remembered is forgotten."""
    told: dict[str, Any] = {"where": where, "pictures": len(lines), "rounds": rounds}
    with in_a_browser(*words_for(lines)) if where == "browser" else on_the_desktop() as read:
        for way, remember in WAYS.items():
            sums: dict[str, list[dict[str, float]]] = {"python": [], "rust": []}
            each: dict[str, list[list[float]]] = {who: [[] for _ in lines] for who in sums}
            different = set()
            for turn in range(rounds):
                for who in sums:
                    sums[who].append(defaultdict(float))
                for number, line in enumerate(lines):
                    order = ["python", "rust"] if (turn + number) % 2 else ["rust", "python"]
                    how = {**how_of(line), "order": order, "remember": remember, "new": number == 0 or line.get("new", False), "answer": turn == 0}
                    found = read(pictures / line["picture"], how)
                    if turn == 0 and differences(found["python"]["answer"], found["rust"]["answer"]):
                        different.add(number + 1)
                    for who, one in found.items():
                        each[who][number].append(one["milliseconds"])
                        for name, took in {"whole": one["milliseconds"], "around": one.get("around", 0.0), **one["steps"]}.items():
                            sums[who][turn][name] += took / len(lines)
            ours = {who: {name: round(statistics.median(turn[name] for turn in of), 3) for name in sorted({name for turn in of for name in turn})} for who, of in sums.items()}
            told[way] = {**ours, "rust takes of python": round(ours["rust"]["whole"] / ours["python"]["whole"], 3), "pictures that differ": sorted(different),
                         "by picture": {who: [round(statistics.median(one), 3) for one in of] for who, of in each.items()}}
    return told


def limits(lines: list[dict[str, Any]], pictures: Path) -> None:
    """Prints how near a score of the status bar's search comes to the limit that it is compared with, on either side. OpenCV's scores are taken, for
    Rust stops its search at the limit. Where the two differ by less than this, they decide alike."""
    from leafpeek.builtin import shop, status_bar
    from leafpeek.engine import analysis

    seen: dict[float, list[float]] = {status_bar.MATCH: [], status_bar.OTHER_SCALE: []}

    def noting(function: Callable, limit: float) -> Callable:
        def noted(*arguments: Any) -> Any:
            found = function(*arguments)
            seen[limit].append(found[0])
            return found

        return noted

    for name, limit in (("_find", status_bar.MATCH), ("find_above_black_bar", status_bar.MATCH), ("other_scale", status_bar.OTHER_SCALE)):
        setattr(status_bar, name, noting(getattr(status_bar, name), limit))
    for line in lines:
        pixels = cv2.imdecode(np.frombuffer((pictures / line["picture"]).read_bytes(), np.uint8), cv2.IMREAD_COLOR)
        analysis.analyse(pixels, (status_bar.EXTENSION, shop.EXTENSION), browser=line["browser"], font_set=line["letters"])
    print(f"{len(lines)} pictures")
    for limit, scores in seen.items():
        below, above = max((one for one in scores if one < limit), default=None), min((one for one in scores if one >= limit), default=None)
        print(f"limit {limit}: {len(scores)} scores; the nearest below is {below}, the nearest above {above}")


def _number(data: bytes, at: int) -> tuple[int, int]:
    """A whole number as WebAssembly writes it (LEB128), and where the next thing begins."""
    found = shift = 0
    while True:
        byte = data[at]
        found, shift, at = found | (byte & 127) << shift, shift + 7, at + 1
        if byte < 128:
            return found, at


def sections(wasm: bytes) -> Iterator[tuple[int, str, int, int, int]]:
    """Each part of the file: its kind, the name of one that only tells something about the program, where it begins, where what is in it begins, and its end."""
    at = 8
    while at < len(wasm):
        begin, kind = at, wasm[at]
        size, inside = _number(wasm, at + 1)
        name, at = "", inside + size
        if kind == 0:
            length, start = _number(wasm, inside)
            name = wasm[start:start + length].decode("utf-8")
        yield begin, name, kind, inside, at


def without_names(wasm: bytes) -> bytes:
    """As it would be sent: without the names of the functions and whatever else only tells about the program."""
    return wasm[:8] + b"".join(wasm[begin:end] for begin, _, kind, _, end in sections(wasm) if kind)


def functions(wasm: bytes) -> dict[str, int]:
    """How many bytes each function takes, by its name."""
    imported, sizes, names = 0, [], {}
    for _, title, kind, at, end in sections(wasm):
        if kind == 2:  # what comes from outside is counted first; here that is only the clock, a function
            imported, at = _number(wasm, at)
        elif kind == 10:
            count, at = _number(wasm, at)
            for _ in range(count):
                size, at = _number(wasm, at)
                sizes.append(size)
                at += size
        elif title == "name":
            length, at = _number(wasm, at)
            at += length
            while at < end:
                part, at = wasm[at], at + 1
                size, at = _number(wasm, at)
                if part == 1:
                    count, inside = _number(wasm, at)
                    for _ in range(count):
                        index, inside = _number(wasm, inside)
                        length, inside = _number(wasm, inside)
                        names[index] = wasm[inside:inside + length].decode("utf-8")
                        inside += length
                at += size
    found: dict[str, int] = defaultdict(int)
    for index, size in enumerate(sizes, imported):
        found[names.get(index, "?")] += size
    return found


KINDS = {1: "types", 2: "imports", 3: "list of functions", 4: "tables", 6: "globals", 7: "exports", 9: "elements", 10: "code", 11: "data (letters, templates, tables, texts)", 12: "count of data"}


def words(name: str) -> list[str]:
    """What a function's name consists of, the package first: Rust writes each word with its length before it, and a package with a checksum (`Cs…_`)."""
    found, at = [], 0
    while match := re.compile(r"Cs[0-9A-Za-z]+_|([1-9][0-9]*)_?").search(name, at):
        at = match.end()
        if match[1]:
            word = name[at:at + int(match[1])]
            if re.fullmatch(r"(?!Nt|Nv|IN|Cs)[A-Za-z_]\w+", word) and len(word) == int(match[1]):
                found.append(word)
                at += len(word)
    return found or [name]


def size() -> None:
    named = built_for_the_web()
    sent = without_names(named)
    compressed = {"gzip": len(gzip.compress(sent, 9))}
    if program := shutil.which("brotli"):
        compressed["brotli"] = len(subprocess.run([program, "-q", "11", "-c"], input=sent, stdout=subprocess.PIPE, check=True).stdout)
    print(f"{len(sent):,} bytes; " + "; ".join(f"{name} {size:,}" for name, size in compressed.items()) + f"; with the functions' names {len(named):,}")
    for _, _, kind, inside, end in sections(sent):
        if end - inside > 100:
            print(f"  {KINDS.get(kind, kind)}: {end - inside:,}, with gzip {len(gzip.compress(sent[inside:end], 9)):,}")
    code = functions(named)
    packages: dict[str, int] = defaultdict(int)
    for name, bytes_ in code.items():
        packages[words(name)[0]] += bytes_
    print("code by package: " + ", ".join(f"{name} {bytes_:,}" for name, bytes_ in sorted(packages.items(), key=lambda one: -one[1])[:16]))
    print("largest functions:\n" + "\n".join(f"  {bytes_:,} {' '.join(words(name)[:6])}" for name, bytes_ in sorted(code.items(), key=lambda one: -one[1])[:15]))


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    commands = p.add_subparsers(dest="command", required=True)
    for name in ("books", "limits", "time"):
        one = commands.add_parser(name)
        one.add_argument("file", type=Path)
        one.add_argument("--pictures", type=Path, required=True, help="the folder below which the pictures lie")
        if name == "books":
            one.add_argument("--python", action="store_true", help="compare what LeafPeek's Python reads in the browser too")
        elif name == "time":
            one.add_argument("--where", choices=("browser", "desktop"), default="browser")
            one.add_argument("--rounds", type=int, default=5)
    commands.add_parser("functions").add_argument("file", type=Path)
    commands.add_parser("size")
    given = p.parse_args()
    try:
        if given.command == "size":
            size()
        elif given.command == "functions":
            return 0 if functions_there(given.file) else 1
        elif given.command == "limits":
            limits(listed(given.file), given.pictures)
        elif given.command == "books":
            return 0 if books(given.file, given.pictures, given.python) else 1
        else:
            print(json.dumps(times(listed(given.file), given.pictures, given.where, given.rounds), indent=1))
    except (build_reader.Stop, chromium.Failed) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
