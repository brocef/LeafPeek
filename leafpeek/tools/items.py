"""`leafpeek items`: the tables of the game's items and maps, where they come from, and what was seen that they lack
(docs/game-data.md, docs/items.md)."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from leafpeek.frames import data
from leafpeek.tables import equipment, items, maps, straight
from leafpeek.tables.seen import SeenItems

MEOWDB_CREDIT = "Links: articles on meowdb.com, run by NiaDB (https://meowdb.com/reuse). Item and map data: OSMS Data Explorer, CC BY 4.0."


def _about(name: str) -> dict:
    return json.loads((Path(items.__file__).with_name(name)).read_text(encoding="utf-8"))["about"]


def _summary() -> None:
    about = _about("items.json")
    print(f"Source: {about['source']}, {about['url']}, {about['licence']} ({about['licence_url']})")
    print(f"Credit: {about['credit']}")
    print(about["names"])
    print(f"Game client build: {about['client_build']}")
    for name, file in (about["files"] | _about("maps.json")["files"]).items():
        print(f"  {name:16} {file['records']:5} records of {file['updated_at'][:10]}, {file['left_out']} left out for having no name")
    table = items.table()
    print(f"Items: {sum(len(i.ids) for i in table)} IDs under {len(table)} names; {sum(1 for i in table if i.id is None)} names are "
          f"shared by several IDs. Maps: {len(maps.table())}.")
    kept = json.loads((Path(items.__file__).with_name("equipment.json")).read_text(encoding="utf-8"))
    print(f"Equipment and scrolls (equipment.json, from items.json of {kept['about']['files']['items.json']['updated_at'][:10]}): "
          f"{len(kept['equipment'])} pieces of equipment with their standard stats and slots, {len(kept['scrolls'])} equipment scrolls "
          f"with their effects; {len(equipment.stat_names())} stat names.")
    print("Bring the tables up to date with `leafpeek tables update`. Look one up with `leafpeek items --find <text>`.")


def _find(text: str) -> None:
    def has(name: str) -> bool:
        return wanted in straight(name).casefold()

    wanted = straight(text).casefold()
    found = sorted((i for i in items.table() if has(i.name)), key=lambda i: (i.name, i.category))
    print(f"items: {len(found)}")
    for item in found:
        links = [link for i in item.ids if (link := items.meowdb_url(i))]
        print(f"  {', '.join(map(str, item.ids)):18} {item.category:6} {item.sub_category:20} {item.name}" + (f"  {links[0]}" if links else ""))
    places = sorted((m for m in maps.table() if has(m.name) or has(m.street)), key=lambda m: m.id)
    print(f"maps: {len(places)}")
    for place in places:
        print(f"  {place.id:>10} {place.street} / {place.name} ({place.region}{', town' if place.town else ''})  {maps.meowdb_url(place.id)}")
    if found or places:
        print(MEOWDB_CREDIT)


def _run(args: argparse.Namespace) -> int:
    if args.find:
        _find(args.find)
        return 0
    _summary()
    seen = SeenItems(data.data_folder() / "items")
    waiting = seen.waiting()
    print(f"\nnot in the tables: {len(waiting)}" + (" (run `leafpeek tables update`; if they stay, the source lacks them)" if waiting else ""))
    for shown, category, at in waiting:
        print(f"        {category:8} {shown:20} first seen {at[:16].replace('T', ' ')}")
    print(f"\npictures without a name: {len(seen.unnamed())}")
    for path in seen.unnamed():
        print(f"        {path}")
    return 0


def _arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--find", metavar="TEXT", help="list the items and maps whose names (or streets) contain the text")


COMMAND = ("items", "the tables of the game's items and maps, and what was seen that they lack", _arguments, _run)
