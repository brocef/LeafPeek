# Implement round 1

Branch `paused-exp`, worktree `.claude/worktrees/paused-exp`, on top of `held-visible`.

## What was done

1. **Tests first**, in `tests/test_progression_tracker.py`, through the real `GameState`, the EXP and deaths helpers and the tracker.
   Those for the fault failed on the old code. Those for ordinary use passed on it.
2. **`leafpeek/plugins/progression_tracker/main.py`**: on Start and Resume the tracker keeps the accepted EXP if it is old, and leaves out
   the first gain counted from it. It forgets that EXP when it is read again unchanged, or when a new stint starts.
3. **`plugin.yaml`** there also asks for `stint_started`.
4. `docs/design.md` 7.3 names the tracker among what goes by `picture_time`, and there is a release note.

## EXP counted

| Readings | Before | After |
|---|---|---|
| The request's first sequence | 5,669 | 100 |
| The request's second sequence | 410 | 10 |
| A level-up held back at the click, everything read | 3,669 | 8 |

In the first sequence about 600 came after Resume. Only the 100 after the first EXP accepted since the click can be told apart.

## What was found out

- **A gain after a held reading does not always cross a gap.** The third row crosses none. `across_gap` is therefore no longer asked.
- **The event alone does not tell when its gain began.** It has no time for the EXP it is counted from. The `read_at` in the state at the
  click does.

## Tests

- Tracker, state, helpers, EXP need, gains, host, host settings, logs and run: 489 passed. Tracker, browser share, host process and
  overlay layout: 338 passed, 3 skipped.
- `check-rules leafpeek/` exits 0. `tcw validate` has no errors.
- **The full suite was not run here**; the orchestrator runs it. Nothing was tried in the running game.
- **Seen failing.** The new code was broken in 11 ways, one at a time, and put back. At least one test failed each time.

## Mesos and items have a similar fault, not repaired here

They are counted at the time their message is first told, so a message from the pause that is told after Resume counts. Through the real
gains helper, with made-up messages:

- The messages were covered until Resume, then one of 53 mesos was read, already partly faded: 53 mesos are counted.
- An item's name, partly faded, was read once before Resume and a second time after it, which is when it is believed: 1 item is counted.

Messages fade within seconds, so this can only concern the last few seconds of a pause. It needs an item of its own.

## What the spec or plan got wrong

Nothing in them. The request says that the fix is to ask whether the value is current; that alone would have left the third row as it was.

## Records

No taxonomy or capability record changes: the tracker's record says nothing that became untrue.

## Autonomous decisions

- **An EXP covered for less than a second at the click** now leaves out the next gain, unless it is first read again unchanged. That gain
  was counted before, though it could have begun before the click.
- **Two cases that were left out are now counted**, as the whole gain came after the click: the first gain after Start with no EXP accepted
  yet, and the gain after an old EXP was read again unchanged, when either crosses a gap.
- **`stint_started` was added** because the first gain of another character would otherwise be left out after Resume with the EXP covered.
- **What was gained between the last picture and the click still counts**, as before. It is at most one picture's time.
