"""Writes Python's answers for the Progression Tracker in Rust: what it says after each step of many made-up sequences.

    python tools/answers_tracker.py write              Python's answers in rust/books/tracker.jsonl anew, for the sequences that it has
    python tools/answers_tracker.py check              says whether Python still gives the answers of that book, and writes nothing
    python tools/answers_tracker.py choose <files>     makes that book from the sequences of files that the next two wrote
    python tools/answers_tracker.py tests <file>       all sequences of the tests
    python tools/answers_tracker.py many <file> [--first 0] [--seeds 200] [--steps 400]
                                                       evenings for a comparison that is too large to be kept. The same numbers give the same evenings

A line is one sequence, in the form of the book of single functions (tools/answers.py), so that `leafpeek-dev functions` reads it, and a browser too:
- `tracker_bag`: the counting rule for one tab (`bag.py`) alone, with pictures of the tab and messages.
- `tracker`: the whole plugin, given the messages of the plugin protocol, with its files.

Two things in Python would give another answer at each run: the date, which is handed in here, and the order in which `Bag._compare` goes through a set of
names. The second one decides only where one message with a shortened name could be of two things that rose at once. Here, as in Rust, it is that of the names.
"""

from __future__ import annotations

import argparse
import contextlib
import importlib.util
import io
import json
import sys
import tempfile
from collections import Counter
from collections.abc import Iterable, Iterator
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict
from itertools import chain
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

from answers_tracker_evenings import bag_evening, plugin_evening  # noqa: E402

from leafpeek.host.plugins import plain  # noqa: E402
from leafpeek.plugin import State  # noqa: E402
from leafpeek.plugins.progression_tracker.bag import EMPTY, SLOTS, Bag, Thing  # noqa: E402
from leafpeek.plugins.progression_tracker.looks import Looks  # noqa: E402
from leafpeek.plugins.progression_tracker.main import Tracker  # noqa: E402

TESTS = ["bag", "tracker", "looks", "asking", "away", "overview", "evening", "counts"]
Case = tuple[str, str, dict[str, Any]]  # the function, the case and its arguments

# The counting rule alone


def place_of(told: Any) -> Any:
    """A place as the book has it: null when it was not read, 0 for an empty one, "?" for a thing without a name, else the name and the count."""
    return EMPTY if told == 0 else Thing(*told) if isinstance(told, list) else told


def changes(before: dict[str, Any], now: dict[str, Any]) -> dict[str, Any]:
    """What differs from the step before; null for what is gone."""
    return {key: value for key, value in now.items() if key not in before or before[key] != value} | {key: None for key in before if key not in now}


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


# The whole plugin


def difference(before: Any, now: Any) -> Any:
    """How a JSON value changed: None for not at all; an object with the changes by key, or by place in a list as long as before; or, in a list of one, the
    new value. Keys that are gone stand under "-"."""
    if type(before) is type(now) and before == now and json.dumps(before) == json.dumps(now):
        return None
    if isinstance(before, dict) and isinstance(now, dict):
        found = {key: [value] if key not in before else change for key, value in now.items() if key not in before or (change := difference(before[key], value)) is not None}
        gone = [key for key in before if key not in now]
        return found | ({"-": gone} if gone else {})
    if isinstance(before, list) and isinstance(now, list) and len(before) == len(now):
        return {str(i): change for i, (old, new) in enumerate(zip(before, now)) if (change := difference(old, new)) is not None}
    return [now]


def changed(before: Any, change: Any) -> Any:
    """The value after such a change."""
    if change is None:
        return before
    if isinstance(change, list):
        return change[0]
    if isinstance(before, list):
        return [changed(one, change.get(str(i))) for i, one in enumerate(before)]
    now = {key: value for key, value in before.items() if key not in change.get("-", ())}
    return now | {key: changed(now.get(key), one) for key, one in change.items() if key != "-"}


class Program:
    """The plugin as the host starts it: a fresh copy of main.py, which knows nothing but its files."""

    def __init__(self, web: bool, date: Any) -> None:
        spec = importlib.util.spec_from_file_location("tracker_for_the_book", ROOT / "leafpeek" / "plugins" / "progression_tracker" / "main.py")
        self.module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.module)
        self.module._date, self.module.in_a_web_page = date, lambda: web
        self.plugin = self.module.plugin
        self.plugin._out = io.StringIO()

    def receive(self, message: dict[str, Any]) -> dict[str, Any] | None:
        """The drawing that it answers with, if it does."""
        self.plugin.receive(message)
        said = self.plugin._out.getvalue()
        self.plugin._out = io.StringIO()
        return json.loads(said) if said else None


def files_of(folder: Path) -> dict[str, str | None]:
    """The text of each file; for a folder in the place of a file, or a file that may not be read, None."""

    def text(path: Path) -> str | None:
        try:
            return path.read_bytes().decode("utf-8", "backslashreplace") if path.is_file() else None
        except PermissionError:
            return None

    return {path.name: text(path) for path in sorted(folder.iterdir())}


def tracker(web: bool, files: dict[str, str], steps: list[list[Any]]) -> list[dict[str, Any]]:
    """After each step the drawing, the files and the lines of the log, as far as they differ from the step before. The states are changes too."""
    answers, state, date = [], {}, ["2026-12-27T19:58:07-05:00"]
    drawn: dict[str, Any] = {}
    before: dict[str, Any] = {}
    with tempfile.TemporaryDirectory() as made:
        folder, program = Path(made), None
        for name, text in files.items():
            (folder / name).write_bytes(text.encode("utf-8"))
        for what, *given in steps:
            message = None
            if what == "hello":
                program, drawn = Program(web, lambda: date[0]), {}
                message = {"type": "hello", "data_folder": made, "settings": given[0]}
            elif what == "state":
                state = changed(state, given[0])
                message = {"type": "state", **state}
            elif what in ("event", "click", "settings"):
                message = {"type": what, {"event": "event", "click": "id", "settings": "settings"}[what]: given[0]}
            elif what == "date":
                date[0] = given[0]
            elif what == "file":
                if (folder / given[0]).is_file():
                    (folder / given[0]).unlink()
                if given[1] is not None and not (folder / given[0]).exists():
                    (folder / given[0]).write_bytes(given[1].encode("utf-8"))
            elif what == "folder" and given[1]:
                if (folder / given[0]).is_file():
                    (folder / given[0]).unlink()
                (folder / given[0]).mkdir(exist_ok=True)
            elif what == "folder" and (folder / given[0]).is_dir():
                (folder / given[0]).rmdir()
            log, errors = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(log), contextlib.redirect_stderr(errors):
                if message is not None:
                    drawing = program.receive(message)
                    if drawing is not None:
                        drawn = flat(drawing)
                elif what == "goodbye":
                    program.plugin.finish()
            if errors.getvalue():
                raise AssertionError(f"the plugin failed at {what} {given}: {errors.getvalue()}")
            now = drawn | {f"file {name}": text if text is not None else 0 for name, text in files_of(folder).items()}
            answers.append(changes(before, now) | ({"log": log.getvalue()} if log.getvalue() else {}))
            before = now
    return answers


def flat(drawing: dict[str, Any]) -> dict[str, Any]:
    """A drawing with each part, and each value of the data, under a key of its own."""
    # A Mac says this of a folder that is to be removed as a file. In a browser, in Linux and in Rust's files in memory it is the same as for other calls
    drawing = json.loads(json.dumps(drawing).replace("could not save the session: Operation not permitted", "could not save the session: Is a directory"))
    assert drawing["type"] == "draw" and drawing["shapes"] == [] and drawing.keys() == {"type", "shapes", "panel", "overview", "data"}
    parts = {f"{place} {i}": part for place in ("panel", "overview") for i, part in enumerate(drawing[place])}
    return parts | ({} if drawing["data"] is None else {f"data {key}": value for key, value in drawing["data"].items()})


def as_changes(given: dict[str, Any]) -> dict[str, Any]:
    """The same sequence with each state as the change from the one before."""
    steps, before = [], {}
    for what, *rest in given["steps"]:
        if what == "state":
            steps.append(["state", difference(before, rest[0])])
            before = rest[0]
        else:
            steps.append([what, *rest])
    return {"web": given["web"], "files": given.get("files", {}), "steps": steps}


ASKED = {"tracker_bag": tracker_bag, "tracker": tracker}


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


MADE_UP = {"Snow", "Rain"}  # the characters of the tests


def state_message(state: State) -> dict[str, Any]:
    if others := {state.values[name].value for name in ("character_name", "character_name_folded") if name in state.values} - MADE_UP - {None}:
        raise SystemExit(f"{len(others)} character's name is not one of the tests' made-up ones, and shall not come into a file")
    values = {name: {"value": plain(value.value), "read_at": value.read_at, "visible": value.visible} for name, value in state.values.items()}
    return {"time": state.time, "values": values, "areas": {name: asdict(area) for name, area in state.areas.items()}, "scale": state.scale, "text_size": state.text_size,
            "picture_time": state.picture_time, "new_picture_time": state.new_picture_time}


class PluginRecorder:
    """Writes down what the tests do with a `Tracker`, as the messages that a host would have sent."""

    CLICKS = {"start": "Start session", "clear": "Clear", "pause": "Pause", "resume": "Resume", "end": "End", "finish": "Finish", "not_now": "Not now"}

    def __init__(self) -> None:
        self.found: list[tuple[str, dict[str, Any]]] = []
        self.test, self.inside = "", False

    def pytest_runtest_setup(self, item) -> None:
        self.test = item.name

    def files(self, tracker: Any) -> None:
        """What the test itself did in the folder since the last call."""
        now = files_of(tracker.folder)
        for name in tracker.files.keys() | now.keys():
            before, text = tracker.files.get(name, ""), now.get(name, "")
            if name in now and text is None and (name not in tracker.files or before is not None):
                tracker.steps.append(["folder", name, True])
            elif name in tracker.files and before is None and text is not None:
                tracker.steps.append(["folder", name, False])
            if name in now and text is not None and (name not in tracker.files or before != text) or name in tracker.files and name not in now and before is not None:
                tracker.steps.append(["file", name, now.get(name)])

    @contextlib.contextmanager
    def tracker(self) -> Iterator[None]:
        kept = {name: getattr(Tracker, name) for name in ("open", "rows", "add", "close", *self.CLICKS)}

        see = Looks.see

        def seen(looks: Any, state: Any, counts: bool = True) -> None:
            """A test of the looks alone: its pictures as those of a session that has just begun."""
            if not self.inside:
                if not hasattr(looks, "steps"):
                    nothing = State(state.time - 1, {}, {}, picture_time=state.time - 1, new_picture_time=state.time - 1)
                    looks.steps = [["hello", {}], ["state", state_message(nothing)], ["click", "Start session"]]
                    self.found.append((self.test, {"web": False, "files": {}, "steps": looks.steps}))
                looks.steps.append(["state", state_message(state)])
            see(looks, state, counts)

        def message(tracker: Any, name: str, given: tuple[Any, ...]) -> None:
            if name == "open":
                tracker.steps, tracker.told, tracker.files = [["hello", {}]], {}, {}
                self.found.append((self.test, {"web": False, "files": {file: text for file, text in files_of(given[0]).items() if text is not None}, "steps": tracker.steps}))
                return
            self.files(tracker)
            if name in self.CLICKS:
                tracker.steps.append(["click", self.CLICKS[name]])
            elif name == "close":
                tracker.steps.append(["goodbye"])
            elif name == "add":
                event = given[0]
                tracker.steps.append(["event", {"kind": event.kind, "stint": event.stint, "time": event.time, "sequence": event.sequence, "data": plain(event.data)}])
            else:
                state, settings = given[0], dict(given[1]) if len(given) > 1 else {}
                if settings != tracker.told:
                    tracker.told = settings
                    tracker.steps.append(["settings", settings])
                tracker.steps.append(["state", state_message(state)])

        def recorded(name: str) -> Any:
            def called(tracker, *given, **named):
                if self.inside or name != "open" and not hasattr(tracker, "steps"):
                    return kept[name](tracker, *given, **named)
                self.inside = True
                try:
                    message(tracker, name, (*given, *named.values()))
                    return kept[name](tracker, *given, **named)
                finally:
                    self.inside = False
                    if tracker.folder is not None:
                        tracker.files = files_of(tracker.folder)
            return called

        for name in kept:
            setattr(Tracker, name, recorded(name))
        Looks.see = seen
        try:
            yield
        finally:
            Looks.see = see
            for name, function in kept.items():
                setattr(Tracker, name, function)


def from_the_tracker_tests(of: list[str]) -> Iterator[Case]:
    """What the tests of the whole tracker do. A sequence in which the plugin itself fails, as with a state that no host sends, is left out."""
    import pytest

    recorder, tests = PluginRecorder(), ROOT / "tests"
    with recorder.tracker(), contextlib.redirect_stdout(sys.stderr):
        pytest.main(["-q", "-n", "0", "-p", "no:cacheprovider", "--no-header", "-m", "not owner_data", *(str(tests / f"test_progression_{name}.py") for name in of)],
                    plugins=[recorder])
    said: set[str] = set()
    for test, given in recorder.found:
        if len(given["steps"]) == 1:  # only opened: so that it says what it found, it draws once and begins a session
            given["steps"] += [["state", state_message(State(time, {}, {}, picture_time=time, new_picture_time=time))] for time in (100.0, 101.0)]
            given["steps"].insert(2, ["click", "Resume"])
        case = as_changes(given)
        key = json.dumps(case, sort_keys=True)
        try:
            tracker(**case)
        except Exception as error:
            print(f"left out: {test}: {type(error).__name__} {str(error)[:300]}", file=sys.stderr)
            continue
        if key not in said:
            said.add(key)
            yield "tracker", test, case


def from_the_tests() -> Iterator[Case]:
    """What tests/test_progression_bag.py does."""
    import pytest

    recorder = Recorder()
    with recorder.bag(), contextlib.redirect_stdout(sys.stderr):
        failed = pytest.main(["-q", "-n", "0", "-p", "no:cacheprovider", "--no-header", str(ROOT / "tests" / "test_progression_bag.py")], plugins=[recorder])
    if failed:
        raise SystemExit("a test failed while it was written down")
    said: set[str] = set()
    for test, given in recorder.bags:
        key = json.dumps(given, sort_keys=True)
        if given["steps"] and key not in said:
            said.add(key)
            yield "tracker_bag", test, given


def lines(cases: Iterable[Case]) -> Iterator[str]:
    yield head("functions")
    for function, case, given in cases:
        yield line({"function": function, "case": case, "arguments": given, "answer": written(ASKED[function](**given))})


def many(first: int, seeds: int, steps: int) -> Iterator[Case]:
    for seed in range(first, first + seeds):
        yield "tracker_bag", f"evening {seed}", bag_evening(seed, steps)
        yield "tracker", f"evening {seed}", as_changes(plugin_evening(seed, steps))


class Ways:
    """Which ways through the plugin's Python a sequence takes: each pair of lines that ran one after the other."""

    OF = tuple(f"progression_tracker/{name}.py" for name in ("main", "bag", "looks"))

    def __init__(self) -> None:
        self.found: set[tuple[str, int, int]] = set()

    def called(self, frame: Any, event: str, _: Any) -> Any:
        file = frame.f_code.co_filename
        if not file.endswith(self.OF):
            return None
        before = 0

        def ran(frame: Any, event: str, _: Any) -> Any:
            nonlocal before
            line = -1 if event == "return" else frame.f_lineno
            self.found.add((file, before, line))
            before = line
            return ran

        return ran


def ways_of(row: str) -> set[tuple[str, int, int]]:
    given, seen = json.loads(row), Ways()
    sys.settrace(seen.called)
    try:
        ASKED[given["function"]](**given["arguments"])
    finally:
        sys.settrace(None)
    return seen.found


def chosen(files: list[Path], room: int, times: int) -> Iterator[Case]:
    """The sequences of these files that are worth their room in the book: each way through the plugin's Python shall be taken by `times` of them, if there
    are so many, and the ones come first that take the most ways still wanted for their length. No more than `room` bytes."""
    asked = list(dict.fromkeys(row for file in files for row in file.read_text(encoding="utf-8").splitlines()[1:]))
    with ProcessPoolExecutor() as programs:
        ways = dict(zip(asked, programs.map(ways_of, asked, chunksize=8), strict=True))
    left = Counter({way: times for found in ways.values() for way in found})
    while ways:
        row = max(ways, key=lambda row: len(ways[row]) / len(row))
        found = ways.pop(row)
        if not found:
            return
        if len(row.encode()) > room:
            continue
        room -= len(row.encode())
        left.subtract(found)
        if enough := {way for way in found if left[way] <= 0}:
            ways = {row: ways - enough for row, ways in ways.items()}
        given = json.loads(row)
        yield given["function"], given["case"], given["arguments"]


def apart(every: int = 1) -> list[str]:
    """The cases of the book, or each so-many-th of them, to which Python now gives another answer."""
    asked = BOOK.read_text(encoding="utf-8").splitlines()[1:][::every]
    return [given["case"] for line in asked if (given := json.loads(line)) and json.loads(json.dumps(written(ASKED[given["function"]](**given["arguments"])))) != given["answer"]]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("what", choices=["choose", "write", "check", "tests", "many"])
    parser.add_argument("files", nargs="*", type=Path)
    parser.add_argument("--every", type=int, default=1, help="check: only each so-many-th sequence")
    parser.add_argument("--first", type=int, default=0)
    parser.add_argument("--seeds", type=int, default=200)
    parser.add_argument("--steps", type=int, default=400)
    parser.add_argument("--times", type=int, default=3, help="choose: how many sequences shall take each way through the plugin")
    parser.add_argument("--only", nargs="+", choices=TESTS, default=TESTS, help="tests: only these files of tests/test_progression_….py")
    given = parser.parse_args()
    if given.what == "check":
        others = apart(given.every)
        print("Python gives other answers than the book in: " + ", ".join(others) if others else "Python gives the same answers")
        return 1 if others else 0
    if given.what == "write":
        kept = [json.loads(row) for row in BOOK.read_text(encoding="utf-8").splitlines()[1:]]
        file, cases = BOOK, ((one["function"], one["case"], one["arguments"]) for one in kept)
    elif not given.files:
        parser.error("name a file")
    elif given.what == "choose":
        file, cases = BOOK, iter(list(chosen(given.files, 1_950_000, given.times)))
    else:
        file = given.files[0]
        cases = chain(from_the_tests() if "bag" in given.only else (), from_the_tracker_tests([name for name in given.only if name != "bag"])) if given.what == "tests" else many(given.first, given.seeds, given.steps)
    print(f"{write(file, lines(cases))} sequences, {file.stat().st_size / 1e6:.2f} MB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
