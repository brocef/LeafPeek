# Review round 2 of the spec: part B (25 December 2026)

Two reviews of part B as written at 7a74965e. The session that rewrote the spec wrote this round from what the orchestrator passed on, so it is an account of the reviews and no judgement. The verdict is the orchestrator's.

**Decided by the orchestrator: build smaller.** Only the current channel is read from the window. What was chosen or pointed at, the hand, the five conditions, the 0.75 seconds and the panel's line "Channel not known" are dropped.

| # | Finding | What came of it |
|---|---|---|
| 1 | A double click and the window minimized at once; pictures that stop for up to 1.25 seconds; a browser that sends old pictures again | A minimized window and a picture sent again no longer count as a look. A change is dark for at least 1.52 seconds, so a gap of 1.25 cannot hide one (section 12, rule 2) |
| 2 | Pictures sent in parts are black outside their places | Bright and dark are told by the status bar's place alone. Without it a picture is no look |
| 3 | Quick changes at a slow pace kept the old channel | Fading pictures count as dark, and there is no shortest black. The order that was named gives unknown (criterion 17) |
| 4 | Both marks of the window covered for a whole change | Nothing rests on the window having been seen. All trials were repeated with it covered |
| 5 | "The game is back" was not defined | The first bright picture with the status bar, by a measured limit: 250 or more in play, 226 at most while fading |
| 6 | An event at every portal, and the world printed again | What is known stays offered until it is lost, so a portal gives no event. The Debugger names only what changed (section 13) |
| 7 | A window whose name cannot be read; Zenith's; unsupported sizes | Such a window changes nothing. At sizes without the login screens the window is not read (section 11) |
| 8 | Black after a death, a map change and a scroll; early black at 7 | No length of black decides anything but the 2.5 seconds of rule 3. Black at 7 is far below the limit of 240 |
| 9 | The Cash Shop ends on the same map | A known limit: its screen was never recorded, so nothing sure can be said. The collection task for Windows asks for it |
| 10 | `visits.py` keeps the old channel | A shop that was out of sight takes what is known then, or nothing (criterion 23) |
| 11 | The false line in the log | Stays the first step, by itself (plan, step 8) |

## What was found while rewriting

- **The orchestrator's idea holds,** with two additions: rule 3 (2.5 seconds without the game), without which 675 of 120,000 made-up evenings gave a wrong channel, and the title in place of the minimap's picture. That picture is too unlike itself on one map.
- **An announcement hides the map's name today.** It halves the "WORLD" button's brightness exactly, so the button can still be found. Without this every map change during an announcement would lose the channel.
- **The title's drawing** serves where its letters cannot be read, which on Windows is 151 of 378 titles.

## Not settled

- Whether a change on another computer is dark for less than 1.52 seconds.
- Whether portals inside one map turn the screen dark.
- What the window looks like in Zenith, and at 2560 × 1440.
