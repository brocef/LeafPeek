"""`leafpeek price` (the scrolled-item price item: spec decision 7, criterion 9), on a temporary data folder whose Market
Analyzer database holds invented listings at the request's prices. Every seller here is made up."""

from __future__ import annotations

import sqlite3
import threading
import time
from collections import Counter

import pytest

from leafpeek import cli
from leafpeek.plugins.market_analyzer.store import Store
from leafpeek.plugins.market_analyzer.visits import Row, Sale, Visit
from test_market_analyzer import CHOICES, choose, folder_state, hot_journal

PRICES = {"Overall Armor LUK Scroll: Greater": 49_000, "Overall Armor LUK Scroll: Intermediate": 675_700, "Overall Armor LUK Scroll: Lesser": 70_000,
          "Overall Armor DEX Scroll: Greater": 27_000, "Overall Armor DEX Scroll: Intermediate": 420_000, "Overall Armor DEX Scroll: Lesser": 65_000,
          "Blue Avenger": 12_000}
ASK = ["price", "Blue Avenger", "--stats", "LUK+10", "DEX+3", "--asking", "3999999"]


def _store(folder, prices=PRICES, days_ago=0):
    """Three shops each listing every item at its price, so that both the listed value and the clean price give it."""
    path = folder / "plugin-data" / "market_analyzer" / "scans.sqlite3"
    path.parent.mkdir(parents=True)
    store = Store(path)
    now = time.time() - days_ago * 86_400
    for seller in ("Shop A", "Shop B", "Shop C"):
        rows = Counter({Row(name, None, "Equip" if name == "Blue Avenger" else "Use", price, 1, 1, False): 1 for name, price in prices.items()})
        store.write(Visit(seller, "t", None, None, None, now - 60, now - 60, rows), True, [], {})
    store.close()
    return path


def run(capsys, *argv):
    code = cli.main(list(argv))
    return code, capsys.readouterr().out


def test_the_blue_avenger_from_the_scans(tmp_path, capsys):
    path = _store(tmp_path)
    before = folder_state(path.parent)
    code, out = run(capsys, *ASK, "--data", str(tmp_path))
    assert code == 0
    lines = out.splitlines()
    assert lines[0] == "Blue Avenger (F): 10 slots; standard DEX 6, MaxMP 5, Weapon Def. 83"
    assert lines[1] == "Wanted from scrolls, from a clean one of standard stats: LUK +10, DEX +3"
    assert lines[2] == "Prices, from the Market Analyzer's scans of the last 7 days:"
    assert "  Blue Avenger (clean)                          12,000  lowest quarter of 3 shops" in lines
    assert "  Overall Armor LUK Scroll: Greater             49,000  listed by 3 shops" in lines
    assert "  Overall Armor LUK Scroll: Chaos           no price seen (not counted)" in lines
    assert "Cost to make from a clean one of standard stats: 2.16M (2,162,633)" in lines
    assert "First scroll to use: Overall Armor LUK Scroll: Greater" in lines
    assert "Asking 3,999,999: 85% more than making one: a bad deal." in lines
    assert "If clean stats vary as assumed (up to 1 DEX either way), from a lucky to an unlucky clean one: 1.23M to 3.57M" in lines
    assert "(1,230,000 to 3,572,119)" in lines
    assert folder_state(path.parent) == before


def test_a_missing_scroll_price_is_listed_and_no_cost_given(tmp_path, capsys):
    path = _store(tmp_path, {k: p for k, p in PRICES.items() if k != "Overall Armor DEX Scroll: Lesser"})
    before = folder_state(path.parent)
    code, out = run(capsys, *ASK, "--data", str(tmp_path))
    assert code == 1 and "No price seen yet for:\n  Overall Armor DEX Scroll: Lesser\n" in out and "Cost to make" not in out
    assert folder_state(path.parent) == before


@pytest.mark.parametrize("days, code", [("14", 0), ("7", 1)])
def test_the_days_hold_for_the_scrolls_as_for_the_clean_piece(tmp_path, capsys, days, code):
    """Everything was seen 10 days ago."""
    _store(tmp_path, days_ago=10)
    found, out = run(capsys, *ASK, "--data", str(tmp_path), "--days", days)
    assert found == code and ("2.16M (2,162,633)" in out) == (code == 0)


LESSER = "Overall Armor DEX Scroll: Lesser"


def _bought(path, each=5):
    """What buyers paid for a scroll: 10 sales noticed in one shop, and a sold row in each of three others."""
    store, now = Store(path), time.time()
    for n in range(10):
        store.write(Visit("Shop S", "t", None, None, None, now - 50 + n, now - 50 + n, Counter()), True, [Sale(LESSER, None, "Use", each, 1)], {})
    for seller in ("Shop T", "Shop U", "Shop V"):
        store.write(Visit(seller, "t", None, None, None, now - 40, now - 40, Counter({Row(LESSER, None, "Use", each, 1, 0, True): 1})), True, [], {})
    store.close()


@pytest.mark.parametrize("shown, against", CHOICES)
def test_what_buyers_paid_for_a_scroll_changes_nothing(tmp_path, capsys, monkeypatch, shown, against):
    """One buys from the rows for sale (the two market values' item, criterion 9)."""
    choose(monkeypatch, shown, against)
    path = _store(tmp_path)
    before = run(capsys, *ASK, "--data", str(tmp_path))
    _bought(path)
    assert run(capsys, *ASK, "--data", str(tmp_path)) == before and "2.16M (2,162,633)" in before[1]


@pytest.mark.parametrize("shown, against", CHOICES)
def test_a_scroll_seen_sold_and_never_for_sale_has_no_price(tmp_path, capsys, monkeypatch, shown, against):
    choose(monkeypatch, shown, against)
    _bought(_store(tmp_path, {k: p for k, p in PRICES.items() if k != LESSER}))
    code, out = run(capsys, *ASK, "--data", str(tmp_path))
    assert code == 1 and f"No price seen yet for:\n  {LESSER}\n" in out and "Cost to make" not in out


def test_a_target_only_an_unpriced_chaos_scroll_reaches_asks_for_its_price(tmp_path, capsys):
    """LUK +4 in one slot: only the Chaos scroll (+4) gives it, and its price has not been seen."""
    _store(tmp_path)
    code, out = run(capsys, "price", "Blue Avenger", "--stats", "LUK+4", "--slots-left", "9", "--data", str(tmp_path))
    assert code == 1 and "No price seen yet for:\n  Overall Armor LUK Scroll: Chaos\n" in out
    assert "can't be made" not in out and "Cost to make" not in out and "(not counted)" not in out.split("Overall Armor LUK Scroll: Chaos")[1].splitlines()[0]


def test_an_unknown_stat_lists_the_stat_names(tmp_path, capsys):
    path = _store(tmp_path)
    before = folder_state(path.parent)
    code, out = run(capsys, "price", "Blue Avenger", "--stats", "FOO+1", "--data", str(tmp_path))
    assert code == 2 and "unknown stat 'FOO+1'" in out and "Weapon Def." in out and "WATT (Weapon Attack)" in out
    assert folder_state(path.parent) == before


def test_stat_names_in_any_case_without_spaces_or_dots_and_short_forms(tmp_path, capsys):
    _store(tmp_path)
    one = run(capsys, "price", "blue avenger", "--stats", "luk+10", "Dex+3", "--data", str(tmp_path))
    assert one[0] == 0 and "Cost to make from a clean one of standard stats: 2.16M (2,162,633)" in one[1] and "Asking" not in one[1]
    from leafpeek.tools.price import stat_name
    assert [stat_name(t) for t in ("WeaponDef", "weapon def.", "WDEF", "matt", "Critical Rate", "AVOID")] == [
        "Weapon Def.", "Weapon Def.", "Weapon Def.", "Magic Attack", "Critical Rate", "Evasion"]


def test_a_name_several_differing_items_share_needs_an_id(tmp_path, capsys):
    _store(tmp_path)
    code, out = run(capsys, "price", "Blue Moon", "--stats", "Evasion+4", "--data", str(tmp_path))
    assert code == 2 and "1032011" in out and "1041078" in out and "--id" in out
    code, out = run(capsys, "price", "Blue Moon", "--id", "1032011", "--stats", "Evasion+4", "--data", str(tmp_path))
    # the ID says which item is meant, but not which the shops' listings of the name are (the shared-name item)
    assert code == 1 and "It can't be priced, since several items share its name." in out
    assert "Cost to make" not in out and "No price seen yet" not in out


def test_the_folder_is_unchanged_while_leafpeek_holds_the_database_with_a_visit_open(tmp_path, capsys):
    path = _store(tmp_path)
    running = Store(path)
    now = time.time()
    visit = Visit("Shop D", "t", None, None, None, now, now, Counter({Row("Blue Avenger", None, "Equip", 11_000, 1, 1, False): 1}))
    writer = threading.Thread(target=running.write, args=(visit, False, [], {}))
    writer.start()
    writer.join()
    before = folder_state(path.parent)
    code, out = run(capsys, *ASK, "--data", str(tmp_path))
    assert code == 0 and folder_state(path.parent) == before
    assert running._db.execute("select finished from visits where seller = 'Shop D'").fetchone() == (0,)
    running.close()


def test_no_database_and_a_missing_data_folder(tmp_path, capsys, monkeypatch):
    code, out = run(capsys, *ASK, "--data", str(tmp_path))
    assert code == 2 and "No database" in out and list(tmp_path.iterdir()) == []
    missing = tmp_path / "nowhere"
    monkeypatch.setenv("LEAFPEEK_DATA", str(missing))
    code, out = run(capsys, *ASK)
    assert code == 2 and "No database" in out and not missing.exists()


def test_an_older_database_without_the_own_column_is_read(tmp_path, capsys):
    path = _store(tmp_path)
    db = sqlite3.connect(path)
    db.executescript("""create table v2 as select id, seller, server, channel, map, title, started, seen, finished from visits;
                        drop table visits; alter table v2 rename to visits;""")
    db.commit()
    db.close()
    before = folder_state(path.parent)
    code, out = run(capsys, *ASK, "--data", str(tmp_path))
    assert code == 0 and "2.16M (2,162,633)" in out and folder_state(path.parent) == before


def test_a_database_left_with_a_journal_gives_a_plain_message(tmp_path, capsys):
    copy = hot_journal(tmp_path)
    data = tmp_path / "data"
    (data / "plugin-data" / "market_analyzer").mkdir(parents=True)
    for name in ("scans.sqlite3", "scans.sqlite3-journal"):
        (data / "plugin-data" / "market_analyzer" / name).write_bytes((copy.parent / name).read_bytes())
    folder = data / "plugin-data" / "market_analyzer"
    before = folder_state(folder)
    code, out = run(capsys, *ASK, "--data", str(data))
    assert code == 2 and "needs LeafPeek to open it once after a crash" in out and "Traceback" not in out
    assert folder_state(folder) == before


def test_a_database_in_wal_mode_is_not_opened(tmp_path, capsys):
    path = _store(tmp_path)
    db = sqlite3.connect(path)
    db.execute("pragma journal_mode = wal")
    db.close()
    for companion in ("-wal", "-shm"):
        (path.parent / f"scans.sqlite3{companion}").unlink(missing_ok=True)
    before = folder_state(path.parent)
    code, out = run(capsys, *ASK, "--data", str(tmp_path))
    assert code == 2 and "(WAL)" in out and folder_state(path.parent) == before and list(before) == ["scans.sqlite3"]


@pytest.mark.parametrize("argv, wanted", [(["--slots-left", "11"], "--slots-left must be from 0 to 10"), (["--id", "42"], "no equipment has the ID 42"),
                                          (["--id", "1032011"], "the ID 1032011 is Blue Moon, not Blue Avenger"),
                                          (["--good", "10", "--bad", "10"], "--good (10) must be below --bad (10)"),
                                          (["--good", "20", "--bad", "-5"], "--good (20) must be below --bad (-5)")])
def test_arguments_it_cannot_use(tmp_path, capsys, argv, wanted):
    _store(tmp_path)
    code, out = run(capsys, *ASK, "--data", str(tmp_path), *argv)
    assert code == 2 and wanted in out


@pytest.mark.parametrize("error, wanted", [(sqlite3.OperationalError("unable to open database file"), "could not be read: unable to open database file"),
                                           (PermissionError(13, "Permission denied"), "could not be read: [Errno 13] Permission denied")])
def test_a_database_it_may_not_open_gives_a_plain_message(tmp_path, capsys, monkeypatch, error, wanted):
    _store(tmp_path)

    def refuse(cls, path):
        raise error

    monkeypatch.setattr(Store, "read_only", classmethod(refuse))
    code, out = run(capsys, *ASK, "--data", str(tmp_path))
    assert code == 2 and wanted in out and "Traceback" not in out
