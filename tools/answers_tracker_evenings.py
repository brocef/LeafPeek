"""Made-up evenings for tools/answers_tracker.py, from a random generator of our own, so that a seed gives the same evening with every version of Python.

The player in them is far more restless than a real one, and LeafPeek reads far worse than it does, so that the rare cases come together. Nothing here says
what the right count is: Python's answer is the measure."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any, TypeVar

One = TypeVar("One")
SLOTS, IN_A_ROW = 30, 5
WHOLE, TOP, END = "whole", 15, 166


class Draw:
    """SplitMix64: whole numbers of 64 bits, one after the other, from the seed."""

    def __init__(self, seed: int) -> None:
        self.state = seed

    def next(self) -> int:
        self.state = (self.state + 0x9E3779B97F4A7C15) % 2**64
        z = self.state
        z = (z ^ z >> 30) * 0xBF58476D1CE4E5B9 % 2**64
        z = (z ^ z >> 27) * 0x94D049BB133111EB % 2**64
        return z ^ z >> 31

    def below(self, end: int) -> int:
        return self.next() % end

    def between(self, least: int, most: int) -> int:
        return least + self.below(most - least + 1)

    def chance(self, of_a_thousand: int) -> bool:
        return self.below(1000) < of_a_thousand

    def one(self, of: Sequence[One]) -> One:
        return of[self.below(len(of))]


# Long names, since the game shortens them in its messages; two of them are alike in the part that is left
LONG = ("Overall Armor DEX Scroll 10%", "Overall Armor DEX Scroll 60%", "Bow\N{RIGHT SINGLE QUOTATION MARK}s Attack Scroll 60%")
SHORTENED = {LONG[0]: "Overall Armor DE...", LONG[1]: "Overall Armor DE...", LONG[2]: "Bow's Atta..."}
NAMES = ("Leaf", "Tree Branch", "Pig's Ribbon", "Arrow for Bow", *LONG)
FILLING = ("Firewood", "Squishy Liquid", "Snail Shell", "Red Potion")  # they lie still, so that the halves of a tab can be laid together


class World:
    """A tab, what lies in it, and what the game says of it. Time goes by steps: one is a picture."""

    def __init__(self, draw: Draw, tab: str) -> None:
        self.draw, self.tab = draw, tab
        self.size = draw.one((30, 30, 35, 40, 45, 55))
        self.places: list[tuple[str, int] | None] = [None] * self.size
        self.ground: list[tuple[int, str, int]] = []  # when it is picked up
        self.waiting: list[tuple[int, str, int]] = []  # messages, and when each is read
        self.most = 1 if tab == "equip" else 100
        self.lively = draw.one((2, 5, 20, 60, 150))  # of a thousand steps, how many have each of the things that can happen
        self.badly = draw.one((0, 0, 5, 40))  # the same for readings that fail
        self.missed = draw.one((0, 100, 400))
        for name in (*FILLING, *(name for name in NAMES if draw.chance(500))):
            self.places[draw.below(self.size)] = name, self.some(1, 90)
        self.nameless = {draw.below(self.size) for _ in range(draw.one((0, 0, 0, 1, 3)))}

    def some(self, least: int, most: int) -> int:
        return 1 if self.tab == "equip" else self.draw.between(least, most)

    def of(self, name: str) -> list[int]:
        return [i for i, thing in enumerate(self.places) if thing and thing[0] == name]

    def put(self, name: str, count: int) -> bool:
        for i in [*self.of(name), *(i for i, thing in enumerate(self.places) if thing is None)]:
            has = self.places[i][1] if self.places[i] else 0
            if has + count <= self.most:
                self.places[i] = name, has + count
                return True
        return False

    def take(self, i: int, count: int) -> None:
        name, has = self.places[i]
        self.places[i] = (name, has - count) if has > count else None

    def tell(self, name: str, count: int, step: int) -> None:
        draw = self.draw
        if draw.chance(self.missed):
            return
        said = SHORTENED[name] if name in SHORTENED and draw.chance(800) else name
        self.waiting.append((step + draw.one((0, 0, 0, 1, 1, 2, 3, 6, 9)), said, count))
        if draw.chance(20):
            self.waiting.append((step + draw.between(1, 8), said, count))

    def happens(self, step: int) -> None:
        """What the player and the monsters do between two pictures."""
        draw = self.draw
        for one in [one for one in self.ground if one[0] <= step]:
            self.ground.remove(one)
            if self.put(*one[1:]):
                self.tell(*one[1:], step)
        if draw.chance(self.lively * 2):  # a gain
            name, count = draw.one(NAMES), 1 if draw.chance(800) else self.some(2, 20)
            if self.put(name, count):
                self.tell(name, count, step)
        if (full := self.loose()) and draw.chance(self.lively):  # used, sold or handed in
            i = draw.one(full)
            self.take(i, draw.one((1, 1, 2, 3, self.places[i][1])))
        if (full := self.loose()) and draw.chance(self.lively // 2):  # thrown down, and mostly picked up again; at times two at once
            for i in sorted({draw.one(full) for _ in range(draw.one((1, 1, 2)))}):
                name, has = self.places[i]
                count = has if draw.chance(700) else draw.between(1, has)
                self.take(i, count)
                if draw.chance(850):
                    self.ground.append((step + draw.one((1, 2, 4, 9, 40, 300, 420)), name, count))
        if draw.chance(self.lively):
            self.move(draw.below(self.size), draw.below(self.size))

    def loose(self) -> list[int]:
        return [i for i, thing in enumerate(self.places) if thing and thing[0] not in FILLING]

    def move(self, i: int, j: int) -> None:
        """A stack is moved, swapped, split or put onto another."""
        here, there = self.places[i], self.places[j]
        if i == j or here is None:
            return
        if there is None and here[1] > 1 and self.draw.chance(400):
            count = self.draw.between(1, here[1] - 1)
            self.places[i], self.places[j] = (here[0], here[1] - count), (here[0], count)
        elif there and there[0] == here[0]:
            count = min(here[1], self.most - there[1])
            self.places[j] = here[0], there[1] + count
            self.take(i, count)
        else:
            self.places[i], self.places[j] = there, here

    def messages(self, step: int) -> list[tuple[str, int]]:
        now = [(name, count) for when, name, count in self.waiting if when <= step]
        self.waiting = [one for one in self.waiting if one[0] > step]
        return now

    @property
    def rows(self) -> int:
        """How many rows the tab can be scrolled."""
        return (self.size - SLOTS) // IN_A_ROW

    def part(self, down: int) -> float | str:
        return WHOLE if not self.rows else round(TOP + (END - TOP) * down / self.rows)

    def seen(self, down: int, covered: set[int]) -> list[Any]:
        """The places in sight, as the book has them."""
        found: list[Any] = []
        for i in range(down * IN_A_ROW, down * IN_A_ROW + SLOTS):
            thing = self.places[i]
            if i in covered:
                found.append(None)
            elif thing is None:
                found.append(0)
            elif i in self.nameless or self.draw.chance(self.badly):
                found.append("?")
            elif self.draw.chance(self.badly // 5):
                found.append([thing[0], self.some(1, 99)])
            else:
                found.append(list(thing))
        return found


class Showing:
    """What of a tab is in sight, from one step to the next."""

    def __init__(self, draw: Draw, world: World) -> None:
        self.draw, self.world = draw, world
        self.open, self.down, self.covered = True, 0, set()
        self.steady = draw.one((30, 100, 250))  # of a thousand steps, how many change it

    def goes_on(self) -> None:
        draw, world = self.draw, self.world
        if draw.chance(self.steady):
            self.open = not self.open if draw.chance(400) else self.open
            self.down = draw.one((0, world.rows, draw.between(0, world.rows)))
        if draw.chance(self.steady):
            self.covered = {draw.below(world.size) for _ in range(draw.one((0, 0, 1, 2, 8)))}


def bag_evening(seed: int, length: int) -> dict[str, Any]:
    """An evening for the counting rule of one tab alone."""
    draw = Draw(seed)
    tab = draw.one(("etc", "use", "equip"))
    world, start = World(draw, tab), draw.one((0.0, 1000.0))
    showing, time, every = Showing(draw, world), start, draw.one((0.25, 0.5, 0.5, 1.0, 0.1))
    steps: list[list[Any]] = []
    before: list[Any] = [None] * SLOTS
    if draw.chance(150):
        steps.append(["keep", draw.one(NAMES), draw.between(0, 30), draw.between(0, 9), draw.between(0, 20)])
    waits, ending = draw.one((0, 8, 20)), length * 9 // 10 if draw.chance(300) else None
    for step in range(length):
        time = round(time + every * (30 if draw.chance(5) else 2 if draw.chance(100) else 1), 3)
        if step > waits:
            world.happens(step)
        showing.goes_on()
        told, first = [["told", time, name, count] for name, count in world.messages(step)], draw.chance(500)
        steps += told if first else ()
        if step == ending:
            steps.append(["ending"])
        if draw.chance(4):
            steps.append(["forget", draw.chance(200)])
        elif showing.open:
            places = world.seen(showing.down, showing.covered)
            part = None if draw.chance(world.badly) else world.part(showing.down)
            steps.append(["look", time, part, {str(i): place for i, place in enumerate(places) if place != before[i]}])
            before = places
        elif not steps or steps[-1] != ["closed"]:
            steps.append(["closed"])
        steps += () if first else told
    return {"tab": tab, "start": start, "steps": steps}


# The whole plugin

BUTTONS = ("Start session", "Pause", "Resume", "End", "Clear", "Finish", "Not now")
LOST_AND_FOUND = {"game_window_lost": "game_window_found", "capture_paused": "capture_resumed"}
CATEGORIES = {"equip": "Equip", "use": "Use", "etc": "Etc"}
DATES = ("2026-12-27T19:58:07-05:00", "2026-07-01T00:00:00+05:30", "2027-01-01T03:04:05+00:00")
# Kept sessions, as versions before wrote them, as they are after End, and some that nobody can use
OLD = '{"started": "2026-12-10T10:00:00+00:00", "seconds": 60, "exp": 5, "exp_lost": 0, "mesos": 0, "items": [%s]%s}'
ODD = (OLD % ('{"name": "Leaf", "id": 7, "count": 2}', ""), OLD % ('{"name": "Leaf", "game_id": 4000019, "count": 2, "tab": "etc", "used": 1, "by_messages": 0}', ""),
       OLD % ('{"name": "Tree Branch", "game_id": null, "count": 9, "tabs": [{"count": 4, "tab": "etc"}, {"count": 5, "tab": "use"}]}', ', "ended": "2026-12-10T11:00:00+00:00"'),
       OLD % ('{"name": "Leaf", "count": "2"}', ""), "", "[]", '{"mesos": "x"}', OLD.replace("60", "-1.5") % ("", ""), OLD.replace("60", "NaN") % ("", ""))
FILES = ("current.json", "current.json.new", "sessions.jsonl")


def slot(told: Any) -> dict[str, Any]:
    """A place as the inventory's reader gives it, with what the tracker looks at."""
    name, count = told if isinstance(told, list) else (None, None)
    return {"name": name, "count": count, "empty": told == 0, "covered": {None: True, "?": False}.get(told) if told != 0 and name is None else None}


class Play:
    """What the host tells the plugin, picture after picture."""

    def __init__(self, seed: int) -> None:
        self.draw = draw = Draw(seed)
        self.worlds = {tab: World(draw, tab) for tab in CATEGORIES}
        self.showings = {tab: Showing(draw, world) for tab, world in self.worlds.items()}
        self.tab: str | None = draw.one((None, *CATEGORIES))
        self.time, self.every = draw.one((0.0, 1000.0, 86400.5)), draw.one((0.25, 0.5, 0.5, 1.0))
        self.exp, self.need, self.hp, self.mp, self.map = 20_000, draw.one((40_000, 25_000_000)), 300, 200, "Henesys"
        self.values: dict[str, dict[str, Any]] = {}
        self.areas: dict[str, dict[str, Any]] = {}
        self.sequence, self.stint, self.quiet = 0, 1, 0  # `quiet`: for how many more steps nobody plays
        self.shop: str | None = None
        self.lost: str | None = None  # the event that took the game out of sight
        self.scale = draw.one((1, 2, 2))
        self.older = draw.chance(100)  # a host that sends no `picture_time`
        self.level_unread = draw.chance(300)
        self.steps: list[list[Any]] = []
        self.picture_time: float | None = None

    def event(self, kind: str, time: float | None = None, **data: Any) -> None:
        self.sequence += 1
        self.steps.append(["event", {"kind": kind, "stint": self.stint, "time": self.time if time is None else time, "sequence": self.sequence, "data": data}])

    def value(self, name: str, value: Any, visible: bool = True) -> None:
        if visible:
            self.values[name] = {"value": value, "read_at": self.time, "visible": True}
        elif name in self.values:
            self.values[name] = {**self.values[name], "visible": False}

    def gains(self) -> None:
        """EXP, mesos, deaths and items, with their events."""
        draw = self.draw
        if draw.chance(60):
            amount = draw.one((3, 70, 1234, 90_000))
            self.exp += amount
            self.event("exp_progress", amount=None if draw.chance(50) else amount, across_gap=draw.chance(50))
            if draw.chance(500):
                self.event("exp_received", amount=amount)
        if draw.chance(8):
            lost = draw.between(1, 900)
            self.exp -= lost
            self.event("exp_progress", amount=-lost, across_gap=False)
            if draw.chance(700):
                self.event(draw.one(("died", "death_updated")), None if draw.chance(900) else self.time - 1, exp_lost=lost)
        if draw.chance(40):
            self.event("mesos_gained", amount=draw.one((9, 480, 1_250_000)))
        if draw.chance(10):
            self.event("item_not_in_table")
        if draw.chance(5):
            self.event("item_gained", item=draw.one(NAMES), count=draw.between(1, 3), id=None, category=draw.one((None, "Setup", "Cash", "Etc")))
        if draw.chance(60):
            self.mp -= 3
        if draw.chance(20):
            self.hp += draw.one((-20, 20))

    def items(self, step: int) -> None:
        for tab, world in self.worlds.items():
            if self.quiet == 0:
                world.happens(step)
            for name, count in world.messages(step):
                self.event("item_gained", self.time - self.draw.one((0, 0, 0, 0.5)), item=name, count=count, id=self.draw.one((None, 4000000 + len(name))), category=CATEGORIES[tab])

    def read(self) -> None:
        """What reads in this picture."""
        draw = self.draw
        covered = draw.chance(30)
        self.held = max(0, self.held - 1) or (draw.between(8, 40) if self.level_unread and draw.chance(40) else 0)
        if not self.held:
            self.value("exp", self.exp, not covered)
        if "exp" in self.values:  # the status bar's reader never gives the one without the other, and Python's panel fails at it
            self.value("exp_percent", round(self.exp % self.need / self.need * 100, 2), not covered)
        self.value("hp", self.hp)
        self.value("mp", self.mp)
        if draw.chance(4):
            self.map = draw.one(("Henesys", "Ellinia"))
        self.value("map", self.map)
        area = {"x": 1, "y": 2, "width": 3, "height": 4, "reason": "", "scale": self.scale}
        self.areas = {"exp_text": {**area, "reason": "covered" if covered else ""}, "level_badge": {**area, "reason": "unreadable" if self.level_unread else ""}}
        if draw.chance(20):
            self.level_unread = not self.level_unread
        if draw.chance(10):
            del self.areas[draw.one(("exp_text", "level_badge"))]
        if draw.chance(8):
            self.shop = None if self.shop else draw.one(("shop", "player_shop"))
        if self.shop:
            self.areas[self.shop] = area
            if self.shop == "player_shop":
                self.value("player_shop", {"scroll_position": draw.one((None, 0, 0, 3))})
        if draw.chance(10):
            self.areas["descriptions"] = area
            stats = draw.one((None, {"level": 10}, {"level": 20}))
            self.value("descriptions", draw.one(([], [{"name": draw.one(NAMES), "equipment": stats}])))
        if self.tab is not None:
            self.inventory(area)
        else:
            self.value("inventory", None, False)
            self.value("inventory_part", None, False)

    def inventory(self, area: dict[str, Any]) -> None:
        draw, tab = self.draw, self.tab
        world, showing = self.worlds[tab], self.showings[tab]
        self.areas["inventory"] = {**area, "reason": draw.one(("", "", "", "", "not_needed")) if draw.chance(10) else ""}
        slots = [slot(place) for place in world.seen(showing.down, showing.covered)]
        if tab == "equip":
            for one in slots:
                one["count"] = None
        if draw.chance(30):
            draw.one(slots).update(name=None, count=None, empty=False, covered=None)  # nobody can tell whether something covers it
        if draw.chance(3):
            slots.pop()
        changing = draw.chance(10)
        self.value("inventory", {"tab": None if changing else draw.one(("setup", "cash")) if draw.chance(10) else tab, "slots": slots, "mesos": 1000}, not draw.chance(5))
        self.value("inventory_part", world.part(showing.down), not draw.chance(20))

    def state(self, new: bool) -> None:
        if self.lost is None:
            self.picture_time = self.time
        state = {"time": round(self.time + 0.05, 3), "values": dict(self.values), "areas": dict(self.areas), "scale": self.scale, "text_size": 1.0}
        if not self.older:
            state |= {"picture_time": None if self.lost else self.picture_time, "new_picture_time": self.time if new else self.steps_new}
        self.steps_new = state.get("new_picture_time")
        self.steps.append(["state", state])

    steps_new: float | None = None
    held = 0  # for how many more steps the EXP reads and is not accepted

    def step(self, step: int) -> None:
        draw = self.draw
        self.quiet = max(0, self.quiet - 1) or (draw.between(20, 60) if draw.chance(4) else 0)
        self.time = round(self.time + (draw.one((3.5, 4.0)) if self.quiet else self.every * (40 if draw.chance(5) else 1)), 3)
        if draw.chance(30):
            self.tab = draw.one((None, *CATEGORIES))
        for showing in self.showings.values():
            showing.goes_on()
        if draw.chance(8) and self.lost is None:
            self.lost = draw.one(sorted(LOST_AND_FOUND))
            self.event(self.lost, reason="minimized")
        elif self.lost and draw.chance(150):
            self.event(LOST_AND_FOUND[self.lost], reason=draw.one(("minimized", "other")))
            self.lost = None
        if draw.chance(2):
            self.stint += 1
            self.event("stint_started")
        first = draw.chance(500)  # the events of a picture before its state, or after it
        if not first:
            self.show()
        if self.quiet == 0 and self.lost is None:
            self.gains()
        self.items(step)
        if first:
            self.show()

    def show(self) -> None:
        new = not self.draw.chance(40)
        if self.lost is None and new and not self.quiet:
            self.read()
        elif self.lost:
            self.values = {name: {**value, "visible": False} for name, value in self.values.items()}
            self.areas = {}
        else:
            self.values = {name: {**value, "read_at": self.time} if value["visible"] else value for name, value in self.values.items()}
        self.state(new)

    def player(self) -> None:
        """Clicks, settings, and what befalls the program and its files."""
        draw, steps = self.draw, self.steps
        for button, often in zip(BUTTONS, (60, 8, 60, 4, 10, 15, 4)):
            if draw.chance(often):
                steps.append(["click", button])
        if draw.chance(4):
            steps.append(["settings", {"pause_when_away": draw.chance(700), "away_after_minutes": draw.one((1, 1, 2, 30))}])
        if draw.chance(3):
            steps.append(["date", draw.one(DATES)])
        if draw.chance(3):  # turned off and on, or crashed
            steps += [["goodbye"]] if draw.chance(500) else []
            if draw.chance(150):
                steps.append(["file", "current.json", draw.one(ODD)])
            steps.append(["hello", {}])
        if draw.chance(3):  # something is in the place of a file, for a while
            name = draw.one(FILES)
            steps.append(["folder", name, True])
            self.blocked.append(name)
        elif self.blocked and draw.chance(50):
            steps.append(["folder", self.blocked.pop(), False])
        if draw.chance(2):  # the computer stopped in the middle of a line
            steps.append(["file", "sessions.jsonl", '{"started": "2026'])

    blocked: list[str]


def plugin_evening(seed: int, length: int) -> dict[str, Any]:
    """An evening for the whole plugin. The states are whole here; the tool writes down what changes."""
    play = Play(seed)
    play.blocked = []
    play.steps.append(["hello", {"pause_when_away": True, "away_after_minutes": play.draw.one((1, 2))}])
    for step in range(length):
        play.step(step)
        play.player()
    play.steps.append(["goodbye"])
    return {"web": play.draw.chance(200), "steps": play.steps}
