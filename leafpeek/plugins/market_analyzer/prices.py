"""An item's two market values and the rest of what the Market Analyzer's page shows about it.

The sold value is what buyers paid: the middle (median) of the shops' prices, from rows that were sold when scanned and sales noticed
between two visits. The listed value is what shops ask: the same of what each shop asks in its newest visit that had the item. Each needs
3 shops, a shop counts with one price, lowball and joke prices are left out, and neither value is ever made from the other's prices.
The owner decided on 22 and 23 December 2026: every percent, its colour and the deals compare with the sold value alone, and another player's shop
shows nothing of what shops ask (`GroupPrices.beside`). What a scrolled piece costs to make (`verdict`) comes from rows for sale all the same. Work item:
2026-12-22-market-analyzer-two-market-values-sold-and-listed-in-place-of-one.

Of equipment that needs a hover each price group (`groups`) has its own two values, from the pieces of it whose stats were read. What was sold
and what is for sale is decided before that, for the whole item (`pieces`), and the group only sorts what that gives (`by_group`). The page has such an
item from `checked` and `piece`, and every other one from `item`. Work item:
2026-12-19-market-analyzer-record-the-price-of-a-piece-of-equipment-only-after-its-stats-and-upgrade-slots-were-read.

The player's own shop's listings and sales count like any other's (they are real); only a shop's own listings and sales are left out of
the values its rows are judged against on the game, which can also look back another number of days than the page's week.

Every price is of one `world`, since each has its own market: the caller says which, and the store then leaves out what does not count for it
(`Store.listings`). So a seller's name is one shop here. No `world` leaves out nothing: that is right while no visit has one. Work item:
2026-12-06-detect-the-server-and-channel-from-the-change-channel-window-and-keep-them-for-the-session.

The last own price (`own_last`) is what the player last asked for an item in their own shop, however long ago."""

from __future__ import annotations

import math
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass, field, replace
from statistics import mean, median
from typing import Any, NamedTuple

from leafpeek.host.ui_parts import short_price
from leafpeek.plugins.market_analyzer.checks import needs_hover
from leafpeek.plugins.market_analyzer.groups import CLEAN_AVERAGE, Group, group_of
from leafpeek.plugins.market_analyzer.stacks import priced_as, whole_stack
from leafpeek.plugins.market_analyzer.store import Store
from leafpeek.tables import equipment, items

DAY = 86_400.0
WEEK = 7 * DAY
# How far the prices of equipment that needs a hover look back, on the game and on the page: only checked pieces count, and in 7 days no group is seen in 3
# shops. The player's own `lookback_days` counts where it is longer (`look_back`)
EQUIPMENT_DAYS = 30
ENOUGH_SHOPS = 3
JOKE = 10  # a price below a tenth, or above ten times, the first median is left out
MOST_POINTS = 150  # of each of listed and sold in the price history
MOST_LISTINGS = 30
UNKNOWN = "-"  # on the game, in place of a market value that is not known, and of the percent where there is no sold value


@dataclass(frozen=True)
class MarketValue:
    price: float
    how: str  # how it was found, for the page
    what: str = "listed"  # which of an item's two values it is: "sold" is what buyers paid, "listed" what shops ask
    seen: float | None = None  # of a sold one, and of a group's: when the newest price behind it was seen


class Values(NamedTuple):
    """An item's two market values, each None where too few shops give one."""
    sold: MarketValue | None
    listed: MarketValue | None


@dataclass(frozen=True)
class Few:
    """The prices there are where too few shops give a value: one for each shop."""
    prices: tuple[float, ...]
    what: str  # "sold" or "listed", as of a `MarketValue`
    seen: float | None = field(default=None, compare=False)  # when the newest of them was seen, for the page


class FewPrices(NamedTuple):
    """A price group's few prices of each kind, None where there is a value, or no price at all."""
    sold: Few | None
    listed: Few | None


class GroupPrices(NamedTuple):
    values: Values
    few: FewPrices

    def beside(self, own: bool) -> GroupPrices:
        """What a shop's rows show of them: all in the player's `own` shop, and in another player's only what was seen sold."""
        return self if own else GroupPrices(Values(self.values.sold, None), FewPrices(self.few.sold, None))


NO_VALUES, NONE_AT_ALL = Values(None, None), FewPrices(None, None)
NO_PRICES = GroupPrices(NO_VALUES, NONE_AT_ALL)


class Pieces(NamedTuple):
    """The pieces of an item that needs a hover, each once: those seen sold (`Store.sold`) and those for sale now, a line for each checked one (`_lines`)."""
    sold: list[dict[str, Any]]
    listed: list[dict[str, Any]]


class Checked(NamedTuple):
    """The records of an item that needs a hover, by price group. The key None has the lines that count for no price: not checked, or read and of no group."""
    groups: dict[Group | None, Pieces]  # what was sold, and what is for sale now
    history: dict[Group | None, list[dict[str, Any]]]  # its pieces for sale in every visit, the newest first


def look_back(name: str, days: int = 7) -> int:
    """For how many days an item's prices count, where the player set `days`."""
    return max(days, EQUIPMENT_DAYS) if needs_hover(name) else days


def middle(prices: Iterable[float]) -> float:
    """The median, with lowball and joke prices left out."""
    prices = list(prices)
    first = median(prices)
    return median([p for p in prices if first / JOKE <= p <= first * JOKE])


def _newest_by_shop(listings: list[dict[str, Any]], leave_out: str | None = None) -> list[dict[str, Any]]:
    """The rows for sale of each shop's newest visit that had the item, for sale or sold (listings come newest first). So a shop that has
    sold out gives none, and does not come back with what it asked before."""
    newest: dict[str, int] = {}
    for row in listings:
        if row["seller"] != leave_out:
            newest.setdefault(row["seller"], row["visit"])
    return [row for row in listings if not row["sold"] and newest.get(row["seller"]) == row["visit"]]


def _lowest_of_shops(listings: list[dict[str, Any]], leave_out: str | None) -> dict[str, float]:
    """What each shop asks for one now, at the least."""
    shops: dict[str, float] = {}
    for row in _newest_by_shop(listings, leave_out):
        shops[row["seller"]] = min(shops.get(row["seller"], row["each"]), row["each"])
    return shops


def _paid_in_shops(sold: Iterable[dict[str, Any]], leave_out: str | None) -> dict[str, float]:
    """What was paid for one in each shop: the middle of the different prices it sold at."""
    shops: dict[str, set[float]] = {}
    for one in sold:
        if one["seller"] != leave_out:
            shops.setdefault(one["seller"], set()).add(one["each"])
    return {seller: median(each) for seller, each in shops.items()}


def sold_from(listings: Iterable[dict[str, Any]], sales: Iterable[dict[str, Any]], leave_out: str | None = None) -> MarketValue | None:
    """The sold value, from the sold rows among an item's `listings` (`Store.listings`) and its noticed `sales` (`Store.sales`). Each shop has one
    price, the middle of the different prices it sold at, so that a sale seen in several visits, or both noticed and seen as a sold row, counts
    once. `leave_out` is a seller whose own prices must not make the value its rows are judged against."""
    sold = [*(row for row in listings if row["sold"]), *sales]
    shops = _paid_in_shops(sold, leave_out)
    if len(shops) < ENOUGH_SHOPS:
        return None
    return MarketValue(middle(shops.values()), f"sold in {len(shops)} shops", "sold", max(one["time"] for one in sold if one["seller"] != leave_out))


def listed_from(listings: list[dict[str, Any]], leave_out: str | None = None) -> MarketValue | None:
    """The listed value, from the rows for sale among an item's listings: the lowest price in each shop's newest visit that had the item."""
    shops = _lowest_of_shops(listings, leave_out)
    return MarketValue(middle(shops.values()), f"listed by {len(shops)} shops") if len(shops) >= ENOUGH_SHOPS else None


def values(store: Store, name: str, now: float, leave_out: str | None = None, days: int = 7, world: str | None = None) -> Values:
    """An item's two market values in a `world`, looking back `days`, from one reading of its listings and sales."""
    since = now - days * DAY
    listings = store.listings(name, since, world=world)
    return Values(sold_from(listings, store.sales(name, since, world), leave_out), listed_from(listings, leave_out))


def pieces(store: Store, name: str, since: float, listings: list[dict[str, Any]] | None = None, world: str | None = None) -> Pieces:
    """What was sold and what is for sale of an item that needs a hover, since then, for the page's tables and for every price. `listings`: the item's
    (`Store.checked_listings`), where they were read already, in the same `world`."""
    listings = store.checked_listings(name, since, world) if listings is None else listings
    return Pieces(store.sold(name, since, world), [line for listing in _newest_by_shop(listings) for line in _lines(listing)])


def by_group(name: str, found: Pieces) -> dict[Group | None, Pieces]:
    """An item's pieces by their price group, None for those that were not checked. The shop's newest visit is chosen before this: a shop that now has the item with
    other stats only gives no price for what it had before."""
    groups: dict[Group | None, Pieces] = {}
    for which, lines in zip(Pieces._fields, found):
        for line in lines:
            group = None if line["check"] is None else group_of(name, line["check"])
            getattr(groups.setdefault(group, Pieces([], [])), which).append(line)
    return groups


def of_group(found: Pieces | None, leave_out: str | None = None) -> GroupPrices:
    """The two values of a price group, each with the time of its newest price, or its few prices. `found`: the group's pieces, None where it has none."""
    if found is None:
        return NO_PRICES
    listed = listed_from(found.listed, leave_out)
    if listed is not None:
        listed = replace(listed, seen=max(line["time"] for line in found.listed if line["seller"] != leave_out))
    values = Values(sold_from((), found.sold, leave_out), listed)
    shops = _paid_in_shops(found.sold, leave_out), _lowest_of_shops(found.listed, leave_out)
    return GroupPrices(values, FewPrices(*(Few(tuple(sorted(prices.values())), what, max(line["time"] for line in lines if line["seller"] != leave_out))
                                           if prices and value is None else None for what, value, prices, lines in zip(Values._fields, values, shops, found))))


def checked(store: Store, name: str, now: float, world: str | None = None) -> Checked:
    """An item's records by price group, looking back as far as its prices count, from one reading. The page takes the item's line in the list, its details
    and all its pieces' prices from it."""
    since = now - look_back(name) * DAY
    listings = store.checked_listings(name, since, world)
    every = Pieces([], [line for listing in listings if not listing["sold"] for line in _lines(listing)])
    return Checked(by_group(name, pieces(store, name, since, listings, world)), {group: found.listed for group, found in by_group(name, every).items()})


Counted = dict[tuple[str, float], tuple[float, int]]  # by shop and price for one: when it was first seen, and how many


def _most_in_a_visit(rows: Iterable[dict[str, Any]]) -> Counted:
    """The most of these rows that one visit saw, for each shop and price."""
    visits: Counter = Counter()
    first: dict[tuple[str, float], float] = {}
    for row in rows:
        key = row["seller"], row["each"]
        visits[key, row["visit"]] += row["rows"]
        first[key] = min(row["time"], first.get(key, row["time"]))
    most: Counter = Counter()
    for (key, _), times in visits.items():
        most[key] = max(times, most[key])
    return {key: (time, most[key]) for key, time in first.items()}


def seen_sold(listings: Iterable[dict[str, Any]], sales: Iterable[dict[str, Any]]) -> Counted:
    """What LeafPeek saw sold of an item: for each shop and price the most sold rows of one visit, or the noticed sales where they are more. It counts
    what was seen, not pieces, which nothing stored tells: a noticed sale is one, however many went. The number never falls when a stack sells out."""
    found = _most_in_a_visit(row for row in listings if row["sold"])
    noticed: Counter = Counter()
    for sale in sales:
        key = sale["seller"], sale["each"]
        noticed[key] += 1
        time, times = found.get(key, (sale["time"], 0))
        found[key] = min(time, sale["time"]), max(times, noticed[key])
    return found


def seen_listed(listings: Iterable[dict[str, Any]]) -> Counted:
    """What LeafPeek saw for sale of an item, counted in the same way: a row is one, however many visits saw it."""
    return _most_in_a_visit(row for row in listings if not row["sold"])


def how_many(counted: Counted) -> int:
    return sum(times for _, times in counted.values())


def days(listings: list[dict[str, Any]], now: float) -> list[float]:
    """The middle price of each of the last 7 days that has one, oldest first, from an item's listings of that time (`Store.listings`)."""
    found: dict[int, list[float]] = {}
    for row in listings:
        if not row["sold"]:
            found.setdefault(min(6, max(0, int((now - row["time"]) // DAY))), []).append(row["each"])
    return [middle(found[day]) for day in sorted(found, reverse=True)]


def lowest_now(listings: list[dict[str, Any]]) -> float | None:
    """The lowest price for one in each shop's newest visit that had the item, or None when no shop lists it."""
    return min((row["each"] for row in _newest_by_shop(listings)), default=None)


def low(store: Store, name: str, now: float, leave_out: str | None = None, days: int = 7, world: str | None = None) -> MarketValue | None:
    """A low figure for an item whose listings mix cheap and dear ones of the same name, such as a clean piece of equipment
    beside scrolled ones (shop rows do not show stats): the lower quartile of each shop's lowest price in its newest visit
    that had the item, over `days`, with `leave_out`'s shop left out. The price at position floor((n - 1) / 4) of the n shops'
    prices, sorted from 0: the lowest for 3 or 4 shops, leaving out the single lowest from 5 shops and the lowest two from 9,
    so one misread or joke listing does not make it. No ten-times rule, which would leave the clean ones out when most are
    scrolled, and no sales (a sale of a name is as mixed as a listing). None below `ENOUGH_SHOPS` shops. It cannot tell apart
    different items of one name, so `verdict.judge` does not ask it for those. The scrolled-item price item's spec, decision 6."""
    shops = _lowest_of_shops(store.listings(name, now - days * DAY, world=world), leave_out)
    if len(shops) < ENOUGH_SHOPS:
        return None
    return MarketValue(sorted(shops.values())[(len(shops) - 1) // 4], f"lowest quarter of {len(shops)} shops")


@dataclass(frozen=True)
class OwnLast:
    """The last price the player listed an item for. `low` and `high` are None for equipment that needs a hover, since a shop's list does not show
    its stats, and for a name of equipment and of another item (Leaf): nothing says which piece a price was for."""
    low: float | None  # for one item; below `high` when the item was listed at several prices
    high: float | None
    bundle: tuple[int, int] | None  # the price and size of the bundle, when every row had the same
    time: float  # when the shop was last seen so


def may_be_equipment(name: str) -> bool:
    """Whether any of the game's items with this name is equipment. Asked of the item table: the reader gives no category for a name
    that is in two (Leaf is an Etc item and a hat)."""
    return any(item.category == "Equip" for item in items.all_named(name))


def own_last(store: Store, name: str, world: str | None = None) -> OwnLast | None:
    """The last price the player listed an item for, from the newest record of their own shop that lists it: of its rows for sale, or of
    the sold ones when all are sold. Any of the player's characters counts, and only visits marked as the own shop. None when there is
    none. It knows nothing of shops on the screen, so that it can be asked for an item seen anywhere."""
    found = store.own_listings(name, world)
    if found is None:
        return None
    seen, rows = found
    if needs_hover(name) or (may_be_equipment(name) and equipment.shared(name) == equipment.DIFFERENT):
        return OwnLast(None, None, None, seen)
    last = [row for row in rows if not row[2]] or rows
    each, bundles = [price / priced_as(item, size) for price, size, _, _, item in last], {(price, size) for price, size, *_ in last}
    return OwnLast(min(each), max(each), next(iter(bundles)) if len(bundles) == 1 else None, seen)


def money(n: float) -> str:
    """A price for one item: whole, but with up to two decimals below 100, where a bundle's price for one can be a small part."""
    if n >= 100:
        return f"{math.floor(n + 0.5):,}"
    return f"{n:.2f}".rstrip("0").rstrip(".") if n >= 0.01 else "<0.01"


def bundle_words(price: int, size: int, item: int | None = None) -> str | None:
    """A bundle's size and price, "700 for 299,999"; None for a single item. Of what is sold as a whole stack, only how many it holds: its price is told already.
    A 1 there says no number, since a sold stack often stands as one."""
    if whole_stack(item):
        return f"a stack of {size:,}" if size > 1 else "a whole stack"
    return f"{size:,} for {price:,}" if size > 1 else None


def brief(n: float) -> str:
    """A price for one item beside a row on the game: as `money` below 100,000, so that it looks the same as the price in the row, and
    from there in three figures (744K, 1.05M), as UI parts write prices."""
    return money(n) if math.floor(n + 0.5) < 100_000 else short_price(n)


class Words(NamedTuple):
    """What to say of a row's values on the game. A line takes the first of its texts that has room, the fullest first."""
    beside: tuple[str, ...] = ()  # on the row's line, or on the upper of two
    both: tuple[str, ...] = ()  # in the player's own shop, where a value is known: both, on a line below
    one: tuple[str, ...] = ()  # there too: the value that is left where both have no room
    shared: tuple[str, ...] = ()  # there too: the upper and the lower of two lines that have one value each, where the lower has no room for both


def tells_market(words: str) -> bool:
    """Whether one of the texts of `value_words` has a price besides the row's own."""
    return "sold" in words or "list" in words


def _with_age(words: str, value: MarketValue, now: float | None) -> tuple[str, ...]:
    """The words with the age of the value's newest price in whole days, when that is a day old or more, and without. No `now`: the age is not told."""
    days = int((now - value.seen) // DAY) if now is not None and value.seen is not None else 0
    return (f"{words}, {days}d ago", words) if days >= 1 else (words,)


def _few_words(few: Few) -> str:
    """ "2 shops list 320K-410K", or "1 shop sold 241K"."""
    low, high, shops = brief(few.prices[0]), brief(few.prices[-1]), len(few.prices)
    does = "sold" if few.what == "sold" else "list" if shops > 1 else "lists"
    return f"{shops} shop{'s' * (shops > 1)} {does} {low if low == high else f'{low}-{high}'}"


def average_words(value: MarketValue, now: float) -> tuple[str, ...]:
    """What an item's clean, average piece goes for, beside another piece of it, the fullest first."""
    return _with_age(f"{CLEAN_AVERAGE}: {value.what} {brief(value.price)}", value, now)


def value_words(each: float, values: Values, bundled: bool, own: bool = False, sold: bool = False, few: FewPrices = NONE_AT_ALL, now: float | None = None,
                read: bool = True) -> Words:
    """What to say of a row's recorded value and the item's market values, `UNKNOWN` for one that is not known. Another player's shop has the sold one alone
    (`GroupPrices.beside`); in the player's `own` both have a line. `bundled` says that all are for one item of a row that sells several.
    Where only one value has room, it is the sold one, which the percent compares with, or the listed one where no sold one is known.
    The recorded value gives way first, since the row itself shows its price, and then the word "market". Beside a `sold` row that word stays, since
    "sold 1,190" would read as what this row went for.
    Of a price group, `few` are the prices there are where it has no value, and `now` asks for the age of a value, which gives way before all else.
    Not `read`: the records refuse at the moment, so nothing is said of the market."""
    recorded, unit = f"{brief(each)}{' each' * bundled}", " each" * bundled
    value = values.sold or values.listed
    if value is None:
        if not read:
            return Words((recorded,))
        some = few.sold or few.listed
        return Words((f"{recorded}, market {UNKNOWN}",) if some is None else (f"{recorded}, {_few_words(some)}", _few_words(some)))
    said = f"{value.what} {brief(value.price)}"
    one = f"market {said}{unit}", recorded if sold else f"{said}{unit}"
    if not own:
        return Words((*_with_age(f"{recorded}, market {said}", value, now), *one))
    buyers, sellers = (f"{what} {brief(found.price) if found else UNKNOWN}" for what, found in zip(values._fields, values))
    old_buyers, old_sellers = (_with_age(said, found, now)[0] if found else said for said, found in ((buyers, values.sold), (sellers, values.listed)))
    aged = (f"market {old_buyers}, {old_sellers}",) if (old_buyers, old_sellers) != (buyers, sellers) else ()
    both = f"market {buyers}, {sellers}{unit}", f"{buyers}, {sellers}{unit}"
    return Words((recorded,), aged + (both[:1] if sold else both), one, (f"{recorded}, market {buyers}", f"market {sellers}{unit}"))


def own_price(last: OwnLast) -> str:
    """The last own price in figures: "1,050", or the lowest and the highest, "900-1,200"."""
    low, high = money(last.low), money(last.high)
    return low if low == high else f"{low}-{high}"


def own_words(last: OwnLast, now: float, each: bool) -> tuple[str, ...]:
    """What to say of the last own price on the game, the fullest first: with its age in whole days, when it is a day old or more, and
    without. `each` says that the price is for one item, beside a row that sells several in a bundle."""
    words, days = f"yours {own_price(last)}{' each' * each}", int((now - last.time) // DAY)
    return (f"{words}, {days}d ago", words) if days >= 1 else (words,)


def percent(each: float, market: float) -> int:
    """How far a price for one item is from a market value, in whole percent, halves rounded away from zero: 975 against
    1000 is -3. Worked out as (each - market) * 100 / market, so that 1025 against 1000 is exactly 2.5. Never -0."""
    exact = (each - market) * 100 / market
    rounded = int(math.floor(abs(exact) + 0.5))
    return -rounded if exact < 0 else rounded


def _points(points: list[tuple[float, float]], start: float, end: float) -> list[tuple[float, float]]:
    """At most MOST_POINTS: when there are more, the median of each of that many equal spans of time."""
    if len(points) <= MOST_POINTS:
        return points
    width = (end - start) / MOST_POINTS
    spans: dict[int, list[tuple[float, float]]] = {}
    for time, price in points:
        spans.setdefault(min(MOST_POINTS - 1, int((time - start) / width)), []).append((time, price))
    return [(start + (span + 0.5) * width, median(p for _, p in found)) for span, found in sorted(spans.items())]


def _lines(listing: dict[str, Any]) -> list[dict[str, Any]]:
    """A listing with a line for each of its checked pieces, and one for its other rows: alike rows can have other stats."""
    checks, others = listing["checks"], listing["alike"] - len(listing["checks"])
    return [{**listing, "check": check, "slot": slot, "rows": 1} for check, slot in checks] + [{**listing, "check": None, "slot": None, "rows": others}] * (others > 0)


def _listed_line(r: dict[str, Any], sold: MarketValue | None) -> dict[str, Any]:
    """What the page's table of who lists an item now shows of a row."""
    return {"id": r["id"], "time": r["time"], "seller": r["seller"], "title": r["title"], "map": r["map"], "channel": r["channel"], "count": r["count"],
            "per_bundle": r["per_bundle"], "each": r["each"], "was": r["was"], "own": r["own"],
            "check": r.get("check"), "slot": r.get("slot"), "rows": r["rows"],
            "vs_sold": percent(r["each"], sold.price) if sold else None}


def _cheapest_first(rows: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    return sorted(rows, key=lambda r: (r["each"], -r["time"]))


def item(store: Store, name: str, now: float, world: str | None = None) -> dict[str, Any]:
    """Everything the page shows about an item that needs no hover (else `piece`), from the last 7 days, but for the player's own last price (`own_last`)."""
    since = now - WEEK
    listings, sales = store.listings(name, since, world=world), store.sales(name, since, world)
    current = _cheapest_first(_newest_by_shop(listings))
    item_id, category = store.identity(name)
    values = NO_VALUES if needs_hover(name) else Values(sold_from(listings, sales), listed_from(listings))  # never one for all pieces of a name
    were_sold, were_listed = seen_sold(listings, sales), seen_listed(listings)
    return {
        "name": name, "id": item_id, "category": category,
        "several_items": equipment.shared(name) in (equipment.DIFFERENT, equipment.NOT_KNOWN),  # the prices can be of different items
        "summary": {"sold": values.sold, "listed": values.listed,
                    "average_sold": mean(each for _, each in were_sold) if were_sold else None, "average_listed": mean(each for _, each in were_listed) if were_listed else None,
                    "lowest_listed": min((r["each"] for r in current), default=None), "highest_listed": max((r["each"] for r in current), default=None),
                    "seen_sold": how_many(were_sold), "seen_listed": how_many(were_listed)},
        "listings": [_listed_line(r, values.sold) for r in current[:MOST_LISTINGS]],
        "history": {"listed": _points([(r["time"], r["each"]) for r in listings if not r["sold"]][::-1], since, now),
                    "sold": _points(sorted((first, each) for (_, each), (first, _) in were_sold.items()), since, now)},
    }


def piece(found: Checked, group: Group | None, now: float) -> dict[str, Any]:
    """Everything the page shows about the pieces of one price group, of an item that needs a hover: all of it from these pieces alone, but for `unchecked`, the
    item's lines that count for no price. The history is of the last 7 days, all else of as many as `found` has. No `group`: of an item of which none is known."""
    own = Pieces([], []) if group is None else found.groups.get(group, Pieces([], []))  # the lines without a group are never a piece's
    values, few = of_group(own)
    since, nobody = now - WEEK, found.groups.get(None, Pieces([], []))
    seen = [] if group is None else found.history.get(group, [])
    return {
        "summary": {"sold": values.sold, "listed": values.listed, "highest_listed": max((r["each"] for r in own.listed), default=None)},
        "few": few, "pieces": own,
        "listings": [_listed_line(r, values.sold) for r in _cheapest_first(own.listed)[:MOST_LISTINGS]],
        "sold": own.sold,
        "unchecked": _cheapest_first([*({**r, "sold": True} for r in nobody.sold), *nobody.listed]),
        "history": {"listed": _points([(r["time"], r["each"]) for r in seen if r["time"] >= since][::-1], since, now),
                    "sold": _points(sorted((r["time"], r["each"]) for r in own.sold if r["time"] >= since), since, now)},
    }
