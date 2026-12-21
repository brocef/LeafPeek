"""Text drawn from templates reads back exactly, and anything hidden or damaged gives None, never another text."""

from __future__ import annotations

import numpy as np
import pytest

from leafpeek.engine.glyphs import Font, Glyph

CASES_PER_FONT = 200  # drawn texts for each font the readers search with: 10 fonts, so 2,000 texts, each read 3 times or more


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


# `Font.texts` against a plain copy of its search as it was before it used bit masks (work item 2026-12-21, read each picture
# faster). The two must give the same list, or raise the same kind of error, for every input.

def reference_texts(font: Font, ink: np.ndarray, start: int | None = None, limit: int | None = None) -> list[str]:
    """`Font.texts` as it was on 2026-12-21 (commit 27328a2f), searching with NumPy arrays."""
    filled = np.flatnonzero(ink.any(axis=0))
    if not len(filled):
        return []
    found: list[str] = []
    dead: set[tuple[int, bytes]] = set()

    def follow(pen: int, rest: np.ndarray, text: str) -> None:
        place, before = (pen, rest.tobytes()), len(found)
        if place in dead or (limit is not None and len(found) >= limit):
            return
        if not rest.any():
            found.append(text)
            return
        first = int(np.flatnonzero(rest.any(axis=0))[0])
        for c, g in font.glyphs.items():
            left, width = pen + g.before, g.ink.shape[1]
            if left < 0 or left + width > ink.shape[1] or first < left or (g.ink & ~ink[:, left:left + width]).any():
                continue
            after = rest.copy()
            after[:, left:left + width] &= ~g.ink
            end = pen + g.before + width + g.after
            if after[:, :max(0, end - 1)].any():
                continue
            follow(end, after, text + c)
        if len(found) == before:
            dead.add(place)

    pens = {int(filled[0]) - g.before for g in font.glyphs.values()} if start is None else {start}
    for pen in pens:
        follow(pen, ink.copy(), "")
    return sorted(set(found))


def _outcome(search, font, ink, start=None, limit=None):
    try:
        return search(font, ink, start, limit)
    except Exception as error:  # noqa: BLE001 - the kind of error is what is compared
        return type(error)


def same_as_before(font: Font, ink: np.ndarray, start: int | None = None, limit: int | None = None):
    """`Font.texts`'s answer (a list, or the kind of error it raised), after checking that the reference gives the same."""
    now = _outcome(Font.texts, font, ink, start, limit)
    assert now == _outcome(reference_texts, font, ink, start, limit), (ink.astype(int).tolist(), start, limit)
    return now


def _letters(**letters) -> Font:
    """A font from letters written as (rows, before, after), each row a list of 0 and 1."""
    return Font({c: Glyph(np.array(rows, bool).reshape(len(rows), -1), before, after) for c, (rows, before, after) in letters.items()})


def _ink(rows) -> np.ndarray:
    return np.array(rows, bool).reshape(len(rows), -1)


def test_texts_a_letter_that_ends_before_its_own_last_column_is_still_read():
    font = _letters(A=([[1]], 0, -1))
    assert same_as_before(font, _ink([[1]]), start=0) == ["A"]


def test_texts_a_letter_whose_space_after_is_huge_is_still_read():
    font = _letters(A=([[1]], 0, 1 << 100))  # the old search's slice stops at the ink's edge; a shift that far would raise
    assert same_as_before(font, _ink([[1]]), start=0) == ["A"]


def test_texts_overlapping_letters_fit_against_the_whole_ink():
    font = _letters(A=([[1, 1]], 0, 0), B=([[1, 1]], -1, 0))
    assert same_as_before(font, _ink([[1, 1, 1]]), start=0) == ["AB"]


def test_texts_letters_of_another_height_behave_as_before():
    one_row, two_rows = _letters(A=([[1]], 0, 0)), _letters(A=([[1], [1]], 0, 0))
    assert same_as_before(one_row, _ink([[1], [1]])) == ["A"]  # NumPy stretches the one row over both
    assert same_as_before(two_rows, _ink([[1]])) is ValueError
    assert same_as_before(two_rows, _ink([[1], [1], [1]])) is ValueError
    assert same_as_before(two_rows, np.zeros((3, 4), bool)) == []


def test_texts_a_limit_of_nothing_finds_nothing():
    font = _letters(A=([[1]], 0, 0))
    assert same_as_before(font, _ink([[1]]), start=0, limit=0) == []
    assert same_as_before(_letters(A=([[1], [1]], 0, 0)), _ink([[1]]), limit=0) == []


def test_texts_sees_a_letter_replaced_under_the_same_character():
    font = _letters(A=([[1]], 0, 0))
    assert same_as_before(font, _ink([[1]]), start=0) == ["A"]
    font.glyphs["A"] = Glyph(np.zeros((1, 1), bool), 0, 0)
    assert same_as_before(font, _ink([[1]]), start=0) == []


def test_texts_sees_a_letter_changed_in_place():
    font = _letters(A=([[1]], 0, 0))
    assert same_as_before(font, _ink([[1]]), start=0) == ["A"]
    font.glyphs["A"].ink[0, 0] = False
    assert same_as_before(font, _ink([[1]]), start=0) == []


def test_texts_sees_letters_added_and_removed_after_a_first_call():
    font = _letters(A=([[1]], 0, 1))
    ink = _ink([[1, 1, 0, 1]])
    assert same_as_before(font, ink, start=0) == []
    font.glyphs["B"] = Glyph(np.ones((1, 2), bool), 0, 1)
    assert same_as_before(font, ink, start=0) == ["BA"]
    del font.glyphs["A"]
    assert same_as_before(font, ink, start=0) == []


def test_texts_places_that_two_paths_reach_are_remembered_as_dead_correctly():
    font = _letters(a=([[1], [0]], 0, 0), b=([[1, 1], [0, 0]], 0, 0))
    assert same_as_before(font, _ink([[1, 1, 0], [0, 0, 1]]), start=0) == []
    assert same_as_before(font, _ink([[1, 1, 1], [0, 0, 0]]), start=0) == ["aaa", "ab", "ba"]


def _served_fonts() -> list[tuple[str, Font]]:
    """Every font `texts` reads with in the readers, in each font set."""
    from leafpeek import extend
    from leafpeek.builtin import descriptions, gain_messages, status_bar
    from leafpeek.engine.glyphs import FONT_SETS

    fonts = []
    for font_set in FONT_SETS:
        with extend._reading_as(False, font_set):
            fonts += [(f"{font_set} names with a space", gain_messages.font()), (f"{font_set} names", status_bar._names()),
                      (f"{font_set} names without I", status_bar._names_folded()),
                      (f"{font_set} bold12", descriptions._bold(12)), (f"{font_set} bold14", descriptions._bold(14))]
    return fonts


def _drawn(font: Font, keys: list[str], start: int) -> tuple[np.ndarray, int]:
    """The ink of these letters, as `draw` puts them, and where the pen ends. Some fonts have letters of two characters ("ve")."""
    ink = np.zeros((next(iter(font.glyphs.values())).ink.shape[0], 400), bool)
    pen = start
    for k in keys:
        g = font.glyphs[k]
        ink[:, pen + g.before:pen + g.before + g.ink.shape[1]] |= g.ink
        pen += g.before + g.ink.shape[1] + g.after
    return ink, pen


@pytest.mark.parametrize("name, font", _served_fonts(), ids=lambda v: v if isinstance(v, str) else "")
def test_texts_gives_the_same_lists_as_before_on_drawn_texts(name, font):
    """Texts drawn at random from a fixed seed, as drawn, with a pixel flipped, with and without `start`, at each limit."""
    random = np.random.default_rng(sum(map(ord, name)))
    letters = [c for c in font.glyphs if c != " " and font.glyphs[c].ink.shape[1]]
    read = 0
    for case in range(CASES_PER_FONT):
        keys = [str(k) for k in random.choice(letters, int(random.integers(1, 7)))]
        if len(keys) > 2 and " " in font.glyphs and random.random() < 0.3:
            keys.insert(int(random.integers(1, len(keys))), " ")
        text = "".join(keys)
        start = max(0, -font.glyphs[keys[0]].before) + int(random.integers(0, 3))
        ink, pen = _drawn(font, keys, start)
        ink = ink[:, :max(pen, int(np.flatnonzero(ink.any(axis=0))[-1]) + 1) + int(random.integers(0, 3))]
        limit = (0, 1, 2, None)[case % 4]
        given = start if case // 4 % 2 else None
        read += text in same_as_before(font, ink, given)
        same_as_before(font, ink, given, limit)
        flipped = ink.copy()
        flipped[int(random.integers(0, ink.shape[0])), int(random.integers(0, ink.shape[1]))] ^= True
        same_as_before(font, flipped, given, limit)
    assert read >= CASES_PER_FONT // 2  # most drawn texts read back, so the cases reach deep into the search
