"""The game as the Progression Tracker gets it: a picture every half second with what is open in it, and the events of its messages. Every item,
count and place is made up."""

from __future__ import annotations

from leafpeek.builtin.inventory import Inventory, Slot
from leafpeek.host.plugins import plain
from leafpeek.plugin import Area, Button, Event, State, Value
from leafpeek.plugins.progression_tracker.bag import EMPTY, SLOTS, UNNAMED, WHOLE, Thing
from leafpeek.plugins.progression_tracker.main import Tracker

SHOP = Area(0, 0, 461, 376, "", 1)
CATEGORIES = {"equip": "Equip", "use": "Use", "etc": "Etc", "setup": "Setup"}


def slot(tab, place):
    """What the reader gives for a place of the tab: a thing, EMPTY, UNNAMED (in plain view, without a name) or None (something covers it)."""
    if place == EMPTY:
        return Slot(empty=True)
    if place is None or place == UNNAMED:
        return Slot(covered=place is None)
    return Slot(place.name, None if tab == "equip" else place.count, None)


class Game:
    """`events_first`: whether the events of a picture reach the plugin before the state with that picture, or after it."""

    def __init__(self, folder, events_first=True, time=1000.0, every=0.5):
        self.events_first, self.time, self.every = events_first, time, every
        self.values, self.areas, self.waiting = {"exp": Value(20_000, time, True), "exp_percent": Value(20.0, time, True)}, {}, []
        self.bags = {"equip": {}, "use": {}, "etc": {}}  # what lies in each tab, by its place
        self.tab, self.part, self.down, self.covered = None, WHOLE, 0, ()
        self.scale = 2  # how many pixels of the picture one of the game's takes
        self.settings = {}  # the plugin's, where they are not the usual ones
        self.tracker = Tracker()
        self.tracker.open(folder)

    # What the player does

    def press(self, text):
        next(p for row in self.rows() for p in row.parts if isinstance(p, Button) and p.text == text).action()
        return self

    def show(self, tab, seconds=2.0, part=WHOLE, down=0, covered=(), shop=None):
        """The inventory open at this tab, scrolled `down` rows. `shop`: the area of a shop that is open beside it."""
        self.tab, self.part, self.down, self.covered = tab, part, down, covered
        return self.play(seconds, shop)

    def close(self, seconds=1.0):
        self.tab = None
        return self.play(seconds)

    def play(self, seconds, shop=None):
        self.areas = {} if shop is None else {shop: SHOP}
        for _ in range(round(seconds / self.every)):
            self.picture()
        return self

    # What the game and the host do

    def tell(self, kind, after=0.0, **data):
        """An event that comes with the next picture, or `after` seconds later than that."""
        self.waiting.append((after, kind, data))
        return self

    def message(self, name, count=1, tab="etc", times=1, id=None, after=0.0):
        for _ in range(times):
            self.tell("item_gained", after, item=name, count=count, category=CATEGORIES[tab], id=id)
        return self

    def picture(self):
        self.time = round(self.time + self.every, 3)
        self._read()
        now = [(kind, data) for after, kind, data in self.waiting if after <= 0]
        self.waiting = [(after - self.every, kind, data) for after, kind, data in self.waiting if after > 0]
        if not self.events_first:
            self.rows()
        for kind, data in now:
            self.tracker.add(Event(kind, 1, self.time, 1, data))
        if self.events_first:
            self.rows()
        return self

    def _read(self):
        self.values["exp"] = Value(20_000, self.time, True)
        if self.tab is None:
            for name in ("inventory", "inventory_part"):
                if name in self.values:
                    self.values[name] = Value(self.values[name].value, self.values[name].read_at, False)
            return
        first = self.down * 5
        places = [None if i in self.covered else self.bags.get(self.tab, {}).get(i, EMPTY) for i in range(first, first + SLOTS)]
        self.values["inventory"] = Value(plain(Inventory(self.tab, tuple(slot(self.tab, place) for place in places), 1000)), self.time, True)
        if self.part is not None:
            self.values["inventory_part"] = Value(self.part, self.time, True)

    # What the player reads

    def state(self, after=0.05):
        return State(self.time + after, dict(self.values), self.areas, self.scale, picture_time=self.time, new_picture_time=self.time)

    def rows(self):
        return self.tracker.rows(self.state(), self.settings)

    def lines(self):
        return ["".join(p.text if isinstance(p, Button) else p for p in row.parts) for row in self.rows()]

    def text(self):
        return "\n".join(self.lines())


def things(**places):
    """`things(p0=("Leaf", 7))`: what lies in which place."""
    return {int(place[1:]): Thing(*thing) if isinstance(thing, tuple) else thing for place, thing in places.items()}
