# Spec: the Overview's cards show each plugin's key facts

Written on 2026-12-24, and revised the same day after two reviews (the tables at the end). The owner left planning to us; "Decided" has what was settled without them.

## Capability changes

- **Changed** `tools/plugins-web-page`: a plugin's card on the Overview shows what the plugin gives for it. Those cards stand first, and a line beside the heading says what does not read.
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
3. Both are in sight without scrolling, in a window of 1,280 × 800 and of 1,000 × 800, with the page beside the game.
4. None of these cards, and no column in them, moves while the game is played.
5. Any plugin's author can do the same. The overlay stays as it is.

## Non-goals

- The plugins' own pages. The Progression Tracker's page keeps its lines of text.
- What stands on the Debugger's card and on the cards "Status bar" and "What is read". Only their places change.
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
| A mark on parts of `web_panel`, beside them as `explains` is | The card needs other columns, other words and other tones than any part of the page has |
| **A list of its own** | **Chosen.** The plugin knows what matters. An older host passes over the key |

### The order of the page

1. The cards that plugins give, in the sidebar's order.
2. "Status bar" and "What is read".
3. The cards of the other plugins that are on, such as the Debugger.
4. The cards of the plugins that the player turned off.

The document has the same order, so the keyboard follows the eye. The sidebar stays as it is.

Measured on the whole page with all its cards (the pictures `page-…` and `way-…` of the sketch). The numbers say where the last deal and the last figure end:

| Way | 1,280 × 800 | 1,000 × 800 | |
|---|---|---|---|
| Today's order | 735 and 719 | 735 and **1,085** | The figures are out of sight |
| Today's order, "What is read" as low as its seven lines | 697 and 681 | 716 and **1,066** | The same. It would also grow with each sentence, above the cards |
| The plugins' cards first, side by side at 1,000 too | 368 and 352 | 368 and 352 | At 1,000 a figure of seven digits runs into the next tile, and the last column's title is cut |
| **The plugins' cards first, one below the other under 1,200 pixels** | 368 and 352 | 368 and 719 | **Chosen** |

- **A plugin that has given a card keeps its place in the first group as long as it is on.** After a crash its drawing is gone for a moment, and when it is turned off and on again its first drawing comes a moment later. Its card must not change its place then. So the page remembers, as long as it is open, which plugins have given a card. The Debugger gives none, so it stays where it is and pushes no deals down. On a page that is opened during a problem, such a plugin stands in the third group until it gives its card.
- **With an older host** no plugin gives a card, so the page begins with "Status bar" as today.

### What does not read must still be seen

- **The page's own warnings,** of the connection and of LeafPeek, stay above everything. One of one line moves the cards down by 62 pixels. The deals and the figures are then still in sight: at 1,000 × 800 the last figure ends at 781.
- **"What is read"** ends at 752 at 1,280 × 800, in sight. At 1,000 × 800 it is below the window's edge.
- **So the heading "Overview" has a line at its right:** "! Row 5 of the shop does not read". It is the `short` of the view's `now`, chosen as the overlay chooses: first what the player can do something about. What has no `short` is not said there. That is not always "no fault": a map's name that does not read has none either.
- **The line moves nothing.** The heading always has room for two lines of it, enough for 48 letters at 700 pixels.
- **It says also what a plugin tells on its own panel,** since the Overview does not draw that panel.
- **The overlay's line** stays as it is: it asks what is drawn of `panel`, never of `overview`.

### The Market Analyzer's card

Three parts, always the same: a line, a table, a line. The table has the columns Item, Deal, and Price, each.

**The shop's window shows six rows at a time** (`ROWS`, `leafpeek/builtin/player_shop.py:94`), and LeafPeek knows the rows of that page alone. So there are never twenty deals, and the card has room for every row.

- **All rows in sight stand there, in the shop's order.** The eye finds a row at the same place in the game, no row jumps when a percent changes, and nothing has to be said of "the rest".
- **Only a deal has a chip:** ▼ and green, or ▲ and red, from the player's own threshold on. Every other percent is plain text, such as "-3%". The thresholds are those by which the overlay counts its deals.
- **The plugin's own page keeps its paler chips below the threshold.** There a player studies one price, and how near it is to a deal helps. The card is looked at for a second beside the game, where a pale green ▼ reads as a deal.
- **"hover" is quiet:** grey, without a mark or a chip. In 295 seconds of real shopping 48% of the rows waited for a hover and 27% had a percent, so it is the word that stands there most.
- **There is no count.** The overlay's panel counts by its own memory of covered rows, and two counts could differ.

| State | First line | Table | Last line |
|---|---|---|---|
| No shop | No player shop in sight | "Open a player's shop in the game, and its rows show here." | what is recorded so far |
| A shop with no, two or six deals | Madeup's shop · its title | every row | what is recorded so far |
| The player's own | Your shop · its title | every percent plain | No deal is marked in your own shop |
| Seller not read | A player's shop | every percent plain, and only rows that read now | Its seller is not known: nothing is recorded, and no deal is marked |

| Row | What stands there |
|---|---|
| Covered | Name and price in violet, the deal as before, exactly when the plugin's page shows it so. The last line says "2 rows are covered: last read up to 20 s ago" |
| Waits for a hover | "hover" in grey, in place of the deal. Pointed at, it says "hold the mouse on it in the game" |
| No market value | "–" |
| Sold | The chip SOLD |
| Not read | "? Not read" |

**The last line** says the first of these that holds: a problem that the panel names; the seller not known; covered rows; the own shop; "85 shop visits, 426 listings recorded".

**The covered rows' age stands in the last line,** not in the row, where it would come and go with the mouse.

**Texts are cut** where the card needs it: the shop's title to 30 letters, so that the first line stays one line, and a problem to 120. The plugin's page has both in full.

There are no buttons and no icons. Icons would make the card half as high again. The card's title leads to the plugin's page, which has the rest.

### The Progression Tracker's card

Six parts, always the same: a line with the buttons, four figures, a line.

| State | First line | Figures |
|---|---|---|
| No session | [Start session] no session | "–" in all four |
| Running | [Pause] [End] running, 1 h 24 min | the numbers. A rate "–" until there is one |
| Running, with the game minimised or closed | the same, and the time stands still | as they stood when the game went away, on the overlay's panel too |
| Paused | [Resume] [End] paused, 1 h 24 min | as they stood at the pause |
| Kept from before LeafPeek was started again | [Resume] [End] paused, 1 h 24 min | what was gained, "–" for both rates, and the session's averages |
| Ended | [Start session] [Clear] ended, 2 h 03 min | as they stood at the end |

- **The buttons stay:** they are on the card today, and whoever sees the numbers wants to pause or end there. They stand before the time, so that they do not move while it runs. The time has no seconds, which would change all the time in the first hour.
- **Gained** is the exact number, and changes at once.
- **Per hour has two numbers.** Large stands the rate of the last 10 minutes, as on the overlay, and beside it "last 10 min". Below it stands the average: "917K over the session", what was gained by the session's time without its pauses.
  - The large one alone read as the session's. In a made-up session of 60 minutes of play and 12 in town it fell from 318K to nothing, while the average was still 273K.
  - The average is there after a restart too, where the rate is not. Like the rate it begins after 30 seconds.
- **"–" and 0:** a large "–" stands only where `RateTracker` gives none (`per_hour` is None): before the first gain and for 30 seconds of play after it. 0 is "0". The overlay's panel writes "-" for both, and stays as it is. With rare drops of mesos that "-" stood 82% of the time.
- **The numbers per hour are made anew every 10 seconds at most,** all in the same drawing: both rates, both averages, and the time to the next level. They have three figures (912K), with the exact number when pointed at. Three figures alone did not calm them: at 4 drawings a second they changed 206 times in the second minute, and 31 times a minute after the twentieth. A start, a pause, a resume, an end and a clear show at once, and so does the game going away and coming back.
- **Under EXP gained** stands "EXP waits: level not read", with the figure in yellow and "!", as long as the panel says it. Else "lost 14,200" after a death.
- Every figure keeps an empty line below it where there is nothing to say.

**The last line** says the first of these that holds: the panel's notice, such as a session that could not be saved; the request to show the inventory, with [Not now] or [Finish]; how many items were gained, with "at least" where the panel says so, and the time to the next level; or, without a session, what a session is for.

**The time to the next level** is the panel's, "level in 1 h 20 min". It is left out from 10 hours on: in town it rises to 152 hours, which tells nothing.

**The requests are shorter than the panel's,** so that each fits on one line with its button at 1,280. "Show equip, use and etc again, so that new drops are checked" takes 482 of the card's 446 pixels, and about 460 with Windows' font.

- At the start: "Show your equip, use and etc tabs, each to its end" [Not now]
- After a shop: "Show equip, use and etc again, to check new drops" [Not now]
- After the end: "Show equip, use and etc once more, or click" [Finish], the panel's words

Which tabs were seen stays on the plugin's page.

**The card works out nothing a second time.** Asking whether to ask, and whether the level is unread, changes what the tracker remembers. So the card takes both from the drawing just made. If that drawing failed, there is no card to take them for ("The rules for `overview`").

### How it looks

- **The figures** are two beside two, in the look's size for one big number.
- **Each card that a plugin gives keeps room of 288 pixels** below its title, also while its plugin has a problem or has not drawn yet. In the sketch the fullest ordinary state takes 262 at 1,280, and a shop with one long name 282. So a shop that opens, a covered row or a line that comes and goes moves nothing. This is the way of "What is read".
- **Another author's small card has the same room.** The page cannot know how far a card will grow, and beside one of ours it would be as high anyway.
- **The columns of a table on a card stand still:** the first has 48% of the width, and the others share the rest, whatever is in them. That is a rule of the page's style, with no new field of a table. Without that rule one cell that changed moved the next column by up to 38 pixels. A longer name wraps.
- **What may still grow a card:** a second item name of more than about 30 letters at 1,280, or a long name beside a problem of two lines. That comes with another shop, not with another picture. It is rare: 6 of 318 names in real shops wrap there. A shop full of scrolls makes the card 35 pixels higher. At 1,000 such names fit on one line.
- **Under 1,200 pixels** each of these cards takes the whole width. At 1,280 they stand in pairs.

**On a phone** (390 pixels) the sidebar leaves the cards less than 100 pixels, too little today as after this change: 700 is the narrowest window that the pages are meant for (`web/library/src/styles.css:266`). A sidebar for phones needs an item of its own.

### The other cards

- **The Debugger** and any plugin without `overview`: as today, without the parts marked with `Explains`.
- **An empty list** shows "Nothing to show here."
- **A plugin's problem** stands above its card, as today.

### The rules for `overview`

- **The host** checks it like `web_panel`: the same parts, the limits of one drawing over all three lists, known folders hidden in its texts, its items' icons found. A refusal names its places `overview 2`. No part in it has a `when`.
- **Settings that hide a group** are the overlay's own and hide nothing here, as on the plugin's page. The thresholds and the days to look back count.
- **An id may stand in `overview` and in one of the other lists, if it does the same there.** The tracker's Pause is on both. Where it would do something else, the card says so as an error, and the other lists keep their buttons. Within the card each id stands once.
- **An error in the function** shows on the card alone, and is written to the log once. The panel, the shapes and the web panel are still drawn.
- **An error's text** is cut to 500 letters, the most that one text may have, in every list. The host would refuse the whole drawing.
- **An error in `draw`** shows on the card too, and the function is not asked. A card is made from what the drawing kept, and would show the last figures as if they were current.
- **`Explains` is refused there.** "What is read" stands on the same page. A card says what follows from it, such as that nothing is recorded.

### Old and new together

| Page or display | Host or plugin | What is shown |
|---|---|---|
| Older | Newer | Today's card: the page drops a key that it does not know |
| Newer | Older | Today's cards, after "Status bar" and "What is read": `overview` is missing, which reads as `null` |
| The overlay | Any | As today: it does not read `overview` |
| The official web app | Its own reader | The new cards, since it uses the library's Overview |

### Size and time

Measured with made-up shops on the Mac:

- **The Market Analyzer's card** is about 1.4 KB, and 1.7 KB with the longest names, where its page is up to 44 KB. Making it takes 0.2 ms. It is kept like the page's sections until something in it changes.
- **The tracker's card** is 0.6 KB and takes 0.04 ms.
- **The Market Analyzer's page fills the limits of a drawing** up to 18,000 letters and 1,450 entries, and leaves the rest to the overlay. The card would push a full page over the limit, and the host would refuse the whole drawing. So the page gives up what the card can need: 800 letters and 40 entries. With the longest names, the title and the problem cut as above, the card has about 700 letters.

## Decided

1. **All rows, not only the deals.** With six rows at most, a list of deals alone would need an order and a sentence about the rest, and would hide that a row waits for a hover.
2. **No market value on the card.** The percent and the price tell the deal; four columns do not fit half a page.
3. **Time to the next level is there,** though nobody asked for it, in the last line. It says when the next level comes, which no other number does.
4. **Turned-off plugins last.** It can be left out without changing the rest.
5. **"Status bar" and "What is read" after the plugins' cards,** which changes a decision of 2026-12-18 (design: the status bar's card "first"). The player sees level, HP and MP in the game itself.
6. **The session's average beside the rate.** The owner asked for "xp/hr", which can mean either. The rate is large, since the overlay shows it under the same name.

## Acceptance criteria

With made-up shops, sellers and numbers.

**A plugin's own card**

1. A plugin with `overview` has its card drawn from it, and nothing of its panel. One that gives none, or a view without the key or with something else than a list in it, has today's card. An empty list shows "Nothing to show here."
2. The overlay draws the same shapes with and without `overview`.
3. The host refuses in `overview` what it refuses in `web_panel`, naming the place, and counts the three lists together. Folders are hidden in its texts.
4. An error in the function leaves `panel`, `shapes`, `web_panel` and their buttons as they were, and stands on the card.
5. A button with the same function in the panel and in the card works from both. With another function under the same id, the card shows an error and the panel's button still does its own.

**The Market Analyzer's card**

6. In each state and for each row of the two tables above, the card says what stands there. "hover" has the tone unknown and no mark. The percents, SOLD and "–" are those of "Shop open now" on the plugin's page in the same drawing.
7. A deal has the tone good exactly when its percent is below 0 and at the good threshold or below, and bad exactly when it is above 0 and at the bad threshold or above. Tried one percent to each side of both thresholds, with a threshold of 0 on one side at a time, with others than the usual ones, and with both at 0, a wrong setting for which -10 and 10 hold. Every other percent has no tone, no mark and no chip.
8. A row is violet on the card in exactly the drawings in which it is on the page. A row that LeafPeek does not show on the page is not on the card.
9. In the own shop, and in one whose seller is not read, no cell has the tone good or bad.
10. The fullest pages of `tests/test_market_page_groups.py` are accepted by the host together with the fullest overlay, panel and card. The fullest card stays within 800 letters and 40 entries.

**The Progression Tracker's card**

11. In each state the first line and the four figures say what the table says. What was gained is the panel's number in the same drawing. A rate is `per_hour`'s and an average what was gained by the session's time, each rounded to three figures and at most 10 seconds old.
12. In a session, a large "–" stands for a rate exactly where `per_hour` gave None. Without a session all four figures are "–", and "last 10 min" stands only beside the rates. Ten minutes after the last gain "0" stands there, with "last 10 min" and the average, in a session that still runs.
13. A session that was kept and read again shows what was gained, the averages, and "–" for both rates until it has run and gained again.
14. The panel's rows and what is saved are the same with and without the card being asked, over a whole session with an inventory shown, a level unread and a death.
15. "EXP waits", "lost", the notice, the requests and the count of items stand on the card when the panel says them, by the order above.
16. When `rows` raises after a good drawing, neither plugin's card shows a figure or a row of that drawing.
17. Over 25 made-up minutes with a gain every 2 seconds and 4 drawings a second, the numbers per hour and the time to the next level change in at most 6 drawings of any minute. What was gained changes in the drawing after each gain. The drawing after a start, a pause, a resume, an end and a clear shows the new state in every part.
18. The time to the next level stands there below 10 hours and not from then on.

**The look,** measured in a browser on the whole page, with all its cards

19. At 1,280 × 800 and at 1,000 × 800 every row of a full shop and the four figures are in sight without scrolling: with the Debugger and another plugin on, with them off, and with one warning of one line above the cards.
20. At 1,280, 1,000 and 700 pixels, each of the two cards has the same top and the same height in every state of both that the sketch shows, but for those with a long name. "Status bar" and "What is read" then have the same top too. So also when the line beside the heading comes and goes, with 48 letters in it, and when a plugin crashes or LeafPeek is started again.
21. In all those states each column of the table begins at the same place, also with one row, and without any.
22. While something with a `short` does not read, the line beside the heading says it, in sight at all three widths. Without one there is no line.
23. At 1,280 two of these cards stand side by side, and at 1,000 one below the other. At all three widths no card is wider than its column. A number of eight digits stays within its tile at 1,280 and 1,000, and one of seven at 700.
24. The cards stand in the order above, in the document too. A plugin that has given a card and then stops with a problem keeps its place, and so does the Debugger, which gives none. One that is turned off and on again is back in its place at once.
25. Each request of the Progression Tracker stands on one line with its button at 1,280, also with every letter 3% further apart. Criteria 19 to 24 hold with Windows' own font too: the test runs on the Windows PC and is not skipped there.

## Risks

- **At 1,000 × 800 with a warning** the figures end 19 pixels above the window's edge. A warning of two lines, or two names that wrap, puts a part of them below it.
- **A plugin's author sends other parts each time,** and the card jumps. The guide says to send always the same parts, and a table of at most four columns.
- **The tiles' grey ground** could be too loud beside the table. The owner sees it at qa.
- **Empty room:** without a shop the card is more than half empty. That is the price of nothing moving.

## After the first review

| Finding | What was done |
|---|---|
| The cards were below "Status bar" and "What is read" | They come first. A line beside the heading says what does not read (criteria 19, 22 and 24) |
| Every percent looked like a deal | Only a deal has a chip and a colour (criterion 7) |
| "–" stood for no rate and for 0 | 0 is "0", with "last 10 min" (criterion 12) |
| A kept session has no rates | A state of its own, with "–" (criterion 13) |
| Columns moved by up to 38 pixels | Fixed widths, and "hover" in place of "hover to check" (criterion 21) |
| The criteria could pass with a wrong card | Criteria 7, 16 and 19 to 24 are new or sharper |
| 288 pixels also for other authors' small cards | Stays, with the reason |
| 800 letters were too few | The problem is cut to 120 letters, the title to 30 (criterion 10) |
| Old figures after an error in `rows` | An error in `draw` shows on the card, for every plugin (criterion 16) |
| "What is read" grew and pushed a card down at 700 | It now stands below the plugins' own cards. It can still move the Debugger's |
| A long name with a long title took 302 pixels | The title keeps to one line, so one long name fits into the 288. A shop of scrolls still grows the card at 1,280 |
| A weak reason against marks on `web_panel` | The better one stands in the table of ways |

## After the second review

| Finding | What was done |
|---|---|
| "EXP per hour" of the last 10 minutes reads as the session's | It says "last 10 min", and the session's average stands below it. The time to the next level moved to the last line, and goes from 10 hours on (criteria 11, 13 and 18) |
| "–" stood 82% of the time with rare drops of mesos | 0 is "0", as after the first review |
| Three figures do not calm the numbers | They are made anew every 10 seconds at most (criterion 17) |
| A request wraps with Windows' font, and the card is 289 high | Shorter words. The test in a browser runs on Windows too (criterion 25) |
| "hover to check" is the most frequent word on the card | "hover", grey and without a mark. The sketch's page shows a usual shop: half its rows wait, two are deals |
