"""The spacing of the shared `names` font, against the gaps measured in the owner's recordings.

The V and J cases are two or three characters and the empty columns the game left between the ink of the letter on each side,
counted in the recordings on 2026-12-08 (work item 2026-12-06-check-the-spacing-of-v-and-j-against-more-of-the-game-s-own-text).
The end spacings, each letter's empty columns on its left and on its right, were checked against other characters' name tags
on 2026-12-10 (work item 2026-12-10-names-font-check-each-letter-s-left-and-right-empty-columns-against-other-players-name-tags-in-the).
Only single characters, pairs of two characters, "1 f" and numbers come from the recordings, never a name or the other texts
they came from, which are other players' names and shops.
"""

from __future__ import annotations

import pytest

from leafpeek.builtin.gain_messages import font
from leafpeek.engine.glyphs import columns


@pytest.mark.parametrize("text, gaps", [
    ("p Ju", [4, 2]),  # a player shop's item name, in capture-20261208-123013
    ("k Ju", [3, 2]),
    ("n Je", [4, 2]),
    ("nJa", [1, 2]),
    ("hJo", [1, 2]),   # about 1,450 times, in seven recordings
    ("JR", [2]),
    ("h Va", [4, 2]),
    ("Ve", [2]),
    ("Vi", [2]),
    ("V-", [1]),       # about 270 times
])
def test_the_gaps_around_v_and_j_are_the_game_s(text, gaps):
    runs = columns(font().draw(text))
    assert [b[0] - a[1] for a, b in zip(runs, runs[1:])] == gaps


@pytest.mark.parametrize("text", ["Pet Equip Jump Scroll", "Bronze Viking Helm", "Jump", "Vi"])
def test_texts_with_v_and_j_read_back(text):
    assert font().texts(font().draw(text)) == [text]


def test_a_j_drawn_a_column_off_is_not_read():
    """A J one column nearer or farther than the game puts it leaves the text unread rather than read as something else."""
    ink = font().draw("p Ju")
    j = font().glyphs["J"].ink
    left = columns(ink)[1][0]
    for shift in (-1, 1):
        moved = ink.copy()
        moved[:, left:left + j.shape[1]] &= ~j
        moved[:, left + shift:left + shift + j.shape[1]] |= j
        assert font().texts(moved) == []
        assert font().read(moved) is None


def test_the_measured_spacing_is_the_font_s():
    assert {c: (font().glyphs[c].before, font().glyphs[c].after) for c in "VJ"} == {"V": (0, 1), "J": (0, 1)}


def test_the_end_spacings_confirmed_by_the_game():
    """Each character's empty columns on its left (`before`) and on its right (`after`), as the game draws them.

    Checked on 2026-12-10 across 6,741 recorded frames. Other characters' name tags are this font on a dark box sized to
    the text's advance plus 4 columns, the first letter's space beginning 2 columns inside its left edge and the last
    letter's space ending 2 columns inside its right edge; 57 tags agreed and none disagreed. That margin of 2 fixed the
    `before` of each first letter and the `after` of each last letter seen, and pairs read exactly in tags and in player
    shop lines carried those values on to every other character here. Q, U, j and 8, and the `after` of X, were not seen.
    The seller centring check in `leafpeek/builtin/player_shop.py` depends on these values at a name's two ends.
    """
    BEFORE = {
        "0": 1, "1": 1, "2": 1, "3": 1, "4": 1, "5": 1, "6": 1, "7": 1, "9": 1,
        "A": 1, "B": 1, "C": 1, "D": 1, "E": 1, "F": 1, "G": 1, "H": 1, "J": 0, "K": 1, "L": 1, "M": 1, "N": 1,
        "O": 1, "P": 1, "R": 1, "S": 1, "T": 0, "V": 0, "W": 0, "X": 0, "Y": 0, "Z": 0,
        "a": 1, "b": 1, "c": 1, "d": 1, "e": 1, "f": 0, "g": 1, "h": 1, "i": 1, "k": 1, "l": 1, "m": 1, "n": 1,
        "o": 1, "p": 1, "q": 1, "r": 1, "s": 1, "t": 0, "u": 1, "v": 0, "w": 0, "x": 0, "y": 0, "z": 0,
        "'": 1, "+": 1, ",": 1, "-": 0, ".": 1, ":": 1,
    }
    AFTER = {
        "0": 1, "1": 3, "2": 1, "3": 1, "4": 1, "5": 1, "6": 1, "7": 1, "9": 1,
        "A": 1, "B": 1, "C": 1, "D": 1, "E": 1, "F": 1, "G": 1, "H": 1, "J": 1, "K": 0, "L": 0, "M": 2, "N": 1,
        "O": 1, "P": 1, "R": 1, "S": 1, "T": 0, "V": 1, "W": 0, "Y": 1, "Z": 0,
        "a": 1, "b": 1, "c": 1, "d": 1, "e": 1, "f": -1, "g": 1, "h": 1, "i": 1, "k": 0, "l": 1, "m": 0, "n": 1,
        "o": 1, "p": 1, "q": 1, "r": 0, "s": 0, "t": 0, "u": 1, "v": 1, "w": 0, "x": 1, "y": 1, "z": 1,
        "'": 0, "+": 1, ",": 1, "-": 1, ".": 1, ":": 1,
    }
    assert {c: font().glyphs[c].before for c in BEFORE} == BEFORE
    assert {c: font().glyphs[c].after for c in AFTER} == AFTER


@pytest.mark.parametrize("text, gaps", [
    ("1 f", [6]),  # across a space, in player shop price lines
    ("1,", [4]),
])
def test_the_gaps_after_a_1_are_the_game_s(text, gaps):
    runs = columns(font().draw(text))
    assert [b[0] - a[1] for a, b in zip(runs, runs[1:])] == gaps
