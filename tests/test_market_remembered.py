"""A shop's covered rows stay on the Market Analyzer's web page, and beside the rows on the game where that is certain (tests/test_market_labels_stay.py) (work item
2026-12-23-plugins-keep-showing-what-was-read-before-while-something-covers-it-such-as-the-rows-of-an-open-shop). The rule itself is in tests/test_remembered.py.
Every seller and title here is invented, never a real player's."""

from __future__ import annotations

from dataclasses import replace
from itertools import chain

import pytest

from leafpeek.helpers import RememberedRow, RememberedShop
from leafpeek.plugin import Text, actions_of
from leafpeek.plugins.market_analyzer import main
from on_overlay import on_display
from test_market_analyzer import listed, row
from test_market_checks import HIDDEN, ME, TOP, WHOLE, Play, avenger, mouse, opal, under
from test_market_deals import market
from test_market_scroll_overlay import REQUEST, described

BOTTOM = (False, True, 186)
FIRST = [opal(501), avenger(1_200_001), opal(503), row("Topaz", 900, 0, sold=True), row("Mokbi Throwing Stars", 299_999, per_bundle=700), opal(506)]
SECOND = [opal(601), opal(602), avenger(1_300_003), opal(604), opal(605), opal(606)]
OWN = [opal(803), avenger(1_200_001), opal(805), opal(806)]
NONE = [None] * 6
VIOLET = {"tone": "remembered"}


class Watched(Play):
    """The page after each picture."""

    def __init__(self, **given):
        super().__init__(now=10_000_000.0, **given)
        market(self.store, "Opal", 600)

    def see(self, rows, hover=None, seconds=0.5, **given):
        """The section "Shop open now"."""
        state = self.picture(rows, hover, **given) if rows is not None else self.state(None, player=ME)
        self.drawn = on_display(self.analyzer.rows(replace(state, picture_time=self.now), {}))
        self.now += seconds
        return self.page()[3]


def cells(section):
    return [one["cells"] for one in section["parts"][0]["rows"]]


def shown(section):
    """The price that each row says, in all: None where it does not read."""
    return [None if one[0] == "Not read" else round(one[2].get("price", one[2].get("number", 0)) * (700 if "Stars" in one[0]["text"] else 1)) for one in cells(section)]


def asked(rows):
    return [one and one["price"] for one in rows]


# How a covered row looks

def test_a_row_changes_its_look_once_it_was_covered_for_a_second():
    game = Watched()
    before = cells(game.see(FIRST, seconds=1.3))
    for seconds in (0.9, 0.1):  # covered for 0 and for 0.9 seconds
        assert cells(game.see(under(FIRST, 0, 3), seconds=seconds)) == before
    after = cells(game.see(under(FIRST, 0, 3)))
    assert after[0] == [{**before[0][0], **VIOLET}, before[0][1], {**before[0][2], **VIOLET, "note": "covered now"}, before[0][3]]
    assert before[0][1]["tone"] == "good" and [after[k] for k in (1, 2, 4, 5)] == [before[k] for k in (1, 2, 4, 5)]
    assert cells(game.see(FIRST)) == before


def test_a_row_of_a_page_that_was_left_is_marked_at_once_until_it_is_read_again():
    """It can have changed while the other page was open, so it never looks freshly read."""
    game = Watched()
    before = cells(game.see(FIRST, bar=TOP))
    game.see(SECOND, bar=BOTTOM)
    after = cells(game.see(under(FIRST, 0, 5), bar=TOP))
    for k in (0, 5):
        assert after[k] == [{**before[k][0], **VIOLET}, before[k][1], {**before[k][2], **VIOLET, "note": "covered now"}, before[k][3]]
    assert after[1:5] == before[1:5]
    game.see(FIRST, bar=TOP)
    assert cells(game.see(under(FIRST, 0, 5), bar=TOP)) == before


def test_a_covered_row_is_marked_at_once_while_the_seller_s_name_is_covered_too():
    """Another shop with the same title and the same first row can have been opened."""
    game = Watched()
    game.see(FIRST)
    for _ in range(2):
        after = cells(game.see(under(FIRST, 1, 2), seller=None))
        assert [one[2].get("tone") for one in after] == [None, "remembered", "remembered", None, None, None]


def test_a_covered_sold_row_still_says_so_in_words():
    game = Watched()
    game.see(FIRST)
    game.see(under(FIRST, 3), seconds=2)
    assert cells(game.see(under(FIRST, 3)))[3][:3] == [{"text": "Topaz", "item": "Topaz", **VIOLET}, {"text": "SOLD", "tone": "info", "chip": True},
                                                      {"price": 900, "note": "covered now", **VIOLET}]


@pytest.mark.parametrize("seconds, words", [(9.9, "covered now"), (10, "10 s ago"), (29.9, "20 s ago"), (59.9, "50 s ago"), (60, "1 min ago"), (179, "2 min ago")])
def test_the_words_say_how_old_it_is_in_steps(seconds, words):
    game = Watched()
    game.see(FIRST, seconds=0.25)
    game.see(under(FIRST, 0), seconds=seconds - 0.25)
    assert cells(game.see(under(FIRST, 0)))[0][2]["note"] == words


def lines(section):
    """How many lines each row has, while no text is wider than its column, and the longest text below a price."""
    return [max(1 + ("note" in cell) for cell in one if isinstance(cell, dict)) for one in cells(section)], max(len(one[2].get("note", "")) for one in cells(section))


def test_no_line_is_added_and_no_column_grows():
    """Equipment has its stats below its name, and a bundle its words below its price: both stay."""
    game = Watched()
    for _ in range(2):
        game.see(under(FIRST, 1), mouse(1))
    before = game.see(FIRST)
    game.see(NONE, seconds=2)
    after = game.see(NONE)
    assert lines(after) == lines(before) and [one[2]["tone"] for one in cells(after)] == ["remembered"] * 6
    assert cells(after)[1][0]["note"] == cells(before)[1][0]["note"] == "DEX 9 (+3), LUK 10 (+10), MaxMP 5, Weapon Def. 83, 0 enhancements left"
    assert cells(after)[4][2] == {**cells(before)[4][2], **VIOLET, "hint": "covered now"} and cells(after)[4][2]["note"] == "700 for 299,999"


def test_the_player_s_own_shop_keeps_its_rows_under_the_game_s_dialog():
    game = Watched()
    before = game.see(FIRST, seller=ME)
    after = game.see(NONE, seller=ME)
    assert shown(after) == asked(FIRST) and after["title"] == before["title"]
    game.now += 1
    assert cells(game.see(NONE, seller=ME))[0][1] == cells(before)[0][1] == {"text": "-17%", "chip": True}


# The slot, its check, and what is open

def test_a_row_that_reads_again_has_its_check_and_its_details_stay_open():
    """Page 2 and back, the bar covered, then nothing that says where the list is, and the bar again."""
    game = Watched()
    game.see(FIRST, bar=TOP)
    for _ in range(2):
        game.see(under(FIRST, 1), mouse(1), bar=TOP)
    read = cells(game.see(FIRST, bar=TOP))[1]
    actions_of(game.analyzer.web_panel({}))["click"]["shop 2 Blue Avenger"]()

    def second(section):
        one = section["parts"][0]["rows"][1]
        return one["cells"][0]["note"], one["id"], len(one["detail"]) > 1

    expected = read[0]["note"], "shop 2 Blue Avenger", True
    assert second(game.see(FIRST, bar=TOP)) == expected
    game.see(SECOND, bar=BOTTOM)
    for rows, bar in ((under(FIRST, 0, 2, 4), HIDDEN), (under(FIRST, 1), HIDDEN), (under(FIRST, 1), TOP), (NONE, TOP), (FIRST, HIDDEN)):
        assert second(game.see(rows, bar=bar)) == expected


def test_without_a_page_the_rows_that_read_are_shown_without_a_slot():
    game = Watched()
    section = game.see(FIRST, bar=HIDDEN)
    assert shown(section) == asked(FIRST) and [one["id"] for one in section["parts"][0]["rows"]][:2] == ["shop ? 1 Opal", "shop ? 2 Blue Avenger"]


def test_a_row_s_number_goes_by_the_pages_that_the_helper_knows():
    """Three pages, and a dialog over the last one, whose two rows then look like six covered ones: `ShopSlots` takes that for another list and forgets
    how many pages there are, and the page does not."""
    game, middle = Watched(), [opal(701 + k) for k in range(6)]
    game.see(FIRST, bar=TOP)
    game.see(middle, bar=(False, False, 93))
    before = game.see(SECOND[:2], bar=BOTTOM)
    after = game.see(NONE, bar=BOTTOM)
    assert game.analyzer.slots.pages is None and [[one["id"] for one in section["parts"][0]["rows"]] for section in (before, after)] == [["shop 13 Opal", "shop 14 Opal"]] * 2


# Never another page's or another shop's

def test_another_page_and_another_shop_show_nothing_of_the_first():
    game = Watched()
    game.see(FIRST, bar=TOP)
    assert shown(game.see(NONE, bar=BOTTOM)) == NONE
    game.see(FIRST, bar=TOP)
    for title in ("Made-up wares", None):
        assert set(shown(game.see(NONE, bar=TOP, seller=None, title=title))) <= {None}
    assert shown(game.see(NONE, bar=TOP, seller="Seller K")) == NONE


def test_a_shop_whose_seller_never_reads_shows_only_what_reads_now():
    """Nothing tells for certain that it is still the same shop (tests/test_market_unread_seller.py)."""
    game = Watched()
    for rows in (FIRST, under(FIRST, 1, 2), NONE):
        assert shown(game.see(rows, seller=None)) == asked(rows)


# An evening of shopping

def evening(game, seconds):
    """One shop of two pages, the mouse down each page's rows, the page turned and back; closed, and the next shop at once, its seller covered at first.
    Gives, picture by picture, the seller, what truly stands there, what the picture reads and what the page says."""
    third = [opal(701 + k) for k in range(6)]

    def look(seller, truth, hidden=(), bar=TOP, k=None, name=True):
        hover = None if k is None else mouse(k, name=truth[k]["name"], **({} if truth[k]["category"] == "Equip" else {"stats": None}))
        rows = under(truth, *hidden)
        return seller, truth, rows, game.see(rows, hover, seconds, seller=seller if name else None, bar=bar)

    def down(seller, truth, bar):
        """The hand covers its row, and an item's details the four below it, and, at every other row, the scroll bar."""
        yield look(seller, truth, bar=bar)
        for k in range(6):
            for _ in range(2):
                yield look(seller, truth, range(k, min(k + 5, 6)), HIDDEN if k % 2 else bar, k)
        yield look(seller, truth, bar=bar)

    yield from down("Seller D", FIRST, TOP)
    yield look("Seller D", SECOND, range(0, 3), HIDDEN)  # a turn often begins so
    yield from down("Seller D", SECOND, BOTTOM)
    yield look("Seller D", FIRST, range(3, 6), HIDDEN)
    yield look("Seller D", FIRST, range(0, 5), TOP)
    yield from down("Seller D", FIRST, TOP)
    game.see(None, None, seconds)
    yield look("Seller K", third, range(6), TOP, name=False)
    yield look("Seller K", third, range(1, 6), TOP, name=False)
    yield from down("Seller K", third, TOP)
    for _ in range(6):
        game.see(None, None, seconds)


@pytest.mark.parametrize("seconds", [0.5, 1.3])
def test_an_evening_shows_every_row_that_is_known_and_never_an_old_one(seconds):
    kept = 0
    for seller, truth, rows, section in evening(Watched(), seconds):
        said, read = shown(section), asked(rows)
        if section["title"] != "Shop open now" and not section["title"].startswith(seller):
            assert set(said) <= {None}  # the next shop, before its seller reads
            continue
        assert all(price in (None, true) for price, true in zip(said, asked(truth)))
        if section["title"] != "Shop open now":
            assert all(price is None or price == there for price, there in zip(read, said))
        kept += sum(there is not None and price is None for price, there in zip(read, said))
    assert kept >= 150  # of the 180 covered places on the mouse's way


def test_the_mouse_down_the_rows_hides_none():
    game = Watched()
    looks = [section for (_, truth, _, section), _ in zip(evening(game, 0.5), range(14))]
    assert [shown(section) for section in looks] == [asked(FIRST)] * 14


# Shown is not stored

class Inventing(RememberedShop):
    """Makes up a row for every covered place: another price, count and sale for one that is known, and an item for one that is not."""

    def follow(self, state):
        super().follow(state)
        self.rows = tuple(RememberedRow({**(one.entry or opal(7)), "price": 7, "count": 99, "sold": k % 2 == 0}, state.time - 60, state.time - 60, by_bar=True)
                          if one.entry is None or one.remembered else one for k, one in enumerate(self.rows))


def deciding(game, seconds):
    """What is decided while rows are covered: the verdict on the scrolled piece under the mouse, and what the player's own shop has sold."""
    hovered = mouse(1)
    whole = ({**described(), "place": hovered["place"]},)
    yield game.see(FIRST, seconds=seconds, seller="Seller V")
    for _ in range(3):
        yield game.see(under(FIRST, 1), hovered, seconds, seller="Seller V", whole=whole)
    for _ in range(6):
        game.see(None, None, seconds)
    for left in (9, 6, 6, 2):
        stock = [opal(801, count=left), row("Topaz", 900, left), *OWN]
        for hidden in ((), (), (0, 1, 2), range(6), (2, 3)):
            yield game.see(under(stock, *hidden), seconds=seconds, seller=ME)
    for _ in range(6):
        game.see(None, None, seconds)


def beside(one):
    """Whether it is a label beside a row, or the line that counts the deals among those: the page's memory is for these alone."""
    if isinstance(one, Text):
        return not one.text.startswith(("Cost", "Asking", "one:"))
    return " deals" in str(one.message()) or " deal'" in str(one.message())


def kept_after(helper, monkeypatch, seconds):
    monkeypatch.setattr(main, "RememberedShop", helper)
    game, drawn = Watched(), []
    for name, each in {**REQUEST, "Blue Avenger": 12_000}.items():
        for shop in "ABC":
            listed(game.store, f"Shop {shop}", name, each, game.now - 100)
    sections = (section for some in ((one[-1] for one in evening(game, seconds)), deciding(game, seconds)) for section in some)
    said = [(shown(section), drawn.append([(beside(one), repr(one) if isinstance(one, Text) else one.message()) for one in game.drawn])) for section in sections]
    tables = {table: [tuple(one) for one in game.store._db.execute(f"select * from {table}")] for table in ("visits", "listings", "sales", "checks", "slots")}
    return tables, drawn, said


@pytest.mark.parametrize("seconds", [0.5, 1.3])
def test_nothing_but_a_label_comes_from_a_remembered_row(seconds, monkeypatch):
    tables, drawn, said = kept_after(RememberedShop, monkeypatch, seconds)
    made_up = kept_after(Inventing, monkeypatch, seconds)
    assert made_up[0] == tables and len(tables["checks"]) == 2 and tables["slots"]
    assert [visit[1] for visit in tables["visits"][-6:]] == ["Seller D", "Seller K", "Seller V", ME, ME, ME] and [sale[5] for sale in tables["sales"][-4:]] == [3, 3, 4, 4]
    strict, other = ([[one for label, one in picture if not label] for picture in some] for some in (drawn, made_up[1]))
    assert any("Asking 1.20M: 45% less than making" in one for one in chain(*strict) if isinstance(one, str))  # the verdict, by the price read before the hover
    assert other == strict and made_up[1] != drawn and made_up[2] != said
