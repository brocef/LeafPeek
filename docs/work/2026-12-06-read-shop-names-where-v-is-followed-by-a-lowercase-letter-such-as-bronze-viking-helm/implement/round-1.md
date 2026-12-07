# Implement, round 1

## What was done, by plan step

1. `tests/test_shop.py`: `test_a_v_is_spaced_as_the_game_spaces_it`, with the ink of "Bronze Viking Helm" cut from picture
   030 (read with the old font, where the row was left unread, so the ink is the reader's own). It fails with HEAD's
   `names.json` (checked by stashing it) and passes with the change.
2. `leafpeek/builtin/templates/names.json`: "V" before 0, after 1 (was -1, 2); nothing else in the file changed.
   `tools/build_letters.py`: the same correction, beside the one for "A".
3. Picture 030 (`~/LeafPeekData/browser-check/20261206-101629/030.png`, browser=True) now reads all 12 rows: Bronze Koif 1,200,
   Bronze Helmet 1,400, Bronze Full Helm 1,800, Bronze Football Helmet 3,600, **Bronze Viking Helm 3,600**, Steel Sharp Helm
   3,900, Blood Avarice 12,000, Blue Bamboo Hat 1,500, Mithril Maul 6,500, Red Sauna Robe 5,400, Sky Sneak Pants 2,000, Niam
   9,000.
   Every reading of every frame of ten recordings (auto-session-20261204-105026, gameplay-2026-12-03, gains-bright,
   gains-bright-2, gains-2560, sweatbottom-shop, own-shop-open, party-exp-missed, level-up-41-to-42,
   m0-p2-dell-2-2026-12-03; 3,741 frames) on the Mac, with a copy of the working tree holding the old `names.json` (checked to
   load V before -1) against the new: identical, 0 lines differ. No frame of them showed a V that the old font failed on.

## Tests, run just now

`pytest -q`: 757 passed, 4 skipped. `check-rules`: "No forbidden names found." `tcw validate`: 0 errors.

## What the plan or spec got wrong

Nothing.

## Records changed

None, as `capabilities.yaml` declares.

## Autonomous decisions

Made during an unattended run (the owner away); no advisor was consulted because nothing was left open: the spacing was
measured from the game's own text. Assumption: only letters shown wrong by the game's own text are changed, so "J" (the
other letter drawn left of its place) is left as it is.

Note: the working tree also holds the uncommitted change of
`2026-12-06-never-read-a-count-short-when-the-pointer-s-hand-covers-its-next-digit` (`slots.py`, `tests/test_inventory.py`,
`reading/inventory`); the two touch different files.
