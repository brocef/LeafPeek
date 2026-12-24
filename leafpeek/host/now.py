"""What LeafPeek reads now, panel by panel, and which part does not read and why: the view's `now` (docs/displays.md). The words are in `leafpeek/reasons.yaml`.

- **Where it comes from:** the parts that the readers say they could not read (`engine.state.unread()`), a shop's missing seller, and the reason of the minimap's area. Only LeafPeek's own
  words and whole numbers go into a sentence: never a seller, a title, a name or any other text read from the game.
- **Calm:** a sentence is said once it has held for `HOLDS` seconds, in at least two pictures, and is gone with the first picture in which it is not true. Meanwhile the panel is only "in the picture".
  So it does not change with every picture while the mouse moves, and no sentence is shown that the last picture took back.
- **A panel that is not open** has no entry: that is no fault.
- **The status bar** has no sentences: the view's `values` say of each of its values whether it was read now, and how long ago.
- **Who else says it:** a plugin that says itself what does not read names those parts in its plugin.yaml (`explains`). `told_by` names it beside the part, and a display that shows that plugin leaves the
  sentence out, so that the player does not read it twice.

Work item: 2026-12-23-leafpeek-says-what-it-is-reading-now-and-exactly-which-part-of-it-cannot-be-read-and-why-on-the-web-page-and, step 4 of its plan."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from typing import Any

import yaml

from leafpeek.engine.analysis import UnreadPart
from leafpeek.engine.loop import Looked

HOLDS = 1.0  # seconds
SHORT = 48  # letters of a `short`
WORDS = Path(__file__).parents[1] / "reasons.yaml"


@dataclass(frozen=True)
class Explains:
    """An entry of `explains` in a plugin.yaml: a panel, or one part of it, of which the plugin itself says what does not read."""

    panel: str
    part: str | None = None  # None for all its parts
    beside: str | None = None  # only while this panel is in the picture too, and nothing fails there that the plugin explains
    group: str | None = None  # the group of its drawings in which it does, which a page that has the host's own sentences leaves out of an excerpt of the plugin's panel


@dataclass(frozen=True)
class Said:
    """One sentence about a panel: parts of one kind that fail for one reason, or what is read of it."""

    panel: str
    part: str  # "" for what is read
    text: str
    do: str = ""
    short: str = ""
    worn: bool = False  # it is about the worn item's box beside the hovered one, of which no plugin says anything in particular


@cache
def _words() -> Mapping[str, Any]:
    return yaml.safe_load(WORDS.read_text(encoding="utf-8"))


def explained(given: Any) -> tuple[tuple[Explains, ...], bool]:
    """The `explains` of a plugin.yaml, and whether something in it is wrong and was left out."""
    entries = given if isinstance(given, list) else [] if given is None else [None]
    found = [Explains(**one) for one in entries if isinstance(one, dict) and "panel" in one and one.keys() <= {"panel", "part", "beside", "group"}
             and all(isinstance(word, str) for word in one.values())]
    return tuple(found), len(found) < len(entries)


def title_of(panel: str) -> str:
    """How a panel is called; one of others by its own name."""
    known = _words()["panels"].get(panel)
    return known["title"] if known else panel.replace("_", " ").strip().capitalize()


def _listed(words: Sequence[str]) -> str:
    return " and ".join([", ".join(words[:-1]), words[-1]] if len(words) > 1 else words)


def _facts(parts: Sequence[UnreadPart]) -> dict[str, str]:
    """What the names in braces stand for: each fact of the parts, every value once and in order."""
    found: dict[str, dict[str, None]] = {}
    for one in parts:
        for name, value in one.facts:
            written = f"“{value}”" if name == "stat" else NEEDS.get(value, str(value)) if name == "need" else str(value)
            found.setdefault(name, {})[written] = None
    return {name: _listed(list(values)) for name, values in found.items()}


NEEDS = {"level": "level", "str": "STR", "dex": "DEX", "int": "INT", "luk": "LUK", "fame": "fame"}


def _sentence(panel: str, words: Mapping[str, Any], parts: Sequence[UnreadPart], box: int) -> Said:
    """The words for parts of one kind. `box`: 1 for the hovered item, or for what is no item; the worn one has no short form, unless its box hides the hovered item's too."""
    several = len(parts) > 1
    facts = {**_facts(parts), "item": "the item" if box == 1 else "the worn item", "count": str(len(parts))}
    short = words.get("short_many" if several and "short_many" in words else "short", "") if box == 1 or parts[0].part == "box" else ""
    return Said(panel, parts[0].part, words["many" if several and "many" in words else "say"].format_map(facts), words.get("do", ""), short.format_map(facts), box != 1)


def _other(panel: str, parts: Sequence[UnreadPart]) -> Said:
    """Parts that have no words, as those of somebody's own reader."""
    words = _words()["other"]
    text = words["many" if len(parts) > 1 else "say"].format(count=len(parts))
    room = SHORT - len(text) - 2
    title = title_of(panel)
    return Said(panel, parts[0].part, text, "", f"{title if len(title) <= room else title[:room - 1] + '…'}: {text}")


def sentences(panel: str, parts: Iterable[UnreadPart]) -> list[Said]:
    """What is said of the parts of one panel that do not read, in the order of the words: the hovered item before the worn one."""
    entries = _words()["panels"].get(panel, {}).get("parts", ())
    together: dict[tuple[int, int], list[UnreadPart]] = {}
    for one in parts:
        together.setdefault(_kind(one, panel, entries), []).append(one)
    return [_sentence(panel, entries[fits], its, box) if fits < len(entries) else _other(panel, its) for (box, fits), its in sorted(together.items(), key=lambda one: one[0])]


def _kind(one: UnreadPart, panel: str, entries: Sequence[Mapping[str, Any]]) -> tuple[int, int]:
    """The item that a part is of (1 for the hovered one, or for no item) and which of the words fit it, the number after the last where none do. The words are for LeafPeek's
    own reader, which has the panel's name: by the same part and code somebody's own reader can mean something else, and its facts can be anything."""
    facts = dict(one.facts) if one.reader == panel else {}
    fits = next((n for n, words in enumerate(entries) if one.reader == panel and one.part == words["part"] and one.code in words["codes"] and ("with" not in words or words["with"] in facts)), len(entries))
    box = facts.get("box")
    return box if type(box) is int else 1, fits


class Now:
    """What is said now. The host's own thread tells it of each picture (`see`); any thread asks (`entries`)."""

    def __init__(self, panel_of: Mapping[str, str]) -> None:
        """`panel_of`: each reader's panel, by the reader's name."""
        self._panel_of = panel_of
        self._looked: Looked | None = None
        self._since: dict[Said, float] = {}  # what holds in the last picture, and the time of the first picture of those in a row in which it did
        self._made: tuple[Any, tuple[Said, ...]] = None, ()  # what the last sentences were made from, and they: most pictures say the same again
        self._shown: tuple[tuple[str, ...], tuple[Said, ...]] = (), ()  # the panels in the picture, and what is said; replaced whole

    def see(self, looked: Looked, values: Mapping[str, Any]) -> None:
        """Takes in where the readers looked in the last picture, with the values of the same picture (`StateView._of_one_picture`)."""
        if looked is self._looked:
            return
        self._looked = looked
        if looked.time is None or not looked.areas and not looked.unread:
            self._since, self._shown = {}, ((), ())
            return
        panels = tuple(dict.fromkeys(self._panel_of.get(name, name) for name in (*looked.areas, *(one.reader for one in looked.unread))))
        minimap = looked.areas.get("minimap")
        given = looked.unread, panels, None if minimap is None else minimap.reason, _seller_read(values), _item_read(values)
        if given != self._made[0]:
            self._made = given, tuple(self._say(*given))
        self._since = {one: min(self._since.get(one, looked.time), looked.time) for one in self._made[1]}
        self._shown = panels, tuple(one for one, since in self._since.items() if looked.time - since >= HOLDS)

    def _say(self, unread: Sequence[UnreadPart], panels: Sequence[str], minimap: str | None, seller: bool | None, item: str | None) -> Iterable[Said]:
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
                yield from sentences(panel, its)
            elif whole.get(panel) is not None:
                yield Said(panel, "", _words()["panels"][panel]["reads"][whole[panel]])

    def entries(self, telling: Mapping[str, Sequence[Explains]]) -> list[dict[str, Any]]:
        """The view's `now`: one entry for each panel in the picture, or of which something is said. `telling`: what the plugins that run explain themselves, by their names."""
        panels, said = self._shown
        known = list(_words()["panels"])
        found = {panel: {"panel": panel, "title": title_of(panel), "reads": None, "unread": []} for panel in sorted(panels, key=lambda one: known.index(one) if one in known else len(known))}
        for one in said:
            if not one.part:
                found[one.panel]["reads"] = one.text
            else:
                found[one.panel]["unread"].append({"text": one.text, "do": one.do, "short": one.short, "told_by": [name for name, its in telling.items() if _tells(its, one, panels, said)]})
        return list(found.values())


def _tells(its: Sequence[Explains], one: Said, panels: Sequence[str], said: Sequence[Said]) -> bool:
    """Whether a plugin that explains these says it itself."""
    def fits(entry: Explains, what: Said) -> bool:
        return entry.panel == what.panel and entry.part in (None, what.part)

    def free(beside: str) -> bool:
        return beside in panels and not any(what.part and what.panel == beside and any(fits(entry, what) for entry in its) for what in said)

    return not one.worn and any(fits(entry, one) and (entry.beside is None or free(entry.beside)) for entry in its)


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
