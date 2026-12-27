"""A shop a player runs, as a visitor or its owner sees it: its title, the seller's name and the visible rows (measured on the owner's
captures capture-20261208-123000 to -123018, Free Market <1>).

The window is found by its coin beside the mesos alone. The player's own shop has the same window and is read the same way
(the owner decided on 2026-12-08 that it is analysed too; the Market Analyzer marks it by the seller's name). A check for the
button to buy was dropped then: the game showed it in the owner's own shop as well, and while the pointer lit it the window was
lost (capture-20261208-132232). Each row has the item's picture with the bundles in stock, its name, and "N for P mesos". A
sold row is greyed and shows no stock. Its text is not smoothed, on one colour, so any other colour in a line means that the
mouse or something else covers it. A row's line covered only where its text can no longer be is still read: its own text
shows that it is complete when it is a name shortened with "..." (the game draws nothing after it, and no item name has two
dots in a row), "N for P m" with the whole "m" of "mesos" in sight, or a whole name with more than `TEXT_GAP` empty columns between its last letter and
the cover (no item name has a wider gap inside it). Otherwise the row is not read (None), as in NPC shops (`shop`). Ink in
the column just left of a cover's other colours may be the cover's own outline, one column wide (the pointer's hand has
one), or the text's last column (an item's description box has no outline). It is first left out of the text; only when
the line then cannot be read is it taken as text, where only a name ending in "..." or a price can pass. So a
shortened name's last dot, or a price's "m", right against a cover with no outline is read, while a whole name's last
letter right against any cover leaves the line unread. A price needs no more than the "m", since nothing but "mesos" stands
after the digits: all of them are in sight then, and the commas must stand where they belong. The title (black on white) and
the seller's name (white, centred, on a blue that darkens down the line) are read the same way: anything but their ink and
background, or ink at the end of their box (and, for the centred name, its start, unless it is whole, see `LONGEST_NAME`; for the title, anywhere in its
last `TITLE_END` columns, as its white goes on past the part read), leaves them unread (None). A cover of exactly the background's
colour cannot be seen that way, so each must also begin where the game puts it: the title's first letter at `TITLE_PEN`, the
seller's name centred as the game centres it (see `SELLER`), and a row's two lines at `ROW_PEN`, whether or not something covers
them further on: "690 for 49 mesos" with its first digit hidden is a whole line too, "90 for 49 mesos". Nothing shows that the
end of a row's name is hidden. A seller's name with a space is not read either: a cover of the
box's blue over the middle of a name is read as spaces. Sellers refused only by these two checks, and sellers whose ink matches
no single text in the names font, are counted in the log, apart. A capital I looks like a lowercase l; a seller's name where
`with_capital_i` cannot choose (a capital followed only by l's, such as "Vl") is kept as the font reads it, with l. A row's
name is decided by the table of items instead, each l tried both ways (`_decided`): "Blue One-lined T-Shirt" keeps its l and
"Return Scroll to El Nath" gets its I, and a name the table has both ways is not read. The reading
is fixed by the pixels, so the same name always reads the same, and only names the screen shows the same share a reading.

The scroll bar right of the rows says which part of the list is shown: its thumb (the part that moves) at the top of the track
means the list's first row is visible, at the bottom its last row. The thumb is the same size in every shop captured, so it does
not tell the list's length. One whole thumb is enough, whatever covers the rest of the track, when at least one of the bar's
arrows is in sight too: other windows draw the same thumb, on another track, and one could lie over this bar. Where no thumb is found so,
it is looked for in a slower way, which knows it through an item description's see-through box, by the part that text, the item's picture
or the mouse's hand leaves of it, and in its other looks while the mouse is on it (`shop_bar`). Two thumbs, or one of which too little shows
to be certain, leave both unknown (None).
An empty row below the last one read shows that the list's end is visible, whatever the bar shows, but says nothing about its
start: scrolled to its end, a list shows its last rows and then empty ones.
Such a row is also known under an item's description, which leaves the place of its picture in sight: that place is all of the empty colour, with the shop's
darker line down its left from 3 rows above it (an inventory's empty slot has the same colour, size and line, but no line above it), and nothing of a text is in sight before the cover. Of 14,071 rows with an item in the stored pictures of 26 December 2026, read as the game's own pictures or as a browser's,
sold ones too, none has such a place (348 of its pixels or more differ), and every row that is empty in plain sight has.
The owner of a shop drags items onto its list, and the game draws the carried item at half strength beside the closed hand. That place counts as covered (`_hand_over`): a count
that can go on under it is not read. An empty slot under it is known by what is left in sight (`_empty_beside`).

A list of six rows or fewer cannot scroll: its track has no thumb, and its arrows are grey, where those of every other list are blue, also
at its two ends (115 of Chrome's pictures from Windows, with 0 to 6 rows). One grey arrow says that the whole list is in sight, so both
of its ends are, and its place is 0. An empty track says nothing by itself: its thumb may be covered, or not drawn yet. Such an arrow is known in plain sight only.

The reading also passes on where the thumb is: how many pixels its top is below the track's top, 0 to `SCROLL_END` (186), or
None when the bar is not read. Plugins can see any scroll the thumb shows from it, in the middle of a long list too. It maps to
rows only for a known length. In m0-p2-dell-2-2026-12-03 a 14-row list (the owner's own shop) was moved by clicks on its track
a page of six at a time, and its thumb stood at 0, 93 and 186 (frames 300, 305 and 304; in 305 and 304 the pointer covers
part of the track, in 305 of the thumb too, and every line it does not cover is the empty track or the thumb, as at the ends). How the mouse wheel and
the arrow buttons move the list and the thumb has not been recorded.

A name the game shortens ("Overall Armor DEX Scroll:...") that could be several items leaves the row unread, except when they
are one kind's equipment scrolls of the four tiers: the row's picture shows the tier (`items.tier_icons`, docs/items.md), for
sale or sold, and names it when exactly one of them has that tier. A cover over the picture changes its fingerprint, and the
row stays unread.

In a browser's pictures (`from_browser`, at double size, halved) colours are near the game's, never exact, but brightness comes through
almost exactly: on 1,935 lines of text in the owner's pictures from Chrome on Windows the background was at most 0.7 of 255 off, and
99.9% of the ink at most 1.2. So each line is read by the rules above on a copy in which a pixel near one of the line's own colours, in
brightness and in colour, has exactly that colour, and any other pixel a colour nothing has (`colours.restored`). What else differs
there: the coin has a limit of its own, as the NPC shop's coin looks like it; the pointer's hand is looked for only near the rows' pictures (`COUNTS`);
a scroll's tier is the one whose picture is clearly the nearest; and the scroll bar's lines may be near their colours. Work item
2026-12-19-player-shops-read-them-from-a-browser-s-screen-sharing-at-double-size.

The button "Open Store", in the player's own shop, says whether the shop is open: it is orange while the shop is being stocked, and grey once it is
open (own-shop-stocking-20261226: orange in all 141 pictures with an empty list too, grey from 1.3 seconds after the press). Another player's
shop has "BUY ITEM" at that place, in the same orange, so only the pixels that tell each look from the other two are compared (`_own_open`). The looks of a
button that is lit under the mouse or pressed are not known by themselves; from a browser they can read as orange, since a pixel only has to be near there.

The value is a `PlayerShop`; plugins receive it as the form the Market Analyzer's spec gives:
`{"title": str | None, "seller": str | None, "rows": [{"name", "id", "category", "count", "per_bundle", "price", "sold", "place"}
or None, ...], "first_row_visible": bool | None, "last_row_visible": bool | None, "scroll_position": int | None, "covered": [bool |
None, ...], "price_end_covered": [bool, ...], "text_in_view": [bool, ...], "own_open": bool | None}`. Most rows are 1 per bundle; bundles of 3 to 1,000 were seen on 2026-12-19, and are read from their "N for" the same way.
"""

from __future__ import annotations

import logging
import re
import threading
import time
from dataclasses import dataclass, field, replace
from functools import cache

import numpy as np

from leafpeek.builtin import pointer, shop_bar, shop_rows, slots
from leafpeek.builtin.gain_messages import font, item_name, shop_texts, with_capital_i
from leafpeek.engine import colours
from leafpeek.engine.colours import within
from leafpeek.engine.find import Finder
from leafpeek.engine.glyphs import TEMPLATES, per_set
from leafpeek.engine.kept import kept
from leafpeek.extend import AreaSpec, Extension, PanelDefinition, PanelPlace, Reader, Reading, Reasons, Unread, ValueDefinition, _frame, from_browser
from leafpeek.frames import pictures
from leafpeek.tables import items

# Everything below is relative to the window's corner (the white line inside its border).
COIN = (110, 132)  # the coin beside the mesos, and the start of their box
ROWS, PITCH = 6, 40
NAME_TOP, PRICE_BELOW, TEXT_X, TEXT_WIDTH = 161, 17, 42, 161  # a row's name line, its price line that far below, both this wide (a sold row's colour is a column narrower)
EDGE, EDGE_ABOVE = (190, 201, 206), 3  # the darker line down the left of the place of a row's picture, and how many rows above that place it begins
# How far a browser's pictures may be from it: 3 at most in 922 empty slots, 10 in made pictures at the starts off by one. The left line of the boxes behind the portraits in the
# shop's own header is 12 off before it is sent: with 11, such a box over the list ended it. An empty slot's own colour is 23 off, and the lighter frame above an inventory's slot 57
NEAR_EDGE = 10
SLOT = (5, 159)  # the first row's picture, as the inventory's slots are cut (`slots.count`)
ROW_PLACE = (5, 156, 199, 36)  # the first row: x, y, width, height
# How many rows below the window's area the pointer's hand is looked for. An item that the owner drags onto the list is drawn up and left of the hand, so it can lie over the
# last row with the hand below the area. With 12, 61 or more of the hand's pixels are in sight then; with none, there are places with no pixel of it.
BELOW = 12
TITLE = (10, 17, 493)  # its top, left and width: black text on white, right of the light grey column at the box's left edge
# The title's white box goes on 8 columns past the line read (to window column 517, beyond the window's area), so a title can
# go on there unseen. A word space leaves at most 7 empty columns between two letters (3 after a "1", 3 for the space, 1 before
# the next letter), so a line with no ink in its last 8 columns cannot be a title cut off at a word space.
TITLE_END = 8
# Every title seen (1,382 frames of the owner's captures and recordings) has its first ink in line column 3 (window column
# 20), its first letter keeping one empty column on its left, so that letter's space begins at line column 2. A title that
# begins anywhere else has had its beginning covered, perhaps by something white, which cannot be told from the title's white.
TITLE_PEN = 2
# The same column for a row's name line and price line. All 1,881 names and 1,856 price lines read in 495 of Chrome's pictures from Windows,
# and all 8,327 and 8,314 in the Mac's recordings, begin there, for sale and sold alike. A line that begins elsewhere has had its beginning
# covered by something of the row's own colour (in a browser's pictures, of nearly that colour), which cannot be seen, and is not read.
ROW_PEN = 4
FIRST_INK = ROW_PEN + 3  # the last column where the first letter of a line can begin: no letter has more empty columns on its left
SELLER = (137, 13, 85)  # its top, left and width: white text, centred, on dark blue (the box inside its white edge)
# The game centres the seller's name by its advance in the font (each letter's empty columns on the left, its ink and its empty
# columns on the right, summed): the first letter's space begins at (85 - advance) // 2. All five sellers seen fit exactly
# (advances 30, 44, 52, 58 and 65; starts 27, 20, 16, 13 and 10), and the four with a half column all went down. A cover of the
# box's own blue cannot be seen: over one end of the name it leaves the rest, no longer centred; over its middle, the parts are
# read with spaces between them. So a name that is not centred so, or holds a space, is not read. The font's 14 symbols are
# allowed, as nothing shows whether a character name can hold them. A name where `with_capital_i` cannot choose between I and l
# is read with l, as the font reads it: the Market Analyzer compares sellers exactly, and the same pixels always give the same
# reading, so the shop is recorded under one name.
# The game centres a name that is wider than the box too: one of advance 87, seen on 2026-12-26, begins at column -1, and its ink fills the box from
# the first column to the last. A wider one loses ink at its ends, and what is in view could be another name. Three rules keep that out:
# - A name with ink in the box's first or last two columns is read only with as many letters as a character's name can have, all in view. They must be
#   letters and digits, since a shortened name could end in "...". So a name that ends in ".." is not read anywhere in the box; none of the 704 sellers
#   read in stored pictures holds a sign.
# - Its first and last letter must be whole. A wider letter in the place of one of them moves the whole name to the left, so a name cut at one end alone
#   is not where its centre says. Only one cut at both ends can pass: "d...m" looks like "l...n". `_may_be_cut` draws those (about 1 in 900 of the
#   names whose ink ends in the last column).
# - A name of two letters fewer, or shorter, leaves room for one more at each end. Just out of sight, they leave a name of advance 83, two less than the box.
# That no name has more than 12 letters was found in no source; the owner's record of 65 sellers has names of 4 to 12.
LONGEST_NAME = 12
# Anything else in the box leaves the seller unread, and with it the shop unrecorded. The seller's own character stands above the box, and what
# it holds or wears (a bag, a weapon, a sparkle) can hang down over the name in every picture of the shop: 4 of 64 shops on 2026-12-19. Such
# a name is not worked out from the part in view, since one wrong pixel can make it another player's (work item 2026-12-21-player-shops-
# some-sellers-names-are-never-read-from-a-browser-s-pictures-so-those-shops-are-not-recorded).
# The seller box's blue darkens down the line, one colour a row, with some pixels one step off it (as blue, green, red)
SELLER_BLUE = ((86, 57, 35), (85, 56, 34), (84, 55, 33), (83, 55, 32), (82, 54, 31), (81, 53, 30), (80, 51, 28), (79, 50, 27),
               (77, 49, 26), (77, 48, 25), (76, 47, 24))
LINE = 11  # the font's rows
# The widest run of empty columns inside any item name of the table, drawn with either font set ("Winter 2011 Moon Bunny
# Gloves"; 39 of the 5,139 names have a character neither set has). A covered name with more empty columns than this between
# its last letter and the cover is whole.
TEXT_GAP = 7
# A price line has letters up to this column at least ("1 for 1 mesos", with either font set), and no gap in it is wider than `TEXT_GAP`
PRICE_LEAST = 76
TRACK = (204, 168, 25, 211)  # the scroll bar between its arrows: x, y, width, height; its thumb is the same width
SCROLL_END = TRACK[3] - 25  # 186: the thumb's top at the bottom of the track (the thumb is 25 high)
ARROWS, ARROW = (154, 380), 13  # the tops of the upper and the lower arrow, as wide as the track and at its x, and their height
FOR_SALE, SOLD = ((0, 0, 0), (227, 217, 205)), ((187, 187, 187), (248, 245, 242))  # ink and background, as blue, green, red

# In a browser's pictures (`from_browser`), measured on 495 of Chrome's from Windows and on recorded windows sent as Chrome sends them
# from Windows and from a Mac, at the four starts of a doubled interface:
# The coin's mean squared difference per value: 30.1 in every real picture, at most 144.2 in the made ones. The NPC shop's coin, which is
# much like it, has 300.8 or more, so the NPC shop's own limit (`shop.NEAR_COIN`, 400) would take that shop for a player's.
NEAR_COIN = 220
NEAR_LIGHT = 4  # how far a text's ink and background may be from their brightness. With 1.5 to 8 as many rows are read; with 20, 7% fewer
NEAR_INK, NEAR_GROUND, NEAR_SOLD_INK = 24, 12, 12  # and from their colour, in each channel
# The seller's white, and the blue behind it, which has closer limits: a dark grey strip is as bright as that blue and only 29 to 32 off in
# colour, less once a browser has mixed it with the blue beside it. Hiding part of a letter, it made "Tobbie9" of "Tobble9" when the limits
# were 6 and 40. Sellers in plain view are at most 1.5 and 12 off in the 479 real pictures, and 2.2 and 21 in the made ones, where a start
# that is off mixes more. Of 31,700 made grey strips over a letter, 3 still gave another name instead of 116: none where the picture is
# lined up, as every real one was. Closer limits would leave true names unread at the other starts.
NEAR_SELLER, NEAR_SELLER_LIGHT = 20, 6
NEAR_SELLER_BLUE, NEAR_SELLER_BLUE_LIGHT = 22, 3
NEAR_BAR, NEAR_BAR_LIGHT = 24, 6  # the scroll bar's lines and thumb
# Its arrows: at most 45 and 6.3 off at a start that is a column off; the arrow of the other colour is at least 112 and 64 off.
NEAR_ARROW, NEAR_ARROW_LIGHT = 60, 10
# The part of the window that is searched for the pointer's hand there, as the whole window takes far longer: wherever a hand can be that
# lies over the place of a row's picture, or whose dragged item does (its place ends 7 columns left of the hand's picture).
COUNTS = np.s_[150:, :80]
# A scroll's tier by its picture: a pixel is off by more than TIER_OFF (TIER_OFF_SOLD in a sold row, whose four pictures are paler and so
# more alike); the nearest of the four, at most TIER_SAME of 288 off, names it when the next has TIER_GAP more. On 263 real rows its own
# picture was at most 25 off and the next at least 129 more; sent as Chrome does from a start that is a column off, at most 54 and 73.
TIER_OFF, TIER_OFF_SOLD, TIER_SAME, TIER_GAP = 32, 12, 72, 40

# The face of the button "Open Store", inside its black edge: x, y, width, height. So much of the pixels that tell a look must be equal to it. The hand over the
# button leaves 86% of them or more in the cuts; the other looks and "BUY ITEM" have at most 1.4%.
OPEN_STORE, ENOUGH_OF_BUTTON = (144, 93, 75, 14), 0.5
# How far a browser's pixel may be from it, in each channel and in brightness. Sent as Chrome sends them, a look then has 86% or more of its own pixels, and
# "BUY ITEM" at most 20% of the orange one's. In a real recording from Chrome on Windows (player-shops-20261219-123426) all 160 orange pictures and the grey one read right.
NEAR_BUTTON, NEAR_BUTTON_LIGHT = 40, 8

# What is said of a row that does not read (`leafpeek.extend.Unread`): whether something lies over it, as `PlayerShop.covered` says, and how far the
# reading came. A name is not known when it reads, and the tables have no such item or more than one that it can be.
ROW_CODES = {True: "covered", False: "in_view", None: "perhaps_covered"}
READ, NOT_READ, NOT_KNOWN = "read", "not_read", "not_known"
REASONS = Reasons(parts={"row": tuple(ROW_CODES.values())},
                  facts={"row": None, "name": (READ, NOT_READ, NOT_KNOWN), "price": (READ, NOT_READ), "count": (NOT_READ,)})  # `row`: 1 is the topmost in sight

# A price line, of which something may cover the end: nothing but "mesos" follows the digits, so all of them are in sight once the whole "m" is
PRICE = re.compile(r"(\d+) for (\d{1,3}(?:,\d{3})*) m(?:e|es|eso|esos)?")


log = logging.getLogger("leafpeek")
LOG_EVERY = 60.0  # seconds: the counts of refused sellers are logged at most this often
_now = time.monotonic


class _Refusals:
    """Sellers left unread, in two counts: `centring`, not centred as the game centres them or holding a space (a letter split
    that the rule does not expect would leave every such shop unread), and `unmatched`, centred ink that is not exactly one text
    of the names font (a character the font lacks, a white cover, or ink two texts fit). Either would leave shops unrecorded;
    the counts show it in the log. No name is kept. A count made within a minute of the last line waits, and is written at the
    next reading of a shop window a minute or more after it."""

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.centring = 0  # since the last log line
        self.unmatched = 0
        self.logged: float | None = None

    def add(self, unmatched: bool = False) -> None:
        with self.lock:
            if unmatched:
                self.unmatched += 1
            else:
                self.centring += 1
        self.write_due()

    def write_due(self) -> None:
        """Write the waiting counts, if there are any and no line has been written in the last minute."""
        with self.lock:
            now = _now()
            if not (self.centring or self.unmatched) or (self.logged is not None and now - self.logged < LOG_EVERY):
                return
            centring, unmatched, self.centring, self.unmatched, self.logged = self.centring, self.unmatched, 0, 0, now
        log.info("player shop: %d seller name(s) left unread (%d not centred as the game centres them or holding a space, "
                 "%d matching no single text in the names font)", centring + unmatched, centring, unmatched)


_refusals = _Refusals()


@dataclass(frozen=True)
class PlayerShopRow:
    name: str  # whole, even when the game shortens it
    id: int | None  # None when several items have the name
    category: str | None
    count: int  # bundles in stock; 0 when sold
    per_bundle: int
    price: int  # for a bundle
    sold: bool
    place: tuple[int, int, int, int] | None = field(default=None, compare=False)  # x, y, width and height in the window


@dataclass(frozen=True)
class PlayerShop:
    title: str | None
    seller: str | None
    rows: tuple[PlayerShopRow | None, ...]  # the visible rows, top to bottom; None for one that cannot be read for certain
    first_row_visible: bool | None = None  # whether the list's first row is among the visible ones; None when not certain
    last_row_visible: bool | None = None  # the same for its last row
    # How far the scroll bar's thumb is below the top of its track, in the window's pixels: 0 at the top, `SCROLL_END` at the
    # bottom; None when the bar is not read
    scroll_position: int | None = None
    # One entry for each of `rows`. For a row that could not be read: True when something certainly lies over it, False when it is
    # certainly in plain view, None when neither is certain (`shop_rows`). None for every row that was read. Compared, since the game
    # state keeps the older of two equal values.
    covered: tuple[bool | None, ...] = ()
    # One entry for each of `rows`: True for a row that was read though something certainly lies over the end of its price ("esos"). The game's
    # "To sell" dialog can lie so over a row with a short price. False for every other row, also for one that was not read
    price_end_covered: tuple[bool, ...] = ()
    # One entry for each of `rows`, read or not: True where its two lines of text are wholly in plain view (`_text_in_view`), but for the pointer's hand, so that no window
    # reaches over them. A row can read, and this be False: something then lies over the empty end of a line
    text_in_view: tuple[bool, ...] = ()
    # Whether the player's own shop is open, by its button "Open Store": True when it is open, False while it is being stocked. None when the button is not known,
    # and in another player's shop, which has no such button
    own_open: bool | None = None


@cache
def _coin() -> Finder:
    return Finder(pictures.read(str(TEMPLATES / "player-shop.png")))


@cache
def _bar() -> tuple[np.ndarray, np.ndarray]:
    """The empty track's one row and the thumb, cut from capture-20261208-123008."""
    return pictures.read(str(TEMPLATES / "player-shop-track.png")), pictures.read(str(TEMPLATES / "player-shop-thumb.png"))


@cache
def _arrows() -> tuple[tuple[np.ndarray, np.ndarray], tuple[np.ndarray, np.ndarray]]:
    """The upper and the lower arrow of a list that can scroll (blue, cut from capture-20261208-123008), then those of one that cannot (grey,
    equal to the pieces cut from own captures on Windows, `tests/fixtures/windows/shop-bar-arrow-*-grey.png`)."""
    blue, grey = (pictures.read(str(TEMPLATES / name)) for name in ("player-shop-arrows.png", "player-shop-arrows-grey.png"))
    return (blue[:ARROW], blue[ARROW:]), (grey[:ARROW], grey[ARROW:])


@cache
def _open_store() -> tuple[tuple[np.ndarray, np.ndarray], tuple[np.ndarray, np.ndarray]]:
    """The orange and the grey look of the button's face, cut from own-shop-stocking-20261226, each with the pixels that tell it: those in which it differs from the
    other one and from "BUY ITEM" (cut from capture-20261208-123000)."""
    orange, grey, buy = (pictures.read(str(TEMPLATES / name)) for name in ("own-shop-open-store.png", "own-shop-open-store-grey.png", "player-shop-buy-item.png"))
    return tuple((look, (look != other).any(axis=-1) & (look != buy).any(axis=-1)) for look, other in ((orange, grey), (grey, orange)))


def _own_open(window: np.ndarray) -> bool | None:
    """What `PlayerShop.own_open` says."""
    left, top, width, height = OPEN_STORE
    face = window[top:top + height, left:left + width]
    if face.shape != (height, width, 3):  # cut off by the screen's edge
        return None
    for look, tells in _open_store():
        if from_browser():
            same = (np.abs(face.astype(np.int16) - look).max(axis=-1) <= NEAR_BUTTON) & (colours.light_off(face, look, colours.LIGHT) <= NEAR_BUTTON_LIGHT)
        else:
            same = (face == look).all(axis=-1)
        if same[tells].mean() >= ENOUGH_OF_BUTTON:
            return look is _open_store()[1][0]
    return None


def _lines_like(part: np.ndarray, drawn: np.ndarray, near: int = NEAR_BAR, light: float = NEAR_BAR_LIGHT) -> np.ndarray:
    """Which lines of this part of the scroll bar look as drawn: exactly in the game's own pictures, nearly in a browser's."""
    if from_browser():
        off = part.astype(np.int16) - drawn
        return ((np.abs(off @ colours.LIGHT) <= light) & (np.abs(off).max(axis=-1) <= near)).all(axis=-1)
    return (part == drawn).all(axis=-1).all(axis=-1)


def _arrow_in_sight(window: np.ndarray, grey: bool) -> bool:
    """Whether either arrow of the scroll bar is whole and has this colour."""
    left, width = TRACK[0], TRACK[2]
    return any(bool(_lines_like(window[top:top + ARROW, left:left + width], drawn, NEAR_ARROW, NEAR_ARROW_LIGHT).all())
               for top, drawn in zip(ARROWS, _arrows()[grey]))


def _scrolled(window: np.ndarray) -> tuple[int | None, bool]:
    """How far down its track the scroll bar's thumb is, 0 at the top, and whether the list is too short to scroll (its place is then 0).
    The place is None when neither is certain."""
    at, short = _in_plain_sight(window)
    if at is None:  # only then, since it takes ten times as long
        at = shop_bar.place(window[ARROWS[0]:ARROWS[1] + ARROW, TRACK[0]:TRACK[0] + TRACK[2]])
    return at, short


def _in_plain_sight(window: np.ndarray) -> tuple[int | None, bool]:
    """`_scrolled` by a whole thumb with nothing over it, or by a grey arrow."""
    left, top, width, height = TRACK
    track = window[top:top + height, left:left + width]
    empty, thumb = _bar()
    if window.shape[0] < ARROWS[1] + ARROW or track.shape != (height, width, 3):
        return None, False
    begins = np.flatnonzero(_lines_like(track[:SCROLL_END + 1], thumb[:1]))  # only there can a thumb be
    found = [int(at) for at in begins if _lines_like(track[at:at + len(thumb)], thumb).all()]
    if len(found) > 1:
        return None, False
    if found:
        plain = _lines_like(track, empty)  # each line of the track that is empty
        plain[found[0]:found[0] + len(thumb)] = True
        sure = plain.all() or (_arrow_in_sight(window, grey=False) and not _arrow_in_sight(window, grey=True))
        return (found[0] if sure else None), False
    short = _arrow_in_sight(window, grey=True) and not _arrow_in_sight(window, grey=False)
    return (0 if short else None), short


class PlayerShopWindow(PanelDefinition):
    name = "player_shop"
    areas = {"window": AreaSpec(0, 0, 512, 400)}

    def locate(self, pixels: np.ndarray) -> PanelPlace | Reading:
        found = _coin().places_or_near(pixels, NEAR_COIN) if from_browser() else _coin().places(pixels)
        if len(found) != 1:
            return Reading.none("not_open")
        return PanelPlace(found[0][0] - COIN[0], found[0][1] - COIN[1])


def _restore(copy: np.ndarray, window: np.ndarray, top: int, left: int, width: int, its: list[tuple[object, int]], light: float = NEAR_LIGHT) -> np.ndarray:
    """Gives one line of text in `copy`, from a browser's window, exactly its own colours, and `colours.NO_COLOUR` wherever something else
    is (`colours.restored`)."""
    place = np.s_[top:top + LINE, left:left + width]
    copy[place] = colours.restored(window[place], its, light)
    return copy[place]


def _restored_title_and_seller(window: np.ndarray) -> np.ndarray:
    """A copy of a browser's window with these two lines in their own colours (`_restore`). The rest is as given."""
    copy = window.copy()
    _restore(copy, window, *TITLE, [((0, 0, 0), NEAR_INK), ((255, 255, 255), NEAR_GROUND)])
    top, left, width = SELLER
    if window.shape[0] >= top + LINE:  # else the screen's edge cuts it off, and it is not read (`_seller`)
        _restore(copy, window, top, left, width, [((255, 255, 255), NEAR_SELLER)], NEAR_SELLER_LIGHT)
        part = np.s_[top:top + LINE, left:left + width]
        blue = colours.restored(window[part], [(np.array(SELLER_BLUE)[:, None], NEAR_SELLER_BLUE)], NEAR_SELLER_BLUE_LIGHT)
        copy[part] = np.where((blue == colours.NO_COLOUR).all(axis=-1, keepdims=True), copy[part], blue)
    return copy


def _restored_row(window: np.ndarray, sold: bool | None = None) -> np.ndarray:
    """A copy of a browser's window with the first row's two lines in their own colours (`_restore`): those of a sold row or of one for sale, or, with `sold` None, what
    the row is by its name line. The rest, its picture and count among it, is as given."""
    copy = window.copy()
    if sold is None:
        sold = bool(within(_restore(copy, window, NAME_TOP, TEXT_X, TEXT_WIDTH, _row_colours(True)), SOLD[1]).any())
    for down in (0, PRICE_BELOW):
        _restore(copy, window, NAME_TOP + down, TEXT_X, TEXT_WIDTH, _row_colours(sold))
    return copy


def _row_colours(sold: bool) -> list[tuple[object, int]]:
    """A row's ink and background, each with how far a browser's pixel may be from it."""
    ink, behind = SOLD if sold else FOR_SALE
    return [(ink, NEAR_SOLD_INK if sold else NEAR_INK), (behind, NEAR_GROUND)]


def _hand_over(window: np.ndarray) -> np.ndarray | None:
    """Where the pointer's hand is over the window, or None, with the place where a closed hand draws the item it drags, whether or not there is one: the owner stocks
    the shop by dragging items onto its list. In a browser's pictures, only what lies in `COUNTS`."""
    height, width = window.shape[:2]
    first, across = (COUNTS[0].start, COUNTS[1].stop) if from_browser() else (0, width)
    frame = _frame()
    place = None if frame is None else frame.place(window)
    # where the picture round the window is not known, only the window is searched
    pixels, (top, left) = (window, (0, 0)) if place is None else (frame.pixels, place)
    part = pointer.hand_dragging(pixels, top + first, left, height - first, min(across, width), beside=(0, 0), below=BELOW)
    if part is None:
        return None
    over = np.zeros((height, width), bool)
    over[first:, :part.shape[1]] = part
    return over


def _icon(slot: np.ndarray, sold: bool) -> str | None:
    """The fingerprint of the row's picture. In a browser's picture, which never has it exactly, that of the scroll tier's picture it is
    clearly nearest to, or None: a fingerprint is only asked for the tier (`items.shown_anywhere`)."""
    if not from_browser():
        return slots.fingerprint(slot)
    part, limit = slot[items.FINGERPRINT].astype(np.int16), TIER_OFF_SOLD if sold else TIER_OFF
    if part.shape != (16, 18, 3):  # cut off by the screen's edge
        return None
    off = sorted((int((np.abs(part - (items.sold_icon(icon) if sold else icon)).max(axis=-1) > limit).sum()), stated)
                 for stated, icon in items._icons_for_sale().items())
    return off[0][1] if off[0][0] <= TIER_SAME and off[1][0] - off[0][0] >= TIER_GAP else None


def _text(ink: np.ndarray) -> tuple[str, int] | None:
    """The only text with this ink (as the font has it, before `with_capital_i`) and the column where its first letter's space
    begins, or None. There must be ink."""
    first = int(np.argmax(ink.any(axis=0)))
    texts = shop_texts(ink[:, first:])
    if len(texts) != 1:
        return None
    return texts[0], first - font().glyphs[texts[0][0]].before  # a reading never begins with a space


@per_set
def _cut_alike() -> tuple[dict[str, tuple[str, ...]], dict[str, tuple[str, ...]]]:
    """For each letter, itself and the wider ones that look the same once their left part is cut off, and those that do once their right part is."""
    inks = {c: g.ink[:, :int(np.flatnonzero(g.ink.any(axis=0))[-1]) + 1] for c, g in font().glyphs.items() if c != " "}  # without the f's empty last column
    left, right = ({c: tuple(o for o, wide in inks.items() if wide.shape[1] >= ink.shape[1] and np.array_equal(part(wide, ink.shape[1]), ink))
                    for c, ink in inks.items()}
                   for part in (lambda wide, width: wide[:, -width:], lambda wide, width: wide[:, :width]))
    return left, right


def _may_be_cut(name: str, ink: np.ndarray) -> bool:
    """Whether another name, with a wider first or last letter that the box's edge cuts off, gives the same ink (see `LONGEST_NAME`)."""
    width, room = ink.shape[1], 50  # columns drawn left of the box
    left, right = _cut_alike()
    for first in left[name[0]]:
        for last in right[name[-1]]:
            other = first + name[1:-1] + last
            drawn = font().draw(other, width=width + 2 * room, start=room + (width - font().advance(other)) // 2)
            if other != name and np.array_equal(drawn[:, room:room + width], ink):
                return True
    return False


def _only(ink: np.ndarray, background: np.ndarray, centred: bool = False, end: int = 2, start: int | None = None,
          as_read: bool = False) -> str | None:
    """The text with this ink, "" when there is none, or None when any pixel is neither ink nor background, or there is ink in
    the area's last `end` columns (it may go on past them), or, with `start`, its first letter's space does not begin at that
    column (its beginning may be covered by something of the background's colour). Centred text (the seller's name) may have ink in its first or
    last two columns when it has `LONGEST_NAME` letters or digits, all of them whole; it must begin where the game centres
    it, hold no space, not end in ".." and leave no room for a letter out of sight at each end (see `SELLER` and `LONGEST_NAME`); when `with_capital_i`
    cannot choose between I and l in it, it is returned as the font reads it, with l, where other text is None. With
    `as_read`, the text is returned as the font reads it, every capital I as l, for the caller to decide (`_row_line`)."""
    at_an_edge = bool(ink[:, -end:].any() or (centred and ink[:, :2].any()))
    if not (ink | background).all() or (at_an_edge and not centred):
        return None
    if not ink.any():
        return ""
    # the f is stored with an empty last column, which can stand just past the box
    found = _text(np.pad(ink, ((0, 0), (0, 1))) if centred else ink)
    if found is None and centred:
        _refusals.add(unmatched=True)
    if found is None or (start is not None and found[1] != start):
        return None
    raw, begins = found
    if at_an_edge and not (len(raw) == LONGEST_NAME and raw.isalnum()):
        return None
    if centred and raw.endswith(".."):  # perhaps a name that the game shortened, and so not the whole of it
        return None
    if as_read:
        return raw
    if centred and (begins != (ink.shape[1] - font().advance(raw)) // 2 or " " in raw):
        _refusals.add()
        return None
    if centred and (_may_be_cut(raw, ink) if at_an_edge else len(raw) <= LONGEST_NAME - 2 and font().advance(raw) >= ink.shape[1] - 2):
        return None
    decided = with_capital_i(raw)
    return raw if centred and decided is None else decided


def _line(area: np.ndarray, ink_colour: tuple[int, int, int], background: tuple[int, int, int], end: int = 2,
          start: int | None = None) -> str | None:
    """The text of a line, "" when it has none, or None when anything but its ink and background is there, it has ink in its
    last `end` columns, or, with `start`, its first letter's space does not begin at that column."""
    return _only(within(area, ink_colour), within(area, background), end=end, start=start)


def _row_line(area: np.ndarray, ink_colour: tuple[int, int, int], background: tuple[int, int, int], price: bool) -> str | None:
    """A row's name line (or, with `price`, its price line): as `_line` when nothing covers it, "" included. With a cover (a
    pixel of neither colour), the text before the cover when that text shows it is complete: a price with its "m"; a name ending in
    "..."; or a name followed by more than `TEXT_GAP` empty columns. Otherwise None, never "": a covered empty row is not the
    end of the list. Covered or not, a line whose text does not begin at `ROW_PEN` is None. A name's capital I's are put back by
    the table of items (`_decided`)."""
    found = _row_text(area, ink_colour, background, price)
    return found if not found else _decided(found, price)


def _decided(raw: str, price: bool) -> str | None:
    """A row's line with its capital I's, which the font reads as l. A name is looked up with each l tried both ways
    (`gain_messages.item_name`, over every category): the one reading the table has, whole or shortened with "...", so that
    "Blue One-lined T-Shirt" keeps its l and "Return Scroll to El Nath" gets its I; None when several readings are in the
    table; `with_capital_i`'s guess when none is (`items.shown_anywhere` then finds no item, and the row stays unread). A price
    line ("N for P mesos") holds no capital, so it is kept as read."""
    return raw if price else item_name(raw, None)


def _row_text(area: np.ndarray, ink_colour: tuple[int, int, int], background: tuple[int, int, int], price: bool) -> str | None:
    """`_row_line`'s text as the font reads it, every capital I as l."""
    ink, plain = within(area, ink_colour), within(area, background)
    other = ~(ink | plain)
    if not other.any():
        return _only(ink, plain, start=ROW_PEN, as_read=True)
    edge = int(np.argmax(other.any(axis=0)))  # the cover's first column
    if edge == 0 or not ink[:, edge - 1].any():
        return _complete(ink, edge, price)
    # Ink right against the cover is either the cover's own outline (the pointer's hand has one, in the ink's colour) or the
    # text's last column (an item's description box has no outline, so a name's last dot can touch it). It is first left out,
    # as an outline: whatever that reads is the reading. Only when that reads nothing is it taken as text, and then only a
    # name ending in "..." or a price can pass (its last ink touches the cover, so the gap rule cannot). That is safe:
    # - a name: its last "." is that column, and the ink before it reads "X.." with two empty columns after each dot. In both
    #   font sets no character but "." has a column like a dot's with two empty columns round it, so those two dots are real,
    #   and as no item name holds "..", the game shortened the name there and its third dot is in exactly that column. A
    #   reading "X...." never gets here: without its last dot it reads "X...", which is accepted first.
    # - a price: the line is always "N for P mesos", and everything but the last column of its "m", or of a letter after it, is in view.
    #   Where that column makes "mesos" whole, the whole line is the reading: its digits are the same, and nothing of it is covered.
    found = _complete(ink, edge - 1, price)
    if found is None or (price and not found.endswith("mesos")):
        with_it = _complete(ink, edge, price)
        return with_it if found is None or (with_it or "").endswith("mesos") else found
    return found


def _complete(ink: np.ndarray, edge: int, price: bool) -> str | None:
    """The text of the ink before column `edge`, as the font reads it (every capital I as l), when it shows that it is complete:
    a price (`_covered_price`); a name ending in "..."; or a name followed by more than `TEXT_GAP` empty columns before `edge`; and
    when it begins at `ROW_PEN`. Otherwise None, never "" (no ink there)."""
    before = ink[:, :edge]
    if not before.any():
        return None
    last = int(np.flatnonzero(before.any(axis=0))[-1])
    if price:
        return _covered_price(before, last)
    found = _text(before)
    if found is None or found[1] != ROW_PEN:
        return None
    text = found[0]
    return text if text.endswith("...") or edge - last - 1 > TEXT_GAP else None


def _covered_price(before: np.ndarray, last: int) -> str | None:
    """What is in sight of a price line (`PRICE`) in the ink before a cover, whose last column is `last`: "N for P m", or more of it; else
    None. The letter that the cover cuts reads as nothing, so the ink is also read without it: up to the last empty column. An "m" that
    is cut is never read so, as it has no empty column inside it."""
    empty = np.flatnonzero(~before[:, :last].any(axis=0))
    for end in (last + 1, *empty[-1:]):
        found = _text(before[:, :end]) if before[:, :end].any() else None
        if found is not None and found[1] == ROW_PEN and PRICE.fullmatch(found[0]):
            return found[0]
    return None


@dataclass(frozen=True)
class _Texts:
    """A row's two lines as `_row_text` gives them, a price without its covered end, and whether it is drawn as sold."""

    sold: bool
    name: str | None
    price: str | None


def _texts(window: np.ndarray, row: int) -> _Texts:
    top = NAME_TOP + row * PITCH
    line, below = window[top:top + LINE, TEXT_X:TEXT_X + TEXT_WIDTH], window[top + PRICE_BELOW:top + PRICE_BELOW + LINE, TEXT_X:TEXT_X + TEXT_WIDTH]
    sold = bool(within(line, SOLD[1]).any())
    look = SOLD if sold else FOR_SALE
    return _Texts(sold, _row_text(line, *look, price=False), _row_text(below, *look, price=True))


def _row(window: np.ndarray, row: int, over: np.ndarray | None = None, texts: _Texts | None = None,
         came: list[tuple[str, str]] | None = None) -> PlayerShopRow | str | None:
    """A row's reading, "" past the last row, or None when it cannot be read for certain. `over`: where the pointer's hand is
    over the window (`pointer.hand_over`), or None. `texts`: its lines, when they were read already. `came` gets how far the reading of
    a row that is None came, as the facts of an `Unread`."""
    texts = texts or _texts(window, row)
    sold, price = texts.sold, texts.price
    name = _decided(texts.name, price=False) if texts.name else texts.name
    if name == "" and price == "" and not sold:  # an empty slot has the colours of a row for sale. In a browser's picture a pale box over the text of any row looks like a sold one with none
        return ""
    found = PRICE.fullmatch(price or "")
    x, y = SLOT[0], SLOT[1] + row * PITCH
    slot = window[y:y + slots.SIZE, x:x + slots.SIZE]
    # several items may share the name: then the row has no ID. The picture settles a shortened name of one kind's scrolls.
    named = items.shown_anywhere(name, _icon(slot, sold)) if name else None
    if not found or named is None:
        if came is not None:
            came += ("name", READ if named else NOT_KNOWN if texts.name else NOT_READ), ("price", READ if found else NOT_READ)
        return None
    full, item = named
    hand = None if over is None else over[y:y + slots.SIZE, x:x + slots.SIZE]
    count = 0 if sold else slots.count(slot, hand=hand)
    if count is None:
        if came is not None:
            came += ("name", READ), ("price", READ), ("count", NOT_READ)
        return None
    left, first, width, height = ROW_PLACE
    return PlayerShopRow(full, item.id if item else None, item.category if item else None, count, int(found[1]),
                         int(found[2].replace(",", "")), sold, (left, first + row * PITCH, width, height))


def _empty_under(window: np.ndarray, row: int, over: np.ndarray | None) -> bool:
    """Whether a row that something covers has no item: the place of its picture is empty and the shop's own, and no letter shows before what covers its lines; or
    (`_empty_beside`) what the hand and its item leave in sight shows it. `over`: where they are (`_hand_over`), or None. The hand's outline has the letters' black."""
    x, y, top = SLOT[0], SLOT[1] + row * PITCH, NAME_TOP + row * PITCH
    slot = window[y:y + slots.SIZE, x:x + slots.SIZE]
    if over is not None and over[y:y + slots.SIZE, x:x + slots.SIZE].any() and _empty_beside(window, row, over):
        return True
    if not slots.is_empty(slot) or np.abs(window[y - EDGE_ABOVE:y + slots.SIZE, x].astype(int) - EDGE).max() > (NEAR_EDGE if from_browser() else 0):
        return False
    for down in (top, top + PRICE_BELOW):
        its = np.s_[down:down + LINE, TEXT_X:TEXT_X + TEXT_WIDTH]
        line = window[its]
        other, ink = ~within(line, FOR_SALE[1]), within(line, FOR_SALE[0])
        if over is not None:
            other, ink = other & ~over[its], ink & ~over[its]
        first = int(np.argmax(other.any(axis=0))) if other.any() else 0
        if first <= FIRST_INK and ink[:, first].any():
            return False  # the first that is not the row's own colour is a letter. One further on is none: the text would have begun before it
    return True


def _empty_beside(window: np.ndarray, row: int, over: np.ndarray) -> bool:
    """Whether a row has no item whose picture's place lies under the hand or the item it drags, wholly or in part (`over`): what is left of that place is empty and the
    shop's own, both lines show nothing but the row's colour, and the price line shows that in all its 11 rows, in more columns together than any gap in a price has, where even the
    shortest price has letters. The hand and its item are at most 41 columns wide, so some such columns are always in sight."""
    x, y, top = SLOT[0], SLOT[1] + row * PITCH, NAME_TOP + row * PITCH
    its = np.s_[y:y + slots.SIZE, x:x + slots.SIZE]
    near, edge = (slots.NEAR_EMPTY, NEAR_EDGE) if from_browser() else (0, 0)
    off = np.abs(window[its].astype(int) - slots.EMPTY).max(axis=-1) > near
    off[:2] = off[-2:] = off[:, :2] = off[:, -2:] = False  # as `slots.is_empty`
    line = np.s_[y - EDGE_ABOVE:y + slots.SIZE, x]
    if (off & ~over[its]).any() or ((np.abs(window[line].astype(int) - EDGE).max(axis=-1) > edge) & ~over[line]).any():
        return False
    for down in (top, top + PRICE_BELOW):
        its = np.s_[down:down + LINE, TEXT_X:TEXT_X + TEXT_WIDTH]
        plain = within(window[its], FOR_SALE[1])
        if not (plain | over[its]).all():
            return False
    together = most = 0
    for bare in plain[:, ROW_PEN:PRICE_LEAST + 1].all(axis=0):  # of the price line, the last looked at
        together = together + 1 if bare else 0
        most = max(most, together)
    return most > TEXT_GAP


def _row_covered(window: np.ndarray, row: int, over: np.ndarray | None, texts: _Texts) -> bool | None:
    """What `PlayerShop.covered` says of a row that `_row` could not read, whose lines are `texts`."""
    if over is not None and _only_count_missing(window, row, texts, over):
        return True
    return _lines_covered(window, row, over, texts)


def _price_whole(texts: _Texts) -> bool:
    """Whether the row's price line was read to its end, or is empty."""
    return texts.price == "" or (texts.price or "").endswith("mesos")


def _text_in_view(window: np.ndarray, row: int, texts: _Texts, hand: np.ndarray | None) -> bool:
    """Whether the row's name and price read as text, the price to its end, and both lines show over their whole width only the row's own ink and background, or the pointer's
    `hand`, which is known. A window over any column of them would show; one that lies only over the row's picture, left of them, does not. In a browser's pictures the hand is
    looked for only beside the counts, so elsewhere it is a cover like any other."""
    top, look = NAME_TOP + row * PITCH, SOLD if texts.sold else FOR_SALE
    lines = [np.s_[top + down:top + down + LINE, TEXT_X:TEXT_X + TEXT_WIDTH] for down in (0, PRICE_BELOW)]
    # The hand may lie over the last letters of "mesos"
    if not texts.name or not PRICE.fullmatch(texts.price or "") or not (texts.price.endswith("mesos") or (hand is not None and hand[lines[1]].any())):
        return False
    return all(bool((within(window[line], look[0]) | within(window[line], look[1]) | (False if hand is None else hand[line])).all()) for line in lines)


def _lines_covered(window: np.ndarray, row: int, over: np.ndarray | None, texts: _Texts) -> bool | None:
    """Whether something lies over the row, as `shop_rows.covered` tells it from those of its lines that are not whole."""
    top, (x, y, width, height) = NAME_TOP + row * PITCH, ROW_PLACE
    place, box = (x, y + row * PITCH, width, height), (TEXT_X, top, TEXT_WIDTH)
    area, lines = window[shop_rows.part(*box)], ((0, 0), (PRICE_BELOW, 0))
    if from_browser():
        known = (colours.restored(area, _row_colours(texts.sold), NEAR_LIGHT) != colours.NO_COLOUR).any(axis=-1)
    else:
        known = np.any([(area == colour).all(axis=-1) for colour in (SOLD if texts.sold else FOR_SALE)], axis=0)
    # a price whose end is covered counts here as a line that is not whole: what lies over it shows that something lies over the row
    unread = [at for at, whole in zip(lines, (texts.name is not None, _price_whole(texts))) if not whole]
    return shop_rows.covered(window, box, known, lines, unread, place, over)


def _only_count_missing(window: np.ndarray, row: int, texts: _Texts, over: np.ndarray) -> bool:
    """Whether the row for sale has an item and a price, so that it was not read for its count alone, and the hand is over its picture."""
    x, y = SLOT[0], SLOT[1] + row * PITCH
    inside = np.s_[y:y + slots.SIZE, x:x + slots.SIZE]
    if texts.sold or not texts.name or not PRICE.fullmatch(texts.price or "") or not over[inside].any():
        return False
    name = _decided(texts.name, price=False)
    return bool(name and items.shown_anywhere(name, _icon(window[inside], sold=False)))


def _title(window: np.ndarray) -> str | None:
    top, left, width = TITLE
    return _line(window[top:top + LINE, left:left + width], (0, 0, 0), (255, 255, 255), end=TITLE_END, start=TITLE_PEN) or None


def _seller(window: np.ndarray) -> str | None:
    top, left, width = SELLER
    area = window[top:top + LINE, left:left + width].astype(int)
    if area.shape[:2] != (LINE, width):  # cut off by the screen's edge
        return None
    blue = (np.abs(area - np.array(SELLER_BLUE)[:, None]) <= 1).all(axis=-1)  # each row's blue, or one step off it
    return _only((area == 255).all(axis=-1), blue, centred=True) or None


# All that a row is told from, for the first row: its place, its lines, and the gap round it (`shop_rows.part`)
ROW_PART = np.s_[NAME_TOP + shop_rows.ABOVE:NAME_TOP + shop_rows.BELOW + 1, ROW_PLACE[0]:TEXT_X + TEXT_WIDTH + 1 + shop_rows.BESIDE]


@kept(most=36)  # six windows' rows, 24 KB each, or 32 KB with a hand
def _whole_row(part: np.ndarray, over: np.ndarray | None) -> tuple[PlayerShopRow | None, bool | None, bool, bool, tuple[tuple[str, str], ...]] | None:
    """The row in this part of the window (`ROW_PART`, moved down to it), as if it were the first, what `PlayerShop.covered`,
    `PlayerShop.price_end_covered` and `PlayerShop.text_in_view` say of it, and how far the reading of one that is None came (`_row`); or None past the last row. `over`: where the pointer's hand is over the part, or None."""
    def in_a_window(its: np.ndarray) -> np.ndarray:  # one with nothing but this row, where the rules below look for it
        window = np.zeros((ROW_PART[0].start + its.shape[0], ROW_PART[1].start + its.shape[1], *its.shape[2:]), its.dtype)
        window[ROW_PART] = its
        return window

    given, hand = in_a_window(part), None if over is None else in_a_window(over)
    window = _restored_row(given) if from_browser() else given
    texts, came = _texts(window, 0), []
    found = _row(window, 0, hand, texts, came)
    # an empty slot has the colours of a row for sale, though a light pixel of the hand can make a browser's row look sold
    if found == "" or (found is None and _empty_under(_restored_row(given, sold=False) if from_browser() else given, 0, hand)):
        return None
    if found is None:
        return None, _row_covered(window, 0, hand, texts), False, _text_in_view(window, 0, texts, hand), tuple(came)
    return found, None, not _price_whole(texts) and _lines_covered(window, 0, hand, texts) is True, _text_in_view(window, 0, texts, hand), ()


def read_window(window: np.ndarray, unread: list[Unread] | None = None) -> PlayerShop:
    """What the window shows. `unread` gets the rows that do not read."""
    rows: list[PlayerShopRow | None] = []
    covered: list[bool | None] = []
    ends: list[bool] = []
    in_view: list[bool] = []
    over = _hand_over(window)  # once for the window; each row gets its part
    for row in range(ROWS):
        down, (x, y, width, height) = row * PITCH, ROW_PLACE
        part = np.s_[ROW_PART[0].start + down:ROW_PART[0].stop + down, ROW_PART[1]]
        read = _whole_row(window[part], None if over is None or not over[part].any() else over[part])
        if read is None:
            break
        rows.append(read[0] and replace(read[0], place=(x, y + down, width, height)))
        covered.append(read[1])
        ends.append(read[2])
        in_view.append(read[3])
        if read[0] is None and unread is not None:
            unread.append(Unread("row", ROW_CODES[read[1]], (("row", row + 1), *read[4]), (x, y + down, width, height)))
    own_open = _own_open(window)
    if from_browser():
        window = _restored_title_and_seller(window)
    title, seller = _title(window), _seller(window)
    _refusals.write_due()
    at, short = _scrolled(window)
    first = None if at is None else at == 0
    # An empty row shows that the list's end is visible, but not its start: a list scrolled to its end shows its last rows
    # and then empty ones (m0-p2-dell-2-2026-12-03 frame 304), so the start comes from the scroll bar alone.
    last = True if short or len(rows) < ROWS else None if at is None else at == SCROLL_END
    return PlayerShop(title, seller, tuple(rows), first, last, at, tuple(covered), tuple(ends), tuple(in_view), own_open)


class PlayerShopReader(Reader):
    name, panel, area, produces = "player_shop", "player_shop", "window", ("player_shop",)

    def read(self, area: np.ndarray) -> dict[str, Reading]:
        unread: list[Unread] = []
        return {"player_shop": Reading.of(read_window(area, unread), tuple(unread))}


EXTENSION = Extension("player_shop", panels=[PlayerShopWindow()], readers=[PlayerShopReader()],
                      values=[ValueDefinition("player_shop", announced=False)], reasons=REASONS)
