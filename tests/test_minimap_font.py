"""`leafpeek minimap-font`'s learning (leafpeek/tools/minimap_font.py), on drawn lines: words whose letters touch on Windows."""

from __future__ import annotations

import re
from dataclasses import replace

import numpy as np
import pytest

from leafpeek.builtin import minimap
from leafpeek.engine.glyphs import columns
from leafpeek.tools import minimap_font

LETTER_GAP, SPACE_GAP = 2, 5


def known_but(*unknown):
    """The shared title letters, less those named: what the learning starts from."""
    font = minimap.title_font()
    return minimap.TitleFont({c: g for c, g in font.letters.items() if c not in unknown}, font.letter_gaps, font.space_gaps)


def drawn(pieces):
    """A line from a list of entries, each a string of letters drawn touching (one piece of ink), or " " for a space."""
    letters = minimap.title_font().letters
    out = []
    for piece in pieces:
        if piece == " ":
            out.append(np.zeros((minimap.LINE_ROWS, SPACE_GAP - LETTER_GAP), bool))
            continue
        out += [np.hstack([letters[c] for c in piece]), np.zeros((minimap.LINE_ROWS, LETTER_GAP), bool)]
    return np.hstack(out)[:, :-LETTER_GAP]


def touching(text, *pairs):
    """The text's ink, with each of the pairs drawn as one piece."""
    found, i = [], 0
    while i < len(text):
        n = 2 if text[i:i + 2] in pairs else 1
        found.append(text[i:i + n])
        i += n
    return drawn(found)


def test_warning_learns_the_pair_wa_not_ar():
    font, unsettled = minimap_font.learn([(touching("Warning Street", "Wa"), "Warning Street")], known_but("W", "V"))
    assert "Wa" in font.letters and "ar" not in font.letters and "W" not in font.letters
    assert (font.letters["Wa"] == np.hstack([minimap.title_font().letters[c] for c in "Wa"])).all()
    assert unsettled == []


def test_victoria_learns_the_pair_vi_not_ic():
    font, unsettled = minimap_font.learn([(touching("Victoria Road", "Vi"), "Victoria Road")], known_but("W", "V"))
    assert "Vi" in font.letters and "ic" not in font.letters and "V" not in font.letters
    assert unsettled == []


def test_a_learned_pair_reads_its_title_back():
    font, _ = minimap_font.learn([(touching("Warning Street", "Wa"), "Warning Street")], known_but("W", "V"))
    ink = touching("Warning Street", "Wa")
    assert font.fitting(font.readings(ink), ["Warning Street"]) == ["Warning Street"]


def test_a_word_two_pair_placements_fit_stays_unsettled():
    """With V and W unknown, a "VW" piece then a "V" piece can be the pair VW then V, or V then the pair WV."""
    font, unsettled = minimap_font.learn([(drawn(["VW", "V"]), "VWV")], known_but("W", "V"))
    assert unsettled == ["VWV"]
    assert not {"VW", "WV", "V", "W"} & set(font.letters)


def test_a_pair_with_a_known_letter_s_ink_is_not_taken():
    """A piece drawn as the known w, named as two unknown letters: no single-letter grouping fits, and the only pair has w's ink."""
    ink = drawn(["w"])
    assert list(minimap_font._groupings(ink, columns(ink), "VW", dict(known_but("W", "V").letters), pairs=True)) == []
    with pytest.raises(SystemExit, match="'VW'"):  # a lasting check: the run stopped on this word before pairs too
        minimap_font.learn([(ink, "VW")], known_but("W", "V"))


def test_a_pair_no_wider_than_a_known_letter_of_it_is_not_taken():
    """A piece drawn as the unknown V (8 columns), named as the unknown W and the known m (9 columns): the pair would be no wider
    than its m, so it is not taken."""
    ink = drawn(["V"])
    assert list(minimap_font._groupings(ink, columns(ink), "Wm", dict(known_but("W", "V").letters), pairs=True)) == []
    with pytest.raises(SystemExit, match="'Wm'"):  # a lasting check: the run stopped on this word before pairs too
        minimap_font.learn([(ink, "Wm")], known_but("W", "V"))


@pytest.mark.parametrize("order", ["pair first", "letter first"])
def test_a_letter_and_a_pair_never_share_ink_whatever_the_order(order):
    """A title named "West" whose first piece is the touching Wa: in either order the run stops, never giving W the pair's ink
    (which would make W and Wa alike and stop Warning Street reading)."""
    lines = [(touching("Warning Street", "Wa"), "Warning Street"), (drawn(["Wa", "e", "s", "t"]), "West")]
    with pytest.raises(SystemExit):
        minimap_font.learn(lines if order == "pair first" else lines[::-1], known_but("W", "V"))


def test_a_word_nothing_fits_even_with_a_pair_still_stops_and_names_it():
    """A wrongly named title: nothing is written. A lasting check (the run stopped on such a word before pairs too)."""
    with pytest.raises(SystemExit, match="'Street'"):
        minimap_font.learn([(touching("Warning", "Wa"), "Street")], known_but("W", "V"))


def test_a_line_with_one_piece_fewer_than_its_letters_is_split_into_words():
    ink = drawn(["Wa", " ", "Vi"])
    assert len(columns(ink)) == 2
    words, spaces = minimap_font._words(ink, "Wa Vi")
    assert [len(w) for w in words] == [1, 1] and spaces == [SPACE_GAP]
    assert minimap_font._words(drawn(["Wa"]), "Wai") == "its spaces are not the widest gaps between its letters"  # two pieces fewer


def test_a_line_with_fewer_gaps_than_spaces_is_refused_never_cut_short():
    """W2: two pieces (one gap) named "Wa V i" (two spaces) once gave two words, and "i" was silently dropped."""
    ink = drawn(["Wa", "Vi"])
    assert len(columns(ink)) == 2
    assert minimap_font._words(ink, "Wa V i") == "its ink has fewer gaps (1) than the text has spaces (2)"
    with pytest.raises(SystemExit, match=r"'Wa V i': its ink has fewer gaps \(1\) than the text has spaces \(2\)"):
        minimap_font.learn([(ink, "Wa V i")], known_but("W", "V"))


@pytest.mark.parametrize("text", ["a  b", " ab", "ab ", "a b  c"])
def test_a_text_with_an_empty_word_is_refused_with_a_message_naming_it(text):
    ink = drawn(["a", " ", "b", " ", "c"])
    with pytest.raises(minimap_font.EmptyWord, match=re.escape(repr(text))):
        minimap_font._words(ink, text)
    with pytest.raises(SystemExit, match=re.escape(repr(text)) + ".*empty word.*nothing was written"):
        minimap_font.learn([(ink, text)], known_but())


def test_a_pair_already_known_is_learned_again_from_the_same_title():
    """Learning again from a font that holds the pair, as a second run over the same pictures does."""
    lines = [(touching("Warning Street", "Wa"), "Warning Street")]
    font, _ = minimap_font.learn(lines, known_but("W", "V"))
    again, unsettled = minimap_font.learn(lines, font)
    assert again.letters.keys() == font.letters.keys() and unsettled == []


def test_a_pair_must_be_one_piece_of_ink():
    """Two letters drawn apart are never learned as a pair: with W unknown, "Wa" drawn as two pieces gives no pairing."""
    ink = drawn(["W", "a"])
    assert list(minimap_font._groupings(ink, columns(ink), "Wa", dict(known_but("W", "V").letters), pairs=True)) == []


def test_the_gap_of_each_pair_of_letters_is_learned():
    """Inside words and across a space, beside the pairs already known; a touching pair gives the gaps of its outer letters."""
    start = replace(known_but("W", "V"), pair_gaps={"xy": 1}, word_pair_gaps={})
    font, _ = minimap_font.learn([(touching("Warning Street", "Wa"), "Warning Street")], start)
    inside = {"ar", "rn", "ni", "in", "ng", "St", "tr", "re", "ee", "et"}
    assert font.pair_gaps == {"xy": 1, **dict.fromkeys(inside, LETTER_GAP)}
    assert font.word_pair_gaps == {"gS": SPACE_GAP}


@pytest.mark.parametrize("known, message", [
    ({"pair_gaps": {"re": LETTER_GAP + 1}}, r"'re'.*2, 3.*nothing was written"),
    ({"word_pair_gaps": {"gS": SPACE_GAP + 1}}, r"'g S'.*5, 6.*nothing was written"),
    # each pair has one gap, but t-e must be t-r less e-r plus e-e
    ({"pair_gaps": {"er": LETTER_GAP, "te": LETTER_GAP + 1}}, r"no spacing of the letters gives every gap.*nothing was written")])
def test_gaps_that_disagree_stop_the_run(known, message):
    start = replace(known_but("W", "V"), **{"pair_gaps": {}, "word_pair_gaps": {}, **known})
    with pytest.raises(SystemExit, match=message):
        minimap_font.learn([(touching("Warning Street", "Wa"), "Warning Street")], start)


def test_the_pairs_are_written_and_read_back():
    font, _ = minimap_font.learn([(touching("Warning Street", "Wa"), "Warning Street")], known_but("W", "V"))
    again = minimap.TitleFont.parse(font.dump())
    assert again.pair_gaps == font.pair_gaps != {} and again.word_pair_gaps == font.word_pair_gaps != {}
