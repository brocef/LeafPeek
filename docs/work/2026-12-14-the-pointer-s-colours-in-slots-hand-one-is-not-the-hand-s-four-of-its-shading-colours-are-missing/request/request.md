Found while specifying `2026-12-13-the-test-picture-of-the-pointer-s-hand-is-see-through-where-the-real-hand-is-white-check-counts-under-the`
(its spec, Problem), which cut every form of the pointer's hand from the Mac's recordings.

`slots.HAND` (`leafpeek/builtin/slots.py:23`) lists (204, 204, 187), which no form of the real hand has: it seems to come from
the old test picture `tests/fixtures/pointer-hand.png`, which kept a diagonal of that colour from the slot it was cut from.
And it lacks four shading colours every form of the hand has: (170, 153, 136), (119, 102, 85), (221, 204, 170) and
(153, 136, 102).

The older rules that use `HAND` (`HIDES`, `HAND_BODY`, `_beside_hand`, the cooldown check's "any pixel of the hand") were
measured with the list as it is, and the item above leaves them alone because it finds the hand by its pictures first. Decide
whether to correct the list, with the measurements again (the recordings' counts lost or changed, the sweeps, the Lesser
scroll's picture, which has (204, 204, 187) beside its count), or to record why it stays.
