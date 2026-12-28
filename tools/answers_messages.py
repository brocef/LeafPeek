"""Writes Python's answers for the readers of the gain messages, the minimap and names, for Rust to give the same (the Rust epic, item
2026-12-27-rust-small-readers). It takes its cases from Python's own tests: it runs them and notes what they ask the readers.

    python tools/answers_messages.py write            chooses some cases of every test, and adds those below and those of answers_messages_limits.py: rust/books/messages.jsonl
    python tools/answers_messages.py all <file>       every case that the tests ask for, to compare once: a large book, not for the repository
    python tools/answers_messages.py odd <file> [n]   n odd pictures made from numbers, to compare once: likewise
    python tools/answers_messages.py edges <file> [n] the same with pictures on both sides of a limit, found by trying n odd ones: likewise
    python tools/answers_messages.py kept             reads the pictures of the data folder: rust-books/messages-kept.jsonl there; only counts are printed
    python tools/answers_messages.py check            says whether Python still gives the answers of the book, and writes nothing

    cargo run --release -p leafpeek-dev -- functions books/messages.jsonl          compares, inside rust/"""

from __future__ import annotations

import argparse
import base64
import hashlib
import inspect
import json
import sys
import time
from collections import Counter
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(Path(__file__).resolve().parent), str(ROOT / "tests")]

import answers  # noqa: E402
from leafpeek import extend  # noqa: E402
from leafpeek.builtin import gain_messages, minimap, status_bar  # noqa: E402
from leafpeek.builtin.gain_messages import LINES, PITCH, ROWS, WIDTH, GainLine, GainLines  # noqa: E402
from leafpeek.engine import analysis  # noqa: E402
from leafpeek.tables import items  # noqa: E402

BOOK = answers.BOOKS / "messages.jsonl"
TESTS = ("test_gain_messages", "test_gain_checks", "test_gain_digits", "test_gain_lit_letters", "test_gain_second_try", "test_browser_gains", "test_gains", "test_gains_names",
         "test_minimap", "test_minimap_bottom", "test_minimap_browser", "test_names_font")
OF_EACH = 2  # cases taken from one test with one kind of answer
ROOM = 12_000  # the most characters that the picture of a case taken from a test may need
NEWEST = PITCH * (LINES - 1)  # the first row of the newest line
Arguments = dict[str, Any]
Case = tuple[str, str, Arguments]  # the case's name or its test, the function, and its arguments


# Pictures in a book. Most made lines have few colours and long runs of one, so they are written as a palette and runs; the others as arrays.

def packed(pixels: np.ndarray) -> dict[str, Any]:
    """As a palette and runs when that is shorter. A run is its length and its colour's number: a byte each, or two for each with more than 256 colours."""
    if not pixels.size:
        return answers.written(pixels)
    flat = np.ascontiguousarray(pixels).reshape(-1, 3).astype(np.uint32)
    flat = flat[:, 0] << 16 | flat[:, 1] << 8 | flat[:, 2]
    starts = np.flatnonzero(np.r_[True, flat[1:] != flat[:-1]])
    colours, which = np.unique(flat[starts], return_inverse=True)
    colours = np.stack([colours >> 16, colours >> 8 & 255, colours & 255], 1).astype(np.uint8)
    kind = "<u1" if len(colours) <= 256 else "<u2"
    most = np.iinfo(kind).max
    runs = []
    for colour, length in zip(which.tolist(), np.diff(np.r_[starts, len(flat)]).tolist(), strict=True):
        runs += [(min(length - least, most), colour) for least in range(0, length, most)]
    written = np.array(runs, kind).tobytes()
    if len(colours) > most or len(colours) * 3 + len(written) >= pixels.size:
        return answers.written(pixels)
    return {"palette": base64.b64encode(colours.tobytes()).decode("ascii"), "runs": base64.b64encode(written).decode("ascii"), "shape": list(pixels.shape),
            **({"wide": True} if most > 255 else {})}


def unpacked(what: dict[str, Any]) -> np.ndarray:
    if "array" in what:
        return answers.read_back(what)
    colours, runs = np.frombuffer(base64.b64decode(what["palette"]), np.uint8), np.frombuffer(base64.b64decode(what["runs"]), "<u2" if "wide" in what else "<u1")
    return np.repeat(colours.reshape(-1, 3)[runs[1::2]], runs[::2], axis=0).reshape(what["shape"])


# What each function of the book is in Python. The tests get others in the place of these five, which note what is asked.
OWN_READ, OWN_ANALYSE, OWN_ALIKE, OWN_NAME, OWN_BY_SHADOW = GainLines.read, analysis.analyse, gain_messages.alike, gain_messages.item_name, gain_messages._item_by_shadow


def gain_line(pixels: np.ndarray, browser: bool, letters: str) -> list[Any]:
    """What the reader says of one line, as the newest of an area that is otherwise black, and whether it tells it as unread."""
    area = np.zeros((NEWEST + ROWS + 1, WIDTH, 3), np.uint8)
    area[NEWEST:NEWEST + ROWS] = pixels
    with extend._reading_as(browser, letters):
        found = OWN_READ(GainLines(), area)
    return [found["gain_lines"].value[0], 0 in found["gain_unread"].value]


def gains(pixels: np.ndarray, browser: bool, letters: str) -> dict[str, Any]:
    """Everything that is read of the messages in a whole picture."""
    found = OWN_ANALYSE(pixels, [gain_messages.EXTENSION], browser=browser, font_set=letters)
    return {name: {"value": reading.value, "reason": reading.reason} for name, reading in found.items()}


def minimap_in(pixels: np.ndarray, browser: bool, letters: str) -> dict[str, Any]:
    """Everything that is read of the minimap in a picture."""
    found = OWN_ANALYSE(pixels, [minimap.EXTENSION], browser=browser, font_set=letters)
    return {name: {"value": reading.value, "reason": reading.reason} for name, reading in found.items()}


def gains_place(pixels: np.ndarray, x: int, y: int) -> list[list[int]]:
    """Where the messages can be in a picture of which only parts were sent, when they were found at (x, y)."""
    return [[int(place.x), int(place.y)] for place in gain_messages.GainMessages()._in_a_part(pixels, extend.PanelPlace(x, y))]


def alike(one: Arguments, other: Arguments, letters: str) -> bool:
    with extend._reading_as(False, letters):
        return OWN_ALIKE(GainLine("item", 1, **one), GainLine("item", 1, **other))


def constant(name: str) -> list[float | str]:
    import answer_functions

    module, name = name.split(":")
    return list(answer_functions._parts(getattr({"gain_messages": gain_messages, "minimap": minimap}[module], name)))


ASKED: dict[str, Callable[..., Any]] = {
    "gain_line": gain_line, "gains": gains, "minimap": minimap_in, "gains_place": gains_place, "gain_alike": alike, "constant": constant,
    "item_name": lambda text, category: OWN_NAME(text, category),
}
CONSTANTS = {
    "gain_messages": ("LINES PITCH WIDTH COLOURS FAINTEST FRESH SLACK BROWSER_SLACK BLUE_GAP DARKER SHADOW FOR_ANOTHER BRIGHTER MOST_LIT NO_SHADOW SHORT MOST_THERE FAINT "
                      "SHARP MOST_ITEMS LEAD EXTRA BEGINS CLEARLY_ABSENT PAD"),
    "minimap": ("REACH TOP MINUS PLUS BLUE GREY BAR_TEXT BAR_END BAR_BELOW DARK BAR COLON_GAP BAR_START AFTER_COLON LINES LINE_ROWS ICON ICON_EDGE NO_ICON BARE RIGHT FIRST "
                "SHADOW INK MOST N_WORLD WORLD_ROUGH EMPTY_BAR N_DARK N_INK SURE EDGE BORDER BORDER_TOP BAR_BOTTOM CORNER_LEFT IN_THE_CORNER N_FRAME"),
}


# What the tests ask.

# What some tests put something else in the place of. What they ask then is left out, since Rust has only the true ones.
PARTS = [(owner, name, getattr(owner, name)) for owner, names in (
    (items, "known _index identify names"), (minimap, "title_font font state _titled"),
    (gain_messages, "_in_range _doubtful _item_by_shadow _item_drawn font _phrase _item")) for name in names.split()]


@dataclass
class Notes:
    """A plugin of pytest that notes each question to a reader, once, with the first test that asked it."""

    test: str = ""
    cases: dict[bytes, Case] = field(default_factory=dict)
    noting: Any = None  # what stands in the place of `_item_by_shadow` and notes its lines

    def pytest_runtest_setup(self, item: Any) -> None:
        self.test = f"{item.module.__name__}.{item.originalname}"

    def note(self, function: str, **arguments: Any) -> None:
        if any(getattr(owner, name) not in (own, self.noting) for owner, name, own in PARTS):
            return
        known = hashlib.sha256(function.encode())
        for value in arguments.values():
            known.update(repr(value.shape).encode() + value.tobytes() if isinstance(value, np.ndarray) else repr(value).encode())
        self.cases.setdefault(known.digest(), (self.test, function, arguments))


def asked_by_tests() -> list[Case]:
    """Every question that the tests ask the readers, in the order of the tests."""
    import pytest

    notes = Notes()

    def read(reader: GainLines, area: np.ndarray) -> Any:
        if area.dtype == np.uint8 and area.shape == (NEWEST + ROWS + 1, WIDTH, 3):
            for top in range(NEWEST, -1, -PITCH):
                notes.note("gain_line", pixels=area[top:top + ROWS].copy(), browser=extend.from_browser(), letters=extend.font_set())
        return OWN_READ(reader, area)

    def analyse(*given: Any, **more: Any) -> Any:
        bound = inspect.signature(OWN_ANALYSE).bind(*given, **more)
        bound.apply_defaults()
        said = bound.arguments
        if minimap.EXTENSION in said["extensions"] and max(said["pixels"].shape) <= 1000:
            notes.note("minimap", pixels=said["pixels"].copy(), browser=bool(said["browser"]), letters=said["font_set"] or extend.font_set())
        return OWN_ANALYSE(*given, **more)

    def same(one: GainLine, other: GainLine) -> bool:
        notes.note("gain_alike", one={"item": one.item, "category": one.category}, other={"item": other.item, "category": other.category}, letters=extend.font_set())
        return OWN_ALIKE(one, other)

    def name(text: str, category: str | None) -> str | None:
        notes.note("item_name", text=text, category=category)
        return OWN_NAME(text, category)

    def by_shadow(line: np.ndarray) -> Any:
        """The second try, which some tests ask alone. The whole reader is asked of the same line."""
        if line.shape == (ROWS, WIDTH, 3) and (line == line.astype(np.uint8)).all():
            notes.note("gain_line", pixels=line.astype(np.uint8), browser=extend.from_browser(), letters=extend.font_set())
        return OWN_BY_SHADOW(line)

    def put(*functions: Any) -> None:
        GainLines.read, analysis.analyse, gain_messages.alike, gain_messages.item_name, gain_messages._item_by_shadow = functions  # type: ignore[method-assign]

    notes.noting = by_shadow
    put(read, analyse, same, name, by_shadow)
    try:
        files = [str(ROOT / "tests" / f"{one}.py") for one in TESTS]
        done = pytest.main(["-q", "-n", "0", "-m", "not owner_data and not timing", *files], plugins=[notes])
    finally:
        put(OWN_READ, OWN_ANALYSE, OWN_ALIKE, OWN_NAME, OWN_BY_SHADOW)
    if done != 0:
        raise SystemExit("the tests did not pass, so their cases are not taken")
    return list(notes.cases.values())


# The book.

def answered(one: Case) -> tuple[Case, Any, str]:
    """The case, Python's answer, and the line of the book."""
    answer = ASKED[one[1]](**one[2])
    return one, answer, line(*one, answer)


def all_answered(cases: Iterable[Case]) -> Iterator[tuple[Case, Any, str]]:
    """The same for each case, in their order, worked out side by side."""
    from concurrent.futures import ProcessPoolExecutor

    with ProcessPoolExecutor(3) as workers:
        yield from workers.map(answered, cases, chunksize=32)


def line(case: str, function: str, arguments: Arguments, answer: Any) -> str:
    shown = {name: packed(value) if isinstance(value, np.ndarray) else answers.written(value) for name, value in arguments.items()}
    return answers.line({"function": function, "case": case, "arguments": shown, "answer": answers.written(answer)})


def chosen(cases: Iterable[Case]) -> Iterator[tuple[Case, Any, str]]:
    """OF_EACH cases of each test with each kind of answer, such as read and not read."""
    taken: Counter[tuple[Any, ...]] = Counter()
    for one, answer, written in all_answered(cases):
        test, function, arguments = one
        kind = (answer[0] is None, answer[1]) if function == "gain_line" else answer["map"]["reason"] if function == "minimap" else answer in (None, False)
        place, pixels = (test, function, kind, arguments.get("browser")), arguments.get("pixels")
        if taken[place] < OF_EACH and (pixels is None or len(json.dumps(packed(pixels))) <= ROOM):
            taken[place] += 1
            yield one, answer, written


def more() -> Iterator[Case]:
    """The cases that no test has."""
    for module, names in CONSTANTS.items():
        for name in names.split():
            yield f"{module} {name}", "constant", {"name": f"{module}:{name}"}
    for height, width, left, right in (
        (90, 160, 0, 0), (90, 160, 20, 20), (90, 160, 8, 8), (90, 160, 5, 5), (100, 160, 12, 12), (117, 180, 0, 0), (80, 107, 0, 0), (60, 200, 60, 60), (60, 200, 47, 47),
        (90, 160, 15, 15), (90, 160, 16, 16), (90, 160, 17, 17), (90, 160, 16, 0), (90, 160, 0, 16), (90, 135, 0, 0), (90, 136, 0, 0), (90, 137, 0, 0), (90, 138, 0, 0), (90, 139, 0, 0),
    ):
        for value in (12, 13):
            pixels = np.full((height, width, 3), value, np.uint8)
            pixels[:, left:width - right] = 90
            yield f"{width} x {height}, bars of {left} and {right} columns, {value} bright", "gains_place", {"pixels": pixels, "x": 700, "y": 30}
    # Capitals, and names with so many l that not every reading is tried.
    for text in ("l", "ll", "lll", "llll", "All", "ALL", "All All", "AlA", "Al", "Vl", "VIl", "Vll", "lV", "llV", "Xl Vl", "SP l", "A", "AB", "Ab l", "lb", "l-A", "Part ll",
                 "llllllll", "lllllllll", "Small Shell Hill", "Small Shell Hill l", "Blue Snail Shell", "Scroll for Shield for DEF l"):
        yield f"the name {text}", "item_name", {"text": text, "category": None}
        yield f"the name {text}, Etc", "item_name", {"text": text, "category": "Etc"}
    for difference in (49, 50, 51):  # a phrase brighter than its shadow by just enough
        for digits in ("7", "11", "2057"):
            text = f"You received EXP (+{digits})"
            pixels = np.full((ROWS, WIDTH, 3), 255 - difference, np.uint8)
            pixels[gain_messages.font().draw(text, width=WIDTH, start=WIDTH - gain_messages.font().advance(text))] = (32, 255, 255)
            yield f"{text}, {difference} brighter than behind it", "gain_line", {"pixels": pixels, "browser": False, "letters": "crossover"}


# Odd pictures: made from a number, and changed in a few places so that something lies near a limit. A larger number of them was compared once, and those that
# notice a fault planted in Rust which no other case notices are in the book (`ODD`).

NEAR = (-17, -16, -13, -12, -9, -8, -5, -4, -3, -2, -1, 1, 2, 3, 4, 5, 8, 9, 12, 13, 16, 17)  # how far a colour is moved: around the limits of the readers


def _ground(random: np.random.Generator, height: int, width: int) -> np.ndarray:
    """What is behind a line: dark, grey or bright, of one colour, of two side by side, or of soft patches."""
    level = lambda: int(random.choice([8, 8, 8, 30, 120, 150, 200, 222, 235, int(random.integers(0, 256))]))  # noqa: E731
    pixels = np.full((height, width, 3), level(), np.uint8)
    kind = random.integers(0, 10)
    if kind < 3:
        pixels[:, :int(random.integers(1, width))] = level()
    elif kind == 3:
        pixels[:] = random.integers(0, 256, 3)
    elif kind == 4:
        patches = random.integers(222, 247, (height // 6 + 1, width // 12 + 1)).repeat(6, 0).repeat(12, 1)[:height, :width]
        pixels[:] = patches[..., None]
    elif kind == 5:
        pixels[::int(random.integers(2, 6))] = level()
    return pixels


def _name(random: np.random.Generator) -> tuple[str, str]:
    """A name of the tables, whole or shortened, sometimes with a wrong letter, and its category."""
    category = str(random.choice(["Equip", "Use", "Setup", "Etc", "Cash"]))
    names = items.names(category) or items.names("Use")
    name = names[int(random.integers(len(names)))]
    if random.random() < 0.35 and len(name) > 8:
        name = name[:int(random.integers(3, len(name)))].rstrip() + "..."
    if random.random() < 0.12:
        at = int(random.integers(len(name)))
        name = name[:at] + str(random.choice(list("ailtnhC83.,"))) + name[at + 1:]
    if random.random() < 0.08:
        name = name.split(" ", 1)[-1]
    return gain_messages._letters(name), category


def _ends_another(category: str) -> list[tuple[str, str]]:
    """The category's names that a longer one ends with, each with such a longer one."""
    if category not in _LONGER:
        with extend._reading_as(False, "crossover"):
            _LONGER[category] = [(name, longer) for name, more in gain_messages._names(category).longer.items() for longer in more]
    return _LONGER[category]


_LONGER: dict[str, list[tuple[str, str]]] = {}


def _hide_the_beginning(random: np.random.Generator, pixels: np.ndarray, font: Any, text: str, shorter: str) -> None:
    """Makes what a longer name has more than the shorter one so faint that the line can be read as the shorter one."""
    split = max(0, WIDTH - font.advance(shorter) + int(random.integers(-2, 3)))
    through, behind = float(random.uniform(0, 0.75)), float(random.choice([0, 8, 40, 90]))
    pixels[:, :split] = pixels[:, :split] * through + behind * (1 - through)
    if random.random() < 0.5:  # in some columns nothing at all
        left = int(random.integers(0, split + 1))
        pixels[:, left:min(split, left + int(random.integers(1, 40)))] = behind


def odd_line(random: np.random.Generator) -> Arguments:
    """A line of the messages."""
    letters, browser = str(random.choice(["crossover", "windows"])), bool(random.random() < 0.45)
    with extend._reading_as(browser, letters):
        font = gain_messages.font()
        shorter = ""
        if random.random() < 0.4:
            digits = int(random.choice([0, 1, 1, 1, 2, 2, 3, 4, 5, 6, 7, 7, 8]))
            text = str(random.choice(list(gain_messages.PHRASES.values()))) + "".join(random.choice(list("012334567889"), digits)) + ")"
        else:
            name, category = _name(random)
            count = int(random.choice([1, 1, 3, 8, 12, 99, 100, 380, 999, 1000, int(random.integers(1, 1000))]))
            text = f"{name} x{count} earned. ({category})"
            if random.random() < 0.3 and (pairs := _ends_another(category)):
                name, longer = (gain_messages._letters(one) for one in pairs[int(random.integers(len(pairs)))])
                text, shorter = (f"{one} x{count} earned. ({category})" for one in (longer, name))
            elif random.random() < 0.3:  # about as wide as the area
                texts = [f"{gain_messages._letters(one)} x{more} earned. ({category})" for one in items.names(category)[int(random.integers(40)):][::40] for more in (count, 11, 123)]
                text = next((one for one in texts if font.can_draw(one) and 285 <= font.advance(one) <= 303), text)
        if random.random() < 0.05:
            text, shorter = str(random.choice(["Your pet earned a reward. (Etc)", "Orange Potion x earned. (Use)", "Orange Potion x3 earned. (Use.)", " x3 earned. (Use)", "Orange Potion x3 earned. (Pet)"])), ""
        if not font.can_draw(text):
            text, shorter = "Orange Potion x3 earned. (Use)", ""
        colour = np.array(random.choice([(32, 255, 255), (255, 255, 255)]))
        strength = float(random.choice([1.0, 0.95, 0.9, 0.85, 0.84, 0.75, 0.7, 0.6, 0.5, 0.46, 0.45, 0.44, random.uniform(0.4, 1)]))
        wide = max(WIDTH, font.advance(text))
        drawn = lambda text: font.draw(text, width=wide, start=wide - font.advance(text))[:, wide - WIDTH:]  # noqa: E731
        ink = drawn(text)
        pixels = _ground(random, ROWS, WIDTH).astype(float)
        if random.random() < 0.15:
            pixels[:, WIDTH - int(random.integers(3, 60)):] = random.choice([150, 200, 230, 255])
        shadow = gain_messages._shadow(ink)
        pixels[shadow] *= 1 - strength
        pixels[ink] = colour * strength + pixels[ink] * (1 - strength)
        if random.random() < 0.2:  # light behind a letter makes it another
            few = bool(random.random() < 0.7)
            places = [(at, other) for at, letter in enumerate(text) for other, added in font.lit_from(letter) if added <= 4 or not few]
            if places:
                at, smaller = places[int(random.integers(len(places)))]
                true = drawn(text[:at] + smaller + text[at + 1:])
                cast = shadow & ~gain_messages._shadow(true)
                pixels[cast & ~true] = random.choice([30, 60, 100, 130, 160, 200])
        if shorter:
            _hide_the_beginning(random, pixels, font, text, shorter)
        if "(+" in text and random.random() < 0.4:  # some of the digits' ink near the limits of what still looks like ink
            digit = np.argwhere(ink[:, WIDTH - font.advance(text[text.index("(+") + 2:]):WIDTH - 5])
            for row, column in digit[random.random(len(digit)) < random.uniform(0, 0.6)]:
                pixels[row, WIDTH - font.advance(text[text.index("(+") + 2:]) + column] = colour * strength - random.choice([12, 13, 38, 39, 40, 41, 42, 60]) * (colour > 0)
        inside, beside = np.argwhere(ink), np.argwhere(shadow | ink)
        for _ in range(int(random.choice([0, 0, 1, 2, 3, 5, 8]))):
            row, column = (inside if random.random() < 0.6 else beside)[int(random.integers(len(inside)))]
            how = random.integers(0, 5)
            if how == 0:
                pixels[row, column] = random.choice([3, 8, 60, 120, 200, 235, 255])
            elif how == 1:
                pixels[row, column] += random.choice(NEAR)
            elif how == 2:
                pixels[row, column, int(random.integers(3))] += random.choice((-60, -20, *NEAR, 20, 60))
            elif how == 3 and column > 0:
                pixels[row, column - 1] = random.choice([200, 230, 255])
            else:
                pixels[row] = np.where(ink[row][:, None], pixels[row] + random.choice(NEAR), pixels[row])
        if random.random() < 0.12:
            left = int(random.integers(0, WIDTH - 10))
            through = float(random.choice([0.0, 0.25, 0.3]))
            end = left if random.random() < 0.5 else 0
            part = slice(end, left + int(random.integers(1, 12)) if end else left)
            pixels[:, part] = pixels[:, part] * through + np.array((70, 35, 25)) * (1 - through)
    return {"pixels": np.clip(np.round(pixels), 0, 255).astype(np.uint8), "browser": browser, "letters": letters}


def _frames() -> list[np.ndarray]:
    """Two open minimaps' frames, of real pictures, with everything grey but the button, its neighbours and the frame's right end."""
    from leafpeek.frames import pictures

    found = []
    for name in ("free-market-1.png", "free-market-1-compact.png", "perion-dungeon-entrance.png", "bar-henesys.png"):
        piece = pictures.read(str(ROOT / "tests" / "fixtures" / "minimap-frame" / name)).copy()
        (x, y), = minimap._world().places(piece)
        if len(piece) > 40:
            piece[y + 14:-11, :x + 36] = 90
        piece[:y + 14, :x - 27] = 90
        found.append(piece)
    return found


def odd_minimap(random: np.random.Generator) -> Arguments:
    """A picture with the minimap."""
    import test_minimap as drawing

    from leafpeek.tables import maps

    letters, browser = str(random.choice(["crossover", "windows"])), bool(random.random() < 0.4)
    with extend._reading_as(browser, letters):
        table = maps.table()
        title_letters = minimap.title_font().letters
        short = [one for one in table if len(one.street + one.name) < 32]
        kind = int(random.integers(0, 12))
        if kind < 5:
            short = [one for one in short if drawing.drawable(title_letters, one.street + one.name)]
        else:
            short = [one for one in short if drawing.drawable(set(gain_messages.font().glyphs) | {"I"}, one.street + ": " + one.name)]
        one = short[int(random.integers(len(short)))]
        street, name = drawing.straight(one.street), drawing.straight(one.name)
        if kind < 3:
            gaps = (int(random.choice([2, 2, 2, 1, 3, 4])), int(random.choice([5, 5, 5, 3, 4, 6, 7])))
            pixels = drawing.full(street, name, int(random.choice([153, 153, 120, 200, 228, 229, 230, 231])), gaps)
        elif kind < 5:
            pixels = drawing.without_icon(street, name)
        elif kind < 9:
            pixels = drawing.bar(street, name, plus=random.choice([minimap.GREY, minimap.BLUE]), colon_gap=int(random.choice([0, 1, 2, 3, 4, 5, 7, 8])))
        else:
            frames = _frames()
            pixels = frames[int(random.integers(len(frames)))]
        found = minimap._world().places(pixels)
        x, y = found[0]
        if kind >= 9 and random.random() < 0.4:  # the state not known, by a cover over a button beside the found one
            across, down = random.choice([minimap.MINUS, minimap.PLUS])
            pixels[y + down - 1:y + down + 2, x + across - 1:x + across + 2] = int(random.choice([0, 90, 255]))
        if kind < 9:
            pixels = pixels[:80, :x + 45].copy()
        if browser or random.random() < 0.3:
            pixels[(pixels == 153).all(-1)] = (204, 187, 153)
        if random.random() < 0.15:
            pixels[:int(random.choice([20, 23, 28]))] //= 2
        if browser and random.random() < 0.7:  # each colour a little off, as a browser's are
            colours, which = np.unique(pixels.reshape(-1, 3), axis=0, return_inverse=True)
            most = int(random.choice([1, 2, 3, 4, 5]))
            moved = colours.astype(int) + (random.integers(-most, most + 1, (len(colours), 1)) if random.random() < 0.6 else random.integers(-most, most + 1, colours.shape))
            pixels = np.clip(moved, 0, 255).astype(np.uint8)[which.reshape(-1)].reshape(pixels.shape)
        for _ in range(int(random.choice([0, 1, 1, 2, 3]))):
            how, height, width = random.integers(0, 7), *pixels.shape[:2]
            row, column = int(random.integers(height)), int(random.integers(width))
            if how < 2:  # beside the button, where its state and the bar's end are
                row, column = min(height - 1, y + int(random.integers(0, 16))), max(0, min(width - 1, x + int(random.integers(-40, 40))))
            elif how == 2:
                row, column = min(height - 1, y + int(random.integers(18, 57))), int(random.integers(0, 60))
            elif how == 3:
                column = min(width - 1, x + int(random.integers(26, 41)))
            chance = random.random()
            if chance < 0.2:  # just at a limit of the reader
                limits = (*minimap.N_INK, minimap.N_DARK, minimap.DARK, 130, *(int(panel + minimap.INK * (255 - panel)) for panel in (120, 153, 200, 204, 230)))
                pixels[row, column:column + int(random.integers(1, 3))] = np.clip(int(random.choice(limits)) + int(random.integers(-1, 3)), 0, 255)
            elif chance < 0.7:
                pixels[row, column] = np.clip(pixels[row, column].astype(int) + (random.choice(NEAR) if random.random() < 0.6 else random.choice(NEAR, 3)), 0, 255)
            else:
                down, across = random.integers(1, (40, 14))
                cover = random.choice([0, 29, 30, 40, 67, 68, 120, 153, 215, 218, 220, 221, 222, 255])
                pixels[row:row + down, column:column + across] = pixels[row, column] if random.random() < 0.3 else cover
        if random.random() < 0.12:
            side = random.integers(0, 4)
            if side == 0:
                pixels = pixels[:y + int(random.choice([10, 11, 13, 14, 15, 18, 40, 50, 55, 56, 57]))]
            elif side == 1:
                pixels = pixels[:, :x + int(random.choice([34, 36, 38, 39, 40, 41]))]
            elif side == 2:
                pixels = pixels[:, max(0, x - int(random.choice([0, 12, 13, 24, 25, 26, 28, 29, 30, 40]))):]
            else:
                pixels = pixels[int(random.integers(0, y + 1)):]
        if random.random() < 0.15:  # the minimap elsewhere: beyond the reader's area on the left, and further down
            pixels = np.pad(pixels, ((int(random.integers(0, 12)), 0), (max(0, int(random.integers(515, 560)) - pixels.shape[1] + 45), 0), (0, 0)), constant_values=90)
    return {"pixels": np.ascontiguousarray(pixels), "browser": browser, "letters": letters}


def odd_names(random: np.random.Generator) -> Arguments:
    """Two lines of items that can be of one message."""
    (one, category), letters = _name(random), str(random.choice(["crossover", "windows"]))
    with extend._reading_as(False, letters):
        other = one
        at = int(random.integers(len(one)))
        smaller = [part for part, _ in gain_messages.font().lit_from(one[at])]
        for _ in range(int(random.integers(1, 3))):
            how = random.integers(0, 4)
            if how == 0 and smaller:
                other = one[:at] + str(random.choice(smaller)) + one[at + 1:]
            elif how == 1:
                other = other[:int(random.integers(1, len(other) + 1))].rstrip() + "..."
            elif how == 2:
                other = _name(random)[0]
    return {"one": {"item": one, "category": category}, "other": {"item": other, "category": str(random.choice([category, category, "Etc", "Equlp"]))}, "letters": letters}


def odd(seed: int) -> Case:
    """The odd case of this number: half of them lines, and most others minimaps."""
    random, kind = np.random.default_rng(seed), seed % 10
    function, made = ("gain_line", odd_line) if kind < 5 else ("minimap", odd_minimap) if kind < 9 else ("gain_alike", odd_names)
    return f"odd {seed}", function, made(random)


def _told(function: str, answer: Any) -> str:
    """An answer without the strength, which changes with every pixel."""
    return repr((answer[0] and (answer[0].kind, answer[0].amount, answer[0].item, answer[0].category), answer[1]) if function == "gain_line" else answer)


def edges(seed: int) -> list[Case]:
    """An odd picture in which some pixels get one value after the other. Where the answer changes from one value to the next, both pictures are cases: the
    limit that decides lies between them. At most two such places."""
    random = np.random.default_rng((seed, 1))
    function, made = ("gain_line", odd_line) if seed % 5 < 3 else ("minimap", odd_minimap)
    arguments = made(random)
    pixels = arguments["pixels"]
    height, width = pixels.shape[:2]
    wide = pixels.astype(int)
    letters = np.zeros((height, width), bool)  # where something begins or ends
    letters[:, 1:] |= abs(np.diff(wide, axis=1)).max(-1) > 25
    letters[1:] |= abs(np.diff(wide, axis=0)).max(-1) > 25
    places = np.argwhere(letters)
    if not len(places):
        return []
    row, column = places[int(random.integers(len(places)))]
    chosen, how = np.zeros((height, width), bool), int(random.integers(0, 6))
    if how == 0:
        chosen[row, column] = True
    elif how == 1:
        chosen[row, column:column + int(random.integers(2, 30))] = True
    elif how == 2:
        chosen[:, column:column + int(random.integers(1, 4))] = True
    elif how == 3:
        chosen[row:row + 11, column:column + int(random.integers(3, 40))] = True
        chosen &= letters
    elif how == 4:
        chosen = letters & (random.random((height, width)) < random.uniform(0.02, 0.6))
    else:  # everything of one colour
        chosen = (pixels == pixels[row, column]).all(-1)
    channel, by = int(random.integers(-3, 3)), bool(random.random() < 0.4)

    def at(value: int) -> np.ndarray:
        changed, part = wide.copy(), slice(None) if channel < 0 else slice(channel, channel + 1)
        changed[chosen, part] = changed[chosen, part] + value - 128 if by else value
        return np.clip(changed, 0, 255).astype(np.uint8)

    def asked(value: int) -> str:
        return _told(function, ASKED[function](**{**arguments, "pixels": at(value)}))

    steps = [*range(0, 256, 15)]
    said, found = [asked(value) for value in steps], []
    for low, high, one, other in zip(steps, steps[1:], said, said[1:]):
        if one == other:
            continue
        while high - low > 1:
            middle = (low + high) // 2
            low, high = (middle, high) if asked(middle) == one else (low, middle)
        found.append((low, high))
    return [(f"edge {seed} {value}", function, {**arguments, "pixels": at(value)}) for pair in found[:2] for value in pair]


ODD: tuple[int, ...] = (
    6, 20, 41, 67, 118, 130, 156, 168, 173, 233, 307, 369, 408, 418, 419, 452, 473, 483, 506, 527, 546, 562, 644, 645, 699, 712, 737, 773, 840, 1053,
    1193, 1452, 1467, 1526, 1536, 1725, 1728, 1836, 2006, 2087, 2110, 2148, 2258, 2318, 2341, 2343, 2421, 2528, 2614, 2808, 2825, 2898, 2938, 2986,
    2997, 3024, 3113, 3213, 3343, 3507, 3641, 3692, 4078, 4190, 4294, 4297, 4303, 4440, 4467, 4505, 4622, 4664, 4786, 4816, 4991, 5319, 5345, 5404,
    5441, 5553, 5841, 5941, 6447, 6836, 7203, 7545, 7698, 7725, 7821, 7998, 8064, 8416, 9138, 9853, 10115, 12165, 13802, 14666, 14747, 15263, 15344,
    15470, 15500, 17380, 17731, 17907, 18132, 18843, 18847, 20194, 20285, 20734, 21368, 21381, 22240, 22518, 23273, 23778, 23863, 24033, 24074, 24272,
    24364, 24582, 24789, 25014, 25153, 25434,
)
EDGES: tuple[tuple[int, int], ...] = (
    (7, 251), (94, 30), (255, 144), (342, 200), (510, 234), (629, 4), (953, 112), (1369, 68), (1846, 146), (2228, 89), (3889, 89), (4155, 171), (4763,
    24), (5624, 129), (5624, 130), (7551, 58), (7570, 217), (7981, 72), (8379, 89), (8590, 99), (9080, 239), (9826, 169), (11713, 90), (14191, 38),
    (14527, 87), (14997, 136),
)


def chosen_edges() -> Iterator[Case]:
    made = {seed: {name: (name, function, arguments) for name, function, arguments in edges(seed)} for seed in dict.fromkeys(seed for seed, _ in EDGES)}
    yield from (made[seed][f"edge {seed} {value}"] for seed, value in EDGES)


def many_edges(count: int) -> Iterator[Case]:
    from concurrent.futures import ProcessPoolExecutor

    with ProcessPoolExecutor(3) as workers:
        for cases in workers.map(edges, range(count), chunksize=8):
            yield from cases


def whole_pictures() -> Iterator[Case]:
    """Windows with nothing but the level's badge, from which the messages are found, and six lines of messages; some with black bars left and right."""
    from leafpeek.frames import pictures

    bar = pictures.read(str(ROOT / "tests" / "fixtures" / "status_bar" / "level-41.png"))[:, :60]
    texts = ("You received EXP (+45)", "Orange Potion x3 earned. (Use)", "You have gained mesos (+1380)", "", "Your pet earned a reward. (Etc)", "Bonus EXP for PARTY (+7)")
    for number, ((width, height), (wide, high), lines) in enumerate((
        ((1366, 768), (1366, 768), 6), ((1024, 768), (1024, 768), 6), ((1280, 720), (960, 720), 2), ((1280, 720), (1152, 720), 2), ((1366, 768), (1366, 768), 0),
        ((1382, 768), (1366, 768), 1), ((1386, 768), (1366, 768), 1), ((800, 600), (800, 600), 1),
    )):
        game = np.full((high, wide, 3), 90, np.uint8)
        x, y = (wide - 1024) // 2 + 119, high - 34  # where the game draws its status bar
        game[y:y + len(bar), max(x, 0):x + 60] = bar[:, max(-x, 0):]
        area = game[high - 24 - 208:high - 24 - 208 + NEWEST + ROWS + 1, wide - 6 - WIDTH:wide - 6]
        font = gain_messages.font()
        for slot, text in ((slot, text) for slot, text in enumerate(texts[:lines]) if text):
            ink = font.draw(text, width=WIDTH, start=WIDTH - font.advance(text))
            row = area[NEWEST - PITCH * slot:][:ROWS]
            row[gain_messages._shadow(ink)] = 5
            row[ink] = (30, 250, 250)
        pixels = np.zeros((height, width, 3), np.uint8)
        left = (width - wide) // 2
        pixels[:, left:left + wide] = game
        yield f"whole {number}: {wide} x {high} in {width} x {height}, {lines} lines", "gains", {"pixels": pixels, "browser": False, "letters": "crossover"}


def book() -> Iterator[str]:
    yield answers.head("functions")
    for cases in (map(answered, more()), map(answered, whole_pictures()), chosen(asked_by_tests()), map(answered, map(odd, ODD)), map(answered, chosen_edges())):
        yield from (written for *_, written in cases)
    from answers_messages_limits import limits  # only now: it uses the tests' own drawing, and a test that is loaded already is not listened to

    yield from (answered(one)[2] for one in limits(gain_line))


def every(cases: Iterable[Case]) -> Iterator[str]:
    yield answers.head("functions")
    yield from (written for *_, written in all_answered(cases))


def check() -> bool:
    """Whether Python gives the book's answers here."""
    lines, differ = BOOK.read_text(encoding="utf-8").splitlines()[1:], 0
    for one in map(json.loads, lines):
        arguments = {name: unpacked(value) if name == "pixels" else value for name, value in one["arguments"].items()}
        differ += answers.written(ASKED[one["function"]](**arguments)) != one["answer"]
    return answers.told("messages.jsonl", len(lines), differ)


# Recorded pictures.

EXTENSIONS = (status_bar.EXTENSION, gain_messages.EXTENSION, minimap.EXTENSION)


def recorded(job: answers.Job) -> str | None:
    """`answers.answer` for the panels of this book. It sets them itself, since it runs in a process of its own."""
    answers.EXTENSIONS = EXTENSIONS
    return answers.answer(job)


def kept() -> None:
    from concurrent.futures import ProcessPoolExecutor

    from compare_reader import kept_pictures

    from leafpeek.frames import data

    folder = data.leafpeek_folder()
    jobs = dict.fromkeys((str(folder), path.relative_to(folder).as_posix(), one.browser, answers.LETTERS[computer]) for one in kept_pictures(folder) for path, computer in one.pictures)
    head = answers.line({**json.loads(answers.head("analyse")), "panels": [panel.name for one in EXTENSIONS for panel in one.panels]})
    with ProcessPoolExecutor(3) as workers:
        found = (one for one in workers.map(recorded, jobs, chunksize=8) if one is not None)
        count = answers.write(folder / "rust-books" / "messages-kept.jsonl", (part for lines in ([head], found) for part in lines))
    print(f"kept: {count} answers from {len(jobs)} pictures")


def main() -> int:
    asked = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    asked.add_argument("what", choices=("write", "all", "odd", "edges", "kept", "check"))
    asked.add_argument("file", nargs="?", type=Path)
    asked.add_argument("count", nargs="?", type=int, default=20_000)
    given, start, fine = asked.parse_args(), time.monotonic(), True
    if given.what == "write":
        print(f"messages: {answers.write(BOOK, book())} answers, {BOOK.stat().st_size / 1e6:.1f} MB")
    elif given.what in ("all", "odd", "edges"):
        if given.file is None:
            asked.error(f"{given.what} needs a file to write to")
        cases = asked_by_tests() if given.what == "all" else map(odd, range(given.count)) if given.what == "odd" else many_edges(given.count)
        print(f"{given.what}: {answers.write(given.file, every(cases))} answers")
    elif given.what == "kept":
        kept()
    else:
        fine = check()
    print(f"{time.monotonic() - start:.0f} s")
    return 0 if fine else 1


if __name__ == "__main__":
    raise SystemExit(main())
