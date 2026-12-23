# Spec: a mark beside shop rows whose stats need a hover

`MA` stands for `leafpeek/plugins/market_analyzer`; line numbers are of commit bb8ec8c1. "The rule" is
`2026-12-19-market-analyzer-record-the-price-of-a-piece-of-equipment-only-after-…`; its newest comments win over its spec. "The sold rows' item" is
`2026-12-22-market-analyzer-the-overlay-shows-a-sold-row-s-price-too-…`, which is built first.

- **Check:** LeafPeek read a piece's stats and remaining upgrade slots under the mouse, and tied them to one row of the shop for certain.
- **Needs a hover:** the item table has a piece of that name whose `slots` is not 0. The seven without a number count, by the owner's answer.

## Capability changes

- Changed: `leafpeek.capabilities/plugins/market-analyzer`: rows that need a hover are marked, and what a hover read is kept and shown on the web page.
- New term: `leafpeek.taxonomy/equipment-check`, as above.

## Problem

The owner asked twice for the overlay to show which rows wait for a hover. Today nothing does. A hovered piece's stats serve the verdict on a scrolled piece in
another player's shop (`MA/main.py:381`) and are then forgotten; in the own shop they are not looked at.

**In copies of the records on this Mac,** 556 of the 1,074 rows for sale would be marked: 202 of 404 from LeafPeek's own capture and 354 of 670 from a browser.
They stand in 155 of 193 visits; the middle such visit has 3 of them (2.5 from a browser), the largest 17.

## Goals

- The player sees which rows need a hover, and which were tried and not read. A check is never tied to another listing; where it is not certain, there is none.
- What was read is stored, so that the rule can use it later without a new hover. Nothing recorded so far changes.

## Non-goals

- The rule: which prices are recorded, price groups, primary stats, the market value of equipment. **Until then every price is recorded as today, hovered or not.**
- The verdict on a scrolled piece, the readers, and anything under `leafpeek/platform/`.

## Design

### 1. The mark

It stands first beside the row, in the percent's place, which equipment never has. The recorded price and `market ?` follow it.

| The row | Words | Colours, all in the look |
|---|---|---|
| not checked | `hover to check` (the owner agreed to these words) | `canopy` on the tone `unknown`, 6.1 to 1 |
| hovered, not read | `could not read` | `canopy` on the tone `warning`, 9.8 to 1 |
| one of two alike checked (same item, price and bundle) | `1 of 2 checked`, beside both | as not checked |
| checked, sold, or needs no hover | no mark | |

- **Every text size.** Each has 14 letters and fits from 0.6 to 2.5. From about 1.3 the price finds no room beside it and gives way, since the row itself shows it.
- **An open description** is kept clear of marks, also one whose name does not read: `_boxes` (`MA/main.py:126`) then takes its place from `equipment_numbers`.
- **`could not read`** stays until a later hover works, the row sells, or the visit ends. It needs a certain row too.
- **The player's own shop** has the same marks, as the owner's first words include it. Under the "To sell" dialog they go with the other labels.
- **Too many?** Six rows are in sight at most, so there are never more than six marks, also in a shop with 16 pieces. They cover about an eighth of the chat there.
- **A setting,** `show_checks`, on at the start, turns the marks and the panel's hint off. Checks are made and stored either way.
- **The readers it needs** have no switch, and a plugin cannot tell a missing one from one that has read nothing yet. So the marks depend on the shop's rows alone.

### 2. What the player gets from it now

**Honestly: little.** The mark goes, and LeafPeek keeps what it read for the rule. No price and no market value changes. **One small thing is added:**
on the web page, "Shop open now" shows a checked piece's stats and slots under its name, such as `DEX 9 (+3), LUK 10 (+10), 0 slots left`.
A row not checked says so there in place of "depends on its stats". A player who shares from a browser has no overlay, so the page is their only place for the mark.
The setting's text and the release note say that prices are recorded either way.

### 3. Tying a hover to its row

A check needs all of these:

1. **Two different pictures** show the same numbers at the same place over the same row (`State.looked_at`, for the shop and the description).
2. **The hovered description is not `at_edge`.**
3. **`verdict.pair` gives one row.** It is asked with the row's number in place of its price, so that two alike rows are told apart too.
4. **The numbers fit the item** (`verdict.misfit`). Without a name, the rows at the two points that fit are tried, and exactly one must remain.
5. **The row was read,** now or earlier, *at the same place of the list*: in a picture of this visit with the scroll bar at the same position. In a list once seen
   whole, whether the bar is read or not. All is forgotten when a row read now contradicts it, when the number of rows changes, or when the shop goes out of sight.

**Why rule 5 differs from the rule's spec,** which wanted the row read in the same picture: the description covers the row it belongs to. In 20,000 made-up lists
with many equal names, scrolled and covered at random, none of 120,811 remembered rows was another listing.

**What changed since the rule's spec was written:** the hovered one's `at_edge` now includes the worn item's box, a repeated browser picture is known, and descriptions
read from a browser. `pair` and `misfit` are the same, and the measured cases, run again, too:

- **The same name at another price in the row above:** 8 of 36 heights work, 32 with the maker's line. In the row below: 32 and 8. No height gives a wrong price.
- **A moved box** that nothing guards against gives the wrong price in 2,682 of 5,760 tries. So rule 2 is needed.
- **The numbers fit** for all 31 descriptions of the recording of 4 December, and for all 77 with a name in the browser's pictures. Of 4 there without a name, 3 fit one item.

**The recorded hovers.** 79 were on a row for sale that needs one, most of them in 495 browser pictures, kept about once a second:

- 32 have a picture that gives the row and its numbers (25 with the memory the verdict has today);
- 17 were on a row never read before it was covered, 16 near two rows of the name or with the description one picture late, and 11 at the picture's edge;
- 3 had numbers that did not read, or no name and no fit.

Of the 19 that lasted two pictures, **8 would have made a check**, none of them for a wrong item. Live there are more pictures, so more rows are read in time; how many is not
measured. **So a hover will often not count at first,** and the player must learn why.

**The hint.** When two pictures show such a description over the list and no check is made, the panel and the page say why:
`The description is at the picture's edge: move the shop's window away from it`, or
`Not sure which row the mouse is on: move it off the list, then back to the middle of the row`.

### 4. How long a check holds

A check belongs to an item, its price and its bundle in one shop.

| What happens | The check |
|---|---|
| The list scrolls, the mouse leaves, another row sells or changes its price | holds |
| The own shop's visit goes into its next part (`MA/visits.py:357`) | goes with it |
| The row's own price changes | the new price needs a hover |
| More rows of that item and price are sold than before | gone, since the piece checked may be the one sold |
| A list in sight whole, every row read, does not show it | gone |
| A second hover reads something else on a single row | the newer replaces the older |

Two alike rows count as two checks when their numbers differ, or when both were hovered at different rows with the list at the same place.

**The same shop in a later visit** (the owner, 2026-12-22). The newest visit of that seller with a check of the row is looked up once, when the row is first read. Its
checks hold when all of this is true:

- **The title and the map** are the same where both visits read them. One not read says nothing: the browser's records lack the map in 119 of 130 visits.
- **The list:** of the visit with fewer different items, at least half are in the other. So a list seen in part, one sold row or one new price does not matter.
- **Not sold meanwhile:** no later visit, nor this one, shows more sold rows of that item and price.
- **That visit was within the last 7 days,** as far back as usual prices look. This limit is ours. The check stays in the database.

A shop whose seller is not read has no visit, no labels and no marks, as today. In the own capture's records 22 marked rows stood in a later visit of their seller:
19 would keep a check, 2 would ask again and 1 is new.

### 5. What is stored

One new table, `checks`: the visit, item name, price and bundle, all stats as read (name, total, added), slots left, the (+N), gender and Type where read, and when it was read.

- **Each visit holds the checks of its own rows for sale,** and a check that still holds is written with the next visit too, with its first time. So the rule needs
  one question only: does this listing have a check in its visit.
- **Written with the visit,** in the same transaction, and replaced with it, as listings are (`MA/store.py:224`). A refused write waits with its visit.
- **An older database** gets the empty table when it is opened. Opened for reading only, it does not change. **An older LeafPeek** does not see the table and works on;
  its visits have no checks, and a later lookup goes past them. `could not read` is not stored.

**Shared from a browser** at double size, shops and descriptions read, so checks work as measured above (Chrome on Windows; from a Mac only in simulated pictures).
At normal size no shop is read.

## Acceptance criteria

With invented shops. Area 512 × 400 at (100, 50), scale 1, text size 1, unless said.

1. Blue Avenger for sale at 1,200,000: `hover to check` at (339, 218), size 10, `canopy` on `unknown`, then `1.20M, market ?` at x 441.8. The same in the own shop.
2. No mark beside a sold row, an Etc item, a cosmetic piece or an unread row. Every name of `equipment.json` for sale has one, Hero's Gladius with no category included.
3. After two different pictures that tie it, the mark is gone and `checks` holds every stat and the slots. After one, drawn or sent again any number of times, neither.
4. Numbers that do not read, or do not fit, under a name that does: `could not read` after two pictures. A later good hover removes it.
5. For all 36 heights, with and without the maker's line, and each neighbour (another item; the same name at another price, alike, sold or unread): the check is the hovered row's, or none.
6. No check with `at_edge`, or on a row never read at that place of the list. A row read before the description covered it gets one, also with the bar unread in a list seen whole.
7. Without a name: a check when one row fits, none when both do.
8. Two alike rows: `1 of 2 checked` beside both after one, no mark after both; the same row hovered twice counts once.
9. Each line of section 4's table. For a later visit: held; and asked again for another title, another map, another list, a sale meanwhile, or 8 days without a visit.
10. Criterion 1's row at text sizes 0.6, 1, 1.32, 1.33 and 2.5: the mark is there, nothing passes the area's edges, and the price is there up to 1.32.
11. `show_checks` off: no mark and no hint, and the check is stored. No mark lies on an open description, its name read or not.
12. Listings, sales, usual prices and verdicts are the same with and without hovers. A database made before keeps every row; one with checks opens in the code of today.
13. The page shows a checked row's stats and slots, and the state of one not checked. Both hints appear on the panel and the page.

## Risks

- **Many hovers will not count** (section 3). If that annoys, the next step is reading more rows beside a description, not a looser rule.
- **A piece swapped at the same price** keeps the old check, as the owner accepted. So does one taken out and put back later. A new title asks again, also in the own shop.
- **A list changed while it is covered,** with no row read that shows it, can tie a hover to the old price: 343 of 116,668 rows in made-up lists that change in 1 of 33 pictures.
- **Always `could not read`:** a bow on Windows, whose "%" is not learned, and the Cash Shop twins of five names, which show no stats.
- **Not tried on the running game.** Descriptions stand in the same way over the own shop: seen in 10 recorded pictures.

## For the QA plan (the orchestrator posts it as a comment)

QA plan. Needed: `leafpeek run --overlay`, a player's shop with equipment, and your own shop with a piece. Not tested: which prices are recorded, which does not change yet.

1. **Open a shop with equipment.** Pieces for sale that take scrolls say `hover to check`; sold rows and other items do not. Is it readable, and not too much?
2. **Hold the mouse on one for a second, then move away.** Its mark is gone, and "Shop open now" on the web page shows its stats and slots. If not, does the panel say why?
3. **Do the same in your own shop.**
4. **Look at the shop again after two minutes** (with the second part): the checked piece has no mark. A piece with a new price has one.
5. **Turn `show_checks` off:** the marks go.
