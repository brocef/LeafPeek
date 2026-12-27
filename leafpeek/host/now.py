"""What LeafPeek reads now, panel by panel, and which part does not read and why: the view's `now` (docs/displays.md). The words are in `leafpeek/reasons.yaml`.

- **Where it comes from:** the parts that the readers say they could not read (`engine.state.unread()`), a shop's missing seller, and the reason of the minimap's area. Only LeafPeek's own
  words and whole numbers go into a sentence: never a seller, a title, a name or any other text read from the game.
- **Calm:** a part is named once it has failed for one reason for `HOLDS` seconds, in at least two pictures, and no longer with the first picture in which it does not. Meanwhile the panel is only "in the
  picture". So nothing changes with every picture while the mouse moves, and nothing is shown that the last picture took back. Each part has a time of its own (`_failing`), and a sentence is made
  of those that have failed for long enough: one that always fails is said, whatever comes and goes beside it. Covered rows are no fault, and change with every movement of the mouse: the words have a longer
  time for them (`holds`), and do not say which they are.
- **A panel that is not open** has no entry: that is no fault. One that is open has one from the first picture, also where nothing of it reads and it has no place. It
  keeps it through pictures that come in parts, which do not look for a panel without a place, until the next whole picture (`Looked.perhaps`); nothing is said of it from those. Where too many places look like item
  details (`gave_up`), nobody knows whether they are open, so they have an entry only once that is said.
- **A picture that could not be taken** says nothing, so nothing is said then. It takes nothing back either: what held before it is said again with the second picture after it. Once LeafPeek no longer
  says that it reads, all begins anew: at once where the game is minimised, and after `FAILING` seconds of pictures that could not be taken. Until then `missed` tells a display that what it shows still holds.
- **The status bar** has one sentence, for an interface drawn at a size that LeafPeek does not read. Of all else the view's `values` say whether it was read now, and how long ago.
- **Who else says it:** a plugin marks the parts of its panel that tell the player what does not read (`leafpeek.plugin.Explains`). `told_by` names the plugins that tell all of a sentence in what they
  draw now, and a display that shows that part of their panel leaves the sentence out, so that the player does not read it twice. A plugin that says nothing in some case marks nothing then, so
  somebody always says it. What a sentence names, each stat and each row, must be marked by itself (`_which`), or by its code for all of them.

Work item: 2026-12-23-leafpeek-says-what-it-is-reading-now-and-exactly-which-part-of-it-cannot-be-read-and-why-on-the-web-page-and, step 4 of its plan."""

from __future__ import annotations

from collections import Counter
from collections.abc import Collection, Hashable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from typing import Any

import yaml

from leafpeek.engine.analysis import UnreadPart
from leafpeek.engine.loop import FAILING, Looked

HOLDS = 1.0  # seconds
SHORT = 48  # letters of a `short`
GAVE_UP = "descriptions", "box", "gave_up"  # the one reason with which nobody knows whether the panel is open
WORDS = Path(__file__).parents[1] / "reasons.yaml"


Code = tuple[str, str, str]  # what does not read, by its reader, part and code
Told = tuple[Any, ...]  # what a plugin tells: a `Code`, for all parts with it, or that and a fourth, the facts of one part as pairs of a name and a value
Telling = Mapping[int, Collection[Told]]  # what the parts of a plugin's panel tell of it, by their numbers from 0
Which = tuple[int, int, tuple[str, ...]]  # the item that a part is of, which of the words fit it, and the facts that they name


@dataclass(frozen=True)
class Said:
    """One sentence about a panel: parts of one kind that fail for one reason, or what is read of it."""

    panel: str
    part: str  # "" for what is read
    text: str
    do: str = ""
    short: str = ""
    worn: bool = False  # it is about the worn item's box beside the hovered one: a plugin's reader, part and code do not say which of the two it means
    of: frozenset[tuple[Code, Which]] = frozenset()  # the parts that it is about, as far as it tells them apart


@cache
def _words() -> Mapping[str, Any]:
    return yaml.safe_load(WORDS.read_text(encoding="utf-8"))


def title_of(panel: str) -> str:
    """How a panel is called; one of others by its own name."""
    known = _words()["panels"].get(panel)
    return known["title"] if known else panel.replace("_", " ").strip().capitalize()


def _listed(words: Sequence[str]) -> str:
    return " and ".join([", ".join(words[:-1]), words[-1]] if len(words) > 1 else words)


def _written(name: str, value: Any) -> str:
    return f"“{value}”" if name == "stat" else NEEDS.get(value, str(value)) if name == "need" else str(value)


def _facts(parts: Sequence[UnreadPart]) -> dict[str, str]:
    """What the names in braces stand for: each fact of the parts, every value once and in order."""
    found: dict[str, dict[str, None]] = {}
    for one in parts:
        for name, value in one.facts:
            found.setdefault(name, {})[_written(name, value)] = None
    return {name: _listed(list(values)) for name, values in found.items()}


NEEDS = {"level": "level", "str": "STR", "dex": "DEX", "int": "INT", "luk": "LUK", "fame": "fame"}


def _about(panel: str, parts: Iterable[UnreadPart]) -> frozenset[tuple[Code, Which]]:
    return frozenset(((one.reader, one.part, one.code), _which(one, panel)[0]) for one in parts)


def _sentence(panel: str, words: Mapping[str, Any], parts: Sequence[UnreadPart], box: int) -> Said:
    """The words for parts of one kind. `box`: 1 for the hovered item, or for what is no item; the worn one has no short form, unless its box hides the hovered item's too."""
    several = len(parts) > 1
    facts = {**_facts(parts), "item": "the item" if box == 1 else "the worn item", "count": str(len(parts))}
    short = words.get("short_many" if several and "short_many" in words else "short", "") if box == 1 or parts[0].part == "box" else ""
    return Said(panel, parts[0].part, words["many" if several and "many" in words else "say"].format_map(facts), words.get("do", ""), short.format_map(facts), box != 1, _about(panel, parts))


def _other(panel: str, parts: Sequence[UnreadPart]) -> Said:
    """Parts that have no words, as those of somebody's own reader."""
    words = _words()["other"]
    text = words["many" if len(parts) > 1 else "say"].format(count=len(parts))
    room = SHORT - len(text) - 2
    title = title_of(panel)
    return Said(panel, parts[0].part, text, "", f"{title if len(title) <= room else title[:room - 1] + '…'}: {text}", of=_about(panel, parts))


def sentences(panel: str, parts: Iterable[UnreadPart]) -> list[Said]:
    """What is said of the parts of one panel that do not read, in the order of the words: the hovered item before the worn one."""
    entries = _words()["panels"].get(panel, {}).get("parts", ())
    together: dict[tuple[int, int], list[UnreadPart]] = {}
    for one in parts:
        together.setdefault(_kind(one, panel, entries), []).append(one)
    return [_sentence(panel, entries[fits], its, box) if fits < len(entries) else _other(panel, its) for (box, fits), its in sorted(together.items(), key=lambda one: one[0])]


def _kind(one: UnreadPart, panel: str, entries: Sequence[Mapping[str, Any]]) -> tuple[int, int]:
    """The item that a part is of (1 for the hovered one, or for no item) and which of the words fit it, the number after the last where none do. The words are for LeafPeek's
    own reader, which has the panel's name, or the one that the words name (`reader`): by the same part and code somebody's own reader can mean something else, and its facts can be anything."""
    own = one.reader == _words()["panels"].get(panel, {}).get("reader", panel)
    facts = dict(one.facts) if own else {}
    fits = next((n for n, words in enumerate(entries) if own and one.part == words["part"] and one.code in words["codes"] and ("with" not in words or words["with"] in facts)), len(entries))
    box = facts.get("box")
    return box if type(box) is int else 1, fits


def _which(one: UnreadPart, panel: str) -> tuple[Which, Mapping[str, Any]]:
    """What the words tell of a part, by which they tell it from others, and those words."""
    entries = _words()["panels"].get(panel, {}).get("parts", ())
    box, fits = _kind(one, panel, entries)
    words = entries[fits] if fits < len(entries) else {"say": ""}
    return (box, fits, tuple(_written(name, value) for name, value in one.facts if f"{{{name}}}" in words["say"])), words


def _failing(panel: str, parts: Iterable[UnreadPart]) -> Iterable[tuple[Hashable, tuple[UnreadPart, float]]]:
    """Each part, and for how many seconds it must have failed, by what makes it the same one in the next picture: which words fit it, and the facts that they name. How far the reading came changes nothing. Parts that the
    words do not tell apart, such as two lines of the stats without a name, are counted: the first of them is the same as long as there is one."""
    alike: Counter[Which] = Counter()
    for one in parts:
        which, words = _which(one, panel)
        alike[which] += 1
        yield (panel, which, alike[which]), (one, words.get("holds", HOLDS))


class Now:
    """What is said now. The host's own thread tells it of each picture (`see`); any thread asks (`entries`)."""

    def __init__(self, panel_of: Mapping[str, str]) -> None:
        """`panel_of`: each reader's panel, by the reader's name."""
        self._panel_of = panel_of
        self._looked: Looked | None = None
        self._missed: float | None = None  # where the last pictures could not be taken: when the one before them was
        self.missed = False  # whether a display's last lines still hold though nothing is said: after pictures that could not be taken, and with the first one after them
        self._found: tuple[Any, dict[Hashable, tuple[UnreadPart | Said, float]]] = None, {}  # what the last picture gave, and what holds in it, the parts that fail and what is read, with the seconds after which it is said. Most pictures give the same again
        self._since: dict[Hashable, float] = {}  # the same, each with the time of the first picture of those in a row in which it held
        self._made: tuple[Any, tuple[Said, ...]] = None, ()  # what the last sentences were made from, and they
        self._shown: tuple[tuple[str, ...], tuple[Said, ...]] = (), ()  # the panels that are open for certain, and what is said; replaced whole

    def see(self, looked: Looked, values: Mapping[str, Any]) -> None:
        """Takes in where the readers looked in the last picture, with the values of the same picture (`StateView._of_one_picture`)."""
        if looked is self._looked or looked.time is not None and any(value.read_at > looked.time for value in values.values()):
            return  # the second: the engine was just putting a picture's answers in place, and gives nothing unread in between
        self._looked = looked
        if not looked.taken:
            if looked.over:
                self._since = {}
            self._missed, self._shown, self.missed = looked.time, ((), ()), not looked.over and (self._missed is None or self.missed)
            return
        missed, self._missed = self._missed, None
        if missed is not None and looked.time is not None and looked.time - missed >= FAILING:
            self._since, self.missed = {}, False
        if missed is None:
            self.missed = False
        if looked.time is None or not (looked.areas or looked.unread or looked.perhaps):
            self._since, self._shown = {}, ((), ())
            return
        panels = tuple(dict.fromkeys(self._panel_of.get(name, name) for name in (*looked.areas, *(one.reader for one in looked.unread))))
        known = tuple(dict.fromkeys(self._panel_of.get(name, name) for name in (*looked.areas, *(one.reader for one in (*looked.unread, *looked.perhaps) if (one.reader, one.part, one.code) != GAVE_UP))))
        minimap = looked.areas.get("minimap")
        given = looked.unread, panels, None if minimap is None else minimap.reason, _seller_read(values), _item_read(values)
        if given != self._found[0]:
            self._found = given, dict(self._holding(*given))
        now = self._found[1]
        self._since = {one: min(self._since.get(one, looked.time), looked.time) for one in now}
        # Not with the first picture after a missed one: a plugin's drawing can still be the one without a picture, which tells nothing
        long = tuple(one for one, since in self._since.items() if looked.time - since >= now[one][1]) if missed is None else ()
        if (given, long) != self._made[0]:
            self._made = (given, long), tuple(self._say([now[one][0] for one in long]))
        self._shown = known, self._made[1]

    def _holding(self, unread: Sequence[UnreadPart], panels: Sequence[str], minimap: str | None, seller: bool | None, item: str | None) -> Iterable[tuple[Hashable, tuple[UnreadPart | Said, float]]]:
        """The parts that fail in one picture, and what is read of the panels of which none does, as `_found` has them."""
        parts: dict[str, list[UnreadPart]] = {panel: [] for panel in panels}
        for one in unread:
            parts[self._panel_of.get(one.reader, one.reader)].append(one)
        if seller is False and "player_shop" in parts:
            parts["player_shop"].append(UnreadPart("player_shop", "seller", "unread"))
        # Its other reasons are none: a small minimap shows no name
        if minimap in ("unreadable", "not_in_table"):
            parts["minimap"].append(UnreadPart("minimap", "map", minimap))
        whole = {"player_shop": "all" if seller else None, "descriptions": item, "minimap": "all" if minimap == "" else None}
        for panel, its in parts.items():
            if its:
                yield from _failing(panel, its)
            elif whole.get(panel) is not None:
                yield (reads := Said(panel, "", _words()["panels"][panel]["reads"][whole[panel]])), (reads, HOLDS)

    def _say(self, long: Iterable[UnreadPart | Said]) -> Iterable[Said]:
        """What is said of all that has held for long enough."""
        parts: dict[str, list[UnreadPart]] = {}
        for one in long:
            if isinstance(one, Said):
                yield one
            else:
                parts.setdefault(self._panel_of.get(one.reader, one.reader), []).append(one)
        for panel, its in parts.items():
            yield from sentences(panel, its)

    def entries(self, telling: Mapping[str, Telling]) -> list[dict[str, Any]]:
        """The view's `now`: one entry for each panel in the picture, or of which something is said. `telling`: what the plugins that run tell the player themselves in what they draw now, by their names."""
        panels, said = self._shown
        known = list(_words()["panels"])
        found = {panel: {"panel": panel, "title": title_of(panel), "reads": None, "unread": []}
                 for panel in sorted(dict.fromkeys((*panels, *(one.panel for one in said))), key=lambda one: known.index(one) if one in known else len(known))}
        for one in said:
            if not one.part:
                found[one.panel]["reads"] = one.text
            else:
                found[one.panel]["unread"].append({"text": one.text, "do": one.do, "short": one.short, "told_by": _told_by(one, telling)})
        return list(found.values())


def _told_by(one: Said, telling: Mapping[str, Telling]) -> list[dict[str, Any]]:
    """The plugins that tell all of it on their panel now, each with the parts of its panel that do: for every reason, and every stat or row that it names, those that tell it, of which a
    display must draw one."""
    if one.worn:
        return []

    def tells(told: Told, code: Code, which: Which) -> bool:
        return told[:3] == code and (len(told) == 3 or _which(UnreadPart(*told), one.panel)[0] == which)

    found = {name: [sorted(at for at, marks in its.items() if any(tells(told, *each) for told in marks)) for each in sorted(one.of)] for name, its in telling.items()}
    return [{"plugin": name, "at": each} for name, each in found.items() if all(each)]


def _seen(values: Mapping[str, Any], name: str) -> Any:
    """A value that was read in this picture, or None."""
    found = values.get(name)
    return found.value if found is not None and found.visible else None


def _seller_read(values: Mapping[str, Any]) -> bool | None:
    """Whether an open shop's seller was read, and never who it is; None without a shop."""
    shop = _seen(values, "player_shop")
    return None if shop is None else shop.seller is not None


def _item_read(values: Mapping[str, Any]) -> str | None:
    """What is read of the item under the mouse, one of the words' `reads`, or None. Its stats are named only where they were read: some equipment shows none."""
    numbers = _seen(values, "equipment_numbers")
    return None if not numbers or numbers[0].name is None else "name" if numbers[0].stats is None else "stats"
