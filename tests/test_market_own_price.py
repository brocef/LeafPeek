"""The last price the player listed an item for, on the Market Analyzer's page and beside the rows of other players' shops
(work item 2026-12-19-market-analyzer-remember-the-last-price-the-player-listed-an-item-for-and-show-it-on-the-web-page-and-on-the).
Every seller and title here is invented, never a real player's."""

from __future__ import annotations

import sqlite3
from dataclasses import replace
from pathlib import Path

import pytest
import yaml

from leafpeek import look
from leafpeek.plugin import Area, Text
from leafpeek.plugin import Row as PanelRow
from leafpeek.plugins.market_analyzer import main, prices
from leafpeek.plugins.market_analyzer.store import Store
from leafpeek.tables import equipment, items
from test_game_tables import DIFFERENT
from test_market_analyzer import Game, listed, row, shop

DAY = prices.DAY
NOW = 10_000_000.0
ME = "Hero A"
OTHERS = [row(f"Filler {n}", 5) for n in range(6)]  # six rows that fill the list's first page
MAY_BE_EQUIPMENT = {"Free Spirit", "Hero's Gladius", "Leaf", "Maplemas Wreath", "Pepe Beak"}  # of two categories, one of them Equip


def mine(game, rows, times=3, top=True, seller=ME, player=ME):
    """The player's own shop, seen in so many pictures."""
    for _ in range(times):
        game.show(shop(rows, seller, top=top), player=player)


def closed(game, wait=100):
    game.show(None, 3)
    game.show(None, wait)


def last(game, name="Opal"):
    """(lowest, highest) of the last own price, or None."""
    found = prices.own_last(game.store, name)
    return None if found is None or found.low is None else (found.low, found.high)


# What the last price is (criteria 1 to 4), from pictures through `Visits` and `Store`

def test_a_price_changed_among_the_first_rows_while_the_shop_is_open_is_the_new_one():
    game = Game()
    mine(game, [row("Opal", 100)])
    mine(game, [row("Opal", 120)])
    closed(game)
    assert last(game) == (120, 120) and game.store.counts()[0] == 2


def test_a_price_changed_further_down_shows_both_until_the_shop_is_recorded_again():
    game = Game()
    mine(game, OTHERS)
    mine(game, OTHERS[1:] + [row("Opal", 100)], top=False)
    mine(game, OTHERS[1:] + [row("Opal", 120)], top=False)
    closed(game)
    assert last(game) == (100, 120)
    mine(game, OTHERS)
    mine(game, OTHERS[1:] + [row("Opal", 120)], top=False)
    closed(game)
    assert last(game) == (120, 120)


def test_two_prices_at_once_are_both_given_until_one_is_sold():
    game = Game()
    mine(game, [row("Opal", 100), row("Opal", 150)])
    closed(game)
    assert last(game) == (100, 150)
    mine(game, [row("Opal", 100, 0, sold=True), row("Opal", 150)])
    closed(game)
    assert last(game) == (150, 150)


def test_the_price_stays_after_it_sold_out_or_was_taken_out_again():
    game = Game()
    mine(game, [row("Opal", 100)])
    mine(game, [row("Opal", 100, 0, sold=True)])
    closed(game)
    assert last(game) == (100, 100)
    game = Game()
    mine(game, [row("Opal", 100), row("Garnet", 5)])
    mine(game, [row("Garnet", 5)])
    closed(game)
    mine(game, [row("Garnet", 5)])
    closed(game)
    assert last(game) == (100, 100)


def test_the_price_of_a_bundle_is_for_one_item_and_the_bundle_is_kept():
    game = Game()
    mine(game, [row("Opal", 299_999, 7, per_bundle=700)])
    closed(game)
    found = prices.own_last(game.store, "Opal")
    assert found.low == found.high == pytest.approx(428.57, abs=0.01) and found.bundle == (299_999, 700)


def test_a_name_read_late_marks_the_visit_and_one_never_read_claims_nothing():
    game = Game()
    mine(game, [row("Opal", 90)], player=None)
    assert last(game) is None
    mine(game, [row("Opal", 90)])
    closed(game)
    assert last(game) == (90, 90)
    game.now += 1000
    mine(game, [row("Opal", 100)], player=None)
    closed(game)
    assert last(game) == (90, 90)  # the visit before it


def test_a_single_picture_of_the_own_shop_gives_no_price():
    game = Game()
    mine(game, [row("Opal", 90)])
    closed(game)
    mine(game, [row("Opal", 1)], times=1)
    closed(game)
    assert last(game) == (90, 90)


def test_the_newest_own_shop_counts_whichever_character_is_played():
    """Criterion 2."""
    game = Game()
    mine(game, [row("Opal", 90)])
    closed(game)
    mine(game, [row("Opal", 100)], seller="Hero B", player="Hero B")
    closed(game)
    assert last(game) == (100, 100)
    mine(game, [row("Garnet", 5)])
    closed(game)
    assert last(game) == (100, 100)


@pytest.mark.parametrize("player", [None, "Hero B"])
def test_a_visit_not_marked_as_the_own_shop_never_counts(player):
    """Criterion 3: the same seller is marked as the player in an older visit."""
    game = Game()
    mine(game, [row("Garnet", 5)])
    closed(game)
    mine(game, [row("Opal", 100)], player=player)
    closed(game)
    assert last(game) is None


def test_of_two_visits_seen_at_the_same_moment_the_later_one_counts():
    store = Store(":memory:")
    for each in (100, 120):
        listed(store, ME, "Opal", each, NOW)
    store._db.execute("update visits set own = 1")
    assert prices.own_last(store, "Opal").low == 120


# The label on the game (criteria 4 to 9 and 13)

def labels(drawn):
    return [d for d in drawn if isinstance(d, Text)]


def panel(drawn):
    return [" ".join(r.parts) for r in drawn if isinstance(r, PanelRow)]


def placed(*rows):
    """Rows one under another, as the shop window places them (40 pixels apart from y 156)."""
    return [None if r is None else {**r, "place": [5, 156 + 40 * n, 199, 36]} for n, r in enumerate(rows)]


def game_with(*own_rows, days=0, market=("Opal",)):
    """A game in which the player's shop listed these rows `days` days ago, and three other shops list each of `market` at 1000."""
    game = Game(now=NOW - days * DAY - 200)
    game.area = Area(100, 50, 512, 400, "", 1)
    mine(game, list(own_rows))
    closed(game)
    game.now = NOW
    for name in market:
        for seller in ("Seller E", "Seller F", "Seller G"):
            listed(game.store, seller, name, 1000, NOW - 100)
    return game


def shown(game, *rows, settings=None, **given):
    """Without the recorded and the market value, which tests/test_market_row_values.py checks."""
    return game.show(shop(placed(*rows), "Seller D"), 0, settings={"show_values": False, **(settings or {})}, **given)


def test_the_own_price_stands_below_the_percent_or_in_its_place():
    """Criterion 5, and the colours of criterion 6. On a line of its own since the item that shows each row's recorded value."""
    game = game_with(row("Opal", 1050), row("Garnet", 77))
    before = labels(shown(game, row("Opal", 900), row("Garnet", 80), settings={"show_own_prices": False}))
    assert before == [Text(339, 218, "-10%", "#008a00", 10, background="#ffffff")]
    drawn = labels(shown(game, row("Opal", 900), row("Garnet", 80)))
    colours = {"colour": look.colour("canopy").hex, "size": 10, "background": look.colour("lantern").hex}
    assert drawn == [replace(before[0], y=224 - main.TALL * 10), Text(339, 224, "yours 1,050", **colours), Text(339, 258, "yours 77", **colours)]


@pytest.mark.parametrize("own_rows, days, per_bundle, expected", [
    ([row("Opal", 1050)], 0, 1, "yours 1,050"),
    ([row("Opal", 1050)], 3, 1, "yours 1,050, 3d ago"),
    ([row("Opal", 299_999, per_bundle=700)], 10, 700, "yours 429 each, 10d ago"),
    ([row("Opal", 900), row("Opal", 1200)], 0, 1, "yours 900-1,200"),
    ([row("Opal", 1050)], 60, 1, "yours 1,050, 60d ago"),  # criterion 4: no age limit
    ([row("Opal", 45, per_bundle=100)], 0, 100, "yours 0.45 each"),
    ([row("Opal", 1, per_bundle=1000)], 0, 100, "yours <0.01 each")])
def test_the_words_on_the_game(own_rows, days, per_bundle, expected):
    """Criterion 6."""
    game = game_with(*own_rows, days=days, market=())
    assert [d.text for d in labels(shown(game, row("Opal", 1000 * per_bundle, per_bundle=per_bundle)))] == [expected]


def test_the_age_gives_way_first_then_the_own_price_and_never_the_percent():
    """Criterion 7: the area made one pixel narrower than each text needs."""
    game = game_with(row("Opal", 1050), days=3)
    start = 5 + 199 + 35  # in the window, below "-10%"
    aged, bare = main.wide("yours 1,050, 3d ago") * 10 + 0.01, main.wide("yours 1,050") * 10 + 0.01
    for width, expected in ((aged, ["-10%", "yours 1,050, 3d ago"]), (aged - 1, ["-10%", "yours 1,050"]),
                            (bare, ["-10%", "yours 1,050"]), (bare - 1, ["-10%"])):
        game.area = Area(100, 50, start + width, 400, "", 1)
        assert [d.text for d in labels(shown(game, row("Opal", 900)))] == expected, width


def test_an_own_price_that_would_leave_the_window_below_is_not_drawn():
    game = game_with(row("Opal", 1050), market=())
    bottom = 156 + 18 - 6 + main.TALL * 10
    for height, expected in ((bottom + 0.01, 1), (bottom - 1, 0)):
        game.area = Area(100, 50, 512, height, "", 1)
        assert len(labels(shown(game, row("Opal", 900)))) == expected


def test_the_label_grows_with_the_game_and_the_text_size():
    game = game_with(row("Opal", 1050), market=())
    game.area = Area(100, 50, 1024, 800, "", 2)
    (drawn,) = labels(shown(game, row("Opal", 900)))
    assert (drawn.x, drawn.y, drawn.size) == (100 + 239 * 2, 50 + 174 * 2 - 12, 20)


def test_rows_that_get_no_own_price():
    """Criterion 8: equipment, the 12 names of different items, sold rows, and the player's own shop."""
    names = sorted(DIFFERENT)
    game = game_with(row("Opal", 1050), row("Blue Moon", 7, category="Equip"), market=("Opal",))
    for name in names:
        mine(game, [row(name, 7, category=items.named(name).category if items.named(name) else None)])
        closed(game)
    for name in names + ["Blue Moon"]:
        found = items.named(name)
        assert labels(shown(game, row(name, 5, category=found.category if found else None))) == [], name
    assert labels(shown(game, row("Opal", 900, sold=True))) == []
    drawn = game.show(shop(placed(row("Opal", 900)), ME), 0, player=ME)
    assert not any(d.text.startswith("yours") for d in labels(drawn)) and panel(drawn)[-1] == "Your shop"


def test_the_count_of_deals_is_the_same_with_and_without_own_prices():
    """Criterion 8."""
    game = game_with(row("Opal", 1050), row("Garnet", 77))
    rows = row("Opal", 900), row("Opal", 1100), row("Garnet", 80), row("Opal", 1000)
    counts = [panel(shown(game, *rows, settings={"show_own_prices": on}))[-1] for on in (True, False)]
    assert counts == ["Seller D's shop: 1 good deal, 1 bad deal on screen"] * 2


def test_each_of_the_two_settings_turns_off_its_own_label():
    """Criterion 9."""
    game = game_with(row("Opal", 1050))
    for deals, own, expected, said in ((True, True, ["-10%", "yours 1,050"], ": 1 good deal, 0 bad deals on screen"),
                                       (True, False, ["-10%"], ": 1 good deal, 0 bad deals on screen"),
                                       (False, True, ["yours 1,050"], ""), (False, False, [], "")):
        drawn = shown(game, row("Opal", 900), settings={"show_deals": deals, "show_own_prices": own})
        assert [d.text for d in labels(drawn)] == expected and panel(drawn)[-1] == "Seller D's shop" + said
        assert prices.item(game.store, "Opal", NOW)["own_last"]["price"] == "1,050"


def test_the_setting_is_on_at_the_start():
    declared = yaml.safe_load((Path(main.__file__).parent / "plugin.yaml").read_text(encoding="utf-8"))["settings"]
    assert declared["show_own_prices"]["default"] is main.DEFAULTS["show_own_prices"] is True


def test_a_covered_row_keeps_its_own_price():
    game = game_with(row("Opal", 1050), market=())
    rows = [row("Opal", 900 + n) for n in range(6)]
    before = labels(shown(game, *rows))
    assert len(before) == 6 and labels(shown(game, None, *rows[1:])) == before


def test_each_name_is_asked_once_between_writes(monkeypatch):
    """Criterion 13, a name without an own price included."""
    asked = []
    real = prices.own_last
    monkeypatch.setattr(prices, "own_last", lambda store, name: asked.append(name) or real(store, name))
    game = game_with(row("Opal", 1050))
    for _ in range(100):
        shown(game, row("Opal", 900), row("Garnet", 5), row("Opal", 950))
    assert sorted(asked) == ["Garnet", "Opal"]
    mine(game, [row("Opal", 990)])
    closed(game)
    assert [d.text for d in labels(shown(game, row("Garnet", 5), row("Opal", 900)))][-1] == "yours 990"


# The page (criteria 4, 10 and 11)

def on_page(game, name="Opal"):
    return prices.item(game.store, name, NOW)["own_last"]


def test_the_page_s_data_for_one_price_a_bundle_several_and_none():
    """Criterion 10, and 4 with a listing 60 days old."""
    game = game_with(row("Opal", 1050), days=60, market=())
    seen = prices.own_last(game.store, "Opal").time
    assert NOW - 61 * DAY < seen < NOW - 60 * DAY
    assert on_page(game) == {"price": "1,050", "several": False, "bundle": None, "time": seen, "why": None}
    game = game_with(row("Opal", 299_999, per_bundle=700), market=())
    assert (on_page(game)["price"], on_page(game)["bundle"]) == ("429", "700 for 299,999")
    game = game_with(row("Opal", 900), row("Opal", 1200), market=())
    assert (on_page(game)["price"], on_page(game)["several"], on_page(game)["bundle"]) == ("900-1,200", True, None)
    assert on_page(game_with(row("Garnet", 5))) == {"price": None, "several": False, "bundle": None, "time": None, "why": "not seen"}
    game = game_with(row("Blue Moon", 7, category="Equip"), market=())
    assert (on_page(game, "Blue Moon")["price"], on_page(game, "Blue Moon")["why"]) == (None, "equipment")


def test_a_name_of_different_items_that_is_no_equipment_keeps_its_price_and_the_sentence():
    game = game_with(row("Snowman", 7, category=None), market=())
    assert on_page(game, "Snowman")["price"] == "7" and prices.item(game.store, "Snowman", NOW)["several_items"]


def test_no_price_for_any_name_that_may_be_equipment():
    """Criterion 11: with the category the reader gives, and with none, which it gives for a name in two categories."""
    names = {item.name for item in items.table() if item.category == "Equip"}
    assert len(names) > 3900 and MAY_BE_EQUIPMENT <= names
    assert {n for n in names if equipment.shared(n) == equipment.DIFFERENT and items.named(n) is None} == MAY_BE_EQUIPMENT
    for category in ("Equip", "", None):
        store = Store(":memory:")
        with store._db:
            store._db.execute("insert into visits values (1, ?, null, null, null, 't', 1, 2, 1, 1)", (ME,))
            store._db.executemany("insert into listings values (1, ?, null, ?, 7, 1, 1, 0, 1, null)", [(name, category) for name in names])
        for name in names:
            found = prices.own_last(store, name)
            assert found is not None and found.low is None and found.high is None and found.bundle is None, (name, category)


def test_the_page_holds_the_words_for_each_case():
    """Criterion 10, as far as the page's text shows it."""
    page = (Path(main.__file__).parent / "web" / "index.html").read_text(encoding="utf-8")
    for words in ("Your last price", "Listed at more than one price", "Not seen in your own shop yet. LeafPeek knows your shop once it has read your character's name.",
                  "No price for equipment yet: a shop's list does not show its stats, so a clean and a scrolled one look the same."):
        assert words in page


# An older database (criterion 12)

OLD = """
create table visits (id integer primary key, seller text not null, server text, channel integer, map text,
    title text, started real not null, seen real not null, finished integer not null);
create table listings (visit integer not null references visits(id), name text not null, item_id integer,
    category text, price integer not null, per_bundle integer not null, count integer not null, sold integer not null,
    rows integer not null, was real);
create table sales (visit integer not null references visits(id), name text not null, item_id integer,
    category text, each real not null, items integer not null, time real not null);
insert into visits values (1, 'Hero A', null, null, 'Free Market <1>', 't', 5.0, 6.0, 1);
insert into listings values (1, 'Opal', null, 'Etc', 800, 1, 5, 0, 1, null);
"""


def _whole(path):
    db = sqlite3.connect(path)
    try:
        return {table: ([c[1] for c in db.execute(f"pragma table_info({table})")], db.execute(f"select * from {table}").fetchall())
                for table in ("visits", "listings", "sales")}
    finally:
        db.close()


def test_an_older_database_claims_nothing_and_keeps_what_it_holds(tmp_path):
    path = tmp_path / "scans.sqlite3"
    old = sqlite3.connect(path)
    old.executescript(OLD)
    old.close()
    before, bytes_before = _whole(path), path.read_bytes()
    store = Store.read_only(path)
    assert prices.own_last(store, "Opal") is None
    store.close()
    assert path.read_bytes() == bytes_before and [p.name for p in tmp_path.iterdir()] == ["scans.sqlite3"]
    store = Store(path)
    assert prices.own_last(store, "Opal") is None and prices.item(store, "Opal", NOW)["own_last"]["why"] == "not seen"
    store.close()
    after = _whole(path)
    assert after.pop("visits") == (before["visits"][0] + ["own"], [v + (None,) for v in before.pop("visits")[1]]) and after == before
