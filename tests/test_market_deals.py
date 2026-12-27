"""The Market Analyzer's deal labels beside each row of another player's shop (work item
2026-12-08-market-analyzer-overlay-beside-each-row-of-another-player-s-shop-how-far-its-price-is-from-the-market-s).
Every seller and title here is invented, never a real player's."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml

from leafpeek.host import settings as declared
from leafpeek.plugin import Area, Box, Text
from leafpeek.plugin import Row as PanelRow
from leafpeek.helpers import covered
from leafpeek.plugins.market_analyzer import main, prices
from leafpeek.plugins.market_analyzer.main import DEFAULTS, deal_colour
from leafpeek.plugins.market_analyzer.store import Store
from leafpeek.plugins.market_analyzer.visits import JOIN
from leafpeek.tables import items
from on_overlay import on_display, sent_on_display
from test_game_tables import DIFFERENT, ONE_ITEM, shared_names
from test_market_analyzer import WHOLE, Game, listed, row, shop, sold, traded

DAY = prices.DAY
NOW = 10_000_000.0


# The percent (criterion 1, on `percent` alone)

@pytest.mark.parametrize("each, expected", [(900, -10), (1000, 0), (1080, 8), (975, -3), (1025, 3), (1004, 0), (996, 0)])
def test_the_percent_is_rounded_with_halves_away_from_zero(each, expected):
    found = prices.percent(each, 1000)
    assert found == expected and type(found) is int


def test_a_percent_just_below_zero_is_a_plain_zero():
    assert str(prices.percent(996, 1000)) == "0"


# The market price looks back a set number of days and leaves the shop's own sales out (criteria 10 and 11)

def _three_shops(store, when, each=1000):
    for seller in ("Seller E", "Seller F", "Seller G"):
        listed(store, seller, "Opal", each, when)


def test_listings_five_days_old_count_at_seven_days_and_not_at_three():
    store = Store(":memory:")
    _three_shops(store, NOW - 5 * DAY)
    assert prices.values(store, "Opal", NOW, days=7).listed == prices.MarketValue(1000, "listed by 3 shops")
    assert prices.values(store, "Opal", NOW, days=3).listed is None
    assert prices.values(store, "Opal", NOW).listed == prices.MarketValue(1000, "listed by 3 shops")  # 7 days unless told


def test_sales_over_twenty_days_count_at_thirty_days_and_not_at_seven():
    store = Store(":memory:")
    for n in range(10):
        sold(store, f"Seller {n % 5}", "Opal", 700, NOW - (4 + 2 * n) * DAY)  # 4 to 22 days ago: 2 of them in the last week
    assert prices.values(store, "Opal", NOW, days=30).sold == prices.MarketValue(700, "sold in 5 shops", "sold", NOW - 4 * DAY)
    assert prices.values(store, "Opal", NOW, days=7).sold is None


@pytest.mark.parametrize("days", [1, 2, 7, 30])
def test_every_sale_of_the_look_back_counts_alike_and_none_before_it(days):
    """There was a search for a shorter time that held 10 sales; now the whole look-back counts."""
    store = Store(":memory:")
    for seller, each, ago in (("Seller X", 700, 0), ("Seller Y", 800, days / 2), ("Seller Z", 900, days)):
        sold(store, seller, "Opal", each, NOW - ago * DAY)
    assert prices.values(store, "Opal", NOW, days=days).sold == prices.MarketValue(800, "sold in 3 shops", "sold", NOW)
    assert prices.values(store, "Opal", NOW + 1, days=days).sold is None  # the oldest is just past it


def test_the_shop_s_own_sales_are_left_out_of_its_market_price():
    store = Store(":memory:")
    for n in range(6):
        sold(store, "Seller A", "Opal", 1000, NOW - 100 - n)
    for seller in ("Seller C", "Seller C", "Seller D", "Seller D"):
        sold(store, seller, "Opal", 1000, NOW - 200)
    assert prices.values(store, "Opal", NOW, leave_out="Seller A").sold is None  # two other shops are too few
    assert prices.values(store, "Opal", NOW, leave_out="Seller B").sold == prices.MarketValue(1000, "sold in 3 shops", "sold", NOW - 100)  # Seller B has none


def test_the_page_s_numbers_worked_out_by_hand():
    """Criterion 16: 7 days, rounded as on the game (40.6 gives 41), and no shop left out. The listings of 5 shops, 800, 800, 800, 900 and 100, give a
    listed value of 800, with which no price is compared; 900 against the sold value of 640 is 40.625%."""
    store = Store(":memory:")
    for seller in ("Seller A", "Seller B", "Seller C"):
        listed(store, seller, "Opal", 800, NOW - 100)
    listed(store, "Seller D", "Opal", 900, NOW - 50)
    listed(store, "Seller H", "Opal", 100, NOW - 6 * DAY)  # an older visit's listing: newest of its shop, within 7 days
    found = prices.item(store, "Opal", NOW)
    assert found["summary"]["listed"] == prices.MarketValue(800, "listed by 5 shops")
    assert {(l["seller"], l["vs_sold"]) for l in found["listings"]} == {(f"Seller {one}", None) for one in "ABCDH"}
    for n, seller in enumerate(("Seller B", "Seller C", "Seller D")):
        sold(store, seller, "Opal", 640, NOW - 100 - n)  # its own sales count on the page: with them it is three shops
    found = prices.item(store, "Opal", NOW)
    assert found["summary"]["sold"] == prices.MarketValue(640, "sold in 3 shops", "sold", NOW - 100)
    assert {(l["seller"], l["vs_sold"]) for l in found["listings"]} == {("Seller A", 25), ("Seller B", 25), ("Seller C", 25), ("Seller D", 41),
                                                                          ("Seller H", -84)}


# The labels, their colour, the settings and the panel (plan step 4)

def market(store, name="Opal", each=1000, when=NOW - 100, sellers=("Seller E", "Seller F", "Seller G")):
    """Both market values of `name` at `each`, from three other shops that list it and sold one."""
    for seller in sellers:
        traded(store, seller, name, each, when)


def placed(*rows):
    """Rows one under another, as the shop window places them (40 pixels apart from y 156)."""
    return [None if r is None else {**r, "place": [5, 156 + 40 * n, 199, 36]} for n, r in enumerate(rows)]


def labels(drawn):
    return [d for d in drawn if isinstance(d, Text)]


def panel(drawn):
    return [" ".join(r.parts) for r in drawn if isinstance(r, PanelRow)]


def game_with_opal(each=1000, **market_given):
    game = Game(now=NOW)
    market(game.store, each=each, **market_given)
    return game


def test_the_percent_beside_each_row():
    """Criterion 1 through the label: a bundle of 10 is judged per item."""
    game = game_with_opal()
    rows = placed(row("Opal", 900), row("Opal", 1000), row("Opal", 1080), row("Opal", 9000, per_bundle=10), row("Opal", 996))
    drawn = labels(game.show(shop(rows, "Seller D")))
    assert [d.text for d in drawn] == ["-10%", "0%", "+8%", "-10%", "0%"]
    assert drawn[-1].colour == "#000000"


@pytest.mark.parametrize("p, good, bad, colour", [
    (0, -10, 10, "#000000"), (-5, -10, 10, "#004500"), (-10, -10, 10, "#008a00"), (-40, -10, 10, "#008a00"), (3, -10, 10, "#3e0000"),
    (10, -10, 10, "#d00000"), (200, -10, 10, "#d00000"), (-1, 0, 10, "#008a00"), (1, -10, 0, "#d00000"), (-1, -4, 10, "#002300"),
    (0, 0, 10, "#000000"), (0, -10, 0, "#000000")])
def test_the_colour_runs_from_black_to_full_green_or_red(p, good, bad, colour):
    """Criterion 2; with -4, -1% is a half (34.5), rounded up."""
    assert deal_colour(p, good, bad) == colour


def test_the_label_sits_in_the_chat_box_level_with_its_row_on_a_white_backing():
    """Criterion 3."""
    game = game_with_opal()
    game.area = Area(100, 50, 1024, 800, "", 2)
    raw = {**row("Opal", 900), "place": [5, 196, 199, 36]}
    drawn = labels(game.show(shop([raw], "Seller D"), shown={"values": False}))
    assert drawn == [Text(578, 466, "-10%", "#008a00", 20, background="#ffffff")]


def test_a_label_that_would_leave_the_window_s_area_is_not_drawn_or_counted():
    """Criterion 4: the area made one pixel narrower, then shorter, than a label needs."""
    rows = placed(row("Opal", 2500), row("Opal", 1000))  # +150% and 0%
    left, size = 100 + (5 + 199 + 35), 10
    game = game_with_opal()
    edge = left + main.wide("+150%", True) * size - 100
    game.area = Area(100, 50, edge + 0.01, 400, "", 1)
    assert [d.text for d in labels(game.show(shop(rows, "Seller D")))] == ["+150%", "0%"]
    game.area = Area(100, 50, edge - 1, 400, "", 1)  # one pixel short of +150%'s right edge
    drawn = game.show(shop(rows, "Seller D"))
    assert [d.text for d in labels(drawn)] == ["0%"]
    assert panel(drawn)[-1] == "Seller D's shop: 0 good and 0 bad deals"
    game.area = Area(100, 50, 300, 196 + 18 - 0.6 * size + main.TALL * size - 1, "", 1)  # one pixel short of the lower row's bottom
    drawn = game.show(shop(rows, "Seller D"))
    assert [d.text for d in labels(drawn)] == ["+150%"]
    assert panel(drawn)[-1] == "Seller D's shop: 0 good and 1 bad deal"


def test_no_outline_is_drawn_round_a_row():
    """Criterion 5."""
    game = game_with_opal()
    drawn = game.show(shop(placed(row("Opal", 500), row("Opal", 1500)), "Seller D"))
    assert labels(drawn) and not [d for d in drawn if isinstance(d, Box)]


def test_rows_without_a_sold_value_get_the_sign_for_it_and_unread_ones_nothing():
    """Criterion 6: an unread row with nothing remembered, a row without a place, an Equip row, whose mark has no room here, and an item
    with 9 sales in one shop and 2 other shops that list it."""
    game = game_with_opal()
    for n in range(9):
        sold(game.store, "Seller X", "Garnet", 1000, NOW - 100 - n)
    for seller in ("Seller E", "Seller F"):
        listed(game.store, seller, "Garnet", 1000, NOW - 100)
    market(game.store, "Zard")
    rows = placed(row("Opal", 900), None, row("Opal", 900), row("Zard", 900, category="Equip"), row("Garnet", 900))
    del rows[2]["place"]
    drawn = labels(game.show(shop(rows, "Seller D")))
    assert [(d.text, d.y) for d in drawn] == [("-10%", 50 + 156 + 18 - 6), ("-", 50 + 156 + 4 * 40 + 18 - 6)]


def test_the_player_s_own_shop_gets_a_black_percent_and_no_count_of_deals():
    """Criterion 7, as changed on 2026-12-22: a capital I in the seller's name reads as the lowercase l of the name the status bar offers."""
    for seller in ("Herl A", "HerI A"):
        game = game_with_opal()
        drawn = game.show(shop(placed(row("Opal", 900)), seller), player="Herl A")
        assert [(d.text, d.colour) for d in labels(drawn)] == [("-10%", "#000000")] and panel(drawn)[-1] == "Your shop"
    game = game_with_opal()
    drawn = game.show(shop(placed(row("Opal", 900)), "Herl A"))  # no character name known
    assert [d.text for d in labels(drawn)] == ["-10%"] and panel(drawn)[-1] == "Herl A's shop: 1 good and 0 bad deals"


def test_labels_can_be_turned_off_and_on_again():
    """Criterion 8."""
    game = game_with_opal()
    value = shop(placed(row("Opal", 900)), "Seller D")
    drawn = game.show(value, shown={"deals": False})
    assert not labels(drawn) and panel(drawn)[-1] == "Seller D's shop"
    drawn = game.show(value, shown={"deals": True})
    assert [d.text for d in labels(drawn)] == ["-10%"]


def test_the_module_reads_its_settings_at_each_drawing(monkeypatch):
    """Criteria 8 and 10 through the module's hookup: a `settings` message, then the next drawing."""
    game = game_with_opal(when=NOW - 5 * DAY)
    monkeypatch.setattr(main, "analyzer", game.analyzer)
    monkeypatch.setattr(main.plugin, "settings", main.plugin.settings)  # put back when the test ends
    state = game.state(shop(placed(row("Opal", 900)), "Seller D"))

    def drawn(settings):
        main.plugin.receive({"type": "settings", "settings": settings})
        message = main.plugin.drawing(state)
        assert all(r["colour"] != "#ff5050" for r in message["panel"]), message["panel"]
        message = sent_on_display(message, values=False)
        return [s["text"] for s in message["shapes"]], [" ".join(p["text"] for p in r["parts"]) for r in message["panel"]][-1]

    assert drawn({}) == (["-10%"], "Seller D's shop: 1 good and 0 bad deals")
    changes = game.store.changes
    assert drawn({"lookback_days": 3}) == (["-"], "Seller D's shop: 0 good and 0 bad deals")
    assert drawn({"lookback_days": 7})[0] == ["-10%"]
    assert game.store.changes == changes  # no write in between


@pytest.mark.parametrize("good, bad, prices_shown, said", [
    (-10, 10, (850, 900, 970, 1000, 1100, 1200, None), "2 good and 2 bad deals"),
    (0, 10, (990, 1000, 1050), "1 good and 0 bad deals"),
    (-10, 0, (950, 1000, 1010), "0 good and 1 bad deal")])
def test_the_panel_counts_the_good_and_bad_deals_on_screen(good, bad, prices_shown, said):
    """Criterion 9: 0% is never either, also when a threshold is 0. None is a row of an item with no market price."""
    game = game_with_opal()
    rows = placed(*(row("Opal", each) if each else row("Garnet", 500) for each in prices_shown))
    drawn = game.show(shop(rows, "Seller D"), settings={"good_deal_percent": good, "bad_deal_percent": bad})
    assert panel(drawn)[-1] == f"Seller D's shop: {said}"


def test_the_lookback_changes_the_label_without_a_write_and_not_the_page():
    """Criterion 10, the plugin's part."""
    game = game_with_opal(when=NOW - 5 * DAY)
    value = shop(placed(row("Opal", 900)), "Seller D")
    assert [d.text for d in labels(game.show(value, 0, settings={"lookback_days": 7}))] == ["-10%"]  # the visit is written here
    page, changes = prices.item(game.store, "Opal", NOW), game.store.changes
    assert [d.text for d in labels(game.show(value, 0, settings={"lookback_days": 3}))] == ["-"]
    assert prices.item(game.store, "Opal", NOW) == page and game.store.changes == changes


def test_thresholds_in_the_wrong_order_use_the_defaults_and_say_so_once(capsys):
    """Criterion 14."""
    game = game_with_opal()
    value = shop(placed(row("Opal", 950)), "Seller D")
    wrong, right = {"good_deal_percent": 0, "bad_deal_percent": 0}, {"good_deal_percent": -10, "bad_deal_percent": 10}
    said = "good_deal_percent must be below bad_deal_percent; using -10 and 10"
    for _ in range(3):
        drawn = game.show(value, settings=wrong)
        assert [(d.text, d.colour) for d in labels(drawn)] == [("-5%", "#004500")]
        assert [r for r in drawn if isinstance(r, PanelRow)][1].parts == (said,)
        assert [r for r in drawn if isinstance(r, PanelRow)][1].colour == "#ff5050"
    logged = "good_deal_percent (0) must be below bad_deal_percent (0); using -10 and 10"
    assert capsys.readouterr().out.count(logged) == 1
    assert len(panel(game.show(value, settings=right))) == 2
    game.show(value, settings=wrong)
    assert capsys.readouterr().out.count(logged) == 1


def test_the_declared_settings_load_and_their_defaults_are_the_plugin_s():
    block = yaml.safe_load((Path(main.__file__).parent / "plugin.yaml").read_text(encoding="utf-8"))["settings"]
    found, problems = declared.declarations(block, "market_analyzer")
    assert problems == []
    assert [s.name for s in found] == ["good_deal_percent", "bad_deal_percent", "lookback_days"]
    assert {s.name: s.default for s in found} == DEFAULTS
    assert [(s.minimum, s.maximum) for s in found] == [(-100, 0), (0, 1000), (1, 30)]


# Whose shop it is, and the row under the mouse (plan step 5)

def test_a_covered_seller_is_the_open_visit_s_while_it_lasts():
    """Criterion 12. The sold value without the shop's own sale is 1500 (1000, 1000, 2000, 2000); with it, 1000."""
    game = Game(now=NOW)
    for seller, each in (("Seller D", 900), ("Seller E", 1000), ("Seller F", 1000), ("Seller G", 2000), ("Seller H", 2000)):
        sold(game.store, seller, "Opal", each, NOW - 100)
    rows = placed(row("Opal", 900))
    drawn = game.show(shop(rows, "Seller D"))  # its listing of 900 is written here
    assert [d.text for d in labels(drawn)] == ["-40%"]
    drawn = game.show(shop(rows, None), 1.5)  # covered, 0.5 seconds later, the same title
    assert [d.text for d in labels(drawn)] == ["-40%"]
    assert panel(drawn)[-1] == "Seller D's shop: 1 good and 0 bad deals"
    drawn = game.show(shop(rows, None))  # 2 seconds after the seller was last read: the visit has ended, and whose sale to leave out is not known
    assert [(d.text, d.colour) for d in labels(drawn)] == [("-10%", main.BLACK)] and panel(drawn)[-1] == main.SELLER_NOT_READ


def test_a_covered_seller_with_no_visit_open_or_another_title_is_unknown():
    game = game_with_opal()
    rows = placed(row("Opal", 900))
    drawn = game.show(shop(rows, None))  # the first picture
    assert [(d.text, d.colour) for d in labels(drawn)] == [("-10%", main.BLACK)] and panel(drawn)[-1] == main.SELLER_NOT_READ
    assert [r.colour for r in drawn if isinstance(r, PanelRow)][-1] == "#c0c0c0"
    game.show(shop(rows, "Seller D", title="Made-up wares"))
    drawn = game.show(shop(rows, None, title="Other made-up wares"))
    assert [(d.text, d.colour) for d in labels(drawn)] == [("-10%", main.BLACK)] and panel(drawn)[-1] == main.SELLER_NOT_READ


SIX = [row("Opal", each) for each in (900, 950, 1000, 1050, 1100, 1150)]  # all different, so no shift matches


LEFT_OUT = object()  # `_value`'s scroll position when the value has no "scroll_position" key, as from an older host


def _value(rows, seller="Seller D", top=False, bottom=False, scroll=40):
    value = shop(placed(*rows), seller, top=top)
    value["last_row_visible"] = bottom
    value["scroll_position"] = scroll
    if scroll is LEFT_OUT:
        del value["scroll_position"]
    return value


PLACE_2 = 50 + 156 + 80 + 18 - 6  # the y of the label beside place 2 (the third row)


def test_a_row_under_the_mouse_keeps_its_label_while_the_list_has_not_moved():
    """Criterion 13."""
    game = game_with_opal()
    before = game.show(_value(SIX))
    now = game.show(_value(SIX[:2] + [None] + SIX[3:]))
    assert labels(now) == labels(before) and panel(now) == panel(before)


@pytest.mark.parametrize("change", ["another row", "first_row_visible", "last_row_visible", "a place fewer", "scroll_position"])
def test_a_row_under_the_mouse_loses_its_label_once_the_list_may_have_moved(change):
    """Criterion 6 for "scroll_position": the thumb moved from 40 to 100, both scroll values False both times."""
    game = game_with_opal()
    game.show(_value(SIX, scroll=40) if change == "scroll_position" else _value(SIX))
    covered = SIX[:2] + [None] + SIX[3:]
    if change == "scroll_position":
        value = _value(covered, scroll=100)
    elif change == "another row":
        value = _value(covered[:4] + [row("Opal", 1200)] + covered[5:])
    elif change == "first_row_visible":
        value = _value(covered, top=True)
    elif change == "last_row_visible":
        value = _value(covered, bottom=True)
    else:
        value = _value(covered[:5])
    drawn = labels(game.show(value))
    assert 50 + 196 + 40 + 18 - 6 not in [d.y for d in drawn] and len(drawn) == (4 if change == "a place fewer" else 5)


@pytest.mark.parametrize("scroll", [40, None, LEFT_OUT], ids=["40", "None", "no key"])
def test_a_row_under_the_mouse_keeps_its_label_only_while_the_scroll_position_is_read(scroll):
    """Criterion 6. Not read in both pictures it says nothing: a page can have been turned between them (since 2026-12-25)."""
    game = game_with_opal()
    shown = game.show(_value(SIX, scroll=scroll))
    drawn = labels(game.show(_value(SIX[:2] + [None] + SIX[3:], scroll=scroll)))
    assert drawn == [d for d in labels(shown) if scroll == 40 or d.y != PLACE_2] and len(drawn) == (6 if scroll == 40 else 5)


@pytest.mark.parametrize("position, kept", [(93, False), (40, True)])
def test_a_page_further_on_that_repeats_the_rows_is_caught_by_the_scroll_position(position, kept):
    """Criterion 7. A 12-row list whose rows 7-12 repeat rows 1-6 place for place, except row 9 (1200, not 1000). Rows 1-6
    are read at position 40; then a page further on, rows 7-12, with the pointer on row 9. The rows read match the memory in
    place and at no other shift, so with the position unchanged (40, the old rule's case) row 3's "0%" is drawn beside row 9,
    which is really +20%. At 93, the position shows the move and no label is drawn there."""
    game = game_with_opal()
    game.show(_value(SIX, scroll=40))
    drawn = labels(game.show(_value(SIX[:2] + [None] + SIX[3:], scroll=position)))
    assert [d.text for d in drawn if d.y == PLACE_2] == (["0%"] if kept else []) and len(drawn) == (6 if kept else 5)


def test_a_position_that_is_no_longer_known_is_a_change():
    """Criterion 8: None and a number differ, with both scroll values unchanged. Turned round in implement round 1 of the item
    2026-12-13-debugger-overlay-keep-drawing-..., and back in round 2: the Market Analyzer draws its labels unmarked, so it keeps
    its strictness on the key (`unknown_differs`); only the Debugger, which marks what it remembers, takes an unread bar as
    unknown."""
    game = game_with_opal()
    game.show(_value(SIX, scroll=40))
    drawn = labels(game.show(_value(SIX[:2] + [None] + SIX[3:], scroll=None)))
    assert PLACE_2 not in [d.y for d in drawn] and len(drawn) == 5


def test_a_list_scrolled_by_one_with_the_bar_unread_keeps_no_label():
    """The adversarial code review's case (implement round 2): the seller known, the list S, S, S, S, S, T scrolled down one to
    S, S, S, S, T, T, the scroll bar unread now and rows 1 to 5 covered by a description. The rows alone would keep rows 1 to 5,
    row 5 as S while it shows T; the Market Analyzer's labels are unmarked, so an unread bar must refuse."""
    game = game_with_opal()
    s, t = row("Opal", 900), row("Opal", 1100)
    game.show(_value([s, s, s, s, s, t], scroll=40))
    drawn = labels(game.show(_value([None] * 5 + [t], top=None, bottom=None, scroll=None)))
    assert [d.text for d in drawn] == ["+10%"]


def test_the_mouse_moving_from_one_row_to_the_next_keeps_the_covered_row_s_label():
    """Plan decision 3: a place remembered as covered and read now is no difference."""
    game = game_with_opal()
    before = game.show(_value(SIX))
    game.show(_value(SIX[:1] + [None] + SIX[2:]))
    now = game.show(_value(SIX[:2] + [None] + SIX[3:]))
    assert labels(now) == labels(before)


def test_a_scroll_the_scroll_bar_does_not_show_withholds_the_covered_row_s_label():
    """Rows that repeat: [X, X, X, Y, Y, Y], then one wheel step down with the mouse on place 2, which now shows a Y. The
    rows read match the memory both in place and shifted by one, so the list may have moved."""
    game = game_with_opal()
    x, y = row("Opal", 900), row("Opal", 1100)
    game.show(_value([x, x, x, y, y, y]))
    game.analyzer.shown.forget()  # the web page's memory goes by another rule, which has tests of its own
    drawn = game.show(_value([x, x, None, y, y, y]))
    assert [d.text for d in labels(drawn)] == ["-10%", "-10%", "+10%", "+10%", "+10%"]
    assert 50 + 156 + 80 + 18 - 6 not in [d.y for d in labels(drawn)]
    assert panel(drawn)[-1] == "Seller D's shop: 2 good and 3 bad deals"


def test_nothing_read_both_now_and_before_keeps_no_label():
    game = game_with_opal()
    game.show(_value(SIX[:3] + [None] * 3))
    game.analyzer.shown.forget()  # the web page's memory goes by the bar alone here
    drawn = game.show(_value([None] * 3 + SIX[3:]))
    assert [d.text for d in labels(drawn)] == ["+5%", "+10%", "+15%"]


def test_a_shift_that_compares_no_rows_neither_keeps_nor_refuses():
    """Was "a shift that compares no rows is not ruled out": the old rule took a shift comparing nothing as a match, so it
    refused whenever the first or last place was covered, and the owner's Windows pictures kept nothing. Now only shifts
    comparing at least one pair of read rows count (leafpeek.helpers.covered, condition (e)); here every other shift compares
    row 1 with another, different row, so the five covered rows keep their labels."""
    game = game_with_opal()
    shown = labels(game.show(_value(SIX)))
    drawn = labels(game.show(_value(SIX[:1] + [None] * 5)))
    assert drawn == shown and len(drawn) == 6


def test_the_memory_of_rows_does_not_cross_shops():
    game = game_with_opal()
    game.show(_value(SIX, "Seller D"))
    drawn = game.show(_value(SIX[:2] + [None] + SIX[3:], "Seller K"))
    assert len(labels(drawn)) == 5


def test_a_single_covered_place_keeps_no_label():
    """Condition (a) on its own: with one place there is no other shift to rule out, but no row is read both now and
    before, so nothing shows the list has not moved."""
    game = game_with_opal()
    game.show(_value(SIX[:1]))
    assert labels(game.show(_value([None]))) == []


def test_the_page_says_its_market_values_are_from_the_last_7_days():
    """Criterion 16's label, so that they are not taken for the value beside a row, which can look back otherwise."""
    game = game_with_opal()
    game.searched("Opal")
    figures = game.page({"lookback_days": 3})[4]["parts"][0]
    assert figures["title"] == "The last 7 days, every shop's prices, for one" and figures["columns"][1:3] == ["Sold", "Listed"]


# A name that several of the game's items have (work item
# 2026-12-19-market-analyzer-the-usual-price-its-percent-label-and-the-web-page-mix-the-items-of-a-shared-name)

def shared_row(name, each):
    """A row as the shop reader gives it: without a category when the name is in several."""
    found = items.named(name)
    return row(name, each, category=found.category if found else None)


def drawn_for(name, each=900):
    game = Game(now=NOW)
    market(game.store, name)
    return game.show(shop(placed(shared_row(name, each)), "Seller D"))


@pytest.mark.parametrize("name", sorted(DIFFERENT))
def test_a_name_of_different_items_gets_no_percent_and_is_no_deal(name):
    """Criteria 1 and 6: the market price can be the other item's."""
    for each in (100, 900, 9000):
        drawn = drawn_for(name, each)
        assert [(d.text, d.colour) for d in labels(drawn)] == [("-", main.BLACK)] * (name != "Hero's Gladius")  # equipment, whose mark has no room here
        assert panel(drawn)[-1] == "Seller D's shop: 0 good and 0 bad deals"


def test_every_other_shared_name_keeps_its_label():
    """Criteria 2 and 6: the scrolls that are one item, and the names of which the tables show no difference."""
    names = shared_names()[1] - DIFFERENT
    assert len(names) == 43 and ONE_ITEM | {"Red Potion", "Blue Potion", "Elixir"} <= names
    for name in sorted(names) + ["Opal"]:
        drawn = drawn_for(name)
        assert [d.text for d in labels(drawn)] == ["-10%"], name
        assert panel(drawn)[-1] == "Seller D's shop: 1 good and 0 bad deals", name


def test_one_item_listed_twice_keeps_its_label(monkeypatch):
    """Criterion 4: Opal entered twice with its one ID."""
    index = items._index()
    twice = {**index.by_name, "Opal": index.by_name["Opal"] * 2}
    monkeypatch.setattr(items, "_index", lambda: items._Index(index.by_key, twice, index.by_id, index.names))
    assert [d.text for d in labels(drawn_for("Opal"))] == ["-10%"]


def test_the_page_s_data_says_when_the_prices_can_be_of_different_items():
    """Criterion 7: for every shared name that is not shown to be one item, with the numbers, history and listings all there."""
    equipment_alone, others = shared_names()
    said = {name for name in equipment_alone | others | {"Opal"} if prices.item(Store(":memory:"), name, NOW)["several_items"]}
    assert said == (equipment_alone | others) - ONE_ITEM and len(said) == 91
    assert {"Lemon", "Nependeath Seed", "Leaf", "Blue Moon"} <= said and not {"Red Potion", "Blue Potion", "Elixir"} & said
    for name in ("Leaf", "Red Potion", "Opal", "Gloves Attack Scroll: Lesser"):
        store = Store(":memory:")
        market(store, name)
        found = prices.item(store, name, NOW)
        assert found["summary"]["sold"].price == found["summary"]["listed"].price == 1000 and found["summary"]["seen_listed"] == 3, name
        assert len(found["history"]["listed"]) == 3 and [l["vs_sold"] for l in found["listings"]] == [0, 0, 0], name
    store = Store(":memory:")
    market(store, "Blue Moon")  # equipment that needs a hover: no value, whatever category was recorded
    found = prices.item(store, "Blue Moon", NOW)
    assert found["summary"]["sold"] is found["summary"]["listed"] is None and found["summary"]["seen_listed"] == 3
    assert len(found["history"]["listed"]) == 3 and [l["vs_sold"] for l in found["listings"]] == [None] * 3


def test_the_page_says_so_under_the_market_values():
    """Criterion 8."""
    game = Game(now=NOW)
    market(game.store, "Leaf")
    game.searched("Leaf")
    figures, said, chart = game.page()[4]["parts"][:3]
    assert figures["columns"][1:3] == ["Sold", "Listed"] and chart["type"] == "chart"
    assert said["pieces"] == [{"text": "Several of the game's items have this name, and a shop does not say which one it sells, so these prices can be of different items."}]


def test_the_market_analyzer_has_no_copy_of_the_rule(monkeypatch):
    """It asks the rule it shares with the Debugger (leafpeek.helpers.covered): with that rule answering "not moved" every
    time (once there is a memory), a covered row keeps its label even after another row changed."""
    assert not hasattr(main, "_unmoved") and not hasattr(main, "_matches") and not hasattr(main, "Memory")
    monkeypatch.setattr(covered, "unmoved", lambda memory, *given, **named: memory is not None)
    game = game_with_opal()
    game.show(_value(SIX))
    drawn = labels(game.show(_value(SIX[:2] + [None] + SIX[3:5] + [row("Opal", 1200)])))
    assert PLACE_2 in [d.y for d in drawn]


def _tables(store):
    return {table: store._db.execute(f"select * from {table} order by rowid").fetchall() for table in ("visits", "listings", "sales")}


def test_labels_kept_by_the_new_rule_do_not_change_the_sales():
    """Visits compare and count only rows actually read, never the labels' merged rows: a picture with the first row covered
    and the scroll bar unread, kept by the shared rule, leaves the visits, listings and sales as they are without it."""
    def run(covered_picture):
        game = game_with_opal()
        for visit in ([[row("Opal", 900, 5), *SIX[1:]]] * 3, [[row("Opal", 900, 2), *SIX[1:]], covered_picture, [row("Opal", 900, 2), *SIX[1:]]]):
            for rows in visit:
                game.show(_value(placed(*rows), scroll=None))
            game.show(None, JOIN + 1)  # the shop closed long enough for the next visit to be a new one
            game.show(None)
        return _tables(game.store)
    with_cover = run([None, *SIX[1:]])
    without = run([row("Opal", 900, 2), *SIX[1:]])
    assert with_cover == without and with_cover["sales"]


# What is drawn on the game and in the panel stays as it was before the page of UI parts (that item's criterion 2)

BEFORE = Path(__file__).with_name("data") / "market-drawings.json"  # made by this file run on the code of commit 815bd44d, which has the own shop's labels and not the page; with sold rows' labels since 2026-12-22, and the two market values and the sign for too few sales since 2026-12-23, and the rows of a shop whose seller is not read since 2026-12-24, and the panel's two shorter lines since the same day, and labels that stay over a description and "?" since 2026-12-25


def drawings():
    """What the plugin sends over a run through each thing it can draw: {what happens: the shapes and the panel}."""
    from leafpeek.plugin import Plugin, Value
    from test_market_scroll_overlay import avenger_rows, box_area, described, store_with

    found = {}
    game = Game(now=NOW)
    game.area = Area(100, 50, 500, 400, "", 1)  # wide enough for the last own price after a percent

    def tell(what, value, settings=None, seconds=0.5, hovered=None, place=None, hidden=(), **context):
        plugin = Plugin()
        plugin.draw(lambda state: on_display(game.analyzer.rows(state, settings or {}), **dict.fromkeys(hidden, False)))
        state = game.state(value, **context)
        if hovered is not None:
            state.values["descriptions"], state.areas["descriptions"] = Value([hovered], game.now, True), place
        message = plugin.drawing(state)
        found[what] = {"shapes": message["shapes"], "panel": message["panel"]}
        game.now += seconds

    tell("nothing recorded, no shop", None)
    for name, each in (("Opal", 1000), ("Garnet", 5.0), ("Topaz", 70)):
        market(game.store, name, each)
    mine = [row("Opal", 1100), row("Garnet", 6)]
    for _ in range(3):
        tell("the player's own shop", shop(mine, "Hero A", top=True), player="Hero A")
    tell("the own shop closed", None, seconds=3)
    tell("a day later", None, seconds=DAY)
    rows = placed(row("Opal", 900), row("Opal", 1200), row("Opal", 1000, 0, sold=True), row("Garnet", 480, per_bundle=100), row("Ruby", 9),
                  row("Work Gloves", 50_000, category="Equip"), None)
    tell("another's shop", shop(rows, "Seller D"), player="Hero A")
    tell("its seller covered", shop(rows, None), player="Hero A")
    tell("deals off", shop(rows, "Seller D"), hidden=("deals",), player="Hero A")
    tell("deals and own prices off", shop(rows, "Seller D"), hidden=("deals", "own_prices",), player="Hero A")
    tell("values off", shop(rows, "Seller D"), hidden=("values",), player="Hero A")
    tell("nothing beside the rows", shop(rows, "Seller D"), hidden=("deals", "values", "own_prices",), player="Hero A")
    tell("other thresholds and look-back", shop(rows, "Seller D"), {"good_deal_percent": -40, "bad_deal_percent": 60, "lookback_days": 3}, player="Hero A")
    tell("thresholds in the wrong order", shop(rows, "Seller D"), {"good_deal_percent": 0, "bad_deal_percent": 0}, player="Hero A")
    tell("the shop closed", None, seconds=100)
    tell("a seller not read", shop(rows, None))
    tell("no shop again", None, seconds=100)
    own_rows = placed(row("Opal", 900), row("Opal", 1200), row("Opal", 1000, 0, sold=True), row("Garnet", 480, per_bundle=100), row("Ruby", 9),
                      row("Work Gloves", 50_000, category="Equip"))
    in_mine = {"player": "Hero A"}
    tell("the labels in the own shop", {**shop(own_rows, "Hero A"), **WHOLE}, **in_mine)
    tell("the mouse over a row of the own shop", {**shop([None, *own_rows[1:]], "Hero A"), **WHOLE, "covered": [True] + [None] * 5}, **in_mine)
    tell("the game's dialog over the own shop", {**shop([None] * 4 + own_rows[4:], "Hero A"), "covered": [True] * 4 + [None] * 2}, **in_mine)
    tell("values off in the own shop", shop(own_rows, "Hero A"), hidden=("values",), **in_mine)
    tell("deals off in the own shop", shop(own_rows, "Hero A"), hidden=("deals",), **in_mine)
    tell("nothing beside the own shop's rows", shop(own_rows, "Hero A"), hidden=("deals", "values",), **in_mine)
    game.analyzer.notice = "scans.sqlite3 could not be read, so a new one was begun"
    game.analyzer._refused = (game.now, "database is locked")
    tell("a problem with the database", None)
    game = Game(store_with(), now=1_000_000.0)
    for what in ("an item hovered", "the verdict on it"):
        tell(what, shop(avenger_rows(), "Seller X"), hovered=described(), place=box_area(1, 30), seconds=0.2)
    for what in ("a piece whose stats are not read", "the same a picture later"):
        tell(what, shop(avenger_rows(), "Seller X"), hovered={**described(), "equipment": None}, place=box_area(1, 30), seconds=0.2)
    for what in ("an item hovered in the own shop", "the same a picture later there"):
        tell(what, shop(avenger_rows(), "Seller X"), hovered=described(), place=box_area(1, 30), seconds=0.2, player="Seller X")
    return found


def test_the_game_s_drawings_and_the_panel_are_as_before_the_page_of_ui_parts():
    before, now = json.loads(BEFORE.read_text(encoding="utf-8")), json.loads(json.dumps(drawings()))
    assert list(now) == list(before)
    for what in before:
        assert now[what] == before[what], what
    assert len([w for w in before if before[w]["shapes"]]) == 21 and any("costs" in json.dumps(before[w]["panel"]) for w in before)


if __name__ == "__main__":
    BEFORE.write_text(json.dumps(drawings(), indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
