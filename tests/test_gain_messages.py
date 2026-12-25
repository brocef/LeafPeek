"""Reading the EXP, meso and item messages, on made pictures."""

from __future__ import annotations

import contextlib
import itertools

import numpy as np
import pytest

from leafpeek import extend
from leafpeek.builtin import gain_messages
from leafpeek.builtin.gain_messages import CATEGORIES, EXTENSION, LINES, GainLine, GainLines, GainMessages, font
from leafpeek.engine.analysis import _halved, analyse
from leafpeek.extend import PanelPlace
from leafpeek.tables import items
from chrome_like import LINED_UP, chrome_like, starts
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


@pytest.mark.parametrize("light", [230, 255])
def test_an_item_line_whose_last_bracket_is_on_something_bright_is_read(light):
    """The bracket then looks stronger than the line, and has too much blue for yellow ink of that strength. Only one of the lower strengths fits it and the line."""
    picture = background("dark")
    picture[AREA.height - 12:, AREA.width - font().advance(")"):] = light
    line = read(write(picture, 0, "Orange Potion x1 earned. (Use)", YELLOW, 0.9))[0]
    assert line and (line.kind, line.amount, line.item, line.category) == ("item", 1, "Orange Potion", "Use")
    assert line.strength == pytest.approx(0.9, abs=0.01)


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


@pytest.mark.parametrize("shown, category", [("Blue One-lined T-Shirt", "Equip"), ("Pig Illustrated", "Equip"), ("Return Scroll to El Nath", "Use"),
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


# Browser pictures (the 2026-12-18 work item on gain messages from a browser's pictures). A made area is drawn at double size,
# sent through `chrome_like`, with some noise as a margin, and halved as the engine halves a doubled interface.

@contextlib.contextmanager
def from_a_browser():
    token = extend._BROWSER.set(True)
    try:
        yield
    finally:
        extend._BROWSER.reset(token)


def browser_area(picture, start=LINED_UP):
    doubled = np.repeat(np.repeat(picture, 2, axis=0), 2, axis=1)
    return _halved(chrome_like(doubled, *start, noise=1.0), 0, 0)


def read_browser(picture, start=LINED_UP):
    with from_a_browser():
        return GainLines().read(browser_area(picture, start))


def lines_browser(picture, start=LINED_UP):
    return read_browser(picture, start)["gain_lines"].value


PHRASES = MESSAGES[:4]


@pytest.mark.parametrize("text, expected", PHRASES)
@pytest.mark.parametrize("behind", ["dark", "grey", "noisy"])
@pytest.mark.parametrize("colour", [YELLOW, WHITE])
@pytest.mark.parametrize("strength", [1.0, 0.8, 0.6])
def test_a_message_in_a_browser_s_picture_is_read(text, expected, behind, colour, strength):
    line = lines_browser(write(background(behind), 0, text, colour, strength))[0]
    assert line and (line.kind, line.amount) == (expected.kind, expected.amount)


# Where the picture is a row or a column off the colour blocks, part of the ink's colour falls in the ground's blocks, and fewer messages are
# read. The numbers for those starts are a little under what was measured on 2026-12-19 (work item
# 2026-12-19-the-tests-browser-pictures-take-a-block-s-colour-from-both-columns-but-chrome-takes-it-from-the-left-one).

@pytest.mark.parametrize("start, least", [((1, 0), 57), ((0, 1), 50), ((1, 1), 49)], ids=["row-off", "column-off", "both-off"])
def test_the_same_messages_off_the_colour_blocks_are_read_right_or_not_at_all(start, least):
    """The 72 messages of the test above; 60, 53 and 52 were read. Most of the others are at strength 0.6."""
    right = 0
    for (text, expected), behind, colour, strength in itertools.product(PHRASES, ["dark", "grey", "noisy"], [YELLOW, WHITE], [1.0, 0.8, 0.6]):
        line = lines_browser(write(background(behind), 0, text, colour, strength), start)[0]
        assert line is None or (line.kind, line.amount) == (expected.kind, expected.amount), (text, behind, colour, strength)
        right += line is not None
    assert right >= least


# Of 40 numbers on each ground; "bright" has no number. Measured on 2026-12-19: 16, 22, 22; 16, 20, 22; and 10, 19, 14.
FADED = {(0, 0): {"dark": 20, "grey": 20, "noisy": 20}, (1, 0): {"dark": 14, "grey": 20, "noisy": 20},
         (0, 1): {"dark": 14, "grey": 18, "noisy": 20}, (1, 1): {"dark": 8, "grey": 17, "noisy": 12}}


@starts
@pytest.mark.parametrize("behind", ["dark", "grey", "bright", "noisy"])
def test_a_faded_number_in_a_browser_s_picture_is_never_read_wrongly(behind, start):
    right = 0
    for seed in range(40):
        amount = int(np.random.default_rng(seed).integers(1, 99_999))
        strength = 0.35 + seed % 7 * 0.1
        line = lines_browser(write(background(behind, seed), 1, f"You received EXP (+{amount})", YELLOW, strength), start=start)[1]
        assert line is None or line.amount == amount
        right += line is not None
    assert right >= FADED[start].get(behind, 0)  # lined up, 22 of the 40 are read on noisy ground (2026-12-18); the game's own capture reads 25 or more


@starts
def test_a_3_that_the_background_nearly_makes_an_8_is_not_guessed_in_a_browser_s_picture(start):
    three, eight = (write(background("dark"), 0, f"You received EXP (+{n})") for n in (3, 8))
    places = np.argwhere((eight[..., 1] > 200) & (three[..., 1] < 200))
    for y, x in places[:-1]:
        three[y, x] = YELLOW
    line = lines_browser(three, start=start)[0]
    assert line is None or line.amount == 3


def test_outside_a_browser_ink_is_still_the_exact_colour():
    pixels = np.random.default_rng(3).integers(0, 256, (40, 40, 3)).astype(float)
    colour = np.array(YELLOW, float)
    exact = ((pixels >= 0.8 * colour - 8) & (pixels <= 0.8 * colour + 0.2 * 255 + 8)).all(axis=-1)
    assert (gain_messages._in_range(pixels, colour, 0.8) == exact).all()


@starts
def test_a_fresh_line_of_another_kind_in_a_browser_s_picture_is_told_as_unread(start):
    told = []
    for behind, colour in itertools.product(["dark", "grey", "noisy"], [YELLOW, WHITE]):
        picture = write(write(background(behind), 0, "You received EXP (+11)", colour, 0.97), 1, "Your pet earned a reward. (Etc)", colour, 0.97)
        found = read_browser(picture, start)
        assert found["gain_lines"].value[0].amount == 11 and found["gain_lines"].value[1] is None
        told.append(found["gain_unread"].value)
    assert set(told) <= {(1,), ()}
    assert told.count((1,)) >= (2 if start == (1, 1) else 6)  # both a row and a column off, 3 of the 6 are told (2026-12-19)


SKY = (235, 240, 225)  # pale sky, as behind the names in the measured pictures: bright, with no shadow


def sky_behind(picture, slot, columns):
    """Pale sky over these columns of a line's rows, before the line is written on it."""
    picture = picture.copy()
    top = AREA.height - 12 - 14 * slot
    picture[top - 2:top + 13, columns] = SKY
    return picture


@starts
@pytest.mark.parametrize("text, name, count, category", [
    ("Orange Potion x1 earned. (Use)", "Orange Potion", 1, "Use"),
    ("Horny Mushroo... x12 earned. (Etc)", "Horny Mushroo...", 12, "Etc"),
    ("Red Potion x100 earned. (Use)", "Red Potion", 100, "Use")])
@pytest.mark.parametrize("sky", [False, True])
def test_an_item_in_a_browser_s_picture_is_read_by_drawing_its_name(text, name, count, category, sky, start):
    picture = background("dark")
    if sky:
        picture = sky_behind(picture, 0, slice(0, AREA.width - font().advance(" x1 earned. (Etc)")))
    line = lines_browser(write(picture, 0, text, WHITE, 0.95), start=start)[0]
    if sky and line is None and count == 12:  # over sky, 12 leads by fewer than LEAD pixels (code review of round 2): unread, never wrong
        return
    assert line and (line.kind, line.item, line.amount, line.category, line.drawn) == ("item", name, count, category, True)


@starts
def test_an_item_s_count_hidden_by_something_bright_is_not_read(start):
    picture = write(background("dark"), 0, "Orange Potion x12 earned. (Use)", WHITE, 0.95)
    end = AREA.width - font().advance(" earned. (Use)")
    picture[AREA.height - 13:AREA.height, end - font().advance(" x12"):end] = SKY
    assert lines_browser(picture, start=start)[0] is None


def item_lines(texts, behind="dark", seed=1, browser=True, start=LINED_UP):
    """Each text as an item line, six to a picture, read from a browser's picture (or, without `browser`, from the made picture
    itself as a browser's): the lines read, in the order of the texts."""
    found = []
    for first in range(0, len(texts), LINES):
        picture = background("dark" if behind == "sky" else behind, seed + first)
        if behind == "sky":
            picture[:, :AREA.width - font().advance(" x1 earned. (Etc)") - 30] = SKY
        for slot, text in enumerate(texts[first:first + LINES]):
            picture = write(picture, slot, text.replace("I", "l"), WHITE, 0.95)  # the letters draw a capital I as an l
        if browser:
            found += lines_browser(picture, start)[:len(texts) - first]
        else:
            with from_a_browser():
                found += GainLines().read(picture)["gain_lines"].value[:len(texts) - first]
    return found


@contextlib.contextmanager
def letters(font_set):
    token = extend._FONT_SET.set(font_set)
    try:
        yield
    finally:
        extend._FONT_SET.reset(token)


@starts
@pytest.mark.parametrize("font_set", ["crossover", "windows"])
def test_every_count_from_1_to_999_is_read_on_dark_ground(font_set, start):
    """Code review of round 1, A and B: a drawn 3 also fits an 8, and a 0 a 3, so the count is the one that differs least."""
    with letters(font_set):
        lines = item_lines([f"Orange Potion x{n} earned. (Use)" for n in range(1, 1000)], start=start)
    assert [line and (line.item, line.amount) for line in lines] == [("Orange Potion", n) for n in range(1, 1000)]


@starts
@pytest.mark.parametrize("behind", ["dark", "grey"])
@pytest.mark.parametrize("shown, other", [(32, 82), (380, 880)])
def test_a_count_that_bright_ground_takes_most_of_the_way_to_another_is_not_read_as_it(behind, shown, other, start):
    """Code review of round 2: ground that brings 4 of the 5 pixels an 8 has and a 3 lacks, with their shadow, leaves the other count
    only 3 pixels ahead (LEAD)."""
    picture, theirs = (write(background(behind), 0, f"Orange Potion x{n} earned. (Use)", WHITE, 0.95) for n in (shown, other))
    places = np.argwhere((theirs[..., 1] > 200) & (picture[..., 1] < 200))
    for y, x in places[np.random.default_rng(0).permutation(len(places))[:4]]:
        picture[y, x], picture[y + 1, x + 1] = theirs[y, x], theirs[y + 1, x + 1]  # the pixel and its shadow
    line = lines_browser(picture, start=start)[0]
    assert line is None or line.amount == shown


@starts
@pytest.mark.parametrize("behind", ["grey", "noisy", "sky"])
def test_counts_on_other_ground_are_read_and_never_wrongly(behind, start):
    numbers = [*range(1, 1000, 7), 100, 103, 108, 130, 150, 199, 500]
    lines = item_lines([f"Orange Potion x{n} earned. (Use)" for n in numbers], behind, start=start)
    assert all(line is None or (line.item, line.amount) == ("Orange Potion", n) for n, line in zip(numbers, lines))
    assert sum(line is not None for line in lines) >= 0.9 * len(numbers)


@starts
def test_a_count_over_999_is_not_read(start):
    assert item_lines(["Orange Potion x1000 earned. (Use)", "Orange Potion x1234 earned. (Use)"], start=start) == [None, None]


@starts
@pytest.mark.parametrize("hidden", [1, 2, 3])
def test_a_count_between_two_counts_is_not_read(hidden, start):
    """An 8 with some of the pixels that a 3 lacks lost in the dark: as near a 3 as an 8, it is not read as a 3."""
    eight, three = (write(background("dark"), 0, f"Orange Potion x{n} earned. (Use)", WHITE, 0.95) for n in (8, 3))
    for y, x in np.argwhere((eight[..., 1] > 200) & (three[..., 1] < 200))[:hidden]:
        eight[y, x] = 8
    line = lines_browser(eight, start=start)[0]
    assert line is None or line.amount == 8


@starts
def test_a_name_the_table_lacks_is_not_read_in_a_browser_s_picture(start):
    found = read_browser(write(background("dark"), 0, "Orange Pition x1 earned. (Use)", WHITE, 0.95), start=start)
    assert found["gain_lines"].value[0] is None


@pytest.fixture
def table(monkeypatch):
    """A made table of names for one category, with the drawings made from it and dropped again afterwards."""

    def use(names):
        made = {(name, "Equip"): items.Item(name, "Equip", (number,), "", False) for number, name in enumerate(sorted(names), 1)}
        index = items._Index(made, {item.name: (item,) for item in made.values()}, {item.ids[0]: item for item in made.values()},
                             {"Equip": tuple(sorted(names))})
        monkeypatch.setattr(items, "_index", lambda: index)
        gain_messages._names.cache_clear()

    yield use
    gain_messages._names.cache_clear()


@starts
def test_a_name_that_ends_another_is_read_as_the_one_shown(table, start):
    table(["Axe", "Blue Axe"])
    assert lines_browser(write(background("dark"), 0, "Blue Axe x1 earned. (Equip)", WHITE, 0.95), start=start)[0].item == "Blue Axe"
    assert lines_browser(write(background("dark"), 0, "Axe x1 earned. (Equip)", WHITE, 0.95), start=start)[0].item == "Axe"


def blue_axe_with_its_beginning_under_sky():
    """"Blue Axe x1 earned." on pale sky that reaches past the name, with "Blue" then covered by more of the sky."""
    text = "Blue Axe x1 earned. (Equip)"
    start = AREA.width - font().advance(text)
    axe = start + font().advance("Blue ")
    picture = write(sky_behind(background("dark"), 0, slice(0, axe + font().advance("Axe"))), 0, text, WHITE, 0.95)
    top = AREA.height - 12
    picture[top - 2:top + 13, :axe] = SKY
    return picture


@starts
def test_a_longer_name_whose_beginning_is_hidden_does_not_give_the_shorter_one(table, start):
    """"Blue Axe" with "Blue" behind something bright must not be read as "Axe"."""
    table(["Axe", "Blue Axe"])
    assert lines_browser(blue_axe_with_its_beginning_under_sky(), start=start)[0] is None


@starts
def test_without_the_longer_name_the_same_picture_reads_the_shorter_one(table, start):
    """The picture above shows "Axe" plainly: it is the longer name that keeps it from being read."""
    table(["Axe"])
    assert lines_browser(blue_axe_with_its_beginning_under_sky(), start=start)[0].item == "Axe"


# Several forms that fit one line (the 2026-12-18 work item on a name whose own shortened form fits as well)

@starts
@pytest.mark.parametrize("name", ["Blue Seraphis", "Green Seraphis", "Red Seraphis", "White Seraphis", "Summer Capris"])
@pytest.mark.parametrize("behind", ["dark", "grey"])
def test_a_name_whose_own_shortened_form_fits_as_well_is_read_whole(name, behind, start):
    """The dots of "Blue Seraph..." lie inside the "is" of "Blue Seraphis": both fit, and both can only be that item."""
    line = item_lines([f"{name} x1 earned. (Equip)"], behind, start=start)[0]
    assert line and (line.item, line.amount, line.category, line.drawn) == (name, 1, "Equip", True)


@starts
@pytest.mark.parametrize("font_set", ["crossover", "windows"])
def test_a_shortened_name_that_its_own_whole_name_fits_as_well_is_read_whole(font_set, start):
    with letters(font_set):
        line = item_lines(["Battle Crossbo... x1 earned. (Equip)"], start=start)[0]
    assert line and line.item == "Battle Crossbow"


@starts
@pytest.mark.parametrize("name, other", [("Bloody Mantis", "Bloody Mantis Pants"), ("Umber Mantis", "Umber Mantis Pants"), ("Dark Seraphis", "Dark Seraphim")])
def test_a_name_whose_shortened_form_could_be_another_item_is_not_read(name, other, start):
    assert {name, other} <= set(items.names("Equip"))
    assert item_lines([f"{name} x1 earned. (Equip)"], start=start) == [None]


def seraphis_beside_sky():
    """"Blue Seraphis x1 earned." on pale sky that goes on left of it, where a word before it would be hidden."""
    text = "Blue Seraphis x1 earned. (Equip)"
    return write(sky_behind(background("dark"), 0, slice(0, AREA.width - font().advance(" x1 earned. (Equip)"))), 0, text, WHITE, 0.95)


@starts
def test_a_longer_name_hidden_before_any_form_that_fits_leaves_the_line_unread(table, start):
    """No name ends with "Blue Seraphis", but "My Blue Seraph..." ends with its shortened form, and "My" could be hidden."""
    table(["Blue Seraphis", "My Blue Seraphim Hat"])
    assert "My Blue Seraph..." in gain_messages._names("Equip").longer["Blue Seraph..."]
    assert "Blue Seraphis" not in gain_messages._names("Equip").longer
    assert lines_browser(seraphis_beside_sky(), start=start)[0] is None


@starts
def test_without_that_longer_name_the_same_picture_is_read(table, start):
    table(["Blue Seraphis"])
    assert lines_browser(seraphis_beside_sky(), start=start)[0].item == "Blue Seraphis"


@starts
def test_letters_on_pale_sky_do_not_fit_a_name_with_more_ink_where_they_cast_no_shadow(table, start):
    """Pale sky is bright under any drawing: a B's ink over a P is bright there too, and only its missing shadow tells it is not."""
    table(["BBBBBB"])
    shown = "PPPPPP x1 earned. (Equip)"
    picture = sky_behind(background("dark"), 0, slice(0, AREA.width - font().advance(" x1 earned. (Equip)") + 3))
    assert lines_browser(write(picture, 0, shown, WHITE, 0.95), start=start)[0] is None


@starts
@pytest.mark.parametrize("behind", ["dark", "grey"])
def test_a_name_with_less_ink_does_not_fit_letters_with_more(table, behind, start):
    """A P's ink is all bright in a B, so only the B's other letter-like pixels (EXTRA) tell it is not a P."""
    table(["PPPPPP"])
    assert lines_browser(write(background(behind), 0, "BBBBBB x1 earned. (Equip)", WHITE, 0.95), start=start)[0] is None


def yellow_over_sky(behind, amount, start=LINED_UP):
    picture = background(behind)
    picture[AREA.height - 14:AREA.height + 1] = SKY
    return lines_browser(write(picture, 0, f"You received EXP (+{amount})", YELLOW, 0.95), start)[0]


@pytest.mark.parametrize("behind", ["dark", "grey", "noisy"])
@pytest.mark.parametrize("amount", [18, 33, 80])
def test_a_yellow_amount_over_pale_sky_is_read(behind, amount):
    """Pale sky is as bright as yellow ink: its blue tells it from the ink."""
    line = yellow_over_sky(behind, amount)
    assert line and (line.kind, line.amount) == ("exp", amount)


@pytest.mark.parametrize("start, least", [((1, 0), 2), ((0, 1), 0), ((1, 1), 0)], ids=["row-off", "column-off", "both-off"])
def test_a_yellow_amount_over_pale_sky_off_the_colour_blocks_is_read_right_or_not_at_all(start, least):
    """There the sky's blue falls in the ink's blocks: 3 of these 9 were read a row off, and none a column off (2026-12-19)."""
    found = [(amount, yellow_over_sky(behind, amount, start)) for behind in ("dark", "grey", "noisy") for amount in (18, 33, 80)]
    assert all(line is None or (line.kind, line.amount) == ("exp", amount) for amount, line in found)
    assert sum(line is not None for _, line in found) >= least


PART = 600  # names to a test, so that the Equip names' tests can run side by side


@pytest.mark.parametrize("category, part", [(c, p) for c in CATEGORIES for p in range(0, len(items.names(c)), PART)])
def test_every_name_in_the_table_is_read_as_itself_or_not_at_all(category, part):
    """Code review of round 1, C: each name the letters can draw, whole at x1, raises no error and is never read as another name.
    About 1 in 25 is not read (173 with the Mac's letters, 205 with the Windows letters): 76 and 111 because another name fits
    the line as well (AP and SP Reset Scroll, 2x and 3x EXP Coupon (15 min), Mushroom and Mushmom Spore), and the rest because
    they are wider than the area or end a longer name (implement round 3)."""
    names = [name for name in items.names(category)[part:part + PART]
             if font().can_draw(f"{name} x1 earned. ({category})".replace("I", "l"))]
    lines = item_lines([f"{name} x1 earned. ({category})" for name in names], browser=False)
    wrong = [(name, line.item) for name, line in zip(names, lines) if line is not None and (line.item, line.amount) != (name, 1)]
    assert wrong == [] and sum(line is not None for line in lines) >= 0.75 * len(names)


@pytest.mark.parametrize("category, part", [(c, p) for c in CATEGORIES for p in range(0, len(items.names(c)), PART)])
def test_a_name_shortened_by_up_to_three_letters_is_never_read_as_another_item(category, part):
    """The shortened forms nearest to a whole name. Each is read as shown, as the only item it can be, or not at all."""
    shown = set(gain_messages._names(category).shown)
    forms = sorted({form for name in items.names(category)[part:part + PART] for cut in range(3, len(name))
                    if cut >= len(name) - 3 and (form := name[:cut].rstrip() + "...") in shown})
    lines = item_lines([f"{form} x1 earned. ({category})" for form in forms], browser=False)
    wrong = [(form, line.item) for form, line in zip(forms, lines) if line is not None and line.item != form
             and ((item := items.identify(form, category)) is None or item.name != line.item)]
    assert wrong == [] and sum(line is not None for line in lines) >= 0.75 * len(forms)


@starts
def test_star_word_bubble_ring_raises_no_error(start):
    """Its longer names' beginnings would lie left of the line."""
    item_lines(["Star Word Bubble Ring x1 earned. (Equip)"], start=start)


@starts
def test_two_names_that_are_drawn_alike_are_not_read(table, start):
    table(["Vl Hat", "VI Hat"])  # the letters draw a capital I as an l
    assert lines_browser(write(background("dark"), 0, "Vl Hat x1 earned. (Equip)", WHITE, 0.95), start=start)[0] is None


def test_the_same_picture_given_again_through_the_engine_tells_each_message_once():
    """The resend item: the browser share sends its last picture again while the game's window does not change. The engine reads
    it whole each time, so the values keep their age current, and the gains helper tells each message once."""
    import leafpeek
    from leafpeek.engine.inputs import Observation
    clock = [0.0]
    engine = leafpeek.Engine(frames=leafpeek.PushInput(clock=lambda: clock[0]), helpers=["gains"])
    frame = frame_with("level-41")
    pixels = frame.pixels.copy()
    width, height = pixels.shape[1], pixels.shape[0]
    x, y = width - 6 - AREA.width, height - 24 + AREA.y
    told = []
    engine.process(Observation(0.0, frame.window, pixels.copy(), None))  # no message yet
    area = write(write(pixels[y:y + AREA.height, x:x + AREA.width], 1, "You received EXP (+11)", strength=0.7),
                 0, "You received EXP (+11)", strength=0.9)
    pixels[y:y + AREA.height, x:x + AREA.width] = area
    for at in (1.0, 2.0, 3.0, 4.0):
        clock[0] = at
        told += [e for e in engine.process(Observation(at, frame.window, pixels.copy(), None)) if e.kind == "exp_received"]
    assert [e.data["amount"] for e in told] == [11, 11]
    assert engine.state.picture_time == 4.0 and engine.state.snapshot()["level"].read_at == 4.0


def test_all_phrases_asked_at_once_give_the_same_difference_as_one_by_one():
    """How much brighter each phrase's ink is than its shadow. The sums differ in their last digits only, far less than the 1 that `_phrase` leaves for it."""
    random = np.random.default_rng(4)
    for line in (random.uniform(0, 255, (gain_messages.ROWS, gain_messages.WIDTH)), np.full((gain_messages.ROWS, gain_messages.WIDTH), 255.0)):
        at_once = gain_messages._brighter() @ line.reshape(-1)
        one_by_one = [line[layout.ink].mean() - line[layout.shadow].mean() for layout in gain_messages._layouts()]
        assert len(one_by_one) == 21 and np.allclose(at_once, one_by_one, rtol=0, atol=1e-6)


def test_the_exact_check_decides_whatever_the_quick_one_lets_through(monkeypatch):
    """A line just under the limit is let through by the first and refused by the second, and one just over it is read."""
    layout = next(one for one in gain_messages._layouts() if (one.kind, one.digits) == ("exp", 2))
    asked = []
    monkeypatch.setattr(gain_messages, "_in_range", lambda pixels, colour, strength: asked.append(1) or np.zeros(pixels.shape[:-1], bool))
    for difference, reached in ((49.5, False), (50.5, True)):
        asked.clear()
        line = np.full((gain_messages.ROWS, gain_messages.WIDTH, 3), 130.0)
        line[layout.ink] += difference
        assert gain_messages._phrase(line) is None and bool(asked) is reached, difference
