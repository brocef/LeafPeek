"""Made evenings for the books of the Debugger and Party Quester (`answers_small_plugins.py`): what the host tells a plugin, step by step.

Some are written by hand, for a limit or an odd message. The others come from a simple generator of our own, which gives the same numbers in every version of Python: a player opens and
closes windows, scrolls, points at things and covers them. No picture is read here. Values that no reader would give are among them where a plugin has a rule for them. All names are made up."""

from __future__ import annotations

import copy
import json
from collections.abc import Callable, Iterator
from typing import Any

from leafpeek.builtin.descriptions import LABELS, REASONS
from leafpeek.builtin.inventory import Slot, called
from leafpeek.host.plugins import plain
from leafpeek.tables import items, maps

Message = dict[str, Any]
Run = tuple[str, bool, list[Message]]
MANY = ("made: evening", "made: windows", "made: item details")  # how the names of the runs of the generator begin: their answers are written as checksums
DUST, COUPON, PASS = 4001024, 4001001, 4001002
DIMLIT, FIRST, LAST_STAGE, OTHER_MAP, TOWN = 80004400, 80000000, 80000400, 80004500, maps.titled("Victoria Road", "Henesys")[0].id


class Dice:
    """A linear congruential generator, whose next number is written in one line, so that it can be made again anywhere."""

    def __init__(self, seed: int) -> None:
        self.state = seed * 2_654_435_761 % 2 ** 32

    def below(self, most: int) -> int:
        self.state = (self.state * 1_664_525 + 1_013_904_223) % 2 ** 32
        return (self.state >> 8) % most

    def one_in(self, many: int) -> bool:
        return self.below(many) == 0

    def of(self, choices: Any) -> Any:
        return choices[self.below(len(choices))]


class World:
    """What the host knows, and the messages that it sends of it."""

    def __init__(self, time: float = 1000.0, scale: int = 2, text_size: float = 1.0) -> None:
        self.time, self.scale, self.text_size = time, scale, text_size
        self.values: dict[str, Any] = {}
        self.areas: dict[str, Any] = {}
        self.unread: list[Any] = []
        self.picture: float | None = time
        self.new: float | None = time
        self.sent: list[Message] = []

    def give(self, name: str, value: Any, read_at: float | None = None, visible: bool = True) -> World:
        self.values[name] = {"value": plain(value), "read_at": self.time if read_at is None else read_at, "visible": visible}
        return self

    def hide(self, *names: str) -> World:
        for name in names:
            if name in self.values:
                self.values[name] = self.values[name] | {"visible": False}
        return self

    def area(self, name: str, x: float, y: float, width: float, height: float, reason: str = "", scale: int | None = None) -> World:
        self.areas[name] = {"x": x, "y": y, "width": width, "height": height, "reason": reason, "scale": self.scale if scale is None else scale}
        return self

    def later(self, seconds: float = 0.5, picture: bool = True, new: bool = True) -> World:
        self.time = round(self.time + seconds, 3)
        if picture:
            self.picture = self.time
            self.new = self.time if new else self.new
        return self

    def state(self, after: float = 0.05) -> World:
        return self.message({"type": "state", "time": round(self.time + after, 3), "scale": self.scale, "text_size": self.text_size, "picture_time": self.picture,
                             "new_picture_time": self.new, "values": self.values, "areas": self.areas, "unread": self.unread})

    def event(self, kind: str, **data: Any) -> World:
        return self.message({"type": "event", "event": {"kind": kind, "stint": 1, "time": self.time, "sequence": len(self.sent), "data": data}})

    def message(self, message: Message) -> World:
        self.sent.append(copy.deepcopy(message))
        return self


# --- Party Quester -----------------------------------------------------------------------------------------------------------------


def empty() -> Slot:
    return Slot(empty=True)


def quester_world(where: int | None = DIMLIT, character: str | None = "Ann") -> World:
    world = World()
    if where is not None:
        world.give("map", maps.by_id(where))
    if character is not None:
        world.give("character_name_folded", character)
    return world


def tab(world: World, lies: dict[int, Slot], part: Any = "whole", which: str | None = "etc", size: int = 30) -> World:
    world.give("inventory", {"tab": which, "slots": [plain(lies.get(n, empty())) for n in range(size)], "mesos": 1000})
    return world if part is None else world.give("inventory_part", part)


def named(name: str, count: int | None) -> Slot:
    its = items.named(name)
    return Slot(name, count, None if its is None else its.id)  # None where several items have the name


def looks(name: str, count: int | None) -> Slot:
    return called(Slot(), name, "etc", count)


def dust_known(world: World, count: int = 12) -> World:
    for slot in (looks("Glowing Dust", count), named("Glowing Dust", count), looks("Glowing Dust", count)):
        tab(world.later(), {4: slot}).state()
    return world


def member(name: Any, counts: Any = (), you: Any = False) -> Message:
    return {"name": name, "you": you, "counts": counts}


def count(item: Any, number: Any, age: Any = 0, how: Any = "read", at_least: Any = False) -> Message:
    return {"item": item, "count": number, "age": age, "how": how, "at_least": at_least}


def handed(*members: Any, ends_in: Any = 5000, note: Any = None) -> Message:
    return {"type": "handed", "data": {"party": {"members": list(members), "ends_in": ends_in}, "note": note}}


def ages() -> Iterator[Run]:
    """Just below, at and just above each age at which the card says something else."""
    after = (0.9, 0.999, 1.0, 1.001, 2.999, 3.0, 3.001, 59.999, 60.0, 60.001, 61.0, 119.9, 120.0, 3600.0)
    for how in ("reads", "gone", "typed"):
        world = dust_known(quester_world())
        if how == "typed":
            world.message({"type": "input", "id": f"typed {DUST}", "text": "7"})
        if how == "gone":
            world.later(0.25).hide("inventory", "inventory_part")
        for seconds in after:
            world.state(seconds)
        world.message(handed(member("Ann", you=True), member("Ben", [count(DUST, 9)])))
        for seconds in after:
            world.state(4000 + seconds)
        yield f"made: the age of a number, {how}", False, world.sent
    world = dust_known(quester_world())
    for age in (0, 1, 59, 60, 61, 119, 120, 86400, 86401, -1, 0.5, 60.0, True, None, "5"):
        world.message(handed(member("Ann", you=True), member("Ben", [count(DUST, 9, age)]), member("Cem", [count(DUST, 9, age, "typed")])))
    for ends_in in (0, 1, 86400, 86401, -1, 2.0, "5", True, None):
        world.message(handed(member("Ben", [count(DUST, 1)]), ends_in=ends_in))
    world.message(handed(member("Ben", [count(DUST, 1)]), ends_in=30))
    for seconds in (29.0, 30.0, 30.05, 30.1, 31.0):
        world.state(seconds)
    world.state(-5.0)  # the clock seems to go back
    yield "made: the ages and the end that a page hands over", False, world.sent


def typing() -> Iterator[Run]:
    texts = ("0", "1", "999", "1000", "1,000", "9999", "9,999", "10000", "10,000", "0012", "000012", "0000012", "1,00", "1,0000", ",100", "12,345", "123,456", "\t5\n", "\x0b6\x0c", "\u00a07",
             "\u0663", "+5", "5 ", " 5 5", "", " ", "5\n\n", "\x1c5", "1e3")
    for name, where in (("a stage", DIMLIT), ("the first stage", FIRST), ("no map", None), ("elsewhere", TOWN)):
        for web in (False, True):
            world = quester_world(where).state()
            for n, text in enumerate(texts):
                world.message({"type": "input", "id": f"typed {(DUST, COUPON, PASS)[n % 3] if where is None else DUST if where == DIMLIT else COUPON}", "text": text})
                if n % 5 == 4:
                    world.later().state()
            for item in (DUST, COUPON, PASS):
                world.message({"type": "click", "id": f"no {item}"}).message({"type": "click", "id": f"none {item}"})
            world.message({"type": "click", "id": "none"}).message({"type": "input", "id": "typed 5", "text": "5"}).message({"type": "page", "id": "x", "offset": 5})
            world.message({"type": "settings", "settings": {}}).message({"type": "something new"}).later().state()
            yield f"made: what a player types, {name}{', in a web page' if web else ''}", web, world.sent


def parties() -> Iterator[Run]:
    names = ["Ann", "Twelve ltrs.", "Thirteen ltrs", "Fourteen ltrs.", "Twenty letters in it", "Twenty-one letters it", "  spaces  ", "a\u00a0b", "a\u200bb\u202ec\u2028d\u3000e", "\u00e9\u00df\u4e2d\U0001f341", "\U0001f468\u200d\U0001f469\u200d\U0001f467",
             "\u0301x", "\"quotes\" and \\", "'", "\x00\x1f\x7f\x85", "\ue000\ufffd\u0378", " " * 90, " " * 70 + "late", " " * 85 + "too late", 5, None, ["x"], True, ""]
    world = dust_known(quester_world())
    for n in range(0, len(names), 3):
        world.message(handed(member("Ann", you=True), *(member(name, [count(DUST, 1)]) for name in names[n:n + 3])))
    for note in ("", "A note", " " * 3 + "x" * 300, "y" * 200, "z" * 201, "line\nbreak", 5, None, True, ["x"]):
        world.message(handed(member("Ann", you=True), note=note)).message({"type": "handed", "data": {"party": None, "note": note}})
    yield "made: names and notes that a page hands over", False, world.sent
    # Letters of two, three and four bytes, at the length where a name is cut on the card (12 and "…", from 14 on) and everywhere (20)
    world = dust_known(quester_world())
    for letter in ("\u00e9", "\u4e2d", "\U0001f341"):
        for few, more in ((12, 13), (14, 19), (20, 21)):
            world.message(handed(member(letter * few, [count(DUST, 1)]), member(letter * more), member("x" + letter * (more - 1))))
    yield "made: names of letters with several bytes", False, world.sent

    good = count(DUST, 9)
    world = dust_known(quester_world())
    for data in (None, True, 5, 1.5, "x", [], {}, {"party": []}, {"party": {"members": {}, "ends_in": 5}}, {"party": {"members": [[], member("Ben", {}), member("Ben", None), member("Cem", [good])], "ends_in": 5}},
                 {"party": {"members": [None, None, None, None, member("Fifth", [good])], "ends_in": 5}}, {"party": {"members": [{"counts": []}], "ends_in": 5}}, {"party": {"members": [{"name": "Ben", "counts": [{}]}], "ends_in": 5}}):
        world.message({"type": "handed", "data": data})
    for number in (0, 1, 9999, 10000, -1, 1.0, None, "1", True, 10 ** 12):
        world.message(handed(member("Ann", you=True), member("Ben", [count(DUST, number)])))
    for item in (0, -1, DUST, 2 ** 31, 2 ** 31 + 1, 1.0, "4001024", True, None):
        world.message(handed(member("Ben", [count(item, 5), good])))
    for how in ("typed", "read", None, 5, "Typed"):
        for at_least in (True, False, None, 0, 1, "no"):
            world.message(handed(member("Ben", [count(DUST, 5, 3, how, at_least)])))
    for you in (True, False, None, 1, "yes"):
        world.message(handed(member("Ben", [good], you)))
    world.message(handed(member("Ben", [count(DUST, 1), count(DUST, 2, 70)])))  # the later one counts
    world.message(handed(member("Ben", [*(count(n, 1) for n in range(9)), count(DUST, 10)]))).message(handed(member("Ben", [*(count(n, 1) for n in range(10)), count(DUST, 11)])))
    world.message(handed(member("Ben", [{"item": DUST, "count": 4, "age": 1}]))).message(handed(member("Ann", [good], True), member("Ann", [good], True)))
    world.message(handed(*(member(name, []) for name in ("Ben", "Cem", "Dan", "Eve")))).message(handed(*(member(name, [count(DUST, 3000, 5)]) for name in ("Ben", "Cem", "Dan", "Eve", "Fay"))))
    yield "made: what a page hands over that is as it should not be", False, world.sent


ODD = ("Iron Ore", "Gold Ore", "Opal Ore", "Leaf", "Topaz Ore")


def quest_evening(seed: int, steps: int) -> Run:
    """A player who sorts, drags, scrolls, points, covers, closes and types."""
    dice = Dice(seed)
    wanted = [("Glowing Dust", "Glowing Pollen", "Fairy Dust"), ("Coupon", "Pass", "Glowing Dust")][seed % 2]
    where = DIMLIT if seed % 2 == 0 else dice.of((FIRST, LAST_STAGE))
    world = quester_world(where, None if seed % 7 == 0 else "Ann")
    size = 30 if seed % 5 else 60
    bag: list[tuple[str, int] | None] = [None] * size
    for name in wanted[:2 + dice.below(2)] + ODD[:2 + dice.below(3)]:
        bag[dice.below(12)] = (name, 1 + dice.below(40))
    top, is_open = 0, True
    for _ in range(steps):
        does = dice.below(24)
        filled = [n for n, one in enumerate(bag) if one]
        world.later(0.5 if dice.below(6) else dice.of((0.25, 1.0, 1.7, 4.0, 61.0)), new=not dice.one_in(8))
        if does < 3 and filled:  # more or fewer of it
            n = dice.of(filled)
            name, number = bag[n]  # type: ignore[misc]
            bag[n] = (name, max(1, number + dice.of((-5, -1, 1, 2, 1000))))
        elif does == 3:  # two change places
            a, b = dice.below(12), dice.below(12)
            bag[a], bag[b] = bag[b], bag[a]
        elif does == 4:  # sorted
            bag = sorted([one for one in bag if one], key=lambda one: one[0]) + [None] * bag.count(None)
        elif does == 5:
            bag[dice.below(12)] = dice.of((None, (dice.of(wanted), 1 + dice.below(9)), (dice.of(ODD), 3)))
        elif does == 6:
            is_open = not is_open
        elif does == 7 and size > 30:
            top = dice.of((0, 5, 10, 30))
        elif does == 8:
            world.give("map", maps.by_id(dice.of((where, where, where, OTHER_MAP, TOWN, FIRST, DIMLIT))))
        elif does == 9 and dice.one_in(3):
            world.give("character_name_folded", dice.of(("Ann", "Ben")))
        elif does == 10:
            world.event("stint_ended", reason=dice.of(("window_gone", "character_unknown", "character_changed", "")))
        elif does == 11:
            world.message({"type": "input", "id": f"typed {dice.of((DUST, COUPON, PASS))}", "text": dice.of(("7", "1,200", "x", "0", "10000"))})
        elif does == 12:
            world.message({"type": "click", "id": f"{dice.of(('no', 'none'))} {dice.of((DUST, COUPON, PASS))}"})
        elif does in (13, 14):
            others = [member(dice.of(("Ben", "Cem", "A name that is long")), [count(item, dice.below(30), dice.below(90), dice.of(("read", "typed")), dice.one_in(4)) for item in (DUST, COUPON, PASS) if dice.below(4)])
                      for _ in range(dice.below(4))]
            world.message(handed(member("Ann", you=True), *others, ends_in=dice.of((20, 300)), note=dice.of((None, None, "Ben left"))))
        filled = [n for n, one in enumerate(bag) if one]
        mouse = dice.of(filled) if filled and dice.below(5) < 2 else None
        slots = {}
        for n in range(top, min(top + 30, size)):
            one = bag[n]
            slots[n - top] = empty() if one is None else (looks(*one) if seed % 3 or one[0] in wanted[:2] else Slot(covered=False))
            if dice.one_in(40):
                slots[n - top] = dice.of((Slot(covered=True), Slot(), Slot(covered=False), looks("Glowing Dust", None)))
        at = None if mouse is None or not top <= mouse < top + 30 else mouse - top
        world.hide("descriptions")
        if at is not None and is_open:
            slots[at] = named(*bag[mouse]) if dice.below(3) else Slot(covered=True)  # type: ignore[index, misc]
            if at + 1 < 30 and dice.one_in(3):
                slots[at + 1] = Slot(covered=True)
            if dice.below(4):
                world.give("descriptions", [{"name": bag[mouse][0], "at_edge": dice.one_in(4), "place": [0, 0, 90, 14]}] if dice.below(8) else [])  # type: ignore[index]
        if not is_open:
            world.hide("inventory", "inventory_part")
        else:
            tab(world, slots, None, "etc" if dice.below(12) else dice.of(("use", None)))
            part = "whole" if size == 30 else top
            if (at is None or dice.below(3)) and dice.below(15):
                world.give("inventory_part", part)
            elif dice.below(2):
                world.hide("inventory_part")
        world.state()
        if dice.one_in(6):
            world.later(dice.of((0.3, 1.2, 3.5)), picture=False).state()
    return f"made: evening {seed}", seed % 11 == 0, world.sent


def edges() -> Iterator[Run]:
    """The first and the last map of each quest, and those beside them: outside, the number is forgotten."""
    for name, inside, outside in (("Kerning City", (80000000, 80000001, 80000400, 80000401, 80000599, 80000600), (79999999, 80000601)),
                                  ("Forgotten Hollow", (80004000, 80004001, 80004400, 80004500, 80004501, 80004899, 80004900), (80003999, 80004901))):
        for end in outside:
            world = dust_known(quester_world())
            for place in (*inside, end, inside[-1]):
                world.later().give("map", {"id": place, "street": "Street", "name": "Map"}).state()
            yield f"made: the edges of a quest, {name}, {end}", False, world.sent
    for size in (0, 24, 29, 30, 31):  # only a whole tab without the dust says that there is none
        world = tab(quester_world(), {0: looks("Leaf", 3)}, size=size).state()
        yield f"made: a tab of {size} slots without the dust", False, tab(world.later(), {0: looks("Leaf", 3)}, size=size).state().sent
    world = dust_known(quester_world())  # a clock that goes back makes no number younger than it was handed over
    for age in (59, 60, 61, 62, 65, 121):
        world.later().state().message(handed(member("Ann", you=True), member("Ben", [count(DUST, 9, age)])))
        for seconds in (0.0, -0.5, -1.5, -4.0, -30.0):
            world.state(seconds)
    yield "made: a clock that goes back", False, world.sent
    world = dust_known(quester_world())
    world.message({"type": "input", "id": f"typed {DUST}", "text": "7"})
    for after in (0.95, 0.99, 1.02, 1.04, 1.06):  # typed at 0.05
        world.state(after)
    world = dust_known(world)
    world.later(0.25).hide("inventory", "inventory_part")
    for after in (0.70, 0.72, 0.74, 0.76):  # last seen 0.25 before
        world.state(after)
    tab(world.later(), {4: looks("Glowing Dust", 40)}).give("inventory_part", "whole", visible=False).state()  # its bar does not read
    world.message(handed(member("\ud800" * 78 + "abcd", [count(DUST, 1)]), member("\ud83c" + "x" * 90)))
    yield "made: just below a second, and half letters", False, world.sent


def quester_runs() -> Iterator[Run]:
    yield from ages()
    yield from edges()
    yield from typing()
    yield from parties()
    for seed in range(1, 39):
        yield quest_evening(seed, 40)


# --- the Debugger ------------------------------------------------------------------------------------------------------------------

LEFT, RIGHT = (100, 50), (900, 50)
GOODS = (("Leaf", 4000000), ("Red Potion", 270), ("Iron Ore", 4010001), ("Scroll for Cape for DEX 60%", None), ("Topaz", 5), ("Shield", 1092003))
READERS = ("level_badge", "name_text", "job_text", "hp_text", "mp_text", "exp_text", "change_channel", "minimap", "name_folded_text", "inventory_part", "gain_lines", "somebodys_reader")
WHY = ("covered", "unreadable", "not_open", "not_needed", "identity_check")


def status(world: World, dice: Dice) -> None:
    """The areas of the status bar and others, each read, not read, or read and refused."""
    everything = {"level": 41, "character_name": "Ann", "job": "Bandit", "hp": 13, "hp_max": 20, "mp": 5, "mp_max": 1000, "exp": 244913, "exp_percent": dice.of((75.53, 0.0, 100.0, 9.1)),
                  "channel_window": {"channel": 9, "open": True}, "map": {"street": "Victoria Road", "name": "Henesys", "id": dice.of((100000000, None))}, "character_name_folded": dice.of(("Ann", "Lara"))}
    for name, value in everything.items():
        what = dice.below(12)
        if what < 8:
            world.give(name, value)
        elif what == 8:
            world.values.pop(name, None)
        elif what == 9:
            world.hide(name)
    for n, name in enumerate(READERS):
        what = dice.below(16)
        if what == 0:
            world.areas.pop(name, None)
        else:
            world.area(name, 60 + 130 * n, 1300 - 30 * (n % 3), 120 + n, 22, dice.of(WHY) if what < 4 else "")
    if dice.below(3):
        world.give("gain_lines", [dice.of((None, {"kind": "exp", "amount": 120, "item": ""}, {"kind": "item", "amount": 1, "item": "Leaf"}, {"kind": "mesos", "amount": 1000, "item": ""})) for _ in range(dice.below(6))])


def goods(dice: Dice, many: int, extra: Callable[[int], dict[str, Any]]) -> list[dict[str, Any]]:
    found = []
    for _ in range(many):
        name, number = dice.of(GOODS)
        found.append({"name": name, "id": number, "price": 1 + dice.below(5) * 777_777, "count": dice.of((None, 1, 12, 300))} | extra(dice.below(4)))
    return found


def cover(dice: Dice, rows: list[Any], usual: int = 4) -> tuple[list[Any], list[bool | None]]:
    """Some of them not read, and what is said of each."""
    hidden = [dice.one_in(usual) for _ in rows]
    return [None if gone else copy.deepcopy(row) for row, gone in zip(rows, hidden)], [dice.of((True, True, None, False)) if gone else None for gone in hidden]


def windows_evening(seed: int, steps: int) -> Run:
    """An inventory, an NPC shop and a player's shop that scroll, change and are covered."""
    dice = Dice(1000 + seed)
    world = World(scale=1 + seed % 2, text_size=dice.of((1.0, 1.0, 0.6, 1.4)))
    bag = goods(dice, 45, lambda _: {})
    for n in (3, 4, 17, 30):
        bag[n] = {"name": None}
    stock, own = goods(dice, 12, lambda _: {}), goods(dice, 9, lambda _: {})
    # A player's shop always says how many bundles there are: 0 of what is sold
    wares = goods(dice, dice.of((4, 6, 9, 14, 20)), lambda n: {"category": "Etc", "per_bundle": 1 + n, "sold": n == 3, "count": 0 if n == 3 else 1 + n * n * 7})
    title, seller, page, first, bag_top, stock_top = "Made-up wares", dice.of(("Seller", "SeIIer", "Ann")), 0, 0, 0, 0
    is_open = {"inventory": dice.below(2) == 0, "shop": seed % 3 == 0, "player_shop": seed % 3 != 0}
    use = "use"
    world.give("character_name_folded", dice.of(("Seller", "Ann")))
    for _ in range(steps):
        world.later(dice.of((0.5, 0.5, 0.5, 1.0, 2.0, 31.0)), new=not dice.one_in(8))
        does = dice.below(22)
        if does < 3:
            name = dice.of(tuple(is_open))
            is_open[name] = not is_open[name]
        elif does in (3, 4):
            page = dice.below((len(wares) + 5) // 6)
        elif does == 5:
            bag_top = 5 * dice.below(4)
        elif does == 6:
            stock_top = dice.below(6)
        elif does == 7 and len(wares) > 3:
            wares.pop(dice.below(len(wares)))
            page = min(page, (len(wares) + 5) // 6 - 1)
        elif does == 8:
            one = dice.of(wares)
            one["sold"], one["count"] = True, 0
        elif does == 9:
            seller, title = dice.of((("Seller", "Made-up wares"), ("Other", "Made-up wares"), ("Seller", "New wares")))
        elif does == 10:
            own.pop(dice.below(len(own))) if len(own) > 4 else own.append(copy.deepcopy(own[0]))
        elif does == 11:
            bag[dice.below(45)] = goods(dice, 1, lambda _: {})[0]
        elif does == 12:
            use = dice.of(("use", "etc"))
        elif does == 13:
            world.hide("inventory", "shop", "player_shop", "inventory_part")  # nothing reads in this picture, as during an identity check
            world.state()
            continue
        x, y = LEFT
        if is_open["inventory"]:
            slots = []
            for n in range(20):
                one, place = bag[bag_top + n], [36 * (n % 5), 44 + 34 * (n // 5), 32, 32]
                blank = {"name": None, "count": None, "id": None, "empty": False, "place": place, "covered": None, "could_be": []}
                if one["name"] is None:
                    slots.append(blank | {"empty": True})
                elif dice.one_in(5):
                    slots.append(blank | {"covered": dice.of((True, False, None))})
                else:
                    slots.append(blank | {"name": one["name"], "count": one["count"] if dice.below(6) else None, "id": one["id"]})
            world.give("inventory", {"tab": use if dice.below(9) else None, "slots": slots, "mesos": 1234 if dice.below(5) else None}).area("inventory", x, y, 348, 552)
            if dice.below(4):
                world.give("inventory_part", bag_top)
            else:
                world.hide("inventory_part")
        else:
            world.hide("inventory", "inventory_part").area("inventory", x, y, 348, 552, "not_open")
        if is_open["shop"]:
            left, over_left = cover(dice, [one | {"place": [4, 126 + 40 * n, 199, 36]} for n, one in enumerate(stock[stock_top:stock_top + 6])])
            right, over_right = cover(dice, [one | {"place": [245, 126 + 40 * n, 199, 36]} for n, one in enumerate(own[:6])])
            covered = [*over_left, *over_right]
            world.give("shop", {"stock": left, "own": right, "own_tab": dice.of(("etc", "etc", "etc", None)), "buy_back": dice.of((False, False, False, None, True)), "mesos": dice.of((1000, 1000, 1000, None, 990)),
                                "covered": covered if dice.below(7) else covered[1:]}).area("shop", 500, 50, 922, 752)
        else:
            world.hide("shop").area("shop", 500, 50, 922, 752, "not_open")
        world.unread = []
        if is_open["player_shop"]:
            pages = (len(wares) + 5) // 6
            its, over = cover(dice, [one | {"place": [5, 156 + 40 * n, 199, 36]} for n, one in enumerate(wares[6 * page:6 * page + 6])])
            if len(its) < 6 and dice.one_in(3):  # a description lies over the empty places
                over += [dice.of((True, None)) for _ in range(6 - len(its))]
                its += [None] * (6 - len(its))
            bar = dice.below(5) > 0
            shop = {"title": title if dice.below(8) else None, "seller": seller if dice.below(8) else None, "rows": its, "first_row_visible": page == 0 if bar else None,
                    "last_row_visible": page == pages - 1 if bar else None, "scroll_position": None if not bar or pages == 1 else round(186 * page / (pages - 1)), "covered": over}
            if dice.below(5):
                shop["text_in_view"] = [row is not None or dice.one_in(6) for row in its]
            x, y = RIGHT
            world.give("player_shop", shop).area("player_shop", x, y, 1024, 800)
            for n, (row, why) in enumerate(zip(its, over), 1):
                if row is None and dice.below(6):
                    facts: dict[str, Any] = {"row": n}
                    if dice.below(5):
                        facts |= {"name": dice.of(("read", "not_read", "not_known")), "price": dice.of(("read", "not_read"))} | ({"count": "not_read"} if dice.one_in(3) else {})
                    world.unread.append({"reader": "player_shop", "part": "row", "code": {True: "covered", False: "in_view", None: "perhaps_covered"}[why], "facts": facts,
                                         "place": [x + 5 * world.scale, y + (116 + 40 * n) * world.scale, 199 * world.scale, 36 * world.scale]})
        else:
            world.hide("player_shop").area("player_shop", *RIGHT, 1024, 800, "not_open")
        world.area("exp_text", 900, 1380, 300, 24)
        world.state()
        if dice.one_in(9):
            world.later(dice.of((1.0, 1.9, 2.1)), picture=False).state()
    return f"made: windows {seed}", False, world.sent


STATS = tuple(sorted(LABELS))


def details(world: World, dice: Dice) -> None:
    """The item under the mouse and perhaps the worn one, read in part."""
    left, top, scale = 100 + dice.below(12) * 80, 20 + dice.below(5) * 90, world.scale
    many = 1 + dice.below(2)
    told, numbers, world.unread = [], [], []
    for n in range(many):
        place = [238 * n, 0, 224 if dice.below(2) else 60, 200 if dice.below(2) else 14]
        stats = [{"name": dice.of(STATS), "total": dice.below(90), "added": dice.of((0, 0, 7, -3))} for _ in range(dice.below(4))]
        equipment = {"type": "Claw", "attack_speed": dice.of(("Fast", None)), "requirements": [["level", dice.of((0, 40))], ["str", 0], ["luk", dice.of((0, 90))]], "jobs": ["thief", "beginner"][:1 + dice.below(2)],
                     "stats": stats, "enhancements": dice.below(8)}
        read = dice.below(3)
        told.append({"name": dice.of(("Blood Avarice", "Meba")), "improved": dice.of((0, 6)), "gender": dice.of((None, "F")), "id": dice.of((None, 1472000)), "equipment": equipment if read == 0 else None, "place": place,
                     "at_edge": False})
        numbers.append({"stats": stats if read < 2 else None, "enhancements": 7 if read < 2 else None, "type": dice.of(("Claw", None)) if read < 2 else None, "name": dice.of((None, "Meba")), "improved": 0, "gender": None,
                        "place": place, "at_edge": False, "mouse": None})
        if read:
            lines = 3 + dice.below(5)
            for part, codes in REASONS.parts.items():
                for _ in range(dice.below(3) if part in ("stat", "requirement") else dice.one_in(4)):
                    line = 1 + dice.below(lines)
                    facts = {"box": n + 1} | ({"line": line, "lines": lines, "read": lines - 1} if part == "stat" else {"lines": lines} if part == "stats" else {"need": dice.of(("level", "str", "fame"))} if part == "requirement" else {})
                    if part == "stat" and dice.below(2):
                        facts["stat"] = dice.of(STATS)
                    down = {"box": 0, "name": 0, "requirement": 30, "jobs": 90, "stats": 110}.get(part, 110 + 16 * line)
                    world.unread.append({"reader": "descriptions", "part": part, "code": dice.of(tuple(codes)), "facts": facts,
                                         "place": None if dice.one_in(9) else [left + (238 * n + 8) * scale, top + down * scale, 216 * scale, 11 * scale]})
    world.area("descriptions", left, top, 480 * scale, 380 * scale, "" if dice.below(3) else "unreadable")
    if dice.below(4):
        world.give("equipment_numbers", numbers)
    else:
        world.hide("equipment_numbers")
    if dice.below(3):
        world.give("descriptions", told)
    else:
        world.hide("descriptions")


def details_evening(seed: int, steps: int) -> Run:
    dice = Dice(2000 + seed)
    world = World(scale=1 + seed % 2, text_size=dice.of((1.0, 0.6, 1.4)))
    for _ in range(steps):
        world.later(dice.of((0.5, 1.0, 2.5)))
        status(world, dice)
        details(world, dice)
        if dice.one_in(4):
            for _ in range(1 + dice.below(4)):
                facts = {dice.of(("page", "step_no", "word")): dice.of((3, "torn", 1000)) for _ in range(dice.below(4))}
                world.unread.append({"reader": dice.of(("somebodys_reader", "shop", "hp_text")), "part": dice.of(("whole_page", "step")), "code": dice.of(("torn", "wet")), "facts": facts,
                                     "place": dice.of((None, [500, 600, 40, 10], [-30, 5, 10, 10], [30000, 0, 5, 5], [700, 40, 0, 0]))})
        if dice.one_in(6):
            world.picture = None
            world.state()
            world.picture = world.time
        world.state()
    return f"made: item details {seed}", False, world.sent


def events() -> Iterator[Run]:
    world = World().state()
    everything = (("level_up", {"old": 41, "new": 42, "across_gap": False}), ("died", {"exp_lost": 1234, "percent": 9.96, "sure": True}), ("death_updated", {"exp_lost": None, "text": "", "half": 0.25, "tenth": 0.05, "zero": 0, "nought": 0.0}),
                  ("revived", {}), ("stint_started", {"character": "Ann", "level": 41}), ("stint_ended", {"reason": "character_changed"}), ("identity_check_started", {"list": [1, "a", None, True, 1.5], "of": {"a": 1}}),
                  ("identity_check_ended", {"same": True}), ("game_window_found", {"size": [1280, 720]}), ("game_window_lost", {}), ("capture_paused", {"why": "it's \"paused\""}), ("capture_resumed", {"seconds": 1234567.0}),
                  ("problem", {"text": "x" * 80}), ("new_item", {"name": "Leaf", "id": 4000000, "tab": "etc", "again": -0.04}), ("exp_received", {"amount": 5}))
    for n, (kind, data) in enumerate(everything):
        world.later((0.5, 1.0, 10.0, 100.0, 0.05)[n % 5]).event(kind, **data).state((0.0, 0.5, 1.5, 2.5, 12345.0)[n % 5])
    world.state(-3.0)
    for server, channel in (("Windia", 27), ("Windia", None), ("Windia", 18), (None, None), ("Zenith", None), ("Zenith", 9), (None, 5), (None, None), ("Zenith", 9), ("Windia", 9)):
        world.later().event("whereabouts_changed", server=server, channel=channel, since=None).state(0.45)
    yield "made: the last events", False, world.sent


def odd_parts() -> Iterator[Run]:
    """Parts that do not read, each odd in one way, one state each."""
    def part(reader: str = "somebodys_reader", what: str = "step", code: str = "torn", place: Any = (500, 300, 40, 10), **facts: Any) -> Message:
        return {"reader": reader, "part": what, "code": code, "facts": facts, "place": None if place is None else list(place)}

    def row(n: Any, code: str = "covered", place: Any = None, **facts: Any) -> Message:
        return part("player_shop", "row", code, place or (900, 200 + 40 * (n if type(n) is int else 1), 199, 36), row=n, **facts)

    def stat(n: Any, code: str = "value_unread", **facts: Any) -> Message:
        return part("descriptions", "stat", code, (408, 300 + 16 * (n if type(n) is int else 1), 216, 11), **{"box": 1, "line": n, **facts})

    states = {
        "facts": [part(a=1), part(a=2), part(a="x" * 39), part(a="x" * 40), part(a="x" * 41), part(some_fact=10 ** 15), part(b=-5), part(a=1)],
        "seven values of one fact": [part(a=n, box=1) for n in range(7)], "six values of one fact": [part(a=n) for n in range(6)], "a box of others": [part(box=n) for n in (1, 2, 3)],
        "places at the limit": [part(place=place) for place in ((20000, 20000, 20000, 20000), (20001, 0, 5, 5), (-20000, 0, 5, 5), (-20001, 0, 5, 5), (0, 0, -1, 5), (0, 0, 5, 20001), (0, 0, 0, 0), (1240, 5, 5, 5), (-5, 5, 5, 5), (5, 700, 0, 0))],
        "61 outlines of one line": [part(place=(10 * n, 300, 5, 5)) for n in range(61)], "more than 400 outlines": [part(what=f"step_{k}", place=(10 * n, 20 * k, 5, 5)) for k in range(8) for n in range(60)],
        "more letters than there are": [part(what=f"step_{n}", place=None, **{f"fact_{k}": k for k in range(20)}) for n in range(30)], "a long line": [part(place=(5, 5, 5, 5), **{f"fact_{k}": "word " * 7 for k in range(20)})],
        "28 lines": [part(what=f"step_{n}", place=(300, 10 * n, 5, 5)) for n in range(28)], "7 lines": [part(what=f"step_{n}", place=(300, 60 * n, 5, 5)) for n in range(7)], "6 lines": [part(what=f"step_{n}", place=(300, 60 * n, 5, 5)) for n in range(6)],
        "line numbers": [stat(1, lines=6, read=5), stat(0, "no_value", lines=0, read=0), stat(999, "sum_differs", lines=999, read=1), stat(1000, "word_unread"), stat("x", "label_unread"), stat(-1, "change_unread")],
        "a line without a number among others": [stat(1), stat(2, stat="STR"), part("descriptions", "stat", "value_unread", box=1)], "boxes of all kinds": [stat(1, box=box, code=code) for box, code in ((1, "value_unread"), (2, "no_value"), (3, "sum_differs"), (0, "word_unread"), (100000, "label_unread"))],
        "needs": [part("descriptions", "requirement", "unread", (400, 300, 20, 8), box=1, need=need) for need in ("level", "str", "dex", "int", "luk", "fame")], "an unknown need": [part("descriptions", "requirement", "unread", box=1, need="charm")],
        "unknown codes": [part("descriptions", what, "newer", box=1) for what in ("box", "name", "stat", "stats", "requirement", "jobs", "colour")], "stats without a count": [part("descriptions", "stats", "no_type", box=1), part("descriptions", "stats", "no_last_line", box=1, lines=4)],
        "rows": [row(n, code, name=name, price=price) for n, code, name, price in ((1, "covered", "read", "read"), (2, "in_view", "not_known", "read"), (3, "perhaps_covered", "not_read", "not_read"), (4, "covered", "not_read", "not_read"), (5, "covered", "read", "not_read"), (6, "newer", "read", "read"))],
        "rows with one reason": [row(n) for n in (1, 2, 3, 5)], "rows that are none": [row(0), row(7), row("x"), part("player_shop", "row", "covered"), part("player_shop", "seller", "unread"), row(3, place=(30000, 0, 5, 5))],
        "a row in a corner": [row(1, place=(0, 0, 100, 36), name="read"), row(2, place=(1180, 690, 100, 30), name="read")], "rows as wide as the picture": [row(n, place=(0, 40 * n, 1280, 36), name="read", price="read", count="not_read") for n in range(1, 7)],
        "strange facts of a row": [row(1, name="torn", price=5), row(2, "newer", colour="red"), row(3, "in_view", count="not_read")],
        "other readers side by side": [part("hp_text", place=(100, 700, 50, 10)), part("shop", place=(500, 200, 50, 10)), part("inventory", place=(120, 200, 50, 10)), stat(3), part("gain_lines", place=(1200, 600, 50, 10)), part("exp_text", place=(105, 702, 50, 10))],
    }
    world = World(scale=1).area("exp_text", 0, 0, 1280, 720).area("descriptions", 400, 200, 480, 380, "unreadable")
    world.give("equipment_numbers", [{"place": [0, 0, 60, 14], "stats": None}])
    for unread in states.values():
        world.unread = unread
        world.later()
        for world.scale, world.text_size in ((1, 1.0), (2, 1.0), (1, 2.0), (1, 0.6)):
            world.state()
    long = "a_reader_with_a_very_long_name_" * 5
    more = {
        "a row of another reader": [part("somebodys_shop", "row", "covered", (900, 200, 199, 36), row=1), row(2)],
        "one text and two codes": [row(1, "newer"), row(2, "newest"), row(3, "newer")],
        "a long row": [row(1, "newer", **{f"fact_{k}": "word " * 7 for k in range(12)})], "a long name": [part(long, "step", "torn", None, **{f"fact_{k}": "word " * 7 for k in range(12)})],
        "at the edges": [part(place=place) for place in ((5, -5, 5, 5), (5, -5.02, 5, 5), (5, -4.98, 5, 5), (-5.02, 5, 5, 5), (-4.98, 5, 5, 5), (1280, 5, 5, 5), (1279.98, 5, 5, 5), (5, 720, 5, 5), (5, 719.98, 5, 5))],
        "equipment in the other box": [part("descriptions", "name", "covered", (408, 200, 60, 14), box=1), stat(3, box=2)],
        "a row at the very bottom": [row(1, place=(0, 714, 1280, 6), name="read"), row(2, place=(0, 0, 1280, 3), name="read")],
    }
    for world.unread in more.values():
        world.later()
        for world.scale, world.text_size in ((1, 1.0), (2, 1.0)):
            world.state()
    world.areas = {}
    world.unread = [part(place=place) for place in ((19500, 5, 5, 5), (19999, 19500, 0.5, 5), (5, 19999, 5, 0.5), (19990, 300, 5, 5))]
    world.later().state()
    for name in ("rows", "needs", "7 lines"):
        world.unread = states[name]
        world.later().state()
    yield "made: odd parts", False, world.sent


def limits() -> Iterator[Run]:
    world = World(scale=1)
    row = {"name": "Leaf", "id": 4000000, "category": "Etc", "count": 3, "per_bundle": 1, "price": 1_234_567, "sold": False, "place": [5, 156, 199, 36]}
    shop = {"title": "Made-up wares", "seller": "Seller", "rows": [row, row | {"place": [5, 196, 199, 36], "name": "Topaz", "id": None}], "first_row_visible": True, "last_row_visible": True, "scroll_position": None, "covered": [None, None]}
    slots = [{"name": "Leaf", "count": 5, "id": 4000000, "empty": False, "place": [0, 44, 32, 32], "covered": None}, {"name": None, "count": None, "id": None, "empty": True, "place": [36, 44, 32, 32]}]
    world.give("player_shop", shop).area("player_shop", 0, 0, 512, 400).give("inventory", {"tab": "etc", "slots": slots, "mesos": 0}).area("inventory", 600, 0, 174, 276).give("inventory_part", "whole")
    for after in (0.0, 0.049, 0.05, 0.5, 1.5, 1.999, 2.0, 2.001):
        world.state(after)
    world.hide("player_shop", "inventory")
    for after in (0.0, 1.5, 1.999, 2.0):
        world.state(after)
    world.later().give("player_shop", shop | {"title": None, "seller": None, "rows": [None, None], "covered": [True, None]}).give("inventory", {"tab": "etc", "slots": [slots[0] | {"name": None, "count": None}, slots[1]], "mesos": None}).state()
    world.later().give("player_shop", {"title": "", "seller": "", "rows": []}).give("inventory", {"tab": None, "slots": [], "mesos": None}).state()
    world.later().give("player_shop", shop | {"rows": [row] * 6, "covered": []}).give("inventory_part", 5, read_at=world.time - 1).state()
    yield "made: how long items are shown", False, world.sent


def debugger_runs() -> Iterator[Run]:
    yield from events()
    yield from odd_parts()
    yield from limits()
    for period in (5, 10, 15, 20):  # rows that repeat: the picture agrees in place, and as well some rows further, so nobody knows whether it scrolled
        world, names = World(scale=1).area("inventory", 600, 0, 174, 276), [name for name, _ in GOODS] + [f"Item {n}" for n in range(20)]
        bag = [plain(Slot(names[n % period], 1, None)) | {"place": [10 + 36 * (n % 5), 50 + 34 * (n // 5), 32, 32]} for n in range(30)]
        for gone in (None, 7):
            world.later().give("inventory", {"tab": "etc", "mesos": 5, "slots": [one | {"name": None, "count": None, "covered": True} if n == gone else one for n, one in enumerate(bag)]}).give("inventory_part", "whole").state()
        yield f"made: an inventory that repeats after {period}", False, world.sent
    for seed in range(1, 21):
        yield windows_evening(seed, 24)
    for seed in range(1, 13):
        yield details_evening(seed, 16)


def runs(which: str) -> list[Run]:
    """In the form in which they are sent: tuples become lists."""
    return [(name, web, json.loads(json.dumps(sent))) for name, web, sent in (quester_runs() if which == "quester" else debugger_runs())]
