"""`leafpeek tables`: `icons` lists the names whose items share one icon (leafpeek/tools/item_icons.py), and `update`, which is here,
brings the tables of the game's items, maps, and equipment and scrolls up to date from OSMS Data Explorer (docs/game-data.md). A
developer runs them. While it reads the game, LeafPeek fetches nothing but item icons (design sections 2 and 11).

Only facts are kept: IDs, names, categories, streets and regions; and, in their own table (`equipment.json`), each piece of
equipment's gender, standard stats and slot count, and each equipment scroll's effect, success and destroy rates. Descriptions,
prices, pictures and links are left out; of them an item keeps one answer, whether they agree for every ID of its name
(`_agreeing`). The meowdb link table (`meowdb.json`) is never touched here.

The three tables one run writes carry one generation id, made from every OSMS file the run reads, and `leafpeek.tables` refuses
to use them unless all three have the same one: three files cannot be replaced at once, so a run stopped between two moves
leaves tables that do not belong together (the scrolled-item price item's spec, decision 3).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import tempfile
import urllib.request
from pathlib import Path

SOURCE = "https://osmsdataexplorer.com/data/api/v1/"
# Every OSMS file the update reads besides meta.json. A file the builder comes to read must be added here, so that it is checked
# against meta.json and joins the generation id (`generation`).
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
               "digit of its ID. An item is marked `one_item` when several IDs have its name and their records agree in every "
               "field but the ID and the picture's address; equipment is never marked. Made with `leafpeek tables update` "
               "(docs/game-data.md).",
    "names": "The game's names are (c) Nexon. No licence here covers them.",
}
EQUIPMENT_CHANGES = ("Only equipment's IDs, names, genders, slot counts (OSMS's tuc) and standard stats, and equipment scrolls' IDs, "
                     "names, tiers, success and destroy rates and effects are kept, from items.json. Stats are named as the game's "
                     "descriptions name them, and stats of 0 are left out. A scroll's kind is its ID without its last two digits, "
                     "less 20300: the first three digits of the IDs of the equipment it is for. Names have spaces and line breaks at "
                     "their ends removed, and records with no name are left out. Made with `leafpeek tables update` (docs/game-data.md).")
TABLES = Path(__file__).resolve().parent.parent / "tables"
# The tables one run writes, in the order they are moved into place
WRITTEN = ("items.json", "maps.json", "equipment.json")

# OSMS's stat keys, as the game's item descriptions name them. Seen in descriptions: all but Speed and Jump (tests of the
# descriptions reader, and the owner's Mac captures of 2026-12-14, which showed "Critical Rate" and "Critical Damage" written in
# full). Speed and Jump are the scrolls' own wording; a wrong name there can only fail to match a description, which gives no
# verdict, never a wrong one.
STAT_NAMES = {"incSTR": "STR", "incDEX": "DEX", "incINT": "INT", "incLUK": "LUK", "incMHP": "MaxHP", "incMMP": "MaxMP",
              "incWAT": "Weapon Attack", "incPDD": "Weapon Def.", "incMDD": "Magic Def.", "incACC": "Accuracy", "incEVA": "Evasion",
              "incMAD": "Magic Attack", "incCRT": "Critical Rate", "incCRD": "Critical Damage", "incSpeed": "Speed", "incJump": "Jump"}
# Keys known not to be stats a description shows; any other key stops the update, so a new kind of stat is seen. Every key
# beginning with "req" is a requirement. A key left out here whose line an item's description shows must be named, as the
# description names it, in the Market Analyzer's `verdict.LEFT_OUT`, or that item's stats never match the table.
NOT_STATS = frozenset({"tuc", "attackSpeed", "knockback", "recovery"})
NOT_EFFECTS = frozenset({"accountSharable"})
PET_EQUIPMENT = 180  # the one kind of scroll with no equipment in OSMS's items.json


def kind(scroll_id: int) -> int:
    """The first three digits of the IDs of the equipment an equipment scroll is for: 2040508 (an overall's) gives 105."""
    return scroll_id // 100 - 20300


def is_equipment_scroll(item_id: int) -> bool:
    return item_id // 10000 == 204


def generation(files: dict[str, bytes]) -> str:
    """The id of one set of OSMS files: the sha256 of the lines "<name> <sha256 of its bytes>", one per file, by name."""
    lines = "".join(f"{name} {hashlib.sha256(files[name]).hexdigest()}\n" for name in sorted(files))
    return hashlib.sha256(lines.encode()).hexdigest()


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


def _whole(value, low: int | None = None, high: int | None = None) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and (low is None or value >= low) and (high is None or value <= high)


def _stats(found: dict, allowed: frozenset[str], where: str) -> dict[str, int]:
    """The stats among `found` under the descriptions' names, with those of 0 left out. A key that is neither a stat nor known
    not to be one, or a stat that is not a whole number, raises ValueError naming `where`. A whole number written as text is
    taken as that number: OSMS's file of 2026-12-09 has one, Ribboned Pig Headband's incPDD "26"."""
    stats = {}
    for key, value in found.items():
        if key in STAT_NAMES:
            if isinstance(value, str) and re.fullmatch(r"-?[0-9]+", value):
                value = int(value)
            if not _whole(value):
                raise ValueError(f"{where} has {key} {value!r}, not a whole number")
            if value:
                stats[STAT_NAMES[key]] = value
        elif key not in allowed and not (allowed is NOT_STATS and key.startswith("req")):
            raise ValueError(f"{where} has {key}, which is not a stat known here")
    return stats


def _equipment(records: list[dict]) -> tuple[list[dict], list[dict]]:
    """Every piece of equipment and every equipment scroll in OSMS's items.json, checked (decision 3 of the scrolled-item
    price item's spec): anything not as expected raises ValueError naming the record."""
    equipment, scrolls = {}, {}
    for record in records:
        item_id, name = int(record["id"]), _clean(record["name"])
        where = f"item {item_id} ({name or 'no name'})"
        scroll = record.get("scroll")
        if is_equipment_scroll(item_id) != isinstance(scroll, dict):
            raise ValueError(f"{where} has an equipment scroll's ID and no scroll block" if is_equipment_scroll(item_id)
                             else f"{where} has a scroll block without an equipment scroll's ID")
        if not name:
            continue
        if record["category"] == "Equipment":
            stats = record.get("stats") or {}
            if not isinstance(stats, dict):
                raise ValueError(f"{where} has stats that are not a record")
            slots = stats.get("tuc")
            if slots is not None and not _whole(slots, 0):
                raise ValueError(f"{where} has tuc {slots!r}, not a whole number from 0 up")
            gender = {"female": "F", "male": "M"}.get(record.get("gender") or "")
            equipment[item_id] = {"id": item_id, "name": name, "gender": gender, "slots": slots, "stats": _stats(stats, NOT_STATS, where)}
        if scroll is not None:
            success, destroy, effects = scroll.get("success_rate"), scroll.get("destroy_rate"), scroll.get("stats")
            if not _whole(success, 1, 100):
                raise ValueError(f"{where} has success_rate {success!r}, not a whole number from 1 to 100")
            if destroy is not None and not _whole(destroy, 0, 100):
                raise ValueError(f"{where} has destroy_rate {destroy!r}, not a whole number from 0 to 100")
            if not isinstance(effects, dict):
                raise ValueError(f"{where} has a scroll block without its stats")
            adds = _stats(effects, NOT_EFFECTS, where)
            if not adds or any(amount <= 0 for amount in adds.values()):
                raise ValueError(f"{where} has an effect that is not a whole number above 0")
            scrolls[item_id] = {"id": item_id, "name": name, "kind": kind(item_id), "tier": scroll.get("tier"),
                                "success": success / 100, "destroy": (destroy or 0) / 100, "adds": adds}
    kinds = {item_id // 10000 for item_id in equipment}
    by_name: dict[str, dict] = {}
    for scroll in scrolls.values():
        if scroll["kind"] not in kinds and scroll["kind"] != PET_EQUIPMENT:
            raise ValueError(f"item {scroll['id']} ({scroll['name']}) is a scroll for kind {scroll['kind']}, and no equipment has it")
        same = by_name.setdefault(scroll["name"], scroll)
        if any(same[k] != scroll[k] for k in ("kind", "success", "destroy", "adds")):
            raise ValueError(f"items {same['id']} and {scroll['id']} are both {scroll['name']}, with different effects")
    return [equipment[i] for i in sorted(equipment)], [scrolls[i] for i in sorted(scrolls)]


def _agreeing(named: dict[str, dict[int, dict]]) -> set[int]:
    """The IDs of every name that several IDs have and whose records, as OSMS gives them, agree in every field but the ID and the
    picture's address, so that nothing OSMS says tells them apart. `named` holds each name's records by ID. Every field counts, one
    not known here too. A name with a piece of equipment is left out: the Cash Shop's records of equipment say so little (a name, a
    kind and mostly no description) that they agree for items that differ."""
    found: set[int] = set()
    for records in named.values():
        if len(records) < 2 or any(CATEGORIES[str(i)[0]] == "Equip" for i in records):
            continue
        first, *others = ({k: v for k, v in r.items() if k not in ("id", "item_id", "icon_url")} for r in records.values())
        if all(other == first for other in others):
            found |= records.keys()
    return found


def build(folder: Path) -> tuple[dict, dict, dict]:
    """The items, maps and equipment tables, from OSMS's files in `folder`, checked first. All three carry the generation id
    of the files read."""
    meta = check(folder)
    raw = {name: (folder / name).read_bytes() for name in ("meta.json", *FILES)}
    if json.loads(raw["meta.json"]) != meta:  # the file changed between the check and this read
        raise ValueError("meta.json changed while it was read")
    for name in FILES:
        if hashlib.sha256(raw[name]).hexdigest() != meta["files"][name]["sha256"]:
            raise ValueError(f"{name} does not match the sha256 in meta.json")
    made = generation(raw)
    files = {name: json.loads(raw[name]) for name in FILES}
    found, left_out = {}, {}
    named: dict[str, dict[int, dict]] = {}
    for name, key, sub, cash in (("items.json", "id", "sub_category", False), ("cash_shop.json", "item_id", "category", True)):
        for record in files[name]:
            item_id, item_name = int(record[key]), _clean(record["name"])
            if not item_name:
                left_out[name] = left_out.get(name, 0) + 1
                continue
            if item_id in found:
                raise ValueError(f"item {item_id} is in OSMS's files twice")
            found[item_id] = {"id": item_id, "name": item_name, "category": _category(item_id, name), "sub_category": _clean(record[sub]), "cash": cash}
            named.setdefault(item_name, {})[item_id] = record
    for item_id in _agreeing(named):
        found[item_id]["one_item"] = True
    maps = {}
    for record in files["maps.json"]:
        map_id, map_name = int(record["id"]), _clean(record["name"])
        if not map_name:
            left_out["maps.json"] = left_out.get("maps.json", 0) + 1
            continue
        if map_id in maps:
            raise ValueError(f"map {map_id} is in OSMS's files twice")
        maps[map_id] = {"id": map_id, "name": map_name, "street": _clean(record["street_name"]), "region": _clean(record["region"]), "town": bool(record["is_town"])}

    equipment, scrolls = _equipment(files["items.json"])

    def about(names: tuple[str, ...], **changed: str) -> dict:
        return ABOUT | changed | {"client_build": meta.get("client_build", ""), "generation": made,
                                  "files": {n: {k: meta["files"][n][k] for k in ("sha256", "records", "updated_at")} | {"left_out": left_out.get(n, 0)} for n in names}}

    return ({"about": about(("items.json", "cash_shop.json")), "items": [found[i] for i in sorted(found)]},
            {"about": about(("maps.json",)), "maps": [maps[i] for i in sorted(maps)]},
            {"about": about(("items.json",), changes=EQUIPMENT_CHANGES), "equipment": equipment, "scrolls": scrolls})


def _lists(doc: dict) -> list[str]:
    return [key for key in doc if key != "about"]


def text(doc: dict) -> str:
    """A table as written: the about block, then one record per line, so that a change shows as a few changed lines."""
    about = json.dumps(doc["about"], indent=1, ensure_ascii=False).replace("\n", "\n ")
    parts = [f' "about": {about}']
    for key in _lists(doc):
        records = ",\n".join("  " + json.dumps(record, ensure_ascii=False) for record in doc[key])
        parts.append(f' "{key}": [\n{records}\n ]')
    return "{\n" + ",\n".join(parts) + "\n}\n"


def write(items: dict, maps: dict, equipment: dict, into: Path, items_name: str = "items.json") -> None:
    """The three tables: each is written beside its place first, and they are moved in, in the order of `WRITTEN`, only once
    all three are written, so a failure while writing leaves the tables as they were. A failure between two moves is not
    undone (no file system replaces three files as one); the generation id makes the loaders refuse the mix."""
    written = [(into / f"{name}.new", into / name, doc) for name, doc in ((items_name, items), ("maps.json", maps), ("equipment.json", equipment))]
    try:
        for new, _, doc in written:
            new.write_text(text(doc), encoding="utf-8", newline="\n")
        for new, final, _ in written:
            new.replace(final)
    finally:
        for new, _, _ in written:
            new.unlink(missing_ok=True)


SINGULAR = {"items": "item", "maps": "map", "equipment": "equipment", "scrolls": "scroll"}


def changes(old: dict | None, new: dict) -> list[str]:
    """The IDs added and removed, and the names and other fields changed, between two versions of a table."""
    lines = []
    for key in _lists(new):
        one = SINGULAR[key]
        before = {r["id"]: r for r in (old or {}).get(key, [])}
        after = {r["id"]: r for r in new[key]}
        lines += [f"added {one} {i}: {after[i]['name']}" for i in sorted(after.keys() - before.keys())]
        lines += [f"removed {one} {i}: {before[i]['name']}" for i in sorted(before.keys() - after.keys())]
        for i in sorted(before.keys() & after.keys()):
            if before[i]["name"] != after[i]["name"]:
                lines.append(f"renamed {one} {i}: {before[i]['name']} -> {after[i]['name']}")
            elif before[i] != after[i]:
                lines.append(f"changed {one} {i}: {after[i]['name']}")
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
        items, maps, equipment = build(folder)
    found = changes(_old(into / items_name), items) + changes(_old(into / "maps.json"), maps) + changes(_old(into / "equipment.json"), equipment)
    write(items, maps, equipment, into, items_name)
    return found


def _arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("action", choices=["update", "icons"],
                        help="update: fetch OSMS Data Explorer's files and rewrite the three tables; icons: list again the names whose "
                             "items all have the same icon, from the file list of OSMS's public repository (no picture is downloaded)")
    parser.add_argument("--from", dest="source", type=Path,
                        help="instead of fetching: a folder holding OSMS's meta.json and files, or for icons a Git copy of the repository")


def _run(args: argparse.Namespace) -> int:
    from leafpeek.tools import item_icons  # here: only this command needs it

    icons = args.action == "icons"
    try:
        found = item_icons.update(args.source, TABLES) if icons else update(args.source)
    except (ValueError, OSError) as error:
        print(f"not updated: {error}")
        return 1
    print("\n".join(found) if found else f"the {'list of shared icons was' if icons else 'tables were'} already up to date")
    return 0


COMMAND = ("tables", "bring the tables of the game's items, maps, and equipment and scrolls, or the list of shared icons, up to date (docs/game-data.md)", _arguments, _run)
