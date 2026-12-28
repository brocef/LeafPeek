"""The part of `tools/answers_engine.py` with random sequences for what is learned while playing: lists of learned items of every kind, also wrong ones, and small made
windows with items at each place where a rule begins or ends to hold. It imports the tests' helpers for nothing: all that is drawn is drawn here."""

from __future__ import annotations

import json
import random
from itertools import islice
from typing import Any

import numpy as np
from answers_packed import written

from leafpeek.builtin import descriptions, inventory, shop, slots
from leafpeek.engine import learning
from leafpeek.engine.analysis import ReadArea
from leafpeek.extend import Reading
from leafpeek.frames import pictures as picture_files
from leafpeek.tables import icons, items

SINCE = "2026-01-01T00:00:00+00:00"
LONG = "Odd " + "Thing " * 20  # longer than an error says of a name
UNKNOWN = ["Odd Thing", "Odd Thimble", "Odd Th...", "Odd Thi...", "Odd...", "Glowing Dust", "Glowing D...", LONG, "Hat Odd Scroll: Greater"]


def shipped() -> list[tuple[str, str]]:
    """Some pictures that come with LeafPeek, with their names: alone, and two items that are known to have the same one."""
    named = [(key, name) for key, name in sorted(items._pictures().items()) if name is not None]
    same = list(islice(((key, name) for key, name in named if any(icons.same_picture(name, other) for _, other in named if other != name)), 2))
    return [*named[:3], *same, *[(key, "") for key, name in sorted(items._pictures().items()) if name is None][:1]]


def names_of(rng: random.Random, pictures: list[tuple[str, str]]) -> str:
    kinds = rng.randrange(10)
    if kinds < 6:
        return rng.choice(few) if (few := getattr(rng, "few", None)) else rng.choice(UNKNOWN)
    name = rng.choice([name for _, name in pictures if name] + ["Blue Cap", "Iron Ore", "Red Potion"])
    return name if kinds < 9 else name[:-3] + "..."


def darkened(rng: random.Random, colour: tuple[int, int, int]) -> list[int]:
    """The colour in a shadow, or just not: each channel up to 2 off."""
    share, off = rng.uniform(0.3, 0.98), rng.choice([0, 1, 1, 2])
    return [min(255, max(0, round(one * share) + rng.randint(-off, off))) for one in colour]


def art(rng: random.Random) -> np.ndarray:
    """An item's picture, whose own pixels in the part that is compared are about as many as are needed, and some of its slot's colour, darkened."""
    picture = np.full((slots.SIZE, slots.SIZE, 3), slots.EMPTY, np.uint8)
    places = [(row, column) for row in range(2, 18) for column in range(12, 30)]
    chosen = rng.sample(places, rng.choice([learning.SOLID - 1, learning.SOLID, learning.SOLID + 1, 120, 200]))
    for at in chosen:
        picture[at] = [rng.randrange(200) for _ in range(3)]
    for at in rng.sample(places, 5):
        if at not in chosen:
            picture[at] = darkened(rng, slots.EMPTY)
    return picture


def entry_of_a_name(rng: random.Random) -> Any:
    entry = {"category": rng.choice([None, "Etc", "Use", "Equip"]), "seen_in": rng.choice(["shop", "message"]), "first_seen": SINCE}
    return entry


def spoiled(rng: random.Random, entry: Any) -> Any:
    """The same with one thing that is of another kind, or not there."""
    if rng.random() < 0.15:
        return rng.choice([None, [], "text", 3])
    entry = dict(entry)
    name = rng.choice(sorted(entry))
    if rng.random() < 0.4 and name not in ("category", "name"):  # Python lets a list without these pass, and fails later with a KeyError; Rust takes them for null
        del entry[name]
    else:
        entry[name] = rng.choice([None, 1, True, [], {}])
    return entry


def random_folder(rng: random.Random, pictures: list[tuple[str, str]], arts: list[np.ndarray], wrong: float) -> dict[str, Any]:
    """A folder of learned items: its list, the pictures, and perhaps damaged lists that were kept before."""
    files: dict[str, Any] = {}
    names = {names_of(rng, pictures): entry_of_a_name(rng) for _ in range(rng.randrange(5))}
    found: dict[str, Any] = {}
    for one in rng.sample(arts, rng.randrange(1, len(arts))):
        key = slots.fingerprint(one)
        found[key] = {"name": rng.choice([None, names_of(rng, pictures)]), "shared": rng.random() < 0.3, "first_seen": SINCE}
        if rng.random() < 0.3:
            found[key]["spilled"] = rng.choice([True, True, False])
        if rng.random() < 0.85:
            files[f"{key}.png"] = written(np.frombuffer(encoded(one), np.uint8))
    for key, _ in rng.sample(pictures, rng.randrange(3)):
        found[key] = {"name": rng.choice([None, None, "Odd Thing"]), "shared": rng.random() < 0.7, "first_seen": SINCE}
        if rng.random() < 0.8:
            found[key]["other"] = rng.choice([None, "Blue Cap", "Iron Ore", names_of(rng, pictures)])
    if rng.random() < wrong:
        some = rng.choice([one for one in (names, found) if one] or [found])
        if some and rng.random() < 0.8:
            key = rng.choice(sorted(some))
            some[key] = spoiled(rng, some[key])
        else:
            found[rng.choice(["", "../x", "ABC", "12g"])] = {"name": None, "shared": False, "first_seen": SINCE}
        for name in ["seen-damaged.json", "seen-damaged-2.json", "seen-damaged-3.json"][:rng.randrange(4)]:
            files[name] = "an older one"
    files["seen.json"] = json.dumps({"names": names, "pictures": found}, indent=1, ensure_ascii=False)
    return files


def encoded(pixels: np.ndarray) -> bytes:
    import tempfile
    from pathlib import Path

    with tempfile.TemporaryDirectory() as folder:
        picture_files.write(Path(folder) / "one.png", pixels)
        return (Path(folder) / "one.png").read_bytes()


HEIGHT, WIDTH = 240, 420
CLOSED = Reading.none("not_open")
TIER = np.full((slots.SIZE, slots.SIZE, 3), slots.EMPTY, np.uint8)  # a scroll's, set by `arts_of`


def arts_of(rng: random.Random) -> list[np.ndarray]:
    scroll = TIER.copy()
    scroll[4:20, 10:28] = picture_files.read(items.TIER_ICONS / "greater.png")
    return [*(art(rng) for _ in range(4)), scroll]


def framed(rng: random.Random, pixels: np.ndarray, x: int, y: int) -> None:
    """Something over a part of a slot's frame: black, a shadow, another colour, on about half of a side, or one pixel in a corner."""
    colour = rng.choice([(0, 0, 0), darkened(rng, learning.FRAME), (10, 200, 30), (10, 200, 30)])
    many = rng.choice([1, 15, 16, 17, 32])
    side = rng.randrange(4)
    begin = rng.randrange(0, 33 - many)
    part = {0: np.s_[y - 1:y, x + begin:x + begin + many], 1: np.s_[y + 32:y + 33, x + begin:x + begin + many],
            2: np.s_[y + begin:y + begin + many, x - 1:x], 3: np.s_[y + begin:y + begin + many, x + 32:x + 33]}[side]
    if x > 0 and y > 0:
        pixels[part] = colour
        if rng.random() < 0.4:  # the pointer's colours, in just as many pixels as hide an item, one fewer or one more; or in one alone
            around = [(y - 1 + down, x - 1 + right) for down in range(34) for right in range(34)]
            for at in rng.sample(around, rng.choice([1, slots.HIDES - 1, slots.HIDES, slots.HIDES + 1])):
                if at[0] < HEIGHT and at[1] < WIDTH:
                    pixels[at] = slots.HAND_CREAMS[0]


def random_screen(rng: random.Random, arts: list[np.ndarray], pictures: list[tuple[str, str]]) -> tuple[np.ndarray, dict[str, Reading], dict[str, ReadArea]]:
    pixels = np.full((HEIGHT, WIDTH, 3), learning.FRAME, np.uint8)
    corner = rng.choice([(0, 0), (1, 1), (3, 2), (20, 20)])
    tab = rng.choice([None, "use", "etc", "equip"])
    places = rng.sample([(0, 0), (1, 1), (2, 2), (40, 0), (40, 44), (80, 1), (120, HEIGHT - corner[1] - 33), (4, HEIGHT - corner[1] - 32), (60, HEIGHT - corner[1] - 34)], rng.randrange(1, 6))
    found, shown = [], []
    for x, y in places:
        its = rng.choice(arts)
        left, top = corner[0] + x, corner[1] + y
        pixels[top:top + 32, left:left + 32] = its
        if rng.random() < 0.35:
            framed(rng, pixels, left, top)
        kind = rng.randrange(12)
        name = names_of(rng, pictures) if kind < 3 else None
        could_be = tuple(sorted({names_of(rng, pictures) for _ in range(2)})) if kind == 3 else ()
        found.append(inventory.Slot(name=name, count=rng.choice([None, 1, 7]), empty=kind == 4, place=(x, y, 32, 32), covered=rng.choice([None, False, True]) if name is None else None, could_be=could_be))
        shown.append(its)
    readings = {"inventory": Reading.of(inventory.Inventory(tab, tuple(found), None)), "shop": CLOSED, "descriptions": CLOSED}
    if rng.random() < 0.35:
        rows = []
        for number in range(rng.randrange(1, 3)):
            place = (rng.choice([0, 10]), 4 + 44 * number, 100, 36)
            left, top = 200 + place[0], place[1]
            pixels[top:top + 36, left:left + 40] = slots.EMPTY
            pixels[top + 2:top + 34, left + 2:left + 34] = rng.choice(arts)
            if rng.random() < 0.3:
                pixels[top + 1, left + rng.choice([2, 20, 33])] = (10, 200, 30)
            rows.append(shop.ShopItem(names_of(rng, pictures), 5, place=place))
        sides = (tuple(rows), ()) if rng.random() < 0.5 else ((), tuple(rows))
        readings["shop"] = Reading.of(shop.Shop(*sides, rng.choice(["use", "etc"]), False, None))
    if rng.random() < 0.6:
        at = rng.randrange(len(found))
        slot, its = found[at], shown[at] if rng.random() < 0.8 else rng.choice(arts)
        spot = (corner[0] + slot.place[0] + rng.choice([0, 5, 31]), corner[1] + slot.place[1] + rng.choice([0, 5, 31]))
        dot = (descriptions.DOT_AT[0] + descriptions.HOVERED[0], descriptions.DOT_AT[1] + descriptions.HOVERED[1])
        begin = spot[0] - dot[0], spot[1] - dot[1] + rng.choice([0, 0, descriptions.OWNER])
        right, down = rng.choice(learning.LARGE)
        left, top = max(0, begin[0] + right), max(0, begin[1] + down)
        large = its.repeat(2, 0).repeat(2, 1)[:max(0, HEIGHT - top), :max(0, WIDTH - left)]
        pixels[top:top + large.shape[0], left:left + large.shape[1]] = large
        place = (begin[0], begin[1], 90, 14)
        readings["descriptions"] = Reading.of((descriptions.Description(names_of(rng, pictures), place=place, at_edge=rng.random() < 0.05),))
    elif rng.random() < 0.1:
        readings["descriptions"] = Reading.none("covered")
    areas = {"inventory": ReadArea(*corner, 170, HEIGHT - corner[1], ""), "shop": ReadArea(200, 0, 170, 276, ""), "descriptions": ReadArea(0, 0, WIDTH, HEIGHT, "")}
    return pixels, readings, areas


def random_learner(rng: random.Random, length: int) -> dict[str, Any]:
    from answers_engine import reading_of

    rng.few = rng.choice([None, rng.sample(UNKNOWN, 2)])  # type: ignore[attr-defined]  # in some sequences the same names again and again
    pictures, arts = shipped(), arts_of(rng)
    screens = [random_screen(rng, arts, pictures) for _ in range(rng.choice([0, 2, 3, 4]))]
    steps: list[Any] = [["save"]]
    drawn = [written(np.ascontiguousarray(one)) for one in [*arts, *(pixels for pixels, _, _ in screens)]]
    while len(steps) < length:
        kind = rng.randrange(14)
        if kind < 8 and screens:
            number = rng.randrange(len(screens))
            _, readings, areas = screens[number]
            one = ["complete", len(arts) + number, {name: reading_of(reading) for name, reading in readings.items()}, written(areas)]
            steps += [one] * rng.choice([1, 2, 3, 4])
        elif kind < 9:
            steps.append(["add", names_of(rng, pictures), rng.choice([None, "", "Etc", "Use", "Equip"]), "shop"])
        elif kind < 11:
            number = rng.randrange(len(arts))
            steps.append(["picture", slots.fingerprint(arts[number]), rng.choice([None, number, number]), rng.choice([None, names_of(rng, pictures)]), rng.random() < 0.3])
        elif kind == 11:
            steps.append(["picture", rng.choice(pictures)[0], None, names_of(rng, pictures), False])
        else:
            steps.append(rng.choice([["save"], ["save"], ["waiting"], ["unnamed"], ["named", slots.fingerprint(rng.choice(arts))]]))
    return {"files": random_folder(rng, pictures, arts, 0.3), "pictures": drawn, "steps": [*steps, ["save"], ["waiting"], ["unnamed"]]}


def random_learned(rng: random.Random, length: int) -> dict[str, Any]:
    """The folder of another program, which is changed and looked at anew."""
    pictures, arts, steps, held = shipped(), arts_of(rng), [], {}
    for _ in range(length):
        now = random_folder(rng, pictures, arts, 0.25) if rng.random() < 0.7 else dict(held)
        if now.keys() and rng.random() < 0.1:
            del now[rng.choice(sorted(now))]
        steps.append(["refresh", {name: it for name, it in now.items() if held.get(name) != it} | {name: None for name in held.keys() - now.keys()}])
        held = now
    return {"pictures": [], "steps": steps}


def made_samples() -> dict[str, Any]:
    """Two descriptions in letters that cannot be read, each over the row that names it (`story-samples-*` of the runs): seen once, twice, again after a moment without a
    picture, with a Mac's letters, as from a browser, and where nobody needs descriptions."""
    from dataclasses import replace
    from pathlib import Path

    from answers_engine import reading_of
    from leafpeek.engine.analysis import analyse
    from leafpeek.engine.loop import BUILT_IN_EXTENSIONS

    drawn, seen = [], []
    for number in range(2):
        pixels = picture_files.read(Path(__file__).resolve().parents[1] / "rust" / "books" / "pictures" / f"story-samples-{number:03}-own-windows.png")
        areas: dict[str, ReadArea] = {}
        readings = analyse(pixels, BUILT_IN_EXTENSIONS, areas, font_set="windows")
        drawn.append(written(np.ascontiguousarray(pixels)))
        seen.append(({name: reading for name, reading in readings.items() if name in ("inventory", "shop", "descriptions")}, areas))

    def step(number: int, letters: str = "windows", browser: bool = False, reason: str | None = None) -> list[Any]:
        readings, areas = seen[number]
        if reason is not None:
            readings = readings | {"descriptions": Reading.none(reason)}
        areas = {name: replace(area, browser=browser) for name, area in areas.items()}
        return [number, {name: reading_of(reading) for name, reading in readings.items()}, written(areas), letters]

    none = [None, None, None, None]
    steps = [step(0, "crossover"), step(0, "crossover"), step(0, browser=True), step(0, browser=True), step(0, reason="not_needed"), step(0, reason="not_needed"), step(0, reason="covered"),
             step(0), none, step(0), step(1), step(0), step(0), step(0), none, step(1), step(1), step(1), step(0), step(0)]
    return {"pictures": drawn, "steps": steps}
