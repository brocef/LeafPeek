# Implement round 3: follow the character

Answers review round 2 (`review/round-2.md`), in commit 2788c78. Each finding has a test that failed first.

- **1 and 2.** Values must be of a kind that cannot change, so nothing a program or rule holds can alter them (design 7.1). A rule's answer is turned
  into true or false where a mistake is caught.
- **3.** The wait adds up the time with a visible status bar, so an interruption pauses it instead of restarting it.
- **4.** The level and EXP count from the last frame that could tell.
- **5.** If a different name has been read and the session's own has not, the session ends.

## Test results (run just now, 2026-12-03)

`.venv/bin/pytest -q`: 198 passed, 4 skipped. `check-rules` and `tcw validate` are clean. Fourteen behaviours were broken on purpose, one at a time, and
all are noticed. `leafpeek events` still works on three recordings and the running game.

## What the plan or spec got wrong

Nothing new.

## Records changed

None.
