"""The labels beside a shop's rows stay while a description lies over them, and a row that is there but not known has a "?" (work item
2026-12-25-market-analyzer-the-labels-beside-a-shop-s-rows-stay-while-a-description-lies-over-them-and-an-unknown-row; the numbers are its criteria)."""

from __future__ import annotations

import pytest

from leafpeek.plugin import Area, State, Value
from leafpeek.plugins.market_analyzer import main
from on_overlay import on_display
from test_market_analyzer import row, shop
from test_market_checks import HIDDEN, ME, PIECES_FOR_SALE, TOP, WHOLE, Play, avenger, labels, mouse, panel, piece, under
from test_market_deals import market
from test_market_scroll_overlay import NOW, SELLER, Hover, at, described, store_with

MIDDLE, END = (False, False, 93), (False, True, 186)
ROWS = [row("Opal", 900 + n) for n in range(6)]
OTHER_PAGE = [row("Opal", 700 + n) for n in range(6)]


def beside(drawn, rows=6):
    """The texts beside each row."""
    return [[d.text for d in labels(drawn) if 0 <= d.y - 206 - 40 * k < 36] for k in range(rows)]


def unknown(drawn):
    return [k for k, texts in enumerate(beside(drawn)) if texts == ["?"]]


def look(game, rows, times=3, covers=None, **given):
    """The last of some pictures in which this stands, 0.25 seconds apart. `covers`: what the reader says of what lies over the rows."""
    for _ in range(times):
        state = game.picture(rows, given.get("hover"), **{k: v for k, v in given.items() if k not in ("hover", "shown")})
        if covers is not None:
            state.values["player_shop"].value["covered"] = covers
        drawn = on_display(game.analyzer.rows(state, {}), **given.get("shown", {}))
        game.now += 0.25
    return drawn


# An open description

@pytest.mark.parametrize("k", range(6))
@pytest.mark.parametrize("seller", ["Seller D", ME])
def test_an_open_description_takes_no_label_and_no_word_from_any_row(k, seller):
    """Criterion 1."""
    before = labels(look(Play(), PIECES_FOR_SALE, 1, seller=seller, bar=TOP))
    assert len(before) == 12
    for hover in (piece(k), {**piece(k), "name": None}, {**piece(k), "stats": None}):
        assert labels(look(Play(), PIECES_FOR_SALE, 1, seller=seller, bar=TOP, hover=hover)) == before


# A row that is there and not known

def test_a_row_never_read_has_a_question_mark_until_it_reads():
    """Criterion 2."""
    game = Play()
    assert unknown(look(game, under(ROWS, 1, 3))) == [1, 3]
    drawn = look(game, ROWS, times=1)
    assert unknown(drawn) == [] and all(len(texts) > 1 for texts in beside(drawn))


def test_a_remembered_row_keeps_its_labels():
    """Criterion 3."""
    game = Play()
    before = beside(look(game, ROWS))
    assert beside(look(game, under(ROWS, 1, 2, 3), hover=piece(0))) == before


@pytest.mark.parametrize("bar, rows, expected", [
    (TOP, [None] * 6, range(6)), (MIDDLE, [None] * 6, range(6)),  # the list goes on below, so each place is filled
    (END, [ROWS[0], None, ROWS[2], None, None, None], [1]), (WHOLE, [None, ROWS[1], None, None, None, None], [0]),  # it can end there
    (HIDDEN, [None, ROWS[1], None, None, None, None], [0]), (HIDDEN, [None] * 6, []), (WHOLE, [None] * 3, []), (WHOLE, [], []),
    (WHOLE, [None, None, ROWS[2]], [0, 1])])  # an empty place follows the third
def test_a_question_mark_only_where_a_row_surely_is(bar, rows, expected):
    """Criterion 4."""
    assert unknown(look(Play(), rows, bar=bar)) == list(expected)


def test_a_row_in_plain_view_that_does_not_read_has_one_too():
    """Criterion 4: the reader ends the list at an empty place in plain view, so this place holds a row."""
    rows = [ROWS[0], None, None, None]
    assert unknown(look(Play(), rows, covers=[None, True, False, True])) == [1, 2]


def test_a_row_of_a_page_that_was_perhaps_left_is_there_though_nothing_old_is_drawn():
    """Criterion 4: the page shows it (`RememberedShop`), so a row stands there; criterion 12 says why its labels do not."""
    game = Play()
    look(game, ROWS, bar=END, times=1)
    look(game, OTHER_PAGE, bar=TOP, times=1)
    assert unknown(look(game, under(ROWS, 4, 5), bar=END)) == [4, 5]


def test_it_waits_for_a_moment_so_that_a_passing_mouse_makes_none():
    """Criterion 5."""
    game = Play()
    found = []
    for rows in (under(ROWS, 2), under(ROWS, 2), ROWS, under(ROWS, 3), under(ROWS, 3), under(ROWS, 3), under(ROWS, 3)):
        game.analyzer._memory = None  # as after a list that moved
        game.analyzer.shown.forget()
        found.append(unknown(look(game, rows, times=1)))
        game.now -= 0.1  # 0.15 seconds apart
    assert found == [[], [], [], [], [], [3], [3]]


@pytest.mark.parametrize("shown, expected", [
    ({}, [0]), ({"values": False}, [0]), ({"deals": False}, [0]), ({"deals": False, "values": False}, []), ({"own_prices": False, "checks": False}, [0])])
def test_it_goes_only_with_both_the_percent_and_the_prices(shown, expected):
    """Criterion 6."""
    assert unknown(look(Play(), under(ROWS, 0), shown=shown)) == expected


@pytest.mark.parametrize("seller, expected", [(ME, [1]), (None, [1])])
def test_it_stands_in_the_own_shop_and_in_one_whose_seller_does_not_read(seller, expected):
    """Criterion 7."""
    assert unknown(look(Play(), under(ROWS, 1), seller=seller)) == expected


@pytest.mark.parametrize("seller", [ME, None])
def test_none_stands_on_the_to_sell_dialog(seller):
    """Criterion 7."""
    assert labels(look(Play(), under(ROWS, 0, 1, 2), seller=seller, covers=[True] * 3 + [None] * 3)) == []


def test_it_stands_where_a_single_line_of_labels_does_and_stays_in_the_area():
    """Criterion 8."""
    game = Play()
    one, = [d for d in labels(look(game, under(ROWS, 2))) if d.text == "?"]
    assert (one.x, one.y, one.size, one.colour, one.background) == (339, 50 + 156 + 80 + 18 - 6, 10, "#000000", "#ffffff")
    game = Play()
    game.area = Area(100, 50, 250, 400, "", 1)
    assert unknown(look(game, under(ROWS, 2))) == []


def test_it_keeps_off_the_lines_of_what_a_scrolled_piece_costs():
    """Criterion 9: two texts of ours on each other cannot be read."""
    rows, box = [at(0, "Blue Avenger", 3_999_999), *[None] * 5], {**described(), "place": [14, 212, 224, 250]}
    seen = []
    for times in (1, 6):  # the verdict comes with the second picture, and the signs a little later
        game = Hover()
        for _ in range(times):
            values = {"player_shop": Value({**shop(rows, SELLER), "last_row_visible": False}, game.now, True), "descriptions": Value([box], game.now, True)}
            drawn = labels(on_display(game.analyzer.rows(State(game.now, values, {"player_shop": Area(100, 50, 512, 400, "", 1), "descriptions": Area(100, 50, 900, 700, "", 1)}), {})))
            game.now += 0.2
        seen.append(drawn)
    lines = [d for d in seen[1] if d.text.startswith(("Cost", "Asking", "one:"))]
    signs = [d for d in seen[1] if d.text == "?"]
    assert len(lines) == 3 and 0 < len(signs) < 5
    for sign in signs:
        assert all(sign.y + main.TALL * sign.size <= line.y or sign.y >= line.y + main.TALL * line.size for line in lines)


# A row that the overlay's own memory lost and the page's still has

def forgetful(game, rows=ROWS, **given):
    """The shop, then a picture without the scroll bar, after which the overlay's own memory (`covered.remember`) has no covered row. Gives the labels before."""
    before = beside(look(game, rows, times=1, **given))
    look(game, under(rows, 2, 3), **{**given, "bar": HIDDEN}, times=1)
    return before


def test_one_picture_without_the_scroll_bar_loses_no_label():
    """Criterion 10. The labels are there with the first picture, without the wait of the "?"."""
    game = Play()
    before = forgetful(game, bar=MIDDLE)
    for covered in ((2, 3), (1, 2, 3, 4)):
        assert beside(look(game, under(ROWS, *covered), times=1, bar=MIDDLE)) == before


def test_the_labels_from_the_page_are_those_of_the_row_as_it_was_last_read():
    """Criterion 10: also of one that was sold since the first look."""
    game = Play()
    sold = [*ROWS[:2], row("Opal", 902, 0, sold=True), *ROWS[3:]]
    look(game, ROWS, times=1, bar=MIDDLE)
    before = forgetful(game, sold, bar=MIDDLE)
    assert before[2] == ["902, market -"] and beside(look(game, under(sold, 2, 3), times=1, bar=MIDDLE)) == before


def test_with_no_row_read_a_description_must_say_why():
    """Criterion 11: over all rows with the mouse on the first one, and not with nothing that covers them, or with a description that opens further down."""
    for hover, there in ((mouse(0, name="Opal"), True), (None, False), (mouse(2, name="Opal"), False)):
        game = Play()
        before = forgetful(game, bar=MIDDLE)
        drawn = look(game, [None] * 6, bar=MIDDLE, hover=hover)
        assert beside(drawn) == before if there else unknown(drawn) == list(range(6))


@pytest.mark.parametrize("rows, bar", [([*ROWS[:2], *[None] * 4], HIDDEN), ([None] * 6, TOP)])
def test_none_while_the_list_may_have_moved(rows, bar):
    """Criterion 11: while the scroll bar does not read, or says another place."""
    game = Play()
    forgetful(game, bar=MIDDLE)
    drawn = beside(look(game, rows, bar=bar))
    assert not any("902" in text or "903" in text for texts in drawn for text in texts)
    assert drawn[2] == drawn[3] == (["?"] if bar is TOP else [])  # with the bar unread it can be the list's last page


@pytest.mark.parametrize("between", [
    [{"rows": OTHER_PAGE, "bar": TOP}],  # another page
    [{"rows": under(ROWS, 2, 3), "seller": None, "bar": HIDDEN}]])  # another shop can have been opened meanwhile
def test_none_of_a_page_that_was_perhaps_left(between):
    """Criterion 12: the web page shows such a row and marks it; a label cannot say so."""
    game = Play()
    look(game, ROWS, times=1, bar=MIDDLE)
    for one in between:
        look(game, one["rows"], times=1, **{"bar": MIDDLE, **{k: v for k, v in one.items() if k != "rows"}})
    assert unknown(look(game, under(ROWS, 2, 3), bar=MIDDLE)) == [2, 3]
    assert unknown(look(game, ROWS, times=1, bar=MIDDLE)) == []


def test_none_of_a_row_that_was_read_only_while_the_scroll_bar_did_not():
    """Criterion 13: the list was turned to a page not seen before, whose first row is like that of the page before. The helper takes its third row for one of the old page."""
    game = Play()
    look(game, under(ROWS, 2, 3), times=1, bar=MIDDLE)
    look(game, [ROWS[0], None, row("Opal", 77), None, None, None], times=1, bar=HIDDEN)
    drawn = beside(look(game, under(ROWS, 2, 3), bar=MIDDLE))
    assert drawn[2] == drawn[3] == ["?"]


def test_another_shop_shows_nothing_of_the_one_before():
    """Criterion 12."""
    game = Play()
    forgetful(game, bar=MIDDLE)
    assert unknown(look(game, [None, None, None, None, None, row("Opal", 77)], bar=MIDDLE, seller="Seller E", title="Other wares")) == list(range(5))


def test_a_deal_that_stays_beside_its_row_counts_in_the_shop_s_line():
    """Criterion 14: the line counts the percents that stand there."""
    def line(drawn):
        return [text for text in panel(drawn) if "good" in text]

    game = Play()
    market(game.store, "Opal", 2_000)
    before = line(look(game, ROWS, times=1, bar=MIDDLE))
    look(game, under(ROWS, 2, 3), times=1, bar=HIDDEN)
    assert "6 good" in before[0] and line(look(game, under(ROWS, 2, 3), times=1, bar=MIDDLE)) == before


def test_the_check_is_the_one_of_the_slot_where_the_row_is_remembered():
    """Criterion 15: two pieces alike in item and price, of which the second was hovered."""
    game = Play()
    rows = [avenger(), *ROWS[1:3], avenger(), *ROWS[4:]]
    look(game, rows, times=1, bar=TOP)
    game.hover(under(rows, 3), mouse(3), bar=TOP)
    before = beside(look(game, rows, times=1, bar=TOP))
    assert before[0][0] == "hover to check" and before[3] and before[3][0] != "hover to check"
    look(game, under(rows, 0, 3), times=1, bar=HIDDEN)
    assert beside(look(game, under(rows, 0, 3), times=1, bar=TOP)) == before


def test_the_verdict_never_takes_its_price_from_the_page_s_memory():
    """Criterion 16: the lines of the cost to make name an asking price, so they keep to the strict rule."""
    seen = []
    for bar in (MIDDLE, HIDDEN):
        game = Play(store_with(), now=NOW)
        rows, box = [avenger(3_999_999), *ROWS[1:]], {**described(), "place": mouse(0)["place"]}
        look(game, rows, times=1, bar=MIDDLE)
        look(game, under(rows, 0), times=1, bar=bar)
        for _ in range(3):
            drawn = game.look(under(rows, 0), mouse(0), whole=(box,), bar=MIDDLE)
        assert unknown(drawn) == []
        seen.append(any("to make from a clean one" in text for text in panel(drawn)))
    assert seen == [True, False]


# A row that was taken out while it was covered

SIX = [row(name, 401 + n) for n, name in enumerate(("Opal", "Leaf", "Red Potion", "Garnet", "Topaz", "Amethyst"))]


def pointed(k, name, **given):
    """The open description of an item that is no equipment, with the pointer's hand on row k."""
    return {**mouse(k, name=name, stats=None), "mouse": [50, 156 + 40 * k + 10], **given}


@pytest.mark.parametrize("seller", ["Seller D", ME])
@pytest.mark.parametrize("bar, there", [(TOP, range(1, 6)), (WHOLE, [1])])  # a list that can end has a row where the description says so
@pytest.mark.parametrize("forgets", [False, True])  # whether the overlay's own memory has the rows, or only the page's
def test_a_description_of_another_item_takes_the_labels_of_its_row_and_of_those_below(forgets, bar, there, seller):
    """Criterion 17."""
    game = Play()
    before = beside(look(game, SIX, bar=bar, seller=seller))
    if forgets:
        look(game, under(SIX, 2, 3), bar=HIDDEN, seller=seller, times=1)
    left = [*SIX[:1], *SIX[2:]]
    assert beside(look(game, under(SIX, 1, 2, 3, 4, 5), hover=pointed(1, "Leaf"), bar=bar, seller=seller, times=1)) == before
    for name, times in (("Red Potion", 1), ("Red Potion", 3), ("Leaf", 1), (None, 1)):  # nothing brings them back
        drawn = look(game, [SIX[0], *[None] * 5], hover=pointed(1, name), bar=bar, seller=seller, times=times)
        assert beside(drawn)[0] == before[0] and not any(text != "?" for texts in beside(drawn)[1:] for text in texts)
        if times == 3:
            assert unknown(drawn) == list(there)
    assert unknown(look(game, left + ([row("Leaf", 9)] if bar is TOP else []), bar=bar, seller=seller, times=1)) == []


def test_with_the_mouse_on_the_first_row_all_labels_go():
    """Criterion 17: no row reads then."""
    game = Play()
    look(game, SIX, bar=TOP)
    assert unknown(look(game, [None] * 6, hover=pointed(0, "Leaf"), bar=TOP)) == list(range(6))


@pytest.mark.parametrize("name, given, rows", [
    ("Blue Avenger", {"improved": 1, "gender": "F"}, [avenger(), *SIX[1:]]),  # its number and gender stand beside its name
    ("Blue Avenger", {}, [row("Blue Av...", 5, category="Equip"), *SIX[1:]]),  # a name that the shop shortens
    ("Blue Aven", {}, [avenger(), *SIX[1:]]), (None, {"stats": mouse(1)["stats"]}, SIX),  # one that reads in part, or not
    ("Garnet", {"mouse": None}, SIX), ("Garnet", {"mouse": None, "at_edge": True}, SIX)])  # it is not certain where the mouse is
def test_a_right_label_never_goes_for_a_description_that_is_not_certain(name, given, rows):
    """Criterion 18."""
    game = Play()
    rows = [rows[1], rows[0], *rows[2:]]  # the row in question is the second one
    before = beside(look(game, rows, bar=TOP))
    assert beside(look(game, [rows[0], *[None] * 5], hover=pointed(1, name, **given), bar=TOP)) == before


def test_a_description_left_over_from_the_page_before_takes_no_label():
    """Criterion 18."""
    game = Play()
    before = beside(look(game, SIX, bar=TOP))
    look(game, [OTHER_PAGE[0], *[None] * 5], hover=pointed(1, "Diamond"), bar=MIDDLE)
    look(game, SIX, hover=pointed(1, "Diamond"), bar=TOP, times=1)
    assert beside(look(game, [SIX[0], *[None] * 5], hover=pointed(1, "Diamond"), bar=TOP)) == before


# What the review of round 2 found besides

@pytest.mark.parametrize("hand", [False, True])
@pytest.mark.parametrize("maker", [False, True])
@pytest.mark.parametrize("into", [0, 10, 30, 33, 34, 35])
def test_all_labels_stay_with_the_mouse_at_any_height_of_the_first_row(into, maker, hand):
    """Criterion 19: also on its last pixels, with a line naming the piece's maker, which puts the description lower."""
    game = Play()
    rows = [avenger(), *ROWS[1:]]
    before = beside(look(game, rows, bar=TOP))
    hover = mouse(0, into, maker=maker)
    assert beside(look(game, [None] * 6, hover={**hover, "mouse": [50, 156 + into]} if hand else hover, bar=TOP)) == before


@pytest.mark.parametrize("hover, whole", [
    ({"stats": None}, None), ({"name": "New Hat"}, None), ({"name": "New Hat"}, "with its stats")])  # known for a piece by its name, or by its stats alone
def test_the_line_with_the_maker_is_allowed_for_with_every_piece_of_equipment(hover, whole):
    """Criterion 19."""
    game = Play()
    rows, hover = [{**avenger(), "name": hover.get("name", "Blue Avenger")}, *ROWS[1:]], {**mouse(0, 34, maker=True), **hover}
    before = beside(look(game, rows, bar=TOP))
    found = None if whole is None else ({**hover, "equipment": {}, "stats": None},)
    assert beside(look(game, [None] * 6, hover=hover, whole=found, bar=TOP)) == before


def test_the_place_of_another_item_s_description_or_of_one_further_down_explains_no_unread_list():
    """Criterion 19: such an item has no maker's line, and with the mouse on the second row the first one should read."""
    for hover in ({**mouse(1, 18, name="Opal", stats=None)}, {**mouse(1, 18), "mouse": [50, 156 + 40 + 18]}, mouse(1, 22)):
        game = Play()
        look(game, [ROWS[0], avenger() if hover["name"] == "Blue Avenger" else ROWS[1], *ROWS[2:]], bar=TOP)
        assert unknown(look(game, [None] * 6, hover=hover, bar=TOP)) == list(range(6))


@pytest.mark.parametrize("seller, bar", [("Seller D", HIDDEN), (None, END)])
def test_no_question_mark_past_the_end_of_a_page_that_is_not_certain(seller, bar):
    """Criterion 20: the page's memory has six rows, but of the page before, or of a shop that can be another one."""
    game = Play()
    forgetful(game, bar=END if seller is None else TOP)
    assert unknown(look(game, [ROWS[0], *[None] * 5], bar=bar, seller=seller)) == []


def test_two_pictures_without_the_scroll_bar_keep_no_covered_row():
    """Criterion 21: the page can have been turned between the two, to one with an alike row."""
    game = Play()
    look(game, ROWS, bar=HIDDEN, times=1)
    drawn = beside(look(game, [ROWS[0], *[None] * 5], bar=HIDDEN, times=1))
    assert drawn[0] and drawn[1:] == [[]] * 5
