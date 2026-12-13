"""Reading the EXP, meso and item messages, on made pictures."""

from __future__ import annotations

import numpy as np
import pytest

from leafpeek.builtin.gain_messages import EXTENSION, GainLine, GainLines, GainMessages, font
from leafpeek.engine.analysis import analyse
from leafpeek.extend import PanelPlace
from test_status_bar import frame_with

AREA = GainMessages.areas["lines"]
YELLOW, WHITE = (32, 255, 255), (255, 255, 255)


def background(kind, seed=1):
    shape = (AREA.height, AREA.width, 3)
    rng = np.random.default_rng(seed)
    if kind == "noisy":  # like rock: patches of brown and dark with some grain
        patches = rng.integers(0, 2, (AREA.height // 8 + 1, AREA.width // 8 + 1)).repeat(8, 0).repeat(8, 1)[:AREA.height, :AREA.width]
        return np.clip(np.where(patches[..., None], (20, 110, 190), (10, 15, 20)) + rng.integers(-12, 13, shape), 0, 255).astype(np.uint8)
    return np.full(shape, {"dark": 8, "grey": 120, "bright": 200}[kind], np.uint8)


def write(picture, slot, text, colour=YELLOW, strength=1.0):
    """Draws a line as the game does: blended ink with a black shadow one pixel down and right. Slot 0 is the newest line. A line
    wider than the area is drawn on a wider strip, ending where the area ends, and only the area's part is kept."""
    picture = picture.astype(float)
    top = AREA.height - 12 - 14 * slot
    wide = max(AREA.width, font().advance(text))
    ink = font().draw(text, width=wide, start=wide - font().advance(text))[:, wide - AREA.width:]
    shadow = np.zeros((12, AREA.width), bool)
    shadow[1:, 1:] = ink[:, :-1]
    shadow[:11] &= ~ink
    rows = picture[top:top + 12]
    rows[shadow] *= 1 - strength
    rows[:11][ink] = np.array(colour) * strength + rows[:11][ink] * (1 - strength)
    return np.round(picture).astype(np.uint8)


def read(picture):
    return GainLines().read(picture)["gain_lines"].value


MESSAGES = [("You received EXP (+11)", GainLine("exp", 11)), ("Bonus EXP for PARTY (+3)", GainLine("party_exp", 3)),
            ("You have gained mesos (+1380)", GainLine("mesos", 1380)), ("You received EXP (+20476)", GainLine("exp", 20476)),
            ("Orange Potion x1 earned. (Use)", GainLine("item", 1, "Orange Potion", "Use")),
            ("Horny Mushroo... x12 earned. (Etc)", GainLine("item", 12, "Horny Mushroo...", "Etc"))]


@pytest.mark.parametrize("text, expected", MESSAGES)
@pytest.mark.parametrize("behind", ["dark", "grey", "noisy"])
@pytest.mark.parametrize("colour", [YELLOW, WHITE])
def test_a_fresh_message_is_read_on_any_background(text, expected, behind, colour):
    line = read(write(background(behind), 0, text, colour, 0.97))[0]
    assert line and (line.kind, line.amount, line.item, line.category) == (expected.kind, expected.amount, expected.item, expected.category)
    assert line.strength == pytest.approx(0.97, abs=0.06)


@pytest.mark.parametrize("behind", ["dark", "grey", "bright", "noisy"])
def test_a_faded_number_is_never_read_wrongly(behind):
    right = 0
    for seed in range(40):
        amount = int(np.random.default_rng(seed).integers(1, 99_999))
        strength = 0.35 + seed % 7 * 0.1
        line = read(write(background(behind, seed), 1, f"You received EXP (+{amount})", YELLOW, strength))[1]
        assert line is None or line.amount == amount
        right += line is not None
    assert behind == "bright" or right >= 25


def test_lines_are_listed_newest_first():
    picture = background("dark")
    for slot, (text, _) in enumerate(MESSAGES[:4]):
        picture = write(picture, slot, text, strength=1 - slot * 0.1)
    assert [line and line.amount for line in read(picture)] == [11, 3, 1380, 20476, None, None]


@pytest.mark.parametrize("behind", ["dark", "grey", "bright", "noisy"])
def test_nothing_is_read_where_there_is_no_message(behind):
    assert read(background(behind)) == (None,) * 6


def test_the_messages_need_the_status_bar():
    frame = frame_with("level-41").pixels
    assert isinstance(GainMessages().locate(frame), PanelPlace)
    assert analyse(frame, [EXTENSION])["gain_lines"].value == (None,) * 6
    assert analyse(frame[:700], [EXTENSION])["gain_lines"].reason == "no_status_bar"


def test_a_3_that_the_background_nearly_makes_an_8_is_not_guessed():
    three, eight = (write(background("dark"), 0, f"You received EXP (+{n})") for n in (3, 8))
    places = np.argwhere((eight[..., 1] > 200) & (three[..., 1] < 200))
    for y, x in places[:-1]:
        three[y, x] = YELLOW
    assert read(three)[0] is None


@pytest.mark.parametrize("frame, picture", [((1366, 768), (1366, 768)), ((1280, 720), (960, 720)), ((1280, 720), (1152, 720)), ((1800, 1168), (1800, 1012))])
def test_the_messages_are_found_in_a_picture_with_black_bars(frame, picture):
    pixels = np.zeros((frame[1], frame[0], 3), np.uint8)
    left, top = (frame[0] - picture[0]) // 2, (frame[1] - picture[1]) // 2
    pixels[top:top + picture[1], left:left + picture[0]] = frame_with("level-41", *picture).pixels
    x, y = left + picture[0] - 6 - AREA.width, top + picture[1] - 24 + AREA.y
    pixels[y:y + AREA.height, x:x + AREA.width] = write(pixels[y:y + AREA.height, x:x + AREA.width], 0, "You received EXP (+45)")
    assert analyse(pixels, [EXTENSION])["gain_lines"].value[0] == GainLine("exp", 45)


def test_a_black_bar_at_the_bottom_is_not_a_doubled_interface():
    pixels = np.zeros((1600, 1920, 3), np.uint8)
    pixels[260:1340] = frame_with("level-41", 1920, 1080).pixels
    assert analyse(pixels, [EXTENSION])["gain_lines"].value == (None,) * 6


def unread(picture):
    return GainLines().read(picture)["gain_unread"].value


@pytest.mark.parametrize("behind", ["dark", "grey", "noisy"])
@pytest.mark.parametrize("colour", [YELLOW, WHITE])
def test_a_fresh_line_of_another_kind_is_told_as_unread(behind, colour):
    picture = write(write(background(behind), 0, "You received EXP (+11)", colour, 0.97), 1, "Your pet earned a reward. (Etc)", colour, 0.97)
    found = read(picture)
    assert found[0] and found[0].amount == 11 and found[1] is None and unread(picture) == (1,)


@pytest.mark.parametrize("text, expected", MESSAGES)
@pytest.mark.parametrize("behind", ["dark", "grey", "noisy", "bright"])
def test_a_fresh_line_is_read_or_told_as_unread_and_a_faded_or_absent_one_is_neither(text, expected, behind):
    picture = write(background(behind), 0, text, YELLOW, 0.97)
    assert unread(picture) == (() if read(picture)[0] else (0,))
    assert unread(write(background(behind), 0, "Your pet earned a reward. (Etc)", YELLOW, 0.6)) == ()
    assert unread(background(behind)) == ()


@pytest.mark.parametrize("shown, category", [("Blue One-lined T-Shirt", "Equip"), ("Pig Il...", "Equip"), ("Return Scroll to El Nath", "Use"),
                                             ("Iron Hog's Tooth", "Etc"), ("Orange Potion", "Use")])
def test_a_name_whose_l_could_be_a_capital_i_is_read_as_the_table_has_it(shown, category):
    """The letters cannot tell a capital I from an l, so each l is tried both ways and the reading in the table is kept."""
    picture = write(background("dark"), 0, f"{shown.replace('I', 'l')} x1 earned. ({category})", YELLOW, 0.97)
    line = read(picture)[0]
    assert line and (line.item, line.category) == (shown, category)


def test_a_name_the_table_has_with_either_letter_is_not_read(monkeypatch):
    from leafpeek.builtin import gain_messages
    monkeypatch.setattr(gain_messages.items, "known", lambda shown, category=None: shown in ("Vl Hat", "VI Hat"))
    assert gain_messages.item_name("Vl Hat", "Equip") is None


def test_a_name_not_in_the_table_keeps_the_usual_guess_so_it_is_told_as_unknown():
    from leafpeek.builtin.gain_messages import item_name
    assert item_name("Blue lnky Shirt", "Equip") == "Blue Inky Shirt"


LONG_END = " Potion x1 earned. (Use)"


def _item_lines():
    """Item lines of every advance the search reaches, with their name's first word made longer by e's and i's."""
    for ees in range(70):
        for eyes in range(7):
            yield "Orange" + "e" * ees + "i" * eyes + LONG_END


def _long_lines():
    """Item lines wider than the area, each with the area's left edge on one blank column of the space after "Orange", the line
    ending where the area ends: {blank offset: text}. The words after the space are made longer to bring it to the edge."""
    found = {}
    for ees in range(70):
        for eyes in range(7):
            text = "Orange Potion" + "e" * ees + "i" * eyes + " x1 earned. (Use)"
            empty = ~font().draw(text, width=font().advance(text), start=0).any(axis=0)
            first = last = font().advance("Orange")  # where the space's pen begins, a blank column
            while empty[first - 1]:
                first -= 1
            while empty[last + 1]:
                last += 1
            edge = font().advance(text) - AREA.width  # the area's left edge, in the drawing's columns
            if first <= edge <= last:
                found.setdefault(edge - first, text)
    return found


def test_an_item_line_cut_off_at_a_word_space_by_the_area_s_edge_is_not_read():
    """Criterion 8. Before, the words right of the space were read as the whole name ("Potion")."""
    found = _long_lines()
    assert sorted(found) == [0, 1, 2, 3, 4], sorted(found)  # every blank column was found, so the test cannot pass by finding none
    for offset, text in found.items():
        assert read(write(background("dark"), 0, text, YELLOW, 0.97))[0] is None, offset


@pytest.mark.parametrize("first_ink, readable", [(7, False), (8, True), (60, True)])
def test_an_item_line_is_read_only_with_8_empty_columns_before_it_in_the_area(first_ink, readable):
    """The line's first ink (a position is always a first-ink column here) at area column 8 or later leaves 8 empty columns
    before it inside the area: the line begins there. At 7, it could go on left of the area."""
    text = next(text for text in _item_lines() if AREA.width - font().advance(text) + font().glyphs["O"].before == first_ink)
    line = read(write(background("dark"), 0, text, YELLOW, 0.97))[0]
    assert (line is not None and line.item == text[:-len(" x1 earned. (Use)")]) is readable
