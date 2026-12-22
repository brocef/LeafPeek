# Spec: a second shop is not taken for the first

## Capability changes

None. `plugins/market-analyzer` never promised a seller's name for a shop whose seller is not read. This repairs a mistake in what is shown.

## Problem

Line numbers are those of commit 763228bd, in `leafpeek/plugins/market_analyzer/`.

When a shop's seller is not read, `Analyzer._seller` (`main.py:368`) answers with the seller of the visit still open. It does so for up to 2 seconds
after that seller was last read, if the title is not read or is the visit's. This is for the mouse covering the name.

A second shop, B, opened in that time with its seller unread is therefore shown as the first, A.

### Can B be stored as A?

**No.** Checked in the code and with made-up shops:

| Where | Does B get in? |
|---|---|
| Visits, listings and sales | No. `Visits.see` takes in rows only when the picture's own seller is read (`visits.py:290`). It never asks `_seller`. |
| Kept prices | No. They are worked out from the database alone. The wrong seller only decides whose prices are left out. |
| The row memory (`leafpeek.helpers.covered`) | Yes, under A's name, but it is only for drawing, is never stored, and is dropped at the next picture with no known seller. |

With B shown for 4 seconds after A, the database is the same, row for row, as with no shop shown for those 4 seconds.

So the mistake is only seen: for at most 2 seconds, A's name stands over B's rows, and the percents leave out A's prices rather than B's.

### How often can it happen?

It needs three things together. Counted on real shops, with no name printed:

| | 495 browser pictures, 2026-12-19 | The owner's database |
|---|---|---|
| Changes from one shop to another | 78 | 54 |
| Within 2 seconds | 64 (times known only to the second) | 29, and 4 more where a visit was continued later, so the time between is not known |
| The second shop's seller unread in its first picture | 5 (4 of them within 2 seconds) | not kept |
| The second shop's title unread in its first picture | 4 | not known: 7 have no title in the whole visit |
| Both shops with the same title | 0 | 2: one pair 0.9 seconds apart, the other's time not known |
| **Shown wrongly** | **0** | not known |

- An unread seller is mostly one the reader cannot read at all: in 4 of the 5 shops it stayed unread for as long as the shop was seen.
- In all 5 the title was read and was another one, so the present rule refused.
- If the parts are independent, the mistake comes about once in 250 changes of shop. That is an estimate from small counts.
- The other recordings (7,028 pictures) hold no change from one player's shop to another.

It is rare, but a player looking through a market changes shops that often, and the repair is a few lines. So it is made.

## Goals

- A shop whose seller is not read is named after the open visit only when the picture shows that it is the same shop.
- The mouse over the seller's name still changes nothing.

## Non-goals

- Reading more sellers' names. Those the reader cannot read are the item `2026-12-10-player-shop-reader-sellers-whose-names-hold-letters-the-font-lacks-...`.
- Changing what is stored, or when a visit ends.

## Design

The open visit's seller is used only when all of this holds:

1. The title, when read, is the visit's (as now).
2. When any row is read, at least one is a row the visit saw: the same item, price, bundle, stock and sold mark.
3. When no row is read, the title is read. A description box can cover the seller and every row, but not the title.

Otherwise the seller is not known, and the panel says so, as it does today once the 2 seconds are over.

### Why the rows

In the owner's database, none of the 54 shops opened after another shows a single row of the one before. Titles do repeat.

One known row is enough. A sale, or a row the mouse covered until now, may change the others while the name is covered.

"Saw" means the visit's rows or its newest picture's. In the player's own shop a row joins the visit only once two pictures read it alike.

### What was considered and left out

- **A picture with no shop between the two.** The coin the window is found by is right beside the seller's name. The mouse on its way there can hide it, and
  the labels would then vanish. Pictures that arrive far apart can also miss the moment between two shops.
- **The scroll bar.** Two shops both at the top of their lists look the same.

## Acceptance criteria

All with made-up shops, through `Analyzer.rows`, in `tests/test_market_second_shop.py`.

1. A, then within 2 seconds B with other rows and its seller unread. The panel says "A player's shop (seller not read)" and no percent is drawn. This holds with
   B's title not read, empty, and the same as A's.
2. The same with none of B's rows read and no title.
3. When A is the player's own shop, B is not called "Your shop".
4. After B, the visits, listings and sales stored equal those of a run with no shop in B's place.
5. A with its seller covered keeps its panel row and its percents, with the title read or not: with the same rows, with a row covered, and with a row sold from.
   The visit goes on when the seller is read again.
6. The same when the only row read was covered in the picture before.
7. With the seller and every row covered and the title read, the shop keeps its name.
8. The player's own shop keeps "Your shop" when its seller is covered in its second picture.

## Risks

- **A shop of one row, sold from while the mouse is on the name**, loses its name until it is read again. Nothing is stored wrongly.
- **Two shops with the same title or an unread one, and one row exactly alike**, are still taken for one, for 2 seconds at most.
- **Two shops with the same title, and no row of the second read**, are too. No percent is drawn then, since there is no row to draw it beside.
- `row-values`, waiting to be merged, shows the shop on the web page through `_seller`, so it gets the repair too.

## QA plan

No product change was asked for beyond the repair. The orchestrator posts this if it is wanted.

- **Scenario:** open one player's shop, then at once another whose seller LeafPeek does not read.
- **Expected:** the panel never names the first seller over the second shop's rows.
- **Also:** rest the mouse on a seller's name for a second. The labels beside the rows stay.
- **Needed:** the game, in the Free Market. The first scenario needs an unreadable seller and an unread or equal title, so it is left to the tests.
