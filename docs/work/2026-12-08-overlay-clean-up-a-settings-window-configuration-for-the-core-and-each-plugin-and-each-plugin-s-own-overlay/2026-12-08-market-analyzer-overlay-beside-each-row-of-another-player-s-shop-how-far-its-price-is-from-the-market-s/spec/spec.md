# Spec: beside each row of another player's shop, how far its price is from the market's

Part of the epic "Overlay clean-up" (the parent folder). It needs the configuration part
(`2026-12-08-configuration-for-the-core-and-each-plugin-…`), which brings `plugin.settings` and the `settings` message;
this part declares and uses the Market Analyzer's four settings that table names "the deals part".

Line numbers are of commit 8bc3014 (read with `git show 8bc3014:<path>`). Two other items are changing files this spec
relies on without having committed yet, and their work is in the tree:

- "the player's own shop compared while open" changes `leafpeek/plugins/market_analyzer/main.py` (its lines below 6
  move down by one), `visits.py` (a visit is cut into parts while the player's own shop is open) and `store.py`;
- "player-shop reader: leave the seller and title unread when anything covers them"
  (`2026-12-08-player-shop-reader-leave-the-seller-and-title-unread-when-anything-covers-them`) changes
  `leafpeek/builtin/player_shop.py` so that the seller's name is `None` whenever anything (the mouse, for example) covers
  it. At 8bc3014 the seller is already `None` when its line does not read as one text (`player_shop.py:161`).

Nothing here depends on their line numbers; what it depends on is said where it is used.

## Capability changes

- **Changed** `plugins/market-analyzer`: beside each row of another player's shop, on the game, how far its price is
  from the market price, as a signed percent, coloured from green (below) through black (at the market price) to red
  (above), on a white backing. The panel counts the good and bad deals among the rows on screen. Four settings:
  `show_deals`, `good_deal_percent`, `bad_deal_percent`, `lookback_days`. The green box it drew around cheaper rows goes:
  outlines belong to the Debugger (the epic's request). Its gap "Equipment is never marked cheaper" becomes "Equipment
  gets no percent". The web page is unchanged except that its "Usual" number is labelled "last 7 days", so that it is not
  taken for the overlay's market price, which can look back another number of days.
- **Changed** `apps/overlay`: text drawn on the game can have a backing of a colour the program chooses, drawn solid,
  instead of the usual dark one. This is part of the plugin contract (`docs/plugins.md`), not only of `Overlay`.

No taxonomy changes. "Market price" is the owner's word for what the code calls the usual price; the overlay's market
price is worked out by `prices.usual`, with the lookback and the leaving out described below.

## Problem

The owner's user story: "visually alert the user to good and bad deals when they see them". Today
(`leafpeek/plugins/market_analyzer/main.py:88-103`) the Market Analyzer marks only rows that are at least 1% cheaper
than usual (line 93), with a green box round the row (line 97) and a green "-N%" (line 98). Rows dearer than usual get
nothing, so a bad deal is not shown at all, and a row at the usual price looks the same as one with no usual price.
The week of prices is a constant (`prices.py:19`, used at lines 52, 59 and 79), and nothing can be turned off.

Two further problems with what is drawn today:

- The "-N%" is placed at the row's right edge plus 2 pixels (`main.py:98`): the row ends at x 204 of the window
  (`leafpeek/builtin/player_shop.py:44`, `ROW_PLACE = (5, 156, 199, 36)`), and the list's scroll bar runs from x 204 to
  229 (`player_shop.py:48`, `TRACK`), so the label lies on the scroll bar.
- Every text shape is drawn on a black backing at 65% (`leafpeek/platform/mac/overlay.py:37`; `leafpeek/overlay.py:56`
  says "Text on a dark background"). The owner wants black at 0%, which would be unreadable on it.

## Goals

1. Beside each row of another player's shop that has a market price: the signed percent between its price for one item
   and the market price, coloured by that percent.
2. The colour runs from black at 0% to full green at or beyond the good deal threshold, and to full red at or beyond
   the bad deal threshold, progressively in between, readable on the game whatever is behind it.
3. Settings: whether the deals are shown, the two thresholds, and the lookback period for the market price.
4. Shown whether the Debugger is on or off, and not in the way of the Debugger's outlines when both are on.

## Non-goals

- **The web page**: it keeps its numbers, all from the last 7 days, and its own rounding of "vs usual" (Python's
  `round`, `prices.py:93`). Only its "Usual" label changes (see "The web page" below). The page's "vs usual" and the
  overlay's label can therefore differ: the overlay looks back `lookback_days`, leaves the shop's own sales out, and
  rounds halves away from zero. The plugin architecture work replaces the page later, and can bring the two together.
  The configuration spec's note that `lookback_days` "replaces `WEEK`" is read as: replaces it for the overlay's market
  price only.
- **The player's own shop**: no percent beside its rows. The request names "another player's shop"; the market value
  of the player's own items while setting up is the sibling part
  (`2026-12-08-market-analyzer-overlay-the-market-value-of-the-inventory-item-under-the-mouse-…`).
- **Equipment**: no percent, as today (`main.py:90`): its price depends on stats that are not read.
- **NPC shops** (`shop`): not player shops, and no market data.
- **How the market price is worked out**, beyond two changes: its rules stay as the Market Analyzer's spec set them
  (`docs/work/2026-12-06-market-analyzer-…/2026-12-06-the-market-analyzer-plugin-…/spec/spec.md`, "The usual price";
  `prices.py:50-63`): 10 sales or 3 shops, the median with joke prices left out, a shop's own listings left out of what
  its rows are judged against. The two changes, for the overlay only: the length of time it looks back, and the shop's
  own sales are left out too.
- **Hiding the whole plugin**: that is the `shown` setting every plugin gets from the configuration part.
- **Other overlays' text backings**: every other text stays on the dark backing.
- **Browser pictures**: the player-shop window is not read from a browser's pictures yet (`player_shop.py:105`), so
  nothing shows there.

## Design

### The market price

The market price of a row is `prices.usual(store, name, now, leave_out=seller, days=L)` (`prices.py:50`), where L is
`lookback_days` and `seller` is the shop's seller (see "Whose shop it is"). `usual` gains `days`, 7 by default, so the
page's calls (`prices.py:80`) are unchanged:

- **Sales**: those of the last L days, leaving out the sales of the shop being judged (`seller != leave_out`;
  `store.sales` already gives each sale's seller, `store.py:98-99`). When there are 10 or more, the median of those over
  the shortest window that holds 10, the windows being 1, 3 and 7 days when shorter than L, and then L itself. L = 7
  gives 1, 3, 7 (as today); L = 2 gives 1, 2; L = 30 gives 1, 3, 7, 30. Its description reads "sold, last N day(s)" as
  today.
- **Listings**: otherwise, each shop's newest listing of the item from the last L days, from 3 or more shops, the
  row's own shop left out (as today, `prices.py:58-62`).
- **Otherwise none**, and the row gets nothing.

With `leave_out` None (the page), no sale is left out, so the page's usual price is as today. `WEEK` stays for the page
(`prices.py:79`). The plugin's cache of market prices (`main.py:69-76`, kept until the next write) is keyed by name,
seller and L, so a change of `lookback_days` is used at the next drawing without a write to the store.

### The percent

`percent = (each − market) × 100 / market`, worked out in that order (so that 1025 against 1000 is exactly 2.5,
where `(1025 / 1000 − 1) × 100` gives 2.4999…), where `each` is the row's price for one item (`visits.Row.each`, the
bundle's price divided by the items per bundle, `visits.py:28-30`), so a stack is judged per item. Rounded to a whole
number, halves away from zero (−2.5 gives −3, 2.5 gives 3, 0.4 gives 0, −0.4 gives 0). The result is a whole number
(Python `int`), so it is never −0. Written with its sign only when it is not 0: `-12%`, `+8%`, `0%` (never `-0%` or
`+0%`).

One function in `prices.py` (`percent(each, market) -> int`) does this; only the overlay uses it.

### Whose shop it is

The seller's name is `None` when it is not read (anything covering it, such as the mouse). The shop's seller is:

- the seller read now, when it is read;
- otherwise the open visit's seller (`analyzer.visits.open.seller`), while a visit is open and the title, when read, is
  that visit's title. `rows()` calls `step()` first (`main.py:81`), so the open visit is up to date. A visit stays open
  for `GONE` (2 seconds, `visits.py:11`) after the last picture whose seller was read, then ends (`visits.py:130-131`);
- otherwise unknown.

When the seller is unknown, no row gets a label and the panel's shop row is the neutral
`A player's shop (seller not read)` in `#c0c0c0`. When it is known, the shop is the player's own when
`visits.own(seller, player)` is true (`visits.py:53-57`); when the character's name is not known yet the shop counts as
another's, as today.

### Which rows get a label

Only while the `player_shop` value is visible and its area is known (as today, `main.py:84-87`), with `show_deals` on,
the seller known, and the shop not the player's own. Then a row gets a label when all of these hold:

- it is read (not `None`) and has a `place`, or it is unread but stands in for a remembered row (below);
- it is not sold (a sold row cannot be bought);
- its category is not `Equip`;
- it has a market price;
- its label fits inside the window's area (see "Where the label goes").

Every other row gets nothing: no label, no placeholder.

**A row under the mouse.** The mouse over a row leaves it unread (`None`). The plugin remembers, for the shop on screen,
the row last read at each place (and its `place`), and the list's `first_row_visible` and `last_row_visible`. The list
has not moved when all of these hold against what is remembered: the same seller, the same number of places, the same
`first_row_visible` and `last_row_visible` (None counts as a value, so None and None are the same), at least one place
read both now and in the memory, every row read now the same as the one remembered at its place (name, price, items per
bundle, stock and sold), and the rows read now **not** also the same as the remembered ones shifted by any number of
places from 1 to one less than the number of places, up or down (a shift is ruled out only by a pair of read rows that
differ; a shift that compares no pair is not ruled out). The last condition is needed because in the middle of a long
list both scroll values are False before and after a one-row scroll (`player_shop.py:185-188`), so with runs of
identical rows the read rows can match their remembered places after a scroll. While it has not moved,
an unread place stands in for its remembered row, which is judged as a read row would be, with today's settings and
market price; so its label stays. When the list has moved, the memory is replaced by what is read now, and an unread
place has no remembered row (so no label). A place read now always updates the memory.

### Where the label goes

The player-shop window has its rows on the left, the list's scroll bar from x 204 to 229, a 7-pixel border, and then
the chat box, white, from x 237 (measured on capture-20261208-123008: x 229 to 236 is the border, 237 onward is
`255,255,255` from y 158 to 369). The label goes in the chat box, level with its row:

- **left** edge at x = row's x + row's width + 35 (239 in the window), in the game's interface pixels, times the
  area's scale, from the area's corner;
- **top** at the row's middle less 0.6 × the text size, so that it is centred on the row;
- **size** 10 × scale × the player's text size, as today (`main.py:98`).

So it never covers the row or the scroll bar, and never meets the Debugger's outline and number, which are inside the
row (`leafpeek/plugins/debugger/main.py:30-34`). The lowest row's label runs a few pixels past the chat box's bottom;
its own backing keeps it readable there.

**It must fit.** A plugin is not told the picture's size, but the core reads the window only when all of its area
(512 × 400 interface pixels, `player_shop.py`'s `AreaSpec(0, 0, 512, 400)`, not cut) is inside the picture
(`leafpeek/engine/analysis.py:45-46` gives `off_screen` otherwise), so a label inside the window's area is inside the
picture. A label is drawn only when its box lies inside the area: its right edge, left + letters × 0.6 × size, at most
the area's x + width, and its bottom, top + 1.2 × size, at most the area's y + height (0.6 and 1.2 are a monospaced
font's letter width and line height for its size, a little more than the Mac overlay's font needs). Otherwise that row
has no label; the others still do. With the window as measured this does not happen at text sizes the host allows (up to
2.5, `host/host.py:21`); it guards against another layout.

### Readable on the game: a solid backing

`Text` (`leafpeek/overlay.py:55`) gains `background: str | None = None`. None keeps today's black at 65%. A colour
(`#rrggbb`, checked like `colour`) is drawn solid, as the text's backing, on the Mac overlay
(`leafpeek/platform/mac/overlay.py:35-41`). The label's backing is `#ffffff`, the chat box's own white, so it looks
like part of the window and hides chat text beneath it.

Carrying it through: the host rebuilds shapes from a plugin's message and again from the view on the overlay's side
(`leafpeek/host/plugins.py:100-111`, `leafpeek/host/screen.py:139`). `asdict` alone would write `"background": null` for
a text without one, but every shape is written through `shape_message` (`leafpeek/plugin.py`, used by `Plugin.drawing`
and `Drawing.to_json`), which leaves the key out, so such a text's message is exactly as before. `_sound`
(`host/plugins.py:128-134`) refuses `null` today, so the host still accepts `null` for `background` only (meaning none; the plan does this in `Drawing.of`, leaving
`_sound` as it is) and checks any other value as a colour. A plugin of
another language may leave the key out.

**Part of the plugin contract.** `docs/plugins.md` says so where it names the shapes (line 57: `Text` may have a
`background`) and in the `draw` message's example (lines 89-93: a `text` shape with `"background": "#ffffff"`), stating
that a missing or `null` background is the dark one. Design 12.8 says so too.

### The colour

With `g` the good deal threshold (negative or 0) and `b` the bad deal threshold (positive or 0), and `p` the rounded
percent:

- `p = 0`: black, `#000000`.
- `p < 0`: `t = min(1, p / g)` (1 when `g` is 0); the colour is `#008a00` times `t`. Full green at or beyond `g`.
- `p > 0`: `t = min(1, p / b)` (1 when `b` is 0); `#d00000` times `t`. Full red at or beyond `b`.

Each channel is the full colour's channel times `t`, rounded to the nearest whole number with halves rounded up
(`floor(channel × t + 0.5)`; the channel values are never negative, so up and away from zero are the same). Python's
`round` is not used, as it rounds halves to even: with `g` −4, `-1%` gives 138 × 0.25 = 34.5, which is 35 (`#002300`),
not 34.

The rounded percent is used, so that two labels reading the same are the same colour. Every colour on the way is
darker than its full one, and the full ones have a contrast of 4.5:1 (`#008a00`) and 5.7:1 (`#d00000`) against white, so
every label is readable on its backing. Examples with the defaults (−10, 10): `-5%` is `#004500`, `-10%` and `-40%` are
`#008a00`, `+3%` is `#3e0000`, `+10%` and `+200%` are `#d00000`.

### The settings

Declared in `leafpeek/plugins/market_analyzer/plugin.yaml` as the configuration part's table gives them, read from
`plugin.settings` where they are used, so a change applies at the next drawing:

| Setting | Type, default, limits | Description (written in the file) |
|---|---|---|
| `show_deals` | boolean, true | Show beside each row of another player's shop how far its price is from the market's. |
| `good_deal_percent` | integer, -10, from -100 to 0 | A price this far below the market price, or further, is a good deal, shown in full green. |
| `bad_deal_percent` | integer, 10, from 0 to 1000 | A price this far above the market price, or further, is a bad deal, shown in full red. |
| `lookback_days` | integer, 7, from 1 to 30 | Days of prices used to work out an item's market price on the game (the web page always uses 7). |

`good_deal_percent` must be below `bad_deal_percent` (the configuration part's rule). With the limits above that fails
only when both are 0; then both defaults are used, the plugin's log says so once per change, and its panel shows a red
row while it lasts: `good_deal_percent must be below bad_deal_percent; using -10 and 10`.

### Good and bad deals

A labelled row is a **good deal** when `p < 0` and `p <= g`, and a **bad deal** when `p > 0` and `p >= b`. So 0% is
never either, also when a threshold is 0: with `g` 0, `-1%` is a good deal and `0%` is not.

### The panel

- Another player's shop: `<seller>'s shop: N good deals, M bad deals on screen`, counting the labelled rows now on
  screen (rows scrolled out of sight are not counted); "deal" when the number is 1, "deals" otherwise. With
  `show_deals` off: `<seller>'s shop`. In `#40ff80` as today.
- The player's own: `Your shop`, in its own colour as today (`main.py:100-101`), without counts.
- Seller unknown: `A player's shop (seller not read)`, in `#c0c0c0`, without counts.
- The first row (`Market Analyzer: N shop visits, M listings kept`) stays.

### The web page

`web/index.html:110` labels the summary's first number `Usual`; it becomes `Usual, last 7 days`. Nothing else on the
page changes: the line under the numbers (`index.html:114`) already says "Last 7 days".

### Words elsewhere

"Cheaper than usual" becomes the deals: the Market Analyzer's line in `README.md:112` ("marks items cheaper than
usual") and `docs/plugins.md:11` ("items cheaper than usual marked on the game") say that it shows beside each row of
another player's shop how far its price is from the market price, green for good deals and red for bad ones; `main.py`'s
docstring (lines 1-2) says the same.

### With the Debugger

The Market Analyzer draws the same whether the Debugger is on or off: nothing it draws depends on another plugin. With
both on, the Debugger's outline and number sit in the row and the label in the chat box beside it. The Debugger's own
part (hiding its player-shop outlines by a setting) is its sibling item.

## Acceptance criteria

Automatic tests unless marked. "A shop" is another player's, with its seller read and a market price for its items,
unless said.

1. **The percent**: a row at 900 each against a market price of 1000 is labelled `-10%`; at 1000, `0%`; at 1,080,
   `+8%`. A row of 10 per bundle at 9,000 against 1000 each is `-10%`. Halves, away from zero: 975 against 1000
   (−2.5) is `-3%`, 1025 against 1000 (2.5) is `+3%`; 1004 against 1000 (0.4) is `0%`; 996 against 1000 (−0.4) is `0%`
   (not `-0%`) and black.
2. **The colour**: with −10 and 10: `0%` → `#000000`, `-5%` → `#004500`, `-10%` and `-40%` → `#008a00`, `+3%` →
   `#3e0000`, `+10%` and `+200%` → `#d00000`. With `good_deal_percent` 0: `-1%` → `#008a00`. With `bad_deal_percent` 0:
   `+1%` → `#d00000`. With `good_deal_percent` −4: `-1%` → `#002300` (a half, rounded up).
3. **The label's shape**: a `Text` with `background` `#ffffff`; for a row at `place` (5, 196, 199, 36) in an area at
   (100, 50) of scale 2 with text size 1: x = 100 + (5 + 199 + 35) × 2 = 578, top = 50 + (196 + 18) × 2 − 0.6 × 20 =
   466, size 20.
4. **It must fit**: in an area too small for a row's label (the area's width or height made smaller than the label's
   right or bottom edge by a pixel), that row has no label and the panel does not count it; a row whose label fits, in
   the same shop, still has its label.
5. **No outline**: the Market Analyzer draws no `Box` on a player shop's rows (only `Text` labels).
6. **Rows with nothing**: an unread row (`None`) with nothing remembered at its place, a row without `place`, a sold
   row, an `Equip` row, and a row whose item has fewer than 10 sales and fewer than 3 other shops in the lookback get no
   label; the other rows of the same shop still do.
7. **The player's own shop**: with `character_name_folded` matching the seller (capital I as lowercase l), no row gets
   a label and the panel says `Your shop` without counts. With no character name known, the same shop gets labels.
8. **`show_deals` off**: no labels, and the panel row is `<seller>'s shop`; turned on again (a `settings` message),
   labels return at the next drawing.
9. **The panel's counts**: a shop with rows at −15%, −10%, −3%, 0%, +10%, +20%, and one row with no market price, says
   `2 good deals, 2 bad deals on screen` with the defaults. With `good_deal_percent` 0 and `bad_deal_percent` 10, a
   shop with rows at −1%, 0% and +5% says `1 good deal, 0 bad deals on screen` (0% is not a good deal); with
   `good_deal_percent` −10 and `bad_deal_percent` 0, rows at −5%, 0% and +1% say `0 good deals, 1 bad deal on screen`.
10. **Lookback**: with sales and listings only 5 days old, a row has a market price at `lookback_days` 7 and none at
    3. Changing `lookback_days` from 7 to 3 while the plugin runs (a `settings` message, no write to the store) changes
    the label at the next drawing. With 10 sales spread over 20 days, `lookback_days` 30 finds the price "sold, last 30
    days", and 7 does not use them. The windows tried are 1, 3, 7 for 7; 1, 2 for 2; 1, 3, 7, 30 for 30. The page's
    usual price (`prices.item`) for the same store and time is the same at `lookback_days` 3 as at 7.
11. **The shop's own sales are left out**: an item with 10 sales in the last day, 6 of them from the shop being judged
    and 4 from others, and listings from fewer than 3 other shops, has no market price for that shop's rows (4 sales
    are too few); for another shop's rows, whose own sales are none of them, the 10 sales give the price.
12. **Seller not read**: a shop whose seller was read in one drawing and is `None` in the next (within 2 seconds, with
    the same title) keeps its labels, judged as the same seller's (its own listings and sales left out), and the panel
    names that seller. A shop whose seller has not been read since it opened (no open visit), or once the visit has
    ended (2 seconds after the seller was last read), gets no labels and the panel row
    `A player's shop (seller not read)`. A `None` seller with a title read that is not the open visit's title is
    unknown too.
13. **A row under the mouse**: a shop read with all rows, then with one row `None` and every other row and both
    `first_row_visible` and `last_row_visible` the same, keeps that row's label (same text, colour and place) and its
    count in the panel. If instead another row reads differently, or `first_row_visible` or `last_row_visible`
    changes, or the number of places changes, the unread row has no label. With 6 places remembered as
    `[X, X, X, Y, Y, Y]` and then read as `[X, X, None, Y, Y, Y]` (scroll values unchanged), place 2 has no label,
    since the rows read also match the memory shifted by one place; and when no place is read both now and in the
    memory, no remembered label is drawn.
14. **Bad thresholds**: with `good_deal_percent` 0 and `bad_deal_percent` 0, colours use −10 and 10, the panel has the
    red row naming them, and the plugin's log has the line once.
15. **The backing through the host**: a plugin's `text` shape with `"background": "#ffffff"` and one with
    `"background": null` both pass `Drawing.of`, and survive the view and `Drawing.of` again on the overlay's side
    unchanged; `"background": "white"` is refused, as a bad `colour` is.
16. **The page**: its summary's first number is labelled `Usual, last 7 days`; its "vs usual" values are as at
    8bc3014 for the same store and time (Python's `round`, 7 days, no sales left out).
17. **On the game** (the owner, by hand, on the running game): in another player's shop, each row's label sits in the
    white chat box level with its row, readable, with the Debugger on and off; the colours run from green through black
    to red as in criterion 2; the mouse over a row keeps its label; turning `show_deals` off in
    `~/LeafPeekData/settings/plugins/market_analyzer.yaml` removes them within about 3 seconds.
18. `.venv/bin/pytest` passes, `.venv/bin/leafpeek check-rules leafpeek/` exits 0, and these say what is above:
    `docs/plugins.md` (line 11, the Market Analyzer's line; line 57 and the `draw` message's example, `background` as
    part of the plugin contract), `README.md:112`, `main.py`'s docstring (lines 1-2), design 12.8, and the two
    capability records.

## Risks and limits

- **The label covers the start of chat lines.** The chat box is the only plain space beside the rows; each label is
  a few letters wide, chat lines go on to its right, and `show_deals` turns them off. Accepted.
- **Large text sizes.** The label grows with the player's text size, up to 2.5 times (`host/host.py:21`): then it is
  25 pixels tall per scale (about 30 with its backing) in rows 40 apart, wider (`+200%` about 75 pixels), and covers
  more of the chat box; the lowest row's backing goes further past the chat box's bottom, toward the window's edge.
  Labels of neighbouring rows do not overlap each other at any size the host allows, but at the largest sizes they
  cover more of the chat and come close to one another. Accepted as a limit; the player chose the size.
- **The chat box's place was measured on one shop window at one size** (capture-20261208-123008, 1366 × 768, scale
  1). The window's layout is the reader's (`player_shop.py:39-48`), so it scales with it; a different layout (another
  game update) would move the labels, but the solid backing keeps them readable wherever they fall, and a label that
  would leave the window's area is not drawn.
- **A seller's own name not read yet**: their own shop gets labels until the character's name is read. The Debugger
  and the Market Analyzer take the last name read, also while the status bar is hidden (`main.py:30-34`), so this lasts
  only until the first read of a session.
- **The seller covered for long.** With the mouse on the seller's name for more than 2 seconds the visit ends and the
  labels go until it is read again. And for up to 2 seconds after one shop closes, another shop opened with its seller
  covered and its title covered or the same would be judged as the first one's (its listings and sales left out, and
  "your shop" if the first was). Both are short; accepted.
- **A row under the mouse when the list has moved unseen.** The scroll values often do not show a scroll (both False
  in the middle of a long list), so the kept label rests on the rows read. A scroll by fewer places than the window
  shows leaves the rows read the same as the memory at that scroll's shift (each row reading as it did), so that shift
  is not ruled out and no remembered label is drawn: for such scrolls the risk is a label withheld, never a wrong one.
  Labels are withheld whenever rows repeat so that some shift cannot be ruled out (runs of identical rows, or so few
  rows read that a shift compares none); the row gets its label again once the mouse moves off it and it is read. A
  wrong label remains possible only when, between two pictures, the list jumps by the whole window or more (the scroll
  bar dragged), the scroll values stay the same, every row read in the new part is the same as the one remembered at
  its place, and every smaller shift is ruled out by the rows read. That needs a part of the list repeating the
  remembered one place for place; accepted.
- **Few observations**: with 3 shops a market price can rest on three listings; that is the existing rule, not this
  part's. The percent is only as good as it.
- **The page and the overlay can differ** for the same listing: other days looked back, the shop's own sales, and
  rounding. The page's "Usual, last 7 days" says which it is. The plugin architecture work replaces the page.
- **The configuration part is not built yet**; this part waits for it (blocked-by). If it changes the declared names or
  limits, this spec follows them.

## Changes after spec review 1

Spec review 1 (adversarial-spec-reviewer) said NOT DONE; the orchestrator's decisions (comment of 2026-12-08T20:46:49Z)
are applied here:

- **The page is left alone** (the smaller version). The overlay's market price follows `lookback_days`; the page keeps
  7 days and its rounding, and its "Usual" is labelled "last 7 days". Removed: the old criterion 2 ("the page agrees")
  and the claim that the label and the page's "vs usual" always agree; `prices.item` no longer takes the lookback; the
  page's line under the numbers is not changed. `lookback_days` replaces `WEEK` for the overlay only. The page's cache
  key no longer matters, as the page does not depend on any setting. New criterion 16.
- **Seller not read**: the open visit's seller is used while the visit is open (and its title, when read, matches);
  otherwise no labels and a neutral panel row. New section "Whose shop it is", criterion 12, and a risk.
- **The shop's own sales are left out** of its market price, as its listings were (`seller != leave_out`). Criterion 11.
- **Deal counts are strict**: good when `p < 0` and `p <= g`, bad when `p > 0` and `p >= b`. New section "Good and bad
  deals"; criterion 9 gains the 0-threshold cases.
- **The row under the mouse keeps its last label** while the list has not moved (the other rows read the same, the
  scroll bar's two values unchanged). Section "Which rows get a label", criterion 13, and a risk.
- **No label unless it fits** inside the window's area, which is inside the picture whenever it is read. Section
  "Where the label goes", criterion 4.
- **The panel says the counts are for the rows on screen** ("… on screen").
- Notes: line numbers corrected to 8bc3014 (the old ones in `main.py` were one too far, from the uncommitted tree, and
  `visits.Row.each` is at `visits.py:28-30`); `README.md:112`, `docs/plugins.md:11` and `main.py`'s docstring are in
  criterion 18; the colour channels' rounding is named (halves up, not Python's `round`), with an example in criterion
  2; `0%` is never written `-0%` (criterion 1); the old criterion 13 ("without the Debugger"), which could not fail, is
  dropped; the overlap at large text sizes is stated as a limit; `background` is documented as part of the plugin
  contract in `docs/plugins.md`.
- Left to other items: unknown shape keys across versions (the plugin architecture item); market-price rules across
  servers, old listings, one shop supplying all sales, and sale times (the Market Analyzer epic).

## Changes after plan review 1

Plan review 1 found that the rule for "the list has not moved" let a one-row scroll pass unseen: in the middle of a
long list both scroll values are False before and after it (`player_shop.py:185-188`), so with runs of identical rows
one row's kept label could stand beside another. The orchestrator's decision is applied here:

- **"Which rows get a label"**: the list counts as not moved only when at least one place is read both now and in the
  memory, the rows read match their remembered places, and they do not also match the memory shifted by 1 up to one
  less than the number of places, either way. Otherwise no remembered label is drawn.
- **Criterion 13** gains the `[X, X, X, Y, Y, Y]` case and the case with no place read in both.
- **The risk "A row under the mouse when the list has moved unseen"** no longer says it needs an unreadable scroll
  bar. It now says what remains: a scroll by fewer places than the window shows can no longer keep a wrong label, only
  withhold one where rows repeat; a wrong label needs a jump of the whole window or more to rows that read the same
  place for place.
- **"Carrying it through"** says where the `null` background is accepted (`Drawing.of`; `_sound` unchanged), to agree
  with the plan.
- **A text with no backing is sent with no `background` key at all**, not `"background": null` (implement departure 2,
  through `shape_message` in `leafpeek/plugin.py`), so every other message is exactly as before. The host still
  accepts `null`.
