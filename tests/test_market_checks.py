"""Checks of equipment under the mouse: which rows ask for a hover, which row a hover belongs to, how long a check holds and how it is kept
(work item 2026-12-22-market-analyzer-the-overlay-marks-shop-rows-whose-stats-need-a-hover; "criterion" and "rule" are its spec's).
Every seller and title here is invented."""

from __future__ import annotations

import json
import re
import sqlite3
from collections import Counter
from dataclasses import replace

import pytest

import shop_bar
from leafpeek import look
from leafpeek.plugin import Area, Text, Value
from leafpeek.plugin import Row as PanelRow
from leafpeek.plugins.market_analyzer import hovers, main, under_mouse
from leafpeek.plugins.market_analyzer.checks import Check, Checks, needs_hover
from leafpeek.plugins.market_analyzer.later import Earlier, Shown, follow, name_of
from leafpeek.plugins.market_analyzer.store import Store
from leafpeek.plugins.market_analyzer.visits import GONE, JOIN, WRITE_EVERY, Row, Visit
from leafpeek.tables import equipment
from on_overlay import on_display
from test_look import contrast
from test_market_analyzer import Game, listed, row, shop

ME = "Hero A"
SCROLLED = (("DEX", 9, 3), ("LUK", 10, 10), ("MaxMP", 5, 0), ("Weapon Def.", 83, 0))  # a Blue Avenger's, with no enhancement left
ALIKE = ("Work Gloves", "Green Headband")  # the same numbers fit both
CLEAN = (("DEX", 6, 0), ("MaxMP", 5, 0), ("Weapon Def.", 83, 0))  # with 10 left
GLOVES = (("Weapon Def.", 6, 0), ("Critical Rate", 1, 0))
WHOLE, TOP, HIDDEN = (True, True, 0), (True, False, 0), (None, None, None)  # the scroll bar: a list in sight whole, a longer one at its top, not read
LOOK = 0.25  # seconds between two pictures
CANOPY, VELLUM, BARK = (look.colour(name).hex for name in ("canopy", "vellum", "bark"))
UNKNOWN, WARNING = look.tone("unknown").fill.hex, look.tone("warning").fill.hex


def avenger(price=1_200_000, **given):
    return row("Blue Avenger", price, category="Equip", **given)


def opal(price=500, **given):
    return row("Opal", price, **given)


OTHERS = [opal(501), opal(502), opal(503), opal(504), opal(505), opal(506)]


def mouse(k, into=10, name="Blue Avenger", stats=SCROLLED, slots=0, at_edge=False, maker=False):
    """The description that shows while the mouse is `into` pixels below the top of row k, in the interface's pixels from the shop's window;
    a line naming the maker puts its name 24 pixels lower."""
    return {"name": name, "improved": None if name is None else 6, "gender": None, "type": None, "at_edge": at_edge, "enhancements": None if stats is None else slots,
            "stats": None if stats is None else [{"name": n, "total": t, "added": a} for n, t, a in stats],
            "place": [120, 156 + 40 * k + into + 36 + 24 * maker, 224, 200]}


class Play(Game):
    """Shows a shop and the description under the mouse, picture by picture."""

    def __init__(self, store=None, **given):
        super().__init__(store, **given)
        self.area = Area(100, 50, 512, 400, "", 1)

    def picture(self, rows, hover=None, bar=WHOLE, seller="Seller D", title="Made-up wares", player=ME, text_size=1.0, whole=None):
        """`whole` is the value of `descriptions`, which says less than `equipment_numbers` where something does not read."""
        placed = [None if r is None else {**r, "place": [5, 156 + 40 * n, 199, 36]} for n, r in enumerate(rows)]
        value = {**shop(placed, seller, title), "first_row_visible": bar[0], "last_row_visible": bar[1], "scroll_position": bar[2]}
        state = replace(self.state(value, player=player), text_size=text_size)
        if hover is not None or whole is not None:
            state.values["equipment_numbers"] = Value((hover,) if hover is not None else (), self.now, True)
            state.values["descriptions"] = Value(whole, self.now, whole is not None)
            state.areas["descriptions"] = Area(100, 50, 900, 700, "", 1)
        return state

    def look(self, rows, hover=None, seconds=LOOK, settings=None, shown=None, **given):
        """`shown`: the groups that the display hides or shows."""
        drawn = on_display(self.analyzer.rows(self.picture(rows, hover, **given), settings or {}), **(shown or {}))
        self.now += seconds
        return drawn

    def hover(self, rows, hover, pictures=2, **given):
        for _ in range(pictures):
            drawn = self.look(rows, hover, **given)
        return drawn

    @property
    def checks(self):
        return list(self.analyzer.visits.open.checks)

    @property
    def holding(self):
        return [c for c in self.checks if c.ended is None]


def labels(drawn):
    return [d for d in drawn if isinstance(d, Text)]


def marks(drawn, rows=6):
    """The first label beside each row, where it is a mark."""
    found = {(d.y - 206) // 40: d.text for d in reversed(labels(drawn))}
    return [found.get(k) if (found.get(k) or "").startswith(("hover", "could")) else None for k in range(rows)]


def panel(drawn):
    return [" ".join(str(part) for part in d.parts) for d in drawn if isinstance(d, PanelRow)]


def prices(checks):
    return [c.price for c in checks]


TO_CHECK = "hover to check"


# The mark (criteria 1, 2 and 10)

@pytest.mark.parametrize("own", [False, True])
@pytest.mark.parametrize("sold", [False, True])
def test_a_row_that_needs_a_hover_has_the_mark_before_its_values(own, sold):
    drawn = labels(Play().look([avenger(sold=sold)], seller=ME if own else "Seller D"))
    words, backing, value = (VELLUM, BARK, BARK) if sold else (CANOPY, UNKNOWN, "#ffffff")
    assert drawn[0] == Text(339, 218, TO_CHECK, words, 10, background=backing)
    assert drawn[1:] == [Text(drawn[1].x, 218, "1.20M, market -", VELLUM if sold else "#000000", 10, background=value)]
    assert drawn[1].x == pytest.approx(339 + (main.wide(TO_CHECK) + main.GAP) * 10)


def test_the_marks_can_be_read():
    assert main.MARK_TEXT == CANOPY and contrast(CANOPY, UNKNOWN) >= 4.5 and contrast(CANOPY, WARNING) >= 4.5 and contrast(VELLUM, BARK) >= 4.5


def test_other_items_and_unread_rows_have_no_mark():
    rows = [opal(), row("Leaf", 5, category=None), None, row("Hero's Gladius", 9, category=None), avenger()]
    assert marks(Play().look(rows)) == [None, None, None, TO_CHECK, TO_CHECK, None]


def test_every_piece_that_can_be_scrolled_needs_a_hover_and_no_other_name_does():
    assert all(needs_hover(piece.name) for piece in equipment.every())
    assert not any(needs_hover(name) for name in ("Opal", "Leaf", "Red Potion", ""))


@pytest.mark.parametrize("text_size, value", [(0.6, True), (1, True), (1.32, True), (1.33, None), (2.5, False)])
def test_the_mark_fits_at_every_text_size(text_size, value):
    drawn = labels(Play().look([avenger()], text_size=text_size))
    assert drawn[0].text == TO_CHECK and all(d.x + main.wide(d.text) * d.size <= 612 and d.y + main.TALL * d.size <= 450 for d in drawn)
    assert value is None or (len(drawn) == 2) is value


# The tie (criteria 3, 4 and 5)

def test_two_pictures_that_agree_make_a_check_and_the_mark_goes():
    game = Play()
    rows = [avenger(), *OTHERS[:2]]
    game.look(rows, mouse(0))
    assert game.checks == [] and marks(game.look(rows))[0] == TO_CHECK  # while the description is open it covers the labels
    game.hover(rows, mouse(0))
    check, = game.checks
    assert (check.name, check.price, check.stats, check.slots, check.improved, check.sold, check.ended) == ("Blue Avenger", 1_200_000, SCROLLED, 0, 6, False, None)
    assert [d.text for d in labels(game.look(rows))][:2] == ["DEX 9, LUK 10, 0 left", "1.20M, market -"]  # the values stay, behind what the piece is


def test_one_picture_drawn_or_sent_again_any_number_of_times_makes_no_check():
    game = Play()
    state = game.picture([avenger()], mouse(0))
    for _ in range(5):
        on_display(game.analyzer.rows(state, {}))
    for _ in range(5):  # a browser sends its last picture again: read again, and no second look
        game.now += LOOK
        again = replace(game.picture([avenger()], mouse(0)), new_picture_time=state.time)
        on_display(game.analyzer.rows(again, {}))
    assert game.checks == []
    game.look([avenger()], mouse(0))
    assert len(game.checks) == 1


@pytest.mark.parametrize("second", [mouse(0, into=12), mouse(0, stats=CLEAN, slots=10), mouse(0, name=None)])
def test_two_pictures_that_differ_make_no_check(second):
    game = Play()
    game.look([avenger()], mouse(0))
    game.look([avenger()], second)
    assert game.checks == []
    game.look([avenger()], second)
    assert len(game.checks) == 1


@pytest.mark.parametrize("bad", [mouse(0, stats=None), mouse(0, stats=(("DEX", 50, 1),)), mouse(0, slots=11)])
def test_numbers_that_do_not_read_or_fit_are_said_until_a_later_hover_works(bad):
    game = Play()
    game.look([avenger()], bad)
    assert marks(game.look([avenger()]))[0] == TO_CHECK
    game.hover([avenger()], bad)
    drawn = game.look([avenger()])
    assert labels(drawn)[0] == Text(339, 218, "could not read", CANOPY, 10, background=WARNING) and game.checks == []
    game.hover([avenger()], mouse(0))
    assert marks(game.look([avenger()]))[0] is None and len(game.checks) == 1


def test_could_not_read_goes_when_the_row_sells():
    game = Play()
    game.hover([avenger()], mouse(0, stats=None))
    assert marks(game.look([avenger()]))[0] == "could not read"
    assert marks(game.look([avenger(sold=True)]))[0] == TO_CHECK
    assert marks(game.look([avenger()]))[0] == TO_CHECK  # another piece, put up at the same price


def test_without_a_name_the_one_row_that_fits_is_taken_and_none_when_both_do():
    rows = [row("Work Gloves", 50_000, category="Equip"), avenger(), avenger(900_000)]
    near_top = 5  # so that the higher point is on the row above
    game = Play()
    game.hover(rows, mouse(1, near_top, name=None))
    assert prices(game.checks) == [1_200_000]
    game = Play()
    game.hover(rows, mouse(2, near_top, name=None))
    assert game.checks == []
    game = Play()  # and two items whose clean pieces are alike
    game.hover([row(name, 5 + n, category="Equip") for n, name in enumerate(ALIKE)], mouse(1, near_top, name=None, stats=(("Weapon Def.", 6, 0),), slots=5))
    assert game.checks == []


def test_a_piece_without_a_stored_category_is_checked():
    """Hero's Gladius is equipment, or an Etc item."""
    game = Play()
    game.hover([row("Hero's Gladius", 9, category=None)], mouse(0, name="Hero's Gladius", stats=(("Weapon Attack", 62, 0),), slots=7))
    assert [c.name for c in game.checks] == ["Hero's Gladius"]


NEIGHBOURS = {"another item": opal(), "another price": avenger(900_000), "alike": avenger(), "sold": avenger(900_000, sold=True), "unread": None}


@pytest.mark.parametrize("sold", [False, True])
@pytest.mark.parametrize("maker", [False, True])
@pytest.mark.parametrize("side", [-1, 1])
@pytest.mark.parametrize("kind", NEIGHBOURS)
def test_every_height_of_the_mouse_ties_its_own_row_or_none(kind, side, maker, sold):
    """Criterion 5: beside another item every height works; beside the same name 8 or 32 of the 36 do. The other price is never taken."""
    rows = [opal(501), opal(502), avenger(1_200_000, sold=sold), opal(503), opal(504)]
    rows[2 + side] = NEIGHBOURS[kind]
    found = 0
    for into in range(36):
        game = Play()
        game.hover(rows, mouse(2, into, maker=maker))
        assert prices(game.checks) in ([], [1_200_000]) and all(c.sold is sold for c in game.checks)
        if game.checks:
            assert game.checks[0].read and game.checks[0].spot == ("top", 2)
            found += 1
    assert found == (36 if kind == "another item" else 32 if (side == -1) == maker else 8)


# Which one row a description belongs to, for what is told alone (work item
# 2026-12-25-market-analyzer-hovering-a-shop-s-piece-that-was-checked-before-says-so-on-the-overlay-and-the-page-and-asks, section 2 of its spec)

def one_row(game):
    found = game.analyzer._places.one_row
    return found and (found[0].price, found[1])


@pytest.mark.parametrize("hand", [False, True])
@pytest.mark.parametrize("covered", [False, True])
@pytest.mark.parametrize("maker", [False, True])
@pytest.mark.parametrize("side", [-1, 1])
@pytest.mark.parametrize("kind", NEIGHBOURS)
def test_at_every_height_the_one_row_is_the_mouse_s_own_or_none(kind, side, maker, covered, hand):
    rows = [opal(501), opal(502), avenger(), opal(503), opal(504)]
    rows[2 + side] = NEIGHBOURS[kind]
    found = 0
    for into in range(36):
        game = Play()
        game.look(rows)
        game.look([None if covered and k > 1 else one for k, one in enumerate(rows)], (pointed if hand else mouse)(2, into, maker=maker))
        assert one_row(game) in (None, (1_200_000, ("top", 2)))
        found += one_row(game) is not None
    assert found == 36 if hand or kind == "another item" else 0 < found < 36


def test_there_is_no_one_row_where_the_place_or_the_rows_leave_it_open():
    def after(rows, hover, first=None, **given):
        game = Play()
        game.look(first or rows, bar=TOP)
        game.look(rows, hover, **{"bar": TOP, **given})
        return one_row(game)

    rows = [*OTHERS[:2], avenger(), *OTHERS[2:5]]
    two = [avenger(), *OTHERS[:4], avenger(900_000)]
    assert after(rows, None) is None
    for hover in (mouse(2), mouse(2, stats=None), mouse(2, name=None), mouse(2, at_edge=True), pointed(2, 10, name=None, stats=None)):
        assert after(rows, hover) == (1_200_000, ("top", 2))
    first = rows[2:] + rows[:2]  # the box covers the whole list
    assert after([None] * 6, mouse(0), first=first, bar=HIDDEN) == (1_200_000, ("top", 0))  # by the page before
    assert after([None] * 6, pointed(0, 10, name=None, stats=None), first=first, bar=HIDDEN) is None  # nothing says that it is still that page
    assert after(two, mouse(0, at_edge=True)) is None and after(two, mouse(5, at_edge=True)) == (900_000, ("top", 5))
    assert after([None, *rows[1:]], mouse(2)) is None  # another window can lie there
    assert after([*rows[:2], None, *rows[3:]], mouse(2), first=[*rows[:2], None, *rows[3:]]) is None  # it was never read
    assert after(rows, mouse(2, name="Opal", stats=None)) is None


@pytest.mark.parametrize("shown", [avenger(900_000), None])
@pytest.mark.parametrize("hand", [True, False])
def test_an_old_description_over_a_turned_page_has_no_one_row(hand, shown):
    game, hover = Play(), (pointed if hand else mouse)(2, 30)
    game.hover([avenger()] * 6, hover, bar=TOP)
    for _ in range(3):
        game.look([*OTHERS[:2], shown, *OTHERS[2:5]], hover, bar=(False, False, 93))
        assert one_row(game) is None and game.analyzer._places.unread_slot is None
    game.look([*OTHERS[:2], shown, *OTHERS[2:5]], {**hover, "enhancements": 1}, bar=(False, False, 93))  # it says something else now
    assert (one_row(game) if shown else game.analyzer._places.unread_slot) is not None


def test_a_page_is_turned_perhaps_where_the_bar_comes_back_with_another_page_or_list():
    game, hover, nothing = Play(), pointed(0, 10), [None] * 6
    places = game.analyzer._places
    for rows, bar in (([avenger(900_000), *(opal(n) for n in range(601, 606))], END), ([avenger(), *OTHERS[:5]], TOP)):
        game.look(rows, bar=bar)
    game.look(nothing, hover, bar=TOP)
    game.look(nothing, hover, bar=END)  # known in both pictures, though no row reads
    assert one_row(game) is None

    def again(rows, bar):
        game.look([avenger(), *OTHERS[:5]], bar=TOP)
        for at in (TOP, HIDDEN):
            game.look(nothing, hover, bar=at)
            assert one_row(game) == (1_200_000, ("top", 0)) and not places.perhaps_turned
        game.look(rows, hover, bar=bar)
        return one_row(game), places.perhaps_turned

    assert again(nothing, TOP) == ((1_200_000, ("top", 0)), False)
    assert again(nothing, END) == ((900_000, ("bottom", 0)), True)
    assert again([avenger(900_000), *OTHERS[:5]], TOP) == ((900_000, ("top", 0)), True)  # the same page of another list


def test_a_check_is_spoken_against_only_by_what_both_know():
    """The (+N) and the gender are read with the name. None is "not read" where the (+N) is None, and else "no gender"; a (+0) is "no (+N)"."""
    def agree(here, there):
        numbers = hovers.Numbers("Blue Avenger" if here[0] is not None else None, *here, "Overall", SCROLLED, 0)
        return numbers.agree(Check("Blue Avenger", None, 1_200_000, 1, SCROLLED, 0, *there, "Overall", 1.0))

    unread = None, None
    assert agree(unread, unread) and agree((6, None), unread) and agree((0, "M"), unread) and agree(unread, (6, "M"))
    for one in ((6, None), (0, None), (6, "M"), (0, "F")):
        for other in ((6, None), (0, None), (6, "M"), (0, "F")):
            assert agree(one, other) is (one == other)
    check = Check("Blue Avenger", None, 1_200_000, 1, SCROLLED, 0, None, None, None, 1.0)
    assert not hovers.Numbers("Blue Avenger", 6, None, None, CLEAN, 0).agree(check) and not hovers.Numbers(None, None, None, None, SCROLLED, 1).agree(check)
    assert not hovers.Numbers("Steel Shield", 6, None, None, SCROLLED, 0).agree(check) and hovers.Numbers("Blue Avenger", 6, None, None, None, None).agree(check)


def test_the_unread_slot_is_the_single_one_in_question_on_a_page_that_is_known():
    def after(rows, hover, **given):
        game = Play()
        game.look(rows, hover, **{"bar": TOP, **given})
        return game.analyzer._places.unread_slot

    rows = [*OTHERS[:2], None, None, None, None]
    assert after(rows, pointed(2, 10)) == after(rows, mouse(2, 30)) == ("top", 2)
    assert after(rows, mouse(2, 34)) is None  # the row below is in question too
    assert after(rows, pointed(2, 10), bar=HIDDEN) is None
    assert after([*OTHERS[:2], avenger(), None, None, None], pointed(2, 10)) is None
    assert after([None, OTHERS[1], None, None, None, None], pointed(2, 10)) is None


def test_one_named_counts_the_slots_of_every_page():
    def named(*pages, count):
        checks = Checks()
        for now, (page, rows) in enumerate(pages, 1):
            checks.see([Row(one["name"], None, "", one["price"], 1, 1, False) for one in rows], count == 1, [(page, k) for k in range(len(rows))], now, page, count, 1)
        return checks.one_named(lambda name: name == "Blue Avenger")

    first, second, last = ("top", [avenger(), *OTHERS[:5]]), ("93", OTHERS), ("bottom", OTHERS[:2])
    assert named(first, count=1) and named(first, second, last, count=3)
    assert not named(first, last, count=3)  # a page was not seen
    assert not named(first, second, ("bottom", [avenger(900_000)]), count=3) and not named(second, count=1)


PIECES = ["Blue Avenger", "Work Gloves", "Steel Shield", "Bazlud", "Red Headband", "Hero's Gladius"]
PIECES_FOR_SALE = [row(name, 1_000_000 + n, category="Equip") for n, name in enumerate(PIECES)]


# A row that is read only later (criteria 6 and 7; the plan's table)

LONG = {"six": (WHOLE, 6), "eight": (TOP, 6)}  # a list in sight whole, and one that goes on below


@pytest.fixture(params=LONG)
def bar(request):
    return LONG[request.param][0]


def under(rows, *covered):
    return [None if n in covered else r for n, r in enumerate(rows)]


THREE = [OTHERS[0], OTHERS[1], avenger(), OTHERS[2], OTHERS[3], OTHERS[4]]


@pytest.mark.parametrize("after, found", [(3.0, 1), (3.1, 0)])
def test_a_row_never_read_before_is_waited_for_three_seconds(bar, after, found):
    """Other rows are hovered meanwhile, which does not make the wait longer."""
    game = Play()
    game.look(under(THREE, 2, 3), bar=bar)
    game.look(under(THREE, 2, 3), mouse(2), bar=bar)
    game.look(under(THREE, 2, 3), mouse(2), bar=bar, seconds=1.0)
    game.look(under(THREE, 2, 3), mouse(1, name="Opal", stats=None), bar=bar, seconds=after - 1.0)
    assert game.checks == []
    game.look(THREE, bar=bar)
    assert len(game.checks) == found


def test_a_row_read_only_before_the_hover_makes_no_check(bar):
    game = Play()
    game.look(THREE, bar=bar)
    game.hover(under(THREE, 2, 3), mouse(2), bar=bar)
    game.look(under(THREE, 2, 3), bar=bar, seconds=5)
    assert game.checks == []
    game.look(THREE, bar=bar)
    assert game.checks == []
    game.hover(under(THREE, 2, 3), mouse(2), bar=bar)
    game.look(THREE, bar=bar)  # read again in time
    assert len(game.checks) == 1


@pytest.mark.parametrize("unknown, found", [((), 6), ((5,), 5)])
def test_rows_read_before_can_be_hovered_one_after_another_upward(bar, unknown, found):
    """3 seconds each, every description covering its row and those below; then the mouse leaves."""
    names = [row(name, 1_000_000 + n, category="Equip") for n, name in enumerate(PIECES)]
    game = Play()
    game.look(under(names, *unknown), bar=bar)
    for k in reversed(range(6)):
        for _ in range(12):
            game.look(names[:k] + [None] * (6 - k), piece(k), bar=bar)
    assert game.checks == []
    game.look(names, bar=bar)
    assert sorted(prices(game.checks)) == [1_000_000 + n for n in range(6) if n not in unknown] and len(game.checks) == found


def piece(k, into=10):
    """The mouse on row k of PIECES: a clean piece."""
    one = equipment.of(PIECES[k])[0]
    return mouse(k, into, PIECES[k], tuple((n, t, 0) for n, t in one.stats.items()), one.slots)


@pytest.mark.parametrize("after, found", [(3.0, 2), (3.1, 0)])
def test_the_longer_wait_ends_three_seconds_after_the_last_description_of_the_list(bar, after, found):
    names = [row(name, 1_000_000 + n, category="Equip") for n, name in enumerate(PIECES)]
    game = Play()
    game.look(names, bar=bar)
    game.hover(under(names, 5), piece(5), pictures=8, bar=bar)
    game.hover(under(names, 4, 5), piece(4), pictures=16, bar=bar)
    game.now += after - LOOK
    game.look(names, bar=bar)
    assert len(game.checks) == found


@pytest.mark.parametrize("other", [mouse(2, name="Steel Shield", stats=(("Weapon Def.", 80, 0),), slots=7), mouse(4, name="Opal", stats=None)])
def test_a_window_s_own_pieces_do_not_make_the_wait_longer(other):
    """A window lies over rows 3 to 6, with a Blue Avenger over row 3. The player goes on in the window for 4 seconds and closes it."""
    game = Play()
    game.look(THREE)
    game.hover(under(THREE, 2, 3, 4, 5), mouse(2))
    game.hover(under(THREE, 2, 3, 4, 5), other, pictures=16)
    game.look(THREE)
    assert game.checks == []


def test_while_the_description_hides_the_scroll_bar_only_the_hover_s_own_pictures_count():
    """A list of more than six rows, whose place is then not known (the owner's report of 2026-12-22)."""
    game = Play()
    game.look(THREE, bar=TOP)
    game.hover(THREE, mouse(2), bar=HIDDEN)
    assert prices(game.checks) == [1_200_000] and marks(game.look(THREE, bar=TOP))[2] is None
    game = Play()
    game.hover(under(THREE, 2), mouse(2), bar=HIDDEN)
    game.look(THREE, bar=HIDDEN)
    game.look(THREE, bar=TOP)
    assert game.checks == []


def test_while_the_place_is_unknown_a_row_must_read_alike_in_both_pictures():
    """The list scrolls by one under the resting mouse, while the description follows a picture late (the review of 2026-12-22)."""
    first, later = [avenger(), *OTHERS], [avenger(900_000), *OTHERS]
    game = Play()
    game.look(first[:6], bar=TOP)
    game.look([None, *first[1:6]], mouse(0), bar=HIDDEN)
    game.look([later[0], *[None] * 5], mouse(0), bar=HIDDEN)
    assert game.checks == []
    game.look([later[0], *[None] * 5], mouse(0), bar=HIDDEN)
    assert game.checks == []  # the same description still: it can be the old row's
    game.look(later[:6], bar=HIDDEN)
    game.hover([later[0], *[None] * 5], mouse(0), bar=HIDDEN)
    assert prices(game.checks) == [900_000]  # now two pictures agree


def test_a_list_at_another_place_in_the_second_picture_makes_no_check():
    game = Play()
    game.look(THREE, mouse(2), bar=(False, False, 40))
    game.look(THREE, mouse(2), bar=(False, False, 60))
    assert game.checks == []
    game.look(THREE, mouse(2), bar=(False, False, 60))
    assert game.checks == []  # the same description still
    game.look(THREE, bar=(False, False, 60))
    game.hover(THREE, mouse(2), bar=(False, False, 60))
    assert len(game.checks) == 1


# A page turned under the mouse: the game shows the old description for a moment more (the review of the hand, 2026-12-23)

FIRST, SECOND, MIDDLE = [avenger()] * 6, [avenger(900_000)] * 6, (False, False, 93)


@pytest.mark.parametrize("hand", [True, False])
@pytest.mark.parametrize("into", range(36))
def test_a_page_turned_under_a_resting_mouse_ties_the_old_description_to_no_row(into, hand):
    game, hover = Play(), (pointed if hand else mouse)(2, into)
    game.hover(FIRST, hover, bar=TOP)
    before = prices(game.checks)
    assert before == [1_200_000] or not hand
    game.hover(SECOND, hover, bar=MIDDLE, pictures=5)
    assert prices(game.checks) == before


def test_nor_when_the_mouse_moved_with_the_turn_or_the_bar_is_hidden():
    for bar in (MIDDLE, HIDDEN):
        game = Play()
        game.hover(FIRST, pointed(2, 10), bar=TOP)
        game.hover(SECOND, pointed(3, 12), bar=bar, pictures=3)
        assert prices(game.checks) == [1_200_000]


def not_seen(game, how, rows, bar):
    """A picture that does not say whether a description is open."""
    state = game.picture(rows, pointed(2, 10), bar=bar)
    numbers = state.values["equipment_numbers"]
    if how == "not read":
        state.values["equipment_numbers"] = replace(numbers, visible=False)
    elif how == "no area":
        del state.areas["descriptions"]
    else:
        state.values["equipment_numbers"] = replace(numbers, read_at=game.now - LOOK)
    on_display(game.analyzer.rows(state, {}))
    game.now += LOOK


@pytest.mark.parametrize("hand", [True, False])
@pytest.mark.parametrize("rows", [FIRST, [None] * 6])
@pytest.mark.parametrize("how", ["not read", "no area", "not looked at"])
def test_a_description_that_was_only_not_seen_in_a_picture_is_not_gone(how, rows, hand):
    for into in (2, 10, 18, 26, 33):
        for blanks in (1, 3):
            game, hover = Play(), (pointed if hand else mouse)(2, into)
            game.hover(FIRST, hover, bar=TOP)
            before = prices(game.checks)
            for _ in range(blanks):
                not_seen(game, how, rows, TOP)
            game.hover(SECOND, hover, bar=MIDDLE, pictures=3)
            assert prices(game.checks) == before
            not_seen(game, how, SECOND, MIDDLE)  # nor does it free the old one after the turn
            game.hover(SECOND, hover, bar=MIDDLE, pictures=3)
            assert prices(game.checks) == before


def test_a_description_moved_by_an_edge_is_gone_after_two_pictures_without_it():
    """The pointer can hide such a box's dot, and it then looks like none."""
    for blanks, made in ((1, [1_200_000]), (2, [1_200_000, 900_000])):
        game, hover = Play(), pointed(2, 10, at_edge=True)
        game.hover(FIRST, hover, bar=TOP)
        for _ in range(blanks):
            game.look(FIRST, bar=TOP)
        game.hover(SECOND, hover, bar=MIDDLE)
        assert prices(game.checks) == made


@pytest.mark.parametrize("gone", [True, False])
def test_after_a_turned_page_a_hover_counts_once_the_old_description_is_gone_or_says_something_else(gone):
    game = Play()
    game.hover(FIRST, pointed(2, 10), bar=TOP)
    game.look(SECOND, pointed(2, 10), bar=MIDDLE)
    if gone:
        game.look(SECOND, bar=MIDDLE)
        game.hover(SECOND, pointed(2, 10), bar=MIDDLE)
    else:
        game.hover(SECOND, pointed(2, 10, slots=3), bar=MIDDLE)
    assert prices(game.checks) == [1_200_000, 900_000]


def test_a_turned_page_whose_list_is_taken_for_another_one_ties_nothing_either():
    """`Places` forgets all then, and the description of before with it."""
    game = Play()
    game.hover(FIRST, pointed(2, 10), bar=TOP)
    game.analyzer.slots.number += 1
    game.hover(SECOND, pointed(2, 10), bar=MIDDLE, pictures=3)
    assert prices(game.checks) == [1_200_000]


def test_a_description_older_than_the_shop_s_picture_makes_no_check():
    game = Play()
    old = game.now
    for _ in range(3):
        state = game.picture([avenger()], mouse(0))
        state.values["equipment_numbers"] = replace(state.values["equipment_numbers"], read_at=old)
        on_display(game.analyzer.rows(state, {}))
        game.now += LOOK
    assert game.checks == []


def test_a_window_that_was_there_in_the_first_picture_makes_no_check():
    """Rule 6 asks it of both pictures."""
    game = Play()
    game.look(THREE)
    game.look(under(THREE, 0), mouse(2))
    game.look(THREE, mouse(2))
    assert game.checks == []
    game.look(THREE, mouse(2))
    assert len(game.checks) == 1


@pytest.mark.parametrize("top, clear", [(300, False), (50, True)])
def test_rows_between_the_description_and_the_hovered_row_may_be_covered_by_it(top, clear):
    """Row 1 is not read, and ends at 36. A box that reaches up to it can cover it."""
    places = tuple((0, 40 * k, 199, 36) for k in range(4))
    hover = hovers.Hover(hovers.Sight(((5, 130),), top, places, hovers.Numbers.of({}), False), "top", 1.0, frozenset(), {}, frozenset({0}), {})
    assert hover.clear_above(3) is clear and replace(hover, unread=frozenset()).clear_above(3)


@pytest.mark.parametrize("read", [True, False])
def test_a_hidden_bar_leaves_the_page_as_it_was(read):
    """Row 6 waits to be read again, and is, while the bar is hidden and every row is as that page had it."""
    names = [row(name, 1_000_000 + n, category="Equip") for n, name in enumerate(PIECES)]
    game = Play()
    game.look(names, bar=TOP)
    game.hover(under(names, 5), piece(5), bar=TOP)
    game.look(names, bar=HIDDEN)
    game.hover(names if read else under(names, 3), piece(3, 30), pictures=14, bar=HIDDEN)
    game.look(names, bar=TOP)
    assert [c.name for c in game.checks].count(PIECES[5]) == 1


def test_a_list_that_scrolls_between_two_pictures_that_hide_its_bar_makes_no_check():
    game = Play()
    game.look(THREE, mouse(2), bar=HIDDEN)
    game.look([*THREE[1:], avenger(900_000)], mouse(2), bar=HIDDEN)
    game.look([avenger(900_000)] * 6, mouse(2), bar=HIDDEN)
    assert game.checks == []


def test_a_waiting_row_is_looked_for_at_the_same_place_of_the_list():
    game = Play()
    at_top, down = [*OTHERS[:5], None], [*OTHERS[2:5], avenger(1_000), opal(7), avenger(900_000)]
    game.hover(at_top, mouse(5), bar=TOP)
    game.look(down, bar=(False, True, 90))
    assert game.checks == []
    game.look([*OTHERS[:5], avenger()], bar=TOP)
    assert prices(game.checks) == [1_200_000]


@pytest.mark.parametrize("others", [0, 40])
def test_another_price_since_makes_no_check(others):
    game = Play()
    game.look(THREE)
    game.hover(under(THREE, 2), mouse(2))
    if others:
        game.hover(under(THREE, 2), mouse(1, name="Opal", stats=None), pictures=others)
    game.look([*THREE[:2], avenger(900_000), *THREE[3:]])
    assert game.checks == []
    game.look(THREE)
    assert game.checks == []


def test_a_list_once_whole_that_no_longer_is_makes_no_check():
    """A row is added above while the bar is not read, and the list goes down by one."""
    high, low = avenger(), avenger(900_000)
    before = [high, high, high, low, opal(1), opal(2)]
    game = Play()
    game.look(under(before, 2, 3, 4, 5))
    game.hover([high, high, None, None, None, None], mouse(2, 30), bar=HIDDEN)
    game.look([high, high, low, opal(1), opal(2), opal(3)], bar=(False, True, 90))
    assert game.checks == []


@pytest.mark.parametrize("change", ["seller", "title", "more rows", "out of sight", "seller not told"])
def test_nothing_is_tied_across_another_shop_or_list(change):
    game = Play()
    covered = under(THREE, 2)
    game.hover(covered, mouse(2))
    later, given = [*THREE[:2], avenger(900_000), *THREE[3:]], {}
    if change == "seller":
        given["seller"] = "Seller E"
    elif change == "title":
        given["title"] = "Other wares"
    elif change == "more rows":
        later = [*later, opal(9)]
    elif change == "out of sight":
        game.show(None, LOOK)
    else:
        game.show(shop([opal()], None, title="Other wares"), LOOK)
    game.look(later, **given)
    assert game.checks == []
    game = Play()
    game.hover(covered, mouse(2))
    game.look(THREE)
    assert len(game.checks) == 1  # the same without the change


@pytest.mark.parametrize("read, found", [((), 0), ((0, 1), 1)])
def test_a_window_over_the_whole_list_ties_nothing(read, found):
    game = Play()
    game.look(THREE)
    seen = [r if n in read else None for n, r in enumerate(THREE)]
    game.hover(seen, mouse(2), pictures=4)
    game.look(THREE)
    assert len(game.checks) == found


def test_a_list_that_grew_under_the_description_gives_no_wrong_price():
    """Criterion 7: a seventh row put in above, for each of the 144 heights over four rows; none is tied before the rows are read again."""
    before = [avenger(1_000_000 + n) for n in range(6)]
    after = [avenger(2_000_000), *before[:5]]
    right = 0
    for k in range(1, 5):
        for into in range(36):
            game = Play()
            game.look(before)
            seen = after[:k] + [None] * (6 - k)
            game.hover(seen, mouse(k, into), bar=HIDDEN)
            assert game.checks == []
            game.look(after, bar=TOP)
            assert prices(game.checks) in ([], [after[k]["price"]])
            right += bool(game.checks)
    assert right == 0  # the bar of a list once whole now says that it goes on: all is forgotten


def test_a_description_at_the_edge_ties_nothing(bar):
    game = Play()
    game.look(THREE, bar=bar)
    game.hover(THREE, mouse(2, at_edge=True), bar=bar, pictures=4)
    game.look(THREE, bar=bar)
    assert game.checks == []


# The mouse's place from its hand

def pointed(k, into, **given):
    """As `mouse`, with the point the hand shows: `into` pixels below the top of row k, whatever the box says."""
    one = mouse(k, into, **given)
    return {**one, "mouse": (20, 156 + 40 * k + into)}


@pytest.mark.parametrize("maker", [False, True])
@pytest.mark.parametrize("sold", [False, True])
def test_with_the_hand_every_height_of_a_row_among_alike_ones_counts(maker, sold):
    """A shop full of one earring (the owner, 2026-12-22)."""
    rows = [avenger(sold=sold)] * 6
    for k in (0, 2, 5):
        for into in range(36):
            game = Play()
            game.hover(rows, pointed(k, into, maker=maker))
            assert [c.spot for c in game.checks] == [("top", k)]


def test_with_the_hand_a_box_that_the_edge_moved_counts(bar):
    game = Play()
    game.look(THREE, bar=bar)
    drawn = game.hover(THREE, pointed(2, 10, at_edge=True), bar=bar)
    assert [c.spot for c in game.checks] == [("top", 2)] and not [p for p in panel(drawn) if "edge" in p]


@pytest.mark.parametrize("into", [0, 18, 35])
def test_with_the_hand_too_an_unread_row_well_above_can_be_another_window(into):
    for above, made in ((None, 0), (opal(), 1)):
        game = Play()
        game.hover([above, *[avenger()] * 5], pointed(3, into))
        assert len(game.checks) == made


@pytest.mark.parametrize("into", [36, 39])
def test_a_hand_between_two_rows_or_on_another_item_ties_nothing(into):
    game = Play()
    game.hover([avenger()] * 3, pointed(1, into))
    game.hover([avenger(), opal(), avenger()], pointed(1, 10))
    assert game.checks == []
    rows = [avenger(), row("Bazlud", 5, category="Equip"), avenger()]
    assert marks(game.hover(rows, pointed(1, 10)))[1] in (None, TO_CHECK) and marks(game.look(rows))[1] == TO_CHECK  # nor "could not read"


def test_a_hand_that_moves_in_every_picture_ties_nothing_at_the_edge():
    game = Play()
    for into in (5, 9, 13, 17):
        game.look([avenger()] * 3, pointed(1, into, at_edge=True))
    assert game.checks == []


# Alike rows (criterion 8)

def seen(spots, page=None):
    """The checks of a visit that saw an alike row in each of these slots, and the row."""
    checks, one = Checks(), Row("Blue Avenger", None, "Equip", 5, 1, 1, False)
    checks.see([one] * len(spots), False, spots, 1.0, page)
    return checks, one


A, B, FAR = ("top", 0), ("top", 2), ("bottom", 2)


@pytest.mark.parametrize("second", [B, FAR])
def test_alike_rows_with_the_same_numbers_are_pieces_of_their_own(second):
    """The owner, 2026-12-22: every piece is hovered, since pieces of one kind are in different slots."""
    checks, one = seen([A, second])
    checks.add(check(one, spot=A))
    assert (checks.state(one, A), checks.state(one, second)) == (True, False)
    checks.add(check(one, spot=second))
    assert (checks.state(one, A), checks.state(one, second)) == (True, True) and len(list(checks)) == 2


def test_a_check_without_a_slot_counts_only_where_one_slot_has_such_a_row():
    checks, one = Checks(), blue()
    checks.see([one], True, [A], 1.0, "top", 1)
    checks.add(check(one))
    assert checks.state(one, A) is True
    checks.see([one, one], False, [A, FAR], 2.0)
    assert (checks.state(one, A), checks.state(one, FAR)) == (False, False)
    checks.add(check(one, spot=A))  # the same numbers: the same piece, now with its slot
    assert (checks.state(one, A), checks.state(one, FAR)) == (True, False) and [c.spot for c in checks] == [A]


def test_the_check_of_the_slot_itself_comes_before_one_read_later_whose_page_was_not_known():
    checks, one = Checks(), blue()
    checks.see([one], True, [A], 1.0, "top", 1)
    checks.add(check(one, slots=4, spot=A))
    checks.add(check(one, read=2.0))
    assert [(c.slots, c.ended) for c in checks] == [(4, None), (0, None)] and checks.held(one, A).slots == 4


def test_other_numbers_in_the_same_slot_replace_the_check():
    checks, one = seen([A, B])
    checks.add(check(one, spot=A))
    checks.add(check(one, slots=4, spot=A))
    assert [c.ended is None for c in checks] == [False, True] and checks.state(one, B) is False


def test_a_hover_in_vain_is_said_in_its_own_slot():
    checks, one = seen([A, B])
    checks.tried(one, A)
    assert (checks.state(one, A), checks.state(one, B)) == (None, False)
    checks.add(check(one, spot=A))
    assert checks.state(one, A) is True


def test_a_page_turned_while_the_bar_was_hidden_leaves_no_check_in_the_wrong_slot():
    """Two pages that look alike, as in a shop full of one earring."""
    checks, one = seen([A, B], "top")
    checks.add(check(one, spot=A))
    checks.see([one, replace(one, sold=True)], False, [A, B], 2.0)  # the bar is hidden: taken for the same page
    checks.add(check(one, slots=4, spot=A, read=2.0))
    checks.see([one, replace(one, sold=True)], False, [("bottom", 0), FAR], 3.0, "bottom")
    assert [(c.slots, c.spot, c.ended, c.sold) for c in checks] == [(0, A, None, False), (4, None, None, False)]
    assert (checks.state(one, A), checks.state(one, B), checks.state(one, ("bottom", 0))) == (True, False, False)


def test_the_same_page_after_a_hidden_bar_keeps_the_check_in_its_slot():
    checks, one = seen([A, B], "top")
    checks.see([one, one], False, [A, B], 2.0)
    checks.add(check(one, spot=B, read=2.0))
    checks.see([one, one], False, [A, B], 3.0, "top")
    assert (checks.state(one, A), checks.state(one, B)) == (False, True)


def test_a_hover_that_waits_while_the_page_turns_unseen_ties_nothing():
    rows = [avenger(), *OTHERS[:4], avenger()]
    game = Play()
    game.look(rows, bar=TOP)
    game.hover([None, *rows[1:]], mouse(0), bar=HIDDEN)
    game.look(rows, bar=(False, True, 186))
    game.look(rows, bar=TOP)
    assert game.checks == []


@pytest.mark.parametrize("bar, before, slot", [(WHOLE, None, 2), (TOP, None, 2), ((False, False, 93), None, 8), ((False, False, 124), None, 14),
                                               ((False, True, 186), None, None), ((False, True, 186), 93, 14)])
def test_a_check_is_kept_with_the_number_of_its_slot(bar, before, slot):
    """None at the bottom while nobody knows how many pages there are."""
    game = Play()
    if before:
        game.look([opal(700 + k) for k in range(6)], bar=(False, False, before))
    rows = [opal(), avenger(), *OTHERS[:4]]
    game.look(rows, bar=bar)
    game.hover(rows, mouse(1), bar=HIDDEN if bar != WHOLE else WHOLE)
    game.show(None, GONE + 1)
    game.show(None)
    assert game.store._db.execute("select slot from checks").fetchall() == [(slot,)]


def test_the_slot_is_told_once_the_number_of_pages_is_known():
    """Hovered on the last page first, and the page between seen later."""
    game, last = Play(), [opal(), avenger()]
    game.hover(last, mouse(1), bar=(False, True, 186))
    checks = game.analyzer.visits.open.checks
    assert [checks.slot(c) for c in checks] == [None]
    game.look([opal(700 + k) for k in range(6)], bar=(False, False, 93))
    assert [checks.slot(c) for c in checks] == [14] == [checks.copy().slot(c) for c in checks]


SLOTS = "select slot, certain, name, price, count, sold, read is not null from slots order by visit, slot"


def test_every_slot_that_was_read_is_kept_once_with_what_it_showed_last():
    game = Play()
    first = [avenger(), opal(500, count=9), None, opal(503), opal(504), opal(505)]
    game.hover(first, mouse(0), bar=TOP)
    game.look([opal(506), avenger(7)], bar=(False, True, 186))
    game.now += WRITE_EVERY
    game.look([opal(506), avenger(7)], bar=(False, True, 186))
    kept = lambda: game.store._db.execute(SLOTS).fetchall()  # noqa: E731
    assert [one[:2] for one in kept()] == [*((n, 1) for n in range(1, 7)), (7, 0), (8, 0)]  # `7?`
    assert kept()[2] == (3, 1, None, None, None, None, 0)  # in sight, and not read
    game.look([opal(700 + k) for k in range(6)], bar=(False, False, 93))
    game.look([avenger(sold=True), opal(500, count=4), *first[2:]], bar=TOP)
    game.show(None, GONE + 1)
    game.show(None)
    found = kept()
    assert [one[:2] for one in found] == [(n, 1) for n in range(1, 15)]
    assert found[0] == (1, 1, "Blue Avenger", 1_200_000, found[0][4], 1, 1) and found[1] == (2, 1, "Opal", 500, 4, 0, 0)
    assert game.store._db.execute("select distinct s.read = c.read from slots s join checks c on c.visit = s.visit and c.slot = s.slot").fetchall() == [(1,)]


def test_a_slot_keeps_what_it_showed_while_it_does_not_read_and_one_never_in_sight_is_not_kept():
    checks = Checks()
    checks.see([blue(1), None], False, on("top", 2), 1.0, "top", 2)
    checks.see([None, None], False, on("top", 2), 2.0, "top", 2)
    assert [(n, r and r.price, when) for n, _, r, when, _ in checks.slots()] == [(1, blue(1).price, 1.0), (2, None, 2.0)]
    checks.see([None, blue(2)], False, on("top", 2), 3.0, "top", 2)
    assert [(n, r and r.price, when) for n, _, r, when, _ in checks.slots()] == [(1, blue(1).price, 1.0), (2, blue(2).price, 3.0)]


def test_a_page_not_looked_at_since_a_piece_was_taken_out_before_it_is_not_kept():
    """Its rows moved up unseen: under their old numbers a later visit would take each for the one after it."""
    checks, top = Checks(), [*map(blue, range(11, 17))]
    checks.see(top, False, on("top", 6), 1.0, "top", 2)
    checks.see([blue(), blue()], False, on("bottom", 2), 2.0, "bottom", 2)
    checks.add(check(blue(), read=2.0, spot=("bottom", 1)))
    assert [found[0] for found in checks.slots()] == [*range(1, 9)] and checks.last_slot() == 8
    checks.see([*top[1:], blue()], False, on("top", 6), 3.0, "top", 2)
    assert [found[0] for found in checks.slots()] == [*range(1, 7)] and [checks.slot(c) for c in checks] == [None]
    assert checks.last_slot() is None
    checks.see([blue()], False, on("bottom", 1), 4.0, "bottom", 2)
    assert [found[0] for found in checks.slots()] == [*range(1, 8)] and checks.last_slot() == 7


def test_a_check_on_a_page_not_looked_at_since_a_removal_has_no_certain_number():
    """Three pages. The first two are seen again, which tells how many pages there are, and not yet what the last one shows now."""
    checks, rows = Checks(), [*map(blue, range(11, 24))]
    pages = (("top", 0), ("93", 6), ("bottom", 12))
    for now, (page, start) in enumerate(pages, 1):
        checks.see(rows[start:start + 6], False, on(page, len(rows[start:start + 6])), now, page, 3)
    checks.add(check(rows[12], read=3.0, spot=("bottom", 0)))
    assert [checks.slot(c) for c in checks] == [13]
    del rows[1]
    for now, (page, start) in enumerate((pages[0], pages[1], pages[1]), 4):
        checks.see(rows[start:start + 6], False, on(page, 6), now, page, None if page == "top" else 3, 1)
    assert checks.pages == 3 and [checks.slot(c) for c in checks] == [None]


def test_a_slot_that_a_shorter_list_no_longer_has_is_not_kept():
    checks = Checks()
    checks.see([blue(1), blue(2), blue(3)], False, on("top", 3), 1.0, "top", 1)
    assert [found[0] for found in checks.slots()] == [1, 2, 3]
    checks.see([blue(1), blue(3)], False, on("top", 2), 2.0, "top", 1)
    assert [(slot, shown.price, when) for slot, _, shown, when, _ in checks.slots()] == [(1, blue(1).price, 2.0), (2, blue(3).price, 2.0)]


def test_two_pieces_tied_in_one_picture_have_times_of_their_own():
    game = Play()
    rows = [avenger(), opal(), avenger()]
    game.look(rows)
    state = game.picture(rows)
    ties = [hovers.Tie(("top", k), main.row_of(rows[k]), hovers.Numbers.of(mouse(k)), True) for k in (0, 2)]
    game.analyzer._places.look = lambda *_: ties
    on_display(game.analyzer.rows(state, {}))
    assert len({c.read for c in game.checks}) == 2 == len(game.checks)


def test_a_write_by_an_older_leafpeek_leaves_the_slots_alone(tmp_path):
    """It knows no such table: a visit of its own has no slots, and those of others stay."""
    game = Play(Store(tmp_path / "scans.sqlite3"))
    game.look([avenger()])
    game.show(None, GONE + 1)
    game.show(None)
    before = game.store._db.execute(SLOTS).fetchall()
    game.store._db.execute("insert into visits (seller, started, seen, finished) values ('Seller E', 1, 1, 1)")
    game.store._db.commit()
    assert len(before) == 1 and game.store._db.execute(SLOTS).fetchall() == before
    assert game.store._db.execute("pragma foreign_key_check").fetchall() == []


def test_the_debugger_s_numbers_are_the_checks_slots():
    """The owner checks the numbers on the game, which prove something only while both plugins number alike, picture by picture."""
    from leafpeek.plugins.debugger.main import Remembered, items

    game, seen = Play(), Remembered()
    pages = {TOP: [opal(700 + k) for k in range(6)], (False, False, 93): [avenger(800 + k) for k in range(6)], (False, True, 186): [opal(900), avenger(901)]}
    for bar in [(False, True, 186), TOP, (False, False, 93), (False, True, 186), HIDDEN, TOP]:
        rows = pages.get(bar, pages[False, True, 186])
        state = game.picture(rows, bar=bar)
        on_display(game.analyzer.rows(state, {}))
        game.now += LOOK
        numbers = [d.text for d in on_display(items(state, memory=seen)) if isinstance(d, Text)]
        assert numbers == [game.analyzer.slots.text(k) for k in range(len(rows))]
    assert game.analyzer.slots.pages == 3


def test_an_older_table_of_checks_gets_the_slot(tmp_path):
    path = tmp_path / "market.sqlite3"
    Store(path).close()
    db = sqlite3.connect(path)
    db.execute("alter table checks drop column slot")
    db.close()
    store = Store(path)
    assert "slot" in {column[1] for column in store._db.execute("pragma table_info(checks)")}
    store.close()


X, Y, Z = opal(1), opal(2), opal(3)
P, Q = avenger(), avenger(900_000)


@pytest.mark.parametrize("own", [True, False])
@pytest.mark.parametrize("before, hovered, after, marked", [
    ([X, P, P, Y], 1, [P, P, Y], [1]),  # a row above is taken out: the check goes up with its piece
    ([X, P, P, Y], 2, [P, P, Y], [0]),
    ([X, P, Y, P], 3, [X, P, P], [1]),  # one between
    ([X, P, P, Y], 1, [X, P, Y], [1]),  # one of two alike: nobody can say which
    ([X, P, P, Y], 2, [X, P, Y], [1]),
    ([P, P, P], 0, [P, P], [0, 1]),
    ([X, Y, P, P], 2, [P, P], [1]),  # two rows at once
    ([X, P, Z, Y], 1, [X, Q, Z, Y], [1]),  # a new price in its slot
    ([X, P, P, Y], 1, [Z, P, P, Y], [2]),  # another item in a slot above: nothing moved
    ([X, P, Y], 1, [X, P, Y, P], [3]),  # one put up at the end
    ([avenger(sold=True), P, Y], 1, [P, Y], []),  # a sold piece is never for sale again, so it is the one that went
])
def test_a_check_moves_with_its_piece_when_a_row_is_taken_out(own, before, hovered, after, marked):
    """The Mac's review: with alike pieces below, the next one must not get the check of the one that moved up."""
    game, seller = Play(), ME if own else "Seller D"
    for _ in range(3):
        game.look(before, seller=seller)
    game.hover(before, mouse(hovered, 34 if hovered and before[hovered - 1]["name"] == before[hovered]["name"] else 10), seller=seller)
    assert len(game.holding) == 1
    for _ in range(4):
        drawn = game.look(after, seller=seller)
    assert [k for k, mark in enumerate(marks(drawn)) if mark] == marked


def blue(price=5, sold=False):
    return Row("Blue Avenger", None, "Equip", price, 1, 1, sold)


@pytest.mark.parametrize("alike", [True, False])
@pytest.mark.parametrize("moved", [True, False])
def test_a_removal_on_the_first_page_is_settled_when_the_next_is_seen(alike, moved):
    """Nobody saw whether the next page was read before or after the removal, so its own rows say it, and where they cannot, the check ends."""
    checks = Checks()
    first, second = [("top", k) for k in range(6)], [("bottom", k) for k in range(6)]
    top, bottom = [blue(50 + k) for k in range(6)], [blue(5 if alike else k) for k in range(6)]
    checks.see(top, False, first, 1.0, "top")
    checks.see(bottom, False, second, 2.0, "bottom")
    checks.add(check(bottom[3], read=2.0, spot=("bottom", 3)))
    checks.see([*top[1:], bottom[0]], False, first, 3.0, "top")
    checks.see([*bottom[1:], blue(99)] if moved else bottom, False, second, 4.0, "bottom")
    assert [c.spot for c in checks if c.ended is None] == ([] if alike else [("bottom", 3 - moved)])


def on(page, count):
    return [(page, k) for k in range(count)]


def looked(*rows, at=None, page="top"):
    """The checks of a visit whose first picture showed these rows, one of them checked."""
    checks = Checks()
    checks.see(rows, False, on(page, len(rows)), 1.0, page)
    if at is not None:
        checks.add(check(rows[at], spot=(page, at)))
    return checks


def test_a_piece_that_moved_up_unread_leaves_an_alike_one_to_be_hovered():
    checks = looked(blue(1), blue(2), blue(), *map(blue, (11, 12, 13)), at=2)
    checks.see([blue(2), None, *map(blue, (11, 12, 13)), blue()], False, on("top", 6), 2.0, "top")
    assert [(c.spot, c.ended) for c in checks] == [(("top", 1), None)] and checks.state(blue(), ("top", 5)) is False


def test_a_slot_on_the_last_page_is_not_certain_after_a_removal():
    """The shop can have one page fewer now."""
    checks = Checks()
    checks.see([blue()], False, on("bottom", 1), 1.0, "bottom", 3)
    checks.add(check(blue(), spot=("bottom", 0)))
    checks.see([blue()], False, on("bottom", 1), 2.0, "bottom")  # opened again: the number of pages stays known
    assert [checks.slot(c) for c in checks] == [13]
    checks.see([*map(blue, range(11, 17))], False, on("top", 6), 3.0, "top")
    checks.see([*map(blue, range(12, 18))], False, on("top", 6), 4.0, "top")
    assert [checks.slot(c) for c in checks] == [None]


def test_a_shorter_page_says_that_a_row_went_also_when_that_row_was_never_read():
    checks = Checks()
    checks.see([blue(), blue(), None], True, on("top", 3), 1.0, "top")
    checks.add(check(blue(), spot=("top", 0)))
    checks.see([blue(), blue()], True, on("top", 2), 2.0, "top")
    assert [c.ended for c in checks] == [2.0]


def test_a_piece_that_moved_to_the_page_before_has_no_slot_until_it_is_seen_there():
    checks = looked(*map(blue, range(6)), at=0, page="bottom")
    checks.see([*map(blue, range(1, 6)), blue(9)], False, on("bottom", 6), 2.0, "bottom")
    assert [(c.spot, c.ended) for c in checks] == [(None, None)]


def test_the_check_of_a_sold_piece_that_was_taken_out_stays():
    checks = looked(blue(1), blue(sold=True), blue(2), at=1)
    checks.see([blue(1), blue(2)], True, on("top", 2), 2.0, "top")
    assert [(c.sold, c.ended) for c in checks] == [(True, None)]


def test_a_hover_in_vain_is_not_said_of_the_piece_that_moved_into_its_slot():
    checks = looked(blue(1), blue(), blue(), blue(2))
    checks.tried(blue(), ("top", 1))
    checks.see([blue(), blue(), blue(2)], True, on("top", 3), 2.0, "top")
    assert checks.state(blue(), ("top", 1)) is False


def test_a_hover_in_vain_is_still_said_after_another_page():
    checks = looked(blue(), *map(blue, range(11, 16)))
    checks.tried(blue(), ("top", 0))
    checks.see([blue(30)], False, on("bottom", 1), 2.0, "bottom")
    assert checks.state(blue(), ("top", 0)) is None


def test_the_next_part_of_a_visit_knows_the_pages():
    later = looked(blue(), blue(), blue(), at=0).copy()
    later.see([blue(), blue()], True, on("top", 2), 2.0, "top")
    assert [c.ended for c in later] == [2.0]
    checks = looked(*map(blue, range(50, 56)))
    checks.see([blue()] * 6, False, on("bottom", 6), 2.0, "bottom")
    checks.add(check(blue(), read=2.0, spot=("bottom", 3)))
    checks.see([*map(blue, range(51, 56)), blue()], False, on("top", 6), 3.0, "top")
    later = checks.copy()
    later.see([blue()] * 6, False, on("bottom", 6), 4.0, "bottom")
    assert [c.ended for c in later] == [4.0]


# The review of the slots (2026-12-23)

def test_two_hovers_with_other_numbers_on_an_unknown_page_are_two_checks():
    checks, one = seen([None, None])
    checks.add(check(one))
    checks.add(check(one, slots=4, read=2.0))
    assert [(c.slots, c.spot, c.ended) for c in checks] == [(0, None, None), (4, None, None)]


def test_the_last_page_that_became_another_gives_its_check_to_no_other_piece():
    """13 rows with 7 and 13 alike, and 13 checked. One of 8 to 12 is taken out, and the last page shows 7 to 12."""
    checks = looked(blue(), at=0, page="bottom")
    checks.see([blue(), *map(blue, range(11, 16))], False, on("bottom", 6), 2.0, "bottom")
    assert checks.state(blue(), ("bottom", 0)) is False and [(c.spot, c.ended) for c in checks] == [(None, None)]


def test_a_last_page_with_all_other_rows_keeps_no_check():
    checks = looked(blue(1), blue(2), blue(), blue(3), at=2, page="bottom")
    checks.see([blue(7), blue(8), blue(), blue(9)], False, on("bottom", 4), 2.0, "bottom")
    assert checks.state(blue(), ("bottom", 2)) is False


def test_the_check_of_a_last_page_that_is_another_page_now_does_not_end():
    checks = looked(blue(1), blue(2), blue(), blue(3), at=2, page="bottom")
    checks.see([*map(blue, range(11, 17))], False, on("bottom", 6), 2.0, "bottom")
    assert [(c.spot, c.ended) for c in checks] == [(None, None)]


def test_the_last_page_of_a_list_that_became_longer_is_another_page():
    checks = Checks()
    checks.see([blue()], False, on("bottom", 1), 1.0, "bottom", 3)
    checks.add(check(blue(), spot=("bottom", 0)))
    checks.see([blue()], False, on("bottom", 1), 2.0, "bottom", 4)
    assert [c.spot for c in checks] == [None]


def test_a_piece_taken_out_of_the_first_page_ends_its_check():
    checks = looked(*map(blue, range(1, 7)), at=0)
    checks.see([*map(blue, range(2, 8))], False, on("top", 6), 2.0, "top")
    assert [c.ended for c in checks] == [2.0]


def test_a_loosened_check_ends_where_another_slot_showed_such_a_row():
    """Else the other one would count as checked once it is the only one left."""
    checks = Checks()
    checks.see([blue()], False, on("top", 1), 1.0, "top", 4)
    checks.see([blue()], False, on("62", 1), 2.0, "62", 4)
    checks.add(check(blue(), read=2.0, spot=("62", 0)))
    checks.see([blue(5)], False, on("93", 1), 3.0, "93", 3)
    checks.see([blue(6)], False, on("bottom", 1), 4.0, "bottom", 3)
    checks.see([blue()], False, on("top", 1), 5.0, "top", 3)
    assert checks.state(blue(), ("top", 0)) is False and [c.ended for c in checks] == [3.0]


def test_two_pages_loosened_at_once_know_of_each_other():
    checks = Checks()
    for k, page in enumerate(("62", "124")):
        checks.see([blue()], False, on(page, 1), 1.0 + k, page, 4)
        checks.add(check(blue(), read=1.0 + k, spot=(page, 0)))
    checks.see([blue(5)], False, on("93", 1), 3.0, "93", 3)
    assert [c.ended for c in checks] == [3.0, 3.0]


@pytest.mark.parametrize("before, after, kept", [
    ([blue(1), blue(2)], [blue(1), blue(2), blue(3)], True),
    ([blue(1), blue(2, sold=False)], [blue(1), blue(2, sold=True), blue(3)], True),
    ([blue(1), blue(2)], [blue(1), blue(2), blue(1)], False),  # the new row is alike
    ([blue(1), blue(2)], [None, blue(2), blue(3)], False),  # one does not read
    ([blue(1), blue(2, sold=True)], [blue(1), blue(2), blue(3)], False),  # what sold does not come back
    ([blue(1), blue(2)], [blue(4), blue(2), blue(3)], False),
    ([blue(1), blue(2)], [blue(1), blue(2), *map(blue, range(3, 7))], False),  # full: it can be the page before
])
def test_a_row_added_to_the_last_page_leaves_its_checks(before, after, kept):
    checks = looked(*before, at=0, page="bottom")
    checks.see(after, False, on("bottom", len(after)), 2.0, "bottom", None, 1)
    assert [(c.spot, c.ended) for c in checks] == [(("bottom", 0) if kept else None, None)]


def test_a_row_added_to_the_last_page_loosens_a_check_with_an_alike_row_elsewhere():
    checks = Checks()
    checks.see([blue(1)], False, on("top", 1), 1.0, "top")
    checks.see([blue(1)], False, on("bottom", 1), 1.5, "bottom")
    checks.add(check(blue(1), read=1.5, spot=("bottom", 0)))
    checks.see([blue(1), blue(2)], False, on("bottom", 2), 2.0, "bottom")
    assert [c.ended for c in checks] == [2.0]


def test_a_shop_that_has_one_page_now_has_no_slot_on_another():
    checks = Checks()
    checks.see([*map(blue, range(1, 7))], False, on("top", 6), 1.0, "top")
    checks.see([blue(7)], False, on("bottom", 1), 2.0, "bottom")
    checks.add(check(blue(7), read=2.0, spot=("bottom", 0)))
    for now in (3.0, 4.0):  # in the first of the two, the pieces have moved, and how many pages there are is not certain
        checks.see([*map(blue, range(2, 8))], True, on("top", 6), now, "top", 1, 1)
    assert [found[0] for found in checks.slots()] == [1, 2, 3, 4, 5, 6]
    assert checks.state(blue(7), ("top", 5)) is True


def test_two_places_of_the_bar_for_one_page_give_each_slot_once():
    """A thumb read one pixel off: else the visit could not be written."""
    checks = Checks()
    checks.see([blue(1)], False, on("93", 1), 1.0, "93", 3)
    checks.see([blue(2)], False, on("94", 1), 2.0, "94", 3)
    assert [(n, row.price, when) for n, _, row, when, _ in checks.slots()] == [(7, blue(2).price, 2.0)]


def test_another_number_of_pages_makes_the_checks_past_the_first_page_loose():
    checks = Checks()
    checks.see([blue(1)], False, on("top", 1), 1.0, "top", 4)
    checks.add(check(blue(1), spot=("top", 0)))
    checks.see([blue()], False, on("62", 1), 2.0, "62", 4)
    checks.add(check(blue(), read=2.0, spot=("62", 0)))
    checks.see([blue(9)], False, on("93", 1), 3.0, "93", 3)
    assert [c.spot for c in checks] == [("top", 0), None]


def test_a_shop_opened_again_has_an_unknown_number_of_pages():
    checks = Checks()
    checks.see([blue()], False, on("bottom", 1), 1.0, "bottom", 3, 0)
    checks.add(check(blue(), spot=("bottom", 0)))
    assert [checks.slot(c) for c in checks] == [13]
    checks.see([blue(1)], False, on("top", 1), 2.0, "top", None, 1)
    assert [checks.slot(c) for c in checks] == [None]


def test_a_check_without_a_slot_counts_only_once_every_page_was_seen():
    checks = Checks()
    checks.see([blue()], False, [None], 1.0)
    checks.add(check(blue()))
    checks.see([blue()], False, on("top", 1), 2.0, "top")
    assert checks.state(blue(), ("top", 0)) is False
    checks.see([blue()], False, on("top", 1), 2.0, "top", 2)
    checks.see([None], False, on("bottom", 1), 3.0, "bottom", 2)
    assert checks.state(blue(), ("top", 0)) is False  # a row there is not read
    checks.see([blue(7)], False, on("bottom", 1), 4.0, "bottom", 2)
    assert checks.state(blue(), ("top", 0)) is True


@pytest.mark.parametrize("before, at, after, left", [
    ([blue(), blue(), blue(3), blue()], 0, [blue(), blue()], []),  # two out at two places: any of the alike ones
    ([blue(1), blue(), blue(3), blue(4)], 1, [blue(), blue(4)], [("top", 0)]),  # the only one of its kind is itself
    ([blue(), blue(3)], 0, [blue(3)], []),  # taken out, with no page before the first
])
def test_a_check_after_pieces_were_taken_out_out_of_sight(before, at, after, left):
    checks = looked(*before, at=at)
    checks.see(after, True, on("top", len(after)), 2.0, "top")
    assert [c.spot for c in checks if c.ended is None] == left


def test_one_changed_row_among_alike_ones_can_be_a_removal():
    checks = looked(blue(1), *[blue()] * 5, at=2)
    checks.see([blue()] * 6, False, on("top", 6), 2.0, "top")
    assert [c.ended for c in checks] == [2.0]


def test_an_earlier_page_does_not_move_for_a_removal_on_a_later_one():
    checks = Checks()
    checks.see([blue()] * 6, False, on("top", 6), 1.0, "top")
    checks.add(check(blue(), spot=("top", 2)))
    checks.see([*map(blue, range(11, 15))], False, on("bottom", 4), 2.0, "bottom")
    checks.see([*map(blue, range(12, 15))], False, on("bottom", 3), 3.0, "bottom")
    checks.see([blue()] * 6, False, on("top", 6), 4.0, "top")
    assert [(c.spot, c.ended) for c in checks] == [(("top", 2), None)]


def test_a_sold_check_without_a_slot_stays_when_its_row_goes():
    checks = Checks()
    checks.see([blue(sold=True)], True, [None], 1.0)
    checks.add(check(blue(sold=True)))
    checks.see([blue(3)], True, [None], 2.0)
    assert [c.ended for c in checks] == [None]


def test_an_unread_row_where_the_mouse_would_be_with_the_maker_s_line_hides_the_labels():
    rows = [opal(), None, avenger(), opal()]
    drawn = labels(Play().look(rows, mouse(2, 4)))
    game = Play()
    assert marks(drawn)[2] is None and marks(game.look([opal(), opal(), avenger(), opal()], mouse(2, 4)))[2] == TO_CHECK


def test_hovers_change_nothing_else():
    """Criterion 12: the same pictures of the shop with and without hovers give the same listings, sales, market values and labels, but for those of the
    equipment itself, which has the prices of what was checked; also over a part of the own shop's visit."""
    scenes = [("Seller D", [avenger(), opal(500, count=9), avenger()]), ("Seller D", [avenger(sold=True), opal(500, count=4), avenger()]),
              (ME, [avenger(), opal(480), avenger(900_000)]), (ME, [avenger(sold=True), opal(480), avenger(900_000)]), (ME, [opal(480), avenger(900_000)])]
    told = []
    for hovers_too in (True, False):
        game, drawn, made = Play(), [], 0
        for seller, rows in scenes:
            for k in (0, 0, 0, 2, 2, 2):
                game.hover(rows, mouse(k) if hovers_too and k < len(rows) else None, seller=seller)
                made += len(game.checks)
                others = [k for k, one in enumerate(rows) if one["name"] == "Opal"]
                drawn.append([d for d in labels(game.look(rows, seller=seller)) if (d.y - 206) // 40 in others])
        game.show(None, GONE + 1)
        game.show(None)
        tables = [game.store._db.execute(f"select * from {table} order by rowid").fetchall() for table in ("visits", "listings", "sales")]
        told.append((drawn, tables))
        assert bool(made) is hovers_too
    assert told[0] == told[1] and all(told[0][0]) and len(told[0][1][0]) > 2 and told[0][1][2]


def test_the_middle_of_the_list_without_its_place_is_no_page():
    game = Play()
    game.hover([avenger(), *OTHERS[:5]], mouse(0), bar=(False, False, None))
    assert [c.spot for c in game.holding] == [None]


def test_a_row_not_read_before_leaves_the_page_unknown_while_the_bar_is_hidden():
    """The page can have turned to one that differs only there."""
    game = Play()
    game.look([None, *OTHERS[:5]], bar=TOP)
    game.hover([avenger(), *OTHERS[:5]], mouse(0), bar=HIDDEN)
    assert [c.spot for c in game.holding] == [None]


def test_the_page_is_not_certain_while_the_bar_is_hidden():
    """Two pages alike; the hover on the second one must not stay with the first."""
    game, rows = Play(), [avenger()] * 6
    game.look(rows, bar=TOP)
    game.hover(rows, mouse(0), bar=HIDDEN)
    assert [c.spot for c in game.holding] == [("top", 0)]
    game.look(rows, bar=(False, True, 186))
    assert [c.spot for c in game.holding] == [None]


def test_the_next_part_of_a_visit_knows_the_slots():
    checks, one = seen([A, B], "top")
    checks.add(check(one, spot=A))
    later = checks.copy()
    assert (later.state(one, A), later.state(one, B)) == (True, False)
    later.see([replace(one, sold=True), one], False, [A, B], 2.0, "top")
    assert [c.sold for c in later] == [True] and [c.sold for c in checks] == [False]


def test_a_row_that_sells_where_it_was_hovered_is_noticed_beside_one_sold_long_ago():
    """The sold one further down was counted before, so the number of sold rows does not rise."""
    game = Play()
    game.look([*OTHERS[:5], avenger(sold=True)], bar=(False, True, 90))
    game.hover([avenger(), *OTHERS[:5]], mouse(0), bar=TOP)
    assert [c.sold for c in game.holding] == [False]
    game.look([avenger(sold=True), *OTHERS[:5]], bar=TOP)
    assert [c.sold for c in game.holding] == [True]


def test_after_a_sale_the_other_row_is_checked_by_its_own_hover():
    game = Play()
    game.look([avenger(), opal(), avenger()], bar=TOP)
    rows = [avenger(sold=True), opal(), avenger()]
    game.look(rows, bar=TOP)
    game.hover(rows, mouse(2), bar=TOP)
    assert marks(game.look(rows, bar=TOP))[:3] == [TO_CHECK, None, None]


@pytest.mark.parametrize("sold", [False, True])
def test_each_of_two_alike_rows_needs_its_own_hover(sold):
    rows = [avenger(sold=sold), opal(), avenger(sold=sold)]
    game = Play()
    game.hover(rows, mouse(0))
    assert marks(game.look(rows))[:3] == [None, None, TO_CHECK]
    game.hover(rows, mouse(0, 14))  # the same row again
    assert marks(game.look(rows))[2] == TO_CHECK and len(game.checks) == 1
    game.hover(rows, mouse(2))
    assert marks(game.look(rows)) == [None] * 6 and len(game.holding) == 2


def check(one, slots=0, read=1.0, spot=None):
    return Check(one.name, one.id, one.price, one.per_bundle, SCROLLED, slots, 6, None, None, read, one.sold, spot=spot)


def test_one_sold_and_one_for_sale_at_a_price_each_have_their_own():
    rows = [avenger(), opal(), avenger(sold=True)]
    game = Play()
    game.hover(rows, mouse(2))
    assert marks(game.look(rows))[:3] == [TO_CHECK, None, None]
    game.hover(rows, mouse(0))
    assert marks(game.look(rows))[:3] == [None] * 3 and sorted(c.sold for c in game.checks) == [False, True]


# How long a check holds (criterion 9)

def checked(rows=None, k=0, **given):
    game = Play()
    game.hover(rows or [avenger(), *OTHERS[:2]], mouse(k), **given)
    assert len(game.holding) == 1
    return game


def test_a_check_holds_while_other_rows_change_and_for_the_shop_seen_again_within_a_minute():
    game = checked()
    assert marks(game.look([avenger(), opal(501, sold=True), opal(400)]))[0] is None
    game.show(None, GONE + 1)
    game.show(None, JOIN / 2)
    assert game.analyzer.visits.open is None
    assert marks(game.look([avenger(), opal(400)], title="Another title"))[0] is None and len(game.holding) == 1


def test_a_later_visit_does_not_ask_again():
    game = checked()
    game.show(None, GONE + 1)
    game.show(None, JOIN + 1)
    drawn = game.look([avenger(), avenger(900_000)])
    assert marks(drawn)[:2] == [None, TO_CHECK] and [d.text for d in labels(drawn)][:2] == ["DEX 9, LUK 10, 0 left", "1.20M, market -"]


def test_another_price_in_the_slot_asks_again_and_ends_the_check():
    game = checked()
    assert marks(game.look([None, *OTHERS[:2]]))[0] is None and game.holding  # not read, so it can still be there
    assert marks(game.look([avenger(900_000), None, opal(502)]))[0] == TO_CHECK
    assert not game.holding and game.checks[0].ended is not None


def test_a_single_checked_row_that_sells_in_its_place_keeps_its_check_as_sold():
    game = checked()
    assert marks(game.look([avenger(sold=True), *OTHERS[:2]]))[0] is None
    one, = game.checks
    assert one.sold and one.ended is None


def test_the_check_of_a_row_that_sells_goes_into_the_next_part_of_the_own_shop_s_visit():
    game = Play()
    rows, later = [avenger(), *OTHERS[:2]], [avenger(sold=True), *OTHERS[:2]]
    for _ in range(3):
        game.look(rows, seller=ME)
    game.hover(rows, mouse(0), seller=ME)
    first = game.analyzer.visits.open
    for _ in range(3):
        drawn = game.look(later, seller=ME)
    assert game.analyzer.visits.open is not first and marks(drawn)[0] is None
    one, = game.checks
    assert one.sold and one.ended is None and [c.read for c in first.checks] == [one.read]
    game.look(rows, seller=ME)
    game.show(None, GONE + 1)
    game.show(None)
    # the finished part says of the piece what its listing says, and so does its slot; the part that begins with the sale says sold
    assert game.store._db.execute("select visit, sold, ended from checks order by visit").fetchall() == [(1, 0, None), (2, 1, None)]
    assert game.store._db.execute("select sold, read is not null from slots where slot = 1 and visit = 1").fetchall() == [(0, 1)]
    assert [bool(sold) for sold, in game.store._db.execute("select sold from listings where name = 'Blue Avenger' order by visit")] == [False, True]


def test_a_piece_sold_before_the_part_began_stays_sold_in_the_part_before():
    """Two sales, one after the other: only the second begins the third part."""
    rows = [avenger(), opal(), avenger(900_000)]
    game = Play()
    for _ in range(3):
        game.look(rows, seller=ME)
    for k in (0, 2):
        game.hover(rows, mouse(k), seller=ME)
    for sold in (1, 2):
        for _ in range(3):
            game.look([avenger(sold=True), opal(), avenger(900_000, sold=sold == 2)], seller=ME)
    game.show(None, GONE + 1)
    game.show(None)
    assert game.store._db.execute("select visit, price, sold from checks order by visit, price desc").fetchall() == [
        (1, 1_200_000, 0), (1, 900_000, 0), (2, 1_200_000, 1), (2, 900_000, 0), (3, 1_200_000, 1), (3, 900_000, 1)]


def test_a_check_that_ended_stays_with_the_part_of_the_visit_it_ended_in():
    game = Play()
    rows = [avenger(), *OTHERS[:2]]
    for _ in range(3):
        game.look(rows, seller=ME)
    game.hover(rows, mouse(0), seller=ME)
    game.hover(rows, mouse(0, stats=CLEAN, slots=10), seller=ME)
    first = game.analyzer.visits.open
    for _ in range(3):
        game.look([avenger(), opal(501, sold=True), OTHERS[1]], seller=ME)
    assert game.analyzer.visits.open is not first
    assert [c.slots for c in first.checks] == [0, 10] and [c.slots for c in game.checks] == [10]


@pytest.mark.parametrize("sells", [0, 1])
def test_of_two_alike_rows_the_check_of_the_one_that_sells_goes_with_it(sells):
    rows = [avenger(), opal(), avenger()]
    game = Play()
    game.hover(rows, mouse(0))
    drawn = game.look([avenger(sold=sells == 0), opal(), avenger(sold=sells == 1)])
    assert [c.sold for c in game.holding] == [sells == 0] and marks(drawn)[:3] == [None, None, TO_CHECK]


@pytest.mark.parametrize("far", [avenger(sold=True), row("Topaz", 5, sold=True)])
def test_a_row_of_another_page_sold_long_ago_leaves_the_check(far):
    game = checked([avenger(), *OTHERS[:5]], bar=TOP)
    game.look([*OTHERS[:5], far], bar=(False, True, 186))
    assert [c.sold for c in game.holding] == [False]
    assert marks(game.look([avenger(sold=True), *OTHERS[:5]], bar=TOP))[0] is None
    assert [c.sold for c in game.holding] == [True]


def test_a_sold_row_s_check_stays_when_the_row_goes_and_counts_for_no_other_piece():
    game = Play()
    game.hover([avenger(sold=True), opal(), avenger()], mouse(0))
    assert marks(game.look([avenger(sold=True), opal(), avenger(sold=True)]))[:3] == [None, None, TO_CHECK]
    game.look([opal(), opal(7)])
    assert len(game.holding) == 1 and game.holding[0].ended is None
    assert marks(game.look([avenger(sold=True), opal(7)]))[0] == TO_CHECK  # another piece, sold in the same slot


def test_another_hover_that_reads_something_else_replaces_the_check_and_both_are_kept():
    game = checked()
    game.hover([avenger(), *OTHERS[:2]], mouse(0, stats=CLEAN, slots=10))
    old, new = game.checks
    assert old.ended is not None and new.ended is None and (old.slots, new.slots) == (0, 10)


# The group, the open descriptions and the panel's hints (criterion 11)

def test_hiding_the_group_takes_marks_and_hints_and_the_checks_are_made_all_the_same():
    game, off = Play(), {"checks": False}
    assert marks(game.look([avenger()]))[0] == TO_CHECK
    game.hover([avenger()], mouse(0), shown=off)
    drawn = Play().look([avenger()], shown=off)
    assert [d.text for d in labels(drawn)] == ["-", "1.20M, market -"] and len(game.checks) == 1
    alone = {"deals": False, "values": False, "own_prices": False}
    assert [d.text for d in labels(Play().look([avenger()], shown=alone))] == [TO_CHECK]
    assert labels(Play().look([avenger()], shown={**alone, **off})) == []


def test_the_marks_go_under_the_to_sell_dialog():
    game, rows = Play(), [avenger(1_000_000 + n) for n in range(6)]
    assert marks(game.look(rows, seller=ME)) == [TO_CHECK] * 6
    state = game.picture(under(rows, 0, 1, 2), seller=ME)
    state.values["player_shop"].value["covered"] = [True] * 3 + [None] * 3
    assert labels(on_display(game.analyzer.rows(state, {}))) == []


@pytest.mark.parametrize("name", ["Blue Avenger", None])
@pytest.mark.parametrize("stats", [SCROLLED, None])
def test_no_mark_lies_on_an_open_description(name, stats):
    """Its box begins above its name, and reaches the labels."""
    game, rows = Play(), [avenger(1_000_000 + n) for n in range(6)]
    drawn = game.look(rows, {**mouse(2, name=name, stats=stats), "place": [200, 300, 224, 60]})
    assert marks(drawn)[0] == TO_CHECK and marks(drawn)[3:5] == [None, None]


def test_a_box_without_a_name_is_taken_with_the_line_of_its_maker():
    """That line would be above the name, and over the label of row 3."""
    rows = [avenger(1_000_000 + n) for n in range(6)]
    drawn = Play().look(rows, {**mouse(2, name=None, stats=None), "place": [200, 280, 224, 60]})
    assert marks(drawn)[:3] == [TO_CHECK, TO_CHECK, None]


def with_labels(drawn):
    """The places of the rows that have a label."""
    return sorted({(d.y - 206) // 40 for d in labels(drawn)})


@pytest.mark.parametrize("named", [True, False])
@pytest.mark.parametrize("k", range(6))
def test_the_row_under_the_mouse_keeps_its_labels_since_the_box_is_below_the_mouse(k, named):
    """Asked by the owner on 2026-12-22. Only the first three pixels of a row are too near the box, and the rows below are under it."""
    rows = PIECES_FOR_SALE
    for into in range(36):
        hover = {**piece(k, into), **({} if named else {"name": None})}
        assert with_labels(Play().look(rows, hover)) == list(range(k + (into >= 3))), into
    game = Play()
    game.look(rows)
    assert with_labels(game.look(under(rows, k), piece(k))) == list(range(k + 1))  # the hand covers the row, which is remembered


def over_the_list(bars=(TOP, TOP), k=0, rows=PIECES_FOR_SALE, seller="Seller D"):
    """The mouse on row k while no row is read: on the first one, the hand hides that and the description the rest. Which rows have labels in that
    picture and the next."""
    game = Play()
    game.look(PIECES_FOR_SALE, bar=bars[0])
    one = None if k is None else {**piece(k), "mouse": (20, 166 + 40 * k)}
    return [with_labels(game.look([None] * len(rows), one, bar=bars[1], seller=seller)) for _ in range(2)]


@pytest.mark.parametrize("bar", [WHOLE, TOP, (False, False, 93), (False, True, 186)])
def test_the_first_row_keeps_its_labels_too_though_no_row_is_read_then(bar):
    assert over_the_list((bar, bar)) == [[0], [0]]


@pytest.mark.parametrize("given", [
    {"bars": (TOP, (False, False, 93))}, {"bars": (TOP, HIDDEN)}, {"bars": (HIDDEN, HIDDEN)}, {"bars": (TOP, (True, False, None))},  # it moved, or nothing says that it did not
    {"k": None}, {"k": 2},  # nothing says what covers the rows, or those above the mouse
    {"rows": PIECES_FOR_SALE[:5]}, {"seller": "Seller E"},
])
def test_but_not_where_anything_says_or_hides_that_the_list_moved(given):
    assert over_the_list(**given) == [[], []]


@pytest.mark.parametrize("into", [0, 10, 11, 12, 35])
def test_a_box_with_the_line_of_its_maker_hides_no_more_than_it_covers(into):
    rows = PIECES_FOR_SALE
    drawn = Play().look(rows, {**piece(2, into), "place": [120, 156 + 80 + into + 60, 224, 200]})
    assert with_labels(drawn) == [0, 1, 2] if into else [0, 1]


def test_where_the_line_of_the_maker_cannot_be_ruled_out_the_box_is_taken_with_it():
    alike = [avenger(1_000_000 + n) for n in range(6)]
    assert with_labels(Play().look(alike, mouse(2, 10))) == [0, 1]  # the row above has the same name, and the mouse can be on it
    assert with_labels(Play().look(alike, mouse(2, 30))) == [0, 1, 2]  # on row 3 either way
    assert with_labels(Play().look(PIECES_FOR_SALE, {**piece(2), "at_edge": True})) == [0, 1]  # the edge has moved the box
    assert with_labels(Play().look(PIECES_FOR_SALE, mouse(2, 10, name="Red Duke"))) == [0, 1]  # of no row here


@pytest.mark.parametrize("lower, kept", [(0, 2), (24, 2), (7, 1)])
def test_the_worn_item_s_box_beside_it_begins_as_high(lower, kept):
    """Its name is 24 pixels lower with a line of its maker's. At another height nothing is known of it."""
    game = Play()
    state = game.picture(PIECES_FOR_SALE, piece(2))
    worn = {**mouse(2, name="Red Duke"), "place": [120 + 238, piece(2)["place"][1] + lower, 224, 200]}
    state.values["equipment_numbers"] = Value((piece(2), worn), game.now, True)
    assert sum((d.y - 206) // 40 == 2 for d in labels(on_display(game.analyzer.rows(state, {})))) == kept  # the box reaches only the second label of the row


@pytest.mark.parametrize("rows, hover, said", [
    ([avenger()], mouse(0, at_edge=True), "Near the screen's edge: move the shop away"),
    ([avenger(), avenger(900_000)], mouse(0, 34), "Not sure which row: move up or down within it"),
    ([avenger(), avenger(900_000), *OTHERS[:4]], mouse(0, 34), "Not sure which row: move up or down within it"),
    ([None], mouse(0), "Move the mouse off the list to read the row")])
def test_the_panel_says_why_a_hover_made_no_check(rows, hover, said):
    game = Play()
    bar = HIDDEN if len(rows) == 6 else WHOLE
    game.look([r or avenger() for r in rows], bar=TOP if len(rows) == 6 else WHOLE)
    assert said not in panel(game.look(rows, hover, bar=bar))
    assert said in panel(game.look(rows, hover, bar=bar))
    assert said not in panel(game.look(rows, hover, bar=bar, shown={"checks": False}))
    game.look([r or avenger() for r in rows])
    game.now += 2
    assert said not in panel(game.look([r or avenger() for r in rows]))  # 2 seconds after the box closed (tests/test_market_under_mouse.py)


def test_no_hint_for_another_item_or_a_row_that_is_checked():
    game = Play()
    hints = {short for _, short in under_mouse.WORDS.values()}
    assert not hints & set(panel(game.hover([None, opal()], mouse(0, name="Opal", stats=None))))
    game = checked()
    assert not hints & set(panel(game.hover([None, *OTHERS[:2]], mouse(0))))


def test_the_panel_does_not_say_that_numbers_were_not_read_when_they_were():
    """A Bazlud whose speed word did not read: `descriptions` has no stats, `equipment_numbers` has."""
    numbers = mouse(0, name="Bazlud", stats=(("Weapon Attack", 62, 0),), slots=7)
    whole = [{"name": "Bazlud", "improved": 0, "gender": None, "id": None, "equipment": None, "place": numbers["place"], "at_edge": False}]
    shown = [row("Bazlud", 5, category="Equip")]
    game = Play()
    said = panel(game.hover(shown, {**numbers, "stats": None}, whole=whole))
    assert "Bazlud: its stats did not read" in said and main.NO_COST not in said


def test_the_panel_says_that_a_scrolled_piece_has_no_cost_to_make_for_as_long_as_the_mouse_is_on_it():
    """Its speed word did not read: `descriptions` has no stats, `equipment_numbers` has. The page names it."""
    def look(game, improved, into=10, at_edge=False):
        numbers = {**mouse(0, into, name="Bazlud", stats=(("Weapon Attack", 62, 0),), slots=4, at_edge=at_edge), "improved": improved}
        whole = [{"name": "Bazlud", "improved": improved, "gender": None, "id": None, "equipment": None, "place": numbers["place"], "at_edge": at_edge}]
        return panel(game.look([row("Bazlud", 5, category="Equip")], numbers, whole=whole))

    game = Play()
    for _ in range(5):
        assert look(game, 3).count(main.NO_COST) == 1
        assert game.analyzer._not_priced == "Can't price Bazlud: its description was not read in full"
    assert main.NO_COST not in panel(game.look([row("Bazlud", 5, category="Equip")])) and game.analyzer._not_priced is None
    assert look(game, 3).count(main.NO_COST) == 1  # and again the next time
    assert len(main.NO_COST) <= under_mouse.LETTERS
    assert main.NO_COST not in look(Play(), 0)  # a clean piece has none in any case
    # Nor has a piece that is in no row of the shop, such as one in the player's own bag, or one whose box the picture's edge has moved
    assert main.NO_COST not in look(Play(), 3, into=-400) and main.NO_COST not in look(Play(), 3, at_edge=True)


# What is kept (criterion 12)

STORED = "select name, price, per_bundle, stats, slots, improved, ended, sold from checks"


def test_the_checks_are_written_with_their_visit_the_ended_ones_too():
    game = checked()
    game.hover([avenger(), *OTHERS[:2]], mouse(0, stats=CLEAN, slots=10))
    game.show(None, GONE + 1)
    game.show(None)
    old, new = game.store._db.execute(STORED + " order by read").fetchall()
    assert (json.loads(old[3]), old[4], old[7]) == ([list(s) for s in SCROLLED], 0, 0) and old[6] is not None
    assert new[:3] == ("Blue Avenger", 1_200_000, 1) and json.loads(new[3]) == [list(s) for s in CLEAN] and new[4:] == (10, 6, None, 0)


def test_hovers_change_nothing_else_that_is_recorded():
    kept = []
    for hover in (None, mouse(0)):
        game = Play()
        for rows in ([avenger(), opal(500, count=5)], [avenger(sold=True), opal(500, count=2)]):
            game.hover(rows, hover, pictures=4)
            game.show(None, GONE + 1)
            game.show(None, JOIN + 1)
        kept.append([game.store._db.execute(f"select * from {table}").fetchall() for table in ("visits", "listings", "sales")])
        found = game.store._db.execute("select count(*) from checks").fetchone()[0]
        assert bool(found) is (hover is not None)
    assert kept[0] == kept[1] and kept[0][2]


def test_an_older_database_gets_the_table_and_keeps_its_rows(tmp_path):
    path = tmp_path / "scans.sqlite3"
    store = Store(path)
    listed(store, "Seller E", "Opal", 5, 1000.0)
    rows = [store._db.execute(f"select * from {table}").fetchall() for table in ("visits", "listings", "sales")]
    store._db.execute("drop table checks")
    store._db.execute("drop table slots")
    store._db.commit()
    store.close()
    before = path.read_bytes()
    reading = Store.read_only(path)
    assert reading.counts() == (1, 1)
    reading.close()
    assert path.read_bytes() == before
    store, notice = Store.opened(path)
    assert notice == "" and store._db.execute("select count(*) from checks").fetchone() == store._db.execute("select count(*) from slots").fetchone() == (0,)
    assert rows == [store._db.execute(f"select * from {table}").fetchall() for table in ("visits", "listings", "sales")]
    store.close()


def test_after_a_refused_write_each_check_is_stored_once(tmp_path):
    store = Store(tmp_path / "scans.sqlite3")
    store._db.execute("pragma busy_timeout = 0")
    game = Play(store)
    rows = [avenger(), *OTHERS[:2]]
    game.look(rows)
    other = sqlite3.connect(tmp_path / "scans.sqlite3", isolation_level=None)
    other.execute("begin immediate")
    game.now += WRITE_EVERY
    game.hover(rows, mouse(0))
    assert len(game.checks) == 1
    other.execute("rollback")
    other.close()
    game.now += WRITE_EVERY
    for _ in range(3):
        game.look(rows, seconds=WRITE_EVERY)
    assert len(store._db.execute(STORED).fetchall()) == 1
    game.analyzer.close()


# What an earlier visit saw (`Store.earlier`)

DAY = 86400.0


def visited(day, *pages, seller="Seller D", title="Made-up wares", map="Free Market <1>", server=None, **given):
    """A visit of an hour on that day; each page is its rows, and the numbers of those that were hovered."""
    began = day * DAY
    visit = Visit(seller, title, server, None, map, began, began + 3600, **given)
    for number, (place, rows, hovered) in enumerate(pages):
        when = began + 60 * (number + 1)
        spots = on(place or "top", len(rows)) if place else [None] * len(rows)
        visit.checks.see(rows, False, spots, when, place)
        visit.add(Counter(row for row in rows if row is not None))
        for k in hovered:
            visit.checks.add(check(rows[k], slots=k, read=when + k, spot=spots[k]))
    return visit


def kept(*visits, store=None):
    store = store or Store(":memory:")
    for visit in visits:
        store.write(visit, True, [], {})
    return store


def days(store, visit):
    """The days of the visits that `earlier` finds, by the time their checks were read."""
    return [int(next(shown.check.read for shown in one.slots.values() if shown.check) // DAY) for one in store.earlier(visit)]


ONE_ROW = ("top", [blue()], (0,))


def test_an_earlier_visit_is_what_its_slots_showed_and_what_was_hovered_there():
    rows = [blue(), blue(6, sold=True), None, Row("Opal", None, "Etc", 7, 1, 3, False)]
    first = visited(1, ("top", rows, (1,)), ("bottom", [blue(8)], (0,)))
    ended = visited(1.5, ("top", [blue()], (0,)), ("top", [blue(9)], ()))
    store = kept(first, ended)
    newer, older = store.earlier(visited(2))
    sold, last = (replace(c, spot=None) for c in first.checks)
    assert older == Earlier({1: Shown(((blue().name, 5, 1), False)), 2: Shown(((blue().name, 6, 1), True), True, sold), 3: Shown(None),
                             4: Shown((("Opal", 7, 1), False)), 7: Shown(((blue().name, 8, 1), False), False, last)}, sold=frozenset({name_of(sold)}))
    assert newer == Earlier({1: Shown(((blue().name, 9, 1), False))}, ended=frozenset(map(name_of, ended.checks)))


@pytest.mark.parametrize("pages, loose", [
    ([(None, [blue()], (0,))], 1),
    ([("top", [blue(1)], (0,)), (None, [blue()], (0,))], 1),
    ([("top", [blue(1)], (0,)), (None, [blue(sold=True)], (0,))], 0),  # a sold one can be gone from the shop, which nobody would see
    ([("bottom", [blue(1)], (0,))], 0),  # `7?`: its slot names it
    ([("top", [blue(sold=True)], (0,)), ("top", [blue(1)], ())], 0),  # sold, and its slot shows something else
    ([("bottom", [blue(1), blue(sold=True)], (1,)), ("bottom", [blue(1), blue()], ())], 0),  # the same where the number is not certain
])
def test_a_check_without_a_slot_of_an_earlier_visit(pages, loose):
    found, = kept(visited(1, *pages)).earlier(visited(2))
    assert len(found.loose) == loose and all(name_of(c)[1] == 5 for c in found.loose)


def test_a_check_that_the_earlier_visit_only_took_over_is_not_its_own():
    """It is written with the visit too, but was read before that began: only the visit in which it was read says where."""
    visit = visited(3, ("top", [blue()], ()))
    visit.checks._held.append(check(blue(), read=1 * DAY))
    found, = kept(visit).earlier(visited(4))
    assert found.loose == () and found.slots[1].check is None


def test_a_sold_check_that_ended_is_told_as_sold_all_the_same():
    """Hovered again, the sold piece read otherwise."""
    visit, at = visited(1, ("top", [blue(sold=True)], (0,))), ("top", 0)
    visit.checks.add(check(blue(sold=True), slots=4, read=1.01 * DAY, spot=at))
    found, = kept(visit).earlier(visited(2))
    ended, holds = map(name_of, visit.checks)
    assert found.ended == {ended} and found.sold == {ended, holds}


def test_a_visit_from_before_slots_were_stored_says_what_it_listed():
    store = kept(visited(1, ("top", [blue(), blue(), blue(7, sold=True)], (0, 2))))
    store._db.execute("delete from slots")
    found, = store.earlier(visited(2))
    assert (found.slots, dict(found.listings), len(found.loose)) == ({}, {(blue().name, 5, 1): 2, (blue().name, 7, 1): 1}, 2)


def test_the_earlier_visits_go_back_while_no_two_lie_more_than_seven_days_apart():
    store = kept(*(visited(day, ONE_ROW) for day in (1, 5, 10)))
    assert days(store, visited(15)) == [10, 5, 1]
    assert days(kept(visited(1, ONE_ROW)), visited(9)) == []
    assert days(kept(visited(1, ONE_ROW)), visited(8)) == [1]  # it ended an hour after it began, less than 7 days before
    assert days(kept(*(visited(day, ONE_ROW) for day in (1, 9, 12))), visited(15)) == [12, 9]


@pytest.mark.parametrize("between, found", [
    ({}, [3, 2, 1]), ({"title": "Other wares"}, [3]), ({"map": "Free Market <2>"}, [3]),
    ({"title": ""}, [3, 2, 1]), ({"map": None}, [3, 2, 1]),  # not read: it says nothing of another title or map
    ({"seller": "Seller E"}, [3, 1]), ({"server": "Other"}, [3, 1]),
])
def test_another_title_or_map_in_between_ends_the_chain(between, found):
    store = kept(visited(1, ONE_ROW), visited(2, ONE_ROW, **between), visited(3, ONE_ROW))
    assert days(store, visited(4)) == found


def test_without_a_title_of_its_own_a_visit_has_no_earlier_ones_and_without_a_map_every_map_counts():
    store = kept(visited(1, ONE_ROW))
    assert days(store, visited(2, title="")) == [] and days(store, visited(2, map=None)) == [1]


def test_a_visit_is_not_its_own_earlier_one_nor_one_still_open():
    visit = visited(2, ONE_ROW)
    store = kept(visited(1, ONE_ROW), visit)
    assert days(store, visit) == [1]
    store.write(visited(3, ONE_ROW), False, [], {})
    assert days(store, visited(4)) == [2, 1]


def test_the_earlier_visits_are_the_same_after_a_second_write_and_in_the_database_opened_anew(tmp_path):
    first = visited(1, ("top", [blue(), blue(6)], (0, 1)))
    two = replace(next(iter(first.checks)), stats=CLEAN)  # of one time, and other stats: another piece
    first.checks._held.append(replace(two, spot=None))
    store = kept(first, visited(2, ONE_ROW), store=Store(tmp_path / "scans.sqlite3"))
    found = store.earlier(visited(3))
    assert [len(one.loose) for one in found] == [0, 1] and found[1].loose[0].stats == CLEAN
    kept(first, store=store)
    assert store.earlier(visited(3)) == found
    store.close()
    store = Store(tmp_path / "scans.sqlite3")
    assert store.earlier(visited(3)) == found
    store.close()


def test_the_checks_of_a_visit_are_found_by_an_index(tmp_path):
    path = tmp_path / "scans.sqlite3"
    store = Store(path)
    store._db.execute("drop index checks_by_visit")
    store.close()
    store = Store(path)  # an older database gets it
    plan = store._db.execute("explain query plan select * from checks where visit = 1").fetchall()
    assert "checks_by_visit" in plan[0][-1]
    store.close()


@pytest.mark.parametrize("change", ["drop table checks", "drop table slots", "alter table checks drop column slot"])
def test_an_older_database_opened_for_reading_only_does_not_change(change, tmp_path):
    path = tmp_path / "scans.sqlite3"
    store = kept(visited(1, ONE_ROW), store=Store(path))
    store._db.execute(change)
    store._db.commit()
    store.close()
    before = path.read_bytes()
    reading = Store.read_only(path)
    assert [one["name"] for one in reading.listings()] == [blue().name]
    reading.close()
    assert path.read_bytes() == before
    store = Store(path)  # opened for writing it gets what is missing, and a visit without slots still says what it listed
    found, = store.earlier(visited(2))
    assert found.slots or found.listings
    store.close()


# Later visits of the same shop (criteria 13 to 18)

MIDDLE, END = (False, False, 93), (False, True, 186)


def numbers(n):
    """Stats that fit a Blue Avenger, and say which hover read them."""
    return (("DEX", 6 + n, n), *CLEAN[1:])


def letters(text):
    """Each letter is a Blue Avenger at a price of its own; a small one is sold, and `.` does not read."""
    return [None if one == "." else avenger(ord(one.upper()) * 1000, sold=one.islower()) for one in text]


def paged(text):
    """The pages of a shop with their scroll bars: `AB` is in sight whole, `ABCDEF GH` is its first and its last page, `ABCDEF|GHIJKL|MN` has one more
    between, and an empty part is a page not looked at."""
    parts = re.split("[ |]", text)
    bars = (WHOLE,) if len(parts) == 1 else (TOP, END) if " " in text else (TOP, MIDDLE, END)
    return [(bar, letters(part)) for bar, part in zip(bars, parts, strict=True) if part]


class Shop(Play):
    """One shop, visited on several days."""
    place = "Free Market <1>"

    def __init__(self, store=None):
        super().__init__(store, now=0.0)

    def state(self, value, **given):
        return super().state(value, map_name=self.place, **given)

    def come(self, day, text, hover=(), stay=False, first=None, **given):
        """A visit on that day, in which these rows are hovered (their places in `text` from 1; True: every one), each reading its place as its numbers.
        Gives what each row's check read, None for a row that asks. `first`: what the first picture shows otherwise."""
        self.now = max(self.now, day * DAY)  # a second call for a day goes on with its visit
        if first is not None:
            bar, rows = paged(text)[0]
            self.look(rows, bar=bar, **{**given, **first})
        self.see(text, hover, **given)
        found = self.see(text, **given)
        if not stay:
            self.leave()
        return found

    def see(self, text, hover=(), read=None, **given):
        """Each page once; `read` is what a hover reads in place of the row's place."""
        found, place = [], 0
        for bar, rows in paged(text):
            drawn = marks(self.look(rows, bar=bar, **given))
            for k, row in enumerate(rows):
                place += 1
                if hover is True or place in hover:
                    self.hover(rows, pointed(k, 10, stats=numbers(read or place)), bar=bar, **given)
                spot = self.analyzer.slots.spot(k)
                held = [c.stats[0][2] for c in self.checks if c.ended is None and c.spot == spot and row and c.key == ((row["name"], row["price"], 1), row["sold"])]
                assert row is None or hover or (drawn[k] is None) is (len(held) == 1), (text, place, held)
                found.append(held[0] if held else None)
        return found

    def leave(self):
        self.show(None, GONE + 1)
        self.show(None)

    def rows_of(self, query):
        return self.store._db.execute(query).fetchall()


def two(then, now, days=(1, 2), **given):
    """What the rows of the second visit have from the first, in which every row was hovered."""
    shop = Shop()
    shop.come(days[0], then, True)
    return shop.come(days[1], now, **given)


NOBODY = [None]


@pytest.mark.parametrize("own", [False, True])
def test_a_piece_checked_in_an_earlier_visit_keeps_its_check_for_sale_and_sold(own):
    shop, seller = Shop(), {"seller": ME} if own else {}
    for _ in range(2):
        shop.come(1, "ABB", stay=True, **seller)
    assert shop.come(1, "ABB", True, **seller) == [1, 2, 3]
    assert shop.come(2, "AbB", **seller) == [1, 2, 3]  # the first of two alike ones sold: each keeps its own
    assert shop.rows_of("select stats, sold from checks where visit = (select max(id) from visits) order by slot") == [
        (json.dumps(numbers(n)), int(n == 2)) for n in (1, 2, 3)]


@pytest.mark.parametrize("given, expected", [
    ({"title": "Other wares"}, NOBODY * 3), ({"title": ""}, NOBODY * 3), ({}, [1, 2, 3]),
    ({"first": {"title": "Made-up wores"}}, [1, 2, 3]), ({"first": {"title": ""}}, [1, 2, 3]),
])
def test_another_title_or_one_that_never_reads_asks_again_and_one_misread_at_first_does_not(given, expected):
    assert two("ABC", "ABC", **given) == expected


@pytest.mark.parametrize("way", ["title", "map", "same"])
def test_another_title_or_map_between_two_visits_asks_again(way):
    """The shop with another title can have lost a piece, and the new one put up in its place looks the same."""
    shop = Shop()
    shop.come(1, "ABC", True)
    shop.place = "Free Market <2>" if way == "map" else shop.place
    asked = shop.come(2, "ABC", **({"title": "Other wares"} if way == "title" else {}))
    shop.place = Shop.place
    assert asked == ([1, 2, 3] if way == "same" else NOBODY * 3) == shop.come(3, "ABC")


def test_a_new_price_asks_again_and_the_other_rows_do_not():
    assert two("ABCD", "ABXD") == [1, 2, None, 4]


@pytest.mark.parametrize("between", ["GHI", "GXI"])
def test_a_check_that_ended_in_a_later_part_of_the_own_shop_s_visit_does_not_come_back(between):
    """A sells, which begins the later part. There H has another price for a moment, so that its check ends, and in the end the slot shows H again."""
    shop = Shop()
    for hover in ((), (), True):
        shop.come(1, "ABCDEF GHI", hover, stay=True, seller=ME)
    for _ in range(3):
        shop.look(letters("aBCDEF"), bar=TOP, seller=ME)
    for text in (between, "GHI"):
        shop.look(letters(text), bar=END, seller=ME)
    shop.leave()
    assert shop.rows_of("select count(distinct visit) from checks") == [(2,)]
    assert shop.come(2, "aBCDEF GHI", seller=ME) == [*range(1, 8), 8 if between == "GHI" else None, 9]


def test_a_shop_that_keeps_being_visited_keeps_its_checks_for_longer_than_seven_days():
    shop = Shop()
    shop.come(1, "ABC", True)
    assert [shop.come(day, "ABC") for day in (5, 10, 15)] == [[1, 2, 3]] * 3
    assert two("ABC", "ABC", days=(1, 9)) == NOBODY * 3 and two("ABC", "ABC", days=(1, 7.9)) == [1, 2, 3]


SURE = "ABCDEF|GHIJKL|MNN"


@pytest.mark.parametrize("first, second, expected", [
    ("ABCDEF GHH", "ABCDEF GHh", [*range(1, 10)]),
    (SURE, "ABCDEF MNN", [*range(1, 7), 13, 14, 15]),
    ("ABCDEF MNN", SURE, [*range(1, 7), *NOBODY * 6, 7, 8, 9]),
])
def test_the_last_page_keeps_its_checks_where_its_number_is_not_certain(first, second, expected):
    assert two(first, second) == expected


@pytest.mark.parametrize("then, now, expected", [("ABC", "ABC", [None, 2, None]), ("ABC", "ABB", NOBODY * 3), ("ABB", "ABC", NOBODY * 3)])
@pytest.mark.parametrize("slots", [True, False])
def test_a_check_whose_slot_was_not_known_goes_to_the_only_row_alike_to_it(then, now, expected, slots):
    shop = Shop()
    shop.now = DAY
    shop.hover(letters(then), pointed(1, 10, stats=numbers(2)), bar=HIDDEN)
    assert [c.spot for c in shop.checks] == [None]
    shop.look(letters(then))
    shop.leave()
    if not slots:  # as an older LeafPeek wrote it
        shop.store._db.execute("delete from slots")
    assert shop.come(2, now) == expected


def test_after_a_piece_was_taken_out_the_others_keep_their_checks_and_alike_ones_ask():
    assert two("ABBC", "BBC") == [2, 3, 4] and two("ABBC", "ABC") == [1, None, 4]


def test_of_twelve_alike_rows_with_one_gone_all_ask_once_the_last_page_shows_it():
    shop = Shop()
    shop.come(1, "BBBBBB BBBBBB", True)
    assert shop.come(2, "BBBBBB ", stay=True) == [*range(1, 7)]
    shop.see("BBBBBB BBBBB")
    assert shop.see("BBBBBB BBBBB") == NOBODY * 11
    assert shop.checks == [] and shop.rows_of("select count(*) from checks where ended is not null") == [(0,)]
    shop.see("BBBBBB ", hover=(5,), read=6)
    shop.see("BBBBBB BBBBB")
    assert shop.see("BBBBBB BBBBB") == [*NOBODY * 4, 6, *range(7, 13)]


@pytest.mark.parametrize("first, second, expected", [
    ("ABCDEF", "FDBACE", [6, 4, 2, 1, 3, 5]), ("ABCDEE", "EDBEAC", [None, 4, 2, None, 1, 3]), ("ABCDEF", "UVWXYZ", NOBODY * 6), ("ABCDEF", "ACDEFB", [1, 3, 4, 5, 6, None]),
])
def test_a_shop_set_up_anew(first, second, expected):
    assert two(first, second) == expected


AL = "ABCDEF|GHIJKL|"
WITHOUT_B = "ACDEFG HIJKL"


@pytest.mark.parametrize("first, second, third, expected", [
    ("ABCDEF GHI", "ABCDEF GHI", "ABCDEF GHI", [*range(1, 10)]),
    ("ABCDEF GHI", "ABCDEF ", "ABCDEF GHI", [*range(1, 10)]),
    ("ABC", "A.C", "ABC", [1, 2, 3]),
    ("ABCDEF GHIJKL", "ACDEFG ", WITHOUT_B, [1, *range(3, 13)]),
    (AL + "BB", "ABCDEF BB", "ABCDEF|GHIJKL|BB", [*range(1, 15)]),
    ("ABCD", "AXCD", "ABCD", [1, None, 3, 4]),
    ("ACB", "AC", "ACB", [1, 2, None]),
    ("ACB", "ACB", "ACB", [1, 2, 3]),
])
def test_a_visit_in_between_without_a_hover(first, second, third, expected):
    shop = Shop()
    shop.come(1, first, True)
    shop.come(2, second)
    assert shop.come(3, third) == expected


@pytest.mark.parametrize("between, hover, expected", [
    ("AC", (), [1, 2, None]),  # B went, so the one there now is another
    ("ACB", (), [1, 2, 3]),
    ("ACB", (3,), [1, 2, None]),  # hovered there: what it read is not taken over, and the older check can be another piece's
])
def test_a_visit_whose_title_was_never_read_speaks_against_a_check_and_gives_none(between, hover, expected):
    shop = Shop()
    shop.come(1, "ACB", True)
    shop.come(2, between, title="", hover=hover)
    assert shop.come(3, "ACB") == expected


def test_a_visit_whose_title_was_never_read_does_not_make_the_gap_between_two_visits_shorter():
    shop = Shop()
    shop.come(1, "ABC", True)
    shop.come(5, "ABC", title="")
    assert shop.come(9, "ABC") == NOBODY * 3


def test_a_list_that_grew_gives_no_check_to_the_rows_put_up_and_a_guessed_page_is_never_kept_as_certain():
    shop = Shop()
    shop.come(1, AL + "BB", True)
    shop.come(2, "ABCDEF BB")
    assert shop.rows_of("select slot, certain from slots where visit = 2") == [*((n, 1) for n in range(1, 7)), (7, 0), (8, 0)]
    assert shop.rows_of("select count(*) from checks where visit = 2 and slot > 6") == [(0,)]
    shop.now = 3 * DAY
    pages = [(TOP, "ABCDEF"), ((False, False, 62), "GHIJKL"), ((False, False, 124), "BBMNOP"), (END, "BB")]
    for bar, text in pages + pages:
        found = {bar: marks(shop.look(letters(text), bar=bar))[:len(text)] for bar, text in pages}
    assert found == {TOP: NOBODY * 6, (False, False, 62): NOBODY * 6, (False, False, 124): [None, None, *[TO_CHECK] * 4], END: [TO_CHECK] * 2}


@pytest.mark.parametrize("between, expected", [("ABCD", [1, 2, 3, 4]), ("AXCD", [1, None, 3, 4])])
def test_a_visit_written_by_an_older_leafpeek_speaks_by_its_listings(between, expected):
    shop = Shop()
    shop.come(1, "ABCD", True)
    shop.come(2, between)
    shop.store._db.execute("delete from checks where visit = 2")
    shop.store._db.execute("delete from slots where visit = 2")
    assert shop.come(3, "ABCD") == expected


@pytest.mark.parametrize("own", [False, True])
@pytest.mark.parametrize("visits, expected", [(("AA", "Aa", "AA"), [1, None]), (("AA", "aA", "A", "AA"), [None, None]), (("AB", "AbB", "B"), NOBODY)])
def test_another_piece_put_up_at_the_price_of_a_sold_one_asks_for_a_hover(visits, expected, own):
    """The visit that saw the piece sold only took its check over."""
    shop, seller = Shop(), {"seller": ME} if own else {}
    for _ in range(2):
        shop.come(1, visits[0], stay=True, **seller)
    shop.come(1, visits[0], True, **seller)
    for day, text in enumerate(visits[1:], 2):
        found = shop.come(day, text, **seller)
    assert found == expected
    both = "select count(*) from checks one join checks other on one.read = other.read and one.stats = other.stats and one.visit < other.visit where one.sold = 1 and other.sold = 0"
    assert shop.rows_of(both) == [(0,)]


SOLD_ONCE = "select sold, ended is not null from checks where price = 65000 order by visit"


@pytest.mark.parametrize("own", [False, True])
@pytest.mark.parametrize("taken_over", [False, True])
@pytest.mark.parametrize("pictures", [("aB",), ("aB", ".B"), ("aB", "AB", "aB")], ids=["one", "covered after it", "twice, not in a row"])
def test_one_picture_that_misreads_a_row_as_sold_leaves_its_check(pictures, taken_over, own):
    """The check was marked as sold for good: its price counted as paid, and the row asked for a hover."""
    shop, seller = Shop(), {"seller": ME} if own else {}
    for _ in range(2):
        shop.come(1, "AB", stay=True, **seller)
    shop.come(1, "AB", True, stay=not taken_over, **seller)
    day = 2 if taken_over else 1
    shop.now = max(shop.now, day * DAY)
    for text in ("AB", *pictures):
        shop.look(letters(text), **seller)
    assert shop.come(day, "AB", **seller) == [1, 2]
    assert shop.rows_of(SOLD_ONCE) == [(0, 0)] * day and shop.rows_of("select distinct sold from slots") == [(0,)]
    assert shop.come(3, "AB", **seller) == [1, 2]


def test_a_row_misread_as_sold_in_the_first_picture_of_a_visit_keeps_the_check_of_an_earlier_one():
    shop = Shop()
    shop.come(1, "AB", True)
    shop.now = 2 * DAY
    shop.look(letters("aB"))
    assert shop.come(2, "AB") == [1, 2] == shop.come(3, "AB") and shop.rows_of("select count(*) from checks where sold = 1 or ended is not null") == [(0,)]


@pytest.mark.parametrize("own", [False, True])
def test_two_pictures_make_a_sale_and_a_row_for_sale_after_them_is_another_piece(own):
    shop, seller = Shop(), {"seller": ME} if own else {}
    for hover in ((), (), True):
        shop.come(1, "AB", hover, stay=True, **seller)
    for _ in range(2):
        shop.look(letters("aB"), **seller)
    assert shop.come(1, "AB", **seller) == [None, 2] and shop.rows_of(SOLD_ONCE)[-1] == (1, 0)


def test_the_next_part_of_the_own_shop_s_visit_takes_back_what_the_last_picture_misread():
    checks = looked(blue(), blue(6), at=0)
    checks.see([blue(sold=True), blue(6)], False, on("top", 2), 2.0, "top")
    later = checks.copy()
    assert [(c.sold, c.sold_here) for c in checks] == [(True, True)]
    for part in (later, checks):
        part.see([blue(), blue(6)], False, on("top", 2), 3.0, "top")
        assert [(c.sold, c.sold_here, c.ended) for c in part] == [(False, False, None)]


def test_a_piece_sold_before_another_was_taken_out_is_not_taken_back():
    """What the page showed is forgotten then, and the sold row is not seen as sold for the first time."""
    checks = looked(blue(), blue(6), blue(7), at=0)
    for now, rows in enumerate(([blue(sold=True), blue(6), blue(7)], [blue(sold=True), blue(6), blue(7)], [blue(sold=True), blue(7)], [blue(), blue(7)]), 2):
        checks.see(rows, False, on("top", len(rows)), float(now), "top")
    assert [(c.sold, c.ended) for c in checks] == [(True, None)] and checks.state(blue(), ("top", 0)) is False


def test_a_sale_seen_in_the_last_picture_before_the_shop_closes_is_not_lost():
    """The listings have it as sold after one picture too."""
    shop = Shop()
    shop.come(1, "AB", True, stay=True)
    shop.look(letters("aB"))
    shop.leave()
    assert shop.rows_of(SOLD_ONCE) == [(1, 0)] and shop.rows_of("select sold from slots order by slot") == [(1,), (0,)]
    assert [(one["price"], one["check"].stats) for one in shop.store.sold("Blue Avenger")] == [(65_000, numbers(1))]


@pytest.mark.parametrize("before, between, after, place", [
    ("BB", (), "B", 1),  # the sold one was cleared at once, and the alike one below it moved up
    ("BCDEFG HB", ((END, "HB"),), "BCDEFG HB", 1),  # another page was looked at since: another piece can stand there now
])
def test_what_one_picture_had_as_sold_stays_so_where_the_piece_can_have_gone(before, between, after, place):
    shop = Shop()
    shop.come(1, before, (place,), stay=True)
    bar, rows = paged(before)[0]
    shop.look([{**rows[0], "sold": True}, *rows[1:]], bar=bar)
    for bar, text in between:
        shop.look(letters(text), bar=bar)
    assert shop.see(after)[0] is None and [(c.sold, c.ended) for c in shop.checks] == [(True, None)]


def test_a_check_taken_over_is_written_with_each_visit_with_its_first_time_and_no_slot_names_it():
    shop = Shop()
    shop.come(1, "AB CD", True)
    for day, text in ((2, "AB CD"), (3, "aB CD"), (4, "aB Cd")):
        shop.come(day, text)
    kept = "select visit, sold from checks where price = 65000 order by visit"
    assert shop.rows_of(kept) == [(1, 0), (2, 0), (3, 1), (4, 1)]
    assert shop.rows_of("select count(distinct read), count(*) from checks") == [(4, 16)]
    assert shop.rows_of("select visit, slot, certain from slots where read is not null") == [(1, 1, 1), (1, 2, 1), (1, 7, 0), (1, 8, 0)]
    assert shop.rows_of("select distinct slot from checks where price > 66000") == [(None,)]  # `7?`: the number is not certain
    before = shop.rows_of("select * from checks order by visit, read")
    shop.store.write(shop.analyzer.visits.ended["Seller D", None], True, [], {})
    assert shop.rows_of("select * from checks order by visit, read") == before


@pytest.mark.parametrize("read, slots", [(1, 0), (9, 1)])
def test_a_hover_wins_over_a_check_taken_over_and_the_same_numbers_add_nothing(read, slots):
    shop = Shop()
    shop.come(1, "ABC", True)
    shop.come(2, "ABC", stay=True)
    shop.see("ABC", hover=(1,), read=read)
    assert shop.see("ABC") == [read, 2, 3] and len(shop.checks) == 3
    assert len([c for c in shop.checks if c.read >= 2 * DAY]) == slots
    shop.leave()
    assert shop.rows_of("select count(*) from checks where ended is not null") == [(0,)]
    assert shop.come(3, "ABC") == [read, 2, 3]


def test_a_shop_that_closes_right_after_a_hover_is_written_without_the_check_that_the_hover_replaced():
    shop = Shop()
    shop.come(1, "ABC", True)
    shop.come(2, "ABC", stay=True)
    shop.hover(letters("ABC"), pointed(0, 10, stats=numbers(9)))
    shop.leave()
    assert shop.rows_of("select slot, stats from checks where visit = 2 order by slot") == [(n, json.dumps(numbers(9 if n == 1 else n))) for n in (1, 2, 3)]


def test_a_check_taken_over_in_the_own_shop_is_for_sale_in_the_part_that_ends_and_sold_in_the_next():
    shop = Shop()
    for _ in range(2):
        shop.come(1, "ABC", stay=True, seller=ME)
    shop.come(1, "ABC", True, seller=ME)
    shop.come(2, "ABC", stay=True, seller=ME)
    for _ in range(3):
        shop.look(letters("aBC"), seller=ME)
    assert [c.sold for c in shop.checks] == [True, False, False]
    shop.leave()
    assert shop.rows_of("select visit, sold from checks where price = 65000 order by visit") == [(1, 0), (2, 0), (3, 1)]
    assert shop.rows_of("select visit, sold from slots where slot = 1 order by visit") == [(1, 0), (2, 0), (3, 1)]


def test_on_a_page_not_known_a_check_taken_over_counts_where_one_slot_has_such_a_row():
    shop = Shop()
    shop.come(1, "ABB", True)
    shop.come(2, "ABB", stay=True)
    checks, (a, b, _) = shop.analyzer.visits.open.checks, map(main.row_of, letters("ABB"))
    assert (checks.state(a, None), checks.state(b, None)) == (True, False)
    again = check(a, read=9.0)
    checks.add(replace(again, stats=numbers(1), slots=0))
    assert len(list(checks)) == 3


def test_a_check_taken_over_stays_with_its_slot_when_the_bar_is_read_a_pixel_off():
    checks, one = Checks(), check(blue(), read=0.5)
    checks.earlier = [Earlier({7: Shown(one.key, True, one)})]
    for now, page in enumerate(("93", "94"), 1):
        checks.see([blue()], False, on(page, 1), now, page, 3)
        follow(checks, now)
        assert checks.state(blue(), (page, 0)) is True


def test_an_earlier_visit_that_the_database_has_not_taken_yet_is_waited_for(tmp_path):
    """The newest visit shows that B went, and until it is written nothing is taken over."""
    shop, path = Shop(Store(tmp_path / "scans.sqlite3")), tmp_path / "scans.sqlite3"
    shop.store._db.execute("pragma busy_timeout = 0")
    shop.come(1, "ABCD", True)
    shop.come(2, "AXCD", stay=True)
    other = sqlite3.connect(path, isolation_level=None)
    other.execute("begin immediate")
    shop.show(None, GONE + 1)
    shop.show(None, JOIN)
    shop.look(letters("ABCD"))
    assert marks(shop.look(letters("ABCD")))[:4] == [TO_CHECK] * 4
    other.execute("rollback")
    other.close()
    shop.now += WRITE_EVERY
    shop.look(letters("ABCD"))
    assert marks(shop.look(letters("ABCD")))[:4] == [None, TO_CHECK, None, None]
    shop.analyzer.close()


# The scroll bar under the description (work item 2026-12-25-player-shops-read-the-scroll-bar-through-an-item-description-that-lies-over-it): the reader
# gives its place there, and only a solid cover over its thumb hides it

PAGE_1, PAGE_2 = [opal(601 + n) for n in range(6)], [opal(701), avenger(), *[opal(702 + n) for n in range(4)]]


def the_bar(at, over=None):
    """What the reader says of the bar with its thumb there: with nothing over it, under a real description's box, or with a solid cover on the thumb."""
    drawn = shop_bar.bar(at)
    if over == "box":
        drawn = shop_bar.under(drawn, 91)
        assert (drawn[shop_bar.TOP + at:shop_bar.TOP + at + 25] != shop_bar.bar(at)[shop_bar.TOP + at:shop_bar.TOP + at + 25]).any(-1)[:, 5:20].all()  # all of the thumb is under it
    elif over == "solid":
        drawn[shop_bar.TOP + at:shop_bar.TOP + at + 25] = (30, 60, 90)
    found = shop_bar.place(drawn)
    return HIDDEN if found is None else (found == 0, found == 186, found)


def hovered_on_page_2(over):
    """Both pages looked at, then a hover on page 2 whose description lies over the bar, and over the rows below the hovered one, to the end."""
    game = Play()
    game.hover(PAGE_1, None, bar=the_bar(0))
    game.hover(PAGE_2, None, bar=the_bar(62))
    game.hover(under(PAGE_2, 2, 3, 4, 5), mouse(1), pictures=3, bar=the_bar(62, over))
    return game


def closed_and_opened_again(game, seconds=20):
    for _ in range(int(3 / LOOK)):
        game.analyzer.rows(game.state(None), {})
        game.now += LOOK
    game.now += seconds
    game.hover(PAGE_1, None, bar=the_bar(0))
    return marks(game.hover(PAGE_2, None, bar=the_bar(62)))


@pytest.mark.parametrize("over, spots", [("box", [("62", 1)]), ("solid", [None])])
def test_a_hover_whose_description_lies_over_the_bar_in_every_picture_has_its_slot(over, spots):
    """Criterion 9: no row of page 2 was read before, so only the bar says which page it is."""
    game = Play()
    game.hover(PAGE_1, None, bar=the_bar(0))
    game.hover(under(PAGE_2, 2, 3, 4, 5), mouse(1), pictures=3, bar=the_bar(62, over))
    assert [c.spot for c in game.holding] == spots


@pytest.mark.parametrize("over, asks", [("box", None), ("solid", TO_CHECK)])
def test_the_last_hover_before_a_shop_is_closed_counts_when_it_is_opened_again(over, asks):
    """Criterion 10: the description lay over the bar until the shop was closed. With its place not read, the row asks again, as it did before."""
    assert closed_and_opened_again(hovered_on_page_2(over)) == [None, asks, None, None, None, None]


def test_one_picture_with_the_rows_of_the_page_before_or_after_its_bar_still_ends_a_check():
    """A fault that this item leaves as it is: the bar of page 1 with the rows of page 2. The item 2026-12-25-market-analyzer-a-check-is-not-lost-to-one-
    misread-picture-to-a-reopened-shop-whose-bar-was-hidden-or-to-a has it, and turns this test round."""
    first = [avenger(), *PAGE_1[1:]]
    game = Play()
    game.hover(first, mouse(0), pictures=3, bar=the_bar(0))
    game.look(first, bar=the_bar(0))
    game.look(PAGE_2, bar=the_bar(0))
    assert marks(game.hover(first, None, bar=the_bar(0)))[0] == TO_CHECK and game.holding == []


def test_a_page_turned_while_the_description_is_open_ties_nothing_to_the_old_page():
    game = hovered_on_page_2("box")
    before = game.checks
    game.hover([None] * 6, mouse(1), pictures=3, bar=the_bar(124, "box"))
    assert game.checks == before and [c.spot for c in before] == [("62", 1)]
