"""Scenes for the drawings that are left when a player hides groups of them on the overlay, and what they were before the overlay kept its own settings
(work item 2026-12-23-the-overlay-keeps-its-own-settings, criteria 3 and 4). Every seller and title here is invented.

`tests/fixtures/hidden_drawings.json` was written by `python tests/hidden_drawings.py` on the code of commit 69f72076, where each group was a `show_...`
setting that the plugin itself obeyed. It cannot be written again by later code."""

from __future__ import annotations

import json
from collections.abc import Callable, Iterator, Mapping
from dataclasses import replace
from itertools import product
from pathlib import Path
from typing import Any

FIXTURE = Path(__file__).with_name("fixtures") / "hidden_drawings.json"
MARKET = ("deals", "values", "own_prices", "checks")
DEBUGGER = ("inventory", "shops", "player_shops", "descriptions", "gain_messages", "read_areas", "recent_events")
TEXT_SIZES = (0.6, 1.0, 1.4, 2.5)
ME = "Hero A"


def _store():
    """The shops of the price groups' tests, three that sold and list Opal, and the player's own shop."""
    from test_market_analyzer import row, shop, traded
    from test_market_checks import Play
    from test_market_groups import NOW, market
    from leafpeek.plugins.market_analyzer import prices

    store, now = market(), NOW * prices.DAY
    for seller in ("Seller E", "Seller F", "Seller G"):
        traded(store, seller, "Opal", 1190, now - 3 * prices.DAY)
    own = Play(store, now=now - 2 * prices.DAY)
    for _ in range(3):
        own.show(shop([row("Opal", 1100), row("Garnet", 77)], ME, top=True), player=ME)
    own.show(None, 3)
    own.show(None)
    return store, now


def _shop(own: bool, k: int, text_size: float, settings: Mapping[str, Any], hovered: bool = False) -> list:
    """Six rows with every kind of label: a price group with a value, one with few prices (k: also one that could not be read), an unchecked piece, and other items."""
    from test_market_analyzer import row
    from test_market_checks import Play, mouse
    from test_market_groups import GLADIUS, HAT, check, kit, over

    store, now = _store()
    seller, game = ME if own else "Seller D", Play(store, now=now)
    rows = [kit(880_000), kit(350_000), kit(1_200_000), row("Opal", 1050), row("Garnet", 299_999, per_bundle=700), row("Opal", 1300, 0, sold=True)]
    if k:
        rows = [kit(230_000, GLADIUS), kit(1_200_001), row("Leaf", 5, category=None), row("Opal", 1050, per_bundle=2), row("Garnet", 80), kit(880_000, sold=True)]
    reads = [{"left": 0, "Weapon_Attack": 9}, {"unread": True}, None, None, None, {"DEX": 2}] if k else [{"DEX": 2}, {"DEX": 1}, None, None, None, None]
    for place, one in enumerate(reads):
        if one is not None:
            game.hover(rows, over(place, rows[place]["name"], **one), seller=seller)
    return game.hover(rows, mouse(2, at_edge=True, name=HAT, stats=check(HAT).stats, slots=check(HAT).slots), seller=seller, text_size=text_size, settings=settings) if hovered \
        else game.look(rows, seller=seller, text_size=text_size, settings=settings)


def _verdict(text_size: float, settings: Mapping[str, Any]) -> list:
    """The mouse on a scrolled piece, whose verdict stands where the labels of the rows below would."""
    from leafpeek.plugin import Area, State, Value
    from test_market_analyzer import shop, sold
    from test_market_scroll_overlay import NOW, SELLER, Hover, at, described, store_with

    store = store_with()
    for n in range(12):
        sold(store, f"Shop {n % 4}", "Opal", 1000, NOW - 100 - n)
    game, window = Hover(store), Area(100, 50, 512, 400, "", 1)
    rows = [at(0, "Blue Avenger", 3_999_999), *(at(n, "Opal", 700 + 150 * n) for n in range(1, 6))]
    for _ in range(2):
        values = {"player_shop": Value(shop(rows, SELLER), game.now, True), "descriptions": Value([{**described(), "place": [14, 212, 224, 250]}], game.now, True)}
        drawn = list(game.analyzer.rows(State(game.now, values, {"player_shop": window, "descriptions": Area(100, 50, 900, 700, "", 1)}, text_size=text_size), settings))
        game.now += 0.2
    return drawn


SCENES: dict[str, Callable[[float, Mapping[str, Any]], list]] = {
    "another player's shop": lambda size, settings: _shop(False, 0, size, settings),
    "another player's shop, other rows": lambda size, settings: _shop(False, 1, size, settings),
    "a hover at the screen's edge": lambda size, settings: _shop(False, 0, size, settings, True),
    "the own shop": lambda size, settings: _shop(True, 0, size, settings),
    "the own shop, other rows": lambda size, settings: _shop(True, 1, size, settings),
    "a verdict beside the labels": _verdict,
}


def choices(groups: tuple[str, ...]) -> Iterator[dict[str, bool]]:
    """Every combination of shown and hidden."""
    for shown in product((True, False), repeat=len(groups)):
        yield dict(zip(groups, shown))


def debugger_choices() -> Iterator[dict[str, bool]]:
    """All shown, each hidden alone, and none shown."""
    yield dict.fromkeys(DEBUGGER, True)
    for name in DEBUGGER:
        yield {**dict.fromkeys(DEBUGGER, True), name: False}
    yield dict.fromkeys(DEBUGGER, False)


def named(choice: Mapping[str, bool]) -> str:
    return " ".join(name for name, shown in choice.items() if shown) or "nothing"


def messages(drawn: list) -> tuple[list, list]:
    """The drawing as it is sent, without `when`: the shapes by their place (their order says nothing here), and the panel in its order."""
    from leafpeek.plugin import Part, shape_message

    shapes = [shape_message(d) for d in drawn if not isinstance(d, Part)]
    return json.loads(json.dumps(sorted(shapes, key=lambda s: json.dumps(s, sort_keys=True)))), json.loads(json.dumps([d.message() for d in drawn if isinstance(d, Part)]))


def written(found: dict[str, tuple[list, list]]) -> dict[str, Any]:
    """Several drawings, each entry written once and named by its place in the list."""
    entries: list = []
    places: dict[str, int] = {}

    def place(entry: Any) -> int:
        key = json.dumps(entry, sort_keys=True)
        if key not in places:
            places[key] = len(entries)
            entries.append(entry)
        return places[key]

    return {"drawings": {name: [[place(e) for e in part] for part in both] for name, both in found.items()}, "entries": entries}


def read(kept: Mapping[str, Any]) -> dict[str, tuple[list, list]]:
    return {name: tuple([kept["entries"][n] for n in part] for part in both) for name, both in kept["drawings"].items()}


def _before() -> dict[str, Any]:
    """What the code before this item drew, by its settings."""
    from leafpeek.plugins.debugger import main as debugger
    from test_debugger import everything, level_up

    found: dict[str, Any] = {}
    for scene, draw in SCENES.items():
        for size in TEXT_SIZES:
            found[f"{scene} at {size}"] = written({named(c): messages(draw(size, {f"show_{n}": on for n, on in c.items()})) for c in choices(MARKET)})
    drawings = {}
    for c in debugger_choices():
        debugger.seen.clear()
        debugger.last.clear()
        level_up()
        debugger.plugin.receive({"type": "settings", "settings": {f"show_{n}": on for n, on in c.items()}})
        drawings[named(c)] = messages(debugger.draw(replace(everything(), text_size=1.2)))
    found["the debugger"] = written(drawings)
    return found


if __name__ == "__main__":
    import sys

    sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parents[1])]
    FIXTURE.write_text(json.dumps(_before(), ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
