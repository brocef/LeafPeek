"""`leafpeek description-font`'s learner, on lines drawn here: the shared bold letters' ink with spacing unlike the Mac's, so that
what is learned can be told from what was there before."""

from __future__ import annotations

import argparse
import json
import re
import shutil

import numpy as np
import pytest

from leafpeek.engine import glyphs
from leafpeek.engine.glyphs import Font, Glyph
from leafpeek.frames import pictures
from leafpeek.tools import description_font as df
from leafpeek.tools.description_font import Clash, Line

SHARED = Font.load("bold14", "crossover")
SPACE = 5


def truth() -> Font:
    """The shared letters' ink, each letter with its own empty columns (1 or 2 on each side), and a space of 5."""
    glyphs = {c: Glyph(g.ink, 1 + ord(c) % 2, 1 + ord(c) // 2 % 2) for c, g in SHARED.glyphs.items()}
    glyphs[" "] = Glyph(np.zeros((13, 0), bool), 0, SPACE)
    return Font(glyphs)


TRUTH = truth()


def drawn(text: str, font: Font = TRUTH) -> np.ndarray:
    return font.draw(text)


def line(text: str, *candidates: str, ink: np.ndarray | None = None) -> Line:
    return Line(drawn(text) if ink is None else ink, tuple(candidates or (text,)), text)


NAMES = ("Iron Ore", "Gold Ore", "Silver Ore", "Red Viper", "Blue Axe", "Blood Avarice", "Dark Gigantic",
         "Steel Shield", "Forked Dagger", "Bone Helm", "Water of Life", "Piece of Ice")


def twice_seen(names) -> set[str]:
    """The letters that lines of at least two different names show."""
    return {c for c in set("".join(names)) - {" "} if sum(c in n for n in names) >= 2}


def outcomes(report) -> dict[str, str]:
    return {label: outcome for label, outcome in report}


def test_letters_learned_from_drawn_names_read_those_names_back():
    letters, report = df.learn([line(n) for n in NAMES])
    assert outcomes(report) == {n: f"taken: {n}" for n in NAMES}
    learned = df.font(letters)
    assert set(learned.glyphs) - {" "} == twice_seen(NAMES)
    for c in twice_seen(NAMES):  # letters are compared by their ink; the spacing by reading
        assert (learned.glyphs[c].ink == SHARED.glyphs[c].ink).all(), c
    # "of" begins with a letter also seen inside words, which links the space to the letters' spacing
    assert learned.glyphs[" "].after == SPACE
    readable = [n for n in NAMES if set(n) - {" "} <= twice_seen(NAMES)]
    assert len(readable) >= 4
    for name in readable:
        assert name in learned.texts(drawn(name)), name
    once = next(n for n in NAMES if n not in readable)
    assert once not in learned.texts(drawn(once))  # a letter seen in one name only is not learned


def test_a_letter_is_learned_only_when_two_names_agree_on_it():
    letters, _ = df.learn([line("Iron Ore"), line("Iron Ore")])
    assert set(letters) - {" "} == set()
    letters, _ = df.learn([line("Iron Ore"), line("Gold Ore")])
    assert set(letters) - {" "} == {"O", "r", "e", "o"}


def test_the_learner_can_start_from_letters_already_known():
    start = {c: SHARED.glyphs[c].ink for c in "Iron"}
    letters, report = df.learn([line("Iron Ore"), line("Gold Ore")], start)
    assert {"I", "n", "O", "r", "e", "o"} <= set(letters)


def _spaced(observed, space):
    """A font of the shared ink whose spacing `df.spacing` solved from observed gaps."""
    before, after, width = df.spacing(observed, space)
    glyphs = {c: Glyph(SHARED.glyphs[c].ink, before[c], after[c]) for c in before}
    glyphs[" "] = Glyph(np.zeros((13, 0), bool), 0, width)
    return Font(glyphs)


def gap(a, b):
    return TRUTH.glyphs[a].after + TRUTH.glyphs[b].before


def test_a_pair_never_seen_reads_inside_one_linked_group_and_not_across_two():
    # e after a, e after c, d after c: a, c, e and d are one group, so "ad" is placed right although never seen
    linked = _spaced({("a", "e"): {gap("a", "e")}, ("c", "e"): {gap("c", "e")}, ("c", "d"): {gap("c", "d")}}, {})
    assert "ad" in linked.texts(drawn("ad"))
    # e after a, and d after c only: two groups, each with its own free offset, so "ad" is never read (not read wrongly either)
    assert TRUTH.glyphs["e"].before != TRUTH.glyphs["d"].before  # so the offsets the solver picks give a wrong gap
    apart = _spaced({("a", "e"): {gap("a", "e")}, ("c", "d"): {gap("c", "d")}}, {})
    assert apart.texts(drawn("ad")) == []
    assert "ae" in apart.texts(drawn("ae")) and "cd" in apart.texts(drawn("cd"))


def test_the_space_is_solved_with_the_letters():
    observed = {("a", "e"): {gap("a", "e")}, ("c", "e"): {gap("c", "e")}, ("c", "d"): {gap("c", "d")}}
    spaces = {("a", "d"): {gap("a", "d") + SPACE}}
    assert df.spacing(observed, spaces)[2] == SPACE
    font = _spaced(observed, spaces)
    assert "a d" in font.texts(drawn("a d")) and "c e" in font.texts(drawn("c e"))


def test_a_space_no_gap_settles_is_the_mac_s_and_reads_the_same():
    """Words that begin only with letters never seen inside a word leave the space's width free: it trades with their
    `before`, so any width reads the seen names alike."""
    observed = {("a", "e"): {gap("a", "e")}}
    spaces = {("a", "D"): {gap("a", "D") + SPACE}}
    assert df.spacing(observed, spaces)[2] == df.DEFAULT_SPACE
    assert "a D" in _spaced(observed, spaces).texts(drawn("a D"))


def predicted(letters) -> set[str]:
    return {c for c, entry in letters.items() if entry.get("predicted")}


def test_spacing_no_gap_measured_is_marked_predicted_and_a_run_that_measures_it_drops_the_mark():
    """The predicted item. Iron Ore and Gold Ore teach O, r, e and o. O starts words and follows no known letter, e ends the
    line, and o is followed only by n and l, which are not learned: each has a side no gap set. r sits between known letters.
    No word gap joins two known letters, so the space's width is not settled. All twelve names measure all of those, and only
    B, which only ever starts a line or follows a space after an unknown letter, keeps a side no gap set."""
    few, _ = df.learn([line("Iron Ore"), line("Gold Ore")])
    assert predicted(few) == {"O", "e", "o", " "}
    many, _ = df.learn([line(n) for n in NAMES])
    assert {"O", "e", "o", "r", " "} <= set(many) and predicted(many) == {"B"}


def test_the_predicted_mark_changes_no_reading():
    letters, _ = df.learn([line("Iron Ore"), line("Gold Ore")])
    unmarked = {c: {k: v for k, v in entry.items() if k != "predicted"} for c, entry in letters.items()}
    assert predicted(letters) and not predicted(unmarked)
    marked, plain = df.font(letters), df.font(unmarked)
    assert {c: (g.ink.tobytes(), g.before, g.after) for c, g in marked.glyphs.items()} == \
        {c: (g.ink.tobytes(), g.before, g.after) for c, g in plain.glyphs.items()}
    for text in ("Ore", "Ore Ore", "or", "ro"):
        assert marked.texts(drawn(text)) == plain.texts(drawn(text))


def test_a_pair_seen_with_two_gaps_writes_nothing():
    other = Font({**TRUTH.glyphs, "r": Glyph(TRUTH.glyphs["r"].ink, TRUTH.glyphs["r"].before, TRUTH.glyphs["r"].after + 1)})
    with pytest.raises(Clash, match="'re'"):
        df.learn([line("Iron Ore"), line("Gold Ore", ink=drawn("Gold Ore", other))])


def test_gaps_that_no_spacing_explains_write_nothing():
    observed = {("a", "e"): {2}, ("c", "e"): {3}, ("c", "o"): {3}, ("a", "o"): {4}}  # a-e minus c-e plus c-o must be a-o
    with pytest.raises(Clash, match="no spacing"):
        df.spacing(observed, {})


def test_a_line_two_candidates_fit_equally_is_not_taken():
    _, report = df.learn([line("Red Hat", "Fur Hat", "Red Hat")])
    assert outcomes(report) == {"Red Hat": "several fit"}
    # once other names teach R, e and d (and F, u, r differ), only one fits
    _, report = df.learn([line("Red Hat", "Fur Hat", "Red Hat"), line("Red Viper"), line("Dark Avenger"), line("Emerald Ore"),
                          line("Forked Dagger")])
    assert outcomes(report)["Red Hat"] == "taken: Red Hat"


def touching(text: str, *at: int) -> np.ndarray:
    """The text's ink with the letter after each index in `at` (of the text, spaces counted) moved left against it, so the
    two touch: one piece of ink. Every letter of the text must be one piece when drawn apart."""
    ink = drawn(text)
    runs = df.columns(ink)
    letters = [i for i, c in enumerate(text) if c != " "]
    assert len(runs) == len(letters)
    for i in sorted(at, reverse=True):  # from the right, so the columns of those to the left stay
        first, second = runs[letters.index(i)], runs[letters.index(i) + 1]
        ink = np.concatenate([ink[:, :first[1]], ink[:, second[0]:]], axis=1)
    return ink


def inked(ink: np.ndarray) -> np.ndarray:
    """The columns of the ink from its first inked one to its last."""
    filled = np.flatnonzero(ink.any(axis=0))
    return ink[:, filled[0]:filled[-1] + 1]


ATTACK = "Gloves Magic Attack Scroll: Greater"  # the tt of Attack touches (Windows, report-item-20261213-184227)
TT = ATTACK.index("tt")


def test_letters_that_touch_with_nothing_known_around_them_are_not_taken():
    """With nothing known, a word with one piece fewer than its letters can take its pair at several places."""
    _, report = df.learn([line("Iron Ore", ink=touching("Iron Ore", 1))])  # o moved left against r
    assert outcomes(report) == {"Iron Ore": "several fit"}


def known_from(*names):
    """Inks of every letter of these names, as the learner would know them from other lines."""
    return {c: SHARED.glyphs[c].ink for c in set("".join(names)) - {" "}}


def test_a_line_with_two_touching_letters_is_taken_with_the_pair_as_one_entry():
    ink = touching(ATTACK, TT)
    known = known_from(ATTACK.replace("A", "").replace("k", ""))  # A and k new, t known
    assert df._fits(ink, ATTACK, known) is None  # Attack has one piece fewer than its letters: "touching letters" today
    outcome = df._settle(Line(ink, (ATTACK,), "Attack"), known, pairs=True)
    assert outcome[0] == ATTACK
    attack = outcome[1][2]
    assert [c for c, _, _ in attack] == ["A", "tt", "a", "c", "k"]
    drawn_apart = df.columns(drawn(ATTACK))
    start = len("GlovesMagic")
    assert attack[0][1:] == drawn_apart[start] and attack[2][1:][1] - attack[2][1:][0] == np.diff(drawn_apart[start + 3])[0]


def test_a_pair_is_learned_only_when_two_names_show_it():
    other = "Gloves Attack Scroll: Greater"
    known = known_from(ATTACK.replace("A", "").replace("k", ""))
    one, _ = df.learn([line(ATTACK, ink=touching(ATTACK, TT))], known)
    assert "tt" not in one
    two, report = df.learn([line(ATTACK, ink=touching(ATTACK, TT)), line(other, ink=touching(other, other.index("tt")))], known)
    assert outcomes(report) == {ATTACK: f"taken: {ATTACK}", other: f"taken: {other}"}
    assert {"tt", "A", "k"} <= set(two)
    pair = np.array([[p == "#" for p in row] for row in two["tt"]["rows"]])
    assert df._same(pair, inked(touching("tt", 0)))
    reading = df.font(two)  # the pair reads like a letter
    assert ATTACK in reading.texts(touching(ATTACK, TT))


def test_a_line_single_letters_fit_never_tries_a_pair():
    """Two candidates that fit the line with single letters stay "several fit", whatever a pair would allow."""
    _, report = df.learn([line("Red Hat", "Fur Hat", "Red Hat")])
    assert outcomes(report) == {"Red Hat": "several fit"}
    # a word single letters fit is never grouped with a pair, even where one would fit too: "Ore" drawn apart, O unknown
    ink = drawn("Ore")
    known = known_from("re")
    assert [[c for c, _, _ in placed] for placed in df._settled(ink, df.columns(ink), "Ore", known)] == [["O", "r", "e"]]


# Lines that a pair lets in come after everything learned without them, and may not change it (found by the spec review of
# 2026-12-14). Made-up letters, and every name taken as one of the item table.


def block(name: str) -> np.ndarray:
    """A made-up block of its own ink (4 columns wide for those named with two capitals, so they can stand for a pair wider
    than its letters)."""
    order = ["x", "y", "z", "B", "q", "XA", "P2", "D", "W", "XF", "C"]
    code, width = order.index(name) + 1, 4 if name in ("XA", "XF") else 2
    found = np.zeros((5, width), bool)
    for row in range(5):
        found[row, (code >> row) % width] = True
    found[0, :] = True
    found[4, code % width] = True
    if code % 3 == 0:
        found[2, :] = True
    return found


def made_up(*pieces: str | int) -> np.ndarray:
    """A line of made-up blocks (`block`), 1 column apart, or as many columns as a number between two of them says."""
    found: list[np.ndarray] = []
    gap = 1
    for piece in pieces:
        if isinstance(piece, int):
            gap = piece
            continue
        if found:
            found.append(np.zeros((5, gap), bool))
        found.append(block(piece))
        gap = 1
    return np.concatenate(found, axis=1)


def test_a_line_a_pair_lets_in_never_stops_a_run_that_learns_without_it(monkeypatch):
    """A wrongly named line that fits only with a pair, whose b disagrees with another line's: the run learns what it
    learned before, and the line is set aside, saying why."""
    monkeypatch.setattr(df.items, "known", lambda name: True)
    lines = [Line(made_up("x", "y"), ("xy",), "L1"), Line(made_up("x", "z"), ("xz",), "L2"),
             Line(made_up("B", "q"), ("bq",), "L3"), Line(made_up("XA", "P2"), ("xab",), "wrongly named")]
    letters, report = df.learn(lines)
    assert sorted(letters) == [" ", "x"]
    assert letters == df.learn(lines[:3])[0]
    assert outcomes(report)["wrongly named"].startswith("touching letters (taken with two letters as one entry, it disagrees")
    assert outcomes(report)["L3"] == "taken: bq"


def test_a_line_a_pair_lets_in_may_teach_more_when_it_changes_nothing_learned_without_it(monkeypatch):
    """With a pair line's d agreed, a line two names fitted is now taken: more is learned, nothing learned before changes."""
    monkeypatch.setattr(df.items, "known", lambda name: True)
    lines = [Line(made_up("x", "y"), ("xy",), "L1"), Line(made_up("x", "z"), ("xz",), "L2"), Line(made_up("D", "W"), ("dw",), "L4"),
             Line(made_up("XF", "D"), ("xfd",), "pair"), Line(made_up("C", "D"), ("cd", "dc"), "S")]
    without, report_without = df.learn([line for line in lines if line.label != "pair"])
    assert outcomes(report_without)["S"] == "several fit"
    letters, report = df.learn(lines)
    assert outcomes(report)["S"] == "taken: cd" and "d" in letters
    assert all(letters[c] == entry for c, entry in without.items() if c != " ")


def test_a_line_a_pair_lets_in_may_set_a_capital_s_before_that_no_gap_set():
    """The first committed Windows names, then an Attack line with a touching tt: the M of Magic only ever starts a word in
    those names, so no gap set its `before` (written 0 for want of one); the new line's " M" sets it. That changes nothing
    learned, and the line is taken (found by the code review of 2026-12-14, round 1)."""
    names = ["Cape INT Scroll: Chaos", "Earring Crit. Damage Scroll: Chaos", "Earring Crit. Damage Scroll: Greater", "Fairy Wand",
             "Firewood", "Fragment of Magic", "Leather", "Lollipop", "Man's Shirts", "Meba", "Orihalcon Arbion", "Vintage Hoodie Jacket"]
    attack = "Wand Magic Attack Scroll: Greater"
    without, _ = df.learn([line(n) for n in names])
    letters, report = df.learn([line(n) for n in names] + [line(attack, ink=touching(attack, attack.index("tt")))])
    assert outcomes(report)[attack] == f"taken: {attack}"
    assert letters["M"]["before"] != without["M"]["before"]  # the side no gap had set
    assert all(letters[c]["rows"] == entry["rows"] and (c == "M" or letters[c] == entry) for c, entry in without.items())


def test_a_line_a_pair_lets_in_may_join_two_groups_of_linked_letters(monkeypatch):
    """xy and zw are two groups of linked sides, each with its own free offset; a pair line showing x before w joins them.
    w's `before` and z's `after` move (the joined group's smallest `before` is 0 again), every gap seen before stays, and
    the line is taken."""
    monkeypatch.setattr(df.items, "known", lambda name: True)
    lines = [Line(made_up("x", "y"), ("xy",), "L1"), Line(made_up("x", "y", "B"), ("xyb",), "L2"),
             Line(made_up("z", "W"), ("zw",), "L3"), Line(made_up("z", "W", "q"), ("zwq",), "L4")]
    without, _ = df.learn(lines)
    letters, report = df.learn([*lines, Line(made_up("x", 3, "W", "XA"), ("xwab",), "pair")])
    assert outcomes(report)["pair"] == "taken: xwab"
    assert (letters["w"]["before"], letters["z"]["after"]) != (without["w"]["before"], without["z"]["after"])
    for a, b in (("x", "y"), ("z", "w")):
        assert letters[a]["after"] + letters[b]["before"] == without[a]["after"] + without[b]["before"]
    assert letters["x"]["after"] + letters["w"]["before"] == 3


def width_lines() -> list[Line]:
    """x, y and z, each in two names, linked by gaps only in chains: no word gap settles the space's width, so the Mac's 4
    is written, and y's `after` and z's `before` share the 6 columns of "y z" with it."""
    return [Line(made_up("x", "y"), ("xy",), "L1"), Line(made_up("y", 6, "z"), ("y z",), "L2"),
            Line(made_up("z", "x"), ("zx",), "L3")]


def test_a_line_a_pair_lets_in_that_changes_what_reading_depends_on_is_set_aside(monkeypatch):
    """The pair line shows y and z 1 column apart in a word, so the space is 5, not the 4 written without it, and y and z
    would read 1 column apart, not 2: what was learned changes, so the line is set aside."""
    monkeypatch.setattr(df.items, "known", lambda name: True)
    without, report_without = df.learn(width_lines())
    assert without[" "]["after"] == 4 and without["y"]["after"] + without["z"]["before"] == 2
    letters, report = df.learn([*width_lines(), Line(made_up("y", "z", "XA"), ("yzab",), "pair")])
    assert outcomes(report)["pair"] == ("touching letters (taken with two letters as one entry, it disagrees with the other "
                                        "lines: it changes 'y')")
    assert letters == without


def test_a_line_taken_only_after_a_pair_line_keeps_its_reason_when_the_pair_lines_are_set_aside(monkeypatch):
    """As above, with a pair line that teaches d (xf touching, then d) and a line of c and d that only then is taken, with
    single letters: when the pair lines are set aside, it is "several fit" still, as without them."""
    monkeypatch.setattr(df.items, "known", lambda name: True)
    more = [Line(made_up("D", "W"), ("dw",), "L4"), Line(made_up("C", "D"), ("cd", "dc"), "S")]
    _, report_without = df.learn([*width_lines(), *more])
    assert outcomes(report_without)["S"] == "several fit"
    _, report = df.learn([*width_lines(), *more, Line(made_up("y", "z", "XA"), ("yzab",), "pair"),
                          Line(made_up("XF", "D"), ("xfd",), "pair 2")])
    assert outcomes(report)["S"] == "several fit"
    assert all(outcomes(report)[label].startswith("touching letters (taken with two letters") for label in ("pair", "pair 2"))


def test_a_pair_and_a_letter_agreed_in_one_round_with_one_ink_write_nothing():
    ink = made_up("x", "XA", "y", "XA")
    lines = [Line(ink, ("x",), str(i)) for i in range(4)]
    taken = {0: ("xab", [[("x", 0, 2), ("ab", 3, 7)]]), 1: ("yab", [[("y", 8, 10), ("ab", 11, 15)]]),
             2: ("xc", [[("x", 0, 2), ("c", 3, 7)]]), 3: ("yc", [[("y", 8, 10), ("c", 11, 15)]])}
    with pytest.raises(Clash, match="the pair 'ab' has the ink of the letter 'c'"):
        df._agreed(lines, taken, {"x": block("x"), "y": block("y")})


def test_the_command_says_which_pair_it_learned(templates, tmp_path, capsys):
    folder = samples(tmp_path / "samples", NAMES)
    names = [ATTACK, "Gloves Attack Scroll: Greater", "Wand Magic Attack Scroll: Greater"]
    for i, name in enumerate(names, 50):
        pictures.write(folder / f"{i}.png", np.where(touching(name, name.index("tt"))[..., None], 255, 0).astype(np.uint8).repeat(3, axis=-1))
        (folder / f"{i}.json").write_text(json.dumps({"text": name, "candidates": [name]}), encoding="utf-8", newline="\n")
    assert run("--font-set", "windows", "--dry-run", str(folder)) == 0
    out = capsys.readouterr().out
    assert all(f"taken: {name}" in out for name in names), out
    assert "two letters that touch, learned as one entry: 'tt'" in out
    letters = next(line for line in out.splitlines() if line.startswith("letters: "))
    listed = letters.split("(")[1].split(")")[0]
    assert "t" in listed and "tt" not in listed and "new: " in letters and "'tt'" in letters  # apart from the letters, and new


@pytest.mark.parametrize("text", ["Iron  Ore", " Iron Ore", "Iron Ore ", "Ir on  Ore"])
def test_a_name_with_an_empty_word_is_refused_with_a_message_naming_it(text):
    ink = drawn("Ir on O re")  # gaps enough for every space
    for pairs in (False, True):
        with pytest.raises(df.EmptyWord, match=re.escape(repr(text)) + ".*empty word"):
            df._fits(ink, text, {}, pairs)


def test_a_line_with_fewer_gaps_than_spaces_fits_no_name():
    ink = drawn("Iron")
    assert df._words(ink, "I r o n e") is None and df._fits(ink, "I r o n e", {}, pairs=True) is None


def test_a_pair_with_a_known_letter_s_ink_or_of_two_pieces_or_no_wider_is_refused():
    known = known_from("Iron")
    # "Ir" over the pieces of I and r drawn apart: a pair must be one piece
    assert list(df._groupings(drawn("Ir"), df.columns(drawn("Ir")), "Ir", {}, pairs=True)) == []
    # a pair with the known n's ink
    ink = drawn("n")
    assert list(df._groupings(ink, df.columns(ink), "Wq", known, pairs=True)) == []
    # a pair no wider than its known letter: the ink of an unknown i named as the pair "nW", n known and wider than i
    ink = drawn("i")
    assert ink.shape[1] <= known["n"].shape[1]
    assert list(df._groupings(ink, df.columns(ink), "nW", known, pairs=True)) == []
    # a new letter with a known pair's ink
    pair = inked(touching("tt", 0))
    assert list(df._groupings(pair, df.columns(pair), "W", {"tt": pair})) == []


def test_a_letter_with_two_inks_writes_nothing():
    ink = drawn("Gold Ore")
    left, right = df.columns(ink)[-1]  # the e
    column = ink[:, left]
    ink[int(np.flatnonzero(column)[0]), left] = False  # one pixel of it changed
    with pytest.raises(Clash, match="'e'.*Iron Ore.*Gold Ore|'e'.*Gold Ore.*Iron Ore"):
        df.learn([line("Iron Ore"), line("Gold Ore", ink=ink), line("Silver Ore")])


def test_a_name_not_in_the_table_is_never_taken():
    _, report = df.learn([Line(drawn("Iron Oreo"), df.candidates("Iron Oreo"), "made up"),
                          Line(drawn("Iron Oreo"), ("Iron Oreo",), "made up, given")])
    assert outcomes(report) == {"made up": "not in the table", "made up, given": "not in the table"}


def test_a_committed_improved_name_is_taken_and_teaches_its_signs():
    """The "(+N)" stands in no table and no list: only a committed line, typed from its picture, may have it."""
    texts = ("Iron Ore", "Gold Ore", "Blue Calaf (+1)", "Dark Gigantic (+1)")
    shown = {"Blue Calaf (+1)": "Blue Calaf (F) (+1)", "Dark Gigantic (+1)": df.descriptions.shown_forms("Dark Gigantic")[0] + " (+1)"}
    letters, report = df.learn([Line(drawn(shown.get(t, t)), (t,), t, improved=t in shown) for t in texts])
    assert outcomes(report) == {t: f"taken: {shown.get(t, t)}" for t in texts}
    assert {"+", "1"} <= set(letters)


def test_an_improved_name_is_refused_when_the_table_lacks_it_or_it_was_not_committed():
    not_known = Line(drawn("Iron Oreo (+1)"), ("Iron Oreo (+1)",), "made up", improved=True)
    in_play = Line(drawn("Iron Ore (+1)"), ("Iron Ore (+1)",), "in play")
    letters, report = df.learn([not_known, in_play])
    assert outcomes(report)["made up"] == outcomes(report)["in play"] == "not in the table"
    assert not set(letters) - {" "}


def test_one_item_s_name_with_two_n_is_one_witness():
    letters, report = df.learn([Line(drawn(t), (t,), t, improved=True) for t in ("Iron Ore (+1)", "Iron Ore (+11)")])
    assert all(outcome.startswith("taken") for outcome in outcomes(report).values()) and not set(letters) - {" "}


def test_a_kept_sample_of_an_improved_name_teaches_nothing(tmp_path):
    ink = drawn("Iron Ore (+1)")
    for i in (1, 2):
        pictures.write(str(tmp_path / f"{i}.png"), np.where(ink[..., None], np.uint8(255), np.uint8(0)).repeat(3, axis=2))
        (tmp_path / f"{i}.json").write_text(json.dumps({"candidates": ["Iron Ore (+1)"], "text": "Iron Ore"}), encoding="utf-8")
    samples = df.kept_samples(tmp_path)
    assert len(samples) == 2 and not any(sample.improved for sample in samples)
    letters, report = df.learn(samples)
    assert {outcome for _, outcome in report} == {"not in the table"} and not set(letters) - {" "}


def test_candidates():
    assert df.candidates("Iron Ore") == ["Iron Ore"]
    assert df.candidates("Earring Crit. Damage Scr...") == [f"Earring Crit. Damage Scroll: {tier}" for tier in
                                                            ("Chaos", "Greater", "Intermediate", "Lesser")]
    assert df.candidates("Iron Oreo") == [] and df.candidates("Zzz...") == []


# The command, over samples drawn here (a sample is the name line's ink as a black-and-white picture, and its row's text and
# candidates), with the templates folder and the committed crops pointed at folders of the test's own.


@pytest.fixture
def templates(tmp_path, monkeypatch):
    folder = tmp_path / "templates"
    shutil.copytree(glyphs.TEMPLATES, folder, ignore=shutil.ignore_patterns("*.png"))
    (folder / "windows" / "bold14.json").unlink(missing_ok=True)
    monkeypatch.setattr(glyphs, "TEMPLATES", folder)
    monkeypatch.setattr(df, "FIXTURES", tmp_path / "fixtures")
    glyphs.clear_caches()
    yield folder
    glyphs.clear_caches()


def samples(folder, names):
    folder.mkdir(parents=True, exist_ok=True)
    for i, name in enumerate(names):
        pictures.write(folder / f"{i}.png", np.where(drawn(name)[..., None], 255, 0).astype(np.uint8).repeat(3, axis=-1))
        (folder / f"{i}.json").write_text(json.dumps({"text": name, "candidates": [name], "time": "2026-12-13T00:00:00"}),
                                          encoding="utf-8", newline="\n")
    return folder


def run(*argv):
    parser = argparse.ArgumentParser()
    df._arguments(parser)
    return df._run(parser.parse_args(argv))


def test_the_command_refuses_on_windows_without_a_font_set(templates, tmp_path, monkeypatch):
    from leafpeek import platform

    monkeypatch.setattr(platform, "here", lambda system=None: "windows")
    with pytest.raises(SystemExit, match="--font-set"):
        run(str(samples(tmp_path / "samples", NAMES)))
    assert not (templates / "windows" / "bold14.json").exists()


def test_a_dry_run_writes_nothing(templates, tmp_path, capsys):
    assert run("--font-set", "windows", "--dry-run", str(samples(tmp_path / "samples", NAMES))) == 0
    assert not (templates / "windows" / "bold14.json").exists()
    out = capsys.readouterr().out
    assert "taken: Iron Ore" in out and "letters:" in out


def test_the_command_writes_the_overlay_with_every_letter_not_learned_left_out(templates, tmp_path, capsys):
    assert run("--font-set", "windows", str(samples(tmp_path / "samples", NAMES))) == 0
    overlay = json.loads((templates / "windows" / "bold14.json").read_text(encoding="utf-8"))
    learned = twice_seen(NAMES)
    assert " " in overlay["letters"] and set(overlay["letters"]) <= learned | {" "}  # one the same as the shared letter is not repeated
    assert set(overlay["left_out"]) == set(SHARED.glyphs) - learned
    font = Font.load("bold14", "windows")
    assert set(font.glyphs) == learned | {" "}


def test_a_run_that_takes_no_line_or_clashes_writes_nothing(templates, tmp_path, capsys):
    assert run("--font-set", "windows", str(samples(tmp_path / "none", ["Iron Oreo"]))) == 1
    other = Font({**TRUTH.glyphs, "r": Glyph(TRUTH.glyphs["r"].ink, TRUTH.glyphs["r"].before, TRUTH.glyphs["r"].after + 1)})
    folder = samples(tmp_path / "clash", ["Iron Ore"])
    pictures.write(folder / "9.png", np.where(drawn("Gold Ore", other)[..., None], 255, 0).astype(np.uint8).repeat(3, axis=-1))
    (folder / "9.json").write_text(json.dumps({"text": "Gold Ore", "candidates": ["Gold Ore"]}), encoding="utf-8", newline="\n")
    assert run("--font-set", "windows", str(folder)) == 1
    assert not (templates / "windows" / "bold14.json").exists()
    assert "'re'" in capsys.readouterr().out


def test_the_committed_crops_are_always_read(templates, tmp_path, capsys):
    crops = templates.parent / "fixtures" / "windows" / "bold14"
    samples(crops, NAMES)
    (crops / "names.json").write_text(json.dumps({f"{i}.png": name for i, name in enumerate(NAMES)}), encoding="utf-8", newline="\n")
    for i in range(len(NAMES)):
        (crops / f"{i}.json").unlink()
    assert run("--font-set", "windows", "--dry-run") == 0
    assert "taken: Iron Ore" in capsys.readouterr().out


def test_each_group_s_smallest_before_is_0_so_that_every_seen_pair_reads():
    """The free offset is not 0 at an arbitrary letter: a `before` below -1 would leave a seen pair unread (`Font.texts`)."""
    truth = Font({c: Glyph(SHARED.glyphs[c].ink, before, after) for c, before, after in
                  (("a", 0, -2), ("b", 3, 1), ("c", 0, 1), ("d", 0, 1))})
    observed = {("a", "b"): {1}, ("c", "b"): {4}, ("c", "d"): {1}}
    before, after, _ = df.spacing(observed, {})
    assert min(before.values()) == 0
    learned = _spaced(observed, {})
    for text in ("ab", "cb", "cd"):
        assert text in learned.texts(truth.draw(text)), text


# Recordings: the description follows the pointer one frame late, so in a recording a line counts only when the frame before
# showed the same line over the same row's text. A single picture (a report's, a task's) was checked by eye and counts alone.


def recorded(tmp_path, *frames):
    folder = tmp_path / "recording" / "frames"
    folder.mkdir(parents=True)
    for i, pixels in enumerate(frames, 1):
        pictures.write(folder / f"{i:06d}.png", pixels)
    return sorted(folder.glob("*.png"))


def test_in_a_recording_a_line_counts_only_when_the_frame_before_showed_it_too(tmp_path):
    from test_descriptions import shop_frame

    late = shop_frame(["Opal", "Pink Bow"], name="Blue Cap")  # the pointer already on the next row
    paths = recorded(tmp_path, shop_frame(["Opal", "Blue Cap"], name="Blue Cap"), late,
                     shop_frame(["Opal", "Pink Bow"], name="Pink Bow"), shop_frame(["Opal", "Pink Bow"], name="Pink Bow"))
    said = []
    found = df.lines_of_frames(paths, "recording", "windows", said)
    assert [line.candidates for line in found] == [("Pink Bow",)]
    assert [outcome for _, outcome in said] == ["not in the frame before too"] * 3


def test_a_single_picture_counts_alone(tmp_path):
    from test_descriptions import shop_frame

    said = []
    found = df.lines_of_frames(recorded(tmp_path, shop_frame(["Opal", "Blue Cap"], name="Blue Cap")), "report", "windows", said)
    assert [line.candidates for line in found] == [("Blue Cap",)] and said == []


def test_broken_samples_are_skipped_and_said(templates, tmp_path, capsys):
    folder = samples(tmp_path / "samples", NAMES)
    (folder / "90.json").write_text('{"text": "Iron', encoding="utf-8")  # cut short
    (folder / "91.json").write_text(json.dumps({"text": "Iron Ore", "candidates": ["Iron Ore"]}), encoding="utf-8")  # no picture
    (folder / "92.json").write_text(json.dumps({"text": "Iron Ore", "candidates": ["Iron Ore"]}), encoding="utf-8")
    (folder / "92.png").write_bytes(b"not a picture")
    assert run("--font-set", "windows", "--dry-run", str(folder)) == 0
    out = capsys.readouterr().out
    assert "sample 90: unreadable" in out and "sample 91: unreadable" in out and "sample 92: unreadable" in out
    assert "taken: Iron Ore" in out


def test_a_run_that_would_lose_letters_writes_nothing_unless_told(templates, tmp_path, capsys):
    assert run("--font-set", "windows", str(samples(tmp_path / "all", NAMES))) == 0
    overlay = (templates / "windows" / "bold14.json").read_text(encoding="utf-8")
    capsys.readouterr()
    fewer = NAMES[:2]  # Iron Ore and Gold Ore teach only O, r, e and o
    lost = "".join(sorted(twice_seen(NAMES) - twice_seen(fewer)))
    assert run("--font-set", "windows", str(samples(tmp_path / "fewer", fewer))) == 1
    out = capsys.readouterr().out
    assert f"lost: {lost}" in out and "--allow-fewer" in out
    assert (templates / "windows" / "bold14.json").read_text(encoding="utf-8") == overlay
    assert run("--font-set", "windows", "--allow-fewer", str(tmp_path / "fewer")) == 0
    assert set(Font.load("bold14", "windows").glyphs) == twice_seen(fewer) | {" "}


def test_the_report_says_when_the_space_is_the_mac_s_and_when_no_letter_had_two_names(templates, tmp_path, capsys):
    assert run("--font-set", "windows", "--dry-run", str(samples(tmp_path / "samples", ["Iron Ore", "Gold Ore"]))) == 0
    assert f"space: {df.DEFAULT_SPACE} columns (the Mac's: no word gap settles it)" in capsys.readouterr().out
    assert run("--font-set", "windows", "--dry-run", str(samples(tmp_path / "one", ["Iron Ore"]))) == 1
    out = capsys.readouterr().out
    assert "taken: Iron Ore" in out and "no line was taken" not in out and "no letter was shown by two names" in out


def test_an_empty_row_is_parsed_as_bool():
    """A space's rows are empty strings; they must give a bool picture with no columns, as every other letter's."""
    space = Font.parse({" ": {"rows": [""] * 13, "before": 0, "after": 4}}).glyphs[" "]
    assert space.ink.dtype == bool and space.ink.shape == (13, 0)


def test_a_sample_whose_names_are_not_texts_is_skipped_and_said(templates, tmp_path, capsys):
    """The engine writes "candidates" as a list of texts and "text" as a text; anything else is named, never read."""
    folder = samples(tmp_path / "samples", NAMES)
    for i, about in enumerate(({"text": "Iron Ore", "candidates": [[]]}, {"text": "Iron Ore", "candidates": "Iron Ore"},
                               {"text": 7, "candidates": ["Iron Ore"]}, {"text": "Iron Ore", "candidates": []}), 80):
        pictures.write(folder / f"{i}.png", np.where(drawn("Iron Ore")[..., None], 255, 0).astype(np.uint8).repeat(3, axis=-1))
        (folder / f"{i}.json").write_text(json.dumps(about), encoding="utf-8", newline="\n")
    assert run("--font-set", "windows", "--dry-run", str(folder)) == 0
    out = capsys.readouterr().out
    assert all(f"sample {i}: unreadable" in out for i in range(80, 84))


def test_a_frame_that_cannot_be_read_is_skipped_said_and_breaks_the_chain(tmp_path):
    from test_descriptions import shop_frame

    pixels = shop_frame(["Opal", "Pink Bow"], name="Pink Bow")
    paths = recorded(tmp_path, pixels, pixels, pixels)
    paths[1].write_bytes(b"not a picture")
    said = []
    assert df.lines_of_frames(paths, "recording", "windows", said) == []
    assert [outcome for _, outcome in said] == ["not in the frame before too", "the picture cannot be read",
                                                "not in the frame before too"]


def test_a_capture_failure_between_two_frames_breaks_the_chain(tmp_path):
    """A recording says when a picture could not be taken; the frames on either side of that are not one after the other."""
    from test_descriptions import shop_frame

    pixels = shop_frame(["Opal", "Pink Bow"], name="Pink Bow")
    paths = recorded(tmp_path, pixels, pixels, pixels)
    folder = tmp_path / "recording"
    entries = [{"type": "header", "format": 1}, {"type": "frame", "t": 0.0, "file": "frames/000001.png"},
               {"type": "capture_failure", "t": 0.1, "reason": "timed_out", "detail": ""},
               {"type": "frame", "t": 0.2, "file": "frames/000002.png"}, {"type": "frame", "t": 0.3, "file": "frames/000003.png"}]
    (folder / "recording.jsonl").write_text("".join(json.dumps(e) + "\n" for e in entries), encoding="utf-8", newline="\n")
    said = []
    found = df.from_pictures(str(folder), "windows", said)
    assert [line.label for line in found] == ["recording/000003 (Pink Bow)"]
    assert [outcome for _, outcome in said] == ["not in the frame before too"] * 2


def test_a_description_shows_the_gender_of_equipment_only_one_gender_can_wear():
    forms = df.descriptions.shown_forms
    assert forms("Blue Calaf") == ["Blue Calaf (F)"]  # 1051023: female
    assert forms("Red Cloth Vest") == ["Red Cloth Vest (M)", "Red Cloth Vest (F)"]  # 1040010 male, 1041011 female
    assert forms("Piece of Ice") == ["Piece of Ice"] and forms("Fairy Wand") == ["Fairy Wand"]
    assert forms("Dark Force Horns (M)") == ["Dark Force Horns (M)"]  # its own name ends so


def test_a_line_with_the_gender_after_the_name_teaches_it_and_not_another_f():
    """The kept sample of Blue Calaf shows "Blue Calaf (F)" though its row says "Blue Calaf": taken as the row's text, the
    "(F)" was put into the f, which then had two inks, and nothing was written (2026-12-15)."""
    lines = [line("Piece of Ice"), line("Fragment of Magic"), line("Blue Calaf", ink=drawn("Blue Calaf (F)")),
             line("Dark Gigantic"), line("Blood Avarice", ink=drawn("Blood Avarice"))]
    letters, report = df.learn(lines)
    assert outcomes(report)["Blue Calaf"] == "taken: Blue Calaf (F)"
    assert (df.font(letters).glyphs["f"].ink == SHARED.glyphs["f"].ink).all()
    # a gendered item's line without its mark is not what the game shows: never taken
    _, report = df.learn([line("Piece of Ice"), line("Blue Calaf")])
    assert outcomes(report)["Blue Calaf"] != "taken: Blue Calaf"


# --- a source that gives nothing (the sample keepers item) ---------------------------------------------------------------------


def task_folder(tmp_path):
    """A task's folder as the Development plugin leaves it: each result a recording in a folder of its own."""
    folder = tmp_path / "tasks" / "shop-names"
    for n in (1, 2):
        (folder / f"shop-names-{n}" / "frames").mkdir(parents=True)
        pictures.write(folder / f"shop-names-{n}" / "frames" / "000001.png", np.zeros((40, 60, 3), np.uint8))
    return folder


READERS = {"bold14": df.lines_of, "bold12": df.value_lines_from}


@pytest.mark.parametrize("letters", READERS)
def test_a_missing_source_is_refused_by_name(tmp_path, letters):
    missing = tmp_path / "no such folder"
    with pytest.raises(SystemExit, match=re.escape(f"{missing} was not found") + ".*nothing was written"):
        READERS[letters]([str(missing)], "windows")


@pytest.mark.parametrize("letters", READERS)
def test_a_task_s_folder_is_refused_and_its_results_named(tmp_path, letters):
    folder = task_folder(tmp_path)
    with pytest.raises(SystemExit, match=r"only recordings in folders of their own \(shop-names-1, shop-names-2\); give those"):
        READERS[letters]([str(folder)], "windows")
    READERS[letters]([str(folder / "shop-names-1")], "windows")  # one of its results is read


@pytest.mark.parametrize("letters", READERS)
def test_an_empty_folder_and_a_range_with_no_frame_are_refused(tmp_path, letters):
    (tmp_path / "empty").mkdir()
    with pytest.raises(SystemExit, match="empty holds nothing that can be read"):
        READERS[letters]([str(tmp_path / "empty")], "windows")
    recording = task_folder(tmp_path) / "shop-names-1"
    with pytest.raises(SystemExit, match="has no frame numbered 5 to 9"):
        READERS[letters]([f"{recording}:5-9"], "windows")


def test_the_command_says_why_a_source_gave_nothing(tmp_path):
    with pytest.raises(SystemExit) as refused:
        run("--font-set", "windows", "--dry-run", str(tmp_path / "nowhere"))
    assert str(refused.value) == (f"description-font: no source gave anything to read ({tmp_path / 'nowhere'} was not found: there"
                                  " is no such file or folder, and no recording by that name); nothing was written")


# --- review round 1: a source that gives nothing is noted, and the run stops only when every source gave nothing -------------


def test_an_empty_source_or_a_samples_folder_not_made_yet_is_noted_and_the_others_are_read(tmp_path):
    (tmp_path / "empty").mkdir()
    not_made = tmp_path / "data" / "samples" / "bold14"  # LeafPeek makes it at the first sample it keeps
    good = samples(tmp_path / "good", ["Iron Ore"])
    found, said = df.lines_of([str(tmp_path / "empty"), str(not_made), str(good)], "windows")
    assert any(line.label == "sample 0 (Iron Ore)" for line in found)
    notes = dict(said)
    assert "holds nothing that can be read" in notes[str(tmp_path / "empty")]
    assert "LeafPeek has kept no samples of these letters yet" in notes[str(not_made)]


def test_when_every_source_gives_nothing_the_run_stops_with_each_reason(tmp_path):
    (tmp_path / "empty").mkdir()
    not_made = tmp_path / "data" / "samples" / "bold14"
    with pytest.raises(SystemExit) as refused:
        df.lines_of([str(tmp_path / "empty"), str(not_made)], "windows")
    assert str(refused.value).startswith("description-font: no source gave anything to read (")
    assert "empty holds nothing that can be read" in str(refused.value) and "kept no samples of these letters yet" in str(refused.value)


def test_bold14_given_pictures_says_it_does_not_learn_from_them_not_that_there_are_none(tmp_path):
    folder = tmp_path / "pictures"
    folder.mkdir()
    pictures.write(folder / "one.png", np.zeros((40, 60, 3), np.uint8))
    good = samples(tmp_path / "good", ["Iron Ore"])
    _, said = df.lines_of([str(folder), str(folder / "one.png"), str(good)], "windows")
    notes = dict(said)
    for source in (folder, folder / "one.png"):
        assert "the bold14 letters are not learned from single pictures or folders of them" in notes[str(source)]
        assert "no pictures" not in notes[str(source)]
