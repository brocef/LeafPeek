# Implement round 1

Built on Windows, on branch `resend-once`, from the plan and plan review's four build instructions. The owner was playing: only
`tests/test_gains.py` and `tests/test_gain_messages.py` ran, and the measurement ran at idle priority.

## The change

`Gains.on_observation` (`leafpeek/helpers/gains.py`) keeps the lines last read (`_seen`).
- When the new lines are exactly those (every place, strength included), at least one is read, and the helper has begun, it
  tells nothing. It moves its own time and the time of every kept line on by the time since, and returns.
- The identity check's rule (the same time: passed over) still comes first.
- A stint that starts still restarts the helper first, so the rule cannot apply to its first picture.

## Build instruction 1: equal lines from different pictures

D3's last sentence was wrong, and the spec now says so: a message that fades out while a new one with the same text arrives at the
same strength can read as the same lines.

Measured with a scratch script at idle priority, reading as the engine reads a browser's picture with the Windows letters:

| Pictures | Pairs in a row with the same pixels | Different pixels, exactly equal lines (one read at least) | Helper's totals, today and with the rule |
|---|---|---|---|
| The 240 kept browser pictures | 0 | **0** | EXP 5,550 (497 messages), mesos 3,966 in 76, items 41: equal |
| 905 recorded frames made browser-like, every picture | 0 | **0** | EXP 630, mesos 496 in 7, items 3: equal |
| The same, one picture in 2 (each offset) | 0 | **0** | equal |
| The same, one picture in 4 (each offset) | 0 | **0** | EXP 582.8, mesos 496, items 3: equal |

So no such pair was seen, and nothing fell. The rule stays as planned, with no check of the picture itself.

**One existing test changed.** In `test_the_same_messages_again_are_told_again`, every new message entered at exactly 0.98 and
faded by exactly 0.08. Once the stack was full, each picture read exactly as the one before, which is the case above, made
perfect. Its new lines are now read a little stronger or weaker each time (`frame(..., new_at=0.98 - 0.004 * (i % 3))`), as
from real pictures. A comment says why. Its point, the same messages again are told again, holds.

## Tests

Seen to fail before the change (the stash of `gains.py` was applied back), then pass:

- `tests/test_gains.py`. `Screen` gains `again(seconds)` (the same picture later) and `lines_at(...)` (a picture of exactly
  these lines).
  - Two equal EXP lines at 0.9 and 0.7, then 8 resends, 1 s and 0.5 s apart: told twice. Before: 10 told.
  - After the stand-still, a real picture with the lines one step weaker, or much weaker as when the game ran on, and a new
    meso line: only the mesos.
  - A single line resent 8 times: told once. Then a real picture with it weaker and the same text new on top: one more
    (instruction 2).
  - An item at 0.8 resent 8 times: not told. A later different picture reads it again: told once.
  - A long stand-still, 60 resends, then play goes on: nothing told during it, the kept lists stay 6 long, and afterwards only
    the new EXP line is told (instruction 3).
  - An empty message area is left as today: a kept unread line still goes.
  - A stint that starts during a stand-still starts afresh: the lines there are not told, and a new line after is. Before:
    the resend told the lines again (instruction 4).
  - An identity check during a stand-still changes nothing (instruction 4).
- `tests/test_gain_messages.py`, through the engine: a picture with two equal EXP lines at 0.9 and 0.7 given four times, 1 s
  apart, through an `Engine` with the `gains` helper. It tells 11 twice (5 times without the change). The level's `read_at` and
  `picture_time` are the last time.

Runs: `tests/test_gains.py` 36 passed, 4 skipped (the owner's recording, not on this computer); `tests/test_gain_messages.py` 227 passed. `leafpeek check-rules leafpeek/` exits
0, and `tcw validate` is clean. The full suite waits until the owner stops playing.

## Documents

- The spec's D3, corrected with the numbers above.
- Design 8.4, after the drawn-item rule.
- The gaps of `helpers/gain-messages` and `plugins/progression-tracker`.
- A release note under "Fixed".
