# Add the level badge's digit 9, so level 49 and every level with a 9 is read

Requested by the project owner on 2026-12-16 ("drive both to completion"), after a report they filed while playing.
Written by the orchestrator from that report and the chat; nothing here is assumed beyond what is marked.

## What and why

The level badge on the status bar is read by matching each digit tile against stored digits. Only 0 to 8 are stored. A
badge with a 9 in it is never read, so the level shows as unreadable.

The owner's character reached level 49 on 2026-12-16, and the level stopped being read at once. Every level with a 9
(9, 19, 29 … 99, and later 109 and so on) has the same problem. Add the 9.

## Product changes

- Levels with a 9 are read, like any other two-digit level. Today they are always "unreadable".
- With the level read, the Progression Tracker counts EXP at these levels again. (A separate item,
  `2026-12-16-count-exp-gained-without-an-accepted-level-…`, removes that dependence on the level altogether.)

## Out of scope

- Levels of one or three digits: a separate item (`2026-12-14-read-one-digit-and-three-digit-levels-…`).
- Any change to how the badge is found or how the tiles are split.

## Constraints

- Follow docs/recordings.md, "A new level digit": the frame's label must be checked by a person (the owner) before the
  digit is built from it.
- Never use the game's own JPEG screenshots (design section 10). Use LeafPeek's own PNG recordings.
- Committed crops show no player names: the character's name is painted over, as in the existing `level-47.png` and
  `level-48.png`.

## References

- Report `~/LeafPeekData/reports/report-level-20261216-130635`: the owner's report. One frame at level 49, every other
  status bar value read, `level_badge` unreadable.
- `~/LeafPeekData/recordings/auto-new-level-digit-20261216-130102` and `…-130519`: recorded by `leafpeek run` itself when
  the new digit appeared (Mac, 1366 × 768). The frames to label.
- Commit ddcde015: how the 7 and 8 were added. The template, the two crops and the test show the pattern to follow.
- docs/recordings.md, "A new level digit": the steps.
- Asked for more material: the owner gave the report; none other provided.
