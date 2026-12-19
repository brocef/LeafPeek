# Implement round 1

Branch `told-twice`, worktree `.claude/worktrees/told-twice`. It stands on the branch `read-once`. It answers no rejection.

## What was done

1. **Looked first for pictures in which no new line looks strong,** as the orchestrator asked, because the rule does worse there. In each sharp recording
   the strongest new line is at 0.94 or more, and in the same pictures made as a browser sends them at 0.88 or more. None is near 0.58.
   The spec has this under "Lines that never look strong".
2. **Tests first.** Seven new tests for criteria 5 to 11. On the old code five failed. The two for what must not change (8 and 9) passed there,
   and were seen failing when their part was broken (below).
3. **The rule,** in `leafpeek/helpers/gains.py`, with the spec's numbers unchanged and in named constants: `FASTEST` (now 1.3), `START`, `LEAST`,
   `LIKELY`, `BRIGHTER`, `HARDLY` and `STILL`. Each says what it was measured on.
4. **An eighth test,** for a part of the rule that no test guarded (see "What the plan or spec got wrong").

## Results

**Over the 86 recordings** (criteria 1 to 4), with the built code:

| | Before | Now |
|---|---|---|
| EXP | 11,332 | 11,166 |
| Mesos | 7,196 | 7,124 |
| Items | 153 | 152 |

- The built code gives the same events as the copy measured for the spec, in every recording: with every, every second and every third picture, and in
  the four sets of browser pictures. So the numbers of row F hold.
- What changed is at five of the moments the spec names, and in `game-restart` (one pair, 9 EXP, lost).
- At 5.35 s 9 EXP are told and at 15.15 s 14, as the status bar rose. At 7.42 s nothing is told.

**Tests**, on the commit before this round:

- The test files on gains, gain messages, the Progression Tracker, the Debugger, browser gains and sharing, helpers, state, engine, subscriptions and
  plugins, and the seven files that read documents: 1,787 passed, 3 skipped. The 3 need the pictures kept from the owner's browser share,
  which are not on this computer.
- `check-rules leafpeek/`: no forbidden names. `tcw validate`: 0 errors, 0 warnings.
- The full suite was not run; the orchestrator runs it.

**Broken on purpose,** in copies outside the repository. Each break failed at least one test:

| Broken | Tests that failed |
|---|---|
| `FASTEST` back to 1.15 | 1 (criterion 10) |
| No brighter line allowed | 2 (5 and 6) |
| A brighter line allowed at any strength | 1 (the eighth test) |
| No charge for lines that hardly faded | 1 (7) |
| The charge counted for each line | 1 (9) |
| The charge without asking whether the newest line is strong | 1 (5) |
| The speed not kept | 2 (7 and 11) |
| The speed always taken as 0.75 | 9 (8 among them) |
| The speed not forgotten when a stint starts | 1 (11) |
| `HARDLY` at 0.9 | 10 |
| `LIKELY` at 9 | 2 (5 and 6) |
| `LEAST` at 0.9 | 17 (8 among them) |

## What the plan or spec got wrong

- **The spec's criteria left one part unguarded:** that a line may look brighter only when it is too weak to be new. With that condition taken out,
  all seven tests still passed. My first test for it guarded nothing either, because the charge already decided that case. The eighth test is one
  where only this condition decides.
- **One commit holds a failing test.** In `9c7cde73` the eighth test used a strength that a new line cannot have after 0.25 s. The test was wrong, not
  the code; `df8a959c` puts it right.
- **The spec said "three small changes"** and described four. Corrected.
- **The plan named fewer constants** than were needed: the start, the least value and the 1.5 have their own names too.

## Records and documents changed

- `helpers/gain-messages`: its gaps. Nothing else in the ledger or the taxonomy.
- `docs/design.md`, section 8.4, and a release note.
- `docs/compatibility.md` was looked at and not changed: no size, system or way pictures arrive is read differently, and no mark there rests on this.
- README, the plugin guide and the other guides: no name, command, setting or event changed.

## Autonomous decisions

By the orchestrator:

- **Option F,** with the numbers as they are.
- **Going ahead although the condition was not met to the letter.** The condition was that no recording gets clearly worse on sequences not used before.
  `game-restart` does (11 / 32 becomes 11 / 43 with a third of the pictures left out). The condition was there to catch numbers that fit only seven
  moments. On those sequences F loses 401 messages where the old rule loses 717, with 43 against 64 told too often, and no sharp recording gets
  clearly worse. That recording was blurred by a capture LeafPeek no longer has, and the cause is known.
- **No work item for the other fault found:** a line that shows another message than its place did before, without the stack having moved, is not told.
  13 of the 22 messages lost in the blurred recordings are lost so. It is in the capability's gaps.

By the agent that built it: the eighth test, and the names of the extra constants.

## Left open

- **Not measured on Windows or in a real browser share.** No such recording is on this computer. The gaps say so.
- **A game that looks dim.** With every strength in the sharp recordings made smaller, F stays better with every picture. With every second picture it
  loses slightly more once the strongest line is at 0.8 or less (121 faults against 111).
- **The QA plan is not posted as a comment,** because the agent was told not to write comments. The orchestrator has its text.
