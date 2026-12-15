"""The two letter-learning tools' cutting and grouping (minimap-font and description-font), on lines of letters made up here,
compared with `tests/fixtures/letter_groups_expected.json`.

The file was written from the code just before the two tools' copies of `_words` and `_groupings` became one shared module
(`leafpeek/tools/letter_groups.py`), so this test says the move changed no result. Its letters are drawn here, not taken from
the template files, so that a change of a template never changes it. Every result is kept as placements, counts and short digests,
never as ink, and every exception as its type and message.

To write the file again after a change meant to alter results: `LEAFPEEK_WRITE_EXPECTED=1 pytest tests/test_letter_groups.py`
(the test then writes it, inside the tests' guarded run, and is skipped), and read the difference before committing it.
"""

from __future__ import annotations

import hashlib
import json
import os
from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from leafpeek.builtin import minimap
from leafpeek.engine.glyphs import columns
from leafpeek.tools import description_font as df
from leafpeek.tools import minimap_font as mf

EXPECTED = Path(__file__).parent / "fixtures" / "letter_groups_expected.json"
ROWS = 7
SPLIT = "HM\""  # letters drawn as two pieces, with an empty column in their middle


def letter(c: str) -> np.ndarray:
    """A made-up letter: 1 to 3 columns wide (3 for one of two pieces), a full top row, and the letter's code in its rows."""
    width = 3 if c in SPLIT else 1 + ord(c) % 3
    ink = np.zeros((ROWS, width), bool)
    ink[0] = True
    for column in range(width):
        for row in range(1, ROWS):
            ink[row, column] = bool((ord(c) + column) >> (row - 1) & 1)
    if c in SPLIT:
        ink[:, 1] = False
    return ink


def drawn(spec: str) -> np.ndarray:
    """A line: letters 1 column apart; "+" between two letters makes them touch and "~" sets them 2 columns apart; a space is
    3 columns and "_" a word gap of 1 column (as wide as a letter gap). An empty spec is a line of 3 columns with no ink."""
    parts: list[np.ndarray] = []
    gap = None
    for c in spec:
        if c in " _+~":
            gap = {" ": 3, "_": 1, "+": 0, "~": 2}[c]
            continue
        if parts:
            parts.append(np.zeros((ROWS, 1 if gap is None else gap), bool))
        parts.append(letter(c))
        gap = None
    return np.hstack(parts) if parts else np.zeros((ROWS, 3), bool)


def outcome(call: Callable[[], Any]) -> Any:
    try:
        return call()
    except (SystemExit, Exception) as refusal:  # recorded by type and message, as the test of a refusal must
        return {"raised": [type(refusal).__name__, str(refusal)]}


def counted(ink: np.ndarray) -> list[Any]:
    """An ink's height, width and count of inked pixels, and the start of a digest of its pixels: exact, and short."""
    return [int(ink.shape[0]), int(ink.shape[1]), int(ink.sum()), hashlib.sha1(np.packbits(ink).tobytes()).hexdigest()[:12]]


def known_of(text: str) -> dict[str, np.ndarray]:
    return {c: letter(c) for c in set(text) - {" "}}


def words_result(split: Any) -> Any:
    if split is None or isinstance(split, (str, dict)):
        return {"refused": split} if not isinstance(split, dict) else split
    words, gaps = split
    return {"words": [[list(run) for run in word] for word in words], "gaps": list(gaps)}


# (case, ink spec, text): lines for both tools' `_words`
WORD_LINES = [
    ("plain", "ab cd", "ab cd"),
    ("three words", "ab cd efg", "ab cd efg"),
    ("one word", "abcd", "abcd"),
    ("tied widest gaps", "ab_cd", "ab cd"),
    ("a space narrower than a letter gap is not the widest", "ab cd", "abc d"),
    ("fewer gaps than spaces", "ab", "a b c"),
    ("no ink gaps at all", "a+b", "a b"),
    ("a word short by one", "a+b cd", "ab cd"),
    ("a word short by two", "a+b+c de", "abc de"),
    ("two words each short by one", "a+b c+d", "ab cd"),
    ("one short by two, one long", "a+b+c dH", "abc dH"),
    ("a split letter", "aHb cd", "aHb cd"),
    ("more pieces than letters", "aHb", "ab"),
    ("two spaces in a row", "ab cd ef", "ab  cd"),
    ("a leading space", "ab cd", " ab cd"),
    ("a trailing space", "ab cd", "ab cd "),
    ("only a space", "ab", " "),
    ("no ink", "", "a"),
]

# (case, ink spec, word, letters known as the text of a line, a pair known): both tools' `_groupings`
GROUPINGS = [
    ("letters, none known", "abc", "abc", "", None),
    ("letters, all known", "abc", "abc", "abc", None),
    ("a known letter unlike its ink", "abc", "abc", "", "b=c"),
    ("a split letter, none known", "aHb", "aHb", "", None),
    ("a split letter, known", "aHb", "aHb", "aHb", None),
    ("a repeated letter", "abab", "abab", "", None),
    ("a repeated letter with two inks", "abcb", "abab", "", None),
    ("two touching, none known", "a+bc", "abc", "", None),
    ("two touching, the rest known", "a+bc", "abc", "c", None),
    ("two touching, all known", "a+bc", "abc", "abc", None),
    ("tt touching", "At+tack", "Attack", "ack", None),
    ("tt touching, the pair known", "At+tack", "Attack", "ack", "tt"),
    ("a pair of two pieces", "abc", "ab", "", None),
    ("a pair with a known letter's ink", "dc", "abc", "d", None),
    ("a pair no wider than its known letter", "Hc", "aHc", "a", None),
    ("a new letter with a known pair's ink", "a+bc", "dc", "", "ab"),
    ("more letters than pieces by two", "a+b+c", "abc", "", None),
    ("no ink", "", "a", "", None),
]


def groupings_known(known_text: str, pair: str | None) -> dict[str, np.ndarray]:
    known = known_of(known_text)
    if pair == "b=c":
        known["b"] = letter("c")
    elif pair is not None:
        known[pair] = drawn("+".join(pair))
    return known


def minimap_grouping(found: tuple[dict[str, np.ndarray], list[int]]) -> dict[str, Any]:
    inks, gaps = found
    return {"entries": [[c, *counted(ink)] for c, ink in inks.items()], "gaps": list(gaps)}


def placements(found: list[tuple[str, int, int]]) -> list[list[Any]]:
    return [list(one) for one in found]


# (case, [(ink spec, text)], letters known): minimap-font's `learn`
MINIMAP_LEARN = [
    ("two lines", [("ab cd", "ab cd"), ("ca db", "ca db")], ""),
    ("a split letter", [("aH bc", "aH bc")], "abc"),
    ("a touching pair", [("W+a ab", "Wa ab")], "ab"),
    ("a touching pair, then it again", [("W+a ab", "Wa ab"), ("bW+a", "bWa")], "ab"),
    ("several groupings stay unsettled", [("a+bb", "abc")], ""),
    ("spaces not the widest", [("ab_cd", "ab cd")], ""),
    ("fewer gaps than spaces", [("ab", "a b c")], ""),
    ("nothing fits", [("ab", "cd")], "abcd"),
    ("an empty word", [("ab cd", "ab  cd")], ""),
    ("a known letter unlike its ink", [("ac", "ab")], "b"),
    ("no ink", [("", "a")], ""),
]

# (case, ink spec, text, letters known, pairs): description-font's `_fits`
FITS = [
    ("one way", "ab cd", "ab cd", "", False),
    ("several ways", "aHb", "ab", "", False),
    ("touching, single letters", "At+tack", "Attack", "ack", False),
    ("touching, pairs", "At+tack", "Attack", "ack", True),
    ("touching, pairs, nothing known", "a+bc", "abc", "", True),
    ("touching, pairs, t known", "At+tack", "Attack", "tack", True),
    ("single letters fit, pairs allowed", "ab cd", "ab cd", "abcd", True),
    ("two words with a pair each", "a+bc d+ef", "abc def", "cf", True),
    ("a word short by two, pairs", "a+b+c de", "abc de", "", True),
    ("a known letter in two words, one ink", "ab ab", "ab ab", "", False),
    ("a letter with two inks across words", "ab ac", "ab ab", "", False),
    ("an empty word", "ab cd", "ab  cd", "", False),
]

# (case, [(ink spec, candidates)], letters known): description-font's `learn`; the candidates must be names of the item table
DESCRIPTION_LEARN = [
    ("two names agree", [("Iron Ore", ("Iron Ore",)), ("Gold Ore", ("Gold Ore",))], ""),
    ("one name alone", [("Iron Ore", ("Iron Ore",))], ""),
    ("several candidates", [("Red Hat", ("Fur Hat", "Red Hat"))], ""),
    ("not in the table", [("Iron Oreo", ("Iron Oreo",))], ""),
    ("touching, then agreed", [("Gloves At+tack Scroll: Greater", ("Gloves Attack Scroll: Greater",)),
                               ("Gloves Magic At+tack Scroll: Greater", ("Gloves Magic Attack Scroll: Greater",))],
     "GlovesMagicScrol:re"),
    ("touching with nothing known", [("Ir+on Ore", ("Iron Ore",))], ""),
    ("a letter with two inks", [("Iron Ore", ("Iron Ore",)), ("Gold Orf", ("Gold Ore",))], ""),
    ("a known letter seen with another ink", [("Iron Ore", ("Iron Ore",)), ("Gold Orf", ("Gold Ore",))], "e"),
    ("a pair with two gaps", [("Iron Ore", ("Iron Ore",)), ("Gold Or~e", ("Gold Ore",))], ""),
]


def description_learned(written: dict[str, dict]) -> dict[str, list[int]]:
    found = {}
    for c, entry in written.items():
        ink = np.array([[p == "#" for p in row] for row in entry["rows"]], bool).reshape(len(entry["rows"]), -1)
        found[c] = [*counted(ink), entry["before"], entry["after"]]
    return found


def results() -> dict[str, Any]:
    found: dict[str, Any] = {}
    for case, spec, text in WORD_LINES:
        ink = drawn(spec)
        found[f"minimap _words: {case}"] = outcome(lambda: words_result(mf._words(ink, text)))
        found[f"description _words: {case}"] = outcome(lambda: words_result(df._words(ink, text)))
        found[f"description _words with pairs: {case}"] = outcome(lambda: words_result(df._words(ink, text, True)))
    for case, spec, word, known_text, pair in GROUPINGS:
        ink, known = drawn(spec), groupings_known(known_text, pair)
        runs = columns(ink)
        for pairs in (False, True):
            found[f"minimap _groupings{' with pairs' if pairs else ''}: {case}"] = outcome(
                lambda: [minimap_grouping(one) for one in mf._groupings(ink, runs, word, known, pairs=pairs)])
            found[f"description _groupings{' with pairs' if pairs else ''}: {case}"] = outcome(
                lambda: [placements(one) for one in df._groupings(ink, runs, word, known, pairs=pairs)])
        found[f"description _settled: {case}"] = outcome(lambda: [placements(one) for one in df._settled(ink, runs, word, known)])
    for case, lines, known_text in MINIMAP_LEARN:
        def learned(lines=lines, known_text=known_text) -> dict[str, Any]:
            font, unsettled = mf.learn([(drawn(spec), text) for spec, text in lines],
                                       minimap.TitleFont(known_of(known_text), frozenset(), frozenset()))
            return {"entries": {c: counted(ink) for c, ink in sorted(font.letters.items())},
                    "letter gaps": sorted(font.letter_gaps), "space gaps": sorted(font.space_gaps), "unsettled": unsettled}
        found[f"minimap learn: {case}"] = outcome(learned)
    for case, spec, text, known_text, pairs in FITS:
        ink = drawn(spec)
        found[f"description _fits: {case}"] = outcome(
            lambda: (lambda fits: fits if fits is None else [[placements(word) for word in way] for way in fits])(
                df._fits(ink, text, known_of(known_text), pairs)))
    for case, lines, known_text in DESCRIPTION_LEARN:
        def taught(lines=lines, known_text=known_text) -> dict[str, Any]:
            written, report = df.learn([df.Line(drawn(spec), names, spec) for spec, names in lines], known_of(known_text))
            return {"entries": description_learned(written), "report": [list(one) for one in report]}
        found[f"description learn: {case}"] = outcome(taught)
    return found


def test_the_letters_drawn_here_are_one_piece_each_but_the_split_ones_and_all_differ():
    alphabet = "abcdefghijklmnopqrstuvwxyzAGIMOSWHtr:\""
    inks = {c: letter(c) for c in alphabet}
    assert all(len(columns(ink)) == (2 if c in SPLIT else 1) for c, ink in inks.items())
    assert len({(ink.shape, ink.tobytes()) for ink in inks.values()}) == len(inks)


def test_results_are_those_written_before_the_two_copies_became_one():
    found = json.loads(json.dumps(results()))  # tuples as lists, as the file holds them
    if os.environ.get("LEAFPEEK_WRITE_EXPECTED") == "1":
        EXPECTED.write_text(json.dumps(found, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
        pytest.skip(f"wrote {EXPECTED.name}; read the difference before committing it")
    expected = json.loads(EXPECTED.read_text(encoding="utf-8"))
    assert sorted(found) == sorted(expected)
    for case in expected:
        assert found[case] == expected[case], case


def test_the_shared_groupings_read_the_known_letters_as_they_go():
    """Codex's condition for the merge: `known` is looked in each time a grouping is tested, never copied when called. Here a
    letter learned after the first grouping was given rules out the second, and leaves the third."""
    from leafpeek.tools import letter_groups

    ink = drawn("aHb")  # four pieces (H is two) for "ab": three ways to cut them
    runs = columns(ink)
    for name, start in (("groupings", lambda known: letter_groups.groupings(ink, runs, "ab", known)),
                        ("settled", lambda known: letter_groups.settled(ink, runs, "ab", known)),
                        ("minimap _groupings", lambda known: mf._groupings(ink, runs, "ab", known))):
        assert len(list(start({}))) == 3, name
        known: dict[str, np.ndarray] = {}
        found = start(known)
        next(found)
        known["b"] = letter("b")  # the second grouping gives b the ink of half of H and b together; the third b alone
        assert len(list(found)) == 1, name
