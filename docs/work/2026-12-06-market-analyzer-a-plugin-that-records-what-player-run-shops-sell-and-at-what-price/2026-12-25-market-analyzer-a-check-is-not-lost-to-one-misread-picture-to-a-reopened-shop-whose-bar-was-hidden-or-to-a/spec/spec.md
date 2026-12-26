# Spec: checks lost to one misread picture, a reopened shop or an unread name

A check is the stats and enhancements left of a piece, read under the mouse and kept for its slot. A row asks when it says `hover to check`.

**Nothing is worth building** (measured 2026-12-25 at commit b3d36e48, with the scroll bar read through descriptions). The item can be closed.

## Capability changes

None.

## Problem

| Fault | Seen in the stored pictures |
|---|---|
| **A.** One picture misreads a row's name or price | 0 of 11,657 row readings |
| **B.** One picture has the bar of the new page over the rows of the old one | 0 of 83 page turns |
| **B2.** The other way round: the bar of the old page over the rows of the new one | 0 of the same 83 |
| **C.** The last hover on a later page was made with the bar hidden, and the shop closed so and opened again within a minute | 3 of 77 shops were left so, and 3 were opened again. None was both |
| **D.** A glance in which neither a row nor the bar read | 0 of 143 visits, counted before the bar was read through descriptions |
| **E.** A checked piece is hovered again while its name does not read | The name did not read in 4 of 639 pictures |

### Right checks lost in 1,000 hovers

| Fault | Before the bar reader | Now | At most, now |
|---|---|---|---|
| The bar hidden, with no other fault | 149 to 167 in the four-page recording, about 0 in a browser | 0 to 0.5 | |
| A | 0 | 0 | 3 |
| B | 0 | 0 | 17 |
| B2 | 0 | 0 | 23 |
| C | 0.4 to 1.2 | under 0.1 | |
| D | 0 | 0 | 16 |
| E | about 0.1 | about 0.1 | |

- **How:** 720 made-up shops of 1 to 4 pages, about 11,600 hovers, played for each share of hidden bars. Each was played with and without each fault, and the difference counted. The faults were made far more often than in play, and then
  scaled to how often the stored pictures show them.
- **"At most"** is for a fault never seen: it could still happen in 3 of as many cases as were looked at. For B and B2 it is high because only 83 page turns are stored, not because anything points to it.
- **Share of hovers with the bar hidden throughout:** four-page recording 19 of 37 before and 1 of 37 now, browser 56 of 222 and 12 of 222.
- **Assumed:** how often pictures without a description miss the bar does not depend on the picture before. The high number of the first row depends on this.

### What one such picture costs

| Fault | Right checks lost each time |
|---|---|
| A | 0.6 to 0.9 |
| B | 1.3 to 1.5 |
| B2 | 1.6 to 2.0 |
| C | 0.2 to 0.4 (few cases) |
| D | 2.2 to 2.4 |
| E | under 0.1 |

B2 also puts checks on wrong pieces: 16 in some 2,200 such pictures. In the one looked at, the whole shop then seemed to be known, with the wrong rows on its last page, so a check without a slot seemed to have only one row that it could be of.

## Goals

Know whether any of these faults is common enough to notice. None is.

## Non-goals

Any change in the code. None of the faults is taken up again without a picture or a report that shows it.

## Design

None. **One cure for B and B2 was tried in a copy:** a picture whose rows cannot have come from those seen on its page waits until the next picture shows the same.

It was played in 2,400 shops, also with changes while the shop is open and visits that do not look at every page. That is 94,000 rows, each played without a fault, with B and with B2: 282,000 for each version.

| Alike rows | Wrong checks without a fault | With B | With B2 | Lost with B2 |
|---|---|---|---|---|
| Rare | 64, then 64 | 53, then **64** | 73, then 64 | 1,698, then 337 |
| Common | 79, then 79 | 81, then **86** | 73, then **83** | 1,243, then 907 |
| Every row | 1,043, then 1,042 | 837, then 833 | 887, then 882 | 922, then 915 |

It saves hovers but adds wrong checks in three of the nine cells, so it is not built.

If A is ever built, it must not undo a change that one or more removals can explain.

## Acceptance criteria

1. The counts of B and C are in the request, with the pictures they come from. Done.
2. For B and for C the request says whether it is built, and why. Done: neither is.

## Risks

A fault that no stored picture shows can still happen. A, B, C and D cost a hover too many. B2 can, rarely, also give a wrong check.
