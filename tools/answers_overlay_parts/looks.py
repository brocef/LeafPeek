"""LeafPeek's look (leafpeek/look/): what the build writes from a look.json, also from ones with mistakes, and every value by its name. And what Python says of each letter of Unicode, on
which the texts above rest."""

from __future__ import annotations

import _sre  # type: ignore[import-not-found]
import hashlib
import json
import math
import random
import re
import unicodedata
from collections.abc import Iterator
from dataclasses import astuple
from typing import Any

import test_look

from leafpeek import look
from leafpeek.look import build

from .hiding import Case


def _look_file(content: str) -> dict[str, str]:
    try:
        data = look.check(look.parse(content))
        return {"css": build.css_text(data), "mark": build.mark_text(data), "tables": build.tables_text(data)}
    except ValueError as wrong:
        return {"wrong": str(wrong)}


def _look_tables(document: str, tables: str) -> str | None:
    try:
        return build.with_tables(document, tables)
    except ValueError as wrong:
        return f"wrong: {wrong}"


def _look_values() -> list[Any]:
    theme, data = look._THEME, look._DATA

    def colour(it: look.Colour) -> list[Any]:
        return [it.hex, it.red, it.green, it.blue, float(it.opacity)]

    def tone(name: str) -> list[Any]:
        full = look.tone(name)
        chips = [[colour(one.fill), colour(one.text)] for one in (look.tone(name, strength) for strength in ((1, 2, 3) if name in look.WITH_STRENGTH else (3,)))]
        return [name, colour(full.colour), chips, full.mark, full.price_mark, full.shows_age]

    steps = [name for name, step in data["steps"].items() if step["overlay"] is not None]
    return [
        [[name, colour(look.colour(name))] for name in sorted([*theme["colours"], *theme["with_opacity"]])],
        [tone(name) for name in sorted(theme["tones"])],
        [[name, float((its := look.step(name)).size), float(its.line), its.weight, its.face, look.weight_name(its.weight)] for name in sorted(steps)],
        [[name, *astuple(look.face(name))] for name in sorted(look.FACES)],
        [[name, *map(float, astuple(look.corners(name)))] for name in sorted(look.CORNERS)],
        [float(value) for value in (look.BORDER, *look.OUTLINES, look.HIT_TARGET, look.DIMMED)],
        [look.weight_name(weight) for weight in (1, 499, 500, 599, 600, 650, 699, 700, 900)],
    ]


def _letters(first: int, last: int) -> list[str]:
    """For each thing that Python says of a letter, the checksum of what it says of these."""
    letters = [chr(code) for code in range(first, last + 1) if not 0xD800 <= code < 0xE000]
    said = (str.isprintable, str.isalnum, str.isdecimal, str.isspace, lambda one: chr(_sre.unicode_tolower(ord(one))), str.casefold, lambda one: unicodedata.normalize("NFD", one),
            lambda one: unicodedata.normalize("NFC", one))
    return [hashlib.sha256("\n".join(str(ask(one)) for one in letters).encode()).hexdigest() for ask in said]


def _text(text: str) -> list[Any]:
    return [unicodedata.normalize("NFD", text), unicodedata.normalize("NFC", text), text.casefold(), text.split(), len(text), text[:3], repr(text)]


def _fractions(powers: list[list[int]]) -> list[str]:
    """Each number is a whole one times a power of two, so that no text of it stands in the question."""
    return [repr(math.ldexp(whole, power)) for whole, power in powers]


ASKED = {"fractions": _fractions, "look_file": _look_file, "look_tables": _look_tables, "look_values": _look_values, "letters": _letters, "text": _text}

# ---------------------------------------------------------------------------------------------------------------------------- the cases

WHOLE = look.text("look.json")
VALUES = [None, True, False, 0, 1, -1, 2, 3, 12, 0.5, 1.0, 1.5, 1e300, 700, "", "x", "good", "canopy", "bark", "unknown", "#7FD68A", "#7fd68a", "#12345", "leaf-chip", "Leaf", "a|b", "a\nb", "ä", [], {},
          [1, 2], {"1": {}}, {"colour": "good", "opacity": 0.5, "use": "x"}, {"hex": "#7FD68A", "use": "x"}, {"fill": "good", "text": "canopy"}]
# Both refuse a look.json with NaN, Infinity or a number past any float, but Rust in other words, and already while it reads the text; so these are left out.
OTHER_WORDS = ("size-nan", "size-past-any-float")
KEYS = ["later", "canopy", "good", "1", "3", "use", "css", "good-chip", "s1", "ä", ""]


def _places(data: Any, way: tuple[Any, ...] = ()) -> Iterator[tuple[Any, ...]]:
    inside = data.items() if isinstance(data, dict) else enumerate(data) if isinstance(data, list) else ()
    for key, value in inside:
        yield (*way, key)
        yield from _places(value, (*way, key))


def _changed(chance: random.Random) -> str:
    data = json.loads(WHOLE)
    for _ in range(chance.choice([1, 1, 1, 2, 3])):
        *above, last = chance.choice([*_places(data)])
        inside = data
        for key in above:
            inside = inside[key]
        match chance.randrange(5):
            case 0:
                del inside[last]
            case 1 if isinstance(inside, dict):
                inside[chance.choice(KEYS)] = chance.choice([*VALUES, inside[last]])
            case 2 if type(inside[last]) in (int, float):
                inside[last] = chance.choice([inside[last] + 1, inside[last] / 2, inside[last] * 1.1, round(chance.uniform(0, 40), chance.randrange(5)), chance.random()])
            case _:
                inside[last] = chance.choice(VALUES)
    text = json.dumps(data, ensure_ascii=chance.random() < 0.5, indent=chance.choice([None, 2]))
    if chance.random() < 0.1:  # a key twice
        at = chance.choice([at for at, letter in enumerate(text) if letter == "{" and text[at + 1:].lstrip()[:1] == '"'])
        text = f'{text[:at + 1]}"{chance.choice([*KEYS, "use", "hex", "colour", "size"])}": 1, {text[at + 1:]}'
    return text


LETTERS = "aZ09 .-_ßİıſKÅé가각각ñǅΣςﬁ\u0301\u0323\u0308\u0327\u1ab0\u3099\u0345\u0344\u212b\u2126\u0958\u1e9b\x1c\x85\u00a0\u2003\u200b\u00ad\n\t'\"\\\x7f"


def _any_text(chance: random.Random) -> str:
    def one() -> str:
        code = chance.choice([chance.randrange(0x300, 0x370), chance.randrange(0x20, 0x3000), chance.randrange(0xAC00, 0xD7A4), chance.randrange(0xE000, 0x20000)])
        return chr(code) if chance.random() < 0.5 else chance.choice(LETTERS)
    return "".join(one() for _ in range(chance.randrange(12)))


def _near_middles(chance: random.Random) -> list[int]:
    """A number of 15 to 17 digits that ends in some halves, where two texts can be equally near; or any other."""
    power = chance.choice([-1, -2, -3, -4, -5, chance.randrange(-1074, 960)])
    return [chance.randrange(2**52, 2**53) if chance.random() < 0.8 else chance.randrange(1, 2**53), power]


def random_cases(chance: random.Random, count: int) -> Iterator[Case]:
    for number in range(count):
        if number % 4 == 1:
            yield "fractions", f"random {number}", {"powers": [_near_middles(chance) for _ in range(200)]}
        elif number % 2:
            yield "text", f"random {number}", {"text": _any_text(chance)}
        else:
            yield "look_file", f"random {number}", {"content": _changed(chance)}


def cases() -> Iterator[Case]:
    chance = random.Random(4)
    yield "look_values", "all", {}
    yield "look_file", "the look as it is", {"content": WHOLE}
    for name, changes, _ in test_look.BROKEN:
        if name in OTHER_WORDS:
            continue
        data = json.loads(WHOLE)
        for where, value in changes.items():
            test_look._set(data, where, value)
        yield "look_file", name, {"content": json.dumps(data)}
    for name, content in (("no object", "[1]"), ("a key twice", '{"a": {"b": 1, "c": 2, "b": 3}}'), ("a key twice in a list", '{"a": [1, {"b": 1, "b": 3}], "a2": 1}')):
        yield "look_file", name, {"content": content}
    # At the limits of what a number or a colour may be.
    for old, news in (('"#17211E"', ['"#17211"', '"#17211E0"', '"x17211E"', '"#17211G"', '"#G7211E"']), ('"opacity": 0.9', [f'"opacity": {value}' for value in (0, -0.02, -0.0, 1, 0.98, 1.02)]),
                      ('"small": ', ['"small": 0, "not used": ', '"small": -0.02, "not used": '])):
        for new in news:
            assert old in WHOLE
            content = WHOLE.replace(old, new, 1)
            if "not used" in new:
                content = re.sub(r', "not used": [0-9.]+', "", content)
            yield "look_file", new[:24], {"content": content}
    for number in range(60):
        yield "look_file", f"changed {number}", {"content": _changed(chance)}
    begin, end = build.BEGIN, build.END
    for document in (f"a\n{begin}\nold\n{end}\nb\n", "none", f"{end}{begin}", f"{begin}{begin}{end}", f"{begin}", f"{begin}{end}{end}"):
        yield "look_tables", document[:20], {"document": document, "tables": "| new |\n"}
    for first in range(0, 0x110000, 0x2000):
        yield "letters", f"from {first:x}", {"first": first, "last": first + 0x1FFF}
    yield "fractions", "powers of two", {"powers": [[1, power] for power in range(-1074, 1024)]}
    yield "fractions", "near middles", {"powers": [_near_middles(chance) for _ in range(300)]}
    for number in range(150):
        yield "text", str(number), {"text": _any_text(chance)}
