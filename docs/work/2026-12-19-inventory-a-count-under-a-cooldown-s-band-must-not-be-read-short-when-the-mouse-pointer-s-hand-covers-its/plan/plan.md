# Plan: a count under a cooldown's band is not read short

Decisions and criteria are those of `spec/spec.md`.

1. **Tests, seen failing** (criteria 1 and 3): `tests/test_cooldown.py`, with five places of the hand, and the cut-off last column.
2. **The hand's mask** (design, first point): `slots.count` in `leafpeek/builtin/slots.py`.
3. **The cut-off digit** (second point): the same function, in a commit of its own.
4. **Over everything, in the scratch folder** (criteria 2 and 4): the 76,290 places; every recorded inventory window and counts drawn on every
   known picture, before and after.
5. **Documentation Sync:** `docs/design.md` [Design-Decision], one sentence on the inventory's counts; `docs/release-notes/upcoming/2026-12-19-inventory-a-count-under-a-cooldown-s-band-must-not-be-read-short-when-the-mouse-pointer-s-hand-covers-its.md`
   [User-Visible]. Not fired: the others; nothing about pictures, sizes, plugins or commands changes.

## Verification

That the hand is drawn over the band as the tests draw it was seen in one recorded picture (capture-20261208-122127).
