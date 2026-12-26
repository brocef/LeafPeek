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
from test_market_under_mouse import ABOVE, AT_ITS_END, AVENGER, CHANGED, KEPT, NO_BAR, OVER_A_ROW, OVERLAY, PAGE, UNREADABLE, Told, says, silent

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


@pytest.mark.parametrize("x", [6, 20, 40])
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


# The third round: ordinary hovers go on working, and every reason is true

def under_the_box(k, x, into, up=0):
    """The rows whose text the description's own box lies over: it begins 23 below the mouse, or `up` higher where the screen's edge moved it, and 6 right of it."""
    top = 156 + 40 * k + into + 23 - up
    return [i for i in range(6) if x + 6 < 203 and top < 189 + 40 * i and top + 260 > 161 + 40 * i]


def hidden_by_it(k, x, into, up=0):
    """And those of them that do not read: the box hides more than the empty end of their price's line."""
    return [i for i in under_the_box(k, x, into, up) if i != k and x < 150]


@pytest.mark.parametrize("first_reads", [True, False])
@pytest.mark.parametrize("maker", [False, True])
def test_every_height_of_a_row_counts_as_the_box_lies_in_the_game(first_reads, maker):
    """With the mouse in a row's top 10 pixels the description covers the end of its price, and the row still reads. It is no other window."""
    rows = ROWS if first_reads else under(ROWS, 0)
    for into in range(36):
        for x in (100, 190, 203):
            game = List(LOOK)
            told = game.rest(under(rows, *hidden_by_it(3, x, into)), at(3, x, into, maker=maker), dim=under_the_box(3, x, into))
            assert told == ((*AVENGER, KEPT), None), (into, x)
            assert [c.spot for c in game.checks] == [("top", 3)]


@pytest.mark.parametrize("maker", [0, 24])
def test_a_box_that_the_edge_moved_over_the_row_above_is_no_window(maker):
    """Its name says where it begins only to the line naming the maker, 24 pixels, which is not read: the row that such a line lies over is the description's."""
    for up in range(20, 60):
        game, dim = List(LOOK), under_the_box(3, 190, 10, up)
        hover = at(3, 190, 10, at_edge=True)
        hover["place"] = [196, hover["place"][1] - up + maker, 224, 200]
        says(game.rest(ROWS, hover, dim=dim), KEPT)


def test_a_window_s_end_is_told_from_the_box_that_the_edge_moved(game):
    """The rows more than that above the box are still asked."""
    hover = at(3, 190, 10, at_edge=True)
    says(game.rest(ROWS, hover, dim=(1,)), OVER_A_ROW)
    assert game.checks == []


def test_every_column_to_the_row_s_end_counts_below_an_unread_row():
    """Where the hand says the column. The advice sends the player to the right end, so all of it must work."""
    for x in range(42, 204):
        game = List(LOOK)
        told = game.rest(under(ROWS, 0), at(3, x))
        assert told == ((*AVENGER, KEPT), None) and len(game.checks) == 1, x


def test_who_holds_the_right_end_already_is_not_sent_there(game):
    """The row does not read there either."""
    for x in (196, 199, 203):
        says(game.rest(under(ROWS, 0, 3), at(3, x)), ABOVE)


@pytest.mark.parametrize("bare", [True, False])
def test_something_over_a_row_s_end_in_every_other_picture_is_said_to_be_that(game, bare):
    """And never that a row further up does not read: all do."""
    if bare:
        game.see(ROWS)
    game.see(ROWS, at(3, 190), dim=(2,))
    for n in range(6):
        says(game.see(ROWS, at(3, 190), dim=(2,) if n % 2 else ()), OVER_A_ROW)
    assert game.checks == []


@pytest.mark.parametrize("dim", [(3,), (2, 3)])
def test_a_window_counts_though_the_hovered_row_did_not_read_in_one_picture(game, dim):
    for missed in ((), (3,), (), (3,)):
        game.see(under(ROWS, *missed), at(3, 190), dim=dim)
    assert game.checks == []


def test_a_row_that_one_picture_misses_is_no_window(game):
    game.see(ROWS, at(3, 190))
    says(game.see(under(ROWS, 3), at(3, 190), dim=(3,)), KEPT)


def test_a_bar_that_comes_into_view_under_an_open_description_changes_no_list(game):
    """The mouse goes to the right end of the row, and the box leaves the bar."""
    rows = [avenger(), *OTHERS[:5]]
    game.see(rows, bar=TOP)
    game.rest([None] * 6, at(0, 20), bar=HIDDEN, dim=range(6))
    game.see(rows, at(0, 190), bar=TOP)
    says(game.see(rows, at(0, 190), bar=TOP), KEPT)
    assert [c.spot for c in game.checks] == [("top", 0)]


def test_nor_does_it_where_the_bar_had_been_covered_during_the_hover(game):
    rows = [avenger(), *OTHERS[:5]]
    game.see(rows, bar=TOP)
    game.see(rows, at(0, 190), bar=TOP)
    game.see([None] * 6, at(0, 20), bar=HIDDEN, dim=range(6))
    game.see(rows, at(0, 190), bar=TOP)
    says(game.see(rows, at(0, 190), bar=TOP), KEPT)


@pytest.mark.parametrize("x, unread", [(20, ()), (190, (0,))])
def test_a_bar_that_comes_into_view_in_another_way_says_nothing_of_the_page(game, x, unread):
    """The mouse stands still, as when a window of the game closes, or the row under it does not read: the item may be that window's, so no check waits for the row."""
    rows = [avenger(), *OTHERS[:5]]
    game.see(rows, bar=TOP)
    game.see([None] * 6, at(0, 20), bar=HIDDEN, dim=range(6))
    for _ in range(3):
        told = game.see(under(rows, *unread), at(0, x), bar=TOP, dim=unread)
    says(told, PAGE)
    game.see(rows, bar=TOP)
    assert game.checks == []


def test_a_page_that_was_turned_stays_turned_when_the_bar_comes_into_view_again(game):
    """The description is still the old one, of the page before."""
    first, second, end = [avenger(), *OTHERS[:5]], [avenger(900_000), *(opal(n) for n in range(601, 606))], (False, True, 186)
    game.see(first, at(0, 20), bar=TOP)
    game.see(second, at(0, 20), bar=end)
    game.see([None] * 6, at(0, 20), bar=HIDDEN, dim=range(6))
    for _ in range(3):
        game.see(second, at(0, 190), bar=end)
    assert game.checks == []


@pytest.mark.parametrize("x", [43, 201])
def test_without_the_hand_the_mouse_must_be_well_inside_the_text(game, x):
    """The box says where it is only to a pixel or two."""
    says(game.rest(under(ROWS, 0), at(3, x, hand=False)), ABOVE)
    assert game.checks == []


def test_a_bar_that_reads_for_the_first_time_leaves_the_page_unknown_and_says_so(game):
    """The page can have been turned while it did not read, so the row stays refused; but nothing says that the list changed."""
    rows = [avenger(), *OTHERS[:5]]
    game.rest([None] * 6, at(0, 20), bar=HIDDEN, dim=range(6))
    for _ in range(2):
        silent(game.see(rows, at(0, 190), bar=TOP))
    for _ in range(3):
        says(game.see(rows, at(0, 190), bar=TOP), PAGE)
    game.see(rows, bar=TOP)
    says(game.rest(rows, at(0, 190), bar=TOP), KEPT)


def test_a_bar_that_is_covered_under_an_open_description_is_no_change_either(game):
    rows = [avenger(), *OTHERS[:5]]
    game.rest(rows, at(0, 190), bar=TOP)
    game = List(LOOK)
    game.see(rows, at(0, 190), bar=TOP)
    told = [game.see([None] * 6, at(0, 20), bar=HIDDEN, dim=range(6)) for _ in range(5)]
    assert not any("changed" in line for lines, _ in told for line in lines)
    says(told[-1], PAGE)


def test_the_list_changed_goes_with_the_mouse():
    game = List(LOOK)
    game.rest([avenger(), *OTHERS[:5]], at(0, 190), bar=TOP)
    changed = [avenger(900_000), *(opal(n) for n in range(601, 606))]
    for _ in range(4):
        told = game.see(changed, at(0, 190), bar=(False, True, 186))
    says(told, CHANGED)
    silent(game.see(changed, bar=(False, True, 186)))


@pytest.mark.parametrize("into", [3, 20])
def test_the_inventory_that_opens_over_a_row_that_never_reads_is_not_that_row(game, into):
    """With no picture between: its piece is under the mouse, and the row lay in plain view until now."""
    game.rest(under(ROWS, 3), None)
    for _ in range(4):
        silent(game.see(under(ROWS, 2, 3, 4), at(3, 150, into), dim=(2, 3, 4)))
    assert game.checks == []


def test_a_row_that_never_reads_is_said_so_at_every_height():
    """Also where the description lies over the end of its price: the row above it shows that no window does."""
    for into in range(36):
        game = List(LOOK)
        game.rest(under(ROWS, 3), None)
        says(game.rest(under(ROWS, 3), at(3, 190, into), dim=under_the_box(3, 190, into)), UNREADABLE)


def test_the_lower_of_two_rows_that_the_mouse_can_be_on_is_asked_too(game):
    """Without the hand: the box fits the third row and the one above it, and only the upper one is such a piece."""
    rows = [None, opal(502), avenger(), opal(504), opal(505), opal(506)]
    hover = at(3, 100, 2, hand=False)
    says(List(LOOK).rest(rows, hover), KEPT)
    says(game.rest(rows, hover, dim=(3,)), ABOVE)
    assert game.checks == []


def test_without_the_hand_only_rows_well_above_are_asked_for_a_window(game):
    """The pointer lies somewhere on the rows next to the mouse, and nobody knows where."""
    says(List(LOOK).rest(ROWS, at(3, 100, 20, hand=False), dim=(2, 3)), KEPT)
    says(game.rest(ROWS, at(3, 100, 20, hand=False), dim=(1,)), OVER_A_ROW)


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
