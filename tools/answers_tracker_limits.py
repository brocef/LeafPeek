"""Sequences of the Progression Tracker written by hand, for answers_tracker.py: what happens exactly at a limit, and old or cut-off files that neither the tests
nor the made-up evenings reach surely. The book has all of them."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

from answers_tracker_evenings import OLD, slot

Steps = list[list[Any]]
START, RESUME, PAUSE, END = (["click", button] for button in ("Start session", "Resume", "Pause", "End"))
ALWAYS_THERE = ["settings", {"pause_when_away": False, "away_after_minutes": 2}]


def state(time: float, **values: Any) -> list[Any]:
    """A picture and its drawing at one time. A value is what is read in it, or a pair of it and the time at which it was read before."""
    read = {name: value if isinstance(value, tuple) else (value, time) for name, value in values.items()}
    return ["state", {"time": time, "values": {name: {"value": value, "read_at": at, "visible": at == time} for name, (value, at) in read.items()}, "areas": {}, "scale": 1,
                      "text_size": 1.0, "picture_time": time, "new_picture_time": time}]


def event(kind: str, time: float, **data: Any) -> list[Any]:
    return ["event", {"kind": kind, "stint": 1, "time": time, "sequence": int(time * 100), "data": data}]


def bag(time: float, tab: str, *things: list[Any]) -> list[Any]:
    slots = [slot(thing) for thing in things] + [slot(0)] * (30 - len(things))
    return state(time, inventory={"tab": tab, "slots": slots, "mesos": 0}, inventory_part="whole")


def looks(first: float, tab: str, *things: list[Any]) -> Steps:
    return [bag(first + half / 2, tab, *things) for half in range(8)]


def limits() -> Iterator[tuple[str, dict[str, str], Steps]]:
    """The case, the files at the beginning and the steps after `hello`."""
    kept = OLD % ('{"name": "Leaf", "game_id": 1, "count": 7, "tab": "etc"}, {"name": "Red Potion", "game_id": 2, "count": 5, "used": 2, "tab": "use"}', "")
    gained = event("item_gained", 103.0, item="Leaf", count=2, id=1, category="Etc")
    yield ("a kept item with its tab and without by_messages", {"current.json": kept},
           [state(100.0), RESUME, state(101.0), *looks(102.0, "etc", ["Leaf", 9]), gained, *looks(107.0, "etc", ["Leaf", 12]), *looks(112.0, "use", ["Red Potion", 3]), PAUSE, state(120.0)])

    yield ("another EXP does not end the wait for the old one", {},
           [state(100.0, exp=(1400, 98.0)), START, state(101.0, exp=1500), event("exp_progress", 101.0, amount=100, across_gap=False), state(101.5, exp=1500),
            event("exp_progress", 102.0, amount=5, across_gap=False), state(102.0, exp=1505)])
    yield ("the old EXP read again ends the wait", {},
           [state(100.0, exp=(1400, 98.0)), START, state(101.0, exp=1400), event("exp_progress", 102.0, amount=5, across_gap=False), state(102.0, exp=1405)])

    grind = [step for i in range(1, 31) for step in (event("exp_progress", 100.0 + i * 5, amount=3, across_gap=False), state(100.0 + i * 5, exp=i * 3, exp_percent=0.0 if i < 25 else 0.01))]
    yield "EXP at 0.00 %", {}, [state(100.0, exp=0, exp_percent=0.0), START, *grind]

    for seconds in ("-1.5", "-1", "-0.0", "0", "59.5", "3599.5"):
        yield f"a kept session of {seconds} seconds", {"current.json": OLD.replace("60", seconds) % ("", "")}, [state(100.0), RESUME, state(100.0), state(100.5), PAUSE, state(103.0)]

    line = OLD % ("", ', "ended": "2026-12-10T11:00:00+00:00"')
    for name, end in {"nothing": "", "LF": "\n", "CR and LF": "\r\n", "CR": "\r", "two line ends": "\n\n", "CR and LF twice": "\r\n\r\n", "LF and CR": "\n\r", "a space": " "}.items():
        yield f"the kept session is the last line, which ends in {name}", {"current.json": line, "sessions.jsonl": '{"started": "a"}\r\n' + line + end}, [state(100.0), START, state(101.0)]

    gone = [event("game_window_lost", 100.25), event("game_window_found", 103.0)]
    yield "a length below 0", {}, [state(100.0), START, *gone, state(102.0), PAUSE, state(102.5), RESUME, state(103.5), END, state(110.0)]

    new = ["Leaf", 1], ["Äpfel", 1], ["Bow’s Attack Scroll 60%", 1], ["Arrow for Bow", 1], ["leaf", 1]
    yield ("names that only the inventory told of stand in the order of their letters' numbers", {},
           [ALWAYS_THERE, state(100.0), START, *looks(101.0, "etc"), *looks(106.0, "etc", *new), *looks(111.0, "equip"), *looks(116.0, "equip", *reversed(new)), PAUSE, state(125.0)])

    yield "it asks for 300 seconds and no longer", {}, [ALWAYS_THERE, state(100.0), START, state(399.75), state(400.0), state(400.25)]
    yield "it asks again for 300 seconds", {}, [ALWAYS_THERE, state(100.0), START, *looks(101.0, "etc"), PAUSE, RESUME, state(404.0), state(404.5), state(405.0)]
