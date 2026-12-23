# Spec: a mark beside shop rows whose stats need a hover

`MA` stands for `leafpeek/plugins/market_analyzer`. **Part 1 is built** (branch `checks-by-slot`; line numbers are of its commit 8a3655b0), and so is the table `slots` of section 6 (e060496a). "The rule"
is `2026-12-19-market-analyzer-record-the-price-of-a-piece-of-equipment-only-after-…`; its spec of 2026-12-22 is meant.

- **Check:** LeafPeek read a piece's stats and remaining upgrade slots under the mouse, and tied them to one row of the shop, for sale or sold.
- **Slot:** a row's true place in the shop's whole list, from 1. **A piece is known by its slot** (the owner, 2026-12-22): rows alike in item, price and bundle are different pieces.
- **Needs a hover:** the item table has a piece of that name whose `slots` is not 0. The seven without a number count (the owner).
- **Part 2** is a later visit (section 5) and the web page (section 2).

## Capability changes
- Changed: `leafpeek.capabilities/plugins/market-analyzer`: rows that need a hover are marked, what it read is kept, and (part 2) shown on the page. New term: `leafpeek.taxonomy/equipment-check`.

## Problem
The owner asked twice for the overlay to show which rows wait for a hover, and wants to know what pieces sold for, by their stats. A sold row can be hovered too. **In copies of the records** 678 rows would
be marked, 122 of them sold, in 157 of 193 visits. **Since part 1** every later visit asks for all of them again, and the web page shows nothing of what was read.

## Goals
- The player sees which rows, for sale or sold, need a hover, and which were tried and not read. Where it is not certain which was hovered, there is no check. What was read is stored.
- A piece hovered in an earlier visit asks for no hover again while the shop keeps being visited, also when it has sold (the owner). The web page shows each piece's stats.

## Non-goals
- The verdict on a scrolled piece, the readers, how visits are joined, `leafpeek/platform/`, and the rule: which prices count, and values. **Until then every price is recorded as today, hovered or not.**

## Design
### 1. The mark
It stands first beside the row, in the percent's place, which equipment never has. The recorded price and `market ?` follow it, also after a check. A row that is checked, or needs no hover, has none.

| The row | Words | Colours, all in the look |
|---|---|---|
| not checked | `hover to check` (the owner agreed to these words) | `canopy` on the tone `unknown`, 6.1 to 1 |
| hovered, not read | `could not read` | `canopy` on the tone `warning`, 9.8 to 1 |

- **Each row speaks for its own slot:** of two alike rows each asks until it was hovered itself. **A sold row** has the same marks (the owner), in its label's dark colours, `vellum` on `bark`.
- **An open description** is kept clear of marks, also one whose name does not read (`_boxes`, `MA/main.py:154`). The row under the mouse keeps its labels, since the box begins below the mouse.
- **`could not read`** stays until a later hover works, the slot shows something else, or the visit ends. **The player's own shop** has the same marks; under the "To sell" dialog they go.
- **A setting,** `show_checks`, on at the start, turns marks and hint off; checks are stored either way.

### 2. What the player gets from it now
**Until part 2, little:** the mark goes, and LeafPeek keeps what it read for the rule. No price or market value changes, as the setting's text and the release note say. From a browser nothing is seen.
**Part 2, the web page:** "Shop open now" and an item's details show each piece's stats and slots left as read, `DEX 9 (+3), LUK 10 (+10), 0 slots left`, or `not checked`, also where a check ended.

- **The details** get a column "Stats" and a table "Sold in the last 7 days". Their sentence (`MA/page.py:292`) becomes `These prices mix clean and scrolled pieces, also pieces that were not checked, and
  no deal is marked.` Which stats are primary, and prices by group, stay with the rule.
- **A sold piece has one entry,** dated by the first visit that saw it sold: put together over all visits of the shop first, then cut at 7 days. The rule is the fewest sales that explain all that was seen (review round 8):
  - Going through a shop's visits from the oldest, each rise in the number of sold rows of one item, price and bundle is a sale dated by that visit. A fall is rows cleared in a list read to its end, or as far down as any visit
    before. A last page at `7?` clears nothing where a visit before or after it shows three pages.
  - Each checked piece takes the place of the newest such sale that is not later than its first sight as sold, nor as early as its last for sale. **Where its slot is certain,** the visits before the hover say both, as long as the
    item's rows stand where they stood. The pieces last seen for sale choose first. One that finds no sale is a sale of its own, and uses up the next rise. What is left are lines `not checked`.
  - **Another title or map, or over 7 days without a visit, is another shop** (section 5): its sold rows count from nothing. A shop is also found by its sold rows in `slots`, since an own shop's listing can still say for sale.
- **Alike rows of one shop** are one listing in the records. Each checked piece gets a line of its own, with `slot 8` where the number is certain, the others one line `not checked`, `2 rows`. One that
  sold during the visit is listed for sale too, and is left out there.
- **The host refuses a page** of more than 1,500 entries or 20,000 letters, overlay and panel included (`leafpeek/host/plugins.py:58`). So a table has at most 10 lines in the item opened last and 5 in the
  others; when the page counts more than 18,000 letters or 1,450 entries, 5 in all, then 3. The longest texts give 19,283, 16,283 and 12,683 letters.

### 3. Tying a hover to its row
Built in `MA/hovers.py`; the rules are in `docs/design.md`, "Checks of equipment". Of 22 recorded hovers over a row that needs one, 9 count. When one makes no check, the panel says why: `At the screen's
edge: move the shop away from it`, `Not sure which row: move up or down within it`, `Move the mouse off the list to read the row`.

### 4. How long a check holds in a visit
**A player's shop turns whole pages of six** (the owner). At the end of a list of which nothing between was seen, a row's number is likely only, `7?`: so always in a shop of two pages.

| What happens | The check |
|---|---|
| The page turns, the mouse leaves, another row sells; the own shop's visit goes into its next part (`MA/visits.py:360`); the shop is seen again within 60 seconds | holds |
| Its slot shows the same piece sold | holds, now as sold, whatever alike rows show |
| Its slot shows another item or price | ended, for good; one of a sold piece stays as it is, but counts for no row |
| A piece is taken out, and the rows below it move up | goes along with its piece where one way of moving explains the rows, also on later pages; else ended |
| Another hover in the slot reads something else | the newer holds, the older is ended |
| Its page was not known, or the bar showed another page after the hover | holds without a slot: it counts for a row only where that is the one slot known with such a row |

### 5. The same shop in a later visit (part 2)
**Kept is what was seen, never what was concluded.** Each visit stores what its own slots showed and what was hovered in it, and the shop now is compared directly with that. **The earlier visits** are that
seller's with the same title, read in both, and the same map where both read it, going back from now for as long as no two neighbouring ones lie more than 7 days apart. So the 7 days are the longest gap,
not the age of a hover, and the number of visits has no limit. **A visit whose title was never read** can speak against a check, but gives none, and does not count for the gap. **A visit of that seller in between with another title or map ends the chain:** none before it counts. A check is looked for in the newest one in which that slot was hovered, and what is still missing in the one before.

**One earlier visit and now:** the fewest changes that explain the difference count: a piece taken out, so that the rows below move up; a slot with another item or price, or a sold piece for sale again;
two hovers that read other numbers in one place. A piece sold, or put up at the end, is none. **A check is taken over, sold or not, by the row in which every way with so few changes puts its piece.**

**A visit in between can only speak against a check:** the row's slot showed another item or price then, or two pieces of then can be the one in the row, or the check ended, or the row was not there yet:
that visit saw the end of its list, or all of it, without the row. A slot not seen, or not read, says nothing. After a check that ended, an older one of the same piece is not looked for either.

**What the open visit itself showed before** speaks in the same way, once a slot shows another piece or a row was put up. A check that only this speaks against is stored as ended, since no later visit could tell.

| Case | Decided |
|---|---|
| A piece was taken out in between | The page that shows it, and those before it, are certain at once; only in a shop of two pages the row that moved up to the first asks until the last is seen. A later page is settled by its own rows when seen. **Among alike rows** nobody can say which one went: those that could have moved ask again, until a hover on one of them tells |
| The rows of a last page that says `7?`, then or now | They are tried as each page they can be. The fewest changes decide, rows put up counted too here; of two equally good places none is taken. **A number found so is never stored as certain** |
| **The shop was set up anew** under the same name: more changes than a third of the rows known, in the visit with fewer | Slots say nothing then. A check goes to a row only where that is the one row alike to it, in that visit and now |
| **A check without a slot** can be of a piece on a page not seen | It goes to the one row alike to it, and only where every page was seen, in that visit and now: so never in a shop of two pages, nor after a visit whose last page was full. Of a visit from before the slots were stored nobody knows what it saw: there the shop now must be seen whole, and that visit list just one such row |
| A visit whose slots say nothing, in between: set up anew, or written by an older LeafPeek | It speaks against a check when it lists the item, and not at that price |
| A visit with neither slots nor listings | The shop was empty, and every row asks. The database cannot tell it from a visit in which nothing read, which then costs hovers only. Within a visit a picture can tell |

- **It is worked out again with each row read.** A check that no longer fits goes, without an end: twelve alike rows of which the last page shows eleven all ask again.
- **A hover always wins** over what was taken over in its slot. If it reads the same, the older check stays and nothing is added; else that one is dropped here, and not ended. So a row whose hover agreed can
  ask once more after a removal: it is rare, and left so.
- **What still ends a check** of an unchanged piece: over 7 days without a visit, another title or map, a doubt among alike rows, and, unless it is the only one alike, over a third of the list changed.
- **It stays fast:** a shop of 20 rows (the most in the records) seen 150 times in 30 days is read once in 4 ms, and a picture with new rows takes 4 ms; with 96 rows 13 and 171.

**In made-up shops,** of 100 rows hovered before those that ask again, and of 100 checks taken over those that went to a piece with other numbers (review round 6):

| Between the visits | Ask again, 4 visits | 30 visits | Wrong, 4 visits | 30 visits |
|---|---|---|---|---|
| all changes; alike rows rare, common, every row | 2.8, 4.8, 12.9 | 5.1, 6.9, 16.9 | 0.01, 0.2, 1.5 | 0.4, 0.9, 4.2 |
| 1 in 5 set up anew, every row alike | 23.7 | 24.2 | **11.2** | **19.1** |
| 1 in 5 changes swaps a piece for one alike, alike rows rare | 3.1 | 5.5 | 1.1 | 4.8 |
| 1 in 5 changes puts a new row between the others, alike rows common | 18.1 | 18.6 | 1.6 | 3.3 |

### 6. What is stored
- **The table `checks`** (built, `MA/store.py`): each check of the visit, those that ended too, with its `slot`, empty while the number is not certain. `could not read` is not stored.
- **The table `slots`** (built): each slot in sight in this visit, whether its number is certain, what it showed last (empty where never read), and `read`, the time of the check that holds there. A page not looked at since a piece before it was taken out, or since a later page's rows moved up, is left out. **A check
  that is only taken over is never named there,** so a later visit can tell what was hovered from what was concluded. Part 2 adds only an index of `checks` by visit.
- **A check that is taken over is written to `checks` with the new visit too,** with its first time, and `sold` as it is now. **It is one piece and counts once as sold,** from the first visit that has
  `sold` 1: a shop's checks with the same item, price, bundle, time read, stats and slots left are one piece. Only in the records of 22 December can two pieces share all five; they count as one.
- **A sold row that is hovered again,** where its check was not taken over, gets a new time, but is no second sale, neither on the page nor for the rule (`Store.sold` serves both): a check first read on a
  sold row is left out when an earlier visit of that shop had a sold one of that item, price, bundle, stats **and slots left**. An alike piece with others is another piece, and counts.
- **In the own shop** a part lists what sold in it as for sale, on whichever page. When the next part begins, the finished one's check says what its listing says, for sale; the one that goes on says sold. A piece
  that sold and was cleared in the same part stays sold there, since no later part would say it. A slot nobody hovered is set back only when it was first seen sold once the next part had begun. **The last part** says sold
  where its listing can say for sale; the sold table counts that sale once, also when the next visit lists it as sold.
- **An older database** gets the empty table when it is opened. Opened for reading only it does not change, and may lack `checks`, `slots` or the column `slot`: its listings are then not checked. **An
  older LeafPeek** leaves the tables alone.

## Acceptance criteria
With invented shops. Area 512 × 400 at (100, 50), scale 1, text size 1, unless said. 13 to 20 are part 2. **Each row that asks in 13 to 17 is tried beside the same shop without that condition.**

1. Blue Avenger for sale at 1,200,000: `hover to check` at (339, 218), size 10, `canopy` on `unknown`, then `1.20M, market ?` at x 441.8; sold: all `vellum` on `bark`. Also in the own shop.
2. No mark beside an Etc item, a cosmetic piece or an unread row. Every name that needs a hover has one, and a hover checks it, Hero's Gladius included.
3. After two different pictures that tie it, the mark is gone and `checks` holds every stat and the slots. After one, drawn or sent again any number of times, neither.
4. Numbers that do not read, or do not fit, under a name that does: `could not read` after two pictures. A later good hover removes it. No name: a check when one row fits, none when both do.
5. A row for sale or sold, at all 36 heights, by each neighbour (another item; the same name at another price, alike, sold, unread): its check, or none.
6. A covered row gets a check when read 3.0 seconds after, none at 3.1. Six rows read, then hovered upward, 3 seconds each: six checks. None at the picture's edge.
7. No wrong check: a list that grew under the description; the next shop; a window over the whole list or over the hovered row and those below, while it stays and once it goes.
8. Two alike rows, for sale or sold, on one page or two: each says `hover to check` until its own slot was hovered; the same row hovered twice counts once.
9. Each line of section 4's table, `sold` included, for another's shop and the own. One that ended stays in `checks`, with its end. `slot` is 8 for row 2 of page 2 of 3, and empty at `7?`.
10. Criterion 1's row at text sizes 0.6, 1, 1.32, 1.33 and 2.5: the mark is there, nothing passes the area's edges, and the price is there up to 1.32.
11. `show_checks` off: no mark and no hint, and the check is stored. No mark lies on an open description, its name read or not. Each hint appears in its case.
12. Listings, sales, usual prices and verdicts are the same with and without hovers. An older database keeps every row. After a write that a lock refused, the next stores each check once.
13. **A later visit,** more than 60 seconds after: a checked piece has no mark in the same slot, for sale, or sold since with `sold` 1. Of two alike rows with other numbers, one sold: each keeps its own
    check. It asks again for another or unread title, another map, a new price, a check that ended in a later part; not for a title misread in the first picture only. **Hovered on day 1 and seen unchanged
    on days 5, 10 and 15:** no row asks on day 15. Seen on day 1 and then on day 9: all ask.
14. **Not certain:** in a shop of two pages, `7?` both times, row 2 of the last page keeps its check; also when the page between was seen in only one of two visits of three pages. A check without a slot
    goes to the one row alike to it, in a shop seen whole; with two such rows, now or then, or a page not seen, all ask. A database with checks and no `slots` gives the same.
15. **Taken out:** of `A B B C` with both B checked, without A: no mark. Without a B: that slot asks, C does not. Of 12 alike rows with 11 now: no mark on page 1 until page 2 is read, then all ask, and no
    check has an end; a hover on slot 5 that reads what slot 6 had gives 6 to 11 their checks.
16. **Set up anew:** six different pieces, checked, in another order: no mark. With two alike among them, both ask, the others do not. Other pieces: all ask. **`A B C D E F`, then `A C D E F B`:** B asks.
17. **Three visits.** The second without a hover, with page 1 only, with a row it could not read, or written by an older LeafPeek: the third asks for nothing hovered in the first. `A` to `L` without B, the
    second showing page 1 only: in the third each of the eleven has its own check. A list of 14 that grew to 20, the second showing pages 1 and `7?`: in the third 13 and 14 keep theirs, 15 to 20 ask, and
    `slots` of the second has no certain number past 6. The second shows B at another price, written by this or an older LeafPeek: B asks in the third. `A C B`, then `A C`, then `A C B`: B asks,
    also when the last two, or an empty shop between them, are seen in one visit, and on the day after.
18. **One piece:** checked, seen for sale in a second visit, sold in a third and fourth: four rows in `checks`, one time read, `sold` 0, 0, 1, 1, and one entry on the page, dated by the third, also once
    the fourth is written again; 8 days after the third none, though a fifth shows it. When a checked row of the own shop sells, the finished part has `sold` 0, as its listing, and the next 1. A hover that
    reads other numbers than the check taken over leaves that one without an end; the same numbers add none.
19. **The page:** "Shop open now" and an item's details show the stats and slots left of a checked row, for sale and sold, `not checked` for others, and the new sentence. Two alike rows of one shop with
    other numbers: two lines, each with its slot; one checked and two not: a line with stats and one `not checked`, `2 rows`. A database without `checks`, opened for reading only, gives listings.
20. **The host accepts the page** with three items open, 15 shops for each, the longest names, sellers, titles, maps and stats, and the fullest overlay and panel.

## Risks
- **Many hovers will not count** (section 3): two different pictures are needed. Beside the same name at another price only 8 or 32 of 36 heights work.
- **A wrong tie** can still come from a list that changes while covered, or from a window over the hovered row that showed a piece of its name just there and goes within 3 seconds.
- **A piece swapped for one alike** in the same place, or in a shop of few rows or set up anew, keeps the old check (the owner accepted it). **One picture that misreads a row as sold** makes it ask again.
- **Always `could not read`:** a bow on Windows, whose "%" is not learned, and the Cash Shop twins of five names, which show no stats.
- **New rows may not always stand last,** as the model has it. With 1 in 5 changes a new row between the others, 18 in 100 rows ask again where alike rows are common, in place of 5.
- **A list that grew by a whole page,** with only its first and last page seen, can give alike pieces of the last page an old check, until the page between is seen.
- **An alike row sold, cleared and followed by another** between two visits, or on a page not looked at, is a sale nobody counts: 4 in 100 in made-up shops, most of them where all rows are alike.
- **Part 2 is tried on made-up shops only:** the records show no sale between two visits yet (round 4).

## For the QA plan (the orchestrator posts it as a comment)
QA plan. Needed: `leafpeek run --overlay`, a player's shop with equipment, and your own shop with a piece. Not tested: which prices are recorded, which does not change yet.

1. **Open a shop with equipment.** Pieces that take scrolls say `hover to check`, sold ones in dark colours; other items do not. Is it readable, and not too much?
2. **Hold the mouse on one for a second, then move off the list.** Its mark is gone; if not, does the panel say why? The same on a sold piece, and in your own shop.
3. **With the second part:** look at the shop again after two minutes, or once a checked piece has sold. No mark on what you hovered, also among pieces of one kind and price, and "Shop open now" on the web
   page shows the stats of each.
4. **When a shop has put up something new:** does it stand last in the list, or between the others? Do the pieces you hovered before still have no mark?
