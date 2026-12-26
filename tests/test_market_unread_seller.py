"""A player's shop whose seller does not read shows the rows that read, and nothing of it is stored (work item
2026-12-24-market-analyzer-a-player-s-shop-whose-seller-cannot-be-read-still-shows-its-rows). Every seller and title here is invented, never a real player's."""

from __future__ import annotations

import json
import sqlite3
from dataclasses import replace

import pytest

from leafpeek.plugin import Text, actions_of
from on_overlay import on_display
from test_market_analyzer import row
from test_market_checks import HIDDEN, ME, TOP, WHOLE, labels, mouse, opal, panel, under
from leafpeek.plugins.market_analyzer.main import BLACK
from test_market_deals import market
from test_market_page_groups import Details
from test_market_remembered import BOTTOM, FIRST, NONE, SECOND, Watched, asked, cells, shown

PANEL = "Seller's name not read, so nothing is recorded"
PAGE = "The seller's name is not read, so nothing is recorded."
TABLES = "visits", "listings", "sales", "checks", "slots"
OTHER = [FIRST[0], opal(702), opal(703), None, opal(705), opal(706)]  # its first row is the first shop's too


def stored(game):
    return {table: game.store._db.execute(f"select * from {table}").fetchall() for table in TABLES}


def lines(section):
    """The words below the rows."""
    return ["".join(piece["text"] for piece in part["pieces"]) for part in section["parts"][1:]]


def beside(game):
    """The labels of each row on the game."""
    found = [[] for _ in range(6)]
    for one in labels(game.drawn):
        found[int((one.y - 206) // 40)].append(one.text)
    return found


# What is shown (criterion 1)

def test_the_rows_that_read_are_shown_with_their_market_values():
    game = Watched()
    section = game.see(under(FIRST, 2), seller=None)
    assert shown(section) == asked(under(FIRST, 2)) and section["title"] == "Shop open now"
    assert cells(section)[0][3] == {"price": 600, "note": "sold in 3 shops, last seen today"} and cells(section)[0][1] == {"text": "-17%", "chip": True}
    assert cells(section)[3][1] == {"text": "SOLD", "tone": "info", "chip": True}
    assert beside(game) == [["-17%", "501, market sold 600"], ["1.20M, market -"], [], ["900, market -"], ["-", "429 each, market -"], ["-16%", "506, market sold 600"]]


def test_the_panel_and_the_page_say_once_that_nothing_is_recorded_and_why():
    game = Watched()
    section = game.see(FIRST, seller=None)
    assert panel(game.drawn)[1:] == [PANEL] and len(PANEL) <= 48  # what the overlay's panel does not cut
    assert [line for line in lines(section) if "recorded" in line and "name" in line] == [PAGE] and lines(section)[0] == PAGE


def test_the_column_of_prices_is_not_called_recorded_there():
    game = Watched()
    named, unnamed = game.see(FIRST), game.see(FIRST, seller=None, title="Another")
    assert named["parts"][0]["columns"][2] == "Recorded" and unnamed["parts"][0]["columns"][2] == "Price"


def test_the_page_says_that_the_shop_s_own_prices_can_be_among_the_market_value():
    """Nobody knows whose they are, so they cannot be left out."""
    game = Watched()
    market(game.store, "Topaz", 700, sellers=("Seller D", "Seller E", "Seller F"))
    named, unnamed = game.see(FIRST), game.see(FIRST, seller=None, title="Another")
    assert cells(named)[3][3]["note"] == "too few seen sold" and cells(unnamed)[3][3] == {"price": 700, "note": "sold in 3 shops, last seen today"}
    assert "without this shop's own prices" in lines(named)[0]
    assert "without this shop's own prices" not in lines(unnamed)[1] and "this shop's own among them, if it has any on record" in lines(unnamed)[1]


def test_a_shop_of_which_no_row_reads_says_so():
    game = Watched()
    section = game.see(NONE, seller=None)
    assert shown(section) == NONE and lines(section)[0] == PAGE and not labels(game.drawn) and panel(game.drawn)[1:] == [PANEL]


def test_the_player_s_last_own_price_stands_beside_a_row_as_in_any_other_shop():
    game = Watched()
    for _ in range(3):
        game.see([opal(550)], seller=ME)
    for _ in range(6):
        game.see(None)
    game.see(FIRST, seller=None)
    assert "yours 550" in beside(game)[0] and "yours 550" not in beside(game)[1]


def test_while_the_records_cannot_be_read_the_rows_show_their_prices():
    game = Watched()
    game.see(FIRST, seller=None)
    before = shown(game.see(FIRST, seller=None))
    game.now += 100  # past what is kept
    database, game.store._db = game.store._db, Refusing()
    section = game.see(FIRST, seller=None)
    game.store._db = database
    assert shown(section) == before and cells(section)[0][3]["note"] == "the records cannot be read now"


def test_equipment_says_the_same_while_the_records_cannot_be_read_and_the_shop_before_is_still_open():
    game = Watched()
    game.see(None)
    database, game.store._db = game.store._db, Refusing()
    game.see(FIRST)
    section = game.see(OTHER[1:3] + [FIRST[1]], seller=None, title="Another")
    game.store._db = database
    assert game.analyzer.visits.open is not None and cells(section)[2][3]["note"] == "its stats are not kept here"


def test_while_no_picture_comes_the_page_shows_no_shop():
    game = Watched()
    game.see(FIRST, seller=None)
    list(game.analyzer.rows(replace(game.picture(FIRST, seller=None), picture_time=None), {}))
    assert game.page()[3]["parts"][0]["rows"] == []


class Refusing:
    def __getattr__(self, name):
        def refuse(*_, **__):
            raise sqlite3.OperationalError("database is locked")
        return refuse


# Nothing is stored (criterion 2)

def test_nothing_is_stored_of_a_shop_whose_seller_never_reads():
    game = Watched()
    game.see(FIRST)
    for _ in range(6):
        game.see(None)
    before = stored(game)
    for look in range(30):
        game.see(FIRST if look % 2 else SECOND, bar=TOP if look % 2 else BOTTOM, seller=None)
        game.see(under(FIRST, 1), mouse(1), bar=TOP, seller=None)
    for _ in range(6):
        game.see(None)
    assert stored(game) == before and all(before[table] for table in ("visits", "listings")) and not game.analyzer._waiting and game.analyzer.visits.open is None


@pytest.mark.parametrize("own", [False, True])
def test_what_is_stored_once_the_seller_reads_is_as_if_the_shop_was_opened_then(own):
    game, alone = Watched(), Watched()
    seller = ME if own else "Seller D"
    for look in range(3):
        game.see(under(FIRST, 5), mouse(1) if look else None, seller=None)
        alone.see(None)
    for one in (game, alone):
        for _ in range(3):
            one.see(under(SECOND, 0), seller=seller)
        for _ in range(6):
            one.see(None)
    assert stored(game) == stored(alone) and [visit[1] for visit in stored(game)["visits"]][-1] == seller


def test_a_visit_that_is_still_open_takes_nothing_of_the_next_shop():
    """The next one was opened at once: the mouse lies on a piece like the first one's, in the same place."""
    game, alone = Watched(), Watched()
    for one in (game, alone):
        one.see(FIRST)
    for _ in range(3):
        game.see([opal(702), FIRST[1], None, None, None, opal(703)], mouse(1), seller=None, title="Another")
        alone.see(None)
    assert game.analyzer.visits.open is not None
    for one in (game, alone):
        for _ in range(6):
            one.see(None)
    assert stored(game) == stored(alone) and stored(game)["slots"] and not stored(game)["checks"]


# Whose shop it is, nobody knows (criterion 3)

def test_nothing_is_said_of_whose_shop_it_is_and_no_deal_is_marked():
    game = Watched()
    rows = [opal(100), opal(9_000)]
    for title in ("Made-up wares", None):
        section = game.see(rows, seller=None, title=title)
        said = json.dumps([section, panel(game.drawn)]).lower()
        assert not any(word in said for word in ("your shop", "'s shop:", "deals", '"good"', '"bad"', '"mark"'))
        assert [one.colour for one in labels(game.drawn) if one.text.endswith("%")] == [BLACK, BLACK]
    game.see(rows)
    assert "1 good and 1 bad deal" in panel(game.drawn)[-1]


def test_an_item_opened_there_marks_no_deal():
    game = Watched()
    section = game.see(FIRST, seller=None)
    actions_of(game.analyzer.web_panel({}))["click"][section["parts"][0]["rows"][0]["id"]]()
    detail = json.dumps(game.see(FIRST, seller=None)["parts"][0]["rows"][0]["detail"])
    assert len(detail) > 500 and '"good"' not in detail and '"bad"' not in detail


@pytest.mark.parametrize("covered, drawn", [(2, True), (3, False)])
def test_no_label_lies_on_the_game_s_dialog(covered, drawn):
    """The player's own shop, in which it opens, can be the one whose seller does not read."""
    game = Watched()
    state = game.picture(under(FIRST, *range(covered)), seller=None)
    state.values["player_shop"].value["covered"] = [True] * covered + [None] * (6 - covered)
    game.drawn = list(game.analyzer.rows(replace(state, picture_time=game.now), {}))
    assert bool(labels(game.drawn) or [one for one in game.drawn if type(one).__name__ == "When"]) is drawn and panel(on_display(game.drawn))[1:] == [PANEL]


# Two shops one after the other (criterion 4)

@pytest.mark.parametrize("title", ["Made-up wares", None])
@pytest.mark.parametrize("seller", [None, "Seller D"])
@pytest.mark.parametrize("bar", [WHOLE, TOP, HIDDEN])
def test_rows_of_the_first_shop_never_stand_beside_the_second(bar, seller, title):
    game = Watched()
    for _ in range(2):
        game.see(FIRST, bar=bar, seller=seller)
    for rows in (OTHER, under(OTHER, 1, 2), under(OTHER, 0, 1, 2), OTHER, NONE):
        section = game.see(rows, bar=bar, seller=None, title=title)
        if section["title"] == "Shop open now":
            assert shown(section) == asked(rows)
            assert all(some in ([], ["?"]) if one is None else some and some != ["?"] for one, some in zip(rows, beside(game)))
        else:  # a row reads as in the visit that is still open, and its title does too or is covered: as before this change
            assert seller and all(price in (None, there) for price, there in zip(shown(section), asked(OTHER)))


def test_the_shop_s_rows_go_with_it():
    game = Watched()
    game.see(FIRST)
    game.see(OTHER, seller=None, title="Another")
    assert game.analyzer.visits.open is not None
    section = game.see(None)
    assert shown(section) == [] and section["parts"][0]["empty"].startswith("No player shop in sight.")


# The seller reads a moment later (criterion 5)

def test_the_shop_is_as_ever_once_its_seller_reads_and_an_opened_row_stays_open():
    game, alone = Watched(), Watched()
    game.see(FIRST, bar=TOP, seller=None)
    alone.see(None)
    actions_of(game.analyzer.web_panel({}))["click"]["shop 1 Opal"]()
    actions_of(alone.analyzer.web_panel({}))
    section, expected = game.see(FIRST, bar=TOP), alone.see(FIRST, bar=TOP)
    assert section["title"] == "Seller D's shop · Made-up wares" and cells(section) == cells(expected) and lines(section) == lines(expected)
    assert len(section["parts"][0]["rows"][0]["detail"]) > 1
    assert [repr(one) for one in labels(game.drawn)] == [repr(one) for one in labels(alone.drawn)] and panel(game.drawn) == panel(alone.drawn)


def press(game, starts, name=""):
    """Clicks the first button or row whose id begins so."""
    clicks = actions_of(game.analyzer.web_panel({}))["click"]
    clicks[next(id for id in clicks if id.startswith(starts) and name in id)]()


def shown_piece(game):
    """Which piece the details of the shop's Blue Avenger show, opened under its row."""
    line = lambda: next(one for one in game.page()[3]["parts"][0]["rows"] if one["cells"][0]["text"] == "Blue Avenger")  # noqa: E731
    if line()["id"] not in game.analyzer.page.opened:
        press(game, line()["id"])
    return Details(line()["detail"]).shown


def with_a_piece_set():
    """A shop whose seller does not read, and in it the piece that is shown at first and the one that was set then."""
    game = Watched()
    for _ in range(4):
        game.see(under(FIRST, 2), mouse(1))  # so that there is a price of a piece that is not the average one
    for _ in range(6):
        game.see(None)
    game.see(FIRST, seller=None)
    usual = shown_piece(game)
    press(game, "show shop 2")
    assert shown_piece(game) != usual
    return game, usual, shown_piece(game)


def test_a_piece_that_is_set_does_not_stand_in_the_next_shop_whose_seller_does_not_read():
    game, usual, now = with_a_piece_set()
    game.see(FIRST, seller=None)
    assert shown_piece(game) == now  # as long as the shop is open
    game.see([FIRST[0], FIRST[1], *OTHER[2:]], seller=None, title="Another")
    assert shown_piece(game) == usual


def test_a_piece_that_is_set_stays_once_the_seller_of_its_shop_reads():
    game, _, now = with_a_piece_set()
    game.see(FIRST)
    assert shown_piece(game) == now
    for _ in range(9):  # longer than the seller is remembered
        section = game.see(FIRST, seller=None)
    assert section["title"] == "Shop open now" and shown_piece(game) == now  # nor does it go when the name is covered again
    press(game, "back shop 2")
    usual = shown_piece(game)
    game.see(FIRST)
    assert usual != now and shown_piece(game) == usual


def test_a_seller_covered_for_longer_than_its_visit_leaves_the_rows():
    game = Watched()
    game.see(FIRST)
    said = [game.see(FIRST, seller=None) for _ in range(6)]
    assert [shown(section) for section in said] == [asked(FIRST)] * 6
    assert said[0]["title"].startswith("Seller D's shop") and said[-1]["title"] == "Shop open now" and lines(said[-1])[0] == PAGE


# Hovers (criterion 7)

def test_equipment_asks_for_no_hover_and_the_page_says_that_nothing_is_kept():
    game = Watched()
    for _ in range(4):
        section = game.see(under(FIRST, 2), mouse(1), seller=None)
    assert cells(section)[1][3]["note"] == "its stats are not kept here" and "note" not in cells(section)[1][0]
    assert beside(game)[1] == ["1.20M, market -"] and not any("hover" in line for line in lines(section))
    assert game.page()[2]["parts"][0]["pieces"][0]["text"] == "The seller's name is not read, so nothing is kept." and panel(game.drawn)[1:] == [PANEL]


@pytest.mark.parametrize("seller, advice", [("Seller D", True), (None, False)])
def test_an_item_opened_there_asks_for_no_hover_either(seller, advice):
    game = Watched()
    game.see(FIRST, seller=seller)
    shown_piece(game)
    said = json.dumps(game.page()[3], ensure_ascii=False)
    assert '"none checked: hover one"' in said if advice else '"none checked"' in said and "hover one" not in said.lower()


def test_a_visit_that_is_still_open_lends_neither_its_checks_nor_its_title():
    game = Watched()
    for _ in range(4):
        game.see(under(FIRST, 2), mouse(1))
    assert "enhancements left" in cells(game.see(FIRST))[1][0]["note"]
    section = game.see([opal(702), FIRST[1], opal(703)], seller=None, title="Another")
    assert game.analyzer.visits.open is not None and "note" not in cells(section)[1][0] and beside(game)[1] == ["1.20M, market -"]
    assert game.analyzer._page["title"] == "Another"
    game.see([opal(702), opal(703)], seller=None, title=None)
    assert game.analyzer.visits.open is not None and game.analyzer._page["title"] == ""


@pytest.mark.parametrize("between, kept", [("Seller D", 1), (None, 0)])
def test_a_hover_that_waits_for_its_row_is_given_up_where_the_seller_does_not_read(between, kept):
    """The next shop can have been opened: its row is another piece."""
    game = Watched()
    for _ in range(2):
        game.see(under(FIRST, 1), mouse(1), 0.25)
    game.see(NONE, None, 0.25, seller=between, title=None)
    game.see(FIRST, None, 0.25)
    assert len(list(game.analyzer.visits.open.checks)) == kept


def test_a_scrolled_item_gets_no_verdict():
    from leafpeek.plugins.market_analyzer import main
    game = Watched()
    asked_for = []
    game.analyzer._verdict = lambda *given: asked_for.append(given) or iter(())
    for _ in range(3):
        game.see(under(FIRST, 2), mouse(1), seller=None)
    assert not asked_for and main.SELLER_NOT_READ == PANEL and not any(isinstance(one, Text) and "Asking" in one.text for one in game.drawn)
    game.see(FIRST)
    assert len(asked_for) == 1
