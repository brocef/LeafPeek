"""Writes Python's answers for the status bar and the NPC shop in pictures that Python's own tests draw. Rust then has to give the same.

    python tools/answers_panels.py write [<folder that `all` made>]    rust/books/panels.jsonl and its pictures in rust/books/panels; without the folder, the tests run first
    python tools/answers_panels.py check    says whether Python still gives the book's answers, and writes nothing
    python tools/answers_panels.py all <folder outside the repository>    keeps every picture of the tests there, with its answers: 600 MB

    leafpeek-dev books rust/books/panels.jsonl --pictures <repository>
    leafpeek-dev books <folder>/all.jsonl --pictures <folder>

The tests of these two readers, and of names, gains and letters in whole pictures, run once, and every picture that they hand to `analyse` is noted with the test's name. That is about
3,000 pictures, too many to keep. Of each test so many are kept that everything that the two readers said in one of its pictures (each value read, or its reason for not being
read) is said in one of the kept ones too. Pictures over 60 KB, which are those with a browser's noise all over them, are never kept: the repository would grow by 60 MB. `all` compares them. The book's lines name the pictures after their tests; rust/books/tests-panels.md is the list of the tests.

Tests that need the owner's recordings are left out, and so is every picture in which a name is read that is not one of the tests' own."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(Path(__file__).resolve().parent)]

import answers  # noqa: E402

BOOK = answers.BOOKS / "panels.jsonl"
PICTURES = answers.BOOKS / "panels"
TESTS = ("status_bar", "shop", "shop_capital_i", "shop_in_stock_rows", "shop_selected_row", "browser_names", "browser_gains", "windows_fonts")
NAMES = {None, "Abcdefgh", "hana", "hero", "Roxy"}  # the names of characters that the tests write themselves
LARGEST = 60_000


# ------------------------------------------------------------------------------------------------- within pytest, which loads this file as its plugin

def pytest_configure(config: Any) -> None:
    folder = os.environ.get("LEAFPEEK_ANSWERS_PANELS")
    if folder:
        config.pluginmanager.register(Noting(Path(folder)), "noting")


class Noting:
    """Notes each picture that a test hands to `analyse`, once for each way to read it."""

    def __init__(self, folder: Path) -> None:
        from leafpeek.engine import analysis

        self.folder, self.real, self.test = folder, analysis.analyse, ""
        self.seen: dict[str, dict[str, Any]] = {}

    def spy(self, pixels: Any, extensions: Any, areas: Any = None, browser: bool = False, font_set: str = "crossover", *more: Any, **others: Any) -> Any:
        if self.test and isinstance(pixels, np.ndarray) and pixels.ndim == 3 and pixels.shape[2] == 3 and pixels.dtype == np.uint8 and font_set in answers.LETTERS.values():
            data = np.ascontiguousarray(pixels)
            key = hashlib.sha256(data.tobytes() + repr((data.shape, browser, font_set)).encode()).hexdigest()
            if key not in self.seen:
                self.seen[key] = {"test": self.test, "browser": bool(browser), "letters": font_set}
                cv2.imwrite(str(self.folder / f"{key}.png"), data, [cv2.IMWRITE_PNG_COMPRESSION, 1])
        return self.real(pixels, extensions, areas, browser, font_set, *more, **others)

    def pytest_runtest_setup(self, item: Any) -> None:
        self.test = f"{item.path.stem.removeprefix('test_')}.{item.originalname.removeprefix('test_')}"
        for module in list(sys.modules.values()):  # each has its own name for the function
            if getattr(module, "analyse", None) is self.real:
                module.analyse = self.spy

    def pytest_sessionfinish(self) -> None:
        (self.folder / "noted.json").write_text(json.dumps(self.seen), encoding="utf-8")


# ----------------------------------------------------------------------------------------------------------------------------------- the choice

def said(line: dict[str, Any]) -> set[str]:
    """What the two readers said in a picture: each value that was read, by its name, and each reason."""
    return {f"{value}: {one['reason'] or ('nothing' if one['value'] is None else 'read')}" for value, one in line["readings"].items()} | {f"scale {line['scale']}"}


def is_own(line: dict[str, Any]) -> bool:
    return line["readings"].get("character_name", {"value": None})["value"] in NAMES


def chosen(lines: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Of one test, the fewest that say all; the first ones where several say as much."""
    left, kept = set().union(*map(said, lines)), []
    while left:
        best = max(lines, key=lambda line: len(said(line) & left))
        left -= said(best)
        kept.append(best)
    return kept


def noted(folder: Path) -> list[dict[str, Any]]:
    """Every picture of the tests, with what Python reads in it outside of the tests, which put other tables and times in place."""
    files = [str(ROOT / "tests" / f"test_{name}.py") for name in TESTS]
    path = os.pathsep.join([str(ROOT), str(ROOT / "tools")])
    done = subprocess.run([sys.executable, "-m", "pytest", "-n", "0", "-q", "-m", "not owner_data", "-p", "answers_panels", *files], cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
                          env={**os.environ, "PYTHONPATH": path, "PYTHONUTF8": "1", "LEAFPEEK_ANSWERS_PANELS": str(folder)})
    if done.returncode:
        raise SystemExit(f"the tests did not pass:\n{done.stdout[-3000:]}")
    tests = json.loads((folder / "noted.json").read_text(encoding="utf-8"))
    jobs = [(str(folder), f"{key}.png", one["browser"], one["letters"]) for key, one in tests.items()]
    return [json.loads(line) | {"test": one["test"]} for line, one in zip(answers.answers(jobs), tests.values(), strict=True)]


def kept_in(folder: Path) -> list[dict[str, Any]]:
    """What `all` wrote there, each line with its test."""
    tests = json.loads((folder / "noted.json").read_text(encoding="utf-8"))
    lines = map(json.loads, (folder / "all.jsonl").read_text(encoding="utf-8").splitlines()[1:])
    return [line | {"test": tests[line["picture"].removesuffix(".png")]["test"]} for line in lines]


def is_large(picture: Path) -> bool:
    """Whether it stays over the limit when it is made as small as it can be. The noted file is hardly compressed; the strongest way never makes it six times smaller where it is large."""
    if picture.stat().st_size > 6 * LARGEST:
        return True
    return len(cv2.imencode(".png", cv2.imread(str(picture)), answers.SMALLEST)[1]) > LARGEST


def write(folder: Path | None) -> None:
    with tempfile.TemporaryDirectory() as made:
        place = folder or Path(made)
        lines = kept_in(place) if folder else noted(place)
        by_test, large = defaultdict(list), 0
        for line in filter(is_own, lines):
            if is_large(place / line["picture"]):
                large += 1
            else:
                by_test[line.pop("test")].append(line)
        PICTURES.mkdir(parents=True, exist_ok=True)
        for old in PICTURES.glob("*.png"):
            old.unlink()
        names: dict[str, str] = {}
        with open(BOOK, "w", encoding="utf-8", newline="\n") as book:
            book.write(answers.head("analyse"))
            for test, all_of_it in by_test.items():
                for number, line in enumerate(chosen(all_of_it), 1):
                    pixels = cv2.imread(str(place / line["picture"]))
                    shown = hashlib.sha256(pixels.tobytes() + repr(pixels.shape).encode()).hexdigest()
                    if shown not in names:  # one that was read in two ways is kept once
                        names[shown] = f"{re.sub(r'[^a-z0-9_.]', '_', test)[:90]}-{number}.png"
                        (PICTURES / names[shown]).write_bytes(cv2.imencode(".png", pixels, answers.SMALLEST)[1].tobytes())
                    path = PICTURES / names[shown]
                    book.write(answers.line(line | {"picture": path.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}))
    size = (BOOK.stat().st_size + sum(path.stat().st_size for path in PICTURES.glob("*.png"))) / 1e6
    kept = Counter(json.loads(line)["picture"] for line in answers.lines_of(BOOK.name))
    print(f"{len(lines)} pictures of {len(by_test)} tests, {sum(not is_own(line) for line in lines)} left out for a name and {large} for their size; kept {sum(kept.values())} answers to {len(kept)} pictures, {size:.2f} MB")


def write_all(folder: Path) -> None:
    if folder.resolve().is_relative_to(ROOT):
        raise SystemExit("the folder must lie outside the repository")
    folder.mkdir(parents=True)
    lines = noted(folder)
    with open(folder / "all.jsonl", "w", encoding="utf-8", newline="\n") as book:
        book.write(answers.head("analyse"))
        for line in lines:
            line.pop("test")
            book.write(answers.line(line | {"sha256": hashlib.sha256((folder / line["picture"]).read_bytes()).hexdigest()}))
    print(f"{len(lines)} pictures")


def check() -> bool:
    old = answers.lines_of(BOOK.name)
    jobs = [(str(ROOT), one["picture"], one["browser"], one["letters"]) for one in map(json.loads, old)]
    new = list(answers.answers(jobs))
    return answers.told(BOOK.name, len(old), abs(len(old) - len(new)) + sum(one != other for one, other in zip(old, new)))


def main() -> int:
    asked = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    asked.add_argument("what", choices=("write", "check", "all"))
    asked.add_argument("folder", nargs="?", type=Path)
    given = asked.parse_args()
    if given.what == "check":
        return 0 if check() else 1
    if given.what == "all":
        if given.folder is None:
            asked.error("all needs a folder")
        write_all(given.folder)
    else:
        write(given.folder)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
