"""Each shop row's recorded value and market value beside its deal percent, on the game and on the Market Analyzer's page (work item
2026-12-21-market-analyzer-shows-each-shop-row-s-recorded-value-and-market-value-beside-its-deal-percent-on-its-web).
Every seller and title here is invented, never a real player's."""

from __future__ import annotations

import json
import sys
from dataclasses import replace
from pathlib import Path

import pytest
import yaml

from leafpeek.host.overlay_layout import Sizes, game_shapes
from leafpeek.host.ui_parts import check_shape, read_shape
from leafpeek.plugin import Area, State, Text, Value, shape_message
from leafpeek.plugin import Row as PanelRow
from leafpeek.plugins.market_analyzer import main, prices
from test_market_analyzer import Game, listed, row, shop

DAY = prices.DAY
NOW = 10_000_000.0
ME = "Hero A"


# How prices are written (criterion 6)

@pytest.mark.parametrize("each, expected", [
    (0.45, "0.45"), (0.001, "<0.01"), (1_050, "1,050"), (99_999, "99,999"), (99_999.4, "99,999"), (99_999.5, "100K"), (100_000, "100K"),
    (1_234_000, "1.23M"), (999_500, "1.00M")])
def test_a_price_beside_a_row_is_whole_below_100_000_and_three_figures_above(each, expected):
    assert prices.brief(each) == expected


# The words beside a row (criteria 1, 4 and 5)

@pytest.mark.parametrize("each, market, bundled, expected", [
    (1_050, 1_190, False, ("1,050, market 1,190", "market 1,190")),
    (1_050_000, 1_200_000, False, ("1.05M, market 1.20M", "market 1.20M")),
    (299_999 / 700, 435, True, ("429 each, market 435", "market 435 each")),
    (1_050, None, False, ("1,050, market ?",)),
    (299_999 / 700, None, True, ("429 each, market ?",))])
def test_the_words_of_the_two_values_the_fullest_first(each, market, bundled, expected):
    assert prices.value_words(each, market, bundled) == expected


# How wide the texts are (criterion 10)

FIGURES = ["0.45", "7", "88.88", "999", "1,050", "1,190", "88,888", "99,999", "100K", "888K", "1.05M", "1.20M", "88.8M", "888M", "1.23B", "<0.01"]
EACH = ("", " each")
VALUES = [f"{a}{e}, market {b}" for a in FIGURES for e in EACH for b in FIGURES + ["?"]] + [f"market {b}{e}" for b in FIGURES for e in EACH]
OWN = [f"yours {a}{e}{age}" for a in FIGURES + ["900-1,200", "1,050,000", "900,000-1,200,000"] for e in EACH for age in ("", ", 3d ago", ", 13d ago")]
PERCENTS = [f"{p:+d}%" if p else "0%" for p in range(-100, 1100)]


def boxes(texts, measure):
    """The box the overlay draws behind each text, as the host turns a plugin's `Text` into a label."""
    shapes = [read_shape(check_shape(shape_message(text))) for text in texts]
    return [game_shapes([shape], Sizes(1, 1), None, measure)[0] for shape in shapes]


@pytest.mark.skipif(sys.platform != "darwin", reason="the Mac's own font measures")
@pytest.mark.parametrize("size", [6, 10, 13.2, 15, 20, 25, 50])
def test_no_text_is_wider_than_the_plugin_counts(size):
    """`size` is the text's, for text sizes 0.6 to 2.5 and the interface at 1 and 2."""
    from leafpeek.platform.mac.overlay import measure as appkit

    def measure(text, size, face, weight):
        return appkit(text, face, weight, size)

    for percent, texts in ((True, PERCENTS), (False, VALUES + OWN)):
        drawn = boxes([Text(0, 0, text, "#000000", size, background="#ffffff") for text in texts], measure)
        assert [t for t, box in zip(texts, drawn) if box.width > main.wide(t, percent) * size or box.height > main.TALL * size + 1e-9] == []


# On the game

def labels(drawn):
    return [d for d in drawn if isinstance(d, Text)]


def placed(*rows):
    """Rows one under another, as the shop window places them (40 pixels apart from y 156)."""
    return [None if r is None else {**r, "place": [5, 156 + 40 * n, 199, 36]} for n, r in enumerate(rows)]


def market(game, name="Opal", each=1000, when=NOW - 100):
    """Three other shops listed an item at a price, which is then its market value."""
    for seller in ("Seller E", "Seller F", "Seller G"):
        listed(game.store, seller, name, each, when)


def game_with(*own_rows, days=0, prices_of=(("Opal", 1000),)):
    """A game with the shop window's area, in which the player's own shop listed `own_rows` `days` days ago and three shops list each item."""
    game = Game(now=NOW - days * DAY - 200)
    game.area = Area(100, 50, 512, 400, "", 1)
    if own_rows:
        for _ in range(3):
            game.show(shop(list(own_rows), ME, top=True), player=ME)
        game.show(None, 3)
        game.show(None)
    game.now = NOW
    for name, each in prices_of:
        market(game, name, each)
    return game


def test_the_own_price_begins_right_of_the_percent_s_box():
    game = game_with(row("Opal", 1050))
    percent, own = labels(drawn_at(game, row("Opal", 880), text_size=1.4, show_values=False))  # one line
    assert percent.text == "-12%" and percent.y == own.y and own.x >= percent.x + main.wide("-12%", True) * 14


def drawn_at(game, *rows, text_size=1.0, seller="Seller D", player=None, descriptions=None, **settings):
    """What one picture of a shop with these rows draws, at a text size of the player's. `descriptions` is (area, descriptions)."""
    state = replace(game.state(shop(placed(*rows), seller), player=player), text_size=text_size)
    if descriptions is not None:
        area, found = descriptions
        state = replace(state, values={**state.values, "descriptions": Value(found, game.now, True)}, areas={**state.areas, "descriptions": area})
    return list(game.analyzer.rows(state, settings))


def told(drawn):
    return [d.text for d in labels(drawn)]


@pytest.mark.parametrize("text_size, name, expected", [
    (1, "Opal", [("-12%", 339, 224 - 150 / 11), ("yours 1,050", 339, 224)]), (1, "Garnet", [("-12%", 339, 258)]), (1, "Topaz", [("yours 77", 339, 298)]),
    (1, "Ruby", []), (2.5, "Opal", [("-12%", 339, 209)]), (2.5, "Garnet", [("-12%", 339, 249)]), (2.5, "Topaz", [("yours 77", 339, 289)]), (2.5, "Ruby", [])])
def test_where_the_percent_and_the_own_price_stand_without_the_values(text_size, name, expected):
    """A percent and an own price, each alone, and neither."""
    game = game_with(row("Opal", 1050), row("Topaz", 77), prices_of=(("Opal", 1000), ("Garnet", 1000)))
    names = ["Opal", "Garnet", "Topaz", "Ruby"]
    drawn = labels(drawn_at(game, *(row(n, 880) for n in names), text_size=text_size, show_values=False))
    here = [d for d in drawn if (d.y - 200) // 40 == names.index(name)]
    assert [(d.text, d.x, d.y, d.size) for d in here] == [(text, pytest.approx(x), pytest.approx(y), 10 * text_size) for text, x, y in expected]


BLACK_ON_WHITE = {"colour": "#000000", "background": "#ffffff"}
TWO_LINES = (50 + 156 + 18 - 150 / 11, 50 + 156 + 18)  # the tops of the first row's two lines at text size 1
FIRST = 339  # where the first label of a row begins


def test_the_two_values_stand_after_the_percent():
    """Criterion 1."""
    game = game_with(prices_of=(("Opal", 1190),))
    drawn = labels(drawn_at(game, row("Opal", 1050)))
    assert drawn[0] == Text(FIRST, 218, "-12%", "#008a00", 10, background="#ffffff")
    assert drawn[1:] == [Text(FIRST + (main.wide("-12%", True) + main.GAP) * 10, 218, "1,050, market 1,190", size=10, **BLACK_ON_WHITE)]


def test_the_own_price_stands_on_a_line_of_its_own_below():
    """Criterion 3."""
    game = game_with(row("Opal", 1100), days=3, prices_of=(("Opal", 1190),))
    percent, values, own = drawn = labels(drawn_at(game, row("Opal", 1050)))
    assert told(drawn) == ["-12%", "1,050, market 1,190", "yours 1,100, 3d ago"]
    assert (percent.y, values.y, own.y) == tuple(pytest.approx(top) for top in (TWO_LINES[0], TWO_LINES[0], TWO_LINES[1]))
    assert percent.x == own.x == FIRST and (percent.colour, percent.size) == ("#008a00", 10)
    assert percent.y >= 206 and own.y + main.TALL * 10 <= 206 + 36  # within the row
    assert percent.x + main.wide(percent.text, True) * 10 < values.x and percent.y + main.TALL * 10 <= own.y + 1e-9


def test_without_a_market_value_the_row_says_so_and_is_no_deal():
    """Criteria 4 and 5, and a name that different items share."""
    game = game_with()
    drawn = drawn_at(game, row("Garnet", 1050), row("Mokbi Throwing Stars", 299_999, per_bundle=700), row("Leaf", 5, category=None))
    assert [(d.text, d.x) for d in labels(drawn)] == [("1,050, market ?", FIRST), ("429 each, market ?", FIRST), ("5, market ?", FIRST)]
    assert "Seller D's shop: 0 good deals, 0 bad deals on screen" in [" ".join(r.parts) for r in drawn if isinstance(r, PanelRow)]


def test_equipment_shows_its_recorded_value_and_no_percent():
    """Criterion 4: also when other shops list equipment of the same name, whose stats a row does not show."""
    game = game_with(row("Blue Avenger", 9, category="Equip"), prices_of=(("Blue Avenger", 1_000_000),))
    drawn = drawn_at(game, row("Blue Avenger", 1_200_000, category="Equip"))
    assert labels(drawn) == [Text(FIRST, 218, "1.20M, market ?", size=10, **BLACK_ON_WHITE)]
    assert "Seller D's shop: 0 good deals, 0 bad deals on screen" in [" ".join(r.parts) for r in drawn if isinstance(r, PanelRow)]


def test_rows_that_show_no_values():
    """Criterion 7: sold rows and unread rows, in the player's own shop too."""
    game = game_with()
    assert told(drawn_at(game, row("Opal", 1050, sold=True), None)) == []
    assert told(drawn_at(game, row("Opal", 1050, sold=True), None, seller=ME, player=ME)) == []


def test_a_row_under_the_mouse_keeps_its_values_while_the_list_has_not_moved():
    """Criterion 7."""
    game = game_with()
    rows = [row("Opal", 900 + n) for n in range(5)] + [row("Blue Avenger", 7, category="Equip")]
    before = labels(drawn_at(game, *rows))
    game.now += 0.5
    assert len(before) == 11 and labels(drawn_at(game, None, *rows[1:5], None)) == before
    game.now += 0.5
    assert len(labels(drawn_at(game, None, *rows[1:4], row("Opal", 1), None))) == 8  # another row changed, so the list may have moved


@pytest.mark.parametrize("text_size, expected, tops", [
    (1.32, ["-13%", "1.05M, market 1.20M", "yours 1,100,000, 3d ago"], 2),
    (1.33, ["-13%", "1.05M, market 1.20M"], 1),
    (2, ["-13%", "market 1.20M"], 1),
    (2.5, ["-13%"], 1)])
def test_what_is_left_when_the_text_is_large(text_size, expected, tops):
    """Criterion 8: two lines while they fit the row, then one, on which each text takes the longest words that fit."""
    game = game_with(row("Opal", 1_100_000), days=3, prices_of=(("Opal", 1_200_000),))
    drawn = labels(drawn_at(game, row("Opal", 1_050_000), text_size=text_size))
    assert told(drawn) == expected and len({d.y for d in drawn}) == tops


def test_two_lines_at_the_game_s_double_size():
    game = game_with(row("Opal", 1100), prices_of=(("Opal", 1190),))
    game.area = Area(100, 50, 1024, 800, "", 2)
    for text_size, tops in ((1.32, 2), (1.33, 1)):
        drawn = labels(drawn_at(game, row("Opal", 1050), text_size=text_size))
        assert told(drawn)[:2] == ["-12%", "1,050, market 1,190"] and len({d.y for d in drawn}) == tops


def test_on_one_line_the_own_price_comes_before_a_market_value_that_is_not_known():
    """Criterion 8."""
    game = game_with(row("Garnet", 1100))
    assert told(drawn_at(game, row("Garnet", 1050), text_size=1.4)) == ["yours 1,100", "1,050, market ?"]
    assert told(drawn_at(game, row("Garnet", 1050), text_size=2)) == ["yours 1,100"]
    assert told(drawn_at(game, row("Garnet", 1050))) == ["1,050, market ?", "yours 1,100"]  # two lines: the row's values above


@pytest.mark.parametrize("text_size", [0.6, 1, 1.32, 1.5, 2, 2.5])
def test_nothing_is_drawn_past_the_area_s_edges(text_size):
    """Criterion 9, over every width and height the window's area can be cut to."""
    game = game_with(row("Opal", 1_100_000), days=3, prices_of=(("Opal", 1_200_000),))
    seen = set()
    for width, height in [(w, 400) for w in range(230, 513, 6)] + [(512, h) for h in range(150, 220, 2)]:
        game.area = Area(100, 50, width, height, "", 1)
        drawn = labels(drawn_at(game, row("Opal", 1_050_000), text_size=text_size))
        seen.add(len(drawn))
        for d in drawn:
            assert d.x + main.wide(d.text, d.text.endswith("%")) * d.size <= 100 + width + 1e-9 and d.y + main.TALL * d.size <= 50 + height + 1e-9
        alone = labels(drawn_at(game, row("Opal", 1_050_000), text_size=text_size, show_values=False, show_own_prices=False))
        assert told(drawn)[:1] == told(alone)  # criterion 2: the percent never gives way
    assert 0 in seen and max(seen) > 0


# The setting (criterion 12)

@pytest.mark.parametrize("deals", [True, False])
@pytest.mark.parametrize("values", [True, False])
@pytest.mark.parametrize("own", [True, False])
def test_each_setting_turns_off_its_own_label_only(deals, values, own):
    game = game_with(row("Opal", 1100), prices_of=(("Opal", 1190),))
    drawn = drawn_at(game, row("Opal", 1050), show_deals=deals, show_values=values, show_own_prices=own)
    assert told(drawn) == ["-12%"] * deals + ["1,050, market 1,190"] * values + ["yours 1,100"] * own
    panel = [" ".join(r.parts) for r in drawn if isinstance(r, PanelRow)]
    assert panel[-1] == "Seller D's shop" + ": 1 good deal, 0 bad deals on screen" * deals


def test_the_setting_is_declared_after_the_deals_and_on_at_the_start():
    declared = yaml.safe_load((Path(main.__file__).parent / "plugin.yaml").read_text(encoding="utf-8"))["settings"]
    assert {name: given["default"] for name, given in declared.items()} == main.DEFAULTS and main.DEFAULTS["show_values"] is True
    assert list(declared)[:2] == ["show_deals", "show_values"]
    assert declared["show_values"]["description"] == \
        "Show beside each row of a player's shop, your own too, its recorded price and its market value, for one item."


# Keeping clear of a description (criterion 11)

def described(name, x, y, equipment=True, height=206):
    """A description as the core gives it: `x` and `y` are its box's left and its name's top, in the window's interface pixels. Of an item
    that is no equipment only the name is read."""
    kit = {"type": "Outfit", "attack_speed": None, "requirements": [], "jobs": [], "stats": [], "enhancements": 7} if equipment else None
    return {"name": name, "improved": 0, "gender": None, "id": None, "equipment": kit, "place": [x, y, 224 if equipment else 60, height if equipment else 14],
            "at_edge": False}


def beside(game, found, scale=1, rows=6, **settings):
    """What stands beside each of six rows of Opal at 880 while these descriptions are read: the texts by row."""
    game.area = Area(100, 50, 512 * scale, 400 * scale, "", scale)
    drawn = labels(drawn_at(game, *(row("Opal", 880, count=n) for n in range(1, rows + 1)),
                            descriptions=(Area(100, 50, 900 * scale, 700 * scale, "", scale), found), **settings))
    return [[d.text for d in drawn if 0 <= (d.y - 50) / scale - 156 - 40 * n < 36] for n in range(rows)]


ALL, COVERED = ["-12%", "880, market 1,000", "yours 1,100"], ["-12%"]


@pytest.mark.parametrize("scale", [1, 2])
@pytest.mark.parametrize("found, expected", [
    ([], [ALL] * 6),
    ([described("Blue Avenger", 100, 250, height=60)], [ALL] + [COVERED] * 3 + [ALL] * 2),  # its box: from 37 rows above the name to 6 below what is read
    ([described("Red Potion", 100, 260, equipment=False)], [ALL] * 2 + [COVERED] * 4),  # from 13 above, and 170 below
    ([described("Blue Avenger", 5, 260)], [ALL] * 6),  # 230 wide: it ends at 235, before the labels at 239
    ([described("Red Potion", 5, 260, equipment=False)], [ALL] * 2 + [COVERED] * 4),  # 282 wide
    ([described("Red Potion", 5, 600), described("Blue Avenger", 243, 250, height=60)], [ALL] + [COVERED] * 3 + [ALL] * 2),  # the worn item's beside it
    ([{**described("Blue Avenger", 100, 260), "place": None}], [ALL] * 6)])
def test_no_values_or_own_price_on_a_description(scale, found, expected):
    game = game_with(row("Opal", 1100))
    assert beside(game, found, scale) == expected


def test_no_values_on_the_verdict_below_a_description():
    """The verdict on a scrolled item is drawn as before, and the values beside the rows it lies over are left out."""
    from test_market_scroll_overlay import SHOP_AREA, Hover, avenger_rows, at, box_area, described as scrolled

    rows, place = avenger_rows() + [at(n, "Red Potion", 50, category="Use") for n in (3, 4, 5)], box_area(1, 30)
    wide_shop = replace(SHOP_AREA, width=512)
    short = scrolled(height=30)  # so that the verdict's lines lie beside rows

    def drawn(description, **settings):
        hover = Hover()
        for _ in range(2):  # the verdict comes with the second picture
            value = shop(rows, "Seller X")
            state = hover_state(hover, value, wide_shop, place, description)
            out = list(hover.analyzer.rows(state, settings))
            hover.now += 0.2
        return labels(out)

    without = drawn(short, show_values=False)
    verdict = [d for d in without if d.text.startswith(("Cost", "Asking", "one"))]
    assert len(verdict) == 3
    shown = drawn(short)
    assert [d for d in shown if d in verdict] == verdict
    values = [d for d in shown if "market" in d.text]
    assert 0 < len(values) < 6
    for v in values:
        for line in verdict:
            apart = v.x + main.wide(v.text) * v.size <= line.x or line.x + main.wide(line.text) * line.size <= v.x \
                or v.y + main.TALL * v.size <= line.y or line.y + main.TALL * line.size <= v.y
            assert apart, (v, line)


def hover_state(hover, value, shop_area, place, description):
    return State(hover.now, {"player_shop": Value(value, hover.now, True), "descriptions": Value([description], hover.now, True)},
                 {"player_shop": shop_area, "descriptions": place})


# The open shop in the page's data (criteria 13 to 16 and 18)

def page(game, value, seconds=0.0, pictures=True, **given):
    """The shop on the page after this picture. The library asks for `data` before it draws, so the page has it with the next drawing."""
    settings = given.pop("settings", {})
    state = replace(game.state(value, **given), picture_time=game.now if pictures else None)
    game.drawn = list(game.analyzer.rows(state, settings))
    game.now += seconds
    return game.analyzer.data()["shop"]


def shop_of(*rows, seller="Seller D", **given):
    return shop(placed(*rows), seller, **given)


def test_the_page_has_every_kind_of_row():
    """Criterion 13."""
    game = game_with(prices_of=(("Opal", 1190), ("Topaz", 1000), ("Leaf", 5), ("Blue Avenger", 9)))
    found = page(game, shop_of(row("Opal", 1050), row("Mokbi Throwing Stars", 299_999, per_bundle=700), row("Blue Avenger", 1_200_000, category="Equip"),
                               row("Topaz", 900, 0, sold=True), row("Leaf", 5, category=None), None))
    assert {k: v for k, v in found.items() if k != "rows"} == {"open": True, "why": None, "seller": "Seller D", "title": "Made-up wares", "own": False,
                                                               "days": 7}
    plain = {"bundle": None, "market": None, "how": None, "why": None, "percent": None, "sold": False}
    assert found["rows"] == [
        {**plain, "name": "Opal", "recorded": "1,050", "market": "1,190", "how": "listed by 3 shops", "percent": -12},
        {**plain, "name": "Mokbi Throwing Stars", "recorded": "429", "bundle": "700 for 299,999", "why": "few"},
        {**plain, "name": "Blue Avenger", "recorded": "1,200,000", "why": "stats"},
        {**plain, "name": "Topaz", "recorded": "900", "market": "1,000", "how": "listed by 3 shops", "sold": True},
        {**plain, "name": "Leaf", "recorded": "5", "why": "several"},
        None]
    json.dumps(found)  # it is sent as JSON


@pytest.mark.parametrize("days", [7, 3])
def test_the_page_s_percent_is_the_game_s(days):
    """Criterion 14: the listings of 5 days ago count at 7 days and not at 3."""
    game = game_with(prices_of=(("Opal", 1000),))
    market(game, "Garnet", 1000, NOW - 5 * DAY)
    found = page(game, shop_of(row("Opal", 880), row("Garnet", 1100)), settings={"lookback_days": days})
    percents = [r["percent"] for r in found["rows"]]
    assert percents == ([-12, 10] if days == 7 else [-12, None]) and found["days"] == days
    assert [t for t in told(game.drawn) if t.endswith("%")] == [f"{p:+d}%" for p in percents if p is not None]


@pytest.mark.parametrize("settings", [{}, {"show_deals": False, "show_values": False, "show_own_prices": False}])
def test_no_setting_takes_the_shop_off_the_page(settings):
    game = game_with()
    found = page(game, shop_of(row("Opal", 880)), settings=settings)
    assert (found["rows"][0]["recorded"], found["rows"][0]["market"], found["rows"][0]["percent"]) == ("880", "1,000", -12)


def test_the_player_s_own_shop_is_on_the_page_and_marked():
    """Criterion 15."""
    game = game_with()
    found = page(game, shop_of(row("Opal", 880), seller=ME), player=ME)
    assert found["own"] is True and found["rows"][0]["percent"] == -12 and told(game.drawn) == ["-12%", "880, market 1,000"]


@pytest.mark.parametrize("own", [False, True])
def test_a_covered_row_keeps_what_the_page_said_of_it(own):
    seller = ME if own else "Seller D"
    game = game_with()
    rows = [row("Opal", 900 + n) for n in range(6)]
    before = page(game, shop_of(*rows, seller=seller), 0.5, player=ME)
    assert page(game, shop_of(*rows[:2], None, *rows[3:], seller=seller), 0.5, player=ME) == before
    moved = page(game, shop_of(*rows[:2], None, *rows[3:5], row("Opal", 1), seller=seller), 0.5, player=ME)
    assert moved["rows"][2] is None


def test_the_page_forgets_the_shop_two_seconds_after_it_is_out_of_sight():
    """Criterion 16."""
    none = {"open": False, "why": "none in sight", "seller": None, "title": None, "own": False, "days": 7, "rows": []}
    game = game_with()
    assert game.analyzer.data()["shop"] == none  # before the first drawing
    shown = page(game, shop_of(row("Opal", 880)), 1)
    assert shown["open"] and page(game, None, 1) == shown
    assert page(game, None) == none
    page(game, shop_of(row("Opal", 880)), 0.5)
    assert page(game, shop_of(row("Opal", 880)), 0.5, pictures=False) == none  # no picture of the game arrives
    assert page(game, None, 0.1, pictures=False) == none


def test_the_page_says_that_the_seller_is_not_read():
    """Criterion 16: while the visit lasts, the covered seller is the visit's."""
    game = game_with()
    unread = {"open": False, "why": "seller not read", "seller": None, "title": None, "own": False, "days": 7, "rows": []}
    assert page(game, shop_of(row("Opal", 880), seller=None)) == unread
    shown = page(game, shop_of(row("Opal", 880)), 1)
    assert page(game, shop_of(row("Opal", 880), seller=None), 1) == shown
    assert page(game, shop_of(row("Opal", 880), seller=None)) == unread


def test_a_market_value_is_worked_out_once_for_a_shop_that_stays_open(monkeypatch):
    """Criterion 18, on the page and on the game together."""
    asked, real = [], prices.usual
    monkeypatch.setattr(prices, "usual", lambda store, name, *given, **named: asked.append(name) or real(store, name, *given, **named))
    game = game_with()
    for _ in range(100):
        page(game, shop_of(row("Opal", 880), row("Garnet", 5), row("Opal", 990)))
    assert sorted(asked) == ["Garnet", "Opal"]


def test_the_listings_and_the_search_are_as_before():
    game = game_with()
    game.analyzer.clicked("search Opal")
    page(game, shop_of(row("Opal", 880)))
    found = game.analyzer.data()
    assert set(found) == {"stream", "search", "shop"} and found["stream"] == prices.stream(game.store)
    assert found["search"] == prices.search(game.store, "Opal", game.now)


def test_the_look_back_s_description_says_what_the_page_uses():
    declared = yaml.safe_load((Path(main.__file__).parent / "plugin.yaml").read_text(encoding="utf-8"))["settings"]["lookback_days"]
    assert declared["description"] == ("Days of prices used to work out an item's market value beside a shop's rows, on the game and in \"This shop\" on "
                                       "the web page (the page's search always uses 7).")


def test_the_page_holds_the_words_for_the_open_shop():
    """Criterion 17, as far as the page's text shows it."""
    html = (Path(main.__file__).parent / "web" / "index.html").read_text(encoding="utf-8")
    for words in ('["Item", "Recorded", "Market value", "Deal"]', "This shop: ", "too few prices yet", "depends on its stats", "several items have this name",
                  "Not read", "SOLD", "without this shop's own prices.", "No player shop in sight. It is closed, or something covers its window.",
                  "The seller's name is not read, so nothing is recorded."):
        assert words in html, words
    assert html.index('id="shop"') < html.index('id="found"')
    assert "innerHTML" not in html and "outerHTML" not in html and "insertAdjacentHTML" not in html


# The player's own shop, on the game (work item
# 2026-12-22-market-analyzer-in-the-player-s-own-shop-show-each-row-s-recorded-value-and-market-value-on-the-game-too; its criteria)

def in_mine(game, *rows, **given):
    return drawn_at(game, *rows, seller=ME, player=ME, **given)


def said(drawn):
    return [" ".join(r.parts) for r in drawn if isinstance(r, PanelRow)]


@pytest.mark.parametrize("each, percent", [(1050, "-12%"), (1190, "0%"), (5000, "+320%"), (10, "-99%")])
def test_the_own_shop_s_rows_show_the_values_and_a_percent_of_no_colour(each, percent):
    """Criteria 1 and 2."""
    game = game_with(prices_of=(("Opal", 1190),))
    theirs = labels(drawn_at(game, row("Opal", each)))
    game = game_with(prices_of=(("Opal", 1190),))
    drawn = in_mine(game, row("Opal", each))
    assert told(drawn) == [percent, f"{each:,}, market 1,190"]
    assert labels(drawn) == [replace(d, colour="#000000") for d in theirs]
    assert said(drawn)[-1] == "Your shop"


def test_the_own_shop_s_rows_with_no_market_value_and_a_bundle():
    """Criterion 3."""
    game = game_with(prices_of=(("Mokbi Throwing Stars", 435), ("Blue Avenger", 9), ("Leaf", 9)))
    drawn = in_mine(game, row("Garnet", 1050), row("Blue Avenger", 1_200_000, category="Equip"), row("Leaf", 5, category=None),
                    row("Mokbi Throwing Stars", 299_999, per_bundle=700))
    assert told(drawn) == ["1,050, market ?", "1.20M, market ?", "5, market ?", "-1%", "429 each, market 435"]


def test_the_own_shop_s_earlier_prices_make_no_market_value():
    """Criterion 5: with them, three shops would list Garnet."""
    game = game_with(row("Garnet", 10), days=1, prices_of=())
    for seller in ("Seller E", "Seller F"):
        listed(game.store, seller, "Garnet", 1000, NOW - 100)
    assert told(in_mine(game, row("Garnet", 1050))) == ["1,050, market ?"]
    listed(game.store, "Seller G", "Garnet", 1000, NOW - 100)
    assert told(in_mine(game, row("Garnet", 1050))) == ["+5%", "1,050, market 1,000"]


@pytest.mark.parametrize("last", [1050, 1100])
@pytest.mark.parametrize("text_size", [1, 1.5, 2])
def test_the_own_last_price_is_not_drawn_in_the_own_shop(last, text_size):
    """Criterion 6."""
    game = game_with(row("Opal", last), days=3)
    assert any(t.startswith("yours") for t in told(drawn_at(game, row("Opal", 1050))))
    assert not any(t.startswith("yours") for t in told(in_mine(game, row("Opal", 1050), text_size=text_size)))


@pytest.mark.parametrize("deals", [True, False])
@pytest.mark.parametrize("values", [True, False])
def test_the_settings_turn_off_their_own_part_in_the_own_shop(deals, values):
    """Criterion 7."""
    drawn = in_mine(game_with(), row("Opal", 1050), show_deals=deals, show_values=values)
    assert told(drawn) == ["+5%"] * deals + ["1,050, market 1,000"] * values
    assert said(drawn)[-1] == "Your shop"


def test_the_own_shop_s_values_keep_clear_of_a_description():
    """Criterion 8."""
    found = [described("Blue Avenger", 100, 250, height=60)]
    drawn = labels(in_mine(game_with(), *(row("Opal", 880, count=n) for n in range(1, 7)), descriptions=(Area(100, 50, 900, 700, "", 1), found)))
    assert [sum(0 <= d.y - 206 - 40 * n < 36 for d in drawn) for n in range(6)] == [2, 1, 1, 1, 2, 2]


def covering(rows, *hidden):
    """The shop with these places under something: not read, and certainly covered."""
    value = shop(placed(*(None if n in hidden else r for n, r in enumerate(rows))), "")
    return {**value, "covered": [True if n in hidden else None for n in range(len(rows))]}


@pytest.mark.parametrize("seller, hidden, found, expected", [
    (ME, (0,), [], 12), (ME, (0, 1), [], 12),  # the mouse: the rows keep their labels (criterion 4)
    (ME, (0, 1, 2), [], 0), (ME, (0, 1, 2, 3), [], 0),  # the game's dialog for the price lies where the labels stand
    (ME, (3, 4, 5), [described("Blue Avenger", 0, 900)], 12),  # a description covers rows too, and its box is known
    ("Seller D", (0, 1, 2, 3), [], 12)])
def test_nothing_is_drawn_on_the_game_s_dialog_in_the_own_shop(seller, hidden, found, expected):
    """Criterion 9: the labels come back when it closes."""
    game = game_with()
    rows = [row("Opal", 900 + n) for n in range(6)]

    def drawn(value):
        state = replace(game.state({**value, "seller": seller}, player=ME), text_size=1.0)
        state = replace(state, values={**state.values, "descriptions": Value(found, game.now, True)},
                        areas={**state.areas, "descriptions": Area(100, 50, 900, 1700, "", 1)})
        game.now += 0.5
        return told(list(game.analyzer.rows(state, {})))

    before = drawn(covering(rows))
    assert len(before) == 12
    assert len(drawn(covering(rows, *hidden))) == expected
    assert drawn(covering(rows)) == before


def test_on_one_line_the_own_price_never_stands_without_a_known_market_value():
    """Criterion 10: "market 435 each" is a little too wide at 200% text, and "yours 429 each" is not."""
    bundle = row("Mokbi Throwing Stars", 299_999, per_bundle=700)
    game = game_with(bundle, prices_of=(("Mokbi Throwing Stars", 435),))
    assert told(drawn_at(game, bundle, text_size=2)) == ["-1%"]
    assert told(drawn_at(game, bundle, text_size=2, show_values=False)) == ["-1%", "yours 429 each"]
    assert told(drawn_at(game, bundle)) == ["-1%", "429 each, market 435", "yours 429 each"]
    assert told(drawn_at(game_with(bundle, prices_of=()), bundle, text_size=2)) == ["yours 429 each"]


def test_no_verdict_makes_room_for_itself_in_the_own_shop():
    """Criterion 8: in another shop the values beside the verdict's lines are left out; in the own shop there is no verdict, so none are."""
    from test_market_scroll_overlay import SHOP_AREA, Hover, avenger_rows, at, box_area, described as scrolled

    rows, place = avenger_rows() + [at(n, "Red Potion", 50, category="Use") for n in (3, 4, 5)], box_area(1, 30)

    def drawn(player):
        hover = Hover()
        for _ in range(2):  # the verdict comes with the second picture
            state = hover_state(hover, shop(rows, "Seller X"), replace(SHOP_AREA, width=512), place, scrolled(height=30))
            state = replace(state, values={**state.values, "character_name_folded": Value(player, hover.now, True)})
            out = list(hover.analyzer.rows(state, {}))
            hover.now += 0.2
        return told(out)

    theirs, own = drawn("Hero A"), drawn("Seller X")
    assert any(t.startswith("Cost") for t in theirs) and not any(t.startswith(("Cost", "Asking", "one")) for t in own)
    assert sum("market" in t for t in own) > sum("market" in t for t in theirs)
