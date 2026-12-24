"""UI parts, tones and the new shapes, for a plugin's draw function (docs/plugins.md, "UI parts"). `leafpeek.plugin` exports them.

Every class checks its fields when made, with the host's own check (`leafpeek.host.ui_parts`), so a mistake raises
ValueError where it is made rather than as a refused drawing later. `message()` is its JSON as the protocol sends it,
leaving out the fields at their defaults.

A value (a table cell, a pair's right side, a stat's figure) is a `str` for text, an `int` or `float` for a number, or a
`Cell` for the rest.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, fields
from typing import Any

from leafpeek.host import ui_parts as checks
from leafpeek.host.ui_parts import ANCHORS, BIGGEST, LABEL_STYLES, MARKS, TIME_FORMS, Wrong  # noqa: F401  (for plugins' use)
from leafpeek.look import TONES

Action = tuple[str, str, Callable | None]  # (kind: click, input or page; id; what is called)


@dataclass(frozen=True)
class Button:
    """A button in a row or a value. A click calls `action`; `id` is what the click sends, by default the text."""

    text: str
    action: Callable[[], object]
    id: str | None = None

    @property
    def key(self) -> str:
        return self.text if self.id is None else self.id


def _without_defaults(item: Any, names: Iterable[str]) -> dict[str, Any]:
    """The named fields that are not at their defaults (None, False, or the field's own default)."""
    found = {}
    by_name = {f.name: f for f in fields(item)}
    for name in names:
        value = getattr(item, name)
        if value is None or value is False or value == by_name[name].default:
            continue
        found[name] = value
    return found


def _checked(check: Callable, message: Any) -> None:
    """The host's check of a message, as a ValueError naming the fault (`Wrong` is one)."""
    check(message, ())


def value_message(value: Any) -> Any:
    """A value as the protocol sends it."""
    if isinstance(value, Cell):
        return value.message()
    if isinstance(value, bool):
        raise ValueError("true or false is not a value: give a text or a Cell")
    if isinstance(value, (int, float)):
        return {"number": value}
    if isinstance(value, str):
        return value
    raise TypeError(f"a value is a text, a number or a Cell, not {type(value).__name__}")


def _value_actions(value: Any) -> list[Action]:
    return value.actions() if isinstance(value, Cell) else []


class Part:
    """What every part has: `message()` and `actions()`, the ids it can send and what each calls."""

    def message(self) -> dict[str, Any]:
        raise NotImplementedError

    def actions(self) -> list[Action]:
        return []

    def __post_init__(self) -> None:
        _checked(checks.check_part, self.message())


@dataclass(frozen=True)
class Cell:
    """A value with more than text or a number (docs/plugins.md, "Values"). At most one of text, number, price, price_range,
    time and button; at least one of them or spark. `item`, the game's ID or an item's exact name, shows the item's icon beside the
    text or button, in a table's cell only."""

    text: str | None = None
    number: float | None = None
    decimals: int | None = None
    price: float | None = None
    approx: bool = False
    price_range: tuple[float, float] | None = None
    time: float | None = None
    time_form: str | None = None
    button: Button | None = None
    spark: Sequence[float] | None = None
    unit: str | None = None
    note: str | None = None
    tone: str | None = None
    strength: int | None = None
    mark: str | None = None
    chip: bool = False
    hint: str | None = None
    item: int | str | None = None

    def __post_init__(self) -> None:
        if self.button is not None and not isinstance(self.button, Button):
            raise TypeError("a Cell's button is a Button")
        checks.check_value(self.message(), (), cell=True)  # where it goes is not known yet: Stat and Pairs refuse an item

    def message(self) -> dict[str, Any]:
        found = _without_defaults(self, [f.name for f in fields(self)])
        if "price_range" in found:
            found["price_range"] = list(found["price_range"])
        if "spark" in found:
            found["spark"] = list(found["spark"])
        if "button" in found:
            found["button"] = {"text": self.button.text, "id": self.button.key}
        return found

    def actions(self) -> list[Action]:
        return [("click", self.button.key, self.button.action)] if self.button is not None else []


@dataclass(frozen=True)
class Pairs(Part):
    """Lines of a label and a value, the values right-aligned. `pairs` is a list of (label, value)."""

    pairs: Sequence[tuple[str, Any]]
    tone: str | None = None

    def message(self) -> dict[str, Any]:
        return {"type": "pairs", "pairs": [{"label": label, "value": value_message(value)} for label, value in self.pairs],
                **_without_defaults(self, ["tone"])}

    def actions(self) -> list[Action]:
        return [action for _, value in self.pairs for action in _value_actions(value)]


@dataclass(frozen=True)
class Stat(Part):
    """One figure with its label; its value's `unit` and `note` show under it."""

    label: str
    value: Any
    tone: str | None = None

    def message(self) -> dict[str, Any]:
        return {"type": "stat", "label": self.label, "value": value_message(self.value), **_without_defaults(self, ["tone"])}

    def actions(self) -> list[Action]:
        return _value_actions(self.value)


@dataclass(frozen=True)
class Progress(Part):
    """A bar: `fraction` from 0 to 1, or None when it is not known."""

    label: str
    fraction: float | None
    text: str | None = None
    tone: str | None = None

    def message(self) -> dict[str, Any]:
        return {"type": "progress", "label": self.label, "fraction": self.fraction, **_without_defaults(self, ["text", "tone"])}


@dataclass(frozen=True)
class Notice(Part):
    text: str
    tone: str | None = None  # a notice's default tone is info

    def message(self) -> dict[str, Any]:
        return {"type": "notice", "text": self.text, **_without_defaults(self, ["tone"])}


@dataclass(frozen=True)
class TableRow:
    """A table's row: one value per column. With `id`, a click on it sends that id and calls `action`; `detail` holds parts
    shown under it when it is clicked (on the web)."""

    cells: Sequence[Any]
    id: str | None = None
    detail: Sequence[Part] = ()
    tone: str | None = None
    action: Callable[[], object] | None = None

    def __post_init__(self) -> None:
        if self.action is not None and self.id is None:
            raise ValueError("a table row with an action needs an id")
        message = self.message()
        _checked(checks.check_part, {"type": "table", "columns": [""] * max(len(self.cells), 1), "rows": [message]})

    def message(self) -> dict[str, Any]:
        found = {"cells": [value_message(cell) for cell in self.cells], **_without_defaults(self, ["id", "tone"])}
        if self.detail:
            found["detail"] = [part.message() for part in self.detail]
        return found

    def actions(self) -> list[Action]:
        own = [("click", self.id, self.action)] if self.id is not None else []
        return own + [a for cell in self.cells for a in _value_actions(cell)] + [a for part in self.detail for a in part.actions()]


@dataclass(frozen=True)
class Table(Part):
    """Rows under column titles. A paged table (`id`, `total`, `offset`) holds only the page shown; a display asking for
    another page calls `page` with the wanted offset, and the plugin draws that page next. `sort` is the column (from 0) it
    is sorted by."""

    columns: Sequence[str]
    rows: Sequence[TableRow | Sequence[Any]]
    title: str | None = None
    sort: int | None = None
    descending: bool = False
    empty: str | None = None
    id: str | None = None
    total: int | None = None
    offset: int | None = None
    page: Callable[[int], object] | None = None
    tone: str | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "rows", tuple(row if isinstance(row, TableRow) else TableRow(tuple(row)) for row in self.rows))
        if self.page is not None and self.id is None:
            raise ValueError("a table that pages needs an id, total and offset")
        super().__post_init__()

    def message(self) -> dict[str, Any]:
        found = {"type": "table", "columns": list(self.columns), "rows": [row.message() for row in self.rows],
                 **_without_defaults(self, ["title", "empty", "id", "total", "offset", "tone"])}
        if self.id is not None:  # an offset of 0 is still sent
            found["offset"] = self.offset
        if self.sort is not None:
            found["sort"] = {"column": self.sort, **({"descending": True} if self.descending else {})}
        return found

    def actions(self) -> list[Action]:
        own = [("page", self.id, self.page)] if self.id is not None else []
        return own + [action for row in self.rows for action in row.actions()]


@dataclass(frozen=True)
class Section(Part):
    """A titled group of parts (a card on the web); `folded` starts it closed."""

    title: str
    parts: Sequence[Part]
    folded: bool = False
    tone: str | None = None

    def message(self) -> dict[str, Any]:
        return {"type": "section", "title": self.title, "parts": [part.message() for part in self.parts],
                **_without_defaults(self, ["folded", "tone"])}

    def actions(self) -> list[Action]:
        return [action for part in self.parts for action in part.actions()]


@dataclass(frozen=True)
class Series:
    """A chart's series: `points` are (time, value); `style` "line" or "dots"; its mark shows in the legend and as each dot."""

    name: str
    points: Sequence[tuple[float, float]]
    style: str | None = None
    tone: str | None = None
    mark: str | None = None

    def __post_init__(self) -> None:
        _checked(checks.check_part, {"type": "chart", "series": [self.message()]})

    def message(self) -> dict[str, Any]:
        return {"name": self.name, "points": [list(point) for point in self.points], **_without_defaults(self, ["style", "tone", "mark"])}


@dataclass(frozen=True)
class Band:
    """A chart's shaded usual range: `points` are (time, low, high)."""

    name: str
    points: Sequence[tuple[float, float, float]]

    def __post_init__(self) -> None:
        _checked(checks.check_part, {"type": "chart", "series": [], "band": self.message()})

    def message(self) -> dict[str, Any]:
        return {"name": self.name, "points": [list(point) for point in self.points]}


@dataclass(frozen=True)
class Reference:
    """A horizontal line across a chart."""

    name: str
    value: float
    tone: str | None = None

    def __post_init__(self) -> None:
        _checked(checks.check_part, {"type": "chart", "series": [], "references": [self.message()]})

    def message(self) -> dict[str, Any]:
        return {"name": self.name, "value": self.value, **_without_defaults(self, ["tone"])}


@dataclass(frozen=True)
class TimeRange:
    """A choice of how far back a chart shows: `seconds`, or None for all of it."""

    text: str
    seconds: float | None

    def __post_init__(self) -> None:
        _checked(checks.check_part, {"type": "chart", "series": [], "ranges": [self.message()]})

    def message(self) -> dict[str, Any]:
        return {"text": self.text, "seconds": self.seconds}


@dataclass(frozen=True)
class Chart(Part):
    """Series over time, with an optional band, reference lines and range choices. `clip` is (low, high), either None, to
    keep one far-off point from flattening the rest."""

    series: Sequence[Series]
    title: str | None = None
    kind: str | None = None
    unit: str | None = None
    band: Band | None = None
    references: Sequence[Reference] = ()
    ranges: Sequence[TimeRange] = ()
    range: int | None = None
    end: float | None = None
    empty: str | None = None
    clip: tuple[float | None, float | None] | None = None
    tone: str | None = None

    def message(self) -> dict[str, Any]:
        found = {"type": "chart", "series": [s.message() for s in self.series],
                 **_without_defaults(self, ["title", "kind", "unit", "range", "end", "empty", "tone"])}
        if self.band is not None:
            found["band"] = self.band.message()
        if self.references:
            found["references"] = [r.message() for r in self.references]
        if self.ranges:
            found["ranges"] = [r.message() for r in self.ranges]
        if self.clip is not None:
            found["clip"] = {key: n for key, n in zip(("low", "high"), self.clip) if n is not None}
        return found


@dataclass(frozen=True)
class Choice:
    id: str
    text: str
    count: float | None = None

    def __post_init__(self) -> None:
        _checked(checks.check_part, {"type": "chips", "choices": [self.message()]})

    def message(self) -> dict[str, Any]:
        return {"id": self.id, "text": self.text, **_without_defaults(self, ["count"])}


@dataclass(frozen=True)
class Chips(Part):
    """Choices, one of them `chosen`. A click on one calls `action` with its id."""

    choices: Sequence[Choice]
    chosen: str | None = None
    action: Callable[[str], object] | None = None
    tone: str | None = None

    def message(self) -> dict[str, Any]:
        return {"type": "chips", "choices": [c.message() for c in self.choices], **_without_defaults(self, ["chosen", "tone"])}

    def actions(self) -> list[Action]:
        act = self.action
        return [("click", c.id, (lambda chosen=c.id: act(chosen)) if act is not None else None) for c in self.choices]


@dataclass(frozen=True)
class Input(Part):
    """A text box and its button. What the player types reaches `action`, after the button or Enter. The overlay draws none."""

    id: str
    button: str
    action: Callable[[str], object]
    placeholder: str | None = None
    value: str | None = None
    tone: str | None = None

    def message(self) -> dict[str, Any]:
        return {"type": "input", "id": self.id, "button": self.button, **_without_defaults(self, ["placeholder", "value", "tone"])}

    def actions(self) -> list[Action]:
        return [("input", self.id, self.action)]


class Row(Part):
    """A line of the plugin's panel: text and buttons. The host decides where the panel is.

    `Row(*parts, colour=…)` (or no colour, tone or mark) is today's row: drawn monospaced, so columns padded with spaces line
    up, in its colour. `Row(*parts, tone=…, mark=…, mono=False, wrap=False)` is a `row` part, drawn in the interface font
    unless `mono`. With `wrap=True` a row too long for one line is drawn on as many lines as it needs, broken at spaces,
    instead of being cut with "…"; only a `row` part takes it, so a colour with `wrap` is refused."""

    def __init__(self, *parts: str | Button, colour: str | None = None, tone: str | None = None, mark: str | None = None,
                 mono: bool = False, wrap: bool = False) -> None:
        if colour is not None and (tone is not None or mark is not None or wrap):
            raise TypeError("a Row has a colour (today's row) or a tone, mark and wrap, not both")
        self.parts, self.tone, self.mark, self.mono, self.wrap = parts, tone, mark, mono, wrap
        self.typed = tone is not None or mark is not None or wrap or (mono and colour is None)
        self.colour = None if self.typed else (colour if colour is not None else checks.OLD_ROW)
        if self.typed:
            Part.__post_init__(self)

    def _pieces(self) -> list[dict[str, str]]:
        return [{"button": p.text, "id": p.key} if isinstance(p, Button) else {"text": str(p)} for p in self.parts]

    def message(self) -> dict[str, Any]:
        if not self.typed:
            return {"parts": self._pieces(), "colour": self.colour}
        found: dict[str, Any] = {"type": "row", "pieces": self._pieces()}
        for name in ("mono", "wrap", "mark", "tone"):
            if getattr(self, name):
                found[name] = getattr(self, name)
        return found

    def actions(self) -> list[Action]:
        return [("click", p.key, p.action) for p in self.parts if isinstance(p, Button)]


class Shape:
    """A shape of the new kind: `message()` is its JSON."""

    def message(self) -> dict[str, Any]:
        raise NotImplementedError

    def __post_init__(self) -> None:
        _checked(checks.check_shape, self.message())


@dataclass(frozen=True)
class Outline(Shape):
    """A rectangle's edge on the game's picture, in its pixels: in a tone, or in `colour` for a colour the game itself uses."""

    x: float
    y: float
    width: float
    height: float
    tone: str | None = None
    thickness: int = 1
    colour: str | None = None

    def message(self) -> dict[str, Any]:
        return {"shape": "outline", "x": self.x, "y": self.y, "width": self.width, "height": self.height,
                **_without_defaults(self, ["tone", "thickness", "colour"])}


@dataclass(frozen=True)
class Label(Shape):
    """Text on the game's picture. `plain`: the tone's colour on LeafPeek's dark backing; `chip`: filled with the tone's colour
    (or `background`). `anchor` says which corner (x, y) is."""

    x: float
    y: float
    text: str
    tone: str | None = None
    strength: int | None = None
    mark: str | None = None
    style: str = "plain"
    size: float = 12
    anchor: str = "top-left"
    colour: str | None = None
    background: str | None = None

    def message(self) -> dict[str, Any]:
        return {"shape": "label", "x": self.x, "y": self.y, "text": self.text,
                **_without_defaults(self, ["tone", "strength", "mark", "style", "size", "anchor", "colour", "background"])}


@dataclass(frozen=True)
class Line(Shape):
    """A line on the game's picture. `Line(x1, y1, x2, y2, colour)` works as before; with neither a tone nor a colour it is
    today's green."""

    x1: float
    y1: float
    x2: float
    y2: float
    colour: str | None = None
    tone: str | None = None
    thickness: int = 1

    def message(self) -> dict[str, Any]:
        found = {"shape": "line", "x1": self.x1, "y1": self.y1, "x2": self.x2, "y2": self.y2,
                 **_without_defaults(self, ["tone", "thickness", "colour"])}
        if self.tone is None and self.colour is None:
            found["colour"] = checks.OLD_BOX
        return found


def actions_of(items: Iterable[Any]) -> dict[str, dict[str, Callable | None]]:
    """Every id the parts can send, by kind (click, input, page). ValueError for two things with one id."""
    found: dict[str, dict[str, Callable | None]] = {"click": {}, "input": {}, "page": {}}
    seen: set[str] = set()
    for item in items:
        for kind, key, action in item.actions() if isinstance(item, Part) else []:
            if key in seen:
                raise ValueError(f"two things have the id {key!r}")
            seen.add(key)
            found[kind][key] = action
    return found


def with_card(actions: dict[str, dict[str, Callable | None]], parts: Iterable[Any]) -> dict[str, dict[str, Callable | None]]:
    """`actions` with those of the plugin's own card on the Overview. An id may stand in both when it does the same there: the same kind, and an equal
    function. ValueError for one that would do something else, and for two things with one id within the card."""
    card = actions_of(parts)
    for kind, own in card.items():
        for key, action in own.items():
            if any(key in others and (other != kind or others[key] != action) for other, others in actions.items()):
                raise ValueError(f"the id {key!r} would do something else here than elsewhere in the plugin")
    return {kind: {**actions[kind], **own} for kind, own in card.items()}


__all__ = ["BIGGEST", "MARKS", "TIME_FORMS", "TONES", "Band", "Button", "Cell", "Chart", "Chips", "Choice", "Input", "Label", "Line",
           "Notice", "Outline", "Pairs", "Part", "Progress", "Reference", "Row", "Section", "Series", "Shape", "Stat", "Table",
           "TableRow", "TimeRange", "actions_of", "value_message", "with_card"]
