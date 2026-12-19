# Implement round 1

Branch `quick-change`, worktree `.claude/worktrees/quick-change`. Not merged. The code is commit a306bf06 and the one after it, which holds this round.

## What was done

1. **Spec and plan.** The spec was cut down to the folded name as the value that tells characters apart. The waiting rule went to
   `2026-12-19-hold-values-until-the-character-s-name-is-read-when-the-status-bar-comes-back`, and `tasks/character-switch.yaml` names that item now.
2. **Tests first.** 21 tests failed on the code before the change, for the reason each names: 19 in `tests/test_state.py`, 2 in `tests/test_host.py`.
3. **Code.**
   - `leafpeek/builtin/status_bar.py`: `character_name_folded` has the `identity` mark and stays unannounced; `character_name` is an ordinary value.
   - `leafpeek/engine/state.py`: `stint_ended` takes the accepted `character_name`, not the value with the mark, so it never carries the folded name.
   - `leafpeek/extend.py`: the comment on `identity`.
4. **Documents.** Design 6.5, 7.1, 7.2, 7.4, 12.6 and the review history; `docs/plugins.md`; the value table in `README.md`; a release note.

## What was checked in the code

- **"Held" during a check was wrong.** While a check runs, `observe` judges nothing, so what is read is thrown away. Design 7.4 says so now. Only a change held
  before the check stays held (`test_an_exp_fall_held_before_a_check_and_confirmed_as_it_ends`, which was there already).
- **Two values marked `identity`:** the first one counts, in the order the extensions were given; the engine puts the built-in ones first. Tested.
- **An extension with only its own `character_name`** loses the detection of a switch. Design 7.1 and 12.6, the comment in `extend.py`, and the release note say so.
- **Names that differ only in I against l.** Confirmed. With level 14 after level 41, 5 or 12 s away, level and EXP stayed the old ones for the 120 s tried, while HP and
  job changed. Before, a new stint followed 30 s after the return. Tested as a limit.

## Recordings (criterion 11)

All 90 recordings in `~/LeafPeekData` were read again (7,032 frames), and the readings replayed through the built `GameState`. "Before" is the same code with
the mark on `character_name`.

| Name | Code | Checks | Stints ended by a character | Silent, of 1,962 s |
|---|---|---|---|---|
| as read | before | 1 | 0 | 10.7 s |
| as read | built | 1 | 0 | 10.7 s |
| `character_name` left out | before | 4 | 0 | 76.7 s |
| **`character_name` left out** | **built** | **1** | **0** | **10.7 s** |
| both names left out | before and built | 4 | 0 | 76.7 s |

- With the names as read, the events are the same before and after, in all 90 recordings.
- The one check left is in a recording of 2 December whose name is not read at all.

The 45 made-up switches to a higher level, 0.5 to 9 s away:

| First picture | Code | Missed | Values of the new character in the old stint |
|---|---|---|---|
| with the name | before | 45 | 45, level and EXP among them |
| with the name | built | 0 | 0 |
| without the name | before | 45 | 45, level and EXP among them |
| without the name | built | 0 | 45, never level or EXP |

## Tests

- The test files of the state, status bar, host, helpers, plugins, extensions, tasks, Progression Tracker, Debugger, Market Analyzer and others (21 files):
  615 and 597 passed, none skipped.
- `leafpeek check-rules leafpeek/` exits 0. `tcw validate`: 0 errors, 0 warnings.
- Tests that passed on the old code, or pin a limit, were checked by breaking what they name: the 10 seconds, the 30 seconds, the level as a sign, the first of two
  marks, the name in `stint_ended`, a picture sent again, an absence during a check. Each break made a new test fail.
- **Not run:** the full suite, which the orchestrator runs. No test on a real switch; none is recorded.

## What the plan or spec got wrong

- The plan expected criteria 6 and 13 to hold on the old code. They failed there, because their last step is a switch by folded name.
- Design 7.4 also tells what happens to the lower level of a character whose name is alike. The spec's wording had only "count as one character".

## Records changed

- `state/sessions`: description and Gaps. The taxonomy is unchanged.
- **Left as it is:** the term `game-state/identity-check` says "every value is held", in the same loose sense the design had. The spec declares no change of a term.

## Not done here

- The item's comment `QA plan`. Its text is in the spec; the orchestrator posts comments.

## Autonomous decisions

- **The waiting rule was split off**, after two reviews of the spec. No recording shows a real switch; the wait could last far longer than 2 seconds; and it mostly
  prevents one picture of wrong HP and MP.
- **Two names that differ only in I against l count as one character at once.** Accepted as a limit, since a player would need two such characters.
- **`identity` still takes one value.** Comparing `character_name` as well, for extensions that give only that, was not built: no such extension is known.
