# Plan

One small change in one plugin, with its tests first. No other item blocks it: the level-digits item fixed the cause seen
on 2026-12-14 but this change does not depend on it. Not split: one plugin file, one test file, three documents.

## Steps

1. **Tests for the line, failing.** In `tests/test_progression_tracker.py`:
   - Give `Player` an `areas` dictionary (default empty, so the existing tests are unchanged) passed as `State(self.time,
     self.values, self.areas)` in `Player.rows`, and a helper that returns the panel's rows with their colours.
   - Add tests for spec criteria 1 to 6, driving `player.time` forward between drawings and building `Area(0, 0, 1, 1,
     reason, 1)` for `exp_text` and `level_badge` (`leafpeek.plugin.Area`). Criterion 6: assert that the `EXP gained` row's
     text and `tracker.data()` in criteria 1 and 2 equal those of the same player drawn with an empty `areas`.
   - Add criterion 7's test: `GameState([EXTENSION])` from `leafpeek.builtin.status_bar`, `ExpProgress` from
     `leafpeek.helpers.exp`, a `GameWindow` as `tests/conftest.py` `make_window` builds it, frames one second
     apart with `exp` rising by 1,000, `exp_percent` at least 0.5, `exp_format` `"number_and_percent"`, `character_name`
     fixed, and `level` either `Reading.of(48)` or `Reading.none("unreadable")`; each frame's `exp_progress` handed to
     `tracker.add`, and `tracker.rows` given `State` from the snapshot (`Value(a.value, a.read_at, a.visible)`) and areas
     whose reasons match the frame. Three runs: level never read (line after 5 s), always read (never), read in the first
     frame only (never, and `EXP gained` is above 0). The scratch script of the spec's Problem
     (2026-12-14) is the model; it stays out of the repository.
   - Proof: `.venv/bin/pytest tests/test_progression_tracker.py` fails only in the new tests (the line is missing), and
     every existing test there passes. This step is committed only together with step 2, so the suite never stays red.

2. **The line.** In `leafpeek/plugins/progression_tracker/main.py`:
   - A constant `WAIT = 5  # seconds the EXP must read while the level does not, before the panel says EXP is not counted`
     beside `SAVE_EVERY`, and the text `NOT_COUNTED = "EXP not counted: level not read"`.
   - In `Tracker.__init__`, `self._unread: tuple[float, float | None] | None = None` (when the stretch began, and the
     accepted EXP's `read_at` then, None when there is no accepted level).
   - A method `Tracker._level_unread(state) -> bool` that applies the spec's rule: if the session is not running, or
     `exp_text` is missing from `state.areas` or has a reason, or `level_badge` is missing or has no reason, it sets
     `self._unread = None` and returns False. Otherwise `read_at` is `state.values["exp"].read_at` when `"level"` is in
     `state.values`, else None; when `self._unread` is None or its `read_at` differs, it becomes `(state.time, read_at)`.
     It returns `state.time - self._unread[0] >= WAIT`.
   - In `rows`, call it once per drawing (also while the line is not wanted, so the stretch resets) and put
     `Row(NOT_COUNTED, colour=RED)` directly after the `EXP gained` row when it returns True.
   - Proof: `.venv/bin/pytest tests/test_progression_tracker.py` passes in full; then `.venv/bin/pytest` passes in full;
     `.venv/bin/leafpeek check-rules leafpeek/` exits 0.

## Documentation Sync

The project declares no documentation entries (`tcw work docs`; CLAUDE.md has no Documentation Sync section). CLAUDE.md
asks that design.md, the taxonomy and the capabilities be kept up to date with each change; those fire here:

3. **Documents** (spec criterion 8), after step 2:
   - `docs/capabilities/plugins/progression-tracker/description.md`: add "While a session runs and EXP cannot be counted
     because the level is not read, the panel says so under EXP gained." Its `tcw-capability.yaml` (Status, Gaps) is
     unchanged.
   - `docs/design.md` section 7.2, the paragraph "When only the level cannot be read": the sentence "It needs an accepted
     level, so LeafPeek cannot start at such a level." becomes "It needs an accepted level, so LeafPeek cannot start at such
     a level; the Progression Tracker then says that EXP is not counted."
   - `docs/plugins.md`, the Progression Tracker row of the table at line 10: add "; it says when EXP is not counted
     because the level is not read".
   - Taxonomy: no change (spec, Capability changes); `capabilities.yaml` already declares the one changed capability.
   - Proof: `tcw validate` reports 0 errors; `git diff` shows the three sentences.

## Verification

- Spec criterion 10 (in play) cannot be checked by the tests: it is the qa stage's scenario 1 in the item's QA plan
  comment, for the owner at the game. Scenarios 2 and 3 there are also by use.
- The panel's width with the new row is not measured by any test; the owner sees it in qa. At 31 characters the row is
  about as long as the panel's other rows.
- The Windows suite is not needed for this change (no platform code), but the Windows session may run
  `tests/test_progression_tracker.py` there as a cross-check.
