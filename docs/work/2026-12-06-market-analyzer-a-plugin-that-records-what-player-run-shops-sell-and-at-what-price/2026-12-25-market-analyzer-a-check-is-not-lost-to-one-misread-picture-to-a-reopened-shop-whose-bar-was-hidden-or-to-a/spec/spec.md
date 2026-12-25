# Spec: checks lost to one misread picture, a reopened shop or an unread name

`MA` stands for `leafpeek/plugins/market_analyzer`. A check is the stats and enhancements left of a piece, read under the mouse and kept for its slot. A row asks when it says `hover to check`.

**Nothing is built now** (decided 2026-12-25; the request has the decisions). This spec keeps what was measured, and what is counted next.

## Capability changes

None.

## Problem

| Fault | What happens | Why it isn't built |
|---|---|---|
| **A.** One picture misreads a row's name or price | The row asks from then on, in later visits too | Never seen in 2,341 row readings. The rule tried gave up to six checks to wrong pieces where a seller takes out two pieces within 2 seconds |
| **B.** One picture has the bar of one page with the rows of another | The rows of the page whose bar was shown ask | Never seen in 46 page turns. Counted again later |
| **C.** The last hover on a later page was made with the bar hidden, and the shop closed so and opened again within a minute | In a shop of two pages its row asks | 5 of 80 stored visits ended so, and none was opened again. Reading the bar through descriptions solves most of it. Counted again later |
| **D.** A glance in which neither a row nor the bar read | All rows ask, as after a shop seen empty | In none of 143 visits. The rule tried raised wrong checks from 9 to 497 of about 2,300 rows |
| **E.** A checked piece is hovered again while its name does not read | The new check replaces the fuller one: the number behind the name, (+N), and the gender are lost | In 3 of 306 pictures. The rule tried raised wrong checks in 5 of 21 lines; the request has the numbers |

What the trials of A to C gave, of about 3,700 rows a line in made-up shops with alike rows rare: with 5 of 100 looks misread, 294 rows asked and then 202; with a wrong bar in 3 of 10 page turns, 640 and then 93; with a shop
reopened after 4 of 10 hovers, 180 and then 70. Such faults are far rarer in play.

## Goals

Know whether B or C happens in play, once the scroll bar is read through descriptions (`2026-12-25-player-shops-read-the-scroll-bar-through-an-item-description-that-lies-over-it`).

## Non-goals

Any change in the code. A, D and E are not taken up again without a new reason.

## Design

Count in stored pictures of player shops, read with that change:

- **B:** page turns with the bar read before and after, and in how many one picture has the bar of one page over the rows of another.
- **C:** visits that end after a description with the bar unread on a later page, and in how many the shop is opened again within a minute.

If either is seen, it gets a spec of its own with a measurement in made-up shops. If A is ever built, it must not undo a change that one or more removals can explain.

## Acceptance criteria

1. The two counts are in the request, with the pictures they come from.
2. For B and for C the request says whether it is built, and why.

## Risks

A fault that no stored picture shows can still happen. It costs a hover too many, and no wrong price.
