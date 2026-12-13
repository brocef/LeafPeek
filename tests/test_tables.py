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
    items, maps = tables.build(FIXTURE)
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
    written = (out / "items.json").read_bytes(), (out / "maps.json").read_bytes()
    assert "added item 2000000: Red Potion" in first and "added map 100000000: Henesys" in first
    assert tables.update(FIXTURE, out) == []
    assert ((out / "items.json").read_bytes(), (out / "maps.json").read_bytes()) == written
    assert json.loads(written[0])["items"][0]["id"] == 1017057

    folder = _copy(tmp_path)
    records = json.loads((FIXTURE / "items.json").read_text(encoding="utf-8"))
    records[2]["name"], records = "Maple Leaf", records[:-1]
    _rewrite(folder, "items.json", records)
    assert tables.update(folder, out) == ["removed item 3010000: The Relaxer", "renamed item 4000011: Leaf -> Maple Leaf"]


def test_the_command_leaves_the_tables_alone_when_a_file_is_wrong(tmp_path, monkeypatch, capsys):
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
    items, maps = tables.build(FIXTURE)
    items["items"] = items["items"][:1]
    real = Path.write_text

    def failing(path, *args, **kwargs):
        if path.name == "maps.json.new":
            real(path, "half a fi", encoding="utf-8")  # the disk fills part way through
            raise OSError("disk full")
        return real(path, *args, **kwargs)

    monkeypatch.setattr(Path, "write_text", failing)
    with pytest.raises(OSError):
        tables.write(items, maps, out)
    assert ((out / "items.json").read_bytes(), (out / "maps.json").read_bytes()) == before and sorted(p.name for p in out.iterdir()) == ["items.json", "maps.json"]
