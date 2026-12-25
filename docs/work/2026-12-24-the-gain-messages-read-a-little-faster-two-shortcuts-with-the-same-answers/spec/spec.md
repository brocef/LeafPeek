# Spec: the gain messages, two shortcuts

## Capability changes

None.

## Problem

As the request says. Measured again on the Mac on 2026-12-25, its numbers hold: with no window open the reader takes 1.5 to 2.4 of 4 to 5 ms a picture, most of it where no message is.

## Goals

The reader takes at least a quarter less while grinding, with the same answers.

## Non-goals

What the request names as not worth it. The way a browser's lines are read (`_item_drawn`).

## Design

1. **All phrases at once** (`_phrase`). One multiplication gives, for all 21 layouts, how much brighter the ink is than its shadow. A layout more than 1 under the limit of 50 is left out. Today's check
   still decides on the others.
2. **The bracket first** (`_item`). Whether the last bracket is ink is asked of its pixels alone, before the whole line's ink is worked out. It is the same question for the same pixels.

## Acceptance criteria

1. The comparison over all stored pictures of the item 2026-12-25-faster-third-round-... finds no difference, the lines' strengths included.
2. Old and new timed in turn: at least a quarter less for the reader while grinding.
3. A test compares the sums made at once with those made one by one, and shows that today's check still decides.

## Risks

- **The sums differ in their last digits** from today's: by less than 0.000001, where 1 is left for it.
