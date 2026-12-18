"""LeafPeek's look: colours, tones, type, spacing and corners, shared by the overlay and the web pages (docs/look.md).

Every value comes from `look.json` beside this file; nothing here names a colour itself. The web pages read the same values
from `look.css`, which `python -m leafpeek.look.build` writes from the JSON.

Sizes are returned as written: interface pixels for the overlay, before any scale (docs/look.md, "Units"). The host
multiplies them by the interface scale and the text size, and the canvas by its own scale, and only the canvas rounds.
"""

from __future__ import annotations

import json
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


def _need(found: dict, names: tuple[str, ...], where: str) -> None:
    if not isinstance(found, dict):
        raise ValueError(f"look.json: {where} is not an object")
    missing = [name for name in names if name not in found]
    if missing:
        raise ValueError(f"look.json: {where} has no {', '.join(missing)}")


def resolve(theme: dict, value: Any, where: str) -> str:
    """A theme's colour value as a hex: a hex itself, or the name of one of its colours or tones."""
    if isinstance(value, str) and _HEX.fullmatch(value):
        return value
    if not isinstance(value, str):
        raise ValueError(f"look.json: {where} is {value!r}, not a colour")
    if value in theme["colours"]:
        return theme["colours"][value]["hex"]
    if value in theme["tones"] and value != theme["tones"][value]["colour"]:
        return resolve(theme, theme["tones"][value]["colour"], where)
    raise ValueError(f"look.json: {where} is {value!r}, neither a hex in capitals (#RRGGBB) nor a colour's name")


def check(data: Any) -> dict:
    """Raises ValueError naming the first thing wrong in the look's data; returns it unchanged."""
    _need(data, ("themes", "faces", "steps", "spacing", "corners", "sizes", "opacities"), "the file")
    _need(data["themes"], (THEME,), "themes")
    for theme_name, theme in data["themes"].items():
        where = f"themes.{theme_name}"
        _need(theme, ("colours", "tones", "strengths", "with_opacity"), where)
        _need(theme["colours"], COLOURS, f"{where}.colours")
        for name, colour in theme["colours"].items():
            if not isinstance(colour, dict) or not _HEX.fullmatch(str(colour.get("hex"))):
                raise ValueError(f"look.json: {where}.colours.{name} needs a hex in capitals (#RRGGBB)")
        _need(theme["tones"], TONES, f"{where}.tones")
        for name, tone in theme["tones"].items():
            _need(tone, ("colour", "chip_text", "means"), f"{where}.tones.{name}")
            for key in ("colour", "chip_fill", "chip_text"):
                if key in tone:
                    resolve(theme, tone[key], f"{where}.tones.{name}.{key}")
        _need(theme["strengths"], WITH_STRENGTH, f"{where}.strengths")
        for name, levels in theme["strengths"].items():
            _need(levels, ("1", "2"), f"{where}.strengths.{name}")
            for level, chip in levels.items():
                _need(chip, ("fill", "text"), f"{where}.strengths.{name}.{level}")
                for key in ("fill", "text"):
                    resolve(theme, chip[key], f"{where}.strengths.{name}.{level}.{key}")
        for name, entry in theme["with_opacity"].items():
            _need(entry, ("colour", "opacity"), f"{where}.with_opacity.{name}")
            resolve(theme, entry["colour"], f"{where}.with_opacity.{name}")
            if not 0 <= entry["opacity"] <= 1:
                raise ValueError(f"look.json: {where}.with_opacity.{name}.opacity is not between 0 and 1")
    _need(data["faces"], FACES, "faces")
    for name, face in data["faces"].items():
        _need(face, ("web", "mac", "windows"), f"faces.{name}")
    _need(data["steps"], STEPS, "steps")
    for name, step in data["steps"].items():
        _need(step, ("face", "weight", "overlay", "web"), f"steps.{name}")
        if step["face"] not in data["faces"]:
            raise ValueError(f"look.json: steps.{name}.face is {step['face']!r}, not a face")
        if step["overlay"] is not None:
            _need(step["overlay"], ("size", "line"), f"steps.{name}.overlay")
        _need(step["web"], ("size", "line", "tracking"), f"steps.{name}.web")
    if not isinstance(data["spacing"], list) or not all(isinstance(n, (int, float)) for n in data["spacing"]):
        raise ValueError("look.json: spacing is not a list of numbers")
    _need(data["corners"], CORNERS, "corners")
    for name, corner in data["corners"].items():
        _need(corner, ("large", "small", "css"), f"corners.{name}")
    _need(data["sizes"], SIZES, "sizes")
    _need(data["opacities"], ("dimmed",), "opacities")
    return data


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
