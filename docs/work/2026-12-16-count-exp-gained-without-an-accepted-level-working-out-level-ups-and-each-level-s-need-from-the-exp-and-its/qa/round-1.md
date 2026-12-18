---
verdict: accepted
judges: 4
decided-by: "Brian Cefali (standing rule, 2026-12-13)"
---
# QA round 1

Accepted under the owner's standing rule for items that are not features; the release note lists this as a fix. The owner did not run
anything. In place of live play, the orchestrator replayed the owner's recordings on main (c5d5612a) through the real engine and the
Progression Tracker's own panel: once as recorded, and once with the level taken out of every reading.

| Recording | EXP gained, level read | EXP gained, level never read |
|---|---|---|
| `gameplay-2026-12-03`, 3 min 32 s | 4,730 | 4,730 |
| Level 44 to 45, then level 45 up to 0.54% (two recordings joined) | 2,566 | 2,566 |
| `level-up-41-to-42`, up to the level-up | 309 | 309 |
| `auto-level-up-20261205-121803`, up to the level-up | 271 | 271 |
| `auto-new-level-digit-20261204-102427`, up to the level-up | 70 | 70 |

The code before this change counted nothing with the level hidden (two recordings tried).

## Scenarios

1. **EXP counted from the start, the level never read:** passed, by replay. In the 3½ minutes the panel is the same as with the level read:
   80,459 EXP per hour, 31 min 01 s to the next level, no red line.
2. **A level-up with the level unread:** passed, by replay. The panel said "EXP waits: level not read", then counted 2,416 EXP in one go
   when the bar passed 0.5%, and the line went away.
3. **The message:** passed. "EXP waits" showed only between the level-up and 0.5%, and never with the level read. The old wording is gone.

## Seen, and right

- The last three recordings end before the new level's bar reaches 0.5%, so the EXP after their level-ups was still waiting at the end.
- Two recordings that begin just after a level-up, below 0.5%, count only from 0.5% on (criterion 2).
- "EXP per hour" shows a dash until 30 seconds after the first EXP counted, as it always has.

## Not run

- Play with the game open. The owner may try scenario 1 with a character below level 10.
- What the QA plan lists under "Not tested".
