"""The sequences that the Python tests give to the helpers, for tools/answers_helpers.py: the tests run, and what they hand to a helper is written down."""

from __future__ import annotations

import functools
import os
import sys
from collections.abc import Callable, Iterator, Mapping
from contextlib import redirect_stdout
from pathlib import Path
from typing import Any

import pytest
from answers_helpers import HEARD, Case, States, plain, shop_of, short

from leafpeek import extend, helpers
from leafpeek.helpers import covered, presence

FILES = ("test_remembered", "test_covered", "test_gains", "test_gains_names", "test_helpers", "test_presence", "test_shop_slots", "test_stretches")
TESTS = Path(__file__).resolve().parents[1] / "tests"
EVENTS = {"value_changed", "stint_started", "identity_check_started", "identity_check_ended", "exp_progress"}  # those that a helper hears


class Written:
    """What the running test gave to each helper, by the function of the book."""

    def __init__(self, test: str) -> None:
        self.test, self.found = test, []
        self.busy = False  # a helper is at work, and what it gives to another one is its own affair
        self.of: dict[int, tuple[Any, dict[str, Any], Any]] = {}  # each helper by its place in memory, with its arguments so far and what else it needs

    def begin(self, its: Any, function: str, arguments: dict[str, Any], more: Any = None) -> None:
        self.of[id(its)] = its, arguments, more
        self.found.append((function, self.test, arguments))

    def around(self, kind: type, name: str, before: Callable[..., None]) -> Callable[..., Any]:
        """The method, with `before` called first for a call from a test."""
        method = getattr(kind, name)

        @functools.wraps(method)
        def called(its: Any, *given: Any, **named: Any) -> Any:
            if self.busy:
                return method(its, *given, **named)
            before(its, *given, **named)
            self.busy = True
            try:
                return method(its, *given, **named)
            finally:
                self.busy = False
        return called

    def step(self, its: Any, *step: Any) -> None:
        if id(its) in self.of:
            self.of[id(its)][1]["steps"].append(list(step))


def patched(patch: pytest.MonkeyPatch, told: Written) -> None:
    def watch(kind: type, name: str, before: Callable[..., None]) -> None:
        patch.setattr(kind, name, told.around(kind, name, before))

    def shops(kind: type, function: str, values: list[str]) -> None:
        def init(its: Any) -> None:
            states = States(values, ["player_shop", "descriptions"])
            told.begin(its, function, {"rows": states.rows, "steps": []}, states)

        watch(kind, "__init__", init)
        watch(kind, "follow", lambda its, state: told.step(its, *told.of[id(its)][2].step(state)))
        watch(kind, "forget", lambda its: told.step(its, "forget"))

    shops(helpers.RememberedShop, "helper_remembered", ["player_shop", "equipment_numbers"])
    shops(helpers.ShopSlots, "helper_slots", ["player_shop"])
    watch(helpers.ShopSlots, "take", lambda its, value: told.step(its, "take", shop_of(value, told.of[id(its)][2].rows)))

    def there(its: Any, time: float, away_after: float = presence.AWAY_AFTER) -> None:
        told.begin(its, "helper_presence", {"time": short(time), "away_after": short(away_after), "steps": []}, States(presence.NAMES, [*presence.NAMES, *presence.WINDOWS]))

    watch(helpers.Presence, "__init__", there)
    watch(helpers.Presence, "see", lambda its, state: told.step(its, *told.of[id(its)][2].step(state, whole=True)))
    watch(helpers.Presence, "hear", lambda its, event: told.step(its, "event", event.kind, short(event.time), plain(event.data)))
    watch(helpers.Presence, "sign", lambda its, time, name: told.step(its, "sign", short(time), name))

    def stepping(kind: type, *names: str) -> None:
        for name in names:
            watch(kind, name, lambda its, *given, name=name: told.step(its, name, *map(short, given)))

    watch(helpers.Stretches, "__init__", lambda its: told.begin(its, "helper_stretches", {"steps": []}))
    stepping(helpers.Stretches, "add", "begin", "end", "cancel", "forget", "begun", "goes_on", "seconds")

    def rate(its: Any, window_minutes: float = 10, left_out: Any = None) -> None:
        if left_out is None:
            told.begin(its, "helper_rate", {"window": window_minutes, "own": True, "steps": []})

    watch(helpers.RateTracker, "__init__", rate)
    stepping(helpers.RateTracker, "add", "skip", "per_hour")

    for kind in helpers.BUILT_IN:
        def observed(its: Any, events: Any, state: Any, emit: Any, kind: type = kind) -> None:
            if id(its) not in told.of:
                told.begin(its, "helper_events", {"helper": kind.name, "letters": extend.font_set(), "steps": []})
            told.step(its, [event_of(one) for one in events if is_heard(one)], values_of(state or {}, kind.name))

        watch(kind, "on_observation", observed)

    test = sys.modules.get("test_covered")
    if test is None:
        return
    whole, still = covered.remember, covered.unmoved

    def write(memory: Any, key: Any, picture: Any, read_at: float, same: Any, shifts: Any, unknown_differs: bool) -> None:
        def fields(entry: Any) -> Any:
            return None if entry is None else list(entry) if isinstance(entry, tuple) else [entry]

        told.found.append(("helper_covered", told.test, {
            "memory": None if memory is None else [list(memory.key), [[fields(entry), where, when] for entry, where, when in memory.places]], "key": list(key),
            "picture": [[fields(entry), where] for entry, where in picture], "read_at": read_at, "same": {"_eq": "equal", "_same": "known"}[same.__name__],
            "shifts": None if shifts is None else list(shifts), "unknown_differs": unknown_differs}))

    def remember(memory: Any, key: Any, picture: Any, read_at: float, same: Any, complete: Any = covered.unchanged, shifts: Any = None, unknown_differs: bool = False) -> Any:
        write(memory, key, picture, read_at, same, shifts, unknown_differs)
        return whole(memory, key, picture, read_at, same, complete, shifts, unknown_differs)

    def unmoved(memory: Any, key: Any, picture: Any, same: Any, shifts: Any = None, unknown_differs: bool = False) -> bool:
        write(memory, key, picture, 4.0, same, shifts, unknown_differs)
        return still(memory, key, picture, same, shifts, unknown_differs)

    patch.setattr(test, "remember", remember)
    patch.setattr(test, "unmoved", unmoved)


def is_heard(event: Any) -> bool:
    """Whether a helper asks for anything of this event. The others would only make the book larger."""
    if event.kind != "value_changed":
        return event.kind in EVENTS
    return any(name in HEARD for side in ("old", "new") for name in event.data[side] or {})


def event_of(event: Any) -> list[Any]:
    data = dict(getattr(event, "data", {}))
    if event.kind == "value_changed":
        data |= {side: {name: one for name, one in (data[side] or {}).items() if name in HEARD} for side in ("old", "new")}
    return [event.kind, short(getattr(event, "time", 0.0)), {} if event.kind == "stint_started" else plain(data)]


def values_of(state: Mapping[str, Any], helper: str) -> dict[str, Any]:
    """What the helper asks for of the current values: the value, when it was read, and whether it is visible."""
    found = {}
    for name in {"deaths": ("hp",), "gains": ("gain_lines",)}.get(helper, ()):
        if (one := state.get(name)) is not None:
            lines = name == "gain_lines"
            value = [line and [line.kind, line.amount, line.item, line.category, short(float(line.strength)), line.drawn] for line in one.value] if lines else one.value
            found[name] = [value, short(one.read_at), one.visible]
    return found


class Watch:
    """Runs beside the tests, and patches the helpers for each."""

    def __init__(self) -> None:
        self.found: list[Case] = []

    @pytest.hookimpl(wrapper=True)
    def pytest_runtest_protocol(self, item: pytest.Item) -> Iterator[Any]:
        told = Written(item.nodeid.rpartition("/")[2].removesuffix("]").replace(".py::", ": ").replace("[", " "))
        with pytest.MonkeyPatch.context() as patch:
            patched(patch, told)
            answer = yield
        self.found += told.found
        return answer


def from_tests(most: int | None) -> Iterator[Case]:
    """Each different sequence once. `most`: of one test function's cases no more than so many for each helper, spread over all of them."""
    watch, before = Watch(), Path.cwd()
    os.chdir(TESTS.parent)
    try:
        with redirect_stdout(sys.stderr):
            ended = pytest.main(["-q", "-n", "0", "-p", "no:cacheprovider", "-m", "not owner_data", *(str(TESTS / f"{name}.py") for name in FILES)], plugins=[watch])
    finally:
        os.chdir(before)
    if ended != 0:
        raise SystemExit("the tests do not pass, so what they give to the helpers is not used")
    seen: set[tuple[str, str]] = set()
    groups: dict[tuple[str, ...], list[Case]] = {}
    for function, test, arguments in watch.found:
        text = repr(arguments)
        if arguments.get("helper") == "gains" and not any(any(values.get("gain_lines", [()])[0]) for _, values in arguments["steps"]) and not test.startswith("test_gains"):
            continue  # the engine runs all helpers, and this test shows no message
        if arguments.get("steps") != [] and (function, text) not in seen:
            seen.add((function, text))
            groups.setdefault((function, arguments.get("helper", ""), *test.split(" ")[:2]), []).append((function, test, arguments))
    for group in groups.values():
        step = 1 if most is None else -(-len(group) // most)
        yield from group[::step]
