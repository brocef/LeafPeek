"""The windows set's bold name letters (templates/windows/bold14.json), learned by `leafpeek description-font` from the owner's
Windows pictures. The committed crops are the name lines of those pictures: only their exact-white ink, two colours."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

import numpy as np
import pytest

from leafpeek import extend
from leafpeek.builtin import descriptions as d
from leafpeek.builtin.inventory import Inventory, Slot
from leafpeek.engine.analysis import ReadArea, analyse
from leafpeek.engine.glyphs import TEMPLATES, Font
from leafpeek.engine.learning import Learner
from leafpeek.extend import Reading
from leafpeek.frames import pictures
from leafpeek.tables.seen import SeenItems
from leafpeek.tools import description_font
from fakes import HAND_FORMS, hand, pasted

CROPS = Path(__file__).parent / "fixtures" / "windows" / "bold14"
NAMES = json.loads((CROPS / "names.json").read_text(encoding="utf-8"))
# The letters learned so far, and the committed names they read: a run that loses a letter fails here.
LEARNED = set(" '().:ABCDFGJKLMNOPRSTVWXabcdefghiklmnoprstuvwxyz") | {"tt"}  # 2026-12-15: the samples kept in play, (F) and (M)
# 2026-12-19: the "(+N)" of improved items. On Windows the "+" touches a 4, 6 or 7 after it, so each is one entry with it
LEARNED |= set("+123") | {"+4", "+6", "+7"}
LEARNED |= {"5"}  # 2026-12-21: "Cromi (+5)" from a report, and "5 O'Clock Shadow"; the "+" stands apart from the 5
LEARNED |= {"-"}  # 2026-12-21: "Black Red-Lined Shoes" from a report, and "One-Handed Axe Attack Scroll: Intermediate"
LEARNED |= {"q"}  # 2026-12-22: "Pet Equip Jump Scroll: Lesser", "Square Hammer" and "Aquamarine"
LEARNED |= {"Z"}  # 2026-12-22: "Zard (+5)" and "Zeco"
LEARNED |= {"Y"}  # 2026-12-22: "Yo Yo" and "Yellow Duke"
LEARNED |= {"Q"}  # 2026-12-22: "Blue Qi Pao" and "Race Queen Boots"
LEARNED |= {"0"}  # 2026-12-22: "Dark Avenger (+10)" and "Blue Calaf (+10)"
LEARNED |= {"+9"}  # 2026-12-22: "Blue Starlight (+9)" and "Blue Sauna Robe (+9)"; the "+" touches the 9
SAME_AS_THE_MAC = set("EHIU")  # learned, and the same as the Mac's, so the overlay does not repeat them
# every committed name but these reads; put a name here whose letters are not all learned yet
UNREAD: set[str] = set()
READ = set(NAMES.values()) - UNREAD
SHARED_SHA256 = "9be9a8ab81f37d375624cd33adfe850becf99eaa0006cea991787a011a447199"  # bold14.json before this item


def reading(font_set):
    token = extend._FONT_SET.set(font_set)
    try:
        yield
    finally:
        extend._FONT_SET.reset(token)


@pytest.fixture
def windows():
    yield from reading("windows")


@pytest.fixture
def crossover():
    yield from reading("crossover")


def around(ink: np.ndarray, colour: tuple[int, int, int] = d.WHITE) -> np.ndarray:
    """A description's top, as the reader cuts it from its dot, with this name line in white, or in an improved item's orange."""
    area = np.full((40, d.NAME + ink.shape[1] + 30, 3), (124, 74, 68), np.uint8)
    area[:ink.shape[0], d.NAME:d.NAME + ink.shape[1]][ink] = colour
    return area


def parts(name: str) -> tuple[str, int, tuple[int, int, int]]:
    """A committed name without its "(+N)", its N (0 for a clean piece), and the colour the game shows it in."""
    found = re.fullmatch(r"(.+) \(\+(\d+)\)", name)
    return (found[1], int(found[2]), d.ORANGE) if found else (name, 0, d.WHITE)


def test_each_crop_holds_only_its_line_s_ink_in_two_colours():
    for file in NAMES:
        pixels = pictures.read(str(CROPS / file))
        assert pixels.shape[0] == d.NAME_HEIGHT, file
        assert {tuple(p) for p in pixels.reshape(-1, 3).tolist()} == {(0, 0, 0), (255, 255, 255)}, file


def test_with_the_windows_letters_each_crop_reads_as_its_name_or_not_at_all(windows):
    """Exactly the crops whose letters are all learned read, each as its name; every other one reads as nothing."""
    assert set(READ) <= set(NAMES.values())
    for file, name in NAMES.items():
        base, improved, colour = parts(name)
        found = d._name(around(description_font.ink_of(CROPS / file), colour))
        if name in READ:
            assert found is not None and found[:2] == (base, improved), file
        else:
            assert found is None, file  # a letter not learned yet leaves the name unread, never misread


def test_every_letter_learned_so_far_is_in_the_overlay():
    overlay = json.loads((TEMPLATES / "windows" / "bold14.json").read_text(encoding="utf-8"))
    assert set(overlay["letters"]) == LEARNED
    assert not LEARNED & set(overlay["left_out"])


def test_with_the_shared_letters_no_crop_reads(crossover):
    for file in NAMES:
        assert d._name(around(description_font.ink_of(CROPS / file), parts(NAMES[file])[2])) is None, file


def test_an_improved_name_that_is_not_whole_is_not_read(windows):
    """Whichever of its last columns are gone, the name gives no other N and never a clean piece."""
    for file, name in NAMES.items():
        base, improved, colour = parts(name)
        if not improved:
            continue
        ink = description_font.ink_of(CROPS / file)
        for end in range(ink.shape[1] - 40, ink.shape[1]):
            assert d._name(around(ink[:, :end], colour)) is None, (file, end)


@pytest.mark.parametrize("form", sorted(HAND_FORMS))
def test_the_hand_over_an_improved_name_never_changes_it(windows, form):
    """The hand at fixed places over the end of four names: the right name and N, or nothing. Every form at every place over
    every committed one was measured once, outside the suite (the work item's implement round)."""
    colours, where = hand(form)
    reads = {True: 0, False: 0}
    for file in ("blue-avenger-1.png", "serpents-tongue-4.png", "sai-6.png", "cromi-5.png"):
        base, improved, colour = parts(NAMES[file])
        line = around(description_font.ink_of(CROPS / file), colour)
        end = line.shape[1] - 30
        for left in range(end - 36, end + 2, 4):
            for top in (-26, -18, -8, 0, 5, 9):
                found = d._name(pasted(line, colours, where, top, left))
                assert found is None or found[:2] == (base, improved), (file, top, left)
                reads[found is not None] += 1
    assert reads[True] and reads[False]  # at some places the hand covers the ink, at others not


def test_the_shared_letters_are_as_they_were():
    assert hashlib.sha256((TEMPLATES / "bold14.json").read_bytes()).hexdigest() == SHARED_SHA256


def test_every_windows_letter_is_13_rows_high_and_none_falls_back_to_a_mac_letter():
    overlay = json.loads((TEMPLATES / "windows" / "bold14.json").read_text(encoding="utf-8"))
    assert all(len(entry["rows"]) == 13 for entry in overlay["letters"].values())
    shared = json.loads((TEMPLATES / "bold14.json").read_text(encoding="utf-8"))
    # A letter learned the same as the Mac's (ink and spacing) is not repeated in the overlay; every other one is left out
    learned, _ = description_font.learn(description_font.committed("windows"))
    same = {c for c in shared if c in learned and learned[c] == shared[c]}
    assert same == SAME_AS_THE_MAC
    assert set(shared) - set(overlay["letters"]) - same <= set(overlay["left_out"])


def test_the_learned_space_is_used(windows):
    space = json.loads((TEMPLATES / "windows" / "bold14.json").read_text(encoding="utf-8"))["letters"][" "]["after"]
    assert d._bold(14).glyphs[" "].after == space and d._bold(14).glyphs[" "].ink.dtype == bool


def test_a_name_not_in_the_table_is_unreadable_on_windows_and_learning_records_nothing(tmp_path, windows):
    drawn = d._bold(14).draw("Earring Crit. Damage Scroll: Chaoss")  # one letter wrong: every letter learned, not a table name
    assert d._name(around(drawn)) is None
    pixels = np.random.default_rng(1).integers(0, 120, (720, 1280, 3), np.uint8)
    x, y = 300, 200
    dot = np.array([[abs(c - 2) + abs(r - 2) <= 2 for c in range(5)] for r in range(5)])
    pixels[y + 2:y + 7, x + 3:x + 8][dot] = d.DOT
    pixels[y:y + 13, x + d.NAME:x + d.NAME + drawn.shape[1]][drawn] = d.WHITE
    areas = {}
    readings = analyse(pixels, [d.EXTENSION], areas=areas, font_set="windows")
    assert readings["descriptions"].reason == "unreadable"
    readings["inventory"] = Reading.of(Inventory("use", (Slot(place=(10, 50, 32, 32)),), None))
    areas["inventory"] = ReadArea(0, 0, 170, 276, "")
    learner = Learner(SeenItems(tmp_path))
    for _ in range(3):
        _, new = learner.complete(pixels, readings, areas)
        assert new == []


def test_the_shared_set_still_reads_a_name_the_table_lacks(crossover):
    """Unchanged on the Mac: a single reading is taken even when the table lacks it."""
    drawn = d._bold(14).draw("Iron Oreo")
    assert d._name(around(drawn))[0] == "Iron Oreo"


def test_a_space_the_set_learned_replaces_the_mac_s(tmp_path, monkeypatch, windows):
    from leafpeek.engine import glyphs

    folder = tmp_path / "templates"
    (folder / "windows").mkdir(parents=True)
    (folder / "bold14.json").write_bytes((TEMPLATES / "bold14.json").read_bytes())
    overlay = {"letters": {" ": {"rows": [""] * 13, "before": 0, "after": 7}}, "left_out": []}
    (folder / "windows" / "bold14.json").write_text(json.dumps(overlay), encoding="utf-8", newline="\n")
    monkeypatch.setattr(glyphs, "TEMPLATES", folder)
    glyphs.clear_caches()
    try:
        assert d._bold(14).glyphs[" "].after == 7 and d._bold(14).glyphs[" "].ink.shape == (13, 0)
        assert "a b" in d._bold(14).texts(d._bold(14).draw("a b"))
    finally:
        glyphs.clear_caches()
    token = extend._FONT_SET.set("crossover")
    try:
        assert d._bold(14).glyphs[" "].after == 4  # the shared file has no space: the Mac's
    finally:
        extend._FONT_SET.reset(token)


def test_a_suffix_inside_a_name_is_not_taken_as_the_name_s_end(monkeypatch, windows):
    """On Windows the name checked against the table is the one returned: "Iron (+1) Ore" is not the known "Iron Ore"."""
    line = around(d._bold(14).draw("Chaos"))
    monkeypatch.setattr(d, "_all", lambda size, ink: ("Iron (+1) Ore",))
    assert d._name(line) is None
    monkeypatch.setattr(d, "_all", lambda size, ink: ("Iron Ore",))
    assert d._name(line)[0] == "Iron Ore"


def test_a_learned_space_of_no_width_is_never_used(tmp_path, monkeypatch, windows):
    """A space that does not move the pen would let reading go round forever: the Mac's width is used instead, and the tool never
    learns one."""
    from leafpeek.engine import glyphs

    assert min(description_font.SPACES) >= 1
    folder = tmp_path / "templates"
    (folder / "windows").mkdir(parents=True)
    (folder / "bold14.json").write_bytes((TEMPLATES / "bold14.json").read_bytes())
    overlay = {"letters": {" ": {"rows": [""] * 13, "before": 0, "after": 0}}, "left_out": []}
    (folder / "windows" / "bold14.json").write_text(json.dumps(overlay), encoding="utf-8", newline="\n")
    monkeypatch.setattr(glyphs, "TEMPLATES", folder)
    glyphs.clear_caches()
    try:
        assert d._bold(14).glyphs[" "].after == 4
        assert "a b" in d._bold(14).texts(d._bold(14).draw("a b"))
    finally:
        glyphs.clear_caches()
