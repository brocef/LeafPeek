# Spec: the hovered row keeps its labels, and the cost to make stands right of the description

Written on 23 December 2026, after the change was built and merged (41f54125, 51706609, 1d4769ad). It says what was built.

## Capability changes

- Changed: `leafpeek.capabilities/plugins/market-analyzer`: the cost to make stands to the right of the description, and below it only where there is no room.

## Problem

The owner, in play on 22 December 2026: the labels beside a shop's row went away as soon as the mouse was on it, though the description opens below the mouse. And the cost to make a scrolled piece should stand to the right of the description.

**The cause of the first:** LeafPeek took the description's box with a line above the name, for the item's maker. It does not read that line, so it always allowed for it, and the box reached up over the hovered row.

## Goals

- The row under the mouse keeps its labels. Other rows lose theirs only where the description covers them.
- The cost to make stands to the right of the description.

## Non-goals

- What the labels say, and how the cost to make is worked out.
- Reading the line that names the maker.

## Design

- **The maker's line** is left out of the box where the shop's rows show that it is not there: the mouse stands a fixed way above the box, and the row at that place is the item's. Where that is not certain, the box is taken with the line, as before.
- **The cost to make** begins past the description's right border, level with its top. It goes below the description where the worn item's box stands at the right, or where the picture may end. Where there is no room
  there either, only the panel says it.
- **The panel's hints** about a hover are shorter, at most 48 letters, since the panel cut them off.

## Acceptance criteria

1. The row under the mouse keeps its labels while a description without a maker's line is open, its name read or not.
2. A box with the maker's line hides no more than it covers; where the line cannot be ruled out, the box is taken with it.
3. The cost to make stands to the right of the description and does not touch its box.
4. It stands below the description where the right has no room, and is not drawn where there is none below either.

## Risks

- Where LeafPeek cannot rule the maker's line out, the hovered row can still lose its labels.
- At the right the lines cover a part of the game that was free before.
