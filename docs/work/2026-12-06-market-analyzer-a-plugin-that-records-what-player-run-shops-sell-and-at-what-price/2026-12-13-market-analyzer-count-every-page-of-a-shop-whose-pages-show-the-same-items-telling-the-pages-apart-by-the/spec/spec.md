# Spec: count every page of a shop whose pages show the same items

**Decided on 2026-12-19 (orchestrator, autonomous run): not built yet. The item waits for two recordings**, `tasks/shop-identical-pages.yaml` and
`tasks/shop-scrolling.yaml`. The rule below rests on one list that was recorded moving, and would not help a shop with one item on every place. If the recordings show that
every move is a whole page, the test for shared rows can go, and the rule becomes simpler and covers such shops too.

Status: a proposal. No code has changed. The measurements were made on 2026-12-19, on every picture in the data folder.

## Capability changes

- Changed: `plugins/market-analyzer`. Its gap "Two equal stacks on different parts of a shop's list count as one" becomes
  narrower: pages repeated whole are counted, under the conditions below.
- Unchanged: `reading/player-shops`. The reader already gives all that is needed.

## Problem

`Visit.add` (`leafpeek/plugins/market_analyzer/visits.py:165`) keeps each kind of row as many times as the most it was seen
in one picture. Three pages with the same six rows therefore count as 6 rows, not 18.

### 1. The thumb's place and the list

**Only one list was ever recorded moving.** It is the 14-row list in `m0-p2-dell-2-2026-12-03`, moved by clicks on its track:

| Rows shown | Thumb | Read by the reader |
|---|---|---|
| 1-6 | 0 | yes |
| 7-12 | 93 | no, the pointer's hand is on the bar |
| 13-14, then empty places | 186 | no, the same |

- This fits `186 * page / (pages - 1)`. The last page shows two rows and empty places, which suggests that the list only ever
  stands at whole pages. A list that moves by single rows would be expected to end with six full rows.
- That is a conclusion from one list. **How the mouse wheel and the arrow buttons move a list is not recorded.**
- All other recorded shops were seen at one place only: 0 or 186 on the Mac, and 93 in two Windows pictures kept in the tests.

**By calculation, not by recording:** if the thumb is spread evenly over its 186 pixels, each step moves it by at least one
pixel up to 187 places. Two places first share a thumb place at 188 places:

- from 1,123 rows, if the list moves by pages of six;
- from 193 rows, if it moves by single rows.

The longest list the game allows is not known. The longest of the 63 visits in the analyzer's database has 18 rows.

### 2. The shop of 2026-12-13

**It is not in the data folder.** The task `tasks/shop-identical-pages.yaml` has no result, and the database has no visit of
that day. The rule below was tried on made-up visits built from the 53 different real rows in the recordings.

### 3. How often the thumb is not read

In 15 of 1,395 pictures of player shops (1.1%). Most of those pictures show a shop left alone, so this is no measure of a
player who is scrolling.

- 12: an item's description box lies over the bar.
- 3: only the pointer's hand is on the bar. They are from one scroll of the 14-row list.

### 4. Rows counted today, and the true number

| Visits | Counted today | True number |
|---|---|---|
| `m0-p2-dell-2-2026-12-03`, first visit | 14 | 14 |
| The same recording, second visit, top only | 6 | 14 |
| The other 5 recordings and 6 captures, one place each | 6 each | not known, the list goes on |
| The 63 visits in the database | 1 to 18 | cannot be told: the thumb's place is not stored |

The recordings were counted as another player's shop. None of them shows the fault. In 25 of the 63 stored visits some
row was seen more than once in one picture.

## Goals

1. Pages repeated whole are counted once per page, when the pictures prove that they are different parts of the list.
2. In every other case the count is today's.

## Non-goals

- **A shop whose pages cannot be told from a scroll of 1 to 5 rows**, such as one that sells the same row 18 times. See "Risks".
- Equal rows on pages that are not the same as a whole.
- The player's own shop, whose visit is cut into parts while it is open. It stays as today: a part that saw only the top would
  hold fewer rows than the part before it, and `compare` (`visits.py:305`) would then leave out real sales.
- Visits saved before the change. They stay as they are. Nothing is worked out again.

## Design

`Visit.rows` is gathered as today. Beside it the visit holds **pages**: for a thumb place, the rows last seen there.

**Taking a page.** A page is taken when two pictures in a row, with different picture times, have the same thumb place and the
same item, price and bundle at each place, with every row read. A picture whose thumb or any row was not read takes nothing.

**Starting anew.** All held pages are dropped, and the new one kept, when:

- a thumb place now shows another item, price or bundle than before; or
- a new thumb place appears although the held places already fitted one list. The list's length may have changed.

**Counting, when the visit is written or compared.** Pages count only if both of these hold:

1. **The held places fit one list.** They are 0, 186 and evenly spaced steps between them, each within one pixel. This does not prove
   that no page was missed: 0 and 186 alone fit too. Missing pages only make the count too low.
2. **Neighbouring pages share no row.** No scroll of 1 to 5 rows leads from the upper page to the lower one. A row is compared by
   item, price and bundle, so a sale does not make one row look like two.

Pages with the same item, price and bundle at each place are then added up. Each kind of row gets the larger of that sum and
today's count. The result is worked out each time and never stored in the visit, so an old sum cannot stay behind.

### The cases asked about

- **Scrolling back:** a thumb place holds one page, so seeing it again adds nothing.
- **Thumb not read:** the picture counts as today and takes no page.
- **A row sold or fewer left:** its place keeps only the newest reading. Today's own double entry (old and new count) remains.
- **A picture in the middle of a scroll:** one picture is never enough.

### What was tried

Each form saw the same made-up visits: lists of 7 to 24 rows, moved by pages or by single rows, with covered rows, covered thumbs
and pictures whose thumb was ahead of their rows. "Too high" means above what the list ever held, where today's count is not.

| Form | Too high, list left alone or a row sold (60,000) | Too high, rows removed or added during the visit (40,000) |
|---|---|---|
| **Proposed** | **0** | **33** |
| Add up all pages, not only repeated ones | 0 | 82 |
| One picture is enough | 95 | 62 |
| The held places need not fit one list | 0 | 544 |
| No test that neighbours share no row | 1,934 | 518 |
| No start anew for a new place | 0 | 120 |

- Among 2,000 paged visits to shops with repeated pages, the proposed rule gave the exact number in 1,105 and today's rule in
  none. In the others the count stayed too low, for example because a page was not seen in two pictures in a row.
- Whether a list can change at all while a visitor has it open is not known. No recording shows it.

## Acceptance criteria

1. Three pages of the same six different rows, at 0, 93 and 186, each in two pictures: 18 rows. Scrolled back up: still 18.
2. The same with the thumb unread in every picture of the middle page: 6 rows.
3. The same with the middle page in one picture only, or the same picture drawn twice: 6 rows.
4. A row sold on one page after all three were seen: no item at a price is counted more than three times.
5. The thumb at 93 with the first page's rows in one picture, then a different second page: no more than today.
6. A list moved by single rows over places that overlap: as today.
7. Eighteen times the same row: as today.
8. Only pages 1 and 2 of 3 seen: as today.
9. A fourth page added after three were seen whole: as today until the held places fit one list again.
10. The player's own shop: the same records and sales as today.
11. A database written before the change opens, and its rows are unchanged.
12. The recordings of section 4 give the same counts as today.

## Risks

- **The owner's shop may be one the rule leaves out.** "Identical pages" may mean one item on every place. The recording will
  show it. If it and `tasks/shop-scrolling.yaml` show that the wheel, the arrows and the track all move by whole pages, the test for
  shared rows can be dropped, and such shops are counted too.
- **A quick look stays too low.** LeafPeek reads 4 pictures a second, so a page must stay for about half a second.
- **A missed sale.** When one visit counts all pages and the next sees only some, `compare` finds fewer rows than before and records
  no sale, where today it might have.
- **The even spread of the thumb** is measured at one place between the ends (93). If another list is not spread so, its count is
  as today.

## QA plan (for the orchestrator to post as a comment)

- **Product change:** a shop with repeated pages. Open it, stay a second on each page from top to bottom, and close it. The
  listings on the Market Analyzer's page show each row as often as the shop has it. Scroll back up as well: the same number.
- **Needed:** LeafPeek with the game open, and another player's shop whose pages repeat, with different items on a page.
- **Not tested:** a shop that changes while it is open, and one item on every place.
