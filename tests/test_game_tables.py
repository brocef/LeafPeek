"""The complete tables of the game's items and maps (docs/game-data.md), and the removable meowdb link table."""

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
    assert len(map_doc["maps"]) == map_doc["about"]["files"]["maps.json"]["records"] == 396
    assert len({r["id"] for r in doc["items"]}) == len(doc["items"])


def test_the_tables_hold_only_facts():
    assert all(set(r) == {"id", "name", "category", "sub_category", "cash"} for r in _items_doc()["items"])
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


def test_lookups_are_quick(tmp_path):
    calls = 10_000
    seen = SeenItems(tmp_path)
    for look in (lambda: items.named("Horny Mushroom Cap", among={"Etc"}), lambda: items.identify("Horny Mushroo...", "Etc"),
                 lambda: items.known("Horny Mushroo..."), lambda: seen.add("Horny Mushroo...", "Etc", "message")):
        look()
        start = time.perf_counter()
        for _ in range(calls):
            look()
        assert (time.perf_counter() - start) / calls < 0.0001


def test_maps_are_found_by_id_and_title():
    henesys = maps.titled("Victoria Road", "Henesys")
    assert len(henesys) == 1 and henesys[0].town and maps.by_id(henesys[0].id) == henesys[0]
    assert maps.by_id(1).name == "Mushroom Town - West Entrance"
    assert len(maps.titled("Hidden Street", "Coconut Harvest")) == 3
    assert maps.meowdb_url(1) == "https://meowdb.com/msclassic/maps/000000001"


def test_meowdb_links_come_only_from_their_own_table():
    links = _doc("meowdb.json")["items"]
    assert links["2000000"] == 270 and len(links) == 106
    for game_id, number in links.items():
        assert items.meowdb_url(int(game_id)) == f"https://meowdb.com/msclassic/item-db/{number}" and items.by_id(int(game_id))
    assert items.meowdb_url(2000007) is None and items.meowdb_url(None) is None


def test_without_the_meowdb_table_only_the_links_go(monkeypatch, tmp_path):
    before = [(items.named(s["name"], among={s["category"]}), items.identify(s.get("shown_as") or s["name"], s["category"])) for s in SEEN_BEFORE]
    monkeypatch.setattr(items, "MEOWDB", tmp_path / "meowdb.json")
    items._meowdb.cache_clear()
    try:
        assert items.meowdb_url(2000000) is None
        assert [(items.named(s["name"], among={s["category"]}), items.identify(s.get("shown_as") or s["name"], s["category"])) for s in SEEN_BEFORE] == before
    finally:
        items._meowdb.cache_clear()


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
