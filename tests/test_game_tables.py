"""The complete tables of the game's items and maps (docs/game-data.md)."""

from __future__ import annotations

import json
import time
from pathlib import Path

import pytest

from leafpeek.tables import items, maps
from leafpeek.tables.seen import SeenItems

TABLES = Path(items.__file__).parent
SEEN_BEFORE = json.loads(Path(__file__).with_name("items_seen_before.json").read_text(encoding="utf-8"))["items"]
CATEGORIES = {"1": "Equip", "2": "Use", "3": "Setup", "4": "Etc", "5": "Cash"}
SHARED = {"Red Potion": (2000000, 2000007), "Blue Potion": (2000003, 2000008), "Lemon": (2010005, 2010008), "Pet Food": (2120000, 2120001),
          "Return Scroll - Nearest Town": (2030000, 2030011)}


def _doc(name: str) -> dict:
    return json.loads((TABLES / name).read_text(encoding="utf-8"))


def _items_doc() -> dict:
    return _doc("items.json")


def test_the_tables_are_complete():
    doc, map_doc = _items_doc(), _doc("maps.json")
    files = doc["about"]["files"]
    assert len(doc["items"]) == sum(f["records"] - f["left_out"] for f in files.values()) == 5386
    assert files["cash_shop.json"]["left_out"] == 212 and files["items.json"]["left_out"] == 0
    assert len(map_doc["maps"]) == map_doc["about"]["files"]["maps.json"]["records"] == 397
    assert len({r["id"] for r in doc["items"]}) == len(doc["items"])


def test_the_tables_hold_only_facts():
    facts = {"id", "name", "category", "sub_category", "cash"}
    records = _items_doc()["items"]
    assert all(set(r) - {"one_item", "npc_price"} == facts and r.get("one_item", True) is True for r in records)
    prices = [r["npc_price"] for r in records if "npc_price" in r]  # what an NPC shop pays, which only the Rust version shows
    assert prices and all(type(price) is int and price > 0 for price in prices)
    assert all(set(r) == {"id", "name", "street", "region", "town"} for r in _doc("maps.json")["maps"])


def test_names_are_clean_and_categories_follow_the_ids():
    for record in _items_doc()["items"]:
        assert record["name"] and record["name"] == record["name"].strip() and record["category"] == CATEGORIES[str(record["id"])[0]]
    for record in _doc("maps.json")["maps"]:
        assert record["name"] == record["name"].strip() and record["street"] == record["street"].strip()


@pytest.mark.parametrize("seen", SEEN_BEFORE, ids=lambda s: s["name"])
def test_every_item_seen_before_is_still_named(seen):
    item = items.named(seen["name"], among={seen["category"]})
    assert item and (item.name, item.category) == (seen["name"], seen["category"])
    assert item.ids == SHARED[seen["name"]] and item.id is None if seen["name"] in SHARED else item.id is not None
    if seen.get("shown_as"):
        assert items.identify(seen["shown_as"], seen["category"]) == item


def test_names_missing_before_the_refresh_are_named():
    """Names the owner's play showed missing from the tables made from OSMS's files of 2026-11-24, and in its files of
    2026-12-09: a player shop's row and its description (report-item-20261214-160818), and two gain messages."""
    found = items.shown_anywhere("Manhole Cover")  # as the player-shop reader looks a row up
    assert found and found[0] == "Manhole Cover" and found[1].id == 1092023
    assert items.named("Manhole Cover", among={"Equip"}).id == 1092023  # as a description of equipment looks it up
    assert items.identify("Codex Page", "Etc").id == 4031154
    assert items.identify("Delicious Snow...", "Etc").id == 4031253


def test_a_name_in_two_categories_is_found_with_the_category():
    assert items.named("Leaf") is None
    assert items.named("Leaf", among={"Etc"}).id == items.named("Leaf", among={"Use", "Setup", "Etc", "Cash"}).id == 4000011
    assert items.named("Leaf", among={"Equip"}).cash


def test_a_shortened_name_that_several_names_begin_with_is_not_guessed():
    assert items.identify("Red Potion", "Use").ids == SHARED["Red Potion"]
    assert items.identify("Blue...", "Etc") is None and items.known("Blue...", "Etc")
    assert items.identify("Charm of the U...", "Use") is None and not items.known("Charm of the U...", "Use")
    assert items.identify("No Such Thing", "Etc") is None and not items.known("No Such Thing")


@pytest.mark.timing
def test_lookups_are_quick(tmp_path):
    """Each kind of lookup, after one unmeasured call: the fastest of five rounds of 10,000 calls."""
    calls = 10_000
    seen = SeenItems(tmp_path)
    for look in (lambda: items.named("Horny Mushroom Cap", among={"Etc"}), lambda: items.identify("Horny Mushroo...", "Etc"),
                 lambda: items.known("Horny Mushroo..."), lambda: seen.add("Horny Mushroo...", "Etc", "message")):
        look()
        fastest = float("inf")
        for _ in range(5):
            start = time.perf_counter()
            for _ in range(calls):
                look()
            fastest = min(fastest, time.perf_counter() - start)
        assert fastest / calls < 0.0001


def test_maps_are_found_by_id_and_title():
    henesys = maps.titled("Victoria Road", "Henesys")
    assert len(henesys) == 1 and henesys[0].town and maps.by_id(henesys[0].id) == henesys[0]
    assert maps.by_id(1).name == "Mushroom Town - West Entrance"
    assert len(maps.titled("Hidden Street", "Coconut Harvest")) == 3
    assert maps.osms_url(1) == "https://osmsdataexplorer.com/#maps?q=id%3A000000001"
    assert maps.osms_url(-1) is None


def test_each_item_has_its_page_on_osms_s_site():
    """Its tabs divide the items: the Cash Shop's, the game's own equipment, and the rest."""
    assert items.osms_url(2000000) == "https://osmsdataexplorer.com/#items?q=id%3A02000000"
    assert items.osms_url(2040400) == "https://osmsdataexplorer.com/#items?q=id%3A02040400"  # a scroll
    assert [items.osms_url(i) for i in items.named("Red Headband", among={"Equip"}).ids] \
        == ["https://osmsdataexplorer.com/#equipment?q=id%3A01002003", "https://osmsdataexplorer.com/#cashshop?q=id%3A01007248"]
    assert items.osms_url(5000000) == "https://osmsdataexplorer.com/#cashshop?q=id%3A05000000"
    assert items.osms_url(999) is None and items.osms_url(None) is None


def test_nothing_that_leafpeek_gives_out_holds_or_names_niadb_s_data():
    """The owner's decision of 2026-12-26 (docs/game-data.md, "Nothing from NiaDB"). The reader's files for the browser are packed from these."""
    package = TABLES.parent
    given_out = [p for p in package.rglob("*") if p.is_file() and "__pycache__" not in p.parts] + [package.parent / "web/library/reader/worker.js"]
    assert TABLES / "items.json" in given_out
    assert [str(p.relative_to(package.parent)) for p in given_out if any(name in p.read_bytes().lower() for name in (b"meowdb", b"niadb", b"niameow"))] == []
    # A new table needs its source in docs/game-data.md, "Where each table's content comes from"
    tables = {p.name for p in TABLES.glob("*.json")}
    assert tables == {"equipment.json", "items.json", "maps.json", "pictures.json", "shared-icons.json", "tier-icons.json"}
    told = (package.parent / "docs/game-data.md").read_text(encoding="utf-8").split("## Where each table's content comes from")[1].split("\n## ")[0]
    assert [name for name in sorted(tables) if f"`{name}`" not in told] == []


def test_a_name_is_a_cash_item_when_any_of_its_ids_is():
    headband = items.named("Red Headband", among={"Equip"})
    assert headband.ids == (1002003, 1007248) and headband.cash


# The names that a male and a female version of a piece of equipment share, with the male ID first (docs/game-data.md).
GENDERED = {"Red Cloth Vest": (1040010, 1041011), "Blue Cloth Vest": (1040011, 1041012), "Black Cloth Vest": (1040012, 1041013),
            "Green Bennis Chainmail": (1040033, 1041040), "Blue Bennis Chainmail": (1040034, 1041041),
            "Red Bennis Chainmail": (1040035, 1041042), "Dark Shadow": (1040067, 1041073), "Red Cloth Pants": (1060008, 1061009),
            "Blue Cloth Pants": (1060009, 1061010), "Black Cloth Pants": (1060010, 1061011), "Dark Shadow Pants": (1060059, 1061068)}


def test_an_ids_gender():
    assert (items.gender(1040010), items.gender(1041011), items.gender(1002003), items.gender(2000000)) == ("M", "F", None, None)


def test_the_male_and_female_versions_of_a_name_are_told_apart():
    for name, (male, female) in GENDERED.items():
        item = items.named(name, among={"Equip"})
        assert item.ids == (male, female) and item.id is None
        assert (item.of_gender("M"), item.of_gender("F")) == (male, female)
    shared = {item.name for item in items.table() if item.category == "Equip" and {items.gender(i) for i in item.ids} == {"M", "F"}}
    assert shared == set(GENDERED)
    for item in items.table():
        genders = [items.gender(i) for i in item.ids if items.gender(i)]
        assert len(genders) == len(set(genders)), item.name  # never two IDs of one name with one gender


def test_only_the_game_s_own_tops_bottoms_and_overalls_have_a_gender():
    """The digit rule (docs/game-data.md) holds only while every ID with the digit 0 or 1 is a top, a bottom or an overall
    that the Cash Shop does not sell. When the tables are fetched again and this fails, check the rule again before
    changing the test."""
    kinds = {(r["sub_category"], r["cash"]) for r in _items_doc()["items"] if items.gender(r["id"])}
    assert kinds == {("Top", False), ("Bottom", False), ("Overall", False)}


# The equipment-and-scrolls table (the scrolled-item price item: spec decision 3, criteria 1 and 3)


def test_the_equipment_table_holds_the_blue_avenger_and_its_scrolls():
    from leafpeek.tables import equipment

    doc = _doc("equipment.json")
    by_id = {r["id"]: r for r in doc["equipment"]}
    assert by_id[1051014] == {"id": 1051014, "name": "Blue Avenger", "gender": "F", "slots": 10, "stats": {"DEX": 6, "Weapon Def.": 83, "MaxMP": 5}}
    scrolls = {r["id"]: r for r in doc["scrolls"]}
    assert (scrolls[2040510]["kind"], scrolls[2040510]["success"], scrolls[2040510]["destroy"], scrolls[2040510]["adds"]) == (105, 0.1, 0, {"DEX": 3})
    assert (scrolls[2040511]["destroy"], scrolls[2040511]["adds"]) == (0.5, {"DEX": 4})
    assert len(doc["equipment"]) == 1240 and len(doc["scrolls"]) == 218
    kinds = {r["id"] // 10000 for r in doc["equipment"]}
    assert all(r["kind"] in kinds for r in doc["scrolls"] if r["kind"] != 180)
    assert {r["success"] for r in doc["scrolls"]} == {0.1, 0.6, 1.0} and {r["destroy"] for r in doc["scrolls"]} == {0, 0.5}
    assert [s.name for s in equipment.scrolls_for(105) if "DEX" in s.adds] == [
        "Overall Armor DEX Scroll: Lesser", "Overall Armor DEX Scroll: Intermediate", "Overall Armor DEX Scroll: Greater", "Overall Armor DEX Scroll: Chaos"]


def test_the_three_generated_tables_are_of_one_run():
    from leafpeek.tables import GENERATED, check_generation, generations

    check_generation()
    found = generations(TABLES)
    assert set(found) == set(GENERATED) and len(set(found.values())) == 1 and None not in found.values()


def test_every_pinned_equipment_description_fits_the_table():
    """Criterion 3: for every equipment description the descriptions tests pin, total - added is the table's standard for each
    stat, and a clean one's enhancements are the table's slots."""
    from leafpeek.tables import equipment
    from test_descriptions import SEEN

    for name, improved, seen in SEEN.values():
        found = equipment.of(name, None, equipment.kind_of_type(seen.type))
        assert len(found) == 1, name
        record = found[0]
        assert {s.name: s.total - s.added for s in seen.stats} == {s.name: record.stats.get(s.name, 0) for s in seen.stats}, name
        assert set(record.stats) <= {s.name for s in seen.stats}, name
        if improved == 0:
            assert seen.enhancements == record.slots, name
        else:
            assert improved + seen.enhancements <= record.slots, name


def test_blue_moon_is_two_items_until_its_type_is_known():
    from leafpeek.tables import equipment

    both = equipment.of("Blue Moon")
    assert sorted(e.id for e in both) == [1032011, 1041078] and not both[0].same_build(both[1])
    assert [e.id for e in equipment.of("Blue Moon", None, equipment.kind_of_type("Earrings"))] == [1032011]


# The names that several IDs have and that are not equipment alone, as the tables show them (the Market Analyzer's shared-name item,
# 2026-12-19-market-analyzer-the-usual-price-its-percent-label-and-the-web-page-mix-the-items-of-a-shared-name)
DIFFERENT = {"Free Spirit", "GM's Blessing of Wind", "Hero's Gladius", "Inkwell's Blessing", "Leaf", "Maplemas Wreath", "Moon Bunny's Rice Cake",
             "Orange Mushroom Invasion", "Pepe Beak", "Red Snail Invasion", "Ribbon Pig Invasion", "Snowman"}
SCROLLS = {f"{kind} Scroll: Lesser" for kind in (
    "Bottomwear DEF", "Earring Crit. Damage", "Earring Evasion", "Gloves Attack", "Gloves Magic Attack", "Overall Armor DEX", "Overall Armor INT",
    "Overall Armor LUK", "Overall Armor STR", "Topwear DEF")}
# The names whose IDs agree in every field of OSMS's files (2026-12-19-item-tables-find-out-whether-the-33-names-with-several-ids-of-one-kind-are-one-item-each)
AGREEING = {"Red Potion", "Blue Potion", "Elixir", "Compensation Box", "Maple Leaf", "Dark Marble", "The Proof of a Hero", "Encrypted Document", "Old Ring",
            "Omok Table", "Omok Piece: Slime", "Omok Piece: Mushroom", "Omok Piece: Pig", "Omok Piece: Octopus"}
ONE_ITEM = SCROLLS | AGREEING


def shared_names() -> tuple[set[str], set[str]]:
    """Every name that several IDs have, from the table's own records: those of equipment alone, and the others."""
    found: dict[str, dict[int, str]] = {}
    for record in _items_doc()["items"]:
        found.setdefault(record["name"], {})[record["id"]] = record["category"]
    shared = {name: set(ids.values()) for name, ids in found.items() if len(ids) > 1}
    equipment_alone = {name for name, categories in shared.items() if categories == {"Equip"}}
    return equipment_alone, set(shared) - equipment_alone


def test_what_the_tables_show_of_each_shared_name():
    """12 names are different items, 24 are one (10 scrolls, and 14 whose IDs agree in OSMS's files), and of the other 19 nothing is known."""
    from leafpeek.tables import equipment

    equipment_alone, others = shared_names()
    assert (len(equipment_alone), len(others)) == (60, 55)
    assert {name for name in others if equipment.shared(name) == equipment.DIFFERENT} == DIFFERENT
    assert {name for name in others if equipment.shared(name) == equipment.ONE_ITEM} == ONE_ITEM
    not_known = {name for name in others if equipment.shared(name) == equipment.NOT_KNOWN}
    assert len(not_known) == 19 and {"Lemon", "Nependeath Seed", "Old Gold Watch", "Lie Detector Test", "Husky"} <= not_known
    assert {r["name"] for r in _items_doc()["items"] if "one_item" in r} == AGREEING
    assert equipment.ONE_ITEM not in {equipment.shared(name) for name in equipment_alone}
    assert equipment.shared("Opal") is None and equipment.shared("Not There") is None
    assert equipment.shared("Hero\u2019s Gladius") == equipment.DIFFERENT  # either apostrophe


def test_what_made_up_tables_show_of_a_shared_name(tmp_path, monkeypatch):
    """Criteria 4 and 5, which no name of the game's tables shows."""
    from leafpeek.tables import equipment

    entries = [(1, "Listed Twice", "Use", "Potion"), (1, "Listed Twice", "Use", "Potion"), (2, "In Two Categories", "Use", ""), (2, "In Two Categories", "Etc", ""),
               (3, "Two Kinds", "Cash", "Pet"), (4, "Two Kinds", "Cash", "Weather Effect"), (5, "One Kind", "Cash", "Pet"), (6, "One Kind", "Cash", "Pet"),
               (11, "Same Scroll", "Use", "Scroll"), (12, "Same Scroll", "Use", "Scroll"), (13, "Better Scroll", "Use", "Scroll"),
               (14, "Better Scroll", "Use", "Scroll"), (15, "Surer Scroll", "Use", "Scroll"), (16, "Surer Scroll", "Use", "Scroll"),
               (17, "Scroll And Not", "Use", "Scroll"), (18, "Scroll And Not", "Use", "Scroll"), (19, "Agreeing", "Use", ""), (20, "Agreeing", "Use", ""),
               (21, "Half Marked", "Use", ""), (22, "Half Marked", "Use", "")]
    marked = {19, 20, 21, 13, 14}  # a mark on two scrolls that differ changes nothing: their own rule comes first
    scrolls = [(11, "Same Scroll", 1.0, 1), (12, "Same Scroll", 1.0, 1), (13, "Better Scroll", 1.0, 1), (14, "Better Scroll", 1.0, 2),
               (15, "Surer Scroll", 1.0, 1), (16, "Surer Scroll", 0.6, 1), (17, "Scroll And Not", 1.0, 1)]
    (tmp_path / "items.json").write_text(json.dumps({"items": [
        {"id": i, "name": name, "category": category, "sub_category": sub, "cash": False} | ({"one_item": True} if i in marked else {}) for i, name, category, sub in entries]}), encoding="utf-8")
    (tmp_path / "equipment.json").write_text(json.dumps({"equipment": [], "scrolls": [
        {"id": i, "name": name, "kind": 105, "tier": "Lesser", "success": success, "destroy": 0.0, "adds": {"LUK": luk}}
        for i, name, success, luk in scrolls]}), encoding="utf-8")
    for module, load in ((items, "_index"), (equipment, "_table")):
        monkeypatch.setattr(module, "__file__", str(tmp_path / "module.py"))
        made = getattr(module, load).__wrapped__()  # not through the cache, which keeps the game's own table for the other tests
        monkeypatch.setattr(module, load, lambda made=made: made)
    assert {name: equipment.shared(name) for _, name, _, _ in entries} == {
        "Listed Twice": None, "In Two Categories": None, "Two Kinds": equipment.DIFFERENT, "One Kind": equipment.NOT_KNOWN, "Same Scroll": equipment.ONE_ITEM,
        "Better Scroll": equipment.DIFFERENT, "Surer Scroll": equipment.DIFFERENT, "Scroll And Not": equipment.DIFFERENT,
        "Agreeing": equipment.ONE_ITEM, "Half Marked": equipment.NOT_KNOWN}


def test_every_description_type_has_a_kind_with_equipment():
    from leafpeek.builtin import descriptions
    from leafpeek.tables import equipment

    assert set(equipment.TYPE_KINDS) == descriptions.TYPES
    kinds = {r["id"] // 10000 for r in _doc("equipment.json")["equipment"]}
    assert set(equipment.TYPE_KINDS.values()) <= kinds
