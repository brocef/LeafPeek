# Spec: count every page of a shop whose pages show the same items

**Revised on 2026-12-21**, four times that day: for the owner's recording of such a shop, for the review's six decisions, for the
decision after the second trial (comment of 2026-12-22, 02:57 UTC), and for review round 1 (another price is weaker evidence).

**That last decision:** sales are worked out from today's counts, exactly as today. The count by pages is kept apart and used only for
how many rows a shop lists.

## Capability changes

- Changed: `plugins/market-analyzer`. Its gap "Two equal stacks on different parts of a shop's list count as one" becomes narrower:
  they are counted when the visit's pages prove that they are different parts of the list, under the conditions below.
- Unchanged: `reading/player-shops`. The reader already gives all that is needed.

## Problem

`Visit.add` (`leafpeek/plugins/market_analyzer/visits.py:225`) keeps each row as many times as the most it was seen in one picture.
Equal rows on different pages therefore count once. This applies to every shop but the player's own, which is gathered another way
(`visits.py:312-323`).

### The shop that was recorded

`shop-identical-pages-1`, on the Windows PC: another player's shop, moved by clicks on the scroll bar's track. A letter is an item at a
price; a small letter is a sold row.

| Thumb | 0 | 62 | 124 | 186 |
|---|---|---|---|---|
| Rows | `aabcbc` | `BCBCBc` | `BCBCBC` | `BCBCBC` |

- The list has 24 rows, sold ones included. Today's code counts 12.
- The visitor went down, back up, and down one page. Each thumb place showed the same page every time.

### What is known of the scroll bar

**Recorded:**

- The list above: four pages at 0, 62, 124 and 186, in even steps.
- A list of 14 rows, the owner's own shop, on the Mac: rows 1-6 at 0, 7-12 at 93, and 13-14 followed by empty places at 186. So
  the last page was not filled up with rows already shown, and equal steps of the thumb were equal numbers of rows.

**Not recorded:** how the mouse wheel and the arrow buttons move a list (`tasks/shop-scrolling.yaml` has no result), and whether a
seller can change a list while a visitor has it open.

### When the thumb is read

`scroll_position` (`leafpeek/builtin/player_shop.py:206`, worked out in `_scrolled`, line 249) has changed since 2026-12-19:

- It is now also given while something covers the rest of the bar, if the whole thumb and one of the arrows are in sight.
- It is now also given for a browser's pictures. It was read in 303 of 495 real ones, so pages are taken less often there.
- A list too short to scroll has the place 0.
- It is still None when something covers the thumb. In the recording that was 13 of 136 pictures, all while the list moved.

## Goals

1. The recorded shop is said to list 24 rows.
2. Rows on different pages are added up when the visit proves that the pages share no row.
3. In every other case the number is today's.
4. The sales, the prices, the old price of a changed listing, and what is stored of them are exactly today's, always.

## Non-goals

- A shop whose pages give no such proof, such as one item on every place.
- The player's own shop. It is cut into parts while open and stays as it is.
- Visits saved before the change.
- More sales found. The count by pages would find a few more, but it also invented some ("Why sales do not use it").
- Showing the number of equal rows beside each listing on the page. The page's tables have never shown it.

## Design

Beside what it gathers today, a visit holds **pages**: for a thumb place, the rows last seen there, when they were first seen so, and
when last. It also keeps every thumb place read during the visit, whether or not a page was taken there.

### Taking a page

A page is taken when two pictures in a row have the same thumb place and exactly the same rows, every one read. Any other picture
counts as today and takes no page. A picture sent again never reaches this code (`main.py`, `Analyzer.step`).

All held pages are dropped, and the new one kept, when:

- a thumb place shows another item, price or bundle than before; or
- a new thumb place appears although the held places already fit one list, since the list's length may have changed; or
- the visit is continued after it had ended, which it does when no shop was seen for 2 seconds (`GONE`): the seller may have changed the
  list meanwhile. The pictures before and after are then not two in a row either.

**A window closed for less than 2 seconds keeps its pages**, and the pictures before and after it still count as two in a row. The plugin
cannot tell this from a covered window: the reader finds a shop by the coin beside its mesos, so with the coin covered it says
"no shop", as it does with the window closed. What this risks is under "Risks".

The thumb places read are never forgotten during a visit, not even when the pages are dropped.

### Do the held places fit one list?

- Every thumb place read during the visit is a held page. A place that was passed too quickly, or that belonged to the list before it
  changed, therefore leaves the count as today.
- They are 0, 186 and even steps between, each within one pixel.
- There are at most 18 steps. With more, one row of the list can be under two pixels, and uneven steps would look even.

The thumb's place is taken to follow the first row shown in proportion. Even steps are then **the same number of rows each**.

### Do the pages share rows?

They do only if each step is a scroll of 1 to 5 rows. A pair of neighbouring pages **speaks against** a scroll of so many rows when, for
some row that both pages would then show, one of these holds:

1. The two pages show another item or bundle there.
2. The lower page has no row there.
3. One page showed it sold, and the other showed it in stock **at a later time**. A sale explains the opposite order, so that is no
   evidence.
4. The two pages show another price there. The seller may have changed it between the two pages, so this is as weak as point 3.

The pages count as sharing no row when either of these holds:

- every pair speaks against each of the five scrolls, using only evidence points 1 and 2; or
- each of the five scrolls is spoken against by at least two pairs, using all four evidence points. They need not be the same pairs for each scroll,
  since all steps are equal.

If a thumb place that showed a row sold later shows it in stock, this seller restocks rows. Point 3 is then not used again in that visit;
point 4 still is.

### In the recorded shop

- Scrolls of 1, 3 and 5: the items differ in all three pairs.
- Scrolls of 2 and 4: the items agree everywhere. Pages 1 and 2 speak against them, since rows sold on page 1 were in stock on page 2
  afterwards. So do pages 2 and 3, by the sold last row of page 2.
- Pages 3 and 4 are the same and say nothing by themselves. That they share no row follows only from the even steps.

### Counting

All held pages are added up. For each item, price and bundle, the pages' rows are taken only if they are **more** than today's count;
otherwise today's rows stay. An item is never a mix of the two, so a row that sold during the visit is not added to its own older reading.

The result is worked out anew from today's count and the pages each time the visit is written. It is never added to, and today's count
(`Visit.rows`) is not touched.

### Where it is stored

Today's number of equal rows is `listings.rows`, beside `count`, which is the number of bundles in one stack. It stays as it is.

What the pages add goes into **a table of its own**, `more_rows`: the visit, the listing it belongs to (all that a row shows), and `more`,
how many more such rows the pages show than `listings.rows`.

- A listing for which the pages prove nothing has no entry.
- `more` is below zero for an older reading of a row that the pages show otherwise by now. Its listing stays, since sales need it, but
  it no longer adds to how many rows the shop lists.

**Why not a column of `listings`**, as the decision had it: every LeafPeek until now writes its listings without naming the columns.
With one column more, it still opens the database, but every write then fails ("table listings has 11 columns but 10 values were
supplied"; tried with main's code). Going back to an older version, or from this branch to main, would stop the Market Analyzer. A table
that it does not know does not disturb it.

### Older and newer databases

- **An older database** gains the empty table when it is opened. No row of its own changes, and each shop's number stays today's.
- **Opened for reading only** (`Store.read_only`, for `leafpeek price`): nothing is added. Where the table is missing, `more` is read as 0.
- **An older LeafPeek** opens a newer database, reads today's numbers, and writes its visits as always. It never deletes a visit, so an
  entry in `more_rows` always belongs to the visit it was written for.

### Which number each reader uses

| What | Where | Number | Why |
|---|---|---|---|
| Sales, and the old price of a changed listing (`was`) | `Store.previous`, `visits.compare` | today's | The decision |
| The stock compared for sales | `visits._stock`, `_stacks`, `_newly_sold` | today's | Part of the same comparison |
| Market price beside a row, usual price, clean price | `prices.usual`, `prices.low` | neither | Each shop counts once, with its lowest price |
| Average, lowest and highest listed; history; the page's tables | `prices.item`, `prices.stream` | neither | One entry for each listing, however many equal rows it has |
| Last own price | `Store.own_listings` | neither | Prices only |
| **"Listed" on the page, for an item** | `prices.item` | **by pages** | It says how many rows were listed |
| **"listings kept" on the panel** | `Store.counts` | **by pages** | The same, for all items |

So no price changes. "Stock" in the page's tables is one stack's bundles and their size, and stays. There is nothing named `last_rows` in
the plugin; `Visit.last`, the rows of the newest picture, is not touched.

## What was tried

Made-up visits, 200,000 in the first table, with one process and fixed seeds: lists of 7 to 60 rows (some up to 260), mostly repeating every 1 to 6
rows; paths down, up, both, and back and forth; covered rows, unread thumbs, pages seen in one picture only, and a thumb ahead of its
rows. "Too high" means more of an item than the list ever held, where today's count is not. Each cell is: too high / exact / too low.

| Visits | Today | Rule of 2026-12-19 | This rule |
|---|---|---|---|
| **The recorded shop** (24 rows) | 12 | 12 | **24** |
| Nothing changed, or rows sold (64,000) | 0 / 4,549 / 59,451 | 12 / 4,627 / 59,361 | **0 / 7,697 / 56,303** |
| One or two rows restocked (64,000) | 0 / 3,611 / 60,389 | 27 / 3,673 / 60,300 | 5 / 6,333 / 57,662 |
| A row added or removed (32,000) | 0 / 2,030 / 29,970 | 1 / 2,043 / 29,956 | 33 / 2,812 / 29,155 |
| *Against the recordings:* last page filled up with rows shown before (20,000) | 0 / 1,587 / 18,413 | 3 / 1,648 / 18,349 | **1,156** / 2,050 / 16,794 |
| *Not known to happen:* list moves by rows, thumb by whole pages (20,000) | 0 / 1,647 / 18,353 | 0 / 1,653 / 18,347 | 72 / 1,829 / 18,099 |

These figures are of the rule with the condition that is now left out; leaving it out changed none of them in the trial below.

The first three groups hold lists moved by whole pages and lists moved by 1 to 5 rows. The shops were chosen to be hard, so the shares
say nothing about real shops.

### Why sales do not use it

Two visits to one shop were put through `compare`, which records the sales. Some visits saw only some pages, some stacks held several
items, and some shops were closed and opened again. "Invented" means more of an item recorded as sold than was sold.

**How many pairs had an invented sale** (each row: 20,000 pairs moved by whole pages, 12,000 moved by 1 to 3 rows):

| Pairs | Whole pages: today | this rule | By rows: today | this rule |
|---|---|---|---|---|
| No sale | 156 | **257** | 99 | **160** |
| No sale, shop reopened | 69 | **151** | 38 | **76** |
| No sale, sold rows taken out while shut | 94 | **156** | 38 | **74** |
| Sales between the visits | 235 | 282 | 144 | 195 |
| Sales during the visits | 197 | 279 | 146 | 191 |
| Sales during and between, reopened | 210 | 248 | 145 | 161 |

This is not chance: among the pairs without a sale in the first row, 102 were wrong only with this rule and 1 only with today's code.

**The cause is a visit that jumps over pages**, as when the thumb is dragged from the top to the bottom. Places 0 and 186 alone then
look like a list of two pages, and no thumb place was read between them. One visit adds up its pages, the other does not, and a row that
only one of them saw looks sold: 371 of 20,000 such pairs without a sale, where today's code invents 165.

For the listings this does no harm: the pages seen really are different parts, so the number is too low at worst.

**Not taken:** comparing the pages only when both visits held the same places. It found up to 3% more of the items sold, but rests the
sales on the new rule for a small gain.

### Which conditions the listings still need

The conditions were chosen while sales depended on them, so each was left out alone, and only the listings judged: 191,992 made-up visits,
of which 63,992 jumped over pages, missed some, or were closed and opened again. "Too high" is the number of visits with too many rows of an item.

| Left out | Too high (whole rule: 18) | Exact (whole rule: 18,760) | Kept? |
|---|---|---|---|
| Every place read is held | 23 | 19,170 | yes |
| Pages dropped at another item | 69 | 18,857 | yes |
| Pages dropped at a new place | 26 | 19,017 | yes |
| Pages dropped at reopening | 54 | 20,121 | yes |
| Even steps | 359 | 18,757 | yes |
| At most 18 steps | 18 | 18,760 | yes: one more too high in the larger trial, in the next table |
| **Every page but the last has six rows** | **18** | **18,760** | **no: it changed nothing** |
| Two pairs, not one | 153 | 21,654 | yes |
| Sold rows not used once a restock was seen | 29 | 18,848 | yes |
| Sold rows as evidence at all | 14 | 17,456 | yes: without it the recorded shop stays at 12 |
| Every pair by its items alone (the first way of proof) | 14 | 15,950 | yes: without it no list of two pages is ever counted |

### A changed price

Review round 1 found that a price changed during the visit passed for proof that two pages are different. Until then another price was full
evidence, like another item. Both rules judged the same 662,917 made-up visits: the reviewer's shops, and those of the trial above. In some
the price of one row, or of an item on all its rows, changed once; in the others nothing changed, or rows were sold, restocked, added or removed. "Too high" and "exact" are of all rows of an item, as "Listed" says them.

| Visits | Rule | Too high | Exact | Too low | Most rows too high |
|---|---|---|---|---|---|
| Moved by 1 to 5 rows, a price changed (127,856) | another price is full evidence | 356 | 7,342 | 120,158 | 91 |
| Moved by 1 to 5 rows, a price changed (127,856) | **another price is weaker evidence** | 142 | 7,344 | 120,370 | 91 |
| Moved by 1 to 5 rows, no price changed (275,635) | another price is full evidence | 156 | 19,041 | 256,438 | 38 |
| Moved by 1 to 5 rows, no price changed (275,635) | **another price is weaker evidence** | 153 | 19,020 | 256,462 | 38 |
| Moved by whole pages, a price changed (79,836) | another price is full evidence | 1,655 | 10,963 | 67,218 | 9 |
| Moved by whole pages, a price changed (79,836) | **another price is weaker evidence** | 1,631 | 10,556 | 67,649 | 9 |
| Moved by whole pages, no price changed (179,590) | another price is full evidence | 180 | 31,548 | 147,862 | 3 |
| Moved by whole pages, no price changed (179,590) | **another price is weaker evidence** | 168 | 30,897 | 148,525 | 3 |

- **The recorded shop** is said to list 24 rows by both rules.
- **Counted as the reviewer did**, for each price apart, 343 visits moved by 1 to 5 rows were too high as built, and 132 are now.
- **Taken, since too high is worse than too low.** It costs 4% of the exact counts in lists moved by whole pages where a price
  changed, and 2% elsewhere. They are lost where pages differ
  only by the price of the same item, as in a list of two pages.
- **What stays too high in lists moved by whole pages** is nearly all of another kind: a row seen at its old and its new price is counted at both. No
  single price then has more rows than the list held, but for 6 of these visits.
- The figures of the other trials stay as they are: in their shops an item has one price, so both rules say the same there.

### Simpler forms that were rejected

| Form | What went wrong |
|---|---|
| One pair is enough for each scroll (the first idea) | Too high in 106 of the restocked visits and 107 of the changed lists |
| Sold rows are no evidence | The recorded shop stays at 12 |
| The places need not be even | Too high in 83 of 44,000 visits moved by single rows, with nothing changed or only sales |
| A restocked row that was seen is ignored | Too high in 22 restocked visits instead of 5 |
| A place read but not held is ignored | Too high in 39 changed lists instead of 33 |
| The places read are forgotten with the pages | No gain, and one more thing to do |
| No limit of 18 steps | One more visit too high. The limit rests on the calculation above, not on the trial |

## Acceptance criteria

Unless said otherwise, each page is shown in two pictures. A number of rows is what the shop is said to list; "as today" means that nothing
is written beside today's rows.

1. The recorded shop, in the recorded order (0, 62, 124, 186, 124, 62, 0, 62): 24 rows. They are A 2 sold; B 9 in stock and 2 sold;
   C 8 in stock and 3 sold.
2. The same, down only: 24.
3. The same, up only (186 to 0): 12, as today, since the sold rows are seen last.
4. The same with every row of page 1 in stock: 8, as today, since nothing speaks against a scroll of 2.
5. The recorded shop, after which row 3 of page 1 is seen in stock: 12, as today.
6. Three pages of the same six different rows at 0, 93 and 186: 18. Scrolled back up: still 18.
7. As 6, with the middle page's thumb unread: 12. The first and last page are still known to be different parts. As 6, with the middle
   page in one picture only: 6, as today, since its place was read and is not held.
8. As 6, then one row sold on one page, or on all three one after another: 18, and three of each item.
9. Pages of 6, 6 and 2 rows, each beginning with the same rows: 14.
10. Three different pages, and one picture with the thumb at 93 and the first page's rows: as today.
11. Lists moved by 1, 2, 3, 4 and 5 rows at a time that repeat every so many rows: as today. Also as today when one sold row is
    restocked between two pages.
12. Eighteen times the same row: as today. Also as today when a price is changed between two pages that share rows: another price in one pair of
    pages proves nothing.
13. Only pages 1 and 2 of 3 seen, or places 0, 62 and 186: as today.
14. A fourth page added after three were seen: as today for the rest of the visit, since place 93 was read and is no longer held.
15. The player's own shop: the same records and sales as today.
16. Made-up visits with fixed seeds, moved by 1 to 6 rows, with nothing changed or rows sold: never more of an item than the list held,
    unless today's count is also higher.
17. The review's example, in two visits through the store: places 0, 93 and 186 hold `aBCDEF`, `AGHIJK` and `a`; the first visit sees page 1
    in one picture only, the second page 2. No sale.
18. A shop out of sight for 2 seconds or more, and seen again within a minute: the pages from before are not used. Out of sight for less: they
    are.
19. Through `Analyzer.step`: a picture sent again takes no page.
20. **The same sales as before the change, in every trial.** Pairs of made-up visits, some jumping over pages or reopened, with and without
    sales, go through the whole code into a database. The visits, the listings with today's rows, their old prices, and the sales are the same as
    without the change, in every pair.
21. An older database is opened, for writing and for reading only: its rows are unchanged, and it says today's numbers. One whose `more_rows` lacks a
    column is damaged, and is treated as any other damaged database.
22. A database with an entry in `more_rows` is written by the code of before the change: it opens, writes, and reads today's numbers.
23. The page's "Listed" and the panel's "listings kept" agree with the recorded shop: A 2, B 11 and C 11, and 24 in all. Every price is as without the pages.
24. On Windows, `tools/investigate/shop_pages.py` on `shop-identical-pages-1` prints 24 rows listed.

## Risks

- **The last page.** That a list's last page is not filled up with rows already shown rests on one recording of 14 rows. If it is wrong
  for some way of scrolling, most changed counts would be wrong: of the 820 counts this rule changed in 10,000 such visits without
  sales, 576 were too high (70%), by up to five or so rows. The recorded shop would have 20 or 22 rows, not 24.
  **The item is not merged until `tasks/shop-scrolling.yaml` has a result and it is read.** A wrong number would only be shown, since
  prices and sales do not use it, but it would stay in the database. It settles this for the wheel and the arrows.
- **The even steps.** The recorded shop cannot be counted without this belief, as its last two pages are the same.
- **A seller who changes the list during a visit.** This is rare in the trial but can be far off: 45 and 70 rows too high in single
  visits to long lists, after a restock. Two pairs are asked for so that one restocked row is usually not enough.
- **A price changed during a visit.** With another price as weaker evidence, 142 of 127,856 made-up visits moved by 1 to 5 rows were still too high
  after one, by up to 91 rows, and 1,631 of 79,836 moved by whole pages, by up to 9 ("A changed price").
- **A list changed while the window was shut for less than 2 seconds.** Its pages are kept, so two lists can be taken for one. In 40,000 made-up
  visits in which the window was shut for 1 second and one or two rows were added, removed or restocked meanwhile, 142 were too high
  (86 moved by whole pages, by up to 5 rows; 56 moved by 1 to 5 rows, by up to 29), against 22 with the pages dropped. Dropping them at
  every moment without the window was not taken: it would also drop them each time something covers the coin, and a seller has to make
  the change within those 2 seconds.
- **Still too low:** a shop scrolled only upward, a page passed in under half a second, and shops that give no proof.
- **Two numbers for one listing.** Someone who adds a reader of the listings has to choose. `Store.listings` gives both, as `rows` and
  `listed`, and its description says which is for what.

## QA plan (for the orchestrator to post as a comment)

- **Product change:** how many rows of an item a shop lists, where its pages repeat. Search an item on the Market Analyzer's page that you
  have not seen in a shop during the last 7 days, or note its "Listed" number. Open a shop that lists it on several pages, stay a second on each page from
  top to bottom, and close it. "Listed" has gone up by as many rows as the shop has of the item. Scroll back up as well: no more than that.
- **Needed:** LeafPeek with the game open, and another player's shop whose pages repeat, with different items on a page or some sold rows
  near its top.
- **Not tested:** a shop that changes while it is open, and one item on every place.
