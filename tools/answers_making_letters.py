"""The cases of tools/answers_making.py about the commands that learn letters. Every line of ink is drawn here, from letters made up here or from LeafPeek's own;
the names are the game's own items and maps.

What lines teach is also asked without a command. Such a case has `learn`: "title" (minimap-font) or "bold" (description-font); `known`, the letters known before,
each with its rows of # and .; and `lines`. A title's line is [rows, text]. A bold one has `rows`, `candidates`, `label`, `table`, `item` and `improved`, and its
case also `size`, 14 or 12. The answer is {"stop": why nothing may be written}, or the letters learned: of a title `letters` as the file holds them, and
`unsettled`; of bold letters `letters`, `report`, `notes` and `one_text`."""

from __future__ import annotations

import json
import random
import sys
from collections.abc import Iterator, Mapping, Sequence
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tests"), str(ROOT)]  # the tests first: their conftest.py is meant, not the one beside them

import cv2  # noqa: E402
import numpy as np  # noqa: E402
from leafpeek.builtin import minimap  # noqa: E402
from leafpeek.builtin import status_bar  # noqa: E402
from leafpeek.engine.glyphs import Font, Glyph  # noqa: E402
from leafpeek.frames import labels  # noqa: E402
from leafpeek.tools import description_font, minimap_font  # noqa: E402
from leafpeek.tools.letter_groups import EmptyWord  # noqa: E402

Case = dict[str, Any]
Files = dict[str, Any]
COPY = "copy of LeafPeek"
TEMPLATES = f"{COPY}/leafpeek/builtin/templates"
FIXTURES = f"{COPY}/tests/fixtures"
RECORDINGS = "data/recordings"
REAL = {TEMPLATES: {"copies": "leafpeek/builtin/templates"}}


def rows(ink: np.ndarray) -> list[str]:
    return ["".join("#" if pixel else "." for pixel in row) for row in ink]


def ink(lines: Sequence[str]) -> np.ndarray:
    return np.array([[pixel == "#" for pixel in line] for line in lines], bool).reshape(len(lines), -1)


def png(pixels: np.ndarray) -> Files:
    return {"hex": cv2.imencode(".png", pixels)[1].tobytes().hex()}


def white(line: np.ndarray) -> np.ndarray:
    return np.repeat(np.where(line, 255, 0).astype(np.uint8)[:, :, None], 3, axis=2)


# ------------------------------------------------------------------------------------------------------- what lines of ink teach


def answered(case: Mapping[str, Any]) -> dict[str, Any]:
    known = {letter: ink(its) for letter, its in case["known"].items()}
    try:
        if case["learn"] == "title":
            font, unsettled = minimap_font.learn([(ink(its), text) for its, text in case["lines"]], minimap.TitleFont(known, frozenset(), frozenset()))
            return {"letters": font.dump(), "unsettled": unsettled}
        lines = [description_font.Line(ink(one["rows"]), tuple(one["candidates"]), one["label"], one["table"], tuple(one["item"]), one["improved"]) for one in case["lines"]]
        notes: list[str] = []
        one_text: list[str] = []
        letters, report = description_font.learn(lines, known, notes, case["size"], one_text)
        return {"letters": letters, "report": [list(one) for one in report], "notes": notes, "one_text": one_text}
    except (SystemExit, description_font.Clash, EmptyWord) as stop:
        return {"stop": str(stop)}


class Drawing:
    """A made-up font: each letter's ink and the empty columns beside it. Two letters touch when these add up to none."""

    def __init__(self, chance: random.Random, height: int, touching: float) -> None:
        self.chance, self.height, self.touching = chance, height, touching
        self.letters: dict[str, tuple[np.ndarray, int, int]] = {}
        self.space = chance.randint(4, 6)

    def letter(self, one: str) -> tuple[np.ndarray, int, int]:
        if one not in self.letters:
            split = one in 'HMNU"' and self.chance.random() < 0.8
            width = 3 if split else 1 + ord(one) % 4
            line = np.zeros((self.height, width), bool)
            line[0] = True
            for column in range(width):
                for row in range(1, min(self.height, 8)):
                    line[row, column] = bool((ord(one) + 5 * column) >> (row - 1) & 1)
            if split:
                line[:, 1] = False
            if one == "I" and self.chance.random() < 0.5:
                line = self.letter("l")[0]
            tight = self.chance.random() < self.touching
            self.letters[one] = line, 0 if tight else self.chance.randint(0, 1), 0 if tight else self.chance.randint(1, 2)
        return self.letters[one]

    def draw(self, text: str) -> np.ndarray:
        """The text's ink, now and then with one gap wider or one pixel other than it should be."""
        parts: list[np.ndarray] = []
        for number, one in enumerate(text):
            if one == " ":
                parts.append(np.zeros((self.height, self.space), bool))
                continue
            line, before, after = self.letter(one)
            wider = int(self.chance.random() < 0.004)
            if self.chance.random() < 0.004:
                line = line.copy()
                line[self.chance.randrange(1, self.height), 0] ^= True
            parts += [np.zeros((self.height, before + wider if number else 0), bool), line, np.zeros((self.height, after), bool)]
        whole = np.hstack(parts)
        filled = np.flatnonzero(whole.any(axis=0))
        return whole[:, filled[0]:filled[-1] + 1]


NAMES = ("Iron Ore", "Gold Ore", "Silver Ore", "Red Viper", "Blue Axe", "Blood Avarice", "Dark Gigantic", "Steel Shield", "Forked Dagger", "Bone Helm", "Water of Life",
         "Piece of Ice", "Red Hat", "Fur Hat", "Opal", "Blue Cap", "Pink Bow", "Red Potion", "Orange Potion", "White Potion", "Blue Potion", "Mana Elixir", "Elixir", "Megaphone",
         "Gloves Attack Scroll: Greater", "Gloves Magic Attack Scroll: Greater", "Sword", "Blue Avenger", "Garnet", "Garnet Ore", "Diamond", "Black Crystal")
TITLES = (("Victoria Road", "Henesys"), ("Maple Road", "Mushroom Town"), ("Victoria Road", "Perion"), ("Victoria Road", "Kerning City"), ("Warning Street", "The Land of Wild Boar"),
          ("Hidden Street", "Free Market"), ("Dungeon", "Sleepywood"), ("Victoria Road", "Lith Harbor"))
VALUES = ("+1", "+2", "+6", "+7", "+12", "+17", "+24", "+61", "+117", "+68", "Very Fast", "Fast", "Slow", "Average", "Very Slow", "Two-Handed Axe", "One-Handed Sword", "Bow", "Claw",
          "Dagger", "Cape", "Shield")


def some_known(chance: random.Random, drawing: Drawing, texts: Sequence[str]) -> dict[str, list[str]]:
    letters = sorted(set("".join(texts)) - {" "})
    share = chance.choice((0, 0, 0.3, 0.8, 1))
    known = {one: rows(drawing.letter(one)[0]) for one in letters if chance.random() < share}
    return known


def title(number: int) -> Case:
    chance = random.Random(f"title {number}")
    drawing = Drawing(chance, 11, chance.choice((0, 0, 0.15, 0.4)))
    texts = [text for pair in chance.sample(TITLES, chance.randint(1, 4)) for text in pair]
    lines = [[rows(drawing.draw(text)), text] for text in texts]
    if chance.random() < 0.05:
        lines[0][1] = chance.choice(texts)
    if chance.random() < 0.03:
        lines[0][1] = chance.choice(("Free  Market", " Free Market", "Free Market "))
    return {"case": f"what titles teach {number}", "learn": "title", "known": some_known(chance, drawing, texts), "lines": lines}


def bold(number: int, size: int) -> Case:
    chance = random.Random(f"bold {size} {number}")
    drawing = Drawing(chance, 13 if size == 14 else 11, chance.choice((0, 0, 0.1, 0.3)))
    pool = NAMES if size == 14 else VALUES
    texts = chance.choices(pool, k=chance.randint(2, 14))
    lines = []
    for at, text in enumerate(texts):
        improved = size == 14 and chance.random() < 0.08
        shown = f"{text} (+{chance.randint(1, 3)})" if improved else text
        candidates = [shown]
        if chance.random() < 0.15:
            candidates += chance.sample(pool, chance.randint(1, 3))
        if size == 12 and shown in description_font.descriptions.SPEEDS and chance.random() < 0.7:
            candidates = sorted(description_font.descriptions.SPEEDS)
        if chance.random() < 0.05:
            candidates = [chance.choice(pool)]
        if chance.random() < 0.02:
            candidates = [chance.choice(("No Such Item", "Iron Ore...", "Iron  Ore"))]
        chance.shuffle(candidates)
        item = [] if chance.random() < 0.3 else [chance.choice((1302000, 1302001, 1302002))]
        lines.append({"rows": rows(drawing.draw(shown)), "candidates": candidates, "label": f"line {at + 1}" if chance.random() < 0.9 else "a line", "table": size == 12 and chance.random() < 0.6,
                      "item": item if size == 12 else [], "improved": improved and chance.random() < 0.9})
    return {"case": f"what lines of bold {size} teach {number}", "learn": "bold", "size": size, "known": some_known(chance, drawing, texts), "lines": lines}


# ------------------------------------------------------------------------------------------------------------------- the commands


def recording(name: str, *frames: np.ndarray, first: int = 1) -> Files:
    return {f"{RECORDINGS}/{name}/frames/{number:06d}.png": png(pixels) for number, pixels in enumerate(frames, first)}


def minimap_font_cases() -> Iterator[Case]:
    from test_minimap import full

    def case(name: str, *words: str, files: Files | None = None) -> Case:
        return {"case": f"minimap-font, {name}", "command": ["minimap-font", "--copy", f"{{folder}}/{COPY}", *words], "files": {**REAL, **(files or {})}}

    henesys, perion = full("Victoria Road", "Henesys"), full("Victoria Road", "Perion")
    bare = np.zeros_like(henesys)
    made = {**recording("one", henesys, henesys, bare), **recording("two", henesys, perion), **recording("none", bare)}
    shared = json.loads((ROOT / "leafpeek/builtin/templates/minimap.json").read_text(encoding="utf-8"))
    fewer = {**shared, "letters": {c: its for c, its in shared["letters"].items() if c not in "Hy"}, "pair_gaps": {pair: gap for pair, gap in shared["pair_gaps"].items() if not set(pair) & set("Hy")}}
    lacking = {**made, f"{TEMPLATES}/minimap.json": {"text": json.dumps(fewer)}}
    one = ["--title", "one", "Victoria Road", "Henesys"]
    yield case("nothing new", *one, files=made)
    yield case("two letters", *one, files=lacking)
    yield case("two letters, not written", *one, "--dry-run", files=lacking)
    yield case("two titles", *one, "--title", "two:2-2", "Victoria Road", "Perion", files=lacking)
    for which in ("crossover", "windows"):
        yield case(f"for {which}", *one, "--font-set", which, files=lacking)
    alone = {name: what for name, what in {**made, **{f"{TEMPLATES}/minimap.json": {"copy": "leafpeek/builtin/templates/minimap.json"}}}.items()}
    yield {**case("the first letters for windows", *one, "--title", "two:2-9", "Victoria Road", "Perion", "--font-set", "windows"), "files": alone}
    yield case("frames with two titles", "--title", "two", "Victoria Road", "Henesys", files=made)
    yield case("frames without a title", "--title", "none", "Victoria Road", "Henesys", files=made)
    yield case("a range without frames", "--title", "one:7-9", "Victoria Road", "Henesys", files=made)
    yield case("no such recording", "--title", "nowhere", "Victoria Road", "Henesys")
    yield case("no such map", "--title", "one", "Victoria Road", "Nowhere", files=made)
    yield case("another map's title", "--title", "one", "Victoria Road", "Perion", files=made)


def frames_of_the_bar() -> Iterator[tuple[str, np.ndarray, dict[str, Any]]]:
    """Made pictures whose status bar reads, with their labels' values. All but the bar is black, so that they stay small."""
    seen = set()
    for line in (ROOT / "rust/books/made.jsonl").read_text(encoding="utf-8").splitlines()[1:]:
        one = json.loads(line)
        names = ("hp", "hp_max", "mp", "mp_max", "exp", "exp_percent", "level")
        values = {name: one["readings"].get(name, {}).get("value") for name in names}
        if one["browser"] or one["picture"] in seen or None in values.values() or one["scale"] != 1:
            continue
        seen.add(one["picture"])
        values["exp_percent"] = float(np.frombuffer(bytes.fromhex(values["exp_percent"]["f64"]), ">f8")[0])
        whole = cv2.imread(str(ROOT / one["picture"]))
        x, y = status_bar.expected_place(whole.shape)
        kept = np.zeros_like(whole)
        kept[y - 9:y + 16, x - 3:x + 440 + 125] = whole[y - 9:y + 16, x - 3:x + 440 + 125]
        yield Path(one["picture"]).stem, kept, values
        if len(seen) == 3:
            return


def build_templates_cases() -> Iterator[Case]:
    bars = list(frames_of_the_bar())

    def label(number: int, values: Mapping[str, Any], checked: Any = "a person") -> dict[str, Any]:
        return {**labels.new(f"frames/{number:06d}.png", {"ui_size": None, "filter": None}, "made"), "values": dict(values), "checked_by": checked}

    def recorded(*frames: tuple[np.ndarray, dict[str, Any] | None]) -> Files:
        said = [json.dumps({**one, "frame": f"frames/{number:06d}.png"}) for number, (_, one) in enumerate(frames, 1) if one is not None]
        return {**recording("bars", *(pixels for pixels, _ in frames)), f"{RECORDINGS}/bars/labels.jsonl": {"text": "\n".join(said) + "\n"}}

    def case(name: str, *words: str, files: Files | None = None) -> Case:
        return {"case": f"build-templates, {name}", "command": ["build-templates", "--copy", f"{{folder}}/{COPY}", *words], "files": {**REAL, **(files or {})}}

    every = [f"bars:{number:06d}" for number in range(1, len(bars) + 1)]
    good = recorded(*((pixels, label(1, values)) for _, pixels, values in bars))
    yield case("every frame", *every, files=good)
    for number in range(len(bars)):
        pixels, values = bars[number][1:]
        alone = recorded((pixels, label(1, values)))
        yield case(f"frame {number + 1} alone", every[0], files=alone)
        yield case(f"the level of frame {number + 1}", "--levels-only", every[0], files=alone)
    levels = json.loads((ROOT / "leafpeek/builtin/templates/level.json").read_text(encoding="utf-8"))
    pixels, values = bars[1][1:]
    digit = str(values["level"])[0]
    stored = {f"{TEMPLATES}/level.json": {"text": json.dumps({c: its for c, its in levels.items() if c != digit})}}
    other = {f"{TEMPLATES}/level.json": {"text": json.dumps({**levels, digit: [row.replace(".", "#", 1) for row in levels[digit]]})}}
    for only in ((), ("--levels-only",)):
        what = "the levels" if only else "all"

        def one_frame(name: str, picture: np.ndarray, said: dict[str, Any] | None, more: Files | None = None, frame: str = every[0]) -> Case:
            return case(f"{what}, {name}", *only, frame, files={**recorded((picture, said)), **(more or {})})

        yield one_frame("a new digit", pixels, label(1, values), stored)
        yield one_frame("a digit unlike the one stored", pixels, label(1, values), other)
        yield one_frame("no label", pixels, None)
        yield one_frame("not checked", pixels, label(1, values, None))
        yield one_frame("another level", pixels, label(1, {**values, "level": 7}))
        yield one_frame("no level", pixels, label(1, {**values, "level": None}))
        yield one_frame("no status bar", np.zeros_like(pixels), label(1, values))
        yield one_frame("no such frame", pixels, label(1, values), frame="bars:000009")
        yield one_frame("another HP", pixels, label(1, {**values, "hp": values["hp"] + 1000000}))
        yield one_frame("only the EXP's number", pixels, label(1, {**values, "exp_format": "number"}))
        yield one_frame("no values", pixels, label(1, {}))
        for name in ("bars", "bars:", ":000001"):
            yield one_frame(f"a frame named {name}", pixels, label(1, values), frame=name)
        twice = pixels.repeat(2, 0).repeat(2, 1)
        yield one_frame("doubled", twice, label(1, values), stored)
        yield one_frame("checked by nobody", pixels, label(1, values, ""))
        yield one_frame("HP below 0", pixels, label(1, {**values, "hp": -1}))
        for tall in (720, 719):  # twice that is as tall as the tallest window, and just less
            low = pixels[-tall:] if len(pixels) >= tall else np.vstack([np.zeros((tall - len(pixels), *pixels.shape[1:]), np.uint8), pixels])
            yield one_frame(f"doubled, {2 * tall} pixels tall", low.repeat(2, 0).repeat(2, 1), label(1, values), stored)
        yield one_frame("a tall frame at its normal size", np.vstack([np.zeros((1440 - len(pixels), *pixels.shape[1:]), np.uint8), pixels]), label(1, values), stored)
        spec = status_bar.StatusBar.areas["level"]
        place = status_bar.StatusBar().locate(pixels)
        x, y = 2 * (place.x + spec.x), 2 * (place.y + spec.y)
        spots = {"first": (0, 1), "last": (2 * spec.height - 1, 2 * spec.width - 1), "below": (2 * spec.height, 1), "right": (1, 2 * spec.width), "low": (2 * spec.height - 1, 0), "far": (0, 2 * spec.width - 1)}
        for spot, (row, column) in spots.items():
            other_pixel = twice.copy()
            other_pixel[y + row, x + column] ^= 1
            yield one_frame(f"doubled, another pixel at the badge: {spot}", other_pixel, label(1, values), stored)
        rough = twice.copy()
        rough[1::2] = np.clip(rough[1::2].astype(int) + 1, 0, 255)
        yield one_frame("nearly doubled", rough, label(1, values), stored)
        changed = pixels.copy()
        changed[-30:-14] = changed[-30:-14][:, ::-1]
        yield one_frame("a changed bar", changed, label(1, values))
        yield case(f"{what}, two frames that differ", *only, *every[:2], files=recorded((pixels, label(1, values)), (pixels, label(1, {**values, "mp": values["mp"] + 1, "exp": values["exp"] + 1}))))


def description_font_cases() -> Iterator[Case]:
    import test_descriptions

    def shop_frame(shop: Sequence[str], name: str) -> np.ndarray:
        """The tests' picture of a shop and a description, without the noise around them, so that it stays small."""
        pixels = test_descriptions.shop_frame(shop, name=name)
        noise = np.random.default_rng(3).integers(0, 120, pixels.shape, np.uint8)
        pixels[(pixels == noise).all(axis=-1)] = 0
        return pixels

    def case(name: str, *words: str, files: Files | None = None) -> Case:
        return {"case": f"description-font, {name}", "command": ["description-font", "--copy", f"{{folder}}/{COPY}", *words], "files": {**REAL, **(files or {})}}

    windows = ("--font-set", "windows")
    lines = {f"{FIXTURES}/windows/{size}": {"copies": f"tests/fixtures/windows/{size}"} for size in ("bold14", "bold12")}
    for size in ("bold14", "bold12"):
        yield case(f"the lines of the repository, {size}", *windows, "--letters", size, files=lines)
        yield case(f"the lines of the repository, {size}, not written", *windows, "--letters", size, "--dry-run", files=lines)
        yield case(f"none in the repository, {size}", *windows, "--letters", size)
        yield case(f"the shared letters, {size}", "--letters", size)
        yield case(f"the shared letters, {size}, not written", "--letters", size, "--dry-run", files=lines)
        yield case(f"a line that is gone, {size}", *windows, "--letters", size, files={**lines, f"{FIXTURES}/windows/{size}/{'names' if size == 'bold14' else 'lines'}.json": {
            "text": json.dumps({"gone.png": "Iron Ore" if size == "bold14" else {"text": "+1", "table": True, "item": [1]}})}})

    shared = Font.load("bold14", "crossover")
    own = Font({**{c: Glyph(g.ink, 1 + ord(c) % 2, 1 + ord(c) // 2 % 2) for c, g in shared.glyphs.items()}, " ": Glyph(np.zeros((13, 0), bool), 0, 5)})
    small = Font.load("bold12", "windows")

    def samples(names: Sequence[str], folder: str = "samples/bold14") -> Files:
        found: Files = {}
        for number, name in enumerate(names, 1):
            found[f"{folder}/{number}.json"] = {"text": json.dumps({"text": name, "candidates": [name]})}
            found[f"{folder}/{number}.png"] = png(white(own.draw(name)))
        return found

    def values(texts: Sequence[str], folder: str = "samples/bold12") -> Files:
        found: Files = {}
        for number, text in enumerate(texts, 1):
            speeds = sorted(description_font.descriptions.SPEEDS)
            about = {"texts": speeds if text in speeds else [text], "table": text not in speeds, "item": [1302000 + number], "label": "Attack Speed" if text in speeds else "STR", "key": str(number)}
            found[f"{folder}/{number}.json"] = {"text": json.dumps(about)}
            found[f"{folder}/{number}.png"] = png(white(small.draw(text)))
        return found

    names = NAMES[:12]
    yield case("samples", *windows, "{folder}/samples/bold14", files=samples(names))
    yield case("samples that lack letters", *windows, "--allow-fewer", "{folder}/samples/bold14", files=samples(names))
    first = {f"{TEMPLATES}/bold14.json": {"copy": "leafpeek/builtin/templates/bold14.json"}}
    yield {**case("the first letters", *windows, "{folder}/samples/bold14"), "files": {**first, **samples(names)}}
    yield case("samples of one name", *windows, "{folder}/samples/bold14", files=samples(["Iron Ore", "Iron Ore"]))
    yield case("samples of a name that is in no table", *windows, "{folder}/samples/bold14", files=samples(["Iron Oreo"]))
    clash = samples(names)
    clash["samples/bold14/2.png"] = png(white(own.draw("Gold Orc")))
    yield case("samples that disagree", *windows, "{folder}/samples/bold14", files=clash)
    odd = {"90.json": {"text": '{"text": "Iron'}, "91.json": {"text": json.dumps({"text": "Iron Ore", "candidates": ["Iron Ore"]})}, "92.json": {"text": json.dumps({"text": "Iron Ore", "candidates": ["Iron Ore"]})},
           "92.png": {"text": "not a picture"}, "93.json": {"text": json.dumps({"text": "Iron Ore", "candidates": [5]})}, "94.json": {"text": json.dumps({"text": 5, "candidates": ["Iron Ore"]})}, "95.json": {"text": "[]"},
           "100.json": {"text": json.dumps({"text": "Iron Ore", "candidates": []})}}
    for size in ("bold14", "bold12"):
        yield case(f"samples that cannot be read, {size}", *windows, "--dry-run", "--letters", size, f"{{folder}}/samples/{size}",
                   files={**(samples(names) if size == "bold14" else values(["+6", "+6", "+16"])), **{f"samples/{size}/{name}": what for name, what in odd.items()}})
    fast = ["Very Fast", "Very Fast", "Fast", "Fast", "+12", "+21", "+12", "+21"]
    yield case("samples of values", *windows, "--letters", "bold12", "--allow-fewer", "{folder}/samples/bold12", files=values(fast))
    yield case("samples of values, not written", *windows, "--letters", "bold12", "--dry-run", "{folder}/samples/bold12", files=values(fast))
    yield case("samples of values with the lines of the repository", *windows, "--letters", "bold12", "{folder}/samples/bold12", files={**lines, **values(fast)})
    many = [text for text in VALUES if all(c in small.glyphs for c in text)] * 2
    yield case("many samples of values", *windows, "--letters", "bold12", "--allow-fewer", "{folder}/samples/bold12", files=values(many))
    wrong = values(["+12", "+21", "+12", "+21"])
    wrong["samples/bold12/2.png"] = png(white(small.draw("+27")))
    yield case("samples of values that disagree", *windows, "--letters", "bold12", "{folder}/samples/bold12", files=wrong)

    frames = [shop_frame(["Opal", "Blue Cap"], name="Blue Cap"), shop_frame(["Opal", "Pink Bow"], name="Blue Cap"), shop_frame(["Opal", "Pink Bow"], name="Pink Bow"),
              shop_frame(["Opal", "Pink Bow"], name="Pink Bow")]
    shops = {**recording("shops", *frames), **recording("alone", frames[0]), **recording("broken", frames[3], frames[3])}
    shops[f"{RECORDINGS}/broken/frames/000002.png"] = {"text": "no picture"}
    entries = [{"type": "header"}, {"type": "frame", "file": "frames/000001.png"}, {"type": "capture_failure"}, {"type": "frame", "file": "frames/000002.png"}, 5]
    failed = {**recording("failed", frames[3], frames[3], frames[3]), f"{RECORDINGS}/failed/recording.jsonl": {"text": "".join(json.dumps(one) + "\n" for one in entries) + "{\n"}}
    for name in ("shops", "alone", "broken", "failed", "shops:3-4", "shops:8-9", "nowhere"):
        yield case(f"the recording {name}", *windows, "--dry-run", name, files={**lines, **shops, **failed})
        yield case(f"the recording {name}, for values", *windows, "--dry-run", "--letters", "bold12", name, files={**lines, **shops, **failed})
    tasks = {f"tasks/names/{number}/frames/000001.png": png(np.zeros((8, 8, 3), np.uint8)) for number in range(1, 13)}
    described = {f"seen/{name}": {"copy": f"tests/fixtures/windows/bold12/descriptions/{name}"} for name in ("07.png", "27.png")}
    for size in ("bold14", "bold12"):
        many = {**lines, **tasks, **described, "empty": {"folder": True}, "seen/odd.png": {"text": "x"}, "black/1.png": png(np.zeros((400, 400, 3), np.uint8))}
        for source in ("tasks/names", "empty", "seen", "seen/07.png", "black", "black/1.png", "samples/bold14", "samples/bold12", "samples/other", "tasks/names/3"):
            yield case(f"the source {source}, {size}", *windows, "--dry-run", "--letters", size, f"{{folder}}/{source}", files=many)
        yield case(f"two empty sources, {size}", *windows, "--letters", size, "{folder}/empty", "nowhere", files=many)
        yield case(f"an empty source and another, {size}", *windows, "--dry-run", "--letters", size, "{folder}/empty", "{folder}/samples/bold14", files={**many, **samples(names)})


def odd_lines() -> Iterator[Case]:
    """Names with something like an improvement behind them, and values of which only some are speeds; each twice, so that their letters count."""
    for number, tail in enumerate((" (+)", " (+a)", " (+1)", " (+12)", " (+\u0661)", " (1)", " (+1", " (+1) (+2)")):
        drawing = Drawing(random.Random(f"improved {number}"), 13, 0)
        lines = [{"rows": rows(drawing.draw(name + tail)), "candidates": [name + tail], "label": f"line {at}", "table": False, "item": [], "improved": improved}
                 for at, (name, improved) in enumerate((("Iron Ore", True), ("Gold Ore", True), ("Silver Ore", False)))]
        yield {"case": f"names that end with{tail}", "learn": "bold", "size": 14, "known": {}, "lines": lines}
    for number, texts in enumerate((["Fast"], ["Fast", "Slow"], ["Fast", "+1"], [])):
        for table in (True, False):
            drawing = Drawing(random.Random(f"speeds {number}"), 11, 0)
            lines = [{"rows": rows(drawing.draw("Fast")), "candidates": texts, "label": f"line {at}", "table": table, "item": [1302000 + at], "improved": False} for at in range(3)]
            known = {one: rows(drawing.letter(one)[0]) for one in "Fast"}
            yield {"case": f"a value that may be {texts}, table {table}", "learn": "bold", "size": 12, "known": known, "lines": lines}


def cases() -> Iterator[Case]:
    yield from odd_lines()
    yield from (title(number) for number in range(400))
    yield from (bold(number, size) for size in (14, 12) for number in range(500))
    yield from minimap_font_cases()
    yield from build_templates_cases()
    yield from description_font_cases()
