# Spec: a count under a cooldown's band is not read short

"The band" is the dark area over the lower part of a slot while its item is on cooldown. "Own capture" is LeafPeek's own picture of the game.

## Capability changes

None. `reading/inventory` already says that a count under the band is read; a wrong one was a defect.

## Problem

`slots.count` (`leafpeek/builtin/slots.py`) reads digits from the left until none fits, then asks whether the next digit's place is hidden.
Without a band it looks at the hand's mask, the hand's colours and parts of digits. Under a band it looked only for some of the hand's colours.

- **The hand.** Its white and its outline are none of those colours. With the hand over the second digit, 96 was read as 9 and 554 as 5:
  588 of 76,290 made-up places, over five slots under a band. The search had found the hand at all 588.
- **The window's edge.** The last column's slots are 30 pixels wide in the reader's window, so the fourth digit of 2000 is cut off. Under a band
  it was read as 200. Without one it is not read.

No recording is known to show either.

## Goals

1. Under a band a count is read whole or not at all, with the hand over it and at the window's edge.
2. A count read rightly today with no hand near is still read.

## Non-goals

- A count while the band's edge crosses it, which is not read.
- A browser's pictures, whose rule came with the item of 2026-12-18 about them.

## Design

Under a band, a count is also not given when:

- the hand's mask reaches into the place after its last digit, as without a band;
- a further digit is cut off at the slot's right edge (at least 5 of its 8 columns in view, as without a band).

## Acceptance criteria

1. With the hand at places where it was read short, 96 and 554 under a band are not read; without the hand they are.
2. The 76,290 places again: no wrong count.
3. In the last column, 2000 under a band is not read, and 17, 200 and 1000 are.
4. Every recorded inventory window reads as before, and so does every count drawn under a band with no hand, but for cut-off ones.

## Risks

- A hand that its search does not find, and that shows none of its colours in the digit's place, would still give a short count. None of the
  76,290 places was one.

## QA plan (for the orchestrator to post)

In the game, use an item with a cooldown of which you have 10 or more, and move the mouse slowly over its count while the dark band covers it.
The Debugger shows the whole count or none, never a shorter one.
