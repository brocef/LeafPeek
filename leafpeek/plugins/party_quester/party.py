"""The party that a page hands Party Quester (docs/bundled-plugins.md, "Party Quester"): what its members hold, as a table with a total.

It comes from other players by way of whoever runs the page, so nothing in it is believed: what is not as it should be is passed over, and nothing here raises for it. An error would stand in the
plugin's log with the members' names. It lies in memory alone."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any, NamedTuple

from leafpeek.plugin import Part, Row, Table

MOST = 9999
MEMBERS, NAME, NOTE = 4, 20, 200  # how many members, and letters of a name and of a sentence of the page's
SHORT = 12  # letters of a name on the game, as many as the game's own names have
LONGEST = 24 * 60 * 60  # seconds that a party can last, and that a number can be old
CURRENT = 60  # seconds up to which a number counts as new


class Count(NamedTuple):
    """How many of an item a member holds, by what their LeafPeek says."""

    count: int
    age: float  # seconds
    typed: bool
    at_least: bool


@dataclass(frozen=True)
class Member:
    name: str
    you: bool
    counts: Mapping[int, Count]


@dataclass(frozen=True)
class Handed:
    """What the page handed over last."""

    members: tuple[Member, ...]  # none without a party
    note: str  # what the page has to say of it, or nothing
    at: float  # when it was handed over
    until: float  # when the party is over

    @classmethod
    def read(cls, data: Any, now: float) -> Handed:
        data = data if isinstance(data, Mapping) else {}
        party, note = data.get("party"), data.get("note")
        party = party if isinstance(party, Mapping) else {}
        members, left = party.get("members"), party.get("ends_in")
        found = tuple(filter(None, map(_member, members[:MEMBERS]))) if isinstance(members, list) and _whole(left, LONGEST) else ()
        return cls(found, _plain(note, NOTE), now, now + left if found else now)

    def counts(self, now: float, own: Mapping[int, Count]) -> list[tuple[str, Mapping[int, Count]]]:
        """Each member's numbers as old as they are by now; none once the party is over. The player's own are those that LeafPeek has at this moment."""
        if now >= self.until:
            return []
        old = max(0.0, now - self.at)
        return [(member.name, own if member.you else {item: count._replace(age=count.age + old) for item, count in member.counts.items()}) for member in self.members]


def _whole(value: Any, most: int) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and 0 <= value <= most


def _plain(text: Any, longest: int) -> str:
    """Without line breaks and what nobody sees or what turns the direction of writing."""
    return "".join(letter for letter in text[:4 * longest] if letter.isprintable()).strip()[:longest] if isinstance(text, str) else ""


def _member(one: Any) -> Member | None:
    if not isinstance(one, Mapping) or not isinstance(one.get("counts"), list):
        return None
    counts = {}
    for count in one["counts"][:10]:
        if isinstance(count, Mapping) and _whole(count.get("item"), 2 ** 31) and _whole(count.get("count"), MOST) and _whole(count.get("age"), LONGEST):
            counts[count["item"]] = Count(count["count"], count["age"], count.get("how") == "typed", count.get("at_least") is not False)
    return Member(_plain(one.get("name"), NAME) or "?", one.get("you") is True, counts)


def ago(seconds: float) -> str:
    if seconds < 1:
        return "just now"
    return f"{int(seconds)} s ago" if seconds < 60 else f"{int(seconds // 60)} min ago"


def _said(count: Count | None) -> str:
    if count is None:
        return "no number yet"
    number = f"at least {count.count:,}" if count.at_least else f"{count.count:,}"
    if count.typed:
        return f"{number}, typed {ago(count.age)}"
    return f"{number}, {ago(count.age)}" if count.age > CURRENT else number


def _names(names: Sequence[str]) -> str:
    return names[0] if len(names) == 1 else f"{', '.join(names[:-1])} and {names[-1]}"


def _short(name: str, narrow: bool) -> str:
    return f"{name[:SHORT]}…" if narrow and len(name) > SHORT + 1 else name


def _total(members: Sequence[tuple[str, Mapping[int, Count]]], item: int, narrow: bool) -> str:
    """The sum, and all that speaks against it: a plain number only when every member has a new and certain one."""
    known = [counts[item] for _, counts in members if item in counts]
    if not known:
        return "no number yet"
    found = f"at least {sum(one.count for one in known):,}" if any(one.at_least for one in known) else f"{sum(one.count for one in known):,}"
    if any(one.age > CURRENT for one in known):
        found += ", not all of it new"
    if without := [name for name, counts in members if item not in counts]:
        found += f", no number from {_names([_short(name, narrow) for name in without])}"
    return found


def can_count_twice(members: Sequence[tuple[str, Mapping[int, Count]]], item: int) -> bool:
    """Whether some of it can stand in two members' numbers, as after handing it over: when at least two of them have some."""
    return sum(item in counts and counts[item].count > 0 for _, counts in members) > 1


def table(members: Sequence[tuple[str, Mapping[int, Count]]], items: Iterable[int], names: Mapping[int, str], no_total: int, narrow: bool = False) -> list[Part]:
    """The members with a column for each item, and below it a total of each but `no_total`. The totals are rows of text, since they can be long, and a table cuts what does not fit.
    `narrow`, for the card on the game: a table for each item, and long names cut, so that there is room for the numbers."""
    if not members:
        return []
    items = list(items)
    found: list[Part] = []
    for columns in [[item] for item in items] if narrow else [items]:
        found.append(Table(["Member", *(names[item] for item in columns)],
                           [[_short(name, narrow), *(_said(counts.get(item)) for item in columns)] for name, counts in members]))
        found += [Row(f"Total {names[item]}: {_total(members, item, narrow)}", wrap=True) for item in columns if item != no_total]
    return found
