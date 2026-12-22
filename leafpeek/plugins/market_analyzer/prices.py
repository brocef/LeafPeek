"""An item's usual price and the rest of what the Market Analyzer's page shows about it.

The usual price follows cozy.markets: once an item has sold 10 or more times, the middle (median) of what it sold for,
over the last day, 3 days or week, whichever is shortest and holds 10 sales; before that, the median of what it is
listed for, taking each shop's newest listing, from 3 or more shops. Lowball and joke prices are left out. The player's own
shop's listings and sales count like any other's (they are real); only a shop's own listings and sales are left out of the
price its rows are judged against on the game, which can also look back another number of days than the page's week.

The last own price (`own_last`) is what the player last asked for an item in their own shop, however long ago."""

from __future__ import annotations

import math
from collections.abc import Iterable
from dataclasses import dataclass
from statistics import mean, median
from typing import Any

from leafpeek.host.ui_parts import short_price
from leafpeek.plugins.market_analyzer.store import Store
from leafpeek.tables import equipment, items, straight

DAY = 86_400.0
WEEK = 7 * DAY
ENOUGH_SALES = 10
ENOUGH_SHOPS = 3
JOKE = 10  # a price below a tenth, or above ten times, the first median is left out
MOST_POINTS = 150  # of each of listed and sold in the price history
MOST_LISTINGS = 30
MOST_MATCHES = 20


@dataclass(frozen=True)
class Usual:
    price: float
    how: str  # how it was found, for the page


def middle(prices: Iterable[float]) -> float:
    """The median, with lowball and joke prices left out."""
    prices = list(prices)
    first = median(prices)
    return median([p for p in prices if first / JOKE <= p <= first * JOKE])


def _newest_by_shop(listings: list[dict[str, Any]], leave_out: str | None = None) -> list[dict[str, Any]]:
    """The unsold listings of each shop's newest visit that had the item (listings come newest first)."""
    newest: dict[str, int] = {}
    for row in listings:
        if not row["sold"] and row["seller"] != leave_out:
            newest.setdefault(row["seller"], row["visit"])
    return [row for row in listings if not row["sold"] and newest.get(row["seller"]) == row["visit"]]


def usual(store: Store, name: str, now: float, leave_out: str | None = None, days: int = 7) -> Usual | None:
    """`leave_out` is a seller whose own listings and sales must not make the price its rows are judged against. `days` is
    how far back it looks; sales are tried over 1, 3 and 7 days when shorter than that, and then over all of it."""
    sales = [s for s in store.sales(name, now - days * DAY) if leave_out is None or s["seller"] != leave_out]
    if len(sales) >= ENOUGH_SALES:
        for window in [d for d in (1, 3, 7) if d < days] + [days]:
            recent = [s["each"] for s in sales if s["time"] >= now - window * DAY]
            if len(recent) >= ENOUGH_SALES:
                return Usual(middle(recent), f"sold, last {window} day{'s' * (window > 1)}")
    shops: dict[str, float] = {}
    for row in _newest_by_shop(store.listings(name, now - days * DAY), leave_out):
        shops[row["seller"]] = min(shops.get(row["seller"], row["each"]), row["each"])
    if len(shops) >= ENOUGH_SHOPS:
        return Usual(middle(shops.values()), f"listed by {len(shops)} shops")
    return None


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


def low(store: Store, name: str, now: float, leave_out: str | None = None, days: int = 7) -> Usual | None:
    """A low figure for an item whose listings mix cheap and dear ones of the same name, such as a clean piece of equipment
    beside scrolled ones (shop rows do not show stats): the lower quartile of each shop's lowest price in its newest visit
    that had the item, over `days`, with `leave_out`'s shop left out. The price at position floor((n - 1) / 4) of the n shops'
    prices, sorted from 0: the lowest for 3 or 4 shops, leaving out the single lowest from 5 shops and the lowest two from 9,
    so one misread or joke listing does not make it. No ten-times rule, which would leave the clean ones out when most are
    scrolled, and no sales (a sale of a name is as mixed as a listing). None below `ENOUGH_SHOPS` shops. It cannot tell apart
    different items of one name, so `verdict.judge` does not ask it for those. The scrolled-item price item's spec, decision 6."""
    shops: dict[str, float] = {}
    for row in _newest_by_shop(store.listings(name, now - days * DAY), leave_out):
        shops[row["seller"]] = min(shops.get(row["seller"], row["each"]), row["each"])
    if len(shops) < ENOUGH_SHOPS:
        return None
    return Usual(sorted(shops.values())[(len(shops) - 1) // 4], f"lowest quarter of {len(shops)} shops")


@dataclass(frozen=True)
class OwnLast:
    """The last price the player listed an item for. `low` and `high` are None for what may be equipment: a shop's list does not show
    its stats, so nothing says which piece a price was for."""
    low: float | None  # for one item; below `high` when the item was listed at several prices
    high: float | None
    bundle: tuple[int, int] | None  # the price and size of the bundle, when every row had the same
    time: float  # when the shop was last seen so


def may_be_equipment(name: str) -> bool:
    """Whether any of the game's items with this name is equipment. Asked of the item table: the reader gives no category for a name
    that is in two (Leaf is an Etc item and a hat)."""
    return any(item.category == "Equip" for item in items.all_named(name))


def own_last(store: Store, name: str) -> OwnLast | None:
    """The last price the player listed an item for, from the newest record of their own shop that lists it: of its rows for sale, or of
    the sold ones when all are sold. Any of the player's characters counts, and only visits marked as the own shop. None when there is
    none. It knows nothing of shops on the screen, so that it can be asked for an item seen anywhere."""
    found = store.own_listings(name)
    if found is None:
        return None
    seen, rows = found
    if may_be_equipment(name) or any(category == "Equip" for *_, category in rows):
        return OwnLast(None, None, None, seen)
    bundles = {(price, size) for price, size, sold, _ in rows if not sold} or {(price, size) for price, size, _, _ in rows}
    each = [price / size for price, size in bundles]
    return OwnLast(min(each), max(each), next(iter(bundles)) if len(bundles) == 1 else None, seen)


def money(n: float) -> str:
    """A price for one item: whole, but with up to two decimals below 100, where a bundle's price for one can be a small part."""
    if n >= 100:
        return f"{math.floor(n + 0.5):,}"
    return f"{n:.2f}".rstrip("0").rstrip(".") if n >= 0.01 else "<0.01"


def bundle_words(price: int, size: int) -> str | None:
    """A bundle's size and price, "700 for 299,999"; None for a single item."""
    return f"{size:,} for {price:,}" if size > 1 else None


def brief(n: float) -> str:
    """A price for one item beside a row on the game: as `money` below 100,000, so that it looks the same as the price in the row, and
    from there in three figures (744K, 1.05M), as UI parts write prices."""
    return money(n) if math.floor(n + 0.5) < 100_000 else short_price(n)


def value_words(each: float, market: float | None, bundled: bool) -> tuple[str, ...]:
    """What to say of a row's recorded value and its market value (None when not known) on the game, the fullest first: both, then the
    market value alone, since the row itself shows its price. `bundled` says that both are for one item of a row that sells several."""
    recorded = f"{brief(each)}{' each' * bundled}"
    if market is None:
        return (f"{recorded}, market ?",)
    return f"{recorded}, market {brief(market)}", f"market {brief(market)}{' each' * bundled}"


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
    """How far a price for one item is from the market price, in whole percent, halves rounded away from zero: 975 against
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


def _own_on_page(last: OwnLast | None) -> dict[str, Any]:
    """The last own price as the page shows it, with `why` there is none: "not seen" or "equipment"."""
    if last is None or last.low is None:
        return {"price": None, "several": False, "bundle": None, "time": last and last.time, "why": "equipment" if last else "not seen"}
    bundle = bundle_words(*last.bundle) if last.bundle else None
    return {"price": own_price(last), "several": money(last.low) != money(last.high), "bundle": bundle, "time": last.time, "why": None}


def item(store: Store, name: str, now: float) -> dict[str, Any]:
    """Everything the page shows about an item, from the last 7 days, and the player's own last price, however old."""
    since = now - WEEK
    listings, sales, found = store.listings(name, since), store.sales(name, since), usual(store, name, now)
    current = sorted(_newest_by_shop(listings), key=lambda r: (r["each"], -r["time"]))
    unsold = [r["each"] for r in listings if not r["sold"]]
    item_id, category = store.identity(name)
    return {
        "name": name, "id": item_id, "category": category,
        "several_items": equipment.shared(name) in (equipment.DIFFERENT, equipment.NOT_KNOWN),  # the prices can be of different items
        "own_last": _own_on_page(own_last(store, name)),
        "summary": {"usual": found.price if found else None, "usual_how": found.how if found else "too few scans",
                    "average_listed": mean(unsold) if unsold else None,
                    "average_sold": sum(s["each"] * s["items"] for s in sales) / sum(s["items"] for s in sales) if sales else None,
                    "lowest_listed": min((r["each"] for r in current), default=None), "highest_listed": max((r["each"] for r in current), default=None),
                    "listings": sum(r["rows"] for r in listings), "sold": sum(s["items"] for s in sales)},
        "listings": [{"time": r["time"], "seller": r["seller"], "title": r["title"], "map": r["map"], "channel": r["channel"], "count": r["count"],
                      "per_bundle": r["per_bundle"], "each": r["each"], "was": r["was"], "own": r["own"],
                      "vs_usual": round((r["each"] / found.price - 1) * 100) if found else None} for r in current[:MOST_LISTINGS]],
        "history": {"listed": _points([(r["time"], r["each"]) for r in listings if not r["sold"]][::-1], since, now),
                    "sold": _points([(s["time"], s["each"]) for s in sales], since, now)},
    }


def search(store: Store, asked: str, now: float) -> dict[str, Any]:
    """The item with this name (any case, and either apostrophe), or the scanned names that contain it."""
    asked = asked.strip()
    wanted, names = straight(asked).lower(), store.names()
    exact = next((n for n in names if straight(n).lower() == wanted), None)
    if exact is not None:
        return {"asked": asked, "item": item(store, exact, now), "matches": []}
    return {"asked": asked, "item": None, "matches": [n for n in names if wanted in straight(n).lower()][:MOST_MATCHES] if asked else []}


def stream(store: Store, newest: int = 30) -> list[dict[str, Any]]:
    return [{k: row[k] for k in ("time", "name", "each", "count", "per_bundle", "sold", "seller", "title", "map", "channel", "own")}
            for row in store.listings(newest=newest)]
