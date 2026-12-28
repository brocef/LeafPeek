"""The made-up cases of tools/answers_making.py. Every name in them is made up or the game's own, from tests/osms."""

from __future__ import annotations

import copy
import hashlib
import json
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import answers_making_collect
import answers_making_letters

ROOT = Path(__file__).resolve().parents[1]
OSMS = {name: json.loads((ROOT / "tests" / "osms" / name).read_text(encoding="utf-8")) for name in ("meta.json", "items.json", "cash_shop.json", "maps.json")}
Case = dict[str, Any]
Files = dict[str, Any]
COPY = "copy of LeafPeek"
TABLES = f"{COPY}/leafpeek/tables"
TEMPLATES = f"{COPY}/leafpeek/builtin/templates"
FIXTURES = f"{COPY}/tests/fixtures"


def osms(change: Callable[[Files], Any] = lambda files: None, about: Callable[[Files], Any] = lambda meta: None) -> Files:
    """OSMS's files with a change, and a meta.json that fits them, or fits not after `about`."""
    files = copy.deepcopy(OSMS)
    change(files)
    texts = {name: json.dumps(records, ensure_ascii=name != "maps.json") for name, records in files.items() if name != "meta.json"}
    for name, text in texts.items():
        files["meta.json"]["files"][name].update(sha256=hashlib.sha256(text.encode()).hexdigest(), records=len(files[name]))
    about(files["meta.json"])
    return {f"osms/{name}": {"text": text} for name, text in {**texts, "meta.json": json.dumps(files["meta.json"])}.items()}


def of(files: Files, item: int) -> Files:
    return next(record for record in files["items.json"] if record["id"] == item)


def twins(files: Files, first: int, second: int, **fields: Any) -> None:
    one = {"id": first, "name": f"Twin {first}", "category": "Consumable", "sub_category": "Consume", "price": 500, "spec": {"hpR": 35, "x": [1, True]}, "icon_url": "a.png"}
    files["items.json"] += [one, {**copy.deepcopy(one), "id": second, "icon_url": "b.png", **fields}]


def tables() -> Iterator[Case]:
    update = ["tables", "update", "--from", "{folder}/osms", "--copy", "{folder}/copy of LeafPeek"]

    def case(name: str, files: Files, **more: Any) -> Case:
        return {"case": f"tables, {name}", "command": update, "files": {TABLES: {"folder": True}, **files}, **more}

    yield case("new", osms())
    shipped = {f"{TABLES}/{name}": {"copy": f"leafpeek/tables/{name}"} for name in ("maps.json",)}
    yield case("maps that were there", {**osms(), **shipped})
    yield {**case("no folder to write into", osms()), "command": [*update[:-1], "{folder}/none"]}
    yield {**case("no folder to read", osms()), "command": ["tables", "update", "--from", "{folder}/none", "--copy", "{folder}/copy of LeafPeek"]}
    for name in ("items.json", "meta.json", "maps.json"):
        yield case(f"without {name}", osms(), gone=[f"osms/{name}"])

    def item(number: int, **fields: Any) -> Callable[[Files], Any]:
        return lambda files: of(files, number).update(fields)

    def without(number: int, field: str) -> Callable[[Files], Any]:
        return lambda files: of(files, number).pop(field)

    def deeper(number: int, block: str, **fields: Any) -> Callable[[Files], Any]:
        return lambda files: of(files, number).setdefault(block, {}).update(fields)

    def effect(**fields: Any) -> Callable[[Files], Any]:
        return lambda files: of(files, 2040510)["scroll"]["stats"].update(fields)

    changes: dict[str, Callable[[Files], Any]] = {
        "a name with spaces": item(2000000, name="  Red \u00a0Pötion’s\n"), "a name of spaces": item(2000000, name=" \n"), "no name": item(2000000, name=None), "a name that is a number": item(2000000, name=5),
        "an ID of another kind": item(2000000, id=9000000), "an ID that is a text": item(2000000, id="2000000"), "an ID that is true": item(2000000, id=True), "an ID below 0": item(2000000, id=-5),
        "a lost field": without(2000000, "sub_category"), "two lost fields": lambda files: [without(2000000, field)(files) for field in ("category", "sub_category")],
        "an ID twice": lambda files: files["items.json"].append(copy.deepcopy(of(files, 2000000))), "an ID in both files": lambda files: files["cash_shop.json"].append({"item_id": 2000000, "name": "x", "category": "y"}),
        "a map twice": lambda files: files["maps.json"].append(copy.deepcopy(files["maps.json"][0])), "a map without a name": lambda files: files["maps.json"][0].update(name=""),
        "a map whose town is a text": lambda files: files["maps.json"][0].update(is_town="false"), "a map without a street": lambda files: files["maps.json"][0].update(street_name=None),
        "something other than records": lambda files: files["maps.json"].append(5), "no maps": lambda files: files["maps.json"].clear(),
        "no scroll block": without(2040510, "scroll"), "a stray scroll block": item(1051014, scroll={"success_rate": 10, "stats": {"incDEX": 3}}), "a scroll block of null": item(1051014, scroll=None),
        "an unknown effect": effect(incHealing=1), "an effect of 0": effect(incDEX=0), "an effect below 0": effect(incDEX=-3), "an effect as text": effect(incDEX="3"), "an effect that does not count": effect(accountSharable=1),
        "an unknown stat": deeper(1051014, "stats", incHealing=1), "a requirement": deeper(1051014, "stats", reqSomething=1, attackSpeed=4), "stats of 0": deeper(1051014, "stats", incSTR=0, incLUK="0"),
        "a scroll without equipment": lambda files: files["items.json"].insert(0, {**copy.deepcopy(of(files, 2040000)), "id": 2041000, "name": "Cape Accuracy Scroll: Lesser"}),
        "one name, two effects": lambda files: of(files, 2040521)["scroll"]["stats"].update(incDEX=2), "stats that are a list": item(1051014, stats=[1]), "stats that are an empty list": item(1051014, stats=[]),
        "no stats": item(1051014, stats=None), "a gender not known": item(1051014, gender="any"), "a man's": item(1051014, gender="male"),
        "twins": lambda files: twins(files, 2000021, 2000022), "twins of another price": lambda files: twins(files, 2000021, 2000022, price=501),
        "twins with one field more": lambda files: twins(files, 2000021, 2000022, later=0), "twins with numbers written otherwise": lambda files: twins(files, 2000021, 2000022, price=500.0, spec={"x": [True, 1], "hpR": 35}),
        "twins that are equipment": lambda files: twins(files, 1002921, 1002922, category="Consumable"),
        "Cash Shop twins": lambda files: files["cash_shop.json"].extend({"item_id": n, "name": "Loud Megaphone", "category": "Any", "count": 1} for n in (5070001, 5070011)),
    }
    for value in (0, 1, 100, 101, 10.5, "10", None, True):
        changes[f"a success rate of {value!r}"] = lambda files, value=value: of(files, 2040510)["scroll"].update(success_rate=value)
        changes[f"a destroy rate of {value!r}"] = lambda files, value=value: of(files, 2040511)["scroll"].update(destroy_rate=value)
        changes[f"{value!r} slots"] = deeper(1051014, "stats", tuc=value)
    for value in (6.5, "six", "6", "-6", "", True, None, [1]):
        changes[f"a stat of {value!r}"] = deeper(1051014, "stats", incDEX=value)
    changes["slots below 0"] = deeper(1051014, "stats", tuc=-1)
    for name, change in changes.items():
        yield case(name, osms(change))
    yield case("a wrong count", osms(about=lambda meta: meta["files"]["maps.json"].update(records=99)))
    yield case("a wrong sum", osms(about=lambda meta: meta["files"]["maps.json"].update(sha256="0" * 64)))
    yield case("a file that is not listed", osms(about=lambda meta: meta["files"].pop("cash_shop.json")))
    yield case("no build named", osms(about=lambda meta: meta.pop("client_build", None)))
    # A second run over what the first wrote: the first case's tables, made here by hand of what it needs
    old = {"items": [{"id": 1, "name": "Gone"}, {"id": 2000000, "name": "Other Name"}, {"id": 4000000, "name": "Blue Snail Shell"}]}
    maps = {"maps": [{"id": 1, "name": "Mushroom Town - West Entrance", "street": "Maple Road", "region": "Maple Island", "town": True}]}
    equipment = {"equipment": [{"id": 5, "name": "Old Hat"}], "scrolls": [{"id": 6, "name": "Old Scroll"}]}
    yield case("changes since the last time", {**osms(), **{f"{TABLES}/{name}.json": {"text": json.dumps(table)} for name, table in (("items", old), ("maps", maps), ("equipment", equipment))}})
    yield case("an old table that cannot be read", {**osms(), f"{TABLES}/items.json": {"text": "{"}})


def icons() -> Iterator[Case]:
    folder = "copy/data/current/images/items"
    names = {1: "Same", 2: "Same", 3: "Different", 4: "Different", 5: "Alone", 6: "One without", 7: "One without", 8: "Curly’s", 9: "Curly's", 10: "None have", 11: "None have", 12: "Zwei ü", 13: "Zwei ü"}
    pictures = {1: "a", 2: "a", 3: "a", 4: "b", 5: "a", 6: "a", 8: "c", 9: "c", 12: "d", 13: "d", 14: "e"}
    table = {f"{TABLES}/items.json": {"text": json.dumps({"items": [{"id": n, "name": name} for n, name in names.items()]})}}
    files = {**table, **{f"{folder}/{n:08d}.png": {"text": text} for n, text in pictures.items()}, f"{folder}/00000001.effect.webp": {"text": "x"}, f"{folder}/123.png": {"text": "x"}, "copy/other.txt": {"text": "x"}}
    command = ["tables", "icons", "--from", "{folder}/copy", "--copy", "{folder}/copy of LeafPeek"]

    def old(text: str) -> Files:
        return {f"{TABLES}/shared-icons.json": {"text": text}}

    yield {"case": "icons, new", "command": command, "files": files, "git": "copy"}
    before = {"about": {}, "names": {"Same": [1, 2, 3], "Gone": [7, 8], "Curly’s": [8, 9]}, "pictures": [[1, 2, 3, 5, 6]]}
    yield {"case": "icons, changes since the last time", "command": command, "files": {**files, **old(json.dumps(before))}, "git": "copy"}
    for n, text in enumerate(("[]", "{", '{"names": 5}', '{"names": {}, "pictures": 5}', '{"pictures": [[1, 2, 3, 5, 6]]}')):
        yield {"case": f"icons, an old list that is odd {n + 1}", "command": command, "files": {**files, **old(text)}, "git": "copy"}
    yield {"case": "icons, none shared", "command": command, "files": {**table, f"{folder}/00000001.png": {"text": "a"}}, "git": "copy"}
    yield {"case": "icons, a copy without icons", "command": command, "files": {**table, "copy/other.txt": {"text": "x"}}, "git": "copy"}
    yield {"case": "icons, no item table", "command": command, "files": {TABLES: {"folder": True}, **{name: what for name, what in files.items() if name.startswith("copy/")}}, "git": "copy"}


def cases() -> Iterator[Case]:
    yield from tables()
    yield from icons()
    yield from answers_making_letters.cases()
    yield from answers_making_collect.cases()
