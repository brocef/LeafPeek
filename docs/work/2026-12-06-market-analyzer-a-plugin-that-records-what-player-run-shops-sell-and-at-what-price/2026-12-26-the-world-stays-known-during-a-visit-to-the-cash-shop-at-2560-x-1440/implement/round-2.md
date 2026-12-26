# Implement round 2

Branch `world-in-cash-shop`, worktree `.claude/worktrees/world-in-cash-shop`; the code is commit 00c52347. Not merged. No review round had rejected round 1: this answers the two reviews of the spec, which came after it.

## What was done

1. **A picture sent again does not begin the 5 seconds anew.** Round 1 let it, so a browser's share that stalled on the shop kept the old world while the player logged in to another. One test asserted that; it is turned round, and was red before the change.
2. **The made-up evenings can find this fault now:** stalls of up to a minute, many beginning in the shop, and three visits in ten end at the login.
3. **`tools/measure_cash_shop.py`** prints for each picture of a recording the four scores, the screen and the world.
4. **The spec** has the owner's answer (the resolution cannot be changed in the Cash Shop; full screen not known), the known limits, a criterion for the Windows computer, and corrected figures.
5. **The channel item** has a comment with what its recording showed. `docs/compatibility.md`, the capability's gaps and design 7.4 say it too.

## Numbers

20,000 evenings for each row, the same ones for each rule. Wrong worlds, and in brackets those in play:

| | 177d8cf4 | now | a rule that trusts repeats |
|---|---|---|---|
| no stalls, size changes every 15 s | 2 (0) | 2 (0) | 2 (0) |
| no stalls, every 60 s | 4 (0) | 4 (0) | 4 (0) |
| no stalls, once | 5 (0) | 5 (0) | 5 (0) |
| stalls, every 15 s | 76 (42) | 76 (42) | 86 (50) |
| stalls, every 60 s | 86 (48) | 86 (48) | 101 (58) |
| stalls, once | 81 (41) | 81 (41) | 93 (52) |

Without stalls the world was lost in the shop 2,509 times and not 3,324. With such stalls it hardly helps: 5,739 and not 5,775.

These replace the numbers of round 1, whose evenings had shorter stalls.

## Tests

The near tests, run just now: 624 passed, 38 skipped. `tests/test_reader_in_browser.py` ran; two of its tests were skipped, one for Windows alone and one that needs the built web library. `leafpeek check-rules` and `tcw validate` pass. The full suite, the timing tests and Windows were not run.

## What the spec and the plan got wrong

- That a picture sent again may count.
- That a game drawn at another size always has the pieces elsewhere: one at 1366 x 768, stretched, is recognised.
- That a visit costs nothing at 1366 x 768: it does when pictures are sent in parts.

## Open

- **Criterion 11,** the Windows computer's check, is not done.
- **On the length of the dark screen** at a change of channel, see the comment on the channel item: by the times reported it may come near a limit of the channel's rules.
