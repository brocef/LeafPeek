# Say whether a player shop's whole list was seen, from its scroll bar

Requested by the project owner on 2026-12-08 ("work on some of those other items"), following the review of the
player-shop reader, whose comments ask for it.

## What and why

A player shop shows six rows at a time and scrolls. The Market Analyzer compares visits, and a drop in stock or a newly
sold row only means something if the rows were seen. The `player_shop` reading should say which part of the list is
visible: at least whether the first row and the last row of the whole list are among the visible ones, read from the
window's scroll bar.

## Constraints

- Strict: unknown (None) when the scroll bar cannot be read for certain, for example under the pointer.
- Only the owner's four captures exist (capture-20261208-123000 to -123018); assumption: they show enough of the scroll bar
  (thumb at the top and at the bottom) to measure it. If they do not, this item waits for more captures.
- Other players' names stay out of the repository.
