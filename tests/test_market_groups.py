"""Price groups of equipment: a price counts only for pieces with the same primary stats and enhancements left (work item
2026-12-19-market-analyzer-record-the-price-of-a-piece-of-equipment-only-after-its-stats-and-upgrade-slots-were-read; the criteria are its spec's).
Every seller and title here is invented, never a real player's."""

from __future__ import annotations

import random
import sqlite3
from collections import Counter
from dataclasses import replace
from itertools import groupby

import pytest

from leafpeek.plugin import Area
from leafpeek.plugins.market_analyzer import groups, main, prices
from leafpeek.plugins.market_analyzer.checks import Check
from leafpeek.plugins.market_analyzer.later import name_of
from leafpeek.plugins.market_analyzer.store import Store
from leafpeek.plugins.market_analyzer.visits import JOIN, Row, Visit
from leafpeek.tables import equipment
from test_equipment_numbers import CROPS_BY_NAME, line_tops, numbers
from test_market_analyzer import listed
from test_market_checks import Play, Shop, labels, mouse, panel, pointed, row
from test_market_checks import numbers as numbers_of
from test_market_page import visits_of
from test_market_scroll_overlay import REQUEST as SCROLLS
from test_market_scroll_overlay import described
from test_market_two_values import SCHEMA_BEFORE, database
from test_windows_bold12 import frame

TYPE_OF = {kind: name for name, kind in equipment.TYPE_KINDS.items()}
ARMOR = ("STR", "DEX", "INT", "LUK", "Critical Rate", "Critical Damage")
OWNERS_LIST = {  # the owner's, 2026-12-22, by the Type a description shows
    **dict.fromkeys(("Top", "Bottom", "Outfit", "Earrings", "Cape", "Gloves"), ARMOR), "Shoes": (*ARMOR, "Speed", "Jump"), "Hat": (*ARMOR, "Accuracy"),
    "Shield": (*ARMOR, "Weapon Def.", "Accuracy"), "Wand": ("Magic Attack",), "Staff": ("Magic Attack",),
    **dict.fromkeys(("One-handed Sword", "One-handed Axe", "One-handed Blunt Weapon", "Dagger", "Two-handed Sword", "Two-handed Axe", "Two-handed Blunt Weapon", "Spear",
                     "Polearm", "Bow", "Crossbow", "Claw"), ("Weapon Attack",))}


def check(name, left=None, kind=None, sold=False, read=1.0, price=1000, **added):
    """What a hover reads of a piece: the standard one's stats and enhancements left, but for `left` and what is `added` to a stat (`Weapon_Def_` for "Weapon Def.")."""
    piece = next(p for p in equipment.of(name) if kind in (None, p.kind))
    more = {stat.replace("_Def_", " Def.").replace("_", " "): n for stat, n in added.items()}
    stats = tuple((stat, piece.stats.get(stat, 0) + more.get(stat, 0), more.get(stat, 0)) for stat in {**piece.stats, **more})
    return Check(name, None, price, 1, stats, piece.slots if left is None else left, None, piece.gender, TYPE_OF[piece.kind], read, sold)


def group(name, left=None, **added):
    return groups.group_of(name, check(name, left, **added))


# The groups (criteria 1, 2, 4 and 9)

def test_a_primary_stat_makes_another_group_and_a_secondary_one_does_not():
    """Criterion 1, the owner's own example."""
    clean = group("Work Gloves")
    assert clean is not None and clean == group("Work Gloves", Weapon_Def_=1) == group("Work Gloves", Weapon_Def_=-1)
    assert group("Work Gloves", Critical_Rate=1) not in (None, clean) and group("Work Gloves", left=4) not in (None, clean)
    assert group("Work Gloves", Critical_Rate=1) == group("Work Gloves", Critical_Rate=1, Weapon_Def_=1)


@pytest.mark.parametrize("kind", equipment.TYPE_KINDS)
def test_each_type_has_the_owner_s_primary_stats_and_the_enhancements_left(kind):
    """Criterion 2: another total of each of them is another group, and of any other stat is not."""
    piece = next(p for p in equipment.every() if TYPE_OF[p.kind] == kind and p.slots and len(equipment.of(p.name)) == 1)
    clean, apart = group(piece.name), set()
    for stat in sorted(equipment.stat_names()):
        if groups.group_of(piece.name, changed(check(piece.name), stat)) != clean:
            apart.add(stat)
    assert apart == set(OWNERS_LIST[kind])
    assert group(piece.name, left=piece.slots - 1) != clean


def changed(one, stat):
    """The check with one more of a stat, as a scroll adds it."""
    stats = {name: (total, added) for name, total, added in one.stats}
    total, added = stats.get(stat, (0, 0))
    return replace(one, stats=tuple((name, *found) for name, found in {**stats, stat: (total + 1, added + 1)}.items()))


def test_the_total_counts_and_not_how_it_came_about():
    """The owner's Bazlud: 71 attack and none left, whether it began at 62 or at 64. A description shows the same for both."""
    one = check("Bazlud", 0, Weapon_Attack=9)
    assert groups.group_of("Bazlud", one) == groups.group_of("Bazlud", replace(one, improved=7, read=9.0, price=5)) == groups.Group("Bazlud", 133, (("Weapon Attack", 71),), 0)


def test_a_stat_that_the_piece_does_not_show_is_0_in_its_group():
    assert groups.group_of("Black Napoleon", check("Black Napoleon", LUK=1)).totals == (*((stat, 4 if stat == "LUK" else 0) for stat in ARMOR),)


def test_the_list_in_the_plugin_decides_at_once(monkeypatch):
    """Criterion 4, without the store: nothing of a group is kept."""
    one, other = check("Bone Helm"), check("Bone Helm", Accuracy=1)
    assert groups.group_of("Bone Helm", one) != groups.group_of("Bone Helm", other)
    monkeypatch.setitem(groups.PRIMARY, "Hat", ARMOR)
    assert groups.group_of("Bone Helm", one) == groups.group_of("Bone Helm", other)
    monkeypatch.setitem(groups.ITEMS, "Bone Helm", ("Accuracy",))  # an entry for one item takes its kind's place
    assert groups.group_of("Bone Helm", one) != groups.group_of("Bone Helm", other) and groups.group_of("Bone Helm", check("Bone Helm", STR=1)) == groups.group_of("Bone Helm", one)


def test_what_is_no_piece_of_the_item_has_no_group():
    assert groups.group_of("Opal", check("Bazlud")) is None and groups.group_of("Bazlud", replace(check("Bazlud"), stats=(("Weapon Attack", 90, 0),))) is None
    assert groups.group_of("Bazlud", replace(check("Bazlud"), slots=8)) is None


def test_blue_moon_s_two_items_never_share_a_group():
    """Criterion 9: a top and an earring. The Type says which, or the numbers alone; where neither does there is no group."""
    earring, top = (check("Blue Moon", kind=kind) for kind in (103, 104))
    both = [groups.group_of("Blue Moon", one) for one in (earring, top)]
    assert [one.kind for one in both] == [103, 104] == [groups.group_of("Blue Moon", replace(one, type=None, gender=None)).kind for one in (earring, top)]
    assert groups.average("Blue Moon") is None and [groups.named(one) for one in both] == ["clean, average"] * 2
    nothing = replace(top, type=None, gender=None, stats=(), slots=5)
    assert groups.group_of("Blue Moon", nothing) is None


def test_the_gender_that_was_read_must_be_the_piece_s():
    """Blue Moon the top is for women, and the earring for all: numbers of the one with the gender of the other are of no piece."""
    earring = replace(check("Blue Moon", kind=103), type=None)
    assert groups.group_of("Blue Moon", earring).kind == 103 and groups.group_of("Blue Moon", replace(earring, gender="F")) is None


# The groups' names (criterion 6)

@pytest.mark.parametrize("name, left, added, full, short", [
    ("Bazlud", None, {}, "clean, average", "clean, average"),
    ("Work Gloves", None, {"Weapon_Def_": -1}, "clean, average", "clean, average"),
    ("Bazlud", 0, {"Weapon_Attack": 9}, "71 attack, 0 left", "71 attack, 0 left"),
    ("Bazlud", 6, {}, "62 attack, 6 left", "62 attack, 6 left"),
    ("Bronze Crusader Helm", None, {"DEX": 1}, "DEX 6, acc 5, 7 left", "DEX 6, 7 left"),
    ("Bronze Crusader Helm", 3, {}, "DEX 5, acc 5, 3 left", "DEX 5, acc 5, 3 left"),
    ("Bronze Crusader Helm", None, {"DEX": 1, "Accuracy": -1}, "DEX 6, acc 4, 7 left", "DEX 6, acc 4, 7 left"),
    ("Work Gloves", None, {"Critical_Rate": -1}, "crit 0, 5 left", "crit 0, 5 left"),  # a standard stat it lacks
    ("Work Gloves", 0, {"Weapon_Def_": 4}, "crit 1, 0 left", "crit 1, 0 left"),
    ("Pansy Earrings", None, {"Critical_Damage": 1}, "crit dmg 4, 5 left", "crit dmg 4, 5 left"),
    ("Skull Shield", None, {"Weapon_Def_": 1}, "def 151, 7 left", "def 151, 7 left"),
    ("Cromi", 6, {"Magic_Attack": 2, "Weapon_Attack": 1}, "85 magic, 6 left", "85 magic, 6 left"),
    ("Black Green-Lined Shoes", 4, {"Speed": 1, "Jump": 1}, "DEX 4, speed 1, jump 1, 4 left", "speed 1, jump 1, 4 left"),
    ("Old Gladius", 7, {}, "10 attack, 7 left", "10 attack, 7 left"),  # nobody knows how many a clean one has
    ("Red Headband", None, {"Weapon_Def_": 1}, "clean, average", "clean, average"),  # a standard one has no primary stat: "0 left" alone would read as stock
    ("Red Headband", 0, {}, "average, 0 left", "average, 0 left"),
    ("Red Headband", 0, {"STR": 1}, "STR 1, 0 left", "STR 1, 0 left"),
])
def test_a_group_is_named_by_its_primary_totals_and_what_is_left(name, left, added, full, short):
    one = group(name, left, **added)
    assert (groups.named(one), groups.short(one)) == (full, short)


def test_two_groups_of_an_item_never_have_the_same_words():
    """Neither in full nor in short, nor one in full and the other in short."""
    found = {}
    for left in (0, 3, 7):
        for dex in (-1, 0, 1, 2):
            for accuracy in (-1, 0, 1):
                for strength in (0, 1):
                    one = group("Bronze Crusader Helm", left, DEX=dex, Accuracy=accuracy, STR=strength)
                    for text in {groups.named(one), groups.short(one), groups.full(one)}:
                        assert found.setdefault(text, one) == one, text
    assert len(set(found.values())) == 72


def test_the_page_s_name_has_every_word_in_full():
    assert groups.full(group("Bronze Crusader Helm")) == "DEX 5, Accuracy 5, 7 enhancements left" and groups.full(group("Bazlud", 1, Weapon_Attack=2)) == "Weapon Attack 64, 1 enhancement left"


def test_the_order_has_the_clean_average_piece_first_then_what_is_left_and_then_the_totals():
    """The Weapon Def. of shields makes many groups: neighbours stand beside each other."""
    clean = group("Skull Shield")
    others = [group("Skull Shield", Weapon_Def_=-2), group("Skull Shield", Weapon_Def_=1), group("Skull Shield", Weapon_Def_=4), group("Skull Shield", 6, Weapon_Def_=-5), group("Skull Shield", 0)]
    assert sorted(reversed([clean, *others]), key=groups.order) == [clean, *others]


def test_the_clean_average_group_of_a_name():
    assert groups.average("Bazlud") == group("Bazlud") and groups.average("Dark Avenger").totals[3] == ("LUK", 6)
    assert groups.average("Old Gladius") is None and groups.average("Opal") is None


# The tables the groups rest on

def without_a_line(pieces):
    return {piece.kind for piece in pieces if TYPE_OF.get(piece.kind) not in groups.PRIMARY}


def not_a_stat(lines):
    return {stat for stats in lines for stat in stats} - equipment.stat_names()


def twins(pieces):
    """The names of which two records of one kind differ in build: a group could not tell them apart."""
    first = {}
    return {piece.name for piece in pieces if not first.setdefault((piece.name, piece.kind), piece).same_build(piece)}


def test_every_kind_has_a_line_every_word_is_a_stat_and_no_name_has_two_builds_of_one_kind(monkeypatch):
    every = equipment.every()
    assert without_a_line(every) == not_a_stat([*groups.PRIMARY.values(), *groups.ITEMS.values()]) == twins(every) == set()
    assert groups.PRIMARY == OWNERS_LIST and groups.ITEMS == {}
    # each of the three can fail
    bazlud, = equipment.of("Bazlud")
    assert twins([*every, replace(bazlud, id=bazlud.id + 1, stats={"Weapon Attack": 63})]) == {"Bazlud"}
    assert not_a_stat([("Critical Hit",)]) == {"Critical Hit"}
    monkeypatch.delitem(groups.PRIMARY, "Dagger")
    assert without_a_line(every) == {133} and groups.group_of("Bazlud", check("Bazlud")) is None  # never a group in which all are alike


# A line that was not read (criterion 2, its end)

@pytest.mark.parametrize("shown", ["Bone Helm", "Gold Arbion (+2)", "Sapphire Fitted Mail (F)"])
def test_a_covered_or_missing_stat_line_gives_no_numbers(shown):
    """A stat that is not in a check counts as 0, so a line that did not read must never look like one that is not there."""
    crop = CROPS_BY_NAME[shown]
    tops = line_tops(crop)
    assert numbers(frame(crop))[0].stats is not None and len(tops) > 3
    for top in tops[1:]:
        for colour in (90, frame(crop)[top - 2, crop_left(crop)]):  # something over it, and nothing there at all
            pixels = frame(crop)
            pixels[top:top + 11, crop_left(crop):crop_left(crop) + 215] = colour
            assert all(found.stats is None for found in numbers(pixels) or ()), (shown, top)


def crop_left(crop):
    from test_equipment_numbers import corner
    return corner(crop)[0] + 5


def test_a_hover_whose_numbers_did_not_read_has_no_group():
    game = Play()
    rows = [row("Bazlud", 60_000, category="Equip")]
    game.hover(rows, mouse(0, name="Bazlud", stats=None))
    assert game.checks == [] and [d.text for d in labels(game.look(rows))] == ["could not read", "60,000, market -"]


# A group's prices (criteria 1, 3, 5, 7 and 8). Every visit is written by the real store and read back

DAY = prices.DAY
GLOVES, HAT = "Work Gloves", "Bronze Crusader Helm"
COSMETIC = "Puffy Brown Hat"  # it takes no scrolls


def visit(store, seller, day, *rows, title="Made-up wares"):
    """A shop seen for an hour on that day. A row is (its price, sold, what a hover read of it: the arguments of `check`, or None)."""
    began = day * DAY
    one = Visit(seller, title, None, 4, "Free Market <1>", began, began + 3600)
    shown = [Row(name, None, "Equip" if equipment.of(name) else "Etc", price, 1, 0 if sold else 1, sold) for name, price, sold, _ in rows]
    for number in range(0, max(len(shown), 1), 6):
        page = shown[number:number + 6]
        place = "top" if number == 0 else "bottom" if number + 6 >= len(shown) else str(number)
        spots = [(place, k) for k in range(len(page))]
        one.checks.see(page, len(shown) <= 6, spots, began, place, -(-len(shown) // 6), 1)
        for k, (row_, (name, price, sold, given)) in enumerate(zip(page, rows[number:number + 6])):
            if given is not None:
                one.checks.add(replace(check(name, read=began + number + k + 1, price=price, sold=sold, **given), spot=spots[k]))
    one.add(Counter(shown))
    store.write(one, True, [], {})
    return one


def asks(price, name=GLOVES, given=None, **read):
    """A row for sale; `given`: True for one that nobody hovered."""
    return name, price, False, None if given else read


def went(price, name=GLOVES, given=None, **read):
    return name, price, True, None if given else read


UNCHECKED = {"given": True}
NOW = 40.0  # days


def of(store, which, now=NOW, leave_out=None, days=7):
    """A group's prices as (sold, listed), each a value as (price, how, day of its newest price) or the few prices there are."""
    name = which.name
    found = prices.of_group(prices.by_group(name, prices.pieces(store, name, now * DAY - prices.look_back(name, days) * DAY)).get(which), leave_out)
    return tuple((value.price, value.how, round(value.seen / DAY)) if value else few and few.prices for value, few in zip(found.values, found.few))


def test_the_owner_s_work_gloves_have_two_values():
    """Criterion 1."""
    store = Store(":memory:")
    for n, (cheap, dear) in enumerate(((2_000, 1_100_000), (2_200, 1_200_000), (2_400, 1_300_000))):
        visit(store, f"Shop {n}", 38 + n / 2, asks(cheap, Weapon_Def_=n - 1))
        visit(store, f"Shop {n + 3}", 39, asks(dear, Critical_Rate=1, Weapon_Def_=1 - n))
    assert of(store, group(GLOVES)) == (None, (2_200, "listed by 3 shops", 39)) and of(store, group(GLOVES, Critical_Rate=1)) == (None, (1_200_000, "listed by 3 shops", 39))
    assert of(store, group(GLOVES), leave_out="Shop 0") == (None, (2_200, 2_400)) and of(store, group(GLOVES, 4)) == (None, None)


def test_there_are_few_prices_only_where_there_is_no_value():
    store = Store(":memory:")
    for n in range(3):
        visit(store, f"Shop {n}", 39, asks(2_000 + n), *([went(1_000)] if n < 2 else []))
    found = prices.of_group(prices.by_group(GLOVES, prices.pieces(store, GLOVES, 0))[group(GLOVES)])
    assert found.values.sold is None and found.values.listed.price == 2_001 and found.few == (prices.Few((1_000.0, 1_000.0), "sold"), None)


def test_a_row_without_a_check_changes_no_value_and_is_recorded_all_the_same():
    """Criterion 3."""
    store = Store(":memory:")
    for n in range(3):
        visit(store, f"Shop {n}", 39, asks(2_000 + n))
    before = of(store, group(GLOVES))
    for n in range(4):
        visit(store, f"Other {n}", 39, asks(5, **UNCHECKED), went(6, **UNCHECKED))
    visit(store, "Shop 0", 39.1, asks(1, **UNCHECKED), asks(2_000))
    assert before == (None, (2_001, "listed by 3 shops", 39)) == of(store, group(GLOVES))
    assert sorted(line["price"] for line in store.listings(GLOVES)) == [1, *[5] * 4, *[6] * 4, 2_000, 2_000, 2_001, 2_002]
    assert set(prices.by_group(GLOVES, prices.pieces(store, GLOVES, 0))) == {None, group(GLOVES)}


def test_a_database_from_before_the_checks_keeps_every_row_and_has_no_group(tmp_path):
    """Criterion 3."""
    path = tmp_path / "scans.sqlite3"
    database(path, SCHEMA_BEFORE)
    db = sqlite3.connect(path)
    with db:
        db.execute("update listings set name = ?, category = 'Equip'", (GLOVES,))
    db.close()
    for opening in (Store.read_only, Store):
        store = opening(path)
        try:
            found = prices.pieces(store, GLOVES, 0)
            assert set(prices.by_group(GLOVES, found)) == {None} and len(found.listed) == len(found.sold) == 3
        finally:
            store.close()


def test_the_list_in_the_plugin_regroups_what_is_stored(monkeypatch):
    """Criterion 4."""
    store = Store(":memory:")
    for n in range(3):
        visit(store, f"Shop {n}", 39, asks(1_000 + n, HAT, Accuracy=n - 1))
    changes = store._db.total_changes
    assert of(store, group(HAT)) == (None, (1_001,))
    monkeypatch.setitem(groups.PRIMARY, "Hat", ARMOR)
    assert of(store, group(HAT)) == (None, (1_001, "listed by 3 shops", 39)) and store._db.total_changes == changes


def test_two_shops_make_no_value_and_the_judged_shop_is_left_out():
    """Criterion 5."""
    store = Store(":memory:")
    for seller, price in (("Shop A", 410_000), ("Shop B", 320_000), ("Shop B", 500_000)):
        visit(store, seller, 39, *(asks(p, HAT, DEX=1) for p in ((320_000, 500_000) if seller == "Shop B" else (price,))))
    assert of(store, group(HAT, DEX=1)) == (None, (320_000, 410_000))  # a shop has one price, its lowest
    visit(store, "Shop C", 39, asks(350_000, HAT, DEX=1))
    assert of(store, group(HAT, DEX=1), leave_out="Shop C") == (None, (320_000, 410_000))
    assert of(store, group(HAT, DEX=1)) == (None, (350_000, "listed by 3 shops", 39))


@pytest.mark.parametrize("later", [False, True])
def test_a_check_that_ended_does_not_count(later):
    """Criterion 5: in its own visit, or in a later one that had taken it over."""
    store = Store(":memory:")
    first = visit(store, "Shop A", 39, asks(2_000))
    one, = first.checks
    if later:
        second = visit(store, "Shop A", 39.5, asks(2_000, **UNCHECKED))
        second.checks.end(one, 39.6 * DAY)
        store.write(second, True, [], {})
    else:
        first.checks._held[0] = replace(one, ended=39.02 * DAY)
        store.write(first, True, [], {})
    assert of(store, group(GLOVES)) == (None, None)


@pytest.mark.parametrize("ago, counts", [(29, True), (30.02, True), (31, False)])  # a visit is as old as its end, an hour after it began
def test_equipment_that_needs_a_hover_counts_for_thirty_days(ago, counts):
    """Criterion 5. A longer look-back of the player's goes on counting, and every other item keeps its days."""
    store = Store(":memory:")
    for n in range(3):
        visit(store, f"Shop {n}", NOW - ago, asks(2_000 + n))
    assert (of(store, group(GLOVES))[1] is not None) is counts and of(store, group(GLOVES), days=45)[1] is not None
    assert [prices.look_back(GLOVES, days) for days in (1, 7, 30, 45)] == [30, 30, 30, 45] and [prices.look_back("Opal", days) for days in (1, 7, 30)] == [1, 7, 30]


def test_each_value_knows_its_newest_price():
    store = Store(":memory:")
    for n, day in enumerate((12, 30, 25)):
        visit(store, f"Shop {n}", day, asks(2_000 + n), went(1_000 + n))
    assert of(store, group(GLOVES)) == ((1_001, "sold in 3 shops", 30), (2_001, "listed by 3 shops", 30))
    visit(store, "Shop 3", 35, asks(2_003))
    assert of(store, group(GLOVES), leave_out="Shop 3") == ((1_001, "sold in 3 shops", 30), (2_001, "listed by 3 shops", 30)) and of(store, group(GLOVES))[1][2] == 35


def test_the_shop_s_newest_visit_comes_before_the_group():
    """DEX 6 on one day; on the next the shop has that item with other stats only."""
    store = Store(":memory:")
    visit(store, "Shop A", 38, asks(350_000, HAT, DEX=1))
    assert of(store, group(HAT, DEX=1)) == (None, (350_000,))
    visit(store, "Shop A", 39, asks(15_000, HAT))
    assert of(store, group(HAT, DEX=1)) == (None, None) and of(store, group(HAT)) == (None, (15_000,))


def test_a_sold_piece_counts_as_sold_for_its_group_and_in_no_listed_value():
    """Criterion 7."""
    store = Store(":memory:")
    visit(store, "Shop A", 39, went(230_000, HAT, DEX=1), asks(350_000, HAT, DEX=1), went(9, HAT, **UNCHECKED))
    assert of(store, group(HAT, DEX=1)) == ((230_000,), (350_000,)) and of(store, group(HAT)) == (None, None)


def test_two_alike_rows_with_other_stats_count_in_their_own_groups():
    """Criterion 7."""
    store = Store(":memory:")
    visit(store, "Shop A", 39, asks(20_000, HAT), asks(20_000, HAT, DEX=1), asks(20_000, HAT, **UNCHECKED))
    found = prices.by_group(HAT, prices.pieces(store, HAT, 0))
    assert {which and groups.named(which): sum(line["rows"] for line in lines.listed) for which, lines in found.items()} == {"clean, average": 1, "DEX 6, acc 5, 7 left": 1, None: 1}


# The last own price (section 8)

def test_a_cosmetic_piece_has_the_last_own_price_and_equipment_that_needs_a_hover_has_none():
    store, cosmetic = Store(":memory:"), COSMETIC
    own = Visit("Hero A", "Mine", None, 4, "Free Market <1>", DAY, DAY + 60, Counter(Row(name, None, "Equip", 700, 1, 1, False) for name in (cosmetic, GLOVES, "Leaf")))
    own.player = "Hero A"
    store.write(own, True, [], {})
    assert [(last.low, last.high) for last in (prices.own_last(store, name) for name in (cosmetic, GLOVES, "Leaf"))] == [(700, 700), (None, None), (None, None)]


# A sold piece, and later visits, through the plugin (criterion 8). A letter is a Blue Avenger at a price of its own, small when sold; its hover reads its place

AVENGER = "Blue Avenger"


def read(place):
    """The group of the piece whose hover read that place."""
    return groups.group_of(AVENGER, Check(AVENGER, None, 1, 1, numbers_of(place), 0, None, None, None, 1.0))


def lines_of(store, day=NOW, days=30):
    """The item's pieces as the page's two tables have them: for each group what sold, as (thousands, day), and what is for sale, in thousands. None: not checked."""
    found = prices.by_group(AVENGER, prices.pieces(store, AVENGER, (day - days) * DAY))
    return {which: ([(round(one["price"] / 1000), int(one["time"] // DAY)) for one in lines.sold for _ in range(one["rows"])],
                    [round(one["price"] / 1000) for one in lines.listed for _ in range(one["rows"])]) for which, lines in found.items()}


A, B = 65, 66  # the letters' prices, in thousands


def test_a_checked_row_that_sells_in_its_slot_counts_as_sold_at_once_beside_an_alike_one():
    shop = visits_of((1, "BB", (1, 2)), (2, "bB"))
    assert lines_of(shop.store, 3) == {read(1): ([(B, 2)], []), read(2): ([], [B])}


@pytest.mark.parametrize("hover, given, checks", [((), {}, 1), ((1,), {"title": ""}, 2)], ids=["taken over", "not taken over, and hovered again"])
def test_for_sale_then_sold_then_seen_sold_again_is_one_sale_of_the_second_visit(hover, given, checks):
    """A visit whose title never reads takes nothing over; the piece is known again by its shop, price, stats and enhancements left."""
    shop = visits_of((1, "AB", (1,)), (2, "aB"), (3, "aB", hover, given))
    assert shop.rows_of("select count(distinct read) from checks") == [(checks,)]
    assert lines_of(shop.store, 4) == {read(1): ([(A, 2)], []), None: ([], [B])}


@pytest.mark.parametrize("later", ["AB", "aB"])
@pytest.mark.parametrize("ends_in", [1, 2, 3])
def test_a_check_that_ended_in_any_visit_counts_neither_as_sold_nor_as_for_sale(ends_in, later):
    shop = visits_of((1, "AB", (1,)), (2, later), (3, later))
    there = ([], [A]) if later == "AB" else ([(A, 2)], [])
    assert lines_of(shop.store, 4) == {read(1): there, None: ([], [B])}
    shop.store._db.execute("update checks set ended = 1 where visit = ?", (ends_in,))
    if ends_in < 3:  # as the plugin has it: a visit after the end takes nothing over
        shop.store._db.execute("delete from checks where visit > ?", (ends_in,))
    assert lines_of(shop.store, 4) == {None: (there[0], [*there[1], B])}


def test_a_piece_first_seen_sold_before_the_look_back_is_no_sale_though_it_is_seen_again_today():
    shop = visits_of((1, "AB", (1,)), *((day, "aB") for day in (2, 8, 14, 20, 26, 32, 33)))
    assert lines_of(shop.store, 33.5) == {None: ([], [B])} and lines_of(shop.store, 31.5)[read(1)] == ([(A, 2)], [])


def test_a_piece_on_a_page_not_opened_is_listed_again_once_the_page_is_seen():
    shop = visits_of((1, "ABCDEF|GHIJKL|M", (7,)), (2, "ABCDEF"))
    assert read(7) not in lines_of(shop.store, 3)
    shop.come(3, "ABCDEF|GHIJKL|M")
    assert lines_of(shop.store, 4)[read(7)] == ([], [ord("G")])  # with no new hover


def test_a_sold_row_without_a_check_is_in_no_group():
    assert lines_of(visits_of((1, "aB", (2,))).store, 2) == {None: ([(A, 1)], []), read(2): ([], [B])}


def test_another_piece_at_the_price_of_a_sold_one_is_in_no_group():
    """For sale, sold, and another put up in its slot at its price: section 4, "what sold does not come back"."""
    shop = visits_of((1, "AA", (1, 2)), (2, "Aa"), (3, "AA"))
    assert lines_of(shop.store, 4) == {read(1): ([], [A]), read(2): ([(A, 2)], []), None: ([], [A])}


def test_the_shop_s_newest_visit_with_another_group_of_the_item_takes_the_older_one_s_place():
    shop = visits_of((1, "AB", (1, 2)), (2, "CB", (1,)))
    assert lines_of(shop.store, 3) == {read(1): ([], [ord("C")]), read(2): ([], [B])}


def test_two_alike_sold_pieces_with_other_stats_hovered_in_two_visits_are_two():
    shop = visits_of((1, "aa", (1,)), (2, "aa", (2,)))
    assert lines_of(shop.store, 3) == {read(1): ([(A, 1)], []), read(2): ([(A, 1)], [])}


def test_one_piece_in_three_visits_is_one_piece_of_one_shop():
    shop = visits_of((1, "AB", (1,)), (2, "AB"), (3, "AB"))
    assert lines_of(shop.store, 4) == {read(1): ([], [A]), None: ([], [B])}
    assert prices.of_group(prices.by_group(AVENGER, prices.pieces(shop.store, AVENGER, 0))[read(1)]).few == (None, prices.Few((65_000.0,), "listed"))


def test_in_made_up_shops_each_line_of_the_page_s_tables_is_in_one_group_or_not_checked():
    rnd, seen = random.Random(7), Counter()
    for turn in range(40):
        shop, rows = Shop(), [rnd.choice("AB") for _ in range(rnd.randint(1, 6))]
        for day in range(1, 5):
            rows = [one.lower() if rnd.random() < 0.3 else one for one in rows if one.isupper() or rnd.random() < 0.6] + [rnd.choice("AB") for _ in range(rnd.choice((0, 0, 1)))]
            rows = rows[:6] or ["A"]
            shop.come(day, "".join(rows), [k for k in range(1, len(rows) + 1) if rnd.random() < 0.5])
        records = prices.checked(shop.store, AVENGER, 4.5 * DAY)
        found = prices.by_group(AVENGER, prices.pieces(shop.store, AVENGER, 4.5 * DAY - prices.EQUIPMENT_DAYS * DAY))
        page = {one: prices.piece(records, one, 4.5 * DAY) for one in records.groups if one is not None}
        nobody = prices.piece(records, None, 4.5 * DAY)
        assert nobody["listings"] == nobody["sold"] == [] and nobody["summary"]["listed"] is None and nobody["history"] == {"listed": [], "sold": []}  # a piece that is not known has none of the lines not checked
        for which, table in (("sold", [line for one in page.values() for line in one["sold"]] + [line for line in nobody["unchecked"] if line.get("sold")]),
                             ("listed", [line for one in page.values() for line in one["listings"]] + [line for line in nobody["unchecked"] if not line.get("sold")])):
            lines = [line for one in found.values() for line in getattr(one, which)]
            assert Counter((line["each"], line["time"], line["check"], line["rows"]) for line in lines) == Counter((line["each"], line["time"], line["check"], line["rows"]) for line in table)
            seen[which] += len(table)
        for group_, one in found.items():
            assert all((None if line["check"] is None else groups.group_of(AVENGER, line["check"])) == group_ for line in [*one.sold, *one.listed])
        names = [name_of(line["check"]) for one in found.values() for line in [*one.sold, *one.listed] if line["check"]]
        assert len(names) == len(set(names)), "a piece is for sale twice, or for sale and sold"
    assert min(seen.values()) > 40


# The words beside a row (section 6)

LONG_AGO, NEWER = prices.MarketValue(1_000_000, "listed by 3 shops", "listed", 28 * DAY), prices.MarketValue(1_200_000, "sold in 3 shops", "sold", 37 * DAY)
NOBODY = prices.FewPrices(None, None)


@pytest.mark.parametrize("values, few, own, sold, expected", [
    ((None, LONG_AGO), NOBODY, False, False, prices.Words(("880K, market listed 1.00M, 12d ago", "880K, market listed 1.00M", "market listed 1.00M", "listed 1.00M"))),
    ((NEWER, LONG_AGO), NOBODY, False, True, prices.Words(("880K, market sold 1.20M, 3d ago", "880K, market sold 1.20M", "market sold 1.20M", "880K"))),
    ((NEWER, LONG_AGO), NOBODY, True, False, prices.Words(("880K",), (
        "market sold 1.20M, 3d ago, listed 1.00M, 12d ago", "market sold 1.20M, listed 1.00M", "sold 1.20M, listed 1.00M"), ("market sold 1.20M", "sold 1.20M"),
        ("880K, market sold 1.20M", "market listed 1.00M"))),
    ((None, None), prices.FewPrices(None, prices.Few((320_000, 410_000), "listed")), False, False, prices.Words(("880K, 2 shops list 320K-410K", "2 shops list 320K-410K"))),
    ((None, None), prices.FewPrices(prices.Few((241_000,), "sold"), prices.Few((5,), "listed")), True, True, prices.Words(("880K, 1 shop sold 241K", "1 shop sold 241K"))),
    ((None, None), prices.FewPrices(None, prices.Few((5, 5), "listed")), False, False, prices.Words(("880K, 2 shops list 5", "2 shops list 5"))),
    ((None, None), prices.FewPrices(None, prices.Few((5,), "listed")), False, False, prices.Words(("880K, 1 shop lists 5", "1 shop lists 5"))),
    ((None, None), NOBODY, False, False, prices.Words(("880K, market -",)))])
def test_the_words_of_a_group_s_prices(values, few, own, sold, expected):
    assert prices.value_words(880_000, prices.Values(*values), False, own, sold, few, 40 * DAY) == expected


@pytest.mark.parametrize("hours, age", [(23.9, ""), (24, ", 1d ago"), (47.9, ", 1d ago"), (48, ", 2d ago")])
def test_an_age_is_said_from_one_day_on(hours, age):
    value = replace(LONG_AGO, seen=40 * DAY - hours * 3600)
    assert prices.value_words(5, prices.Values(None, value), False, now=40 * DAY).beside[0] == f"5, market listed 1.00M{age}"
    assert prices.value_words(5, prices.Values(None, value), False).beside[0] == "5, market listed 1.00M"  # every other item's has none
    assert prices.average_words(value, 40 * DAY) == ((f"clean, average: listed 1.00M{age}",) if age else ()) + ("clean, average: listed 1.00M",)


# On the game (criteria 6, 9 and 10). Bronze Crusader Helm: clean and average, DEX 7 and DEX 8 have values, DEX 6 has two shops' prices; Hero's Gladius with 71 attack sold once

GLADIUS, ME = "Hero's Gladius", "Hero A"
DEX_7 = ["-12%", "880K, market sold 1.00M, 12d ago", "clean, average: sold 15,000, 3d ago"]
DEX_6 = ["DEX 6, 7 left", "2 shops sold 320K-410K", "clean, average: sold 15,000, 3d ago"]


def market(seen=went):
    """`seen`: whether the pieces were seen sold (`went`) or for sale (`asks`), but for DEX 8, which has both values, and the one sold Gladius."""
    store = Store(":memory:")
    for seller, ago, *rows in (
            *((f"Clean {n}", 3.1, seen(14_000 + 1000 * n, HAT)) for n in range(3)), *((f"Dear {n}", 12.1, seen(900_000 + 100_000 * n, HAT, DEX=2)) for n in range(3)),
            *((f"Both {n}", 4.1, asks(2_000_000, HAT, DEX=3), went(1_900_000, HAT, DEX=3)) for n in range(3)),
            ("Few 1", 2.1, seen(320_000, HAT, DEX=1)), ("Few 2", 2.1, seen(410_000, HAT, DEX=1)), ("Few 3", 5.1, went(241_000, GLADIUS, left=0, Weapon_Attack=9))):
        visit(store, seller, NOW - ago, *rows)
    return store


def for_sale():
    """The same shops with their pieces still for sale: listed values, and of DEX 8 a sold one too."""
    return market(asks)


def over(k, name=HAT, left=None, into=10, unread=False, maker=False, **added):
    """The description of a piece while the hand is on row k; `maker`: with the line that names who made it."""
    one = check(name, left, **added)
    return pointed(k, into, name=name, stats=None if unread else one.stats, slots=one.slots, maker=maker)


def kit(price, name=HAT, sold=False):
    return row(name, price, 0 if sold else 1, sold=sold, category="Equip")


def shop_with(*pieces, store=None, seller="Seller D", **given):
    """A shop whose rows were each hovered, and its rows. A piece is a row and what its hover reads, None for one that was not hovered."""
    game = Play(store or market(), now=NOW * DAY)
    rows = [one for one, _ in pieces]
    for k, (one, reads) in enumerate(pieces):
        if reads is not None:
            game.hover(rows, over(k, one["name"], **reads), seller=seller, **given)
    return game, rows


def beside(drawn, k):
    return [d for d in labels(drawn) if 206 + 40 * k <= d.y < 242 + 40 * k]


def words(drawn, rows):
    return [[d.text for d in beside(drawn, k)] for k in range(rows)]


EVERY = ((kit(880_000), {"DEX": 2}), (kit(350_000), {"DEX": 1}), (kit(230_000, GLADIUS), {"left": 0, "Weapon_Attack": 9}), (kit(60_000, GLOVES), {}),
         (kit(1_200_000), None), (kit(1_200_001), {"unread": True}))


@pytest.mark.parametrize("own", [False, True])
@pytest.mark.parametrize("sold", [False, True])
def test_every_line_of_the_table(own, sold):
    """Criterion 6."""
    seller = ME if own else "Seller D"
    game, rows = shop_with(*((kit(one["price"], one["name"], sold), reads) for one, reads in EVERY), seller=seller)
    drawn = game.look(rows, seller=seller)
    assert words(drawn, 6) == [DEX_7[sold:], DEX_6, ["71 attack, 0 left", "230K, 1 shop sold 241K"], ["clean, average", "60,000, market -"],
                               ["hover to check", "1.20M, market -"], ["could not read", "1.20M, market -"]]
    for k in range(6):
        found, two = beside(drawn, k), k < 2
        assert [round(d.y - 40 * k, 1) for d in found] == ([210.4] * (len(found) - 1) + [224] if two else [218] * len(found))
        assert min(d.x for d in found) == found[0].x == 339 and (not two or found[-1].x == 339)
    dark = (main.SOLD_TEXT, main.SOLD_BACKING)
    for k in range(4):
        shown = [(d.colour, d.background) for d in beside(drawn, k) if not d.text.endswith("%")]
        assert set(shown) == ({dark} if sold else {(main.BLACK, main.WHITE)})
    if not sold:
        assert beside(drawn, 0)[0].colour == (main.BLACK if own else main.GOOD_FULL)


@pytest.mark.parametrize("own, reads, price, expected", [
    (False, {}, 12_000, ["-20%", "12,000, market sold 15,000, 3d ago"]), (True, {}, 12_000, ["-20%", "12,000", "market sold 15,000, 3d ago, listed -"]),
    (False, {"DEX": 3}, 950_000, ["-50%", "950K, market sold 1.90M, 4d ago", "clean, average: sold 15,000, 3d ago"]),
    (True, {"DEX": 3}, 950_000, ["-50%", "950K", "market sold 1.90M, listed 2.00M"]),
    (False, {"DEX": 4}, 950_000, ["DEX 9, acc 5, 7 left", "950K, market -", "clean, average: sold 15,000, 3d ago"])])
def test_a_clean_average_piece_and_uneven_ones_in_both_shops(own, reads, price, expected):
    seller = ME if own else "Seller D"
    game, rows = shop_with((kit(price), reads), seller=seller)
    assert words(game.look(rows, seller=seller), 1) == [expected]


AVERAGE_ASKS = "clean, average: listed 15,000, 3d ago"


@pytest.mark.parametrize("sold", [False, True])
def test_pieces_that_were_only_seen_for_sale_have_no_price_beside_another_player_s_rows(sold):
    """The owner, 22 and 23 December 2026. The piece keeps its name, which says more than `-`; the values, the few prices and the second line go."""
    pieces = *EVERY[:3], (kit(12_000), {}), *EVERY[4:]
    game, rows = shop_with(*((kit(one["price"], one["name"], sold), reads) for one, reads in pieces), store=for_sale())
    drawn = game.look(rows)
    assert words(drawn, 6) == [["DEX 7, acc 5, 7 left", "880K, market -"], ["DEX 6, acc 5, 7 left", "350K, market -"], ["71 attack, 0 left", "230K, 1 shop sold 241K"],
                               ["clean, average", "12,000, market -"], ["hover to check", "1.20M, market -"], ["could not read", "1.20M, market -"]]
    assert "list" not in " ".join(d.text for d in labels(drawn)) and panel(drawn)[-1] == "Seller D's shop: 0 good deals, 0 bad deals on screen"


OWN_PIECES = (880_000, {"DEX": 2}), (350_000, {"DEX": 1}), (12_000, {}), (950_000, {"DEX": 3})


@pytest.mark.parametrize("sold", [False, True])
def test_pieces_that_were_only_seen_for_sale_beside_the_own_shop_s_rows(sold):
    """Both kinds stand there with their words, and the percent asks for a sold value all the same. Without one the piece's name stands in its place, as in
    another player's shop, or nothing would say what the listed value is for."""
    game, rows = shop_with(*((kit(price, sold=sold), reads) for price, reads in OWN_PIECES), store=for_sale(), seller=ME)
    drawn = game.look(rows, seller=ME)
    assert words(drawn, 4) == [
        ["DEX 7, 7 left", "880K, market listed 1.00M", AVERAGE_ASKS], ["DEX 6, 7 left", "2 shops list 320K-410K", AVERAGE_ASKS],
        ["clean, average", "12,000", "market sold -, listed 15,000, 3d ago"], ["-50%", "950K", "market sold 1.90M, listed 2.00M"][sold:]]
    looks = {(d.colour, d.background) for d in labels(drawn)}
    assert looks == {(main.SOLD_TEXT, main.SOLD_BACKING) if sold else (main.BLACK, main.WHITE)}


@pytest.mark.parametrize("sold, text_size, expected", [
    (False, 0.7, [["DEX 7, acc 5, 7 left", "880K, market listed 1.00M, 12d ago", AVERAGE_ASKS], ["clean, average", "12,000", "market sold -, listed 15,000, 3d ago"]]),
    (True, 0.7, [["DEX 7, acc 5, 7 left", "880K, market listed 1.00M, 12d ago", AVERAGE_ASKS], ["clean, average", "12,000", "market sold -, listed 15,000, 3d ago"]]),
    (False, 1.2, [["DEX 7, 7 left", "market listed 1.00M", AVERAGE_ASKS[:-8]], ["clean, average", "12,000", "market sold -, listed 15,000"]]),
    (True, 1.2, [["DEX 7, 7 left", "market listed 1.00M", AVERAGE_ASKS[:-8]], ["clean, average", "12,000", "market sold -, listed 15,000"]]),
    (False, 1.35, [["DEX 7, 7 left", "listed 1.00M"], ["clean, average", "listed 15,000"]]),
    (False, 1.5, [["DEX 7, 7 left", "listed 1.00M"], ["sold -, listed 15,000"]]),
    (True, 1.5, [["880K, market listed 1.00M"], ["market listed 15,000"]]),
    (False, 2.5, [["listed 1.00M"], ["listed 15,000"]]), (True, 2.5, [["DEX 7, 7 left"], ["clean, average"]])])
def test_what_gives_way_in_the_own_shop_beside_a_piece_that_was_only_seen_for_sale(sold, text_size, expected):
    """The age, the row's own price, the name's long form, "sold -", and the name; last the listed value. A sold row keeps "market", or it would read as its own price."""
    game, rows = shop_with(*((kit(price, sold=sold), reads) for price, reads in OWN_PIECES[::2]), store=for_sale(), seller=ME)
    assert words(game.look(rows, seller=ME, text_size=text_size), 2) == expected


def test_the_name_stands_above_the_listed_value_alone_where_the_window_is_too_narrow_for_both():
    game, rows = shop_with((kit(12_000, sold=True), {}), store=for_sale(), seller=ME)
    game.area = Area(100, 50, 400, 400, "", 1)
    assert words(game.look(rows, seller=ME), 1) == [["clean, average", "12,000", "market listed 15,000"]]


@pytest.mark.parametrize("sold", [False, True])
def test_the_name_takes_no_listed_value_s_room_in_the_own_shop(sold):
    """At every width and text size a row whose piece was only seen for sale has that value wherever it had it without the name, and never the sign as well as the name."""
    game, rows = shop_with(*((kit(price, sold=sold), reads) for price, reads in OWN_PIECES[::2]), store=for_sale(), seller=ME)
    named = 0
    for text_size in [0.6 + 0.1 * n for n in range(20)]:
        for width in range(230, 513, 12):
            game.area = Area(100, 50, width, 400, "", 1)
            with_it, without = (words(game.look(rows, seller=ME, text_size=text_size, seconds=0, settings={"show_checks": marks}), 2) for marks in (True, False))
            for one, bare, value in zip(with_it, without, ("listed 1.00M", "listed 15,000")):
                assert (value in " ".join(one)) == (value in " ".join(bare)) and "-" not in one, (text_size, width, one, bare)
                named += any("left" in text or text == "clean, average" for text in one)
    assert named > 100


@pytest.mark.parametrize("sold", [False, True])
def test_the_hovered_piece_of_the_own_shop_keeps_its_name_beside_its_listed_value(sold):
    """The description leaves room for one line from 3 pixels down, and for two from 9."""
    found = []
    for down in range(36):
        game, rows = Play(for_sale(), now=NOW * DAY), [kit(1), kit(12_000, sold=sold), kit(2)]
        found.append((down, words(game.hover(rows, over(1, into=down), pictures=3, seller=ME), 3)[1]))
    one_line = ["clean, average", "market listed 15,000" if sold else "sold -, listed 15,000"]
    assert [(some[0][0], some[-1][0], said) for said, some in ((said, list(some)) for said, some in groupby(found, key=lambda one: one[1]))] == [
        (0, 2, []), (3, 8, one_line), (9, 35, ["clean, average", "12,000", "market sold -, listed 15,000, 3d ago"])]


def test_one_sale_beside_a_listed_value_is_told_in_another_player_s_shop():
    """Three shops ask for such a piece and one sold it: the row has the one sale, by its number, and the own shop the listed value."""
    store = for_sale()
    visit(store, "Shop 3", NOW - 3, went(9_000, HAT))
    for seller, expected in (("Seller D", ["clean, average", "12,000, 1 shop sold 9,000"]), (ME, ["clean, average", "12,000", "market sold -, listed 15,000, 3d ago"])):
        game, rows = shop_with((kit(12_000), {}), store=store, seller=seller)
        assert words(game.look(rows, seller=seller), 1) == [expected]


def test_without_the_marks_a_piece_with_no_sold_value_has_the_sign_in_place_of_its_name():
    for own, expected in ((False, ["-", "880K, market -"]), (True, ["-", "880K, market listed 1.00M, 12d ago", AVERAGE_ASKS])):
        seller = ME if own else "Seller D"
        game, rows = shop_with((kit(880_000), {"DEX": 2}), (kit(5), None), store=for_sale(), seller=seller)
        assert words(game.look(rows, seller=seller, settings={"show_checks": False}), 2) == [expected, ["-", "5, market -"]]


def test_without_a_value_of_the_clean_average_piece_an_uneven_one_stands_as_any_item_does():
    store = Store(":memory:")
    for n in range(3):
        visit(store, f"Dear {n}", NOW - 12.1, went(1_000_000, HAT, DEX=2))
    for own, expected in ((False, DEX_7[:2]), (True, ["-12%", "880K", "market sold 1.00M, 12d ago, listed -"])):
        seller = ME if own else "Seller D"
        game, rows = shop_with((kit(880_000), {"DEX": 2}), store=store, seller=seller)
        assert words(game.look(rows, seller=seller), 1) == [expected]


def test_two_shops_make_no_percent_and_the_shop_s_own_price_is_in_neither():
    """Criterion 5, on the game."""
    game, rows = shop_with((kit(350_000), {"DEX": 1}), seller="Few 1")
    assert words(game.look(rows, seller="Few 1"), 1) == [["DEX 6, 7 left", "350K, 1 shop sold 410K", DEX_6[2]]]
    game, rows = shop_with((kit(12_000), {}), seller="Clean 0")
    assert words(game.look(rows, seller="Clean 0"), 1) == [["12,000, 2 shops sold 15,000-16,000"]]


def test_the_days_of_the_player_s_setting_count_only_where_they_are_more():
    game, rows = shop_with((kit(880_000), {"DEX": 2}))
    assert [words(game.look(rows, settings={"lookback_days": days}), 1)[0] for days in (1, 7, 30, 60)] == [DEX_7] * 4
    game.now += 25 * DAY  # 37 days old, and that of the clean one 28
    game.hover(rows, over(0, DEX=2))
    assert words(game.look(rows), 1)[0] == ["DEX 7, acc 5, 7 left", "880K, market -", "clean, average: sold 15,000, 28d ago"]
    assert words(game.look(rows, settings={"lookback_days": 45}), 1)[0][1] == "880K, market sold 1.00M, 37d ago"


# With no write in between, one check and one group for each row

def test_a_check_that_is_made_changes_and_ends_changes_all_the_words_at_once():
    game = Play(market(), now=NOW * DAY)
    rows, asks_ = [kit(880_000), kit(350_000)], ["hover to check", "880K, market -"]
    first, changes = words(game.look(rows), 2), game.store.changes
    game.hover(rows, over(0, DEX=1))
    second = words(game.look(rows), 2)
    game.hover(rows, over(0, DEX=2))
    third = words(game.look(rows), 2)
    game.look([kit(870_000), rows[1]])
    fourth = words(game.look([kit(870_000), rows[1]]), 2)
    fifth = words(game.look(rows), 2)
    assert game.store.changes == changes
    assert [found[0] for found in (first, second, third, fourth, fifth)] == [
        asks_, DEX_6, DEX_7, ["hover to check", "870K, market -"], asks_]
    assert {tuple(found[1]) for found in (first, second, third, fourth, fifth)} == {("hover to check", "350K, market -")}


def test_a_check_taken_over_gives_the_words_of_its_group():
    game, rows = shop_with((kit(880_000), {"DEX": 2}))
    game.show(None, 3)
    game.show(None, JOIN + 1)
    before, changes = words(game.look(rows, title=""), 1), game.store.changes
    assert before == [["hover to check", "880K, market -"]] and words(game.look(rows), 1) == [DEX_7] and game.store.changes == changes


def test_alike_rows_have_the_words_of_their_own_checks():
    """Criterion 7."""
    game, rows = Play(market(), now=NOW * DAY), [kit(880_000)] * 3
    game.look(rows)
    changes = game.store.changes
    game.hover(rows, over(0, DEX=2))
    assert words(game.look(rows), 3) == [DEX_7, *[["hover to check", "880K, market -"]] * 2]
    game.hover(rows, over(1, DEX=1))
    game.hover(rows, over(2))
    drawn = game.look(rows)
    assert words(drawn, 3) == [DEX_7, DEX_6, ["+5767%", "880K, market sold 15,000, 3d ago"]] and game.store.changes == changes
    selling = [rows[0], kit(880_000, sold=True), rows[2]]
    assert words(game.look(selling), 3) == [DEX_7, DEX_6, words(drawn, 3)[2]]


def test_a_check_of_what_sold_here_is_not_given_to_the_piece_that_stands_there_now():
    game, rows = shop_with((kit(880_000, sold=True), {"DEX": 2}))
    game.look([kit(5)])
    drawn = game.look([kit(880_000, sold=True)])
    assert words(drawn, 1) == [["hover to check", "880K, market -"]]


# The mouse, the text's size and the settings (criteria 6 and 10)

def by_height(reads, price, own, unread=False):
    """What the second of three rows of one item says while the mouse is on it, by how far down that row it is: (from, to, the texts). `unread`: a word of the
    description did not read, so that `descriptions` gives its place with another width."""
    found = []
    for down in range(36):
        game, seller = Play(market(), now=NOW * DAY), ME if own else "Seller D"
        rows = [kit(1), kit(price), kit(2)]
        one = over(1, into=down, **reads)
        whole = ({"name": HAT, "equipment": None, "improved": 0, "gender": None, "at_edge": False, "place": [*one["place"][:2], 150, 14]},) if unread else None
        drawn = game.hover(rows, one, pictures=3, seller=seller, whole=whole)
        found.append((down, words(drawn, 3)[1]))
    return [(some[0][0], some[-1][0], said) for said, some in ((said, list(some)) for said, some in groupby(found, key=lambda one: one[1]))]


@pytest.mark.parametrize("own", [False, True])
@pytest.mark.parametrize("maker", [False, True])
@pytest.mark.parametrize("unread", [False, True])
def test_the_hovered_row_says_at_once_what_the_hover_was_good_for(own, maker, unread):
    """Also between alike rows, where only the hand's point says whether the box begins with its maker's line."""
    assert by_height({"DEX": 2, "maker": maker}, 880_000, own, unread) == [(0, 2, ["-12%"]), (3, 8, DEX_7[:2]), (9, 35, DEX_7)]
    assert by_height({"DEX": 1, "maker": maker}, 350_000, own, unread) == [(0, 2, []), (3, 8, DEX_6[:2]), (9, 35, DEX_6)]


def test_both_lines_stay_while_the_cost_to_make_is_beside_the_description():
    store = Store(":memory:")
    for n in range(3):
        visit(store, f"Clean {n}", NOW - 1.1, asks(11_000 + n, AVENGER), went(11_000 + n, AVENGER))
    game = Play(store, now=NOW * DAY)
    for name, each in SCROLLS.items():
        for n in range(3):
            listed(store, f"Scrolls {n}", name, each, NOW * DAY - 100)
    rows, place = [kit(1), kit(1_200_000, AVENGER), kit(2)], [120, 156 + 40 + 9 + 36, 224, 200]
    one = {**pointed(1, 9), "gender": "F", "type": "Outfit"}
    for _ in range(4):
        drawn = game.look(rows, one, whole=({**described(), "place": place},))
    assert words(drawn, 3)[1] == ["DEX 9, LUK 10, 0 left", "1.20M, market -", "clean, average: sold 11,001, 1d ago"]
    cost, = [d for d in labels(drawn) if d.text.startswith("Cost to make")]
    assert cost.y == 50 + place[1] and cost.x > 100 + place[0] + 224


def test_nothing_passes_the_area_s_edges_and_the_prices_stay_up_to_a_text_size_of_132_percent():
    """Criterion 10."""
    for sold in (False, True):
        for seller in ("Seller D", ME):
            game, rows = shop_with(*((kit(one["price"], one["name"], sold), reads) for one, reads in EVERY), seller=seller)
            for text_size in [0.6 + 0.04 * n for n in range(18)] + [1.32, 1.33, 1.5, 2, 2.5]:
                drawn = game.look(rows, seller=seller, text_size=text_size, seconds=0)
                for d in labels(drawn):
                    assert d.x + main.wide(d.text, d.text.endswith("%")) * d.size <= 612 + 1e-9 and d.y + main.TALL * d.size <= 450 + 1e-9
                found = [" ".join(one) for one in words(drawn, 6)]
                if text_size <= 1.32:
                    assert "sold 1.00M" in found[0] and "2 shops sold 320K-410K" in found[1] and "1 shop sold 241K" in found[2], (text_size, found)
                    assert all("clean, average: sold 15,000" in one for one in found[:2]) and (sold or "-12%" in found[0])
                else:
                    assert not any("clean, average:" in one for one in found)


@pytest.mark.parametrize("text_size, expected", [
    (0.8, [["-12%", "880K, market sold 1.00M, 12d ago"], ["DEX 6, acc 5, 7 left", "350K, 2 shops sold 320K-410K"], ["71 attack, 0 left", "230K, 1 shop sold 241K"],
           ["clean, average", "60,000, market -"]]),
    (1.1, [["-12%", "880K, market sold 1.00M"], ["DEX 6, 7 left", "2 shops sold 320K-410K"], ["71 attack, 0 left", "1 shop sold 241K"], ["clean, average", "60,000, market -"]]),
    (1.3, [["-12%", "880K, market sold 1.00M"], ["350K, 2 shops sold 320K-410K"], ["230K, 1 shop sold 241K"], ["clean, average"]]),
    (1.9, [["-12%", "sold 1.00M"], ["DEX 6, acc 5, 7 left"], ["1 shop sold 241K"], ["clean, average"]])])
def test_what_gives_way_first_where_the_text_is_large(text_size, expected):
    """The group's name goes before its few prices, and stands alone where they have no room, or where there is only what the row shows itself."""
    game, rows = shop_with(*EVERY)
    second = [DEX_7[2]] if text_size < 1.2 else [DEX_7[2][:-8]] if text_size < 1.32 else []
    found = words(game.look(rows, text_size=text_size), 4)
    assert found == [expected[0] + second, expected[1] + second, *expected[2:]]


def test_each_setting_takes_only_its_own_words_away():
    game, rows = shop_with(*EVERY)
    drawn = {name: words(game.look(rows, settings={name: False}, seconds=0), 6) for name in ("show_checks", "show_values", "show_deals", "show_own_prices")}
    whole = words(game.look(rows), 6)
    assert drawn["show_own_prices"] == whole and drawn["show_deals"] == [whole[0][1:], *whole[1:]]
    assert drawn["show_checks"] == [whole[0], ["-", "350K, 2 shops sold 320K-410K", DEX_6[2]], *(["-", *said[1:]] for said in whole[2:])]
    assert drawn["show_values"] == [["-12%"], ["DEX 6, acc 5, 7 left"], ["71 attack, 0 left"], ["clean, average"], ["hover to check"], ["could not read"]]


# Pieces that are special (criterion 9)

def test_a_cosmetic_piece_is_priced_by_its_name_without_a_hover():
    store = Store(":memory:")
    own = Visit(ME, "Mine", None, 4, "Free Market <1>", 36 * DAY, 36 * DAY + 60, Counter([Row(COSMETIC, None, "Equip", 700, 1, 1, False)]))
    own.player = ME
    store.write(own, True, [], {})
    for n in range(3):
        visit(store, f"Shop {n}", NOW - 2, went(1_000, COSMETIC, **UNCHECKED))
    game = Play(store, now=NOW * DAY)
    assert words(game.look([kit(880, COSMETIC)]), 1) == [["-12%", "880, market sold 1,000", "yours 700, 3d ago"]]


def test_a_piece_whose_number_of_enhancements_nobody_knows_has_a_group_and_no_second_line():
    game, rows = shop_with((kit(500, "Old Gladius"), {"left": 7}))
    assert words(game.look(rows), 1) == [["10 attack, 7 left", "500, market -"]]


def test_the_two_blue_moons_never_share_a_value():
    store = Store(":memory:")
    for n in range(3):
        visit(store, f"Shop {n}", NOW - 0.5, went(1_000, "Blue Moon", kind=104))
    game, rows = Play(store, now=NOW * DAY), [kit(880, "Blue Moon"), kit(881, "Blue Moon")]
    for k, kind in enumerate((103, 104)):
        one = check("Blue Moon", kind=kind)
        game.hover(rows, pointed(k, 10, name="Blue Moon", stats=one.stats, slots=one.slots))
    first, second = words(game.look(rows), 2)
    assert first[1:] == ["880, market -"] and second == ["-12%", "881, market sold 1,000"]


def test_an_uneven_blue_moon_has_the_price_of_the_clean_average_one_of_its_own_kind():
    store = Store(":memory:")
    for n in range(3):
        visit(store, f"Shop {n}", NOW - 0.5, went(1_000, "Blue Moon", kind=104))
    game, rows = Play(store, now=NOW * DAY), [kit(880, "Blue Moon"), kit(881, "Blue Moon")]
    for k, (kind, added) in enumerate(((103, {"INT": 1}), (104, {"LUK": 1}))):
        one = check("Blue Moon", kind=kind, **added)
        game.hover(rows, pointed(k, 10, name="Blue Moon", stats=one.stats, slots=one.slots))
    assert words(game.look(rows), 2) == [["INT 1, 5 left", "880, market -"], ["LUK 4, 7 left", "881, market -", "clean, average: sold 1,000"]]


def test_the_records_of_an_item_are_read_once_for_all_its_groups_and_not_again_until_a_write(monkeypatch):
    game, rows = shop_with(*EVERY[:2], (kit(12_000), {}))
    asked, real = [], prices.pieces
    monkeypatch.setattr(prices, "pieces", lambda store, name, *given: asked.append(name) or real(store, name, *given))
    game.now += 100  # past the minute for which prices are kept
    for _ in range(20):
        game.look(rows, seconds=0.1)
    assert asked == [HAT]


def test_a_write_of_the_open_shop_reads_no_item_again_and_one_of_another_shop_does(monkeypatch):
    """A shop is written every 10 seconds while it is open, and its own prices are in no value beside its rows."""
    game, rows = shop_with(*EVERY[:2], (kit(12_000), {}))
    asked, real = [], prices.pieces
    monkeypatch.setattr(prices, "pieces", lambda store, name, *given: asked.append(name) or real(store, name, *given))
    before, changes = words(game.look(rows), 3), game.store.changes
    asked.clear()
    assert [words(game.look(rows), 3) for _ in range(100)] == [before] * 100 and game.store.changes >= changes + 2 and asked == []
    visit(game.store, "Dear 3", NOW - 1.1, went(1_300_000, HAT, DEX=2))
    assert words(game.look(rows), 1) == [["-16%", "880K, market sold 1.05M, 1d ago", DEX_7[2]]] and asked == [HAT]
    game.now += main.KEPT  # what was read is never used for longer than a minute
    game.look(rows)
    assert asked == [HAT] * 2


def test_the_prices_kept_for_one_shop_s_rows_are_not_another_s():
    """With no write in between: each shop's own price is left out beside its own rows only."""
    game, which = Play(for_sale(), now=NOW * DAY), group(HAT, DEX=1)
    assert [game.analyzer.group(which, seller).few.listed.prices for seller in ("Few 1", "Few 2", None, "Few 1")] == [(410_000,), (320_000,), (320_000, 410_000), (410_000,)]


def test_other_items_tell_no_age():
    store = Store(":memory:")
    for n in range(3):
        visit(store, f"Shop {n}", NOW - 3, went(1_000, "Opal", **UNCHECKED))
    game = Play(store, now=NOW * DAY)
    assert words(game.look([row("Opal", 880)]), 1) == [["-12%", "880, market sold 1,000"]]


@pytest.mark.parametrize("bottom, expected", [
    (200, DEX_7), (212, ["-12%", DEX_7[1]]), (220, ["-12%"]), (240, ["-12%"])])
def test_a_percent_never_stands_alone_above_the_price_of_the_clean_average_piece(bottom, expected):
    """A description of a row above that ends within this one covers its upper line first; the percent gives way to none."""
    game, rows = shop_with((kit(880_000), {"DEX": 2}))
    _, drawn = game.analyzer._beside_row([5, 156, 199, 36], -12, prices.Words((DEX_7[1],)), (), -10, 10, game.area, game.picture(rows), [(380, 100, 900, bottom)],
                                         second=(DEX_7[2],))
    assert [d.text for d in drawn] == expected
