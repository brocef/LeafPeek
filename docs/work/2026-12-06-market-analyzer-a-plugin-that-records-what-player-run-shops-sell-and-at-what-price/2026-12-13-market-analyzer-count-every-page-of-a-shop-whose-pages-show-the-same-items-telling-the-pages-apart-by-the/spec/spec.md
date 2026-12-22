# Spec: count every page of a shop whose pages show the same items

**Revised on 2026-12-21.** The owner's recording of such a shop was read that day. The rule written on 2026-12-19 would still have counted
it too low (12 rows of 24), because its pages repeat every two rows. This version replaces that rule. It was tried on made-up visits;
no product code has changed.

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

1. The recorded shop counts 24 rows.
2. Rows on different pages are added up when the visit proves that the pages share no row.
3. In every other case the count is today's.

## Non-goals

- A shop whose pages give no such proof, such as one item on every place.
- The player's own shop. It is cut into parts while open and stays as it is.
- Visits saved before the change.

## Design

Beside what it gathers today, a visit holds **pages**: for a thumb place, the rows last seen there, when they were first seen so, and
when last.

### Taking a page

A page is taken when two pictures in a row have the same thumb place and exactly the same rows, every one read. Any other picture
counts as today and takes no page. A picture sent again never reaches this code (`main.py`, `Analyzer.step`).

All held pages are dropped, and the new one kept, when:

- a thumb place shows another item, price or bundle than before; or
- a new thumb place appears although the held places already fit one list, since the list's length may have changed.

### Do the held places fit one list?

- They are 0, 186 and even steps between, each within one pixel.
- There are at most 18 steps. With more, one row of the list can be under two pixels, and uneven steps would look even.
- Every page but the last has six rows.

The thumb's place is taken to follow the first row shown in proportion. Even steps are then **the same number of rows each**.

### Do the pages share rows?

They do only if each step is a scroll of 1 to 5 rows. A pair of neighbouring pages **speaks against** a scroll of so many rows when, for
some row that both pages would then show, one of these holds:

1. The two pages show another item, price or bundle there.
2. The lower page has no row there.
3. One page showed it sold, and the other showed it in stock **at a later time**. A sale explains the opposite order, so that is no
   evidence.

The pages count as sharing no row when either of these holds:

- every pair speaks against every scroll by 1 and 2 alone; or
- each of the five scrolls is spoken against by at least two pairs, by 1, 2 or 3. They need not be the same pairs for each scroll,
  since all steps are equal.

If a thumb place that showed a row sold later shows it in stock, this seller restocks rows. Point 3 is then not used again in that visit.

### In the recorded shop

- Scrolls of 1, 3 and 5: the items differ in all three pairs.
- Scrolls of 2 and 4: the items agree everywhere. Pages 1 and 2 speak against them, since rows sold on page 1 were in stock on page 2
  afterwards. So do pages 2 and 3, by the sold last row of page 2.
- Pages 3 and 4 are the same and say nothing by themselves. That they share no row follows only from the even steps.

### Counting

All held pages are added up. For each item, price and bundle, the pages' rows are taken if they are at least as many as today's count;
otherwise today's rows stay. An item is never a mix of the two, so a row that sold during the visit is not added to its own older reading.

The result is worked out anew for every picture and is never added to, so an old sum cannot stay behind.

## What was tried

Made-up visits, 200,000 in the table below, with one process and fixed seeds: lists of 7 to 60 rows (some up to 260), mostly repeating every 1 to 6
rows; paths down, up, both, and back and forth; covered rows, unread thumbs, pages seen in one picture only, and a thumb ahead of its
rows. "Too high" means more of an item than the list ever held, where today's count is not. Each cell is: too high / exact / too low.

| Visits | Today | Rule of 2026-12-19 | This rule |
|---|---|---|---|
| **The recorded shop** (24 rows) | 12 | 12 | **24** |
| Nothing changed, or rows sold (64,000) | 0 / 4,549 / 59,451 | 12 / 4,627 / 59,361 | **0 / 7,866 / 56,134** |
| One or two rows restocked (64,000) | 0 / 3,611 / 60,389 | 27 / 3,673 / 60,300 | 5 / 6,507 / 57,488 |
| A row added or removed (32,000) | 0 / 2,030 / 29,970 | 1 / 2,043 / 29,956 | 39 / 2,879 / 29,082 |
| *Against the recordings:* last page filled up with rows shown before (20,000) | 0 / 1,587 / 18,413 | 3 / 1,648 / 18,349 | **1,156** / 2,070 / 16,774 |
| *Not known to happen:* list moves by rows, thumb by whole pages (20,000) | 0 / 1,647 / 18,353 | 0 / 1,653 / 18,347 | 72 / 1,833 / 18,095 |

The first three groups hold lists moved by whole pages and lists moved by 1 to 5 rows. The shops were chosen to be hard, so the shares
say nothing about real shops.

### Simpler forms that were rejected

| Form | What went wrong |
|---|---|
| One pair is enough for each scroll (the first idea) | Too high in 116 of the restocked visits and 120 of the changed lists |
| Sold rows are no evidence | The recorded shop stays at 12 |
| The places need not be even | Too high in 10,579 of 44,000 visits moved by single rows, with nothing changed or only sales |
| A restocked row that was seen is ignored | Too high in 22 restocked visits instead of 5 |
| No limit of 18 steps | One more visit too high. The limit rests on the calculation above, not on the trial |

## Acceptance criteria

Unless said otherwise, each page is shown in two pictures. "As today" means the same rows as before the change.

1. The recorded shop, in the recorded order (0, 62, 124, 186, 124, 62, 0, 62): 24 rows. They are A 2 sold; B 9 in stock and 2 sold;
   C 8 in stock and 3 sold.
2. The same, down only: 24.
3. The same, up only (186 to 0): 12, as today, since the sold rows are seen last.
4. The same with every row of page 1 in stock: 8, as today, since nothing speaks against a scroll of 2.
5. The recorded shop, after which row 3 of page 1 is seen in stock: 12, as today.
6. Three pages of the same six different rows at 0, 93 and 186: 18. Scrolled back up: still 18.
7. As 6, with the middle page's thumb unread, or that page in one picture only: 12. The first and last page are still known to be
   different parts. (The spec of 2026-12-19 said 6 here, which its own rule did not give.)
8. As 6, then one row sold on one page, or on all three one after another: 18, and three of each item.
9. Pages of 6, 6 and 2 rows, each beginning with the same rows: 14.
10. Three different pages, and one picture with the thumb at 93 and the first page's rows: as today.
11. Lists moved by 1, 2, 3, 4 and 5 rows at a time that repeat every so many rows: as today. Also as today when one sold row is
    restocked between two pages.
12. Eighteen times the same row: as today.
13. Only pages 1 and 2 of 3 seen, or places 0, 62 and 186: as today.
14. A fourth page added after three were seen: as today until all four places are held, then 24.
15. The player's own shop: the same records and sales as today.
16. Made-up visits with fixed seeds, moved by 1 to 6 rows, with nothing changed or rows sold: never more of an item than the list held,
    unless today's count is also higher.
17. On Windows, `tools/investigate/shop_pages.py` on `shop-identical-pages-1` prints 24 rows counted.

## Risks

- **The last page.** That a list's last page is not filled up with rows already shown rests on one recording of 14 rows. If it is wrong
  for some way of scrolling, counts can be up to five or so rows too high: the recorded shop would have 20 or 22 rows, not 24.
  **`tasks/shop-scrolling.yaml` would settle this**, for the wheel and the arrows. Its result should be read before the item is completed.
- **The even steps.** The recorded shop cannot be counted without this belief, as its last two pages are the same.
- **A seller who changes the list during a visit.** This is rare in the trial but can be far off: 45 and 70 rows too high in single
  visits to long lists, after a restock. Two pairs are asked for so that one restocked row is usually not enough.
- **Still too low:** a shop scrolled only upward, a page passed in under half a second, and shops that give no proof.
- **A missed sale.** When one visit counts all pages and the next sees only some, `compare` (`visits.py:393`) finds fewer rows and
  records no sale, where today it might have.

## QA plan (for the orchestrator to post as a comment)

- **Product change:** a shop that lists the same items on several pages. Open it, stay a second on each page from top to bottom, and
  close it. The listings on the Market Analyzer's page show each row as often as the shop has it. Scroll back up as well: the same number.
- **Needed:** LeafPeek with the game open, and another player's shop whose pages repeat, with different items on a page or some sold rows
  near its top.
- **Not tested:** a shop that changes while it is open, and one item on every place.
