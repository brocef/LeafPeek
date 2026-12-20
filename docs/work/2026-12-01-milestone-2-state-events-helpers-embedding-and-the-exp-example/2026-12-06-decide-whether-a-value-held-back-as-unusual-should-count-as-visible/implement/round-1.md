# Implement round 1

Branch `held-visible`, worktree `.claude/worktrees/held-visible`.

## What was done

1. **`tests/test_state.py`**: `test_a_value_read_but_held_back_is_visible_with_its_old_value_and_time`, with two cases: the level rises,
   and the EXP falls. Held values are visible with their old value and `read_at`; once confirmed, both are the new ones.
2. **The opposite case was not added.** `test_a_level_up_to_a_level_that_cannot_be_read` already asks for a worked-out level that is
   accepted and not visible.
3. **Wording:** `docs/plugins.md` and the comment at `picture_time` in `leafpeek/plugin.py` say the same as design 7.3. `Accepted` in
   `leafpeek/engine/state.py` has no comment, and nothing else there contradicts it. Nothing was changed.

## Tests

- `tests/test_state.py`: 93 passed. `check-rules leafpeek/` exits 0. `tcw validate` has no errors.
- **The full suite was not run here**; the orchestrator runs it.
- **Seen failing.** `leafpeek/engine/state.py` was broken in these ways, one at a time, and put back. Both cases failed each time:
  - held values are not visible;
  - `visible` means accepted from this picture;
  - a held reading moves `read_at`;
  - a held reading is accepted at once;
  - accepting a value does not move `read_at`.
- With worked-out values made visible, the existing test for the opposite case fails.

## Who reads `.visible`

Only the level and EXP group has a rule that holds a reading back. The other built-in values are accepted whenever they are read and
no identity check is in progress, and during a check nothing is visible.

- **Not affected:** the deaths helper (HP), the gains helper (`gain_lines`), the Market Analyzer (shops, descriptions, server, channel
  and map) and the host's diagnostics (`gain_unread`).
- **Goes wrong: the Progression Tracker.** On Start or Resume it takes "the EXP is visible" for "the EXP is up to date"
  (`leafpeek/plugins/progression_tracker/main.py:278`, used at `:61` and `:94`). EXP gained while paused can then be counted.

Two sequences show it, run through the real `GameState`, EXP helper and `Session`, with made-up readings:

1. **A level-up with the level covered**, four pictures a second. Accepted: level 42, 353,364 EXP, 99.00%. The session is paused.
   - The level is covered and the EXP reads 92 (0.02%), then 1,500 (0.38%) for two seconds. Below 0.5% it is not judged, so the value
     kept is still 353,364, and it is visible.
   - Resume is pressed. The EXP reads 2,000 (0.51%), then 2,100 (0.54%), which confirms the level-up.
   - The session shows 5,669 EXP. About 600 of it was gained after Resume.
2. **A jump after the EXP was covered.** Accepted: 1,000 EXP, 50%. The session is paused.
   - The EXP is covered for two seconds, then reads 1,400 (70%), which is held back. Resume is pressed before the next picture.
   - The EXP reads 1,400 again, then 1,410. The session shows 410 EXP; with Resume pressed while the EXP was covered, it shows 10.

It was not repaired, as the brief asks. It needs an item of its own.

## What the spec or plan got wrong

Nothing found.

## Records

No taxonomy or capability record changes, no documentation entry fires, and there is no release note: nothing changes for a player.

## Autonomous decisions

- **The question was decided by the design on 2026-12-18**, in section 7.3, "Whether a value is current": a value read but held back is
  visible, and `read_at` against `state.picture_time` tells whether it is current. This item only adds the test.
