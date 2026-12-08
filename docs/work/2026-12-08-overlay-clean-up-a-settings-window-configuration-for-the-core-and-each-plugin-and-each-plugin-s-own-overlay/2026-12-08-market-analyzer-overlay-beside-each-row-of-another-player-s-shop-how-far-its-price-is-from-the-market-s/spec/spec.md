# Spec: beside each row of another player's shop, how far its price is from the market's

Part of the epic "Overlay clean-up" (the parent folder). It needs the configuration part
(`2026-12-08-configuration-for-the-core-and-each-plugin-…`), which brings `plugin.settings` and the `settings` message;
this part declares and uses the Market Analyzer's four settings that table names "the deals part".

Line numbers are of commit 8bc3014. Another item (the player's own shop compared while open) is changing
`leafpeek/plugins/market_analyzer/main.py` and `visits.py` without committing yet; it moves `main.py`'s lines below 6
down by one and changes nothing this spec relies on.

## Capability changes

- **Changed** `plugins/market-analyzer`: beside each row of another player's shop, on the game, how far its price is
  from the market price, as a signed percent, coloured from green (below) through black (at the market price) to red
  (above), on a white backing. Four settings: `show_deals`, `good_deal_percent`, `bad_deal_percent`, `lookback_days`.
  The green box it drew around cheaper rows goes: outlines belong to the Debugger (the epic's request). Its gap "Equipment
  is never marked cheaper" becomes "Equipment gets no percent".
- **Changed** `apps/overlay`: text drawn on the game can have a backing of a colour the program chooses, drawn solid,
  instead of the usual dark one.

No taxonomy changes. "Market price" is the owner's word for what the code and the page call the usual price; it is the
same number, worked out by `prices.usual`.

## Problem

The owner's user story: "visually alert the user to good and bad deals when they see them". Today
(`leafpeek/plugins/market_analyzer/main.py:88-103`) the Market Analyzer marks only rows that are at least 1% cheaper
than usual (line 94), with a green box round the row (line 98) and a green "-N%" (line 99). Rows dearer than usual get
nothing, so a bad deal is not shown at all, and a row at the usual price looks the same as one with no usual price.
The week of prices is a constant (`prices.py:19`, used at lines 52, 59 and 79), and nothing can be turned off.

Two further problems with what is drawn today:

- The "-N%" is placed at the row's right edge plus 2 pixels (`main.py:99`): the row ends at x 204 of the window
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

- **The player's own shop**: no percent beside its rows. The request names "another player's shop"; the market value
  of the player's own items while setting up is the sibling part
  (`2026-12-08-market-analyzer-overlay-the-market-value-of-the-inventory-item-under-the-mouse-…`).
- **Equipment**: no percent, as today (`main.py:91`): its price depends on stats that are not read.
- **NPC shops** (`shop`): not player shops, and no market data.
- **How the market price is worked out**: its rules stay as the Market Analyzer's spec set them
  (`docs/work/2026-12-06-market-analyzer-…/2026-12-06-the-market-analyzer-plugin-…/spec/spec.md`, "The usual price";
  `prices.py:50-63`): 10 sales or 3 shops, the median with joke prices left out, a shop's own rows left out of what its
  rows are judged against. Only the length of time it looks back changes.
- **The rest of the web page's numbers** (averages, lowest and highest, history and its Week/3 days/24h buttons, the
  listings): they stay at 7 days. Only the usual price and "vs usual", which come from the same function as the
  overlay, follow `lookback_days`.
- **Hiding the whole plugin**: that is the `shown` setting every plugin gets from the configuration part.
- **Other overlays' text backings**: every other text stays on the dark backing.
- **Browser pictures**: the player-shop window is not read from a browser's pictures yet (`player_shop.py:105`), so
  nothing shows there.

## Design

### The market price

The market price of a row is `prices.usual(store, name, now, leave_out=seller)` (`prices.py:50`), with the 7 days
replaced by `lookback_days` (call it L):

- **Sales**: those of the last L days. When there are 10 or more, the median of those over the shortest window that
  holds 10, the windows being 1, 3 and 7 days when shorter than L, and then L itself. L = 7 gives 1, 3, 7 (as today);
  L = 2 gives 1, 2; L = 30 gives 1, 3, 7, 30. Its description reads "sold, last N day(s)" as today.
- **Listings**: otherwise, each shop's newest listing of the item from the last L days, from 3 or more shops, the
  row's own shop left out (as today, `prices.py:58-62`).
- **Otherwise none**, and the row gets nothing.

`WEEK` stays for the page's other numbers (`prices.py:79`). `prices.item` takes L too, for its usual price and its
listings' `vs_usual`, and gives it in its summary as `lookback_days`; the page's line under the numbers (today
`Usual price: <how>. Last 7 days, price of one item.`, `web/index.html:114`) becomes
`Usual price: <how>, from the last N days. Other numbers: last 7 days, price of one item.` The plugin's cache of market prices (`main.py:69-76`, kept until the next write) is also emptied
when L changes.

### The percent

`percent = (each − market) × 100 / market`, worked out in that order (so that 1025 against 1000 is exactly 2.5,
where `(1025 / 1000 − 1) × 100` gives 2.4999…), where `each` is the row's price for one item (`visits.Row.each`, the bundle's
price divided by the items per bundle, `visits.py:36-38`), so a stack is judged per item. Rounded to a whole number,
halves away from zero (−2.5 gives −3, 2.5 gives 3, 0.4 gives 0). Written with its sign: `-12%`, `+8%`, `0%`.

One function in `prices.py` does this, and the page's `vs_usual` (`prices.py:93`, today Python's `round`, which rounds
halves to even) uses it too, so a row's label and its "vs usual" on the page always agree.

### Which rows get a label

Only while the `player_shop` value is visible and its area is known (as today, `main.py:84-87`), with `show_deals`
on, and the shop is not the player's own (`visits.own(seller, player)` is not true; when the character's name is not
known yet the shop counts as another's, as today). Then a row gets a label when all of these hold:

- it is read (not `None`) and has a `place`;
- it is not sold (a sold row cannot be bought);
- its category is not `Equip`;
- it has a market price.

Every other row gets nothing: no label, no placeholder.

### Where the label goes

The player-shop window has its rows on the left, the list's scroll bar from x 204 to 229, a 7-pixel border, and then
the chat box, white, from x 237 (measured on capture-20261208-123008: x 229 to 236 is the border, 237 onward is
`255,255,255` from y 158 to 369). The label goes in the chat box, level with its row:

- **left** edge at x = row's x + row's width + 35 (239 in the window), in the game's interface pixels, times the
  area's scale, from the area's corner;
- **top** at the row's middle less 0.6 × the text size, so that it is centred on the row;
- **size** 10 × scale × the player's text size, as today (`main.py:99`).

So it never covers the row or the scroll bar, and never meets the Debugger's outline and number, which are inside the
row (`leafpeek/plugins/debugger/main.py:30-34`). The lowest row's label runs a few pixels past the chat box's bottom;
its own backing keeps it readable there.

### Readable on the game: a solid backing

`Text` (`leafpeek/overlay.py:55`) gains `background: str | None = None`. None keeps today's black at 65%. A colour
(`#rrggbb`, checked like `colour`) is drawn solid, as the text's backing, on the Mac overlay
(`leafpeek/platform/mac/overlay.py:35-41`). The label's backing is `#ffffff`, the chat box's own white, so it looks
like part of the window and hides chat text beneath it.

Carrying it through: the host rebuilds shapes from a plugin's message and again from the view on the overlay's side
(`leafpeek/host/plugins.py:100-111`, `leafpeek/host/screen.py:139`), and `asdict` writes `"background": null` for a text
without one (`leafpeek/plugin.py:180`, `host/plugins.py:115`). `_sound` (`host/plugins.py:128-134`) refuses `null`
today, so it accepts `null` for `background` only (meaning none) and checks any other value as a colour. A plugin of
another language may leave the key out.

`docs/plugins.md` (the shapes) and design 12.8 say so.

### The colour

With `g` the good deal threshold (negative or 0) and `b` the bad deal threshold (positive or 0), and `p` the rounded
percent:

- `p = 0`: black, `#000000`.
- `p < 0`: `t = min(1, p / g)` (1 when `g` is 0); the colour is `#008a00` times `t`, each channel rounded to a whole
  number. Full green at or beyond `g`.
- `p > 0`: `t = min(1, p / b)` (1 when `b` is 0); `#d00000` times `t`. Full red at or beyond `b`.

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
| `good_deal_percent` | integer, -10, from -100 to 0 | A price this far below the market price, or further, is shown in full green. |
| `bad_deal_percent` | integer, 10, from 0 to 1000 | A price this far above the market price, or further, is shown in full red. |
| `lookback_days` | integer, 7, from 1 to 30 | Days of prices used to work out an item's market price. |

`good_deal_percent` must be below `bad_deal_percent` (the configuration part's rule). With the limits above that fails
only when both are 0; then both defaults are used, the plugin's log says so once per change, and its panel shows a red
row while it lasts: `good_deal_percent must be below bad_deal_percent; using -10 and 10`.

### The panel

- Another player's shop: `<seller>'s shop: N good deals, M bad deals`, counting labelled rows at or below `g` and at
  or above `b`. With `show_deals` off: `<seller>'s shop`. In `#40ff80` as today.
- The player's own: `Your shop`, in its own colour as today (`main.py:101`), without counts.
- The first row (`Market Analyzer: N shop visits, M listings kept`) stays.

### With the Debugger

The Market Analyzer draws the same whether the Debugger is on or off: nothing it draws depends on another plugin. With
both on, the Debugger's outline and number sit in the row and the label in the chat box beside it. The Debugger's own
part (hiding its player-shop outlines by a setting) is its sibling item.

## Acceptance criteria

Automatic tests unless marked. "A shop" is another player's, with a market price for its items, unless said.

1. **The percent**: a row at 900 each against a market price of 1000 is labelled `-10%`; at 1000, `0%`; at 1,080,
   `+8%`. A row of 10 per bundle at 9,000 against 1000 each is `-10%`. Halves, away from zero: 975 against 1000
   (−2.5) is `-3%`, 1025 against 1000 (2.5) is `+3%`; 1004 against 1000 (0.4) is `0%`.
2. **The page agrees**: for the same store and time, the page's `vs_usual` for a listing equals the number in the
   overlay's label for that row, including at −2.5 and 2.5; the page's line under the numbers names `lookback_days`.
3. **The colour**: with −10 and 10: `0%` → `#000000`, `-5%` → `#004500`, `-10%` and `-40%` → `#008a00`, `+3%` →
   `#3e0000`, `+10%` and `+200%` → `#d00000`. With `good_deal_percent` 0: `-1%` → `#008a00`. With `bad_deal_percent` 0:
   `+1%` → `#d00000`.
4. **The label's shape**: a `Text` with `background` `#ffffff`; for a row at `place` (5, 196, 199, 36) in an area at
   (100, 50) of scale 2 with text size 1: x = 100 + (5 + 199 + 35) × 2 = 578, top = 50 + (196 + 18) × 2 − 0.6 × 20 =
   466, size 20.
5. **No outline**: the Market Analyzer draws no `Box` on a player shop's rows (only `Text` labels).
6. **Rows with nothing**: an unread row (`None`), a row without `place`, a sold row, an `Equip` row, and a row whose
   item has fewer than 10 sales and fewer than 3 other shops in the lookback get no label; the other rows of the same
   shop still do.
7. **The player's own shop**: with `character_name_folded` matching the seller (capital I as lowercase l), no row gets
   a label and the panel says `Your shop` without counts. With no character name known, the same shop gets labels.
8. **`show_deals` off**: no labels, and the panel row is `<seller>'s shop`; turned on again (a `settings` message),
   labels return at the next drawing.
9. **The panel's counts**: a shop with rows at −15%, −10%, −3%, 0%, +10%, +20%, and one row with no market price, says
   `2 good deals, 2 bad deals` with the defaults.
10. **Lookback**: with sales and listings only 5 days old, a row has a market price at `lookback_days` 7 and none at
    3. Changing `lookback_days` from 7 to 3 while the plugin runs (a `settings` message, no write to the store) changes
    the label at the next drawing. With 10 sales spread over 20 days, `lookback_days` 30 finds the price "sold, last 30
    days", and 7 does not use them. The windows tried are 1, 3, 7 for 7; 1, 2 for 2; 1, 3, 7, 30 for 30.
11. **Bad thresholds**: with `good_deal_percent` 0 and `bad_deal_percent` 0, colours use −10 and 10, the panel has the
    red row naming them, and the plugin's log has the line once.
12. **The backing through the host**: a plugin's `text` shape with `"background": "#ffffff"` and one with
    `"background": null` both pass `Drawing.of`, and survive the view and `Drawing.of` again on the overlay's side
    unchanged; `"background": "white"` is refused, as a bad `colour` is.
13. **Without the Debugger**: the Market Analyzer's drawing for a state is the same whether or not the Debugger runs
    (it is a separate program; the test draws the Market Analyzer alone).
14. **On the game** (the owner, by hand, on the running game): in another player's shop, each row's label
    sits in the white chat box level with its row, readable, with the Debugger on and off; the colours run from
    green through black to red as in criterion 3; turning `show_deals` off in
    `~/LeafPeekData/settings/plugins/market_analyzer.yaml` removes them within about 3 seconds.
15. `.venv/bin/pytest` passes, `.venv/bin/leafpeek check-rules leafpeek/` exits 0, and `docs/plugins.md`, design 12.8
    and the two capability records say what is above.

## Risks

- **The label covers the start of chat lines.** The chat box is the only plain space beside the rows; each label is
  a few letters wide, chat lines go on to its right, and `show_deals` turns them off. Accepted.
- **The chat box's place was measured on one shop window at one size** (capture-20261208-123008, 1366 × 768, scale
  1). The window's layout is the reader's (`player_shop.py:39-48`), so it scales with it; a different layout (another
  game update) would move the labels, but the solid backing keeps them readable wherever they fall.
- **A seller's own name not read yet**: their own shop gets labels until the character's name is read. The Debugger
  and the Market Analyzer take the last name read, also while the status bar is hidden (`main.py:30-34`), so this lasts
  only until the first read of a session.
- **Few observations**: with 3 shops a market price can rest on three listings; that is the existing rule, not this
  part's. The percent is only as good as it.
- **The page's other numbers stay at 7 days** while its usual price follows `lookback_days`. The line under the page's
  numbers says which is which (`Usual price: <how>, from the last N days`), so the two are not taken for each other.
- **The configuration part is not built yet**; this part waits for it (blocked-by). If it changes the declared names or
  limits, this spec follows them.
