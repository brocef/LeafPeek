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

from leafpeek import look
from leafpeek.host.overlay_layout import Sizes, game_shapes
from leafpeek.host.plugins import Manifest
from leafpeek.host.ui_parts import check_shape, read_shape
from leafpeek.plugin import Area, State, Text, Value, shape_message
from leafpeek.plugin import Row as PanelRow
from leafpeek.plugins.market_analyzer import main, prices
from on_overlay import on_display
from test_look import contrast
from test_market_analyzer import Game, listed, row, shop, traded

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
    (1_050, 1_190, False, ("1,050, market sold 1,190", "market sold 1,190", "sold 1,190")),
    (1_050_000, 1_200_000, False, ("1.05M, market sold 1.20M", "market sold 1.20M", "sold 1.20M")),
    (299_999 / 700, 435, True, ("429 each, market sold 435", "market sold 435 each", "sold 435 each")),
    (1_050, None, False, ("1,050, market -",)),
    (299_999 / 700, None, True, ("429 each, market -",))])
def test_the_words_of_a_row_s_value_and_its_market_value_the_fullest_first(each, market, bundled, expected):
    """The own shop's words, and the listed value's, are in tests/test_market_two_values.py."""
    sold = None if market is None else prices.MarketValue(market, "sold in 3 shops", "sold", NOW)
    assert prices.value_words(each, prices.Values(sold, None), bundled) == prices.Words(expected)


# How wide the texts are (criterion 10)

FIGURES = ["0.45", "7", "88.88", "999", "1,050", "1,190", "88,888", "99,999", "100K", "888K", "1.05M", "1.20M", "88.8M", "888M", "1.23B", "<0.01"]
EACH = ("", " each")
VALUES = [f"{a}{e}, market {b}" for a in FIGURES for e in EACH for b in ["-", *(f"{what} {b}" for what in ("sold", "listed") for b in FIGURES)]]
VALUES += [f"{market}{what} {b}{e}" for market in ("market ", "") for what in ("sold", "listed") for b in FIGURES + ["-"] for e in EACH]
VALUES += [f"{market}sold {a}, listed {b}{e}" for market in ("market ", "") for a in FIGURES + ["-"] for b in FIGURES + ["-"] for e in EACH]
OWN = [f"yours {a}{e}{age}" for a in FIGURES + ["900-1,200", "1,050,000", "900,000-1,200,000"] for e in EACH for age in ("", ", 3d ago", ", 13d ago")]
BRIEF = [f for f in FIGURES if f != "<0.01"]
GROUPS = [f"{a}, market {what} {b}, {days}d ago" for a in FIGURES for what in ("sold", "listed") for b in BRIEF for days in (1, 12, 365)]
GROUPS += [f"{a}{few} {b}{c}" for a in ("", *(f"{f}, " for f in BRIEF)) for few in ("1 shop sold", "1 shop lists", "2 shops sold", "2 shops list") for b in BRIEF
           for c in ("", "-410K", "-99,999")]
GROUPS += [f"clean, average: {what} {a}{age}" for what in ("sold", "listed") for a in BRIEF for age in ("", ", 3d ago", ", 12d ago")]
GROUPS += [f"market sold {a}, 3d ago, listed {b}, 12d ago" for a in BRIEF for b in BRIEF]
GROUPS += ["clean, average"] + [f"{stats}{left} left" for left in range(11) for stats in (
    "", "71 attack, ", "112 magic, ", "DEX 6, ", "DEX 6, acc 5, ", "STR 12, DEX 6, INT 11, LUK 10, crit 1, crit dmg 10, ", "crit 2, ", "def 154, acc 12, ", "speed 12, jump 7, ")]
PERCENTS = ["-"] + [f"{p:+d}%" if p else "0%" for p in range(-100, 1100)]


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

    for percent, texts in ((True, PERCENTS), (False, VALUES + OWN + GROUPS)):
        drawn = boxes([Text(0, 0, text, "#000000", size, background="#ffffff") for text in texts], measure)
        assert [t for t, box in zip(texts, drawn) if box.width > main.wide(t, percent) * size or box.height > main.TALL * size + 1e-9] == []


# On the game

def labels(drawn):
    return [d for d in drawn if isinstance(d, Text)]


def placed(*rows):
    """Rows one under another, as the shop window places them (40 pixels apart from y 156)."""
    return [None if r is None else {**r, "place": [5, 156 + 40 * n, 199, 36]} for n, r in enumerate(rows)]


def market(game, name="Opal", each=1000, when=NOW - 100):
    """Three other shops list an item at a price and sold one at it, so that both of its market values are that price."""
    for seller in ("Seller E", "Seller F", "Seller G"):
        traded(game.store, seller, name, each, when)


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
    percent, own = labels(drawn_at(game, row("Opal", 880), text_size=1.4, values=False))  # one line
    assert percent.text == "-12%" and percent.y == own.y and own.x >= percent.x + main.wide("-12%", True) * 14


def drawn_at(game, *rows, text_size=1.0, seller="Seller D", player=None, descriptions=None, **shown):
    """What a display draws of one picture of a shop with these rows, at a text size of the player's, with these groups shown or hidden. `descriptions` is (area, descriptions)."""
    state = replace(game.state(shop(placed(*rows), seller), player=player), text_size=text_size)
    if descriptions is not None:
        area, found = descriptions
        state = replace(state, values={**state.values, "descriptions": Value(found, game.now, True)}, areas={**state.areas, "descriptions": area})
    return on_display(game.analyzer.rows(state, {}), **shown)


def told(drawn):
    return [d.text for d in labels(drawn)]


@pytest.mark.parametrize("text_size, name, expected", [
    (1, "Opal", [("-12%", 339, 224 - 150 / 11), ("yours 1,050", 339, 224)]), (1, "Garnet", [("-12%", 339, 258)]), (1, "Topaz", [("-", 339, 304 - 150 / 11), ("yours 77", 339, 304)]),
    (1, "Ruby", [("-", 339, 338)]), (2.5, "Opal", [("-12%", 339, 209)]), (2.5, "Garnet", [("-12%", 339, 249)]), (2.5, "Topaz", [("-", 339, 289), ("yours 77", 399.75, 289)]),
    (2.5, "Ruby", [("-", 339, 329)])])
def test_where_the_percent_and_the_own_price_stand_without_the_values(text_size, name, expected):
    """A percent or the sign for too few sales, each with an own price and alone."""
    game = game_with(row("Opal", 1050), row("Topaz", 77), prices_of=(("Opal", 1000), ("Garnet", 1000)))
    names = ["Opal", "Garnet", "Topaz", "Ruby"]
    drawn = labels(drawn_at(game, *(row(n, 880) for n in names), text_size=text_size, values=False))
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
    assert drawn[1:] == [Text(FIRST + (main.wide("-12%", True) + main.GAP) * 10, 218, "1,050, market sold 1,190", size=10, **BLACK_ON_WHITE)]


def test_the_own_price_stands_on_a_line_of_its_own_below():
    """Criterion 3."""
    game = game_with(row("Opal", 1100), days=3, prices_of=(("Opal", 1190),))
    percent, values, own = drawn = labels(drawn_at(game, row("Opal", 1050)))
    assert told(drawn) == ["-12%", "1,050, market sold 1,190", "yours 1,100, 3d ago"]
    assert (percent.y, values.y, own.y) == tuple(pytest.approx(top) for top in (TWO_LINES[0], TWO_LINES[0], TWO_LINES[1]))
    assert percent.x == own.x == FIRST and (percent.colour, percent.size) == ("#008a00", 10)
    assert percent.y >= 206 and own.y + main.TALL * 10 <= 206 + 36  # within the row
    assert percent.x + main.wide(percent.text, True) * 10 < values.x and percent.y + main.TALL * 10 <= own.y + 1e-9


def test_without_a_market_value_the_row_says_so_and_is_no_deal():
    """Criteria 4 and 5, and a name that different items share."""
    game = game_with()
    drawn = drawn_at(game, row("Garnet", 1050), row("Mokbi Throwing Stars", 299_999, per_bundle=700), row("Leaf", 5, category=None))
    after = FIRST + (main.wide("-", True) + main.GAP) * 10
    assert [(d.text, d.x) for d in labels(drawn)] == [one for said in ("1,050, market -", "429 each, market -", "5, market -") for one in (("-", FIRST), (said, after))]
    assert {(d.colour, d.background, d.y - 218) for d in labels(drawn)} == {("#000000", "#ffffff", 40 * n) for n in range(3)}  # no colour of a deal
    assert "Seller D's shop: 0 good and 0 bad deals" in [" ".join(r.parts) for r in drawn if isinstance(r, PanelRow)]


def test_equipment_shows_its_recorded_value_and_no_percent():
    """Criterion 4: also when other shops list equipment of the same name, whose stats a row does not show. The mark of tests/test_market_checks.py is before it."""
    game = game_with(row("Blue Avenger", 9, category="Equip"), prices_of=(("Blue Avenger", 1_000_000),))
    drawn = drawn_at(game, row("Blue Avenger", 1_200_000, category="Equip"))
    assert labels(drawn)[1:] == [Text(labels(drawn)[1].x, 218, "1.20M, market -", size=10, **BLACK_ON_WHITE)] and told(drawn)[0] == "hover to check"
    assert "Seller D's shop: 0 good and 0 bad deals" in [" ".join(r.parts) for r in drawn if isinstance(r, PanelRow)]


def test_rows_that_show_no_values():
    """Criterion 7: unread rows, in the player's own shop too. (Sold rows show them since 2026-12-22, below.)"""
    game = game_with()
    assert told(drawn_at(game, None)) == []
    assert told(drawn_at(game, None, seller=ME, player=ME)) == []


def test_a_row_under_the_mouse_keeps_its_values_while_the_list_has_not_moved():
    """Criterion 7."""
    game = game_with()
    rows = [row("Opal", 900 + n) for n in range(5)] + [row("Blue Avenger", 7, category="Equip")]
    before = labels(drawn_at(game, *rows))
    game.now += 0.5
    assert len(before) == 12 and labels(drawn_at(game, None, *rows[1:5], None)) == before
    game.now += 0.5
    assert len(labels(drawn_at(game, None, *rows[1:4], row("Opal", 1), None))) == 8  # another row changed, so the list may have moved


@pytest.mark.parametrize("text_size, expected, tops", [
    (1.32, ["-13%", "1.05M, market sold 1.20M", "yours 1,100,000, 3d ago"], 2),
    (1.33, ["-13%", "1.05M, market sold 1.20M"], 1),
    (2, ["-13%", "sold 1.20M"], 1),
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
        assert told(drawn)[:2] == ["-12%", "1,050, market sold 1,190"] and len({d.y for d in drawn}) == tops


def test_on_one_line_the_own_price_comes_before_a_market_value_that_is_not_known():
    """Criterion 8."""
    game = game_with(row("Garnet", 1100))
    assert told(drawn_at(game, row("Garnet", 1050), text_size=1.4)) == ["yours 1,100", "1,050, market -"]
    assert told(drawn_at(game, row("Garnet", 1050), text_size=2)) == ["-", "yours 1,100"]
    assert told(drawn_at(game, row("Garnet", 1050))) == ["-", "1,050, market -", "yours 1,100"]  # two lines: the row's values above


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
        alone = labels(drawn_at(game, row("Opal", 1_050_000), text_size=text_size, values=False, own_prices=False))
        assert told(drawn)[:1] == told(alone)  # criterion 2: the percent never gives way
    assert 0 in seen and max(seen) > 0


# The groups (criterion 12)

@pytest.mark.parametrize("deals", [True, False])
@pytest.mark.parametrize("values", [True, False])
@pytest.mark.parametrize("own", [True, False])
def test_each_group_hides_its_own_label_only(deals, values, own):
    game = game_with(row("Opal", 1100), prices_of=(("Opal", 1190),))
    drawn = drawn_at(game, row("Opal", 1050), deals=deals, values=values, own_prices=own)
    assert told(drawn) == ["-12%"] * deals + ["1,050, market sold 1,190"] * values + ["yours 1,100"] * own
    panel = [" ".join(r.parts) for r in drawn if isinstance(r, PanelRow)]
    assert panel[-1] == "Seller D's shop" + ": 1 good and 0 bad deals" * deals


def test_the_groups_are_declared_and_shown_at_the_start():
    manifest = Manifest.read(Path(main.__file__).parent)
    assert tuple(group.name for group in manifest.groups) == main.GROUPS == ("deals", "values", "own_prices", "checks")
    assert manifest.group_problems == () and all(group.shown for group in manifest.groups)
    assert {name: given["default"] for name, given in manifest.settings.items()} == main.DEFAULTS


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


ALL, COVERED = ["-12%", "880, market sold 1,000", "yours 1,100"], ["-12%"]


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

    def drawn(description, **shown):
        hover = Hover()
        for _ in range(2):  # the verdict comes with the second picture
            value = shop(rows, "Seller X")
            state = hover_state(hover, value, wide_shop, place, description)
            out = on_display(hover.analyzer.rows(state, {}), **shown)
            hover.now += 0.2
        return labels(out)

    without = drawn(short, values=False)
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


# The open shop on the page (criteria 13 to 16 and 18)

def page(game, value, seconds=0.0, pictures=True, **given):
    """The section "Shop open now" with this picture's drawing: the plugin asks for the page's parts after it has drawn."""
    settings = given.pop("settings", {})
    state = replace(game.state(value, **given), picture_time=game.now if pictures else None)
    game.drawn = on_display(game.analyzer.rows(state, settings))
    game.now += seconds
    return game.page(settings)[3]


def rows_of(section):
    """The cells of the open shop's rows."""
    return [r["cells"] for r in section["parts"][0]["rows"]]


def said(section):
    """The lines under the open shop's table."""
    return [part["pieces"][0]["text"] for part in section["parts"][1:]]


def empty(section):
    """What stands in place of the rows, when there is no shop to show."""
    table, = section["parts"]
    return table["empty"] if (section["title"], table["rows"]) == ("Shop open now", []) else None


NONE_IN_SIGHT = "No player shop in sight. Open one in the game, and its rows show here with their market value."
NOT_READ = "The seller's name is not read, so nothing is recorded."
BELOW = ("Prices are for one item. Market value: the last 7 days, without this shop's own prices. "
         "The percent compares with the sold value; it is “–” where too few were seen sold.")


OF_EQUIPMENT = (" Equipment that takes scrolls: the last 30 days, only pieces whose stats were read under the mouse, with the same enhancements left and the same stats "
                "that count for the price. “Shown” in its details names those stats.")


def shop_of(*rows, seller="Seller D", **given):
    return shop(placed(*rows), seller, **given)


def test_the_page_has_every_kind_of_row():
    """Criterion 13."""
    game = game_with(prices_of=(("Opal", 1190), ("Topaz", 1000), ("Leaf", 5), ("Blue Avenger", 9)))
    found = page(game, shop_of({**row("Opal", 1050), "id": 4004}, row("Mokbi Throwing Stars", 299_999, per_bundle=700), row("Blue Avenger", 1_200_000, category="Equip"),
                               row("Topaz", 900, 0, sold=True), row("Leaf", 5, category=None), None))
    assert found["title"] == "Seller D's shop · Made-up wares" and "tone" not in found
    assert said(found) == [BELOW + OF_EQUIPMENT]
    three = "sold in 3 shops, last seen today"
    assert rows_of(found) == [
        [{"text": "Opal", "item": 4004}, {"text": "-12%", "tone": "good", "strength": 3, "mark": "down", "chip": True}, {"price": 1050}, {"price": 1190, "note": three}],
        [{"text": "Mokbi Throwing Stars", "item": "Mokbi Throwing Stars"}, "–", {"price": 299_999 / 700, "note": "700 for 299,999"}, {"text": "–", "note": "too few seen sold"}],
        [{"text": "Blue Avenger", "item": "Blue Avenger", "note": "not checked"}, "–", {"price": 1_200_000}, {"text": "–", "note": "hover to check"}],
        [{"text": "Topaz", "item": "Topaz"}, {"text": "SOLD", "tone": "info", "chip": True}, {"price": 900}, {"price": 1000, "note": three}],
        [{"text": "Leaf", "item": "Leaf"}, "–", {"price": 5}, {"text": "–", "note": "several items have this name"}],
        ["Not read", "–", "–", "–"]]


@pytest.mark.parametrize("days", [7, 3, 1])
def test_the_page_s_percent_is_the_game_s(days):
    """Criterion 14: the listings of 5 days ago count at 7 days and not at 3."""
    game = game_with(prices_of=(("Opal", 1000),))
    market(game, "Garnet", 1000, NOW - 5 * DAY)
    found = page(game, shop_of(row("Opal", 880), row("Garnet", 1100)), settings={"lookback_days": days})
    percents = [cells[1]["text"] for cells in rows_of(found) if cells[1] != "–"]
    assert percents == (["-12%", "+10%"] if days == 7 else ["-12%"])
    assert said(found) == [BELOW.replace("7 days", "day" if days == 1 else f"{days} days")]
    assert [t for t in told(game.drawn) if t.endswith("%")] == percents


def test_the_shop_is_on_the_page_whatever_the_overlay_hides():
    """The plugin is not told what a display hides, so there is nothing to give it here."""
    game = game_with()
    (_, deal, recorded, market_value), = rows_of(page(game, shop_of(row("Opal", 880))))
    assert (deal["text"], recorded, market_value["price"]) == ("-12%", {"price": 880}, 1000)


def test_the_player_s_own_shop_is_on_the_page_and_marked():
    """Criterion 15: its percent has no colour or mark."""
    game = game_with()
    found = page(game, shop_of(row("Opal", 880), seller=ME), player=ME)
    assert found["title"] == "Your shop · Made-up wares" and "tone" not in found
    assert rows_of(found)[0][3:] == [{"price": 1000, "note": "sold in 3 shops, last seen today"}, {"price": 1000, "note": "listed by 3 shops"}]
    assert rows_of(found)[0][1] == {"text": "-12%", "chip": True} and told(game.drawn) == ["-12%", "880", "market sold 1,000, listed 1,000"]


@pytest.mark.parametrize("own", [False, True])
def test_a_covered_row_keeps_what_the_page_said_of_it(own):
    seller = ME if own else "Seller D"
    game = game_with()
    rows = [row("Opal", 900 + n) for n in range(6)]
    before = rows_of(page(game, shop_of(*rows, seller=seller), 0.5, player=ME))
    assert rows_of(page(game, shop_of(*rows[:2], None, *rows[3:], seller=seller), 0.5, player=ME)) == before
    moved = page(game, shop_of(*rows[:2], None, *rows[3:5], row("Opal", 1), seller=seller), 0.5, player=ME)
    assert rows_of(moved)[2][0] == "Not read"


def test_the_page_forgets_the_shop_two_seconds_after_it_is_out_of_sight():
    """Criterion 16."""
    game = game_with()
    assert empty(game.page()[3]) == NONE_IN_SIGHT  # before the first drawing
    shown = page(game, shop_of(row("Opal", 880)), 0.25)  # 4 pictures a second; at 1 a second it is a little later (tests/test_picture_rate.py)
    assert rows_of(shown) and page(game, None, 1.75) == shown
    assert empty(page(game, None)) == NONE_IN_SIGHT
    page(game, shop_of(row("Opal", 880)), 0.5)
    assert empty(page(game, shop_of(row("Opal", 880)), 0.5, pictures=False)) == NONE_IN_SIGHT  # no picture of the game arrives
    assert empty(page(game, None, 0.1, pictures=False)) == NONE_IN_SIGHT


def test_the_page_says_that_the_seller_is_not_read():
    """Criterion 16: while the visit lasts, the covered seller is the visit's."""
    game = game_with()
    assert said(page(game, shop_of(row("Opal", 880), seller=None)))[0] == NOT_READ
    shown = page(game, shop_of(row("Opal", 880)), 0.25)
    assert page(game, shop_of(row("Opal", 880), seller=None), 1.75) == shown
    assert said(page(game, shop_of(row("Opal", 880), seller=None)))[0] == NOT_READ


def test_a_market_value_is_worked_out_once_for_a_shop_that_stays_open(monkeypatch):
    """Criterion 18, on the page and on the game together."""
    asked, real = [], prices.values
    game = game_with()
    game.page()
    monkeypatch.setattr(prices, "values", lambda store, name, *given, **named: asked.append((name, named.get("leave_out"))) or real(store, name, *given, **named))
    for _ in range(100):
        page(game, shop_of(row("Opal", 880), row("Garnet", 5), row("Opal", 990)))
    assert sorted(name for name, left_out in asked if left_out == "Seller D") == ["Garnet", "Opal"]


def test_names_and_titles_with_html_in_them_stay_as_they_are():
    """The page draws every text as text (web/library/test/pages/market-page.test.tsx)."""
    found = page(game_with(), shop_of(row("<b>x</b>", 5), seller="<i>y</i>", title="<img src=z>"))
    assert found["title"] == "<i>y</i>'s shop · <img src=z>" and rows_of(found)[0][0]["text"] == "<b>x</b>"


def test_the_look_back_s_description_says_what_the_page_uses():
    declared = yaml.safe_load((Path(main.__file__).parent / "plugin.yaml").read_text(encoding="utf-8"))["settings"]["lookback_days"]
    assert declared["description"] == ("Days of prices that make an item's two market values beside a shop's rows and in \"Shop open now\" on the web page; "
                                       "the rest of the page uses 7. For equipment that can be scrolled always 30.")
    assert declared["maximum"] == prices.EQUIPMENT_DAYS  # or "always" would be wrong


# What the panel says of a hovered item, on the page (the orchestrator's decision of 2026-12-22)

def hovering(description, pictures=2, player=None, **given):
    """The panel's rows and the page while the mouse is on a piece of equipment in Seller X's shop, after so many pictures. `player` is the
    character's name."""
    from test_market_scroll_overlay import Hover, SHOP_AREA, avenger_rows, box_area

    hover = Hover()
    for _ in range(pictures):
        state = hover_state(hover, shop(avenger_rows(), "Seller X", **given), SHOP_AREA, box_area(1, 30), description)
        state = replace(state, picture_time=hover.now, values={**state.values, "character_name_folded": Value(player, hover.now, player is not None)})
        panel = [" ".join(r.parts) for r in on_display(hover.analyzer.rows(state, {})) if isinstance(r, PanelRow)]
        parts = [part.message() for part in hover.analyzer.web_panel({})]
        hover.now += 0.2
    return hover, panel, parts


def problems_of(parts):
    return [p["value"]["text"] for p in parts[1]["pairs"] if p["label"] == "Problem"]


def test_the_verdict_in_words_is_on_the_page_while_the_item_is_hovered():
    from test_market_scroll_overlay import described as scrolled

    hover, panel, parts = hovering(scrolled())
    assert "costs" in panel[-1] and said(parts[3])[0] == panel[-1] and len(said(parts[3])) == 2
    _, panel, parts = hovering(scrolled(), pictures=1)  # one picture is not enough for a verdict
    assert len(said(parts[3])) == 1 and "costs" not in panel[-1]
    on_display(hover.analyzer.rows(replace(hover_state(hover, shop([row("Opal", 5)], "Seller X"), Area(100, 50, 512, 400, "", 1), None, None), values={
        "player_shop": Value(shop([row("Opal", 5)], "Seller X"), hover.now, True)}, picture_time=hover.now), {}))
    assert len(said([part.message() for part in hover.analyzer.web_panel({})][3])) == 1  # the mouse has left the item


def test_an_item_whose_stats_did_not_read_is_no_problem_of_the_records():
    """The section "Under the mouse" says it (tests/test_market_under_mouse.py)."""
    from test_market_scroll_overlay import described as scrolled

    for pictures in (1, 5):
        _, panel, parts = hovering({**scrolled(), "equipment": None}, pictures)
        assert problems_of(parts) == [] and not any("Can't price" in line for line in panel)


def test_the_page_says_nothing_of_an_item_hovered_in_the_own_shop():
    """As on the game: a verdict is a buyer's view."""
    from test_market_scroll_overlay import described as scrolled

    for description in (scrolled(), {**scrolled(), "equipment": None}):
        _, panel, parts = hovering(description, player="Seller X")
        assert parts[3]["title"].startswith("Your shop") and len(parts[3]["parts"][0]["rows"]) == 3
        assert said(parts[3]) == [BELOW + OF_EQUIPMENT]
        assert problems_of(parts) == [] and panel[-1] == "Your shop"


# The player's own shop, on the game (work item
# 2026-12-22-market-analyzer-in-the-player-s-own-shop-show-each-row-s-recorded-value-and-market-value-on-the-game-too; its criteria)

def in_mine(game, *rows, **given):
    return drawn_at(game, *rows, seller=ME, player=ME, **given)


def panel_said(drawn):
    return [" ".join(r.parts) for r in drawn if isinstance(r, PanelRow)]


@pytest.mark.parametrize("each, percent", [(1050, "-12%"), (1190, "0%"), (5000, "+320%"), (10, "-99%")])
def test_the_own_shop_s_rows_show_the_values_and_a_percent_of_no_colour(each, percent):
    """Criteria 1 and 2."""
    game = game_with(prices_of=(("Opal", 1190),))
    theirs = labels(drawn_at(game, row("Opal", each)))
    game = game_with(prices_of=(("Opal", 1190),))
    drawn = in_mine(game, row("Opal", each))
    assert told(drawn) == [percent, f"{each:,}", "market sold 1,190, listed 1,190"]
    assert labels(drawn)[0] == replace(theirs[0], colour="#000000", y=labels(drawn)[1].y) and {d.colour for d in labels(drawn)} == {"#000000"}
    assert panel_said(drawn)[-1] == "Your shop"


def test_the_own_shop_s_rows_with_no_market_value_and_a_bundle():
    """Criterion 3."""
    game = game_with(prices_of=(("Mokbi Throwing Stars", 435), ("Blue Avenger", 9), ("Leaf", 9)))
    drawn = in_mine(game, row("Garnet", 1050), row("Blue Avenger", 1_200_000, category="Equip"), row("Leaf", 5, category=None),
                    row("Mokbi Throwing Stars", 299_999, per_bundle=700))
    assert told(drawn) == ["-", "1,050, market -", "hover to check", "1.20M, market -", "-", "5, market -", "-1%", "429 each", "market sold 435, listed 435 each"]


def test_the_own_shop_s_earlier_prices_make_no_market_value():
    """Criterion 5: with them, three shops would list Garnet."""
    game = game_with(row("Garnet", 10), days=1, prices_of=())
    for seller in ("Seller E", "Seller F"):
        listed(game.store, seller, "Garnet", 1000, NOW - 100)
    assert told(in_mine(game, row("Garnet", 1050))) == ["-", "1,050, market -"]
    listed(game.store, "Seller G", "Garnet", 1000, NOW - 100)
    assert told(in_mine(game, row("Garnet", 1050))) == ["-", "1,050", "market sold -, listed 1,000"]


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
    drawn = in_mine(game_with(), row("Opal", 1050), deals=deals, values=values)
    assert told(drawn) == ["+5%"] * deals + ["1,050", "market sold 1,000, listed 1,000"] * values
    assert panel_said(drawn)[-1] == "Your shop"


def test_the_own_shop_s_values_keep_clear_of_a_description():
    """Criterion 8."""
    found = [described("Blue Avenger", 100, 250, height=60)]
    drawn = labels(in_mine(game_with(), *(row("Opal", 880, count=n) for n in range(1, 7)), descriptions=(Area(100, 50, 900, 700, "", 1), found)))
    assert [sum(0 <= d.y - 206 - 40 * n < 36 for d in drawn) for n in range(6)] == [3, 1, 1, 1, 3, 3]


def covering(rows, *hidden, ends=()):
    """The shop with these places under something: not read, and certainly covered. Those of `ends` are read, with the end of their price under it."""
    value = shop(placed(*(None if n in hidden else r for n, r in enumerate(rows))), "")
    return {**value, "covered": [True if n in hidden else None for n in range(len(rows))], "price_end_covered": [n in ends for n in range(len(rows))]}


@pytest.mark.parametrize("seller, hidden, found, expected", [
    (ME, (0,), [], 18), (ME, (0, 1), [], 18),  # the mouse: the rows keep their labels (criterion 4)
    (ME, (0, 1, 2), [], 0), (ME, (0, 1, 2, 3), [], 0),  # the game's dialog for the price lies where the labels stand
    (ME, (3, 4, 5), [described("Blue Avenger", 0, 900)], 18),  # a description covers rows too, and its box is known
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
        return told(on_display(game.analyzer.rows(state, {})))

    before = drawn(covering(rows))
    assert len(before) == (18 if seller == ME else 12)
    assert len(drawn(covering(rows, *hidden))) == expected
    assert drawn(covering(rows)) == before


@pytest.mark.parametrize("seller, hidden, ends, expected", [
    (ME, (), (0,), 18), (ME, (0,), (1,), 18),  # the mouse
    (ME, (0, 1), (2, 3), 0), (ME, (0,), (1, 2, 3), 0), (ME, (), (0, 1, 2, 3), 0), (ME, (3,), (1, 2), 0),
    ("Seller D", (0, 1), (2, 3), 12)])
def test_a_row_read_with_its_price_s_end_under_the_dialog_counts_as_covered(seller, hidden, ends, expected):
    game = game_with()
    rows = [row("Opal", 900 + n) for n in range(6)]

    def drawn(value):
        state = replace(game.state({**value, "seller": seller}, player=ME), text_size=1.0)
        game.now += 0.5
        return told(on_display(game.analyzer.rows(state, {})))

    before = drawn(covering(rows))
    assert len(before) == (18 if seller == ME else 12)
    assert len(drawn(covering(rows, *hidden, ends=ends))) == expected
    assert drawn(covering(rows)) == before


def test_on_one_line_the_own_price_never_stands_without_a_known_market_value():
    """Criterion 10: at 200% text "sold 435 each" leaves no room for the own price. At 250% "sold 88.8M" is a little too wide, and "yours 5" is not."""
    bundle = row("Mokbi Throwing Stars", 299_999, per_bundle=700)
    game = game_with(bundle, prices_of=(("Mokbi Throwing Stars", 435),))
    assert told(drawn_at(game, bundle, text_size=2)) == ["-1%", "sold 435 each"]
    assert told(drawn_at(game, bundle, text_size=2, values=False)) == ["-1%", "yours 429 each"]
    dear = game_with(row("Opal", 5), prices_of=(("Opal", 88_800_000),))
    assert told(drawn_at(dear, row("Opal", 106_560_000), text_size=2.5)) == ["+20%"]
    assert told(drawn_at(dear, row("Opal", 106_560_000), text_size=2.5, values=False)) == ["+20%", "yours 5"]
    assert told(drawn_at(game, bundle)) == ["-1%", "429 each, market sold 435", "yours 429 each"]
    assert told(drawn_at(game_with(bundle, prices_of=()), bundle, text_size=2)) == ["-", "yours 429 each"]


def test_no_verdict_makes_room_for_itself_in_the_own_shop():
    """Criterion 8: in another shop the values beside the verdict's lines are left out; in the own shop there is no verdict, so none are."""
    from test_market_scroll_overlay import SHOP_AREA, Hover, avenger_rows, at, box_area, described as scrolled

    rows, place = avenger_rows() + [at(n, "Red Potion", 50, category="Use") for n in (3, 4, 5)], box_area(1, 30)

    def drawn(player):
        hover = Hover()
        for _ in range(2):  # the verdict comes with the second picture
            state = hover_state(hover, shop(rows, "Seller X"), replace(SHOP_AREA, width=512), replace(place, width=300), scrolled(height=30))  # no room at the right: the lines are below
            state = replace(state, values={**state.values, "character_name_folded": Value(player, hover.now, True)})
            out = on_display(hover.analyzer.rows(state, {}))
            hover.now += 0.2
        return told(out)

    theirs, own = drawn("Hero A"), drawn("Seller X")
    assert any(t.startswith("Cost") for t in theirs) and not any(t.startswith(("Cost", "Asking", "one")) for t in own)
    assert sum("market" in t for t in own) > sum("market" in t for t in theirs)


# Sold rows, on the game (work item 2026-12-22-market-analyzer-the-overlay-shows-a-sold-row-s-price-too-in-a-darker-label; its criteria)

VELLUM, BARK = look.colour("vellum").hex, look.colour("bark").hex
DARK = {"colour": VELLUM, "background": BARK}


def sold(name="Opal", each=1050, **given):
    return row(name, each, sold=True, **given)


def level(drawn, n):
    """The labels beside the row at this place."""
    return [d for d in labels(drawn) if 0 <= d.y - 206 - 40 * n < 36]


def test_a_sold_row_has_its_own_price_and_the_market_value_on_one_dark_label():
    """Criterion 1: no percent and no last own price, though both are known."""
    game = game_with(row("Opal", 1100), days=3, prices_of=(("Opal", 1190),))
    assert labels(drawn_at(game, sold())) == [Text(FIRST, 218, "1,050, market sold 1,190", size=10, **DARK)]


def test_a_sold_row_with_no_market_value_and_a_bundle():
    """Criterion 2."""
    game = game_with(prices_of=(("Blue Avenger", 9), ("Leaf", 9)))
    drawn = labels(drawn_at(game, sold("Garnet"), sold("Blue Avenger", 1_200_000, category="Equip"), sold("Leaf", 5, category=None),
                            sold("Mokbi Throwing Stars", 299_999, per_bundle=700)))
    assert [d.text for d in drawn] == ["1,050, market -", "hover to check", "1.20M, market -", "5, market -", "429 each, market -"]
    assert {(d.colour, d.background) for d in drawn} == {(VELLUM, BARK)} and [d.x == FIRST for d in drawn] == [True, True, False, True, True]


def test_the_rows_for_sale_beside_a_sold_one_and_the_page_are_as_they_were():
    """Criterion 3."""
    game = game_with(row("Opal", 1100), prices_of=(("Opal", 1190), ("Topaz", 1000)))
    drawn = drawn_at(game, row("Opal", 1050), sold("Topaz", 900), row("Opal", 1300))
    game = game_with(row("Opal", 1100), prices_of=(("Opal", 1190), ("Topaz", 1000)))
    without = drawn_at(game, row("Opal", 1050), None, row("Opal", 1300))
    assert [level(drawn, n) for n in (0, 2)] == [level(without, n) for n in (0, 2)] and len(level(drawn, 0)) == 3
    assert [d.text for d in level(drawn, 1)] == ["900, market sold 1,000"]
    game.now += 0.5  # the next picture
    cells = rows_of(page(game, shop_of(row("Opal", 1050), sold("Topaz", 900))))
    assert cells[1] == [{"text": "Topaz", "item": "Topaz"}, {"text": "SOLD", "tone": "info", "chip": True}, {"price": 900},
                        {"price": 1000, "note": "sold in 3 shops, last seen today"}]


def test_a_sold_row_is_no_deal():
    """Criterion 4."""
    game = game_with(prices_of=(("Opal", 1190),))
    drawn = drawn_at(game, sold(each=10), sold(each=5000))
    assert told(drawn) == ["10, market sold 1,190", "5,000, market sold 1,190"]
    assert panel_said(drawn)[-1] == "Seller D's shop: 0 good and 0 bad deals"


def test_a_sold_row_in_the_own_shop_and_under_its_dialog():
    """Criterion 5."""
    game = game_with(prices_of=(("Opal", 1190),))
    drawn = in_mine(game, sold())
    assert labels(drawn) == [Text(FIRST, y, text, size=10, **DARK) for y, text in zip((d.y for d in labels(drawn)), ("1,050", "market sold 1,190, listed 1,190"))]
    assert [d.y for d in labels(drawn)] == pytest.approx(TWO_LINES)
    assert panel_said(drawn)[-1] == "Your shop"
    rows = [sold()] * 6

    def seen(*hidden):
        game.now += 0.5
        return told(on_display(game.analyzer.rows(replace(game.state({**covering(rows, *hidden), "seller": ME}, player=ME), text_size=1.0), {})))

    assert len(seen()) == 12 and seen(0, 1, 2) == [] and len(seen()) == 12


def test_a_row_that_sells_while_the_shop_is_open_turns_dark_at_once():
    """Criterion 6."""
    game = game_with(row("Opal", 1100), prices_of=(("Opal", 1190),))
    assert told(drawn_at(game, row("Opal", 1050), row("Opal", 1060))) == ["-12%", "1,050, market sold 1,190", "yours 1,100", "-11%", "1,060, market sold 1,190", "yours 1,100"]
    game.now += 0.5
    drawn = drawn_at(game, sold(), row("Opal", 1060))
    assert level(drawn, 0) == [Text(FIRST, 218, "1,050, market sold 1,190", size=10, **DARK)] and len(level(drawn, 1)) == 3


def test_a_sold_row_under_the_mouse_keeps_its_label_while_the_list_has_not_moved():
    """Criterion 7."""
    game = game_with()
    rows = [sold(each=900)] + [row("Opal", 900 + n) for n in range(1, 6)]
    before = level(drawn_at(game, *rows), 0)
    game.now += 0.5
    assert before == [Text(FIRST, 218, "900, market sold 1,000", size=10, **DARK)] and level(drawn_at(game, None, *rows[1:]), 0) == before
    game.now += 0.5
    assert level(drawn_at(game, None, *rows[1:5], row("Opal", 1)), 0) == []  # the list may have moved


def test_a_sold_row_s_label_gives_way_to_a_description():
    """Criterion 7."""
    game = game_with()

    def seen(*found):
        return [len(level(drawn_at(game, *[sold()] * 6, descriptions=(Area(100, 50, 900, 700, "", 1), list(found))), n)) for n in range(6)]

    assert seen() == [1] * 6 and seen(described("Blue Avenger", 100, 250, height=60)) == [1, 0, 0, 0, 1, 1]


@pytest.mark.parametrize("own", [False, True])
def test_only_the_values_setting_turns_off_a_sold_row_s_label(own):
    """Criterion 8."""
    game = game_with(row("Opal", 1100), prices_of=(("Opal", 1190),))
    show = in_mine if own else drawn_at
    dark = ["1,050", "market sold 1,190, listed 1,190"] if own else ["1,050, market sold 1,190"]
    assert told(show(game, sold())) == dark and told(show(game, sold(), values=False)) == []
    assert told(show(game, sold(), deals=False)) == dark == told(show(game, sold(), own_prices=False))


@pytest.mark.parametrize("text_size, expected", [
    (1, "1.05M, market sold 1.20M"), (1.32, "1.05M, market sold 1.20M"), (2, "market sold 1.20M"), (2.5, "1.05M")])
def test_a_sold_row_s_words_when_the_text_is_large(text_size, expected):
    """Criterion 9."""
    assert told(drawn_at(game_with(prices_of=(("Opal", 1_200_000),)), sold(each=1_050_000), text_size=text_size)) == [expected]


@pytest.mark.parametrize("text_size", [0.6, 1, 1.32, 1.5, 2, 2.5])
def test_a_sold_row_s_label_stays_within_the_area(text_size):
    """Criterion 9, over every width and height the window's area can be cut to."""
    game, seen = game_with(prices_of=(("Opal", 1_200_000),)), set()
    for width, height in [(w, 400) for w in range(230, 513, 6)] + [(512, h) for h in range(150, 220, 2)]:
        game.area = Area(100, 50, width, height, "", 1)
        drawn = labels(drawn_at(game, sold(each=1_050_000), text_size=text_size))
        seen.add(len(drawn))
        for d in drawn:
            assert d.x + main.wide(d.text) * d.size <= 100 + width + 1e-9 and d.y + main.TALL * d.size <= 50 + height + 1e-9
    assert seen == {0, 1}


def test_the_dark_label_s_colours_are_the_look_s_and_can_be_read():
    """Criterion 10."""
    assert (main.SOLD_TEXT, main.SOLD_BACKING) == (VELLUM, BARK)
    assert contrast(main.SOLD_TEXT, main.SOLD_BACKING) >= 4.5 and contrast(main.SOLD_BACKING, main.WHITE) >= 3
