"""The spacing of the shared `names` font's V and J, against the gaps measured in the owner's recordings.

Each case is two or three characters and the empty columns the game left between the ink of the letter on each side,
counted in the recordings on 2026-12-08 (work item 2026-12-06-check-the-spacing-of-v-and-j-against-more-of-the-game-s-own-text).
Only these short pieces are kept here, never the texts they came from, which are other players' names and shops.
"""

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
