---
answers: review/round-3.md
---

# Implement round 4

Branch `exp-round-3-mac`, worktree .claude/worktrees/exp-round-3 on the Mac. Merging into main is left to whoever moves the item
on.

Answers `review/round-3.md` (rejected): its three findings and two notes, numbered as there. One sequence is still worse than main;
it is under "Still worse than main" and needs a decision.

## What was done

1. **The count stops in a stint whose level was already read.** In `LevelAndExp.complete` (`leafpeek/builtin/status_bar.py`), a
   reading with no level gets the accepted level, or that level + 1. For anything else it now gives nothing while a level is
   accepted, as on main. With no level accepted, nothing changed.
   - This covers "need fell" as well as "unexplained". The review named only "unexplained". Main gives nothing for either.
2. **A false reason for accepting a wrong value.** Design 7.2, the spec's Risks and round 3's file now say that the limit holds only
   for a stint whose level was never accepted, and that one misread is enough as the stint's first reading, or when its picture is
   sent again.
3. **The release note at levels 1 to 9.** It now says that some level-ups may be missed there.

The two notes are in the spec's Risks.

## What the fix made unneeded

- **The `"ignore"` answer of `resolve` is removed**: from `state.py`, `extend.py`, `status_bar.py`, design 6.6 and 7.2, the spec and the
  release note. It was for a reading without a level while a change between two read levels is held. A level is then accepted, so
  `complete` now gives such a reading a level or nothing, and it never reaches `resolve`.
- **Kept: a level read twice replaces a wrong value without a level**, and the needs must agree for it. Both are still reached when
  the stint's level was never accepted.
- **Kept: the reason `level_unknown`.** It is still reached with no level accepted.
- **The snapshot** now lacks the level only until one is accepted. The release note no longer says that a known level can be lost.

## Tests

New, each seen failing without its rule:

- `test_helpers.py::test_a_misread_confirmed_with_the_level_covered_does_not_stop_the_count`: the four rows of the finding's table.
- `test_helpers.py::test_a_level_up_while_the_game_was_hidden_is_counted_once_the_level_is_read`.
- `test_state.py::test_readings_whose_need_fell_do_not_throw_away_a_read_level_up`. It passed before this round, because `"ignore"`
  did the same. It fails when only "unexplained" gives nothing.

Changed:

- `test_host.py`: `test_a_level_that_no_longer_goes_with_the_exp_is_not_shown` asserted the old rule. It is now
  `test_an_exp_that_does_not_go_with_the_known_level_is_not_shown`: the old values stay, with their age.
  `test_the_exp_is_shown_without_a_level_until_the_level_is_read_twice` still tests that an unknown level is left out.
- `test_helpers.py`: `test_a_level_read_twice_replaces_a_value_accepted_without_one` and
  `test_a_first_level_read_with_its_exp_misread_once_is_not_counted` began at level 49. They now begin with the level unread, the only
  case where a value is accepted without one. Each still fails when its own rule is taken out.

Round 1's `test_readings_without_a_level_do_not_throw_away_a_read_level_up` is unchanged and passes.

## The reviewer's sequences

EXP gained, from the reviewer's script:

| Sequence | Before this round | Now | Main |
|---|---|---|---|
| S1, two agreeing misreads | 300, stuck | 20,200 | 20,200 |
| S1b, one misread, its picture sent again | 200, stuck | 20,200 | 20,200 |
| S1c, the same, the level read again from reading 100 | 10,400 | 20,200 | 20,200 |
| S1d, one misread, not repeated | 20,200 | 20,200 | 20,200 |
| S1h, as S1b, the name never read | 8,100 | 20,200 | 20,200 |
| S3, the name never read, one EXP misread too low | 20,200 | 20,200 | 20,200 |
| S8, the game hidden across a level-up | 900 | 520,700 | 520,700 |

S3 still stands still for 30 seconds and then counts 12,000 in one go (the spec's Risks).

Random play, 40 runs a row: the gained EXP less the true EXP, as lowest / middle / highest, and the runs whose last EXP was accepted.
"Sent again" means that each misread picture comes twice. Misreads are 1 reading in 100.

| Level readable | Misreads | Now | Main |
|---|---|---|---|
| always | none | 9 / 60 / 102, 40 | the same |
| always | once | 80 / 8,201,470 / 18,785,695, 40 | the same |
| always | sent again | 595,570 / 8,514,880 / 19,654,482, 40 | the same |
| half the time | none | 9 / 60 / 102, 40 | −300,831 / −16,023 / 102, 40 |
| half the time | once | 80 / 3,116,028 / 16,281,273, 40 | −32,418 / 3,116,028 / 16,209,473, 40 |
| half the time | sent again | 210,192 / 3,846,451 / 16,516,333, 40 | 177,692 / 3,846,451 / 16,460,933, 40 |
| 1 in 10 | none | 9 / 60 / 102, 40 | −1,588,100 / −207,839 / 60, 40 |
| 1 in 10 | once | 5 / 141,358 / 5,033,064, 40 | −1,038,695 / −49,920 / 4,787,564, 40 |
| 1 in 10 | sent again | −223,070 / 309,244 / 5,033,064, 40 | −1,038,695 / 80,092 / 5,188,558, 40 |
| never | none | 9 / 60 / 102, 40 | −2,013,500 / −1,852,500 / −1,709,400, 0 |
| never | once | 5 / 56 / 102, 40 | −1,988,600 / −1,844,800 / −1,701,400, 0 |
| never | sent again | −1,826,100 / 2,007,900 / 15,146,731, 0 | −1,988,600 / −1,844,800 / −1,701,400, 0 |

- Before this round, "half the time, sent again" ended accepted in 37 of 40 runs, and "1 in 10, sent again" in 23.
- Compared run by run, two runs count less than main, one in each of those two rows. Neither is short of the true EXP by more than
  1,000.
- The large surpluses are misreads confirmed as gains. Main has them too.

## Still worse than main

**The game is hidden across a level-up, the EXP is higher afterwards, and the new level is never read.** The reviewer's script does not
have this. Level 49 read three times from 100,000 / 20%, then 200 readings with no level from 120,000 up, at a need of 550,000:

| | Before this round | Now | Main |
|---|---|---|---|
| The level never read again | 20,100 | **200, waits** | 539,900 |
| The level read from reading 100 | 20,100 | 539,900 | 539,900 |
| 50 such readings, then a second level-up, the level never read | 450,078 | 419,900 | 969,878 |

- **Why.** Review round 1's finding 1 made "next level" need a lower EXP. So the needs alone no longer tell this level-up, and since
  the level is accepted, the readings wait. The panel says "EXP waits: level not read".
- **Why that rule is there.** At level 49, 250,000 at 50% with its percentage misread as 40% twice: main counts 500,000 EXP that was
  never gained. This branch counts the true 9,900.
- **Not changed here.** No rule was added for it. It is in the spec's Risks, design 7.2, the capability's Gaps and the release note's
  "Changed" part.
- **The choice.** Accept it, or give back main's rule while a level is accepted, with its false level-ups. Telling the two apart would
  need a new rule, for example one that knows whether the game was hidden, which a group check is not told today.

A stint that starts with the level unread, with the level then read in exactly every fourth picture, also counts less than main (0
against 19,800). That is the review's second note.

## Checks

On the Mac, on this round's code (6b77d4fb):

- The full suite: 4952 passed, 115 skipped, 0 failed, in 837 s. The documents were edited while it ran, so the test files that read
  documents were run again afterwards, on the final text, with the five files this
  item's rules are tested in: 1366 passed, 1 skipped.
- `leafpeek check-rules leafpeek/`: exit 0. `tcw validate`: 0 errors, 0 warnings, 0 unresolved.

No file under `web/` and no npm file changed.

## Records changed

- `docs/design.md`: 6.6, 7.2 and a dated line in the review history.
- The spec: goal 5, the relation, the group's values, the acceptance table, the tracker's cases, criteria 16 and 17, and Risks.
- The plan: a note in step 5. `implement/round-3.md`: a dated correction.
- `docs/capabilities/plugins/progression-tracker`, the Gaps: EXP waits after a hidden level-up until the new level is read.
- The release note.
