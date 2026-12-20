"""The second try for an item's line in LeafPeek's own capture (`gain_messages._item_by_shadow`): over almost white ground the ground passes
as ink, so the line is read by its shadows. A name is told at its first reading, so most of these tests are about what must not be read."""

from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np
import pytest

from leafpeek import extend
from leafpeek.builtin import gain_messages
from leafpeek.builtin.gain_messages import FAINTEST, ROWS, WIDTH, font
from leafpeek.engine.glyphs import Font
from leafpeek.tables import items
from test_gain_checks import TOP, drawn, letters, newest  # noqa: F401 - `letters` runs each test here with both font sets
from test_gain_messages import AREA, WHITE, YELLOW, background, browser_area, from_a_browser, read, write

RECORDED = Path(__file__).parent / "fixtures" / "windows"


def pale(seed=1):
    """A message area on pale ground like the sky's: 222 to 246, soft, lighter in some places than in others."""
    soft = cv2.resize(np.random.default_rng(seed).uniform(222, 246, (AREA.height // 12 + 2, AREA.width // 12 + 2)), (AREA.width, AREA.height))
    return np.round(soft)[..., None].repeat(3, axis=2).astype(np.uint8)


def second(picture):
    """What the second try says of the newest line."""
    line = gain_messages._item_by_shadow(picture[TOP:TOP + ROWS].astype(float))
    return line and (line.item, line.amount)


LINES = [("Red Snail Shell", 1, "Etc"), ("Arrows for Cros...", 15, "Use"), ("Firewood", 124, "Etc"), ("Orange Potion", 12, "Use"), ("Horny Mushroo...", 7, "Etc")]


@pytest.mark.parametrize("name, count, category", LINES)
@pytest.mark.parametrize("colour", [WHITE, YELLOW], ids=["white", "yellow"])
@pytest.mark.parametrize("strength", [0.95, 0.75, 0.55])
def test_an_item_over_pale_ground_is_read_with_its_own_strength(name, count, category, colour, strength):
    """The ground shines through a faded line, so its brightness says nothing about its strength: `Gains` needs the right one."""
    for seed in range(4):
        picture = write(pale(seed), 0, f"{name} x{count} earned. ({category})", colour, strength)
        line = gain_messages._item_by_shadow(picture[TOP:TOP + ROWS].astype(float))
        assert line is not None and (line.kind, line.item, line.amount, line.category, line.drawn) == ("item", name, count, category, True)
        assert line.strength == pytest.approx(strength, abs=0.02)
        assert newest(picture) == (name, count)


@pytest.mark.parametrize("file, expected", [("red-snail-shell", ("Red Snail Shell", 1)), ("arrows-for-cros", ("Arrows for Cros...", 15)),
                                            ("firewood", ("Firewood", 1)), ("red-potion", ("Red Potion", 1)), ("leaf", None)])
def test_recorded_lines_over_pale_ground(file, expected):
    """Five lines of the Windows recording, of five messages that were read in none of its pictures. Leaf ends Maple Leaf, so it stays unread."""
    if extend.font_set() != "windows":
        pytest.skip("recorded on Windows")
    picture = background("dark")
    picture[TOP:TOP + ROWS] = cv2.imread(str(RECORDED / f"gain-pale-{file}.png"))
    assert newest(picture) == expected


def test_a_name_that_ends_a_longer_one_is_never_read_by_the_second_try():
    """The longer name's beginning can lie under a window that looks like ground. The first try still reads such a name where it can."""
    assert gain_messages._longer("Leaf", "Etc") and gain_messages._longer("Snail Shell", "Etc")
    for name in ("Leaf", "Snail Shell"):
        for ground in (pale(), background("dark")):
            assert second(write(ground, 0, f"{name} x1 earned. (Etc)", WHITE, 0.9)) is None
        assert newest(write(background("dark"), 0, f"{name} x1 earned. (Etc)", WHITE, 0.9)) == (name, 1)


@pytest.mark.parametrize("through", [0.0, 0.3])
@pytest.mark.parametrize("true, taken_for, category", [("Maple Leaf", "Leaf", "Etc"), ("Codex Page", "Pass", "Etc")])
def test_a_window_over_a_name_s_beginning_gives_no_other_name(through, true, taken_for, category):
    """Solid, and see-through with the letters under it showing faintly, ending at each column of the name. Drawing alone takes what is
    left for another name at some of them."""
    text, taken = f"{true} x1 earned. ({category})", set()
    line = write(background("dark"), 0, text, WHITE, 0.93)[TOP:TOP + ROWS].astype(float)
    assert gain_messages._item_by_shadow(line).item == true
    for edge in range(1, font().advance(true)):
        covered, end = line.copy(), WIDTH - font().advance(text) + edge
        covered[:, :end] = np.round(covered[:, :end] * through + np.array([70, 35, 25]) * (1 - through))
        by_drawing, found = gain_messages._item_drawn(covered), gain_messages._item_by_shadow(covered)
        taken.add(by_drawing and by_drawing.item)
        assert found is None or found.item == true, edge
    assert taken_for in taken or (taken_for, extend.font_set()) == ("Pass", "crossover")  # with the Mac's letters nothing fits what is left of Page


@pytest.mark.parametrize("shown, like", [("Orange Potian", "Orange Potion"), ("Rad Snail Shell", "Red Snail Shell"), ("Firewoad", "Firewood")])
def test_a_name_the_table_lacks_is_not_read_as_one_it_resembles(shown, like):
    """Drawing allows for ink that is hard to see, so a name with one other letter fits too. The exact check is what tells them apart."""
    category = "Use" if "Potion" in like else "Etc"
    picture = write(pale(), 0, f"{shown} x1 earned. ({category})", WHITE, 0.9)
    assert items.known(like, category) and not items.known(shown, category)
    assert gain_messages._item_drawn(picture[TOP:TOP + ROWS].astype(float)).item == like
    assert newest(picture) is None


def test_one_missing_pixel_of_ink_or_one_too_many_leaves_the_line_unread():
    text = "Firewood x1 earned. (Etc)"
    good, ink = write(pale(), 0, text, WHITE, 0.9), drawn(text)
    assert second(good) == ("Firewood", 1)
    y, x = next((y, x) for y, x in zip(*np.nonzero(ink)) if not ink[min(y + 1, ROWS - 1), min(x + 1, WIDTH - 1)])
    missing = good.copy()
    missing[TOP + y, x] = 20
    assert second(missing) is None
    y, x = next((y, x) for y in range(2, ROWS - 2) for x in range(WIDTH - font().advance("wood x1 earned. (Etc)"), WIDTH)
                if not ink[y - 1:y + 2, x - 1:x + 2].any() and not gain_messages._shadow(ink)[y - 1:y + 2, x - 1:x + 2].any())
    more = good.copy()
    more[TOP + y, x], more[TOP + y + 1, x + 1] = 250, 20
    assert second(more) is None


def test_a_digit_made_by_light_is_not_read_by_the_second_try():
    """The 3 of the count with light behind it looks like an 8, but the light casts no shadow."""
    true, seen = "Firewood x3 earned. (Etc)", "Firewood x8 earned. (Etc)"
    ink, more = drawn(true), drawn(seen)
    picture = write(pale(), 0, true, WHITE, 0.7)
    rows = picture[TOP:TOP + ROWS]
    rows[gain_messages._shadow(more) & ~gain_messages._shadow(ink)] = 130
    rows[more & ~ink] = 245
    assert second(picture) is None
    assert second(write(pale(), 0, seen, WHITE, 0.7)) == ("Firewood", 8)  # really written, it is read


def test_a_line_fainter_than_the_first_try_takes_is_not_read():
    """By its own strength, not by the ground that shines through it: such a line's last bracket is as bright as a fresh one's."""
    picture = write(pale(), 0, "Firewood x1 earned. (Etc)", WHITE, FAINTEST - 0.05)
    bracket = picture[TOP:TOP + ROWS][drawn(")")]
    assert bracket.min() / 255 > 0.85 and newest(picture) is None


def test_the_second_try_is_only_for_lines_the_first_cannot_take_apart(monkeypatch):
    """Not for a line it read, not for one it found doubtful, and never in a browser's pictures."""
    def never(line):
        raise AssertionError("the second try was asked")

    monkeypatch.setattr(gain_messages, "_item_by_shadow", never)
    clean = write(background("dark"), 0, "Orange Potion x1 earned. (Use)", WHITE, 0.9)
    assert gain_messages._item(clean[TOP:TOP + ROWS].astype(float)).item == "Orange Potion"
    monkeypatch.setattr(gain_messages, "_doubtful", lambda *a, **k: True)
    assert gain_messages._item(clean[TOP:TOP + ROWS].astype(float)) is None
    with from_a_browser():
        assert read(browser_area(write(pale(), 0, "Orange Potion x1 earned. (Use)", WHITE, 0.95)))[0] is not None


def test_the_second_try_draws_nothing_where_no_message_is(monkeypatch):
    """Most lines of most pictures hold none, and bright ground alone must not start the search."""
    monkeypatch.setattr(gain_messages, "_item_drawn", lambda line: pytest.fail("searched"))
    for ground in (pale(), background("dark"), background("bright"), background("noisy")):
        assert second(ground) is None


def test_the_names_of_a_category_are_listed_without_drawing_them(monkeypatch):
    """Equip can be shown in 16,000 ways. Drawing them all took over a second, in play, at the first line of the category."""
    font().advance("...")
    monkeypatch.setattr(Font, "draw", lambda *a, **k: pytest.fail("drawn"))
    gain_messages._names.cache_clear()
    names = gain_messages._names("Equip")
    assert len(names.shown) > 15000 and len(names.shown) == len(names.reach)


def test_a_listed_name_begins_where_its_drawing_does():
    for category in gain_messages.CATEGORIES:
        names = gain_messages._names(category)
        for i in range(0, len(names.shown), 40):
            drawing = gain_messages._drawing(names.shown[i])
            assert names.reach[i] == drawing.advance + gain_messages.PAD - drawing.first, names.shown[i]
