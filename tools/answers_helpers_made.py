"""Made-up evenings for tools/answers_helpers.py: long sequences by a random generator, in which what is rare in the tests comes often and together."""

from __future__ import annotations

import random
from collections.abc import Iterable, Iterator
from typing import Any

from answers import read_back, written
from answers_helpers import ROW, SHOP, Case, States, plain, shop_of, short

from leafpeek.engine.state import Event
from leafpeek.helpers import ExpProgress
from leafpeek.plugin import Area, State, Value

# Names that the tables have, among them two that begin alike, one longer than a row shows, and two that no table has
NAMES = ("Red Potion", "Orange Potion", "Shoes Speed Scroll: Greater", "Shoes Speed Scroll: Lesser", "Brown Skullcap", "Leaf", "No such thing", "Red Pot")
SHOWN = 20  # letters, after which the made-up shop shortens a name


def shown(name: str) -> str:
    return name if len(name) <= SHOWN else name[:SHOWN] + "..."


class Shop:
    """A made-up shop, whose owner takes things out and puts others in."""

    def __init__(self, chance: random.Random) -> None:
        self.chance = chance
        self.seller, self.title = chance.choice(("Ann", "Bea")), chance.choice(("Shop", "Shop", "Cheap things"))
        self.items = [self.item() for _ in range(chance.choice((1, 5, 6, 7, 12, 13, 15, 20)))]

    def item(self) -> dict[str, Any]:
        chance = self.chance
        return {"name": shown(chance.choice(NAMES[:chance.choice((2, 5, 8))])), "id": None, "category": None, "count": chance.choice((1, 1, 2, 9)),
                "per_bundle": chance.choice((1, 1, 10)), "price": chance.choice((100, 100, 200, 5000)), "sold": False}

    def change(self) -> None:
        chance, at = self.chance, self.chance.randrange(len(self.items))
        what = chance.choice(("out", "in", "sold", "count"))
        if what == "out" and len(self.items) > 1:
            del self.items[at]
        elif what == "in":
            self.items.insert(at, self.item())
        elif what == "sold":
            self.items[at] = {**self.items[at], "sold": True, "count": 0}
        else:
            self.items[at] = {**self.items[at], "count": self.items[at]["count"] + 1}

    @property
    def pages(self) -> int:
        return -(-len(self.items) // 6)

    def look(self, page: int) -> dict[str, Any]:
        """What the reader gives of a page, with much of it covered."""
        chance = self.chance
        cover = chance.choice((0.0, 0.0, 0.3, 0.6, 0.9, 1.0))
        in_sight = [{**one, "place": [5, 156 + 40 * k, 199, 36]} for k, one in enumerate(self.items[6 * page:6 * page + 6])]
        rows: list[Any] = [None if chance.random() < cover else one for one in in_sight]
        if None in rows and chance.random() < 0.3:
            rows += [None] * chance.randrange(7 - len(rows))  # covered empty places
        if chance.random() < 0.02:
            rows = [None if one is None else {**one, "price": one["price"] + 1} for one in rows]  # misread
        read = chance.random()
        place = round(186 * page / (self.pages - 1)) if self.pages > 1 else 0
        odd = (False, False, chance.choice((None, 0, 1, 2, 46, 47, 62, 94, 95, 124, 184, 185, 186)))  # a bar that no reader gives, or that is a pixel off
        bar = (None, None, None) if read < 0.35 else odd if read < 0.38 else (page == 0, page == self.pages - 1, place)
        return {"seller": self.seller if chance.random() < 0.85 else chance.choice((None, "")), "title": self.title if chance.random() < 0.9 else None, "rows": rows,
                "first_row_visible": bar[0], "last_row_visible": bar[1], "scroll_position": bar[2],
                "covered": [None if one is not None else chance.choice((None, True, False)) for one in rows], "text_in_view": [chance.random() < 0.1 for _ in rows]}

    def hovered(self, page: int, k: int) -> list[Any]:
        """The description of the item under a mouse that points at this row, mostly the right one."""
        chance, in_sight = self.chance, self.items[6 * page:6 * page + 6]
        full = [name for name in NAMES if k < len(in_sight) and shown(name) == in_sight[k]["name"]]
        name = chance.choice(full) if full and chance.random() < 0.85 else chance.choice((None, *NAMES))
        across, down = chance.choice((4, 5, 50, 50, 50, 203, 204)), 156 + 40 * k + chance.choice((0, 10, 10, 35, 36, 39))
        return [{"name": name, "place": [across + 6, down + 36 + chance.choice((0, 24)), 200, 90], "at_edge": chance.random() < 0.3,
                 "mouse": [across, down] if chance.random() < 0.6 else None}] if chance.random() < 0.95 else []


def shop_evening(seed: int, steps: int) -> Iterator[Case]:
    """Shops with pages that turn, rows that are covered, taken out, sold and put in, the mouse on a row, and times without a shop."""
    chance = random.Random(seed)
    shop, page, now, new, away, mouse = Shop(chance), 0, 100.0, 100.0, False, None
    remembered, slots = States(["player_shop", "equipment_numbers"], ["player_shop", "descriptions"]), States(["player_shop"], [])
    to_remembered, to_slots = [], []
    kept: dict[str, Value] = {}
    for _ in range(steps):
        now += chance.choice((0.25, 1.0, 1.9, 2.0, 2.1, 30.0, 59.5, 60.0, 61.0)) if chance.random() < 0.2 else 0.5
        what = chance.random()
        if what < 0.12:
            page = chance.randrange(shop.pages)
        elif what < 0.19:
            shop.change()
        elif what < 0.21:
            shop = Shop(chance)
        away = chance.random() < (0.6 if away else 0.06)
        if chance.random() < 0.25:
            mouse = None if chance.random() < 0.4 else chance.randrange(6)
        page = min(page, shop.pages - 1)
        again, no_picture = chance.random() < 0.08, chance.random() < 0.06
        new = new if again or no_picture else now
        if away:
            kept = {name: Value(one.value, one.read_at, False) for name, one in kept.items() if chance.random() < 0.9}
        elif again and "player_shop" in kept:
            kept = {name: Value(one.value, now, True) for name, one in kept.items()}
        elif not no_picture:
            kept = {"player_shop": Value(shop.look(page), now, chance.random() < 0.97)}
            if mouse is not None:
                kept["equipment_numbers"] = Value(shop.hovered(page, mouse), now - chance.choice((0, 0, 0, 0.5)), chance.random() < 0.97)
        corner = (300, 20) if seed % 3 == 0 else (0, 0)
        scale = 2 if seed % 4 == 1 else 1
        areas = {} if away else {"player_shop": Area(*corner, 512, 400, "", scale)}
        if not away and mouse is not None and chance.random() < 0.97:
            areas["descriptions"] = Area(*corner, 900, 700, "", scale)
        state = State(now + chance.choice((0.0, 0.1)), dict(kept), areas, 1, 1.0, None if no_picture else now, new)
        to_remembered.append(remembered.step(state))
        to_slots.append(slots.step(state))
        if chance.random() < 0.01:
            to_slots.append(["forget"])
            to_remembered.append(["forget"])
    yield "helper_remembered", f"evening {seed}", {"rows": remembered.rows, "steps": to_remembered}
    yield "helper_slots", f"evening {seed}", {"rows": slots.rows, "steps": to_slots}


HEARD = (("exp_progress", {"amount": 5}), ("exp_progress", {"amount": 0}), ("exp_progress", {"amount": -5}), ("exp_progress", {"amount": None}), ("mesos_gained", {}),
         ("item_gained", {}), ("exp_received", {}), ("item_not_in_table", {}), ("capture_resumed", {"reason": "minimized"}), ("capture_resumed", {"reason": "hidden"}),
         ("capture_resumed", {}), ("game_window_found", {}), ("stint_started", {}), ("died", {}))


def presence_evening(seed: int, steps: int) -> Iterator[Case]:
    chance = random.Random(seed)
    ring = {"name": "Ring", "equipment": {"stats": [["STR", 1]]}}
    under = ([], [ring], [{**ring, "equipment": None}], [{**ring, "equipment": {"stats": []}}], [{"name": "Hat", "equipment": None}])
    values: dict[str, Any] = {"mp": 40, "exp": 100, "hp": 50, "map": "A", "player_shop": {"scroll_position": 0}, "descriptions": [ring]}
    now, states, windows = 1000.0, States(values, ["shop", "player_shop", "inventory", "descriptions", "exp"]), {"exp"}
    told: list[Any] = []
    for _ in range(steps):
        now += chance.choice((0.5, 1.0, 5.0, 5.5, 20.0, 40.0, 119.0, 120.0, 130.0))
        for name in ("exp", "hp", "mp"):
            values[name] += chance.choice((1, -1)) if chance.random() < 0.06 else 0
        if chance.random() < 0.05:
            values["map"] = chance.choice(("A", "B", None))
        if chance.random() < 0.08:
            values["player_shop"] = {"scroll_position": chance.choice((0, 93, None))}
        if chance.random() < 0.08:
            values["descriptions"] = chance.choice(under)
        if chance.random() < 0.05:
            windows ^= {chance.choice(("shop", "player_shop", "inventory", "descriptions"))}
        reason = chance.choice(("", "", "", "", "not_needed"))
        areas = {} if chance.random() < 0.05 else {name: Area(0, 0, 9, 9, reason if name in ("exp", "descriptions") else "", 1) for name in sorted(windows)}
        seen = {name: Value(values[name], now, chance.random() < 0.95) for name in values if chance.random() < 0.97}
        told.append(states.step(State(now + 0.25, seen, areas, picture_time=None if chance.random() < 0.05 else now - chance.choice((0, 0, 0, 3))), whole=True))
        if chance.random() < 0.12:
            kind, data = chance.choice(HEARD)
            told.append(["event", kind, short(now - chance.choice((0, 0.25, 6.0, 130.0))), data])
        if chance.random() < 0.02:
            told.append(["sign", short(now), "a click"])
    yield "helper_presence", f"evening {seed}", {"time": 1000.0, "away_after": chance.choice((120.0, 60.0)), "steps": told}


def rate_evening(seed: int, steps: int) -> Iterator[Case]:
    """Times and amounts with many digits, whose sums are rounded, and stretches told late."""
    chance = random.Random(seed)
    for own in (True, False):
        now, told = 0.0, []
        for _ in range(steps):
            now += chance.choice((1.0, 7.3, 29.9, 30.0, 0.1, 90.0, chance.random() * 100))
            start, what = now - chance.random() * chance.choice((5, 100, 1500)), chance.random()
            if what < 0.5:
                told.append(["add", written(now), chance.choice((1, 250, written(chance.random() * 1000), 0.1))])
            elif what < 0.65:
                told.append(["skip" if own else "leave_out", written(start), written(chance.choice((now, start, start + 10)))])
            elif own or what < 0.85:
                told.append(["per_hour", written(now + chance.choice((0, 0, 40.5)))])
            else:
                reason = chance.choice(("pause", "away"))
                told.append(chance.choice((["begin", reason, written(start)], ["end", reason, written(now)], ["cancel", reason])))
        yield "helper_rate", f"evening {seed}, {'its own' if own else 'shared'} stretches", {"window": chance.choice((1, 10)), "own": own, "steps": told}
    now, told = 0.0, []
    for _ in range(steps):
        now += chance.random() * 20
        start, reason = now - chance.random() * 50, chance.choice(("pause", "away", "game"))
        told.append(chance.choice((["add", written(start), written(now)], ["begin", reason, written(start)], ["end", reason, written(now)], ["cancel", reason], ["forget", written(start)],
                                   ["seconds", written(start), written(now)], ["seconds", 0, written(now)], ["begun", reason], ["goes_on", reason])))
    yield "helper_stretches", f"evening {seed}", {"steps": told}


LINES = (("exp", 11, "", ""), ("exp", 11, "", ""), ("party_exp", 2, "", ""), ("mesos", 53, "", ""), ("mesos", 60, "", ""), ("item", 1, "Orange Potion", "Use"),
         ("item", 1, "Orange Potlon", "Use"), ("item", 2, "Red Potion", "Use"), ("item", 1, "Horny Mushroo...", "Etc"), ("item", 1, "No such thing", "Etc"), ("item", 1, "Leaf", "Etc"),
         ("item", 1, "Orange Potion", "Uze"))


def lines_evening(seed: int, steps: int) -> Iterator[Case]:
    """Messages that come, fade at a speed that changes, are hidden, stand still and are misread."""
    chance = random.Random(seed)
    now, speed, stack, told, before = 0.0, 0.3, [], [], None
    for _ in range(steps):
        seconds = chance.choice((0.25, 0.25, 0.25, 0.5, 1.0))
        now += seconds
        if chance.random() < 0.1:
            speed = chance.choice((0.0, 0.1, 0.2, 0.3, 0.6, 1.2))
        stack = [[line, strength - speed * seconds] for line, strength in stack if strength > speed * seconds]
        for _ in range(chance.choice((0, 0, 0, 1, 1, 2, 6))):
            stack.insert(0, [chance.choice(LINES), chance.choice((1.0, 0.98, 0.9))])
        stack = stack[:6]
        lines: list[Any] = [None if strength < 0.3 or chance.random() < 0.08 else [*line, short(round(strength + chance.choice((0, 0, 0.02, -0.02, 0.05)), chance.choice((3, 9)))), False]
                            for line, strength in stack]
        lines += [None] * (6 - len(lines))
        lines = before if before is not None and chance.random() < 0.05 else lines
        before, how = lines, chance.random()
        state = {} if how < 0.01 else {"gain_lines": [lines, short(now if how > 0.03 else now - seconds), how > 0.06]}
        told.append([[["stint_started", short(now), {}]] if chance.random() < 0.03 else [], state])
    yield "helper_events", f"messages of evening {seed}", {"helper": "gains", "letters": chance.choice(("crossover", "windows")), "steps": told}


def fight_evening(seed: int, steps: int) -> Iterator[Case]:
    """Levels, EXP and HP as the events tell them, with deaths, checks of who plays, and readings without a level."""
    chance = random.Random(seed)
    now, hp, seen_at, checking, counting = 0.0, 100, 0.0, False, ExpProgress()
    level, exp, need = before = (40, 5000, 100_000)
    told: dict[str, list[Any]] = {"level_ups": [], "exp_progress": [], "deaths": []}

    def values(of: tuple[int, int, int], known: bool) -> dict[str, Any]:
        return {"level": of[0] if known else None, "exp": of[1], "exp_percent": short(round(of[1] * 100 / of[2], 2))}

    for _ in range(steps):
        now += chance.choice((0.25, 0.5, 0.5, 1.0, 1.1, 1.25, 1.3, 2.0, 2.1))
        events: list[Any] = []
        if chance.random() < 0.01:
            events.append(["stint_started", short(now), {}])
            checking = False
        if chance.random() < (0.5 if checking else 0.06):
            outcome = {"outcome": chance.choice(("same_character", "same_character", "different_character"))}
            events.append(["identity_check_ended", short(now), outcome] if checking else ["identity_check_started", short(now), {}])
            checking = not checking
        what = chance.random()
        if what < 0.3:
            exp += chance.choice((0, 50, 500))
        elif what < 0.36:
            exp = max(0, exp - need // 10)
        elif what < 0.40:
            level, exp, need = level + 1, chance.choice((0, 700, 2000)), round(need * 1.08)
        elif what < 0.44 and level > 2:
            level, need = level - 1, round(need / 1.08)
            exp = need * 99 // 100
        elif what < 0.45:
            level, exp = level + 2, 10
        if (level, exp, need) != before:
            known = chance.random() < 0.7
            events.append(["value_changed", short(now), {"old": values(before, known and chance.random() < 0.9), "new": values((level, exp, need), known), "first": False,
                                                         "across_gap": chance.random() < 0.2}])
            before = level, exp, need
        if chance.random() < 0.02:
            events.append(["value_changed", short(now), {"old": {}, "new": {"hp": chance.choice((0, 50))}, "first": True, "across_gap": False}])
        hp = 0 if chance.random() < 0.08 or hp == 0 and chance.random() < 0.7 else chance.choice((100, 50))
        visible = not checking and chance.random() < 0.9
        seen_at = now if visible and chance.random() < 0.95 else seen_at
        made: list[Any] = []
        counting.on_observation([Event(kind, 1, read_back(time), 1, read_back(data)) for kind, time, data in events], {}, lambda kind, **data: made.append([kind, short(now), plain(data)]))
        told["level_ups"].append([events, {}])
        told["exp_progress"].append([events, {}])
        told["deaths"].append([[*events, *made], {"hp": [hp, short(seen_at), visible]} if chance.random() < 0.98 else {}])
    for helper, its in told.items():
        yield "helper_events", f"{helper} of evening {seed}", {"helper": helper, "letters": "crossover", "steps": its}


def covered_evening(seed: int, steps: int) -> Iterator[Case]:
    """Short lists that scrolled or not, with few different entries, so that several shifts fit."""
    chance = random.Random(seed)
    for n in range(steps):
        size, letters, same = chance.randrange(7), chance.choice(("ab", "abcdef")), chance.choice(("equal", "known"))
        seconds = (1, 2, None) if same == "known" else (1,)
        there = [None if chance.random() < 0.15 else [chance.choice(letters), chance.choice(seconds)] for _ in range(size + chance.choice((0, 0, 0, 0, 1)))]
        shift = chance.choice((0, 0, 0, 1, -1, 2))
        picture = [None if chance.random() < 0.4 or not 0 <= at + shift < len(there) else there[at + shift] if chance.random() < 0.95 else [chance.choice(letters), 1] for at in range(size)]
        key = [chance.choice((True, True, None)), chance.choice((False, False, None, True)), chance.choice((0, 0, None, 93))]
        old = [chance.choice((one, one, one, None)) for one in key]
        yield "helper_covered", f"evening {seed}, list {n + 1}", {
            "memory": None if chance.random() < 0.03 else [old, [[one, None if one is None else at, chance.choice((1, 2.5))] for at, one in enumerate(there)]], "key": key,
            "picture": [[one, chance.choice((at, at, None))] for at, one in enumerate(picture)], "read_at": 4, "same": same,
            "shifts": chance.choice((None, None, [], [-5, 0, 5], [-2, 2], [0, 1])), "unknown_differs": chance.random() < 0.3}


def bars() -> Iterator[Case]:
    """The scroll bar at each place where the answer turns: how many pages a list has when its thumb was seen there between the ends, once and together with
    another place. No reader gives 0 and 186 so, but an older host's rows can."""
    def take(position: int | None, first: bool = False, last: bool = False) -> list[Any]:
        value = {"seller": "Ann", "title": "Shop", "rows": [], "first_row_visible": first, "last_row_visible": last, "scroll_position": position}
        return ["take", shop_of(value, [])]

    for positions in [(0,), (1,), (2,), (45,), (46,), (47,), (48,), (61,), (62,), (63,), (92,), (93,), (94,), (95,), (184,), (185,), (186,), (93, 62), (62, 124), (46, 93), (93, 0), (37, 149), (31, 47)]:
        yield "helper_slots", f"the bar at {' and '.join(map(str, positions))}", {"rows": [], "steps": [*map(take, positions), take(186, last=True), take(0, first=True), take(positions[0])]}


LATER = ("covered", "price_end_covered", "text_in_view", "own_open")  # what LeafPeek 0.1.0 did not send of a player's shop


def older_hosts() -> Iterator[Case]:
    """Shops from a LeafPeek that sends less. They are written as they came, so nothing is filled in."""
    rows = [{**ROW, "name": name, "price": price, "place": [5, 156 + 40 * k, 199, 36]} for k, (name, price) in enumerate((("Leaf", 5), ("Red Potion", 7)))]
    for missing in (*((name,) for name in LATER), LATER):
        steps = []
        for picture, seen in enumerate((rows, [None, rows[1]], [None, None], rows)):
            shop = {name: one for name, one in {**SHOP, "seller": "Ann", "title": "Shop", "first_row_visible": True, "last_row_visible": True, "scroll_position": 0}.items() if name not in missing}
            now = 1.0 + picture
            steps.append(["anew", ["time", now], ["picture", now], ["new", now], ["v:player_shop", {**shop, "rows": seen if "own_open" in missing else [None if one is None else rows.index(one) for one in seen]}],
                          ["r:player_shop", [None, True]]])
        for function in ("helper_remembered", "helper_slots"):
            yield function, f"without {' and '.join(missing)}", {"rows": rows, "steps": steps}


def mouse_evening(seed: int, steps: int) -> Iterator[Case]:
    """The mouse rests on a row for a few pictures, with the right description or that of an item that slid there, while a browser's share stands still at
    times, and the shop goes out of sight meanwhile."""
    chance = random.Random(seed)
    states, told = States(["player_shop", "equipment_numbers"], ["player_shop", "descriptions"]), []
    pages = [[{"name": chance.choice(NAMES[:6]), "price": chance.choice((1, 2)), "count": 1, "per_bundle": 1, "sold": False} for _ in range(6)] for _ in range(2)]
    seller, now, picture, page, rests, k, name, there = chance.choice(("Ann", "Ann", None)), 1.0, 1.0, 0, 0, 0, "", True
    for _ in range(steps):
        now += chance.choice((0.5, 0.5, 1.0, 2.0))
        page = 1 - page if chance.random() < 0.12 else page
        if not rests and chance.random() < 0.35:
            rests, k = chance.randrange(1, 5), chance.randrange(6)
            name = chance.choice(NAMES) if chance.random() < 0.6 else pages[page][k]["name"]
        cover, bar = chance.choice((0.0, 0.6, 0.6, 1.0)), (None, None, None) if chance.random() < 0.4 else (page == 0, page == 1, 186 * page)
        rows = [None if chance.random() < cover or cover and rests and at == k else {**one, "place": [5, 156 + 40 * at, 199, 36]} for at, one in enumerate(pages[page])]
        picture = picture if chance.random() < 0.3 else now
        there = chance.random() < (0.85 if there else 0.4)
        shop = {"seller": seller, "title": "Shop", "rows": rows, "first_row_visible": bar[0], "last_row_visible": bar[1], "scroll_position": bar[2],
                "covered": [None if one else chance.choice((False, False, True, None)) for one in rows]}
        values = {"player_shop": Value(shop, picture, True)} if there else {}
        if there and rests:
            edge = chance.choice(({"at_edge": False}, {"at_edge": False}, {"at_edge": True}, {"at_edge": None}, {}))
            mouse = [50, 166 + 40 * k] if chance.random() < 0.7 else None
            values["equipment_numbers"] = Value([{"name": name, "place": [56, 202 + 40 * k, 200, 90], "mouse": mouse, **edge}], picture, True)
        rests = max(0, rests - 1)
        told.append(states.step(State(now, values, {window: Area(0, 0, 900, 700, "", 1) for window in ("player_shop", "descriptions")}, 1, 1.0, picture, picture)))
    yield "helper_remembered", f"the mouse, evening {seed}", {"rows": states.rows, "steps": told}


def evenings(seeds: Iterable[int], steps: int) -> Iterator[Case]:
    for seed in seeds:
        for evening in (shop_evening, mouse_evening, presence_evening, rate_evening, lines_evening, fight_evening, covered_evening):
            yield from evening(seed, steps)
