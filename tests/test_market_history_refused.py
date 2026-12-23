"""The Market Analyzer while its database cannot be read, since another program holds it, and when some of a shop's earlier visits lie in the future.
The lock is a real one, held by a second connection. Every shop is made up. Work item:
2026-12-22-market-analyzer-the-overlay-marks-shop-rows-whose-stats-need-a-hover."""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from dataclasses import replace

import pytest

from leafpeek.plugins.market_analyzer import store as storing
from leafpeek.plugins.market_analyzer.page import Page
from leafpeek.plugins.market_analyzer.store import Store, asked
from leafpeek.plugins.market_analyzer.visits import GONE, WRITE_EVERY
from test_market_analyzer import Game, listed, row, shop, sold
from test_market_checks import DAY, TO_CHECK, Shop, labels, letters, marks, panel
from test_market_failed_write import red, visit
from test_market_page import on_sale, open_shop
from test_market_scroll_overlay import NOW, Hover, avenger_rows, box_area, described, store_with

UNREAD = "The records cannot be read at the moment"


@contextmanager
def held(path, begin="begin exclusive"):
    """Another program holds the database: nobody else can read it, or with `begin immediate` nobody else can write it."""
    other = sqlite3.connect(path, isolation_level=None)
    try:
        other.execute(begin)
        yield
    finally:
        other.close()  # which gives the lock back


@pytest.fixture
def path(tmp_path):
    return tmp_path / "scans.sqlite3"


@pytest.fixture
def store(path):
    """Refused at once when another connection holds the file, not after SQLite's 5 seconds."""
    store = Store(path)
    store._db.execute("pragma busy_timeout = 0")
    yield store
    store.close()


def filled(store, given):
    """The store with everything another one holds."""
    given._db.backup(store._db)
    given.close()
    return store


def seen(game, value):
    """A picture that the page takes its open shop from too."""
    drawn = list(game.analyzer.rows(replace(game.state(value), picture_time=game.now), {}))
    game.now += 0.5
    return drawn


def words(drawn):
    return [d.text for d in labels(drawn)]


def test_a_locked_database_costs_what_needs_a_read_and_no_drawing(store, path, capsys):
    game = Shop(store)
    game.come(1, "ABCD", True)
    game.now, asked = 2 * DAY, []
    store._db.set_trace_callback(asked.append)
    with held(path):
        for n in range(5):
            drawn = game.look(letters("ABCD"))
            assert marks(drawn)[:4] == [TO_CHECK] * 4 and "65,000, market -" in words(drawn)
            assert any(line.startswith(UNREAD) for line in panel(drawn) if line in red(drawn)) and "Seller D's shop" in panel(drawn)[-1]
            assert f"{UNREAD} (database is locked)" in json.dumps(game.page()[1])
            if n == 0:
                tried = len(asked)
        assert len(asked) == tried, "nothing asks the locked database again at each picture"
        game.now += WRITE_EVERY
        game.look(letters("ABCD"))
        assert len(asked) > tried
    assert capsys.readouterr().out.count("cannot be read") == 1
    game.now += WRITE_EVERY
    game.look(letters("ABCD"))
    drawn = game.look(letters("ABCD"))
    assert marks(drawn)[:4] == [None] * 4 and red(drawn) == [] and UNREAD not in json.dumps(game.page())
    assert store.counts()[0] == 2


def test_a_locked_database_is_waited_for_once_in_ten_seconds_and_shortly(store, path, monkeypatch):
    monkeypatch.setattr(storing, "SHORT_WAIT", 10)
    store._db.execute("pragma busy_timeout = 60")
    game = Shop(store)
    game.come(1, "ABCD", True)
    game.look(letters("ABCD"))
    game.look(letters("ABCD"))
    with held(path):  # nothing is to be written now, so only a read is refused
        assert any(line.startswith(UNREAD) for line in red(game.look(letters("ABCD"))) + red(game.look(letters("ABCD"))))
        assert store._db.execute("pragma busy_timeout").fetchone() == (10,)


def test_a_hover_counts_while_the_earlier_visits_cannot_be_asked_for(store, path):
    game = Shop(store)
    game.come(1, "ABCD", True)
    game.now = 2 * DAY
    with held(path):
        game.see("ABCD", (2,))
        assert marks(game.look(letters("ABCD")))[:4] == [TO_CHECK, None, TO_CHECK, TO_CHECK]


def test_prices_worked_out_before_stay_and_the_others_come_once_the_database_is_free(store, path):
    for name in ("Opal", "Topaz"):
        for seller in ("Shop A", "Shop B", "Shop C"):
            sold(store, seller, name, 1000, NOW - 100)
    game = Game(store, now=NOW)
    opal, topaz = (row(name, 500, place=(5, 156 + 40 * n, 100, 36)) for n, name in enumerate(("Opal", "Topaz")))
    seen(game, shop([opal]))
    with held(path):
        for _ in range(2):
            drawn = seen(game, shop([opal, topaz]))
        assert [d.text for d in labels(drawn) if d.text.endswith("%")] == ["-50%"]
        said = json.dumps(game.page()[2])
        assert "the records cannot be read now" in said and "too few seen sold" not in said
    game.now += WRITE_EVERY
    drawn = seen(game, shop([opal, topaz]))
    assert [d.text for d in labels(drawn) if d.text.endswith("%")] == ["-50%"] * 2 and "the records cannot be read now" not in json.dumps(game.page()[2])


def test_no_verdict_is_made_or_kept_from_prices_that_could_not_be_read(store, path):
    game, place = Hover(filled(store, store_with())), box_area(1, 30)
    with held(path):
        drawn = [d for _ in range(3) for d in game.draw(avenger_rows(), described(), place)]
        assert not any("no price seen" in line or "costs" in line for line in panel(drawn)) and not any(t.startswith("Cost") for t in words(drawn))
    game.now += WRITE_EVERY
    assert "Cost to make: 2.16M (clean 12k)" in words(game.draw(avenger_rows(), described(), place))


def test_the_page_keeps_what_it_has_and_shows_the_rest_as_soon_as_the_database_is_free(store, path, capsys):
    for name in ("Opal", "Topaz"):
        listed(store, "Shop A", name, 1000, NOW - 100)
    game = Game(store, now=NOW)
    game.show(None)
    before = game.page()
    with held(path):
        game.show(None, 100)
        game.show(None)
        assert game.page()[3:] == before[3:]  # longer than a page is kept otherwise
        game.analyzer.page.search("Opal")
        assert "records cannot be read" in json.dumps(game.page()[3])
    game.now += WRITE_EVERY
    game.show(None)
    page = json.dumps(game.page())
    assert '"title": "Opal"' in page and "cannot be read" not in page and "could not be drawn" not in capsys.readouterr().out


def test_an_item_opened_on_the_page_while_the_database_is_locked_comes_at_once_when_it_is_free(store, path):
    """The item is one part of a section whose other parts need no read."""
    game = Game(store, now=NOW)
    for _ in range(2):
        seen(game, shop([row("Opal", 500)]))
    with held(path):
        seen(game, shop([row("Opal", 500)]))
        key = next(one["id"] for one in game.page()[2]["parts"][0]["rows"])
        game.analyzer.page.unfold(key)
        assert "records cannot be read" in json.dumps(game.page()[2])
    game.now += WRITE_EVERY
    seen(game, shop([row("Opal", 500)]))
    said = json.dumps(game.page()[2])
    assert "records cannot be read" not in said and "Highest now" in said


def test_a_part_that_missed_an_item_is_built_again_though_nothing_was_written_since(store, path):
    now = NOW
    store.clock = lambda: now
    listed(store, "Shop A", "Opal", 1000, NOW - 100)
    page, given = Page(store, store.clock), {"shop": open_shop(on_sale("Opal", 880, 1000, 1100))}

    def shown():
        return json.dumps(page.parts(**given)[2].message())

    shown()
    page.unfold(page.parts(**given)[2].parts[0].rows[0].id)
    with held(path):
        assert asked(store.counts, refused=None) is None and "records cannot be read" in shown()
    now += WRITE_EVERY
    assert store.counts() == (1, 1) and "records cannot be read" not in shown() and "Highest now" in shown()


def test_a_write_waits_for_a_database_that_cannot_be_read_once_only(store, path):
    """Else the read that follows in the same drawing would wait too."""
    with held(path), pytest.raises(sqlite3.OperationalError):
        store.write(visit("Seller A"), True, [], {})
    assert store.unread == "database is locked"


def test_shops_seen_while_the_database_could_not_be_read_are_kept(store, path):
    game = Game(store, now=NOW)
    with held(path):
        for seller in ("Seller A", "Seller B"):
            game.show(shop([row("Opal", 500)], seller), WRITE_EVERY)
    game.show(None, GONE + WRITE_EVERY)
    game.show(None)
    assert store._db.execute("select seller, finished from visits order by id").fetchall() == [("Seller A", 1), ("Seller B", 1)]


def test_they_are_kept_too_when_the_plugin_ends_right_after(store, path):
    game = Game(store, now=NOW)
    with held(path):
        game.show(shop([row("Opal", 500)], "Seller A"))
    game.analyzer.close()
    again = Store(path)
    assert again.counts() == (1, 1)
    again.close()


def test_a_database_that_only_takes_no_write_is_read_all_the_same(store, path):
    game = Shop(store)
    game.come(1, "ABCD", True)
    game.now = 2 * DAY
    with held(path, "begin immediate"):
        drawn = [game.look(letters("ABCD")) for _ in range(2)][-1]
        assert marks(drawn)[:4] == [None] * 4 and len(red(drawn)) == 1 and "not saved yet" in red(drawn)[0]


def test_checks_of_a_shop_with_another_title_are_dropped_though_its_own_visits_cannot_be_asked_for(store, path):
    game = Shop(store)
    game.come(1, "ABCD", True, title="First wares")
    game.come(2, "ABCD", stay=True, title="First wares")
    assert marks(game.look(letters("ABCD"), title="First wares"))[:4] == [None] * 4
    now = game.analyzer.visits.open
    now.title = "Second wares"  # read otherwise in a later picture
    with held(path):
        game.analyzer._remember(now)
    assert not now.checks.earlier and now.checks.earlier_of is None and now.checks.asked is None


# Visits dated later than now: the computer's clock was set back since

def visits(*given):
    """What the rows of a visit on day 5 have from the visits before it, each on its day, LeafPeek started again in between."""
    store = Store(":memory:")
    for day, text, hover in given:
        Shop(store).come(day, text, hover)
    return Shop(store).come(5, "ABCDEF", stay=True)


def test_a_visit_from_the_future_gives_no_check():
    """Beside it: the same visit in the past."""
    assert visits((9, "ABCDEF", True)) == [None] * 6 and visits((1, "ABCDEF", True)) == [1, 2, 3, 4, 5, 6]


@pytest.mark.parametrize("day", [3, 6, 9, 400])
def test_but_it_speaks_against_a_check_as_a_visit_in_between_does_and_ends_no_other(day):
    """Another piece stood in the second slot then. A date long after now is no gap in the shop's visits."""
    assert visits((1, "ABCDEF", True), (day, "AXCDEF", ())) == [1, None, 3, 4, 5, 6]


def test_nor_does_a_check_come_back_that_was_hovered_anew_in_it():
    assert visits((1, "ABCDEF", True), (9, "ABCDEF", (2,))) == [1, None, 3, 4, 5, 6]


def test_it_speaks_against_what_was_seen_before_it_and_not_against_what_was_seen_since():
    assert visits((9, "AXCDEF", ()), (3, "ABCDEF", (2, 3))) == [None, 2, 3, None, None, None]


def test_a_shop_set_up_anew_in_a_visit_from_the_future_is_another_one():
    store = Store(":memory:")
    Shop(store).come(1, "ABCDEF", True)
    Shop(store).come(9, "ABCDEF", title="Other wares")
    assert Shop(store).come(5, "ABCDEF", stay=True) == [None] * 6


def shops(*given):
    """The records of one shop's visits, in this order, each on its day with its rows. LeafPeek was started again in between."""
    store = Store(":memory:")
    for day, rows in given:
        Game(store, now=day * DAY).visit(rows)
    return store


@pytest.mark.parametrize("day", [1, 9, 400])
def test_a_sale_noticed_after_a_visit_from_the_future_counts_once(day):
    store = shops((day, [row("Opal", 800, 10)]), *((later, [row("Opal", 800, 8)]) for later in (2, 3, 4)))
    assert [(one["time"], one["items"]) for one in store.sales("Opal")] == [(2 * DAY, 2)]


ONE_SOLD = [row("Opal", 800, 0, sold=True), row("Topaz", 700)]


@pytest.mark.parametrize("day", [1.5, 9, 400])
def test_a_piece_seen_sold_before_and_after_a_visit_from_the_future_is_one(day):
    """The far date is no gap that makes the shop another one."""
    store = shops((1, ONE_SOLD), (day, ONE_SOLD), (2, ONE_SOLD), (3, ONE_SOLD))
    assert [(one["time"], one["rows"]) for one in store.sold("Opal")] == [(DAY, 1)]


@pytest.mark.parametrize("day", [1, 6])
def test_a_piece_sold_after_the_first_was_cleared_is_another_one_though_the_first_was_seen_in_the_future(day):
    store = Store(":memory:")
    for when, text in ((day, "aB"), (2, "B"), (3, "aB")):  # the list is seen whole each time
        Shop(store).come(when, text)
    assert sorted(one["time"] for one in store.sold("Blue Avenger")) == sorted([day * DAY, 3 * DAY])
