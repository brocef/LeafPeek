# Spec: a mark beside shop rows whose stats need a hover

`MA` stands for `leafpeek/plugins/market_analyzer`; line numbers are of commit bb8ec8c1. The item on a sold row's price is built first. "The rule" is
`2026-12-19-market-analyzer-record-the-price-of-a-piece-of-equipment-only-after-…`; its spec of 2026-12-22 is meant.

- **Check:** LeafPeek read a piece's stats and remaining upgrade slots under the mouse, and tied them to one row of the shop, for sale or sold.
- **Needs a hover:** the item table has a piece of that name whose `slots` is not 0. The seven without a number count, by the owner's answer.
- **Part 1** is the marks, the tie, the panel's hint, the storing and the setting. **Part 2** is a later visit (section 4) and the web page (section 2).

## Capability changes

- Changed: `leafpeek.capabilities/plugins/market-analyzer`: rows that need a hover are marked, what it read is kept, and (part 2) shown on the page. New term: `leafpeek.taxonomy/equipment-check`.

## Problem

The owner asked twice for the overlay to show which rows wait for a hover. Today nothing does. A hovered piece's stats serve the verdict on a scrolled piece in
another player's shop (`MA/main.py:381`) and are then forgotten. **A sold row can be hovered too:** in the recorded pictures the game opens its description. The owner wants to know
what pieces sold for, by their stats, and of 116 sold pieces in the records on this Mac only 1 had been seen for sale before. **In copies of these records** 678 rows would be marked,
556 for sale and 122 sold, in 157 of 193 visits. The middle such visit has 3, the largest 18.

## Goals

- The player sees which rows, for sale or sold, need a hover, and which were tried and not read. Where it is not certain which was hovered, there is no check. What was read is stored.

## Non-goals

- The verdict on a scrolled piece, the readers, how visits are joined, anything under `leafpeek/platform/`, and the rule: which prices count, price groups, primary stats, values.
  **Until the rule is built every price is recorded as today, hovered or not.**

## Design

### 1. The mark

It stands first beside the row, in the percent's place, which equipment never has. The recorded price and `market ?` follow it, also after a check.

| The row | Words | Colours, all in the look |
|---|---|---|
| not checked | `hover to check` (the owner agreed to these words) | `canopy` on the tone `unknown`, 6.1 to 1 |
| hovered, not read | `could not read` | `canopy` on the tone `warning`, 9.8 to 1 |
| one of two alike checked (same item, price and bundle, both for sale or both sold) | `1 of 2 checked`, beside both | as not checked |
| checked, or needs no hover | no mark | |

- **A sold row** has the same marks (the owner, 2026-12-22), in its label's dark colours, `vellum` on `bark` (8.1 to 1). This replaces the sold rows' item, which gave it none.
- **An open description** is kept clear of marks, also one whose name does not read: `_boxes` (`MA/main.py:126`) then takes its place from `equipment_numbers`.
- **`could not read`** stays until a later hover works, the row sells, or the visit ends. It needs a certain row too.
- **The player's own shop** has the same marks; under the "To sell" dialog they go. **A setting,** `show_checks`, on at the start, turns marks and hint off; checks are stored either way.

### 2. What the player gets from it now

**Honestly: little.** The mark goes, and LeafPeek keeps what it read for the rule. No price or market value changes, as the setting's text and the release note say. From a browser nothing is seen until part 2.
**Part 2, the web page:** "Shop open now" and an item's details show each listing's stats and slots left as read, `DEX 9 (+3), LUK 10 (+10), 0 slots left`, or `not checked`, also where a
check ended. The details get a column "Stats" and a table of the last 7 days' sold rows. Their sentence (`MA/page.py:292`) becomes `These prices mix clean and scrolled pieces,
also pieces that were not checked, and no deal is marked.` Which stats are primary, and prices by group, stay with the rule.

### 3. Tying a hover to its row

A check needs all of these:

1. **Two different pictures** show the same numbers at the same place over the same row (`State.looked_at`, for the shop and the description).
2. **The hovered description is not `at_edge`.** A box that the picture's edge moved gives the wrong price in 2,682 of 5,760 tries.
3. **`verdict.pair` gives one row.** It is asked with the row's number in place of its price, so that two alike rows are told apart too, with "needs a hover" in place of the
   category "Equip", which Hero's Gladius does not have, and with no row called sold: for the tie a sold row is a row like any other. `pair` and the verdict do not change.
4. **The numbers fit the item** (`verdict.misfit`). Without a name, the rows at the two points that fit are tried, and exactly one must remain.
5. **Each row that `pair` looked at was read in the hover's own two pictures, or is read soon after them** with the list at the same place. One read only before never makes a check.
   - **A row never read there before the hover:** within 3 seconds after the hovered description's last picture.
   - **A row read there before:** read alike (item, price, bundle; it may have sold) within 3 seconds after the last picture with any description of the list. So the mouse can go up it.
   - **A description is the list's** when it meets rule 6 and has the name of a row known at its place. A window's piece seldom does, so hovering more of them does not prolong the wait.
6. **No row well above is unread:** one that ends more than 24 interface pixels above both the description and the hovered row. Another window may lie over the list then.

**The same place of the list** is the scroll bar at the same position. In a list once seen whole it is also a bar not read. **What was read earlier, and every waiting tie, are
forgotten** when another seller or title is read, a list once seen whole now says "not whole", the number of rows changes, a row read contradicts them, the shop goes out of sight, or its seller is not told.

**Why rule 5.** In 20,000 made-up lists that change in 1 of 33 pictures, 70 of 110,812 ties are wrong with it, and 311 of 116,931 where a row read only before the hover is enough.
**Recorded hovers** over a row that needs one: with one good picture 33 of 88 count, with two, as rule 1 asks, 9 of 22. Live play is not measured. Sold rows read as well as others (round 3).

**The hint.** When two pictures show such a description over the list and no check is made, the panel says why:

- at the edge: `The description is at the picture's edge: move the shop's window away from it`
- near two rows that could be it: `Not sure which row the mouse is on: move up or down within the row`
- while a tie waits for its row: `Move the mouse off the list, so that the row under it can be read`
- **Its other sentence,** `Can't price Bazlud: its stats were not read` (`MA/main.py:395`), ends in `its description was not read in full` where `equipment_numbers` did read them.

### 4. How long a check holds

A check belongs to an item, its price and its bundle in one shop, and to a row for sale or a sold one. **"Ended" stops the check from then on: the mark is back, and no later visit takes it over.**

| What happens | The check |
|---|---|
| The list scrolls, the mouse leaves, another row sells or changes its price; the own shop's visit goes into its next part (`MA/visits.py:357`); the shop is seen again within 60 seconds and its visit goes on (`MA/visits.py:299`), also under a new title | holds |
| The row's own price changes | the new price needs a hover |
| Checked for sale; now the place of the list where it was hovered shows it sold, nothing was forgotten since (section 3), and no picture showed two rows of that item and price | **holds, now as sold** |
| Checked for sale; more rows of that item and price are sold than before in any other way, also when the list scrolls to an alike row sold long ago; or a list in sight whole, every row read, does not show it | ended |
| Checked as sold; the row leaves the list, or an alike row sells | holds: the price stays true |
| A second hover reads something else on a single row | the newer holds, the older is ended |
| Two alike rows are hovered: their numbers differ, or they were different rows with the list at the same place | two checks |

**The same shop in a later visit** (part 2; the owner, 2026-12-22). The visits of that seller in the last 7 days are looked through, the newest first. "The visit before" is the first
that matches and holds a check of the row's item, price and bundle. A check that has an end in any visit of that seller, or in a later part of one, is never taken over.
**A visit matches** when the title was read in both and is the same, the map is the same where both read it, and of the visit with fewer different items at least half are in the other.
Sold rows count by their names too, so a sale does not make it another shop.

**A piece hovered in the visit before asks for no hover, also when it has sold since.** Which rows take its checks is told by counting the rows of that item, price and bundle:

| Now, against the visit before | Checks taken over |
|---|---|
| None sold since, and no row missing | all, as they were; an alike row put up since gives `1 of 2 checked` |
| All that were for sale have sold, no row more or fewer: **so also a single piece that sold** | all, as sold |
| No row more, and every one was checked, with the same numbers | one for each row, as sold for a sold one: which of them sold does not matter |
| Anything else: one of two sold whose numbers differ, or with only one checked; one sold and an alike one was put up | those of the rows sold before, if no row is missing; the others say `hover to check`, for sale and sold |

- **Visits in between count too:** a row more, or one more sold, in one of them is one more now. **It is counted again with each row read;** a check that no longer fits goes, without an end.
- **From then on** its row's place is the check's place, and a sale seen there is the table at the top. Any other row that is sold is counted here, and ends nothing.
- **In made-up shops** 96 of 100 sold pieces hovered before ask for no hover (68 until now), and 13 of 7,309 checks so taken over went to a piece with other numbers. The records show no such sale yet (round 4).

### 5. What is stored

One new table, `checks`: the visit, item, price, bundle, stats as read (name, total, added), slots left, the (+N), gender and Type where read,
when read, when ended (empty while it holds), and `sold`: 1 for a check of a sold row, also of one that sold after its hover.

- **What is stored stays with its visit,** as its listing does, also when it ended. An ended check does not tell which of several alike rows it was.
- **Written with the visit,** in the same transaction, and replaced with it, as listings are (`MA/store.py:224`). A refused write waits with its visit. `could not read` is not stored.
  In part 2 a check that is taken over is written with the new visit too, with its first time, and `sold` as it is now.
  **It is one piece and counts once:** a seller's checks with the same item, price, bundle and time read are one piece in however many visits, and a sold one from the first that has `sold` 1.
- **An older database** gets the empty table when it is opened; opened for reading only, it does not change. **An older LeafPeek** does not see the table and works on.

## Acceptance criteria

With invented shops. Area 512 × 400 at (100, 50), scale 1, text size 1, unless said. 13 and 14 are part 2.

1. Blue Avenger for sale at 1,200,000: `hover to check` at (339, 218), size 10, `canopy` on `unknown`, then `1.20M, market ?` at x 441.8. The same in the own shop.
   The same row sold: the same words at the same places, all `vellum` on `bark`, and a hover checks it.
2. No mark beside an Etc item, a cosmetic piece or an unread row. Every name that needs a hover has one, and a hover checks it, Hero's Gladius included.
3. After two different pictures that tie it, the mark is gone and `checks` holds every stat and the slots. After one, drawn or sent again any number of times, neither.
4. Numbers that do not read, or do not fit, under a name that does: `could not read` after two pictures. A later good hover removes it. No name: a check when one row fits, none when both do.
5. A row for sale or sold, at all 36 heights, with and without the maker's line, by each neighbour (another item; the same name at another price, alike, sold, unread): its check, or none.
6. In lists of six and of eight: a covered row never read before gets a check when read at the same place 3.0 seconds after its description, none at 3.1. One read before: the same after
   the list's last description, none at another price or when not read again. Six rows read, then hovered upward, 3 seconds each: six checks once the mouse leaves. None with `at_edge`.
7. No wrong check: a list of 6 that grew to 7 (144 heights: none before the rows are read again, 80 right after); the next shop with as many rows, by seller and by title;
   a window over the whole list with the mouse on row 3, also once it goes; one over the hovered row and those below, while it stays, or once it goes after 4 seconds on another of its pieces.
8. Two alike rows, both for sale or both sold: `1 of 2 checked` beside both after one, no mark after both; the same row hovered twice counts once. One sold, one for sale: each has its own.
9. Each line of section 4's table, `sold` included; a check never goes to an alike row, near or far in the list. One that ended is still in `checks` with its listing, and has its end.
10. Criterion 1's row at text sizes 0.6, 1, 1.32, 1.33 and 2.5: the mark is there, nothing passes the area's edges, and the price is there up to 1.32.
11. `show_checks` off: no mark and no hint, and the check is stored. No mark lies on an open description, its name read or not. Each hint appears in its case, and "its stats
    were not read" never beside numbers that read.
12. Listings, sales, usual prices and verdicts are the same with and without hovers. An older database keeps every row. After a write that a lock refused, the next stores each check once.
13. A later visit holds its checks, but asks again for another or unread title, another map or list, 8 days, or an end in a later part. Of a seller's two shops, the matching one counts.
    Sold since: a single checked piece has no mark and `sold` 1, two visits later too, as one piece; so have two alike, both sold, and two with the same numbers, one sold. With other numbers,
    one unchecked, or an alike one put up: `hover to check` beside both. An alike sold row that is read before the checked one, still for sale: no mark, then the mark beside both.
14. "Shop open now" and an item's details show the stats and slots of a checked row, for sale and sold, and `not checked` for others; the details have the new sentence.

## Risks

- **Many hovers will not count** (section 3). Beside the same name at another price only 8 or 32 of 36 heights work. The next step would be reading more rows, not a looser rule.
- **A price or list that changes while covered** can still give a wrong tie: 12 of the 70 in the made-up lists are another piece.
- **A window over the hovered row, with no unread row well above it,** that showed a piece of the row's name just there, whose numbers fit: its stats are tied to the row if it goes
  within rule 5's 3 seconds. Rows of the list hovered meanwhile prolong them. `2026-12-22-player-shop-reader-tell-when-a-window-of-the-game-lies-over-the-shop-such-as-to-sell` would end this.
- **Alike rows more than six places apart** count as one row, and one check clears both. **A piece swapped at the same price,** also a sold one, keeps the old check, as the owner accepted. **A later visit
  that sees part of a list** can take an alike sold row, unseen before, for the checked piece, until that piece is read too.
- **Always `could not read`:** a bow on Windows, whose "%" is not learned, and the Cash Shop twins of five names, which show no stats.
- **Not tried on the running game.** A sold row's description was seen in other players' shops only, not in the own one. From a browser only double size reads (Chrome on Windows; from a Mac only in simulated pictures).

## For the QA plan (the orchestrator posts it as a comment)

QA plan. Needed: `leafpeek run --overlay`, a player's shop with equipment, and your own shop with a piece. Not tested: which prices are recorded, which does not change yet.

1. **Open a shop with equipment.** Pieces that take scrolls say `hover to check`, sold ones in dark colours; other items do not. Is it readable, and not too much?
2. **Hold the mouse on one for a second, then move off the list.** Its mark is gone; if not, does the panel say why? The same on a sold piece, and in your own shop. With `show_checks` off the marks go.
3. **With the second part:** look at the shop again after two minutes, or once a checked piece has sold. It has no mark, and "Shop open now" on the web page shows its stats and slots.
