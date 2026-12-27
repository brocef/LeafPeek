"""The game's items: every one, from `items.json`, which `leafpeek tables update` makes from OSMS Data Explorer's files
(docs/game-data.md). Nothing is looked up while running. Also the kept pictures of items, which name them in the inventory
(docs/items.md)."""

from __future__ import annotations

import json
from bisect import bisect_left
from collections.abc import Collection
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from typing import TYPE_CHECKING

import numpy as np

from leafpeek.engine.colours import as_sent
from leafpeek.frames import pictures
from leafpeek.tables import OSMS_PAGE, check_generation, straight

if TYPE_CHECKING:
    from leafpeek.tables.seen import LearnedPictures  # it imports this table


@dataclass(frozen=True)
class Item:
    """Every item of the game with one name in one category (docs/game-data.md). Several IDs can share a name: the male and
    female versions of a piece of equipment, or two potions."""
    name: str
    category: str  # "Equip", "Use", "Setup", "Etc" or "Cash", as the inventory's tabs and the gain messages name them
    ids: tuple[int, ...]
    sub_category: str  # the first ID's, when several share the name
    cash: bool  # whether any of its IDs is sold in the Cash Shop
    sub_categories: frozenset[str] = frozenset()  # every ID's
    one_item: bool = False  # whether OSMS's records of its several IDs agree in every field (docs/game-data.md); never for equipment

    @property
    def id(self) -> int | None:
        """The game's ID, or None when several items have this name."""
        return self.ids[0] if len(self.ids) == 1 else None

    def of_gender(self, shown: str) -> int | None:
        """The one ID of the version that a description's "(M)" or "(F)" names, or None when none or several have that gender."""
        found = [i for i in self.ids if gender(i) == shown]
        return found[0] if len(found) == 1 else None


def gender(item_id: int) -> str | None:
    """"M" or "F" for equipment that only men or only women can wear, as its ID says: the digit for thousands is 0 for the
    male version and 1 for the female one. None for every other item. Checked on the tables and the owner's recordings
    (docs/game-data.md, "Names that several items share")."""
    if not 1_000_000 <= item_id < 2_000_000:
        return None
    return {0: "M", 1: "F"}.get(item_id // 1000 % 10)


@dataclass(frozen=True)
class _Index:
    """Every name here is in the form readings have, with straight apostrophes (`leafpeek.tables.straight`); an `Item`'s own name is
    the table's."""
    by_key: dict[tuple[str, str], Item]
    by_name: dict[str, tuple[Item, ...]]
    by_id: dict[int, Item]
    names: dict[str, tuple[str, ...]]  # each category's names, sorted, for shortened names
    cash_ids: frozenset[int] = frozenset()  # of the items that the Cash Shop sells


@cache
def _index() -> _Index:
    check_generation()
    groups: dict[tuple[str, str], list[dict]] = {}
    for record in json.loads(Path(__file__).with_name("items.json").read_text(encoding="utf-8"))["items"]:
        groups.setdefault((record["name"], record["category"]), []).append(record)
    by_key = {key: Item(*key, tuple(r["id"] for r in found), found[0]["sub_category"], any(r["cash"] for r in found),
                        frozenset(r["sub_category"] for r in found), all(r.get("one_item", False) for r in found)) for key, found in groups.items()}
    by_name: dict[str, tuple[Item, ...]] = {}
    names: dict[str, list[str]] = {}
    by_key = {(straight(name), category): item for (name, category), item in by_key.items()}
    for (name, category), item in by_key.items():
        by_name[name] = (*by_name.get(name, ()), item)
        names.setdefault(category, []).append(name)
    return _Index(by_key, by_name, {i: item for item in by_key.values() for i in item.ids}, {c: tuple(sorted(n)) for c, n in names.items()},
                  frozenset(r["id"] for found in groups.values() for r in found if r["cash"]))


@cache
def table() -> tuple[Item, ...]:
    return tuple(_index().by_key.values())


# The decoration tab holds the Cash Shop's equipment, whose IDs start with 1 (seen by the project owner, 2026-12-06)
TABS = {"equip": frozenset({"Equip"}), "use": frozenset({"Use"}), "setup": frozenset({"Setup"}), "etc": frozenset({"Etc"}), "deco": frozenset({"Equip"})}


def in_tab(tab: str | None) -> frozenset[str] | None:
    """The categories of the items an inventory or shop tab holds: None (any) for the cash tab, whose items are of several
    kinds, and when the tab is not known."""
    return TABS.get(tab or "")


def by_id(item_id: int) -> Item | None:
    return _index().by_id.get(item_id)


def named(name: str, among: Collection[str] | None = None) -> Item | None:
    """The item with this full name, in one of the categories `among` (any, when None), or None when there is none or it
    is in several of them."""
    found = [item for item in _index().by_name.get(straight(name), ()) if among is None or item.category in among]
    return found[0] if len(found) == 1 else None


def all_named(name: str) -> tuple[Item, ...]:
    """The items with this full name, one for each category that has it."""
    return _index().by_name.get(straight(name), ())


def several(name: str) -> bool:
    """Whether more than one of the game's items has this full name, in any category and the Cash Shop's included, so that a list
    that shows only names does not say which it is. Items are counted by ID: one entered twice is one item."""
    return len({i for item in all_named(name) for i in item.ids}) > 1


def names(category: str) -> tuple[str, ...]:
    """Every name of the category as the table writes it, sorted as readings have them (with straight apostrophes)."""
    index = _index()
    return tuple(index.by_key[name, category].name for name in index.names.get(category, ()))


def _beginning(prefix: str, category: str, most: int) -> list[str]:
    """Up to `most` names of the category that begin with `prefix`, both with straight apostrophes."""
    names = _index().names.get(category, ())
    found = []
    for name in names[bisect_left(names, prefix):]:
        if not name.startswith(prefix) or len(found) == most:
            break
        found.append(name)
    return found


def identify(shown: str, category: str) -> Item | None:
    """The item a message names, whole or shortened ("Horny Mushroo..."), or None when it is not in the tables or could be
    several names."""
    shown = straight(shown)
    if item := _index().by_key.get((shown, category)):
        return item
    if shown.endswith("...") and len(found := _beginning(shown[:-3], category, 2)) == 1:
        return _index().by_key[(found[0], category)]
    return None


def shown_anywhere(shown: str, icon: str | None = None, among: Collection[str] | None = None) -> tuple[str, Item | None] | None:
    """For a name as a list shows it, whole or shortened ("Spear Attack Scroll: Great..."), in one of the categories `among` (any,
    when None): the full name, and its item when only one item has that name; None when no item has it, or a shortened one could
    be several names. `icon`, the fingerprint of the row's picture (`leafpeek.builtin.slots.fingerprint`), settles a shortened
    name that could be several equipment scrolls of one kind: the one whose tier the icon shows (`tier_icons`), when exactly one
    has it. Only names in `among` are looked at, so one of another category that begins the same way changes nothing."""
    shown = straight(shown)
    categories = _index().names if among is None else among

    def full(name: str) -> tuple[str, Item | None] | None:
        found = [item for item in _index().by_name.get(name, ()) if item.category in categories]
        return (found[0].name, found[0] if len(found) == 1 else None) if found else None

    if whole := full(shown):
        return whole
    if not shown.endswith("..."):
        return None
    names = {name for category in categories for name in _beginning(shown[:-3], category, 2)}
    if len(names) > 1:
        return full(name) if icon is not None and (name := _by_tier(shown[:-3], icon, categories)) is not None else None
    return full(names.pop()) if names else None


TIERS = ("Lesser", "Intermediate", "Greater", "Chaos")  # the four tiers of every equipment scroll ("<kind> Scroll: <tier>")


def _tiered(name: str) -> tuple[str, str] | None:
    """The kind and tier of "<kind> Scroll: <tier>" with one of the four tiers, or None."""
    kind, colon, tier = name.rpartition(" Scroll: ")
    return (kind, tier) if colon and kind and tier in TIERS else None


def _by_tier(prefix: str, icon: str, categories: Collection[str]) -> str | None:
    """The one name of these categories beginning with `prefix` whose tier the icon shows, when every such name is one kind's scroll
    of one of the four tiers; else None. Any other name among them (another kind, another family's ending, no tier) leaves it unnamed."""
    tier = tier_icons().get(icon)
    if tier is None:
        return None
    names = {name for category in categories for name in _beginning(prefix, category, len(_index().names.get(category, ())))}
    tiered = [_tiered(name) for name in names]
    if any(t is None for t in tiered) or len({kind for kind, _ in tiered}) != 1:  # type: ignore[misc]
        return None
    found = [name for name, (_, its) in zip(names, tiered) if its == tier]  # type: ignore[misc]
    return found[0] if len(found) == 1 else None


def known(shown: str, category: str | None = None) -> bool:
    """Whether the tables have this name, whole or shortened, in the category (any, when None), even if it could be several items."""
    shown, categories = straight(shown), _index().names if category is None else (category,)
    if any((shown, c) in _index().by_key for c in categories):
        return True
    return shown.endswith("...") and any(_beginning(shown[:-3], c, 1) for c in categories)


def osms_url(item_id: int | None) -> str | None:
    """The item's page on OSMS Data Explorer's site, or None for an ID that the table lacks."""
    item = by_id(item_id) if item_id is not None else None
    if item is None:
        return None
    tab = "cashshop" if item_id in _index().cash_ids else "equipment" if item.category == "Equip" else "items"
    return OSMS_PAGE.format(tab, f"{item_id:08d}")


# The four pictures that every equipment scroll of one tier shares, as a slot's fingerprint part (docs/items.md). A sold row
# shows its picture blended over white, by this rule on each colour channel (exact on the four tiers' sold rows seen).
TIER_ICONS = Path(__file__).with_name("tier-icons")


def sold_icon(pixels: np.ndarray) -> np.ndarray:
    """The pixels as a sold player-shop row shows them: 68/255 of each colour over white."""
    return ((68 * pixels.astype(np.uint32) + 187 * 255 + 127) // 255).astype(np.uint8)


@cache
def tier_icons() -> dict[str, str]:
    """Fingerprint to tier, for the four tiers' icons and their sold ones. Raises ValueError, naming the file, when a picture
    does not give the fingerprint `tier-icons.json` states for it."""
    from leafpeek.builtin import slots  # the builtin readers import this table
    table = json.loads(TIER_ICONS.with_suffix(".json").read_text(encoding="utf-8"))["icons"]
    found: dict[str, str] = {}
    for stem, entry in table.items():
        path = TIER_ICONS / f"{stem}.png"
        part = pictures.read(path)
        tier = stem.capitalize()
        if part is None or part.shape != (16, 18, 3) or tier not in TIERS:
            raise ValueError(f"{path}: not an 18 x 16 picture of a tier's icon")
        for pixels, stated in ((part, entry["fingerprint"]), (sold_icon(part), entry["sold_fingerprint"])):
            slot = np.zeros((32, 32, 3), np.uint8)
            slot[FINGERPRINT] = pixels
            if slots.fingerprint(slot) != stated:
                raise ValueError(f"{path}: its fingerprint is not {stated}, as tier-icons.json states")
            found[stated] = tier
    return found


def icon_above(rows: np.ndarray) -> str | None:
    """The fingerprint of the tier's icon for sale whose upper rows are exactly these, for a picture whose lower rows a count covers;
    None when none is. The four differ from each other in at least 207 of the 252 pixels of their upper 14 rows."""
    found = [stated for stated, pixels in _icons_for_sale().items() if np.array_equal(pixels[:len(rows)], rows)]
    return found[0] if len(found) == 1 else None


# Where a scroll's fingerprint part is in a slot cut as the inventory cuts it, and as the NPC shop's 32 x 32 picture is: 2 rows below
# and 2 columns left of FINGERPRINT. Exact for all four tiers in the owner's learned pictures (2026-12-18). A count starts below it.
SCROLL_PART = (slice(4, 20), slice(10, 28))


def scroll_picture(slot: np.ndarray) -> bool:
    """Whether this slot shows the picture that every equipment scroll of one tier shares. It names no item, whichever item it was
    seen with: one that is not a scroll can have it too (docs/items.md)."""
    return icon_above(slot[SCROLL_PART]) is not None


@cache
def _icons_for_sale() -> dict[str, np.ndarray]:
    tier_icons()  # it checks that each picture is the one its fingerprint is of
    table = json.loads(TIER_ICONS.with_suffix(".json").read_text(encoding="utf-8"))["icons"]
    return {entry["fingerprint"]: pictures.read(TIER_ICONS / f"{stem}.png") for stem, entry in table.items()}


@cache
def _pictures() -> dict[str, str | None]:
    return json.loads(Path(__file__).with_name("pictures.json").read_text(encoding="utf-8"))["pictures"]


def pictured(fingerprint: str) -> str | None:
    """The name of the item with this picture (`leafpeek.builtin.slots`), or None. Pictures that several items share are in the table without a name."""
    return _pictures().get(fingerprint)


def has_picture(fingerprint: str) -> bool:
    """Whether the table has this picture, with or without a name."""
    return fingerprint in _pictures()


@cache
def picture_known(name: str) -> bool:
    """Whether a picture that comes with LeafPeek is this item's, also when other items have the same one."""
    from leafpeek.tables import icons  # it imports this table
    return any(n is not None and (straight(n) == straight(name) or icons.same_picture(n, name)) for n in _pictures().values())


# Naming an item in a browser's picture, whose colours are near the game's, never exact (docs/items.md). Measured on Chrome's
# pictures of a doubled interface, halved, where each doubled pixel of the game fills one of the picture's 2 x 2 blocks of colour: an
# item's own picture differs in at most 13 pixels by more than 32 (a thin dagger's in 20), any other in at least 21 more. In a share that
# was a row off those blocks, an item's own differed in up to 39, and 4 of its 15 items got no name (2026-12-19; tests/test_chrome_like.py), so
# at the starts that are off a slot is compared with the pictures as Chrome sends them there (`SAME_SENT`, below).
FINGERPRINT = (slice(2, 18), slice(12, 30))  # the part of a slot that `leafpeek.builtin.slots.fingerprint` covers
OFF, SAME, GAP = 32, 30, 15  # a pixel is off by more than OFF; named when the nearest has at most SAME off, and the next at least GAP more
# The same under a cooldown's band, which halves every difference. With 30 pixels allowed, as without a band, an unknown Green Hawkeye was
# named Blue Hawkeye, and an unknown Iron Ore Silver Ore; with 20 nothing new was (work item
# 2026-12-18-name-an-item-under-a-cooldown-in-a-browser-s-pictures-such-as-return-scroll-to-my-home).
OFF_UNDER, SAME_UNDER = 15, 20
# The same two limits, in plain view and under a band, where the picture starts a row or a column off and a slot is compared with the pictures as
# sent. There an item's own picture is 0 pixels off. With 30 and 20 an unknown Silver Ore partly under the mouse was named Iron Ore, 4 times in
# 145,200 made slots; with these nothing was named wrongly. The nearest wrong name was at 30 pixels, and at 23 under a band (work item
# 2026-12-19-item-names-are-lost-when-a-browser-s-picture-starts-one-row-or-column-off-the-game-s-doubled-pixels).
SAME_SENT, SAME_SENT_UNDER = 26, 17
Start = tuple[int, int]  # the row and column, 0 or 1 each, where a doubled interface begins in the 2 x 2 blocks of colour of a browser's picture


@cache
def _kept() -> tuple[tuple[str, ...], np.ndarray]:
    """The fingerprints of the kept pictures (`item-pictures`), and the pictures."""
    found = sorted(Path(__file__).with_name("item-pictures").glob("*.png"))
    return tuple(path.stem for path in found), np.array([pictures.read(str(path)) for path in found], np.uint8).reshape(len(found), 32, 32, 3)


def cooled(slot: np.ndarray, top: int) -> str | None:
    """The name of the one kept picture that this slot shows under a cooldown's band from row `top`, or None."""
    from leafpeek.builtin import slots  # the builtin readers import this table
    fingerprints, pictures = _kept()
    found = {pictured(f) for f, art in zip(fingerprints, pictures) if slots.cooled_alike(slot, top, art)}
    return found.pop() if len(found) == 1 else None


def shipped(fingerprint: str) -> bool:
    """Whether this item's picture itself comes with LeafPeek (`item-pictures`), not only its fingerprint (`has_picture`)."""
    return fingerprint in _kept()[0]


def _off(pictures: np.ndarray, slot: np.ndarray, rows: slice = FINGERPRINT[0], limit: int = OFF) -> np.ndarray:
    """How many pixels of the part compared, in these rows of it, are off by more than `limit` in this slot, for each picture."""
    part, mine = pictures[:, rows, FINGERPRINT[1]], slot[rows, FINGERPRINT[1]]
    differs = np.maximum(part, mine) - np.minimum(part, mine) > limit  # in bytes, which are never negative here: quicker than wider numbers
    return (differs[..., 0] | differs[..., 1] | differs[..., 2]).sum(axis=(1, 2))


def nearest(slot: np.ndarray, learned: LearnedPictures | None = None, start: Start | None = None) -> tuple[str, np.ndarray] | None:
    """The fingerprint and picture of the kept item picture this slot is clearly nearest to, or None. For a browser's pictures only:
    two items whose pictures differ less than a browser's colours do (Fire Boar's Tooth and Wild Boar Tooth) are both left out, but an
    item whose picture is not kept and is that near to a kept one would be taken for it (docs/items.md). With `learned`, the pictures
    learned in play on this computer are compared together with the shipped ones, so that one of either kind can leave a slot in doubt.

    `start`: where the doubled interface begins, or None when it is not doubled or not known. When it is a row or a column off, the pictures
    are compared, and returned, as Chrome sends them there (`as_sent`); else in the game's own colours."""
    start = _when_off(start)
    sets = _compared(learned, start)
    return _clearly_nearest([_off(pictures, slot) for _, pictures, _ in sets], SAME if start is None else SAME_SENT, sets)


def nearest_cooled(slot: np.ndarray, top: int, learned: LearnedPictures | None = None, start: Start | None = None) -> tuple[str, np.ndarray] | None:
    """As `nearest`, for a slot under a cooldown's band from row `top`: each picture is compared as the band would show it, without the two
    rows of the band's soft edge. The picture returned is as the band shows it too."""
    from leafpeek.builtin import slots  # the builtin readers import this table
    rows, (first, last) = FINGERPRINT[0], (max(top, FINGERPRINT[0].start), max(top - slots.EDGE, FINGERPRINT[0].start))
    above, below = slice(rows.start, min(last, rows.stop)), slice(min(first, rows.stop), rows.stop)
    start = _when_off(start)
    sets = _compared(learned, start)
    off = [_off(pictures, slot, above) + _off(dark, slot, below, OFF_UNDER) for _, pictures, dark in sets]
    if (nearest_one := _clearly_nearest(off, SAME_UNDER if start is None else SAME_SENT_UNDER, sets)) is None:
        return None
    fingerprint, art = nearest_one
    shown = art.copy()
    shown[top:] = slots.cooled(art[top:])
    return fingerprint, shown


def _when_off(start: Start | None) -> Start | None:
    """The start when it is a row or a column off; None when it is lined up or not known, where the game's own colours are compared."""
    return None if start == (0, 0) else start


Compared = tuple[tuple[str, ...], np.ndarray, np.ndarray]  # fingerprints, their pictures, and the pictures as a cooldown's band darkens them


def _compared(learned: LearnedPictures | None, start: Start | None) -> list[Compared]:
    """What a slot is compared with: the kept pictures, and the learned ones if there are any. As sent, with a start that is off."""
    sets = [(_kept()[0], *((_kept()[1], _kept_cooled()) if start is None else _kept_sent(start)))]
    if learned is not None and learned.fingerprints:
        sets.append((learned.fingerprints, *((learned.pictures, learned.cooled) if start is None else learned.sent(start))))
    return sets


@cache
def _kept_sent(start: Start) -> tuple[np.ndarray, np.ndarray]:
    """The kept pictures as Chrome sends them at this start, and darkened as a cooldown's band darkens them. Made once for each start."""
    from leafpeek.builtin import slots  # the builtin readers import this table
    sent = as_sent(_kept()[1], *start)
    return sent, slots.cooled(sent).astype(np.uint8)


@cache
def _kept_cooled() -> np.ndarray:
    """The kept pictures, darkened as a cooldown's band darkens them."""
    from leafpeek.builtin import slots  # the builtin readers import this table
    return slots.cooled(_kept()[1]).astype(np.uint8)


def _clearly_nearest(off: list[np.ndarray], same: int, sets: list[Compared]) -> tuple[str, np.ndarray] | None:
    """The fingerprint and picture with the fewest pixels off, at most `same`, when every other has at least GAP more. `off`: of each picture
    of each set."""
    every = np.concatenate(off)
    if len(every) < 2:
        return None
    order = np.argsort(every, kind="stable")
    first, second = order[:2]
    if every[first] > same:
        return None
    if every[second] - every[first] < GAP:  # one item can have several pictures, each at another place in the slot: they leave it in no doubt
        known = [pictured(f) for fingerprints, _, _ in sets for f in fingerprints]
        others = [n for n in order[1:] if known[first] is None or known[n] != known[first]]
        if others and every[others[0]] - every[first] < GAP:
            return None
    for fingerprints, pictures, _ in sets:
        if first < len(fingerprints):
            return fingerprints[first], pictures[first]
        first -= len(fingerprints)
    raise AssertionError("a picture of no set")
