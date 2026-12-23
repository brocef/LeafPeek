# Spec: a mark beside shop rows whose stats need a hover

`MA` stands for `leafpeek/plugins/market_analyzer`; line numbers are of commit bb8ec8c1. The item on a sold row's price is built first. "The rule" is
`2026-12-19-market-analyzer-record-the-price-of-a-piece-of-equipment-only-after-…`; its newest comments win over its spec.

- **Check:** LeafPeek read a piece's stats and remaining upgrade slots under the mouse, and tied them to one row of the shop.
- **Needs a hover:** the item table has a piece of that name whose `slots` is not 0. The seven without a number count, by the owner's answer.
- **Part 1** is the marks, the tie, the panel's hint, the storing and the setting. **Part 2** is a later visit (section 4) and the web page (section 2).

## Capability changes

- Changed: `leafpeek.capabilities/plugins/market-analyzer`: rows that need a hover are marked, what a hover read is kept, and (part 2) shown on the web page.
- New term: `leafpeek.taxonomy/equipment-check`, as above.

## Problem

The owner asked twice for the overlay to show which rows wait for a hover. Today nothing does. A hovered piece's stats serve the verdict on a scrolled piece in
another player's shop (`MA/main.py:381`) and are then forgotten; in the own shop they are not looked at.
**In copies of the records on this Mac,** 556 of the 1,074 rows for sale would be marked, in 155 of 193 visits. The middle such visit has 3 of them, the largest 17.

## Goals

- The player sees which rows need a hover, and which were tried and not read. Where it is not certain which row was hovered, there is no check.
- What was read is stored, so that the rule can use it later without a new hover. Nothing recorded so far changes.

## Non-goals

- The rule: which prices are recorded, price groups, primary stats, the market value of equipment. **Until then every price is recorded as today, hovered or not.**
- The verdict on a scrolled piece, the readers, how visits are joined, and anything under `leafpeek/platform/`.

## Design

### 1. The mark

It stands first beside the row, in the percent's place, which equipment never has. The recorded price and `market ?` follow it, also after a check.

| The row | Words | Colours, all in the look |
|---|---|---|
| not checked | `hover to check` (the owner agreed to these words) | `canopy` on the tone `unknown`, 6.1 to 1 |
| hovered, not read | `could not read` | `canopy` on the tone `warning`, 9.8 to 1 |
| one of two alike checked (same item, price and bundle) | `1 of 2 checked`, beside both | as not checked |
| checked, sold, or needs no hover | no mark | |

- **An open description** is kept clear of marks, also one whose name does not read: `_boxes` (`MA/main.py:126`) then takes its place from `equipment_numbers`.
- **`could not read`** stays until a later hover works, the row sells, or the visit ends. It needs a certain row too.
- **The player's own shop** has the same marks, as the owner's first words include it. Under the "To sell" dialog they go with the other labels.
- **A setting,** `show_checks`, on at the start, turns the marks and the panel's hint off. Checks are made and stored either way.

### 2. What the player gets from it now

**Honestly: little.** The mark goes, and LeafPeek keeps what it read for the rule. No price and no market value changes. The setting's text and the release note say so.
**Part 2** shows a checked piece's stats and slots on the web page, in "Shop open now", such as `DEX 9 (+3), LUK 10 (+10), 0 slots left`, and the state of a row not checked.
A player who shares from a browser has no overlay, so until part 2 they see nothing of this; their checks are stored.

### 3. Tying a hover to its row

A check needs all of these:

1. **Two different pictures** show the same numbers at the same place over the same row (`State.looked_at`, for the shop and the description).
2. **The hovered description is not `at_edge`.** A box that the picture's edge moved gives the wrong price in 2,682 of 5,760 tries.
3. **`verdict.pair` gives one row.** It is asked with the row's number in place of its price, so that two alike rows are told apart too, and with "needs a hover" in place of
   the category "Equip", which Hero's Gladius does not have.
4. **The numbers fit the item** (`verdict.misfit`). Without a name, the rows at the two points that fit are tried, and exactly one must remain.
5. **Each row that `pair` looked at was read in the hover's own two pictures, or is read soon after them** with the list at the same place. One read only before never makes a check.
   - **A row never read there before the hover:** within 3 seconds after the hovered description's last picture.
   - **A row read there before:** it must be read alike, within 3 seconds after the last picture with any description of the list. So rows can be hovered one after another, also upward.
   - **A description is the list's** when it meets rule 6 and has the name of a row known at its place. A window's piece seldom does, so hovering more of them does not prolong the wait.
6. **No row well above is unread:** one that ends more than 24 interface pixels above both the description and the hovered row. Another window may lie over the list then.

**The same place of the list** is the scroll bar at the same position. In a list once seen whole it is also a bar not read. **What was read earlier, and every waiting tie, are
forgotten** when another seller or title is read, a list once seen whole now says "not whole", the number of rows changes, a row read contradicts them, the shop goes out of sight, or its seller is not told.

**Why rule 5.** The description covers its row. Three ways to know it, in 20,000 made-up lists that change in 1 of 33 pictures, and in the 79 recorded hovers over a row that needs one:

| The row was read | Wrong ties in the lists | Hovers with one good picture | With two, as rule 1 asks |
|---|---|---|---|
| before the hover | 311 of 116,931 | 33 of 79 | 8 of 19 |
| **in the hover's pictures or soon after (chosen)** | **70 of 110,812** | **25 of 79** | **6 of 19** |
| the same, and a row never read before is refused | 1 of 76,326 | 23 of 79 | 5 of 19 |

In lists that never change, no tie is wrong. No recorded hover needed more than 2 pictures of waiting. **How many hovers count in live play is not measured.**
**The other 54:** 23 rows were not read in time, 17 were near two rows of the name or had the description a picture late, 11 were at the edge, 3 had no numbers, or no name and no fit.

**The hint.** When two pictures show such a description over the list and no check is made, the panel says why:

- at the edge: `The description is at the picture's edge: move the shop's window away from it`
- near two rows that could be it: `Not sure which row the mouse is on: move up or down within the row`
- while a tie waits for its row: `Move the mouse off the list, so that the row under it can be read`
- **Its other sentence,** `Can't price Bazlud: its stats were not read` (`MA/main.py:395`) comes today also when `equipment_numbers` did read them, and would
  contradict the check. Then it says `Can't price Bazlud: its description was not read in full`.

### 4. How long a check holds

A check belongs to an item, its price and its bundle in one shop. **"Ended" stops the check from then on: the mark is back, and no later visit takes it over.**

| What happens | The check |
|---|---|
| The list scrolls, the mouse leaves, another row sells or changes its price | holds |
| The own shop's visit goes into its next part (`MA/visits.py:357`) | goes with it |
| The shop is seen again within 60 seconds, also under a new title, and its visit goes on (`MA/visits.py:299`: one begun less than 5 minutes ago) | holds |
| The row's own price changes | the new price needs a hover |
| More rows of that item and price are sold than before | ended, since the piece checked may be the one sold; also when the list scrolls to an alike row sold long ago |
| A list in sight whole, every row read, does not show it | ended |
| A second hover reads something else on a single row | the newer holds, the older is ended |
| Two alike rows are hovered: their numbers differ, or they were different rows with the list at the same place | two checks |

**The same shop in a later visit** (part 2; the owner, 2026-12-22). When a row is first read, the visits of that seller in the last 7 days are looked through, the newest
first. The first one that matches gives its checks of the row, but none that has an end in any visit of that seller. A check keeps the time it was read in every part of a
visit, so an end in a later part of the own shop's visit counts for the earlier parts too. A visit matches when all of this is true:

- **The title** was read in both visits and is the same. **The map** is the same where both read it.
- **The list:** of the visit with fewer different items, at least half are in the other. For one or two items this says little (3 of 49 visits, 13 of 106 from a browser).
- **Not sold meanwhile:** no later visit, nor this one, shows more sold rows of that item and price.

**The evidence is thin.** Own capture: 22 marked rows stood in a later visit, 19 would hold (14 within a minute), 2 ask again, 1 is new. Browser: of 36, 2 hold, 6 ask again (a new title), 28 are new.

### 5. What is stored

One new table, `checks`: the visit, item, price, bundle, stats as read (name, total, added), slots left, the (+N), gender and Type where read, when read, and when ended (empty while it holds).

- **What is stored stays with its visit,** as its listing does, also when the row was sold, its price changed or a newer check took its place.
- **For the pricing that comes later:** an ended check does not tell which of several alike rows it belonged to, and equal checks of one key may be one piece.
- **Written with the visit,** in the same transaction, and replaced with it, as listings are (`MA/store.py:224`). A refused write waits with its visit.
  In part 2 a check that is taken over is written with the new visit too, with its first time. `could not read` is not stored.
- **An older database** gets the empty table when it is opened; opened for reading only, it does not change. **An older LeafPeek** does not see the table and works on.

## Acceptance criteria

With invented shops. Area 512 × 400 at (100, 50), scale 1, text size 1, unless said. 13 and 14 are part 2.

1. Blue Avenger for sale at 1,200,000: `hover to check` at (339, 218), size 10, `canopy` on `unknown`, then `1.20M, market ?` at x 441.8. The same in the own shop.
2. No mark beside a sold row, an Etc item, a cosmetic piece or an unread row. Every name that needs a hover has one, and a hover checks it, Hero's Gladius included.
3. After two different pictures that tie it, the mark is gone and `checks` holds every stat and the slots. After one, drawn or sent again any number of times, neither.
4. Numbers that do not read, or do not fit, under a name that does: `could not read` after two pictures. A later good hover removes it. Without a name: a check when one row
   fits, none when both do.
5. For all 36 heights, with and without the maker's line, and each neighbour (another item; the same name at another price, alike, sold or unread): the check is the hovered row's, or none.
6. In lists of six and of eight: a covered row never read before gets a check when read at the same place 3.0 seconds after its description, none at 3.1. One read before: the same after
   the list's last description, none at another price or when not read again. Six rows read, then hovered upward, 3 seconds each: six checks once the mouse leaves. None with `at_edge`.
7. No wrong check: a list of 6 that grew to 7 (144 heights: none before the rows are read again, 80 right after); the next shop with as many rows, by seller and by title;
   a window over the whole list with the mouse on row 3, also once it goes; one over the hovered row and those below, while it stays, or once it goes after 4 seconds on another of its pieces.
8. Two alike rows: `1 of 2 checked` beside both after one, no mark after both; the same row hovered twice counts once.
9. Each line of section 4's table. A check that ended is still in `checks` with its listing, and has its end.
10. Criterion 1's row at text sizes 0.6, 1, 1.32, 1.33 and 2.5: the mark is there, nothing passes the area's edges, and the price is there up to 1.32.
11. `show_checks` off: no mark and no hint, and the check is stored. No mark lies on an open description, its name read or not. Each hint appears in its case, and "its stats
    were not read" never beside numbers that read.
12. Listings, sales, usual prices and verdicts are the same with and without hovers. A database made before keeps every row. While another program holds the database, the
    write is refused; the next one stores the visit and its checks, each once.
13. A later visit holds its checks, but asks again for another or unread title, another map or list, a sale meanwhile, 8 days, or an end in a later part. Of a seller's two shops, the matching one counts.
14. The page shows a checked row's stats and slots, and the state of one not checked.

## Risks

- **Many hovers will not count** (section 3). Beside the same name at another price only 8 or 32 of 36 heights work. The next step would be reading more rows, not a looser rule.
- **A price or list that changes while covered** can still give a wrong tie: 70 of 110,812 in the made-up lists, 94 of 111,485 with a second seed. 12 and 28 of them are another piece.
- **A window over the hovered row, with no unread row well above it,** that showed a piece of the row's name just there, whose numbers fit: its stats are tied to the row if it goes
  within rule 5's 3 seconds. Rows of the list hovered meanwhile prolong them. `2026-12-22-player-shop-reader-tell-when-a-window-of-the-game-lies-over-the-shop-such-as-to-sell` would end this.
- **Alike rows more than six places apart** are never in one picture, so they count as one row, and one check clears both.
- **A piece swapped at the same price** keeps the old check, as the owner accepted. A new title asks again after 60 seconds, also in the own shop.
- **Always `could not read`:** a bow on Windows, whose "%" is not learned, and the Cash Shop twins of five names, which show no stats.
- **Not tried on the running game.** From a browser only double size reads (Chrome on Windows; from a Mac only in simulated pictures).

## For the QA plan (the orchestrator posts it as a comment)

QA plan. Needed: `leafpeek run --overlay`, a player's shop with equipment, and your own shop with a piece. Not tested: which prices are recorded, which does not change yet.

1. **Open a shop with equipment.** Pieces for sale that take scrolls say `hover to check`; sold rows and other items do not. Is it readable, and not too much?
2. **Hold the mouse on one for a second, then move off the list.** Its mark is gone; if not, does the panel say why? The same in your own shop. With `show_checks` off the marks go.
3. **With the second part:** look at the shop again after two minutes. The checked piece has no mark, and "Shop open now" on the web page shows its stats and slots.
