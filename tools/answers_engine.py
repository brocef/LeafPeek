"""Writes Python's answers for the engine in Rust: what its parts that remember something say after each step of many sequences.

    python tools/answers_engine.py write            rust/books/engine.jsonl.gz
    python tools/answers_engine.py asked <file> --steps-file <file>
                                                    the sequences that `tests` wrote down, asked again
    python tools/answers_engine.py check            says whether Python still gives the answers of that book, and writes nothing
    python tools/answers_engine.py tests <file>     all sequences that the Python tests make, also those that the book leaves out
    python tools/answers_engine.py many <file> [--first 0] [--seeds 300]
                                                    random sequences for a comparison that is too large to be kept. The same numbers give the same ones

A line is one sequence, in the form of the book of single functions (tools/answers.py), so that `leafpeek-dev functions` reads it, and a browser too:
- `engine_state`: `GameState`, with the readings of each picture; after each step the events and what changed in the values
- `engine_group`: the rules of the level and the EXP (`LevelAndExp`) alone; `engine_need`: how two readings of them stand to each other
- `engine_whereabouts`, `engine_before_play`, `engine_asking`, `engine_rate`, `engine_display`: the class of that name, step by step
- `engine_learning`: `tools/answers_engine_learning.py`

The sequences are those of the Python tests, written down while pytest runs them, and random ones."""

from __future__ import annotations

import argparse
import contextlib
import dataclasses
import gzip
import json
import random
import sys
from collections.abc import Callable, Iterable, Iterator, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tests"), str(Path(__file__).resolve().parent), str(ROOT)]  # `conftest` is that of the tests

import numpy as np  # noqa: E402
import answers_engine_chosen as chosen  # noqa: E402
import answers_engine_learning as learning  # noqa: E402
from answers import head, line, write  # noqa: E402
from answers_packed import plain, written  # noqa: E402

from leafpeek.builtin import before_play as book_module  # noqa: E402
from leafpeek.builtin import exp_need  # noqa: E402
from leafpeek.builtin import status_bar  # noqa: E402
from leafpeek.engine.asking import Asking  # noqa: E402
from leafpeek.engine.before_play import BeforePlay  # noqa: E402
from leafpeek.engine.inputs import Observation  # noqa: E402
from leafpeek.engine.loop import BUILT_IN_EXTENSIONS  # noqa: E402
from leafpeek.engine.reading_status import PictureRate  # noqa: E402
from leafpeek.engine.state import GameState  # noqa: E402
from leafpeek.engine.whereabouts import Look, Whereabouts  # noqa: E402
from leafpeek.extend import Reading  # noqa: E402
from leafpeek.frames.parts import Parts  # noqa: E402
from leafpeek.platform.base import CaptureReason, GameWindow, Rect, Size  # noqa: E402

BOOK = ROOT / "rust" / "books" / "engine.jsonl.gz"
Step = list[Any]
Case = tuple[str, str, dict[str, Any]]  # the function, the case and its arguments
TESTS = ("test_state", "test_parts_state", "test_exp_need", "test_events_command", "test_gains", "test_whereabouts", "test_channels_under_box", "test_before_play", "test_asking",
         "test_picture_rate", "test_reading_status", "test_status_bar")
PIXEL = np.zeros((1, 1, 3), np.uint8)  # where only counts whether there is a picture



def packed(file: Path, lines: Iterable[str]) -> int:
    """Writes a book of the repository, as `answers.write` does, but packed: the same lines give the same bytes."""
    text = list(lines)
    file.write_bytes(gzip.compress("".join(text).encode("utf-8"), 9, mtime=0))
    return len(text) - 1


def lines_of(file: Path) -> list[str]:
    return gzip.decompress(file.read_bytes()).decode("utf-8").splitlines()


# The forms


@dataclass(frozen=True)
class AsWritten:
    """Stands for a shop, an inventory or the like that comes back from a book. A state only asks of it whether it is equal to another."""

    told: Any

    def __hash__(self) -> int:
        return hash(json.dumps(self.told, sort_keys=True))


def value_of(value: Any) -> Any:
    """A reading's value: numbers and texts as they are, and every other kind under the name that Rust has for it."""
    if isinstance(value, AsWritten):
        return value.told
    if value is None or isinstance(value, (bool, int, float, str)):
        return written(value)
    if isinstance(value, tuple):
        kinds = {type(one).__name__ for one in value if one is not None}
        name = {"Description": "Descriptions", "EquipmentNumbers": "EquipmentNumbers", "GainLine": "Gains", "int": "Places"}[kinds.pop()] if kinds else "Gains" if value else "Descriptions"
        return {name: written(value)}
    return {type(value).__name__: written(value)}


def reading_of(reading: Reading) -> list[Any]:
    return [value_of(reading.value), reading.reason]


def bare(value: Any) -> Any:
    """A value in an answer: there it stands without the name of its kind."""
    return next(iter(value.told.values())) if isinstance(value, AsWritten) else written(value)


def value_from(told: Any) -> Any:
    if not isinstance(told, dict) or told.keys() == {"f64"}:
        from answers import read_back

        return read_back(told)
    return AsWritten(told)


def window_of(window: GameWindow | None) -> list[int] | None:
    return None if window is None else [window.id, window.drawing.width, window.drawing.height]


def window_from(told: list[int] | None) -> GameWindow | None:
    return None if told is None else GameWindow(told[0], "wine", "MapleStory", Rect(0, 0, told[1], told[2]), Size(told[1], told[2]))


def parts_of(parts: Parts | None) -> dict[str, Any] | None:
    return None if parts is None else {"start": written(parts.start), "exact": parts.exact, "places": None if parts.places is None else {name: list(at) for name, at in parts.places.items()}}


def parts_from(told: dict[str, Any] | None) -> Parts | None:
    if told is None:
        return None
    return Parts(None if told["start"] is None else tuple(told["start"]), told["exact"], None if told["places"] is None else {name: tuple(at) for name, at in told["places"].items()})


def seen_of(seen: Observation) -> dict[str, Any]:
    """An observation without its pixels, of which only counts whether there are any."""
    reason = None if seen.reason is None else seen.reason.value
    return {"time": written(float(seen.time)), "window": window_of(seen.window), "reason": reason, "again": seen.again, "parts": parts_of(seen.parts)}


def seen_from(told: dict[str, Any], pixels: np.ndarray = PIXEL) -> Observation:
    reason = None if told["reason"] is None else CaptureReason(told["reason"])
    return Observation(number(told["time"]), window_from(told["window"]), pixels if reason is None else None, reason, told["again"], parts_from(told["parts"]))


def number(told: Any) -> float:
    from answers import read_back

    return read_back(told)


def data_of(data: Mapping[str, Any]) -> list[list[Any]]:
    """What an event says, in its order. That of the names in `old` and `new` says nothing: in Python a level that was worked out stands last."""
    def one(value: Any) -> Any:
        return {name: said(it) for name, it in value.items()} if isinstance(value, Mapping) else said(value)

    def said(value: Any) -> Any:
        return bare(list(value) if isinstance(value, tuple) else value)

    return [[name, one(value)] for name, value in data.items()]


def events_of(events: Iterable[Any]) -> list[Any]:
    return [[e.kind, e.stint, written(float(e.time)), e.sequence, e.frequent, data_of(e.data)] for e in events]


def values_of(values: Mapping[str, Any]) -> dict[str, Any]:
    return {name: [bare(it.value), written(float(it.read_at)), it.visible] for name, it in values.items()}


def changes(before: dict[str, Any], now: dict[str, Any]) -> dict[str, Any]:
    """What is new or different, and `None` for what is gone."""
    return {key: value for key, value in now.items() if key not in before or before[key] != value} | {key: None for key in before.keys() - now.keys()}


def state_after(state: GameState, before: dict[str, Any]) -> tuple[Any, dict[str, Any]]:
    return state_after_values(state.snapshot(), before)


def state_after_values(values: Mapping[str, Any], before: dict[str, Any]) -> tuple[Any, dict[str, Any]]:
    """What changed in the values, with the order of their names where that did; and all of them as they are now."""
    now = values_of(values)
    order = [list(now)] if list(now) != list(before) else []
    return [changes(before, now), *order], now


# The parts: after each step, what they say


def engine_state(panels: str, steps: list[Step]) -> list[Any]:
    state, readings, before, answers = GameState([status_bar.EXTENSION] if panels == "status_bar" else BUILT_IN_EXTENSIONS), {}, {}, []
    for what, *given in steps:
        if what == "observe":
            time, window, changed, again, unseen, unneeded = given
            readings = {name: told for name, told in (readings | changed).items() if told is not None}
            read = {name: Reading.none(reason) if value is None else Reading.of(value_from(value)) for name, (value, reason) in readings.items()}
            events = state.observe(number(time), window_from(window), read, again=again, unseen=frozenset(unseen), unneeded=frozenset(unneeded))
        elif what == "no_picture":
            events = state.no_picture(number(given[0]), CaptureReason(given[1]))
        elif what == "report":
            events = state.report(number(given[0]), given[1])
        else:
            events = [state.make(given[0], number(given[1]), given[2], {})]
        said, before = state_after(state, before)
        answers.append([events_of(events), *said])
    return answers


def engine_group(old: Any, held: Any, later: Any, missing: list[str], first: bool) -> Any:
    """The rules for the level and the EXP: `old` is accepted, `held` waits, `later` comes. `missing`: what `later` lacks when it is completed; `first`: then nothing
    is accepted yet."""
    from answers import read_back

    group, (old, held, later) = status_bar.LevelAndExp(), (read_back(one) for one in (old, held, later))
    completed = group.complete(None if first else old, {name: value for name, value in later.items() if value is not None and name not in missing})
    return [bool(group.is_unusual(old, later)), group.resolve(old, held, later), None if completed is None else [[name, written(completed[name])] for name in group.values],
            group.identity_signal(old, later), group.continuity(old, later)]


def look_from(told: Any) -> Look | None:
    from leafpeek.builtin.change_channel import ChannelWindow

    return None if told is None else Look(told[0], None if told[1] is None else tuple(told[1]), None if told[2] is None else ChannelWindow(*told[2]))


def screen_from(told: Any) -> Any:
    from leafpeek.builtin.world_channel import Seen

    return None if told is None else Seen(**told)


def engine_whereabouts(twice: bool, steps: list[Step]) -> list[Any]:
    where, answers = Whereabouts(twice), []
    for seen, screen, game, known, fills, look, cash_shop in steps:
        entered = where.see(seen_from(seen), screen_from(screen), game, known, fills, look_from(look), cash_shop)
        world = None if where.server is None else [where.server, written(float(where.read_at))]
        channel = None if where.channel is None else [where.channel, written(float(where.channel_at)), where.in_window]
        answers.append([bool(entered), world, channel, None if where.since is None else written(float(where.since))])
    return answers


@contextlib.contextmanager
def book_is(shown: bool) -> Iterator[None]:
    kept, book_module.book_at = book_module.book_at, lambda pixels: pixels if shown else None
    try:
        yield
    finally:
        book_module.book_at = kept


def engine_before_play(steps: list[Step]) -> list[Any]:
    """Each step says too whether the picture shows the book, which is searched for elsewhere."""
    before, answers = BeforePlay(), []
    for seen, game, book in steps:
        with book_is(book):
            found = before.see(seen_from(seen), game)
        answers.append([found is not None, before.on, before.played])
    return answers


def areas_from(told: dict[str, Any]) -> dict[str, Any]:
    from leafpeek.engine.analysis import ReadArea

    return {name: ReadArea(**it) for name, it in told.items()}


PANEL_OF = {reader.name: reader.panel for extension in BUILT_IN_EXTENSIONS for reader in extension.readers}


def engine_asking(steps: list[Step]) -> list[Any]:
    asking, answers = Asking(), []
    for what, *given in steps:
        said = None
        if what == "taken":
            asking.taken(given[0], None if given[1] is None else tuple(given[1]))
        elif what == "seen":
            now, size, parts, areas, lost = given
            asking.seen(number(now), tuple(size), parts_from(parts), areas_from(areas), PANEL_OF, set(lost))
        elif what == "refused":
            asking.refused(given[0], number(given[1]))
        elif what == "agreed":
            asking.agreed()
        else:  # disagreed, resized, current: a time; named: a number
            said = getattr(asking, what)(number(given[0]))
        if isinstance(said, dict) and what == "named":
            said = [[name, list(at)] for name, at in said.items()]
        answers.append([written(said), asking.scale])
    return answers


def engine_rate(steps: list[Any]) -> list[Any]:
    rate, answers = PictureRate(), []
    for time in steps:
        answers.append(rate.end() if time is None else rate.picture(number(time)))
    return answers


def engine_display(steps: list[Step]) -> list[Any]:
    """Each step: the picture's size, the level's reason (None where it is not there at all, "" where it reads), or "clear"."""
    count, answers = status_bar.DisplayModeCount(), []
    for height, width, reason in steps:
        if height is None:
            answers.append([bool(count.clear()), count.notice])
            continue
        readings = {} if reason is None else {"level": Reading.none(reason) if reason else Reading.of(41), "hp": Reading.none(reason or "covered")}
        found = count.seen(readings, np.broadcast_to(np.uint8(0), (height, width, 3)))
        answers.append([bool(found.began), bool(found.ended), [written(float(scale)) for scale in found.scales], count.notice, {name: it.reason for name, it in found.readings.items()}])
    return answers


def engine_need(old: Any, new: Any) -> Any:
    """How two readings of the level and EXP stand to each other."""
    from answers import read_back
    old, new = read_back(old), read_back(new)
    able = None not in (old["exp"], old["exp_percent"], new["exp"], new["exp_percent"])
    return [written(exp_need.need(old)), written(exp_need.need(new)), exp_need.may_be_same(old, new) if able else None, exp_need.relation(old, new)]


def engine_bright(size: list[int], spots: list[Any], parts: Any) -> bool | None:
    """Whether a picture shows the game as in play: a black one with these spots, each its top, left, height, width and grey."""
    from leafpeek.engine.whereabouts import bright

    pixels = np.zeros((*size, 3), np.uint8)
    for top, left, height, width, grey in spots:
        pixels[top:top + height, left:left + width] = grey
    found = bright(pixels, parts_from(parts))
    return None if found is None else bool(found)


ASKED: dict[str, Callable[..., Any]] = {one.__name__: one for one in (
    engine_state, engine_group, engine_need, engine_whereabouts, engine_before_play, engine_asking, engine_rate, engine_display, engine_bright)} | learning.ASKED


# What the Python tests do


class Recorder:
    """Writes down what the tests in tests/ do with these classes, while pytest runs them."""

    def __init__(self) -> None:
        self.made: list[tuple[str, str, dict[str, Any], Any]] = []  # the test, the function, its arguments, and the object, so that no other one takes its place in memory
        self.steps: dict[int, list[Any]] = {}
        self.test, self.inside = "", False

    def pytest_runtest_setup(self, item: Any) -> None:
        self.test = item.name

    def begin(self, function: str, it: Any, **arguments: Any) -> None:
        self.steps[id(it)] = steps = []
        self.made.append((self.test, function, {**arguments, "steps": steps}, it))

    def follow(self, kept: list[Any], owner: type, name: str, step: Callable[..., Any]) -> None:
        """From now on `step(object, *given)` is called before each call from outside, and its answer is one more step. `begin` gives none."""
        original = getattr(owner, name)
        kept.append((owner, name, original))

        def called(it: Any, *given: Any, **named: Any) -> Any:
            if self.inside:
                return original(it, *given, **named)
            self.inside = True
            try:
                made = step(it, *given, **named)
                if made is not None and id(it) in self.steps:
                    self.steps[id(it)].append(made)
                return original(it, *given, **named)
            finally:
                self.inside = False

        setattr(owner, name, called)

    @contextlib.contextmanager
    def listening(self) -> Iterator[None]:
        kept: list[Any] = []
        try:
            self.follow_all(kept)
            yield
        finally:
            for owner, name, original in reversed(kept):
                setattr(owner, name, original)

    def follow_all(self, kept: list[Any]) -> None:
        def state(it: GameState, extensions: Any) -> None:
            extensions = list(extensions)
            if extensions in ([status_bar.EXTENSION], list(BUILT_IN_EXTENSIONS)):  # Rust has no others
                it.recorded = {}
                self.begin("engine_state", it, panels="status_bar" if len(extensions) == 1 else "all")

        def observe(it: GameState, time: float, window: GameWindow, readings: Any, again: bool = False, unseen: Any = frozenset(), unneeded: Any = frozenset()) -> Any:
            now = {name: reading_of(reading) for name, reading in readings.items()}
            before, it.recorded = getattr(it, "recorded", {}), now
            return ["observe", written(float(time)), window_of(window), changes(before, now), again, sorted(unseen), sorted(unneeded)]

        self.follow(kept, GameState, "__init__", state)
        self.follow(kept, GameState, "observe", observe)
        self.follow(kept, GameState, "no_picture", lambda it, time, reason: ["no_picture", written(float(time)), reason.value])
        self.follow(kept, GameState, "report", lambda it, time, text: ["report", written(float(time)), text])
        self.follow(kept, GameState, "make", lambda it, kind, time, frequent, data: ["make", kind, written(float(time)), frequent])

        def see(it: Whereabouts, seen: Observation, shown: Any, game: bool, known: bool, fills: bool = True, look: Look | None = None, cash_shop: bool = False) -> Any:
            its = None if look is None else [look.bright, None if look.map is None else list(look.map), None if look.window is None else [look.window.server, look.window.channel]]
            return [seen_of(seen), None if shown is None else written(shown), bool(game), bool(known), bool(fills), its, bool(cash_shop)]

        self.follow(kept, Whereabouts, "__init__", lambda it, twice=False: self.begin("engine_whereabouts", it, twice=twice))
        self.follow(kept, Whereabouts, "see", see)

        self.follow(kept, BeforePlay, "__init__", lambda it: self.begin("engine_before_play", it))
        look = BeforePlay.see
        kept.append((BeforePlay, "see", look))

        def with_book(it: BeforePlay, seen: Observation, game: bool) -> Any:
            found = look(it, seen, game)
            self.steps[id(it)].append([seen_of(seen), bool(game), found is not None])
            return found

        BeforePlay.see = with_book

        def seen(it: Asking, now: float, size: Any, parts: Any, areas: Any, panel_of: Any, lost: Any) -> Any:
            return ["seen", written(float(now)), list(size), parts_of(parts), written(dict(areas)), sorted(lost)] if set(areas) <= set(PANEL_OF) else None

        self.follow(kept, Asking, "__init__", lambda it: self.begin("engine_asking", it))
        self.follow(kept, Asking, "seen", seen)
        self.follow(kept, Asking, "taken", lambda it, kind, size=None: ["taken", kind, None if size is None else list(size)])
        self.follow(kept, Asking, "refused", lambda it, kind, now: ["refused", kind, written(float(now))])
        self.follow(kept, Asking, "agreed", lambda it: ["agreed"])
        self.follow(kept, Asking, "named", lambda it, asked: ["named", asked] if type(asked) is int else None)
        for name in ("disagreed", "resized", "current"):
            self.follow(kept, Asking, name, lambda it, now, name=name: [name, written(float(now))])

        self.follow(kept, PictureRate, "__init__", lambda it: self.begin("engine_rate", it))
        self.follow(kept, PictureRate, "picture", lambda it, time: written(float(time)))
        original = PictureRate.end
        kept.append((PictureRate, "end", original))

        def end(it: PictureRate) -> None:
            if not self.inside:
                self.steps[id(it)].append(None)
            original(it)

        PictureRate.end = end
        learning.follow_all(self, kept)


def of_the_tests() -> list[Case]:
    """Every sequence of the Python tests that Rust can follow, named after its test. Each one once."""
    import pytest

    recorder = Recorder()
    with recorder.listening():
        files = [str(ROOT / "tests" / f"{name}.py") for name in (*TESTS, *learning.TESTS)]
        # Nothing of the owner's recordings, which show the names of players, may come into a book.
        done = pytest.main(["-q", "-p", "no:cacheprovider", "-n", "0", "-m", "not owner_data", "-k", learning.WITHOUT, *files], plugins=[recorder])
    if done not in (0, pytest.ExitCode.OK):
        raise SystemExit("a test fails, so its sequence would be of no use")
    found, known = [], set()
    for test, function, arguments, _ in recorder.made:
        if not learning.usable(arguments):
            continue
        text = json.dumps([function, arguments])
        if arguments["steps"] and text not in known:
            known.add(text)
            found.append((function, test, arguments))
    return list(thinned(found, MOST_AT_ALL))


MOST_AT_ALL = 300  # sequences of one test function: that of the made evenings alone makes 45,000 that are nearly the same


def thinned(cases: Iterable[Case], most: int) -> Iterator[Case]:
    """At most so many of one part and one test function, spread over all that it makes."""
    groups: dict[tuple[str, str], list[Case]] = {}
    for one in cases:
        groups.setdefault((one[0], one[1].split("[")[0]), []).append(one)
    for found in groups.values():
        yield from found[::max(1, -(-len(found) // most))]


# Random sequences


def times(rng: random.Random, usual: float = 0.25) -> Iterator[float]:
    """Mostly a quarter of a second apart, sometimes exactly at a limit of the rules, sometimes long."""
    now, near = rng.choice([0.0, 0.1, 100.0]), rng.random() < 0.5  # `near`: with pauses just below and just above the limits too
    while True:
        yield now
        if near and rng.random() < 0.2:
            now += rng.choice([0.49, 0.51, 0.97, 0.99, 1.02, 1.24, 1.27, 1.47, 1.52, 1.97, 2.02, 2.47, 2.53, 4.95, 5.1, 9.9, 10.2])
            continue
        now += rng.choice([usual] * 12 + [0.35, 0.5, 0.6, 1.0, 1.25, 1.5, 1.75, 2.0, 2.5, 3.0, 5.0, 10.0, 60.0, 400.0])


REASONS = [reason.value for reason in CaptureReason]
FORMATS = ["number_and_percent", "number", "percent"]


def random_state(rng: random.Random, length: int) -> dict[str, Any]:
    """A player whose numbers rise, fall and are misread, with gaps, other characters and other windows."""
    values: dict[str, Any] = {"level": 41, "exp": 1000, "exp_percent": 50.0, "exp_format": FORMATS[0], "hp": 100, "hp_max": 200, "mp": 10, "mp_max": 20,
                              "character_name": "Snow", "character_name_folded": "snow", "job": "Bandit"}
    shown, steps, window = {name: [written(value), ""] for name, value in values.items()}, [], [7, 1366, 768]
    before: dict[str, Any] = {}
    unread = rng.choice([0.06, 0.06, 0.4])  # how often the level is missing, so that it is worked out from the EXP

    def change() -> None:
        kind = rng.randrange(14)
        if kind < 4:
            values["exp"] += rng.choice([-300, 1, 5, 40, 400, 5000])
            values["exp_percent"] = max(0.0, min(99.99, round(values["exp_percent"] + rng.choice([-10.0, 0.0, 0.01, 0.5, 5.0, 40.0]), 2)))
        elif kind < 6:
            values["level"] = max(1, values["level"] + rng.choice([-1, 1, 1, 1, 2, 10]))
            values["exp"], values["exp_percent"] = rng.choice([0, 12, 1000]), rng.choice([0.0, 0.01, 50.0])
        elif kind < 9:
            values["hp"], values["mp"] = rng.randrange(0, 220), rng.randrange(0, 22)
        elif kind == 9:
            values["hp_max"] = rng.choice([200, 210, 250])
        elif kind == 10:
            name = rng.choice(["Snow", "SnowI", "Snowl", "Frost"])
            values["character_name"], values["character_name_folded"] = name, name.replace("I", "l").lower()
            values["level"], values["job"] = rng.choice([(41, "Bandit"), (12, "Beginner"), (values["level"], values["job"])])
        elif kind == 11:
            values["job"] = rng.choice(["Bandit", "Chief Bandit"])
        else:
            values["exp_format"] = rng.choice(FORMATS)

    for time in times(rng):
        if len(steps) == length:
            break
        at, kind = written(time), rng.randrange(40)
        if kind == 0:
            steps.append(["no_picture", at, rng.choice(REASONS)])
            continue
        if kind == 1:
            window = [rng.choice([7, 8]), *rng.choice([(1366, 768), (1920, 1080)])]
        if rng.random() < 0.4:
            change()
        away = rng.random() < 0.08
        now = {}
        for name, value in values.items():
            missing = away or rng.random() < (unread if name == "level" else 0.06) or values["exp_format"] == "percent" and name == "exp" or values["exp_format"] == "number" and name == "exp_percent"
            now[name] = [None, "covered"] if missing else [written(value), ""]
        if now["hp"][0] is not None and now["hp_max"][0] is not None and values["hp"] > values["hp_max"]:
            now["hp"] = now["hp_max"] = [None, "disagree"]
        unseen = sorted(now) if rng.random() < 0.05 else rng.sample(sorted(now), 2) if rng.random() < 0.05 else []
        unneeded = rng.sample(sorted(now), 2) if rng.random() < 0.02 else []
        steps.append(["observe", at, window, changes(before, now), rng.random() < 0.15, unseen, unneeded])
        before = now
    return {"panels": "status_bar", "steps": steps}


def random_group(rng: random.Random) -> dict[str, Any]:
    level, exp, percent = rng.choice([1, 9, 10, 41, 199, 200]), rng.choice([0, 1, 1000, 12345]), rng.choice([0.0, 0.01, 12.34, 50.0, 99.99])

    def near() -> dict[str, Any]:
        one = {"level": level + rng.choice([-1, 0, 0, 0, 1, 1, 2]), "exp": max(0, exp + rng.choice([-1000, -1, 0, 0, 1, 50, 9999])),
               "exp_percent": max(0.0, min(100.0, round(percent + rng.choice([-50.0, -0.01, 0.0, 0.0, 0.01, 1.0, 50.0]), 2))), "exp_format": rng.choice(FORMATS)}
        if rng.random() < 0.3:
            one["level"] = None
        return one

    missing = rng.choice([["level"], ["level"], ["level"], [], ["exp"], ["level", "exp"], ["exp_percent"], ["level", "exp_format"]])
    return {"old": written(near()), "held": written(near()), "later": written(near()), "missing": missing, "first": rng.random() < 0.15}


def random_need(rng: random.Random) -> dict[str, Any]:
    """Two readings of a level, or of two levels beside each other; the percentages also exactly at the limits."""
    need = rng.choice([15, 34, 1000, 200_000, 391_160, 5_000_000])
    more = rng.choice([1.0, 1.0, 1.0, 0.98, 0.995, 1.005, 1.03, 1.1, 1.349, 1.35, 1.6])

    def one(need: float) -> dict[str, Any]:
        percent = rng.choice([0.0, 0.01, 0.02, 0.49, 0.5, 0.51, 99.99, *[round(rng.uniform(0, 100), 2) for _ in range(6)]])
        exp = round(need * percent / 100) + rng.choice([0, 0, 0, 1, -1])
        return {"level": rng.choice([None, None, None, 41, 42, 43]), "exp": None if rng.random() < 0.04 else max(0, exp), "exp_percent": None if rng.random() < 0.04 else percent}

    return {"old": written(one(need)), "new": written(one(need * more))}


PLACES = [None, None, None, None, None, {"status_bar": [0, 700, 1366, 60]}, {"minimap": [0, 0, 200, 200]}]
WORLDS = [None, "Windia", "Scania"]


def random_seen(rng: random.Random, time: float, window: list[int]) -> dict[str, Any]:
    if rng.random() < 0.12:
        reason = rng.choice(REASONS)
        return {"time": written(time), "window": None if reason == "window_gone" else rng.choice([None, window]), "reason": reason, "again": False, "parts": None}
    places = rng.choice(PLACES)
    parts = None if places is None and rng.random() < 0.7 else {"start": rng.choice([None, [0, 0], [1, 0]]), "exact": False, "places": places}
    return {"time": written(time), "window": window, "reason": None, "again": rng.random() < 0.2, "parts": parts}


def random_whereabouts(rng: random.Random, length: int) -> dict[str, Any]:
    """Logins, channels and play in long stretches of the same kind, so that something is entered, and with breaks at every place."""
    steps, window, stage, ring, world, channel, street = [], [7, 1366, 768], "login", 3, "Windia", 3, "Perion"
    from leafpeek.builtin import world_channel

    worlds = sorted({name for name in getattr(world_channel, "WORLDS", ("Windia",))})
    calm = rng.random() < 0.6  # then nothing is missing or misread, so that worlds are entered
    for time in times(rng):
        if len(steps) == length:
            break
        if rng.random() < 0.25:
            order = ["login", "channels", "box", "gone", "characters", "dark", "game", "game", "window", "shop"]
            stage = order[(order.index(stage) + 1) % len(order)] if rng.random() < 0.8 else rng.choice(order)
        if rng.random() < 0.05:
            window = [rng.choice([7, 8]), 1366, 768]
        if rng.random() < 0.08:
            ring, world, channel, street = rng.choice([1, 3, 3, 9, 20]), rng.choice(worlds), rng.randrange(1, 21), rng.choice(["Perion", "Ellinia"])
        seen = random_seen(rng, time, window)
        if calm and (seen["reason"] is not None or seen["parts"] is not None):
            seen |= {"reason": None, "parts": None, "window": window}
        screen = None
        if stage in ("login", "channels", "box", "gone", "characters"):
            screen = {"screen": {"login": "login", "characters": "characters"}.get(stage, "channels"), "scroll": stage in ("channels", "box"), "world": None, "connecting": stage == "box", "grid": False, "ring": None}
            if stage in ("channels", "box"):
                screen |= {"world": None if rng.random() < 0.1 else world, "grid": rng.random() < 0.95, "ring": None if rng.random() < 0.15 else ring}
            if rng.random() < 0.04:
                screen["screen"] = None
            if rng.random() < 0.04:
                screen["scroll"] = None
        game = stage in ("game", "window") and rng.random() < 0.95
        look = None
        if seen["reason"] is None and not seen["again"] and rng.random() < 0.95:
            look = [stage in ("game", "window"), None if rng.random() < 0.3 else ["Victoria Road", street], ["Windia", channel] if stage == "window" and rng.random() < 0.8 else None]
        if seen["reason"] is not None:
            screen, game, look = None, False, None
        steps.append([seen, screen, game, calm or rng.random() < 0.96, rng.random() < 0.8, look, stage == "shop" and rng.random() < 0.9])
    return {"twice": rng.random() < 0.5, "steps": steps}


def random_before_play(rng: random.Random, length: int) -> dict[str, Any]:
    steps, stage, window = [], 0, [7, 1366, 768]
    for time in times(rng, rng.choice([0.25, 0.5])):
        if len(steps) == length:
            break
        if rng.random() < 0.2:
            stage = rng.randrange(3)
        if rng.random() < 0.04:
            window = [rng.choice([7, 8]), 1366, 768]
        seen = random_seen(rng, time, window)
        shows = seen["reason"] is None
        steps.append([seen, shows and stage == 2, shows and stage == 1 and (seen["parts"] is None or seen["parts"]["places"] is None)])
    return {"steps": steps}


SIZES = [[1366, 768], [2732, 1536], [1920, 1080], [1024, 768], [1280, 720], [800, 600], [1600, 900], [2560, 1440], [3840, 2160], [1440, 900]]


def random_asking(rng: random.Random, length: int) -> dict[str, Any]:
    from leafpeek.engine.analysis import ReadArea

    steps, asked, size, scale = [], 0, rng.choice(SIZES), rng.choice([1, 2])
    moves = rng.choice([0.15, 0.15, 0.9])  # how often the window has another size: in some sequences more sizes than are remembered
    held: dict[str, Any] = {}
    for time in times(rng):
        if len(steps) >= length:
            break
        at, kind = written(time), rng.randrange(20)
        if kind < 3:
            if rng.random() < moves:
                size, scale = rng.choice(SIZES), rng.choice([1, 2])
            taken = rng.choice(["P", "P", "first", "whole", "part"])
            steps.append(["taken", taken, size if taken == "P" else None])
        elif kind < 11:
            names = [name for name in PANEL_OF if rng.random() < (0.9 if PANEL_OF[name] == "status_bar" else 0.15)] if rng.random() < 0.8 else []
            areas, start = {}, (rng.randrange(2), rng.randrange(2)) if scale == 2 else (0, 0)  # the same for every area of a picture
            for name in names:
                x, y = (rng.choice([rng.randrange(-1200, size[0] + 40), rng.randrange(-20, 20) * scale]), rng.choice([rng.randrange(-300, size[1] + 40), rng.randrange(-20, 20) * scale]))
                areas[name] = written(ReadArea(x, y, rng.choice([20, 170, 1100]), rng.choice([14, 276]), "", scale, *start, True, False))
            parts = rng.choice([None, None, {"start": None if scale == 1 else [0, 0], "exact": False, "places": None},
                                {"start": None if scale == 1 else [0, 0], "exact": False, "places": held or {"status_bar": [0, 0, 10, 10]}}])
            lost = [name for name in ("status_bar", "minimap", "inventory") if rng.random() < 0.2] if parts is not None and parts["places"] is not None else []
            steps.append(["seen", at, size if rng.random() < 0.95 else rng.choice(SIZES), parts, areas, lost])
        elif kind < 16:
            asked += 1
            steps.append(["current", at])
        elif kind == 16:
            steps.append(["refused", rng.choice(["P", "H", "R"]), at])
        elif kind == 17:
            steps += [["named", number] for number in rng.choice([[rng.randrange(max(0, asked - 10), asked + 2)], range(max(0, asked - 12), asked + 1)])]
        elif kind == 18:
            steps.append(rng.choice([["agreed"], ["resized", at]]))
        elif rng.random() < 0.08:
            steps.append(["disagreed", at])
    return {"steps": steps}


def random_rate(rng: random.Random, length: int) -> dict[str, Any]:
    now, steps = 0.0, []
    for _ in range(length):
        now += rng.choice([0.05, 0.125, 0.25, 0.25, 0.25, 0.5, 1.0, 5.0])
        steps.append(None if rng.random() < 0.03 else written(now))
    return {"steps": steps}


def random_display(rng: random.Random, length: int) -> dict[str, Any]:
    steps, size, reason = [], [768, 1366], status_bar.ANOTHER_SCALE
    for _ in range(length):
        if rng.random() < 0.04:
            size = rng.choice([[768, 1366], [1080, 1920], [1440, 2560]])
        if rng.random() < 0.1:
            reason = rng.choice([status_bar.ANOTHER_SCALE] * 4 + [None, "", "display_mode_unknown", "not_looked_for", "not_in_its_place", "covered"])
        steps.append([None, None, None] if rng.random() < 0.01 else [*size, reason])
    return {"steps": steps}


def bright_pictures() -> Iterator[dict[str, Any]]:
    """Just enough white pixels and one too few, at the first and the last of the rows and shades that count, in pictures below and above the height at which each other
    row and column is looked at."""
    for size in ([768, 1366], [1439, 2560], [1440, 2560], [1441, 2560], [40, 60]):
        step, rows = (2, 120) if size[0] >= 1440 else (1, 60)
        first = max(0, size[0] - rows)
        for count in (0, 49, 50, 51):
            for top in (first - 1, first, size[0] - step):
                for grey in (239, 240, 255):
                    if top >= 0 and count:
                        yield {"size": size, "spots": [[top, 0, 1, count * step, grey]], "parts": None}
        yield {"size": size, "spots": [[first, 0, 2, 50, 255]], "parts": None}  # two rows of half as many
        yield {"size": size, "spots": [[first, 1, 1, 50, 255]], "parts": None}
        for places in (None, {}, {"status_bar": [0, 0, 1, 1]}, {"minimap": [0, 0, 9, 9]}):
            for spots in ([], [[0, 0, *size, 255]]):
                yield {"size": size, "spots": spots, "parts": {"start": None, "exact": False, "places": places}}
    yield from ({"size": size, "spots": [], "parts": None} for size in ([0, 0], [0, 5], [5, 0]))


def at_random(first: int, seeds: int, length: int) -> Iterator[Case]:
    for seed in range(first, first + seeds):
        for name, make in (("engine_state", random_state), ("engine_whereabouts", random_whereabouts), ("engine_before_play", random_before_play), ("engine_asking", random_asking),
                           ("engine_rate", random_rate), ("engine_display", random_display)):
            yield name, f"random {seed}", make(random.Random(f"{name} {seed}"), length)
        for name, make, most in ("engine_learner", chosen.random_learner, 24), ("engine_learned", chosen.random_learned, 6):
            yield name, f"random {seed}", make(random.Random(f"{name} {seed}"), min(most, length))
        rng = random.Random(f"engine_group {seed}")
        yield from (("engine_group", f"random {seed}", random_group(rng)) for _ in range(length // 4))
        yield from (("engine_need", f"random {seed}", random_need(rng)) for _ in range(length // 4))


# The book


def lines(cases: Iterable[Case]) -> Iterator[str]:
    for function, case, arguments in cases:
        yield line({"function": function, "case": case, "arguments": arguments, "answer": ASKED[function](**arguments)})


def noted(file: Path, cases: list[Case]) -> list[Case]:
    """The same, written down too: the tests take ten minutes, and asking Python and Rust for their steps takes one."""
    file.with_suffix(".steps").write_text("".join(line({"function": function, "case": case, "arguments": arguments}) for function, case, arguments in cases), encoding="utf-8")
    return cases


MOST_OF_A_TEST = 2  # cases of one test function and one part, spread over its parameters
LARGEST = 20_000  # bytes of a case's steps. A larger one is only compared (`tests`)


# Sequences that notice a small fault planted in Rust (tools/rust_faults.py) which nothing else in the book does: the numbers of random ones, and tests.
NEEDED_SEEDS: dict[str, tuple[int, ...]] = {
    "engine_asking": (30, 123, 145, 174,),
    "engine_before_play": (146,),
    "engine_learned": (75, 115,),
    "engine_learner": (15, 25, 29, 32, 36, 42, 49, 51, 65, 66, 81, 84, 108, 109, 110, 119, 122, 135, 137, 146, 148, 150, 156, 159, 165, 167, 175, 177, 190, 193, 198,),
    "engine_state": (49, 158,),
    "engine_whereabouts": (152,),
}
NEEDED_TESTS: dict[str, tuple[str, ...]] = {
    "engine_asking": ("test_a_status_bar_that_stays_away_wishes_wholes_and_later_full_size_pictures",),
    "engine_learned": ("test_a_learned_item_is_named_in_a_browser_s_picture[column-off]", "test_a_learned_picture_as_near_as_the_shipped_one_leaves_a_browser_s_slot_in_doubt", "test_a_learned_picture_without_a_name_stops_a_shipped_one_from_naming_its_slot[column-off]",),
    "engine_learner": ("test_a_list_with_a_value_of_the_wrong_kind_is_kept_and_a_new_one_begun[kept1]", "test_a_list_with_a_value_of_the_wrong_kind_is_kept_and_a_new_one_begun[kept3]",),
    "engine_whereabouts": ("test_made_up_evenings_at_2560_by_1440_never_give_a_wrong_world_in_play_nor_a_channel[False]", "test_made_up_evenings_never_give_a_wrong_channel_in_play[True]", "test_made_up_evenings_never_give_a_wrong_world",),
}


def for_the_book(cases: Iterable[Case]) -> Iterator[Case]:
    """A choice of the tests' sequences, some random ones, and those that are needed."""
    every = list(cases)
    chosen_ones = list(thinned((one for one in every if len(line(one[2])) <= LARGEST), MOST_OF_A_TEST))
    needed: dict[tuple[str, str], Case] = {}
    for one in every:  # the largest of a test that is not too large, since it does the most
        if len(line(one[2])) <= 5 * LARGEST and one[1] in NEEDED_TESTS.get(one[0], ()) and (one[:2] not in needed or len(line(needed[one[:2]][2])) < len(line(one[2]))):
            needed[one[:2]] = one
    yield from chosen_ones
    yield from (one for one in needed.values() if one not in chosen_ones)
    yield from (("engine_bright", f"made {number}", one) for number, one in enumerate(bright_pictures()))
    yield "engine_samples", "made", chosen.made_samples()
    yield from at_random(0, 3, 160)
    for function, seeds in NEEDED_SEEDS.items():
        for seed in seeds:
            yield from (one for one in at_random(seed, 1, 160) if one[0] == function)


def steps_of(file: Path) -> Iterator[Case]:
    with file.open(encoding="utf-8") as noted_ones:
        for one in map(json.loads, noted_ones):
            yield one["function"], one["case"], one["arguments"]


def check() -> None:
    """Asks Python again for every case of the book."""
    different = 0
    cases = [json.loads(text) for text in lines_of(BOOK)[1:]]
    for number_, case in enumerate(cases, 1):
        different += plain(json.loads(json.dumps(ASKED[case["function"]](**case["arguments"])))) != plain(case["answer"])
        if different == 1:
            print(f"case {number_}, {case['function']}, {case['case']}: another answer")
    print(f"{len(cases)} cases, {different} with another answer")
    raise SystemExit(1 if different else 0)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("what", choices=("write", "check", "tests", "asked", "many"))
    parser.add_argument("file", nargs="?", type=Path)
    parser.add_argument("--steps-file", type=Path, help="what `tests` wrote down, with the ending .steps: then the tests need not run again")
    parser.add_argument("--first", type=int, default=0)
    parser.add_argument("--seeds", type=int, default=300)
    parser.add_argument("--steps", type=int, default=400)
    given = parser.parse_args()
    if given.what == "check":
        check()
    file, cases = {"write": lambda: (BOOK, for_the_book(steps_of(given.steps_file) if given.steps_file else of_the_tests())), "tests": lambda: (given.file, noted(given.file, of_the_tests())),
                   "asked": lambda: (given.file, steps_of(given.steps_file)),
                   "many": lambda: (given.file, at_random(given.first, given.seeds, given.steps))}[given.what]()
    (packed if file == BOOK else write)(file, [head("functions"), *lines(cases)])


if __name__ == "__main__":
    sys.modules["answers_engine"] = sys.modules[__name__]  # the other file of this tool asks for its forms
    main()
