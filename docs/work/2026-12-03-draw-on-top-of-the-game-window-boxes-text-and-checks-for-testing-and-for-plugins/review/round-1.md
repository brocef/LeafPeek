---
verdict: rejected
judges: 1
---

# Review round 1: draw on top of the game window

**Who reviewed:** a separate read-only agent that did not write the code. The findings were checked against the code.

## Acceptance criteria

1, 2 and 4 are met (1 and 2 by reading only). 3 is for qa. 5 is partly met: a wrong shape was not handled.

## Findings

1. **Accepted, fix now.** The EXP comparison was wrong for the rest of the run after a level that could not be read. While checking this, the author found that it was also wrong during such a level: the EXP itself can still be read then.
2. **Accepted, fix now.** A wrong shape returned by `draw()` was not caught.
3. **Accepted, fix now.** When a recording could not be written, its pictures piled up in memory.
4. **Accepted, fix now.** The summary at the end lost the comparison when the game was closed first.
5. **Accepted, fix now.** Covering the level for 5 seconds saved a recording each time.
6. **Accepted, fix now:** a problem message stayed after pictures came back, and the EXP per hour counted minimised time. **Accepted as a limit:** the shop's box is green when none of its rows can be read.

The `tools/overlay` record left out the recordings that are saved by themselves.

## What implement must do

Findings 1 to 6 except the limit, with tests for 1 to 5, and the record.
