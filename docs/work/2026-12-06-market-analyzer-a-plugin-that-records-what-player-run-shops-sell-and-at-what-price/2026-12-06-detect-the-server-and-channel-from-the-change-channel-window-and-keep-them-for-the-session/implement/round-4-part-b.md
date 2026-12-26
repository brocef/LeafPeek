# Implement round 4: part B, the channel while the player plays (25 December 2026)

Branch `channel-in-game`. With it every part of the item is built.

## Done

1. **The log's false line** (step 8): it comes only once the channel screen is gone and no picture read the world's name.
2. **The title under an announcement** (step 9): `map` and `minimap_edge` are read then too, so the overlay's dock keeps its place.
3. **The window "Change Channel"** (step 10): `leafpeek/builtin/change_channel.py`, a panel that is always read.
4. **Bright, dark, and the four rules** (step 11): `leafpeek/engine/whereabouts.py`.
5. **0.6 seconds with the box** (step 11a), for the channel only. Part A's criteria 1 to 6 hold with it.
6. **`channel` is offered** (step 12): to plugins, the view, the event, `leafpeek events` and the Debugger. The Market Analyzer notes it.
7. **Earlier visits get a channel read later.** It took 29 new lines of code and six changed ones, without comments and blank lines.
8. **Documents and records** (step 13). `tasks/change-channel.yaml` is gone. Its recording is not sorted yet.

## What differs from the spec

- **Bright** is 50 pixels of 240 or more, not the 200th brightest. In a browser's part with the status bar alone only 104 pixels are so bright.
- **The whole recording** is unknown from picture 48 and 72, not 50 and 74: rule 3 at 1.5 seconds ends the channel while the screen is still black.
- **The `fills` line** stays before play. Only in play do the new rules replace it.
- **The event has `since`,** the last possible change. The Market Analyzer needs it for point 7.
- **The rules were written shortly before their tests,** against the plan. So they were broken one at a time, in 12 ways, and a test failed for 10. The other two were 1.27 seconds in place of 1.25, and the play before not being forgotten at the characters. The first got a test. The second changes no channel, since choosing a world forgets it anyway; it matters for `since`, whose test fails without it.

## Criteria

| # | Result |
|---|---|
| 14 | Right in all 27 pictures of the window. No other of the 8,479 stored pictures gives one |
| 15 to 18 | Each is a test. The hand on the title never gave another name |
| 19 | All six changes keep the channel at 4 a second, without an event |
| 20 | 120,000 evenings, 13.1 million pictures of play: none wrong, the channel known in 3.8 million |
| 21 | All 82 bright pictures give Perion |
| 22 to 24 | Each is a test |

## Numbers

**The evenings with a rule changed,** 40,000 each, 4.4 million pictures of play:

| | Wrong pictures |
|---|---|
| without rule 3 | 26,970 |
| rule 3 at 2.5 seconds | 3,287 |
| rules 2 and 3 at 2.0 seconds | 260 |
| at 2560 × 1440, as built | 0 |
| a browser's share that stalls, as built | 3,996 |

**The stalls** are part A's known limit (the spec's section 9): during one at the login another channel can be chosen unseen. Until now such a channel only stood in the log. Now it is offered.

**All 8,479 stored pictures against main:** 86 differ, only in `map` and `minimap_edge`, which are now read. An announcement runs in each: 82 of the recording, and 4 in other recordings.

**Time per picture in play,** median: 4.3 to 4.8 ms on the recording, whose announcement now lets the map be read, and 2.8 to 2.95 ms on `gains-bright`.

## Tests

The near tests, with 4 workers: 5,105 passed and 38 skipped (recordings that are not on this Mac, Windows, and a page that is not built). `npm test`: 1,145 and 14 passed. `check-rules`: no forbidden names. `tcw validate`: no errors. The full suite was not run, nor anything on Windows.

## Not verified

- The window on Windows, at 2560 × 1440, of Zenith, and in a real share from a browser. `tasks/change-channel-windows.yaml` asks for a recording from Windows.
- That the channel offered is the one the owner plays on.
