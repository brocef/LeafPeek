# Read shop names where V is followed by a lowercase letter, such as Bronze Viking Helm

## What and why

The shop row "Bronze Viking Helm, 3,600 Mesos" is never read, in a browser's pictures or on the Mac: the letters' font puts
the "V" one column away from where the game draws it, so no text matches the ink. Found in qa of
`2026-12-05-read-the-inventory-and-shops-from-a-browser-s-screen-sharing` (comment 20261206T151853Z).

Written during an unattended run (2026-12-06); the owner was not asked. Assumptions are marked.

## Product changes

Names, shop rows and messages with a "V" are read where the game's text has one.

## Out of scope

Other letters, unless the game's own text shows them wrong (assumption: only what a recorded picture proves is changed).

## Constraints

No reading that works today may change (design 6.4: never guess).

## References

- `~/LeafPeekData/browser-check/20261206-101629/030.png` (the owner's browser check).
- `tools/build_letters.py` and `leafpeek/builtin/templates/names.json`; the same kind of correction was made for "A".
