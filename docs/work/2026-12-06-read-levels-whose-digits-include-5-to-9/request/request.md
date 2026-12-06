# Read levels whose digits include 5 to 9

## What and why

The owner's character reached level 45 on 2026-12-06. The level badge's "5" has no template
(`leafpeek/builtin/templates/level.json` holds 0 to 4), so the level is unreadable, and EXP gained, which is computed only
from readings with a level, stays at 0 in the progression tracker, on the Mac's own capture and in a browser. The owner
found it while testing `browser-app` and asked for it to be fixed now (2026-12-06), checking EXP gain live through the kept
browser share.

The app saved the moment itself: `auto-new-level-digit-20261206-003202`, a lossless Mac recording at double size of the
level-up from 44 to 45. Digits 6 to 9 have not been seen yet; each will be, as the character levels, and should be added the
same way without rebuilding every other template.

## Product changes

The level, and so EXP gained, EXP per hour and level-ups, is read again at level 45 (and any level made of 0 to 5), and a
new level digit can be added from the app's own recording of it.

## Out of scope

Digits 6 to 9 themselves (not yet seen); the other status bar templates; the percentage-only EXP bar of level 57 and up (its
own item).

## Constraints

Templates come from lossless frames, never the game's JPEG screenshots (design section 10), from labelled frames checked by
a person. Recordings stay in the data folder.

## References

Asked; none beyond: comment 20261206T162012Z on this item; `leafpeek/tools/build_templates.py`;
`tests/test_status_bar_recordings.py` (`BUILDING`).
