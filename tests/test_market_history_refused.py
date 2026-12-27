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
from leafpeek.plugins.market_analyzer.store import Dates, Store, asked, same_shop
from leafpeek.plugins.market_analyzer.visits import GONE, WRITE_EVERY
from on_overlay import on_display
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


def seen(game, value, player=None):
    """A picture that the page takes its open shop from too."""
    drawn = on_display(game.analyzer.rows(replace(game.state(value, player=player), picture_time=game.now), {}))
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
            assert marks(drawn)[:4] == [TO_CHECK] * 4 and words(drawn)[1] == "65,000" and not any("market" in said for said in words(drawn))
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
        said = json.dumps(game.page()[3])
        assert "the records cannot be read now" in said and "too few seen sold" not in said
    game.now += WRITE_EVERY
    drawn = seen(game, shop([opal, topaz]))
    assert [d.text for d in labels(drawn) if d.text.endswith("%")] == ["-50%"] * 2 and "the records cannot be read now" not in json.dumps(game.page()[3])


def test_no_label_says_that_an_item_has_no_records_while_they_cannot_be_read(store, path):
    """Opal was sold in three shops and Garnet in none. Until the records can be read, both have the price recorded alone."""
    for seller in ("Shop A", "Shop B", "Shop C"):
        sold(store, seller, "Opal", 1000, NOW - 100)
    game, rows = Game(store, now=NOW), [row(name, 500, place=(5, 156 + 40 * n, 100, 36)) for n, name in enumerate(("Opal", "Garnet"))]
    for me in (None, "Seller A"):  # another player's shop, and the player's own
        seen(game, shop(rows), me)
        with held(path):
            game.now += 100  # so that no price is kept from before
            drawn = seen(game, shop(rows), me)
            assert words(drawn) == ["500", "500"] and panel(drawn)[-1] == ("Your shop" if me else "Seller A's shop")
            page = json.dumps(game.page()[3], ensure_ascii=False)
            assert "or the records cannot be read now" in page
        game.now += WRITE_EVERY
        drawn = seen(game, shop(rows), me)
        assert "500, market -" in words(drawn) or "market sold -, listed -" in words(drawn)
        assert "cannot be read now" not in json.dumps(game.page()[3])


def test_what_was_known_before_the_lock_is_still_said(store, path):
    """The verdict on a hovered piece, beside a row whose prices cannot be read now."""
    game, place = Hover(filled(store, store_with())), box_area(1, 30)
    game.twice(avenger_rows(), described(), place)
    with held(path):
        drawn = game.draw([*avenger_rows(), row("Opal", 5, place=(5, 276, 199, 36))], described(), place)
    assert "Cost to make: 2.16M (clean 12k)" in words(drawn)
    assert "Seller X's shop" in panel(drawn) and any("costs 2.16M" in line for line in panel(drawn))


def test_a_piece_that_no_earlier_visit_checked_has_no_market_value_during_a_lock_either(store, path):
    """The earlier visits were asked before the lock."""
    game = Shop(store)
    game.come(1, "ABCD", stay=True)
    before = words(game.look(letters("ABCD")))
    with held(path):
        drawn = game.look(letters("ABCD"))
        assert words(drawn) == before and before[:2] == [TO_CHECK, "65,000, market -"] and any(line.startswith(UNREAD) for line in red(drawn))


def test_a_lock_that_begins_within_a_drawing_is_told_in_that_drawing(store, path, capsys):
    game, real = Game(store, now=NOW), store.counts
    game.show(shop([row("Opal", 500)]))
    game.now += 100
    with sqlite3.connect(path, isolation_level=None) as other:
        def counts():
            found = real()
            other.execute("begin exclusive")
            return found

        store.counts = counts
        drawn = game.show(shop([row("Opal", 500)]))
        other.execute("rollback")
    other.close()
    said = panel(drawn)
    assert said[0] == "1 shop visit, 1 listing kept" and said[1].startswith(UNREAD) and said[1] in red(drawn) and said[2] == "Seller A's shop"
    assert words(drawn) == ["500"] and capsys.readouterr().out.count("cannot be read") == 1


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
        assert game.page()[4:] == before[4:]  # longer than a page is kept otherwise
        game.analyzer.page.search("Opal")
        assert "records cannot be read" in json.dumps(game.page()[4])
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
        key = next(one["id"] for one in game.page()[3]["parts"][0]["rows"])
        game.analyzer.page.unfold(key)
        assert "records cannot be read" in json.dumps(game.page()[3])
    game.now += WRITE_EVERY
    seen(game, shop([row("Opal", 500)]))
    said = json.dumps(game.page()[3])
    assert "records cannot be read" not in said and "Highest now" in said


def test_a_part_that_missed_an_item_is_built_again_though_nothing_was_written_since(store, path):
    now = NOW
    store.clock = lambda: now
    listed(store, "Shop A", "Opal", 1000, NOW - 100)
    page, given = Page(store, store.clock), {"shop": open_shop(on_sale("Opal", 880, 1000, 1100))}

    def shown():
        return json.dumps(page.parts(**given)[3].message())

    shown()
    page.unfold(page.parts(**given)[3].parts[0].rows[0].id)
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


# A wrong date says nothing of how long nobody saw the shop

@pytest.mark.parametrize("days", [
    (100, 1, 101, 102), (100, 130, 101, 102),  # one wrong date, too early or too late
    (100, 1, 2, 3, 101), (100, 130, 131, 132, 101),  # some in a row
    (100, *range(1, 21, 4), 121), (100, *range(200, 221, 4), 121),  # for a long time: the days that passed meanwhile are known
    (100, 1, 50, 101), (100, 130, 1, 101), (100, 1, 101, 1, 102),  # the clock set wrong more than once
    (100, 101, 1), (100, 101, 1, 2), (100, 130, 101, 1), (130, 100, 101),  # the last ones, and a first one that is too late
    (100, 95, 103), (100, 106, 99, 105)], ids=str)
def test_one_piece_sold_is_counted_once_whatever_dates_the_computer_s_clock_gave(days):
    store = shops(*((day, ONE_SOLD) for day in days))
    assert [(one["time"], one["rows"]) for one in store.sold("Opal")] == [(days[0] * DAY, 1)]


@pytest.mark.parametrize("days, sold_on", [
    ((100, 108), (100, 108)), ((100, 120, 1, 121), (100, 120)), ((100, 1, 120, 121), (100, 120)), ((100, 130, 101, 115), (100, 115)), ((100, 130, 120), (100, 130)),
    ((100, 120, 1), (100, 120)), ((100, 1, 2, 3, 120), (100, 120)), ((130, 100, 101, 120), (130, 120)), ((100, 1, 101, 121), (100, 121))], ids=str)
def test_a_shop_not_seen_for_more_than_7_days_is_another_one_with_a_wrong_date_beside_it_too(days, sold_on):
    store = shops(*((day, ONE_SOLD) for day in days))
    assert sorted(one["time"] for one in store.sold("Opal")) == sorted(day * DAY for day in sold_on)


def test_a_date_that_is_too_late_and_the_last_is_known_by_the_clock_once_that_is_right():
    store = shops((100, ONE_SOLD), (101, ONE_SOLD), (130, ONE_SOLD))
    for now, times in ((102, [100]), (131, [130, 100])):  # on day 131 it can be true: the shop was not seen for 29 days
        store.clock = lambda now=now: now * DAY
        assert [one["time"] for one in store.sold("Opal")] == [day * DAY for day in times]


@pytest.mark.parametrize("wrong", [1, 130])
@pytest.mark.parametrize("after", [ONE_SOLD, [row("Topaz", 700)]], ids=["still there", "cleared"])
def test_a_sale_first_seen_on_a_wrong_date_counts_as_of_the_visit_before(wrong, after):
    """Else it would be outside the days looked back on, or in the future."""
    store = shops((100, [row("Opal", 800), row("Topaz", 700)]), (wrong, ONE_SOLD), (101, after))
    assert [(one["time"], one["rows"]) for one in store.sold("Opal", 90 * DAY)] == [(100 * DAY + 0.25, 1)]  # when that visit was last seen


def test_a_check_holds_over_a_visit_with_a_date_too_far_in_the_past():
    store = Store(":memory:")
    for day, hover in ((100, True), (1, ())):
        Shop(store).come(day, "ABCDEF", hover)
    assert Shop(store).come(101, "ABCDEF", stay=True) == [1, 2, 3, 4, 5, 6]


@pytest.mark.parametrize("day, held_there", [(104, [1, 2, 3, 4, 5, 6]), (120, [None] * 6)])
def test_and_not_over_a_true_gap_beside_that_date(day, held_there):
    store = Store(":memory:")
    for when, hover in ((100, True), (1, ())):
        Shop(store).come(when, "ABCDEF", hover)
    assert Shop(store).come(day, "ABCDEF", stay=True) == held_there


def test_a_sale_first_seen_between_two_wrong_dates_keeps_its_own():
    """The visit of day 101 stands between those of day 1, and they between others: the clock of most of the time was right."""
    store = shops(*((day, [row("Opal", 800, 0, sold=number > 1), row("Topaz", 700)]) for number, day in enumerate((100, 1, 101, 1, 102))))
    assert [one["time"] for one in store.sold("Opal")] == [101 * DAY]


def of_one_shop(*visits):
    """The numbers of those of these visits that are of the last one's shop: each its title, and the days it began and was last seen."""
    given = [(number, title, None, began * DAY, seen * DAY) for number, (title, began, seen) in enumerate(visits, 1)][::-1]
    dates = Dates(given, given[0][3])
    return [one[0] for one in same_shop(given, None, None, given[0][3], dates)], [dates.right(one[0], one[3]) / DAY for one in reversed(given)]


def test_the_clock_can_be_set_right_while_a_shop_is_open():
    assert of_one_shop(("Wares", 100, 100), ("Wares", 130, 101), ("Wares", 102, 102)) == ([3, 2, 1], [100, 100, 102])


def test_the_days_a_shop_stayed_open_are_no_gap_beside_a_wrong_date():
    assert of_one_shop(("Wares", 100, 105), ("Wares", 1, 1), ("Wares", 110, 110))[0] == [3, 2, 1]


def test_a_wrong_date_is_known_by_a_visit_after_the_shop_was_set_up_anew():
    """Nobody saw the seller for a long time after that, so the clock now does not tell."""
    store = Store(":memory:")
    for day, text, title in ((100, "aB", "First wares"), (130, "aB", "First wares"), (101, "B", "Other wares"), (160, "B", "Other wares")):
        Shop(store).come(day, text, title=title)
    assert [one["time"] for one in store.sold("Blue Avenger")] == [100 * DAY]


def test_a_visit_whose_title_was_not_read_shortens_no_gap_and_can_have_a_wrong_date_too():
    assert of_one_shop(("Wares", 100, 100), ("", 105, 105), ("Wares", 110, 110))[0] == [3, 2]
    assert of_one_shop(("Wares", 100, 100), ("", 1, 1), ("Wares", 101, 101)) == ([3, 2, 1], [100, 100, 101])
