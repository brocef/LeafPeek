"""Writes what the commands answer that cut the game's own drawing from recordings: `learn-pictures`, the items' pictures, and `cut-pointer-hand`, the forms of the pointer's hand.
`leafpeek-dev` then has to answer the same.

    python tools/answers_cutting.py write   runs Python's tools on made-up pictures and writes rust/books/cutting.jsonl.gz
    python tools/answers_cutting.py check   says whether Python still answers so, and writes nothing

The book has the form of rust/books/making.jsonl.gz (tools/answers_making.py says what its lines hold). The pictures are drawn as the tests of the two tools draw them."""

from __future__ import annotations

import contextlib
import gzip
import io
import json
import os
import re
import sys
import tempfile
from collections.abc import Iterable, Iterator, Mapping
from multiprocessing.pool import ThreadPool
from pathlib import Path
from typing import Any
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tests"), str(ROOT), str(Path(__file__).resolve().parent)]  # the tests first, for their conftest.py

import cut_pointer_hand  # noqa: E402
import cv2  # noqa: E402
import learn_pictures  # noqa: E402
import numpy as np  # noqa: E402
from answers_making import held, lay, outcome  # noqa: E402
from leafpeek.builtin import inventory, slots  # noqa: E402

BOOK = ROOT / "rust" / "books" / "cutting.jsonl.gz"
COPY = "copy of LeafPeek"
TABLE = f"{COPY}/leafpeek/tables/pictures.json"
KEPT = f"{COPY}/leafpeek/tables/item-pictures"
HANDS = f"{COPY}/leafpeek/builtin/templates/pointer-hand"
Case = dict[str, Any]


def png(pixels: np.ndarray) -> dict[str, str]:
    done, data = cv2.imencode(".png", pixels, [cv2.IMWRITE_PNG_COMPRESSION, 9])
    assert done
    return {"hex": data.tobytes().hex()}


def recording(name: str, *pictures: np.ndarray) -> dict[str, Any]:
    return {f"data/recordings/{name}/frames/{number:06d}.png": png(pixels) for number, pixels in enumerate(pictures, 1)}


def doubled(pixels: np.ndarray) -> np.ndarray:
    return pixels.repeat(2, 0).repeat(2, 1)


def learning() -> Iterator[Case]:
    from test_inventory import PICTURE, window
    from test_learn_pictures import CORNER, EDGE, PRINT, SLOT, covered, picture_of
    from test_shop import OWN, STOCK, empty_shop, write
    from test_status_bar import frame_with

    def case(name: str, table: dict[str, str | None], files: dict[str, Any], *recordings: str, **more: Any) -> Case:
        about = {"about": "Ein Büchlein", "pictures": table}
        return {"case": f"learn-pictures, {name}", "command": ["learn-pictures", *(recordings or ("made",)), "--copy", f"{{folder}}/{COPY}"],
                "files": {TABLE: {"text": json.dumps(about, ensure_ascii=False)}, "data/recordings": {"folder": True}, **files}, **more}

    def shop(*rows: tuple[int, int, str], hand: bool = False) -> np.ndarray:
        pixels = empty_shop()
        for side, row, name in rows:
            write(pixels, side, row, name, 400)
        top, left = SLOT["shop"]
        pixels[top:top + 32, left:left + 32] = PICTURE
        return pixels

    item = picture_of("shop")
    yield case("a new item", {}, recording("made", item, item, item))
    yield case("too seldom", {}, recording("made", item, item))
    yield case("over two recordings", {}, {**recording("one", item, item), **recording("two", item)}, "one", "two")
    yield case("no recording", {PRINT: "Screw"}, {})
    recordings = recording("made", item, item, item)
    yield {**case("no recording is named", {"0123456789abcdef": None}, {}), "command": ["learn-pictures", "--copy", f"{{folder}}/{COPY}"]}
    yield case("files that are no pictures", {}, {**recordings, "data/recordings/made/frames/000000.png": {"text": "x"}, "data/recordings/made/frames/notes.txt": {"text": "x"}})
    yield case("its picture is there", {PRINT: "Screw"}, {**recordings, f"{KEPT}/{PRINT}.png": png(np.zeros((32, 32, 3), np.uint8))})
    for known in ("Leaf", "Screw", None, "", "Scr"):
        yield case(f"known as {known!r}", {PRINT: known}, recordings)
    short = [shop((OWN, 0, "Dragon Sk...")) for _ in range(3)]
    for known in ("Dragon Skin", "Dragon Scale"):
        yield case(f"a shortened name, known as {known!r}", {PRINT: known}, recording("made", *short))
    curly = [shop((OWN, 0, "Drake's Blood")) for _ in range(3)]
    yield case("a curly apostrophe", {PRINT: "Drake’s Blood"}, recording("made", *curly))
    scroll = shop((OWN, 0, "Scroll: Cape for LUK 60%"), (STOCK, 0, "Red Potion"), (STOCK, 1, "Orange Potion"), (OWN, 1, "Leather"))
    yield case("several rows, whose slots look alike", {}, recording("made", scroll, scroll, scroll))
    two = shop((OWN, 0, "Screw"), (OWN, 1, "Leather"))
    yield case("an item with two pictures", {}, recording("made", two, two, two, item))
    for place in ("shop", "inventory"):
        table = {} if place == "shop" else {PRINT: "Screw"}
        for name, at in (("corner", CORNER), ("edge", EDGE)):
            yield case(f"{place}, the hand over the {name} first", table, recording("made", *[covered(place, at)] * 3, picture_of(place)))
        yield case(f"{place}, always under the hand", table, recording("made", *[covered(place)] * 3))
        yield case(f"{place}, known and always under the hand", {PRINT: "Leaf"}, recording("made", *[covered(place)] * 3))
        yield case(f"{place}, known without a name and always under the hand", {PRINT: None}, recording("made", *[covered(place)] * 3))
    bag = picture_of("inventory")
    yield case("inventory, unknown", {}, recording("made", bag, bag, bag))
    yield case("inventory, unknown and seldom", {}, recording("made", bag, bag))
    other = bag.copy()
    left, top = 100 + inventory.FIRST[0] + 2 * inventory.PITCH[0], 50 + inventory.FIRST[1] + 3 * inventory.PITCH[1]
    other[top:top + 32, left:left + 32] = PICTURE[::-1]
    yield case("inventory, two that are unknown", {}, recording("made", bag, other, other, other))
    other[50 + inventory.TAB_ROW, 100 + inventory.TABS["etc"]] = 0
    yield case("inventory, no tab is told", {}, recording("made", other, other, other))
    yield case("inventory, cut off by the picture's edge", {}, recording("made", *[bag[:50 + inventory.FIRST[1] + 20]] * 3, *[bag[:, :100 + inventory.PITCH[0] + 10]] * 3, *[bag[:, :290]] * 3))
    assert slots.fingerprint(PICTURE) == PRINT and window({}).shape[2] == 3
    # A doubled interface is told by its status bar
    small = frame_with("level-41", 1280, 800).pixels.copy()
    small[0:32, 0:32] = 7
    part = item[197:573, 454:915]
    small[100:100 + part.shape[0], 300:300 + part.shape[1]] = part
    yield case("a doubled interface", {}, recording("made", *[doubled(small)] * 3))
    yield case("at the picture's upper edge", {}, recording("made", *[item[197:]] * 3))  # further up, Python breaks


def cutting() -> Iterator[Case]:
    from fakes import pasted
    from test_status_bar import frame_with

    forms = {path.stem: cv2.imread(str(path), cv2.IMREAD_UNCHANGED) for path in sorted(cut_pointer_hand.FOLDER.glob("*.png"))}
    grounds = [128, 60, 200, 90, 170]

    def shown(form: np.ndarray, *places: tuple[int, int], height: int = 768, width: int = 160, ground: int | None = None) -> list[np.ndarray]:
        """A picture for each place, with the form there on a ground of its own."""
        return [pasted(np.full((height, width, 3), ground or grounds[number % len(grounds)], np.uint8), form[..., :3], form[..., 3] > 0, top, left) for number, (top, left) in enumerate(places)]

    def case(name: str, files: dict[str, Any], *words: str, own: bool = True) -> Case:
        hands = {HANDS: {"copies": "leafpeek/builtin/templates/pointer-hand"} if own else {"folder": True}}
        return {"case": f"cut-pointer-hand, {name}", "command": ["cut-pointer-hand", *words, "--jobs", "2", "--copy", f"{{folder}}/{COPY}"], "files": {"data/recordings": {"folder": True}, **hands, **files}}

    three = ((30, 30), (300, 77), (641, 5))
    all_forms = {}
    for name, form in forms.items():
        all_forms |= recording(name, *shown(form, *three, (500, 100)))
    yield case("every form, with nothing to start from", all_forms, own=False)
    yield case("every form, known", all_forms)
    yield case("every form, asked", all_forms, "--check")
    pointing, closed = forms["pointing"], forms["closed"]
    yield case("two forms, with names", {**recording("a", *shown(pointing, *three)), **recording("b", *shown(closed, *three, (90, 90)))}, "--names", "first,,second", own=False)
    yield case("two forms, one name", {**recording("a", *shown(pointing, *three)), **recording("b", *shown(closed, *three, (90, 90)))}, "a", "b", "--names=first", own=False)
    yield case("another folder", recording("a", *shown(pointing, *three)), "--out", "{folder}/to/there")
    yield case("two places only", recording("a", *shown(pointing, *three[:2], three[0])), "--check")
    yield case("one place in three recordings", {name: file for one in "abc" for name, file in recording(one, *shown(pointing, three[0])).items()}, "--check")
    yield case("no recordings", {}, "--check")
    yield case("no such recording", {}, "none", "--check")
    red = pointing.copy()
    red[(red[..., :3] == cut_pointer_hand.CREAM[0]).all(-1), :3] = cut_pointer_hand.CREAM[1]
    yield case("a new form", recording("a", *shown(red, *three)), "--check")
    yield case("a new form, cut", recording("a", *shown(red, *three)))
    mouse = forms["pointing-thumb-mouse"].copy()
    grey = (mouse[..., 0] == mouse[..., 1]) & (mouse[..., 1] == mouse[..., 2]) & np.isin(mouse[..., 0], [102, 136, 170, 187, 204, 238])
    mouse[grey, :3] = (34, 34, 204)
    yield case("another mouse over the hand", recording("a", *shown(mouse, *three)), "--check")
    yield case("another mouse over the hand, cut beside the free hand", {**recording("a", *shown(mouse, *three)), **recording("b", *shown(forms["pointing-thumb"], *three, (90, 90)))}, own=False)
    # What stands behind it differs by a little, so that only a part of the sightings agrees
    many = shown(pointing, *[(20 + 40 * n % 700, 10 + 13 * n % 110) for n in range(40)], ground=100)
    for number, pixels in enumerate(many):
        top, left = 20 + 40 * number % 700, 10 + 13 * number % 110
        pixels[top + 31, left + 16] = 0 if number % 34 else 50
    yield case("a pixel that not all share", recording("a", *many), own=False)
    for height in (767, 768, 900):
        for words in ((), ("--any-height",)):
            yield case(" ".join([f"pictures {height} pixels tall", *words]), recording("a", *shown(pointing, *three, height=height)), "--check", *words)
    small = frame_with("level-41", 1280, 800).pixels
    yield case("a doubled interface", recording("a", *[doubled(pasted(small, pointing[..., :3], pointing[..., 3] > 0, top, left)) for top, left in three]), "--check")
    for name, where in (("the edge", ((-1, 30), (-2, 60), (-3, 90))), ("near the edge", ((0, 30), (0, 60), (1, 90)))):
        yield case(name, recording("a", *shown(closed, *where)), "--check")
    # An item's picture that is known not to be the hand
    found = {}
    for path in sorted((ROOT / "leafpeek" / "tables" / "item-pictures").glob("*.png")):
        art = cv2.imread(str(path))
        frame = np.full((768, 64, 3), 0, np.uint8)
        frame[100:132, 10:42] = art
        frame[(frame == slots.EMPTY).all(-1)] = 0
        for _, _, region in cut_pointer_hand.regions(frame):
            if cut_pointer_hand.fingerprint(region) in cut_pointer_hand.NOT_THE_HAND:
                found[path.stem] = [np.roll(frame, 50 * n, 0) for n in range(3)]
    for print_, pictures in found.items():
        yield case(f"not the hand, {print_}", recording("a", *pictures), "--check")


def cases() -> Iterator[Case]:
    yield from learning()
    yield from cutting()


def answered(case: Mapping[str, Any]) -> dict[str, Any]:
    with tempfile.TemporaryDirectory() as temporary, contextlib.ExitStack() as stack:
        folder = Path(temporary).resolve() / "case"
        folder.mkdir()
        lay(case, folder)
        before = held(folder)
        tool, *words = [word.replace("{folder}", str(folder)) for word in case["command"]]
        at = words.index("--copy")
        del words[at:at + 2]
        stack.enter_context(mock.patch.dict(os.environ, {"LEAFPEEK_DATA": str(folder / "data"), "COLUMNS": "80"}))
        stack.enter_context(mock.patch.object(learn_pictures, "TABLE", folder / TABLE))
        stack.enter_context(mock.patch.object(learn_pictures, "PICTURES", folder / KEPT))
        stack.enter_context(mock.patch.object(cut_pointer_hand, "FOLDER", folder / HANDS))
        stack.enter_context(mock.patch.object(cut_pointer_hand, "Pool", ThreadPool))
        out, errors, here = io.StringIO(), io.StringIO(), os.getcwd()
        os.chdir(folder)
        try:
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(errors):
                code = (learn_pictures if tool == "learn-pictures" else cut_pointer_hand).main(words) or 0
        except FileNotFoundError as missing:  # Rust says it in a line, where Python shows where it was
            code = 1
            print(missing, file=errors)
        finally:
            os.chdir(here)
        return outcome(folder, before, code, out.getvalue(), errors.getvalue())


def read(path: Path = BOOK) -> list[dict[str, Any]]:
    with gzip.open(path, "rt", encoding="utf-8") as file:
        return [json.loads(line) for line in file][1:]


def write(made: Iterable[Mapping[str, Any]], path: Path = BOOK) -> None:
    lines: list[Any] = [{"book": "cutting", "format": 1}, *({**case, "answer": answered(case)} for case in made)]
    text = "".join(json.dumps(line, ensure_ascii=False, separators=(",", ":")) + "\n" for line in lines)
    assert not re.search(r"/Users/|/home/|AppData", text)
    path.write_bytes(gzip.compress(text.encode(), 9, mtime=0))


def differences(made: Iterable[Mapping[str, Any]]) -> Iterator[str]:
    for case in made:
        if json.loads(json.dumps(answered(case))) != case["answer"]:
            yield case["case"]


def main() -> int:
    if sys.argv[1:] == ["write"]:
        write(cases())
        return 0
    if sys.argv[1:] == ["check"]:
        wrong = list(differences(read()))
        print("\n".join(wrong) or "Python answers as the book says")
        return 1 if wrong else 0
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
