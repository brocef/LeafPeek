# Spec: the Market Analyzer's web page, made of UI parts

Line numbers are of commit 60e96ca6 (`item-icons`). `MA` stands for `leafpeek/plugins/market_analyzer`. "`row-values`" is the
branch of the item that shows each shop row's recorded value and market value; it waits for the owner.

## Capability changes

- Changed: `plugins/market-analyzer`. The page shows the shop open now, a list of every recorded item, one item in full, and the newest
  listings, with item icons.
- Changed: `apps/displays`. A plugin can send parts for web pages alone (`web_panel`), which a display finds in the view.
- Changed: `tools/plugins-web-page`. A plugin's page draws those parts when it sends them.

No taxonomy term changes.

## Problem

The Market Analyzer's page is an HTML file of its own (`MA/web/index.html`), in a frame, with its own colours and buttons. It has no icons,
and deals are shown by colour alone. The owner ruled plugin HTML out (design 12.5).

**One thing stands in the way.** A plugin has one `panel`, and the overlay draws it too (`leafpeek/host/screen.py:458`). If the page's parts
went there, the overlay's card would fill with tables and headings. The UI parts' own spec said that the page "needs nothing beyond this
spec"; it did not look at this.

### What today's page does, and where it goes

| Today (`MA/web/index.html`) | New page |
|---|---|
| Search field and button (line 24) | the same, first on the page |
| "Did you mean", up to 20 names (117) | the item list, showing only the names that match, all of them, in pages |
| Usual price and how it was found, averages, lowest, highest, listed, sold (112) | a one-row table of figures |
| Your last price, its age, or why there is none (103) | a column of that table |
| "Several of the game's items have this name" (132) | a line under the figures, in the tone `warning` |
| History chart: listed, sold, usual price; week, 3 days, 24 h (70, 135) | a `chart` with the same ranges |
| Current listings, cheapest first, with "vs usual" and "from 900K" (142) | a table, which the player can sort |
| Newest 30 listings (64) | a table in pages of 10, back to the first listing |
| The panel's rows, shown above the frame | "Last shop recorded", "Recorded so far", and any problem, under the search |

### What is lost

| Lost | Does it matter? |
|---|---|
| Listings after the 15 cheapest of one item (30 today) | Little. The table's title says so. It keeps the drawing inside the host's limits. |
| The date beside "your last price" | No: its age stays. |
| The bundle beside "your last price" ("700 for 299,999") | Little; the price for one stays. |
| Green and red on an equipment listing's percent | On purpose. The game marks no deal for equipment, since a shop does not show its stats. The percent stays, neutral. |
| The hovered item's verdict in words, and "Can't price …: its stats were not read" (the panel's lines, above the frame) | Kept: the first as a line under the open shop's table, the second beside the other problems, both while the mouse is on the item. Decided 2026-12-22, after round 1. |
| `data`, which any program could read from the view | Only the old page is known to read it. The release note says so. |

## What the owner asked for on 2026-12-21

| The owner's words | Today | Who brings it | Its place here |
|---|---|---|---|
| Current shop page contents | not on the page | `row-values` works it out | "Shop open now" |
| Recorded value | no | `row-values` | column Recorded |
| Current market value | no | `row-values` | column Market value, with what it rests on |
| Good/bad deal, "-12%" in green | on the game | `row-values` for the page | column Deal, a green ▼ or red ▲ chip |
| Inventory's market values while setting up a shop | no | the inventory item | the same section, retitled "Setting up your shop" |
| Equipment: a value for its stats | only the verdict on the game | the two-values item | the figure in Market value |
| Equipment: a value for a clean, average one | no | the two-values item | the small second line of that cell |

The last three are not built here. Their place needs no new part: a cell has a second line already (`note`), and a player who sets up a
shop has no other shop open, so one section serves both. Picture 6 shows the two values.

## Goals

- The page is made of UI parts alone, and `MA/web/` is gone.
- It shows everything in the two tables above, with an icon wherever an item is named.
- What the Market Analyzer draws on the game does not change.

## Non-goals

- How any price is worked out, except the item list's daily line (below), and what is recorded.
- The inventory's values, and the two values for equipment.
- The overlay's labels and card as parts: `2026-12-15-the-built-in-plugins-draw-with-ui-parts-and-tones`.
- Removing `Host.page()` and plugins' own pages for other plugins: the plugin-architecture item.

## Design

### 1. Parts for web pages alone: `web_panel`

The smallest addition that solves the problem above:

- **The `draw` message** may have `web_panel`, a list of parts like `panel`. `panel` stays what the overlay draws.
- **The kit:** `@plugin.web_panel`, a function that takes the state and gives parts. Clicks, typing and paging in it work as in the panel, and
  no id may be in both.
- **The host** checks it as it checks `panel`, and one drawing's limits count both together. Its places read "web panel 3, table, row 2". Items'
  icons, and hiding folders in texts (`leafpeek/host/plugins.py:444`), cover it too.
- **The view** holds `web_panel`, or `null` when the plugin sent none.
- **The web page** draws `web_panel` in place of `panel` on the plugin's page. The Overview's card keeps drawing `panel`.
- An error in the function shows on the plugin's page, and the panel and the shapes are still drawn.

| Other way | Why not |
|---|---|
| Send the parts in `panel` | changes the overlay's card |
| A mark on each part, "web only" | a new field on ten parts, and rules for parts inside parts |
| Folded sections, whose titles alone show on the overlay | still adds three titles to the card, and the page would start folded |

### 2. The page, in order

There are always these five parts, in this order. A part keeps what the player typed, opened or sorted only while its place stays the same
(`web/library/src/parts/Parts.tsx:34`), so nothing is put in or left out above another.

| # | Part | Holds |
|---|---|---|
| 1 | `input` `search` | placeholder "Search an item, for example Meat"; `value`: what was searched |
| 2 | `pairs` | "Last shop recorded" (`time`, form `age`); "Recorded so far"; "Problem" in the tone `bad`, for each problem the panel says |
| 3 | `section` "Shop open now" | the open shop |
| 4 | `section` "Items recorded" | the item list, or the item searched |
| 5 | `section` "Newest listings" | what was recorded last |

**Shop open now.** Title: "Larkmoor's shop · Scrolls and bits", or "Your shop · …". The title has no tone, since the library would write "info" before it. A `table`:

| Column | Cell |
|---|---|
| Item | `text`, `item` |
| Deal | `text` "-12%" as a `chip`: `good` with mark `down`, `bad` with mark `up`; `strength` 3 from the player's threshold on, 2 from half of it, else 1. "0%", and every percent in the player's own shop, also in an item opened there, is neutral. "SOLD" is an `info` chip. |
| Recorded | price for one; `note` "100 for 6,200" for a bundle |
| Market value | price for one; `note`: "listed by 8 shops". Without one, "–" and why: "too few prices yet", "depends on its stats", "several items have this name" |

- Deal stands second so that it is in view at 700 pixels.
- A row that is not read says "Not read", in the tone `unknown`.
- Under the table: "Prices are for one item. Market value: the last 7 days, without this shop's own prices." with the player's own number of days.
- While the mouse is on a scrolled item, the verdict in words stands above that line.
- With no shop, the table's `empty` says "No player shop in sight. Open one in the game, and its rows show here with their market value." With
  the seller unread: "The seller's name is not read, so nothing is recorded."

**Items recorded.** `chips` for the categories, with counts, then a paged `table`, most listed in the last 7 days first:

| Column | Cell |
|---|---|
| Item | `text`, `item`, `note`: its category |
| Usual price, Lowest now | prices for one; `approx` ("~") on the usual price of equipment |
| 7 days | `spark`: the middle price of each day that has one; `note` "↑ 4%", the last of them against the first, always neutral |
| Listed, Sold | numbers |
| Last seen | `time`, form `age` |

**An item searched.** When the words are an item's whole name, or fit one item only, the section's title is that name and it holds the item in
full, then a button "Show all items", then any other items with those words. Otherwise the list shows what fits. Nothing found: "Nothing recorded is called “x”."

**One item in full** is the same wherever it shows:

1. a `table` of one row, titled "The last 7 days, prices for one", since the open shop's market value can look back otherwise: usual price, your last price (tone `info`, `note` its age or why there is none), lowest now, highest now, average listed,
   average sold, listed, sold. When searched, its first column is the item with its icon;
2. a line for a name of several items, or for equipment: "A shop does not show a piece's stats, so these prices mix clean and scrolled pieces, and
   no deal is marked.";
3. the `chart`: dots for listed, ▲ in the tone `info` for sold; `ranges` week, 3 days, 24 h; `clip` at ten times and a tenth of the middle price;
4. a `table` of who lists it now, the 15 cheapest: seller (`note`: the shop's title), price ("down from 6.80K"), against usual, in stock, where, seen.
   The player's own listing ("your shop") has its percent without green or red, wherever the item is opened: good and bad are the buyer's view.

**Newest listings.** A paged `table`: item, price, in stock or SOLD, seller, where, seen.

**First use.** Each table's `empty` says what will come: "Nothing recorded yet. LeafPeek records every player shop you open in the game."

### 3. Opening an item from a row

A click on a row that names an item, in sections 3, 4 and 5, opens that item in full under the row (the row's `detail`).

- **Why there:** the mockup has the item beside the list, but the page's grid cannot place a table beside another. An item opened at the top of the
  page would be out of sight for a player further down.
- **How it works with today's library:** a row unfolds only if it has a `detail` when clicked (`web/library/src/parts/Table.tsx:62`). So every such row
  carries one line: "Looking this item up. If this line stays, fold the row and open it again." The click also reaches the plugin, whose next
  drawing has the item in that place.
- **Two at a time:** the two rows clicked last hold the item in full. An older one goes back to the line, which then says what to do.
- A row's id is its table, its item's name and which of that name it is, so an open row stays with its item when the list changes.

### 4. Size and pace

LeafPeek steps 10 times a second (`leafpeek/tools/run.py:83`), and the plugin draws at each. The page asks 200 ms after each answer. Measured with
the trial page:

| Records | Drawing | Entries (1,500) | Letters (20,000) | Ids (200) | Building |
|---|---|---|---|---|---|
| a copy of the Mac's: 63 visits, 274 names | 12 KB | 257 | 3,943 | 34 | 5 ms |
| the same, two items open | 17 KB | 352 | 5,066 | 34 | 8 ms |
| made up: 3,001 visits in a week, two open | 40 KB | 463 | 6,400 | 34 | 79 ms |
| the longest texts everywhere, a shop, two open | 39 KB | 546 | 17,057 | 37 | 15 ms |

- **Pages:** 15 items, 10 newest listings, 15 listings of one item. An offset past the end shows the last page.
- **Built only when something changed:** a write to the store, a click, search or page, another shop or row, or a minute passing (`KEPT`). In between, the same
  parts are sent again. Ages count up in the browser.
- **What is sent:** a search sends the text, a row or chip its id, a page its offset; the answer is the next whole drawing. In the trial, a click showed its
  item after 37 to 219 ms.

**A drawing is never refused for one bad field.** The host refuses it whole, so:

- **Texts** from the game are cut (seller 20 letters, title 50, map 40, item 60 (the table's longest name has 54), searched words 40) and half letters are replaced.
- **Numbers:** a price that is not finite, is below 0 or is above 2^53 − 1 shows "–".
- **Sections are built apart.** If one raises, its place holds a section with "This part could not be drawn", the error goes to the log once, and the rest still
  shows.
- A test holds a store with the longest texts to the host's own check.

### 5. What the UI parts lack

| Lacking | What is done |
|---|---|
| Parts for the web page alone | `web_panel`, above: the only addition |
| Figures on a chart's side | three level lines named "Highest 6.22K", "Usual 5.42K", "Lowest 4.35K" |
| A price below 100 with its decimals (`price` writes 0.45 as "0") | `number` with 2 decimals |
| Two tables side by side; "/" to search; sorting a paged table | done without |
| A mark for plain dots in a chart's legend | done without: "Sold" has one, "Listed" has none |

One known fault to keep clear of: a `Row` without a tone is passed on wrongly inside a section (item
`2026-12-22-a-row-in-the-form-from-before-ui-parts-…`). Every `Row` here names the tone `neutral`.

### 6. What differs from the approved mockup

- The item opens under its row, not beside the list.
- **Left out:** the usual range and its shaded band, "last sale", "last 3 average", "a clean one", and the ranges 30 days and All. Each is a new figure, which
  the request rules out. In the Mac's records only 3 of 79 names that are not equipment were in 3 shops, so a range would almost never show.
- **Kept, though new:** the 7-day line and its change. It is the middle price per day, from listings already read.

### 7. Players' names

Today's page shows each listing's seller and shop title, and so does the new one. The player needs them to find the shop in the game. They come from the
player's own records, reach only who may open the page, and are never written to a log. As today, a computer allowed with `--network` can see them.

Documents, tests and pictures use invented names.

### 8. `row-values` first?

**Not to start, but before the end.** Parts 1, 2, 4 and 5 of the page need nothing from it. "Shop open now" does: it works out the open shop
(`_page_shop`, `_market`), and deleting the old file first would leave its page change without a file.

To make the two meet with little rework:

- the new page is a file of its own, `MA/page.py`, and `MA/main.py` changes by a few lines;
- the old file stays, and still shows, until `row-values` is merged;
- then `_page_shop` gives rows and prices in place of words, "Shop open now" is added, and the old file goes with its test (`web/library/test/market-shop-page.test.ts`).

If the owner turns `row-values` down, `_page_shop` and `_market` are taken over alone, without its labels on the game.

## Acceptance criteria

1. `leafpeek/plugins/market_analyzer/web/` does not exist, and the view's `own_page` is false for the Market Analyzer.
2. For the same state, settings and store, the shapes and `panel` the Market Analyzer sends are the same with and without this change.
3. A plugin that sends `web_panel` has it drawn on its page in place of `panel`; the overlay's card and the Overview draw `panel`. One that sends none looks as before.
4. A fault in `web_panel` is refused with its place ("web panel 1, …"), an id in both panels is refused by the kit, and limits count both together.
5. With a store of 3 shops listing Opal, searching "opal" gives the item in full: the figures equal `prices.item`'s, and its listings are cheapest first. "o" gives every
   name that contains it, and "zzz" the sentence that nothing is called that.
6. With a shop of six rows (a good deal, a bad one, a sold one, equipment, too few prices, one not read), "Shop open now" has the cells of the table in "The page, in
   order", and in the player's own shop no deal is `good` or `bad`. Nor is
   the player's own listing among an item's sellers.
7. In the browser, a click on an item's row shows its chart under that row; another drawing with a new listing leaves it open; and text typed in the search is
   still there after a shop opens and closes.
8. Every cell that names an item has `item`: its ID when the store has one, else its name.
9. With the longest texts, two open rows, a searched word and a shop, the host accepts the drawing.
10. When one section's builder raises, the other four parts are still sent.
11. Ten drawings with nothing changed read the store's listings no more than one does.
12. At 700 pixels the page itself does not scroll sideways, and the Deal column of "Shop open now" is wholly in view.

## Risks

- **A larger view.** 12 to 40 KB more travels with each view, also to an overlay on another computer, which does not use it.
- **A big store:** 79 ms to build at 3,001 visits a week, once for each change. The labels on the game wait for it. If it grows, the list's figures can be kept by name.
- **The Mac's records are from 8 to 14 December,** so today their figures would be blank: usual prices look back 7 days. The list still shows names and "last seen".
- **An older LeafPeek** ignores `web_panel` and shows the panel alone.

## QA plan

Needs: the owner's Mac, the game open, `leafpeek run --page --overlay`, another player's shop, and the player's own shop.

1. **No shop open.** Open the Market Analyzer's page. Expected: the search, "No player shop in sight", the list of items with icons, the newest listings.
2. **Open a shop.** Expected: its rows appear within about a second, with recorded value, market value and a green ▼ or red ▲ percent, the same as on the game; equipment says
   "depends on its stats".
3. **Click a row.** Expected: the item's figures, chart and sellers open under it. Click again: it folds.
4. **Search** a whole name, then part of one, then nonsense. Expected: the item; the names that fit; a sentence saying nothing is called that.
5. **Type in the search while a shop opens.** Expected: the text stays.
6. **Your own shop.** Expected: "Your shop", percents without green or red.
7. **On the game.** Expected: the labels and the Market Analyzer's card look as before.
8. **A narrow window** (700 pixels). Expected: the page does not scroll sideways; a wide table scrolls inside its card.

Not tested: the inventory's values and the two values for equipment (other items), phones, and the server's pages.
