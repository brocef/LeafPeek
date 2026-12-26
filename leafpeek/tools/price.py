"""`leafpeek price`: what a scrolled piece of equipment would cost on average to make from a clean one, from the Market
Analyzer's own scans, and how an asking price compares (the scrolled-item price item: spec decision 7). For example
`leafpeek price "Blue Avenger" --stats LUK+10 DEX+3 --asking 3999999`.

It reads the Market Analyzer's database read-only, and changes nothing in its folder: no file is made, written or removed,
and a visit LeafPeek has open stays open (`Store.read_only`). The data folder is found as the other tools find it, but never
made. Nothing is fetched. Exit codes: 0 with a figure; 1 when a price is missing, the item can't be made or there are too
many stats; 2 for a name, stat or argument it does not know or cannot use (an ID that is not the name's, --good not below
--bad), or no database it can read."""

from __future__ import annotations

import argparse
import re
import sqlite3
import time
from pathlib import Path

from leafpeek.frames import data
from leafpeek.plugins.market_analyzer import prices, scrolling
from leafpeek.plugins.market_analyzer import verdict as v
from leafpeek.plugins.market_analyzer.store import Damaged, NeedsRecovery, NotRollbackMode, Store
from leafpeek.tables import equipment

DATABASE = Path("plugin-data") / "market_analyzer" / "scans.sqlite3"
SHORT = {"STR": "STR", "DEX": "DEX", "INT": "INT", "LUK": "LUK", "HP": "MaxHP", "MP": "MaxMP", "WATT": "Weapon Attack",
         "MATT": "Magic Attack", "WDEF": "Weapon Def.", "MDEF": "Magic Def.", "ACC": "Accuracy", "AVOID": "Evasion", "SPEED": "Speed",
         "JUMP": "Jump"}
WIDTH = 42  # the names' column in the list of prices


def _folded(text: str) -> str:
    return re.sub(r"[\s.]", "", text).casefold()


def stat_name(text: str) -> str | None:
    """The description's name for a stat given as the description writes it (any case, spaces and dots optional) or by its
    short form."""
    names = {_folded(name): name for name in equipment.stat_names()} | {_folded(short): name for short, name in SHORT.items()}
    return names.get(_folded(text))


def _stats(given: list[str]) -> list[tuple[str, int]] | str:
    found = []
    for text in given:
        parts = re.fullmatch(r"(.+?)\+(\d+)", text.strip())
        name = stat_name(parts[1]) if parts else None
        if name is None:
            accepted = sorted(equipment.stat_names()) + [f"{short} ({name})" for short, name in SHORT.items() if short != name]
            return f"unknown stat {text!r}: give STAT+N with STAT one of {', '.join(accepted)}"
        found.append((name, int(parts[2])))
    return found


def _record(args: argparse.Namespace) -> equipment.Equipment | str:
    if args.id is not None:
        found = equipment.by_id(args.id)
        if found is None:
            return f"no equipment has the ID {args.id}"
        if equipment.named(args.name) != found.name:
            return f"the ID {args.id} is {found.name}, not {args.name}"
        return found
    name = equipment.named(args.name)
    if name is None:
        return f"no equipment is named {args.name!r} in the item table"
    records = equipment.of(name, args.gender)
    if not records:
        return f"no {args.gender} version of {name}"
    if any(not records[0].same_build(other) for other in records[1:]):
        listed = "; ".join(f"{r.id} (kind {r.kind}{', ' + r.gender if r.gender else ''})" for r in records)
        return f"several items are named {name}, and they differ: {listed}. Name one with --id."
    return records[0]


def _price(found: prices.MarketValue | None, counted: bool) -> str:
    if found is None:
        return "no price seen" + ("" if counted else " (not counted)")
    return f"{round(found.price):>10,}  {found.how}"


def _variation(record: equipment.Equipment, wanted: tuple[tuple[str, int], ...]) -> str:
    parts = [f"{v.variation(record.stats.get(stat, 0))} {stat}" for stat, _ in wanted if record.stats.get(stat, 0) > 0]
    return " and ".join(parts) + " either way" if parts else "no wanted stat varies"


def _report(record: equipment.Equipment, found: v.Verdict, days: int, world: str | None = None) -> int:
    """`world`: the one its prices are of, where that has to be said."""
    gender = f" ({record.gender})" if record.gender else ""
    standard = ", ".join(f"{stat} {amount}" for stat, amount in sorted(record.stats.items()))
    print(f"{record.name}{gender}: {record.slots} slots; standard {standard or 'none'}")
    if isinstance(found, v.Unmatched):
        print(f"Can't price {record.name}: {found.why}")
        return 2
    if isinstance(found, v.Clean):
        print("Nothing to scroll: every stat given is within what a clean one can have.")
        return 1
    if isinstance(found, v.Priced):
        print("Wanted from scrolls, from a clean one of standard stats: " + ", ".join(f"{stat} +{amount}" for stat, amount in found.wanted))
    if world is not None and isinstance(found, (v.Priced, v.Missing, v.CannotMake)):
        print(f"World: {world}, the last one known (each world has its own prices)")
    if isinstance(found, (v.Priced, v.Missing)):
        print(f"Prices, from the Market Analyzer's scans of the last {days} day{'s' * (days != 1)}:")
        for name, price, counted in found.used:
            label = f"{name} (clean)" if name == record.name else name
            print(f"  {label:{WIDTH}}{_price(price, counted)}")
    if isinstance(found, v.Missing):
        print("No price seen yet for:")
        for name in found.names:
            print(f"  {name}")
        return 1
    if isinstance(found, v.CannotMake):
        print(f"It {found.why}.")
        if found.lucky is not None:
            print(f"From a lucky clean one, if clean stats vary as assumed: {v.money(found.lucky.expected)} ({round(found.lucky.expected):,})")
        return 1
    if isinstance(found, v.TooMany):
        print("Too many stats to work out.")
        return 1
    figure = found.figure.expected
    print(f"Cost to make from a clean one of standard stats: {v.money(figure)} ({round(figure):,})")
    print(f"First scroll to use: {found.figure.first}")
    if found.asking is not None:
        print(f"Asking {round(found.asking):,}: {v.judged(found)}.")
    if (spread := v.range_text(found)) is not None:
        full = " to ".join(f"{round(end.expected):,}" if isinstance(end, scrolling.Cost) else "-" for end in (found.lucky, found.unlucky))
        print(f"If clean stats vary as assumed (up to {_variation(record, found.wanted)}), from a lucky to an unlucky clean one: {spread}")
        print(f"({full})")
    if found.chaos_left_out:
        print("Chaos scrolls not counted: no price seen.")
    return 0


def _run(args: argparse.Namespace) -> int:
    stats = _stats(args.stats)
    if isinstance(stats, str):
        print(stats)
        return 2
    if args.good >= args.bad:
        print(f"--good ({args.good}) must be below --bad ({args.bad})")
        return 2
    record = _record(args)
    if isinstance(record, str):
        print(record)
        return 2
    if record.slots is None:
        print(f"{record.name}: its slots are not known")
        return 2
    if args.slots_left < 0 or args.slots_left > record.slots:
        print(f"--slots-left must be from 0 to {record.slots}")
        return 2
    path = (args.data if args.data is not None else data.data_folder(make=False)) / DATABASE
    try:
        store = Store.read_only(path)
    except FileNotFoundError:
        print(f"No database: the Market Analyzer has not recorded anything at {path}")
        return 2
    except NeedsRecovery:
        print("The Market Analyzer's database needs LeafPeek to open it once after a crash; start LeafPeek, or try again while it runs")
        return 2
    except NotRollbackMode:
        print("The Market Analyzer's database is in a mode this command does not read (WAL); LeafPeek did not make it so")
        return 2
    except Damaged:
        print("The Market Analyzer's database is damaged; LeafPeek moves it aside when it next starts")
        return 2
    except (sqlite3.OperationalError, PermissionError) as error:
        print(f"The Market Analyzer's database at {path} could not be read: {error}")
        return 2
    try:
        now = time.time()
        world = store.newest_world()  # each has its own market, and the last shop seen says best on which the player is
        named = world if len(store.worlds()) > 1 else None  # with one market there is nothing to tell apart
        given = [(stat, record.stats.get(stat, 0) + added, added) for stat, added in stats]
        found = v.judge(record.name, record.gender, None, None, given, args.slots_left, args.asking,
                        lambda name: prices.values(store, name, now, days=args.days, world=world).listed,
                        lambda name: prices.low(store, name, now, days=args.days, world=world), args.good, args.bad, record=record)
    finally:
        store.close()
    return _report(record, found, args.days, named)


def _whole(text: str) -> int:
    return int(text.replace(",", ""))


def _arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("name", help="the equipment's name, as the item table has it (any case)")
    parser.add_argument("--stats", nargs="+", required=True, metavar="STAT+N",
                        help="what the description shows as added, the +3 in (6 + 3): STR+3, LUK+10, WeaponDef+5, WATT+2 ...")
    parser.add_argument("--slots-left", type=int, default=0, help="the description's remaining enhancements (default 0)")
    parser.add_argument("--asking", type=_whole, help="the asking price, to judge")
    parser.add_argument("--gender", choices=["F", "M"], help="needed only when the item's versions differ")
    parser.add_argument("--id", type=int, help="the game's ID, when several pieces of equipment have the name")
    parser.add_argument("--days", type=int, default=7, help="how many days of scans to use (default 7)")
    parser.add_argument("--good", type=int, default=-10, help="percent at or below which a price is called less than making one")
    parser.add_argument("--bad", type=int, default=10, help="percent at or above which a price is called a bad deal")
    parser.add_argument("--data", type=Path, help="the data folder (default: the one LeafPeek uses)")


COMMAND = ("price", "what a scrolled piece of equipment costs to make from a clean one, from the Market Analyzer's scans", _arguments, _run)
