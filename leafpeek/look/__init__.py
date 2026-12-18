"""LeafPeek's look: colours, tones, type, spacing and corners, shared by the overlay and the web pages (docs/look.md).

Every value comes from `look.json` beside this file; nothing here names a colour itself. The web pages read the same values
from `look.css`, which `python -m leafpeek.look.build` writes from the JSON.

Sizes are returned as written: interface pixels for the overlay, before any scale (docs/look.md, "Units"). The host
multiplies them by the interface scale and the text size, and the canvas by its own scale, and only the canvas rounds.
"""

from __future__ import annotations

import json
import math
import re
from collections.abc import Iterator
from dataclasses import dataclass
from importlib import resources
from pathlib import Path
from typing import Any

THEME = "dark"  # the only theme for now (owner, 2026-12-15)
FILES = ("look.json", "look.css", "mark.svg")  # the files packaged beside this one, readable with `text`
COLOURS = ("canopy", "understory", "bark", "vellum", "lichen", "moss", "lantern", "loam")
TONES = ("good", "bad", "warning", "unknown", "remembered", "info", "neutral")
WITH_STRENGTH = ("good", "bad")
STEPS = ("caption", "small", "body", "label", "chip", "title", "figure", "display", "mono")
FACES = ("system", "mono")
CORNERS = ("surface", "button", "chip", "mark")
SIZES = ("border", "outline-1", "outline-2", "focus-width", "focus-offset", "hit-target")
_HEX = re.compile(r"#[0-9A-F]{6}")
_CSS_NAME = re.compile(r"[a-z][a-z0-9-]*")  # after its `--`


@dataclass(frozen=True)
class Colour:
    hex: str  # "#RRGGBB", capitals
    red: int
    green: int
    blue: int
    opacity: float = 1.0


@dataclass(frozen=True)
class Tone:
    colour: Colour  # the tone's own colour, for text and marks on a surface
    fill: Colour  # a chip's fill at the strength asked for
    text: Colour  # the text on that fill
    mark: str | None  # shown beside the colour, so that colour is never the only signal
    price_mark: str | None  # in place of the mark, for a price against the usual one
    shows_age: bool  # its mark is how long ago it was read ("12 s ago")


@dataclass(frozen=True)
class Step:
    """A type step on the overlay: the font's em size and the line's height, in interface pixels."""
    size: float
    line: float
    weight: int  # a CSS weight; `weight_name` gives the canvases' name for it
    face: str  # "system" or "mono"


@dataclass(frozen=True)
class Face:
    web: str  # a CSS font-family list
    mac: str  # which of the Mac's system fonts
    windows: str  # a GDI font name


@dataclass(frozen=True)
class Corners:
    large: float  # top-left and bottom-right: the leaf
    small: float  # top-right and bottom-left


def _colour(hex_text: str, opacity: float = 1.0) -> Colour:
    return Colour(hex_text, int(hex_text[1:3], 16), int(hex_text[3:5], 16), int(hex_text[5:7], 16), opacity)


def _wrong(path: str, value: Any, wanted: str) -> ValueError:
    """The error for one value, shown as look.json writes it, so that "12" (text) and 12 look different."""
    return ValueError(f"look.json: {path} is {json.dumps(value, ensure_ascii=False)}, not {wanted}")


def _need(found: Any, names: tuple[str, ...], path: str) -> None:
    """`found` is an object that has every one of `names`. `path` is its key, or "" for the whole file."""
    if not isinstance(found, dict):
        raise ValueError(f"look.json: {path or 'the file'} is not an object")
    missing = [f"{path}.{name}" if path else name for name in names if name not in found]
    if missing:
        raise ValueError(f"look.json: {', '.join(missing)} {'is' if len(missing) == 1 else 'are'} missing")


def _number(value: Any, path: str, *, above: float | None = None, at_least: float | None = None, at_most: float | None = None) -> None:
    """A finite JSON number. `true` is not one, though Python counts it as 1, and neither is text that looks like one."""
    try:
        finite = isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)
    except OverflowError:  # a whole number too large for a float
        finite = False
    if not finite:
        raise _wrong(path, value, "a number")
    if above is not None and value <= above:
        raise _wrong(path, value, f"a number above {above}")
    if at_least is not None and value < at_least:
        raise _wrong(path, value, f"a number of {at_least} or more")
    if at_most is not None and value > at_most:
        raise _wrong(path, value, f"a number of {at_most} or less")


def _text(value: Any, path: str) -> None:
    """Text that fits in one cell of docs/look.md's tables."""
    if not isinstance(value, str) or value.splitlines() not in ([], [value]) or "|" in value:
        raise _wrong(path, value, "text on one line without |")


def resolve(theme: dict, value: Any, where: str, *, followed: tuple[str, ...] = ()) -> str:
    """A theme's colour value as a hex: a hex itself, or the name of one of its colours or tones. `followed` holds the tones whose
    names led here, so that tones naming each other are refused and not followed for ever."""
    if isinstance(value, str) and _HEX.fullmatch(value):
        return value
    if not isinstance(value, str):
        raise ValueError(f"look.json: {where} is {value!r}, not a colour")
    if value in theme["colours"]:
        return theme["colours"][value]["hex"]
    if value in followed:
        raise ValueError(f"look.json: {where} leads to a loop of names: {' → '.join((*followed, value))}")
    if value in theme["tones"]:
        return resolve(theme, theme["tones"][value]["colour"], where, followed=(*followed, value))
    raise ValueError(f"look.json: {where} is {value!r}, neither a hex in capitals (#RRGGBB) nor a colour's name")


def check(data: Any) -> dict:
    """Raises ValueError naming, by its key, the first thing wrong in the look's data; returns it unchanged. It checks every value
    that this module and `leafpeek.look.build` use, so that neither can fail on data it has passed. Keys the look does not know
    are allowed."""
    _need(data, ("themes", "faces", "steps", "spacing", "corners", "sizes", "opacities"), "")
    _need(data["themes"], (THEME,), "themes")
    for theme_name, theme in data["themes"].items():
        _check_theme(theme, f"themes.{theme_name}")
    _need(data["faces"], FACES, "faces")
    for name, entry in data["faces"].items():
        _need(entry, ("web", "mac", "windows"), f"faces.{name}")
        for key in ("web", "mac", "windows"):
            _text(entry[key], f"faces.{name}.{key}")
    _need(data["steps"], STEPS, "steps")
    for name, entry in data["steps"].items():
        _check_step(entry, f"steps.{name}", data["faces"])
    if not isinstance(data["spacing"], list):
        raise ValueError("look.json: spacing is not a list of numbers")
    for n, value in enumerate(data["spacing"]):
        _number(value, f"spacing.{n}", above=0)
    _need(data["corners"], CORNERS, "corners")
    for name, entry in data["corners"].items():
        path = f"corners.{name}"
        _need(entry, ("large", "small", "css", "use"), path)
        _number(entry["large"], f"{path}.large", at_least=0)
        _number(entry["small"], f"{path}.small", at_least=0)
        _text(entry["css"], f"{path}.css")
        _text(entry["use"], f"{path}.use")
    _need(data["sizes"], SIZES, "sizes")
    for name, entry in data["sizes"].items():
        path = f"sizes.{name}"
        _need(entry, ("value", "css", "use"), path)
        _number(entry["value"], f"{path}.value", at_least=0)
        if entry["css"] is not None:  # null: the web has no variable for it
            _text(entry["css"], f"{path}.css")
        _text(entry["use"], f"{path}.use")
    _need(data["opacities"], ("dimmed",), "opacities")
    for name, entry in data["opacities"].items():
        _need(entry, ("value", "use"), f"opacities.{name}")
        _number(entry["value"], f"opacities.{name}.value", at_least=0, at_most=1)
        _text(entry["use"], f"opacities.{name}.use")
    for theme_name in data["themes"]:
        _check_css_names(data, theme_name)
    return data


def _check_theme(theme: Any, where: str) -> None:
    """One theme: first what each entry holds, then that every colour named leads to a hex, so that `resolve` only reads entries
    already checked."""
    _need(theme, ("colours", "tones", "strengths", "with_opacity"), where)
    _need(theme["colours"], COLOURS, f"{where}.colours")
    for name, entry in theme["colours"].items():
        path = f"{where}.colours.{name}"
        _need(entry, ("hex", "use"), path)
        if not isinstance(entry["hex"], str) or not _HEX.fullmatch(entry["hex"]):
            raise _wrong(f"{path}.hex", entry["hex"], "a hex in capitals (#RRGGBB)")
        _text(entry["use"], f"{path}.use")
    _need(theme["tones"], TONES, f"{where}.tones")
    for name, entry in theme["tones"].items():
        path = f"{where}.tones.{name}"
        _need(entry, ("colour", "chip_text", "means"), path)
        _text(entry["means"], f"{path}.means")
        for key in ("mark", "price_mark"):
            if entry.get(key) is not None:
                _text(entry[key], f"{path}.{key}")
        if not isinstance(entry.get("shows_age", False), bool):
            raise _wrong(f"{path}.shows_age", entry["shows_age"], "true or false")
    _need(theme["strengths"], WITH_STRENGTH, f"{where}.strengths")
    for name, levels in theme["strengths"].items():
        path = f"{where}.strengths.{name}"
        if name not in WITH_STRENGTH:
            raise ValueError(f"look.json: {path} is not a tone with strengths: only {' and '.join(WITH_STRENGTH)} are")
        _need(levels, ("1", "2"), path)
        for level, chip in levels.items():
            if level not in ("1", "2"):
                raise ValueError(f"look.json: {path}.{level} is not a strength: only 1 and 2 are given, and 3 is the tone's own colour")
            _need(chip, ("fill", "text"), f"{path}.{level}")
    _need(theme["with_opacity"], (), f"{where}.with_opacity")
    for name, entry in theme["with_opacity"].items():
        path = f"{where}.with_opacity.{name}"
        _need(entry, ("colour", "opacity", "use"), path)
        _number(entry["opacity"], f"{path}.opacity", at_least=0, at_most=1)
        _text(entry["use"], f"{path}.use")

    for name, entry in theme["tones"].items():
        for key in ("colour", "chip_fill", "chip_text"):
            if key in entry:
                resolve(theme, entry[key], f"{where}.tones.{name}.{key}")
    for name, levels in theme["strengths"].items():
        for level, chip in levels.items():
            for key in ("fill", "text"):
                resolve(theme, chip[key], f"{where}.strengths.{name}.{level}.{key}")
    for name, entry in theme["with_opacity"].items():
        resolve(theme, entry["colour"], f"{where}.with_opacity.{name}.colour")


def _check_step(entry: Any, path: str, faces: dict) -> None:
    _need(entry, ("face", "weight", "overlay", "web", "use"), path)
    if not isinstance(entry["face"], str) or entry["face"] not in faces:
        raise _wrong(f"{path}.face", entry["face"], "a face")
    weight = entry["weight"]
    if not isinstance(weight, int) or isinstance(weight, bool) or not 1 <= weight <= 1000:
        raise _wrong(f"{path}.weight", weight, "a whole number from 1 to 1000")
    if entry["overlay"] is not None:  # null: the step is for the web only
        _need(entry["overlay"], ("size", "line"), f"{path}.overlay")
    _need(entry["web"], ("size", "line", "tracking"), f"{path}.web")
    for place in ("overlay", "web"):
        for key in ("size", "line"):
            if entry[place] is not None:
                _number(entry[place][key], f"{path}.{place}.{key}", above=0)
    _number(entry["web"]["tracking"], f"{path}.web.tracking")
    _text(entry["use"], f"{path}.use")


def _check_css_names(data: dict, theme_name: str) -> None:
    """Every name look.css declares is a CSS name, and none is declared twice: the second would win without a word."""
    keys: dict[str, str] = {}  # each name, and the key it came from
    for _, declarations in css_declarations(data, theme_name):
        for name, key, _ in declarations:
            if not _CSS_NAME.fullmatch(name):
                raise ValueError(f"look.json: {key} gives the CSS name {f'--{name}'!r}, which is not one: a lowercase letter, then lowercase "
                                 "letters, digits and hyphens")
            if name in keys:
                raise ValueError(f"look.json: --{name} comes from both {keys[name]} and {key}")
            keys[name] = key


def number(value: float) -> str:
    """1 as "1", 1.45 as "1.45": a whole number without its ".0"."""
    return str(int(value)) if float(value).is_integer() else repr(float(value))


def tracking(value: float) -> str:
    return "0" if value == 0 else f"{number(value)}em"


def _rgba(hex_text: str, opacity: float) -> str:
    return f"rgba({int(hex_text[1:3], 16)}, {int(hex_text[3:5], 16)}, {int(hex_text[5:7], 16)}, {number(opacity)})"


def css_declarations(data: dict, theme_name: str = THEME) -> list[tuple[str, list[tuple[str, str, str]]]]:
    """What look.css declares, in its order: each section's comment, and its declarations as (the CSS name without its `--`, the
    key in look.json it comes from, the value). `leafpeek.look.build` writes the file from this, and `check` looks for names
    given twice in it, so the names checked are the names written. The data's types must have been checked."""
    theme, where = data["themes"][theme_name], f"themes.{theme_name}"

    def tones() -> Iterator[tuple[str, str, str]]:
        for name, tone in theme["tones"].items():
            key = f"{where}.tones.{name}"
            yield name, key, resolve(theme, tone["colour"], key)
            yield f"{name}-chip", key, resolve(theme, tone.get("chip_fill", tone["colour"]), key)
            yield f"{name}-chip-text", key, resolve(theme, tone["chip_text"], key)

    def strengths() -> Iterator[tuple[str, str, str]]:
        for name, levels in theme["strengths"].items():
            tone = theme["tones"][name]
            chips = [(level, chip["fill"], chip["text"], f"{where}.strengths.{name}.{level}") for level, chip in sorted(levels.items())]
            for level, fill, text_colour, key in [*chips, ("3", tone.get("chip_fill", tone["colour"]), tone["chip_text"], f"{where}.tones.{name}")]:
                yield f"{name}-{level}", key, resolve(theme, fill, key)
                yield f"{name}-{level}-text", key, resolve(theme, text_colour, key)

    def opacities() -> Iterator[tuple[str, str, str]]:
        for name, entry in theme["with_opacity"].items():
            key = f"{where}.with_opacity.{name}"
            yield name, key, _rgba(resolve(theme, entry["colour"], key), entry["opacity"])
        for name, entry in data["opacities"].items():
            yield name, f"opacities.{name}", number(entry["value"])

    def type_steps() -> Iterator[tuple[str, str, str]]:
        yield "face", "faces.system.web", data["faces"]["system"]["web"]
        yield "mono", "faces.mono.web", data["faces"]["mono"]["web"]
        for name, entry in data["steps"].items():
            key, web = f"steps.{name}", entry["web"]
            yield f"type-{name}-size", key, f"{number(web['size'])}px"
            yield f"type-{name}-weight", key, str(entry["weight"])
            yield f"type-{name}-line", key, number(web["line"])
            yield f"type-{name}-tracking", key, tracking(web["tracking"])

    return [
        ("colours", [(name, f"{where}.colours.{name}", entry["hex"]) for name, entry in theme["colours"].items()]),
        ("tones: the colour, a chip's fill and the chip's text", list(tones())),
        ("strengths: deal scales, 3 is the tone's own colour", list(strengths())),
        ("colours with opacity, and opacities", list(opacities())),
        ("corners: top-left, top-right, bottom-right, bottom-left",
         [(c["css"], f"corners.{name}.css", " ".join(f"{number(c[size])}px" for size in ("large", "small", "large", "small")))
          for name, c in data["corners"].items()]),
        ("spacing", [(f"s{n}", f"spacing.{n - 1}", f"{number(value)}px") for n, value in enumerate(data["spacing"], 1)]),
        ("sizes", [(size["css"], f"sizes.{name}.css", f"{number(size['value'])}px") for name, size in data["sizes"].items()
                   if size["css"] is not None]),
        ("type", list(type_steps())),
    ]


def parse(content: str) -> Any:
    """look.json's text as data. A key written twice in one object raises ValueError naming it: JSON would keep the second and
    drop the first without a word."""
    twice: list[tuple[dict, str]] = []  # an object, and a key it was given twice

    def built(pairs: list[tuple[str, Any]]) -> dict:
        found: dict = {}
        for key, value in pairs:
            if key in found:
                twice.append((found, key))
            found[key] = value
        return found

    def first(value: Any, path: tuple[str, ...]) -> tuple[str, ...] | None:
        """The path of the first key written twice, from the top down."""
        key = next((key for holder, key in twice if holder is value), None)
        if key is not None:
            return (*path, key)
        inside = value.items() if isinstance(value, dict) else enumerate(value) if isinstance(value, list) else ()
        return next((found for key, entry in inside if (found := first(entry, (*path, str(key))))), None)

    data = json.loads(content, object_pairs_hook=built)
    if twice:
        raise ValueError(f"look.json: {'.'.join(first(data, ()))} is written twice")
    return data


def load(path: Path | None = None) -> dict:
    """The look's data, checked: the packaged file, or `path` (for tests)."""
    return check(parse(path.read_text(encoding="utf-8") if path is not None else text("look.json")))


def text(name: str) -> str:
    """The packaged text of `look.json`, `look.css` or `mark.svg`, from wherever LeafPeek is installed."""
    if name not in FILES:
        raise KeyError(f"{name!r} is not one of the look's files: {', '.join(FILES)}")
    return resources.files(__name__).joinpath(name).read_text(encoding="utf-8")


_DATA = load()
_THEME = _DATA["themes"][THEME]


def colour(name: str) -> Colour:
    """A named colour (canopy … loam), a tone's colour, or a colour with opacity (glass, line-soft …)."""
    if name in _THEME["with_opacity"]:
        entry = _THEME["with_opacity"][name]
        return _colour(resolve(_THEME, entry["colour"], name), entry["opacity"])
    if name in _THEME["colours"] or name in _THEME["tones"]:
        return _colour(resolve(_THEME, name, name))
    raise KeyError(f"no colour named {name!r}")


def tone(name: str, strength: int = 3) -> Tone:
    """A tone's colours and mark. `strength` 1 to 3 is for good and bad on a scale, such as a deal: 3 is the full colour."""
    if name not in _THEME["tones"]:
        raise KeyError(f"no tone named {name!r}")
    entry = _THEME["tones"][name]
    own = _colour(resolve(_THEME, entry["colour"], name))
    if strength == 3:
        fill, text_colour = resolve(_THEME, entry.get("chip_fill", entry["colour"]), name), resolve(_THEME, entry["chip_text"], name)
    elif name in _THEME["strengths"] and str(strength) in _THEME["strengths"][name]:
        chip = _THEME["strengths"][name][str(strength)]
        fill, text_colour = resolve(_THEME, chip["fill"], name), resolve(_THEME, chip["text"], name)
    else:
        raise ValueError(f"tone {name!r} has no strength {strength!r}" + ("" if name in WITH_STRENGTH else ": only good and bad have strengths"))
    return Tone(own, _colour(fill), _colour(text_colour), entry.get("mark"), entry.get("price_mark"), bool(entry.get("shows_age")))


def step(name: str) -> Step:
    """An overlay type step, in interface pixels."""
    if name not in _DATA["steps"]:
        raise KeyError(f"no type step named {name!r}")
    entry = _DATA["steps"][name]
    if entry["overlay"] is None:
        raise KeyError(f"type step {name!r} is web only")
    return Step(entry["overlay"]["size"], entry["overlay"]["line"], entry["weight"], entry["face"])


def face(name: str) -> Face:
    if name not in _DATA["faces"]:
        raise KeyError(f"no face named {name!r}")
    entry = _DATA["faces"][name]
    return Face(entry["web"], entry["mac"], entry["windows"])


def corners(kind: str) -> Corners:
    """The large and small radius of a surface, button, chip or the mark's leaf, in interface pixels."""
    if kind not in _DATA["corners"]:
        raise KeyError(f"no corners named {kind!r}")
    return Corners(_DATA["corners"][kind]["large"], _DATA["corners"][kind]["small"])


def weight_name(weight: int) -> str:
    """The canvases' named weight for a CSS weight: they have no 650, so it draws as semibold (spec Decision 2)."""
    if weight >= 700:
        return "bold"
    if weight >= 600:
        return "semibold"
    if weight >= 500:
        return "medium"
    return "regular"


def _size(name: str) -> float:
    return _DATA["sizes"][name]["value"]


SPACING = tuple(_DATA["spacing"])
BORDER = _size("border")
OUTLINES = (_size("outline-1"), _size("outline-2"))
FOCUS_WIDTH = _size("focus-width")
FOCUS_OFFSET = _size("focus-offset")
HIT_TARGET = _size("hit-target")  # at least this, times the interface scale, whatever the text size
DIMMED = _DATA["opacities"]["dimmed"]["value"]
