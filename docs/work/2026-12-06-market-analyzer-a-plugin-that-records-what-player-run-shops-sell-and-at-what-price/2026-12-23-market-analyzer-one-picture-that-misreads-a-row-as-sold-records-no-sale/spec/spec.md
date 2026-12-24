# Spec: a row that one picture alone had as sold is no sale

## Capability changes

None. The Market Analyzer records what sold, as before; it no longer records a sale that its next picture takes back.

## Problem

In another player's shop `Visit.add` (`leafpeek/plugins/market_analyzer/visits.py:228` before this change) kept the most of each row that any picture showed. So a row
read as sold once stayed in the visit's listings as sold. The player's own shop is not concerned: there two pictures must agree.

**Counted on 23 December 2026, before anything was changed:**

| Where | Read as sold | Then for sale in the same place |
|---|---|---|
| 1,395 stored pictures of player shops, LeafPeek's own capture (8,326 rows) | 8 | 0 |
| 495 stored pictures of player shops from a browser (1,701 rows) | 317 | 0 |

- 9,154 times a place was read again in a later picture with the same item and price, and never was it sold before and for sale after.
- The reader explains it: a row is sold only when its whole name and its price read in the grey of a sold row (`leafpeek/builtin/player_shop.py`, `_texts`, `_row_text`). The black
  letters of a row for sale do not.
- **The owner's records** (two databases, copied, 193 visits, 456 sold rows): 24 rows are sold and for sale in one visit, 7 and 17. That is the most that can be wrong. Two alike rows of which one sold
  leave the same record, and so does a real sale during the visit. No stored picture shows any of those rows.

So the fault is possible and was not seen once. It is mended because the mend is small, and because a check of the same row is taken back already, so listing and check could disagree.

## Goals

- A row that one picture alone had as sold, and the next one that reads its place has for sale, is not recorded as sold.
- A sale that can be real is never lost for it.
- The listing and the check go by one rule.

## Non-goals

- The reader, the player's own shop, and what is stored already.
- A row that sells while the shop is open: it stays listed for sale and sold (design section 12.5, known limits).

## Design

One function, `checks.misread`, decides for both `Visit.look` (the listings) and `Checks._take_back` (the checks). The sale goes only when the next picture that reads the place shows, on the same page,
the same item, price and bundle for sale. The count does not matter, so a partly sold stack is covered. The sale **stays**:

| Case | Why |
|---|---|
| It was in the last picture before the shop closed | No picture speaks against it |
| The shop went out of sight and was opened again | The seller can have put the item up again |
| Another page was looked at since | The same |
| Two pictures had it as sold | It is certain |
| The page has another number of rows, or another item in some place | Rows were cleared or moved |
| The page is full, more rows follow, and all rows from there on are alike | The sold row can have been cleared, and the next one moved up |
| The scroll bar was hidden in the picture that had it as sold | Nobody knows which page it was |

A picture in which the place is covered, or the scroll bar hidden, decides nothing: the next one does.

## Acceptance criteria

1. Every case of the table above keeps the sale, and the plain case, the covered one and the one with a hidden bar in between record none.
2. The shop's page and `Store.sold` no longer have the row after the visit's next write.
3. A check follows the same rule: also where an alike row can have moved up, and after the shop was opened again.
4. Nothing about the player's own shop changes, nor the form of what is stored.

## Risks

- A piece that sells, is cleared, and has one alike put up in its place, all between two pictures, is taken for a misreading. That was accepted: it needs three things within a second.
- A misreading in the last picture of a visit is still recorded.

## QA plan (for the orchestrator to post)

QA plan

- **Product change:** in another player's shop, a row that one picture misread as sold is no longer recorded as sold.
- **How to check:** open a few players' shops with sold rows. On the Market Analyzer's page, each sold row is still listed as sold, also when the shop is closed right after it was opened.
- **Needs:** the Free Market.
- **Not tested:** a real misreading, since none was found in the stored pictures.
