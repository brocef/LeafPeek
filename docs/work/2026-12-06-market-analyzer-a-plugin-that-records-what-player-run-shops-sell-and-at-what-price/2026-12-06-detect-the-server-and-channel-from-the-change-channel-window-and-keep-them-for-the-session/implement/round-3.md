# Implement round 3: part A, after the review of round 2 (25 December 2026)

Branch `world-channel`. The findings, and what was done with each, are in `review/round-2.md`. Parts B, C and D are not in it.

## Changed

- **`leafpeek/engine/whereabouts.py`:** a picture of a size at which these screens are not known counts as no picture, and no longer forgets everything. More than 1.25 seconds of such pictures end the world. The 5 seconds in play begin at the last picture of the game, not at the last picture.
  A line that did nothing is gone.
- **The spec** (sections 4 and 9, criteria 6 and 6a) and design 7.4.

**More careful than asked:** a window that stays at such a size loses the world after 1.25 seconds, not 5. With 5, one of 400,000 made-up evenings gave a wrong world: the size changed just as a player in a hurry logged out. The recorded minimizing had 0.7 seconds at most between two pictures that count.

## Made-up evenings

`tests/whereabouts_sessions.py` now also has a window that takes odd sizes while it is minimized and restored, a covered status bar, and a browser's share that stalls. The same evenings were played with the code of round 2 and with this one.

| | Before | After |
|---|---|---|
| **1,000,000 evenings without stalls:** a wrong world | 0 | 0 |
| a wrong channel in the log | 12 | 12 |
| a wrong channel kept inside the engine | 341 | 389 |
| evenings that lost the world without need | 190,725 | 160,868 |
| **200,000 evenings with nothing but minimizing:** a wrong world | 0 | 0 |
| evenings that lost the world without need | 120,316 | 2 |
| **200,000 evenings with many stalls:** a wrong world | 410 | 459 |
| evenings that lost the world without need | 31,047 | 21,262 |

- The first and the third kind have many times without pictures, some of them 8 seconds long, so most of these losses are the limits at work.
- There are more wrong worlds with stalls than before because a world is known more often.
- The wrong channels kept grew for the same reason. The channel is not offered.
- These evenings show no wrong world from the 5 seconds' old start either; the tests play the reviewer's order by hand.

## Recordings

Replayed from `~/LeafPeekData`, with a world set just before the first picture. None of them holds a login followed by such a size.

| Recording | Before | After |
|---|---|---|
| `m0-interruptions-3-2026-12-02`: minimized and restored | lost at 9.68 s | kept until the window is gone, 32.12 s |
| `game-restart`: the game is closed | lost at 9.07 s | lost when the window is gone, 9.27 s |
| five with other sizes that stay | lost at once | lost 1 to 1.3 seconds later |

## Tests

- Written first: 19 failed against the code of round 2. Two of those failed only because the test file lacked an import, and one was wrong itself and was corrected.
- 14 rules were broken one at a time, and a test failed for each.
- The near test files: 1,397 passed and 1 skipped (it is for Windows only), then 229 passed in six more; and their timing tests, 10 passed. No full run, since the branches are joined and tested together. `check-rules`: no forbidden names. `tcw validate`: no errors, and one warning, that review round 2 has no verdict yet. Nothing under `web/` changed.

## Not verified

- A full test run, Windows, a real share from a browser, and the running game.
- What a browser's share sends while a window is minimized, and whether Windows gives odd sizes then.
- A minimized window at the characters: no recording shows it, so the test uses the sizes and times from play.
