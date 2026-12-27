"""Writes Python's answers for the Progression Tracker in Rust: what it says after each step of many made-up sequences.

    python tools/answers_tracker.py write              rust/books/tracker.jsonl
    python tools/answers_tracker.py check              says whether Python still gives the answers of that book, and writes nothing
    python tools/answers_tracker.py tests <file>       all sequences of the tests, also those too long for the book
    python tools/answers_tracker.py many <file> [--first 0] [--seeds 200] [--steps 400]
                                                       evenings for a comparison that is too large to be kept. The same numbers give the same evenings

A line is one sequence, in the form of the book of single functions (tools/answers.py), so that `leafpeek-dev functions` reads it, and a browser too:
- `tracker_bag`: the counting rule for one tab (`bag.py`) alone, with pictures of the tab and messages.

Two things in Python would give another answer at each run: the date, which is handed in here, and the order in which `Bag._compare` goes through a set of
names. The second one decides only where one message with a shortened name could be of two things that rose at once. Here, as in Rust, it is that of the names.
"""

from __future__ import annotations

import argparse
import contextlib
import json
import sys
from collections.abc import Iterable, Iterator
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tests"), str(Path(__file__).resolve().parent)]

from answers import head, line, write, written  # noqa: E402

import leafpeek.plugins.progression_tracker.bag as bag_module  # noqa: E402

BOOK = ROOT / "rust" / "books" / "tracker.jsonl"
AS_IT_IS = "for name in (set(now) | set(sight.newest) | (set() if sight.settled else set(stretch.gone).union(of for of, _ in left))).difference(alone):"
IN_ORDER = AS_IT_IS.replace("for name in ", "for name in sorted(").replace(".difference(alone):", ".difference(alone)):")


def in_order() -> None:
    """Loads `bag.py` again with the one loop in the order of the names. Before anything takes a class from it."""
    text = Path(bag_module.__file__).read_text(encoding="utf-8")
    if text.count(AS_IT_IS) != 1:
        raise SystemExit("bag.py has another loop over the names of a look than this tool knows")
    exec(compile(text.replace(AS_IT_IS, IN_ORDER), bag_module.__file__, "exec"), bag_module.__dict__)


in_order()

from answers_tracker_evenings import bag_evening  # noqa: E402

from leafpeek.plugins.progression_tracker.bag import EMPTY, SLOTS, Bag, Thing  # noqa: E402

Case = tuple[str, str, dict[str, Any]]  # the function, the case and its arguments

# The counting rule alone


def place_of(told: Any) -> Any:
    """A place as the book has it: null when it was not read, 0 for an empty one, "?" for a thing without a name, else the name and the count."""
    return EMPTY if told == 0 else Thing(*told) if isinstance(told, list) else told


def changes(before: dict[str, Any], now: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in now.items() if key not in before or before[key] != value}


def tracker_bag(tab: str, start: float, steps: list[list[Any]]) -> list[dict[str, Any]]:
    """After each step what the rule says, as far as it differs from the step before."""
    bag, places, before, answers = Bag(tab, start), [None] * SLOTS, {}, []
    for what, *given in steps:
        if what == "look":  # only the places that differ from those of the last look
            time, part, changed = given
            for i, told in changed.items():
                places[int(i)] = place_of(told)
            bag.look(time, part, list(places))
        elif what == "ending":
            bag.ending = True
        else:
            getattr(bag, what)(*given)
        now = {f"={name}": [*bag.count(name), bag.checked(name), bag.told_of(name)] for name in sorted(bag.names())}
        now |= {"looked": [[part, float(at)] for part, at in bag.looked().items()], "seen": bag.was_seen(), "unnamed": bag.unnamed(), "from_the_start": bag.from_the_start()}
        answers.append(changes(before, now))
        before = now
    return answers


ASKED = {"tracker_bag": tracker_bag}


# The sequences


class Recorder:
    """Writes down what the tests in tests/ do with a bag, while pytest runs them."""

    def __init__(self) -> None:
        self.bags: list[tuple[str, dict[str, Any]]] = []  # with the test
        self.test, self.inside = "", False

    @contextlib.contextmanager
    def bag(self) -> Iterator[None]:
        kept = {name: getattr(Bag, name) for name in ("__init__", "told", "look", "closed", "forget", "keep")}

        def made(bag, tab, start=0.0):
            kept["__init__"](bag, tab, start)
            bag.steps, bag.shown, bag.ending_told = [], [None] * SLOTS, False
            self.bags.append((self.test, {"tab": tab, "start": start, "steps": bag.steps}))

        def recorded(name):
            def called(bag, *given, **named):
                if self.inside:
                    return kept[name](bag, *given, **named)
                if bag.ending and not bag.ending_told:
                    bag.ending_told = True
                    bag.steps.append(["ending"])
                if name == "look":
                    time, part, places = given
                    told = [0 if one == EMPTY else list(one) if isinstance(one, Thing) else one for one in places]
                    bag.steps.append(["look", time, part, {str(i): one for i, one in enumerate(told) if one != bag.shown[i]}])
                    bag.shown = told
                else:
                    bag.steps.append([name, *given, *named.values()])
                self.inside = True
                try:
                    return kept[name](bag, *given, **named)
                finally:
                    self.inside = False
            return called

        Bag.__init__ = made
        for name in kept.keys() - {"__init__"}:
            setattr(Bag, name, recorded(name))
        try:
            yield
        finally:
            for name, function in kept.items():
                setattr(Bag, name, function)

    def pytest_runtest_setup(self, item) -> None:
        self.test = item.name


def from_the_tests(most: int) -> Iterator[Case]:
    """What tests/test_progression_bag.py does, but for sequences of more than `most` steps."""
    import pytest

    recorder = Recorder()
    with recorder.bag(), contextlib.redirect_stdout(sys.stderr):
        failed = pytest.main(["-q", "-n", "0", "-p", "no:cacheprovider", "--no-header", str(ROOT / "tests" / "test_progression_bag.py")], plugins=[recorder])
    if failed:
        raise SystemExit("a test failed while it was written down")
    said: set[str] = set()
    for test, given in recorder.bags:
        key = json.dumps(given, sort_keys=True)
        if given["steps"] and len(given["steps"]) <= most and key not in said:
            said.add(key)
            yield "tracker_bag", test, given


def lines(cases: Iterable[Case]) -> Iterator[str]:
    yield head("functions")
    for function, case, given in cases:
        yield line({"function": function, "case": case, "arguments": given, "answer": written(ASKED[function](**given))})


def many(first: int, seeds: int, steps: int) -> Iterator[Case]:
    for seed in range(first, first + seeds):
        yield "tracker_bag", f"evening {seed}", bag_evening(seed, steps)


def book() -> Iterator[Case]:
    yield from from_the_tests(200)
    yield from many(0, 12, 400)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("what", choices=["write", "check", "tests", "many"])
    parser.add_argument("file", nargs="?", type=Path)
    parser.add_argument("--first", type=int, default=0)
    parser.add_argument("--seeds", type=int, default=200)
    parser.add_argument("--steps", type=int, default=400)
    given = parser.parse_args()
    if given.what == "check":
        same = list(lines(book()))[1:] == BOOK.read_text(encoding="utf-8").splitlines(keepends=True)[1:]
        print("Python gives the same answers" if same else "Python gives other answers than the book")
        return 0 if same else 1
    if given.what != "write" and given.file is None:
        parser.error("name the file to write")
    file = BOOK if given.what == "write" else given.file
    cases = {"write": book, "tests": lambda: from_the_tests(10**9), "many": lambda: many(given.first, given.seeds, given.steps)}[given.what]()
    print(f"{write(file, lines(cases))} sequences, {file.stat().st_size / 1e6:.2f} MB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
