"""Made-up grinds whose truth is known, to try the rule that counts items from the messages and the bag.

A grind is a session of ten minutes with one tab. Everything the rule gets goes through its own functions, as from the tracker. It draws from
a fixed seed and has no clock. The command that scores many of them is `model.py` in the plan of the item
2026-12-24-progression-tracker-the-player-shows-their-inventory-at-the-start-of-a-grind-so-that-the-drops-are-counted. What it takes for granted: the bag is shown after Start and again at End, nobody hunts before the first
showing or after End, a message is read at most 1.3 seconds after its gain, and a stack holds 100."""

from __future__ import annotations

import random
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field

from leafpeek.plugins.progression_tracker.bag import EMPTY, END, SLOTS, TOP, UNNAMED, WHOLE, Bag, Place, Thing

FULL = 100  # the most in one stack
QUIVER = 2000  # the same for arrows
IN_A_ROW = 5
ENDED = 600.0  # the click on End
WAIT = 60.0  # how long the tracker waits after it for the bag
SHOP = 12.0  # seconds a shop is open
FAR = 1e9
STILL_OPEN = 5.0  # seconds after it was last seen in which a shop counts as open


@dataclass(frozen=True)
class Scene:
    tab: str = "etc"
    size: int = 30  # places in the tab
    drops: float = 0.12  # a second, of each of three kinds; a fourth kind is new to the bag and comes less often
    missed: float = 0.3  # the share of messages that is never read
    twice: float = 0.0  # the share that is read twice
    picture_every: float = 0.5
    moves: float = 0.0  # a second, while the tab is in sight: a stack is moved, split or put onto another under the hand
    hand: float = 0.0  # a second: the hand comes to rest over two places
    covers: float = 0.0  # a second: something lies over eight places, and half the time over the scroll bar
    unnamed: int = 0  # things without a name
    learned: int = 0  # how many of them get their name on the way
    flicker: float = 0.0  # the share of readings in which a thing has no name
    misread: float = 0.0  # the share in which a count is wrong
    shops: int = 0
    coin: bool = False  # the shop's coin, by which it is found, is covered at times, with the bag in sight beside it
    pauses: int = 0
    shown_there: bool = True  # the bag is shown before and after each shop and pause
    gone: float = 0.0  # a second, of each kind: a stack, or a part of it, is handed in or thrown away
    picked_up: float = 0.0  # a second, while the tab is in sight: a stack is thrown down and picked up again
    worn: float = 0.0  # a second, while the tab is in sight: a piece is put on, taken off or swapped
    full: bool = False  # the stacks are nearly full, so that they run over into a second one
    shown_at_start: bool = True
    waits: bool = True  # nobody hunts before the bag was shown
    looks: float = 0.01  # a second: the player opens the tab on the way
    always: bool = False  # the tab stays open
    arrows: int = 0  # in the use tab: `a` are arrows that come by the bundle, so many at once, and go two or three at a shot
    few: bool = False  # the player has so few of them that their stacks are used up to the last one
    puts: float = 0.0  # a second, while the tab is in sight: a stack is put onto another of its kind, or split in two; the hand then rests there
    scrolls: bool = False  # on the way the player looks through the whole tab, not at one part of it
    lies: tuple[float, float] = (1, 6)  # how many seconds a stack that was thrown down lies there
    pairs: bool = False  # two alike pieces are thrown down together
    undressed: float = 0.0  # a second, while the tab is in sight: a worn piece is only taken off, or put on again
    late: float = 1.3  # the most seconds between a gain and its message
    blind: bool = False  # what lies in one column of the tab has no name, and gets it back in another place
    bundles: int = 1  # so many come with one drop
    back: float = 0.0  # so many seconds the player looks at the first end of the tab again, right after the first showing, and hunts already
    drops_a_stack: bool = False  # before each shop: a stack is thrown down in sight, the bag closed, the stack picked up, and then the shop opened


@dataclass
class Result:
    name: str
    gained: int
    used: int
    checked: bool
    truth: int
    truly_used: int
    by_messages: int
    highest: int  # the most by which the count was ever too high


@dataclass
class World:
    """The tab as it is, and what happens to it."""

    scene: Scene
    draw: random.Random
    now: float = 0.0
    gained: Counter[str] = field(default_factory=Counter)
    used: Counter[str] = field(default_factory=Counter)
    told: list[tuple[float, str, int]] = field(default_factory=list)  # when each message will be read
    ground: list[tuple[float, str, int]] = field(default_factory=list)  # thrown down, and when it is picked up
    running: bool = True
    shot: float = 0.0  # when the last arrows were shot

    def __post_init__(self) -> None:
        draw, scene = self.draw, self.scene
        self.equipment = scene.tab == "equip"
        self.places: list[Thing | None] = [None] * scene.size
        self.kinds = ["a", "b", "c", "n"]  # n is new to the bag
        free = draw.sample(range(scene.size), scene.size - 6)
        for name in "abc":
            for _ in range(draw.choice([1, 1, 2])):
                self.places[free.pop()] = Thing(name, self._some(90, 99) if scene.full else self._some(5, 99))
        nameless = [f"u{i}" for i in range(scene.unnamed)]
        for name in nameless + [f"z{i}" for i in range(8)]:
            self.places[free.pop()] = Thing(name, self._some(1, 90))
        self.learned = {name: draw.uniform(20, 550) if i < scene.learned else 1e9 for i, name in enumerate(nameless)}
        if scene.arrows:
            for i in self.of("a"):
                self.places[i] = Thing("a", draw.randint(3, 40) if scene.few else draw.randint(400, 1500))
        self.body = ["a", "w0", "w1", None]  # what the character wears

    def _some(self, least: int, most: int) -> int:
        return 1 if self.equipment else self.draw.randint(least, most)

    def most(self, name: str) -> int:
        """The most in one stack."""
        return 1 if self.equipment else QUIVER if self.scene.arrows and name == "a" else FULL

    def put(self, name: str, count: int = 1) -> bool:
        for _ in range(count):
            at = next((i for i, thing in enumerate(self.places) if thing and thing.name == name and thing.count < self.most(name)), None)
            if at is None:
                at = next((i for i, thing in enumerate(self.places) if thing is None), None)
                if at is None:
                    return False
                self.places[at] = Thing(name, 0)
            self.places[at] = Thing(name, self.places[at].count + 1)
        return True

    def take(self, at: int, count: int) -> None:
        thing = self.places[at]
        self.places[at] = Thing(thing.name, thing.count - count) if thing.count > count else None

    def of(self, name: str) -> list[int]:
        return [i for i, thing in enumerate(self.places) if thing and thing.name == name]

    def tell(self, name: str, count: int = 1) -> None:
        draw, scene = self.draw, self.scene
        if draw.random() >= scene.missed:
            when = self.now + draw.random() ** 3 * scene.late
            self.told.append((when, name, count))
            if draw.random() < scene.twice:
                self.told.append((when + draw.uniform(0.3, 2), name, count))

    def hunt(self, seconds: float) -> None:
        draw, scene = self.draw, self.scene
        for name in [*self.kinds, *list(self.learned)[:4]]:
            count = scene.arrows if name == "a" and scene.arrows else scene.bundles
            if draw.random() < scene.drops * seconds * (0.3 if name == "n" else 1) and self.put(name, count):
                self.gained[name] += count * self.running
                self.tell(name, count)
            if name == "a" and scene.arrows:
                self.shoot(seconds)
            elif scene.tab == "use" and draw.random() < scene.drops * 1.5 * seconds and (at := self.of(name)):
                self.take(at[0], 1)
                self.used[name] += self.running
            if scene.gone and name in self.kinds and draw.random() < scene.gone * seconds and (at := self.of(name)):
                count = self.places[at[0]].count
                count = count if draw.random() < 0.5 else draw.randint(1, count)
                self.take(at[0], count)
                self.used[name] += count * self.running

    def shoot(self, seconds: float) -> None:
        """A shot a second, and never two within half a second."""
        if self.now >= self.shot + 0.5 and self.draw.random() < 2 * seconds and (at := self.of("a")):
            self.shot = self.now
            count = min(self.draw.choice([2, 2, 3]), self.places[at[0]].count)
            self.take(at[0], count)
            self.used["a"] += count * self.running

    def pick_up(self) -> None:
        for when, name, count in self.ground:
            if when <= self.now and self.put(name, count):
                self.tell(name, count)
        self.ground = [thrown for thrown in self.ground if thrown[0] > self.now]

    def throw_down(self, rows: range, until: float) -> None:
        if at := [i for i in rows if self.places[i] and self.places[i].name in self.kinds]:
            i = self.draw.choice(at)
            self.ground.append((until, *self.places[i]))
            self.places[i] = None

    def touch(self, seconds: float, rows: range) -> int | None:
        """What the player does with the tab in sight. Returns the place over which the hand then rests."""
        draw, scene = self.draw, self.scene
        if scene.picked_up and draw.random() < scene.picked_up * seconds and (at := [i for i in rows if self.places[i] and self.places[i].name in self.kinds]):
            i = draw.choice(at)
            alike = self.of(self.places[i].name)[:2] if scene.pairs else [i]
            for i in alike:
                self.ground.append((self.now + draw.uniform(*scene.lies), *self.places[i]))
                self.places[i] = None
        if scene.worn and draw.random() < scene.worn * seconds:
            self._wear(rows)
        if scene.undressed and draw.random() < scene.undressed * seconds:
            self._undress()
        if scene.puts and draw.random() < scene.puts * seconds and (put := self._put_together(rows)) is not None:
            return put
        if not scene.moves or draw.random() >= scene.moves * seconds:
            return None
        i, j = draw.sample(rows, 2)
        here, there = self.places[i], self.places[j]
        if here is None:
            return None
        if there is None and here.count > 5 and draw.random() < 0.3:
            count = draw.randint(1, here.count - 1)
            self.places[i], self.places[j] = Thing(here.name, here.count - count), Thing(here.name, count)
        elif there and here.name == there.name and not self.equipment:
            count = min(here.count, self.most(here.name) - there.count)
            self.places[j] = Thing(there.name, there.count + count)
            self.take(i, count)
        else:
            self.places[i], self.places[j] = there, here
        return j

    def _put_together(self, rows: range) -> int | None:
        here = [i for i in rows if self.places[i] and self.places[i].name in self.kinds]
        pairs = [(i, j) for i in here for j in here if i != j and self.places[i].name == self.places[j].name and self.places[j].count < self.most(self.places[j].name)]
        if pairs and self.draw.random() < 0.6:
            i, j = self.draw.choice(pairs)
            count = min(self.places[i].count, self.most(self.places[i].name) - self.places[j].count)
            self.places[j] = Thing(self.places[j].name, self.places[j].count + count)
            self.take(i, count)
            return j
        large, free = [i for i in here if self.places[i].count > 1], [i for i in rows if self.places[i] is None]
        if not large or not free:
            return None
        i, j = self.draw.choice(large), self.draw.choice(free)
        count = self.draw.randint(1, self.places[i].count - 1)
        self.places[j] = Thing(self.places[i].name, count)
        self.take(i, count)
        return j

    def _undress(self) -> None:
        """A piece that is taken off goes to the first free place."""
        slot = self.draw.choice([1, 2])
        name = f"w{slot - 1}"
        if self.body[slot] == name and self.put(name):
            self.body[slot] = None
        elif self.body[slot] is None and (at := self.of(name)):
            self.places[at[0]], self.body[slot] = None, name

    def _wear(self, rows: range) -> None:
        """Mostly a swap, in which the piece that was worn takes the place of the other; else one is only put on or only taken off."""
        slot, i = self.draw.randrange(len(self.body)), self.draw.choice(rows)
        piece = self.places[i]
        if piece is None and self.body[slot] is None:
            return
        self.places[i], self.body[slot] = Thing(self.body[slot], 1) if self.body[slot] else None, piece.name if piece else None

    def seen(self, i: int) -> Place:
        thing, draw, scene = self.places[i], self.draw, self.scene
        if thing is None:
            return EMPTY
        if scene.blind and i % IN_A_ROW == 3:
            return UNNAMED
        if self.now < self.learned.get(thing.name, 0) or draw.random() < scene.flicker:
            return UNNAMED
        return Thing(thing.name, draw.randint(1, 99)) if scene.misread and draw.random() < scene.misread else thing


Showing = tuple[float, float, int]  # from, until, how many rows down the tab is scrolled


class Timetable:
    """When the tab is in sight, and how far it is scrolled then; and when a shop is open or the session is paused."""

    def __init__(self, scene: Scene, draw: random.Random) -> None:
        self.scene, self.draw = scene, draw
        self.rows = (scene.size - SLOTS) // IN_A_ROW  # how many rows the tab can be scrolled
        self.showings: list[Showing] = []
        self.hunting = self._tour(draw.uniform(2, 12)) if scene.shown_at_start else 0.0
        if scene.back and scene.shown_at_start:
            self.showings.append((self.hunting, self.hunting + scene.back, self.showings[0][2]))
        if not scene.waits:
            self.hunting = 0.0
        self.shops = [self._break(SHOP, SHOP + STILL_OPEN) for _ in range(scene.shops)]
        self.throws: list[tuple[float, float]] = []  # when a stack is thrown down, and when it is picked up
        self.pauses = [self._break(20, 20) for _ in range(scene.pauses)]
        if scene.always:
            self.showings.append((3, ENDED + WAIT, 0))
        else:
            self._on_the_way()
        if scene.drops_a_stack:
            for start, _ in self.shops:
                self._throw_before(start)
        self._tour(ENDED + 1)
        self._tour(ENDED + 20)  # the tracker still asks when something was in the way
        self.showings.sort()

    def _tour(self, at: float) -> float:
        """The player shows the tab from one end to the other. Returns when they are done."""
        down = list(range(self.rows + 1))
        for row in down if self.draw.random() < 0.5 else down[::-1]:
            seconds = self.draw.uniform(1.2, 3.5) if row in (0, self.rows) else self.draw.uniform(0.2, 0.8)
            self.showings.append((at, at + seconds, row))
            at += seconds
        return at

    def _break(self, seconds: float, unseen: float) -> tuple[float, float]:
        at = self.draw.uniform(80, 500)
        if self.scene.shown_there:
            at = self._tour(at) + self.draw.uniform(0.3, 6)
            self._tour(at + unseen + 1)
        return at, at + seconds

    def _throw_before(self, shop: float) -> None:
        """In the moments before the shop: the tab in sight for 4 seconds, a stack thrown down after 2 of them and picked up 1 to 5 seconds after the bag was closed.
        The shop opens once its message can have come."""
        up = shop - self.draw.uniform(1.5, 3)
        closed = up - self.draw.uniform(1, 5)
        self.showings = [(start, end if start >= shop else min(end, closed - 4), row) for start, end, row in self.showings if not closed - 4 <= start < shop]
        self.showings.append((closed - 4, closed, 0))
        self.throws.append((closed - 2, up))

    def _on_the_way(self) -> None:
        at = 30.0
        while at < ENDED - 30:
            at += self.draw.expovariate(self.scene.looks)
            seconds = self.draw.choice([1.5, 4, 15, 60])
            if at < ENDED - 30 and self.scene.scrolls:
                at = self._tour(at)
            elif at < ENDED - 30:
                self.showings.append((at, min(at + seconds, ENDED - 10), self.draw.randint(0, self.rows)))
            at += seconds

    def row(self, now: float) -> int | None:
        found = [row for start, end, row in self.showings if start <= now < end]
        return found[-1] if found else None

    def part(self, row: int) -> float | str:
        return WHOLE if not self.rows else round(TOP + (END - TOP) * row / self.rows)


def grind(seed: int, scene: Scene, bag_of: Callable[[str], Bag]) -> list[Result]:
    draw = random.Random(seed)
    world, times, bag = World(scene, draw), Timetable(scene, draw), bag_of(scene.tab)
    hand: tuple[float, set[int]] = (0.0, set())  # until when, over which places
    cover: tuple[float, set[int], bool] = (0.0, set(), False)  # and whether over the scroll bar
    coin_covered, shop_seen, next_picture = (0.0, 0.0), -FAR, 0.0
    trades: list[tuple[float, str]] = []  # when something is sold, or in the use tab b bought
    for start, end in times.shops:
        trades.append((draw.uniform(start, end - 1), "b" if scene.tab == "use" and draw.random() < 0.5 else draw.choice("ac")))
    before_end: set[float | str] = set()  # the ends of the tab that were seen before End, for which the tracker waits then
    highest: Counter[str] = Counter()
    # What the character wore at first came with it: none of that is a gain.
    scored = [*world.kinds, *(["w0", "w1"] if world.equipment else []), *(name for name, at in world.learned.items() if at < 1e9)]
    step, tick = 0.1, 0
    while world.now < ENDED + WAIT:
        tick += 1
        now = world.now = round(tick * step, 2)
        in_shop, paused = (any(start <= now < end for start, end in what) for what in (times.shops, times.pauses))
        row = times.row(now)
        if in_shop and not scene.coin:
            row = None
        elif in_shop:
            row = 0
        if now <= ENDED:
            world.running = not paused
            if now >= times.hunting and not in_shop:
                world.hunt(step)
            for trade in [trade for trade in trades if trade[0] <= now]:
                trades.remove(trade)
                if trade[1] == "b":
                    world.put("b", 60)
                else:
                    for i in world.of(trade[1]):
                        world.places[i] = None
            if row is not None:
                for throw in [throw for throw in times.throws if throw[0] <= now]:
                    times.throws.remove(throw)
                    world.throw_down(range(row * IN_A_ROW, row * IN_A_ROW + SLOTS), throw[1])
                under = world.touch(step, range(row * IN_A_ROW, row * IN_A_ROW + SLOTS))
                if under is not None:
                    hand = now + draw.uniform(0.3, 6), {under}
        world.pick_up()
        if scene.hand and now > hand[0] and draw.random() < scene.hand * step:
            hand = now + draw.uniform(1, 40), set(draw.sample(range(scene.size), 2))
        if scene.covers and now > cover[0] and draw.random() < scene.covers * step:
            cover = now + draw.uniform(0.5, 5), set(draw.sample(range(scene.size), 8)), draw.random() < 0.5
        if now < next_picture:
            continue
        next_picture = now + scene.picture_every
        if in_shop and now > coin_covered[1] and shop_seen > -FAR and draw.random() < 0.3 * scene.picture_every and scene.coin:
            coin_covered = now, now + draw.expovariate(1 / 2)
        if in_shop and not coin_covered[0] <= now <= coin_covered[1]:
            shop_seen = now
        told = [message for message in world.told if message[0] <= now and now <= ENDED and not paused]
        world.told = [message for message in world.told if message[0] > now]
        messages_first = draw.random() < 0.5  # the host can be a picture ahead with either
        bag.ending = now > ENDED
        for _, name, count in told if messages_first else ():
            bag.told(now, name, count)
        if paused or now - shop_seen <= STILL_OPEN:
            bag.forget()
        elif row is None:
            bag.closed()
        else:
            hidden = (hand[1] if now <= hand[0] else set()) | (cover[1] if now <= cover[0] else set())
            places = [None if i in hidden else world.seen(i) for i in range(row * IN_A_ROW, row * IN_A_ROW + SLOTS)]
            bag.look(now, None if now <= cover[0] and cover[2] else times.part(row), places)
        for _, name, count in () if messages_first else told:
            bag.told(now, name, count)
        for name in scored:
            highest[name] = max(highest[name], bag.count(name)[0] - world.gained[name])
        ends = {part for part, at in bag.looked().items() if part in (WHOLE, TOP, END) and (at > ENDED) == (now > ENDED)}
        if now <= ENDED:
            before_end |= ends
        elif now >= ENDED + 2 and before_end <= ends:
            break  # everything that was seen before End was seen once more
    lying: Counter[str] = Counter()  # what was not picked up again is gone
    for _, name, count in world.ground:
        lying[name] += count
    return [Result(name, *bag.count(name), bag.checked(name), world.gained[name], world.used[name] + lying[name], bag.messages[name], highest[name]) for name in scored]


SCENES = {
    "plain": Scene(),
    "40 places": Scene(size=40),
    "55 places": Scene(size=55),
    "stacks run over": Scene(full=True),
    "40, stacks run over": Scene(size=40, full=True),
    "moves": Scene(moves=0.1),
    "40, moves": Scene(size=40, moves=0.1),
    "hand and covers": Scene(hand=0.03, covers=0.05),
    "40, hand, covers, moves": Scene(size=40, hand=0.03, covers=0.05, moves=0.1),
    "5 unnamed, 3 learned": Scene(unnamed=5, learned=3),
    "unnamed, learned, moves": Scene(unnamed=5, learned=3, moves=0.1),
    "names come and go": Scene(flicker=0.03, unnamed=3),
    "40, names come and go": Scene(size=40, flicker=0.03, unnamed=3),
    "counts misread": Scene(misread=0.002),
    "messages twice": Scene(twice=0.03),
    "party: 60% missed": Scene(missed=0.6),
    "one picture a second": Scene(picture_every=1.0),
    "four pictures a second": Scene(picture_every=0.25),
    "a shop": Scene(shops=1),
    "a shop, its coin covered": Scene(shops=1, coin=True),
    "2 shops, bag not shown there": Scene(shops=2, shown_there=False),
    "a pause": Scene(pauses=1),
    "a pause, bag not shown there": Scene(pauses=1, shown_there=False),
    "open all the time": Scene(always=True),
    "open, moves, hand": Scene(always=True, moves=0.03, hand=0.03),
    "hunting while first shown": Scene(waits=False),
    "never shown at Start": Scene(shown_at_start=False),
    "handed in or thrown away": Scene(gone=0.002),
    "40, handed in or thrown away": Scene(size=40, gone=0.002),
    "thrown down and picked up": Scene(picked_up=0.03),
    "everything": Scene(moves=0.05, hand=0.02, covers=0.03, unnamed=4, learned=2, flicker=0.005, twice=0.01, shops=1, pauses=1),
    "everything, 40": Scene(size=40, moves=0.05, hand=0.02, covers=0.03, unnamed=4, learned=2, flicker=0.005, twice=0.01, shops=1, pauses=1),
}
PLAY = {  # kinds of play that a reviewer tried
    "stacks put together": Scene(puts=0.2),
    "40, stacks put together": Scene(size=40, puts=0.2, scrolls=True),
    "40, put together, 1 picture a s": Scene(size=40, puts=0.2, scrolls=True, picture_every=1.0),
    "40, put together, 10 pictures": Scene(size=40, puts=0.2, scrolls=True, picture_every=0.1),
    "55, put together, moves": Scene(size=55, puts=0.1, moves=0.1, scrolls=True),
    "40, puts, moves, hand, covers": Scene(size=40, puts=0.1, moves=0.1, scrolls=True, hand=0.03, covers=0.05),
    "a column without names, moves": Scene(blind=True, moves=0.1),
    "40, no names in a column, moves": Scene(size=40, blind=True, moves=0.1, scrolls=True),
    "picked up after a while": Scene(picked_up=0.03, lies=(10, 120)),
    "40, picked up after a while": Scene(size=40, picked_up=0.03, lies=(10, 120), scrolls=True),
    "picked up after a shop": Scene(picked_up=0.03, lies=(10, 120), shops=2),
    "40, back to the first end": Scene(size=40, back=8.0),
    "picked up before a shop": Scene(drops_a_stack=True, shops=1),
    "40, picked up before a shop": Scene(size=40, drops_a_stack=True, shops=1, scrolls=True),
    "messages up to 4 s late": Scene(late=4.0),
    "40, messages up to 4 s late": Scene(size=40, late=4.0, scrolls=True),
    "bundles": Scene(bundles=5),
    "40, bundles, put together": Scene(size=40, bundles=5, puts=0.1, scrolls=True),
    "40, handed in, put together": Scene(size=40, gone=0.002, puts=0.1, scrolls=True),
    "40, two shops, put together": Scene(size=40, shops=2, puts=0.1, scrolls=True),
}
EQUIPMENT = {
    "equipment": Scene(tab="equip", drops=0.02),
    "equipment, put on and taken off": Scene(tab="equip", drops=0.02, worn=0.05),
    "equipment, picked up again": Scene(tab="equip", drops=0.02, picked_up=0.03),
    "equipment, only taken off": Scene(tab="equip", drops=0.02, undressed=0.05),
    "equipment, two thrown together": Scene(tab="equip", drops=0.02, picked_up=0.03, pairs=True),
    "equipment, picked up late": Scene(tab="equip", drops=0.02, picked_up=0.03, lies=(10, 120)),
    "equipment, 40, back to first end": Scene(tab="equip", drops=0.02, size=40, back=8.0),
    "equipment, late messages": Scene(tab="equip", drops=0.02, late=4.0),
}
ARROWS = {
    "arrows": Scene(tab="use", arrows=15),
    "arrows, 60% missed": Scene(tab="use", arrows=15, missed=0.6),
    "arrows, open all the time": Scene(tab="use", arrows=15, always=True),
    "arrows, used to the last": Scene(tab="use", arrows=15, few=True),
    "arrows, to the last, always open": Scene(tab="use", arrows=15, few=True, always=True),
    "arrows, one picture a second": Scene(tab="use", arrows=15, few=True, always=True, picture_every=1.0),
    "arrows, few to a bundle": Scene(tab="use", arrows=3, few=True, always=True),
    "arrows, 40, hand, covers, moves": Scene(tab="use", arrows=15, size=40, hand=0.03, covers=0.05, moves=0.1),
    "arrows, shop, pause, 40": Scene(tab="use", arrows=15, size=40, shops=1, pauses=1),
    "arrows, thrown and picked up": Scene(tab="use", arrows=15, picked_up=0.03),
    "arrows, 40, back to the first end": Scene(tab="use", arrows=15, size=40, back=8.0),
}
