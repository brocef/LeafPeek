"""`leafpeek tables update`, on a small fixture shaped like OSMS Data Explorer's files (tests/osms). No test fetches anything."""

from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

import pytest

from leafpeek import cli
from leafpeek.tools import tables

FIXTURE = Path(__file__).with_name("osms")


def _copy(tmp_path: Path) -> Path:
    folder = tmp_path / "osms"
    shutil.copytree(FIXTURE, folder)
    return folder


def _rewrite(folder: Path, name: str, records: list, records_in_meta: int | None = None) -> None:
    """Changes a file and its sha256 in meta.json, so that only what the test means to break is broken."""
    data = json.dumps(records).encode()
    (folder / name).write_bytes(data)
    meta = json.loads((folder / "meta.json").read_text(encoding="utf-8"))
    meta["files"][name].update(sha256=hashlib.sha256(data).hexdigest(), records=len(records) if records_in_meta is None else records_in_meta)
    (folder / "meta.json").write_text(json.dumps(meta), encoding="utf-8")


def test_the_tables_keep_only_clean_facts():
    items, maps, _ = tables.build(FIXTURE)
    by_id = {r["id"]: r for r in items["items"]}
    assert by_id[4000000]["name"] == "Blue Snail Shell" and by_id[5070000]["name"] == "Megaphone"
    assert by_id[1017057] == {"id": 1017057, "name": "Leaf", "category": "Equip", "sub_category": "Equipment", "cash": True}
    assert by_id[5070000]["category"] == "Cash" and by_id[3010000]["category"] == "Setup" and by_id[2000007]["category"] == "Use"
    assert by_id[1302000]["sub_category"] == "One-Handed Sword" and not by_id[1302000]["cash"]
    assert 1002999 not in by_id and items["about"]["files"]["cash_shop.json"]["left_out"] == 1
    assert [r["id"] for r in items["items"]] == sorted(by_id)
    assert maps["maps"][0] == {"id": 1, "name": "Mushroom Town - West Entrance", "street": "Maple Road", "region": "Maple Island", "town": True}
    assert {r["name"] for r in maps["maps"]} >= {"A Hill West of Henesys"}
    assert items["about"]["client_build"] == "test-build" and "CC BY 4.0" in items["about"]["credit"] and "Nexon" in items["about"]["names"]


def test_a_file_that_does_not_match_meta_is_refused(tmp_path):
    folder = _copy(tmp_path)
    (folder / "items.json").write_text((folder / "items.json").read_text(encoding="utf-8") + " ", encoding="utf-8")
    with pytest.raises(ValueError, match="items.json does not match the sha256"):
        tables.build(folder)


def test_a_wrong_record_count_is_refused(tmp_path):
    folder = _copy(tmp_path)
    _rewrite(folder, "maps.json", json.loads((FIXTURE / "maps.json").read_text(encoding="utf-8")), records_in_meta=99)
    with pytest.raises(ValueError, match="maps.json has 3 records, and meta.json says 99"):
        tables.build(folder)


def test_a_missing_field_is_refused(tmp_path):
    folder = _copy(tmp_path)
    records = json.loads((FIXTURE / "items.json").read_text(encoding="utf-8"))
    del records[0]["sub_category"]
    _rewrite(folder, "items.json", records)
    with pytest.raises(ValueError, match="lacks sub_category"):
        tables.build(folder)


def test_an_unknown_kind_of_item_is_refused(tmp_path):
    folder = _copy(tmp_path)
    records = json.loads((FIXTURE / "items.json").read_text(encoding="utf-8"))
    records[0]["id"] = 9000000
    _rewrite(folder, "items.json", records)
    with pytest.raises(ValueError, match="9000000"):
        tables.build(folder)


def test_writing_twice_gives_the_same_bytes_and_reports_changes(tmp_path, capsys):
    out = tmp_path / "tables"
    out.mkdir()
    first = tables.update(FIXTURE, out)
    written = tuple((out / name).read_bytes() for name in tables.WRITTEN)
    assert "added item 2000000: Red Potion" in first and "added map 100000000: Henesys" in first
    assert tables.update(FIXTURE, out) == []
    assert tuple((out / name).read_bytes() for name in tables.WRITTEN) == written
    assert json.loads(written[0])["items"][0]["id"] == 1002083  # sorted by ID: the fixture's hat comes first

    folder = _copy(tmp_path)
    records = json.loads((FIXTURE / "items.json").read_text(encoding="utf-8"))
    records[2]["name"], records = "Maple Leaf", records[:-1]
    _rewrite(folder, "items.json", records)
    assert tables.update(folder, out) == ["removed item 3010000: The Relaxer", "renamed item 4000011: Leaf -> Maple Leaf"]


def test_the_command_leaves_the_tables_alone_when_a_file_is_wrong(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)  # in no copy of LeafPeek, wherever pytest was started (leafpeek/own_tree.py)
    out = tmp_path / "tables"
    out.mkdir()
    monkeypatch.setattr(tables, "TABLES", out)
    monkeypatch.setattr(tables.update, "__defaults__", (out, "items.json"))
    folder = _copy(tmp_path)
    (folder / "maps.json").write_text("[]", encoding="utf-8")
    assert cli.main(["tables", "update", "--from", str(folder)]) == 1
    assert "not updated: maps.json does not match" in capsys.readouterr().out and not list(out.iterdir())
    assert cli.main(["tables", "update", "--from", str(FIXTURE)]) == 0
    assert "added map 1: Mushroom Town - West Entrance" in capsys.readouterr().out


def test_a_field_of_another_type_is_refused(tmp_path):
    folder = _copy(tmp_path)
    records = json.loads((FIXTURE / "maps.json").read_text(encoding="utf-8"))
    records[0]["is_town"] = "false"
    _rewrite(folder, "maps.json", records)
    with pytest.raises(ValueError, match="is_town of an unexpected type"):
        tables.build(folder)


def test_neither_table_changes_when_one_cannot_be_written(tmp_path, monkeypatch):
    out = tmp_path / "tables"
    out.mkdir()
    tables.update(FIXTURE, out)
    before = (out / "items.json").read_bytes(), (out / "maps.json").read_bytes()
    items, maps, equipment = tables.build(FIXTURE)
    items["items"] = items["items"][:1]
    real = Path.write_text

    def failing(path, *args, **kwargs):
        if path.name == "maps.json.new":
            real(path, "half a fi", encoding="utf-8")  # the disk fills part way through
            raise OSError("disk full")
        return real(path, *args, **kwargs)

    monkeypatch.setattr(Path, "write_text", failing)
    with pytest.raises(OSError):
        tables.write(items, maps, equipment, out)
    assert ((out / "items.json").read_bytes(), (out / "maps.json").read_bytes()) == before
    assert sorted(p.name for p in out.iterdir()) == ["equipment.json", "items.json", "maps.json"]


# The equipment-and-scrolls table (the scrolled-item price item: spec decision 3, criteria 1 and 2)


def _records(folder: Path = FIXTURE) -> list:
    return json.loads((folder / "items.json").read_text(encoding="utf-8"))


def _changed(tmp_path: Path, change) -> Path:
    """A copy of the fixture with one record of items.json changed by `change(records)`."""
    folder = _copy(tmp_path)
    records = _records()
    change(records)
    _rewrite(folder, "items.json", records)
    return folder


def _record(records: list, item_id: int) -> dict:
    return next(r for r in records if r["id"] == item_id)


def test_the_equipment_table_keeps_stats_slots_and_scroll_effects():
    _, _, equipment = tables.build(FIXTURE)
    assert set(equipment) == {"about", "equipment", "scrolls"}
    by_id = {r["id"]: r for r in equipment["equipment"]}
    assert by_id[1051014] == {"id": 1051014, "name": "Blue Avenger", "gender": "F", "slots": 10, "stats": {"DEX": 6, "Weapon Def.": 83, "MaxMP": 5}}
    assert by_id[1032011]["gender"] is None and by_id[1041078]["gender"] == "F"
    assert by_id[1302000] == {"id": 1302000, "name": "Sword", "gender": None, "slots": None, "stats": {}}
    scrolls = {r["id"]: r for r in equipment["scrolls"]}
    assert scrolls[2040510] == {"id": 2040510, "name": "Overall Armor DEX Scroll: Greater", "kind": 105, "tier": "Greater",
                                "success": 0.1, "destroy": 0, "adds": {"DEX": 3}}
    assert scrolls[2040511]["destroy"] == 0.5 and scrolls[2040511]["adds"] == {"DEX": 4}
    assert scrolls[2040521]["adds"] == {"DEX": 1} and scrolls[2048000]["kind"] == 180  # accountSharable is no effect; pet equipment
    assert all(set(r) == {"id", "name", "gender", "slots", "stats"} for r in equipment["equipment"])
    assert all(set(r) == {"id", "name", "kind", "tier", "success", "destroy", "adds"} for r in equipment["scrolls"])
    assert equipment["about"]["files"].keys() == {"items.json"} and "CC BY 4.0" in equipment["about"]["credit"]


def _no_scroll_block(records):
    del _record(records, 2040510)["scroll"]


def _stray_scroll_block(records):
    _record(records, 1051014)["scroll"] = dict(_record(records, 2040510)["scroll"])


def _unknown_effect(records):
    _record(records, 2040510)["scroll"]["stats"]["incHealing"] = 1


def _unknown_stat(records):
    _record(records, 1051014)["stats"]["incHealing"] = 1


def _success(value):
    return lambda records: _record(records, 2040510)["scroll"].update(success_rate=value)


def _destroy(value):
    return lambda records: _record(records, 2040511)["scroll"].update(destroy_rate=value)


def _effect(value):
    return lambda records: _record(records, 2040510)["scroll"]["stats"].update(incDEX=value)


def _slots(value):
    return lambda records: _record(records, 1051014)["stats"].update(tuc=value)


def _standard(value):
    return lambda records: _record(records, 1051014)["stats"].update(incDEX=value)


def _no_equipment_for_kind(records):
    copy = json.loads(json.dumps(_record(records, 2040000)))
    copy["id"], copy["name"] = 2041000, "Cape Accuracy Scroll: Lesser"  # kind 110, and the fixture has no cape
    records.insert(0, copy)


def _same_name_other_effect(records):
    _record(records, 2040521)["scroll"]["stats"]["incDEX"] = 2


@pytest.mark.parametrize("change, named", [
    (_no_scroll_block, "2040510"), (_stray_scroll_block, "1051014"), (_unknown_effect, "incHealing"), (_unknown_stat, "incHealing"),
    (_success(0), "success_rate 0"), (_success(101), "success_rate 101"), (_success(10.5), "success_rate 10.5"),
    (_destroy(-1), "destroy_rate -1"), (_destroy(101), "destroy_rate 101"), (_effect(0), "2040510"), (_effect(-3), "2040510"),
    (_slots(-1), "tuc -1"), (_slots(2.5), "tuc 2.5"), (_standard(6.5), "incDEX 6.5"), (_standard("six"), "incDEX 'six'"),
    (_no_equipment_for_kind, "2041000"), (_same_name_other_effect, "2040521")])
def test_the_update_refuses_what_it_does_not_expect_and_writes_nothing(tmp_path, change, named):
    out = tmp_path / "tables"
    out.mkdir()
    tables.update(FIXTURE, out)
    before = {p.name: p.read_bytes() for p in out.iterdir()}
    folder = _changed(tmp_path, change)
    with pytest.raises(ValueError, match=named):
        tables.update(folder, out)
    assert {p.name: p.read_bytes() for p in out.iterdir()} == before  # all three unchanged, and no .new file left


def test_a_standard_stat_written_as_text_is_taken_as_its_number(tmp_path):
    _, _, equipment = tables.build(_changed(tmp_path, _standard("6")))
    assert next(r for r in equipment["equipment"] if r["id"] == 1051014)["stats"]["DEX"] == 6


# Whether the IDs of a shared name agree (work item
# 2026-12-19-item-tables-find-out-whether-the-33-names-with-several-ids-of-one-kind-are-one-item-each)


def _pair(records, first: int, second: int, **fields) -> None:
    """Adds two records of one name that differ only in the ID and the picture's address, and then gives the second one `fields`."""
    one = {"id": first, "name": "Twin", "category": "Consumable", "sub_category": "Consume", "description": "Restores 35%.", "price": 500,
           "spec": {"hpR": 35}, "stats": {"useCooldown": 30}, "icon_url": f"images/{first}.png"}
    records += [one, {**json.loads(json.dumps(one)), "id": second, "icon_url": f"images/{second}.png", **fields}]


def _marked(folder: Path) -> set[int]:
    items, _, _ = tables.build(folder)
    assert all(r["one_item"] is True for r in items["items"] if "one_item" in r)  # a record without the mark says nothing
    return {r["id"] for r in items["items"] if "one_item" in r}


def test_ids_whose_records_agree_are_marked_as_one_item(tmp_path):
    """Criterion 4. The fixture's own two Red Potions differ in their description, and a name with one ID is never marked."""
    assert _marked(FIXTURE) == set()
    assert _marked(_changed(tmp_path, lambda records: _pair(records, 2000021, 2000022))) == {2000021, 2000022}


@pytest.mark.parametrize("fields", [
    {"price": 501}, {"description": "Restores 35% ."}, {"sub_category": "Potion"}, {"spec": {"hpR": 36}}, {"spec": {"hpR": 35, "time": 1}},
    {"stats": {"useCooldown": 30, "tradeBlock": 1}}, {"stats": {}}, {"a_field_osms_adds_later": 0}], ids=str)
def test_one_field_that_differs_leaves_the_answer_open(tmp_path, fields):
    """Criterion 4: any field, whether or not the tables use it."""
    assert _marked(_changed(tmp_path, lambda records: _pair(records, 2000021, 2000022, **fields))) == set()


def test_a_third_id_that_differs_leaves_the_answer_open(tmp_path):
    def change(records):
        _pair(records, 2000021, 2000022)
        records.append({**records[-1], "id": 2000023, "price": 1})

    assert _marked(_changed(tmp_path, change)) == set()


def test_equipment_whose_records_agree_is_not_marked(tmp_path):
    """Criterion 5: OSMS's records of Cash Shop equipment say so little that they agree for items that differ."""
    folder = _copy(tmp_path)
    records = json.loads((FIXTURE / "cash_shop.json").read_text(encoding="utf-8"))
    for item_id, name in ((1007003, "Cat Hat"), (1007430, "Cat Hat"), (5070001, "Loud Megaphone"), (5070011, "Loud Megaphone")):
        records.append({"item_id": item_id, "name": name, "category": "Any", "sub_category": "", "description": "", "count": 1, "icon_url": f"{item_id}.png"})
    _rewrite(folder, "cash_shop.json", records)
    assert _marked(folder) == {5070001, 5070011}


def test_a_mark_that_changes_is_among_the_changes_the_update_prints(tmp_path):
    out = tmp_path / "tables"
    out.mkdir()
    tables.update(_changed(tmp_path / "before", lambda records: _pair(records, 2000021, 2000022)), out)
    assert tables.update(_changed(tmp_path / "after", lambda records: _pair(records, 2000021, 2000022, price=1)), out) == [
        "changed item 2000021: Twin", "changed item 2000022: Twin"]


def test_the_three_tables_carry_one_generation_that_changes_with_any_file(tmp_path):
    made = {doc["about"]["generation"] for doc in tables.build(FIXTURE)}
    assert len(made) == 1
    first = made.pop()
    assert {doc["about"]["generation"] for doc in tables.build(_copy(tmp_path / "again"))} == {first}
    seen = {first}
    for name in ("items.json", "maps.json", "cash_shop.json", "meta.json"):
        folder = _copy(tmp_path / name)
        if name == "meta.json":
            meta = json.loads((folder / name).read_text(encoding="utf-8"))
            meta["data_updated_at"] = "2026-12-14T00:00:00Z"
            (folder / name).write_text(json.dumps(meta), encoding="utf-8")
        else:
            _rewrite(folder, name, json.loads((folder / name).read_text(encoding="utf-8")))  # the same records, other bytes
        found = {doc["about"]["generation"] for doc in tables.build(folder)}
        assert len(found) == 1 and not found & seen, name
        seen |= found


def _tables(tmp_path: Path) -> Path:
    out = tmp_path / "tables"
    out.mkdir()
    tables.update(FIXTURE, out)
    return out


def test_tables_of_one_run_pass_the_check(tmp_path):
    from leafpeek.tables import check_generation

    check_generation(_tables(tmp_path))


def test_a_failure_between_two_moves_leaves_tables_the_loaders_refuse(tmp_path, monkeypatch):
    from leafpeek.tables import check_generation

    out = _tables(tmp_path)
    folder = _changed(tmp_path, lambda records: _record(records, 1051014)["stats"].update(tuc=9))
    real, moved = Path.replace, []

    def failing(path, target):
        if path.name == "equipment.json.new":
            raise OSError("the process was stopped")
        moved.append(path.name)
        return real(path, target)

    monkeypatch.setattr(Path, "replace", failing)
    with pytest.raises(OSError):
        tables.update(folder, out)
    assert moved == ["items.json.new", "maps.json.new"] and not list(out.glob("*.new"))
    with pytest.raises(ValueError) as refused:
        check_generation(out)
    ids = {json.loads((out / name).read_text(encoding="utf-8"))["about"]["generation"] for name in tables.WRITTEN}
    assert len(ids) == 2 and all(i in str(refused.value) for i in ids)


@pytest.mark.parametrize("name", ["maps.json", "equipment.json"])
def test_a_table_of_another_generation_or_none_is_refused(tmp_path, name):
    from leafpeek.tables import check_generation

    out = _tables(tmp_path)
    doc = json.loads((out / name).read_text(encoding="utf-8"))
    doc["about"]["generation"] = "another"
    (out / name).write_text(json.dumps(doc), encoding="utf-8")
    with pytest.raises(ValueError, match=f"{name} another"):
        check_generation(out)
    del doc["about"]["generation"]
    (out / name).write_text(json.dumps(doc), encoding="utf-8")
    with pytest.raises(ValueError, match=f"{name} none"):
        check_generation(out)
