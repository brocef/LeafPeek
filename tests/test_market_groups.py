"""Price groups of equipment: a price counts only for pieces with the same primary stats and enhancements left (work item
2026-12-19-market-analyzer-record-the-price-of-a-piece-of-equipment-only-after-its-stats-and-upgrade-slots-were-read; the criteria are its spec's).
Every seller and title here is invented, never a real player's."""

from __future__ import annotations

from dataclasses import replace

import pytest

from leafpeek.plugins.market_analyzer import groups
from leafpeek.plugins.market_analyzer.checks import Check
from leafpeek.tables import equipment
from test_equipment_numbers import CROPS_BY_NAME, line_tops, numbers
from test_market_checks import Play, labels, mouse, row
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
