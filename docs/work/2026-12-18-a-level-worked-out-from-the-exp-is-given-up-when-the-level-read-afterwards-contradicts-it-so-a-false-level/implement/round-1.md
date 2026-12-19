# Implement round 1

Branch `state-fixes`: commit 789eb144, after the repeated-picture item.

## What was done

- `leafpeek/engine/state.py`:
  - `_Held.worked_out`, and `_Unit.before` and `undoing`; `observe` tells `_judge` whether the reading was completed.
  - A confirmed held change that was worked out keeps `before`.
  - `_undo` puts each later reading to `resolve(before, accepted, reading)` and replaces the accepted values on a second
    agreeing reading (D1, D2, D4, D6).
- `leafpeek/helpers/exp.py`, `ExpProgress`: `_up`, the values before the last level-up and what was counted since. A change
  to a lower level or a need that fell, at the level of those values, takes it back (D3).
- Tests:
  - `tests/test_helpers.py`: the request's case with the level read and never read (criteria 1, 2), a worked-out level
    read afterwards (3), no death (4), one misread sent again (6), and one true reading between worked-out ones.
  - `tests/test_progression_tracker.py`: `test_a_false_level_up_given_up_leaves_only_the_true_gain`, both ways (5).
  - Seen failing without the change (criterion 7): the four tests of criteria 1 and 5. The guards (3, 4, 6 and the one-reading
    test) pass on main too, as they should.
- Documents: design 7.2 ("A value only worked out gives way"), 8.2 (a bullet), section 19; the capabilities `state/values`
  and `helpers/exp-progress`; a release note.

## Test result

On the Windows PC, the full suite on 89ddcb7d, the piece's last code commit (`.venv\Scripts\pytest -q`): 4845 passed, 321 skipped, 0 failed, in 967 s. `leafpeek check-rules leafpeek/`: exit 0. `tcw validate`: 0 errors, 0 warnings.

## What the plan or spec got wrong

Nothing.

## Left open (D5): taking back the `level_up`

The `level_up` 49 → 50 sent for the false level-up stays. The Progression Tracker does not count level-ups, so its total is
right. A plugin that counts `level_up` would count one too many. Choices, each a change to what plugins are sent:

1. A new event, `level_up_withdrawn`, with the same `old` and `new`, sent with the change back.
2. A field on `level_up` (`estimated: true` when the level was worked out), so that a plugin can choose to wait for
   `value_changed` with the level read.
3. Leave it, and document that a `level_up` told from the EXP can be undone by a `value_changed` with a lower level.

## Records changed

The capabilities `state/values` and `helpers/exp-progress`.
