# Spec: a player shop's empty slots are known under a description, and a hover's check stays

Written after the build, on 26 December 2026: the owner reported the fault while playing, and the mend came first. It describes what was built and reviewed.

## Capability changes

- Changed: `reading/player-shops`. An empty slot is known also under a description, and the Debugger shows it.

## Problem

A description lies over the empty places below a short list. `player_shop._row` could not read them, so they counted as rows that do not read. The list looked longer during a hover than after it.
`ShopSlots` took the shorter list for another one, and the checks of its page ended. The player was asked for the same hover again.

## Goals

The request's four points.

## Non-goals

- A hover on a row below one that does not read, and the reason for a refused hover: an item of its own.
- An item dragged over the own shop's list: an item of its own.

## Design

- **An empty slot** (`player_shop._empty_under`): the place of the row's picture is all of the empty colour, the shop's darker line runs down its left from 3 rows above it, and no letter is in sight before the cover.
  The inventory's slots have the same colour, size and line, but not the 3 rows above. The pointer's hand, whose outline is black, is left out of the search for a letter.
- **The list's length** (`ShopSlots.length`): where the picture's place is hidden too, the page can have no more rows than it showed before. More unread rows at a page's end do not make another list.
- **A waiting hover** (`Places.look`) is dropped when its page has fewer rows than it seemed to have during the hover: a row that nobody read can have gone, and those below it moved up.
- **The Debugger** outlines empty slots in grey and says the page.

## Acceptance criteria

1. With a list of fewer than six rows on the page, a check made in a hover stays after the mouse leaves.
2. Empty slots under a description give no row, in the game's own pictures and in a browser's.
3. A slot with an item, sold ones too, or with a letter in sight, is never empty; nor is the inventory's empty slot, lying over the list at any offset near a match.
4. A row that went ends its check, also one that nobody read, and a hover still waiting is not tied to the piece that moved up.
5. The Debugger draws the empty slots and the page, and neither when player shops are hidden.
6. Over the stored pictures nothing differs but unread rows at a list's end that are now empty.
7. In made-up shops more hovers are kept than before, and no more end on a wrong piece.

## Risks

- **A page first seen under a description** that covers the hovered row too asks for its hover once more.
- **A page that keeps its length:** where the hovered piece goes and one alike takes its slot, the old check stays. This was so before.
- **In a browser's picture** the hand over an empty slot can leave it unread.
- **Other windows with slots** (storage, trade) were never seen.
