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
        self.lively = draw.one((5, 20, 60, 150))  # of a thousand steps, how many have each of the things that can happen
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
