"""The windows set's small bold letters of equipment stat values (templates/windows/bold12.json), learned by `leafpeek
description-font --letters bold12` from the owner's Windows pictures (the bold12 item's spec). The committed value lines are
only their exact-white ink, two colours; the committed descriptions are whole boxes cut from LeafPeek's own lossless captures,
keeping only the reader's exact colours."""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from pathlib import Path

import numpy as np
import pytest

import leafpeek
from leafpeek import extend
from leafpeek.builtin import descriptions as d
from leafpeek.engine import glyphs
from leafpeek.engine.analysis import analyse
from leafpeek.engine.glyphs import TEMPLATES, Font
from leafpeek.engine.inputs import Observation
from leafpeek.frames import pictures
from leafpeek.tools import description_font as df
from test_samples import BLOCKED, blocked_samples_folder, counted_threads
from test_status_bar import frame_with

LINES = Path(__file__).parent / "fixtures" / "windows" / "bold12"
LINE_TEXTS = json.loads((LINES / "lines.json").read_text(encoding="utf-8"))
BOXES = LINES / "descriptions"
CROPS = json.loads((BOXES / "descriptions.json").read_text(encoding="utf-8"))["crops"]
# The letters learned so far (2026-12-16: the survey's 15 pictures; 2026-12-19: player shops; "ve" touch): a run that loses one fails here
LEARNED = set(" +-0123456789ABCDEFGHOPSTWabdefghilmnoprstuwx") | {"ve"}
LEARNED |= set("Vy")  # 2026-12-22: from "Very Fast" alone, on a Bazlud and a Sai; no weapon is "Very Slow"
FAST = next(file for file, entry in LINE_TEXTS.items() if entry["text"] == "Fast")
# The descriptions that read in full with them; every other one reads no equipment, never a wrong one
READ_IN_FULL = {"Bone Helm", "Green Hawkeye", "Dark Pilfer", "Bronze Missel", "Silver Sylvia", "Green Napoleon", "Iron Knuckle",
                "Nakamaki", "Silver Black Stealer", "Steel Pow", "Green Sonata", "Ivory Shouldermail", "Blue China Pants",
                "Gold Arbion", "Sapphire Fitted Mail", "Blue Calaf", "Black Red-Lined Shoes", "Blue Avenger", "Titan", "Fairy Wand",
                "Ascetic Path", "Pan Lid", "Blade of Harmony", "Cat's Eye", "Maroon Jangoon Shoes", "Steel Slain", "Iron Truncheon", "Lollipop", "Forked Dagger",
                "Bazlud", "Sai"}
SHARED_SHA256 = "35f5690953fe43cb422dbb2849b353e46bccb0395ae9b9f580bf728a49dc0cc0"  # bold12.json before this item
ALLOWED = {d.DOT, d.WHITE, d.ORANGE, d.CREAM, d.CAN, d.CANNOT, d.NOT_NEEDED, d.NOT_MET, d.MORE, d.LESS, (0, 0, 0)}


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


def frame(crop: dict) -> np.ndarray:
    """The crop pasted where it was, into a black frame of its frame's size. The crops are black round their ink. Round the name the box's own
    colour stands instead, as in the game, since a name counts only where nothing hides what may come after it."""
    pixels = np.zeros((crop["frame_height"], crop["frame_width"], 3), np.uint8)
    part = pictures.read(str(BOXES / crop["file"])).copy()
    line = part[:d.DOT_AT[1] + d.NAME_HEIGHT + 4]
    line[(line == 0).all(axis=-1)] = (90, 40, 40)
    pixels[crop["y"]:crop["y"] + part.shape[0], crop["x"]:crop["x"] + part.shape[1]] = part
    return pixels


def read(crop: dict, font_set: str = "windows"):
    found = analyse(frame(crop), [d.EXTENSION], font_set=font_set)["descriptions"]
    return found.value or ()


# --- committed value lines (criterion 3) ------------------------------------------------------------------------------------


def test_each_value_line_holds_only_its_white_ink_in_two_colours():
    for file in LINE_TEXTS:
        pixels = pictures.read(str(LINES / file))
        assert pixels.shape[0] == d.HEIGHT, file
        assert {tuple(p) for p in pixels.reshape(-1, 3).tolist()} == {(0, 0, 0), (255, 255, 255)}, file


def test_with_the_windows_letters_each_value_line_reads_as_its_text(windows):
    for file, entry in LINE_TEXTS.items():
        ink = df.ink_of(LINES / file)
        assert d._all(12, ink) == (entry["text"],), file


def test_with_the_shared_letters_no_value_line_reads_as_its_text(crossover):
    for file, entry in LINE_TEXTS.items():
        assert d._all(12, df.ink_of(LINES / file)) != (entry["text"],), file


def test_the_committed_lines_teach_the_letters_learned():
    letters, report = df.learn(df.committed("windows", "bold12"), size=12)
    assert set(letters) == LEARNED
    assert all(outcome.startswith("taken: ") for _, outcome in report)


# --- the overlay (criteria 2, 5 and 11) ----------------------------------------------------------------------------------------


def test_every_letter_learned_so_far_is_in_the_overlay_and_none_falls_back_to_a_mac_letter():
    overlay = json.loads((TEMPLATES / "windows" / "bold12.json").read_text(encoding="utf-8"))
    shared = json.loads((TEMPLATES / "bold12.json").read_text(encoding="utf-8"))
    assert set(overlay["letters"]) == LEARNED
    assert set(overlay["left_out"]) == set(shared) - LEARNED
    assert all(len(entry["rows"]) == d.HEIGHT for entry in overlay["letters"].values())
    assert set(Font.load("bold12", "windows").glyphs) == LEARNED


def test_the_shared_letters_are_as_they_were():
    assert hashlib.sha256((TEMPLATES / "bold12.json").read_bytes()).hexdigest() == SHARED_SHA256


# --- the committed descriptions (criteria 6, 7 and 10) -------------------------------------------------------------------------


def test_every_committed_crop_holds_only_the_reader_s_colours_and_no_player_s_name():
    for crop in CROPS:
        pixels = pictures.read(str(BOXES / crop["file"]))
        assert {tuple(p) for p in pixels.reshape(-1, 3).tolist()} <= ALLOWED, crop["file"]
        assert crop["painted"] == [], crop["file"]  # each was checked by eye: no owner's line and no player's name to paint out
    for file in LINE_TEXTS:
        assert {tuple(p) for p in pictures.read(str(LINES / file)).reshape(-1, 3).tolist()} <= ALLOWED


def test_nothing_reads_wrong_and_these_read_in_full():
    full = set()
    for crop in CROPS:
        expected = crop["expected"]
        for found in read(crop):
            if found.equipment is None:
                continue
            got = found.equipment
            assert got.type == expected["type"] and got.attack_speed == expected["attack_speed"], crop["file"]
            assert [n for _, n in got.requirements] == expected["requirements"], crop["file"]
            assert list(got.jobs) == expected["jobs"], crop["file"]
            assert [[s.name, s.total, s.added] for s in got.stats] == expected["stats"], crop["file"]
            assert got.enhancements == expected["enhancements"], crop["file"]
            full.add(found.name)
    assert full == READ_IN_FULL


@pytest.mark.parametrize(("shows", "row", "colour"), [("Green Sonata", 4, d.MET), ("Blue China Pants (M)", 4, d.MET),
                                                      ("Ivory Shouldermail (F)", 1, d.NOT_MET)])
def test_a_requirement_of_90_is_read_in_white_and_in_red(windows, shows, row, colour):
    """Three items show the same 9, pixel for pixel: white where the character meets the requirement, red where not."""
    picture = frame(next(c for c in CROPS if c["shows"] == shows))
    (x, y), = d._dot().places(picture)
    one = picture[y - d.DOT_AT[1]:, x - d.DOT_AT[0]:]
    top = d._stat_tops(one)[0] + d.ROW[0] + d.ROW[1] * row
    number = one[top:top + 7, d.NUMBER[0]:d.NUMBER[1]]
    assert d._is(number, colour).any()
    assert d._requirement(number) == 90


def test_a_scrolled_piece_whose_name_is_not_read_gives_its_stats_but_is_not_told_as_an_item(windows):
    """With the end of its "(+2)" covered the box's stats read, and without a name no description is given from it, least of all
    a clean piece's."""
    arbion = next(c for c in CROPS if c["shows"] == "Gold Arbion (+2)")
    picture = frame(arbion)
    whole, = analyse(picture, [d.EXTENSION], font_set="windows")["descriptions"].value
    assert (whole.name, whole.improved, whole.equipment.enhancements) == ("Gold Arbion", 2, 0)
    (x, y), = d._dot().places(picture)
    got, _ = d._equipment(picture[y - d.DOT_AT[1]:, x - d.DOT_AT[0]:])
    assert (got.type, got.enhancements) == ("Gloves", 0)
    assert [[s.name, s.total, s.added] for s in got.stats] == arbion["expected"]["stats"]
    name = picture[y - d.DOT_AT[1]:, x - d.DOT_AT[0] + d.NAME:][:d.NAME_HEIGHT, :d.WIDTH - d.NAME]
    end = int(np.flatnonzero(d._is(name, d.WHITE, d.ORANGE).any(axis=0))[-1]) + 1
    name[:, end - 8:end] = 0
    covered = analyse(picture, [d.EXTENSION], font_set="windows")["descriptions"]
    assert covered.value is None and covered.reason == "unreadable"


def test_requirements_and_changes_read_with_the_windows_letters(windows):
    """Criterion 6: they work with the shared digits."""
    bone_helm = next(c for c in CROPS if c["shows"] == "Bone Helm")
    picture = frame(bone_helm)
    (x, y), = d._dot().places(picture)
    one = picture[y - d.DOT_AT[1]:, x - d.DOT_AT[0]:]
    line = d.LINE.start + int(np.argmax(d._is(one[d.LINE.start:d.LINE.stop, :d.WIDTH], d.WHITE).all(axis=1)))
    requirements = [d._requirement(one[line + d.ROW[0] + d.ROW[1] * i:line + d.ROW[0] + d.ROW[1] * i + 7, d.NUMBER[0]:d.NUMBER[1]])
                    for i in range(6)]
    assert requirements == bone_helm["expected"]["requirements"]
    changed = {line.label: (line.base, line.change) for line in d.value_lines(one) if line.changed}
    assert changed == {"Weapon Def.": (50, -1)}
    calaf = next(c for c in CROPS if c["shows"] == "Blue Calaf (F)")
    picture = frame(calaf)
    (x, y), = d._dot().places(picture)
    changed = {line.label: (line.base, line.change) for line in d.value_lines(picture[y - 2:, x - 3:]) if line.changed}
    assert changed == {"Weapon Def.": (68, -3), "Magic Def.": (77, 2)}


# --- labels (criteria 8 and 9) -------------------------------------------------------------------------------------------------


def line(label, changed=False, base=None, change=None):
    return d.ValueLine(label, np.ones((d.HEIGHT, 3), bool), changed, base, change)


def texts(name, gender, *lines):
    return [found[0] for found in d.value_labels(name, gender, list(lines))]


def test_type_comes_from_the_item_s_kinds():
    assert texts("Sapphire Fitted Mail", "F", line("Type")) == [("Outfit",)]
    assert texts("Magical Destruction Bow", None, line("Type")) == [("Bow",)]
    assert texts("Battle Crossbow", None, line("Type")) == [("Crossbow",)]
    assert texts("Lollipop", None, line("Type")) == [("One-handed Blunt Weapon",)]  # 1322012; 1702020's kind has no Type
    assert texts("Battle Scar", None, line("Type")) == [()]  # every kind of it has no Type
    assert texts(None, None, line("Type")) == [()]  # an unread name gives no candidate, not the whole list
    (_, table, why), = d.value_labels(None, None, [line("Type")])
    assert not table and why == "no Type: the name did not read"


def test_a_type_that_does_not_fit_the_line_is_not_taken():
    hat = np.zeros((d.HEIGHT, 7), bool)
    hat[2:9, [0, 3, 6]] = True  # three strokes: two letters' worth fit "Outfit" no way
    assert df._settle(df.Line(hat, ("Outfit",), "drawn", True, (1,)), {}, size=12) in ("none fits", "touching letters")


def test_an_unchanged_stat_takes_the_one_build_s_standard():
    assert texts("Bone Helm", None, line("STR"), line("Accuracy")) == [("+4",), ("+4",)]
    (_, table, _), = d.value_labels("Bone Helm", None, [line("STR")])
    assert table
    assert texts("Bone Helm", None, line("LUK")) == [()]  # a stat its build does not have
    assert texts(None, None, line("STR")) == [()]


def test_an_item_with_two_builds_labels_no_unchanged_stat(monkeypatch):
    builds = d.equipment_table.of("Bone Helm")
    other = d.equipment_table.Equipment(builds[0].id, "Bone Helm", None, 7, {"STR": 5})
    monkeypatch.setattr(d.equipment_table, "of", lambda name, *a: (*builds, other))
    assert texts("Bone Helm", None, line("STR"), line("Weapon Def.", True, 50, -1)) == [(), ()]


def test_a_changed_stat_is_its_base_and_change_when_the_base_is_the_table_s():
    assert texts("Bone Helm", None, line("Weapon Def.", True, 50, -1)) == [("+49",)]
    (_, table, _), = d.value_labels("Bone Helm", None, [line("Weapon Def.", True, 50, -1)])
    assert not table  # the total comes from the line's own ink
    (found, _, why), = d.value_labels("Bone Helm", None, [line("Weapon Def.", True, 51, -1)])
    assert found == () and why == "base 51 is not the table's 50"
    assert texts(None, None, line("Weapon Def.", True, 62, 9)) == [("+71",)]  # no table to check it against
    (found, _, why), = d.value_labels("Bone Helm", None, [line("Weapon Def.", True, None, -1)])
    assert found == () and why == "the base or the change did not read"


def test_remaining_enhancements_knockback_and_unknown_labels_get_none():
    assert texts("Magical Destruction Bow", None, line("Remaining Enhancements"), line("Knockback Chance"), line("Shine")) == [(), (), ()]
    assert texts("Titan", None, line("Attack Speed")) == [tuple(sorted(d.SPEEDS))]


# --- learning (criterion 4) ------------------------------------------------------------------------------------------------------

# Made-up letters, two columns apart (not the Mac's spacing): each one piece, a stroke down its left and its own pattern of
# bits beside it, so that no two are alike
SHAPES = {}
for i, c in enumerate("+0123456789Hat", start=1):
    shape = np.zeros((d.HEIGHT, 4), bool)
    shape[2:9, 0] = True
    shape[2:9, 1:] = [[bool((i >> (r * 3 + k)) & 1) or r == 6 for k in range(3)] for r in range(7)]
    SHAPES[c] = shape


def drawn(text: str, gap: int = 2) -> np.ndarray:
    parts = []
    for c in text:
        parts += [SHAPES[c], np.zeros((d.HEIGHT, gap), bool)]
    return np.hstack(parts[:-1])


def lines(*specs):
    return [df.Line(drawn(text), (text,), f"drawn {text}", table, item) for text, table, item in specs]


def test_from_no_letters_the_digits_are_learned_from_totals_of_two_texts_each():
    totals = ["+12", "+34", "+56", "+78", "+90", "+13", "+57", "+92", "+46", "+80"]
    letters, report = df.learn(lines(*[(t, False, ()) for t in totals]), size=12)
    assert set(letters) == set("+0123456789 ")
    assert all(outcome.startswith("taken: ") for _, outcome in report)
    font = df.font(letters)
    for t in totals:
        assert font.texts(drawn(t)) == [t]
    assert letters[" "]["after"] == df.SPACE[12] and len(letters["+"]["rows"]) == d.HEIGHT


def test_a_table_text_is_kept_on_two_different_items_but_not_on_one():
    same, _ = df.learn(lines(("Hat", True, (1002160,)), ("Hat", True, (1002160,))), size=12)
    assert not set("Hat") & set(same)
    two, _ = df.learn(lines(("Hat", True, (1002160,)), ("Hat", True, (1002110,))), size=12)
    assert set("Hat") <= set(two)
    ink, _ = df.learn(lines(("Hat", False, (1002160,)), ("Hat", False, (1002110,))), size=12)
    assert not set("Hat") & set(ink)  # only a text from the tables is vouched for by two items


def test_two_inks_for_one_letter_write_nothing():
    clashing = lines(("+12", False, ()), ("+21", False, ()))
    other = drawn("+3")
    clashing.append(df.Line(np.hstack([other[:, :SHAPES["+"].shape[1]], np.zeros((d.HEIGHT, 2), bool), SHAPES["9"]]), ("+1",), "drawn +1 with a 9's ink"))
    with pytest.raises(df.Clash):
        df.learn(clashing, size=12)


# --- a line that fits several ways, one of them against a line already taken -----------------------------------------------------

SPEED = tuple(sorted(d.SPEEDS))


def speed_lines():
    """The committed lines with every speed labelled as in play: by all five, not by the one it shows."""
    return [df.Line(line.ink, SPEED, line.label, line.table, line.item) if line.candidates[0] in d.SPEEDS else line
            for line in df.committed("windows", "bold12")]


def test_a_way_that_contradicts_a_line_already_taken_does_not_count():
    """"Very Fast" also fits "Fast", with an F as wide as "Very F"; the line "Fast" shows the F, so that way does not count."""
    letters, report = df.learn(speed_lines(), size=12)
    assert all(outcome.startswith("taken: ") for _, outcome in report)
    assert set(letters) == LEARNED  # F has its two texts now; V and y have one, on two items
    without, report = df.learn([line for line in speed_lines() if df.ink_of(LINES / FAST).shape != line.ink.shape], size=12)
    assert "F" not in without and [outcome for _, outcome in report if not outcome.startswith("taken: ")] == ["several fit"] * 3


def very_fast(*items):
    """The committed letters' lines without any "Very Fast", and one such line, as in play labelled by all five speeds, for each item."""
    rest = [line for line in speed_lines() if line.label not in VERY_FAST]
    ink = df.ink_of(LINES / next(file for file, entry in LINE_TEXTS.items() if entry["text"] == "Very Fast"))
    return rest, [df.Line(ink, SPEED, f"very fast {n}", False, item) for n, item in enumerate(items)]


VERY_FAST = {f"committed {file}" for file, entry in LINE_TEXTS.items() if entry["text"] == "Very Fast"}
BAZLUD, SAI = (1332014,), (1332016,)


def test_an_attack_speed_s_letters_are_learned_from_one_text_on_two_items_and_the_report_says_so():
    rest, two = very_fast(BAZLUD, SAI)
    said = []
    letters, _ = df.learn([*rest, *two], size=12, one_text=said)
    assert set(letters) == LEARNED and said == ["learned from one text, the Attack Speed 'Very Fast', on 2 different items: Vy"]
    said = []
    df.learn(rest, size=12, one_text=said)
    assert said == []


@pytest.mark.parametrize("items", [(BAZLUD,), (BAZLUD, BAZLUD), (BAZLUD, ()), ((), ())], ids=["one", "the same twice", "one not known", "none known"])
def test_an_attack_speed_on_one_item_alone_teaches_nothing(items):
    rest, given = very_fast(*items)
    letters, report = df.learn([*rest, *given], size=12)
    assert set(letters) == LEARNED - set("Vy")
    assert [outcome for _, outcome in report[len(rest):]] == ["taken: Very Fast"] * len(given)


def test_two_items_whose_very_fast_differs_in_ink_teach_nothing():
    rest, (one, other) = very_fast(BAZLUD, SAI)
    ink = other.ink.copy()
    ink[4, 0] = not ink[4, 0]  # another V
    letters, report = df.learn([*rest, one, df.Line(ink, SPEED, "another V", False, SAI)], size=12)
    assert not set("Vy") & set(letters)
    assert all("the letter 'V' has 2 inks" in outcome for _, outcome in report[len(rest):])


def test_another_line_with_one_text_on_two_items_teaches_nothing():
    """A changed stat's total is no fixed text, though its line may name its item."""
    letters, _ = df.learn(lines(("+12", False, BAZLUD), ("+12", False, SAI)), size=12)
    assert not set("+12") & set(letters)


def test_a_speed_that_the_letters_known_leave_open_teaches_nothing():
    """The text is typed in a committed line, but its ink has to rule out the other four with the letters known, too."""
    ink = df.ink_of(LINES / FAST)
    typed = [df.Line(ink, ("Fast",), f"typed {n}", False, item) for n, item in enumerate((BAZLUD, SAI))]
    assert not set("Fast") & set(df.learn(typed, size=12)[0])  # "Slow" has four letters too
    letters, _ = df.learn(speed_lines(), size=12)
    known = {c: np.array([[p == "#" for p in row] for row in letters[c]["rows"]], bool) for c in "Sl"}  # these rule out "Slow"
    assert df._one_speed(typed[0], {}) is None and df._one_speed(typed[0], known) == "Fast"
    assert set(df.learn(typed, known, size=12)[0]) == {" ", *"SlFast"}


def test_the_order_of_the_lines_changes_nothing():
    shown = {}
    for line in speed_lines():  # two lines of each text, which teach the same letters sooner
        shown.setdefault(line.candidates, []).append(line)
    given = [line for alike in shown.values() for line in (alike if alike[0].candidates == SPEED else alike[:2])]
    letters, report = df.learn(given, size=12)
    assert set(letters) == LEARNED
    for seed in range(4):
        order = np.random.default_rng(seed).permutation(len(given))
        again, said = df.learn([given[i] for i in order], size=12)
        assert again == letters and said == [report[i] for i in order], seed


BAR, STROKE = np.zeros((d.HEIGHT, 4), bool), np.zeros((d.HEIGHT, 1), bool)
BAR[2:9] = [[True, r % 2 == 0, r % 3 == 0, True] for r in range(7)]
STROKE[2:9] = True


def pieces(*inks):
    """These pieces of ink, two columns apart."""
    gap = np.zeros((d.HEIGHT, 2), bool)
    return np.hstack([part for ink in inks for part in (ink, gap)][:-1])


def test_a_wrongly_labelled_line_never_makes_a_right_one_read_wrongly():
    """Both digits here are made up: the true 8 is BAR, and the true 9 is two strokes. A line that shows "+891" but is labelled "+81" fits
    one way, with the 9 inside its 8, and is taken. "+8992" fits its true way, and one with that 8 and a 9 of one stroke. The true way
    contradicts the wrong line, but its 8 is the narrower one: a letter that swallowed its neighbour never rules it out."""
    plus, one, two = SHAPES["+"], SHAPES["1"], SHAPES["2"]
    known = {"+": plus, "1": one, "2": two}
    wrong = df.Line(pieces(plus, BAR, STROKE, STROKE, one), ("+81",), "labelled wrongly")
    right = df.Line(pieces(plus, BAR, STROKE, STROKE, STROKE, STROKE, two), ("+8992",), "labelled rightly")
    for given in ([wrong, right], [right, wrong]):
        letters, report = df.learn(given, known, size=12)
        assert dict(report) == {"labelled wrongly": "taken: +81", "labelled rightly": "several fit"}
        assert not {"8", "9"} & set(letters)


def test_a_taken_line_with_a_second_unknown_letter_rules_nothing_out():
    """Its label is not checked by the rest of its letters, so where its letters begin and end is not sure enough."""
    (fast,) = [line for line in speed_lines() if line.ink.shape == df.ink_of(LINES / FAST).shape and line.candidates == SPEED]
    letters, _ = df.learn(speed_lines(), size=12)
    known = {c: np.array([[p == "#" for p in row] for row in entry["rows"]], bool) for c, entry in letters.items() if c not in " F"}
    placed = df._settle(fast, known, size=12)
    assert set(df._held({0: placed}, [fast], known, set())) == {"F"}
    del known["s"]
    assert df._held({0: placed}, [fast], known, set()) == {}


def test_two_lines_that_each_fit_one_way_and_disagree_stay_a_named_clash():
    given = speed_lines()
    fast = df.ink_of(LINES / FAST).copy()
    fast[4, 1] = not fast[4, 1]  # another F in a line that also fits one way
    given.append(df.Line(fast, ("Fast",), "another F"))
    with pytest.raises(df.Clash, match="the letter 'F' has 2 inks.*another F"):
        df.learn(given, size=12)


def test_bold14_s_learning_is_unchanged_by_the_size():
    assert df.SPACE[14] == df.DEFAULT_SPACE == 4 and df.HEIGHTS[14] == d.NAME_HEIGHT


# --- which boxes are used (the spec's "Which boxes are used") ----------------------------------------------------------------


def boxes(pixels):
    areas = {}
    analyse(pixels, [d.EXTENSION], areas=areas, font_set="windows")
    return d.value_boxes(pixels, areas, "windows")


def test_a_box_at_the_frame_s_edge_is_used_when_its_last_line_shows_and_no_value_touches_the_edge():
    crop = next(c for c in CROPS if c["shows"] == "Bone Helm")
    part = pictures.read(str(BOXES / crop["file"]))
    part = np.where((part == 0).all(axis=-1)[..., None], np.array([80, 40, 40], np.uint8), part)  # the box's own tint
    pixels = np.zeros((300 + part.shape[0] - 2, 600, 3), np.uint8)  # the box's bottom 2 rows below the frame's
    pixels[300:300 + part.shape[0] - 2, 100:100 + part.shape[1]] = part[:-2]
    box, = boxes(pixels)
    assert d._box_touches_edge(pixels, box.at[0], box.at[1])
    assert not box.skipped and [one.texts for one in box.lines][0] == ("Hat",)
    cut = pixels[:-8]  # the last line, Remaining Enhancements, no longer shows
    box, = boxes(cut)
    assert box.skipped == "the box is at the frame's edge, and its last line does not show" and not box.lines


def test_a_value_touching_the_frame_s_edge_is_found():
    picture = np.zeros((50, 40, 3), np.uint8)
    one = d.ValueLine("STR", np.ones((d.HEIGHT, 3), bool), False, at=(37, 0))
    assert d._ink_touches_edge(picture, 0, 0, one)
    assert not d._ink_touches_edge(picture, 0, 0, d.ValueLine("STR", np.ones((d.HEIGHT, 3), bool), False, at=(30, 0)))


# --- the command (criterion 1) ---------------------------------------------------------------------------------------------------


@pytest.fixture
def templates(tmp_path, monkeypatch):
    folder = tmp_path / "templates"
    shutil.copytree(glyphs.TEMPLATES, folder, ignore=shutil.ignore_patterns("*.png"))
    (folder / "windows" / "bold12.json").unlink(missing_ok=True)
    monkeypatch.setattr(glyphs, "TEMPLATES", folder)
    glyphs.clear_caches()
    yield folder
    glyphs.clear_caches()


def run(*argv):
    parser = argparse.ArgumentParser()
    df._arguments(parser)
    return df._run(parser.parse_args(argv))


def test_a_dry_run_over_a_picture_says_what_each_line_teaches_and_writes_nothing(templates, tmp_path, capsys):
    crop = next(c for c in CROPS if c["shows"] == "Magical Destruction Bow")
    picture = tmp_path / "bow.png"
    pictures.write(picture, frame(crop))
    assert run("--letters", "bold12", "--font-set", "windows", "--dry-run", str(picture)) == 0
    assert not (templates / "windows" / "bold12.json").exists()
    out = capsys.readouterr().out
    assert f"letters: {len(LEARNED) - 2}" in out and "(Magical Destruction Bow) Type: taken: Bow" in out
    assert "(Magical Destruction Bow) Knockback Chance: no label for Knockback Chance" in out


def test_the_command_writes_the_overlay_with_every_letter_not_learned_left_out(templates, capsys):
    assert run("--letters", "bold12", "--font-set", "windows") == 0
    overlay = json.loads((templates / "windows" / "bold12.json").read_text(encoding="utf-8"))
    assert set(overlay["letters"]) == LEARNED


# --- samples kept in play (criterion 12) -------------------------------------------------------------------------------------

WINDOW = frame_with("level-41").window


def engine(tmp_path, font_set="windows"):
    return leafpeek.Engine(frames=leafpeek.Replay("unused"), font_set=font_set, keep_samples=tmp_path / "samples")


def kept(tmp_path):
    return sorted((tmp_path / "samples" / "bold12").glob("*.json"), key=lambda p: int(p.stem))


def step(running, time, pixels):
    running.process(Observation(time, WINDOW, pixels, None))
    running._value_samples.wait()


def unread_sai() -> np.ndarray:
    """The Sai's description with its Attack Speed's first columns gone, so that it is not read in full."""
    pixels = frame(next(c for c in CROPS if c["shows"] == "Sai"))
    (x, y), = d._dot().places(pixels)
    box = pixels[y - d.DOT_AT[1]:, x - d.DOT_AT[0]:]
    left, top = next(line.at for line in d.value_lines(box) if line.label == "Attack Speed")
    box[top:top + d.HEIGHT, left:left + 2] = 0
    return pixels


def test_an_unread_description_keeps_its_labelled_value_lines_once(tmp_path, windows):
    # Its name and its Type's word made unreadable (the windows letters read both): then no Type and no unchanged stat labels itself
    shoes = frame(next(c for c in CROPS if c["shows"] == "Black Red-Lined Shoes"))
    (x, y), = d._dot().places(shoes)
    name = shoes[y - d.DOT_AT[1]:y - d.DOT_AT[1] + d.NAME_HEIGHT, x - d.DOT_AT[0] + d.NAME:x - d.DOT_AT[0] + d.WIDTH]
    end = int(np.flatnonzero(d._is(name, d.WHITE, d.ORANGE).any(axis=0))[-1]) + 1
    name[:, end - 8:end] = 0
    box = shoes[y - d.DOT_AT[1]:, x - d.DOT_AT[0]:]
    left, top = next(line.at for line in d.value_lines(box) if line.label == "Type")
    box[top:top + d.HEIGHT, left:left + 2] = 0
    sai = unread_sai()
    running = engine(tmp_path)
    step(running, 0.0, shoes)
    assert kept(tmp_path) == []  # nothing on it labels itself
    step(running, 0.125, sai)
    found = [json.loads(p.read_text(encoding="utf-8")) for p in kept(tmp_path)]
    assert [(f["label"], f["texts"], f["table"], f["item"]) for f in found] == [
        ("Type", ["Dagger"], True, [1332016]), ("Attack Speed", sorted(d.SPEEDS), False, [1332016]),
        ("Weapon Attack", ["+66"], False, [])]
    for path in kept(tmp_path):
        picture = pictures.read(str(path.with_suffix(".png")))
        assert picture.shape[0] == d.HEIGHT and {tuple(p) for p in picture.reshape(-1, 3).tolist()} == {(0, 0, 0), (255, 255, 255)}
    step(running, 0.25, sai)
    assert len(kept(tmp_path)) == 3  # the same lines again keep nothing more
    lines_kept = df.kept_value_samples(tmp_path / "samples" / "bold12")
    assert [line.candidates for line in lines_kept] == [("Dagger",), SPEED, ("+66",)]


def test_a_description_read_in_full_and_the_shared_set_keep_none(tmp_path):
    helm = frame(next(c for c in CROPS if c["shows"] == "Bone Helm"))
    step(engine(tmp_path), 0.0, helm)
    assert kept(tmp_path) == []
    calaf = frame(next(c for c in CROPS if c["shows"] == "Blue Calaf (F)"))
    step(engine(tmp_path, "crossover"), 0.0, calaf)
    assert kept(tmp_path) == []


def test_a_failure_to_keep_value_samples_is_said_once_and_never_stops_the_name_samples(tmp_path, monkeypatch, caplog):
    running = engine(tmp_path)
    calls = []
    monkeypatch.setattr(running._value_samples, "keep", lambda *a: (_ for _ in ()).throw(OSError("full disk")))
    monkeypatch.setattr(running._samples, "keep", lambda *a: calls.append(1))
    calaf = frame(next(c for c in CROPS if c["shows"] == "Blue Calaf (F)"))
    for i in range(3):
        running.process(Observation(i * 0.125, WINDOW, calaf, None))
    assert len(calls) == 3
    assert caplog.text.count("the stat values' letters could not be kept") == 1 and "bold12" in caplog.text


@pytest.mark.parametrize("how", BLOCKED)
def test_value_samples_in_a_folder_that_cannot_be_written_are_tried_once_and_said_once(tmp_path, monkeypatch, caplog, request, how, windows):
    """As for the name samples (test_samples.py): after the first write that fails, no thread is started for later frames."""
    blocked_samples_folder(tmp_path, how, request)
    started = counted_threads(monkeypatch)
    running = engine(tmp_path)
    sai = unread_sai()
    for i in range(4):
        step(running, i * 0.125, sai)
    running._samples.wait()
    assert started.count(running._value_samples) == 1
    assert caplog.text.count("the stat values' letters could not be kept") == 1 and "no more are tried" in caplog.text
    assert not (tmp_path / "samples" / "bold12").exists()


def value_samples(folder):
    """A samples/bold12 folder with one kept sample: the committed "+49" line, labelled as LeafPeek keeps it (with an item
    number of its own, so that it is not merged with the committed line)."""
    folder.mkdir(parents=True)
    pictures.write(folder / "1.png", pictures.read(str(LINES / "08.png")))
    (folder / "1.json").write_text(json.dumps({"label": "Weapon Def.", "texts": ["+49"], "table": False, "item": [1],
                                               "time": "2026-12-16T00:00:00", "key": "k"}), encoding="utf-8", newline="\n")
    return folder


def test_an_empty_or_missing_samples_folder_is_noted_and_the_other_sources_are_read(tmp_path):
    """The documented command names samples/bold12 first; it is missing until LeafPeek keeps a sample, and empty after the
    owner deletes those that clash. Neither stops the run: it is noted, and the next source is read."""
    empty = tmp_path / "emptied" / "samples" / "bold12"
    empty.mkdir(parents=True)
    not_made = tmp_path / "fresh" / "samples" / "bold12"
    good = value_samples(tmp_path / "kept" / "samples" / "bold12")
    found, said = df.value_lines_from([str(empty), str(not_made), str(good)], "windows")
    assert any(line.label == f"sample {good / '1'} (Weapon Def.)" for line in found)
    notes = dict(said)
    assert "holds nothing that can be read" in notes[str(empty)]
    assert "LeafPeek has kept no samples of these letters yet" in notes[str(not_made)]


def test_when_every_bold12_source_gives_nothing_the_run_stops_with_each_reason(tmp_path):
    empty = tmp_path / "emptied" / "samples" / "bold12"
    empty.mkdir(parents=True)
    with pytest.raises(SystemExit, match=r"no source gave anything to read \(.*holds nothing.*; .*kept no samples.*\); nothing was written"):
        df.value_lines_from([str(empty), str(tmp_path / "fresh" / "samples" / "bold12")], "windows")


# --- the review's round 1 -------------------------------------------------------------------------------------------------------


def test_a_changed_total_that_is_not_base_plus_change_gets_no_candidate_and_the_others_still_teach():
    (found, _, why), = d.value_labels("Bone Helm", None, [d.ValueLine("Weapon Def.", np.ones((d.HEIGHT, 3), bool), True, 50, -1, total=48)])
    assert found == () and why == "total 48 is not base + change (50 -1)"
    assert texts("Bone Helm", None, d.ValueLine("Weapon Def.", np.ones((d.HEIGHT, 3), bool), True, 50, -1, total=49)) == [("+49",)]
    totals = ["+12", "+34", "+56", "+78", "+90", "+13", "+57", "+92", "+46", "+80"]
    wrong = df.Line(drawn("+35"), (), "drawn +35, base 30 and change +4")  # as value_labels gives it: no candidate
    letters, report = df.learn([*lines(*[(t, False, ()) for t in totals]), wrong], size=12)
    assert set(letters) == set("+0123456789 ")
    assert dict(report)["drawn +35, base 30 and change +4"] == "no label"


def test_a_debug_folder_s_pictures_are_read_though_a_json_lies_beside_each(tmp_path):
    debug = tmp_path / "debug"
    debug.mkdir()
    pictures.write(debug / "20261213-213846-109932-item_not_in_table.png", frame(next(c for c in CROPS if c["shows"] == "Bone Helm")))
    (debug / "20261213-213846-109932-item_not_in_table.json").write_text(
        json.dumps({"at": "2026-12-13T21:38:46-05:00", "size": [2560, 1440], "failed": {"item_not_in_table": "Delicious Snow..."}}),
        encoding="utf-8", newline="\n")
    assert not df.is_value_samples(debug)
    found, said = df.value_lines_from([str(debug)], "windows")
    assert not any("unreadable" in why for _, why in said)
    # its lines are the committed ones (kept once); its Remaining Enhancements line, which teaches nothing, says it was read
    assert any(label.startswith("debug/") and "(Bone Helm) Remaining Enhancements" in label for label, _ in said)


def test_a_sample_that_clashes_is_named_by_its_file(templates, tmp_path, capsys):
    folder = tmp_path / "samples" / "bold12"
    folder.mkdir(parents=True)
    pictures.write(folder / "1.png", pictures.read(str(LINES / "08.png")))  # a "+49", kept as if it showed "+94"
    (folder / "1.json").write_text(json.dumps({"label": "Weapon Def.", "texts": ["+94"], "table": False, "item": [],
                                               "time": "2026-12-16T00:00:00", "key": "k"}), encoding="utf-8", newline="\n")
    assert df.is_value_samples(folder)
    assert run("--letters", "bold12", "--font-set", "windows", "--dry-run", str(folder)) == 1
    out = capsys.readouterr().out
    assert "nothing was written" in out and f"sample {folder / '1'} (Weapon Def.)" in out
    assert "deleting its .png and .json" in out


def test_a_description_read_in_full_on_windows_gets_the_market_analyzer_s_verdict(windows):
    """Those that read in full without a (+N) are clean, with as many slots as the table's: each gets the clean verdict. Each
    scrolled piece among them is priced once the prices of its scrolls and of a clean one are known."""
    from leafpeek.plugins.market_analyzer import verdict
    from leafpeek.plugins.market_analyzer.prices import MarketValue

    scrolled = []
    for crop in CROPS:
        for found in read(crop):
            if found.equipment is None:
                continue
            got = found.equipment

            def judge(price):
                return verdict.judge(found.name, found.gender, got.type, found.improved, [(s.name, s.total, s.added) for s in got.stats],
                                     got.enhancements, None, lambda name: price, lambda name: price, -10, 10)
            if found.improved:
                assert isinstance(judge(None), verdict.Missing) and isinstance(judge(MarketValue(1000, "sold")), verdict.Priced), found.name
                scrolled.append(found.name)
            else:
                assert isinstance(judge(None), verdict.Clean), found.name
    assert sorted(scrolled) == ["Ascetic Path", "Bazlud", "Bazlud", "Blue Avenger", "Cat's Eye", "Gold Arbion", "Maroon Jangoon Shoes"]
