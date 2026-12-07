# Never read a count short when the pointer's hand covers its next digit

## What and why

The inventory's count reader can read a count short when the mouse pointer's hand covers part of the count's next digit:
63 read as 6, 700 as 7 or 70, 100 as 1 or 10. The design's first rule for readers is "never guess" (design 6.4): a wrong
value is worse than none, because programs trust it. Found by the reviewer of
`2026-12-05-read-the-inventory-and-shops-from-a-browser-s-screen-sharing` with a sweep of the hand over a generated
inventory: 62 of 7,500 positions wrong on the Mac's own capture, 79 in browser pictures (comment 20261206T080531Z).

Written during an unattended run (2026-12-06); the owner was not asked. Assumptions are marked.

## Product changes

A count that the pointer covers in part is left unread, never read short, in the inventory (and the shop's slot counts,
which use the same reader), on the Mac and in browser pictures.

## Out of scope

Reading the covered count anyway; other covers than the pointer (assumed: windows over the inventory are handled by the
panel finding already).

## Constraints

The Mac's readings must lose as few counts as possible: assumption, at most 1% of the counts read today from the
recordings, and none read differently.

## References

- Comment 20261206T080531Z on this item; the reviewer's scripts (scratch, may be gone).
- `leafpeek/builtin/slots.py` (`count`, `_partly_hidden`, `hand_pixels`); `tests/test_inventory.py`
  (`test_a_count_under_the_pointer_is_not_read_short`).
