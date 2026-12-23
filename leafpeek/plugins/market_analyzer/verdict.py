"""The verdict on a scrolled piece of equipment's asking price: what it would cost on average to buy a clean one and scroll it
to the same stats (`scrolling.cost`), and how far the asking price is from that. The scrolled-item price item's spec,
decisions 1, 4, 6 and 7.

This module knows nothing of shops, rows or sellers: its caller gives it the item's description and two price functions, so
the command (`leafpeek price`) and the overlay use it alike, and a later overlay of the inventory can too. `pair` is the one
part about shops: it decides which shop row's asking price a description is under (decision 1, "The two-point check").

**The figure** is the cost from a clean item of exactly standard stats: each stat's scrolled amount is what the description
shows as added, or 0 when that is negative. **The range**, shown as information only and never judged against, rests on an
assumption, the game's long-known drop rule: a stat whose standard is S > 0 can differ on a clean item by up to
R = min(ceil(S / 10), 5) either way, and one whose standard is 0 never shows on a clean item.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, field

from leafpeek.plugins.market_analyzer import scrolling
from leafpeek.plugins.market_analyzer.prices import MarketValue, percent
from leafpeek.tables import equipment, items

Price = Callable[[str], "MarketValue | None"]


@dataclass(frozen=True)
class Priced:
    figure: scrolling.Cost  # from a clean one of standard stats
    lucky: scrolling.Cost | scrolling.Unreachable | scrolling.TooMany  # from a clean one that rolled R more on each wanted stat
    unlucky: scrolling.Cost | scrolling.Unreachable | scrolling.TooMany  # R less
    clean: MarketValue
    asking: float | None
    percent: int | None
    judgement: str | None  # "more" (a bad deal), "less" or "about"; None without an asking price
    chaos_left_out: bool  # a Chaos scroll had no price and was left out, which can only raise the figure
    wanted: tuple[tuple[str, int], ...]  # the figure's target: each stat to add, and how much
    ends: tuple[tuple[int, ...], tuple[int, ...]]  # the lucky and the unlucky end's targets, in the order of `wanted`
    used: tuple[tuple[str, MarketValue | None, bool], ...] = field(default=())  # each price looked up, and whether it was counted


@dataclass(frozen=True)
class Missing:
    names: tuple[str, ...]  # the needed prices not seen in the look-back, sorted
    used: tuple[tuple[str, MarketValue | None, bool], ...] = ()


@dataclass(frozen=True)
class CannotMake:
    why: str  # UNKNOWN_SCROLLS, NOT_STANDARD, NO_SCROLL_WORKED or SHARED_NAME
    lucky: scrolling.Cost | None = None  # the lucky end, as information, when it can be made


@dataclass(frozen=True)
class TooMany:
    pass


@dataclass(frozen=True)
class Unmatched:
    why: str  # "its stats don't match the item table", "several items have this name", ...


@dataclass(frozen=True)
class Clean:
    pass


Verdict = Priced | Missing | CannotMake | TooMany | Unmatched | Clean
NOT_IN_TABLE = "it is not in the equipment table"
SEVERAL = "several items have this name"
NO_MATCH = "its stats don't match the item table"
NO_SLOTS = "its slots are not known"
UNKNOWN_SCROLLS = "can't be made from a clean one with known scrolls"
NOT_STANDARD = "can't be made from a clean one of standard stats"
NO_SCROLL_WORKED = "it shows (+0), but its stats are beyond what a clean one can have"
SHARED_NAME = "can't be priced, since several items share its name"
# Description lines that the equipment table leaves out on purpose (`NOT_STATS` in leafpeek/tools/tables.py), as the game
# names them: a bow's "Knockback Chance: 20%". No scroll changes them, so `judge` skips them when nothing was added; with
# something added they still don't match. "Attack Speed" never reaches `judge` (the descriptions reader keeps it apart).
LEFT_OUT = frozenset({"Knockback Chance"})


def variation(standard: int) -> int:
    """How far a clean item's stat can differ from its standard, by the assumed drop rule."""
    return min(math.ceil(standard / 10), 5) if standard > 0 else 0


def misfit(record: equipment.Equipment, stats: Iterable[tuple[str, int, int]], left: int) -> str | None:
    """Why a description's numbers, its stats as (name, total, added) and its remaining slots, cannot be this piece of equipment's; None
    when they can (the equipment hover item's spec, section 2, rule 5). Each stat less what was added is the standard one, and a
    standard stat may be missing only when a clean one's can have fallen to 0, as `variation` assumes."""
    shown = {stat: total - added for stat, total, added in stats if not (stat in LEFT_OUT and added == 0)}
    for stat, standard in shown.items():
        if standard != record.stats.get(stat, 0):
            return f"{stat} is not the item's"
    for stat, standard in record.stats.items():
        if stat not in shown and variation(standard) < standard:
            return f"{stat} is missing"
    return "more slots than the item has" if record.slots is not None and left > record.slots else None


def scrolled(added: int, standard: int, scrollable: bool) -> tuple[int, int, int] | None:
    """The scrolled amount of one stat: for the figure, and for the lucky and unlucky ends of the range. A stat no scroll can
    add has 0 in each, and must lie within the variation; beyond it, None (the item can't come from a clean one and the
    known scrolls)."""
    r = variation(standard)
    if not scrollable:
        return (0, 0, 0) if -r <= added <= r else None
    return max(0, added), max(0, added - r), max(0, added + r)


def item(name: str, gender: str | None, type: str | None) -> equipment.Equipment | Unmatched:
    """The one piece of equipment the description names, or why there is none: several records that differ in standard stats,
    slots or kind are never decided by taking the first."""
    found = equipment.of(name, gender, equipment.kind_of_type(type))
    if not found:
        return Unmatched(NOT_IN_TABLE)
    if any(not found[0].same_build(other) for other in found[1:]):
        return Unmatched(SEVERAL)
    return found[0]


def judge(name: str, gender: str | None, type: str | None, improved: int | None, stats: Iterable[tuple[str, int, int]], enhancements: int,
          asking: float | None, scroll_price: Price, clean_price: Price, good: int, bad: int, record: equipment.Equipment | None = None) -> Verdict:
    """The verdict on one item. `stats` are the description's (name, total, added); `scroll_price` and `clean_price` give an
    item's price by name, or None when it has not been seen (the plugin leaves the hovered shop's seller out; the command does
    not). `record` names the piece of equipment when the caller has decided it (the command's `--id`). `improved` is the
    description's (+N), or None when it is not known (the command): then only an item with nothing to scroll is clean."""
    found = record or item(name, gender, type)
    if isinstance(found, Unmatched):
        return found
    if found.slots is None:
        return Unmatched(NO_SLOTS)
    stats = [(stat, total, added) for stat, total, added in stats if not (stat in LEFT_OUT and added == 0)]
    names = equipment.stat_names()
    choices_all = equipment.scrolls_for(found.kind)
    scrollable = {stat for scroll in choices_all for stat in scroll.adds}
    amounts: dict[str, tuple[int, int, int]] = {}
    beyond = False
    for stat, total, added in stats:
        standard = found.stats.get(stat, 0)
        if total - added != standard:
            return Unmatched(NO_MATCH)
        if added > 0 and stat not in names:
            return Unmatched(NO_MATCH)
        amount = scrolled(added, standard, stat in scrollable)
        if amount is None:
            beyond = True
            continue
        amounts[stat] = amount
    within = all(-variation(found.stats.get(stat, 0)) <= added <= variation(found.stats.get(stat, 0)) for stat, _, added in stats)
    if improved == 0:  # no scroll worked: within the variation it is clean, beyond it scrolling can't explain its stats
        return Clean() if within else CannotMake(NO_SCROLL_WORKED)
    if beyond:
        return CannotMake(UNKNOWN_SCROLLS)
    wanted = tuple((stat, amount[0]) for stat, amount in amounts.items() if amount[0] > 0)
    if not wanted:
        return Clean()  # nothing to scroll: every stat is at or below its standard
    if enhancements > found.slots:
        return Unmatched(NO_MATCH)
    if items.several(found.name):  # a shop row shows only a name, so the clean price could be another item's (Blue Moon, a top and an earring)
        return CannotMake(SHARED_NAME)
    slots = found.slots - enhancements
    order = [stat for stat, _ in wanted]
    target = tuple(amount for _, amount in wanted)
    lucky_target = tuple(amounts[stat][1] for stat in order)
    unlucky_target = tuple(amounts[stat][2] for stat in order)

    clean = clean_price(found.name)
    used: list[tuple[str, MarketValue | None, bool]] = [(found.name, clean, True)]
    missing = [] if clean is not None else [found.name]
    choices, chaos_left_out = [], False
    usable, unpriced_chaos = [], []  # every scroll that adds a wanted stat, priced or not; the Chaos ones with no price
    for scroll in choices_all:
        adds = tuple(scroll.adds.get(stat, 0) for stat in order)
        if not any(adds):
            continue
        price = scroll_price(scroll.name)
        choice = scrolling.Choice(scroll.name, price.price if price is not None else 0.0, scroll.success, scroll.destroy, adds)
        if price is None and scroll.destroy > 0:
            chaos_left_out = True
            used.append((scroll.name, None, False))
            unpriced_chaos.append(choice)
            continue
        usable.append(choice)
        used.append((scroll.name, price, True))
        if price is None:
            missing.append(scroll.name)
            continue
        choices.append(choice)
    # An unpriced Chaos scroll is left out because it can only lower the figure; but when the target can be made only with
    # one, leaving it out would say the item can't be made. Then its price is missing like any other scroll's, and is named.
    if unpriced_chaos and not scrolling.reachable(usable, target, slots) and scrolling.reachable(usable + unpriced_chaos, target, slots):
        needed = {choice.name for choice in unpriced_chaos}
        missing += sorted(needed)
        used = [(name, price, counted or name in needed) for name, price, counted in used]
    if missing:
        return Missing(tuple(sorted(missing)), tuple(used))
    figure = scrolling.cost(clean.price, choices, target, slots)
    if isinstance(figure, scrolling.TooMany):
        return TooMany()

    def end(wanted_end: tuple[int, ...]) -> scrolling.Cost | scrolling.Unreachable | scrolling.TooMany:
        return figure if wanted_end == target else scrolling.cost(clean.price, choices, wanted_end, slots)

    lucky = end(lucky_target)
    if isinstance(figure, scrolling.Unreachable):
        return CannotMake(NOT_STANDARD, lucky if isinstance(lucky, scrolling.Cost) else None)
    unlucky = end(unlucky_target)
    p = judgement = None
    if asking is not None:
        p = percent(asking, figure.expected)
        judgement = "more" if p >= bad else "less" if p <= good else "about"
    return Priced(figure, lucky, unlucky, clean, asking, p, judgement, chaos_left_out, wanted, (lucky_target, unlucky_target), tuple(used))


def money(n: float) -> str:
    """Mesos as the owner writes them: in full below 10,000 ("9,500"), then thousands ("12k", "676k"), then millions to three
    figures ("2.16M", "4.00M", "12.3M", "123M"), and from 1,000M the millions rounded to whole ones ("1,234M")."""
    n = math.floor(n + 0.5)
    if n < 10_000:
        return f"{n:,}"
    thousands = math.floor(n / 1000 + 0.5)
    if thousands < 1000:
        return f"{thousands}k"
    m = n / 1_000_000
    for decimals, below in ((2, 10), (1, 100), (0, 1000)):
        rounded = math.floor(m * 10 ** decimals + 0.5) / 10 ** decimals
        if rounded < below:
            return f"{rounded:.{decimals}f}M"
    return f"{math.floor(m + 0.5):,}M"


def judged(v: Priced) -> str:
    if v.judgement == "more":
        return f"{v.percent}% more than making one: a bad deal"
    if v.judgement == "less":
        return f"{-v.percent}% less than making one"
    return "about the cost to make"


def _items(n: int) -> str:
    return f"{n} item{'s' * (n != 1)}"


def _broken(text: str, width: int) -> list[str]:
    """The text broken between words into lines of at most `width` letters (a longer word stands alone)."""
    lines: list[str] = []
    for word in text.split(" "):
        if lines and len(lines[-1]) + 1 + len(word) <= width:
            lines[-1] += " " + word
        else:
            lines.append(word)
    return lines


def lines(v: Verdict, width: int) -> list[str]:
    """The overlay's lines beside the description, broken to `width` letters; none when nothing is shown."""
    if isinstance(v, Priced):
        texts = [f"Cost to make: {money(v.figure.expected)} (clean {money(v.clean.price)})"]
        if v.asking is not None:
            texts.append(f"Asking {money(v.asking)}: {judged(v)}")
    elif isinstance(v, Missing):
        texts = [f"Cost to make: no price seen yet for {_items(len(v.names))}"]
    elif isinstance(v, CannotMake):
        texts = [f"Cost to make: {v.why}"]
    elif isinstance(v, TooMany):
        texts = ["Cost to make: too many stats to work out"]
    else:
        return []
    return [line for text in texts for line in _broken(text, width)]


def _end(found: scrolling.Cost | scrolling.Unreachable | scrolling.TooMany, which: str) -> str:
    if isinstance(found, scrolling.Cost):
        return money(found.expected)
    return f"an {which} one could not be made" if isinstance(found, scrolling.Unreachable) else "too many stats to work out"


def range_text(v: Priced) -> str | None:
    """The range from a lucky to an unlucky clean one, or None when the variation changes nothing."""
    if v.lucky == v.figure and v.unlucky == v.figure:
        return None
    return f"{_end(v.lucky, 'lucky')} to {_end(v.unlucky, 'unlucky')}"


def sentence(name: str, improved: int, v: Verdict) -> str | None:
    """The panel's row, in words; None for a clean item."""
    shown = f"{name} (+{improved})" if improved else name
    if isinstance(v, Priced):
        stats = "".join(f", {stat} +{amount}" for stat, amount in v.wanted)
        text = f"{shown}{stats}: costs {money(v.figure.expected)} to make from a clean one of standard stats (clean {money(v.clean.price)})"
        text += f"; asking {money(v.asking)}, {judged(v)}." if v.asking is not None else "."
        if (spread := range_text(v)) is not None:
            text += f" From a lucky to an unlucky clean one, if clean stats vary as assumed: {spread}."
        return text + (" (Chaos scrolls not counted: no price seen)" if v.chaos_left_out else "")
    if isinstance(v, Missing):
        named = list(v.names[:3])
        listed = ", ".join(named[:-1]) + f" and {named[-1]}" if len(named) > 1 else named[0]
        if len(v.names) > 3:
            listed = ", ".join(named) + f" and {len(v.names) - 3} more"
        return f"{shown}: no price seen yet for {listed}."
    if isinstance(v, CannotMake):
        lucky = f"; from a lucky clean one, if clean stats vary as assumed, it would cost {money(v.lucky.expected)}" if v.lucky else ""
        return f"{shown}: {v.why}{lucky}."
    if isinstance(v, TooMany):
        return f"{shown}: too many stats to work out."
    if isinstance(v, Unmatched):
        return f"Can't price {name}: {v.why}"
    return None


# Which shop row a description is under (decision 1, "The two-point check")

MATCHING, SOLD_MATCH, OTHER, UNREAD, NO_ROW = "matching", "sold match", "other", "unread", "no row"
NEAR = 4  # interface pixels: a point this near a row place's edge could be on the neighbour


@dataclass(frozen=True)
class Place:
    """One of the shop's row places, in the same pixels as the points: its rectangle, and the row there (None when it is not
    read now nor usable from the memory)."""
    x: float
    y: float
    width: float
    height: float
    name: str | None = None
    price: float | None = None
    sold: bool = False
    equip: bool = True

    @property
    def read(self) -> bool:
        return self.name is not None


def shows(shown: str, name: str) -> bool:
    """Whether a row's name is this one, whole or shortened."""
    return shown == name or (shown.endswith("...") and name.startswith(shown[:-3]))


def _matches(place: Place, name: str) -> bool:
    return shows(place.name or "", name)


def kind_of_place(place: Place, name: str) -> str:
    if not place.read:
        return UNREAD
    if place.equip and _matches(place, name):
        return SOLD_MATCH if place.sold else MATCHING
    return OTHER


def holds(place: Place, point: tuple[float, float]) -> bool:
    x, y = point
    return place.x <= x < place.x + place.width and place.y <= y < place.y + place.height


def _holding(point: tuple[float, float], places: Sequence[Place]) -> Place | None:
    return next((p for p in places if holds(p, point)), None)


def _near(point: tuple[float, float], places: Sequence[Place]) -> list[Place]:
    """The two row places a point near a row's boundary could be on, in its column: the one holding it and its neighbour
    across the edge it is within `NEAR` pixels of, or, for a point between two places, both of them. Otherwise none."""
    x, y = point
    column = sorted((p for p in places if p.x <= x < p.x + p.width), key=lambda p: p.y)
    for i, p in enumerate(column):
        above = column[i - 1] if i > 0 else None
        if p.y <= y < p.y + p.height:
            if y < p.y + NEAR and above is not None:
                return [above, p]
            if y >= p.y + p.height - NEAR and i + 1 < len(column):
                return [p, column[i + 1]]
            return []
        if above is not None and above.y + above.height <= y < p.y:
            return [above, p]
    return []


def looked_at(point: tuple[float, float], places: Sequence[Place]) -> list[Place]:
    """The row places that decide what `pair` says of a point; it asks nothing of the others."""
    holding = _holding(point, places)
    return _near(point, places) + ([holding] if holding is not None else [])


def pair(points: Sequence[tuple[float, float]], places: Sequence[Place], name: str) -> Place | None:
    """The row whose asking price the description of `name` is under, from the two points the pointer can be on (with and
    without the owner's line: `descriptions.hovered_points`), or None when it cannot be told for certain:

    - a row when both points are on it; when exactly one point is on a matching row and the other is on another row or on no
      row; or when both are on matching rows at the same asking price (the higher one is returned; its price is the same);
    - None when either point is on a sold row of the name or on an unread place, when neither is on a matching row, when they
      are on matching rows at different prices, or when for either point the places within `NEAR` pixels of it are a matching
      row and a matching, sold matching or unread one."""
    sorts = []
    for point in points:
        near = [kind_of_place(p, name) for p in _near(point, places)]
        if MATCHING in near and sum(k in (MATCHING, SOLD_MATCH, UNREAD) for k in near) > 1:
            return None
        holding = _holding(point, places)
        sorts.append((holding, NO_ROW if holding is None else kind_of_place(holding, name)))
    kinds = [k for _, k in sorts]
    if SOLD_MATCH in kinds or UNREAD in kinds:
        return None
    matching = [p for p, k in sorts if k == MATCHING]
    if not matching:
        return None
    if len(matching) == 1:
        return matching[0]
    first, second = matching
    return first if first is second or first.price == second.price else None
