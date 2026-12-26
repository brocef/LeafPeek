# Implement round 1: part A, the world and the channel read before the game (25 December 2026)

Branch `world-channel`, worktree `.claude/worktrees/world-channel`. Parts B, C and D are not in it, so the item stays open.

## Done

1. **The pieces:** `world-channel.png` and `world-channel-ring.png`, cut from `login-channel-2026-12-25`, the ring from that and `auto-new-level-digit-20261216-130102`. Both were looked at before the commit: three signs, two names, the box's heading, the
   scroll's ends, 40 labels and the ring's shape. No character's name, login ID or logo.
2. **The reader:** `leafpeek/builtin/world_channel.py`.
3. **What counts, and for how long:** `leafpeek/engine/whereabouts.py`. Its tests were written first: 53 of 67 failed against an empty class.
4. **The engine:** `server` in the state's values and the view, the event `whereabouts_changed`, the log line, `leafpeek events` and the Debugger's list. `channel` is held back.
5. **Documents and records:** design 6.3a, 6.5, 7.4, 7.5, 16.1 and the review history; the guides for plugins and displays; privacy; compatibility; README; the release note; the term `whereabouts`; the capabilities `reading/world-and-channel` (Partial), `state/values`
   and `state/events`. `plugins/market-analyzer` belongs to part C.

The reader's tests were written with the reader, not before it. So 14 of its and the engine's rules were broken one at a time: a test failed for 12, and for the other 2 after a test was added or corrected.

## Criteria

| # | Result |
|---|---|
| 1 | One event, Windia; 27 inside the engine and in the log. Zenith and 35 never |
| 2 | Windia and 28 |
| 3 | Windia, no channel: the blurred labels do not prove the channels |
| 4 | Every second picture: 27 once of 2 starts, 28 once of 2. Every fourth: 27 once of 4, 28 once of 4. Never another channel or world |
| 5 | All 40, exact and as Chrome on a Mac and on Windows sends them, with a title bar and at twice the size, with the hand |
| 6, 7 | Each row and each named case is a test |
| 8 | Holds through a real identity check that ends in another character |
| 9 | 0.43 ms in the middle of 50 readings of a real picture, 2.1 at most. In play it does not run |
| 10 | Holds |

## What the plan or spec got wrong

In the spec's new section 9. The first would have made channel 40, and Zenith's 10, impossible to read.

## Tests

- `tools/test.py`: 16,878 passed and 216 skipped, then the timing tests: 149 passed and 2 skipped. The skips need Windows, the running game, or recordings that are no longer there. None is of this part; `tests/test_reader_in_browser.py` ran, but for one test that is for Windows only.
- `npm test`: 1,145 and 14 passed. `check-rules`: no forbidden names. `tcw validate`: no errors.
- Nothing under `web/` changed, so the built app was not made again.

## Not verified

- Windows, a real share from a browser, and the running game.
- That the channel in the log is the one the player is on: the QA plan asks the owner.
- That the box blocks clicks on the channels, and that the chosen channel is the one entered: assumptions of the spec.
