"""What is drawn: cards, the dock, notices, a plugin's shapes on the game, the settings window (leafpeek/host/overlay_layout.py and settings_window.py)."""

from __future__ import annotations

import copy
import random
from collections.abc import Iterator
from datetime import timedelta, timezone
from types import SimpleNamespace
from typing import Any
from unittest import mock

from leafpeek import look
from leafpeek.host import overlay_layout as layout
from leafpeek.host import settings_window, ui_parts

from . import made
from .hiding import Case
from .made import measure, rect, shapes

WALL = 1_780_000_000.25  # the time of day from which ages are counted
AHEAD = timezone(timedelta(hours=5, minutes=30))  # the made computer's time zone


def _card(parts: list[Any], title: str, scale: float, text_size: float, icons: bool, place: list[float], cap: int, folded: bool, more_open: bool, at: int | None, budget: int, dragged: bool) -> dict[str, Any]:
    sizes = layout.Sizes(scale, text_size)
    with mock.patch.object(layout, "clock_text", lambda time: ui_parts.clock_text(time, AHEAD)):
        cards = layout.Cards(sizes, measure, WALL, made.icon if icons else None)
        read = ui_parts.read({"panel": parts, "shapes": []}, {})["panel"]
        card = layout.make_card("p", title, read, cards, lambda id: ["click", "p", id])
        scroll = None if at is None else layout.Scroll(at, lambda lines, most: ["scroll", "p", lines, most], lambda steps, most: ["wheel", "p", most])
        x, y, width = place  # the width as a share of the card's own
        height = layout.card_height(card, sizes, cap, folded, more_open)
        drawn, used = layout.card_shapes(card, sizes, measure, layout.Rect(x, y, card.width * width, height), cap, folded, more_open, budget, lambda: ["fold", "p"], lambda: ["more", "p"],
                                         (lambda *_: ["card", "p", x, y, scale]) if dragged else None, scroll)
        return {"width": card.width, "units": card.units, "height": height, "used": used, "in_sight": sorted(layout.parts_in_sight(card, sizes, cap, more_open, scroll)),
                "lines": [[line.units, line.height, line.width, line.starts, line.buttons, *line.of] for line in card.lines], "window": list(layout.scroll_window(card, sizes, cap, at or 0)),
                "shapes": shapes(drawn), "dimmed": shapes(layout.dimmed(drawn[:6]))}


def _game_shapes(given: list[Any], scale: float, text_size: float, picture: list[float] | None) -> list[Any]:
    read = ui_parts.read({"panel": [], "shapes": given}, {})["shapes"]
    return shapes(layout.game_shapes(read, layout.Sizes(scale, text_size), None if picture is None else (picture[0], picture[1]), measure))


def _dock(items: list[list[Any]], scale: float, text_size: float, x: float, y: float) -> dict[str, Any]:
    sizes = layout.Sizes(scale, text_size)
    found = []
    for kind, text, dot in items:
        drag = (lambda *_: ["dock", x, y, scale]) if kind == "grip" and dot else None
        found.append(layout.DockItem(kind, text, None if kind in ("grip", "divider") else ["chip", text], None if kind == "grip" else dot, drag))
    return {"size": list(layout.dock_size(found, sizes, measure)), "shapes": shapes(layout.dock_shapes(found, sizes, measure, x, y))}


def _notices(notices: list[list[Any]], scale: float, text_size: float, x: float, y: float) -> dict[str, Any] | None:
    sizes = layout.Sizes(scale, text_size)
    block = layout.notice_block([layout.Notice(*one) for one in notices], sizes, measure)
    if block is None:
        return None
    return {"size": [block.width, float(block.height)], "shapes": shapes(layout.notice_shapes(block, sizes, measure, x, y, lambda: ["open_settings"]))}


def _now_line(text: str, scale: float, text_size: float, dock: list[float], notices: list[float] | None, keep: list[list[Any]], taken: list[list[float]], picture: list[float]) -> dict[str, Any]:
    sizes = layout.Sizes(scale, text_size)
    line = layout.now_line(text, sizes, measure)
    kept = [layout.KeepOut(layout.Rect(*place), name, dims) for place, name, dims in keep]
    at = layout.now_place(line, layout.Rect(*dock), None if notices is None else layout.Rect(*notices), kept, [layout.Rect(*one) for one in taken], sizes, (picture[0], picture[1]))
    drawn = [] if at is None else shapes(layout.now_shapes(line, sizes, at.rect.x, at.rect.y))
    return {"text": line.text, "size": [line.width, line.height], "place": None if at is None else [rect(at.rect), at.dimmed], "shapes": drawn}


def _texts(text: str, step: str, scale: float, text_size: float, most: float, lines: int, short_title: str | None) -> dict[str, Any]:
    sizes = layout.Sizes(scale, text_size)
    font = sizes.font(step)
    return {"width": float(layout.width(measure, text, font)), "cut": layout.cut(measure, text, font, most), "wrap": layout.wrap(measure, text, font, most, lines),
            "chip": layout.chip_label(sizes, measure, short_title, text)}


def _mark(x: float, y: float, side: float) -> list[Any]:
    return shapes(layout.mark_shapes(x, y, side))


# the settings window

def _settings_window(steps: list[dict[str, Any]]) -> list[Any]:
    """The window through several drawings. In each, what every button does is asked first, and then one of them is pressed."""
    window = settings_window.SettingsWindow()
    asked: list[Any] = []

    def told(name: str) -> Any:
        return lambda *given: asked.append([name, *given])

    def press(action: Any, on: settings_window.SettingsWindow) -> list[Any]:
        """What a press asks for, and how it leaves the window's own state."""
        asked.clear()
        kept = copy.copy(vars(on))
        action()
        after = [on.open, on.chosen, on.first, on._pressed]
        vars(on).update(kept)
        return [*asked, after]

    found = []
    for step in steps:
        match step["before"]:
            case ["toggle"]:
                window.toggle()
            case ["open_at", name]:
                window.open_at(name)
            case ["close"]:
                window.close()
        plugins = [SimpleNamespace(**(one | {"groups": [SimpleNamespace(**group) for group in one["groups"]]})) for one in step["plugins"]]
        controls = settings_window.Controls(**step["controls"], drag=lambda *_: ["window", step["left"], step["top"], step["scale"]], start=told("start"), show=told("show"), open=told("open"), resize=told("resize"),
                                            press_capture=told("capture"), set_delay=told("delay"), hide_all=told("hide_all"), shut_down=told("shut_down"))
        dialog = window.dialog(step["left"], step["top"], step["scale"], plugins, controls)
        buttons = [one for one in dialog.contents if hasattr(one, "action")]
        does = [press(one.action, window) for one in buttons]
        drawn = made.shape(type(dialog)(dialog.x, dialog.y, dialog.width, dialog.height, tuple(_still(one) for one in dialog.contents)))
        found.append({"dialog": drawn, "does": does, "state": [window.open, window.chosen, window.first]})
        if buttons and step["press"] is not None:
            buttons[step["press"] % len(buttons)].action()
    return found


def _still(one: Any) -> Any:
    """A button whose action is told elsewhere."""
    if hasattr(one, "action"):
        one = copy.copy(one)
        object.__setattr__(one, "action", None)
    return one


ASKED = {"card": _card, "game_shapes": _game_shapes, "dock": _dock, "notices": _notices, "now_line": _now_line, "texts": _texts, "mark": _mark, "settings_window": _settings_window}

# ---------------------------------------------------------------------------------------------------------------------------- the cases


def _sizes(chance: random.Random) -> dict[str, float]:
    return {"scale": chance.choice([1, 1, 2, 2, 3, 1.5]), "text_size": chance.choice([1, 1, 0.6, 1.15, 1.3225, 2.5, 0.8696])}


def _random_card(chance: random.Random, most: int) -> Case:
    parts = [made.part(chance) for _ in range(chance.randrange(1, most))]
    more_open = chance.random() < 0.5
    return "card", "", {"parts": parts, "title": made.words(chance, 3), **_sizes(chance), "icons": chance.random() < 0.7, "place": [chance.choice([8, 12.5, 300]), chance.choice([142, 60.25]), chance.choice([1, 1, 1, 0.8, 1.3])],
                        "cap": chance.choice([1, 4, 6, 14, 14, 30]), "folded": chance.random() < 0.08, "more_open": more_open, "at": chance.choice([None, 0, 1, 3, 9, 50]) if more_open else None,
                        "budget": chance.choice([30, 30, 2, 1, 0]), "dragged": chance.random() < 0.5}


def _random_game_shape(chance: random.Random) -> dict[str, Any]:
    place = lambda: chance.choice([0, 5, 100.5, 640, 1279, -30, chance.uniform(0, 1300)])  # noqa: E731
    kind = chance.choice(["outline", "line", "label", "label", "label", "circle"])
    found: dict[str, Any] = {"shape": kind}
    if kind == "outline":
        found |= {"x": place(), "y": place(), "width": abs(place()), "height": abs(place())}
    elif kind == "line":
        found |= {"x1": place(), "y1": place(), "x2": place(), "y2": place()}
    else:
        found |= {"x": place(), "y": place(), "text": made.words(chance)}
        maybe = {"strength": chance.randrange(4), "mark": chance.choice(made.MARKS), "style": chance.choice(["chip", "plain"]), "size": chance.choice([8, 12, 20.5, 900]),
                 "anchor": chance.choice(["top-left", "top-right", "bottom-left", "bottom-right"]), "background": chance.choice(made.COLOURS)}
        found |= {name: one for name, one in maybe.items() if chance.random() < 0.5}
    made.maybe(chance, found, 0.5, tone=lambda: chance.choice(made.TONES), colour=lambda: chance.choice(made.COLOURS), thickness=lambda: chance.choice([1, 2, 3]))
    return found


def _random_dock(chance: random.Random) -> Case:
    items: list[list[Any]] = [["grip", "", chance.choice([None, "on"])]]
    for _ in range(chance.randrange(7)):
        kind = chance.choice(["chip", "chip", "button", "quiet", "divider"])
        dot = chance.choice(["bad", "off", "folded", "on", "warning"]) if kind == "chip" else chance.choice([None, "bad", "warning"]) if kind == "button" else None
        items.append([kind, "" if kind == "divider" else made.words(chance, 2), dot])
    return "dock", "", {"items": items, **_sizes(chance), "x": chance.choice([182, 20.5]), "y": chance.choice([6, 12.25])}


def _random_notices(chance: random.Random) -> Case:
    tones = ["bad", "warning", "info", "good", "neutral"]
    notices = [[made.words(chance, chance.choice([2, 8, 20])), chance.choice(tones), chance.choice([None, None, 4.2, 8, 0.01])] for _ in range(chance.randrange(6))]
    return "notices", "", {"notices": notices, **_sizes(chance), "x": 30.5, "y": 44}


def _random_now_line(chance: random.Random) -> Case:
    box = lambda: [chance.uniform(0, 900), chance.uniform(0, 300), chance.uniform(20, 400), chance.uniform(10, 100)]  # noqa: E731
    return "now_line", "", {"text": made.words(chance, 5), **_sizes(chance), "dock": [182, 6, chance.choice([200, 500]), 26], "notices": chance.choice([None, [182, 36, 300, 60]]),
                            "keep": [[box(), name, name == "descriptions"] for name in chance.sample(["minimap", "descriptions", "shop", "chat"], chance.randrange(4))],
                            "taken": [box() for _ in range(chance.randrange(3))], "picture": chance.choice([[1280, 720], [400, 200]])}


def _random_window(chance: random.Random) -> Case:
    def plugins() -> list[Any]:
        found = []
        for number in range(count):
            groups = [{"name": chance.choice(["recent_events", "boxes", "x", f"group_{at}"]) + str(at), "description": made.words(chance, 9), "shown": chance.random() < 0.6} for at in range(chance.choice([0, 1, 3, 8, 10]))]
            on = chance.random() < 0.6
            found.append({"name": f"plugin-{number}", "title": made.words(chance, 3), "on": on, "problem": "" if chance.random() < 0.5 else made.words(chance, 14), "shown": chance.random() < 0.7, "groups": groups})
        return found

    count = chance.choice([0, 1, 4, 5, 6, 11])
    steps, listed = [], plugins()
    for _ in range(chance.randrange(1, 7)):
        if chance.random() < 0.15:
            count = max(0, count + chance.choice([-3, -1, 1, 4]))
            listed = plugins()
        controls = {"text_size": chance.choice([1.0, 0.6, 1.3225, 1.005, 2.5]), "delay": chance.choice([0, 3, 30]), "capture": chance.random() < 0.7, "page": chance.random() < 0.5,
                    "capture_text": chance.choice(["Capture", "Cancel capture"]), "shut_down_text": chance.choice(["Shut down", "Click again to shut down", "Close overlay"]), "notice": chance.choice(["", made.words(chance, 25)])}
        before = chance.choice([["toggle"], ["open_at", f"plugin-{chance.randrange(12)}"], ["close"], [], [], [], [], []])
        steps.append({"before": before, "plugins": listed, "controls": controls, "left": chance.choice([10, 100.5]), "top": 40, "scale": chance.choice([1, 2, 1.5]), "press": chance.choice([None, chance.randrange(60), chance.randrange(12)])})
    return "settings_window", "", {"steps": steps}


def _random_texts(chance: random.Random) -> Case:
    return "texts", "", {"text": made.words(chance, 9), "step": chance.choice([step for step in look.STEPS if step in OVERLAY_STEPS]), **_sizes(chance), "most": chance.choice([0, 5, 50, 120.5, 400, 3000]), "lines": chance.randrange(1, 5),
                         "short_title": chance.choice([None, "", "EXP"])}


OVERLAY_STEPS = ("body", "mono", "caption", "label", "small", "figure", "chip")


def random_cases(chance: random.Random, count: int, most: int = 8) -> Iterator[Case]:
    for number in range(count):
        kind = number % 10
        if kind < 5:
            found = _random_card(chance, most)
        elif kind == 5:
            found = "game_shapes", "", {"given": [_random_game_shape(chance) for _ in range(chance.randrange(1, 5))], **_sizes(chance), "picture": chance.choice([None, [1280, 720], [320.5, 100]])}
        else:
            found = [_random_dock, _random_notices, _random_window, chance.choice([_random_now_line, _random_texts])][kind - 6](chance)
        yield found[0], f"random {number}", found[2]


def cases() -> Iterator[Case]:
    for side in (20, 12.6, 32):
        yield "mark", f"side {side}", {"x": 3, "y": 4.5, "side": side}
    yield from random_cases(random.Random(9), 160, 4)
