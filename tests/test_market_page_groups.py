"""Equipment on the Market Analyzer's web page, by price group: the item list has each piece as its clean, average one, and in an item's details the
player sets another (work item 2026-12-19-market-analyzer-record-the-price-of-a-piece-of-equipment-only-after-its-stats-and-upgrade-slots-were-read,
part 1b; the criteria are its spec's). Every seller and title here is invented, never a real player's."""

from __future__ import annotations

import json
import random
from collections import Counter
from dataclasses import replace

import pytest

from leafpeek.builtin.player_shop import SCROLL_END
from leafpeek.host import ui_parts as host_checks
from leafpeek.host.plugins import MOST_IDS, Drawing
from leafpeek.plugin import Row as PanelRow
from leafpeek.plugin import Text, actions_of, shape_message
from leafpeek.plugins.market_analyzer import groups, main, prices
from leafpeek.plugins.market_analyzer import page as paging
from leafpeek.plugins.market_analyzer.page import KEPT, Page
from leafpeek.plugins.market_analyzer.store import Store
from leafpeek.tables import equipment, items
from on_overlay import on_display
from test_market_analyzer import row
from test_market_checks import END, ME, TOP, Play, Shop
from test_market_groups import AVENGER, COSMETIC, GLOVES, HAT, NOW, UNCHECKED, asks, check, group, kit, over, visit, went
from test_market_groups import for_sale as market
from test_market_groups import market as seen_sold
from test_market_page import Clock, _tables, drawn, items_of, of, on_sale, open_shop

DAY = prices.DAY
NONE_CHECKED = {"text": "–", "note": "none checked: hover one"}
CLEAN_HAT = "DEX 5, Accuracy 5, 7 enhancements left"


def page_of(store, now=NOW):
    return Page(store, Clock(now * DAY))


def line_of(page, name):
    """The cells of an item's row in the list, by column."""
    table = items_of(drawn(page))
    return next(dict(zip(table["columns"], r["cells"])) for r in table["rows"] if r["cells"][0]["text"] == name)


def as_equipment(store):
    """Cosmetic pieces with the category that the reader gives them."""
    store._db.execute("update listings set category = 'Equip' where name = ?", (COSMETIC,))


class Details:
    """An item in full, by its tables' titles or first columns."""

    def __init__(self, parts):
        self.parts, tables = parts, [p for p in parts if p["type"] == "table"]
        self.tables = {t["columns"][0] if t.get("title") is None else t["title"].split(",")[0].split(":")[0]: t for t in tables}
        self.figures = next(dict(zip(t["columns"], t["rows"][0]["cells"])) for t in tables if "Highest now" in t["columns"])
        self.by_stats = next(t for t in tables if (t.get("title") or "").startswith("Prices by stats"))
        self.numbers = next(t for t in tables if (t.get("title") or "").startswith("Or change one number"))
        self.listed = next(t for t in tables if (t.get("title") or "").startswith("Listed now"))
        self.sold = next(t for t in tables if (t.get("title") or "").startswith("Sold in"))
        self.unchecked = next(t for t in tables if (t.get("title") or "").startswith("Not checked"))
        self.chart = next(p for p in parts if p["type"] == "chart")
        self.line = next(p for p in parts if p["type"] == "row")

    @property
    def shown(self):
        return self.figures["Shown"]

    def rows(self, which):
        table = getattr(self, which)
        return [dict(zip(table["columns"], r["cells"])) for r in table["rows"]]

    def words(self):
        return " ".join(piece.get("text", piece.get("button", "")) for piece in self.line["pieces"])

    def button(self, text):
        """The cell with that button."""
        return next(c for t in (self.by_stats, self.numbers) for r in t["rows"] for c in r["cells"] if isinstance(c, dict) and c.get("button", {}).get("text") == text)


def under(parts, id):
    """What stands under the row with that id."""
    return next(r["detail"] for t in _tables(parts) for r in t["rows"] if r.get("id") == id)


def full(page, *given, id=None):
    """The item searched, or the one opened under a row."""
    parts = drawn(page, *given)
    return Details(parts[4]["parts"] if id is None else under(parts, id))


def newest(page):
    """The rows of "Newest listings": the price, whether it is sold, and what stands below the name."""
    table = next(t for t in of("table", drawn(page)) if t.get("id") == "newest")
    return [(r["cells"][1]["price"], r["cells"][2].get("text") == "SOLD", r["cells"][0].get("note")) for r in table["rows"]]


def press(page, id, *given):
    actions_of(page.parts(*given))["click"][id]()


def set_(page, text, *given, id=None):
    """Clicks the button with that text in the details."""
    press(page, full(page, *given, id=id).button(text)["button"]["id"], *given)


def show(page, full_name, *given, id=None):
    """Clicks "Show" beside the group with that name."""
    line = next(r for r in full(page, *given, id=id).rows("by_stats") if full_name in (r["Stats"]["text"], r["Stats"].get("note")))
    press(page, line[""]["button"]["id"], *given)


# The list (section 7's first table)

def test_the_list_has_equipment_as_its_clean_average_piece():
    """Criterion 11: a name with a value, with 2 prices, with 1 and with none. Dearer pieces with other stats, and rows not checked, are in none of them."""
    store = Store(":memory:")
    for n, day in enumerate((28, 25, 20)):
        visit(store, f"Shop {n}", day, asks(15_000 + 1000 * n, HAT), asks(9_000_000, HAT, DEX=1), went(14_000 + n, HAT), asks(1, HAT, **UNCHECKED))
    visit(store, "Shop 3", 28.5, asks(17_000, HAT), asks(17_500, HAT))
    visit(store, "Shop 4", 39.5, asks(320_000, GLOVES), went(120_000, GLOVES))
    visit(store, "Shop 5", 39.6, asks(410_000, GLOVES))
    visit(store, "Shop 6", 39.7, asks(700, AVENGER, **UNCHECKED), went(600, AVENGER, **UNCHECKED), asks(5_000, "Bazlud", left=0, Weapon_Attack=9))
    page = page_of(store)
    hat = line_of(page, HAT)
    assert hat["Item"]["note"] == "Equip · clean, average"
    assert hat["Sold"] == {"price": 14_001, "note": "3 pieces, 3 shops, newest 12 days ago"} and hat["Listed"] == {"price": 16_500, "note": "5 pieces, 4 shops, newest 11 days ago"}
    assert hat["Lowest now"] == {"price": 15_000, "note": "seen 11 days ago"} and hat["7 days"] == {"text": "–"}
    gloves = line_of(page, GLOVES)
    assert gloves["Sold"] == {"text": "–", "note": "1 shop sold 120K"} and gloves["Listed"] == {"text": "–", "note": "2 shops list 320K to 410K"}
    assert gloves["Lowest now"] == {"price": 320_000}
    for name in (AVENGER, "Bazlud"):
        line = line_of(page, name)
        assert line["Sold"] == line["Listed"] == NONE_CHECKED and line["Lowest now"] == line["7 days"] == {"text": "–"}, name


def test_a_few_prices_in_the_list_say_how_old_they_are_from_one_day_on():
    """The row's own "Last seen" is of any piece of the name."""
    store = Store(":memory:")
    visit(store, "Shop 0", 28, asks(320_000, GLOVES))
    visit(store, "Shop 1", 39.9, asks(5, GLOVES, **UNCHECKED))
    line = line_of(page_of(store), GLOVES)
    assert line["Listed"]["note"] == "1 shop lists 320K, newest 11 days ago" and line["Last seen"]["time"] == 39.9 * DAY + 3600
    assert line["Sold"] == {"text": "–", "note": "no sold one checked"}  # one was checked, so "none checked" would be wrong


def test_the_lowest_price_has_its_own_age_from_one_day_on():
    """"Lowest now" of 29 days ago stood beside "newest today", which was another shop's."""
    store = Store(":memory:")
    visit(store, "Shop 0", 10.5, asks(1_000, HAT))
    for n in range(3):
        visit(store, f"Shop {n + 1}", 39.9, asks(9_000 + n, HAT))
    page = page_of(store)
    line = line_of(page, HAT)
    assert line["Listed"]["note"] == "4 pieces, 4 shops, newest today" and line["Lowest now"] == {"price": 1_000, "note": "seen 29 days ago"}
    page.search(HAT)
    assert full(page).figures["Lowest now"] == line["Lowest now"]
    visit(store, "Shop 4", 39.9, asks(1_000, HAT))  # asked in two shops: the newer one says how old it is
    assert full(page).figures["Lowest now"] == {"price": 1_000}


def test_a_line_below_the_list_says_how_many_days_its_prices_are_of():
    page = page_of(market())
    said = lambda: [p["pieces"][0]["text"] for p in drawn(page)[4]["parts"][-1:] if p["type"] == "row"]  # noqa: E731
    assert said() == ["“Sold”, “Listed” and “Lowest now” are of the last 7 days, and of the last 30 days for equipment that takes scrolls."]
    page = page_of(Store(":memory:"))
    assert said() == []  # with no list there is nothing to say


def test_the_seven_days_take_the_checked_pieces_of_these_days_from_every_visit():
    store = Store(":memory:")
    for day, price in ((20, 9_000), (34, 1_000), (36, 1_200), (39.5, 1_500)):
        visit(store, "Shop 0", day, asks(price, GLOVES), asks(5, GLOVES, **UNCHECKED), asks(77_000, GLOVES, Critical_Rate=1))
    assert line_of(page_of(store), GLOVES)["7 days"] == {"text": "The middle price of each day", "spark": [1_000, 1_200, 1_500], "note": "↑ 50%"}


def test_an_item_that_needs_no_hover_and_a_cosmetic_piece_are_priced_by_their_name():
    """Criteria 9 and 11."""
    store = Store(":memory:")
    for n in range(3):
        visit(store, f"Shop {n}", 39, asks(1_000 + n, COSMETIC, **UNCHECKED), went(900, COSMETIC, **UNCHECKED), asks(50, "Opal", **UNCHECKED))
    as_equipment(store)
    page = page_of(store)
    hat, opal = line_of(page, COSMETIC), line_of(page, "Opal")
    assert hat["Item"]["note"] == "Equip" and opal["Item"]["note"] == "Etc"
    assert hat["Sold"] == {"price": 900, "note": "seen sold 3 times"} and hat["Listed"] == {"price": 1_001, "note": "seen listed 3 times"} and opal["Listed"]["price"] == 50
    page.search(COSMETIC)
    parts = json.dumps(drawn(page)[4], ensure_ascii=False)
    assert "Average sold" in parts and "The last 7 days" in parts and "Stats" not in parts and "mix" not in parts and "+0" not in parts
    assert '"+11%"' in parts  # its percent


def test_the_search_uses_the_same_figures():
    page = page_of(market())
    before = line_of(page, HAT)
    page.search("crusader h")
    assert full(page).figures["Listed"] == before["Listed"]
    page.search("a")
    assert line_of(page, HAT) == before


# An item in full

def test_an_item_opens_on_its_clean_average_piece():
    page = page_of(market())
    page.search(HAT)
    found = full(page)
    assert found.shown == {"text": "clean, average", "note": CLEAN_HAT}
    assert list(found.figures) == ["Item", "Shown", "Sold", "Listed", "Your last price", "Lowest now", "Highest now", "Checked"]
    assert found.figures["Listed"] == {"price": 15_000, "note": "3 pieces, 3 shops, newest 3 days ago"} and found.figures["Sold"] == {"text": "–", "note": "no sold one checked"}
    assert (found.figures["Lowest now"], found.figures["Highest now"], found.figures["Checked"]) == ({"price": 14_000, "note": "seen 3 days ago"}, {"price": 16_000}, "3 pieces, 3 shops")
    assert "30 days" in found.parts[0]["title"] and found.sold["title"].startswith("Sold in the last 30 days")
    said = json.dumps(found.parts)
    assert not any(gone in said for gone in ("Seen sold", "Seen listed", "Average sold", "Average listed", "mix clean and scrolled", "depends on its stats"))
    assert [r["Seller"]["text"] for r in found.rows("listed")] == ["Clean 0", "Clean 1", "Clean 2"] and [r["Against sold"] for r in found.rows("listed")] == ["–"] * 3
    assert not any("button" in piece for piece in found.line["pieces"])  # nothing to go back to


def test_the_chart_s_two_values_say_that_they_are_of_30_days():
    """The chart's own points are of 7. An item that needs no hover has values of the same 7 days."""
    store = Store(":memory:")
    for n in range(3):
        visit(store, f"Shop {n}", 20, went(5_000, HAT), asks(7_000, HAT))
    visit(store, "Shop 3", 39, asks(9_000, HAT))
    page = page_of(store)
    page.search(HAT)
    assert [(one["name"], one["value"]) for one in full(page).chart["references"]] == [
        ("Highest 9.00K", 9_000), ("Sold, 30 days 5.00K", 5_000), ("Listed, 30 days 7.00K", 7_000), ("Lowest 9.00K", 9_000)]


def test_the_prices_by_stats_name_every_group_that_was_seen():
    page = page_of(market())
    page.search(HAT)
    rows = full(page).rows("by_stats")
    assert [r["Stats"] for r in rows] == [{"text": "clean, average", "note": CLEAN_HAT}, *({"text": f"DEX {n}, Accuracy 5, 7 enhancements left"} for n in (6, 7, 8))]
    assert [r["Listed"] for r in rows] == [{"price": 15_000, "note": "3 pieces, 3 shops, newest 3 days ago"}, {"text": "–", "note": "2 shops list 320K to 410K, newest 2 days ago"},
                                           {"price": 1_000_000, "note": "3 pieces, 3 shops, newest 12 days ago"}, {"price": 2_000_000, "note": "3 pieces, 3 shops, newest 4 days ago"}]
    assert rows[3]["Sold"] == {"price": 1_900_000, "note": "3 pieces, 3 shops, newest 4 days ago"} and rows[1]["Sold"] == {"text": "–", "note": "no sold one checked"}
    assert [r["Last seen"]["time"] for r in rows] == [pytest.approx((NOW - ago) * DAY + 3600) for ago in (3.1, 2.1, 12.1, 4.1)]
    assert [r[""].get("text") or r[""]["button"]["text"] for r in rows] == ["shown", "Show", "Show", "Show"]


def test_show_a_number_and_what_is_left_change_all_that_stands_there():
    """Criterion 11."""
    store = market()
    visit(store, "Own hat", NOW - 1.1, asks(5_000, HAT, left=0), went(4_000, HAT, left=0), asks(88, HAT, **UNCHECKED))
    page = page_of(store)
    page.search(HAT)
    show(page, "DEX 7, Accuracy 5, 7 enhancements left")
    dear = full(page)
    assert dear.shown == {"text": "DEX 7, Accuracy 5, 7 enhancements left"} and dear.figures["Listed"]["price"] == 1_000_000 and dear.figures["Lowest now"] == {"price": 900_000, "note": "seen 12 days ago"}
    assert {r["Seller"]["text"] for r in dear.rows("listed")} == {"Dear 0", "Dear 1", "Dear 2"} and dear.rows("sold") == []
    assert dear.chart["series"][0]["points"] == []  # 12 days ago: the chart keeps its three spans of a week at most
    set_(page, "DEX 8")
    both = full(page)
    assert both.shown["text"].startswith("DEX 8") and both.figures["Sold"]["price"] == 1_900_000 and len(both.chart["series"][0]["points"]) == len(both.chart["series"][1]["points"]) == 3
    assert both.listed["columns"][3] == "Against sold" and {r["Against sold"]["text"] for r in both.rows("listed")} == {"+5%"} and len(both.rows("sold")) == 3
    press(page, next(p["id"] for p in both.line["pieces"] if p.get("button") == "Back to clean, average"))
    assert full(page).shown["text"] == "clean, average"
    set_(page, "0 left")
    none_left = full(page)
    assert none_left.shown == {"text": "DEX 5, Accuracy 5, 0 enhancements left"} and none_left.figures["Checked"] == "2 pieces, 1 shop"
    assert none_left.figures["Sold"] == {"text": "–", "note": "1 shop sold 4.00K, newest 1 day ago"} and none_left.figures["Lowest now"] == {"price": 5_000, "note": "seen 1 day ago"}
    assert [r["Price, each"]["price"] for r in none_left.rows("unchecked")] == [88]


def test_the_price_below_a_button_is_the_one_it_leads_to():
    """Criterion 11, for every button from every piece that can be reached."""
    store = market()
    visit(store, "Other", NOW - 0.5, asks(77_000, HAT, left=3, Accuracy=1), went(66_000, HAT, left=3), asks(55_000, HAT, DEX=-1))
    page = page_of(store)
    page.search(HAT)
    waiting, seen, words = [None], set(), Counter()
    while waiting:
        to = waiting.pop()
        page.set_to(HAT, to)
        for cells in [r["cells"] for r in full(page).numbers["rows"]]:
            for cell in cells:
                if isinstance(cell, dict) and "button" in cell:
                    page.set_to(HAT, to)
                    press(page, cell["button"]["id"])
                    there, note = full(page), cell["note"]
                    figures = there.figures["Sold"], there.figures["Listed"]
                    if "price" in figures[0] or "price" in figures[1]:
                        value = next(f for f in figures if "price" in f)
                        assert note.startswith(f"{'sold' if value is figures[0] else 'listed'} {paging._short(value['price'])}")
                    else:
                        assert note in [f["note"] for f in figures] and (note == NONE_CHECKED["note"]) is (there.figures["Checked"] == "–")
                    words[note.split()[0]] += 1
                    at = page.chosen.get(HAT)
                    assert cell["button"]["text"].split()[-1] == "left" or cell["button"]["text"].replace("Critical ", "") in there.shown["text"] + there.shown.get("note", "")
                    if at not in seen:
                        seen.add(at)
                        waiting.append(at)
    assert len(seen) >= 20 and all(words[first] for first in ("listed", "sold", "1", "2", "none"))


def test_a_piece_that_nobody_checked_has_dashes_and_no_mixed_price():
    """Criterion 11."""
    store = market()
    visit(store, "Other", NOW - 0.5, asks(77_000, HAT, Accuracy=1), asks(5, HAT, **UNCHECKED))
    page = page_of(store)
    page.search(HAT)
    set_(page, "DEX 6")
    set_(page, "Accuracy 6")
    found = full(page)
    assert found.shown["text"] == "DEX 6, Accuracy 6, 7 enhancements left"
    assert found.words().startswith("No price of a piece with DEX 6, Accuracy 6 and 7 enhancements left was checked in the last 30 days.")
    assert found.figures["Sold"] == found.figures["Listed"] == NONE_CHECKED and [found.figures[c] for c in ("Lowest now", "Highest now")] == [{"text": "–"}] * 2
    assert found.figures["Checked"] == "–" and found.rows("listed") == found.rows("sold") == [] and found.chart["series"][0]["points"] == found.chart["series"][1]["points"] == []
    assert "references" not in found.chart
    assert [r["Stats"]["text"] for r in found.rows("by_stats")][:3] == ["clean, average", "DEX 5, Accuracy 6, 7 enhancements left", "DEX 6, Accuracy 5, 7 enhancements left"]
    assert next(r for r in found.rows("by_stats") if r[""].get("text") == "shown")["Stats"]["text"] == found.shown["text"]  # it has its line all the same


def test_an_item_of_which_nothing_was_checked_opens_all_the_same():
    store = Store(":memory:")
    visit(store, "Shop 0", 39, asks(700, HAT, **UNCHECKED), went(600, HAT, **UNCHECKED))
    page = page_of(store)
    page.search(HAT)
    found = full(page)
    assert found.shown["text"] == "clean, average" and found.words().startswith("No price of a piece with DEX 5, Accuracy 5 and 7 enhancements left was checked")
    assert [r["Stats"]["text"] for r in found.rows("by_stats")] == ["clean, average"] and [r["Shown"] for r in found.rows("numbers")] == ["5", "5", "7"]
    assert all(r["Lower"] == r["Higher"] == "–" for r in found.rows("numbers"))
    assert found.unchecked["title"] == "Not checked: 2 rows that count for no price, 600 to 700"


def test_a_shield_s_neighbours_stand_beside_each_other():
    """Criterion 11."""
    store = Store(":memory:")
    for n, more in enumerate((4, 0, 1)):
        visit(store, f"Shop {n}", 39, asks(1_000 + n, "Skull Shield", Weapon_Def_=more))
    page = page_of(store)
    page.search("Skull Shield")
    assert [r["Stats"].get("note") or r["Stats"]["text"] for r in full(page).rows("by_stats")] == [f"Weapon Def. {n}, 7 enhancements left" for n in (150, 151, 154)]
    assert [(r["Stat"], r["Average piece"], r["Shown"], r["Lower"]) for r in full(page).rows("numbers")] == [("Weapon Def.", "150", "150", "–"), ("Enhancements left", "7", "7", "–")]
    assert full(page).rows("numbers")[0]["Higher"]["button"]["text"] == "Weapon Def. 151"


def test_a_stat_that_only_a_checked_piece_has_can_be_set():
    store = Store(":memory:")
    visit(store, "Shop 0", 39, asks(1_000, GLOVES), asks(2_000, GLOVES, STR=2))
    page = page_of(store)
    page.search(GLOVES)
    assert [(r["Stat"], r["Average piece"], r["Shown"]) for r in full(page).rows("numbers")] == [("STR", "0", "0"), ("Critical Rate", "1", "1"), ("Enhancements left", "5", "5")]
    set_(page, "STR 2")
    assert full(page).shown["text"] == "STR 2, Critical Rate 1, 5 enhancements left" and full(page).button("STR 0")["note"] == "1 shop lists 1.00K"


def many_groups(count=20):
    """A hat of which so many groups were seen, one each hour, the newest the last."""
    store, made = Store(":memory:"), []
    for n in range(count):
        more = {"DEX": n % 5 - 1, "Accuracy": n // 5 - 1, "STR": 1}
        visit(store, f"Shop {n}", 38 + n / 24, asks(1_000 + n, HAT, **more))
        made.append(group(HAT, **more))
    return store, made


def test_of_many_groups_ten_have_a_line_the_clean_average_one_and_the_one_shown_among_them():
    """Criterion 11."""
    store, made = many_groups()
    page = page_of(store)
    page.search(HAT)
    page.set_to(HAT, made[0])  # the one seen longest ago
    found = full(page)
    names = [r["Stats"].get("note") or r["Stats"]["text"] for r in found.rows("by_stats")]
    assert names[0] == CLEAN_HAT and set(names[1:]) == {groups.full(one) for one in [made[0], *made[-8:]]}
    assert found.by_stats["title"] == "Prices by stats, the last 30 days: 10 of 21"
    assert names[1:] == [groups.full(one) for one in sorted([made[0], *made[-8:]], key=groups.order)]


def test_fewer_lines_keep_the_same_first_ones():
    store, made = many_groups()
    page = page_of(store)
    page.search(HAT)
    page.set_to(HAT, made[0])
    section = page.parts()[4]
    for most in (5, 3):
        table = next(p.message() for p in paging._cut(section, (most, most)).parts if getattr(p, "title", "") and p.title.startswith("Prices by stats"))
        assert {r["cells"][0].get("note") or r["cells"][0]["text"] for r in table["rows"]} == {CLEAN_HAT, *(groups.full(one) for one in [made[0], *made[2 - most:]])}
        assert table["title"].endswith(f": {most} of 21")


def test_one_piece_in_three_visits_beside_two_unchecked_rows():
    """Criterion 11."""
    store = Store(":memory:")
    for day in (37, 38, 39):
        visit(store, "Shop 0", day, asks(66_000, GLOVES), asks(4_000, GLOVES, **UNCHECKED), asks(300, GLOVES, **UNCHECKED))
    page = page_of(store)
    page.search(GLOVES)
    found = full(page)
    assert found.figures["Checked"] == "1 piece, 1 shop" and found.figures["Listed"] == {"text": "–", "note": "1 shop lists 66.0K"}
    assert found.unchecked["title"] == "Not checked: 2 rows that count for no price, 300 to 4.00K"
    assert [(r["Seller"]["text"], r["Price, each"]["price"], r["For sale or sold"]) for r in found.rows("unchecked")] == [("Shop 0", 300, "for sale"), ("Shop 0", 4_000, "for sale")]
    assert len(found.chart["series"][0]["points"]) == 3  # its history has each visit


def test_the_rows_not_checked_are_the_five_cheapest_and_their_number_is_of_all():
    store = Store(":memory:")
    for n in range(7):
        visit(store, f"Shop {n}", 39, (went if n == 1 else asks)(1_000 + n, GLOVES, **UNCHECKED), *[asks(1_006, GLOVES, **UNCHECKED)] * (n == 6))
    page = page_of(store)
    page.search(GLOVES)
    found = full(page)
    assert found.unchecked["title"] == "Not checked: 8 rows that count for no price, 1.00K to 1.01K, the 5 cheapest"
    assert [r["Price, each"]["price"] for r in found.rows("unchecked")] == [1_000, 1_001, 1_002, 1_003, 1_004]
    assert [c if isinstance(c, str) else c["text"] for c in (r["For sale or sold"] for r in found.rows("unchecked"))] == ["for sale", "SOLD", "for sale", "for sale", "for sale"]
    store = Store(":memory:")
    visit(store, "Shop 0", 39, asks(1_000, GLOVES), *[asks(500, GLOVES, **UNCHECKED)] * 3)
    page = page_of(store)
    page.search(GLOVES)
    assert full(page).rows("unchecked")[0]["For sale or sold"] == {"text": "for sale", "note": "3 rows"}
    assert full(page).unchecked["title"] == "Not checked: 3 rows that count for no price, 500"


def test_with_every_row_checked_the_last_table_says_so():
    store = Store(":memory:")
    visit(store, "Shop 0", 39, asks(1_000, GLOVES))
    page = page_of(store)
    page.search(GLOVES)
    assert full(page).unchecked == {"type": "table", "title": "Not checked", "columns": ["Seller", "Price, each", "For sale or sold", "Where", "Seen"], "rows": [],
                                    "sort": {"column": 1}, "empty": "No unchecked row in the last 30 days."}


def test_with_no_row_at_all_in_this_time_the_last_table_says_nothing_wrong():
    """It said that every row was checked."""
    store = Store(":memory:")
    visit(store, "Shop 0", 1, asks(5, HAT, **UNCHECKED))
    page = page_of(store)
    page.search(HAT)
    found = full(page).unchecked
    assert (found["title"], found["rows"], found["empty"]) == ("Not checked", [], "No unchecked row in the last 30 days.")


def test_a_row_whose_stats_fit_no_piece_says_so_where_it_counts_for_no_price():
    """In "Not checked", and in "Newest listings", which has what was read of it."""
    store = Store(":memory:")
    visit(store, "Shop 0", 39, asks(700, HAT), asks(800, HAT, **UNCHECKED))
    with store._db:
        store._db.execute("update checks set stats = ?", (json.dumps([["DEX", 9, 3]]),))
    page = page_of(store)
    page.search(HAT)
    assert [r["For sale or sold"] for r in full(page).rows("unchecked")] == [{"text": "for sale", "note": "its stats fit no such piece"}, "for sale"]
    assert newest(page) == [(700, False, "DEX 9 (+3), 7 enhancements left"), (800, False, "not checked")]


def test_every_line_of_an_item_is_in_the_details_of_one_piece_or_not_checked(monkeypatch):
    """In made-up shops: no line is lost, and none stands under two pieces."""
    rnd, seen = random.Random(11), Counter()
    monkeypatch.setattr(paging, "LINES", ((99, 99),))
    monkeypatch.setattr(paging, "UNCHECKED", 99)
    for _ in range(30):
        shop, rows = Shop(), [rnd.choice("AB") for _ in range(rnd.randint(1, 6))]
        for day in range(1, 5):
            rows = [one.lower() if rnd.random() < 0.3 else one for one in rows if one.isupper() or rnd.random() < 0.6] or ["A"]
            shop.come(day, "".join(rows), [k for k in range(1, len(rows) + 1) if rnd.random() < 0.4])
        page, every = page_of(shop.store, 4.5), prices.pieces(shop.store, AVENGER, 0)
        page.search(AVENGER)
        found, listed, sold = full(page), Counter(), Counter()
        unchecked = found.rows("unchecked")
        for one in [line for line in prices.by_group(AVENGER, every) if line]:
            page.set_to(AVENGER, one)
            of_one = full(page)
            listed.update((r["Price, each"]["price"], r["Seen"]["time"], r["Stats"]["text"]) for r in of_one.rows("listed"))
            sold.update((r["Price, each"]["price"], r["Sold"]["time"], r["Stats"]["text"] if isinstance(r["Stats"], dict) else r["Stats"]) for r in of_one.rows("sold"))
        assert listed == Counter((line["each"], line["time"], paging.stats_words(line["check"])) for line in every.listed if line["check"])
        assert sold == Counter((line["each"], line["time"], paging.stats_words(line["check"])) for line in every.sold if line["check"])
        assert len(unchecked) == sum(line["check"] is None for line in [*every.listed, *every.sold])
        seen.update(listed=listed.total(), sold=sold.total(), unchecked=len(unchecked))
    assert min(seen.values()) > 10


# Pieces that are special (section 8, criterion 9)

def test_a_piece_whose_number_of_enhancements_nobody_knows_opens_on_the_one_seen_last():
    store = Store(":memory:")
    visit(store, "Shop 0", 38, asks(1_000, "Old Gladius", left=7), asks(1_100, "Old Gladius", left=7))
    visit(store, "Shop 1", 39, asks(2_000, "Old Gladius", left=3, Weapon_Attack=4))
    page = page_of(store)
    line = line_of(page, "Old Gladius")
    assert line["Item"]["note"] == "Equip" and line["Sold"] == line["Listed"] == {"text": "–", "note": "open it for its stats"} and line["Lowest now"] == {"text": "–"}
    page.search("Old Gladius")
    found = full(page)
    assert found.shown == {"text": "Weapon Attack 14, 3 enhancements left"} and "clean" not in json.dumps(found.parts)
    assert [(r["Average piece"], r["Shown"]) for r in found.rows("numbers")] == [("–", "14"), ("–", "3")]
    show(page, "Weapon Attack 10, 7 enhancements left")
    assert full(page).figures["Checked"] == "2 pieces, 1 shop"
    press(page, next(p["id"] for p in full(page).line["pieces"] if p.get("button") == "Back to the one seen last"))
    assert full(page).shown == found.shown


def test_blue_moon_s_two_items_each_have_their_type_and_their_own_prices():
    store = Store(":memory:")
    visit(store, "Shop 0", 38, asks(1_000, "Blue Moon", kind=104), asks(1_200, "Blue Moon", **UNCHECKED))
    visit(store, "Shop 1", 39, asks(2_000, "Blue Moon", kind=103))
    page = page_of(store)
    assert line_of(page, "Blue Moon")["Listed"] == {"text": "–", "note": "open it for its stats"}
    page.search("Blue Moon")
    found = full(page)
    assert found.shown["note"].startswith("Earrings, ") and found.figures["Lowest now"] == {"price": 2_000}
    kinds = [(r["Stats"]["note"].split(",")[0], r["Listed"]["note"]) for r in found.rows("by_stats")]
    assert sorted(kinds) == [("Earrings", "1 shop lists 2.00K"), ("Top", "1 shop lists 1.00K, newest 1 day ago")]
    assert not any("Several of the game's items" in json.dumps(p) for p in found.parts)  # its Type says which


def test_a_number_of_one_kind_is_no_choice_for_the_other():
    """A top with 3 left says nothing of an earring."""
    store = Store(":memory:")
    visit(store, "Shop 0", 38, asks(1_000, "Blue Moon", kind=104, left=3))
    visit(store, "Shop 1", 39, asks(2_000, "Blue Moon", kind=103))
    page = page_of(store)
    page.search("Blue Moon")
    left = next(r for r in full(page).rows("numbers") if r["Stat"] == "Enhancements left")
    assert left["Lower"] == left["Higher"] == "–"


def test_the_choices_are_the_next_lower_and_the_next_higher_number():
    """Not the lowest and the highest that were seen."""
    store = Store(":memory:")
    visit(store, "Shop 0", 39, *(asks(1_000 + n, HAT, left=n) for n in (0, 2, 5, 7)), *(asks(2_000 + n, HAT, left=4, DEX=n) for n in (-2, -1, 1, 2)))
    page = page_of(store)
    page.search(HAT)
    show(page, "DEX 5, Accuracy 5, 5 enhancements left")
    left = next(r for r in full(page).rows("numbers") if r["Stat"] == "Enhancements left")
    assert (left["Shown"], left["Lower"]["button"]["text"], left["Higher"]["button"]["text"]) == ("5", "4 left", "7 left")
    dex = next(r for r in full(page).rows("numbers") if r["Stat"] == "DEX")
    assert (dex["Shown"], dex["Lower"]["button"]["text"], dex["Higher"]["button"]["text"]) == ("5", "DEX 4", "DEX 6")


def test_the_age_of_few_prices_is_not_from_the_shop_that_is_left_out():
    store = Store(":memory:")
    visit(store, "Shop 0", 30, asks(1_000, HAT))
    visit(store, "Shop 1", 39, asks(2_000, HAT))
    found = prices.checked(store, HAT, NOW * DAY).groups[group(HAT)]
    both, other = (prices.of_group(found, leave_out).few.listed for leave_out in (None, "Shop 1"))
    assert other.prices == (1_000,) and both.prices == (1_000, 2_000) and both.seen - other.seen == pytest.approx(9 * DAY)


def test_a_piece_that_needs_a_hover_never_has_one_value_for_its_name():
    store = Store(":memory:")
    for n in range(3):
        visit(store, f"Shop {n}", 39, asks(1_000, HAT), went(900, HAT))
    summary = prices.item(store, HAT, NOW * DAY)["summary"]
    assert summary["sold"] is None and summary["listed"] is None


@pytest.mark.parametrize("name", ["Blue Moon", "Old Gladius"])
def test_such_a_piece_of_which_nothing_was_checked_says_to_hover_one(name):
    store = Store(":memory:")
    visit(store, "Shop 0", 39, asks(1_200, name, **UNCHECKED), went(9, name, **UNCHECKED))
    page = page_of(store)
    page.search(name)
    found = full(page)
    assert found.shown == {"text": "–"} and found.figures["Listed"] == found.figures["Sold"] == NONE_CHECKED and found.figures["Checked"] == "–"
    assert found.words() == "No piece of this item was checked in the last 30 days. Hover one in a shop, and its price counts here."
    assert found.rows("by_stats") == found.rows("numbers") == found.rows("listed") == found.rows("sold") == [] and len(found.rows("unchecked")) == 2


def test_the_last_own_price_of_a_cosmetic_piece_is_there():
    store = Store(":memory:")
    one = visit(store, ME, 39, asks(700, COSMETIC, **UNCHECKED), asks(800, HAT))
    one.player = ME
    store.write(one, True, [], {})
    as_equipment(store)
    page = page_of(store)
    for name, cell in ((COSMETIC, {"price": 700, "tone": "info", "note": "today"}), (HAT, {"text": "–", "note": "not for equipment"})):
        page.search(name)
        table = next(t for t in of("table", drawn(page)) if "Your last price" in t["columns"])
        assert dict(zip(table["columns"], table["rows"][0]["cells"]))["Your last price"] == cell


# What is set stays (criterion 12)

ROW = f"item 1 {HAT}"


def test_what_is_set_stays_through_a_new_shop_folding_and_shortening_and_a_search_undoes_it():
    store = market()
    page = page_of(store)
    page.unfold(ROW)
    set_(page, "DEX 6", id=ROW)
    is_set = lambda: full(page, id=ROW).shown["text"].startswith("DEX 6")  # noqa: E731
    assert is_set()
    visit(store, "New shop", NOW - 0.01, asks(12_000, HAT), asks(5, "Opal", **UNCHECKED))
    assert is_set()
    page.unfold(ROW)  # folded, and opened again
    page.unfold(ROW)
    assert is_set()
    for name in ("Opal", GLOVES):  # let go of, and opened again
        page.unfold(f"item 1 {name}")
    assert under(drawn(page), ROW) == [{"type": "row", "pieces": [{"text": paging.AGAIN}], "tone": "neutral"}]
    page.unfold(ROW)
    assert is_set()
    newest = next(r["id"] for t in _tables(drawn(page)) if t.get("id") == "newest" for r in t["rows"] if r["cells"][0]["text"] == HAT)
    page.unfold(newest)
    assert full(page, id=newest).shown["text"].startswith("DEX 6")  # one item has one piece set, wherever it is opened
    press(page, next(p["id"] for p in full(page, id=ROW).line["pieces"] if "button" in p))
    assert full(page, id=ROW).shown["text"] == full(page, id=newest).shown["text"] == "clean, average"
    set_(page, "DEX 6", id=ROW)
    page.search("")
    assert full(page, id=ROW).shown["text"] == "clean, average"


def test_a_button_sets_what_it_said_though_the_page_was_drawn_anew_since():
    store = market()
    page = page_of(store)
    page.search(HAT)
    id = full(page).button("DEX 6")["button"]["id"]
    visit(store, "New shop", NOW - 0.01, asks(12_000, HAT, DEX=1), asks(1, HAT, DEX=-2))
    press(page, id)
    assert full(page).shown["text"] == "DEX 6, Accuracy 5, 7 enhancements left"


def test_the_item_in_which_something_was_set_counts_as_opened_last():
    page = page_of(market())
    first, second = ROW, "item 1 Hero's Gladius"
    page.unfold(first)
    page.unfold(second)
    set_(page, "DEX 6", id=first)
    assert (page.opened, page.last) == ([first, second], first)


def test_an_item_open_in_three_places_has_ids_that_are_all_different():
    store = market()
    page = page_of(store)
    given = (), -10, 10, open_shop(hat_row(1), hat_row(2))
    page.search(HAT)
    newest = [r["id"] for t in _tables(drawn(page, *given)) if t.get("id") == "newest" for r in t["rows"] if r["cells"][0]["text"] == HAT]
    page.unfold(newest[0])
    page.unfold(newest[1])
    clicks = actions_of(page.parts(*given))["click"]  # it refuses two alike
    assert sum(id.startswith(("show", "set")) for id in clicks) == 3 * sum(id.startswith(("show search", "set search")) for id in clicks) > 9


# The shop open now

def hat_row(slot, price=880_000, name=HAT, place=None, scroll="top", known=True, **more):
    """A row of the open shop as the plugin gives it; `known`: whether its slot's number is certain."""
    given = {**on_sale(name, price, category="Equip", **more), "check": check(name, DEX=1), "why": "alone"}
    return {**given, "slot": slot if known else None, "page": scroll, "place": place or (slot - 1) % 6 + 1}


def given(*rows, **more):
    return (), -10, 10, {**open_shop(**more), "rows": list(rows)}


def test_two_alike_rows_of_the_shop_open_apart_and_each_keeps_what_is_set():
    """Criterion 11, its end, and criterion 12."""
    page = page_of(market())
    shop = given(hat_row(1), hat_row(2))
    first, second = f"shop 1 {HAT}", f"shop 2 {HAT}"
    for id in (first, second):
        press(page, id, *shop)
        assert full(page, *shop, id=id).shown["text"] == "clean, average"  # though the row's own piece has DEX 6
    set_(page, "DEX 6", *shop, id=first)
    show(page, "DEX 7, Accuracy 5, 7 enhancements left", *shop, id=second)
    shown = lambda *now: [full(page, *now, id=id).shown["text"][:5] for id in (first, second)]  # noqa: E731
    assert shown(*shop) == ["DEX 6", "DEX 7"]
    page.unfold(ROW)
    assert full(page, *shop, id=ROW).shown["text"] == "clean, average"  # the list has its own
    press(page, first, *shop)
    press(page, second, *shop)
    drawn(page, *given(hat_row(7, scroll="bottom", place=1)))  # the shop's other page, and no shop at all
    drawn(page)
    assert shown(*shop) == ["DEX 6", "DEX 7"]
    other = given(hat_row(1), hat_row(2), seller="Tannerby")
    assert shown(*other) == ["clean", "clean"] and shown(*shop) == ["DEX 6", "DEX 7"]  # another shop's rows were never set


@pytest.mark.parametrize("before", [{"scroll": "bottom"}, {"scroll": None}])
def test_when_a_place_gets_its_number_what_was_set_goes_along(before):
    """Criterion 12: at the bottom of a list whose length is not known, and with no page known at all."""
    page = page_of(market())
    unknown, known = given(hat_row(14, known=False, **before)), given(hat_row(14, scroll="bottom"))
    id, = [r["id"] for r in drawn(page, *unknown)[3]["parts"][0]["rows"]]
    press(page, id, *unknown)
    set_(page, "DEX 6", *unknown, id=id)
    numbered = f"shop 14 {HAT}"
    assert id != numbered and full(page, *known, id=numbered).shown["text"].startswith("DEX 6")  # it is open too
    assert page.last == numbered and page.opened == [numbered] and len(page.chosen) == 1
    assert full(page, *known, id=numbered).shown["text"].startswith("DEX 6")


def test_the_open_shop_shows_each_row_s_own_group():
    """Section 7: a value, two prices, one, none, and a row that was not checked."""
    few = prices.FewPrices(prices.Few((320_000.0, 410_000.0), "sold", (NOW - 2.1) * DAY), None)
    value = prices.MarketValue(1_000_000, "sold in 3 shops", "sold", (NOW - 12.1) * DAY)
    rows = [{**hat_row(1), "sold": value}, {**hat_row(2), "few": few}, hat_row(3), {**hat_row(4), "check": None, "why": "check"}]
    parts = drawn(page_of(market()), *given(*rows))
    cells = [r["cells"] for r in parts[3]["parts"][0]["rows"]]
    assert [c[3] for c in cells] == [{"price": 1_000_000, "note": "sold in 3 shops, last seen 12 days ago"}, {"text": "–", "note": "2 shops sold 320K to 410K, newest 2 days ago"},
                                     {"text": "–", "note": "no sold one checked"}, {"text": "–", "note": "hover to check"}]
    assert [c[1] if isinstance(c[1], str) else c[1]["text"] for c in cells] == ["-12%", "–", "–", "–"]
    assert cells[0][0]["note"].startswith("DEX 6 (+1), ") and cells[0][0]["note"].endswith(", 7 enhancements left")  # all its stats
    below = parts[3]["parts"][1]["pieces"][0]["text"]
    assert below.endswith(" Equipment that takes scrolls: the last 30 days, only pieces whose stats were read under the mouse, with the same enhancements left and the same stats that count for the price. “Shown” in its details names those stats.")
    assert "Equipment" not in drawn(page_of(market()), (), -10, 10, open_shop(on_sale("Opal", 5)))[3]["parts"][1]["pieces"][0]["text"]


def test_the_own_shop_has_the_few_prices_of_each_kind_in_its_column():
    few = prices.FewPrices(prices.Few((9_000.0,), "sold", NOW * DAY), None)
    parts = drawn(page_of(market()), *given({**hat_row(1), "few": few}, own=True))
    assert parts[3]["parts"][0]["rows"][0]["cells"][3:] == [{"text": "–", "note": "1 shop sold 9.00K"}, {"text": "–", "note": "no listed one checked"}]


@pytest.mark.parametrize("kind, missing", [("sold", "listed"), ("listed", "sold")])
def test_the_own_shop_says_which_kind_nobody_checked_where_the_other_one_has_a_value(kind, missing):
    """It said that no other one was checked, beside a value of three that were."""
    store = Store(":memory:")
    for n in range(3):
        visit(store, f"Shop {n}", NOW - 2, (went if kind == "sold" else asks)(14_000 + n, HAT))
    game, rows = Play(store, now=NOW * DAY), [kit(15_000), kit(16_000)]
    game.hover(rows, over(0), seller=ME)
    game.hover(rows, over(1, left=2), seller=ME)
    section, _ = looked(game, rows, seller=ME)
    first, second = ({"sold": r["cells"][3], "listed": r["cells"][4]} for r in section["parts"][0]["rows"])
    assert first[kind]["price"] == 14_001 and first[missing] == {"text": "–", "note": f"no {missing} one checked"}
    assert second["sold"] == second["listed"] == {"text": "–", "note": "no other one checked"}


def test_the_one_sale_and_never_the_listed_value_stands_in_another_player_s_shop():
    """Three shops list such a piece and one sold it: the row has the sale, as on the game. The item opened under it has both, since its details are no shop."""
    store = Store(":memory:")
    for n in range(3):
        visit(store, f"Shop {n}", NOW - 2, asks(14_000 + n, HAT))
    visit(store, "Shop 3", NOW - 3, went(9_000, HAT))
    game, rows = Play(store, now=NOW * DAY), [kit(15_000)]
    game.hover(rows, over(0))
    game.analyzer.page.unfold(f"shop 1 {HAT}")
    section, beside = looked(game, rows)
    row_ = section["parts"][0]["rows"][0]
    assert row_["cells"][1] == "–" and row_["cells"][3] == {"text": "–", "note": "1 shop sold 9.00K, newest 3 days ago"}
    assert beside == ["clean, average", "15,000, 1 shop sold 9,000"]
    figures = Details(row_["detail"]).figures
    assert figures["Listed"]["price"] == 14_001 and figures["Sold"]["note"].startswith("1 shop sold 9.00K")


def test_the_sentence_below_the_open_shop_says_the_longer_look_back():
    below = lambda days: drawn(page_of(market()), *given(hat_row(1), days=days))[3]["parts"][1]["pieces"][0]["text"]  # noqa: E731
    assert "Equipment that takes scrolls: the last 30 days, " in below(14) and "Equipment that takes scrolls: the last 45 days, " in below(45)


# Through the plugin: the page and the game say the same of a row

def looked(game, rows, bar=None, **more):
    """The page's section with this picture's drawing, and what the game says beside each row."""
    more = {**({} if bar is None else {"bar": bar}), **more}
    out = on_display(game.analyzer.rows(replace(game.picture(rows, **more), picture_time=game.now), {}))
    game.now += 0.25
    return game.page()[3], [d.text for d in out if isinstance(d, Text)]


@pytest.mark.parametrize("seller", ["Seller D", ME])
def test_the_page_s_row_has_the_percent_and_the_value_of_the_game(seller):
    game = Play(seen_sold(), now=NOW * DAY)
    rows = [kit(880_000), kit(350_000), kit(12_000), kit(1_200_000), kit(880, COSMETIC), row("Opal", 5)]
    for k, more in enumerate(({"DEX": 2}, {"DEX": 1}, {})):
        game.hover(rows, over(k, **more), seller=seller)
    section, beside = looked(game, rows, seller=seller)
    cells = [r["cells"] for r in section["parts"][0]["rows"]]
    said = [c[1] if isinstance(c[1], str) else c[1]["text"] for c in cells]
    assert said == ["-12%", "–", "-20%", "–", "–", "–"] and [t for t in beside if t.endswith("%")] == ["-12%", "-20%"]
    assert [c[3].get("price") for c in cells] == [1_000_000, None, 15_000, None, None, None]
    assert [c[3]["note"] for c in cells] == ["sold in 3 shops, last seen 12 days ago", "2 shops sold 320K to 410K, newest 2 days ago", "sold in 3 shops, last seen 3 days ago",
                                             "hover to check", "too few seen sold", "too few seen sold"]


@pytest.mark.parametrize("seller", ["Seller D", ME])
def test_the_page_s_row_has_no_percent_where_pieces_were_only_seen_for_sale(seller):
    """As on the game, and another player's shop does not tell what shops ask."""
    game = Play(market(), now=NOW * DAY)
    rows = [kit(880_000), kit(350_000), kit(12_000)]
    for k, more in enumerate(({"DEX": 2}, {"DEX": 1}, {})):
        game.hover(rows, over(k, **more), seller=seller)
    section, beside = looked(game, rows, seller=seller)
    cells = [r["cells"] for r in section["parts"][0]["rows"]]
    assert [c[1] for c in cells] == ["–"] * 3 == [c[3]["text"] for c in cells] and not any(text.endswith("%") for text in beside)
    assert [c[3]["note"] for c in cells] == ["no sold one checked"] * 3
    if seller == ME:
        assert [c[4].get("price") for c in cells] == [1_000_000, None, 15_000] and cells[1][4]["note"].startswith("2 shops list 320K to 410K")
    else:
        assert [len(c) for c in cells] == [4] * 3 and "list" not in json.dumps([cells, beside])


def test_each_row_of_the_open_shop_has_its_slot_s_number():
    game, rows = Play(seen_sold(), now=NOW * DAY), [kit(n) for n in range(1, 7)]
    section, _ = looked(game, rows)
    assert [r["id"].split()[1] for r in section["parts"][0]["rows"]] == list("123456")


@pytest.mark.parametrize("seller", ["Seller D", ME])
def test_the_page_and_the_game_agree_again_after_one_picture_misread_a_row_as_sold(seller):
    """The sale is taken back (`Checks._take_back`): the row has its own piece's value and percent again in both, and the piece counts as listed and not as sold."""
    game, rows = Play(seen_sold(), now=NOW * DAY), [kit(880_000), kit(12_000)]
    for k, more in enumerate(({"DEX": 2}, {})):
        game.hover(rows, over(k, **more), seller=seller)
    before = looked(game, rows, seller=seller)
    section, beside = looked(game, [kit(880_000, sold=True), rows[1]], seller=seller)
    assert section["parts"][0]["rows"][0]["cells"][1]["text"] == "SOLD" and [text for text in beside if text.endswith("%")] == ["-20%"]
    after = looked(game, rows, seller=seller)
    assert after == before and [text for text in after[1] if text.endswith("%")] == ["-12%", "-20%"] == [r["cells"][1]["text"] for r in after[0]["parts"][0]["rows"]]
    for _ in range(45):  # past the shop's next write, 10 seconds on
        looked(game, rows, seller=seller)
    page = page_of(game.store, game.now / DAY)
    page.search(HAT)
    show(page, "DEX 7, Accuracy 5, 7 enhancements left")
    found = full(page)
    assert found.figures["Checked"] == "4 pieces, 4 shops" and found.figures["Lowest now"] == {"price": 880_000} and len(found.rows("sold")) == 3


@pytest.mark.parametrize("read, note", [(None, "hover to check"), (check(HAT, left=2), "no sold one checked"),
                                        (replace(check(HAT), stats=(("DEX", 9, 3),)), "its stats fit no such piece")])
def test_a_row_without_a_price_says_which_reason_it_has(read, note):
    game = Play(Store(":memory:"), now=NOW * DAY)
    piece = on_sale(HAT, 5, category="Equip")["row"]
    shop = game.analyzer._page_shop("Seller D", "", False, [(piece, read, None)], 7)
    assert drawn(game.analyzer.page, (), -10, 10, shop)[3]["parts"][0]["rows"][0]["cells"][3] == {"text": "–", "note": note}


def test_the_page_gives_a_cosmetic_piece_its_value_and_percent():
    """Criterion 9."""
    store = Store(":memory:")
    for n in range(3):
        visit(store, f"Shop {n}", NOW - 2, went(1_000, COSMETIC, **UNCHECKED))
    section, _ = looked(Play(store, now=NOW * DAY), [kit(880, COSMETIC)])
    cells = section["parts"][0]["rows"][0]["cells"]
    assert cells[1]["text"] == "-12%" and cells[3] == {"price": 1_000, "note": "sold in 3 shops, last seen 1 day ago"} and "note" not in cells[0]


def test_a_slot_has_its_number_once_the_shop_s_length_is_known():
    """The bottom of a list is `7?` until a page between is seen; then what was set in it goes along to its true number."""
    game = Play(market(), now=NOW * DAY)
    top, middle, bottom = [kit(n) for n in range(1, 7)], [kit(n) for n in range(11, 17)], [kit(21)]
    looked(game, top, TOP)
    section, _ = looked(game, bottom, END)
    id = section["parts"][0]["rows"][0]["id"]
    assert id == f"shop bottom 1 {HAT}"
    game.analyzer.page.unfold(id)
    game.analyzer.page.set_to(("Seller D", HAT, "bottom 1"), group(HAT, DEX=1), id)
    looked(game, middle, (False, False, SCROLL_END // 2))
    section, _ = looked(game, bottom, END)
    row_ = section["parts"][0]["rows"][0]
    assert row_["id"] == f"shop 13 {HAT}" and Details(row_["detail"]).shown["text"].startswith("DEX 6")


# The newest listings

def test_the_newest_listings_say_each_row_s_group():
    store = Store(":memory:")
    visit(store, "Shop 0", 5, asks(9, HAT, left=3), asks(5, "Opal", **UNCHECKED))
    visit(store, "Shop 1", 39, asks(1, HAT), asks(2, HAT, DEX=1), asks(3, HAT, **UNCHECKED), went(4, HAT, left=0), asks(5, "Opal", **UNCHECKED), asks(6, COSMETIC, **UNCHECKED))
    table = next(t for t in of("table", drawn(page_of(store))) if t.get("id") == "newest")
    assert {r["cells"][1]["price"]: r["cells"][0].get("note") for r in table["rows"] if r["cells"][3]["text"] == "Shop 1"} == {
        1: "clean, average", 2: "DEX 6, Accuracy 5, 7 enhancements left", 3: "not checked", 4: "DEX 5, Accuracy 5, 0 enhancements left", 5: None, 6: None}
    assert {r["cells"][1]["price"]: r["cells"][0].get("note") for r in table["rows"] if r["cells"][3]["text"] == "Shop 0"} == {
        9: "DEX 5, Accuracy 5, 3 enhancements left", 5: None}  # older than what counts for a price


def test_alike_rows_of_one_record_name_each_group():
    store = Store(":memory:")
    visit(store, "Shop 1", 39, asks(1, HAT), asks(1, HAT), asks(1, HAT, DEX=1), asks(1, HAT, **UNCHECKED))
    table = next(t for t in of("table", drawn(page_of(store))) if t.get("id") == "newest")
    assert [r["cells"][0]["note"] for r in table["rows"]] == ["2 × clean, average; DEX 6, Accuracy 5, 7 enhancements left; not checked"]


def test_a_record_seen_on_two_pages_counts_both_of_its_rows():
    """`rows` is the most that one picture showed, and `alike` what the visit saw."""
    store = Store(":memory:")
    visit(store, "Shop 1", 39, asks(1, HAT), asks(1, HAT, **UNCHECKED))
    with store._db:
        store._db.execute("update listings set rows = 1")
    assert newest(page_of(store)) == [(1, False, "clean, average; not checked")]


def test_a_checked_piece_that_sells_while_its_shop_is_open_is_not_called_unchecked_in_its_line_for_sale():
    """No such row is left for sale, so that line says nothing of stats; the sold one has them."""
    game, rows = Play(Store(":memory:"), now=NOW * DAY), [kit(15_000), kit(700)]
    game.hover(rows, over(0))
    for _ in range(3):
        looked(game, [kit(15_000, sold=True), kit(700)])
    game.show(None, 60)
    game.show(None)
    assert sorted(newest(page_of(game.store, game.now / DAY)), key=str) == [
        (15_000, False, None), (15_000, True, "clean, average"), (700, False, "not checked")]


# How much a page holds (section 7's limits, criterion 12)

OVERLAY = [Text(10, 10 + n, "W" * 60, "#000000", 10) for n in range(20)]  # two lines beside each of six rows, their marks, and a verdict's lines
PANEL = [PanelRow("W" * 160)] * 6
LONG_STATS = {"STR": 2, "DEX": 3, "INT": 1, "LUK": 3, "Critical_Rate": 2, "Critical_Damage": 1, "Accuracy": 4, "Weapon_Def_": 4}
SHIELD = "Orihalcon Skull Shield of  "  # with its number as long as the longest name of a real piece
# how many items are open, the shop's rows in sight, and the letters of a seller, a title and a map
ORDINARY, LONGEST, WORST = (False, 2, 12, 12, 27, 34), (True, 3, 24, 12, 27, 34), (True, 3, 24, 20, 50, 40)


def made_up_shields(monkeypatch, *names):
    """Pieces with the longest names and every primary stat, since no real one has them all."""
    real = equipment.of
    by_name = {name: equipment.Equipment(1_099_000 + n, name, None, 7, {"STR": 1, "DEX": 5, "INT": 1, "LUK": 1, "Weapon Def.": 150, "Accuracy": 5}) for n, name in enumerate(names)}
    monkeypatch.setattr(equipment, "of", lambda name, gender=None, kind=None: (by_name[name],) if name in by_name and kind in (None, 109) else real(name, gender, kind))
    groups._standard.cache_clear()


def full_page(monkeypatch, long, opened, shop_rows, seller, title, place, clicked=False):
    """A page with so many items open, each set to a piece that 14 shops list and sold, of 14 kinds of pieces, with rows not checked. `clicked`: every row was before."""
    if long:
        names = [f"{SHIELD}{n:3}" for n in range(3)]
        made_up_shields(monkeypatch, *names)
        others = [f"{'Two-handed Blunt Weapon Attack Scroll: Greater and on':52}{n:02}" for n in range(16)]  # as long as the longest name of any item
    else:
        names, others = [HAT, "Skull Shield"], [GLOVES, AVENGER, "Bazlud", "Dark Avenger", "Opal", "Meat", "Topaz", "Garnet"]
    stats = LONG_STATS if long else {"Accuracy": 1}
    store = Store(":memory:")
    for v in range(14):
        rows = []
        for one in names:
            other = {**stats, "Accuracy": stats["Accuracy"] + v + 1}
            rows += [asks(2_400_000 + v, one, left=6, **stats), went(2_300_000 + v, one, left=6, **stats), asks(2_500_000 + v, one, left=v % 5, **other),
                     asks(2_600_000 + v, one, **UNCHECKED), went(2_700_000 + v, one, **UNCHECKED)]
        one = visit(store, f"{'S' * (seller - 2)}{v:02}", 38 + v / 100, *rows, *(asks(5, n, **UNCHECKED) for n in others), title="t" * title)
        store._db.execute("update visits set map = ? where id = ?", ("m" * place, one.number))
        store._db.execute("update listings set was = 1000000 where visit = ?", (one.number,))
    visit(store, "Last", 39, *(asks(2_400_100, one, left=6, **stats) for one in names))
    page = page_of(store)
    few = prices.FewPrices(prices.Few((320_000.0, 410_000.0), "sold", 30 * DAY), None)
    rows = [{**hat_row(n + 1, name=names[n % len(names)]), "few": few, "check": check(names[n % len(names)], 6, **stats)} for n in range(shop_rows)]
    shop = (("p" * 300,) * 3 * clicked, -10, 10, {**open_shop(seller="S" * seller, title="t" * title), "rows": rows}, *("v" * 500,) * clicked)
    if opened == 3:
        page.search(names[2])
    ids = [id for id in actions_of(page.parts(*shop))["click"] if id.startswith(("shop ", "item ", "new "))]
    for id in ids if clicked else ():
        page.unfold(id)
    first = f"shop 1 {names[0]}"
    second = next(id for id in ids if id.startswith("new ") and id.endswith(names[1])) if opened == 3 else f"item 1 {names[1]}"
    for id in (first, second):
        page.unfold(id)
    for name in names:
        page.chosen[name] = group(name, left=6, **stats)
    page.chosen["S" * seller, names[0], "1"] = group(names[0], left=6, **stats)
    page._done += 1
    return page, shop


def lines_of(parts):
    """How many lines the tables that can be cut have, for each item that is open: (Prices by stats, Listed now, Sold, Not checked)."""
    found = []

    def look(some):
        tables = [p for p in some if p["type"] == "table"]
        if any((t.get("title") or "").startswith("Prices by stats") for t in tables):
            one = Details(some)
            found.append(tuple(len(getattr(one, which)["rows"]) for which in ("by_stats", "listed", "sold", "unchecked")))
        for p in some:
            look(p.get("parts", []))
            for r in p.get("rows", []):
                look(r.get("detail", []))
    look(parts)
    return found


def counted(parts):
    count = host_checks.Count()
    host_checks.check_panel(parts, count, "web panel")
    return count


def fullest_card(page):
    """The card on the Overview with the most in it: six rows with the longest name of the table and a deal each, the longest seller and title, and a problem."""
    longest = max((item.name for item in items.table()), key=len)
    rows = [{**on_sale(longest, 123_000_000, 1), "covered": 60} for _ in range(6)]
    return [part.message() for part in page.card(open_shop(*rows, seller="W" * 40, title="W" * 60), ["W" * 300], -10, 10)]


TWO_OPEN, FOUR_ROWS = (True, 2, 6, 12, 27, 34), (True, 2, 4, 12, 27, 34)


@pytest.mark.parametrize("pages, step", [(ORDINARY, (10, 5)), (FOUR_ROWS, (3, 3)), (TWO_OPEN, (3, 0)), (LONGEST, (3, 0)), (WORST, (0, 0))], ids=["ordinary", "two open, four rows", "two open", "longest", "worst"])
def test_the_host_takes_each_page_with_the_fullest_overlay_panel_and_card(pages, step, monkeypatch):
    """Criterion 12, and criterion 10 of the Overview's cards. Each page stands at its own step of `LINES`."""
    page, shop = full_page(monkeypatch, *pages, clicked=pages == WORST)
    parts = drawn(page, *shop)
    count = counted(parts)
    assert count.letters <= paging.MOST_LETTERS and count.entries <= paging.MOST_ENTRIES and count.ids <= MOST_IDS - 10, count
    message = {"type": "draw", "shapes": [shape_message(one) for one in OVERLAY], "panel": [one.message() for one in PANEL], "web_panel": parts, "overview": fullest_card(page), "data": None}
    Drawing.of(json.loads(json.dumps(message)))
    found = lines_of(parts)
    now = max((max(one) for one in found), default=0), min(max(one) for one in found) if len(found) == pages[1] else 0
    assert now == step, (found, count)


def test_the_fullest_card_takes_no_more_than_the_page_leaves_it():
    card = fullest_card(page_of(Store(":memory:")))
    assert len(card[1]["rows"]) == 6 and all(row["cells"][1]["chip"] for row in card[1]["rows"]) and len(card[2]["pieces"][0]["text"]) == 120
    count = counted(card)
    assert 600 < count.letters <= 800 and count.entries <= 40, count
    assert (paging.MOST_LETTERS + 800, paging.MOST_ENTRIES + 40) == (18_000, 1_450)


def test_the_two_last_steps_say_how_to_see_the_item(monkeypatch):
    page, shop = full_page(monkeypatch, *LONGEST)
    whole = [section[paging.LINES[0]][0] for section in (page.parts(*shop) and page._built[t][3] for t in ("Shop open now", "Items recorded", "Newest listings"))]
    for step, texts in (((3, 0), (paging.AGAIN, None, paging.SEARCH_AGAIN)), ((0, 0), (paging.NO_ROOM, paging.NO_ROOM, paging.SEARCH_AGAIN))):
        shop_part, items_part, newest_part = (paging._cut(part, step).message() for part in whole)
        last = next(r["detail"] for t in _tables([newest_part]) for r in t["rows"] if r.get("id") == page.last)
        other = next(r["detail"] for t in _tables([shop_part]) for r in t["rows"] if r.get("id") == page.opened[1])
        assert other == [{"type": "row", "pieces": [{"text": texts[0]}], "tone": "neutral"}]
        assert (len(last) > 1) if texts[1] is None else last == [{"type": "row", "pieces": [{"text": texts[1]}], "tone": "neutral"}]
        assert items_part["parts"][0] == {"type": "row", "pieces": [{"text": texts[2]}], "tone": "neutral"}
        assert items_part["parts"][1]["pieces"][0].get("button") == "Show all items"


def test_a_row_that_was_never_clicked_says_that_it_opens_and_one_let_go_of_how_to_open_it_again():
    page = page_of(market())
    said = lambda id: under(drawn(page), id)[0]["pieces"][0]["text"]  # noqa: E731
    assert said(ROW) == paging.OPENING == "Opening…"
    for name in (HAT, "Hero's Gladius", "another"):
        page.unfold(f"item 1 {name}")
    assert said(ROW) == paging.AGAIN == "Fold this row and open it again."


def test_the_item_opened_last_keeps_more_lines_when_they_are_cut(monkeypatch):
    monkeypatch.setattr(paging, "LINES", ((10, 5), (8, 2)))
    monkeypatch.setattr(paging, "MOST_LETTERS", 14_000)
    page, shop = full_page(monkeypatch, *ORDINARY)
    assert lines_of(drawn(page, *shop)) == [(2, 2, 2, 2), (8, 8, 8, 5)] and page.last == "item 1 Skull Shield"


def test_the_item_searched_last_has_the_more_lines(monkeypatch):
    page, shop = full_page(monkeypatch, *ORDINARY)
    page.search(HAT)
    for where in ((HAT), ("S" * 12, HAT, "1")):
        page.set_to(where, group(HAT, left=6, Accuracy=1))
    assert [found[1] for found in lines_of(drawn(page, *shop))] == [5, 10] and page.last == ""


# How often the records are read

def test_a_page_that_takes_fewer_lines_reads_the_records_once_and_is_not_built_again(monkeypatch):
    page, shop = full_page(monkeypatch, *LONGEST)
    asked, real = [], prices.checked
    monkeypatch.setattr(prices, "checked", lambda store, name, *given: asked.append(name) or real(store, name, *given))
    page.store.changes += 1
    page._read.clear()
    first = drawn(page, *shop)
    assert max(max(one) for one in lines_of(first)) == 3 and sorted(asked) == sorted(set(asked)) and len(asked) == 3
    monkeypatch.setattr(prices, "piece", lambda *_: 1 / 0)
    for _ in range(3):
        assert drawn(page, *shop) == first


def test_a_click_reads_no_records_of_equipment_again_and_a_write_or_a_minute_does(monkeypatch):
    store = market()
    page, asked = page_of(store), []
    real = Store.sold
    monkeypatch.setattr(Store, "sold", lambda self, name, *more: asked.append(name) or real(self, name, *more))
    page.search(HAT)
    drawn(page)
    first = len(asked)
    assert asked.count(HAT) == 1 and first >= 1
    set_(page, "DEX 6")
    page.unfold("item 1 Hero's Gladius")
    drawn(page)
    assert asked.count(HAT) == 1
    visit(store, "New shop", NOW - 0.01, asks(12_000, HAT))
    drawn(page)
    assert asked.count(HAT) == 2
    page.clock.now += KEPT
    drawn(page)
    assert asked.count(HAT) == 3


def reads(monkeypatch):
    """The items whose records the page reads, as it reads them."""
    asked, real = [], prices.checked
    monkeypatch.setattr(prices, "checked", lambda store, name, *given: asked.append(name) or real(store, name, *given))
    return asked


def test_a_write_reads_only_the_items_that_its_seller_ever_had(monkeypatch):
    store = Store(":memory:")
    visit(store, "Shop 0", 5, asks(1_000, HAT))  # longer ago than its prices count: its next visit can still change what sold
    visit(store, "Shop 1", 39, asks(2_000, HAT), asks(3_000, GLOVES))
    visit(store, "Shop 2", 39, asks(5, "Opal", **UNCHECKED))
    page, asked = page_of(store), reads(monkeypatch)

    def after(seller, *rows):
        """The items read again once this shop was written."""
        drawn(page)
        asked.clear()
        visit(store, seller, 39.5, *rows)
        drawn(page)
        drawn(page)
        return sorted(asked)

    drawn(page)
    assert sorted(asked) == [HAT, GLOVES]
    assert after("Shop 2", asks(6, "Opal", **UNCHECKED)) == [] == after("New shop", asks(6, "Opal", **UNCHECKED))
    assert after("Shop 0", asks(6, "Opal", **UNCHECKED)) == [HAT] and after("Shop 1", asks(6, "Opal", **UNCHECKED)) == [HAT, GLOVES]
    assert after("Shop 2", asks(9_000, GLOVES)) == [GLOVES] == after("Shop 2", asks(6, "Opal", **UNCHECKED))


def test_a_row_that_a_later_picture_corrects_goes_from_the_page():
    """The visit is written again without it, so that nothing stored says any more that its seller had the item."""
    store = Store(":memory:")
    visit(store, "Shop 0", 39, asks(2_000, HAT))
    wrong = visit(store, "Shop 1", 39, asks(1_000, HAT))
    page = page_of(store)
    assert line_of(page, HAT)["Lowest now"] == {"price": 1_000}
    right = visit(Store(":memory:"), "Shop 1", 39, asks(5, "Opal", **UNCHECKED))
    wrong.rows, wrong.checks = right.rows, right.checks
    store.write(wrong, False, [], {})
    assert line_of(page, HAT)["Lowest now"] == {"price": 2_000}


@pytest.mark.parametrize("had", ["rows", "checks"])
def test_what_a_visit_had_only_in_its_rows_or_its_checks_is_remembered_once_it_is_gone(had):
    store, one, empty = Store(":memory:"), *(visit(Store(":memory:"), "Shop 1", 39, *rows) for rows in ([asks(1_000, HAT)], []))
    one.number = None
    setattr(one, {"rows": "checks", "checks": "rows"}[had], getattr(empty, {"rows": "checks", "checks": "rows"}[had]))
    store.write(one, False, [], {})
    before, one.rows, one.checks = store.changes, empty.rows, empty.checks
    store.write(one, False, [], {})
    assert store.written_of(HAT, before) and not store._had("Shop 1", HAT)


@pytest.mark.parametrize("table", ["listings", "checks", "slots"])
def test_an_item_that_only_one_of_the_tables_has_of_a_seller_is_read_again(table, tmp_path):
    """A part of the own shop's visit lists only the rows that two pictures read alike, while its slots and checks can have more. Of what this run wrote the store
    knows the names; of what an earlier run wrote it asks each table."""
    store = Store(tmp_path / "scans.sqlite3")
    visit(store, "Shop 0", 39, asks(1_000, HAT))
    with store._db:
        for other in {"listings", "checks", "slots"} - {table}:
            store._db.execute(f"delete from {other}")
    store.close()
    store = Store(tmp_path / "scans.sqlite3")
    try:
        visit(store, "Shop 1", 39, asks(1_000, HAT))
        before = store.changes
        visit(store, "Shop 2", 39, asks(5, "Opal", **UNCHECKED))
        assert not store.written_of(HAT, before) and store.written_of(HAT, 0)
        visit(store, "Shop 0", 39.5, asks(5, "Opal", **UNCHECKED))
        assert store.written_of(HAT, before) and not store.written_of(GLOVES, 0) and not store.written_of(HAT, store.changes)
    finally:
        store.close()


def test_what_a_write_leaves_is_read_again_after_a_minute_all_the_same(monkeypatch):
    """Each item by itself, from when it was read: with time alone its visits leave the 30 days."""
    store = market()
    page, asked = page_of(store), reads(monkeypatch)
    drawn(page)
    asked.clear()
    for _ in range(5):
        page.clock.now += KEPT / 5
        visit(store, "Shop 9", NOW - 1, asks(5, "Opal", **UNCHECKED))
        assert asked == []
        drawn(page)
    assert sorted(asked) == [HAT, "Hero's Gladius"] and len(page._read) == 2
    page.clock.now += KEPT
    page.search("Opal")
    drawn(page)
    page.checked(GLOVES)
    assert list(page._read) == [(GLOVES, None)]  # what nobody asks for any more is let go of


def test_the_page_is_the_same_as_one_that_reads_everything_after_each_write():
    """In made-up shops that come back, sell, change their rows, and are written several times while they are open."""
    rnd, seen = random.Random(5), Counter()
    for world in range(6):
        store = Store(":memory:")
        page, names, open_ones = page_of(store, 30), [HAT, GLOVES, "Skull Shield", "Blue Moon", "Opal", COSMETIC], []

        def rows():
            return [(went if rnd.random() < 0.3 else asks)(rnd.randint(1, 9) * 1_000, name, **(UNCHECKED if name in ("Opal", COSMETIC) or rnd.random() < 0.4 else
                    {"kind": rnd.choice((103, 104))} if name == "Blue Moon" else {"left": rnd.randint(0, 2)})) for name in rnd.sample(names, rnd.randint(1, 3))]

        for step in range(40):
            if open_ones and rnd.random() < 0.4:  # the same visit once more, with other rows
                one = rnd.choice(open_ones)
                other = visit(Store(":memory:"), one.seller, one.started / DAY, *rows())
                one.rows, one.checks = other.rows, other.checks
                store.write(one, False, [], {})
            else:
                open_ones = [*open_ones, visit(store, f"Shop {rnd.randint(0, 7)}", page.clock.now / DAY - rnd.choice((0, 0, 0.5, 40)) - 0.05, *rows())][-3:]
            page.clock.now += rnd.choice((1, 10))
            if step % 10 == 0:
                page.search(rnd.choice([*names[:4], ""]))
            fresh = page_of(store)
            fresh.clock = page.clock
            fresh.asked, fresh.opened, fresh.last, fresh.clicked, fresh.chosen = page.asked, page.opened, page.last, page.clicked, page.chosen
            kept = {name: id(found) for name, (_, _, found) in page._read.items()}
            assert drawn(page) == drawn(fresh), (world, step)
            seen["kept"] += sum(id(page._read[name][2]) == was for name, was in kept.items() if name in page._read)
            seen["read"] += len(page._read)
    assert 100 < seen["kept"] < seen["read"] - 100


def test_an_item_that_was_seen_long_ago_goes_out_of_its_prices_with_time():
    store = Store(":memory:")
    visit(store, "Shop 0", 10.5, asks(1_000, GLOVES))
    page = page_of(store)
    assert line_of(page, GLOVES)["Listed"]["note"].startswith("1 shop lists 1.00K")
    page.clock.now += DAY
    assert line_of(page, GLOVES)["Listed"] == NONE_CHECKED


def test_the_plugin_has_nothing_left_of_the_old_words():
    assert not hasattr(prices, "by_stats") and "stats" not in paging.NO_MARKET_VALUE and main.TO_CHECK == paging.NO_MARKET_VALUE["check"]
