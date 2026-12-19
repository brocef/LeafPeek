# Implement round 2

Branch `state-fixes`, at the orchestrator's `state-fixes-mac` (f240ab06): commit 021e3054.

## Findings (review round 1, Codex and the orchestrator)

1. A level-up confirmed by a full reading could still be undone. `held.worked_out` set `before` even when the confirming
   picture read every value, so two misreads of the old level after it undid a true level-up.
2. Taking back false EXP could be announced as a death. With HP out of sight before the correction (covered, or by the new
   2-second gap rule), its negative `exp_progress` made Deaths send `died` with the withdrawn EXP, then `revived`.

## What was done

- Finding 1, `leafpeek/engine/state.py`: `before` is kept only when the confirming reading was worked out too
  (`held.worked_out and worked_out`).
  - Test: `test_a_level_up_confirmed_by_a_full_reading_is_not_undone`, seen failing without the change.
- Finding 2, `leafpeek/helpers/deaths.py`: an observation with a `value_changed` of the group whose level is lower, or whose
  need fell (`exp_need.relation`), is a correction, since a death never lowers the level.
  - Its `exp_progress` is taken neither for a death nor for the loss a death still waits for.
  - `_loss_to_come` and `_hp_unseen` are left as they were. No field for plugins.
  - Tests, all three seen failing without the change:
    - `test_taking_back_a_false_level_up_while_hp_was_out_of_sight_is_no_death`, with HP covered and with frames 3 seconds
      apart;
    - `test_a_real_death_waiting_for_its_loss_keeps_waiting_through_a_correction`: a death without its loss, the
      correction, then the loss, which is `death_updated` with the true 50,100. Without the change, the correction was taken
      as the loss: 899,900.
  - My first version of that test let the true readings rise after the revival. Any gain then ends the wait (8.3), so the
    test was wrong, not the code.
- Where the value_changed check is not enough: a real death in the same observation as the correction. Its loss is then
  lost in the correction. Written in design 8.3 as given up, since it needs a death and the second agreeing reading in one
  picture.
- Decision on the `level_up` already sent (choice c): design 8.1 and `docs/plugins.md` say that a later `value_changed`
  with a lower level, or a need that fell, undoes it. A separate event is the orchestrator's own item.
- Design 7.2 (the confirming reading, and that a correction is no death) and 8.3 ("A correction is no death").

## Test result

On the Windows PC, the full suite on 021e3054 (`.venv\Scripts\pytest -q`): 5030 passed, 321 skipped, 0 failed, in 1020 s. `leafpeek check-rules leafpeek/`: exit 0. `tcw validate`: 0 errors, 0 warnings.

## Records changed

None.
