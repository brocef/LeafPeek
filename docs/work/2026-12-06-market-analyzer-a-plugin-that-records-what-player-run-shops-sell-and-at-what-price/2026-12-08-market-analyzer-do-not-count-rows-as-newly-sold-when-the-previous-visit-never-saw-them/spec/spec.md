# Spec: Market Analyzer, do not count rows as newly sold when the previous visit never saw them

## Capability changes

- Changed: `leafpeek.capabilities/plugins/market-analyzer`. What a player can do is the same (record shops, see sales
  and usual prices), but fewer sales are recorded: a row shown sold now counts as a sale only when the shop's previous
  visit saw a row of that item at that price still for sale, and a shop seen again within a minute continues its visit
  instead of being compared with it. The record's Gaps gain the sales this misses and the rare case still left.
- No taxonomy change.

## Problem

`compare` (`leafpeek/plugins/market_analyzer/visits.py:113`) finds the sales since the same shop's previous finished
visit (`Store.previous`, `leafpeek/plugins/market_analyzer/store.py:60`). It counts two things for each item at each
price each, and takes the larger (`visits.py:125-129`):

1. **Newly sold rows**: each kind of sold row, as many more times as it is seen now than before
   (`visits.py:125`: `max(0, now[r] - previous[r])`). Nothing checks that the previous visit saw the row at all.
2. **A stock drop**: the fall in stock over all unsold rows, counted only when the item had that price before and this
   visit saw at least as many of its rows, sold ones included, as the previous one (`visits.py:128`, amended after the
   parent's code review).

Part 1 makes up sales in two ways:

- **The previous visit did not scroll to the row.** Visit 1 sees the top of a shop's list; visit 2, an hour later,
  scrolls to the bottom and sees a Garnet row already sold before visit 1. Visit 2 records a Garnet sale.
- **One visit split in two.** A visit ends when the shop window is not seen for `GONE` = 2 seconds (`visits.py:11`,
  `visits.py:98-100`), for example while a lit button hides it. The second half is then compared with the first half,
  which usually saw a different part of the list. Any sold row the first half did not reach is a "new" sale. A split
  visit breaks part 2 as well: if the first half saw one Opal stack of 4 and the second half sees another Opal stack of
  1, each half saw one stack, so the drop rule passes and records 3 Opal sold.

The existing tests even assert part 1's behaviour: `tests/test_market_analyzer.py:74` counts Ruby rows sold when the
previous visit had no Ruby row, and `tests/test_market_analyzer.py:92` counts a Garnet row sold when the previous visit
had no Garnet row.

**Why no rule on rows alone can be exact.** Rows are kept by what they show, not where they are (parent spec,
"Its listings"); the reader does not say which row of the list a row is. Without knowing that a visit saw the whole
list, a sold row now can always be one the previous visit missed. A rule can only say "this is a sale if the two visits
saw the same rows of this item at this price", which is the belief the drop rule already rests on. This item applies
that same belief to sold rows, bounds it so a sold row must match a row the previous visit saw for sale, and removes
the split visit, which is where the belief is most often wrong.

## Goals

1. A sold row counts as newly sold only when the shop's previous visit saw a row of the same item at the same price
   each still for sale, and that row is not seen still for sale now.
2. Newly sold rows follow the same "at least as many rows seen" condition as stock drops, so both parts of a sale rest
   on one stated belief.
3. A shop seen again soon after its visit ended continues that visit, so a split visit is never compared with its own
   first half (for sold rows and for drops).
4. A real sale seen across two visits that saw the same rows is still counted, as before.

## Non-goals

- Reading whether the first and last rows of a shop's whole list were seen. Another work item
  (`2026-12-08-say-whether-a-player-shop-s-whole-list-was-seen-from-its-scroll-bar`) adds that to `player_shop`; this
  item does not depend on it. How it could be used later is under Design, "Later".
- Sales that happen while a shop is open in front of the player (a stack seen at 5 and then at 3 in one visit). They are
  missed today and stay missed.
- Changes to the reader (`leafpeek/builtin/player_shop.py`), its tests, or the font files.
- Telling apart two equal stacks on different parts of the list (an accepted limit in the parent spec).
- The usual price, the web page and the overlay: they read the sales table and change only in having fewer sales.

## Design

### Newly sold rows

For each item (name) at each price each, with these counts of rows, each row as many times as it was kept:

| | previous visit | this visit |
|---|---|---|
| rows for sale (unsold) | `unsold_before` | `unsold_now` |
| rows shown sold | `sold_before` | `sold_now` |
| all rows (`_stacks`) | `stacks_before` | `stacks_now` |

- Nothing is compared, sold rows or drop, unless the previous visit had the item at this price and
  `stacks_now >= stacks_before` (the drop rule's condition today, now applied to both parts).
- The number of newly sold rows is at most `sold_now - sold_before` (the rows shown sold that were not shown sold
  before) and at most `unsold_before - unsold_now` (the rows the previous visit saw for sale that are not seen for sale
  now): the smaller of the two, and none when either is 0 or less. A row the previous visit never saw for sale cannot
  be one of them, since it adds to `sold_now` but not to `unsold_before`.
- Which rows' items are counted: of the sold rows that are newly shown sold (each kind, as many times as it is seen more
  now than before, as today), the ones with the fewest items, one bundle at least for a sold row that shows 0 (as
  today, `max(r.count, 1) * r.per_bundle`). Taking the fewest is the choice that cannot overcount.
- The sale is then the larger of the newly sold rows' items and the stock drop, as today.

How this handles the cases asked about:

- **A row the previous visit saw for sale and this visit sees sold**: `unsold_before - unsold_now` is 1 and
  `sold_now - sold_before` is 1: one row sold, counted. A real sale.
- **A row the previous visit never saw** (no row of that item at that price, or only already sold ones): there is
  nothing for sale before to match it, so it is not counted. If the previous visit saw the same rows, already sold, it
  is not new either (`sold_before` covers it, as today).
- **The previous visit saw some rows of the item for sale and missed a sold one, and this visit sees them all**: the
  rows for sale are still for sale, so `unsold_before - unsold_now` is 0. Not counted.

### Split visits: the same shop seen again soon continues its visit

`Visits` keeps the visits it ended in the last `JOIN` = 60 seconds, by shop (seller and server). When a shop's window
is seen and no visit is open, and that shop has a visit that ended less than `JOIN` seconds before, that visit is opened
again rather than a new one started: its rows keep gathering, it keeps its record number, and it is rewritten as open
and later as ended, as a visit is today. `Store.write` already replaces a visit's listings and sales when it rewrites it
(`store.py:48-51`), and `Store.previous` already leaves the visit itself out (`store.py:62`), so the joined visit is
compared with the shop's visit before it, not with its own first half.

Why 60 seconds: long enough to cover a window hidden for a few seconds or closed and opened again, short enough that a
player coming back to a shop a few minutes later is a new visit whose sales are counted. A sale made in that minute is
missed (a row seen both for sale and sold in one visit is kept as both, as for any sale seen while a visit is open).
The value is a constant to change if play shows otherwise. Seeing another seller's shop in between does not stop the
join: the earlier shop's visit is still found by its seller.

Visits that ended before LeafPeek was last started are not joined (the list is kept in memory only): a restart within a
minute still splits a visit, an accepted limit.

### The case still left

When both visits each missed a different row of the same item at the same price, and saw as many rows of it as each
other, the rule still counts a sale that did not happen. For example: the previous visit saw one Opal row for sale and
missed an Opal row already sold; this visit sees only the sold one. That needs both visits to miss part of the list,
with matching counts, more than a minute apart. The drop rule has the same case today. It is recorded in the
capability's Gaps.

### Later: when `player_shop` says whether the whole list was seen

Once the reader says whether the first and last rows of a shop's list were seen, a visit can keep whether it saw both
(its whole list). Then:

- When both visits saw their whole list, the rows are all the shop's rows, and the rule above is exact; the
  "at least as many rows" condition could be dropped there, which also counts a real sale that the condition misses
  today.
- When the previous visit did not see its whole list, the case still left can be closed by not counting newly sold rows
  at all, keeping only drops of stacks seen in both.

That is a separate change once the reader's fields are settled.

### Where it changes

- `leafpeek/plugins/market_analyzer/visits.py`: `compare` (the rule above and its docstring) and `Visits` (`JOIN`, the
  ended visits it keeps, and reopening one).
- `tests/test_market_analyzer.py`: the two tests that assert a sale from a row never seen before are changed to show
  the row for sale in the previous visit (they keep testing a real sale); new tests for the criteria below.
- The parent item's spec ("A sale") gets an amendment line pointing here, and the capability's Gaps are updated.

The sweep for the same defect elsewhere: `compare` is the only code that turns rows into sales (`grep -rn "sold"
leafpeek --include=*.py` outside the reader finds only `visits.py`, `store.py`, which stores what it is given, and
`main.py:79`, which skips sold rows when marking cheap ones).

## Acceptance criteria

Each is a test in `tests/test_market_analyzer.py`, run with `.venv/bin/pytest tests/test_market_analyzer.py`.

1. Previous visit: Opal 800 for sale (one row). This visit: that Opal row shown sold. `compare` gives one Opal sale at
   800 (a real sale is counted).
2. Previous visit: one Opal row only. This visit: the Opal row as before and a Garnet row shown sold. `compare` gives no
   sale (a row the previous visit never saw).
3. Previous visit: one Opal row for sale at 800. This visit: that Opal row still for sale, and an Opal row at 800 shown
   sold. `compare` gives no sale (the sold row is one the previous visit missed).
4. Previous visit: two Opal rows for sale at 800. This visit: one Opal row shown sold, the other not seen.
   `compare` gives no sale (fewer rows seen than before: the same condition as for drops).
5. Through the analyzer: a shop's first visit sees one row, Opal 800 with 4 in stock. More than `JOIN` seconds later a
   second visit sees the same Opal row, the window is then not seen for `GONE` + 1 seconds, and the shop is seen again
   scrolled down, showing another Opal 800 row with 1 in stock and a Garnet 900 row shown sold. The shop then has two
   visit records (the second one joined), and no sale is recorded. Today this records 3 Opal and 1 Garnet sold. The
   same holds with another seller's shop seen during the gap (three visit records: two of the first shop, one of the
   other).
6. Through the analyzer: a shop seen, then not seen for more than `JOIN` seconds, then seen again with a row the first
   visit saw for sale now shown sold: two visit records and that sale recorded.
7. The existing tests still pass, with the two that counted a sale from a row never seen before changed to show that
   row for sale in the previous visit; their expected sales do not change.
8. `.venv/bin/pytest -q` passes (apart from failures in `tests/test_player_shop.py` caused by other work in progress,
   which are reported), and `.venv/bin/leafpeek check-rules leafpeek/` exits 0.

## Risks

- **Fewer real sales.** A sold row whose item was not seen for sale before, and a sale where this visit saw fewer rows
  of the item than the previous one, are no longer counted. The usual price falls back to listings for longer (parent
  spec, "The usual price"). Chosen on purpose: a missed sale is better than a made-up one.
- **Joining hides a minute's sales.** A shop the player closes and opens again within a minute is one visit; a sale in
  between is missed. A shop whose owner closes it and opens a new one within a minute is joined with the old one; its
  rows are gathered together, as two parts of a list would be.
- **The case still left** (Design) can still make up a sale until the whole-list fields are used.
- **Unknown game behaviour.** Whether a visitor sees sold rows, and whether a sold row shows its old count, are open
  questions of the reader (parent spec). The rule counts rows, not their counts, so it holds either way.
