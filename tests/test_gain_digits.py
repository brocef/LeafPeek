"""A digit of an EXP or meso message that could be another one: the message is not read (work item
2026-12-19-gain-messages-an-8-over-uneven-ground-is-read-as-a-3-in-a-browser-s-pictures).

An 8 has five pixels that a 3 lacks. When something behind the line changes their colour, they are no ink by colour, and only a 3 is left.
They still are as bright as ink and cast its shadow."""

from __future__ import annotations

import numpy as np
import pytest

from leafpeek.builtin.gain_messages import PHRASES, GainLines, font
from chrome_like import chrome_like, each_way, starts
from test_gain_messages import AREA, WHITE, YELLOW, background, from_a_browser, lines_browser, read, write

NEARLY = (200, 235, 235)  # bright, but no ink of a white line at strength 0.97, whose blue, green and red are 239 or more


def read_as(picture, browser):
    return (lines_browser(picture, browser) if browser else read(picture))[0]


def only_in_the_8(shown, colour=WHITE):
    """The line "You received EXP" with this amount, and the five pixels that its first 8 has and a 3 lacks."""
    eight, three = (write(background("dark"), 0, f"You received EXP (+{text})", colour, 0.97) for text in (shown, shown.replace("8", "3", 1)))
    places = np.argwhere((eight[..., 1] > 200) & (three[..., 1] < 200))
    assert len(places) == 5
    return eight, three, places


@each_way
@pytest.mark.parametrize("changed", [3, 4, 5])
@pytest.mark.parametrize("shown", ["8", "518", "85", "68844"])
def test_an_8_whose_colour_is_partly_lost_is_not_read_as_a_3(shown, changed, browser):
    eight, _, places = only_in_the_8(shown)
    for y, x in places[:changed]:
        eight[y, x] = NEARLY
    assert read_as(eight, browser) is None


@starts
def test_85_mesos_before_something_brown_is_not_read_as_35_at_normal_size(start):
    """As in the recorded picture auto-level-up-20261206-012118/000066, sent by a browser at normal size: the brown lowers the blue of the 8's
    left half, so its ink is taken for yellow. It gave 35 where the colour blocks are lined up or a row off."""
    picture = background("dark")
    eight = AREA.width - font().advance("85)")
    picture[AREA.height - 14:, eight - 2:eight + 8] = (20, 90, 130)
    with from_a_browser():
        line = GainLines().read(chrome_like(write(picture, 0, "You have gained mesos (+85)", WHITE, 0.67), *start))["gain_lines"].value[0]
    assert line is None or (line.kind, line.amount) == ("mesos", 85)
    assert (line is None) == (start in [(0, 0), (1, 0)])  # at the other two it is read right, and still is


@each_way
@pytest.mark.parametrize("kind", PHRASES)
@pytest.mark.parametrize("behind", ["dark", "grey"])
@pytest.mark.parametrize("colour", [YELLOW, WHITE])
def test_numbers_with_digits_that_look_alike_are_still_read(kind, behind, colour, browser):
    for amount in (3, 8, 38, 83, 90, 60, 33889, 98360):
        line = read_as(write(background(behind), 0, f"{PHRASES[kind]}{amount})", colour, 0.97), browser)
        assert line and (line.kind, line.amount) == (kind, amount)


@each_way
@pytest.mark.parametrize("shown", ["3", "513", "35"])
def test_a_3_beside_something_bright_that_casts_no_shadow_is_still_read(shown, browser):
    """Where an 8 would have ink it is bright, but so is the place of that ink's shadow."""
    _, three, places = only_in_the_8(shown.replace("3", "8"))
    ink = (three[..., 1] > 200)
    for y, x in places:
        for at in ((y, x), (y + 1, x + 1)):
            if not ink[at]:
                three[at] = NEARLY
    line = read_as(three, browser)
    assert line and (line.kind, line.amount) == ("exp", int(shown))
