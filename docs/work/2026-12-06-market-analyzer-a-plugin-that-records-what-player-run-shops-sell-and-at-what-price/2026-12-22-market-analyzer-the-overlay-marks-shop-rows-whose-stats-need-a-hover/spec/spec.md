# Spec: a mark beside shop rows whose stats need a hover

`MA` stands for `leafpeek/plugins/market_analyzer`. **Part 1 is built** (branch `checks-by-slot`, 8a3655b0; line numbers are of that commit); faults that a review found in it are being fixed, its rules
stay. "The rule" is `2026-12-19-market-analyzer-record-the-price-of-a-piece-of-equipment-only-after-…`; its spec of 2026-12-22 is meant.

- **Check:** LeafPeek read a piece's stats and remaining upgrade slots under the mouse, and tied them to one row of the shop, for sale or sold.
- **Slot:** a row's true place in the shop's whole list, from 1. **A piece is known by its slot** (the owner, 2026-12-22): rows alike in item, price and bundle are different pieces.
- **Needs a hover:** the item table has a piece of that name whose `slots` is not 0. The seven without a number count (the owner).
- **Part 2** is a later visit (section 5) and the web page (section 2).

## Capability changes
- Changed: `leafpeek.capabilities/plugins/market-analyzer`: rows that need a hover are marked, what it read is kept, and (part 2) shown on the page. New term: `leafpeek.taxonomy/equipment-check`.

## Problem
The owner asked twice for the overlay to show which rows wait for a hover. **A sold row can be hovered too:** in the recorded pictures the game opens its description. The owner wants to know what pieces
sold for, by their stats, and of 116 sold pieces in the records on this Mac only 1 had been seen for sale before. **In copies of these records** 678 rows would be marked, 556 for sale and 122 sold, in 157
of 193 visits. The middle such visit has 3, the largest 18. **Since part 1** every later visit asks for all of them again, and the web page shows nothing of what was read.

## Goals
- The player sees which rows, for sale or sold, need a hover, and which were tried and not read. Where it is not certain which was hovered, there is no check. What was read is stored.
- A piece hovered in the visit before asks for no hover again, also when it has sold since (the owner). The web page shows each piece's stats.

## Non-goals
- The verdict on a scrolled piece, the readers, how visits are joined, `leafpeek/platform/`, and the rule: which prices count, and values. **Until then every price is recorded as today, hovered or not.**

## Design

### 1. The mark
It stands first beside the row, in the percent's place, which equipment never has. The recorded price and `market ?` follow it, also after a check.

| The row | Words | Colours, all in the look |
|---|---|---|
| not checked | `hover to check` (the owner agreed to these words) | `canopy` on the tone `unknown`, 6.1 to 1 |
| hovered, not read | `could not read` | `canopy` on the tone `warning`, 9.8 to 1 |
| checked, or needs no hover | no mark | |

- **Each row speaks for its own slot:** of two alike rows each asks until it was hovered itself. **A sold row** has the same marks (the owner), in its label's dark colours, `vellum` on `bark`.
- **An open description** is kept clear of marks, also one whose name does not read (`_boxes`, `MA/main.py:154`). The row under the mouse keeps its labels, since the box begins below the mouse.
- **`could not read`** stays until a later hover works, the slot shows something else, or the visit ends. **The player's own shop** has the same marks; under the "To sell" dialog they go.
- **A setting,** `show_checks`, on at the start, turns marks and hint off; checks are stored either way.

### 2. What the player gets from it now
**Until part 2, little:** the mark goes, and LeafPeek keeps what it read for the rule. No price or market value changes, as the setting's text and the release note say. From a browser nothing is seen.
**Part 2, the web page:** "Shop open now" and an item's details show each piece's stats and slots left as read, `DEX 9 (+3), LUK 10 (+10), 0 slots left`, or `not checked`, also where a check ended.

- **The details** get a column "Stats" and a table of the last 7 days' sold rows. Their sentence (`MA/page.py:292`) becomes `These prices mix clean and scrolled pieces, also pieces that were not checked,
  and no deal is marked.` Which stats are primary, and prices by group, stay with the rule.
- **Alike rows of one shop** are one listing in the records. The page gives each checked piece a line of its own, with `slot 8` after the place where the number is certain, and one line `not checked` for
  the rest, with `2 rows` for two.
- **The host refuses a page** of more than 1,500 entries or 20,000 letters, the overlay and the panel included (`leafpeek/host/plugins.py:58`). With 15 lines in every table and three items open it has
  22,019 letters with stats of middle length, 34,283 with the longest. So a table has at most 10 lines in the item opened last and 5 in the others; when the page counts more than 18,000 letters or 1,450
  entries, 5 in all, then 3. The longest texts give 19,283, 16,283 and 12,683.

### 3. Tying a hover to its row
Built in `MA/hovers.py`; `docs/design.md`, "Checks of equipment", has the rules in full:

- **Two different pictures** show the same numbers over the same row, not moved by the picture's edge. `verdict.pair`, asked by the rows' places and not their prices, gives one row that they fit.
- **Each row that decides it was read in these two pictures, or on the same page within 3 seconds after;** one read there before and alike, within 3 seconds of the last description of the list. A row read
  only before never makes a check, and no row well above may be unread. All is forgotten with another seller, title or list, or the shop out of sight.
- **When no check is made, the panel says why:** `At the screen's edge: move the shop away from it`, `Not sure which row: move up or down within it`, `Move the mouse off the list to read the row`.
- **Of 22 recorded hovers** over a row that needs one, with two good pictures as asked here, 9 count; with one picture 33 of 88. Live play is not measured.

### 4. How long a check holds in a visit
**A player's shop turns whole pages of six** (the owner). `ShopSlots` (`leafpeek/helpers/shop_slots.py`) gives each row its number, to the Debugger too. At the end of a list of which nothing between was
seen the number is likely only, `7?`: so always in a shop of two pages. "Ended" stops a check for good.

| What happens | The check |
|---|---|
| The page turns, the mouse leaves, another row sells; the own shop's visit goes into its next part (`MA/visits.py:360`); the shop is seen again within 60 seconds | holds |
| Its slot shows the same piece sold | holds, now as sold, whatever alike rows show |
| Its slot shows another item or price | ended; one of a sold piece stays as it is, but counts for no row |
| A piece is taken out, and the rows below it move up | goes along with its piece where one way of moving explains the rows, also on later pages; else ended |
| Another hover in the slot reads something else | the newer holds, the older is ended |
| Its page was not known, or the bar showed another page after the hover | holds without a slot: it counts for a row only where that is the one slot known with such a row |

### 5. The same shop in a later visit (part 2)
**The visit before** is that seller's newest of the last 7 days with the same title, read in both, and the same map where both read it. One with neither slots nor checks is passed over.

**What each slot showed is compared with what it shows now.** LeafPeek looks for the fewest changes that explain the difference: a piece taken out, so that the rows below move up, or a slot with another
item or price. That a piece was sold, or put up at the end, is no change. **A check is taken over by the row in which every way with so few changes puts its piece;** if that is sold now, the check goes on
as sold. So the usual case is simply: the same slot, the same item, price and bundle.

| Case | Decided |
|---|---|
| A piece was taken out in between | The page that shows it, and those before it, are certain at once. A later page is settled by its own rows when seen. **Among alike rows** nobody can say which one went: those that could have moved ask again |
| The rows of a last page that says `7?`, then or now | They are tried as each page they can be. The fewest changes decide, rows put up counted too here, and of equals the shorter shop |
| A check without a slot | It goes to a row only where that is the one row alike to it, in the visit before and now |
| **The shop was set up anew** under the same name: more changes than a third of the rows known, in the visit with fewer | Slots say nothing then. Every check counts as one without a slot, and so does one whose piece the comparison cannot place |
| A visit from before the slots were stored, as those of 22 December | Each of its checks counts as one without a slot. **One that ended,** in any visit of that seller, is never taken over |
| A visit in between without a hover, or that did not show every page | It keeps for each slot it did not see what was known of it, with its check, so nothing is lost |

- **It is worked out again with each row read.** A check that no longer fits goes, without an end: twelve alike rows of which the last page shows eleven all ask again.
- **A hover always wins** over what was taken over in its slot. If it reads the same, the older check stays; else that one is ended.
- **Still asks again though hovered:** alike rows after one of them was taken out, a piece at a new price, alike rows in a shop set up anew.
- **Can still go wrong:** alike rows put up anew in another order look unchanged.

**In 2,000 made-up shops for each line,** four visits each, against the counting of review round 4 (round 5 has the rest). "Wrong" is a check given to a piece with other numbers:

| Between the visits | Hovered before, asks again: counting | by slot | Wrong: counting | by slot |
|---|---|---|---|---|
| all changes, alike rows rare | 1,243 of 32,559 | 757 of 32,968 | 97 of 31,424 | 9 of 32,223 |
| all changes, alike rows common | 7,987 of 29,359 | 1,425 of 32,470 | 620 of 22,044 | 41 of 31,082 |
| only sales, every row alike | 23,322 of 32,624 | 17 of 34,227 | 267 of 9,423 | 4 of 34,215 |
| 1 in 5 set up anew, every row alike | 20,728 of 28,899 | 6,616 of 29,961 | 263 of 8,310 | **2,448 of 24,516** |

### 6. What is stored
- **The table `checks`** (built): the visit, item, price, bundle, stats as read (name, total, added), slots left, the (+N), gender and Type where read, when read, when ended (empty while it holds), `sold`,
  and `slot`, empty while the number is not certain. It is written with the visit in one transaction and replaced with it, as listings are (`MA/store.py:230`). `could not read` is not stored.
- **Part 2 adds a table `slots`:** the visit, the slot, whether its number is certain, the item, price, bundle, count and `sold` it showed last, when that was, and the time of the check that holds there.
  The checks alone do not say that a piece above them was taken out. The item that compares visits slot by slot needs the same rows.
- **A check that is taken over is written with the new visit too,** with its first time, and `sold` as it is now. **It is one piece and counts once as sold:** a seller's checks with the same item, price,
  bundle and time read are one piece in however many visits, sold from the first that has `sold` 1. Two checks made from one picture have the same time today (`MA/main.py:440`); the second gets one a millisecond later.
- **In the own shop** a sale is seen one picture before the visit is cut. The finished part's check says what its listing says, for sale; the one that goes on in the next part says sold.
- **An older database** gets the empty table when it is opened. Opened for reading only it does not change, and may lack `checks`, `slots` or the column `slot`: its listings are then not checked. **An
  older LeafPeek** leaves the tables alone.

## Acceptance criteria
With invented shops. Area 512 × 400 at (100, 50), scale 1, text size 1, unless said. 13 to 20 are part 2, the others are built.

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
    check. It asks again for another or unread title, another map, a visit 8 days ago, a new price, and a check that ended in a later part.
14. **Not certain:** in a shop of two pages, `7?` both times, row 2 of the last page keeps its check; also when the page between was seen in only one of two visits of three pages. A check without a slot
    goes to the one row alike to it; with two such rows, now or then, all ask. A database with checks and no `slots` gives the same.
15. **Taken out:** of `A B B C` with both B checked, without A: no mark. Without a B: that slot asks, C does not. Of 12 alike rows with 11 now: no mark on page 1 until page 2 is read, then all ask, and no
    check has an end. A row gone on page 1: page 2's checks stand one slot higher once page 2 is read, also in a third visit when the second did not show page 2.
16. **Set up anew:** six different pieces, checked, in another order: no mark. With two alike among them, both ask, the others do not. A shop of the same name with other pieces: all ask.
17. **In between:** a visit without a hover; one that showed page 1 only; one written by an older LeafPeek: the third visit asks for nothing that the first had hovered.
18. **One piece:** checked, seen for sale in a second visit, sold in a third and fourth: four rows in `checks`, one time read, `sold` 0, 0, 1, 1. Two rows tied from one picture have two times. When a
    checked row of the own shop sells, the finished part has `sold` 0, as its listing, and the next 1. A hover that reads other numbers ends the check taken over; the same numbers add none.
19. **The page:** "Shop open now" and an item's details show the stats and slots left of a checked row, for sale and sold, `not checked` for others, and the new sentence. Two alike rows of one shop with
    other numbers: two lines, each with its slot; one checked and two not: a line with stats and one `not checked`, `2 rows`. A database without `checks`, opened for reading only, gives listings.
20. **The host accepts the page** with three items open, 15 shops for each, the longest names, sellers, titles, maps and stats, and the fullest overlay and panel.

## Risks
- **Many hovers will not count** (section 3). Beside the same name at another price only 8 or 32 of 36 heights work.
- **A wrong tie** can still come from a list that changes while covered, or from a window over the hovered row that showed a piece of its name just there and goes within 3 seconds.
- **A piece swapped for one alike,** also in a shop set up anew, keeps the old check, as the owner accepted for the same price. **One picture that misreads a row as sold** makes it ask again.
- **Always `could not read`:** a bow on Windows, whose "%" is not learned, and the Cash Shop twins of five names, which show no stats.
- **Part 2 is tried on made-up shops only:** the records show no sale between two visits yet (round 4).

## For the QA plan (the orchestrator posts it as a comment)

QA plan. Needed: `leafpeek run --overlay`, a player's shop with equipment, and your own shop with a piece. Not tested: which prices are recorded, which does not change yet.

1. **Open a shop with equipment.** Pieces that take scrolls say `hover to check`, sold ones in dark colours; other items do not. Is it readable, and not too much?
2. **Hold the mouse on one for a second, then move off the list.** Its mark is gone; if not, does the panel say why? The same on a sold piece, and in your own shop.
3. **With the second part:** look at the shop again after two minutes, or once a checked piece has sold. No mark on what you hovered, also among pieces of one kind and price, and "Shop open now" on the web
   page shows the stats of each.
