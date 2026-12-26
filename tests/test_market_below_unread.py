"""Hovers below a row that does not read, the reason of every hover that does not count, and what a report says of it (work item
2026-12-26-market-analyzer-a-row-that-does-not-read-stops-every-hover-on-the-rows-below-it-and-nothing-says-why; "criterion" is its spec's).
Every shop but the real list is made up, and so is every seller."""

from __future__ import annotations

import json
from dataclasses import replace

import pytest

from leafpeek import extend
from leafpeek.builtin import player_shop
from leafpeek.host.plugins import plain
from leafpeek.plugins.market_analyzer import main
from leafpeek.plugins.market_analyzer.under_mouse import LETTERS, WORDS
from test_cape_count import window
from test_market_checks import CLEAN, HIDDEN, LOOK, OTHERS, SCROLLED, TOP, avenger, opal, under
from test_market_under_mouse import ABOVE, AT_ITS_END, AVENGER, CHANGED, KEPT, NO_BAR, OVERLAY, STILL, UNREADABLE, Told, says, silent

ROWS = [opal(501), opal(502), opal(503), avenger(), opal(505), opal(506)]
TEXT = range(45, 200)  # the window's columns in which the mouse is on the rows' text


def at(k, x, into=10, hand=True, **given):
    """The description with the mouse in column x of the window, `into` pixels below the top of row k: its box begins 6 right of the mouse and 36 below it."""
    from test_market_checks import mouse
    one = mouse(k, into, **given)
    one["place"] = [x + 6, *one["place"][1:]]
    return {**one, "mouse": (x, 156 + 40 * k + into)} if hand else one


class List(Told):
    """Its pictures say of which rows the text is wholly in view: all but `dim`."""

    def picture(self, rows, hover=None, dim=(), **given):
        state = super().picture(rows, hover, **given)
        shop = state.values["player_shop"]
        state.values["player_shop"] = replace(shop, value={**shop.value, "text_in_view": [k not in dim for k in range(len(rows))]})
        return state


@pytest.fixture
def game():
    return List(LOOK)


@pytest.mark.parametrize("k", [2, 3, 4, 5])
@pytest.mark.parametrize("hand", [True, False])
def test_a_hover_below_a_row_that_never_reads_counts(k, hand):
    """Criterion 1, in every column of the text."""
    rows = [opal(500 + n) for n in range(6)]
    rows[k] = avenger()
    for x in (TEXT[0], 100, TEXT[-1]):
        game = List(LOOK)
        game.see(under(rows, 0))
        says(game.rest(under(rows, 0), at(k, x, hand=hand)), KEPT)
        assert [c.spot for c in game.checks] == [("top", k)]


@pytest.mark.parametrize("x", [6, 20, 41, 44])
def test_with_the_mouse_on_the_picture_it_says_where_to_hold_it(game, x):
    """Criterion 1: a window that hides only the rows' pictures would leave every text in view."""
    says(game.rest(under(ROWS, 0), at(3, x)), AT_ITS_END)
    says(game.see(under(ROWS, 0), at(3, x + 1)), AT_ITS_END)  # as the mouse goes there
    assert game.checks == []
    game.see(under(ROWS, 0), at(3, 190))
    says(game.see(under(ROWS, 0), at(3, 190)), KEPT)


def test_with_the_row_itself_covered_by_the_pointer_too(game):
    says(game.rest(under(ROWS, 0, 3), at(3, 80), dim=(3,)), AT_ITS_END)
    says(game.see(under(ROWS, 0), dim=(3,)), AT_ITS_END)  # the row reads with the mouse away, and still nobody knows what lay there
    assert game.checks == []


@pytest.mark.parametrize("dim", [(0,), (0, 3), (2,)])
def test_a_row_above_whose_text_is_not_in_view_stops_it(game, dim):
    """The unread row's own, or that of the row next above the hovered one, which reads."""
    says(game.rest(under(ROWS, 0), at(3, 190), dim=dim), ABOVE)
    assert game.checks == []


def test_both_pictures_must_say_it(game):
    game.see(under(ROWS, 0), at(3, 190), dim=(0,))
    says(game.see(under(ROWS, 0), at(3, 190)), ABOVE)
    assert game.checks == []
    says(game.see(under(ROWS, 0), at(3, 190)), KEPT)


def test_a_row_above_that_reads_in_one_of_the_two_pictures_stops_it(game):
    """As when a row was taken out of the shop meanwhile, and the one that never reads moved up a place: alike rows show nothing else of it, and the item is the one that
    stood under the mouse before."""
    rows = [opal(501), opal(501), opal(501), avenger(), avenger(), avenger()]
    game.see(under(rows, 1), at(4, 190))
    says(game.see(under(rows, 0), at(4, 190)), ABOVE)
    assert game.checks == []
    says(game.see(under(rows, 0), at(4, 190)), KEPT)


def test_an_older_leafpeek_that_says_nothing_of_the_text_leaves_the_rule_as_it_was():
    game = Told(LOOK)
    says(game.rest(under(ROWS, 0), at(3, 190)), ABOVE)
    assert game.checks == []


def covers(left, top, k):
    """What a window from (left, top) to below the list does to row k: whether it hides its text, and whether the row then does not read. Its text ends at column 150."""
    text = left < 203 and top < 189 + 40 * k
    return text, (text and left < 158) or (left < 37 and top < 191 + 40 * k)


@pytest.mark.parametrize("left", [-100, 0, 20, 36, 41, 60, 120, 157, 170, 185])
def test_a_window_that_reaches_up_to_the_unread_row_or_the_next_one_never_makes_a_check(left):
    """Criterion 3: the item under the mouse is the window's, called as the row that it hides. Row 0 never reads. The window begins above the text of row 2, and the mouse is at
    every fourth column of it over the list. The row reads once the window is gone."""
    for top in (150, 180, 200, 230, 260):
        states = [covers(left, top, k) for k in range(6)]
        dim = [k for k, (text, _) in enumerate(states) if text]
        shown = under(ROWS, 0, *(k for k, (_, hides) in enumerate(states) if hides))
        for x in range(max(left, 5), 204, 4):
            for hand in (True, False):
                game = List(LOOK)
                game.see(under(ROWS, 0))
                game.rest(shown, at(3, x, hand=hand, stats=CLEAN, slots=10), dim=dim)
                game.rest(under(ROWS, 0), None)
                assert game.checks == [], (top, x, hand)


def test_the_reported_shop():
    """The real list of the owner's report, with the cape's count spoiled again, and a made description of its Blue Duke at the place where the picture has it: the screen's
    edge has moved the box up, so that it lies over the end of the row above."""
    seen = window()
    seen[159 + 3 * 40 + 23, 8] = (1, 2, 3)
    token = extend._FONT_SET.set("windows")
    try:
        shop = plain(player_shop.read_window(seen))
    finally:
        extend._FONT_SET.reset(token)
    assert [row is None for row in shop["rows"]] == [False, False, False, True, False, False]
    game = Told(LOOK)
    duke = at(5, 175, 24, name="Blue Duke", stats=(("STR", 2, 0), ("Weapon Def.", 48, 0), ("MaxMP", 22, 0), ("Accuracy", 4, 0)), slots=7, at_edge=True)
    duke["place"] = [180, 346 + main.ABOVE, 224, 200]
    for _ in range(2):
        state = game.picture(shop["rows"], duke, bar=TOP)
        state.values["player_shop"] = replace(state.values["player_shop"], value={**shop, "seller": "Seller D", "title": "Made-up wares"})
        told = game.tell(replace(state, picture_time=game.now))
        game.now += LOOK
    assert told[0][-1] == KEPT and [(c.name, c.price, c.spot) for c in game.checks] == [("Blue Duke", 19_999, ("93", 5))]


# The other reasons (criterion 6)

def test_a_row_that_never_reads(game):
    game.rest(under(ROWS, 3), None)
    says(game.rest(under(ROWS, 3), at(3, 190)), UNREADABLE)
    says(game.see(under(ROWS, 3), at(3, 180)), UNREADABLE)


def test_a_row_that_never_reads_and_was_added_at_the_end_of_a_short_list(game):
    """It is no empty place that something covers: such a place has no text. Under a cover nobody can tell."""
    rows = [opal(501), avenger()]
    for _ in range(2):
        game.see(under(rows, 1)[:1])
    game.see([*under(rows, 1)[:1], None], dim=(1,))
    assert game.analyzer.slots.length == 1
    for _ in range(2):
        game.see(under(rows, 1))
    assert game.analyzer.slots.length == 2
    says(game.rest(under(rows, 1), at(1, 190)), UNREADABLE)


def test_a_bar_that_never_reads(game):
    game.rest(ROWS, None, bar=HIDDEN)
    says(game.rest([avenger(), *OTHERS[:5]], at(0, 190), bar=HIDDEN), NO_BAR)


def test_a_list_that_changed_under_the_mouse(game):
    """For one picture the game itself shows the old description, so nothing is said yet."""
    game.rest([avenger(), *OTHERS[:5]], at(0, 190), bar=TOP)
    changed = [avenger(900_000), *(opal(n) for n in range(601, 606))]
    silent(game.see(changed, at(0, 190), bar=(False, True, 186)))
    for _ in range(2):
        says(game.see(changed, at(0, 190), bar=(False, True, 186)), CHANGED)
    game.see(changed, bar=(False, True, 186))
    says(game.rest(changed, at(0, 190), bar=(False, True, 186)), KEPT)


def test_the_new_lines_have_room():
    assert all(len(overlay) <= LETTERS for _, overlay in WORDS.values()) and all(len(one) <= 72 for page, _ in WORDS.values() for one in page)
    assert all(OVERLAY[one] for one in (ABOVE, AT_ITS_END, UNREADABLE, NO_BAR, CHANGED))


# What a report gets (criterion 8)

def test_the_report_has_the_reason_and_what_it_rests_on(game):
    assert game.analyzer.report is None
    game.see(under(ROWS, 0))
    assert game.analyzer.report is None  # nothing is hovered
    game.see(under(ROWS, 0), at(3, 20))
    assert game.analyzer.report["reason"] == "one_picture"
    game.see(under(ROWS, 0), at(3, 20))
    report = game.analyzer.report
    assert report == {"at": game.now - LOOK, "reason": "hold_the_end", "words": AT_ITS_END, "item": "Blue Avenger", "stats_read": True, "mouse": "hand", "page": "top",
                      "rows_in_question": [4], "rows_not_read": [1], "rows_with_text_in_view": [1, 2, 3, 4, 5, 6]}
    json.dumps(report)
    game.rest(under(ROWS, 0), at(3, 190))
    assert game.analyzer.report["reason"] == "kept"
    game.see(ROWS, seller="Seller E")
    assert game.analyzer.report is None


def test_the_report_says_too_where_nothing_is_told(game):
    """A piece of the player's own inventory over rows of other items."""
    game.rest(OTHERS, at(2, 190))
    assert game.analyzer.report["reason"] == "no_row_can_be_it" and game.analyzer.report["words"] == ""


def test_the_report_names_nobody(game):
    game.rest(under(ROWS, 0), at(3, 20))
    assert not any(word in json.dumps(game.analyzer.report) for word in ("Seller D", "Made-up", "Hero A"))
