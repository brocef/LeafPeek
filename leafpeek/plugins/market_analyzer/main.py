"""Market Analyzer: records what player-run shops offer and sell, and at what price; shows on the game, beside each row of
a shop, how far its price is from a market value, green for good deals and red for bad ones, with the price read there
and the item's market value; and on its web page (page.py) the shop open now, and each item's two market values, history and current listings.

It reads `player_shop` (the player-shop reader's value; see the work item's spec for its form), `map`, `channel` and
`server`, the world, when they are known, and `character_name_folded`, the character's name with every capital I written as a lowercase
l. A shop whose seller is the character's name (compared the same way) is the player's own: it is kept and counted like any
other, and shown as "your shop" in another colour. Beside its rows the percent is black, since cheap is good for a buyer and not for the
seller, and the player's own last price is not drawn: the open shop is itself recorded, so it would only repeat the rows. Nothing is drawn
there while the game's "To sell" dialog lies where the labels stand (`DIALOG_COVERS`). Work item:
2026-12-22-market-analyzer-in-the-player-s-own-shop-show-each-row-s-recorded-value-and-market-value-on-the-game-too.
Since the own shop stays open for long stretches, it is compared while open, part by part, whenever a row seen at the top of its list changes (`visits.Visits`).

The first label is the percent between a row's price for one item and what the item sold for (its sold value, looking back `lookback_days`, without the
shop's own sales), in the white chat box beside the row. Where too few were seen sold, `-` stands there (`prices.UNKNOWN`), never a percent of what
shops ask; it gives way to every other label. While the mouse covers
the seller's name, the shop is the open visit's (for as long as it lasts, 2 seconds after the name was last read, or until a second picture without it, and only while its
rows are ones that visit saw, since another shop may have been opened: `_seller`); while it
covers a row, the row keeps its last label as long as the list has surely not moved (`leafpeek.helpers.covered.unmoved`, the
rule the Debugger shares). On the web page covered rows stay by another rule, `leafpeek.helpers.RememberedShop`, and are marked there (work item
2026-12-23-plugins-keep-showing-what-was-read-before-while-something-covers-it-such-as-the-rows-of-an-open-shop). A row that the first rule lost takes its
labels from the second, where that is sure of it (`_from_page`). Nothing of either is ever stored. A shop whose seller does not read, and is not the open visit's, shows the rows that read now and no others, says nothing of whose it is,
and is not recorded (`_unnamed`; work item 2026-12-24-market-analyzer-a-player-s-shop-whose-seller-cannot-be-read-still-shows-its-rows). Work item:
2026-12-08-market-analyzer-overlay-beside-each-row-of-another-player-s-shop-how-far-its-price-is-from-the-market-s.

Each world has its own market, so every price is of the world that the player is on, or, while that is not known, of the open shop's or the last one (`_know_world`, `worlds`). A visit goes on when
its world becomes known. Work item:
2026-12-06-detect-the-server-and-channel-from-the-change-channel-window-and-keep-them-for-the-session.

What stands beside a row belongs to four groups that a player can hide on a display (`GROUPS`). The plugin is not told which are shown. As the labels
share their room, it works out what stands there in each of the 16 combinations, and sends each label with those it belongs to (`by_choice`). Work item:
2026-12-23-the-overlay-keeps-its-own-settings.

After the percent stand the row's recorded value and a market value, for one item (`prices.value_words`), with "market -" where none is
known. They keep clear of the verdict, but not of an open description: they stand over it, so that every row in sight has its prices. A row that is surely there and
whose item is not known has `?` in their place (`_there`, `NOT_KNOWN`). Work item:
2026-12-25-market-analyzer-the-labels-beside-a-shop-s-rows-stay-while-a-description-lies-over-them-and-an-unknown-row. The page gets the same figures for the shop open now (`_page_shop`), the
player's own too. Work item:
2026-12-21-market-analyzer-shows-each-shop-row-s-recorded-value-and-market-value-beside-its-deal-percent-on-its-web.

Every item has two market values, "sold" and "listed" (prices.py), and each is shown with its word. Another player's shop shows the sold
one alone (`GroupPrices.beside`); the player's own shows both, on a line below the row's price, or on one line where two do not both fit. Work item:
2026-12-22-market-analyzer-two-market-values-sold-and-listed-in-place-of-one.

A sold row has these values only, on the look's dark colours: the percent tells a buyer whether to buy, and the own price helps to
compare an offer, and a sold row is no offer. It is no deal, good or bad. Work item:
2026-12-22-market-analyzer-the-overlay-shows-a-sold-row-s-price-too-in-a-darker-label.

On a second line, or on the same one where the text is too large for two, stands the last price the player listed that item for in their
own shop (`prices.own_last`), with its age, on the look's colour for the player's own. Work item:
2026-12-19-market-analyzer-remember-the-last-price-the-player-listed-an-item-for-and-show-it-on-the-web-page-and-on-the.

A row of equipment that needs a hover has the values of its price group (`groups`): of the pieces with the same primary stats and enhancements left,
whose stats were read too. Until that group has a sold value, its name stands where the mark stood, in the percent's place, before the listed value or the few prices that this shop shows. Beside a piece that is not clean and
average a second line says what a clean, average one goes for. The row's check is found once for each drawing (`Checks.held`), so that name, prices and percent are always
of one group. Without a check it shows its recorded value alone. Work item:
2026-12-19-market-analyzer-record-the-price-of-a-piece-of-equipment-only-after-its-stats-and-upgrade-slots-were-read.

A row whose name the tables show to be of different items (`equipment.shared`: Leaf is an Etc item and a hat) has its recorded value alone too, since the
market values can be the other item's. While the mouse is on a scrolled piece
of equipment in another player's shop and its description is read (`descriptions`), the description is paired with the row
under the mouse (`verdict.pair`, checking both points the mouse can be on) and a verdict is drawn to the right of the description, or below it where there is no room: what
it would cost on average to buy a clean one and scroll it to the same stats (`scrolling`, `verdict`), the clean price used,
the asking price and how far it is from that cost; the panel says the same in words. Scrolls are priced by their listed values alone, since one
buys from what is for sale. Work item:
2026-12-14-market-analyzer-prices-a-scrolled-item-against-the-cost-of-scrolling-a-clean-one-in-the-overlay-and-as-a. The
prices it works from are kept for a minute at most, and until the store's next write; those of a price group until the next write of another seller's shop."""

from __future__ import annotations

import math
import sqlite3
import time
from collections.abc import Callable, Collection, Iterator, Mapping, Sequence
from dataclasses import replace
from functools import lru_cache
from itertools import product
from typing import Any

from leafpeek import look
from leafpeek.builtin import descriptions, player_shop
from leafpeek.builtin.descriptions import hovered_points
from leafpeek.helpers import RememberedRow, RememberedShop, ShopSlots, covered
from leafpeek.helpers.shop_slots import slot_of
from leafpeek.plugin import Area, Explains, Part, Plugin, Row, State, Text, Unread, When
from leafpeek.plugins.market_analyzer import checks, groups, hovers, later, prices, verdict
from leafpeek.plugins.market_analyzer.page import KEPT, Page
from leafpeek.plugins.market_analyzer.store import Store, asked
from leafpeek.plugins.market_analyzer.under_mouse import NAME_COVERED, At, Seen, UnderMouse, codes, every_code, name_covered, not_read, numbers_unread, unread_box
from leafpeek.plugins.market_analyzer.visits import Row as ShopRow
from leafpeek.plugins.market_analyzer.visits import GONE, WRITE_EVERY, Visit, Visits, compare, own, row_of, rows_of, sold_since
from leafpeek.plugins.market_analyzer.worlds import counts_for
from leafpeek.tables import equipment

GREEN = "#40ff80"
OWN = "#60c0ff"  # the player's own shop, here and on the page
GREY = "#c0c0c0"  # a shop whose seller is not known
RED = "#ff5050"  # as the host shows a plugin's problems
DEFAULTS = {"good_deal_percent": -10, "bad_deal_percent": 10, "lookback_days": 7}  # as plugin.yaml declares them
GROUPS = ("deals", "values", "own_prices", "checks")  # of what stands beside the rows, as plugin.yaml declares them
CHOICES = tuple(product((True, False), repeat=len(GROUPS)))  # which of them a display shows, in every combination
GOOD_FULL, BAD_FULL = "#008a00", "#d00000"  # 4.5:1 and 5.7:1 against white
WHITE = "#ffffff"  # the labels' backing: the shop window's chat box is this white
OWN_TEXT, OWN_BACKING = look.colour("canopy").hex, look.colour("lantern").hex  # the last own price: the look's dark text on its colour for the player's own
SOLD_TEXT, SOLD_BACKING = look.colour("vellum").hex, look.colour("bark").hex  # a sold row's values: light on dark, told apart at a glance
MARK_TEXT, MARK_UNKNOWN, MARK_WARNING = look.colour("canopy").hex, look.tone("unknown").fill.hex, look.tone("warning").fill.hex  # a mark, and its backing
TO_CHECK, NOT_READ = "hover to check", "could not read"
NO_COST = "No cost to make: not all of its details read"  # of the scrolled piece under the mouse, as long as the overlay's panel has room for
SELLER_NOT_READ = "Seller's name not read, so nothing is recorded"  # as long as the overlay's panel has room for
CHAT = 35  # interface pixels from a row's right edge to the chat box beside the list's scroll bar
LETTER, LINE = 0.6, 1.2  # a monospaced font's letter width and line height, for its size: for the verdict's lines, and LETTER for placing one line beside a row
TALL = 15 / 11  # the height of a label's box beside a row, for its size: the look's chip line (docs/look.md)
GAP = 0.6  # between two labels beside a row, for their size
BLACK, LINE_GREY = "#000000", "#606060"  # the verdict's lines on the white backing; grey for a line with no figure
DIALOG_COVERS = 3  # rows covered at once, or read with the end of their price covered, with no description read, that mean the game's "To sell" dialog: it covers four, the pointer's hand two at most
COVERED = 1.0  # seconds for which a row is covered before the page says so
NOT_KNOWN, NOT_KNOWN_AFTER = "?", 0.3  # what stands beside a row whose item is not known, and the seconds before it does: a moving mouse hides a row for a picture or two
UNREAD = prices.GroupPrices(prices.NO_VALUES, prices.NONE_AT_ALL)  # told from `NO_PRICES` by `is`: the database could not be asked
ABOVE = 13  # interface pixels from the top of an open description's box to its name, without the line naming a piece's maker, which is not read
BOX_WIDTH, BELOW = 224, 2  # an equipment description's width, and the gap between it and the verdict's lines (interface pixels)


def _known(state: State, name: str) -> Any:
    found = state.values.get(name)
    return found.value if found is not None and found.visible else None


def _player(state: State) -> str | None:
    """The character's name as last read, with I and l as one letter. It is taken while the status bar is hidden too, as the
    Debugger takes it: the name changes only with the character, and the core forgets it then (a new stint begins)."""
    found = state.values.get("character_name_folded")
    return found.value if found is not None else None


def _world(state: State, name: str = "server") -> Any:
    """The world that the player is on, or the `channel`. Both are mostly out of sight during play, so they are taken as they are: the core drops them when they can be wrong."""
    found = state.values.get(name)
    return found.value if found is not None else None


def _map(value: Mapping[str, Any] | None) -> str | None:
    return value.get("name") if isinstance(value, Mapping) else None


def deal_colour(p: int, good: int, bad: int) -> str:
    """The colour of a label reading p percent: black at 0, darker green or red near 0 and full at or beyond the threshold.
    Each channel is rounded with halves up, not with Python's round, which rounds halves to even."""
    if p == 0:
        return "#000000"
    full, t = (GOOD_FULL, 1 if good == 0 else min(1, p / good)) if p < 0 else (BAD_FULL, 1 if bad == 0 else min(1, p / bad))
    return "#" + "".join(f"{math.floor(int(full[i:i + 2], 16) * t + 0.5):02x}" for i in (1, 3, 5))


def wide(text: str, percent: bool = False) -> float:
    """At least the width of a label's box beside a row, for its size, counted from its letters, since a plugin cannot measure a text: a
    letter of a percent, or of words and prices, and the box's margins. A little more than the Mac's font needs at every text size."""
    return 0.73 * len(text) + 1.1 if percent else 0.62 * len(text) + 1.0


def _no_shop(why: str, days: int) -> dict[str, Any]:
    """What the page is told when there is no shop to show: "none in sight"."""
    return {"open": False, "why": why, "seller": None, "title": None, "own": False, "days": days, "rows": []}


def _deals(good: int, bad: int) -> str:
    return f"{good} good and {bad} bad deal{'s' * (bad != 1)}"


Edges = tuple[float, float, float, float]  # a rectangle's left, top, right and bottom, in the picture's pixels


class _Placed:
    """A description's place, as `hovered_points` reads it."""

    def __init__(self, place: Any) -> None:
        self.place = tuple(place)


def _all_covered(state: State, shop: Area, key: tuple, picture: Sequence[tuple[ShopRow | None, Any]], memory: covered.Memory | None) -> bool:
    """Whether the mouse on the first row hides the whole list, and nothing says that it moved: the hand lies on that row and an open description on those
    below. `covered.unmoved` wants a row that is read in both pictures. Here the scroll bar must say it alone, so all of it must be read in both and be the
    same."""
    if memory is None or None in key or tuple(memory.key) != key or len(memory.places) != len(picture) or any(row is not None for row, _ in picture):
        return False
    return _description_over_all(state, shop)


def _description_over_all(state: State, shop: Area) -> bool:
    """Whether an open description explains why no row reads. One that opens further down does not explain why the rows above it are unread, unless it is that much
    lower for a line naming a piece's maker, which is not read, with the mouse on the first row. Where its name does not read, `descriptions` has no value and
    `equipment_numbers` still says where it is, and where the pointer's hand is."""
    area = state.areas.get("descriptions")
    whole, numbers = (value.value if (value := state.values.get(name)) is not None and value.visible and value.value else () for name in ("descriptions", "equipment_numbers"))
    placed = [one for one in whole or numbers if isinstance(one, Mapping) and one.get("place")]
    if area is None or not placed:
        return False
    end = shop.y + (player_shop.ROW_PLACE[1] + 2 * player_shop.PITCH) * shop.scale
    if any(area.y + (one["place"][1] - ABOVE) * area.scale < end for one in placed):
        return True
    first = placed[0]  # the item under the mouse
    name, mouse = first.get("name") or "", next((one.get("mouse") for one in numbers if tuple(one["place"][:2]) == tuple(first["place"][:2])), None)
    if name and first.get("stats") is None and first.get("equipment") is None and not prices.may_be_equipment(name):
        return False
    point = hovered_points(_Placed(first["place"]))[1] if mouse is None else mouse
    return area.y + point[1] * area.scale < shop.y + (player_shop.ROW_PLACE[1] + player_shop.ROW_PLACE[3]) * shop.scale


def _there(value: Mapping[str, Any], judged: Sequence[tuple[ShopRow | None, Any]], shown: RememberedShop) -> int:
    """How many places of the list in sight surely hold a row, read or not. A covered place past the list's end looks like a covered row. But a list has no empty
    place between its rows, so all above a row that is there are there too: one that is read or remembered, here or on the page (`shown`), that is under the mouse, or that
    is in plain view and does not read. Where the list goes on below, every place is filled. While the scroll bar or the seller does not read, the page's rows can be
    those of another page or shop, and say nothing of this one."""
    if value.get("last_row_visible") is False:
        return len(judged)
    known = shown.rows if value.get("seller") and value.get("last_row_visible") is not None else ()
    in_view = [k for k, hidden in enumerate(value.get("covered") or ()) if hidden is False]
    under = [] if shown.under_mouse is None else [shown.under_mouse]
    return 1 + max([-1, *(k for k, (row, _) in enumerate(judged) if row is not None), *in_view, *under, *(k for k, one in enumerate(known) if one.entry is not None)])


def _same(a: ShopRow, b: ShopRow) -> bool:
    return (a.name, a.price, a.per_bundle, a.count, a.sold) == (b.name, b.price, b.per_bundle, b.count, b.sold)


def _covered(row: RememberedRow, now: float) -> int | None:
    """How many seconds ago a covered row was read, in steps of 10, and of a minute from the first one on, so that the page is not built anew each second.
    None while the row looks as if it were read: until it was covered for `COVERED` seconds, or the hand would change each row that it passes. A row whose
    page was left says it at once: it can have changed meanwhile."""
    if not row.remembered or (not row.left and now - row.covered_since < COVERED):
        return None
    age = max(0, int(now - row.read_at))
    return age - age % (10 if age < 60 else 60)


def _shop_visits(count: int) -> str:
    return f"{count} shop visit{'' if count == 1 else 's'}"


@lru_cache(maxsize=1024)
def conditions(shown_in: frozenset[tuple[bool, ...]], among: tuple[tuple[bool, ...], ...] = CHOICES) -> tuple[Mapping[str, bool], ...]:
    """What a `When` says to hold in exactly these choices of `among`: few conditions, of which never two hold at once. An empty one always holds."""
    if not shown_in:
        return ()
    if len(shown_in) == len(among):
        return ({},)
    best: tuple[Mapping[str, bool], ...] | None = None
    for place, group in enumerate(GROUPS):
        parts = [(on, tuple(choice for choice in among if choice[place] is on)) for on in (True, False)]
        if all(part for _, part in parts):  # not decided yet
            found = tuple({group: on, **more} for on, part in parts for more in conditions(shown_in & frozenset(part), part))
            if best is None or len(found) < len(best):
                best = found
    return best or ()


def by_choice(drawn_by: Mapping[tuple[bool, ...], Sequence[Row | Text]]) -> Iterator[Row | Text | When]:
    """What is drawn in each of `CHOICES`, as one drawing: each thing once for every condition it needs, or alone where it is always drawn."""
    found: dict[str, tuple[Row | Text, set[tuple[bool, ...]]]] = {}
    for choice, drawn in drawn_by.items():
        for one in drawn:
            found.setdefault(repr(one) if isinstance(one, Text) else repr(one.message()), (one, set()))[1].add(choice)
    for one, shown_in in sorted(found.values(), key=lambda entry: (entry[0].y, entry[0].x) if isinstance(entry[0], Text) else (0, 0)):  # as they are read
        for condition in conditions(frozenset(shown_in)):
            yield When([one], **condition) if condition else one


class Analyzer:
    def __init__(self, clock: Callable[[], float] = time.time) -> None:
        self.clock, self.store, self.visits = clock, None, Visits(known=self._worlds_of)
        self.page: Page | None = None  # the web page, once the store is open
        self.world: str | None = None  # the world whose prices are shown (`_know_world`), None while none is known
        self._waiting: list[tuple[Visit, bool]] = []  # visits still to write, oldest first, each with whether it has ended
        self._refused: tuple[float, str] | None = None  # when the database last refused a write, and why, until it takes one
        self._logged: str | None = None  # why the records could not be read, as last written to the log
        self._lost: list[Visit] = []  # visits dropped for an error of their own, and not written since
        self._taken: float | None = None  # when the shop last taken in was read, which is its picture's own time
        # the prices worked out, and the verdicts built on them, kept until the store's next write and for `KEPT` seconds at
        # most: (the store's write count, when they began to be kept, the market values, the clean prices, the verdicts, the last own prices)
        self._kept: tuple[int, float, dict, dict, dict, dict] = (-1, 0.0, {}, {}, {}, {})
        # the same for equipment that needs a hover, kept for one seller's shop: (that seller and the count of the other sellers' writes, when they began
        # to be kept, the pieces by price group, the prices of a group)
        self._kept_groups: tuple[tuple[str | None, int], float, dict, dict] = ((None, -1), 0.0, {}, {})
        # the description and the row it was paired with in the last drawing, and when the description and the shop were read in
        # the first picture that paired them so
        self._hover: tuple[tuple, tuple[float, float]] | None = None
        self._said: tuple[int, int] | None = None  # the wrong thresholds last written to the log
        self._memory: covered.Memory | None = None  # dropped whenever no shop with a known seller is in sight, so no other shop takes it
        self._not_known: dict[int, float] = {}  # the places whose row is surely there and not known, and since when
        self.slots = ShopSlots()  # which slots of the open shop are in sight, as the Debugger numbers them
        self._places = hovers.Places(self.slots)  # what was read at each place of the open shop's list, and the hovers that wait for their row
        self._list = self.slots.number  # the list that `_check` last saw
        self._followed: checks.Checks | None = None  # the checks that took in the picture before; None once the shop was out of sight
        self.shown = RememberedShop()  # the open shop's rows as the page shows them, with those that are covered now; of what is drawn on the game only the labels ask it (`_from_page`)
        self._under = UnderMouse()  # what the player is told of the item under the mouse
        self._checked: float | None = None  # when the shop last taken in by `_check` was read
        self._page = _no_shop("none in sight", DEFAULTS["lookback_days"])  # the open shop, for the page, from the last drawing
        # what the last drawing said of the item under the mouse, for the page: the verdict in words, why there is none, and what was read of it
        self._verdict_words: str | None = None
        self._not_priced: str | None = None
        self._under_lines: tuple[str, ...] = ()
        self.report: dict[str, Any] | None = None  # what a report says of the hover in the newest picture of a shop (docs/recordings.md, "Reports"); no other player's words
        self.notice = ""  # what happened to the database at start, shown on the panel
        self._placed: list[Visit] = []  # visits whose channel was read later and is not stored yet

    def open(self, store: Store, notice: str = "") -> None:
        """`notice` says what happened to the database, if anything did (`Store.opened`); it is shown on the panel. One that another program holds locked is
        waited for, at the start as later: what is seen meanwhile is written once it is free (`_take_late`)."""
        self.store, self.notice, self.page = store, notice, Page(store, self.clock)
        self.visits.told(store.stocked, self.clock())
        self._under.until = store.until
        store.clock = self.clock
        asked(store.counts, refused=None)  # reads all visits once, so that no drawing waits for that
        if notice:
            print(notice)  # to the plugin's log

    def close(self) -> None:
        if self.store is not None:
            try:
                self.store.hurry()
                self.store.ask_again()
                self._refused = None  # so that what waits is tried once more
                self._write_all([(self.visits.open, True)] if self.visits.open is not None else [])  # a shop still open is written as ended
            finally:
                if lost := len(self._lost) + self._not_saved():
                    print(f"{_shop_visits(lost)} could not be kept")  # to the plugin's log
                self.store.close()

    def _take_late(self) -> None:
        """Once a database that was locked at the start is open: what `open` takes from one that is open then."""
        if self.store.late is not None:
            self.notice, self.store.late = self.store.late, None
            self._under.until = self.store.until
            self.visits.told_late(self.store.stocked, [visit for visit, _ in self._waiting], self.clock())
            if self.notice:
                print(self.notice)  # to the plugin's log

    def _not_saved(self) -> int:
        return sum(visit.recorded for visit, _ in self._waiting)  # one being stocked has no record

    def _write_all(self, visits: list[tuple[Visit, bool]]) -> None:
        """Writes the visits, after those still waiting. When the database refuses one (it is locked or full, say), that one and all
        after it wait, and none is tried for `WRITE_EVERY` seconds. Until all are written, each try waits for a lock 1 second at most, not
        5 (`Store.hurry`), since nothing is drawn meanwhile. They are written in order, because a visit's sales are worked out from the
        same shop's visit before it. Any other error is the visit's own: it is dropped, or it would hold up the rest for good, and is
        raised once the rest are written. The own shop has no record while it is being stocked: then only
        that is kept (`Store.stocks`)."""
        for visit, finished in visits:
            if not visit.recorded and not visit.stocking:
                continue
            self._waiting = [w for w in self._waiting if w[0] is not visit] + [(visit, finished)]
            self._lost = [v for v in self._lost if v is not visit]  # tried again
        if self._refused is not None and abs(self.clock() - self._refused[0]) < WRITE_EVERY:
            return
        self._refused, taken, wrong = None, False, None
        if self._waiting:
            try:
                self.store.ready()
            except sqlite3.OperationalError as error:
                self._refused = (self.clock(), str(error))
                raise
            self._take_late()  # before the first write, which goes by what the store has
        while self._waiting:
            visit, finished = self._waiting.pop(0)
            try:
                self._write(visit, finished)
                taken = True
            except sqlite3.OperationalError as error:
                self._waiting.insert(0, (visit, finished))
                self._refused = (self.clock(), str(error))
                self.store.hurry()
                raise error from wrong
            except Exception as error:
                self._lost.append(visit)
                wrong = wrong or error
        if taken:
            self.store.unhurry()
        if wrong is not None:
            raise wrong

    def _write(self, visit, finished: bool) -> None:
        """The first part after the own shop's opening has no sales against the shop before, since it was put up anew, but only those seen in it, and is stored as finished from the start: the next visit is compared
        with it, whatever becomes of this one."""
        if visit.stocking:
            self.store.stocks(visit)
            return
        before = self.store.previous(visit)
        _, was = compare(before.rows if before is not None and visit.compared else None, visit.rows)
        self.store.write(visit, finished or visit.opened, visit.seen_sold() if visit.opened else sold_since(before, visit), was)

    def step(self, state: State) -> None:
        """Takes in the shop of a new picture, once: the host sends its state more often than pictures are taken, and the plugin
        draws again after a click or typing, and a picture seen twice would confirm its own misreading (`Visits`). A picture is
        known by the shop's own `read_at`. The state's `picture_time` can still be the last picture's beside the new one's values.
        A picture that a browser's share sends again is read again, with a new `read_at`, but is no second look (`State.looked_at`):
        it only shows that the shop is still open. What waits to be written is tried again all the same."""
        self._take_late()
        shop = state.values.get("player_shop")
        value = shop.value if shop is not None and shop.visible and isinstance(shop.value, Mapping) else None
        if value is not None and value.get("seller"):  # without one, only time passes, which ends a visit with no new picture too
            if self._taken is not None and state.looked_at("player_shop") <= self._taken <= shop.read_at:
                if shop.read_at > self._taken:
                    self.visits.still(self.clock(), shop.read_at)
                self._write_all([])
                return
            self._taken = shop.read_at
        context = {"server": _world(state), "channel": _world(state, "channel"), "map": _map(_known(state, "map")),
                   "character": _player(state)}
        picture = shop.read_at if value is not None and value.get("seller") else state.picture_time
        self._write_all(self.visits.see(value, context, self.clock(), picture))
        if self._placed and self._refused is None:  # tried again with the next picture when the database refuses it
            try:
                self.store.place(self._placed)
            except sqlite3.OperationalError as error:
                self._refused = (self.clock(), str(error))
                raise
            self._placed = []

    def moved(self, data: Mapping[str, Any]) -> None:
        """The event `whereabouts_changed`: visits from before a channel was read are on it too, if it cannot have changed since (`since`)."""
        if data["channel"] is not None and data["since"] is not None:
            self._placed += self.visits.place(data["server"], data["channel"], data["since"])

    def _worlds_of(self, seller: str) -> Collection[str]:
        return asked(self.store.worlds_of, seller, refused=())

    def _know_world(self, state: State) -> None:
        """Whose prices are shown from now on: those of the world that the player is on, or, while that is not known, of the likely one (`_likely_world`).
        While the database cannot be read, they stay what they were. All prices that are kept have the world beside them."""
        before, server = self.world, _world(state)
        self.world, self.page.assumed = (server, False) if server else asked(self._likely_world, state, refused=(before, self.page.assumed))
        self.page.world = self.world
        if None not in (before, self.world) and before != self.world:
            self._page = _no_shop("none in sight", self._page["days"])  # it has the prices of the other world

    def _likely_world(self, state: State) -> tuple[str | None, bool]:
        """The world to take while nobody knows on which the player is, and whether it is only assumed. The open shop comes first: its visit's own world, or the only one
        in which its seller was ever seen, since by the other one's prices a row that is too dear can look like a bargain. Else it is the world of the last visit that has
        one, and that is assumed. A shop stays the open one for as long as its visit lasts, so nothing changes in the pictures that do not show it."""
        shop, visit = state.values.get("player_shop"), self.visits.open
        if shop is not None and shop.visible and isinstance(shop.value, Mapping):
            seller = self._seller(shop.value)
        else:
            seller = None if visit is None else visit.seller
        if seller is not None:
            own_world = visit.server if visit is not None and visit.seller == seller else None
            if (its := counts_for(own_world, self.store.worlds_of(seller))) is not None:
                return its, False
        newest = self.store.newest_world()
        return newest, newest is not None

    def _caches(self) -> tuple[dict, dict, dict, dict]:
        """The kept market values, clean prices, verdicts and last own prices: begun again after a write to the store, or once `KEPT` seconds
        have passed, so that no price is used long after its listings left the look-back. The seconds are counted either way,
        so a clock set back begins them again too rather than keeping them until it has caught up."""
        now = self.clock()
        if self._kept[0] != self.store.changes or abs(now - self._kept[1]) >= KEPT:
            self._kept = (self.store.changes, now, {}, {}, {}, {})
        return self._kept[2:]

    def values(self, name: str, seller: str | None, days: int = 7) -> prices.Values:
        """An item's two market values for the rows of this seller's shop, looking back `days`, kept until the next write and
        for a minute at most."""
        cache = self._caches()[0]
        key = name, seller, self.world, days
        if key not in cache:
            cache[key] = prices.values(self.store, name, self.clock(), leave_out=seller, days=days, world=self.world)
        return cache[key]

    def group(self, group: groups.Group, seller: str | None, days: int = 7) -> prices.GroupPrices:
        """The prices of a price group for the rows of this seller's shop. An item's pieces are read once for all its groups, which takes long with many
        records. So they are kept for a minute at most, but over the writes of this seller's own shop, every 10 seconds while it is open: its pieces are left out here."""
        now, others = self.clock(), (seller, self.store.changes_of_others(seller))
        if self._kept_groups[0] != others or abs(now - self._kept_groups[1]) >= KEPT:
            self._kept_groups = (others, now, {}, {})
        _, _, sorted_pieces, cache = self._kept_groups
        days = prices.look_back(group.name, days)
        key, of_item = (group, self.world, days), (group.name, self.world, days)
        if key not in cache:
            if of_item not in sorted_pieces:
                found = prices.pieces(self.store, group.name, now - days * prices.DAY, world=self.world)
                sorted_pieces[of_item] = prices.by_group(group.name, found)
            cache[key] = prices.of_group(sorted_pieces[of_item].get(group), leave_out=seller)
        return cache[key]

    def low(self, name: str, seller: str | None, days: int = 7) -> prices.MarketValue | None:
        """The clean price of a piece of equipment (`prices.low`), kept as `values` are."""
        cache = self._caches()[1]
        key = name, seller, self.world, days
        if key not in cache:
            cache[key] = prices.low(self.store, name, self.clock(), leave_out=seller, days=days, world=self.world)
        return cache[key]

    def own_last(self, name: str) -> prices.OwnLast | None:
        """The last price the player listed an item for (`prices.own_last`), kept as `values` are, also when there is none."""
        cache = self._caches()[3]
        key = name, self.world
        if key not in cache:
            cache[key] = prices.own_last(self.store, name, self.world)
        return cache[key]

    def _thresholds(self, good: int, bad: int) -> tuple[int, int, bool]:
        """The thresholds to use, and whether they are the defaults because the player's are in the wrong order."""
        if good < bad:
            self._said = None
            return good, bad, False
        if self._said != (good, bad):  # once per change, not at every drawing
            self._said = (good, bad)
            print(f"good_deal_percent ({good}) must be below bad_deal_percent ({bad}); using -10 and 10")  # to the plugin's log
        return DEFAULTS["good_deal_percent"], DEFAULTS["bad_deal_percent"], True

    def problems(self, wrong: bool) -> list[str]:
        """What the player should know is wrong, for the panel and the page. `wrong`: the thresholds are in the wrong order."""
        found = [self.notice] if self.notice else []
        if self.store is not None and self.store.unread is not None:
            found.append(f"The records cannot be read at the moment ({self.store.unread}); trying again every {WRITE_EVERY:g} seconds")
        if self._refused is not None:
            found.append(f"{_shop_visits(self._not_saved())} not saved yet ({self._refused[1]}); trying again every {WRITE_EVERY:g} seconds")
        return found + ["good_deal_percent must be below bad_deal_percent; using -10 and 10"] * wrong

    def web_panel(self, settings: Mapping[str, Any]) -> list[Part]:
        """The parts of the web page (page.py). `settings` as for `rows`, which has been asked just before and has taken in the picture."""
        if self.page is None:
            return []
        given = {**DEFAULTS, **settings}
        good, bad, wrong = self._thresholds(given["good_deal_percent"], given["bad_deal_percent"])
        problems = self.problems(wrong) + ([self._not_priced] if self._not_priced else [])
        return self.page.parts(problems, good, bad, self._page, self._verdict_words, self._under_lines)

    def overview(self, settings: Mapping[str, Any]) -> list[Part]:
        """The plugin's card on the web pages' Overview (`Page.card`), of the shop that the last drawing found, with the problems that the panel says."""
        if self.page is None:
            return []
        given = {**DEFAULTS, **settings}
        good, bad, wrong = self._thresholds(given["good_deal_percent"], given["bad_deal_percent"])
        return self.page.card(self._page, self.problems(wrong), good, bad)

    def rows(self, state: State, settings: Mapping[str, Any]) -> Iterator[Row | Text | When]:
        """The panel's rows and the labels beside a shop's rows, those that a display can hide in their groups. `settings` are the plugin's (`plugin.settings`); a
        name missing from them takes its default. What is wrong is said last and stands first: the database can refuse any read of the drawing."""
        if self.store is None:
            return
        given = {**DEFAULTS, **settings}
        good, bad, wrong = self._thresholds(given["good_deal_percent"], given["bad_deal_percent"])
        try:
            self.step(state)
        except sqlite3.OperationalError as error:  # the database takes no write now. What waits is written later, and the panel says so
            if error.__cause__ is not None:
                raise  # with it a visit was dropped for an error of its own, which nothing else would tell
            print(f"a shop visit could not be saved yet: {error}")  # to the plugin's log
        counted = asked(self.store.counts, refused=None)
        self._know_world(state)
        shown = list(self._shop(state, given, good, bad))
        if self.store.unread != self._logged:
            self._logged = self.store.unread
            print("the records can be read again" if self._logged is None else f"the records cannot be read at the moment: {self._logged}")  # to the log
        # The card's title says whose line it is. At its usual width a line has room for `under_mouse.LETTERS` letters (tests/test_market_card_width.py)
        if counted is None:
            yield Row("Market Analyzer")
        else:
            visits, listings = counted[0], f"{counted[1]} listing{'s' * (counted[1] != 1)}"
            yield Row(f"Until it stops: {visits} visit{'s' * (visits != 1)}, {listings}" if self.store.until else f"{_shop_visits(visits)}, {listings} kept")
        for problem in self.problems(wrong):
            yield Row(problem, colour=RED)
        yield from shown

    def _shop(self, state: State, given: Mapping[str, Any], good: int, bad: int) -> Iterator[Row | Text | When]:
        """What the panel says of the open shop, and the labels beside its rows."""
        self.slots.follow(state)
        self.shown.follow(state)
        shop = state.values.get("player_shop")
        area = state.areas.get("player_shop")
        days = given["lookback_days"]
        self._memory, memory = None, self._memory  # kept again below only where a shop's seller is known
        self._hover, hover = None, self._hover  # kept again below only where a description is paired
        self._not_known, not_known = {}, self._not_known  # kept again below only where labels are drawn
        self._page, page = _no_shop("none in sight", days), self._page  # set again below where a shop is in sight
        self._verdict_words = self._not_priced = None  # set again by `_verdict`
        self._under_lines = ()  # and this below, where a shop with a known seller is in sight
        if shop is None or not shop.visible or not isinstance(shop.value, Mapping) or area is None:
            if page["seller"] is not None and self.visits.open is not None and state.picture_time is not None:  # out of sight for less than 2 seconds (`visits.GONE`), or in one picture
                self._page = page
            self._places.forget()
            self._followed = self.report = None
            return
        seller = self._seller(shop.value)
        if seller is None:
            self._places.forget()
            self._under.forget()
            self._followed = self.report = None
            yield from self._unnamed(state, area, shop.value, not_known, days, good, bad)
            return
        self._check(state, area, shop.value)
        if state.picture_time is None:
            self._under.pause(state.time)
        self._under_lines = self._under.lines(state.time)
        picture = [(row_of(raw), raw.get("place") if raw else None) for raw in shop.value.get("rows") or ()]
        # a covered place stands in for the row remembered there, while the list has surely not moved
        # A scroll bar unread in either picture counts as a move: its labels are drawn unmarked, so the rule must be strict on
        # what says where the list is (only shifts that compare nothing are not counted any more).
        key = (seller, *(shop.value.get(name) for name in ("first_row_visible", "last_row_visible", "scroll_position")))
        if memory is not None and self.shown.moved_from is not None:  # the item under the mouse says that the list changed there
            memory = covered.Memory(memory.key, [(None if k >= self.shown.moved_from else row, place, when) for k, (row, place, when) in enumerate(memory.places)])
        if _all_covered(state, area, key, picture, memory):
            self._memory, merged = memory, [(row, place, when, row is not None) for row, place, when in memory.places]
        else:
            self._memory, merged = covered.remember(memory, key, picture, state.time, _same, unknown_differs=True)
        judged = self._from_page(state, area, key, [(row, place) for row, place, _, _ in merged], any(row is not None for row, _ in picture))  # for the labels and their count of deals alone: the verdict goes by `merged`
        mine = own(seller, _player(state)) is True
        spots = [self.slots.spot(number) for number in range(len(judged))]
        held = [None if row is None else self._held(row, spot) for (row, _), spot in zip(judged, spots)]  # once, so that all that is said of a row is of one check
        if state.picture_time is not None:  # None: no picture of the game arrives, and the values are the last one's
            page, rows = self.shown.page, [row_of(one.entry) for one in self.shown.rows]
            places = [None if page is None else (page, k) for k in range(len(rows))]
            self._page = self._page_shop(seller, shop.value.get("title"), mine, [(row, row and self._held(row, spot), spot) for row, spot in zip(rows, places)], days,
                                         [_covered(one, state.time) for one in self.shown.rows])
        stocking = self.visits.open is not None and self.visits.open.stocking
        plain = Row("Your shop, not open yet" if stocking else "Your shop", colour=OWN) if mine else Row(f"{seller}'s shop", colour=GREEN)
        if mine and self._under_dialog(state, shop.value):
            yield plain
            return
        # The verdict uses a remembered row only when every field of the key was read in both pictures and is unchanged: the
        # rows alone can keep a wrong row when the scroll bar is unread (`covered`, "the weak case"), and a wrong row here names
        # a wrong asking price. It is worked out first, since the values keep clear of its lines, and drawn last.
        strict = memory is not None and None not in key and tuple(memory.key) == key
        rows = [row for row, _, _, _ in merged] if strict else [row for row, _ in picture]
        told = list(self._verdict(state, area, seller, rows, hover, days, good, bad)) if not mine else []  # belongs to the deals
        if (line := self._under.line(state.time)) is not None:
            yield When([Explains(Row(line, colour=GREY), self._under.tells())], checks=True)
        self._follow_not_known(state, shop.value, judged, not_known)
        yield from self._beside_rows(state, area, seller, mine, plain, judged, held, [row and self._mark(row, spot) for (row, _), spot in zip(judged, spots)], told, days, good, bad)

    def _unnamed(self, state: State, area: Area, value: Mapping[str, Any], not_known: Mapping[int, float], days: int, good: int, bad: int) -> Iterator[Row | Text | When]:
        """A shop whose seller is not known: the rows that read in this picture. None is remembered, since nothing tells for certain that the shop is still the same
        one. It can be the player's own, so nothing is said of whose it is and no deal is marked. There is no visit to keep a check: one that is open is of the shop before."""
        picture = [(row_of(raw), raw.get("place") if raw else None) for raw in value.get("rows") or ()]
        if state.picture_time is not None:
            page = self.shown.page
            self._page = self._page_shop(None, value.get("title"), False, [(row, None, None if page is None else (page, k)) for k, (row, _) in enumerate(picture)], days)
        plain = Explains(Row(SELLER_NOT_READ, colour=GREY), [("player_shop", "seller", "unread")])
        if self._under_dialog(state, value):
            yield plain
            return
        nothing = [None] * len(picture)
        self._follow_not_known(state, value, picture, not_known)
        yield from self._beside_rows(state, area, None, False, plain, picture, nothing, nothing, [], days, good, bad)

    def _from_page(self, state: State, area: Area, key: tuple, judged: Sequence[tuple[ShopRow | None, Any]], some_read: bool) -> list[tuple[ShopRow | None, Any]]:
        """The rows, and in the place of each that is not known the one that the page's memory has there. A price beside a wrong row is worse than none, so only while the
        scroll bar reads and names the page that the row was read on, by the bar too, and only while nothing says that this page, or the shop, was left since. Where no row reads now, an open description must explain it."""
        if None in key or not (some_read or _description_over_all(state, area)):
            return list(judged)
        sure = {k: one.entry for k, one in enumerate(self.shown.rows) if one.entry is not None and one.by_bar and not one.left}
        return [(row_of(sure[k]), sure[k].get("place")) if row is None and k in sure else (row, place) for k, (row, place) in enumerate(judged)]

    def _follow_not_known(self, state: State, value: Mapping[str, Any], judged: Sequence[tuple[ShopRow | None, Any]], before: Mapping[int, float]) -> None:
        """Notes since when each row that is surely there has not been known."""
        self._not_known = {k: before.get(k, state.time) for k, (row, _) in enumerate(judged[:_there(value, judged, self.shown)]) if row is None}

    @staticmethod
    def _under_dialog(state: State, value: Mapping[str, Any]) -> bool:
        """Whether the game's "To sell" dialog, which opens in the player's own shop, lies where the labels stand. A row with a short name and price is
        read though the dialog lies over the end of its price, and counts as well."""
        found = state.values.get("descriptions")
        covers = [*(value.get("covered") or ()), *(value.get("price_end_covered") or ())]  # no row is True in both
        return not (found is not None and found.visible and found.value) and covers.count(True) >= DIALOG_COVERS

    def _beside_rows(self, state: State, area: Area, seller: str | None, mine: bool, plain: Row | Explains, judged: Sequence[tuple[ShopRow | None, Any]], held: Sequence[checks.Check | None],
                     mark_of: Sequence[tuple[str, str] | None], told: Sequence[Row | Text], days: int, good: int, bad: int) -> Iterator[Row | Text | When]:
        """The labels beside the rows of the open shop, then its line on the panel, and what the verdict said (`told`). `judged` are the rows with their places, `held` and
        `mark_of` the check and the mark of each. `plain` is the shop's line without its deals: alone in the player's own shop, and where the seller is None."""
        cost = [(t.x, t.y, t.x + wide(t.text) * t.size, t.y + TALL * t.size) for t in told if isinstance(t, Text)]
        no_deals = mine or seller is None
        counts, unread = {choice: [0, 0] for choice in CHOICES}, False
        for number, (row, place) in enumerate(judged):
            if number in self._not_known and state.time - self._not_known[number] >= NOT_KNOWN_AFTER:
                x, y, width, height = player_shop.ROW_PLACE
                its_place = (x, y + number * player_shop.PITCH, width, height)
                # in place of the percent and the prices, which nearly every row has: hidden only with both
                yield from by_choice({choice: self._beside_row(its_place, None, prices.Words(), (), good, bad, area, state, cost=cost if choice[0] else (), sign=NOT_KNOWN)[1]
                                      if choice[0] or choice[1] else [] for choice in CHOICES})
            if row is None or not place:
                continue
            group = None if held[number] is None else groups.group_of(row.name, held[number])
            known, few = found = asked(self._prices, row, group, seller, days, mine, refused=UNREAD)
            unread = unread or found is UNREAD
            average = asked(self._average, group, seller, days, mine, refused=None)
            second = average is not None and not (mine and None not in known)  # in the own shop both values of its own group come before it
            percent = prices.percent(row.each, known.sold.price) if not row.sold and known.sold is not None else None
            now = None if group is None else self.clock()
            words = prices.value_words(row.each, known, row.bundle > 1, mine and not second, row.sold, few, now, found is not UNREAD)
            last = asked(self._own_words, row, refused=()) if not mine and not row.sold else ()
            mark = mark_of[number]
            names = (groups.named(group), groups.short(group)) if group is not None and known.sold is None else ()
            clean = prices.average_words(average, now) if second else ()

            def beside(deals: bool, values: bool, own_prices: bool, marks: bool) -> tuple[bool, list[Text]]:
                """Whether the row counts as a deal, if its percent says so, and its labels, while these groups are shown."""
                p, lines, said, named = percent if deals else None, cost if deals else [], mark if marks else None, names if marks else ()
                given_words = (place, p, words if values else prices.Words(), last if own_prices else (), good, bad, area, state, no_deals, row.sold,
                               said, named, clean if values else ())
                shown, drawn = self._beside_row(*given_words, cost=lines)
                too_few = seller is not None or not checks.needs_hover(row.name)  # else its price group is not known, and there is no mark to say so
                if deals and not row.sold and p is None and found is not UNREAD and not said and not named and too_few:  # a mark or a name says more than the sign for too few sales
                    _, signed = self._beside_row(*given_words, cost=lines, sign=prices.UNKNOWN)
                    drawn = signed if [d.text for d in signed[1:]] == [d.text for d in drawn] else drawn  # else the sign cost another label its place or a word
                # a deal counts too where its percent gave way to the verdict's lines
                return shown or bool(lines and p is not None and self._beside_row(*given_words)[0]), drawn

            made: dict[tuple, tuple[bool, list[Text]]] = {}  # by the groups that can make a difference to this row: most rows have no mark and no own price
            drawn_by = {}
            for choice in CHOICES:
                deals, values, own_prices, marks = choice
                key = deals and bool(cost or not row.sold), values, own_prices and bool(last), marks and bool(mark or names)
                if key not in made:
                    made[key] = beside(*key)
                counted, drawn_by[choice] = made[key]
                if counted:
                    counts[choice][0] += percent < 0 and percent <= good
                    counts[choice][1] += percent > 0 and percent >= bad
            yield from by_choice(drawn_by)
        if no_deals or unread:  # with a price that could not be read, nobody knows how many deals there are
            yield plain
        else:
            yield from by_choice({choice: [Row(f"{seller}'s shop: {_deals(good_ones, bad_ones)}", colour=GREEN) if choice[0] else plain]
                                  for choice, (good_ones, bad_ones) in counts.items()})
        if told:
            yield When(told, deals=True)

    def _check(self, state: State, area: Area, value: Mapping[str, Any]) -> None:
        """Takes in the shop and the description of a new picture, once, for the checks of the open visit. They are made and
        kept whatever the settings show."""
        looked, visit = state.looked_at("player_shop"), self.visits.open
        if visit is None or (self._checked is not None and looked <= self._checked):
            return
        followed = self._followed is visit.checks and self._checked is not None and looked - self._checked < GONE  # with no picture for longer, nobody saw what became of it
        self._checked, self._followed = looked, visit.checks
        rows = [row_of(raw) for raw in value.get("rows") or ()][:self.slots.length]  # without the empty places that a description covers
        number_of_list, self._list = self._list, self.slots.number
        lines = value.get("text_in_view") or ()  # missing from an older LeafPeek
        in_view = None if len(lines) < len(rows) else [i for i, whole in enumerate(lines[:len(rows)]) if whole]
        plain = {i for i, row in enumerate(rows) if row is None and (value.get("covered") or ())[i:i + 1] in ((False,), [False])}
        plain |= {i for i in in_view or () if rows[i] is None}
        ties = self._places.look(looked, rows, self._sight(state, area, len(rows), looked), in_view, plain)
        now = self.clock()
        slots = self.slots
        visit.checks.see(rows, slots.pages == 1, [slots.spot(i) for i in range(len(rows))], now, slots.page if slots.read else None, slots.pages,
                         slots.number, followed, visit.taken)
        self._remember(visit)
        later.follow(visit.checks, now)
        if self.slots.number != number_of_list:  # what was said is of another list, or of one that was out of sight
            self._under.forget()
        already = self._checked_already(state.time)  # before this picture's own checks are made, as for the ties
        had = [tie.fits and self._agrees(tie.numbers, tie.row, tie.spot) and not self._under.spoke_against(self._check_of(tie.row, tie.spot)) for tie in ties]
        for number, tie in enumerate(ties):
            row, numbers = tie.row, tie.numbers
            if tie.fits:
                visit.checks.add(checks.Check(row.name, row.id, row.price, row.per_bundle, numbers.stats, numbers.slots, numbers.improved,
                                              numbers.gender, numbers.type, now + number / 1000, row.sold, spot=tie.spot))  # its time names a piece: no two are the same
            else:
                visit.checks.tried(row, tie.spot)
        later.follow(visit.checks, now)  # a new check says more of the other rows too
        self._tell(state.time, list(zip(ties, had)), state.unread, already)
        self.report = self._report(looked, state)

    def _checked_already(self, now: float) -> tuple[str, At] | None:
        """Whether the row under the mouse has a check of what the description says, as far as that reads, or its piece had one in an earlier visit: the reason, and
        the row. None where that is not certain, or where a number of this hover spoke against that check, now or before. It is only told, and changes nothing (the spec of
        2026-12-25-market-analyzer-hovering-a-shop-s-piece-that-was-checked-before-says-so-on-the-overlay-and-the-page-and-asks, sections 2 and 2a)."""
        places, checked = self._places, self.visits.open.checks
        if places.shown is None:
            return None
        numbers, (_, page) = places.shown
        at, spot = places.one_row, places.unread_slot
        self._under.follow(now, *places.shown, spot if at is None else at[1])
        if (unfit := places.unfit_row) is not None:
            self._confirms(numbers, unfit[1], self._check_of(*unfit))
        if at is not None:
            if not self._confirms(numbers, at[1], self._check_of(*at)) or ((page is None or places.perhaps_turned) and not checked.one_named(numbers.may_be_called)):
                return None
            # One picture alone can show the text of the row before, so where not all reads it takes two
            return (hovers.CHECKED, at) if numbers.read or places.sure or self._under.told_of(at, now) else None
        if spot is None or not (numbers.name and numbers.read):
            return None
        row = next((row for at, _, _, row, _, _ in checked.spots() if at == spot), None)
        if row is not None:  # it read before the shop was closed and opened again, in the same visit
            return (hovers.CHECKED, (row, spot)) if self._confirms(numbers, spot, self._check_of(row, spot)) else None
        found = later.seen_then(checked, spot, lambda check: self._confirms(numbers, spot, check))
        return (hovers.CHECKED_EARLIER, (None, spot)) if found is not None else None

    def _confirms(self, numbers: hovers.Numbers, spot: checks.Spot, check: checks.Check | None) -> bool:
        """Whether nothing that the hover said so far speaks against this check of the slot. What does is remembered until the hover ends, but not where the
        description can be an old one, of another page."""
        if check is None:
            return False
        if not numbers.agree(check):
            if not self._places.perhaps_turned:
                self._under.speaks_against(numbers, spot, check)
            return False
        return not self._under.spoke_against(check)

    def _check_of(self, row: ShopRow, spot: checks.Spot | None) -> checks.Check | None:
        """The row's check. The piece can have sold since."""
        return self._held(row, spot) or self._held(replace(row, sold=True), spot)

    def _agrees(self, numbers: hovers.Numbers, row: ShopRow, spot: checks.Spot | None) -> bool:
        """Whether the row has a check, and nothing that the description says now speaks against it."""
        found = self._check_of(row, spot)
        return found is not None and numbers.agree(found)

    def _still(self) -> bool:
        """Whether the row that was said to be kept or checked still has its check."""
        if self._under.at is None:
            return False
        (numbers, _), (row, spot) = self._under.last, self._under.at
        return later.seen_then(self.visits.open.checks, spot, numbers.agree) is not None if row is None else self._agrees(numbers, row, spot)

    def _tell(self, now: float, ties: Sequence[tuple[hovers.Tie, bool]], unread: Sequence[Unread], already: tuple[str, At] | None) -> None:
        """Tells `_under` of the new picture, after its checks were made (`ties`, each with whether its row had that check before). `unread`: the
        parts of the picture that did not read. `already`: from `_checked_already`."""
        places, under = self._places, self._under
        holds = self._still()
        # The row that the last item's check was made for just now, and whether it had that check before
        made, had = next((((tie.row, tie.spot), had) for tie, had in ties if tie.fits and under.is_of(tie.numbers, tie.spot) and self._keeps(tie.numbers, tie.row, tie.spot)), (None, False))
        if places.shown is not None:
            rows, why, found, numbers = places.concerned(), places.why, places.found, places.shown[0]
            if already is not None:  # nothing is missing, whatever else could be said
                why, found = already
            elif found is not None and why not in (hovers.STATS_UNREAD, hovers.STATS_UNFIT) and self._mark(*found) is None:
                why = hovers.KEPT if self._keeps(numbers, *found) else why  # else the check is of a piece that stood there before
            elif rows and all(self._mark(*at) is None for at in rows) and (places.where is not None or any(self._keeps(numbers, *at) for at in rows)):
                why = None  # nothing is missing; while the page is not known, only where one of the checks is this item's
            if why is None and places.sure and numbers.name is None and name_covered(unread):  # what is said of the row comes first
                why = NAME_COVERED
            failing = numbers_unread(unread) if why == hovers.STATS_UNREAD else ()
            under.see(now, Seen(*places.shown, why, places.sure, found, places.waits(*places.shown), not_read(failing), codes(failing), every_code(unread),
                                None if made is None or had else (under.last[0], made)), holds)
        elif (box := unread_box(unread)) is not None:
            under.see_box(box)
        else:
            if made is None and under.why == hovers.CHECKED_EARLIER and (row := places.row_at(under.at[1])) is not None and self._agrees(under.last[0], row, under.at[1]):
                made, had = (row, under.at[1]), True  # it reads now, and is still that piece
            under.miss(now, made, under.last is not None and places.waits(*under.last), holds, had)

    def _report(self, looked: float, state: State) -> dict[str, Any] | None:
        """What a report says of the hover in the newest picture, read at `looked`: the code of the reason, also where the player is told none, and what it rests on. None without
        a description. The host takes only the fields and codes that it knows (`SAID` and `REASONS` in leafpeek/host/readings_file.py)."""
        seen, under = self._places.seen, self._under
        if seen is None:
            box = unread_box(state.unread)
            return None if box is None else {"at": looked, "reason": box}
        reason = under.why or self._places.untold or ("needs_no_check" if not self._places.shown[0].needs_check else "row_has_its_check")
        return {"at": looked, "reason": reason, **seen}

    def _keeps(self, numbers: hovers.Numbers, row: ShopRow, spot: checks.Spot | None) -> bool:
        """Whether the row's check has all the numbers of the description, which must all have read."""
        return numbers.read and self._agrees(numbers, row, spot)

    def _remember(self, visit: Visit) -> None:
        """Asks the store what the shop's earlier visits saw: once, and again when the title or the map reads otherwise, or when the world becomes known, which can
        say that some of them were another shop's; until that is answered they stay. Not while a visit that has ended
        waits to be written, since it can be one of them and speak against a check. While the database cannot be read, the rows ask for a hover."""
        shop = visit.title, visit.map, visit.server
        if not visit.title or visit.checks.earlier_of == shop:
            return
        if visit.checks.earlier_of is None or visit.checks.earlier_of[:2] != shop[:2]:
            visit.checks.earlier, visit.checks.earlier_of, visit.checks.asked = [], None, None  # those of another shop, if there were any
        if any(finished for _, finished in self._waiting):
            return
        earlier = asked(self.store.earlier, visit, refused=None)
        if earlier is not None:
            visit.checks.earlier, visit.checks.earlier_of, visit.checks.asked = earlier, shop, None

    @staticmethod
    def _sight(state: State, area: Area, rows: int, looked: float) -> hovers.Sight | str | None:
        """The hovered item's description in the picture the shop was read in; None when none is open, or `hovers.NOT_SEEN`."""
        found, box = state.values.get("equipment_numbers"), state.areas.get("descriptions")
        if found is None or (not found.visible and box is None):
            return None
        if not found.visible or box is None or state.looked_at("equipment_numbers") < looked:  # not read, or not looked at in this picture
            return hovers.NOT_SEEN
        if not found.value:
            return None
        hovered = found.value[0]
        left, top = box.x / box.scale, box.y / box.scale
        x, y, width, height = player_shop.ROW_PLACE
        mouse = hovered.get("mouse")  # missing from an older LeafPeek
        points = hovered_points(_Placed(hovered["place"])) if mouse is None else (mouse,)
        return hovers.Sight(tuple((left + px, top + py) for px, py in points), top + hovered["place"][1] - ABOVE,
                            tuple((area.x / area.scale + x, area.y / area.scale + y + k * player_shop.PITCH, width, height) for k in range(rows)),
                            hovers.Numbers.of(hovered), bool(hovered.get("at_edge", True)), mouse is not None, (left + hovered["place"][0], top + hovered["place"][1]))

    def _mark(self, row: ShopRow, spot: checks.Spot | None) -> tuple[str, str] | None:
        """What a row says of its check, and the backing; None when it is checked or needs none."""
        if self.visits.open is None or not checks.needs_hover(row.name):
            return None
        found = self.visits.open.checks.state(row, spot)
        return (NOT_READ, MARK_WARNING) if found is None else None if found else (TO_CHECK, MARK_UNKNOWN)

    def _held(self, row: ShopRow, spot: checks.Spot | None) -> checks.Check | None:
        """What was read of the piece in this slot, by a hover now or in an earlier visit; None where it counts as not checked."""
        return None if self.visits.open is None or not checks.needs_hover(row.name) else self.visits.open.checks.held(row, spot)

    def _verdict(self, state: State, area: Area, seller: str, rows: list[ShopRow | None], hover: tuple | None, days: int, good: int,
                 bad: int) -> Iterator[Row | Text]:
        """The verdict on the scrolled item under the mouse, beside its description, and its row on the panel; nothing when no
        description is read, it is not equipment, the box is at the picture's edge, or it cannot be paired with one row. It
        is drawn only once two pictures in a row paired the same description with the same row (`hover`); one picture is usually
        drawn more than once, so a picture is known by when its description and its shop were read, and both must be new."""
        found = state.values.get("descriptions")
        box_area = state.areas.get("descriptions")
        hovered = found.value[0] if found is not None and found.visible and found.value and isinstance(found.value[0], Mapping) else None
        if hovered is None or box_area is None or not hovered.get("place"):
            return
        name, kit = hovered.get("name") or "", hovered.get("equipment")
        if hovered.get("at_edge", True):
            return
        if kit is None and not (equipment.of(name) and hovered.get("improved")):  # a clean piece has no cost to make in any case
            return
        place = hovered["place"]
        points = [(box_area.x / box_area.scale + x, box_area.y / box_area.scale + y) for x, y in hovered_points(_Placed(place))]
        places = []
        for k in range(len(rows)):
            x, y, w, h = player_shop.ROW_PLACE
            row = rows[k]
            here = (area.x / area.scale + x, area.y / area.scale + y + k * player_shop.PITCH, w, h)
            places.append(verdict.Place(*here) if row is None else
                          verdict.Place(*here, row.name, row.each, row.sold, row.category == "Equip"))
        paired = verdict.pair(points, places, name)
        if kit is None:
            numbers = state.values.get("equipment_numbers")
            read = any(isinstance(one, Mapping) and one.get("stats") is not None and list(one["place"][:2]) == list(place[:2])
                       for one in (numbers.value or () if numbers is not None and numbers.visible else ()))
            if paired is not None and read:  # where the numbers did not read, `_under` says so for a piece whose stats count
                self._not_priced = f"Can't price {name}: its description was not read in full"
                yield Row(NO_COST, colour=GREY)
            return
        stats = tuple((s["name"], s["total"], s["added"]) for s in kit.get("stats") or ())
        described = (name, hovered.get("improved") or 0, hovered.get("gender"), kit.get("type"), stats, kit.get("enhancements"))
        now = (described, tuple(place), None if paired is None else (paired.y, paired.name, paired.price))
        first = hover[1] if hover is not None and hover[0] == now else (found.read_at, state.values["player_shop"].read_at)
        self._hover = (now, first)
        looked = (state.looked_at("descriptions"), state.looked_at("player_shop"))
        if paired is None or looked[0] <= first[0] or looked[1] <= first[1]:  # the description follows the mouse one picture late
            return
        verdicts = self._caches()[2]
        wanted = (described, paired.price, seller, self.world, days, good, bad)
        if wanted not in verdicts:
            judged = asked(verdict.judge, name, described[2], described[3], described[1], stats, described[5] or 0, paired.price,
                           lambda n: self.values(n, seller, days).listed, lambda n: self.low(n, seller, days), good, bad, refused=None)
            if judged is None:  # the prices it needs cannot be read now
                return
            verdicts[wanted] = judged
        judged = verdicts[wanted]
        self._verdict_words = verdict.sentence(name, described[1], judged)
        if self._verdict_words is not None:
            yield Row(self._verdict_words)
        size = 10 * box_area.scale * state.text_size
        lines = verdict.lines(judged, max(1, math.floor(BOX_WIDTH / (LETTER * 10 * state.text_size))))
        left = box_area.x + (place[0] + descriptions.NARROWEST + BELOW) * box_area.scale
        top = box_area.y + place[1] * box_area.scale
        if len(found.value) > 1 or left + max(map(len, lines), default=0) * LETTER * size > box_area.x + box_area.width:
            left = box_area.x + place[0] * box_area.scale  # the worn item's box stands there, or the picture may end: below the box
            top += (place[3] + BELOW) * box_area.scale
        if not lines or top + len(lines) * LINE * size > box_area.y + box_area.height:
            return  # past the area's bottom, where the picture may end: the panel alone says it
        colour = LINE_GREY if not isinstance(judged, verdict.Priced) else None
        for i, line in enumerate(lines):
            shade = colour or (deal_colour(judged.percent, good, bad) if i > 0 and judged.judgement == "more" else BLACK)
            yield Text(left, top + i * LINE * size, line, shade, size, background=WHITE)

    def _seller(self, value: Mapping[str, Any]) -> str | None:
        """The shop's seller: the one read now, or while it is covered, the open visit's, as long as the visit lasts (2
        seconds after the seller was last read) and the picture shows the same shop, not another one opened meanwhile. The title,
        when read, must be the visit's, and one of the rows read must be one the visit saw. Two shops can have the same title, but
        of 54 shops opened one after another none showed a row of the one before. With no row read, the title must be read. `step`
        has brought the visit up to date. None when not known."""
        if seller := value.get("seller"):
            return seller
        visit, title, rows = self.visits.open, value.get("title"), rows_of(value)
        if visit is None or (title and title != visit.title):
            return None
        same = any(row in visit.rows or row in visit.last for row in rows) if rows else bool(title)
        return visit.seller if same else None

    def _page_shop(self, seller: str | None, title: str | None, mine: bool, rows: list[tuple[ShopRow | None, checks.Check | None, checks.Spot | None]],
                   days: int, covered: Sequence[int | None] = ()) -> dict[str, Any]:
        """The open shop for the page, with the same prices as on the game. A row of which nothing is known is None; the others are the row, its item's or its price group's
        values, `sold`, with which its price is compared, and `listed` (None in another player's shop), the `few` prices of a group without one, and `why` there is none: "several" items have its name, it was not checked ("check"), what was read fits no piece of its
        name ("unfit"), no other piece like it was checked ("alone"), there are too "few" prices, or the records are "unread": the database refuses at the moment. A row that needs a hover has its `check` too, None while it has none. `slot` is its number in the shop, None while that is
        not certain, `page` where the list stands (`ShopSlots.page`), and `place` which row in sight it is, from 1. `rows` come with their checks and slots, all by the page of
        `RememberedShop`, those covered now too, so that a row that reads again has the check it had. `covered`: what `_covered` says of each.
        `list` is the number of the list in sight (`ShopSlots.number`). Without a `seller` the shop says `why` nothing of it is recorded, and equipment that needs a hover has no check, since none is "kept"."""
        shown: list[dict[str, Any] | None] = []
        for place, (row, check, spot) in enumerate(rows, 1):
            if row is None:
                shown.append(None)
                continue
            hover, group = checks.needs_hover(row.name), None if check is None else groups.group_of(row.name, check)
            known, few = found = asked(self._prices, row, group, seller, days, mine, refused=UNREAD)
            why = "unread" if found is UNREAD else ("kept" if seller is None else "check" if check is None else "unfit" if group is None else "alone") if hover else "several" if equipment.shared(row.name) == equipment.DIFFERENT else "few"
            slot = slot_of(spot, self.shown.pages)
            shown.append({"row": row, "covered": covered[place - 1] if covered else None, "sold": known.sold, "listed": known.listed, "few": few, "why": why,
                          "slot": slot[0] if slot is not None and slot[1] else None, "page": spot and spot[0], "place": place, **({"check": check} if hover and seller is not None else {})})
        title = title or (self.visits.open.title if self.visits.open is not None and seller is not None else "")
        return {"open": True, "why": "seller not read" if seller is None else None, "seller": seller, "title": title, "own": mine, "days": days, "rows": shown,
                "list": self.slots.number}

    def _prices(self, row: ShopRow, group: groups.Group | None, seller: str | None, days: int, mine: bool) -> prices.GroupPrices:
        """What a row shows of its item's prices (`GroupPrices.beside`). For equipment that needs a hover, those of its piece's `group`, and none while that is
        not known; for any other item, cosmetic pieces too, its market values. None for a name of different items, since they can be the other item's.
        Refused too while the shop's earlier visits cannot be read, since they can have the piece's check."""
        if checks.needs_hover(row.name):
            if group is None and seller is not None and self.store.unread is not None and self.visits.open is not None and self.visits.open.checks.earlier_of is None:
                raise sqlite3.OperationalError(self.store.unread)
            return prices.NO_PRICES if group is None else self.group(group, seller, days).beside(mine)
        if equipment.shared(row.name) == equipment.DIFFERENT:
            return prices.NO_PRICES
        return prices.GroupPrices(self.values(row.name, seller, days), prices.NONE_AT_ALL).beside(mine)

    def _average(self, group: groups.Group | None, seller: str | None, days: int, mine: bool) -> prices.MarketValue | None:
        """The value of the item's clean, average piece, for a row whose piece is another: the sold one, or in the player's own shop the listed one where no sold one
        is known."""
        average = None if group is None else groups.average(group.name, group.kind)
        if average in (None, group):
            return None
        sold, listed = self.group(average, seller, days).beside(mine).values
        return sold or listed

    def _own_words(self, row: ShopRow) -> tuple[str, ...]:
        """The last price the player listed the row's item for, the fullest words first. None for equipment that needs a hover, and for a name of
        different items, which may not be the player's."""
        if checks.needs_hover(row.name) or equipment.shared(row.name) == equipment.DIFFERENT:
            return ()
        last = self.own_last(row.name)
        return () if last is None or last.low is None else prices.own_words(last, self.clock(), row.bundle > 1)

    @staticmethod
    def _beside_row(place: Any, percent: int | None, values: prices.Words, own: tuple[str, ...], good: int, bad: int, area: Area,
                    state: State, mine: bool = False, sold: bool = False,
                    mark: tuple[str, str] | None = None, names: tuple[str, ...] = (), second: tuple[str, ...] = (), cost: Sequence[Edges] = (),
                    sign: str = "") -> tuple[bool, list[Text]]:
        """The labels beside a row, in the chat box and level with the row, and whether the percent is among them. The percent and the
        row's values stand on one line and the own price on a second below it, while two lines fit the row's height; otherwise all are
        on one line. `values` and `own` are the words to choose from, the fullest first: each takes the first that fits inside the
        window's area and lies on none of the verdict's lines (`cost`), or is left out. They may lie on an open description. The percent gives way only to
        those lines and to both market values. On one line the own price is left out too where a known market value finds no room.
        In the player's own shop, and in one that can be it (`mine`), the percent is black, since cheap is good for a buyer and not for the seller, and both market values, where given, stand
        on the second line, or one on each. Where the two lines do not both fit, there is one, with both values as long as they have room, if need be
        without the percent.
        A `sold` row's values are light on dark; the caller gives it no percent and no own price.
        `mark`, a text and its backing, stands first: equipment that was not checked, which alone has one, has no percent.
        `names` are what to call a checked piece's price group, the fullest first, while that has no sold value; they stand where the mark stood, also above the own shop's two
        market values. `second` is what a clean, average piece goes for: it has a line of its own below, or none. Where room is short the row's own price gives way, then the
        longer name, the name, and last the group's prices; where even these have none, the name stands alone if it fits.
        `sign` stands in the percent's place, in the plain colours: the one for too few sales, or `NOT_KNOWN`, alone, for a row whose item is not known."""
        x, y, width, height = place
        size = 10 * area.scale * state.text_size
        left, middle = area.x + (x + width + CHAT) * area.scale, area.y + (y + height / 2) * area.scale

        def on_verdict(top: float, at: float, right: float) -> bool:
            return any(at < box[2] and right > box[0] and top < box[3] and top + TALL * size > box[1] for box in cost)

        def line(top: float, *labels: tuple[tuple[str, ...], str, str]) -> list[Text]:
            drawn, at = [], left
            if top + TALL * size > area.y + area.height:
                return drawn
            for words, colour, backing in labels:
                for text in words:
                    right = at + wide(text, words is deal) * size
                    if right <= area.x + area.width and not on_verdict(top, at, right):
                        drawn.append(Text(at, top, text, colour, size, background=backing))
                        at = right + GAP * size
                        break
            return drawn

        deal = (sign,) if sign else () if percent is None else (f"{percent:+d}%" if percent else "0%",)
        market = deal, BLACK if mine else deal_colour(percent or 0, good, bad), WHITE
        first = (mark[0],) if mark else (), SOLD_TEXT if sold else MARK_TEXT, SOLD_BACKING if sold else mark[1] if mark else WHITE
        look_of_values = SOLD_TEXT if sold else BLACK, SOLD_BACKING if sold else WHITE
        both, last = (values.beside, *look_of_values), (own, OWN_TEXT, OWN_BACKING)
        drawn: list[Text] = []
        two = 2 * TALL * size <= height * area.scale + 1e-6  # a hair more, for the rounding of the sizes
        if values.both and not names:  # such a row has no mark: no name has both a mark and a market value
            for above, below in ((values.beside, values.both), (values.shared[:1], values.shared[1:])) if two else ():
                upper, lower = line(middle - TALL * size, market, (above, *look_of_values)), line(middle, (below, *look_of_values))
                if len(upper) == bool(deal) + 1 and lower:
                    return bool(deal), upper + lower
            at, every = middle - LETTER * size, (values.both, *look_of_values)
            for wanted in ((market, every), (every,)) if deal else ((every,),):
                if len(drawn := line(at, *wanted)) == len(wanted):
                    return len(wanted) == 2, drawn
            drawn = line(at, market, (values.one, *look_of_values))
            return bool(deal and drawn and drawn[0].text == deal[0]), drawn
        if names or second:
            def ways(texts: tuple[str, ...]) -> list[list]:
                """The labels of a line with one of these texts, the best first: the fullest text that tells of the market with each name, then the next, then
                without a name. A text that says only what the row shows itself comes after those, and after the names alone."""
                telling = [text for text in texts if prices.tells_market(text)]
                bare = [text for text in texts if text not in telling]
                found = [(name, text) for text in telling for name in names] + [(text,) for text in telling]
                found += [(name, text) for text in bare for name in names] + [(name,) for name in names] + [(text,) for text in bare]
                return [[market] * bool(deal) + [((text,), *look_of_values) for text in one] for one in found]

            def fullest(top: float, choices: list[list]) -> list[Text]:
                return next((drawn for labels in choices if len(drawn := line(top, *labels)) == len(labels)), [])

            for below in (values.both, values.shared[1:], second) if two else ():  # both market values, or the one that is known; `second` never comes with them
                upper, lower = fullest(middle - TALL * size, ways(values.beside)), line(middle, (below, *look_of_values))
                if upper and lower:  # never the percent alone above, since it is not from the value below
                    return bool(deal), upper + lower
            drawn = fullest(middle - LETTER * size, [*ways(values.both + values.one or values.beside), [market] * bool(deal)])
            return bool(deal and drawn), drawn
        if own and (deal or values.beside) and two:
            upper, lower = line(middle - TALL * size, market, both), line(middle, last)
            drawn = upper + lower if upper and lower else []
        if not drawn:
            # with no market value, the values say only what the row shows itself, so the own price goes before them
            drawn = line(middle - LETTER * size, market, first, *((last, both) if len(values.beside) == 1 else (both, last)))
            if len(values.beside) > 1 and not any(d.text in values.beside for d in drawn):
                drawn = [d for d in drawn if d.text not in own]
        return bool(deal and drawn and drawn[0].text == deal[0]), drawn


plugin, analyzer = Plugin(), Analyzer()
plugin.on_start(lambda: analyzer.open(*Store.opened(plugin.data_folder / "scans.sqlite3")))
plugin.on_end(analyzer.close)
plugin.on("whereabouts_changed")(lambda event: analyzer.moved(event.data))
plugin.data(lambda: None if analyzer.report is None else {"report": analyzer.report})  # of the drawing before: a report says how old it is
plugin.draw(lambda state: list(analyzer.rows(state, plugin.settings)))  # read at each drawing, so a change applies at the next
plugin.web_panel(lambda state: analyzer.web_panel(plugin.settings))
plugin.overview(lambda state: analyzer.overview(plugin.settings))

if __name__ == "__main__":
    plugin.run()
