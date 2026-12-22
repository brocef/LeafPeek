# Spec: each shop row's recorded value and market value, beside its deal percent

Line numbers are of commit fb31068f. `MA` stands for `leafpeek/plugins/market_analyzer`.

Words used here:

- **Recorded value:** the asking price LeafPeek read from the row and adds to its database (the owner's meaning, 2026-12-21), for one item. It is shown as soon as it is read, and in a few cases never stored (see "Risks").
- **Market value:** the price the deal percent is measured against today (`prices.usual`, `MA/prices.py:54`), for one item.
- **Deal percent:** how far the first is from the second.

## Capability changes

- Changed: `leafpeek.capabilities/plugins/market-analyzer`. Beside each row of another player's shop, the game also shows the recorded value and the market value. The web page shows the shop page open now, with all three for each row. A new setting, `show_values`, turns the two values on the game off.

No taxonomy term changes.

## Problem

The owner wants three things for each row of the shop page they have open, on the web page and on the overlay: recorded value, market value, deal percent.

- **On the game** only the percent is shown (`MA/main.py:326`), and after it the player's own last price (`MA/main.py:339`). The market value behind the percent is never said.
- **On the web page** nothing is said of the shop open now. The page gets the newest listings and a search result (`MA/main.py:369`), which mix all shops.
- **A row with no market value shows nothing**, so the player cannot tell "too few prices yet" from "not read".

**That last case is the usual one today.** In a copy of the Mac's records (63 visits, up to 14 December), 151 rows for sale were not equipment, in shops not marked as the player's own. None had a market value: it needs 3 other shops or 10 sales, and only 3 of the 79 item names were in 3 shops at all. The Windows computer's records were not seen.

**Most rows are equipment:** 232 of the 356 listings for sale in other shops, in the same records. Their prices are recorded today, and the game shows nothing beside them.

**A defect found on the way.** Today the own price covers the end of the percent. Beside "-12%", the percent's letters end at x 271.3 and the own price's box begins at 269 (measured with the Mac's font at normal size). The plugin counts 0.6 of the text size for each letter and leaves out the box's padding (`MA/main.py:59,348`), which `leafpeek/host/overlay_layout.py:1699` adds.

## Goals

- For each row for sale that LeafPeek reads in another player's shop, the recorded value is on the game near the row, with the market value and the percent where LeafPeek knows them. The web page shows the same.
- A missing value is said to be missing, never guessed.
- Nothing covers the shop's rows, its scroll bar, or an item's description.

## Non-goals

- **Two values for equipment:** `2026-12-21-market-analyzer-shows-two-values-for-scrolled-or-uneven-equipment-…`.
- **"Hover to check"** and what is recorded of equipment: `2026-12-19-market-analyzer-record-the-price-of-a-piece-of-equipment-only-after-…`.
- **The page's redesign** as UI parts, and the removal of its HTML: `2026-12-15-the-market-analyzer-s-web-page-as-ui-parts-…`.
- **Labels as chips with ▼ and ▲:** `2026-12-15-the-built-in-plugins-draw-with-ui-parts-and-tones`.
- How the market value is worked out, what is recorded, NPC shops, and the inventory.

## Design

### 1. Where it stands on the game

Everything stays in the shop window's white chat box, right of the list's scroll bar, where the percent is today. LeafPeek reads nothing there: its rows and scroll bar end at x 229 (`leafpeek/builtin/player_shop.py`, `TRACK`), and the labels begin at x 239.

**The labels in LeafPeek's own pictures.** They are not in the pictures of LeafPeek's own capture, nor in a window shared from a browser: both are of the game's window alone (design 12.8). They would be in a whole screen that is shared. Part A of the overlay for a browser's share (design 12.8, planned) draws no shapes for such a share, so the labels do not come back into what LeafPeek reads.

**The room** is 273 interface pixels wide, up to the window's area's edge, and 36 high for each row. The game's interface size (1× or 2×) scales both the room and the text, so it changes nothing. Only the player's text size (0.6 to 2.5) does.

Widths measured with the Mac's font, at text size 1:

| Text | Pixels |
|---|---|
| `-12%` | 36 |
| `1.05M, market 1.20M` | 117 |
| `99,999 each, market 99,999` (the longest usual one) | 153 |
| `yours 1,050,000, 13d ago` | 140 |

**The layouts compared**

| | A: all on one line | B: two lines (recommended) |
|---|---|---|
| Text size 1 | 305 of 273 pixels: does not fit with a long own price | 159, and 201 to 210 at worst: fits |
| Chat covered | one line, nearly its whole width | about two lines, a bit over half their width |
| Reading | three prices in a row, easy to mix up | the market's figures above, the player's own below |
| Large text | the same as B | becomes one line above text size 1.32 |

Drawing inside the row was not taken: the approved mockup says that rows are never covered. Left of the window is not known to be free.

**Recommended: B.**

```
 | [o] Opal                     |#|  [-12%] [1,050, market 1,190]
 |     1 for 1,050 mesos        |#|  [yours 1,100, 3d ago]
 | [o] Mokbi Throwing Stars     |#|  [429 each, market ?]
 |     700 for 299,999 mesos    |#|
 | [o] Blue Avenger             |#|  [1.20M, market ?]
 |     1 for 1,200,000 mesos    |#|
```

- **First line:** the percent, as today, then the two values in black on white.
- **Second line:** the own last price, in its own colour as today.
- One line alone is centred on the row, where the percent is today. Two lines are centred together.

**When the text is large.** Two lines are used while both fit the row's 36 pixels, which is up to text size 1.32. Above that there is one line, in this order: percent, values, own price. Each takes the longest form that still fits, or is left out:

1. the values: `1.05M, market 1.20M`, then `market 1.20M` (the row itself shows its price);
2. the own price: with its age, then without, as today.

Where there is no market value, the own price goes before `1,050, market ?`, which says less. The percent never gives way. At text size 1.5 the values usually fit whole, at 2 usually only the market value, at 2.5 only the percent. The web page always has all of it.

**Widths** are worked out from the number of letters, since a plugin cannot measure: 0.73 of the text size a letter plus 1.1 for a percent, and 0.62 plus 1.0 for words. Both are a little above every measured text at text sizes 0.6 to 2.5 (0.9 for words is 0.5 pixels short of `market 888M` at 0.6). This also ends the overlap described under "Problem".

**An open description.** The box of the item under the mouse is 230 or 282 pixels wide and usually reaches into the chat box. Values and own prices that would lie on a description's box, or on the lines of the scrolled item's verdict below it, are not drawn. The percent and the verdict stay as today.

**Where that box ends** is not always read. Of an item that is no equipment only the name is, and the line naming a piece's maker, above the name, is never read. What is not read is taken at its largest, as measured on the recorded descriptions: 13 rows above the name, 24 more for the maker's line of equipment, and 170 below the name for another item (the tallest was 165).

### 2. What is shown when something is missing

| Row in another player's shop | On the game | On the web page |
|---|---|---|
| market value known | all three | all three, and what the market value rests on ("listed by 4 shops") |
| too few prices | `1,050, market ?` | recorded value; "too few prices yet" |
| not read | nothing; under the mouse it keeps what it had, by today's rule (`leafpeek.helpers.covered`) | the same rule; otherwise "Not read" |
| sold | nothing, as today | "SOLD", with its recorded and market value, no percent |
| equipment | `1.20M, market ?`, no percent | recorded value; "depends on its stats" |
| a name of different items (Leaf, 12 names) | `1,050, market ?` | recorded value; "several items have this name" |

**The player's own shop:** nothing on the game, as today. The web page shows the rows with all three, but the percent has no colour, since "good" and "bad" are the buyer's view.

**The seller is not read:** then nothing is recorded, so no values are shown. After 2 seconds the labels go, as today (`MA/main.py:315`), and the page says why.

A row that has just come into view is shown at once. It is usually written within 10 seconds, or when the shop closes (`WRITE_EVERY`, `MA/visits.py:31`); "Risks" has the cases where it is not.

### 3. How prices are written

| Price for one item | On the game | On the web page |
|---|---|---|
| below 100 | up to two decimals: `0.45` | the same |
| below 100,000 | in full: `1,050`, `12,400` | in full |
| from 100,000 | three figures: `744K`, `1.05M`, `12.3M` | in full: `1,050,000` |

- **In full below 100,000** makes the recorded value look the same as the price in the row beside it.
- **Three figures** are at most 0.5% off. The scrolled-item verdict's form (`verdict.money`) was not taken: it writes 11,600 and 12,400 both as "12k", 7% apart.
- The percent is worked out from the exact prices, so `1.23M, market 1.23M` can stand beside `+1%`. That is rounding, not an error.
- **A bundle:** `429 each`. The word "each" says that both figures are for one item. The web page also shows the bundle, "700 for 299,999".

The short form is the one UI parts use (`short_price`, `leafpeek/host/ui_parts.py:878`), so the redesigned page will write prices the same way.

### 4. The web page: now, not later

**It can be built now.** The plugin already sends the page `data` with each drawing (`MA/main.py:384`), and `MA/web/index.html` is shown on the plugin's page today. Nothing of the blocked item is needed, so **this item is not split**: the owner gets the game and the page together.

A new part at the top of the page, above the search's results:

```
This shop: Seller D · Made-up wares
Item                  Recorded          Market value              Deal
Opal                  1,050             1,190                     -12%
                                        listed by 4 shops
Mokbi Throwing Stars  429 each          –                         –
                      700 for 299,999   too few prices yet
Blue Avenger          1,200,000         –                         –
                                        depends on its stats
Not read
Market value over the last 7 days, without this shop's own prices.
```

- **The same figures as on the game:** the look-back of the settings, without the shop's own prices. The search's "Usual, last 7 days" can differ, so the line below the table says what this one is.
- **Colour:** green below the market value, red above, with the sign, as in the page's "vs usual".

**Why not a table in the plugin's panel,** which the web app also draws? The panel is drawn on the game too, as the plugin's card. It would add eight lines there that repeat what stands beside the rows.

**What is thrown away later:** about 30 lines of HTML, when the blocked item replaces the page. The function that gathers the rows stays, and that item can make its table from it.

### 5. When the shop is closed or covered

| | The web page |
|---|---|
| the shop is out of sight for less than 2 seconds | keeps the last contents, so it does not flicker |
| longer: closed, or its window covered | "No player shop in sight. It is closed, or something covers its window." |
| no picture of the game arrives | the same sentence |
| the seller's name is not read | "The seller's name is not read, so nothing is recorded." |

The game cannot be asked whether the shop is closed or only covered, so the page says both. The shop's rows stay under "Newest listings". The game shows nothing then, as today.

The page is one drawing behind the game, because the plugin library asks for `data` before it draws (`leafpeek/plugin.py`, `drawing`). That is a fraction of a second.

### 6. Settings

- **New: `show_values`,** on at the start: "Show beside each row of another player's shop its recorded price and its market value, for one item."
- `show_deals` keeps turning off the percent, the count of deals and the verdict. `show_own_prices` keeps turning off the own price. Each works without the others.
- `lookback_days`, `good_deal_percent` and `bad_deal_percent` work as today.
- No setting changes the web page's part, except `lookback_days`. That setting's description says today that the web page always uses 7 days, so it is corrected: the page's "This shop" uses the setting, and its search always 7.

A new one is needed because the values cover more of the chat than the percent. With `show_deals` alone, a player who wants the chat back would lose the percent too.

### How this meets the neighbours

- **Hover to check:** its words take the percent's place beside equipment, where this item draws no percent; the values then stand after them, as they do after a percent. Until then the values begin where a percent would.
- **Two values for equipment:** a second market value fits the first line at text size 1.
- **The page as UI parts:** takes over the rows' data. The orchestrator should tell that item so.
- **The last own price** (at qa): moves to the second line, and no longer covers the percent. The orchestrator updates that item's QA plan when this is merged.

## Assumptions

Chosen here because the owner has not said. The first three matter most.

1. **`market ?` beside every row without a market value.** The owner asked for the values on each row, and it says why there is no percent. At first nearly every row will show it.
2. **Equipment shows its recorded value and `market ?`, with no percent.** The owner's "recorded value" is what LeafPeek saw and added to the database, and equipment is recorded today. Its market value depends on stats the shop's list does not show.
3. **The own shop is on the web page, with an uncoloured percent, and not on the game.** The owner's words are "current shop page", without saying whose; the older request for the percent says "another player's shop". The owner is asked at qa.
4. **Prices are for one item,** not for the bundle, since the market value is.
5. **The own price gives way first** at large text sizes, since the three values are the newer wish.
6. **The page forgets the shop** 2 seconds after it is out of sight. The owner asked for the current page; older rows are under "Newest listings".

## Acceptance criteria

"A shop" is another player's, with its seller read. Area 512 × 400 at (100, 50), scale 1, text size 1, unless said.

1. Row at 1,050 for one, market value 1,190: `-12%` in full green, then `1,050, market 1,190` in black on white, right of the percent's box.
2. Wherever a percent is drawn, its text, colour and size are as at fb31068f, and with no second line its place is too. Only the edge at which it no longer fits the area may move, by the corrected width.
3. With an own last price, that stands on a second line, starting at x 339. Both lines lie within the row's 36 pixels, and no two boxes overlap.
4. No market value, equipment included: `1,050, market ?` at x 339, no percent, and the panel's counts leave the row out.
5. A bundle of 700 for 299,999: `429 each, market ?`.
6. Forms: 0.45 → `0.45`; 1,050 → `1,050`; 99,999 → `99,999`; 100,000 → `100K`; 1,234,000 → `1.23M`; 999,500 → `1.00M`.
7. Beside sold rows and unread rows, and in the player's own shop, no values are drawn. A row under the mouse keeps its values while the list has surely not moved.
8. Text size 1.32 gives two lines and 1.33 one. On one line at size 2, `-12%` is followed by `market 1.20M`; at 2.5 only the percent is left. With no market value and an own price on one line, the own price comes first.
9. No text is drawn past the area's right or bottom edge.
10. For every text of criteria 1 to 8, the width rule is at least the width the Mac's overlay draws (a test on the Mac only).
11. Values and own prices that would touch the box of a read description, or a line of the verdict below it, are not drawn; the percent and the verdict are.
12. `show_values` off: percent and own price only. `show_deals` off: values and own price stay, the panel names the seller only. All eight combinations of the three settings draw just what is on.
13. The page's data holds, for each place on screen, the name, recorded value, bundle, market value, what it rests on or why there is none, percent, and sold mark; or that it was not read. Every kind of row in section 2's table is covered.
14. For the same drawing, the percent on the page equals the one on the game, also with `lookback_days` 3.
15. The player's own shop is in the page's data, marked as own.
16. Shop out of sight for 1 second: the data keeps it. For 2 seconds, or with no picture arriving: it says none is in sight. Seller not read and no visit open: it says so and holds no rows.
17. The page's HTML holds the sentences of sections 4 and 5, and puts names in with `textContent` only.
18. With the same shop for 100 drawings and no write, each name's market value is worked out once.
19. No file under `leafpeek/platform/` and no dependency changes.

## Risks

- **More of the shop's chat is covered,** at its left, where lines begin. `show_values` gives it back.
- **Clutter for little** while few items have a market value, and beside equipment, which never has one yet (assumptions 1 and 2).
- **A description that is open but not read** has no known place, so values can lie on it until the mouse moves.
- **Widths on Windows** were not measured here. An earlier item found its text 10 to 20% narrower than the Mac's, so the rule should hold.
- **Rows read wrongly** show their wrong price as recorded. Usually the database holds that price too, but not always, since a price is shown as soon as it is read. It can be shown and never stored:
  - in the player's own shop, until two pictures in a row read the row alike;
  - in another player's shop, when a row comes into view while the seller's name is covered, and the shop closes before the name is read again.
- **Not tried on the running game.**

## For the QA plan

To be posted as a comment by the orchestrator.

QA plan

- **Needed:** `leafpeek run --overlay`, your character's name in view, another player's shop, and your own shop. For a percent, an item that LeafPeek has seen in 3 other shops in the last 7 days.
- **On the game:** open another player's shop. Beside a row stands its price for one item and "market" with a price or "?". Where there is a price, the "+" or "-" percent stands before it, green below the market value and red above.
- **Your own last price** stands on a line of its own below, and covers nothing.
- **Hold the mouse on an item:** its description is not covered by the new text.
- **On the web page:** open the Market Analyzer's page with the shop open. "This shop" lists the same rows with the same figures. Close the shop: after about 2 seconds the page says that none is in sight.
- **Your own shop:** nothing new on the game; the page lists your rows, with no colour on the percent. Is that what you want, or should the game show the values in your own shop too?
- **Equipment:** beside it on the game stand its recorded price and "market ?", with no percent; the page shows its recorded price and says that the market value depends on its stats.
- **Large text:** set the text size to 200%. Less is shown, and nothing overlaps.
- **Off:** turn `show_values` off. The percent and your own price stay.
- **Not tested:** whether the market value itself is right; two values for equipment.
