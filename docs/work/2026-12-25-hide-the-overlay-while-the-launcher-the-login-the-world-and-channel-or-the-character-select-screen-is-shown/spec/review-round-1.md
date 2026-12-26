---
verdict: accepted
judges: 1
---

# Review round 1 of the spec (25 December 2026)

The review's points as the orchestrator passed them on, each checked against the code before it was written in. The orchestrator read the corrected spec in full and accepts it.

| # | Finding | Checked | Changed |
|---|---|---|---|
| 1 | A player who hid the overlay in play cannot open it at the login | Right: `hidden` alone already minimized it | Section 3, criterion 9 |
| 2 | "Hide all drawings" before play hides it in play too | Right: `screen.py:234` sets `hidden` | Section 3, criterion 9 |
| 3 | Pictures of the login are saved by themselves | Right: `Clips` keeps 10 seconds, and the stored recording begins with 15 pictures of the book | Goal 5, section 6, criterion 12 |
| 4 | The rule for plain pictures may not be needed | Not needed. From the last picture of the book to the status bar it took 1.26, 1.52 and 1.25 seconds, and the 2 seconds bridge that | Rule dropped: sections 1 and 2, criterion 3 |
| 5 | The flag and the areas can be of two pictures | Right | Section 2: the flag stands in `Looked` |
| 6 | The full dock flashes up while the window is resized | Right: `bare` dropped the flag for each view that has no place | Section 4, criterion 10. `bare` keeps it; only an overlay whose page went silent drops it |

## Narrowed

- **3.** Waiting for a window's first status bar covers the first login at every size, but not a player who logs out at a size where the book is not recognised. Section 6 says what can still be saved, and `docs/privacy.md` will.
- **4.** Without the plain rule the game's opening no longer counts as before play. The overlay lies over Nexon's logo for about 10 seconds, as today.

## What this costs

A window whose status bar never reads gives no `status_bar` debug picture any more (Risks).

## Tried again

The flag as now written, on the three recordings: on for pictures 1 to 122, 1 to 20 and 518 to 551, and off with the first picture that shows the status bar.
