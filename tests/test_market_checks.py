"""Checks of equipment under the mouse: which rows ask for a hover, which row a hover belongs to, how long a check holds and how it is kept
(work item 2026-12-22-market-analyzer-the-overlay-marks-shop-rows-whose-stats-need-a-hover; "criterion" and "rule" are its spec's).
Every seller and title here is invented."""

from __future__ import annotations

import json
import sqlite3
from dataclasses import replace

import pytest

from leafpeek import look
from leafpeek.plugin import Area, Text, Value
from leafpeek.plugin import Row as PanelRow
from leafpeek.plugins.market_analyzer import hovers, main
from leafpeek.plugins.market_analyzer.checks import Check, Checks, needs_hover
from leafpeek.plugins.market_analyzer.store import Store
from leafpeek.plugins.market_analyzer.visits import GONE, JOIN, WRITE_EVERY, Row
from leafpeek.tables import equipment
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

    def look(self, rows, hover=None, seconds=LOOK, settings=None, **given):
        drawn = list(self.analyzer.rows(self.picture(rows, hover, **given), settings or {}))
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
    return [found.get(k) if (found.get(k) or "").startswith(("hover", "could")) or (found.get(k) or "").endswith("checked") else None for k in range(rows)]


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
    assert drawn[1:] == [Text(drawn[1].x, 218, "1.20M, market ?", VELLUM if sold else "#000000", 10, background=value)]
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
    assert [d.text for d in labels(game.look(rows))][0] == "1.20M, market ?"  # the values stay, and stand first


def test_one_picture_drawn_or_sent_again_any_number_of_times_makes_no_check():
    game = Play()
    state = game.picture([avenger()], mouse(0))
    for _ in range(5):
        list(game.analyzer.rows(state, {}))
    for _ in range(5):  # a browser sends its last picture again: read again, and no second look
        game.now += LOOK
        again = replace(game.picture([avenger()], mouse(0)), new_picture_time=state.time)
        list(game.analyzer.rows(again, {}))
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
            assert game.checks[0].read and [h.spot[2] for h in game.analyzer.visits.open.checks._held] == [2]
            found += 1
    assert found == (36 if kind == "another item" else 32 if (side == -1) == maker else 8)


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


PIECES = ["Blue Avenger", "Work Gloves", "Steel Shield", "Bazlud", "Red Headband", "Hero's Gladius"]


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
    assert prices(game.checks) == [900_000]  # now two pictures agree


def test_a_list_at_another_place_in_the_second_picture_makes_no_check():
    game = Play()
    game.look(THREE, mouse(2), bar=(False, False, 40))
    game.look(THREE, mouse(2), bar=(False, False, 60))
    assert game.checks == []
    game.look(THREE, mouse(2), bar=(False, False, 60))
    assert len(game.checks) == 1


def test_a_description_older_than_the_shop_s_picture_makes_no_check():
    game = Play()
    old = game.now
    for _ in range(3):
        state = game.picture([avenger()], mouse(0))
        state.values["equipment_numbers"] = replace(state.values["equipment_numbers"], read_at=old)
        list(game.analyzer.rows(state, {}))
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


@pytest.mark.parametrize("read, found", [(True, 1), (False, 0)])
def test_what_was_read_while_the_place_is_unknown_is_not_kept(read, found):
    """Row 6 waits to be read again. Descriptions over row 4 make the wait longer while that row is read, and not when it was read only
    in an earlier picture that hid the scroll bar too: the list may have moved since."""
    names = [row(name, 1_000_000 + n, category="Equip") for n, name in enumerate(PIECES)]
    game = Play()
    game.look(names, bar=TOP)
    game.hover(under(names, 5), piece(5), bar=TOP)
    game.look(names, bar=HIDDEN)
    game.hover(names if read else under(names, 3), piece(3, 30), pictures=14, bar=HIDDEN)
    game.look(names, bar=TOP)
    assert [c.name for c in game.checks].count(PIECES[5]) == found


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


# Alike rows (criterion 8)

def test_the_mark_counts_the_alike_rows_that_are_left():
    """Two alike, one checked, and the other gets a new price."""
    game = Play()
    game.hover([avenger(), opal(), avenger()], mouse(0))
    assert marks(game.look([avenger(), opal(), avenger(900_000)], bar=TOP))[0] == "1 of 2 checked"  # the other may be further down
    game = Play()
    game.hover([avenger(), opal(), avenger()], mouse(0))
    assert marks(game.look([avenger(), opal(), None]))[0] == "1 of 2 checked"
    assert marks(game.look([avenger(), opal(), avenger(900_000)]))[:3] == [None, None, TO_CHECK]


def counted(alike=2):
    """The checks of a visit that saw this many alike rows, and the row."""
    checks, one = Checks(), Row("Blue Avenger", None, "Equip", 5, 1, 1, False)
    checks.see([one] * alike, False, [None] * alike, 1.0)
    return checks, one


@pytest.mark.parametrize("first, second, live", [
    ((0, "top", 0), (0, "top", 2), 2), ((0, "top", 0), (0, 40, 2), 1), ((0, "top", 0), (1, "top", 2), 1),
    (None, (0, "top", 2), 1), ((0, "top", 0), None, 1), (None, None, 1)])
def test_alike_rows_with_the_same_numbers_are_two_only_in_one_picture_s_places(first, second, live):
    checks, one = counted()
    checks.add(check(one), first)
    checks.add(check(one), second)
    assert checks.state(one) == (live, 2)
    checks, one = counted(1)
    checks.add(check(one), first)
    checks.add(check(one), second)
    assert checks.state(one) == (1, 1)


def test_a_place_from_before_the_list_changed_is_not_taken_for_one_of_now():
    game = Play()
    game.hover([avenger(), opal(1), avenger()], mouse(0))
    game.hover([avenger(), opal(2), avenger()], mouse(0, stats=CLEAN, slots=10))
    assert len(game.holding) == 2


def test_the_next_part_of_a_visit_knows_how_many_rows_are_alike():
    checks, one = counted()
    checks.add(check(one), (0, "top", 0))
    later = checks.copy()
    assert later.state(one) == (1, 2)
    later.see([replace(one, sold=True)], False, [(0, "top", 0)], 2.0)  # two were seen together, so nobody can say which one sold
    assert [c.ended for c in later] == [2.0]


def test_a_row_that_sells_where_it_was_hovered_is_noticed_beside_one_sold_long_ago():
    """The sold one further down was counted before, so the number of sold rows does not rise."""
    game = Play()
    game.look([*OTHERS[:5], avenger(sold=True)], bar=(False, True, 90))
    game.hover([avenger(), *OTHERS[:5]], mouse(0), bar=TOP)
    assert [c.sold for c in game.holding] == [False]
    game.look([avenger(sold=True), *OTHERS[:5]], bar=TOP)
    assert [c.sold for c in game.holding] == [True]


def test_after_a_sale_the_rows_for_sale_are_counted_again():
    game = Play()
    game.look([avenger(), opal(), avenger()], bar=TOP)
    rows = [avenger(sold=True), opal(), avenger()]
    game.look(rows, bar=TOP)
    game.hover(rows, mouse(2), bar=TOP)
    assert marks(game.look(rows, bar=TOP))[:3] == [TO_CHECK, None, None]

@pytest.mark.parametrize("sold", [False, True])
def test_two_alike_rows_are_counted(sold):
    rows = [avenger(sold=sold), opal(), avenger(sold=sold)]
    game = Play()
    game.hover(rows, mouse(0))
    assert marks(game.look(rows))[:3] == ["1 of 2 checked", None, "1 of 2 checked"]
    game.hover(rows, mouse(0, 14))  # the same row again
    assert marks(game.look(rows))[0] == "1 of 2 checked" and len(game.checks) == 1
    game.hover(rows, mouse(2))
    assert marks(game.look(rows)) == [None] * 6 and len(game.holding) == 2


def test_two_alike_rows_whose_numbers_differ_are_two_checks():
    checks, one = Checks(), Row("Blue Avenger", None, "Equip", 5, 1, 1, False)
    checks.see([one, one], False, [None, None], 1.0)
    checks.add(check(one), None)
    checks.add(check(one), None)
    assert checks.state(one) == (1, 2)
    checks.add(check(one, slots=4), None)
    assert checks.state(one) == (2, 2)


def check(one, slots=0, read=1.0):
    return Check(one.name, one.id, one.price, one.per_bundle, SCROLLED, slots, 6, None, None, read, one.sold)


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


def test_a_later_visit_asks_again():
    game = checked()
    game.show(None, GONE + 1)
    game.show(None, JOIN + 1)
    assert marks(game.look([avenger()]))[0] == TO_CHECK


def test_a_new_price_asks_again_and_a_list_in_sight_whole_without_the_row_ends_the_check():
    game = checked()
    assert marks(game.look([avenger(900_000), None, opal(502)]))[0] == TO_CHECK
    assert game.holding  # one row is not read, and could be it
    game.look([avenger(900_000), *OTHERS[:2]])
    assert not game.holding and game.checks[0].ended is not None
    game = checked(bar=TOP)
    game.look([avenger(900_000), *OTHERS[:2]], bar=TOP)
    assert len(game.holding) == 1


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
    assert game.store._db.execute("select visit, sold, ended from checks order by visit").fetchall() == [(1, 1, None), (2, 1, None)]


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
def test_of_two_alike_rows_in_sight_one_that_sells_ends_the_check(sells):
    rows = [avenger(), avenger(), opal()]
    game = Play()
    game.hover(rows, mouse(0, 4))
    if not game.holding:
        game.hover(rows, mouse(0, 0, maker=True))
    assert len(game.holding) == 1
    drawn = game.look([avenger(sold=n == sells) for n in range(2)] + [opal()])
    assert game.holding == [] and marks(drawn)[:2] == [TO_CHECK] * 2


@pytest.mark.parametrize("far, holds", [(avenger(sold=True), False), (row("Topaz", 5, sold=True), True)])
def test_an_alike_row_far_down_the_list_sold_long_ago_ends_the_check(far, holds):
    game = checked([avenger(), *OTHERS[:5]], bar=TOP)
    game.look([*OTHERS[:5], far], bar=(False, True, 90))
    assert bool(game.holding) is holds and not any(c.sold for c in game.checks)
    if holds:
        assert marks(game.look([avenger(sold=True), *OTHERS[:5]], bar=TOP))[0] is None
        assert [c.sold for c in game.holding] == [True]


def test_a_sold_row_s_check_stays_when_the_row_goes_or_an_alike_one_sells():
    game = Play()
    rows = [avenger(sold=True), opal(), avenger()]
    game.hover(rows, mouse(0))
    drawn = game.look([avenger(sold=True), opal(), avenger(sold=True)])
    assert marks(drawn)[:3] == ["1 of 2 checked", None, "1 of 2 checked"]
    game.look([opal(), opal(7)])
    assert len(game.holding) == 1 and game.holding[0].ended is None


def test_another_hover_that_reads_something_else_replaces_the_check_and_both_are_kept():
    game = checked()
    game.hover([avenger(), *OTHERS[:2]], mouse(0, stats=CLEAN, slots=10))
    old, new = game.checks
    assert old.ended is not None and new.ended is None and (old.slots, new.slots) == (0, 10)


# The setting, the open descriptions and the panel's hints (criterion 11)

def test_the_setting_takes_marks_and_hints_and_the_checks_are_made_all_the_same():
    game, off = Play(), {"show_checks": False}
    assert marks(game.look([avenger()], settings={}))[0] == TO_CHECK
    game.hover([avenger()], mouse(0), settings=off)
    drawn = Play().look([avenger()], settings=off)
    assert [d.text for d in labels(drawn)] == ["1.20M, market ?"] and len(game.checks) == 1
    alone = {"show_deals": False, "show_values": False, "show_own_prices": False}
    assert [d.text for d in labels(Play().look([avenger()], settings=alone))] == [TO_CHECK]
    assert labels(Play().look([avenger()], settings={**alone, **off})) == []


def test_the_marks_go_under_the_to_sell_dialog():
    game, rows = Play(), [avenger(1_000_000 + n) for n in range(6)]
    assert marks(game.look(rows, seller=ME)) == [TO_CHECK] * 6
    state = game.picture(under(rows, 0, 1, 2), seller=ME)
    state.values["player_shop"].value["covered"] = [True] * 3 + [None] * 3
    assert labels(list(game.analyzer.rows(state, {}))) == []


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


@pytest.mark.parametrize("rows, hover, said", [
    ([avenger()], mouse(0, at_edge=True), "The description is at the picture's edge: move the shop's window away from it"),
    ([avenger(), avenger(900_000)], mouse(0, 34), "Not sure which row the mouse is on: move up or down within the row"),
    ([avenger(), avenger(900_000), *OTHERS[:4]], mouse(0, 34), "Not sure which row the mouse is on: move up or down within the row"),
    ([None], mouse(0), "Move the mouse off the list, so that the row under it can be read")])
def test_the_panel_says_why_a_hover_made_no_check(rows, hover, said):
    game = Play()
    bar = HIDDEN if len(rows) == 6 else WHOLE
    game.look([r or avenger() for r in rows], bar=TOP if len(rows) == 6 else WHOLE)
    assert said not in panel(game.look(rows, hover, bar=bar))
    assert said in panel(game.look(rows, hover, bar=bar))
    assert said not in panel(game.look(rows, hover, bar=bar, settings={"show_checks": False}))
    assert said not in panel(game.look([r or avenger() for r in rows]))


def test_no_hint_for_another_item_or_a_row_that_is_checked():
    game = Play()
    hints = set(main.HINTS.values())
    assert not hints & set(panel(game.hover([None, opal()], mouse(0, name="Opal", stats=None))))
    game = checked()
    assert not hints & set(panel(game.hover([None, *OTHERS[:2]], mouse(0))))


def test_the_panel_does_not_say_that_numbers_were_not_read_when_they_were():
    """A Bazlud whose speed word did not read: `descriptions` has no stats, `equipment_numbers` has."""
    numbers = mouse(0, name="Bazlud", stats=(("Weapon Attack", 62, 0),), slots=7)
    whole = [{"name": "Bazlud", "improved": 0, "gender": None, "id": None, "equipment": None, "place": numbers["place"], "at_edge": False}]
    shown = [row("Bazlud", 5, category="Equip")]
    said = [line for line in panel(Play().look(shown, numbers, whole=whole)) if "Can't price" in line]
    assert said == ["Can't price Bazlud: its description was not read in full"]
    said = [line for line in panel(Play().look(shown, {**numbers, "stats": None}, whole=whole)) if "Can't price" in line]
    assert said == ["Can't price Bazlud: its stats were not read"]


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
    store._db.commit()
    store.close()
    before = path.read_bytes()
    reading = Store.read_only(path)
    assert reading.counts() == (1, 1)
    reading.close()
    assert path.read_bytes() == before
    store, notice = Store.opened(path)
    assert notice == "" and store._db.execute("select count(*) from checks").fetchone() == (0,)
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
    with pytest.raises(sqlite3.OperationalError):
        game.look(rows, mouse(0))
    game.hover(rows, mouse(0))
    assert len(game.checks) == 1
    other.execute("rollback")
    other.close()
    game.now += WRITE_EVERY
    for _ in range(3):
        game.look(rows, seconds=WRITE_EVERY)
    assert len(store._db.execute(STORED).fetchall()) == 1
    game.analyzer.close()
