"""UI parts and shapes on their way from a plugin to a display (docs/plugins.md, "UI parts"; docs/displays.md).

Three things live here:

- **The host's check** (`check_panel`, `check_shape`): strict. It refuses anything it does not know, by raising `Wrong`,
  whose text names the place by position and LeafPeek's own field names ("panel 2, table, row 14, cell 3: a price below
  0"), never a text or an unknown key the plugin sent, since that may be text read from the game. It converts today's
  rows (no `type`) and today's `box`, `text` and coloured `line` into the new forms, so the view holds only those. It also
  turns the item a table's cell names into the ID whose icon shows it, or leaves it out (`_with_icons`).
- **The displays' reader** (`read`): lenient. It gives every part and shape with every field filled in, drops what it does
  not know, and never raises, whatever JSON it is given.
- **The formats** a display shows numbers, prices and times in (`number_text`, `short_price` and the rest), in English
  (United States) style, rounding half away from zero on the number's shortest decimal form.

The shared example files in `tests/ui_parts/` hold the cases every host and every display reader must pass.
"""

from __future__ import annotations

import math
import re
from collections.abc import Callable, Collection, Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone, tzinfo
from decimal import ROUND_FLOOR, ROUND_HALF_UP, Decimal
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from leafpeek.look import TONES, WITH_STRENGTH

BIGGEST = 2**53 - 1  # the largest whole number JavaScript and Python's floats both hold exactly
FARTHEST = 20_000  # pixels from 0, for shapes' places and sizes only
# A value's `time`: UTC seconds of the first moment of year 1 and the last second of year 9999, the years every display's clock
# can write (Python's datetime and JavaScript's Date both hold them)
EARLIEST_TIME, LATEST_TIME = -62_135_596_800, 253_402_300_799
MARKS = ("auto", "down", "up", "none")
TIME_FORMS = ("clock", "age")
SERIES_STYLES = ("line", "dots")
LABEL_STYLES = ("plain", "chip")
ANCHORS = ("top-left", "top-right", "bottom-left", "bottom-right")
CHART_KINDS = ("price", "number")
PARTS = ("row", "pairs", "stat", "progress", "notice", "table", "section", "chart", "chips", "input")
SHAPES = ("outline", "label", "line")
OLD_SHAPES = ("box", "text", "line")
THICKNESSES = (1, 2)
MOST_COLUMNS = 12
DEEPEST = 3  # levels of parts: a section's parts are the second, their sections' parts the third
MOST_SPARK, FEWEST_SPARK = 200, 2
LONGEST_TEXT, LONGEST_BUTTON, LONGEST_ID = 500, 40, 500  # letters: Unicode code points, as Python's `len` counts
COLOUR = re.compile("#[0-9a-fA-F]{6}")
UNKNOWN_PART = {"type": "notice", "tone": "unknown", "text": "Needs a newer LeafPeek"}
# Today's colours and the tones they become (compared without regard to capitals); any other colour is kept as it is.
COLOUR_TONES = {"#ff5050": "bad", "#ffe060": "neutral", "#ffffff": "neutral", "#00ff00": "good", "#40ff80": "good", "#60d060": "good",
                "#60c0ff": "info", "#e080ff": "remembered", "#c0c0c0": "unknown"}
OLD_ROW, OLD_BOX, OLD_TEXT = "#ffe060", "#00ff00", "#ffffff"  # today's defaults

VALUE_MAIN = ("text", "number", "price", "price_range", "time", "button")
VALUE_FIELDS = (*VALUE_MAIN, "decimals", "approx", "time_form", "spark", "unit", "note", "tone", "strength", "mark", "chip", "hint", "item")
FIELDS = {
    "row": ("pieces", "mono", "wrap", "mark", "tone"),
    "pairs": ("pairs", "tone"),
    "stat": ("label", "value", "tone"),
    "progress": ("label", "fraction", "text", "tone"),
    "notice": ("text", "tone"),
    "table": ("title", "columns", "rows", "sort", "empty", "id", "total", "offset", "tone"),
    "section": ("title", "parts", "folded", "tone"),
    "chart": ("title", "kind", "unit", "series", "band", "references", "ranges", "range", "end", "empty", "clip", "tone"),
    "chips": ("choices", "chosen", "tone"),
    "input": ("id", "button", "placeholder", "value", "tone"),
}
NEEDED = {"row": ("pieces",), "pairs": ("pairs",), "stat": ("label", "value"), "progress": ("label", "fraction"), "notice": ("text",),
          "table": ("columns", "rows"), "section": ("title", "parts"), "chart": ("series",), "chips": ("choices",), "input": ("id", "button")}
SHAPE_FIELDS = {
    "outline": ("x", "y", "width", "height", "tone", "thickness", "colour"),
    "label": ("x", "y", "text", "tone", "strength", "mark", "style", "size", "anchor", "colour", "background"),
    "line": ("x1", "y1", "x2", "y2", "tone", "thickness", "colour"),
}
SHAPE_PLACES = {"outline": ("x", "y", "width", "height"), "label": ("x", "y"), "line": ("x1", "y1", "x2", "y2")}


class Wrong(ValueError):
    """What a plugin sent that cannot be used. Its text never quotes what was sent: it names the place by position and
    LeafPeek's own field names."""


@dataclass
class Count:
    """What one drawing holds, for the host's limits (leafpeek/host/plugins.py)."""

    entries: int = 0  # parts at every depth, pieces, table rows, cells, pairs, choices, series, bands, references and ranges
    # today's rows (no `type`) by their pieces, a row without pieces as one: counted with the shapes, as they were before parts
    today: int = 0
    points: int = 0  # chart points, band triples and spark numbers
    letters: int = 0  # every text, ids included
    ids: int = 0  # what can be clicked, typed in or paged
    row_buttons: int = 0  # button pieces of rows: each is a window on today's overlay
    shapes: int = 0


# ---------------------------------------------------------------------------------------------------------------- the check


def _fail(place: tuple[str, ...], what: str) -> None:
    raise Wrong(f"{', '.join(place)}: {what}" if place else what)


def _kind(value: Any) -> str:
    if value is None:
        return "nothing"
    if isinstance(value, bool):
        return "true or false"
    return {dict: "an object", list: "a list", str: "a text", int: "a number", float: "a number"}.get(type(value), "something else")


def _object(entry: Any, place: tuple[str, ...], allowed: tuple[str, ...], needed: tuple[str, ...] = ()) -> dict:
    if not isinstance(entry, dict):
        _fail(place, f"{_kind(entry)}, not an object")
    if any(key not in allowed for key in entry):
        _fail(place, "a field LeafPeek does not know")
    for key in needed:
        if key not in entry:
            _fail(place, f"no {key}")
    return entry


def _list(value: Any, place: tuple[str, ...], field: str) -> list:
    if not isinstance(value, list):
        _fail(place, f"{field} is {_kind(value)}, not a list")
    return value


def _text(value: Any, place: tuple[str, ...], field: str, count: Count | None, longest: int = LONGEST_TEXT) -> str:
    if not isinstance(value, str):
        _fail(place, f"{field} is {_kind(value)}, not text")
    try:
        value.encode()  # UnicodeEncodeError for half a letter (a lone UTF-16 surrogate), which could not be drawn or sent
    except UnicodeEncodeError:
        _fail(place, f"{field} has half a letter in it")
    if len(value) > longest:
        _fail(place, f"{field} has more than {longest} letters")
    if count is not None:
        count.letters += len(value)
    return value


def _id(value: Any, place: tuple[str, ...], field: str, count: Count | None) -> str:
    _text(value, place, field, count, LONGEST_ID)
    if count is not None:
        count.ids += 1
    return value


def _within(value: Any, most: float) -> bool:
    """A number, not true or false, finite and at most `most` from 0. A whole number of any size is compared as it is:
    `math.isfinite` cannot take one too large for a float (10**400 in Python's JSON)."""
    return isinstance(value, (int, float)) and not isinstance(value, bool) and (isinstance(value, int) or math.isfinite(value)) \
        and abs(value) <= most


def is_number(value: Any) -> bool:
    """Whether a part may hold it as a number: finite, within ±(2^53 − 1), and not true or false."""
    return _within(value, BIGGEST)


def _number(value: Any, place: tuple[str, ...], field: str) -> float:
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        _fail(place, f"{field} is {_kind(value)}, not a number")
    if not is_number(value):
        _fail(place, f"{field} is not a finite number within ±(2^53 − 1)")
    return value


def _whole(value: Any, place: tuple[str, ...], field: str, least: int = 0, most: int = BIGGEST) -> int:
    if not isinstance(value, int) or isinstance(value, bool):
        _fail(place, f"{field} is {_kind(value)}, not a whole number")
    if not least <= value <= most:
        _fail(place, f"{field} is not from {least} to {most}")
    return value


def _bool(value: Any, place: tuple[str, ...], field: str) -> bool:
    if not isinstance(value, bool):
        _fail(place, f"{field} is {_kind(value)}, not true or false")
    return value


def _one_of(value: Any, choices: tuple, place: tuple[str, ...], field: str, what: str) -> Any:
    if not isinstance(value, str) or value not in choices:
        _fail(place, f"{'an' if what[0] in 'aeiou' else 'a'} {what} LeafPeek does not know")
    return value


def _toned(entry: dict, place: tuple[str, ...]) -> None:
    """`tone`, `strength` and `mark`, where the entry has them."""
    if "tone" in entry:
        _one_of(entry["tone"], TONES, place, "tone", "tone")
    if "strength" in entry:
        _whole(entry["strength"], place, "strength", 0, 3)
        if entry.get("tone") not in WITH_STRENGTH:
            _fail(place, "a strength is only for the tones good and bad")
    if "mark" in entry:
        _one_of(entry["mark"], MARKS, place, "mark", "mark")


def check_value(value: Any, place: tuple[str, ...], count: Count | None = None, cell: bool = False) -> Any:
    """A table cell, a pair's right side or a stat's figure: a text, or an object (docs/plugins.md, "Values"). Only a table's
    `cell` may name an item."""
    if isinstance(value, str):
        return _text(value, place, "the value", count)
    _object(value, place, VALUE_FIELDS)
    mains = [key for key in VALUE_MAIN if key in value]
    if len(mains) > 1:
        _fail(place, "more than one of text, number, price, price_range, time and button")
    if not mains and "spark" not in value:
        _fail(place, "none of text, number, price, price_range, time, button and spark")
    for key in ("text", "unit", "note", "hint"):
        if key in value:
            _text(value[key], place, key, count)
    if "number" in value:
        _number(value["number"], place, "number")
    if "decimals" in value:
        _whole(value["decimals"], place, "decimals", 0, 3)
        if "number" not in value:
            _fail(place, "decimals without a number")
    if "price" in value and _number(value["price"], place, "price") < 0:
        _fail(place, "a price below 0")
    if "price_range" in value:
        low_high = _list(value["price_range"], place, "price_range")
        if len(low_high) != 2:
            _fail(place, "price_range is not two numbers")
        low, high = (_number(n, place, "price_range") for n in low_high)
        if low < 0 or low > high:
            _fail(place, "price_range is not 0 ≤ low ≤ high")
    if "approx" in value:
        _bool(value["approx"], place, "approx")
        if "price" not in value and "price_range" not in value:
            _fail(place, "approx without a price or price_range")
    if "time" in value and not EARLIEST_TIME <= _number(value["time"], place, "time") <= LATEST_TIME:
        _fail(place, "time is not in the years 1 to 9999")
    if "time_form" in value:
        _one_of(value["time_form"], TIME_FORMS, place, "time_form", "time form")
        if "time" not in value:
            _fail(place, "time_form without a time")
    if "button" in value:
        button = _object(value["button"], (*place, "button"), ("text", "id"), ("text", "id"))
        _text(button["text"], (*place, "button"), "text", count, LONGEST_BUTTON)
        _id(button["id"], (*place, "button"), "id", count)
    if "spark" in value:
        numbers = _list(value["spark"], place, "spark")
        if not FEWEST_SPARK <= len(numbers) <= MOST_SPARK:
            _fail(place, f"a spark has not {FEWEST_SPARK} to {MOST_SPARK} numbers")
        for number in numbers:
            _number(number, place, "spark")
        if count is not None:
            count.points += len(numbers)
    if "chip" in value:
        _bool(value["chip"], place, "chip")
    if "item" in value:
        if not cell:
            _fail(place, "an item outside a table's cell")
        if "text" not in value and "button" not in value:
            _fail(place, "an item without a text or button")
        if isinstance(value["item"], str):
            _text(value["item"], place, "item", count)
        else:
            _whole(value["item"], place, "item", 1)
    _toned(value, place)
    return value


def _piece(piece: Any, place: tuple[str, ...], count: Count | None) -> dict:
    if isinstance(piece, dict) and "button" in piece:
        _object(piece, place, ("button", "id"), ("button", "id"))
        _text(piece["button"], place, "button", count, LONGEST_BUTTON)
        _id(piece["id"], place, "id", count)
        if count is not None:
            count.row_buttons += 1
        return {"button": piece["button"], "id": piece["id"]}
    _object(piece, place, ("text",), ("text",))
    return {"text": _text(piece["text"], place, "text", count)}


def _pieces(pieces: Any, place: tuple[str, ...], field: str, count: Count | None, today: bool = False) -> list[dict]:
    """A row's pieces. Those of today's rows are counted with the shapes (`Count.today`), the rest among the panel's entries."""
    found = []
    for number, piece in enumerate(_list(pieces, place, field), 1):
        if count is not None and today:
            count.today += 1
        elif count is not None:
            count.entries += 1
        found.append(_piece(piece, (*place, f"piece {number}"), count))
    return found


def _old_row(entry: Any, place: tuple[str, ...], count: Count | None) -> dict:
    """Today's row, `{"parts", "colour"}`, as a `row` part: monospaced, with no mark, its colour a tone where it is one of
    today's colours, or kept. It is counted as before parts: by its pieces, with the shapes, so every drawing today's limits
    took is still taken (a row without pieces counts as one, so that rows cannot be sent without limit)."""
    place = (*place, "row")
    _object(entry, place, ("parts", "colour"), ("parts", "colour"))
    pieces = _pieces(entry["parts"], place, "parts", count, today=True)
    if count is not None and not pieces:
        count.today += 1
    return {"type": "row", "pieces": pieces, "mono": True, "mark": "none", **_colour_or_tone(entry["colour"], place, "colour")}


def _colour(value: Any, place: tuple[str, ...], field: str) -> str:
    if not isinstance(value, str) or not COLOUR.fullmatch(value):
        _fail(place, f"{field} does not look like #00ff00")
    return value


def _colour_or_tone(value: Any, place: tuple[str, ...], field: str) -> dict:
    colour = _colour(value, place, field)
    tone = COLOUR_TONES.get(colour.lower())
    return {"tone": tone} if tone is not None else {"colour": colour}


def check_part(entry: Any, place: tuple[str, ...], count: Count | None = None, depth: int = 1) -> dict:
    """One entry of a panel, checked, and converted when it is today's row. Raises `Wrong`."""
    if isinstance(entry, dict) and "type" not in entry:
        return _old_row(entry, place, count)
    if not isinstance(entry, dict):
        _fail(place, f"{_kind(entry)}, not a part")
    kind = entry["type"]
    if not isinstance(kind, str) or kind not in PARTS:
        _fail(place, "a part LeafPeek does not know")
    place = (*place, kind)
    if depth > DEEPEST:
        _fail(place, f"parts nested more than {DEEPEST} deep")
    if kind == "row" and "colour" in entry:
        _fail(place, "a colour on a row with a type: name a tone instead")
    _object(entry, place, ("type", *FIELDS[kind]), NEEDED[kind])
    if count is not None:
        count.entries += 1
    _toned(entry, place)
    _CHECKS[kind](entry, place, count, depth)
    return entry


def _check_row(entry: dict, place: tuple[str, ...], count: Count | None, depth: int) -> None:
    _pieces(entry["pieces"], place, "pieces", count)
    for field in ("mono", "wrap"):
        if field in entry:
            _bool(entry[field], place, field)


def _check_pairs(entry: dict, place: tuple[str, ...], count: Count | None, depth: int) -> None:
    for number, pair in enumerate(_list(entry["pairs"], place, "pairs"), 1):
        here = (*place, f"pair {number}")
        _object(pair, here, ("label", "value"), ("label", "value"))
        if count is not None:
            count.entries += 1
        _text(pair["label"], here, "label", count)
        check_value(pair["value"], (*here, "value"), count)


def _check_stat(entry: dict, place: tuple[str, ...], count: Count | None, depth: int) -> None:
    _text(entry["label"], place, "label", count)
    check_value(entry["value"], (*place, "value"), count)


def _check_progress(entry: dict, place: tuple[str, ...], count: Count | None, depth: int) -> None:
    _text(entry["label"], place, "label", count)
    if entry["fraction"] is not None and not 0 <= _number(entry["fraction"], place, "fraction") <= 1:
        _fail(place, "fraction is not from 0 to 1")
    if "text" in entry:
        _text(entry["text"], place, "text", count)


def _check_notice(entry: dict, place: tuple[str, ...], count: Count | None, depth: int) -> None:
    _text(entry["text"], place, "text", count)


def _parts(parts: Any, place: tuple[str, ...], field: str, count: Count | None, depth: int) -> None:
    for number, part in enumerate(_list(parts, place, field), 1):
        check_part(part, (*place, f"{'detail' if field == 'detail' else 'part'} {number}"), count, depth)


def _check_table(entry: dict, place: tuple[str, ...], count: Count | None, depth: int) -> None:
    for key in ("title", "empty"):
        if key in entry:
            _text(entry[key], place, key, count)
    columns = _list(entry["columns"], place, "columns")
    if not 1 <= len(columns) <= MOST_COLUMNS:
        _fail(place, f"not 1 to {MOST_COLUMNS} columns")
    for column in columns:
        _text(column, place, "a column's title", count)
    rows = _list(entry["rows"], place, "rows")
    for number, row in enumerate(rows, 1):
        here = (*place, f"row {number}")
        _object(row, here, ("cells", "id", "detail", "tone"), ("cells",))
        if count is not None:
            count.entries += 1
        cells = _list(row["cells"], here, "cells")
        if len(cells) != len(columns):
            _fail(here, "not one cell for each column")
        for cell_number, cell in enumerate(cells, 1):
            if count is not None:
                count.entries += 1
            check_value(cell, (*here, f"cell {cell_number}"), count, cell=True)
        if "id" in row:
            _id(row["id"], here, "id", count)
        if "detail" in row:
            _parts(row["detail"], here, "detail", count, depth + 1)
        _toned(row, here)
    if "sort" in entry:
        sort = _object(entry["sort"], (*place, "sort"), ("column", "descending"), ("column",))
        _whole(sort["column"], (*place, "sort"), "column", 0, len(columns) - 1)
        if "descending" in sort:
            _bool(sort["descending"], (*place, "sort"), "descending")
    paging = [key for key in ("id", "total", "offset") if key in entry]
    if paging:
        if len(paging) != 3:
            _fail(place, "a paged table needs id, total and offset together")
        _id(entry["id"], place, "id", count)
        total = _whole(entry["total"], place, "total")
        offset = _whole(entry["offset"], place, "offset")
        if total < len(rows) or offset + len(rows) > total:
            _fail(place, "total and offset do not fit the rows sent")


def _check_section(entry: dict, place: tuple[str, ...], count: Count | None, depth: int) -> None:
    _text(entry["title"], place, "title", count)
    _parts(entry["parts"], place, "parts", count, depth + 1)
    if "folded" in entry:
        _bool(entry["folded"], place, "folded")


def _point(point: Any, place: tuple[str, ...], field: str, size: int) -> list:
    if not isinstance(point, list) or len(point) != size:
        _fail(place, f"{field} holds a point that is not {size} numbers")
    for number in point:
        _number(number, place, field)
    return point


def _check_chart(entry: dict, place: tuple[str, ...], count: Count | None, depth: int) -> None:
    for key in ("title", "unit", "empty"):
        if key in entry:
            _text(entry[key], place, key, count)
    if "kind" in entry:
        _one_of(entry["kind"], CHART_KINDS, place, "kind", "chart kind")
    for number, series in enumerate(_list(entry["series"], place, "series"), 1):
        here = (*place, f"series {number}")
        _object(series, here, ("name", "points", "style", "tone", "mark"), ("name", "points"))
        if count is not None:
            count.entries += 1
        _text(series["name"], here, "name", count)
        points = _list(series["points"], here, "points")
        for point in points:
            _point(point, here, "points", 2)
        if count is not None:
            count.points += len(points)
        if "style" in series:
            _one_of(series["style"], SERIES_STYLES, here, "style", "series style")
        _toned(series, here)
    if "band" in entry:
        here = (*place, "band")
        band = _object(entry["band"], here, ("name", "points"), ("name", "points"))
        if count is not None:
            count.entries += 1
        _text(band["name"], here, "name", count)
        triples = _list(band["points"], here, "points")
        for triple in triples:
            if _point(triple, here, "points", 3)[1] > triple[2]:
                _fail(here, "a point's low is above its high")
        if count is not None:
            count.points += len(triples)
    for number, reference in enumerate(_list(entry.get("references", []), place, "references"), 1):
        here = (*place, f"reference {number}")
        _object(reference, here, ("name", "value", "tone"), ("name", "value"))
        if count is not None:
            count.entries += 1
        _text(reference["name"], here, "name", count)
        _number(reference["value"], here, "value")
        _toned(reference, here)
    ranges = _list(entry.get("ranges", []), place, "ranges")
    for number, choice in enumerate(ranges, 1):
        here = (*place, f"range {number}")
        _object(choice, here, ("text", "seconds"), ("text", "seconds"))
        if count is not None:
            count.entries += 1
        _text(choice["text"], here, "text", count, LONGEST_BUTTON)
        if choice["seconds"] is not None and _number(choice["seconds"], here, "seconds") <= 0:
            _fail(here, "seconds is not above 0")
    if "range" in entry:
        _whole(entry["range"], place, "range", 0, max(len(ranges) - 1, 0))
    if "end" in entry:
        _number(entry["end"], place, "end")
    if "clip" in entry:
        clip = _object(entry["clip"], (*place, "clip"), ("low", "high"))
        for key in ("low", "high"):
            if key in clip:
                _number(clip[key], (*place, "clip"), key)
        if "low" in clip and "high" in clip and clip["low"] > clip["high"]:
            _fail((*place, "clip"), "low is above high")


def _check_chips(entry: dict, place: tuple[str, ...], count: Count | None, depth: int) -> None:
    ids = []
    for number, choice in enumerate(_list(entry["choices"], place, "choices"), 1):
        here = (*place, f"choice {number}")
        _object(choice, here, ("id", "text", "count"), ("id", "text"))
        if count is not None:
            count.entries += 1
        ids.append(_id(choice["id"], here, "id", count))
        _text(choice["text"], here, "text", count, LONGEST_BUTTON)
        if "count" in choice:
            _number(choice["count"], here, "count")
    if "chosen" in entry and entry["chosen"] not in ids:
        _fail(place, "chosen is not one of the choices' ids")


def _check_input(entry: dict, place: tuple[str, ...], count: Count | None, depth: int) -> None:
    _id(entry["id"], place, "id", count)
    _text(entry["button"], place, "button", count, LONGEST_BUTTON)
    for key in ("placeholder", "value"):
        if key in entry:
            _text(entry[key], place, key, count)


_CHECKS = {"row": _check_row, "pairs": _check_pairs, "stat": _check_stat, "progress": _check_progress, "notice": _check_notice,
           "table": _check_table, "section": _check_section, "chart": _check_chart, "chips": _check_chips, "input": _check_input}


def check_panel(panel: Any, count: Count | None = None, called: str = "panel", groups: Collection[str] | None = None) -> list[dict]:
    """A drawing's `panel`, `web_panel` or `overview`, checked, with today's rows converted and items turned into the IDs of their icons.
    `called` is the word its places begin with. `groups` are the plugin's, which a part's `when` may name; None where no part has a `when`.
    Raises `Wrong`."""
    found = []
    for number, entry in enumerate(_list(panel, (), f"the {called}"), 1):
        place = (f"{called} {number}",)
        found.append(check_grouped(entry, place, count, groups, lambda one, place=place: _with_icons(check_part(one, place, count))))
    return found


def check_grouped(entry: Any, place: tuple[str, ...], count: Count | None, groups: Collection[str] | None, check: Callable[[Any], dict]) -> dict:
    """A shape, or a part at the top of the panel, as `check` gives it, with its `when`: the plugin's groups that must be shown (true) or hidden
    (false) for a display to draw it. Raises `Wrong` for a group that the plugin does not declare."""
    if groups is None or not isinstance(entry, dict) or "when" not in entry:
        return check(entry)
    when = entry["when"]
    if not isinstance(when, dict) or not when:
        _fail(place, "its when does not name a group")
    for name, shown in when.items():
        if name not in groups:
            _fail(place, "its when names a group that the plugin.yaml does not declare")
        _bool(shown, place, "a group in its when")
        if count is not None:
            count.letters += len(name)
    return check({key: value for key, value in entry.items() if key != "when"}) | {"when": dict(when)}


def check_explains(given: Any, parts: int, count: Count) -> dict[int, frozenset[tuple[Any, ...]]]:
    """A drawing's `explains`: by the number of a part of its panel, from 0, what does not read and is told there, each by its reader, part and code, and with its facts
    where it is one part and not all with that code (`leafpeek.host.now.Told`). `parts`: how many the panel has. Raises `Wrong`."""
    found: dict[int, frozenset[tuple[Any, ...]]] = {}

    def told(one: list, place: tuple[str, ...]) -> tuple[Any, ...]:
        code = tuple(_text(word, place, "a word of its of", count) for word in one[:3])
        if len(one) == 3:
            return code
        if not isinstance(one[3], dict) or not all(type(fact) in (int, str) for fact in one[3].values()):
            _fail(place, "the facts in its of are not an object with whole numbers and texts")
        count.entries += len(one[3])
        for name, fact in one[3].items():
            _text(name, place, "a fact's name in its of", count)
            if isinstance(fact, str):
                _text(fact, place, "a fact in its of", count)
        return *code, tuple(one[3].items())

    for number, entry in enumerate(_list(given, (), "the drawing's explains"), 1):
        place = (f"explains {number}",)
        _object(entry, place, ("at", "of"), ("at", "of"))
        at, of = _whole(entry["at"], place, "at"), _list(entry["of"], place, "of")
        if at >= parts:
            _fail(place, "its at is no part of the panel")
        if not all(isinstance(one, list) and len(one) in (3, 4) for one in of):
            _fail(place, "its of has something else than a reader, a part, a code and perhaps facts")
        count.entries += len(of)
        found[at] = found.get(at, frozenset()) | {told(one, place) for one in of}
    return found


def _with_icons(part: dict) -> dict:
    """A checked part with each cell's `item` as the ID whose icon shows it, or without it where no icon is certain. Copies what
    it changes: the plugin's own message stays as it was."""
    if part.get("type") == "section":
        return part | {"parts": [_with_icons(one) for one in part["parts"]]}
    if part.get("type") != "table":
        return part
    rows = []
    for row in part["rows"]:
        row = row | {"cells": [_with_icon(cell) for cell in row["cells"]]}
        if "detail" in row:
            row["detail"] = [_with_icons(one) for one in row["detail"]]
        rows.append(row)
    return part | {"rows": rows}


def items_in(panel: list[dict]) -> frozenset[int]:
    """The IDs of the items that a panel `check_panel` gave names, in sections and rows' details too."""
    found: set[int] = set()
    for part in panel:
        if part.get("type") == "section":
            found |= items_in(part["parts"])
        elif part.get("type") == "table":
            for row in part["rows"]:
                found |= {cell["item"] for cell in row["cells"] if isinstance(cell, dict) and "item" in cell} | items_in(row.get("detail", []))
    return frozenset(found)


def _with_icon(cell: Any) -> Any:
    if not isinstance(cell, dict) or "item" not in cell:
        return cell
    from leafpeek.tables import icons  # here: a plugin's program loads this file too, and never looks an icon up

    found = icons.find(cell["item"])
    return {key: value for key, value in cell.items() if key != "item"} | ({} if found is None else {"item": found})


def with_texts(entry: Any, change: Callable[[str], str]) -> Any:
    """A copy of a checked panel, or of anything in one, with every text changed, and the ids as they are: a display sends those back."""
    if isinstance(entry, str):
        return change(entry)
    if isinstance(entry, (list, tuple)):
        return type(entry)(with_texts(one, change) for one in entry)
    if isinstance(entry, dict):  # a tone or another of LeafPeek's own words is changed too, but holds nothing to change
        return {key: value if key in ("id", "chosen") else with_texts(value, change) for key, value in entry.items()}
    return entry


def _shape_number(value: Any, place: tuple[str, ...], field: str) -> float:
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        _fail(place, f"{field} is {_kind(value)}, not a number")
    if not _within(value, FARTHEST):
        _fail(place, f"{field} is not a finite number at most {FARTHEST} from 0")
    return value


def check_shape(entry: Any, place: tuple[str, ...] = (), count: Count | None = None) -> dict:
    """One shape on the game, checked, and converted when it is today's `box`, `text` or a coloured `line`. Raises `Wrong`."""
    if not isinstance(entry, dict):
        _fail(place, f"{_kind(entry)}, not a shape")
    kind = entry.get("shape")
    if not isinstance(kind, str) or kind not in (*SHAPES, *OLD_SHAPES):
        _fail(place, "a shape LeafPeek does not know")
    place = (*place, kind)
    if count is not None:
        count.shapes += 1
    if kind == "box":
        _object(entry, place, ("shape", "x", "y", "width", "height", "colour"), ("x", "y", "width", "height"))
        for key in ("x", "y", "width", "height"):
            _shape_number(entry[key], place, key)
        return {"shape": "outline", **{k: entry[k] for k in ("x", "y", "width", "height")},
                **_colour_or_tone(entry.get("colour", OLD_BOX), place, "colour")}
    if kind == "text":
        return _old_text(entry, place, count)
    _object(entry, place, ("shape", *SHAPE_FIELDS[kind]), SHAPE_PLACES[kind] + (("text",) if kind == "label" else ()))
    for key in SHAPE_PLACES[kind]:
        _shape_number(entry[key], place, key)
    _toned(entry, place)
    if "tone" in entry and ("colour" in entry or "background" in entry):
        _fail(place, "both a tone and a colour: name one")
    if "colour" in entry:
        _colour(entry["colour"], place, "colour")
    if "thickness" in entry and (isinstance(entry["thickness"], bool) or entry["thickness"] not in THICKNESSES):
        _fail(place, "thickness is not 1 or 2")
    if kind == "label":
        _text(entry["text"], place, "text", count)
        if "size" in entry:
            _shape_number(entry["size"], place, "size")
        if "style" in entry:
            _one_of(entry["style"], LABEL_STYLES, place, "style", "label style")
        if "anchor" in entry:
            _one_of(entry["anchor"], ANCHORS, place, "anchor", "anchor")
        if "background" in entry:
            _colour(entry["background"], place, "background")
            if entry.get("style") != "chip":
                _fail(place, "a background is only for a chip")
    if kind == "line" and "colour" in entry:  # today's line, or a new one with a colour: today's colours become tones
        return {k: v for k, v in entry.items() if k != "colour"} | _colour_or_tone(entry["colour"], place, "colour")
    if kind == "line" and "tone" not in entry:  # today's line without a colour was green, as a box without one is
        return entry | _colour_or_tone(OLD_BOX, place, "colour")
    return entry


def _old_text(entry: dict, place: tuple[str, ...], count: Count | None) -> dict:
    """Today's text as a `label` with no mark: plain on the usual backing, or a chip keeping both its colours."""
    _object(entry, place, ("shape", "x", "y", "text", "colour", "size", "right", "background"), ("x", "y", "text"))
    for key in ("x", "y", *(["size"] if "size" in entry else [])):
        _shape_number(entry[key], place, key)
    _text(entry["text"], place, "text", count)
    right = _bool(entry["right"], place, "right") if "right" in entry else False
    colour = _colour(entry.get("colour", OLD_TEXT), place, "colour")
    label = {"shape": "label", "x": entry["x"], "y": entry["y"], "text": entry["text"]}
    if entry.get("background") is not None:
        label |= {"style": "chip", "colour": colour, "background": _colour(entry["background"], place, "background")}
    else:
        label |= _colour_or_tone(colour, place, "colour")
    label["mark"] = "none"
    if "size" in entry:
        label["size"] = entry["size"]
    if right:
        label["anchor"] = "top-right"
    return label


# ------------------------------------------------------------------------------------------------------------- the reader


def _n(value: Any) -> float | None:
    """A number a part may hold, or None for anything else (true and false, too large, not finite, not a number)."""
    return value if is_number(value) else None


def _time(value: Any) -> float | None:
    """A value's time, or None outside the years 1 to 9999."""
    return value if _n(value) is not None and EARLIEST_TIME <= value <= LATEST_TIME else None


def _s(value: Any) -> str | None:
    return value if isinstance(value, str) else None


def _choice(value: Any, choices: tuple, default: Any) -> Any:
    return value if isinstance(value, str) and value in choices else default


def _b(value: Any, default: bool = False) -> bool:
    return value if isinstance(value, bool) else default


def _strength(value: Any) -> int:
    return value if isinstance(value, int) and not isinstance(value, bool) and 0 <= value <= 3 else 3


def _dicts(value: Any) -> list[dict]:
    return [entry for entry in value if isinstance(entry, dict)] if isinstance(value, list) else []


def read_value(value: Any) -> dict:
    """A value with every field filled in. One it cannot read is empty text. `item`, the ID whose icon stands beside a text or button,
    is given only when it is there."""
    filled = {"text": None, "number": None, "decimals": 0, "price": None, "approx": False, "price_range": None, "time": None,
              "time_form": "clock", "button": None, "spark": None, "unit": None, "note": None, "tone": "neutral", "strength": 3,
              "mark": "auto", "chip": False, "hint": None}
    if isinstance(value, str):
        return filled | {"text": value}
    if not isinstance(value, dict):
        return filled | {"text": ""}
    price = _n(value.get("price"))
    low_high = value.get("price_range")
    if isinstance(low_high, list) and len(low_high) == 2 and all(_n(n) is not None for n in low_high) and 0 <= low_high[0] <= low_high[1]:
        price_range = list(low_high)
    else:
        price_range = None
    button = value.get("button")
    button = {"text": button["text"], "id": button["id"]} if isinstance(button, dict) and _s(button.get("text")) is not None \
        and _s(button.get("id")) is not None else None
    spark = [n for n in value["spark"] if _n(n) is not None] if isinstance(value.get("spark"), list) else []
    decimals = value.get("decimals")
    main = {"text": _s(value.get("text")), "number": _n(value.get("number")), "price": price if price is not None and price >= 0 else None,
            "price_range": price_range, "time": _time(value.get("time")), "button": button}
    if sum(v is not None for v in main.values()) > 1:  # more than one figure: which to show is not known
        return filled | {"text": ""}
    filled |= main | {
        "decimals": decimals if isinstance(decimals, int) and not isinstance(decimals, bool) and 0 <= decimals <= 3 else 0,
        "approx": _b(value.get("approx")), "time_form": _choice(value.get("time_form"), TIME_FORMS, "clock"),
        "spark": spark if FEWEST_SPARK <= len(spark) <= MOST_SPARK else None,
        "unit": _s(value.get("unit")), "note": _s(value.get("note")), "hint": _s(value.get("hint")),
        "tone": _choice(value.get("tone"), TONES, "neutral"), "strength": _strength(value.get("strength")),
        "mark": _choice(value.get("mark"), MARKS, "auto"), "chip": _b(value.get("chip"))}
    if all(v is None for v in main.values()) and filled["spark"] is None:
        filled["text"] = ""
    item = value.get("item")
    if isinstance(item, int) and not isinstance(item, bool) and 1 <= item <= BIGGEST and (main["text"] is not None or button is not None):
        filled["item"] = item
    return filled


def _read_pieces(value: Any) -> list[dict]:
    pieces = []
    for piece in _dicts(value):
        if _s(piece.get("button")) is not None and _s(piece.get("id")) is not None:
            pieces.append({"button": piece["button"], "id": piece["id"]})
        elif _s(piece.get("text")) is not None:
            pieces.append({"text": piece["text"]})
    return pieces


def _read_parts(value: Any, depth: int) -> list[dict]:
    return [read_part(part, depth) for part in value] if isinstance(value, list) else []


def read_part(part: Any, depth: int = 1) -> dict:
    """A part with every field filled in; the "Needs a newer LeafPeek" notice for one it cannot read. Never raises."""
    try:
        if not isinstance(part, dict) or part.get("type") not in PARTS or depth > DEEPEST:
            return dict(UNKNOWN_PART)
        found = _READERS[part["type"]](part, depth)
    except (KeyError, TypeError, ValueError, IndexError):  # a field it needs is missing or cannot be read
        return dict(UNKNOWN_PART)
    if found is None:
        return dict(UNKNOWN_PART)
    # A missing tone is the part's default (info for a notice); one it does not know is neutral.
    tone = _choice(part["tone"], TONES, "neutral") if "tone" in part else "info" if part["type"] == "notice" else "neutral"
    return {"type": part["type"], "tone": tone, **found}


def _need(value: Any) -> str:
    if not isinstance(value, str):
        raise ValueError("a text it needs")
    return value


def _read_row(part: dict, depth: int) -> dict:
    if not isinstance(part.get("pieces"), list):
        raise ValueError("no pieces")
    colour = part.get("colour")
    found = {"pieces": _read_pieces(part["pieces"]), "mono": _b(part.get("mono")), "mark": _choice(part.get("mark"), MARKS, "auto"),
             "colour": colour if isinstance(colour, str) and COLOUR.fullmatch(colour) else None}
    if part.get("wrap") is True:  # given only when asked for, so a reader that does not know `wrap` reads the same view
        found["wrap"] = True
    return found


def _read_pairs(part: dict, depth: int) -> dict:
    if not isinstance(part.get("pairs"), list):
        raise ValueError("no pairs")
    return {"pairs": [{"label": pair["label"], "value": read_value(pair.get("value"))} for pair in _dicts(part["pairs"])
                      if isinstance(pair.get("label"), str)]}


def _read_stat(part: dict, depth: int) -> dict:
    return {"label": _need(part.get("label")), "value": read_value(part.get("value"))}


def _read_progress(part: dict, depth: int) -> dict:
    fraction = _n(part.get("fraction"))
    return {"label": _need(part.get("label")), "fraction": fraction if fraction is not None and 0 <= fraction <= 1 else None,
            "text": _s(part.get("text"))}


def _read_notice(part: dict, depth: int) -> dict:
    return {"text": _need(part.get("text"))}


def _read_table(part: dict, depth: int) -> dict:
    columns = part.get("columns")
    if not isinstance(columns, list) or not isinstance(part.get("rows"), list) or not columns:
        raise ValueError("no columns or rows")
    columns = [column if isinstance(column, str) else "" for column in columns]
    rows = []
    for row in _dicts(part["rows"]):
        if not isinstance(row.get("cells"), list):
            continue
        cells = [read_value(cell) for cell in row["cells"][:len(columns)]]
        cells += [read_value("") for _ in range(len(columns) - len(cells))]
        rows.append({"cells": cells, "id": _s(row.get("id")), "detail": _read_parts(row.get("detail"), depth + 1),
                     "tone": _choice(row.get("tone"), TONES, "neutral")})
    sort = part.get("sort")
    column = sort.get("column") if isinstance(sort, dict) else None
    if isinstance(column, int) and not isinstance(column, bool) and 0 <= column < len(columns):
        sort = {"column": column, "descending": _b(sort.get("descending"))}
    else:
        sort = None
    table_id, total, offset = _s(part.get("id")), _n(part.get("total")), _n(part.get("offset"))
    paged = table_id is not None and isinstance(total, int) and isinstance(offset, int) and 0 <= offset and len(rows) <= total \
        and offset + len(rows) <= total
    return {"title": _s(part.get("title")), "columns": columns, "rows": rows, "sort": sort, "empty": _s(part.get("empty")),
            "id": table_id if paged else None, "total": total if paged else None, "offset": offset if paged else None}


def _read_section(part: dict, depth: int) -> dict:
    if not isinstance(part.get("parts"), list):
        raise ValueError("no parts")
    return {"title": _need(part.get("title")), "parts": _read_parts(part["parts"], depth + 1), "folded": _b(part.get("folded"))}


def _points(value: Any, size: int) -> list[list]:
    if not isinstance(value, list):
        return []
    return [list(point) for point in value if isinstance(point, list) and len(point) == size and all(_n(n) is not None for n in point)
            and (size < 3 or point[1] <= point[2])]


def _read_chart(part: dict, depth: int) -> dict:
    if not isinstance(part.get("series"), list):
        raise ValueError("no series")
    series = [{"name": s["name"], "points": _points(s.get("points"), 2), "style": _choice(s.get("style"), SERIES_STYLES, "line"),
               "tone": _choice(s.get("tone"), TONES, "neutral"), "mark": _choice(s.get("mark"), MARKS, "auto")}
              for s in _dicts(part["series"]) if isinstance(s.get("name"), str)]
    band = part.get("band")
    band = {"name": band["name"], "points": _points(band.get("points"), 3)} if isinstance(band, dict) and isinstance(band.get("name"), str) else None
    references = [{"name": r["name"], "value": r["value"], "tone": _choice(r.get("tone"), TONES, "neutral")}
                  for r in _dicts(part.get("references")) if isinstance(r.get("name"), str) and _n(r.get("value")) is not None]
    ranges = [{"text": r["text"], "seconds": _n(r.get("seconds"))} for r in _dicts(part.get("ranges"))
              if isinstance(r.get("text"), str) and (r.get("seconds") is None or (_n(r.get("seconds")) or 0) > 0)]
    chosen = part.get("range")
    clip = part.get("clip")
    if isinstance(clip, dict):
        clip = {"low": _n(clip.get("low")), "high": _n(clip.get("high"))}
        if clip["low"] is None and clip["high"] is None or clip["low"] is not None and clip["high"] is not None and clip["low"] > clip["high"]:
            clip = None
    else:
        clip = None
    return {"title": _s(part.get("title")), "kind": _choice(part.get("kind"), CHART_KINDS, "number"), "unit": _s(part.get("unit")),
            "series": series, "band": band, "references": references, "ranges": ranges,
            "range": chosen if isinstance(chosen, int) and not isinstance(chosen, bool) and 0 <= chosen < max(len(ranges), 1) else 0,
            "end": _n(part.get("end")), "empty": _s(part.get("empty")), "clip": clip}


def _read_chips(part: dict, depth: int) -> dict:
    if not isinstance(part.get("choices"), list):
        raise ValueError("no choices")
    choices = [{"id": c["id"], "text": c["text"], "count": _n(c.get("count"))} for c in _dicts(part["choices"])
               if isinstance(c.get("id"), str) and isinstance(c.get("text"), str)]
    chosen = part.get("chosen")
    return {"choices": choices, "chosen": chosen if isinstance(chosen, str) and any(c["id"] == chosen for c in choices) else None}


def _read_input(part: dict, depth: int) -> dict:
    return {"id": _need(part.get("id")), "button": _need(part.get("button")), "placeholder": _s(part.get("placeholder")),
            "value": _s(part.get("value"))}


_READERS = {"row": _read_row, "pairs": _read_pairs, "stat": _read_stat, "progress": _read_progress, "notice": _read_notice,
            "table": _read_table, "section": _read_section, "chart": _read_chart, "chips": _read_chips, "input": _read_input}


def _place(value: Any) -> float | None:
    return value if _within(value, FARTHEST) else None


def read_shape(shape: Any) -> dict | None:
    """A shape with every field filled in, or None for one of an unknown kind or missing a field it needs. Never raises."""
    if not isinstance(shape, dict) or shape.get("shape") not in SHAPES:
        return None
    kind = shape["shape"]
    places = {key: _place(shape.get(key)) for key in SHAPE_PLACES[kind]}
    if any(v is None for v in places.values()) or (kind == "label" and not isinstance(shape.get("text"), str)):
        return None
    colour = shape.get("colour")
    found = {"shape": kind, **places, "tone": _choice(shape.get("tone"), TONES, "neutral"),
             "colour": colour if isinstance(colour, str) and COLOUR.fullmatch(colour) else None}
    if kind == "label":
        background, size = shape.get("background"), _place(shape.get("size"))
        found |= {"text": shape["text"], "strength": _strength(shape.get("strength")), "mark": _choice(shape.get("mark"), MARKS, "auto"),
                  "style": _choice(shape.get("style"), LABEL_STYLES, "plain"), "size": size if size is not None and size > 0 else 12,
                  "anchor": _choice(shape.get("anchor"), ANCHORS, "top-left"),
                  "background": background if isinstance(background, str) and COLOUR.fullmatch(background) else None}
    else:
        thickness = shape.get("thickness")
        found["thickness"] = thickness if thickness in THICKNESSES and not isinstance(thickness, bool) else 1
    return found


def groups_of(plugin: Any) -> dict[str, dict[str, Any]]:
    """The groups that a plugin's part of the view declares, by name: each one's `description` and whether it is `shown` at first. Never raises."""
    return {g["name"]: {"description": _s(g.get("description")) or "", "shown": _b(g.get("shown"), True)}
            for g in _dicts(plugin.get("groups") if isinstance(plugin, dict) else None) if isinstance(g.get("name"), str)}


def _holds(entry: Any, shown: Mapping[str, bool]) -> bool:
    """Whether a shape or part is drawn while the plugin's groups are shown or hidden as `shown` says. A group it does not name counts as shown."""
    when = entry.get("when") if isinstance(entry, dict) else None
    return not isinstance(when, dict) or all(shown.get(name, True) is _b(wanted, True) for name, wanted in when.items())


def read(plugin: Any, chosen: Mapping[str, bool] | None = None) -> dict[str, list[dict] | None]:
    """A plugin's part of the view (its `panel`, `web_panel`, `overview` and `shapes`), as a display draws it: every part and shape with every field
    filled in, keys it does not know dropped, a part it cannot read as the "Needs a newer LeafPeek" notice, a shape it cannot
    read left out. `web_panel`, the parts for web pages alone, is None when the plugin sends none (or the host is an older one): a page
    then draws `panel`. `overview`, the parts of its own card on a web page's Overview, is None in the same way. What belongs to a hidden group is left out: `chosen` is what the display's player chose, by the group's name, and every other group
    is as the plugin declares it. Never raises, whatever JSON it is given."""
    if not isinstance(plugin, dict):
        return {"panel": [], "web_panel": None, "overview": None, "shapes": []}
    panel, web_panel, overview = plugin.get("panel"), plugin.get("web_panel"), plugin.get("overview")
    shapes = plugin.get("shapes")
    shown = {name: group["shown"] for name, group in groups_of(plugin).items()} | dict(chosen or {})
    return {"panel": [read_part(part) for part in panel if _holds(part, shown)] if isinstance(panel, list) else [],
            "web_panel": [read_part(part) for part in web_panel] if isinstance(web_panel, list) else None,
            "overview": [read_part(part) for part in overview] if isinstance(overview, list) else None,
            "shapes": [s for s in (read_shape(shape) for shape in shapes if _holds(shape, shown)) if s is not None] if isinstance(shapes, list) else []}


# ------------------------------------------------------------------------------------------------------------ the formats


def _decimal(number: float) -> Decimal:
    """The number's shortest decimal form, as JSON writes it: 2.675 is 2.675, not the binary float just below it."""
    return Decimal(number) if isinstance(number, int) else Decimal(repr(float(number)))


def _rounded(number: float, decimals: int = 0) -> Decimal:
    """Rounded half away from zero (ROUND_HALF_UP in Python's decimal rounds halves away from zero), never to −0."""
    found = _decimal(number).quantize(Decimal(1).scaleb(-decimals), ROUND_HALF_UP)
    return abs(found) if found == 0 else found


def number_text(number: float, decimals: int = 0) -> str:
    """1234.5 is "1,235"; with 2 decimals, "1,234.50"."""
    return f"{_rounded(number, decimals):,.{decimals}f}"


def exact_price(price: float) -> str:
    """Whole mesos with separators: "1,380,000"."""
    return number_text(price)


def short_price(price: float) -> str:
    """Three significant figures with K, M or B: 744K, 1.38M; under 1,000, the whole mesos. Rounded on the exact figure."""
    whole = int(_rounded(price))
    if abs(whole) < 1000:
        return f"{whole:,}"
    figures = len(str(abs(whole))) - 1  # the power of ten of its first digit
    kept = int(Decimal(whole).scaleb(-(figures - 2)).quantize(Decimal(1), ROUND_HALF_UP))
    if abs(kept) >= 1000:  # 999,500 rounds up to 1,000,000
        figures, kept = figures + 1, kept // 10
    unit = min(figures // 3, 3)
    shown = Decimal(kept).scaleb(figures - 2 - 3 * unit)
    decimals = max(0, 2 - (figures - 3 * unit))
    return f"{shown:,.{decimals}f}{' KMB'[unit]}"


def price_text(price: float, approx: bool = False) -> str:
    return ("~" if approx else "") + short_price(price)


def price_range_text(low: float, high: float, approx: bool = False) -> str:
    """"744K – 1.38M"; `approx` puts ~ before it."""
    return f"{'~' if approx else ''}{short_price(low)} – {short_price(high)}"


def age_text(seconds: float) -> str:
    """How long ago: whole seconds under a minute ("53 s ago"), then minutes, hours and days, each rounded down."""
    whole = max(0, int(_decimal(seconds).to_integral_value(ROUND_FLOOR)))
    for size, unit in ((86_400, "d"), (3_600, "h"), (60, "min")):
        if whole >= size:
            return f"{whole // size} {unit} ago"
    return f"{whole} s ago"


def clock_text(time: float, zone: str | tzinfo | None = None) -> str:
    """A moment (UTC seconds since 1970, in the years 1 to 9999, as a value's `time` is) as date and time to the minute in a
    time zone, by default the computer's: "2026-12-15 14:03". Within a day of the first or last moment of those years, where
    a zone's time could fall outside them, it is written in UTC followed by " UTC"; so is any moment the system cannot put
    in the computer's zone (Windows cannot before 1970), and so is every moment when the zone is a name this computer does
    not know (an unknown or malformed name, or no time zone data at all). Never raises for a time in those years."""
    unknown = False
    if isinstance(zone, str):
        try:
            zone = timezone.utc if zone == "UTC" else ZoneInfo(zone)
        except (ZoneInfoNotFoundError, ValueError):  # ValueError: a name that is not a usable path, such as "../x"
            unknown = True
    whole = int(_decimal(time).to_integral_value(ROUND_FLOOR))
    moment = datetime(1970, 1, 1, tzinfo=timezone.utc) + timedelta(seconds=whole)
    written = lambda m: f"{m.year:04}-{m.month:02}-{m.day:02} {m.hour:02}:{m.minute:02}"  # noqa: E731  (strftime's %Y gives "1" on Linux)
    if zone is timezone.utc:
        return written(moment)
    if unknown or not EARLIEST_TIME + 86_400 <= whole <= LATEST_TIME - 86_400:
        return written(moment) + " UTC"
    try:
        return written(moment.astimezone(zone) if zone is not None else moment.astimezone())
    except (OverflowError, OSError, ValueError):
        return written(moment) + " UTC"
