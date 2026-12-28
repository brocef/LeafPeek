"""Sequences of the Progression Tracker written by hand, for answers_tracker.py: what happens exactly at a limit, and old or cut-off files that neither the tests
nor the made-up evenings reach surely. The book has all of them."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

from answers_tracker_evenings import OLD, slot

Steps = list[list[Any]]
START, RESUME, PAUSE, END = (["click", button] for button in ("Start session", "Resume", "Pause", "End"))
ALWAYS_THERE = ["settings", {"pause_when_away": False, "away_after_minutes": 2}]


def state(time: float, areas: dict[str, str] | None = None, picture: float | None = 0.0, **values: Any) -> list[Any]:
    """A picture and its drawing at one time. A value is what is read in it, or a pair of it and the time at which it was read before. `areas`: why each is
    not read, "" if it is. `picture`: when the picture was taken if not at the same time, or None without one."""
    picture = time if picture == 0.0 else picture
    found = {name: {"x": 1, "y": 2, "width": 3, "height": 4, "reason": reason, "scale": 1} for name, reason in (areas or {}).items()}
    read = {name: value if isinstance(value, tuple) else (value, time) for name, value in values.items()}
    return ["state", {"time": time, "values": {name: {"value": value, "read_at": at, "visible": at == time} for name, (value, at) in read.items()}, "areas": found,
                      "scale": 1, "text_size": 1.0, "picture_time": picture, "new_picture_time": picture}]


def event(kind: str, time: float, **data: Any) -> list[Any]:
    return ["event", {"kind": kind, "stint": 1, "time": time, "sequence": int(time * 100), "data": data}]


def bag(time: float, tab: str, *things: Any, size: int = 30) -> list[Any]:
    slots = [slot(thing) for thing in things] + [slot(0)] * (size - len(things))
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

    yield from of_the_session()
    yield from of_the_inventory()


def gains(first: int, last: int, every: int, amount: int) -> Steps:
    return [event("exp_progress", float(time), amount=amount, across_gap=False) for time in range(first, last, every)]


def of_the_session() -> Iterator[tuple[str, dict[str, str], Steps]]:
    # EXP at 36,000 an hour, so that with 1,000,000 EXP the time to the level is 100,000 s for each part that is missing
    percents = [100 / (1 + hours * 0.036) for hours in (9.55, 9.7, 9.99, 10.0, 10.01, 10.3, 10.45, 24.0, 29.9, 31.0, 0.0)]
    sweep = [step for i, percent in enumerate(percents) for step in (*gains(200 + i * 10, 210 + i * 10, 10, 100), state(200.0 + i * 10, exp=1_000_000, exp_percent=percent))]
    yield "the time to the level around 10 hours", {}, [ALWAYS_THERE, state(100.0), START, ["click", "Not now"], *gains(110, 200, 10, 100), *sweep]

    made = [state(130.0, exp=5), event("mesos_gained", 130.0, amount=999), state(130.0, exp=5), state(139.75, exp=5), state(140.0, exp=5)]
    yield "a second drawing at the same time keeps the card's numbers", {}, [state(100.0), START, event("mesos_gained", 101.0, amount=50), *made]

    old = {"current.json": OLD.replace("60", "3600") % ("", "")}
    yield "another session in the same moment has numbers of its own", old, [state(100.0), RESUME, state(100.0), END, START, state(100.0), state(100.5)]

    fell = [event("exp_progress", 105.0, amount=0, across_gap=False), state(105.0), event("exp_progress", 110.0, amount=-1, across_gap=False), event("died", 110.0, exp_lost=1),
            event("death_updated", 110.0, exp_lost=1), state(110.0), event("exp_progress", 200.0, amount=50, across_gap=False), state(200.0), state(210.0)]
    yield "EXP that changed by nothing, and a death that cost 1", {}, [ALWAYS_THERE, state(100.0), START, *fell]
    yield "a fall of 1 alone", {}, [ALWAYS_THERE, state(100.0), START, fell[2], state(110.0), *fell[-3:]]
    yield "EXP that changed by nothing starts no clock", {}, [ALWAYS_THERE, state(100.0), START, *fell[:2], *fell[-3:]]

    yield ("an event in the very moment of the reading of the old EXP", {},
           [state(100.0, exp=(1400, 98.0)), START, event("exp_progress", 98.0, amount=400, across_gap=False), event("exp_progress", 102.0, amount=70, across_gap=False),
            event("exp_progress", 103.0, amount=5, across_gap=False), state(103.0)])
    late = [event("exp_progress", time, amount=amount, across_gap=False) for time, amount in ((104.75, 1), (105.0, 20), (105.01, 300))]
    yield "events in the very moment of the click on Pause", {}, [state(100.0), START, state(105.0), PAUSE, *late, state(106.0)]
    yield "events in the very moment of the click on Start", {}, [state(100.0), START, *(event("mesos_gained", time, amount=amount) for time, amount in ((99.99, 1), (100.0, 20))), state(101.0)]

    for first in (99.5, 100.0, 100.25):  # a picture every 2 seconds, so that no gap begins the time without a sign anew
        there = [state(time) for time in (*(float(time) for time in range(101, 219, 2)), 219.0, 219.4, 219.6, 219.9, 220.1, 220.3, 220.6, 221.1)]
        yield f"started without a picture, and the first one is of {first}", {}, [state(100.0, picture=None), START, state(100.5, picture=first), *there]

    clear = {"exp_text": "", "level_badge": "unreadable"}
    for gap in (1.0, 1.02, 1.5):
        waits = [state(100.0 + i, clear, exp=(5, 99.0)) for i in range(7)]
        yield (f"the EXP unread for {gap} s while the level is not read", {},
               [state(99.0, clear, exp=5), START, *waits, state(106.0 + gap, {"exp_text": "covered", "level_badge": "unreadable"}, exp=(5, 99.0)), state(107.75, clear, exp=(5, 99.0))])

    for after in (1.95, 2.0):
        yield f"{after} s after End", {}, [state(100.0), START, state(110.0), END, state(110.0 + after), state(113.0)]
        yield f"Finish, and {after} s after End", {}, [state(100.0), START, *looks(101.0, "etc"), END, ["click", "Finish"], state(104.5 + after), state(108.0)]
    yield "what was seen in the very moment of End is not seen once more", {}, [state(100.0), START, *looks(101.0, "etc"), END, state(104.6), state(105.0), *looks(106.0, "etc"), state(110.0)]


def of_the_inventory() -> Iterator[tuple[str, dict[str, str], Steps]]:
    begin = [ALWAYS_THERE, state(100.0), START]
    items = {
        "without a count beside its tabs": '{"name": "Leaf", "tabs": [{"count": 4, "tab": "etc"}, {"count": 5, "tab": "use"}]}',
        "with a count that is no number beside its tabs": '{"name": "Leaf", "count": "9", "tabs": [{"count": 4, "tab": "etc"}, {"count": 5, "tab": "use"}]}',
        "of which more were used than gained": '{"name": "Red Potion", "count": 0, "used": 3, "by_messages": 3, "tab": "use"}, {"name": "Blue Potion", "count": -3, "used": 2, "by_messages": 0, "tab": "use"}',
        "of which the first alone has its messages": '{"name": "Leaf", "count": 4, "by_messages": 4, "used": 0, "tab": "etc"}, {"name": "Tree Branch", "count": 5, "tab": "etc"}',
        "without its tab, and used since": '{"name": "Red Potion", "count": 5}, {"name": "Leaf", "count": 2}',
        "with its tab and without how many were used": '{"name": "Red Potion", "count": 5, "tab": "use"}',
    }
    drunk = [*looks(101.0, "use", ["Red Potion", 9]), *looks(106.0, "use", ["Red Potion", 7])]
    for name, kept in items.items():
        yield f"a kept item {name}", {"current.json": OLD % (kept, "")}, [ALWAYS_THERE, state(100.0), RESUME, state(100.5), *drunk, PAUSE, state(111.0)]

    three = ["Red Potion", 5], ["Blue Potion", 8], ["Orange Potion", 9]
    yield "one used and none gained", {}, [*begin, *looks(101.0, "use", *three), *looks(106.0, "use", ["Red Potion", 4], ["Blue Potion", 8], ["Orange Potion", 12]), PAUSE, state(111.0)]

    told = [event("item_gained", 101.0 + i, item="Leaf", count=2, id=None, category=category) for i, category in enumerate((None, None, "Setup", None, "Etc"))]
    yield "gains whose tab is told only at times", {}, [*begin, *(step for i, one in enumerate(told) for step in (one, state(101.0 + i)))]

    for after in (5.0, 5.1, 5.25):
        yield f"the inventory {after} s after a shop", {}, [*begin, *looks(101.0, "etc", ["Leaf", 3]), state(110.0, {"shop": ""}), *(bag(110.0 + after + i, "etc", ["Leaf", 9]) for i in (0, 0.02, 0.04)), state(116.0)]

    def unsure(time: float) -> list[Any]:
        found = bag(time, "etc", ["Leaf", 3], "?")
        found[1]["values"]["inventory"]["value"]["slots"][1]["covered"] = None
        return found

    for last in (1.95, 2.0):
        yield f"one thing that may be covered, for {last} s", {}, [*begin, unsure(101.0), unsure(102.0), unsure(101.0 + last), unsure(101.02 + last), state(104.0)]

    hidden = [bag(101.0 + i / 2, "etc", ["Leaf", 3]) for i in range(8)]
    for one in hidden:
        one[1]["values"]["inventory_part"]["visible"] = False
    yield "the part in sight is not read", {}, [*begin, *hidden, state(106.0)]
    for size in (29, 31, 95):
        yield f"a tab of {size} places", {}, [*begin, *(bag(101.0 + i / 2, "etc", ["Leaf", 3], size=size) for i in range(4)), state(104.0)]
