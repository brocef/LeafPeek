# Spec: the Overview's cards show each plugin's key facts

Written on 2026-12-24. The owner left planning to us; "Decided" has what was settled without them.

## Capability changes

- **Changed** `tools/plugins-web-page`: a plugin's card on the Overview shows what the plugin gives for it.
- **Changed** `plugins/market-analyzer`: its card shows the rows of the open shop, each with its deal and price.
- **Changed** `plugins/progression-tracker`: its card shows EXP and mesos, gained and per hour.
- **Changed** `apps/displays`: the view has a third list of parts, `overview`.
- **Taxonomy, changed** `web-app`: what the Overview shows.

`official-web-app/plugin-pages` keeps its words: that site shows the same pages.

## Problem

A card draws the first stat or section of the overlay's panel, else its first three parts (`preview`, `web/library/src/pages/Overview.tsx:18`).

- **Progression Tracker:** the first three are the buttons, the time and the EXP gained. While it asks for the inventory, not even the EXP is there. The other three numbers come later (`rows`, `leafpeek/plugins/progression_tracker/main.py:534`).
- **Market Analyzer:** its panel has the number of deals and no item. The items are in "Shop open now" (`shop_section`, `leafpeek/plugins/market_analyzer/page.py:458`), which only the plugin's own page draws.

## Goals

1. The player sees at a glance which rows of the open shop are good and bad deals.
2. The player sees EXP gained, EXP per hour, mesos gained and mesos per hour.
3. Nothing below a card moves while the game is played.
4. Any plugin's author can do the same. The overlay stays as it is.

## Non-goals

- The plugins' own pages. The Progression Tracker's page keeps its lines of text.
- The Debugger's card, and the cards "Status bar" and "What is read".
- A shorter sidebar for phones ("On a phone", below).
- Deals on pages of the shop's list that are not in sight.
- Choosing what stands on a card.

## Design

### A plugin gives its own card

A plugin may give a third list of UI parts, beside `panel` and `web_panel`:

```python
@plugin.overview                 # what the plugin's card on the Overview shows
def card(state):
    return [Stat("Kills", kills), Stat("Kills per hour", rate)]
```

It is asked last, with the same state. The message and the view have it as `overview`. A plugin that gives none keeps today's card.

### The ways that were weighed

| Way | Why not, or why |
|---|---|
| The page draws more of the panel | It gives the tracker's four numbers as lines of text, among up to three lines of other things. It gives no deal, since the panel has none |
| The page takes "Shop open now" out of `web_panel` | The page would have to know one plugin's sections. The section has a line of notes under each price, and rows that open |
| The deals go into the panel | The overlay grows, where the same percent stands beside each row already |
| A mark on a part of `web_panel` | An older host refuses a part with a field that it does not know |
| **A list of its own** | **Chosen.** The plugin knows what matters. An older host passes over the key |

### The Market Analyzer's card

Three parts, always the same: a line, a table, a line. The table has the columns Item, Deal, and Price, each.

**The shop's window shows six rows at a time** (`ROWS`, `leafpeek/builtin/player_shop.py:94`), and LeafPeek knows the rows of that page alone. So there are never twenty deals, and the card has room for every row.

- **All rows in sight stand there, in the shop's order.** The eye finds a row at the same place in the game, no row jumps when a percent changes, and nothing has to be said of "the rest".
- **The deal is the chip of the plugin's page:** ▼ and green, ▲ and red, at full strength from the player's own threshold on. The card uses the same function, so there is no second rule.
- **There is no count.** The overlay's panel counts by its own memory of covered rows, and two counts could differ.

| State | First line | Table | Last line |
|---|---|---|---|
| No shop | No player shop in sight | "Open a player's shop in the game, and its rows show here." | what is recorded so far |
| A shop with no, two or six deals | Madeup's shop · its title | every row | what is recorded so far |
| The player's own | Your shop · its title | the percent without a colour or a sign | No deal is marked in your own shop |
| Seller not read | A player's shop | the same, and only rows that read now | Its seller is not known: nothing is recorded, and no deal is marked |

| Row | What stands there |
|---|---|
| Covered | Name and price in violet, the chip as before, exactly when the plugin's page shows it so. The last line says "2 rows are covered: last read up to 20 s ago" |
| Waits for a hover | "? hover to check" in place of the deal |
| No market value | "–" |
| Sold | The chip SOLD |
| Not read | "? Not read" |

**The last line** says the first of these that holds: a problem that the panel names; the seller not known; covered rows; the own shop; "85 shop visits, 426 listings recorded".

**The covered rows' age stands in the last line,** not in the row. In the row it would move the columns each time the mouse passes.

There are no buttons and no icons. Icons would make the card half as high again. The card's title leads to the plugin's page, which has the rest.

### The Progression Tracker's card

Six parts, always the same: a line with the buttons, four figures, a line.

| State | First line | Figures |
|---|---|---|
| No session | [Start session] no session | "–" in all four |
| Running | [Pause] [End] running, 1 h 24 min | the numbers |
| Paused | [Resume] [End] paused, 1 h 24 min | as they stood at the pause |
| Ended | [Start session] [Clear] ended, 2 h 03 min | as they stood at the end |

- **The buttons stay:** they are on the card today, and whoever sees the numbers wants to pause or end there. They stand before the time, so that they do not move while it runs.
- **Gained** is the exact number. **Per hour** has three figures (912K), with the exact number when it is pointed at. It changes with nearly every picture, and digits that say nothing would never stand still.
- **Per hour not known yet:** "–". The tracker gives no rate from less than 30 seconds (`SHORTEST`, `leafpeek/helpers/rates.py:8`), and the card asks the same function.
- **Under EXP gained** stands "EXP waits: level not read", with the figure in yellow and "!", as long as the panel says it. Else "lost 14,200" after a death.
- **Under EXP per hour** stands "level in 1 h 20 min", where the panel knows it.
- Every figure keeps an empty line below it where there is nothing to say.

**The last line** says the first of these that holds: the panel's notice, such as a session that could not be saved; the request to show the inventory, with [Not now] or [Finish]; how many items were gained, with "at least" where the panel says so; or, without a session, what a session is for.

The request at the start is shorter here: "Show equip, use and etc in your inventory, each to its end". Which tabs were seen stays on the plugin's page. The other two requests are the panel's own words.

**The card works out nothing a second time.** Asking whether to ask, and whether the level is unread, changes what the tracker remembers. So the card takes both from the drawing just made.

### How it looks

- **The figures** are two beside two, in the look's size for one big number.
- **Each card that a plugin gives keeps room of 288 pixels** below its title. In the sketch the fullest state takes 272. So a shop that opens, a covered row or a line that comes and goes moves nothing below. This is the way of "What is read".
- **What may still grow a card:** two or more long item names that wrap, or a long problem. That comes with another shop, not with another picture.
- **Under 1,200 pixels** each plugin's card takes the whole width, since two beside each other leave about 25 letters for a name. At 1,280 they stand in pairs.
- **The cards of plugins that the player turned off stand last,** by the page's style alone. Today the Debugger, turned off, takes the place beside the deals. The order of the sidebar stays, and so does that of the keyboard. A plugin that has stopped by itself keeps its place.

**On a phone** (390 pixels) the sidebar leaves the cards less than 100 pixels, too little today as after this change: 700 is the narrowest window that the pages are meant for (`web/library/src/styles.css:266`). The cards themselves fit a phone, as the sketch without the sidebar shows. A sidebar for phones needs an item of its own.

### The other cards

- **The Debugger** and any plugin without `overview`: as today, without the parts marked with `Explains`.
- **An empty list** shows "Nothing to show here."
- **A plugin's problem** stands above its card, as today.

### The rules for `overview`

- **The host** checks it like `web_panel`: the same parts, the limits of one drawing over all three lists, known folders hidden in its texts, its items' icons found. A refusal names its places `overview 2`. No part in it has a `when`.
- **Settings that hide a group** are the overlay's own and hide nothing here, as on the plugin's page. The thresholds and the days to look back count.
- **An id may stand in `overview` and in one of the other lists, if it does the same there.** The tracker's Pause is on both. Where it would do something else, the card says so as an error, and the other lists keep their buttons. Within the card each id stands once.
- **An error** in the function shows on the card alone, and is written to the log once. The panel, the shapes and the web panel are still drawn. One in `draw` still lets the card be drawn.
- **`Explains` is refused there.** "What is read" stands on the same page. A card says what follows from it, such as that nothing is recorded.

### Old and new together

| Page or display | Host or plugin | What is shown |
|---|---|---|
| Older | Newer | Today's card: the page drops a key that it does not know |
| Newer | Older | Today's card: `overview` is missing, which reads as `null` |
| The overlay | Any | As today: it does not read `overview` |
| The official web app | Its own reader | The new cards, since it uses the library's Overview |

### Size and time

Measured with made-up shops on the Mac:

- **The Market Analyzer's card** is 1.4 KB, and 1.7 KB with the longest names, where its page is up to 44 KB. Making it takes 0.2 ms. It is kept like the page's sections until something in it changes.
- **The tracker's card** is 0.6 KB and takes 0.04 ms.
- **The Market Analyzer's page fills the limits of a drawing** up to 18,000 letters and 1,450 entries, and leaves the rest to the overlay. The card would push a full page over the limit, and the host would refuse the whole drawing. So the page gives up what the card can need: 800 letters and 40 entries.

## Decided

1. **All rows, not only the deals.** With six rows at most, a list of deals alone would need an order and a sentence about the rest, and would hide that a row waits for a hover.
2. **No market value on the card.** The percent and the price tell the deal; four columns do not fit half a page.
3. **Time to the next level is there,** though nobody asked: the line under the figure is kept free anyway.
4. **Turned-off plugins last.** It can be left out without changing the rest.

## Acceptance criteria

With made-up shops, sellers and numbers.

**A plugin's own card**

1. A plugin with `overview` has its card drawn from it, and nothing of its panel. One that gives none, or a view without the key or with something else than a list in it, has today's card. An empty list shows "Nothing to show here."
2. The overlay draws the same shapes with and without `overview`.
3. The host refuses in `overview` what it refuses in `web_panel`, naming the place, and counts the three lists together. Folders are hidden in its texts.
4. An error in the function leaves `panel`, `shapes`, `web_panel` and their buttons as they were, and stands on the card.
5. A button with the same function in the panel and in the card works from both. With another function under the same id, the card shows an error and the panel's button still does its own.

**The Market Analyzer's card**

6. In each state and for each row of the two tables above, the card says what stands there. Its deal cells are equal to those of "Shop open now" on the plugin's page in the same drawing, but for a row that waits for a hover.
7. A row is violet on the card in exactly the drawings in which it is on the page. A row that LeafPeek does not show on the page is not on the card.
8. In the own shop, and in one whose seller is not read, no cell has the tone good or bad.
9. The fullest pages of `tests/test_market_page_groups.py` are accepted by the host together with the fullest overlay, panel and card.

**The Progression Tracker's card**

10. In each state the first line and the four figures say what the table says. Every number is the panel's, a rate rounded to three figures.
11. A rate is "–" on the card in exactly the drawings in which it is "-" on the panel.
12. The panel's rows and what is saved are the same with and without the card being asked, over a whole session with an inventory shown, a level unread and a death.
13. "EXP waits", "lost", the notice, the requests and the count of items stand on the card when the panel says them, by the order above.

**The look**

14. In a browser, at 1,280, 1,000 and 700 pixels, the card below a plugin's card has the same place in every state of the two cards that the sketch shows.
15. At 1,280 two plugin cards stand side by side, and at 1,000 one below the other. At all three widths no card is wider than its column. A number of eight digits stays within its tile at 1,280 and 1,000, and one of seven at 700.
16. The card of a plugin turned off stands after those that are on. One that stopped with a problem keeps its place.

## Risks

- **A plugin's author sends other parts each time,** and the card jumps. The guide says to send always the same parts.
- **The tiles' grey ground** could be too loud beside the table. The owner sees it at qa.
- **Empty room:** without a shop the card is two thirds empty. That is the price of nothing moving.
