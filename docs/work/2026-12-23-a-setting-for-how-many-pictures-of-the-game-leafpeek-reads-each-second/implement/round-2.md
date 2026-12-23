# Implement round 2

Branch `picture-rate`, worktree `.claude/worktrees/picture-rate`. It answers the findings of a code review that the lead passed on. No review round was rejected.

## Findings, all five right

| Finding | What was done |
|---|---|
| 1. A false death at 1 a second | **Mended.** Where pictures come more than 1 second apart, a check of at most two pictures and 2.5 seconds is short (`SHORT_LOOKS`, `leafpeek/helpers/deaths.py`). |
| 2. The file holds one host's default as if chosen | **Mended.** The file says `auto` until the player chooses (`Setting.automatic`, `leafpeek/host/settings.py`). The page and the view show the number in force, as before. |
| 3. A shop visit split in two at 1 a second | **Mended.** One picture without the shop ends no visit: the next is waited for, up to 1.25 seconds (`NEXT`, `leafpeek/plugins/market_analyzer/visits.py`). |
| 4. Cards that move for one stray picture | **Looked at only.** The spec says what a mend would cost. |
| 5. `leafpeek read` and `events` stay at 4 | **Mended.** They follow the number in the file, from when they start. |

## Checks

- The test files for what changed, and those that read the documents: 4062 passed, 54 skipped. The full suite and the timing tests were not run, since the owner may be playing.
- `leafpeek check-rules leafpeek/`: no forbidden names. `tcw validate`: 0 errors.
- **Seen failing:** 15 parts of the mends were taken out in turn, and one or more of the new tests failed each time.
- **Deaths told as before:** the helper before and after was given the same 4,000 made-up plays at each pace. At 5, 4 and 2 a second none was told otherwise. At 1 a second 179 were.
- **The kept recording of busy hunting** tells the same at 4, 2 and 1. It has no death and no identity check, so it proves little here. No recording shows a death.

## What the plan or the spec got wrong

- The spec's search for rules that a slower pace changes had missed the shop's visit and the overlay's cards.
- The spec said that the file always shows the number that holds. It now shows `auto` until the player chooses.

## Changed on the way

- Two tests in `tests/test_market_row_values.py` sent one state a second and expected the shop gone after exactly 2 seconds. They now miss the shop after 0.25 seconds, as at 4 a second. What they
  expect is the same.
- `helpers/deaths` is a fourth changed capability: its known limit is about 3 seconds at 1 a second.

## Left open

- **At 1 a second, a check of three pictures** can still end in a false death, and a death and its revival inside about 3 seconds can be missed. Design 8.3 says so.
- **The page cannot take a choice back.** The player writes `auto` in the file, or deletes the line.
- **A program that keeps a player's settings elsewhere** must keep the file, not the view's numbers (`docs/displays.md`). The web app will need this.
