"""An item's name in a gain message in which something bright behind a letter makes it look like another one: "Orange Potion" read as
"Orange Potlon", as in one recorded picture. Read by LeafPeek's own capture, on made pictures and the project owner's recordings."""

from __future__ import annotations

import numpy as np
import pytest

from leafpeek import extend
from leafpeek.builtin import gain_messages
from leafpeek.builtin.gain_messages import EXTENSION, ROWS, WIDTH, font
from leafpeek.engine.analysis import analyse
from leafpeek.engine.glyphs import Font, Glyph
from leafpeek.frames import data, pictures
from leafpeek.tables import items
from test_gain_messages import AREA, WHITE, background, read, write

STRENGTH = 0.6  # white ink is then 145 or more in every colour, and a shadow 102 or less
BEHIND, BESIDE = (200, 220, 235), (100, 200, 200)  # bright enough for ink; too bright for a shadow, and no ink, as its blue is low


@pytest.fixture(params=["crossover", "windows"])
def letters(request):
    """Both font sets."""
    with extend._reading_as(False, request.param):
        yield request.param


def drawn(text):
    ink = font().draw(text, width=WIDTH, start=WIDTH - font().advance(text))
    return ink, gain_messages._shadow(ink)


def lit(true, seen, category="Use", shadow=False):
    """A line that says `true`, with light behind it that makes it look like `seen`. With `shadow`, the places where the ink of `seen`
    would cast its shadow are dark, as if it were really written."""
    true, seen = (f"{name} x1 earned. ({category})" for name in (true, seen))
    (ink, _), (more, its_shadow) = drawn(true), drawn(seen)
    assert not (ink & ~more).any() and (more & ~ink).any()  # light can only add ink
    picture = write(background("dark"), 0, true, WHITE, STRENGTH)
    rows = picture[AREA.height - 12:AREA.height - 12 + ROWS]
    rows[more & ~ink] = BEHIND
    rows[its_shadow & ~drawn(true)[1]] = (3, 3, 3) if shadow else BESIDE
    return picture


def name(picture):
    line = read(picture)[0]
    return line and line.item


def test_the_letters_that_light_can_change_are_worked_out_from_the_font(letters):
    found = {c: {a: n for a, n in font().lit_from(c) if n <= 3} for c in font().glyphs if c != " "}
    wide_j = {} if letters == "windows" else {"j": {"i": 2}}  # on Windows a j moves the pen one column more than an i
    assert {c: smaller for c, smaller in found.items() if smaller} == wide_j | {
        "l": {"i": 1, "!": 1}, "t": {"l": 3}, "h": {"n": 2}, "y": {"v": 2}, "O": {"C": 3}, "Q": {"O": 3}, ",": {".": 2}, ":": {".": 1}}


def test_another_font_has_other_letters_that_light_can_change():
    def glyph(*rows, before=1, after=1):
        return Glyph(np.array([[p == "#" for p in row] for row in rows], bool), before, after)

    made = Font({"a": glyph("#.", "#."), "b": glyph("#.", "##"), "c": glyph("##", "##"), "d": glyph("#", "#", after=2),
                 "e": glyph("#", "#", after=5), " ": glyph("", "", before=0, after=3)})
    assert dict(made.lit_from("c")) == {"a": 2, "b": 1, "d": 2}  # d is a drawn narrower; e moves the pen further
    assert made.lit_from("e") == made.lit_from(" ") == ()


@pytest.mark.parametrize("true, seen, category", [("Orange Potion", "Orange Potlon", "Use"), ("Bronze Aroa Bo...", "Brohze Aroa Bo...", "Equip"),
                                                  ("Orange Potion", "Orange Potjon", "Use"), ("Slime Bubble", "Slime Bubbte", "Etc")])
def test_a_letter_changed_by_light_is_put_right(letters, true, seen, category):
    if letters == "windows" and "j" in seen:
        pytest.skip("no light makes an i a j on Windows: a j is one column wider there")
    assert items.known(true, category) and not items.known(seen, category)
    assert name(lit(true, seen, category)) == true


def test_an_i_lit_up_into_a_j_s_shape_gives_no_other_name_on_windows():
    """The two pixels of a j's tail, lit up below an i: no letter of the Windows font has that ink and width, so nothing is told."""
    with extend._reading_as(False, "windows"):
        true = "Orange Potion x1 earned. (Use)"
        picture = write(background("dark"), 0, true, WHITE, STRENGTH)
        rows = picture[AREA.height - 12:AREA.height - 12 + ROWS]
        i = WIDTH - font().advance(true) + font().advance("Orange Pot")
        j, dot = font().glyphs["j"].ink, i + font().glyphs["i"].before
        shape = np.zeros(rows.shape[:2], bool)
        shape[:, dot - 1:dot + 1] = j
        new = shape & ~drawn(true)[0]
        assert 0 < new.sum() <= gain_messages.MOST_LIT
        assert name(picture) == "Orange Potion"
        rows[new] = BEHIND
        assert name(picture) in (None, "Orange Potion")


def test_a_letter_with_its_shadow_is_kept_so_an_item_the_table_lacks_is_told_as_unknown(letters):
    assert name(lit("Orange Potion", "Orange Potlon", shadow=True)) == "Orange Potlon"
    assert name(write(background("dark"), 0, "Orange Potlon x1 earned. (Use)", WHITE, STRENGTH)) == "Orange Potlon"


def test_a_name_that_fits_no_item_is_kept(letters):
    assert name(lit("Strange Potion", "Strange Potlon")) == "Strange Potlon"


def test_a_name_that_fits_two_items_is_kept(letters, monkeypatch):
    """Both l's of "Fllx" are i's lit up, and the table has an item with the one and an item with the other."""
    both = ("Filx", "Flix")
    monkeypatch.setattr(gain_messages.items, "known", lambda shown, category=None: shown in both)
    assert name(lit("Fiix", "Fllx")) == "Fllx"
    both = ("Flix",)
    assert name(lit("Fiix", "Fllx")) == "Flix"


def test_a_name_the_table_has_is_never_changed(letters, monkeypatch):
    """When light made a letter of it, the line is not read: the name could be the other one."""
    both = ("Orange Potion", "Orange Potlon")
    monkeypatch.setattr(gain_messages.items, "known", lambda shown, category=None: shown in both)
    assert name(lit("Orange Potion", "Orange Potlon")) is None
    assert name(lit("Orange Potion", "Orange Potlon", shadow=True)) == "Orange Potlon"


def test_more_than_three_added_pixels_are_not_explained_away(letters):
    assert items.known("Dragon Skin", "Etc")
    assert name(lit("Dragon Skin", "Dragoh Skin", "Etc")) == "Dragon Skin"
    assert name(lit("Dragon Skin", "Dragoh Skih", "Etc")) == "Dragoh Skih"


@pytest.mark.owner_data  # reads the owner's recordings
@pytest.mark.parametrize("recording, number, place, shown, category", [("gameplay-2026-12-03", 528, 3, "Orange Potion", "Use"),
                                                                       ("gains-bright-2", 35, 0, "Bronze Aroa Bo...", "Equip")])
def test_the_two_recorded_lines_are_read_right(recording, number, place, shown, category):
    path = data.recording_path(recording) / "frames" / f"{number:06d}.png"
    if not path.exists():
        pytest.skip("needs the project owner's recording")
    from leafpeek.builtin import status_bar
    line = analyse(pictures.read(str(path)), [status_bar.EXTENSION, EXTENSION])["gain_lines"].value[place]
    assert line and (line.item, line.amount, line.category) == (shown, 1, category)
