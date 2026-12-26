"""The labels beside a shop's rows stay while a description lies over them, and a row that is there but not known has a "?" (work item
2026-12-25-market-analyzer-the-labels-beside-a-shop-s-rows-stay-while-a-description-lies-over-them-and-an-unknown-row; the numbers are its criteria)."""

from __future__ import annotations

import pytest

from leafpeek.plugin import Area, State, Value
from leafpeek.plugins.market_analyzer import main
from on_overlay import on_display
from test_market_analyzer import row, shop
from test_market_checks import HIDDEN, ME, PIECES_FOR_SALE, TOP, WHOLE, Play, labels, piece, under
from test_market_scroll_overlay import SELLER, Hover, at, described

MIDDLE, END = (False, False, 93), (False, True, 186)
ROWS = [row("Opal", 900 + n) for n in range(6)]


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


def test_a_row_that_the_page_still_shows_is_there():
    """Criterion 4: the scroll bar was hidden in one picture, so the labels are forgotten, and the page keeps its rows (`RememberedShop`)."""
    game = Play()
    look(game, ROWS, bar=END)
    look(game, under(ROWS, 4, 5), bar=HIDDEN, times=1)
    assert unknown(look(game, under(ROWS, 4, 5), bar=END)) == [4, 5]


def test_it_waits_for_a_moment_so_that_a_passing_mouse_makes_none():
    """Criterion 5."""
    game = Play()
    found = []
    for rows in (under(ROWS, 2), under(ROWS, 2), ROWS, under(ROWS, 3), under(ROWS, 3), under(ROWS, 3), under(ROWS, 3)):
        game.analyzer._memory = None  # as after a list that moved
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
