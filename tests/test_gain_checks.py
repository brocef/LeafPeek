"""The checks on an item's name in a gain message, for LeafPeek's own capture: a known name is told at its first reading, so a reading
that something behind the line could have made is none. Each case here is stopped by one check alone, on made pictures."""

from __future__ import annotations

import numpy as np
import pytest

from leafpeek import extend
from leafpeek.builtin import gain_messages
from leafpeek.builtin.gain_messages import ROWS, WIDTH, font
from leafpeek.engine.state import Accepted
from leafpeek.helpers.gains import Gains
from leafpeek.tables import items
from test_gain_messages import AREA, WHITE, background, read, write

TOP = AREA.height - 12  # the newest line's first row


@pytest.fixture(params=["crossover", "windows"], autouse=True)
def letters(request):
    """Both font sets."""
    with extend._reading_as(False, request.param):
        yield request.param


def drawn(text):
    return font().draw(text, width=WIDTH, start=WIDTH - font().advance(text))


def newest(picture):
    line = read(picture)[0]
    return line and (line.item, line.amount)


def lit(true, seen, strength, beside=140):
    """A line that says `true`, with light behind it that adds the ink `seen` has more. The light also lies where that ink would cast its
    shadow, `beside` bright: too dark for ink, and too bright for a shadow."""
    ink, more = drawn(true), drawn(seen)
    assert not (ink & ~more).any() and (more & ~ink).any()  # light can only add ink
    picture = write(background("dark"), 0, true, WHITE, strength)
    rows = picture[TOP:TOP + ROWS]
    rows[gain_messages._shadow(more) & ~gain_messages._shadow(ink)] = beside
    rows[more & ~ink] = round(255 * strength) + 10
    return picture


# The strength is taken from the last bracket. With grey ground behind the end of a line and dark ground behind its beginning it comes
# out too high, and the beginning is too dark to be ink: white at 0.6 is 213 on this grey and 156 on the dark.
GREY, FADED = 150, 0.6


def on_two_grounds(text, dark, strength=FADED, left=(8, 8, 8), right=(GREY, GREY, GREY)):
    """The line with `left` behind its first letters `dark`, and left of them, and `right` behind the rest."""
    picture = background("dark")
    split = WIDTH - font().advance(text) + font().advance(dark)
    picture[TOP - 1:, :split], picture[TOP - 1:, split:] = left, right
    return write(picture, 0, text, WHITE, strength)


@pytest.mark.parametrize("true, seen", [("Orange Potion x3 earned. (Use)", "Orange Potion x8 earned. (Use)"),
                                        ("Orange Potion x130 earned. (Use)", "Orange Potion x180 earned. (Use)"),
                                        ("Mint Snow C... x1 earned. (Equip)", "Mint Snow O... x1 earned. (Equip)"),
                                        ("Red No. 3 x1 earned. (Setup)", "Red No. 8 x1 earned. (Setup)")])
def test_a_letter_or_digit_made_by_light_is_not_read(true, seen):
    assert newest(lit(true, seen, 0.7)) is None
    name, count = seen.split(" earned.")[0].rsplit(" x", 1)
    assert newest(write(background("dark"), 0, seen, WHITE, 0.7)) == (name, int(count))  # really written, it is read


@pytest.mark.parametrize("ground", [dict(), dict(strength=0.5, left=(100, 8, 8), right=(8, 8, 8))], ids=["too strong", "taken for yellow"])
@pytest.mark.parametrize("true, shorter, hidden, category", [("Blue Snail Shell", "Snail Shell", "Blue ", "Etc"),
                                                             ("Pink Primrose Se...", "Primrose Se...", "Pink ", "Etc")])
def test_a_name_whose_beginning_is_lost_is_not_read_as_a_shorter_one(ground, true, shorter, hidden, category):
    assert items.known(shorter, category)
    assert newest(on_two_grounds(f"{true} x1 earned. ({category})", hidden, **ground)) is None
    assert newest(on_two_grounds(f"{shorter} x1 earned. ({category})", "", **ground)) == (shorter, 1)  # alone on that ground it is read


WINDOW = (70, 35, 25)  # the colour of a see-through window of the game; about 30% of what is behind it shows through


def under_a_window(text, columns, through=0.3, strength=0.93, ground="dark"):
    """The line with a window over its first `columns` columns and everything left of them."""
    picture = write(background(ground), 0, text, WHITE, strength).astype(float)
    end = WIDTH - font().advance(text) + columns
    picture[TOP - 1:, :end] = picture[TOP - 1:, :end] * through + np.array(WINDOW) * (1 - through)
    return np.round(picture).astype(np.uint8)


LOST = [("Maple Leaf", "Leaf", "Etc"), ("Blue Snail Shell", "Snail Shell", "Etc"), ("Green Apple", "Apple", "Use")]


@pytest.mark.parametrize("strength", [0.93, 0.75, 0.6])
@pytest.mark.parametrize("true, shorter, category", LOST)
def test_a_name_whose_beginning_is_under_a_see_through_window_is_not_read_as_a_shorter_one(true, shorter, category, strength):
    """The window ends at each column of the name. Where it ends in the space before the shorter name, that one is all there is in ink's colour."""
    assert items.known(true, category) and items.known(shorter, category)
    text = f"{true} x1 earned. ({category})"
    seen = {newest(under_a_window(text, columns, strength=strength)) for columns in range(1, font().advance(true))} - {None}
    assert {name for name, _ in seen if items.known(name, category)} <= {true}  # a scrap such as "eaf" is no item, so it is never counted


@pytest.mark.parametrize("through", [0.3, 0.0])
@pytest.mark.parametrize("longer, name, category", LOST)
def test_a_short_name_beside_a_window_is_read(longer, name, category, through):
    """Nothing of the longer name shows through, so it is not there."""
    assert newest(under_a_window(f"{name} x1 earned. ({category})", 0, through)) == (name, 1)


@pytest.mark.parametrize("true, shorter, category", LOST)
def test_a_faded_name_under_a_darker_window_is_not_read_as_a_shorter_one(true, shorter, category):
    """What shows is measured against the line's own strength: a quarter of a line at half strength is an eighth of full contrast."""
    hidden = font().advance(true) - font().advance(shorter)
    text = f"{true} x1 earned. ({category})"
    assert newest(under_a_window(text, hidden, through=0.25, strength=0.5)) is None


@pytest.mark.parametrize("true, shorter, category", LOST)
def test_a_lost_beginning_is_found_when_a_part_of_it_shows_nothing(true, shorter, category):
    """Something solid, such as the mouse pointer, on the first quarter of the hidden letters as well."""
    hidden, text = font().advance(true) - font().advance(shorter), f"{true} x1 earned. ({category})"
    picture = under_a_window(text, hidden)
    left = WIDTH - font().advance(text)
    picture[TOP - 1:, left:left + hidden // 4] = 20
    assert newest(picture) is None


@pytest.mark.parametrize("rows", [(110, 85, 60, 35, 10), (110, 20, 20, 20, 20)], ids=["soft steps everywhere", "a sharp step in places"])
@pytest.mark.parametrize("longer, name, category", LOST)
def test_a_short_name_is_read_beside_ground_with_a_pattern(longer, name, category, rows):
    """Ground that is a little brighter than the pixel below and to the right at most places, or much brighter at few, is no longer name."""
    text = f"{name} x1 earned. ({category})"
    picture = background("dark")
    for y in range(-1, 12):
        picture[TOP + y, :WIDTH - font().advance(text)] = rows[y % 5]
    assert newest(write(picture, 0, text, WHITE, 0.93)) == (name, 1)


@pytest.mark.parametrize("true, hidden, left_over", [("Rudolph Sl...", "Rudolph ", "Sl..."), ("Mint Snow C...", "Mint Snow ", "C...")])
def test_a_shortened_name_narrower_than_the_game_cuts_it_is_not_read(true, hidden, left_over):
    assert items.known(left_over, "Equip") and font().advance(left_over) < gain_messages.SHORT[0]
    assert newest(on_two_grounds(f"{true} x1 earned. (Equip)", hidden)) is None
    assert newest(write(background("dark"), 0, f"{left_over} x1 earned. (Equip)", WHITE, 0.97)) is None
    assert newest(write(background("dark"), 0, f"{true} x1 earned. (Equip)", WHITE, FADED)) == (true, 1)


def test_a_name_is_read_though_a_longer_one_that_ends_with_it_is_wider_than_the_area():
    """The game shows no such long name whole, so it cannot be there with its beginning lost."""
    long = "MapleStory Fest 2026 Surprise Gift Box"
    assert items.known(long, "Use") and font().advance(f"{long} x1 earned. (Use)") > WIDTH
    assert newest(write(background("dark"), 0, "Gift Box x1 earned. (Use)", WHITE, FADED)) == ("Gift Box", 1)


@pytest.mark.parametrize("behind", ["dark", "grey", "noisy"])
@pytest.mark.parametrize("name, category", [("Snail Shell", "Etc"), ("Blue Snail Shell", "Etc"), ("Dexterity Potion", "Use"),
                                            ("Horny Mushroo...", "Etc"), ("Orange Potion", "Use")])
def test_a_right_name_passes_the_checks(behind, name, category):
    assert newest(write(background(behind), 0, f"{name} x18 earned. ({category})", WHITE, 0.9)) == (name, 18)


def test_a_name_the_table_lacks_is_still_read_so_it_can_be_told():
    ink, more = "Strange Potion x1 earned. (Use)", "Strange Potlon x1 earned. (Use)"
    assert newest(lit(ink, more, 0.7)) == ("Strange Potlon", 1)


@pytest.mark.parametrize("seed", range(3))
def test_names_that_end_a_longer_one_are_read_on_dark_ground(seed):
    """Nothing of a longer name is there, so the check for one costs none of them."""
    names = [n for c in ("Use", "Etc") for n in items.names(c) if font().can_draw(gain_messages._letters(n))
             and any(longer.endswith(" " + n) for longer in items.names(c)) and "I" not in n and "l" not in n]
    chosen = np.random.default_rng(seed).permutation(names)[:8]
    assert len(names) > 10
    for name in chosen:
        category = next(c for c in ("Use", "Etc") if items.known(name, c))
        assert newest(write(background("dark"), 0, f"{gain_messages.straight(name)} x1 earned. ({category})", WHITE, 0.7)) == (gain_messages.straight(name), 1)


def test_a_message_that_one_picture_misreads_is_told_once_by_the_next():
    """The reader and the helper together: the doubtful reading is none, so the right one after it is not taken for a second message."""
    helper, told = Gains(), []
    blank, true = background("dark"), "Orange Potion x3 earned. (Use)"
    pictures = [blank, lit(true, "Orange Potion x8 earned. (Use)", 0.9), write(blank, 0, true, WHITE, 0.8), write(blank, 0, true, WHITE, 0.7)]
    for i, picture in enumerate(pictures):
        helper.on_observation([], {"gain_lines": Accepted(read(picture), i * 0.25, True)}, lambda kind, **data: told.append((kind, i, data["item"], data["count"])))
    assert told == [("item_gained", 2, "Orange Potion", 3)]
