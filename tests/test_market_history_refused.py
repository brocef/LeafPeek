"""The Market Analyzer when it cannot ask for a shop's earlier visits, or when some of them lie in the future. Every shop is made up. Work item:
2026-12-22-market-analyzer-the-overlay-marks-shop-rows-whose-stats-need-a-hover."""

from __future__ import annotations

import sqlite3

from leafpeek.plugins.market_analyzer.store import Store
from leafpeek.plugins.market_analyzer.visits import WRITE_EVERY
from test_market_checks import TO_CHECK, Shop, letters, marks


def test_a_locked_database_costs_the_earlier_visits_for_a_while_and_no_drawing(tmp_path, monkeypatch, capsys):
    shop = Shop(Store(tmp_path / "scans.sqlite3"))
    shop.come(1, "ABCD", True)
    asked, free = [], shop.store.earlier

    def refused(visit):
        asked.append(shop.now)
        raise sqlite3.OperationalError("database is locked")

    monkeypatch.setattr(shop.store, "earlier", refused)
    shop.come(2, "ABCD", stay=True)
    for _ in range(5):
        assert marks(shop.look(letters("ABCD")))[:4] == [TO_CHECK] * 4
    assert len(asked) == 1 and capsys.readouterr().out.count("database is locked") == 1

    monkeypatch.setattr(shop.store, "earlier", free)
    shop.now += WRITE_EVERY
    shop.look(letters("ABCD"))
    assert marks(shop.look(letters("ABCD")))[:4] == [None] * 4
    shop.analyzer.close()


def test_a_hover_counts_while_the_earlier_visits_cannot_be_asked_for(tmp_path, monkeypatch):
    shop = Shop(Store(tmp_path / "scans.sqlite3"))
    shop.come(1, "ABCD", True)

    def refused(visit):
        raise sqlite3.OperationalError("database is locked")

    monkeypatch.setattr(shop.store, "earlier", refused)
    shop.come(2, "ABCD", stay=True)
    shop.see("ABCD", (2,))
    assert marks(shop.look(letters("ABCD")))[:4] == [TO_CHECK, None, TO_CHECK, TO_CHECK]
    shop.analyzer.close()


def test_a_visit_from_the_future_gives_no_check():
    """The computer's clock was set back since. Beside it: the same visit in the past."""
    for day, expected in ((9, [TO_CHECK] * 4), (1, [None] * 4)):
        store = Store(":memory:")
        Shop(store).come(day, "ABCD", True)
        shop = Shop(store)  # LeafPeek was started again since
        shop.come(5, "ABCD", stay=True)
        assert marks(shop.look(letters("ABCD")))[:4] == expected
        shop.analyzer.close()


def test_checks_of_a_shop_with_another_title_are_dropped_though_its_own_visits_cannot_be_asked_for(tmp_path, monkeypatch):
    shop = Shop(Store(tmp_path / "scans.sqlite3"))
    shop.come(1, "ABCD", True, title="First wares")
    shop.come(2, "ABCD", stay=True, title="First wares")
    assert marks(shop.look(letters("ABCD"), title="First wares"))[:4] == [None] * 4

    def refused(visit):
        raise sqlite3.OperationalError("database is locked")

    monkeypatch.setattr(shop.store, "earlier", refused)
    visit = shop.analyzer.visits.open
    visit.title = "Second wares"  # read otherwise in a later picture
    shop.analyzer._remember(visit)
    assert not visit.checks.earlier and visit.checks.earlier_of is None and visit.checks.asked is None
    shop.analyzer.close()
