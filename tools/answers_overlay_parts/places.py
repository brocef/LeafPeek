"""Where everything stands through many pictures (`Layout` and what it is given, in leafpeek/host/overlay_layout.py), and where a shared picture lies (leafpeek/host/placing.py)."""

from __future__ import annotations

import random
from collections.abc import Iterator
from typing import Any
from unittest import mock

from leafpeek.host import overlay_layout as layout
from leafpeek.host import placing
from leafpeek.platform.base import GameWindow, Rect, Size

from .hiding import Case
from .made import rect


def _height(card: dict[str, Any], cap: int, opened: bool) -> float:
    """A made card's height: a title bar, its lines of one height within the cap, and a foot where lines are left out."""
    if card["folded"]:
        return card["bar"]
    shown = min(card["units"], max(cap, 1))
    return card["bar"] + 10 + shown * card["line"] + (card["foot"] if opened or card["units"] > shown else 0)


def _placed(one: layout.Placed | None) -> Any:
    return None if one is None else [rect(one.rect), one.dimmed, one.cap, one.folded, one.opened]


class _Named(set[str]):
    """A set that gives, joined with another, the names in their order."""

    def __or__(self, other: Any) -> Any:
        return sorted(set(self) | set(other))


def _layout(steps: list[dict[str, Any]]) -> list[Any]:
    """One layout through several pictures, called as the screen does."""
    memory = layout.Layout()
    # Python leaves the order of areas that are new together to chance, and the search for a place can depend on it. Rust has the order of their names.
    with mock.patch.object(layout, "set", _Named, create=True):
        return [_step(memory, step) for step in steps]


def _step(memory: layout.Layout, step: dict[str, Any]) -> dict[str, Any]:
    view, now = step["view"], step["now"]
    picture = (step["picture"][0], step["picture"][1])
    sizes = layout.Sizes(step["scale"], step["text_size"])
    seen, right_now = layout.view_areas(view), layout._number(view.get("minimap_right"))
    areas, minimap_right = memory.steady.update(seen, right_now, now)
    held = memory.minimap_picture.update(seen.get("minimap"), right_now, layout._number(view.get("minimap_bottom")), sizes, picture, now)
    keep = layout.keep_out(view, sizes, picture, areas, minimap_right, held)
    cards = [layout.CardBox(one["name"], one["width"], lambda cap, one=one: _height(one, cap, False), one["units"], one["folded"], one["more_open"], None if one["dragged"] is None else (one["dragged"][0], one["dragged"][1]), one["unfold"],
                            (lambda cap, one=one: _height(one, cap, True))) for one in step["cards"]]
    pair = lambda given: None if given is None else (given[0], given[1])  # noqa: E731
    window = None if step["window"] is None else layout.Rect(*step["window"])
    placed = memory.place(picture, keep, sizes, (step["dock"][0], step["dock"][1]), pair(step["dock_dragged"]), minimap_right, pair(step["notices"]), cards, window, now)
    return {"keep": [[rect(one.rect), one.name, one.dims, one.dims_dragged] for one in keep], "beside": [rect(one.rect) for one in layout.beside_the_minimap(keep, minimap_right, sizes)], "dock": _placed(placed.dock),
                  "notices": _placed(placed.notices), "cards": {name: _placed(one) for name, one in sorted(placed.cards.items())}}


def _window(given: dict[str, Any]) -> GameWindow:
    return GameWindow(id=1, owner="a", title="b", screen=Rect(*given["screen"]), drawing=Size(*given["drawing"]), frame=None if given["frame"] is None else Rect(*given["frame"]))


def _shared_place(window: dict[str, Any], scale: float | None, view: dict[str, Any] | None) -> dict[str, Any]:
    whole = _window(window)
    found = placing.place(whole, scale, view or {})
    screen = found.window.screen
    return {"screen": [float(screen.x), float(screen.y), float(screen.width), float(screen.height)], "drawing": [found.window.drawing.width, found.window.drawing.height], "notice": found.notice, "settling": found.settling,
            "bare": placing.bare(view, whole, scale)}


def _holds(area: list[float], points: list[list[float] | None]) -> list[bool]:
    """Whether the mouse is in the area, at each of these points."""
    return [layout.Rect(*area).holds(None if point is None else (point[0], point[1])) for point in points]


ASKED = {"layout": _layout, "shared_place": _shared_place, "holds": _holds}

# ---------------------------------------------------------------------------------------------------------------------------- the cases

NAMES = ["alpha", "beta", "gamma", "delta", "epsilon"]


def _area(chance: random.Random, name: str, picture: list[float], u: float) -> list[Any]:
    width, height = picture
    match name:
        case "minimap":
            return [chance.choice([0, 8, 8.5]), chance.choice([0, 20, 26]), chance.choice([120, 190, 260]) * u, chance.choice([60, 90, 140]) * u]
        case "descriptions":
            return [chance.uniform(0, width), chance.uniform(0, height), 260 * u, chance.uniform(60, 400)]
        case _:
            return [round(chance.uniform(0, width * 0.8), 1), round(chance.uniform(0, height * 0.7)), chance.uniform(40, 420) * u, chance.uniform(30, 330) * u]


def _view(chance: random.Random, picture: list[float], u: float) -> dict[str, Any]:
    names = chance.sample(["minimap", "descriptions", "shop", "gain_messages", "inventory", "party"], chance.choice([0, 1, 1, 2, 3, 4]))
    areas: dict[str, Any] = {name: _area(chance, name, picture, u) for name in names}
    view: dict[str, Any] = {"areas": areas}
    if "minimap" in areas:
        x, y, width, height = areas["minimap"]
        view |= {"minimap_right": chance.choice([x + width, x + width * 0.8, None]), "minimap_bottom": chance.choice([y + height, y + height * 1.6, None])}
    if chance.random() < 0.7:
        view["status_bar"] = picture[1] - 34 * u
    if chance.random() < 0.05:
        areas["wrong"] = chance.choice([[1, 2, 3], "x", [1, 2, 3, True], None, [1, 2, 3, "4"]])
    if chance.random() < 0.03:
        view["areas"] = None
    return view


def _cards(chance: random.Random, picture: list[float], u: float, text_size: float) -> list[dict[str, Any]]:
    found = []
    for name in chance.sample(NAMES, chance.choice([0, 1, 1, 2, 2, 3, 4, 5])):
        dragged = [chance.uniform(0, picture[0]), chance.uniform(0, picture[1])] if chance.random() < 0.2 else None
        found.append({"name": name, "width": chance.uniform(180, 360) * text_size * u, "units": chance.choice([0, 1, 2, 3, 5, 9, 14, 15, 22, 40]), "bar": 24 * u * text_size, "line": chance.choice([16, 17.3, 20]) * u * text_size, "foot": 28 * u,
                      "folded": chance.random() < 0.15, "more_open": chance.random() < 0.3, "unfold": chance.random() < 0.15, "dragged": dragged})
    return found


def _changed(chance: random.Random, cards: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The cards a moment later: mostly the same, one a little other, or one gone."""
    found = [dict(one) for one in cards]
    for one in found:
        roll = chance.random()
        if roll < 0.2:
            one["units"] = max(0, one["units"] + chance.choice([-8, -2, -1, 1, 2, 9]))
        elif roll < 0.3:
            one["width"] *= chance.choice([0.8, 0.97, 1.05, 1.2])
        elif roll < 0.4:
            flag = chance.choice(["folded", "more_open", "unfold"])
            one[flag] = not one[flag]
        elif roll < 0.44:
            one["dragged"] = None if one["dragged"] is not None else [chance.uniform(0, 1000), chance.uniform(0, 700)]
    return [one for one in found if chance.random() > 0.04]


def _random_layout(chance: random.Random, most: int) -> Case:
    u, picture = chance.choice([(1, [1024, 768]), (1, [1280, 720]), (2, [2560, 1440]), (1, [800, 600]), (1, [1920, 1080]), (2, [1920, 1080])])
    text_size, now = chance.choice([1, 1, 1, 0.6, 1.3225, 2.5]), chance.uniform(0, 1000)
    view, cards = _view(chance, picture, u), _cards(chance, picture, u, text_size)
    steps = []
    dock, notices, window, dock_dragged = [chance.uniform(150, 700) * u, 26 * u], None, None, None
    for _ in range(chance.randrange(1, most)):
        if chance.random() < 0.35:
            view = _view(chance, picture, u)
        elif view.get("areas") and chance.random() < 0.3:  # an area moves a little, or goes
            view = {**view, "areas": dict(view["areas"])}
            name = chance.choice(list(view["areas"]))
            if chance.random() < 0.5:
                del view["areas"][name]
            elif isinstance(view["areas"][name], list) and len(view["areas"][name]) == 4:
                view["areas"][name] = [view["areas"][name][0] + chance.choice([1, 2, 3, -40]), *view["areas"][name][1:]]
        cards = _cards(chance, picture, u, text_size) if chance.random() < 0.05 else _changed(chance, cards)
        if chance.random() < 0.2:
            notices = chance.choice([None, [chance.uniform(100, 400) * u, chance.uniform(20, 160) * u]])
        if chance.random() < 0.1:
            window = chance.choice([None, [100 * u, 60 * u, 300 * u, 560 * u]])
        if chance.random() < 0.08:
            dock_dragged = chance.choice([None, [chance.uniform(0, picture[0]), chance.uniform(0, picture[1])]])
        if chance.random() < 0.02:
            picture = [picture[0] + 160, picture[1] + 90]
        steps.append({"view": view, "now": now, "picture": picture, "scale": u, "text_size": text_size, "dock": dock, "dock_dragged": dock_dragged, "notices": notices, "cards": cards, "window": window})
        now += chance.choice([0.1, 0.1, 0.25, 0.5, 0.6, 1, 2.9, 3, 3.1, 61])
    return "layout", "", {"steps": steps}


def _dense_layout(chance: random.Random) -> Case:
    """Columns so full that title bars stand past their ends, cards that the player folds and unfolds again and again, and areas that come one after another."""
    u = chance.choice([1, 1, 1.5, 2])
    width, height = (side * u for side in chance.choice([(800, 600), (1024, 768), (1280, 720)]))
    text_size, now = chance.choice([1, 1, 0.6, 1.3225]), 0.0
    cards = [{"name": name, "width": chance.choice([180, 360, chance.uniform(180, 360)]) * text_size * u, "units": chance.choice([1, 2, 5, 9, 20]), "bar": 24 * u * text_size, "line": chance.choice([16, 17.3]) * u * text_size,
              "foot": 28 * u, "folded": chance.random() < 0.5, "more_open": chance.random() < 0.2, "unfold": False, "dragged": None} for name in chance.sample([*NAMES, "zeta", "eta"], chance.randrange(1, 7))]
    areas: dict[str, Any] = {}
    steps, notices = [], None
    for _ in range(chance.randrange(4, 30)):
        if chance.random() < 0.3:
            name = chance.choice(["shop", "inventory", "minimap", "gain", "party", "descriptions"])
            if name in areas and chance.random() < 0.5:
                areas = {other: area for other, area in areas.items() if other != name}
            else:
                areas = {**areas, name: [round(chance.uniform(-20, width * 0.9), 1), round(chance.choice([0, 90, 150, 200, chance.uniform(0, height)]), 1), chance.choice([100, 370, 400, chance.uniform(20, 900)]) * u,
                                         chance.choice([20, 60, 200, 400, chance.uniform(5, 500)]) * u]}
        cards = [dict(one) for one in cards]
        for one in cards:
            roll = chance.random()
            if roll < 0.12:
                one["folded"] = not one["folded"]
                one["unfold"] = not one["folded"] and chance.random() < 0.6
            elif roll < 0.2:
                one["units"] = max(0, one["units"] + chance.choice([-3, -1, 1, 3]))
            elif roll < 0.23:
                one["dragged"] = None if one["dragged"] else [chance.uniform(0, width), chance.uniform(0, height)]
        if chance.random() < 0.15:
            notices = chance.choice([None, [chance.uniform(80, 400) * u, chance.uniform(20, 150) * u]])
        view: dict[str, Any] = {"areas": areas}
        if chance.random() < 0.9:
            view["status_bar"] = height - 34 * u
        if "minimap" in areas:
            x, y, wide, high = areas["minimap"]
            view |= {"minimap_right": x + wide, "minimap_bottom": y + high * 1.3}
        steps.append({"view": view, "now": now, "picture": [width, height], "scale": u, "text_size": text_size, "dock": [300 * u, 26 * u], "dock_dragged": None, "notices": notices, "cards": [one for one in cards if chance.random() > 0.02], "window": None})
        now += chance.choice([0.1, 0.25, 0.6, 0.6, 1, 2.9, 3])
    return "layout", "", {"steps": steps}


def _by_hand() -> Iterator[Case]:
    def card(name: str, units: int, **more: Any) -> dict[str, Any]:
        return {"name": name, "width": 360, "units": units, "bar": 24, "line": 16, "foot": 28, "folded": False, "more_open": False, "unfold": False, "dragged": None, **more}

    def step(now: float, areas: dict[str, Any], cards: list[Any], notices: Any = None) -> dict[str, Any]:
        return {"view": {"areas": areas, "status_bar": 566}, "now": now, "picture": [800, 600], "scale": 1, "text_size": 1, "dock": [200, 26], "dock_dragged": None, "notices": notices, "cards": cards, "window": None}

    alpha, folded, opened = card("alpha", 3, folded=True), card("beta", 9, folded=True), card("beta", 9, unfold=True)
    full = {"inventory": [0, 200, 370, 220], "shop": [380, 100, 400, 500]}
    gap = {**full, "shop": [380, 190, 400, 410]}  # leaves room for a title bar only above it
    yield "layout", "a title bar past its column's end is opened, and folded again", {"steps": [
        step(0, full, [alpha, folded]), step(0.6, full, [alpha, folded]), step(1, full, [alpha, opened]), *(step(now, gap, [alpha, opened]) for now in (1.1, 2, 3, 4.2)), step(4.3, gap, [alpha, folded]), step(4.4, gap, [alpha, folded])]}
    shop, inventory = [182, 0, 118, 20], [190, 0, 112, 20]
    yield "layout", "the shop came before the inventory", {"steps": [step(0, {"shop": shop}, [], [200, 30]), *(step(now, {"shop": shop, "inventory": inventory}, [], [200, 30]) for now in (1, 2))]}


def _random_share(chance: random.Random) -> Case:
    scale = chance.choice([None, 1, 2, 1.5, 0])
    frame = chance.choice([None, [10, 20, 1024, 796], [-30.5, 0, 640, 508]])
    drawing = [1024, 768]
    sizes = [drawing, [2048, 1592], [1024, 796], [1026, 794], [1027, 796], [1280, 1016], [640, 508]]
    view: dict[str, Any] | None = {"scale": chance.choice([1, 2, 3]), "plugins": [{"name": "a", "shapes": [1], "panel": [2], "on": True}], "areas": {"minimap": [1, 2, 3, 4]}, "before_play": chance.random() < 0.5, "status_bar": 5}
    if chance.random() < 0.9:
        view["picture"] = chance.choice([None, *sizes, *sizes])
    if chance.random() < 0.8:
        view["share"] = chance.choice([None, {"surface": "window"}, {"surface": "window"}, {"surface": "window"}, {"surface": "monitor"}, {"surface": "browser"}, {"surface": "tent"}, {"surface": 5}, {}, "window"])
    if chance.random() < 0.05:
        view = None
    return "shared_place", "", {"window": {"screen": [10, 48, 1024, 768], "drawing": drawing, "frame": frame}, "scale": scale, "view": view}


def random_cases(chance: random.Random, count: int, most: int = 30) -> Iterator[Case]:
    for number in range(count):
        function, _, arguments = _random_share(chance) if number % 4 == 3 else _dense_layout(chance) if number % 4 == 1 else _random_layout(chance, most)
        yield function, f"random {number}", arguments


def cases() -> Iterator[Case]:
    yield from _by_hand()
    yield from random_cases(random.Random(3), 70, 12)
