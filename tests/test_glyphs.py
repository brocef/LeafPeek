"""Text drawn from templates reads back exactly, and anything hidden or damaged gives None, never another text."""

from __future__ import annotations

import numpy as np
import pytest

from leafpeek.engine.glyphs import Font


@pytest.fixture
def font():
    return Font.parse({
        "0": {"rows": ["###", "#.#", "###"], "before": 0, "after": 1},
        "1": {"rows": ["#", "#", "#"], "before": 1, "after": 2},
        "7": {"rows": ["###", "..#", "..#"], "before": 0, "after": 1},
    })


def test_text_reads_back(font):
    for text in ("0", "107", "7701", "1111"):
        assert font.read(font.draw(text)) == text


def test_every_hidden_column_or_changed_pixel_gives_none(font):
    ink = font.draw("10701")
    for x in range(ink.shape[1]):
        for width in range(1, 6):
            hidden = ink.copy()
            hidden[:, x:x + width] = False
            if (hidden != ink).any():
                got = font.read(hidden, start=0)
                assert got is None or got == "10701"[:len(got)] and not hidden[:, x:].any()
    for y, x in np.ndindex(ink.shape):
        changed = ink.copy()
        changed[y, x] ^= True
        assert font.read(changed, start=0) is None


def test_text_that_starts_in_the_wrong_place_gives_none(font):
    ink = font.draw("170")
    assert font.read(ink, start=0) == "170"
    assert font.read(np.pad(ink, ((0, 0), (4, 0))), start=0) is None


def test_no_ink_gives_none(font):
    assert font.read(np.zeros((3, 9), bool)) is None


def test_touching_letters_are_read_and_identical_ones_give_every_possible_text():
    font = Font.parse({
        "r": {"rows": ["##", "#.", "#."], "before": 0, "after": 0},  # touches the next letter
        "n": {"rows": ["##", "##", "##"], "before": 0, "after": 1},
        "I": {"rows": ["#", "#", "#"], "before": 1, "after": 1},
        "l": {"rows": ["#", "#", "#"], "before": 1, "after": 1},
    })
    assert font.texts(font.draw("rnr")) == ["rnr"]
    assert sorted(font.texts(font.draw("nI"))) == ["nI", "nl"]
    damaged = font.draw("rnr")
    damaged[0, 0] = False
    assert font.texts(damaged) == []
    assert font.texts(np.zeros((3, 5), bool)) == []


def test_a_letter_that_reaches_left_of_its_own_start_is_drawn_and_read():
    font = Font.parse({"A": {"rows": ["#.#", "###"], "before": -1, "after": 1}, "b": {"rows": ["#", "#"], "before": 1, "after": 1}})
    assert font.texts(font.draw("Ab")) == ["Ab"]
    assert font.texts(font.draw("bA")) == ["bA"]


def test_advance_is_how_far_draw_moves_the_pen(font):
    assert font.advance("1") == 1 + 1 + 2
    assert font.advance("0") == 0 + 3 + 1
    assert font.advance("107") == 4 + 4 + 4
    assert font.advance(" ") == 3  # this font has no space of its own
    assert font.advance("1 0") == 4 + 3 + 4
    spaced = Font.parse({
        "1": {"rows": ["#", "#", "#"], "before": 1, "after": 2},
        " ": {"rows": ["", "", ""], "before": 0, "after": 5},
    })
    assert spaced.advance(" ") == 5
    assert spaced.advance("1 1") == 4 + 5 + 4
    for a, b in (("1", "0"), ("10", " 7"), ("7 ", "1")):
        for s in (0, 2):
            whole = font.draw(a + b, width=40, start=s)
            parts = font.draw(a, width=40, start=s) | font.draw(b, width=40, start=s + font.advance(a))
            assert (whole == parts).all()
