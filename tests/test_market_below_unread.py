"""Hovers below a row that does not read, the reason of every hover that does not count, and what a report says of it (work item
2026-12-26-market-analyzer-a-row-that-does-not-read-stops-every-hover-on-the-rows-below-it-and-nothing-says-why; "criterion" is its spec's).
Every shop but the real list is made up, and so is every seller."""

from __future__ import annotations

import json
from dataclasses import replace
from types import SimpleNamespace

import pytest

from leafpeek import extend
from leafpeek.builtin import player_shop
from leafpeek.host.plugins import OWN, Manifest, Plugins, plain
from leafpeek.plugins.market_analyzer import main
from leafpeek.plugins.market_analyzer.under_mouse import LETTERS, WORDS
from test_cape_count import window
from test_market_checks import CLEAN, HIDDEN, LOOK, OTHERS, SCROLLED, TOP, avenger, opal, under
from test_market_under_mouse import ABOVE, AT_ITS_END, AVENGER, CHANGED, KEPT, NO_BAR, OVER_A_ROW, OVERLAY, STILL, UNREADABLE, Told, says, silent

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
    says(game.rest(under(ROWS, 0, 3), at(3, 80)), AT_ITS_END)
    says(game.see(under(ROWS, 0)), AT_ITS_END)  # the row reads with the mouse away, and still nobody knows what lay there
    assert game.checks == []


def test_a_browser_s_picture_never_gets_the_advice(game):
    """The hand is not found there, so it is a cover like any other and the hovered row is never in plain view: no place on the row would count."""
    for x in (20, 80, 190):
        says(game.rest(under(ROWS, 0), at(3, x, hand=False), dim=(3,)), ABOVE)
    assert game.checks == []


@pytest.mark.parametrize("dim, reason", [((0,), ABOVE), ((0, 1, 2), OVER_A_ROW), ((1,), OVER_A_ROW), ((2,), OVER_A_ROW), ((3,), OVER_A_ROW)])
def test_every_row_from_the_unread_one_down_to_the_hovered_one_must_be_in_view(dim, reason):
    """The unread row's own text, that of the rows between, and the hovered row's."""
    game = List(LOOK)
    says(game.rest(under(ROWS, 0), at(3, 190), dim=dim), reason)
    assert game.checks == []


@pytest.mark.parametrize("between", [1, 2])
def test_an_unread_row_between_must_be_in_view_too(between):
    game = List(LOOK)
    says(game.rest(under(ROWS, 0, between), at(3, 190), dim=(between,)), ABOVE)
    assert game.checks == []
    says(game.rest(under(ROWS, 0, between), at(3, 190), pictures=3), KEPT)


@pytest.mark.parametrize("dim", [(0,), (2,), (3,)])
def test_a_window_over_the_end_of_a_row_stops_it_also_where_every_row_reads(game, dim):
    """The safety review's case: the inventory's item over the end of a row. Before 2026-12-26 it made a check."""
    says(game.rest(ROWS, at(3, 190), dim=dim), OVER_A_ROW)
    assert game.checks == []
    says(game.rest(ROWS, at(3, 190), pictures=3), KEPT)


def test_a_row_under_the_description_says_nothing(game):
    says(game.rest(ROWS, at(3, 190), dim=(4, 5)), KEPT)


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


def covers(rect, k):
    """What a window does to row k: whether it hides a part of its text, and whether the row then does not read. Its letters end at column 150."""
    left, top, right, bottom = rect
    down = top < 189 + 40 * k and bottom > 161 + 40 * k
    text = down and left < 203 and right > 42
    return text, (text and left < 158) or (left < 37 and right > 5 and top < 191 + 40 * k and bottom > 159 + 40 * k)


@pytest.mark.parametrize("left, right", [(-100, 74), (-100, 130), (-20, 154), (0, 400), (36, 210), (60, 234), (120, 294), (157, 331), (170, 344), (185, 359)])
@pytest.mark.parametrize("first_reads", [True, False])
def test_a_window_under_the_mouse_never_makes_a_check(left, right, first_reads):
    """Criterion 3: the item under the mouse is the window's, called as the row that it hides, with the mouse at places all over it on the text. The window begins at every
    ninth pixel from above the list down to 44 above the mouse, as the inventory's first slots lie below its top, and the row reads once the window is gone. Where the first row
    reads, a window with nothing above the hovered row but its left part hidden is not told from a covered row, as before: only the rows' right part is asked there."""
    rows = [opal(501) if first_reads else None, *ROWS[1:]]
    for k in (2, 3, 4):
        its = [*rows[:k], avenger(), *rows[k + 1:]] if k != 3 else rows
        for into in (2, 18, 34):
            for top in range(120, 156 + 40 * k + into - 43, 9):
                states = [covers((left, top, right, 400), i) for i in range(6)]
                if first_reads and states[k][1]:
                    continue
                dim, hidden = ([i for i, state in enumerate(states) if state[part]] for part in (0, 1))
                for x in range(max(left, 45), min(right, 200), 21):
                    game = List(LOOK)
                    game.see(its)
                    game.rest(under(its, *hidden), at(k, x, into, stats=CLEAN, slots=10), dim=dim)
                    game.rest(its, None)
                    assert game.checks == [], (k, into, top, x)


@pytest.mark.parametrize("spoiled", [False, True])
def test_the_reported_shop(spoiled):
    """The real list of the owner's report, and a made description of its Blue Duke at the place where the picture has it: the screen's edge has moved the box up, so that it lies
    over the end of the row above. Now that the cape reads, the hover counts. With its count spoiled again it would not, since that box could hide a window's end."""
    seen = window()
    if spoiled:
        seen[159 + 3 * 40 + 23, 8] = (1, 2, 3)
    token = extend._FONT_SET.set("windows")
    try:
        shop = plain(player_shop.read_window(seen))
    finally:
        extend._FONT_SET.reset(token)
    assert [row is None for row in shop["rows"]] == [False, False, False, spoiled, False, False]
    game = Told(LOOK)
    duke = at(5, 175, 24, name="Blue Duke", stats=(("STR", 2, 0), ("Weapon Def.", 48, 0), ("MaxMP", 22, 0), ("Accuracy", 4, 0)), slots=7, at_edge=True)
    duke["place"] = [180, 346 + main.ABOVE, 224, 200]
    for _ in range(2):
        state = game.picture(shop["rows"], duke, bar=TOP)
        state.values["player_shop"] = replace(state.values["player_shop"], value={**shop, "seller": "Seller D", "title": "Made-up wares"})
        told = game.tell(replace(state, picture_time=game.now))
        game.now += LOOK
    assert (told[0][-1], [(c.name, c.price, c.spot) for c in game.checks]) == ((ABOVE, []) if spoiled else (KEPT, [("Blue Duke", 19_999, ("93", 5))]))


def test_a_row_that_never_reads(game):
    game.rest(under(ROWS, 3), None)
    says(game.rest(under(ROWS, 3), at(3, 190)), UNREADABLE)
    says(game.see(under(ROWS, 3), at(3, 180)), UNREADABLE)


@pytest.mark.parametrize("covered", [None, True])
def test_the_player_s_own_inventory_over_the_list_is_no_row_that_does_not_read(game, covered):
    """Its item is no row's, and the rows under it do not read with the mouse away either: something lies over them, or may."""
    for hover in (None, at(3, 190), at(3, 180)):
        for _ in range(3):
            state = game.picture(under(ROWS, 2, 3, 4), hover, dim=(2, 3, 4))
            shop = state.values["player_shop"]
            state.values["player_shop"] = replace(shop, value={**shop.value, "covered": [covered if k in (2, 3, 4) else None for k in range(6)]})
            told = game.tell(replace(state, picture_time=game.now))
            game.now += LOOK
        if hover is not None:
            silent(told)
            assert game.analyzer.report["reason"] == "row_never_seen"
    assert game.checks == []


def test_a_row_that_certainly_nothing_lies_over_is_said_not_to_read(game):
    """Its name does not read either, so its text is not "in view", but the reader says that it is not covered."""
    for hover in (None, at(3, 190)):
        for _ in range(2):
            state = game.picture(under(ROWS, 3), hover, dim=(3,))
            shop = state.values["player_shop"]
            state.values["player_shop"] = replace(shop, value={**shop.value, "covered": [False if k == 3 else None for k in range(6)]})
            told = game.tell(replace(state, picture_time=game.now))
            game.now += LOOK
    says(told, UNREADABLE)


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
    """For a picture or two the old description also stays while the player turns the pages, so nothing is said yet."""
    game.rest([avenger(), *OTHERS[:5]], at(0, 190), bar=TOP)
    changed = [avenger(900_000), *(opal(n) for n in range(601, 606))]
    for _ in range(2):
        silent(game.see(changed, at(0, 190), bar=(False, True, 186)))
    for _ in range(2):
        says(game.see(changed, at(0, 190), bar=(False, True, 186)), CHANGED)
    game.see(changed, bar=(False, True, 186))
    says(game.rest(changed, at(0, 190), bar=(False, True, 186)), KEPT)


def test_the_new_lines_have_room():
    assert all(len(overlay) <= LETTERS for _, overlay in WORDS.values()) and all(len(one) <= 72 for page, _ in WORDS.values() for one in page)
    assert all(OVERLAY[one] for one in (ABOVE, AT_ITS_END, OVER_A_ROW, UNREADABLE, NO_BAR, CHANGED))


# What a report gets (criterion 8)

def test_the_report_has_the_reason_and_what_it_rests_on(game):
    assert game.analyzer.report is None
    game.see(under(ROWS, 0))
    assert game.analyzer.report is None  # nothing is hovered
    game.see(under(ROWS, 0), at(3, 20))
    assert game.analyzer.report["reason"] == "one_picture"
    game.see(under(ROWS, 0), at(3, 20))
    report = game.analyzer.report
    assert report == {"at": game.now - LOOK, "reason": "hold_the_end", "stats_read": True, "mouse": "hand", "page": "top",
                      "rows_in_question": [4], "rows_not_read": [1], "rows_with_text_in_view": [1, 2, 3, 4, 5, 6]}
    json.dumps(report)
    game.rest(under(ROWS, 0), at(3, 190))
    assert game.analyzer.report["reason"] == "kept"
    game.see(ROWS, seller="Seller E")
    assert game.analyzer.report is None


def test_the_report_says_too_where_nothing_is_told(game):
    """A piece of the player's own inventory over rows of other items."""
    game.rest(OTHERS, at(2, 190))
    assert game.analyzer.report["reason"] == "no_row_can_be_it"


def test_the_report_names_nobody(game):
    game.rest(under(ROWS, 0), at(3, 20))
    assert not any(word in json.dumps(game.analyzer.report) for word in ("Seller D", "Made-up", "Hero A"))


def test_only_leafpeek_s_own_plugins_are_asked(tmp_path):
    """Another program's plugin of the same name could put anything there."""
    own = Manifest.read(OWN / "market_analyzer")
    plugins = Plugins.__new__(Plugins)
    said = SimpleNamespace(data={"report": {"reason": "kept"}})
    plugins.all = [SimpleNamespace(manifest=own, drawing=said, on=True)]
    assert plugins.reports() == {"market_analyzer": {"reason": "kept"}}
    plugins.all = [SimpleNamespace(manifest=replace(own, folder=tmp_path / "market_analyzer"), drawing=said, on=True), SimpleNamespace(manifest=own, drawing=said, on=False)]
    assert plugins.reports() == {}
