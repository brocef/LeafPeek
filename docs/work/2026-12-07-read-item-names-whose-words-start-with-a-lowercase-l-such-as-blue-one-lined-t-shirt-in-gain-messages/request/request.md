# Read item names whose words start with a lowercase l in gain messages

## What and why

The gain-message reader cannot tell a capital I from a lowercase l, and `with_capital_i`
(`leafpeek/builtin/gain_messages.py`) makes any word starting with l begin with I. So "Blue One-lined T-Shirt"
(Equip) is read as "Blue One-Iined T-Shirt", and the shortened "Pig Il..." (Pig Illustrated) as "Pig II...".
Since `2026-12-07-never-count-an-item-whose-name-is-not-in-the-game-s-item-table-…`, such a name is not in the
table, so the item is not counted and each drop saves a picture of the message area. Try both readings against the
item table instead, and keep the one the table has.

## Product changes

Those items are counted again, under their right names.

## Out of scope

"Return Scroll to El Nath", which `with_capital_i` refuses ("El" could be "EI").

## Constraints

Never a wrong name: when both readings are in the table, say neither.

## References

- Found by the review of `2026-12-07-never-count-an-item-whose-name-is-not-in-the-game-s-item-table-…` (round 1),
  which ran every name in the table through the reader's I/l step: 1 whole name and 2 shortened forms are affected.
