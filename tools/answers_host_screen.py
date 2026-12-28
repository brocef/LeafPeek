"""The screen's part of the host's book (`tools/answers_host_loop.py`): an overlay that is given one view after the other, whose buttons are pressed, dragged and scrolled in
between, and what it draws, sends, opens, captures, logs and keeps each time (leafpeek/host/screen.py)."""

from __future__ import annotations

import dataclasses
import hashlib
import json
import logging
import os
import random
import shutil
import tempfile
import time
from collections.abc import Iterator
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from answers_overlay_parts import made
from leafpeek import desktop
from leafpeek.host import screen as host_screen
from leafpeek.overlay import Button, Dialog, ScrollArea

DAY = 1_780_000_000 - 1000  # the time of day when the clock shows 0
SAID = {"logs": "The logs are elsewhere."}  # what is not opened, and what is said instead


def bare(one: Any) -> Any:
    """A shape without what its buttons do, which is told by pressing them."""
    if isinstance(one, Button):
        return dataclasses.replace(one, action=None, drag=None, drawn=tuple(map(bare, one.drawn)))
    if isinstance(one, Dialog):
        return dataclasses.replace(one, contents=tuple(map(bare, one.contents)))
    return dataclasses.replace(one, wheel=None) if isinstance(one, ScrollArea) else one


def all_of(kind: type, shapes: Any) -> list[Any]:
    """Every button, or every area that scrolls, also in the settings window."""
    found = []
    for one in shapes:
        if isinstance(one, kind):
            found.append(one)
        if isinstance(one, Dialog):
            found += all_of(kind, one.contents)
    return found


class Lines(logging.Handler):
    def __init__(self) -> None:
        super().__init__()
        self.lines: list[list[str]] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.lines.append([record.levelname, record.getMessage()])


class Places:
    """What the settings window's buttons open, in place of `leafpeek.host.targets`."""

    def __init__(self, local: bool, page: str) -> None:
        self.local, self.page = local, page

    def where(self, what: str, owner: str) -> Any:
        return SAID[what] if what in SAID else desktop.Target("folder", f"/{what}/{owner}")


def run(options: dict[str, Any], steps: list[dict[str, Any]]) -> list[Any]:
    """With `whole` among the options the answer has every shape in place of a sum over them, to look for what differs."""
    top = Path(tempfile.mkdtemp(prefix="", dir="/tmp" if os.name == "posix" else None)).resolve()
    file = top / "overlay.json"
    if "file" in options:
        file.write_text(options["file"], encoding="utf-8")
    clock = [1000.0]
    sent: list[Any] = []
    opened: list[Any] = []
    captured: list[float] = []
    tells: list[Any] = []

    def opener(target: desktop.Target, told: Any) -> None:
        opened.append([target.kind, target.where])
        tells.append(told)

    handler, logger = Lines(), logging.getLogger("leafpeek")
    level, propagates, before, zone = logger.level, logger.propagate, host_screen.time, os.environ.get("TZ")
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False
    host_screen.time = SimpleNamespace(monotonic=lambda: clock[0], time=lambda: DAY + clock[0])
    os.environ["TZ"] = "UTC"
    if hasattr(time, "tzset"):
        time.tzset()
    outcome: list[Any] = []
    try:
        drawing = host_screen.Screen(sent.append, None if options.get("unkept") else file, (lambda: captured.append(clock[0])) if options.get("capture") else None,
                                     targets=Places(options.get("local", False), options.get("page", "")), opener=opener, clock=lambda: clock[0], pixels=made.icon if options.get("icons") else None)
        pointer: list[Any] = [None]
        drawing.measure, drawing.pointer = made.measure, lambda: pointer[0]
        view: dict[str, Any] = {}
        shapes: Any = []
        kept = None
        for step in steps:
            clock[0] += step.get("later", 0.25)
            for one in step.get("do", []):
                press(drawing, shapes, tells, one)
            view |= step.get("view", {})
            for name in step.get("without", []):
                view.pop(name, None)
            if "pointer" in step:
                pointer[0] = step["pointer"] and tuple(step["pointer"])
            answer: dict[str, Any] = {}
            try:
                shapes = drawing.shapes(view, [tuple(one) for one in step.get("notices", [])])
            except KeyError as error:
                answer["error"] = f"{type(error).__name__}: {error}"
            else:
                drawn = made.shapes(map(bare, shapes))
                answer["shapes"] = drawn if options.get("whole") else [len(drawn), hashlib.sha256(json.dumps(drawn, sort_keys=True).encode()).hexdigest()[:16]]
                answer["buttons"] = "|".join(one.text for one in all_of(Button, shapes))
            answer |= {"sent": list(sent), "opened": list(opened), "captured": list(captured), "log": list(handler.lines), "shut_down": drawing.shut_down}
            now = file.read_text(encoding="utf-8") if file.exists() else None
            if now != kept:
                kept = answer["file"] = now
            outcome.append({name: value for name, value in answer.items() if value not in ([], False)})
            for one in (sent, opened, captured, handler.lines):
                one.clear()
    finally:
        logger.removeHandler(handler)
        logger.setLevel(level)
        logger.propagate = propagates
        host_screen.time = before
        if zone is None:
            del os.environ["TZ"]
        else:
            os.environ["TZ"] = zone
        if hasattr(time, "tzset"):
            time.tzset()
        shutil.rmtree(top, ignore_errors=True)
    return json.loads(json.dumps(outcome).replace(json.dumps(str(top))[1:-1], "/data"))


def press(drawing: host_screen.Screen, shapes: Any, tells: list[Any], one: list[Any]) -> None:
    """`["press", which]`, `["drag", which, dx, dy, let go]`, `["wheel", which, steps]`, `["told", text]` (what was opened last reports it) or `["leave"]`. `which` is a button's
    text, or a number that is taken within those that are there."""
    what, *rest = one
    if what == "leave":
        drawing.leave()
    elif what == "told":
        if tells:
            tells[-1](rest[0])
    else:
        which, *rest = rest
        found = all_of(ScrollArea if what == "wheel" else Button, shapes)
        found = [button for button in found if what != "drag" or button.drag is not None]
        found = [button for button in found if button.text == which] if isinstance(which, str) else found[which % len(found):] if found else []
        if not found:
            return
        if what == "press":
            found[0].action()
        elif what == "drag":
            found[0].drag(*rest)
        else:
            found[0].wheel(*rest)


ROW = {"type": "row", "pieces": [{"text": "Orange Mushroom"}, {"button": "Go", "id": "go"}]}


def rows(count: int, **more: Any) -> list[dict[str, Any]]:
    return [{"type": "row", "pieces": [{"text": f"line {number}"}], **more} for number in range(count)]


def plugin(name: str, panel: Any = (ROW,), **more: Any) -> dict[str, Any]:
    return {"name": name, "title": name.title(), "on": True, "problem": "", "panel": list(panel), "shapes": [], **more}


BOX = {"type": "outline", "x": 300, "y": 300, "width": 40, "height": 20}
LABEL = {"type": "label", "x": 1300, "y": 300, "text": "a label", "tone": "good"}
GROUPS = [{"name": "deals", "description": "Deals", "shown": True}, {"name": "names", "description": "Names", "shown": False}]
VIEW = {"scale": 1, "picture": [1366, 768], "status_bar": 700, "minimap_right": 180.5, "minimap_bottom": 110, "areas": {"minimap": [6, 20, 170, 150], "status_bar": [0, 700, 1366, 68]},
        "plugins": [plugin("one", shapes=[BOX, LABEL]), plugin("two", rows(3), short_title="Two of them, cut here")], "text_size": None, "notices": [], "now": [], "earlier": {}}
TABLE = {"type": "table", "title": "Items", "columns": ["Item", "Price", "Seen"],
         "rows": [{"cells": [{"text": f"item {n}", "item": n}, {"price": 1000 * n}, {"time": 1_780_000_000 - 3600 * n, "time_form": "clock" if n % 2 else "age"}], "id": f"r{n}"} for n in range(1, 8)]}


def text(what: str) -> list[Any]:
    return ["press", what]


def unread(short: str, **more: Any) -> dict[str, Any]:
    return {"unread": [{"short": short, **more}]}


SCREENS: dict[str, tuple[dict[str, Any], list[dict[str, Any]]]] = {
    "the first views": ({}, [{"view": {"scale": 1, "plugins": []}}, {"view": VIEW}, {}, {"later": 5}, {"view": {"text_size": 1.0}}, {"later": 5}, {"do": [["leave"]]}, {"view": {"text_size": None}}]),
    "what is missing": ({}, [{}, {"view": {"scale": 1}}, *({"view": {"plugins": [{k: v for k, v in plugin("one").items() if k != name}]}} for name in ("name", "title", "on", "problem", "panel", "shapes"))]),
    "an odd view": ({"icons": True}, [{"view": {**VIEW, "picture": None, "notices": [7, {"text": 3}, {"text": ""}, {"text": "a"}, {"text": "b", "tone": "odd"}, {"text": "c", "tone": "bad"}, {"text": "d", "tone": "info"}], "icons": 7, "now": [3, {"unread": 4}, {"unread": [5, {"short": 6}, {"short": ""}]}],
                                                "before_play": 1, "minimap_right": "x", "areas": [1]}}, {"view": {"picture": [1024, 768], "notice": "old", "areas": {"minimap": [1, 2]}}}, {"without": ["notices"]}, {"view": {"notice": 7}},
                               {"view": {"plugins": [plugin("one", panel="x", shapes=7), plugin("two", panel=[3, {"type": "later"}], short_title=5), plugin("three", panel=[], short_title="")]}}]),
    "clicks on a card": ({}, [{"view": VIEW}, {}, {"do": [text("Go")]}, {"do": [text("One")]}, {"do": [text("One")]}, {"do": [["press", 0], ["press", 1], ["press", 2]]}]),
    "shut down here": ({"local": True, "capture": True, "page": "http://127.0.0.1"}, [{"view": VIEW}, {"do": [text("Settings")]}, {"do": [text("Shut down")]}, {"later": 4}, {"do": [text("Shut down")]}, {"later": 3.75, "do": [text("Click again to shut down")]}, {"later": 9}]),
    "close only the overlay": ({}, [{"view": VIEW}, {"do": [text("Settings")]}, {"do": [text("Close overlay")]}, {"do": [text("Click again to close")]}]),
    "text sizes": ({}, [{"view": VIEW}, {"do": [text("Settings")]}, *({"do": [["press", which]]} for which in ("−", "−", "−", "−", "−", "+", "+")), {"do": [["press", "+"]] * 9}]),
    "the delay": ({"capture": True}, [{"view": VIEW}, {"do": [text("Settings")]}, *({"do": [text(which)]} for which in ("▴", "▴", "▾", "▾", "▾", "▴", "1 s", "0 s")), {"do": [text("▴")] * 31}, {"do": [text("30 s")]}]),
    "minimized": ({}, [{"view": {**VIEW, "notices": [{"text": "hm", "tone": "warning"}]}}, {"do": [text("Settings")]}, {"do": [text("Hide")]}, {"view": {"notices": [{"text": "no", "tone": "bad"}, {"text": "a", "tone": "info"}]}}, {"view": {"notices": [{"text": "a", "tone": "info"}]}},
                       {"do": [["drag", 0, 30, 40, False]]}, {"do": [["drag", 0, 30, 40, True]]}, {"do": [text("Show")]}, {"do": [text("Settings"), text("Hide all drawings")]}, {"do": [text("Hide all drawings")]}, {}]),
    "before play": ({"capture": True}, [{"view": {**VIEW, "before_play": True}}, {"do": [text("Show")]}, {"do": [text("Settings")]}, {"view": {"before_play": False}}, {"do": [text("Hide")]}, {"view": {"before_play": True}}, {"do": [text("Show")]}, {"do": [text("Settings")]}, {"view": {"before_play": False}}, {"do": [text("Show")]},
                                        {"do": [text("Settings")]}, {"view": {"before_play": True}}, {"do": [text("Show")]}, {"do": [text("Hide")]}, {"view": {"before_play": False}}]),
    "a capture": ({"capture": True, "file": '{"places": {}, "settings": {"capture_delay": 2}}'}, [{"view": VIEW}, {"do": [text("Settings")]}, {"do": [text("Capture")]}, {"later": 0.5}, {"later": 1.25}, {}, {"do": [text("Settings")]}, {"do": [text("Capture")]}, {"do": [text("Capture in 2")]}, {"do": [text("Settings"), text("Settings")]}, {"do": [text("Settings")]},
                      {"do": [text("Capture")]}, {"do": [text("Settings")]}, {"do": [text("Cancel capture")]}, {"do": [text("Capture")]}, {"do": [text("Hide")]}, {"later": 3}]),
    "a capture at once": ({"capture": True}, [{"view": VIEW}, {"do": [text("Settings")]}, {"do": [text("Capture")]}]),
    "dragged": ({}, [{"view": VIEW}, {"do": [["drag", 0, 0, 0, True]]}, {"do": [["drag", "One", 100, 50.5, False]]}, {"do": [["drag", "One", 0, 0, True]]}, {"do": [["drag", 0, 5000, 5000, True]]}, {"do": [text("Settings")]}, {"do": [["drag", "LeafPeek settings", 200, 1, True]]}, {"view": {"scale": 2, "picture": [2732, 1536]}}, {"do": [["drag", "Two", -100, -50, True]]},
                     {"view": {"scale": 1, "picture": [1366, 768]}}, {"view": {"picture": None}}, {"do": [["drag", "One", 3, 3, True]]}, {"view": {"picture": [1366, 768]}}]),
    "a card that scrolls": ({}, [{"view": {**VIEW, "plugins": [plugin("long", rows(60))]}}, {"do": [["press", "46 more ▾"]]}, {}, {"do": [text("Down")]}, {"do": [["wheel", 0, 0.5]]}, {"do": [["wheel", 0, 0.75]]}, {"do": [["wheel", 0, -2.5]]}, {"do": [["wheel", 0, 100]]}, {"do": [text("Down")]}, {"do": [text("Up")]}, {"view": {"plugins": [plugin("long", rows(40))]}},
                                 {"do": [text("Up")]}, {"do": [["wheel", 0, 0.75]]}, {"do": [text("Fewer ▴")]}, {"do": [["press", "26 more ▾"]]}, {"do": [["wheel", 0, 0.75]]}]),
    "too many cards": ({}, [{"view": {**VIEW, "picture": [800, 600], "status_bar": 540, "plugins": [plugin(f"p{n}", rows(12)) for n in range(9)]}}, {"later": 5}, {"do": [["press", "P8"]]}, {"later": 5}, {"do": [["press", "P8"]]}, {"later": 5}]),
    "plugins that are off, broken or hidden": ({}, [{"view": {**VIEW, "plugins": [plugin("off", [], on=False), plugin("broken", [], problem="it broke"), plugin("empty", []), plugin("fine")]}}, {"do": [text("Off")]}, {"do": [text("Broken")]}, {"do": [text("Start")]}, {"do": [text("Stop")]}, {"do": [text("Fine")]}, {"do": [text("Show on game")]}, {"do": [text("Fine")]}, *({"do": [["press", -number]]} for number in range(1, 24))]),
    "a little later": ({"icons": True, "local": True, "capture": True}, [{"view": {**VIEW, "plugins": [plugin("table", [TABLE])], "icons": {}}}, {"later": 0.97}, {"later": 0.03}, {"later": 57}, {"later": 1.9}, {"later": 0.1}, {"do": [text("Settings")]}, {"do": [text("Shut down")]}, {"later": 3.9, "do": [text("Click again to shut down")]}]),
    "a report for ten seconds": ({"local": True, "page": "x"}, [{"view": VIEW}, {"do": [text("Settings")]}, {"do": [text("Open web UI")]}, {"later": 1, "do": [["told", "it is not there"]]}, {"later": 9.75}, {"later": 0.25}]),
    "the delay of one second": ({"capture": True, "file": '{"places": {}, "settings": {"capture_delay": 1}}'}, [{"view": VIEW}, {"do": [text("Settings")]}, {"do": [text("Capture")]}, {"later": 0.97}, {"later": 0.03}, {"later": 1}]),
    "where the window opens": ({}, [{"view": VIEW}, {"do": [text("Settings")]}, {"do": [text("Settings")]}, {}, {"do": [["drag", 0, 200, 300, True]]}, {"do": [text("Settings")]}, {"do": [text("Hide")]}, {"do": [["drag", 0, -150, -100, True]]}, {"do": [text("Show")]}, {"do": [text("Settings")]}]),
    "dragged a little": ({}, [{"view": VIEW}, {"do": [["drag", "One", 5, 0, True]]}, {"do": [["drag", "Two", 0, 5, True]]}, {"do": [["drag", 0, 30, 0, False], ["drag", 0, 0, 0, True]]}]),
    "a long card folded": ({}, [{"view": {**VIEW, "plugins": [plugin("long", rows(60))]}}, {"do": [["press", "46 more ▾"]]}, {"later": 4}, {"do": [text("Long")]}, {"later": 4}, {"do": [text("Long")]}, {"do": [["wheel", 0, 1]]}, {"do": [["wheel", 0, 0.97]]}]),
    "told by one with a problem": ({}, [{"view": {**VIEW, "plugins": [plugin("one"), plugin("two", rows(3), **more)], "now": [unread("the map", told_by=[{"plugin": "two", "at": [[0]]}])]}} for more in ({"problem": "it broke"}, {"on": False}, {})]),
    "groups": ({"file": '{"places": {}, "settings": {"groups": {"one": {"names": true, "gone": false}}, "shown": {"two": false}}, "folded": ["one"]}'},
               [{"view": {**VIEW, "plugins": [plugin("one", [{**ROW, "when": {"deals": True}}, *rows(1, when={"names": True}), *rows(1, when={"names": False}), *rows(2)], groups=GROUPS, shapes=[{**BOX, "when": {"names": False}}, LABEL]), plugin("two")]}}, {"do": [text("One")]}, {"do": [text("Two")]}, *({"do": [["press", -number]]} for number in range(10, 24))]),
    "what was chosen earlier": ({"file": '{"places": {}, "text_size": 1.25, "capture_delay": 40}'}, [{"view": {**VIEW, "earlier": {"core": {"text_size": 2, "capture_delay": 3}, "one": {"shown": False}, "two": {"show_deals": True}}}}, {}]),
    "a damaged file": ({"file": "{"}, [{"view": VIEW}, {"later": 9.5}, {"later": 1}]),
    "a file with wrong values": ({"file": '{"places": {"1366x768": {"one": [600, 300], "": [900, 5]}}, "folded": 7, "settings": {"text_size": 9, "x": 1}}'}, [{"view": VIEW}, {"do": [text("Two")]}]),
    "kept nowhere": ({"unkept": True}, [{"view": VIEW}, {"do": [text("One")]}]),
    "opened": ({"local": True, "page": "x"}, [{"view": VIEW}, {"do": [text("Settings")]}, *({"do": [["press", which]]} for which in ("Configure", "Open logs", "Report issue", "Open web UI")), {"do": [["told", "it is not there"]]}, {"later": 5, "do": [["told", "again"], ["told", "it is not there"]]}, {"later": 6}, {"later": 5}]),
    "notices": ({}, [{"view": {**VIEW, "notices": [{"text": f"notice {n}", "tone": tone} for n, tone in enumerate(["info", "warning", "bad", "info", "info"])]}, "notices": [["", "bad"], ["own", "bad"], ["odd", "warning"], ["i", "info"]]}, {"do": [["press", "5 more in Settings"]]}, {"do": [["press", "5 more in Settings"]]}]),
    "what does not read": ({}, [{"view": {**VIEW, "now": [unread("the map")]}}, {"view": {"now": [unread("the map"), unread("the bar", do="move it")]}},
                                *({"view": {"now": [unread("the map", told_by=by)]}} for by in ([{"plugin": "two", "at": [[0], [1, 2]]}], [{"plugin": "two", "at": [[0], [7]]}], [{"plugin": "two", "at": []}], [{"plugin": "none", "at": [[0]]}], [{"plugin": "two", "at": [[True]]}], [{"plugin": "two", "at": [3]}], [3, {"plugin": 7}], 7)),
                                {"view": {"now": [unread("the map", told_by=[{"plugin": "two", "at": [[0]]}])]}, "do": [text("Two")]}, {}]),
    "icons": ({"icons": True}, [{"view": {**VIEW, "plugins": [plugin("table", [TABLE])], "icons": {}}}, {}, {"later": 30, "view": {"icons": {"1": "a", "2": "a", "5": "a"}}}, {"later": 30}, {"view": {"icons": {"1": "b", "2": None}}}, {"view": {"icons": None}}, {"view": {"icons": {}}}]),
    "icons that nobody has": ({}, [{"view": {**VIEW, "plugins": [plugin("table", [TABLE])], "icons": {"1": "a"}}}]),
    "the mouse over what is dimmed": ({}, [{"view": VIEW}, {"later": 1, "view": {"areas": {"descriptions": [0, 0, 1366, 700]}}}, {"later": 1}, {"pointer": [20, 130]}, {"pointer": [200, 12]}, {"pointer": None}]),
    "many buttons": ({}, [{"view": {**VIEW, "plugins": [plugin(f"p{n}", [ROW] * 12) for n in range(4)]}}, {"later": 1}]),
}


def cases() -> Iterator[tuple[str, str, dict[str, Any]]]:
    for name, (options, steps) in SCREENS.items():
        yield "screen", name, {"options": options, "steps": steps}


def random_plugin(chance: random.Random, name: str) -> dict[str, Any]:
    found = plugin(name, [made.part(chance) for _ in range(chance.choice([0, 1, 3, 8, 30]))])
    for part in found["panel"]:
        made.maybe(chance, part, 0.2, when=lambda: {chance.choice(["deals", "names", "none"]): chance.random() < 0.5})
    found["shapes"] = [{**one, "x": chance.randrange(1400), "y": chance.randrange(800)} for one in chance.choices([BOX, LABEL], k=chance.randrange(4))]
    made.maybe(chance, found, 0.3, groups=GROUPS, short_title=lambda: made.words(chance, 2))
    made.maybe(chance, found, 0.1, on=False, problem="it broke")
    return found


def random_step(chance: random.Random, names: list[str]) -> dict[str, Any]:
    step: dict[str, Any] = {"later": chance.choice([0.25, 0.25, 0.5, 1, 4, 11, 61]), "do": []}
    for _ in range(chance.randrange(4)):
        which = chance.choice([chance.randrange(60), "Settings", "Settings", "Show", "Capture", *(name.title() for name in names)])
        step["do"].append(chance.choice([["press", which]] * 6 + [["drag", chance.randrange(9), chance.randrange(-400, 400), chance.randrange(-300, 300), chance.random() < 0.7]] * 2 + [["wheel", chance.randrange(3), chance.choice([-3, -0.4, 0.4, 1, 7.5])], ["told", "a report"]]))
    view: dict[str, Any] = {}
    made.maybe(chance, view, 0.15, plugins=lambda: [random_plugin(chance, name) for name in names], before_play=lambda: chance.random() < 0.4, minimap_right=lambda: chance.choice([None, 120, 240.5, 400]),
               minimap_bottom=lambda: chance.choice([None, 90, 260]), status_bar=lambda: chance.choice([None, 700, 560]), text_size=lambda: chance.choice([None, 1.0]), icons=lambda: chance.choice([None, {}, {str(n): "v" for n in range(1, 5000, 3)}]),
               notices=lambda: [{"text": made.words(chance, 9), "tone": chance.choice(["bad", "warning", "info"])} for _ in range(chance.randrange(5))],
               areas=lambda: {name: [chance.randrange(1200), chance.randrange(600), chance.randrange(10, 400), chance.randrange(10, 300)] for name in chance.sample(["minimap", "shop", "descriptions", "exp_text"], chance.randrange(4))},
               now=lambda: [unread(made.words(chance, 2), do=chance.choice([None, "it"]), told_by=[{"plugin": chance.choice(names), "at": [[chance.randrange(4)]]}]) for _ in range(chance.randrange(3))])
    if chance.random() < 0.1:
        scale = chance.choice([1, 1, 2, 1.5])
        view |= {"scale": scale, "picture": [int(1366 * scale), int(768 * scale)]}
    if view:
        step["view"] = view
    if chance.random() < 0.2:
        step["pointer"] = chance.choice([None, [chance.randrange(1366), chance.randrange(768)]])
    return step


def random_cases(count: int, seed: int = 5) -> Iterator[tuple[str, str, dict[str, Any]]]:
    chance = random.Random(seed)
    names = ["one", "two", "three"]
    for number in range(count):
        options = {name: True for name in ("capture", "local", "icons") if chance.random() < 0.5}
        first = {"view": {**VIEW, "plugins": [random_plugin(chance, name) for name in names]}}
        yield "screen", f"random {number}", {"options": options, "steps": [first, *(random_step(chance, names) for _ in range(chance.randrange(5, 25)))]}
