"""Writes Python's answers for the helpers (leafpeek/helpers/) and the tables of maps and equipment (leafpeek/tables/), which Rust then has to give too.

    python tools/answers_helpers.py write                  rust/books/helpers.jsonl
    python tools/answers_helpers.py check                  says whether Python still gives the answers of that book, and writes nothing
    python tools/answers_helpers.py tests <file>           every sequence of the Python tests, also those that the book leaves out for its size
    python tools/answers_helpers.py many <file> [--first 0] [--seeds 200] [--steps 300]
                                                           made-up evenings, too many to be kept. The same numbers give the same evenings

A line is one case in the form of the book of single functions (tools/answers.py), so that `leafpeek-dev functions` reads it, and a browser too. For what
remembers something, a case is a whole sequence: `steps` in its arguments, and in its answer what each step changed in what can be asked. So a line can be
compared alone. What the tests give to a helper is written down while they run; then Python is asked again, with those steps alone.

How a step is written, to be short:
- `state`: what differs from the state before, or `anew`: all of it, as pairs, since the order of the values counts. A name alone is gone. `v:exp` is a value, `r:exp` when it was read (null: with the picture) and whether it is visible, `a:exp` an
  area.
- A row of a player's shop is its number in the case's `rows`.
- A time is a plain number where its digits say it exactly, else its bits."""

from __future__ import annotations

import argparse
import dataclasses
import json
import sys
from collections.abc import Callable, Iterable, Iterator, Mapping
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tests"), str(Path(__file__).resolve().parent)]

from answers import head, line, read_back, write, written  # noqa: E402

from leafpeek import extend, helpers  # noqa: E402
from leafpeek.builtin import descriptions, player_shop  # noqa: E402
from leafpeek.builtin.gain_messages import GainLine  # noqa: E402
from leafpeek.engine.state import Accepted, Event as Told  # noqa: E402
from leafpeek.helpers import covered, presence, rates, whereabouts  # noqa: E402
from leafpeek.helpers import remembered as remembered_module  # noqa: E402
from leafpeek.plugin import Area, Event, State, Value  # noqa: E402
from leafpeek.tables import equipment, items, maps  # noqa: E402

BOOK = ROOT / "rust" / "books" / "helpers.jsonl"
Case = tuple[str, str, dict[str, Any]]  # the function, the case and its arguments, in the book's form
Steps = list[list[Any]]
SELLERS = {"Ann", "Bob", "Bea", "Another", "Seller"}  # the made-up players of the tests and evenings: a book is public, so no other name may be in it
TITLES = {"Shop", "Other", "Another", "Cheap things"}


# The short forms

def short(number: float | None) -> Any:
    """A number whose digits say it exactly, as its digits; any other as its bits."""
    if number is None or isinstance(number, (bool, int)):
        return number
    digits = repr(number).replace(".", "").replace("-", "").lstrip("0")
    return number if "e" not in digits and "n" not in digits and len(digits) <= 15 else written(number)


def plain(value: Any) -> Any:
    """What a plugin gets of a value."""
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        return {field.name: plain(getattr(value, field.name)) for field in dataclasses.fields(value)}
    if isinstance(value, Mapping):
        return {str(name): plain(one) for name, one in value.items()}
    if isinstance(value, (list, tuple, frozenset)):
        return [plain(one) for one in value]
    return short(value) if isinstance(value, float) else value


ROW = {"name": None, "id": None, "category": None, "count": 1, "per_bundle": 1, "price": 0, "sold": False, "place": None}
SHOP = {"title": None, "seller": None, "rows": [], "first_row_visible": None, "last_row_visible": None, "scroll_position": None, "covered": [],
        "price_end_covered": [], "text_in_view": [], "own_open": None}


def shop_of(value: Mapping[str, Any], rows: list[dict[str, Any]]) -> dict[str, Any]:
    """A player's shop with every field that a host sends, and its rows as their numbers in `rows`, where a new one is added."""
    if value.get("seller") not in {None, "", *SELLERS} or value.get("title") not in {None, "", *TITLES}:
        raise SystemExit("a shop in the cases has a seller or title that is not on the list of the made-up ones: " + repr((value.get("seller"), value.get("title"))))
    numbers = []
    for one in value.get("rows") or ():
        row = {**ROW, **plain(one)} if isinstance(one, Mapping) else None
        if row is not None and row not in rows:
            rows.append(row)
        numbers.append(None if row is None else rows.index(row))
    return {**SHOP, **plain(value), "rows": numbers}


class States:
    """Writes states as what changed since the one before."""

    def __init__(self, names: Iterable[str], areas: Iterable[str]) -> None:
        self.names, self.areas, self.rows, self.before = set(names), set(areas), [], {}

    def step(self, state: State, whole: bool = False) -> list[Any]:
        """`whole`: a player's shop is written as it is, without the numbers of its rows."""
        now: dict[str, Any] = {"time": short(state.time), "picture": short(state.picture_time), "new": short(state.new_picture_time)}
        for name, value in state.values.items():
            if name in self.names:
                now[f"v:{name}"] = shop_of(value.value, self.rows) if name == "player_shop" and not whole and isinstance(value.value, Mapping) else plain(value.value)
                now[f"r:{name}"] = [None if value.read_at == state.picture_time else short(value.read_at), value.visible]
        for name, area in sorted(state.areas.items(), key=lambda one: one[0]):  # the tests have them in a set, and no helper asks for their order
            if name in self.areas:
                now[f"a:{name}"] = [short(area.x), short(area.y), area.reason, area.scale]
        kept = [key for key in self.before if key in now]
        anew = list(now)[:len(kept)] != kept  # the order of the values counts, and what is added comes last
        gone = [[key] for key in self.before if key not in now]
        changed = [[key, one] for key, one in now.items() if key not in self.before or self.before[key] != one]
        self.before = now
        return ["anew", *map(list, now.items())] if anew else ["state", *gone, *changed]


class Held:
    """Makes the states again from what changed."""

    def __init__(self, rows: list[dict[str, Any]]) -> None:
        self.rows, self.now = rows, {}

    def value(self, name: str, value: Any) -> Any:
        if name == "player_shop" and isinstance(value, dict) and "own_open" in value:
            return {**value, "rows": [None if n is None else self.rows[n] for n in value["rows"]]}
        return read_back(value)

    def take(self, changed: list[list[Any]]) -> State:
        for key, *one in changed:
            if one:
                self.now[key] = one[0]
            else:
                self.now.pop(key, None)
        given = {key: read_back(one) for key, one in self.now.items() if key[1:2] != ":" or key[0] != "v"}
        values = {}
        for key, one in self.now.items():
            if key.startswith("v:"):
                read_at, visible = given[f"r:{key[2:]}"]
                values[key[2:]] = Value(self.value(key[2:], one), given["picture"] if read_at is None else read_at, visible)
        areas = {key[2:]: Area(one[0], one[1], 0, 0, one[2], one[3]) for key, one in given.items() if key.startswith("a:")}
        return State(given["time"], values, areas, 1, 1.0, given["picture"], given["new"])


def differences(answers: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    """Of each answer what differs from the one before."""
    before: dict[str, Any] = {}
    found = []
    for now in answers:
        found.append({key: one for key, one in now.items() if key not in before or before[key] != one})
        before = now
    return found


# What is asked of each helper after each step

def run_remembered(rows: list[dict[str, Any]], steps: Steps) -> list[Any]:
    shop, held = helpers.RememberedShop(), Held(rows)

    def told() -> Iterator[dict[str, Any]]:
        for what, *given in steps:
            looked = None
            if what == "anew":
                held.now.clear()
            if what == "forget":
                shop.forget()
            else:
                state = held.take(given)
                looked = state.looked_at("player_shop") if "player_shop" in state.values else None
                shop.follow(state)
            now = {"places": len(shop.rows), "page": shop.page, "pages": shop.pages, "under": shop.under_mouse, "moved": shop.moved_from}
            for k, one in enumerate(shop.rows):
                now[str(k)] = None if one.entry is None else [rows.index(one.entry), "now" if one.read_at == looked else written(float(one.read_at)),
                                                             None if one.covered_since is None else written(float(one.covered_since)), one.left, one.by_bar, one.remembered]
            yield now
    return differences(told())


def run_slots(rows: list[dict[str, Any]], steps: Steps) -> list[Any]:
    slots, held = helpers.ShopSlots(), Held(rows)

    def told() -> Iterator[dict[str, Any]]:
        for what, *given in steps:
            if what == "anew":
                held.now.clear()
            if what == "forget":
                slots.forget()
            elif what == "take":
                slots.take(held.value("player_shop", given[0]))
            else:
                slots.follow(held.take(given))
            yield {"number": slots.number, "pages": slots.pages, "page": slots.page, "read": slots.read, "length": slots.length, "text": slots.page_text(),
                   "rows": " ".join(slots.text(k) for k in range(player_shop.ROWS))}
    return differences(told())


def run_presence(time: float, away_after: float | None, steps: Steps) -> list[Any]:
    there, held, found = helpers.Presence(read_back(time), *(() if away_after is None else (read_back(away_after),))), Held([]), []
    for what, *given in steps:
        ended = None
        if what == "anew":
            held.now.clear()
        if what in ("state", "anew"):
            ended = there.see(held.take(given))
        elif what == "event":
            ended = there.hear(Event(given[0], 1, read_back(given[1]), 1, read_back(given[2])))
        else:
            ended = there.sign(read_back(given[0]), given[1])
        silence = None if ended is None else [written(float(ended.start)), written(float(ended.end)), ended.sign, ended.away]
        found.append({"silence": silence, "away": None if there.away_since is None else written(float(there.away_since))})
    return differences(found)


def run_stretches(steps: Steps) -> list[Any]:
    left_out, found = helpers.Stretches(), []
    for what, *given in steps:
        given = [float(one) if isinstance(one, (int, float)) else one for one in map(read_back, given)]
        answer = getattr(left_out, what)(*given)
        found.append(answer if answer is None or isinstance(answer, bool) else written([list(one) for one in answer] if isinstance(answer, list) else float(answer)))
        found.append(written([None if left_out.since is None else float(left_out.since), *map(list, left_out.all())]))
    return found


def run_rate(window: float | None, own: bool, steps: Steps) -> list[Any]:
    """`own`: whether the rate keeps the stretches itself. `leave_out` adds one to those that it is given."""
    left_out = helpers.Stretches()
    given_window = {} if window is None else {"window_minutes": window}  # without it, the helper's own
    rate, found = helpers.RateTracker(**given_window) if own else helpers.RateTracker(**given_window, left_out=left_out), []
    for what, *given in steps:
        given = [float(one) if isinstance(one, (int, float)) else one for one in map(read_back, given)]
        answer = left_out.add(*given) if what == "leave_out" else getattr(rate if what in ("add", "per_hour", "skip") else left_out, what)(*given)
        found.append(None if answer is None else written(float(answer)))
    return found


HEARD = {"level", "exp", "exp_percent", "hp"}  # the values of `value_changed` that a helper asks for: never a character's name


def run_events(helper: str, letters: str, steps: Steps) -> list[Any]:
    """What a helper of the engine makes of each observation."""
    kind = next(one for one in helpers.BUILT_IN if one.name == helper)
    its, found = kind(), []
    for events, values in steps:
        state = {name: Accepted(tuple(None if one is None else GainLine(*read_back(one)) for one in value) if name == "gain_lines" else value, *read_back(seen))
                 for name, (value, *seen) in values.items()}
        made: list[Any] = []
        with extend._reading_as(False, letters):
            its.on_observation([Told(kind, 1, read_back(time), 1, read_back(data)) for kind, time, data in events], state, lambda kind, **data: made.append([kind, written(data)]))
        found.append(made)
    return found


SAME: dict[str, Callable[[Any, Any], bool]] = {"equal": lambda now, then: now == then,
                                              "known": lambda now, then: all(a is None or b is None or a == b for a, b in zip(now, then))}


def filled(now: list[Any], then: list[Any]) -> tuple[list[Any], bool]:
    whole = [old if one is None else one for one, old in zip(now, then)]
    return whole, whole != now


def run_covered(memory: Any, key: list[Any], picture: list[Any], read_at: float, same: str, shifts: list[int] | None, unknown_differs: bool) -> Any:
    """An entry is a list of fields. With `same` "known", one that is null is unknown, and is filled from the memory."""
    before = None if memory is None else covered.Memory(tuple(memory[0]), [(entry, where, float(when)) for entry, where, when in memory[1]])
    places = [(entry, where) for entry, where in picture]
    complete = filled if same == "known" else covered.unchanged
    taken, kept = covered.remember(before, tuple(key), places, float(read_at), SAME[same], complete, shifts, unknown_differs)
    still = covered.unmoved(before, tuple(key), places, SAME[same], shifts, unknown_differs)
    return written([still, list(taken.key), [list(one) for one in taken.places], [list(one) for one in kept]])


def run_constants() -> dict[str, Any]:
    return written({"rows": player_shop.ROWS, "pitch": float(player_shop.PITCH), "row_place": [float(one) for one in player_shop.ROW_PLACE], "scroll_end": player_shop.SCROLL_END,
                    "hovered": descriptions._points((100, 200, 0, 0)), "gone": float(remembered_module.GONE), "trusted": float(remembered_module.TRUSTED),
                    "away_after": float(presence.AWAY_AFTER), "gap": float(presence.GAP), "shortest": float(rates.SHORTEST),
                    "built_in": [[one.name, [other.name for other in one.requires], [[kind, often] for kind, often in one.produces.items()]] for one in helpers.BUILT_IN]})


# The tables

def map_told(one: maps.Map) -> list[Any]:
    return [one.id, one.name, one.street, one.region, one.town]


def equipment_told(one: equipment.Equipment) -> list[Any]:
    return [one.id, one.name, one.gender, one.slots, [list(stat) for stat in one.stats.items()], one.kind]


def scroll_told(one: equipment.Scroll) -> list[Any]:
    return [one.name, one.kind, one.tier, written(float(one.success)), written(float(one.destroy)), [list(stat) for stat in one.adds.items()]]


def shared_names() -> list[Any]:
    """Every item's name that the tables show something of, with what they show, and how many names were asked."""
    names = sorted({item.name for item in items.table()})
    return [len(names), [[name, told] for name in names if (told := equipment.shared(name)) is not None]]


def same_builds() -> list[list[int]]:
    """All pieces that are the same build, whatever their names, as pairs of IDs."""
    every = equipment.every()
    return [[one.id, other.id] for one in every for other in every if one.id < other.id and one.same_build(other)]


ASKED: dict[str, Callable[..., Any]] = {
    "helper_remembered": run_remembered, "helper_slots": run_slots, "helper_presence": run_presence, "helper_stretches": run_stretches, "helper_rate": run_rate,
    "helper_events": run_events, "helper_covered": run_covered, "helper_constants": run_constants,
    "helper_said": lambda server, channel, world: whereabouts.said({"server": server, "channel": channel}, world),
    "table_maps": lambda: [map_told(one) for one in maps.table()],
    "table_map": lambda id: [None if (one := maps.by_id(id)) is None else map_told(one), maps.osms_url(id)],
    "table_titled": lambda street, name: [one.id for one in maps.titled(street, name)],
    "table_equipment": lambda: [equipment_told(one) for one in equipment.every()],
    "table_equipment_of": lambda name, gender, kind: [one.id for one in equipment.of(name, gender, kind)],
    "table_equipment_by_id": lambda id: None if (one := equipment.by_id(id)) is None else equipment_told(one),
    "table_equipment_named": lambda text: equipment.named(text),
    "table_scrolls_for": lambda kind: [scroll_told(one) for one in equipment.scrolls_for(kind)],
    "table_kind_of_type": lambda type: equipment.kind_of_type(type),
    "table_stat_names": lambda: sorted(equipment.stat_names()),
    "table_shared": shared_names,
    "table_same_builds": same_builds,
}


def table_cases() -> Iterator[Case]:
    for name in ("helper_constants", "table_maps", "table_equipment", "table_stat_names", "table_shared", "table_same_builds"):
        yield name, "all", {}
    every, table = equipment.every(), maps.table()
    for one in (0, 1, 9, table[-1].id, table[-1].id + 1, 100_000_000):
        yield "table_map", f"ID {one}", {"id": one}
    titles = {(one.street, one.name) for one in table}
    curly = [title for title in sorted(titles) if "\N{RIGHT SINGLE QUOTATION MARK}" in "".join(title)]
    several = [title for title in sorted(titles) if len(maps.titled(*title)) > 1]
    for street, name in [*curly, *((s.replace("\N{RIGHT SINGLE QUOTATION MARK}", "'"), n.replace("\N{RIGHT SINGLE QUOTATION MARK}", "'")) for s, n in curly),
                         *several, min(titles), max(titles), ("", ""), ("Maple Road", "mushroom town"), ("Maple Road", ""),
                         ("Hidden Street", "Zelya.s Home"), ("Hidden Street", "Zelyas Home"), ("Hidden Street", "Zelya`s Home")]:
        yield "table_titled", f"{street} / {name}", {"street": street, "name": name}
    for one in (0, every[0].id, every[-1].id, every[0].id - 1, max(e.id for e in every) + 1, 2_040_000):
        yield "table_equipment_by_id", f"ID {one}", {"id": one}
    names = sorted({one.name for one in every})
    many = [name for name in names if len(equipment.of(name)) > 1]
    for name in [names[0], names[-1], "", "No such thing", many[0].lower(), *many]:
        kinds = sorted({one.kind for one in equipment.of(name)})
        for gender, kind in [(None, None), ("F", None), ("M", None), *((None, kind) for kind in [*kinds, 999] if len(kinds) != 1)]:
            yield "table_equipment_of", f"{name}, {gender}, {kind}", {"name": name, "gender": gender, "kind": kind}
    for text in [names[0].upper(), f"  {names[-1].lower()}\t", f"\x1c{names[0]}\x1f", f"\N{NO-BREAK SPACE}{names[3]}", names[5][:-1], "", " ", "gla\N{LATIN SMALL LETTER SHARP S}",
                 *(name.replace("ss", "\N{LATIN SMALL LETTER SHARP S}", 1) for name in names if "ss" in name[1:-1]),
                 *(name.replace("fi", "\N{LATIN SMALL LIGATURE FI}", 1) for name in names if "fi" in name),
                 *(name.replace("st", "\N{LATIN SMALL LIGATURE ST}", 1) for name in names[:200] if "st" in name),
                 *(name.replace("s", "\N{LATIN SMALL LETTER LONG S}", 1) for name in names[:40] if "s" in name)]:
        yield "table_equipment_named", text, {"text": text}
    for kind in (0, 99, *range(100, 150), 180, 999):
        yield "table_scrolls_for", str(kind), {"kind": kind}
    for type in (None, "", "hat", "Ring", *equipment.TYPE_KINDS):
        yield "table_kind_of_type", str(type), {"type": type}
    for server in (None, "Windia", "Other"):
        for channel in (None, 1, 20):
            for world in (None, "Windia"):
                yield "helper_said", f"{server}, {channel}, {world}", {"server": server, "channel": channel, "world": world}


def cases() -> Iterator[Case]:
    from answers_helpers_made import bars, evenings, limits, older_hosts, short_evenings
    from answers_helpers_tests import from_tests

    yield from table_cases()
    yield from bars()
    yield from older_hosts()
    yield from limits()
    yield from short_evenings()
    yield from from_tests(most=2)
    yield from evenings(range(1), 30)


def lines(all_cases: Iterable[Case]) -> Iterator[str]:
    yield head("functions")
    for function, case, arguments in all_cases:
        yield line({"function": function, "case": case, "arguments": arguments, "answer": ASKED[function](**arguments)})


def check() -> bool:
    old, new = BOOK.read_text(encoding="utf-8").splitlines(keepends=True)[1:], list(lines(cases()))[1:]
    differ = abs(len(old) - len(new)) + sum(one != other for one, other in zip(old, new))
    print(f"{BOOK.name}: {len(old)} answers, {differ} differ")
    return not differ


def main() -> int:
    asked = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    asked.add_argument("what", choices=("write", "check", "tests", "many"))
    asked.add_argument("file", type=Path, nargs="?")
    asked.add_argument("--first", type=int, default=0)
    asked.add_argument("--seeds", type=int, default=200)
    asked.add_argument("--steps", type=int, default=300)
    given = asked.parse_args()
    if given.what == "check":
        return 0 if check() else 1
    if given.what == "write":
        path, told = BOOK, cases()
    elif given.file is None:
        asked.error("this needs a file to write to")
    elif given.what == "tests":
        from answers_helpers_tests import from_tests

        path, told = given.file, from_tests(most=None)
    else:
        from answers_helpers_made import evenings

        path, told = given.file, evenings(range(given.first, given.first + given.seeds), given.steps)
    count = write(path, lines(told))
    print(f"{path.name}: {count} answers, {path.stat().st_size / 1e6:.2f} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
