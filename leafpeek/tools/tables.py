"""`leafpeek tables update`: brings the tables of the game's items and maps up to date from OSMS Data Explorer
(docs/game-data.md). A developer runs it; LeafPeek never fetches anything while it reads the game (design section 11).

Only facts are kept: IDs, names, categories, streets and regions. Descriptions, stats, prices, pictures and links are
left out. The meowdb link table (`meowdb.json`) is never touched here.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import tempfile
import urllib.request
from pathlib import Path

SOURCE = "https://osmsdataexplorer.com/data/api/v1/"
FILES = ("items.json", "cash_shop.json", "maps.json")
NEEDED = {  # each field the tables use, and its type in OSMS's files (a name may be null)
    "items.json": {"id": int, "name": (str, type(None)), "category": str, "sub_category": (str, type(None))},
    "cash_shop.json": {"item_id": int, "name": (str, type(None)), "category": (str, type(None))},
    "maps.json": {"id": int, "name": (str, type(None)), "street_name": (str, type(None)), "region": (str, type(None)), "is_town": bool},
}
# The first digit of an item's ID is its kind, and the inventory tab it goes in. In OSMS's items.json it always matches the
# category given there (1 Equipment, 2 Consumable, 3 Setup, 4 Etc); the Cash Shop's records start with 1 or 5.
CATEGORIES = {"1": "Equip", "2": "Use", "3": "Setup", "4": "Etc", "5": "Cash"}
ABOUT = {
    "source": "OSMS Data Explorer",
    "url": "https://osmsdataexplorer.com",
    "licence": "CC BY 4.0",
    "licence_url": "https://creativecommons.org/licenses/by/4.0/",
    "credit": "Data from OSMS Data Explorer (https://osmsdataexplorer.com), CC BY 4.0",
    "changes": "Only IDs, names, categories, streets, regions and whether a map is a town are kept. Names have spaces and line "
               "breaks at their ends removed, and records with no name are left out. An item's category is taken from the first "
               "digit of its ID. Made with `leafpeek tables update` (docs/game-data.md).",
    "names": "The game's names are (c) Nexon. No licence here covers them.",
}
TABLES = Path(__file__).resolve().parent.parent / "tables"


def check(folder: Path) -> dict:
    """OSMS's meta.json, once every file it names here is checked against it. A file that does not match, or lacks a field
    the tables use, raises ValueError naming it."""
    meta = json.loads((folder / "meta.json").read_text(encoding="utf-8"))
    for name in FILES:
        expected = meta["files"].get(name)
        if expected is None:
            raise ValueError(f"meta.json does not list {name}")
        data = (folder / name).read_bytes()
        if hashlib.sha256(data).hexdigest() != expected["sha256"]:
            raise ValueError(f"{name} does not match the sha256 in meta.json")
        records = json.loads(data)
        if len(records) != expected["records"]:
            raise ValueError(f"{name} has {len(records)} records, and meta.json says {expected['records']}")
        for record in records:
            if not isinstance(record, dict):
                raise ValueError(f"{name} holds something other than records")
            if missing := [field for field in NEEDED[name] if field not in record]:
                raise ValueError(f"a record in {name} lacks {', '.join(missing)}")
            if wrong := [field for field, kind in NEEDED[name].items() if not isinstance(record[field], kind) or isinstance(record[field], bool) and kind is int]:
                raise ValueError(f"a record in {name} has {', '.join(wrong)} of an unexpected type")
    return meta


def _clean(text: str | None) -> str:
    return (text or "").strip()


def _category(item_id: int, name: str) -> str:
    if (category := CATEGORIES.get(str(item_id)[0])) is None:
        raise ValueError(f"item {item_id} in {name} has an ID of a kind not known here")
    return category


def build(folder: Path) -> tuple[dict, dict]:
    """The items and maps tables, from OSMS's files in `folder`, checked first."""
    meta = check(folder)
    files = {name: json.loads((folder / name).read_text(encoding="utf-8")) for name in FILES}
    found, left_out = {}, {}
    for name, key, sub, cash in (("items.json", "id", "sub_category", False), ("cash_shop.json", "item_id", "category", True)):
        for record in files[name]:
            item_id, item_name = int(record[key]), _clean(record["name"])
            if not item_name:
                left_out[name] = left_out.get(name, 0) + 1
                continue
            if item_id in found:
                raise ValueError(f"item {item_id} is in OSMS's files twice")
            found[item_id] = {"id": item_id, "name": item_name, "category": _category(item_id, name), "sub_category": _clean(record[sub]), "cash": cash}
    maps = {}
    for record in files["maps.json"]:
        map_id, map_name = int(record["id"]), _clean(record["name"])
        if not map_name:
            left_out["maps.json"] = left_out.get("maps.json", 0) + 1
            continue
        if map_id in maps:
            raise ValueError(f"map {map_id} is in OSMS's files twice")
        maps[map_id] = {"id": map_id, "name": map_name, "street": _clean(record["street_name"]), "region": _clean(record["region"]), "town": bool(record["is_town"])}

    def about(names: tuple[str, ...]) -> dict:
        return ABOUT | {"client_build": meta.get("client_build", ""),
                        "files": {n: {k: meta["files"][n][k] for k in ("sha256", "records", "updated_at")} | {"left_out": left_out.get(n, 0)} for n in names}}

    return ({"about": about(("items.json", "cash_shop.json")), "items": [found[i] for i in sorted(found)]},
            {"about": about(("maps.json",)), "maps": [maps[i] for i in sorted(maps)]})


def text(doc: dict) -> str:
    """A table as written: the about block, then one record per line, so that a change shows as a few changed lines."""
    key = "items" if "items" in doc else "maps"
    about = json.dumps(doc["about"], indent=1, ensure_ascii=False).replace("\n", "\n ")
    records = ",\n".join("  " + json.dumps(record, ensure_ascii=False) for record in doc[key])
    return f'{{\n "about": {about},\n "{key}": [\n{records}\n ]\n}}\n'


def write(items: dict, maps: dict, into: Path, items_name: str = "items.json") -> None:
    """Both tables, or neither: each is written beside its place first, and both are moved in only once both are written."""
    written = [(into / f"{name}.new", into / name, doc) for name, doc in ((items_name, items), ("maps.json", maps))]
    try:
        for new, _, doc in written:
            new.write_text(text(doc), encoding="utf-8", newline="\n")
        for new, final, _ in written:
            new.replace(final)
    finally:
        for new, _, _ in written:
            new.unlink(missing_ok=True)


def changes(old: dict | None, new: dict) -> list[str]:
    """The IDs added and removed, and the names changed, between two versions of a table."""
    key = "items" if "items" in new else "maps"
    before = {r["id"]: r["name"] for r in (old or {}).get(key, [])}
    after = {r["id"]: r["name"] for r in new[key]}
    lines = [f"added {key[:-1]} {i}: {after[i]}" for i in sorted(after.keys() - before.keys())]
    lines += [f"removed {key[:-1]} {i}: {before[i]}" for i in sorted(before.keys() - after.keys())]
    lines += [f"renamed {key[:-1]} {i}: {before[i]} -> {after[i]}" for i in sorted(before.keys() & after.keys()) if before[i] != after[i]]
    return lines


def _download(into: Path) -> None:
    for name in ("meta.json", *FILES):
        request = urllib.request.Request(SOURCE + name, headers={"User-Agent": "LeafPeek tables update"})
        with urllib.request.urlopen(request, timeout=60) as response:
            (into / name).write_bytes(response.read())


def _old(path: Path) -> dict | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None


def update(source: Path | None, into: Path = TABLES, items_name: str = "items.json") -> list[str]:
    """Builds the tables from OSMS's files (downloaded when `source` is None) into `into`. What changed."""
    with tempfile.TemporaryDirectory() as temporary:
        folder = source or Path(temporary)
        if source is None:
            _download(folder)
        items, maps = build(folder)
    found = changes(_old(into / items_name), items) + changes(_old(into / "maps.json"), maps)
    write(items, maps, into, items_name)
    return found


def _arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("action", choices=["update"], help="update: fetch OSMS Data Explorer's files and rewrite the tables")
    parser.add_argument("--from", dest="source", type=Path, help="a folder holding OSMS's meta.json and files, instead of fetching them")


def _run(args: argparse.Namespace) -> int:
    try:
        found = update(args.source)
    except (ValueError, OSError) as error:
        print(f"not updated: {error}")
        return 1
    print("\n".join(found) if found else "the tables were already up to date")
    return 0


COMMAND = ("tables", "bring the tables of the game's items and maps up to date (docs/game-data.md)", _arguments, _run)
