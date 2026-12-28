"""The cases of rust/books/ground.jsonl: those of tests/ui_parts, every field of every part and shape with odd values in it, and some at each limit."""

from __future__ import annotations

import copy
import json
import random
from collections.abc import Iterator
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

SHARED = Path(__file__).resolve().parents[1] / "tests" / "ui_parts"
BIGGEST = 2**53 - 1
EARLIEST, LATEST = -62_135_596_800, 253_402_300_799
Case = tuple[str, str, dict[str, Any]]

ODD: list[Any] = [
    None, True, False, 0, 1, -1, 2, 3, 4, 1.0, 2.0, 1.5, -0.0, -0.5, BIGGEST, BIGGEST + 1, -BIGGEST - 1, float(2**53), 10**30, float("inf"), float("nan"), 20_000, 20_001, 20_000.5,
    EARLIEST, EARLIEST - 1, LATEST, LATEST + 0.5, "", "x", "good", "info", "purple", "up", "dots", "chip", "age", "price", "#ff5050", "#FFFFFF", "#12345g", "#ff5050\n", "\ud83d", "a\udc00b",
    "é" * 40, "é" * 41, "a" * 500, "a" * 501, [], [1, 2], [2, 1], [1, 2, 3], [[1, 2]], [None], ["x"], [{}], {}, {"x": 1}, {"text": "x"}, {"type": "notice", "text": "x"},
]
CELL = {"text": "t", "decimals": 1, "unit": "u", "note": "n", "tone": "good", "strength": 2, "mark": "up", "chip": True, "hint": "h", "item": 5}
VALUES = [
    {"number": 1.5, "decimals": 2, "unit": "u"}, {"price": 744000, "approx": True, "note": "n"}, {"price_range": [1, 2.5], "approx": False}, {"time": 1765807392, "time_form": "age"},
    {"button": {"text": "Go", "id": "go"}, "item": "Red Potion"}, {"spark": [1, 2, 3.5], "hint": "h"}, {"text": "t", "item": 4000011, "tone": "bad", "strength": 0, "mark": "down", "chip": True},
]
PARTS = [
    {"type": "row", "pieces": [{"text": "a"}, {"button": "Go", "id": "go"}], "mono": True, "wrap": True, "mark": "up", "tone": "bad"},
    {"parts": [{"text": "a"}, {"button": "Go", "id": "go"}], "colour": "#ff5050"},
    {"type": "pairs", "pairs": [{"label": "l", "value": "v"}, {"label": "m", "value": {"number": 3}}], "tone": "info"},
    {"type": "stat", "label": "l", "value": {"number": 3, "unit": "u"}, "tone": "good"},
    {"type": "progress", "label": "l", "fraction": 0.5, "text": "t", "tone": "warning"},
    {"type": "notice", "text": "t", "tone": "unknown"},
    {"type": "table", "title": "t", "columns": ["A", "B"], "rows": [{"cells": ["x", {"price": 5}], "id": "r", "detail": [{"type": "notice", "text": "d"}], "tone": "good"}, {"cells": ["y", "z"]}],
     "sort": {"column": 1, "descending": True}, "empty": "e", "id": "p", "total": 5, "offset": 3, "tone": "neutral"},
    {"type": "section", "title": "s", "parts": [{"type": "section", "title": "in", "parts": [{"type": "table", "columns": ["A"], "rows": [{"cells": [{"text": "x", "item": 7}]}]}]}], "folded": True},
    {"type": "chart", "title": "t", "kind": "price", "unit": "u", "series": [{"name": "s", "points": [[1, 2], [2, 3.5]], "style": "dots", "tone": "good", "mark": "down"}],
     "band": {"name": "b", "points": [[1, 2, 3]]}, "references": [{"name": "r", "value": 2, "tone": "info"}], "ranges": [{"text": "1 h", "seconds": 3600}, {"text": "All", "seconds": None}],
     "range": 1, "end": 5, "empty": "e", "clip": {"low": 1, "high": 9}, "tone": "good"},
    {"type": "chips", "choices": [{"id": "a", "text": "A", "count": 3}, {"id": "b", "text": "B"}], "chosen": "a", "tone": "good"},
    {"type": "input", "id": "i", "button": "Search", "placeholder": "p", "value": "v", "tone": "good"},
    *({"type": "table", "columns": ["A"], "rows": [{"cells": [value]}]} for value in (CELL, *VALUES)),
    *({"type": "stat", "label": "l", "value": value} for value in VALUES[:4]),
]
SHAPES = [
    {"shape": "outline", "x": 1, "y": 2.5, "width": 3, "height": 4, "tone": "bad", "thickness": 2},
    {"shape": "outline", "x": 1, "y": 2, "width": 3, "height": 4, "colour": "#123456"},
    {"shape": "label", "x": 1, "y": 2, "text": "t", "tone": "good", "strength": 1, "mark": "up", "style": "chip", "size": 14, "anchor": "top-right"},
    {"shape": "label", "x": 1, "y": 2, "text": "t", "style": "chip", "colour": "#123456", "background": "#654321"},
    {"shape": "line", "x1": 1, "y1": 2, "x2": 3, "y2": 4, "tone": "info", "thickness": 2},
    {"shape": "line", "x1": 1, "y1": 2, "x2": 3, "y2": 4, "colour": "#FF5050"},
    {"shape": "line", "x1": 1, "y1": 2, "x2": 3, "y2": 4},
    {"shape": "box", "x": 1, "y": 2, "width": 3, "height": 4, "colour": "#ffffff"},
    {"shape": "text", "x": 1, "y": 2, "text": "t", "colour": "#60c0ff", "size": 14, "right": True, "background": None},
    {"shape": "text", "x": 1, "y": 2, "text": "t", "colour": "#60c0ff", "background": "#101010"},
]
EXPLAINS = [{"at": 0, "of": [["shop", "price", "unread"], ["shop", "price", "unread", {"row": 3, "name": "x"}]]}, {"at": 2, "of": [["a", "b", "c"]]}, {"at": 0, "of": []}]
GROUPS = ["names", "markers"]


def paths(what: Any, before: tuple[Any, ...] = ()) -> Iterator[tuple[Any, ...]]:
    """The way to each thing inside this one, itself first."""
    yield before
    for key, one in what.items() if isinstance(what, dict) else enumerate(what) if isinstance(what, list) else ():
        yield from paths(one, (*before, key))


def with_change(what: Any, path: tuple[Any, ...], value: Any = None, *, drop: bool = False) -> Any:
    """A copy with this value at the end of the path, or with what was there left out."""
    if not path:
        return value
    what = copy.deepcopy(what)
    holder = what
    for key in path[:-1]:
        holder = holder[key]
    if drop:
        del holder[path[-1]]
    else:
        holder[path[-1]] = copy.deepcopy(value)
    return what


def shared(name: str) -> Any:
    return json.loads((SHARED / f"{name}.json").read_text(encoding="utf-8"))


def of_messages() -> Iterator[Case]:
    for book in ("valid", "refused"):
        for case in shared(book)["cases"]:
            name, message = f"{book}: {case['name']}", case["message"]
            if not isinstance(message, dict) or len(json.dumps(message)) > 20_000:  # a limit of the whole drawing, which the host counts
                continue
            for shape in message["shapes"] if isinstance(message.get("shapes"), list) else []:
                yield "check_shape", name, {"shape": shape, "groups": GROUPS}
            yield "check_panel", name, {"panel": message.get("panel"), "groups": GROUPS}
            for called in ("web_panel", "overview"):
                if message.get(called) is not None:
                    yield "check_panel", name, {"panel": message[called], "called": called.replace("_", " ")}
            if message.get("explains") is not None:
                yield "check_explains", name, {"given": message["explains"], "parts": 2}


def ask(what: Any, function: str) -> dict[str, Any]:
    return {"check_panel": {"panel": [what], "groups": GROUPS}, "check_shape": {"shape": what, "groups": GROUPS}, "check_explains": {"given": what, "parts": 3},
            "read": {"plugin": {"shapes" if isinstance(what, dict) and {"shape", "x", "x1"} & what.keys() else "panel": [what]}, "chosen": {}}}[function]


def with_odd() -> Iterator[Case]:
    """Each field of each part left out once, and with some of the odd values; which ones goes round, so that each odd value stands in many fields."""
    turn = 0
    for function, all_of in (("check_panel", PARTS), ("check_shape", SHAPES), ("check_explains", [EXPLAINS]), ("read", [*PARTS, *SHAPES])):
        for number, one in enumerate(all_of):
            yield function, f"{number} whole", ask(one, function)
            for path in list(paths(one))[1:]:
                yield function, f"{number} without {path}", ask(with_change(one, path, drop=True), function)
                for _ in range(2):
                    turn += 7
                    yield function, f"{number} odd {path}", ask(with_change(one, path, ODD[turn % len(ODD)]), function)
            if isinstance(one, dict):
                for extra in ("colour", "when", "item", "strength", "background", "size", "MARKER"):
                    if extra not in one:
                        turn += 7
                        yield function, f"{number} with {extra}", ask(one | {extra: ODD[turn % len(ODD)]}, function)


def at_limits() -> Iterator[Case]:
    for number, one in enumerate([*PARTS, "x", 5, None, [], {"id": "x", "chosen": ["y"], "other": ["y", {"id": 5}]}]):
        yield "with_texts", str(number), {"entry": one}
    notice = {"type": "notice", "text": "x"}

    def panel(name: str, *parts: Any, called: str = "panel", groups: list[str] | None = None) -> Case:
        return "check_panel", name, {"panel": list(parts), "called": called, "groups": groups}

    def value(name: str, **fields: Any) -> Case:
        return panel(name, {"type": "table", "columns": ["A"], "rows": [{"cells": [fields]}]})

    for given in (None, {}, "x", 5, [notice, None]):
        yield "check_panel", "no list, or not of parts", {"panel": given}
    for tone in ("good", "bad", "warning", "unknown", "remembered", "info", "neutral"):
        yield panel(f"tone {tone}", notice | {"tone": tone}, called="overview")
        yield value(f"strength with {tone}", text="x", tone=tone, strength=3)
    for colour in ("#ff5050", "#ffe060", "#ffffff", "#00ff00", "#40ff80", "#60d060", "#60c0ff", "#e080ff", "#c0c0c0", "#C0C0C0", "#123456", "123456", "#1234567", "#12345é"):
        yield panel(f"today's row in {colour}", {"parts": [], "colour": colour})
        yield "check_shape", f"today's line in {colour}", {"shape": {"shape": "line", "x1": 0, "y1": 0, "x2": 1, "y2": 1, "colour": colour}}
        yield "check_shape", f"today's text in {colour}", {"shape": {"shape": "text", "x": 0, "y": 0, "text": "x", "colour": colour}}
    for depth in (1, 2, 3, 4):
        part: Any = notice
        for _ in range(depth):
            part = {"type": "section", "title": "s", "parts": [part, {"parts": [{"text": "today's"}], "colour": "#ff5050"}]}
        yield panel(f"sections {depth} deep", part)
        yield "read", f"sections {depth} deep", {"plugin": {"panel": [part]}, "chosen": {}}
        yield panel(f"a detail {depth} deep", {"type": "table", "columns": ["A"], "rows": [{"cells": ["x"], "detail": [part]}]})
        yield "read", f"a detail {depth} deep", {"plugin": {"panel": [{"type": "table", "columns": ["A"], "rows": [{"cells": ["x"], "detail": [part]}]}]}, "chosen": {}}
    for count in (0, 1, 12, 13):
        table = {"type": "table", "columns": ["A"] * count, "rows": [{"cells": ["x"] * count}, {"cells": ["x"] * (count + 1)}][:1 + (count == 1)]}
        yield panel(f"{count} columns", table)
        yield "read", f"{count} columns", {"plugin": {"panel": [table]}, "chosen": {}}
    for count in (0, 1, 2, 200, 201):
        yield value(f"a spark of {count}", spark=[1] * count)
        yield "read", f"a spark of {count}", {"plugin": {"panel": [{"type": "stat", "label": "l", "value": {"spark": [1] * count}}]}, "chosen": {}}
    for total, offset in ((2, 0), (1, 0), (5, 3), (5, 4), (0, 0), (-1, 0), (5, -1), (BIGGEST, BIGGEST - 2), (5.0, 0), (True, 0)):
        table = {"type": "table", "columns": ["A"], "rows": [{"cells": ["x"]}, {"cells": ["y"]}], "id": "t", "total": total, "offset": offset}
        yield panel(f"rows from {offset} of {total}", table)
        yield "read", f"rows from {offset} of {total}", {"plugin": {"panel": [table]}, "chosen": {}}
    for column in (-1, 0, 1, 2, 1.0, True):
        table = {"type": "table", "columns": ["A", "B"], "rows": [], "sort": {"column": column}}
        yield panel(f"sorted by {column}", table)
        yield "read", f"sorted by {column}", {"plugin": {"panel": [table]}, "chosen": {}}
    for low_high in ([0, 0], [-1, 5], [5, 4], [5], [1, 2, 3], [0.5, 0.5], [1, "x"]):
        yield value(f"prices {low_high}", price_range=low_high)
        yield "read", f"prices {low_high}", {"plugin": {"panel": [{"type": "stat", "label": "l", "value": {"price_range": low_high}}]}, "chosen": {}}
    for item in (1, 0, -5, BIGGEST, BIGGEST + 1, 5_000_001, "Red Potion", "nothing of that name", "", 1.0, True, None):
        yield value(f"the item {item}", text="x", item=item)
        yield "read", f"the item {item}", {"plugin": {"panel": [{"type": "stat", "label": "l", "value": {"text": "x", "item": item}}]}, "chosen": {}}
    yield value("an item beside a price", price=5, item=5)
    yield value("an item beside a button", button={"text": "Go", "id": "go"}, item=5)
    for time in (EARLIEST, EARLIEST - 1, LATEST, LATEST + 1, LATEST + 0.5):
        yield value(f"the time {time}", time=time)
        yield "read", f"the time {time}", {"plugin": {"panel": [{"type": "stat", "label": "l", "value": {"time": time}}]}, "chosen": {}}
    for ranges, chosen in ((0, 0), (0, 1), (2, 1), (2, 2), (2, -1)):
        chart = {"type": "chart", "series": [], "ranges": [{"text": "a", "seconds": 5}] * ranges, "range": chosen}
        yield panel(f"range {chosen} of {ranges}", chart)
        yield "read", f"range {chosen} of {ranges}", {"plugin": {"panel": [chart]}, "chosen": {}}
    for seconds in (0, -1, 0.001, None, "x"):
        yield panel(f"a range of {seconds}", {"type": "chart", "series": [], "ranges": [{"text": "a", "seconds": seconds}]})
    for clip in ({}, {"low": 1}, {"high": 1}, {"low": 1, "high": 1}, {"low": 2, "high": 1}, {"low": None}, []):
        chart = {"type": "chart", "series": [], "clip": clip}
        yield panel(f"clip {clip}", chart)
        yield "read", f"clip {clip}", {"plugin": {"panel": [chart]}, "chosen": {}}
    for points in ([[1, 2, 2]], [[1, 3, 2]], [[1, 2]], [[1, 2, 3, 4]], "x"):
        chart = {"type": "chart", "series": [], "band": {"name": "b", "points": points}}
        yield panel(f"the band {points}", chart)
        yield "read", f"the band {points}", {"plugin": {"panel": [chart]}, "chosen": {}}
    for thickness in (1, 2, 1.0, 2.0, 0, 3, 1.5, True, "1", None):
        for function in ("check_shape", "read"):
            yield function, f"thickness {thickness}", ask({"shape": "outline", "x": 0, "y": 0, "width": 1, "height": 1, "thickness": thickness}, function)
    for size in (0, -1, 0.5, 20_000, 20_001):
        for function in ("check_shape", "read"):
            yield function, f"size {size}", ask({"shape": "label", "x": 20_000, "y": -20_000, "text": "x", "size": size}, function)
    for when in ({"names": True}, {"names": False, "markers": True}, {}, [], None, {"other": True}, {"names": 1}, {"names": None}):
        one = notice | {"when": when}
        yield panel(f"when {when}", one, groups=GROUPS)
        yield panel(f"when {when}, and no groups", one)
        yield "check_shape", f"when {when}", {"shape": SHAPES[0] | {"when": when}, "groups": GROUPS}
        for chosen in ({}, {"names": False}, {"names": True, "markers": False}, {"other": False}):
            plugin = {"panel": [one], "shapes": [SHAPES[0] | {"when": when}], "groups": [{"name": "names", "shown": True}, {"name": "markers", "description": "m", "shown": False}]}
            yield "read", f"when {when}, chosen {chosen}", {"plugin": plugin, "chosen": chosen}
    groups = [{"name": "a"}, {"name": "b", "shown": False}, {"name": "a", "shown": False, "description": "again"}, {"name": 5}, "x", {"name": "c", "shown": 1, "description": 7}]
    for plugin in (None, [], "x", {}, {"panel": None, "web_panel": None, "overview": {}, "shapes": {}}, {"panel": [], "web_panel": [], "overview": [], "shapes": []}, {"groups": groups},
                   {"web_panel": [notice | {"when": {"b": True}}], "overview": [notice | {"when": {"b": True}}], "groups": groups}, {"groups": {}}):
        yield "read", "of a plugin", {"plugin": plugin, "chosen": {}}
    for at in (-1, 0, 2, 3, 1.0, True):
        yield "check_explains", f"at {at}", {"given": [{"at": at, "of": [["a", "b", "c"]]}], "parts": 3}
    for of in ([], [[]], [["a", "b"]], [["a", "b", "c", {}, 5]], [["a", "b", "c", {}]], [["a", "b", 5]], [["a", "b", "c", {"x": 1.5}]], [["a", "b", "c", {"x": True}]], [["a", "b", "c", {"x": 10**30}]],
               [["a", "b", "c", {"x": "\ud83d"}]], [["a", "b", "c"], ["a", "b", "c"]], [["a", "b", "c", {"x": 1, "y": 2}], ["a", "b", "c", {"y": 2, "x": 1}]], "abc"):
        yield "check_explains", f"of {of}", {"given": [{"at": 0, "of": of}], "parts": 1}


def formats() -> Iterator[Case]:
    given = shared("formats")
    found = [*(one["number"] for one in given["numbers"]), *(one["price"] for one in given["prices"]), 0.05, 0.005, 0.0005, 0.00049, 9.995, 99.95, 999.4999, 999.5, 1004.999, 9994.9, 9995, 9999.5, 99.5e3, 99949, 99949.5,
             999_499_999, 999_500_000, 999_499_999_999, 999_500_000_000, 1e-7, 5e-324, -0.0, -1e-7, -999.5, -1235, -1_235_000.5, BIGGEST, -BIGGEST, 9007199254740990.5, 123456789012.345, 0.1 + 0.2, 1e15, 1e16, 4503599627370497.5, 878248504348782.25, 878248504348782.75, -87786084037479.125]
    for number in found:
        yield "numbers", str(number), {"number": number}
    moments = [*(one["seconds"] for one in given["ages"]), *(one["time"] for one in given["clocks"]), -1, -0.5, -86_400, -86_401, 951_782_399, 951_782_400, 951_868_800, 951_868_799, 4_107_542_399, 4_107_542_400,
               -2_203_891_200, -2_203_891_201, EARLIEST + 86_399, EARLIEST + 86_400, LATEST - 86_400, LATEST - 86_399, 1_765_807_439.999, 59.999, 119.5, 172_799, -62_162_208_000 + 366 * 86_400]
    for time in moments:
        for ahead in (900, 50_400, -43_200, 20_700):
            yield "times", f"{time}, {ahead} ahead", {"time": time, "ahead": ahead}


# ----------------------------------------------------------------------------------------------------------------------------------------------- the kit


def make(what: str, /, **fields: Any) -> dict[str, Any]:
    return {"make": what, **fields}


def button(text: str = "Go", action: str = "go", key: str | None = None) -> dict[str, Any]:
    return make("Button", text=text, action=action, id=key)


UNREAD = {"reader": "player_shop", "part": "price", "code": "unread", "facts": {"why": "x", "row": 3}, "place": [1, 2.5, 3, 4]}
KIT_PARTS = [
    make("Row", parts=["a", button()]), make("Row", parts=["a"], colour="#ff5050"), make("Row", parts=["a", button(key="other")], tone="good", mark="none"), make("Row", parts=["a"], mono=True),
    make("Row", parts=["a"], colour="#ff5050", mono=True), make("Row", parts=["a"], wrap=True), make("Row", parts=[], tone="", mark=""), make("Row", parts=[]),
    make("Row", parts=["a"], mono=True, wrap=True, mark="up", tone="info"),
    make("Pairs", pairs=[["a", "x"], ["b", 2], ["c", 2.5], ["d", make("Cell", button=button())]], tone="info"),
    make("Stat", label="l", value=make("Cell", number=12, unit="today"), tone="good"), make("Stat", label="l", value="x"), make("Stat", label="l", value=5.0),
    make("Stat", label="l", value=make("Cell", button=button(), note="n")),
    make("Progress", label="l", fraction=None), make("Progress", label="l", fraction=0.5, text="t", tone="bad"), make("Notice", text="t"), make("Notice", text="t", tone="warning"),
    make("Table", columns=["A", "B"], rows=[make("TableRow", cells=["x", make("Cell", text="Red Potion", item="Red Potion")], id="r", detail=[make("Notice", text="d")], tone="good", action="row"),
                                            make("TableRow", cells=[5, make("Cell", button=button("Leaf", "leaf"), item=4000011)])],
         title="t", sort=1, descending=True, empty="e", id="p", total=5, offset=3, page="page", tone="neutral"),
    make("Table", columns=["A"], rows=[], sort=0), make("Table", columns=["A"], rows=[make("TableRow", cells=["x"], id="r")], descending=True),
    make("Section", title="s", parts=[make("Section", title="in", parts=[make("Row", parts=[button()])])], folded=True, tone="info"),
    make("Chart", series=[make("Series", name="s", points=[[1, 2], [2.5, 3]], style="dots", tone="good", mark="down")], title="t", kind="price", unit="u", band=make("Band", name="b", points=[[1, 2, 3]]),
         references=[make("Reference", name="r", value=2, tone="info")], ranges=[make("TimeRange", text="1 h", seconds=3600), make("TimeRange", text="All", seconds=None)], range=1, end=5.5, empty="e",
         clip=[None, 5], tone="good"),
    make("Chart", series=[], clip=[1, None]), make("Chart", series=[], clip=[None, None], range=0),
    make("Chips", choices=[make("Choice", id="a", text="A", count=3), make("Choice", id="b", text="B")], chosen="a", action="choose", tone="good"), make("Chips", choices=[make("Choice", id="a", text="A")]),
    make("Input", id="i", button="Search", action="typed", placeholder="p", value="v", tone="good"), make("Input", id="i", button="Search", action="typed"),
    *(make("Table", columns=["A"], rows=[make("TableRow", cells=[cell])]) for cell in (
        make("Cell", text="t", unit="u", note="n", tone="bad", strength=0, mark="up", chip=True, hint="h"), make("Cell", number=1.5, decimals=2), make("Cell", number=0, decimals=0),
        make("Cell", price=744000, approx=True), make("Cell", price_range=[1, 2.5]), make("Cell", time=1765807392.5, time_form="age"), make("Cell", spark=[1, 2, 3.5]), make("Cell", text="", spark=[1, 2]))),
]
KIT_SHAPES = [
    make("Outline", x=1, y=2.5, width=3, height=4), make("Outline", x=1, y=2, width=3, height=4, tone="bad", thickness=2), make("Outline", x=1, y=2, width=3, height=4, colour="#123456"),
    make("Label", x=1, y=2, text="x"), make("Label", x=1, y=2, text="x", tone="good", strength=1, mark="up", style="chip", size=14, anchor="top-right"),
    make("Label", x=1, y=2, text="x", style="chip", colour="#123456", background="#654321", size=12.0), make("Line", x1=1, y1=2, x2=3, y2=4), make("Line", x1=1, y1=2, x2=3, y2=4, colour="#123456"),
    make("Line", x1=1, y1=2, x2=3, y2=4, tone="info", thickness=2), make("Box", x=1, y=2, width=3, height=4), make("Box", x=1, y=2, width=3, height=4, colour="#ff5050"),
    make("Text", x=1, y=2.5, text="x"), make("Text", x=1, y=2, text="x", colour="#ff5050", size=14, right=True, background="#101010"),
]
KIT_WRONG = [
    make("Notice", text="x", tone="purple"), make("Stat", label="a", value=2**53), make("Stat", label="a", value=make("Cell", text="x", item=5)), make("Stat", label="a", value=make("Cell")),
    make("Stat", label="a", value=make("Cell", price_range=[5, 3])), make("Stat", label="a", value=make("Cell", text="a", number=1)), make("Outline", x=1, y=2, width=3, height=4, tone="good", colour="#ffffff"),
    make("Label", x=1, y=2, text="x", mark="sideways"), make("Label", x=20_001, y=2, text="x"), make("Label", x=1, y=2, text="x", background="#123456"), make("Box", x=1, y=2, width=3, height=4, colour="red's"),
    make("Text", x=1, y=2, text="x", background="\"red\""), make("Text", x=1, y=2, text="x", colour="a\nb\\"), make("Progress", label="a", fraction=1.5),
    make("Table", columns=["A", "B"], rows=[make("TableRow", cells=["only one"])]), make("Table", columns=[], rows=[]), make("Table", columns=["A"], rows=[make("TableRow", cells=["x"], action="row")]),
    make("Table", columns=["A"], rows=[], page="page"), make("Table", columns=["A"], rows=[], id="t"), make("Table", columns=["A"], rows=[], id="t", total=5), make("Table", columns=["A"], rows=[make("TableRow", cells=[])]),
    make("Chart", series=[make("Series", name="s", points=[[1, float("nan")]])]), make("Chart", series=[], band=make("Band", name="b", points=[[1, 3, 2]])), make("Chart", series=[], range=1),
    make("Chart", series=[], references=[make("Reference", name="r", value=2**53)]), make("Chart", series=[], ranges=[make("TimeRange", text="x", seconds=0)]), make("Chart", series=[], clip=[2, 1]),
    make("Chips", choices=[make("Choice", id="a", text="A" * 41)]), make("Chips", choices=[make("Choice", id="a", text="A")], chosen="b"), make("Row", parts=["a"], colour="#ff5050", tone="bad"),
    make("Row", parts=["a"], colour="#ff5050", wrap=True), make("Row", parts=["a"], colour="#ff5050", mark="up"), make("Row", parts=["a"], tone="purple"), make("Row", parts=["x" * 501], tone="good"),
    make("Section", title="s", parts=[make("Section", title="s", parts=[make("Section", title="s", parts=[make("Section", title="s", parts=[])])])]), make("When", items=[], groups={}),
    make("Row", parts=[button(), button()]), make("Row", parts=[button("it's")], mono=True) | {"parts": [button("it's"), button("it's")]},
    make("Input", id="", button="x" * 41, action="typed"), make("Error", kind="ValueError", text="could not"), make("Error", kind="LookupError", text="x" * 600),
    make("Error", kind="ValueError", text="a word " * 69 + "/a/long/path/to/a/file" * 5), make("Error", kind="ValueError", text="w" * 487 + "\u3000C:\\a"), make("Error", kind="ValueError", text="/" * 600),
    make("Error", kind="ValueError", text="x" * 488), make("Error", kind="ValueError", text="x" * 489),
]
HELLO = {"type": "hello", "protocol": 1, "leafpeek": "9.9.9", "data_folder": "/data/x", "settings": {"b": 1, "a": [1.5, None]}}
STATE = {"type": "state", "time": 1.0, "values": {}, "areas": {}, "scale": 1, "text_size": 1.0}
FULL_STATE = {
    "type": "state", "time": 5, "values": {"level": {"value": 50, "read_at": 3.5, "visible": True}, "name": {"value": None, "read_at": 9, "visible": False}},
    "areas": {"shop": {"x": 1, "y": 2.5, "width": 3, "height": 4, "reason": "", "scale": 2}}, "scale": 2, "text_size": 1.25, "picture_time": 8, "new_picture_time": 7.5,
    "unread": [UNREAD, {"reader": "descriptions", "part": "stat", "code": "value_unread", "newer": 1}],
}


def click(key: str) -> dict[str, Any]:
    return {"type": "click", "id": key}


def kit_cases() -> Iterator[Case]:
    def case(name: str, draw: Any, *messages: Any, **more: Any) -> Case:
        return "plugin", name, {"messages": [HELLO, STATE, *messages], "draw": draw, **more}

    for number, part in enumerate([*KIT_PARTS, *KIT_SHAPES, *KIT_WRONG]):
        yield case(f"alone {number}", [part])
    for number, part in enumerate([*KIT_PARTS[::4], *(one for one in KIT_WRONG[::5] if one["make"] not in ("Outline", "Label", "Box", "Text", "When"))]):
        yield case(f"on the web {number}", [make("Notice", text="x")], web_panel=[part], overview=[part], data={"x": 1})
    everything = [*KIT_PARTS[2:3], *(part for part in KIT_PARTS if part["make"] in ("Table", "Chips", "Input"))]
    for key in ("other", "r", "leaf", "Leaf", "a", "b", "i", "p", "nobody"):
        for part in (everything[0], everything[1], make("Chips", choices=[make("Choice", id="a", text="A")], action="choose"), everything[-1]):
            yield case(f"{key} used", [part], click(key), {"type": "input", "id": key, "text": "typed é"}, {"type": "page", "id": key, "offset": 7})
    grouped = make("When", items=[make("Notice", text="x"), make("Outline", x=1, y=2, width=3, height=4), make("Explains", item=make("Notice", text="y"), of=[UNREAD])], groups={"names": True, "markers": False})
    yield case("groups", [make("Notice", text="first"), grouped, make("Row", parts=["last"])])
    for of in ([], [UNREAD], [UNREAD, UNREAD], [["a", "b", "c"], UNREAD, ["a", "b", "c"]], [UNREAD | {"reader": "other"}], [UNREAD | {"reader": "descriptions", "facts": {"need": "x", "stat": "y", "box": 1, "z": 2}}],
               [UNREAD | {"facts": {}}]):
        yield case(f"explains {of}", [make("Notice", text="x"), make("Explains", item=make("Row", parts=["y"]), of=of)])
    go, other = make("Row", parts=[button()]), make("Row", parts=[button(action="other")])
    chips, row = make("Chips", choices=[make("Choice", id="Go", text="A")], action="go"), make("Table", columns=["A"], rows=[make("TableRow", cells=["x"], id="Go")])
    lists = [go, other, chips, row, make("Input", id="Go", button="x", action="go"), make("Table", columns=["A"], rows=[], id="Go", total=0, offset=0, page="go"), make("Error", kind="ValueError", text="no")]
    for one, first in enumerate(lists):
        for two, second in enumerate(lists):
            yield case(f"{one} in the panel, {two} in the card", [first], click("Go"), overview=[second])
            yield case(f"{one} in the panel, {two} on the web", [first], click("Go"), web_panel=[second])
            yield case(f"{one} on the web, {two} in the card", [make("Notice", text="x")], click("Go"), web_panel=[first], overview=[second])
    still = make("Chips", choices=[make("Choice", id="Go", text="A")])
    yield case("a choice without an action in both", [still], click("Go"), overview=[still])
    yield case("two of one id in the card", [go], overview=[go, go])
    yield case("the data fails", [go], click("Go"), data=make("Error", kind="LookupError", text="no data"), web_panel=[other], overview=[go])
    yield case("the data", [], data={"a": [1, 2.0, None, "é"], "b": {}})
    yield "plugin", "before a state", {"messages": [HELLO, click("x"), {"type": "handed", "data": 5}, {"type": "input", "id": "x", "text": "y"}], "draw": [go]}
    yield "plugin", "an old host", {"messages": [{"type": "hello", "data_folder": "."}, STATE], "draw": []}
    event = {"kind": "exp_gained", "stint": 1, "time": 2, "sequence": 3, "data": {"amount": 5, "by": [1.5]}}
    messages = [HELLO, {"type": "event", "event": event}, FULL_STATE, {"type": "settings", "settings": {"a": 2}}, {"type": "handed", "data": {"b": [1]}}, {"type": "newer", "x": 1}, {"type": "goodbye"}]
    yield "plugin", "every message", {"messages": messages, "draw": [go]}
    yield "plugin", "no new picture", {"messages": [HELLO, {name: value for name, value in FULL_STATE.items() if name not in ("picture_time", "new_picture_time", "unread")}], "draw": []}
    for name in ("Ilona", "llona", "ilona", "", None, "Il"):
        for folded in ("llona", "Ilona", "", None):
            yield "same_name", f"{name} {folded}", {"name": name, "folded": folded}
    files = {"a.db": "1", "a.db-journal": "2", "b": "3", "c.tar.gz": "4", ".hidden": "5"}
    for path in (*files, "none.txt"):
        for there in ({}, {"a-damaged.db": "x", "b-damaged": "x"}, {"a-damaged.db-journal": "x", "a-damaged-2.db": "x", ".hidden-damaged/": ""}):
            for companions in ([], ["-journal", "-wal"]):
                yield "set_aside", f"{path} {list(there)} {companions}", {"files": files | there, "path": path, "companions": companions}


def values() -> Iterator[Case]:
    """Each kind of value that a reader gives, with something in every field and with as little as it can have."""
    stat = [make("Stat", name="Weapon Attack", total=5, added=-2), make("Stat", name="STR", total=1)]
    equipment = make("Equipment", type="One-Handed Sword", attack_speed="Fast", requirements=[["level", 10], ["str", 0]], jobs=["warrior", "thief"], stats=stat, enhancements=7)
    place = [1, -2, 3, 4]
    row = make("PlayerShopRow", name="Red Potion", id=2000000, category="use", count=3, per_bundle=100, price=5, sold=False, place=place)
    item = make("ShopItem", name="Leaf", price=5, count=2, id=4000011, place=place)
    of = {
        "Inventory": [make("Inventory", tab="use", slots=[make("Slot"), make("Slot", name="Leaf", count=3, id=4000011, place=place), make("Slot", empty=True), make("Slot", covered=True, could_be=["Blue Potion", "Red Potion"]),
                                                         make("Slot", covered=False)], mesos=5678), make("Inventory", tab=None, slots=[], mesos=None)],
        "PlayerShop": [make("PlayerShop", title="t é", seller="s", rows=[row, None, row | {"id": None, "category": None, "place": None, "sold": True}], first_row_visible=True, last_row_visible=False, scroll_position=9,
                            covered=[None, True, False], price_end_covered=[True, False, False], text_in_view=[False, True, True], own_open=True), make("PlayerShop", title=None, seller=None, rows=[])],
        "Shop": [make("Shop", stock=[item, None], own=[make("ShopItem", name="Apple", price=1)], own_tab="etc", buy_back=False, mesos=7, covered=[None, True, False]),
                 make("Shop", stock=[], own=[], own_tab=None, buy_back=None, mesos=None)],
        "Descriptions": [[make("Description", name="Sword", improved=3, gender="M", id=1302000, equipment=equipment, place=place, at_edge=True), make("Description", name="Leaf", gender="F",
                          equipment=equipment | {"attack_speed": None, "requirements": [], "jobs": [], "stats": []}), make("Description", name="x")], []],
        "EquipmentNumbers": [[make("EquipmentNumbers", stats=stat, enhancements=7, type="Cape", name="Cape", improved=1, gender="F", place=place, at_edge=True, mouse=[-5, 6]),
                              make("EquipmentNumbers", stats=None, enhancements=None, type=None, name=None, improved=None, gender=None, place=place, at_edge=False)]],
        "Gains": [[make("GainLine", kind="exp", amount=5), None, make("GainLine", kind="party_exp", amount=0, strength=0.25), make("GainLine", kind="mesos", amount=7, strength=0.1),
                   make("GainLine", kind="item", amount=2, item="Leaf", category="Etc", strength=0.0, drawn=True)]],
        "Map": [make("Map", id=100000000, name="Henesys", street="Victoria Road", region="Victoria Island", town=True)],
        "MapTitle": [make("MapTitle", street="a", name="b", ids=[1, 2])],
        "ChannelWindow": [make("ChannelWindow", server="Windia", channel=20)],
    }
    for kind, all_of in of.items():
        for number, one in enumerate(all_of):
            yield "value", f"{kind} {number}", {"kind": kind, "given": one}


def unknown_words() -> Iterator[Case]:
    """A word that this version of the kit does not know, in each place that has a set of them: a newer host can send one, and nothing else of the value may be lost for it."""
    for kind, what, field in (("Inventory", 0, "tab"), ("Shop", 0, "own_tab"), ("ChannelWindow", 0, "server")):
        given = [case for case in values() if case[2]["kind"] == kind][what][2]["given"]
        yield "value", f"{kind} with another {field}", {"kind": kind, "given": given | {field: "new word é"}}
    of = {name: arguments["given"] for _, name, arguments in values()}
    shop = of["PlayerShop 0"]
    yield "value", "PlayerShop with another category", {"kind": "PlayerShop", "given": shop | {"rows": [shop["rows"][0] | {"category": "Pets"}, *shop["rows"][1:]]}}
    for name, field in (("Gains", "kind"), ("Descriptions", "gender"), ("EquipmentNumbers", "gender")):
        lines = of[f"{name} 0"]
        yield "value", f"{name} with another {field}", {"kind": name, "given": [lines[0] | {field: "new"}, *lines[1:]]}
    area = {"x": 1, "y": 2, "width": 3, "height": 4, "reason": "a new reason", "scale": 3}
    state = STATE | {"values": {"new value": {"value": {"new": ["word"]}, "read_at": 1.0, "visible": True}}, "areas": {"new panel": area}, "unread": [{**UNREAD, "part": "new part", "code": "new code", "facts": {"new": "word"}}]}
    event = {"kind": "new_kind", "stint": 1, "time": 2.0, "sequence": 3, "data": {"new": "word"}}
    yield "plugin", "words of a newer host", {"messages": [HELLO, {"type": "event", "event": event}, state], "draw": [make("Notice", text="x")]}


def messages() -> Iterator[Case]:
    """What the host says to a plugin."""
    def one(name: str, kind: str, **given: Any) -> Case:
        return "message", name, {"kind": kind, **given}

    settings = {"b": 1, "a": 0.5, "text": "é", "on": True, "none": None, "list": [1, "x"]}
    hello = {"leafpeek": "0.3.0", "data_folder": "/x/y", "settings": settings, "tasks_folder": None, "pictures_from": None}
    yield one("hello", "hello", **hello)
    yield one("hello with tasks", "hello", **hello | {"settings": {}, "tasks_folder": "/tasks"})
    yield one("hello with tasks of a mac", "hello", **hello | {"tasks_folder": "/tasks", "pictures_from": "mac"})
    yield one("goodbye", "goodbye")
    yield one("click", "click", id="é \"x\"")
    yield one("input", "input", id="x", text="a\nb")
    yield one("page", "page", id="x", offset=20)
    yield one("handed", "handed", data={"b": [1, 2.0, None], "a": {}})
    yield one("settings", "settings", settings=settings)
    data = {"old": None, "new": "é", "truth": False, "whole": -3, "fraction": 0.1, "numbers": [1, 2], "counts": {"b": 2, "a": 1}, "values": {"exp": 5, "exp_percent": None}}
    yield one("event", "event", event={"kind": "value_changed", "stint": 2, "time": 12.0, "sequence": 7, "data": data, "frequent": True})
    yield one("event with nothing", "event", event={"kind": "stint_started", "stint": 1, "time": 0.25, "sequence": 0, "data": {}})
    empty = {"time": 1.0, "picture_time": None, "new_picture_time": None, "values": {}, "areas": {}, "scale": 1, "text_size": 1.0, "unread": []}
    yield one("state with nothing", "state", **empty)
    unread = [{"reader": "descriptions", "part": "stat", "code": "value_unread", "facts": [["line", 4], ["stat", "STR"]], "place": [1, 2, 3, 4]}, {"reader": "shop", "part": "row", "code": "covered", "facts": [], "place": None}]
    yield one("state", "state", **empty | {
        "picture_time": 0.75, "new_picture_time": 0.5, "values": {"level": [30, 0.75, True], "name": ["é", 0.5, False]}, "scale": 2, "text_size": 1.25,
        "areas": {"level_and_exp": [1, -2, 30, 40, "", 2, 1, 1], "a": [0, 0, 5, 6, "covered"]}, "unread": unread})


def at_bounds() -> Iterator[Case]:
    """Texts exactly as long as they may be and one letter longer, and numbers beside where they stop being taken."""
    def panel(name: str, part: dict[str, Any]) -> Case:
        return "check_panel", name, {"panel": [part]}

    def shown(name: str, part: dict[str, Any]) -> Case:
        return "read", name, {"plugin": {"panel": [part]}, "chosen": {}}

    for length in (40, 41):
        text = "x" * length
        yield panel(f"a button of {length} letters", {"type": "row", "pieces": [{"button": text, "id": "b"}]})
        yield panel(f"a cell's button of {length} letters", {"type": "stat", "label": "l", "value": {"button": {"id": "b", "text": text}}})
        yield panel(f"an input's button of {length} letters", {"type": "input", "id": "i", "button": text})
        yield panel(f"a range of {length} letters", {"type": "chart", "series": [], "ranges": [{"text": text, "seconds": 60}]})
    for length in (500, 501):
        text = "x" * length
        yield panel(f"a title of {length} letters", {"type": "table", "columns": [text], "rows": []})
        yield "check_shape", f"a label of {length} letters", {"shape": {"shape": "label", "x": 0, "y": 0, "text": text}}
        yield "check_shape", f"today's text of {length} letters", {"shape": {"shape": "text", "x": 0, "y": 0, "text": text, "colour": "#ffffff"}}
        for name, of in (("word", [text, "b", "c"]), ("fact's name", ["a", "b", "c", {text: 1}]), ("fact", ["a", "b", "c", {"d": text}])):
            yield "check_explains", f"a {name} of {length} letters", {"given": [{"at": 0, "of": [of]}], "parts": 1}
    for number in (-0.02, 0.0, 0.02, 0.98, 1.0, 1.02):
        for name, part in (("price", {"type": "stat", "label": "l", "value": {"price": number}}), ("low price", {"type": "stat", "label": "l", "value": {"price_range": [number, 1.0]}}),
                           ("fraction", {"type": "progress", "label": "l", "fraction": number})):
            yield panel(f"the {name} {number}", part)
            yield shown(f"the {name} {number}", part)
    for number in (-0.02, 0, 0.02):
        yield "read", f"the size {number}", {"plugin": {"shapes": [{"shape": "label", "x": 0, "y": 0, "text": "x", "size": number}]}, "chosen": {}}
        yield shown(f"a range of {number} seconds", {"type": "chart", "series": [], "ranges": [{"text": "x", "seconds": number}]})
    for number in (-1, 0, 3, 4):
        yield shown(f"{number} decimals", {"type": "stat", "label": "l", "value": {"number": 1.23456, "decimals": number}})
        yield shown(f"the strength {number}", {"type": "stat", "label": "l", "value": {"text": "x", "strength": number}})
    for total, offset in ((BIGGEST, 0), (BIGGEST + 1, 0), (BIGGEST, BIGGEST), (BIGGEST, BIGGEST + 1), (-1, 0), (0, -1), (0, 0), (1, 1)):
        yield shown(f"the page at {offset} of {total}", {"type": "table", "columns": ["A"], "rows": [], "id": "t", "total": total, "offset": offset})
    for depth in (3, 4):
        part: dict[str, Any] = {"type": "notice", "text": "x"}
        for _ in range(depth):
            part = {"type": "section", "title": "s", "parts": [part]}
        for name in ("web_panel", "overview"):
            yield "read", f"sections {depth} deep in {name}", {"plugin": {name: [part]}, "chosen": {}}
    yield "plugin", "a row with a mark alone", {"messages": [HELLO, STATE], "draw": [make("Row", parts=["a"], mark="up")]}
    for number in (float(BIGGEST), float(BIGGEST + 1)):
        yield panel(f"the number {number}", {"type": "stat", "label": "l", "value": {"number": number}})
    for number in (0.0001, 0.00012, 0.00001, 0.000099, 1e15, 1.5e15, 1e16, 1.5e16, 1e17, 1e22, -1e16, float("inf"), float("-inf")):  # where Python begins to write an exponent
        yield "message", f"the number {number}", {"kind": "handed", "data": number}
    for month in range(1, 13):  # around the ends of the months, and of February in years of each kind
        first = datetime(2025, month, 1, tzinfo=timezone.utc)
        for time in (first - timedelta(seconds=1), first):
            yield "times", str(time.date()), {"time": int(time.timestamp()), "ahead": 900}
    for year in (1600, 1900, 2000, 2004, 2100, 2400):
        for days in (-1, 0):
            time = datetime(year, 3, 1, tzinfo=timezone.utc) + timedelta(days=days)
            yield "times", str(time.date()), {"time": int((time - datetime(1970, 1, 1, tzinfo=timezone.utc)).total_seconds()), "ahead": 900}


def cases() -> Iterator[Case]:
    yield from of_messages()
    for case in shared("display")["cases"]:
        yield "read", case["name"], {"plugin": case["plugin"], "chosen": case.get("chosen", {})}
    yield from at_limits()
    yield from with_odd()
    yield from formats()
    yield from kit_cases()
    yield from values()
    yield from messages()
    yield from unknown_words()
    yield from at_bounds()


# -------------------------------------------------------------------------------------------------------------------------------------- the random ones


def odd_of_kind(value: Any, chance: random.Random) -> Any:
    """Another value of the same kind, since the fields of a part have fixed kinds in Rust."""
    if isinstance(value, bool):
        return chance.choice((True, False))
    if isinstance(value, int):
        return chance.choice([one for one in ODD if type(one) is int and abs(one) <= 2**53])
    if isinstance(value, float):
        return chance.choice([one for one in ODD if type(one) is float])
    if isinstance(value, str):
        return chance.choice([one for one in ODD if type(one) is str and one.isascii()] + ["Go", "go", "a"])
    if isinstance(value, list) and all(isinstance(one, dict) and "make" in one for one in value):
        return chance.choice([[], value[:1], value + value[:1]])
    return value


def random_kit(chance: random.Random) -> Case:
    def list_of(most: int) -> list[Any]:
        found = copy.deepcopy(chance.choices(KIT_PARTS, k=chance.randrange(most)))
        for _ in range(chance.randrange(3)):
            path = chance.choice([path for path in paths(found) if path and path[-1] not in ("make", "action", "page")] or [()])
            holder: Any = found
            for key in path:
                holder = holder[key]
            if path:
                found = with_change(found, path, odd_of_kind(holder, chance))
        return found

    draw = [*list_of(4), *copy.deepcopy(chance.choices(KIT_SHAPES, k=chance.randrange(2)))]
    keys = ["Go", "other", "r", "Leaf", "a", "i", "p"]
    messages = [HELLO, STATE, *(chance.choice([click(chance.choice(keys)), {"type": "input", "id": "i", "text": "t"}, {"type": "page", "id": "p", "offset": 2}]) for _ in range(2))]
    return "plugin", "random", {"messages": messages, "draw": draw, "web_panel": chance.choice([None, list_of(3)]), "overview": chance.choice([None, list_of(3)])}


def random_cases(count: int, chance: random.Random) -> Iterator[Case]:
    for number in range(count):
        kind = number % 8
        if kind == 0:
            yield random_kit(chance)
        elif kind == 1:
            size = chance.choice((1, 10, 1e3, 1e5, 1e7, 1e10, 1e15))
            yield "numbers", "random", {"number": chance.choice((round(chance.uniform(-size, size), chance.randrange(6)), chance.uniform(-size, size), chance.randrange(int(size) + 1)))}
        elif kind == 2:
            yield "times", "random", {"time": chance.choice((chance.randrange(EARLIEST, LATEST + 1), chance.uniform(-1e9, 4e9))), "ahead": 900 * chance.randrange(1, 57) * chance.choice((1, -1))}
        else:
            function = ("check_panel", "check_shape", "read", "read", "check_explains")[kind - 3]
            one = copy.deepcopy(EXPLAINS if function == "check_explains" else chance.choice(SHAPES if function == "check_shape" else [*PARTS, *SHAPES] if function == "read" else PARTS))
            for _ in range(chance.randrange(1, 4)):
                every = [path for path in paths(one) if path]
                if every:
                    one = with_change(one, chance.choice(every), chance.choice([*ODD, *PARTS, *VALUES]), drop=chance.random() < 0.2)
            yield function, "random", ask(one, function)
