A count of 100 or more beside Torn Ledger Pages (picture 88249035e047f61c) is never read: `slots.count` returns None for it.

Found by the kept-picture item (2026-12-06-stop-the-mac-s-tinted-digit-check-losing-counts-beside-one-item-picture), whose test
draws counts over every kept picture. The item's art has 64 pixels in the pointer's hand colours (`HAND`,
`leafpeek/builtin/slots.py:21`) in rows 20 to 30, columns 20 to 31 of the slot. After a three-digit count, the 8 columns
`count` looks at for a hidden next digit begin at column 18, 21 or 24 (with two, one or no "1"s), and hold 23, 30 and 45
of those pixels, all at least `HIDES` = 20 (`slots.py:132`), so `count` decides the pointer hides a digit there and refuses.
Counts 1 to 99 are read. The test pins 100, 589 and 999 there as refused (None).

The shop rows item's `HAND_BODY` check does not change this: all of the art's pixels there are of the hand's body colours.

Close this item if the item's stack limit in the game is under 100, since such a count could then never be shown. The
repository does not record stack limits (`items.json` has only id, name and category), so that has to be found out first.

## Added 2026-12-19

The cause given above is wrong (measured in the spec). The 64 pixels are not the item's. They are the mouse pointer's hand, which
lay over the slot's corner in picture 473 of `auto-session-20261204-105026`, the one LeafPeek ships as the item's picture. Beside the
item in plain view, a count of 100 or more is read today, so the item's stack limit decides nothing.

Asked for instead, approved by the orchestrator on 2026-12-19:

- Replace the shipped picture with the same slot without the hand, and add no rule to `slots.count`.
- `tools/learn_pictures.py` keeps no picture with the hand over it. When every picture of an item has the hand in it, the tool does not stop
  with an error, and prints a line that says the picture was left out because of the hand.
- Remove the test's exceptions (`REFUSED`), and test that no kept picture shows the hand.
