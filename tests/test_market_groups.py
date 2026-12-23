"""Price groups of equipment: a price counts only for pieces with the same primary stats and enhancements left (work item
2026-12-19-market-analyzer-record-the-price-of-a-piece-of-equipment-only-after-its-stats-and-upgrade-slots-were-read; the criteria are its spec's).
Every seller and title here is invented, never a real player's."""

from __future__ import annotations

import random
import sqlite3
from collections import Counter
from dataclasses import replace

import pytest

from leafpeek.plugins.market_analyzer import groups, prices
from leafpeek.plugins.market_analyzer.checks import Check
from leafpeek.plugins.market_analyzer.later import name_of
from leafpeek.plugins.market_analyzer.store import Store
from leafpeek.plugins.market_analyzer.visits import Row, Visit
from leafpeek.tables import equipment
from test_equipment_numbers import CROPS_BY_NAME, line_tops, numbers
from test_market_checks import Play, Shop, labels, mouse, row
from test_market_checks import numbers as numbers_of
from test_market_page import visits_of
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
    assert game.checks == [] and [d.text for d in labels(game.look(rows))] == ["could not read", "60,000, market ?"]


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
