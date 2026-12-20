# Implement round 1

Branch `read-once`, worktree `.claude/worktrees/read-once`.

## What was done

1. **The reader** (`leafpeek/builtin/gain_messages.py`): `_doubtful` makes the three checks on a line whose name the tables have. A line that
   fails one counts as not read.
2. **The helper** (`leafpeek/helpers/gains.py`): a known item is told at its first reading, an unknown one after two equal readings at every
   strength. `SURE` is gone.
3. **Tests:** `tests/test_gain_checks.py` is new. Tests that stated the old rule were changed in `tests/test_gains.py`,
   `tests/test_gains_names.py`, `tests/test_gain_lit_letters.py` and `tests/test_gain_messages.py`.
4. **Documents:** design section 8.4, the gaps of `helpers/gain-messages`, a release note, and corrections in the spec.

`tests/browser_like.py`, `tests/chrome_like.py` and `tests/test_browser_gains.py` were not touched, and none of their tests needed a change.

## Checks

**Seen failing first.** With the new tests and the old code, 30 tests failed in three files. Four of them, the "Pink Primrose Se..." cases,
failed for a wrong reason: the test named the wrong category. That was corrected afterwards. With the longer-name check left out, the
corrected cases fail as they should.

**Broken on purpose,** in copies outside the repository:

| Left out or changed | Tests that fail |
|---|---|
| lit letters | 12 |
| width of a shortened name | 4 |
| longer name | 8 |
| an unknown name believed at once from 0.95 up | 2 |

**The recordings** (criteria 1 to 3):

| | Before | After |
|---|---|---|
| Items, every picture | 126 | 153, one of them told twice |
| Items, every second picture | 66 | 135 |
| EXP and mesos, every picture | 11,332 and 7,196 | the same |
| Item readings | 489 | the same |
| As a browser sends them, about four and two pictures a second | 149 and 137 items | the same events |

**Wrong known names in drawn lines,** read with the final code:

| Set | Lines read with a known name | Wrong before | Wrong now | Right ones no longer read |
|---|---|---|---|---|
| random start 7 | 33,283 | 40 | 0 | 121 |
| random start 8 (new) | 33,032 | 20 | 0 | 135 |

The first set is the spec's second one drawn again with a fixed number of lines, so it has 40 wrong names where the spec counted 37.
No count was wrong in either.

**Times** (design 8.4): 97 of 100 items are told in their first picture, the latest after 1.03 seconds. Of 3,233 made-up clicks on Resume, 13
gains from before the click are counted, 71 before this change. With the messages covered for 5 seconds until the click, more items from
before it are counted than before (308, was 186), because more items are told at all.

**Cost,** pictures with an item line, the two versions in turns, smallest of six runs each:

- First set: 4.97 to 5.45 ms, 9.6 % more. The computer was busy and single runs differed by up to 45 %.
- Second set: 4.90 to 5.12 ms, 4.5 % more.
- The same pictures with and without the checks in one program, in turns picture by picture, smallest of 12: 4.3 % more.

So the limit of 5 % is kept, but narrowly, and one of the two sets did not show it. Nothing was tuned.

**Tests:** 1,360 passed and 3 skipped, in one process: every file on gain messages, gains, the Progression Tracker, the Debugger, the browser
gains, learning, and pausing (1,036), and those of the helpers, plugins, subscriptions, state and engine (324). The full suite was not run.
`check-rules leafpeek/` exits 0. `tcw validate`: 0 errors, 0 warnings.

## What the spec or plan got wrong

- **"All 27 are messages of their own" was wrong for one.** A "Lupin's Banana" is one message that is now told twice. The helper takes four
  lines for new ones there, because a fading line looked a little brighter than before. The old code counts the mesos and two EXP messages
  of that moment twice as well. The spec is corrected.
- **A name that was put right** is not asked about its letters again, only about its count. The spec wanted it checked like any other
  name, but the light that changed the letter often lies beside it and would have refused the name.

## Records

`helpers/gain-messages` changed, as `capabilities.yaml` declares. The Progression Tracker's record was looked at and stays true. It and the
plugin's code say nothing about two readings. `README.md`, `docs/plugins.md` and `docs/compatibility.md` do not state the old rule. No
taxonomy term changed.

## Autonomous decisions

By the orchestrator:

- **Option E,** with all three checks and the helper rule.
- **A name that the tables lack** needs two readings at every strength.
- **Below strength 0.58** the weaker shadow check is accepted, without a special rule for an 8.
- **A longer name that the tables lack, and a beginning under a window or the pointer,** are accepted. All three limits are in the gaps.

By the implementer, for the orchestrator to confirm:

- The exception for a name that was put right, as above.
- The item told twice was not fixed here. The fix belongs in `_moved`, and it would change the EXP and mesos that this item had to keep.

## Left for the orchestrator

- **An item for `_moved`:** lines taken for new ones when something bright passes behind the stack. On the recordings, a follower that works
  by pixels finds one item and 13 EXP messages told twice. The 13 are the same with the old code and were not checked by eye.
- The full test suite, and the QA plan.
