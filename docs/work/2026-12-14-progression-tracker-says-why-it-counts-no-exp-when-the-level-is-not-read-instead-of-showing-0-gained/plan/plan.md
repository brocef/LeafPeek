# Plan

One small change in one plugin, with its tests first. No other item blocks it: the level-digits item fixed the cause seen
on 2026-12-14 but this change does not depend on it. Not split: one plugin file, one test file, three documents.

## Steps

1. **Tests for the line, failing.** In `tests/test_progression_tracker.py`:
   - Give `Player` an `areas` dictionary (default empty, so the existing tests are unchanged) passed as `State(self.time,
     self.values, self.areas)` in `Player.rows`, and a helper that returns the panel's rows with their colours.
   - Add tests for spec criteria 1 to 6 and 5a, setting `player.time` directly to the stretch's first drawing plus the
     seconds named, and building `Area(0, 0, 1, 1, reason, 1)` for `exp_text` and `level_badge` (`leafpeek.plugin.Area`).
     Criterion 1 checks the `EXP not counted` wording, criterion 2 the `EXP waits` wording. Criterion 6: assert that the
     `EXP gained` row's text and `tracker.data()` in criteria 1 and 2 equal those of the same player drawn with an empty
     `areas`.
   - Criterion 7a: `main.LEVEL_AREA == status_bar.Level.name` and `main.EXP_AREA == status_bar.Exp.name`.
   - Add criterion 7's test: `GameState([EXTENSION])` from `leafpeek.builtin.status_bar`, `ExpProgress` from
     `leafpeek.helpers.exp`, a `GameWindow` as `tests/conftest.py` `make_window` builds it, frames one second
     apart with `exp` rising by 1,000 and `exp_percent` rising in step (so that the EXP the level needs stays the same,
     and the completion rule can stand in), at least 0.5, `exp_format` `"number_and_percent"`, `character_name`
     fixed, and `level` either `Reading.of(48)` or `Reading.none("unreadable")`; each frame's `exp_progress` handed to
     `tracker.add`, and `tracker.rows` given `State` from the snapshot (`Value(a.value, a.read_at, a.visible)`) and areas
     whose reasons match the frame. Three runs: level never read (line after 5 s), always read (never), read in the first
     frame only (never, and `EXP gained` is above 0). The scratch script of the spec's Problem
     (2026-12-14) is the model; it stays out of the repository.
   - Proof: `.venv/bin/pytest tests/test_progression_tracker.py` fails only in the new tests (the line is missing), and
     every existing test there passes. This step is committed only together with step 2, so the suite never stays red.

2. **The line.** In `leafpeek/plugins/progression_tracker/main.py`:
   - Constants beside `SAVE_EVERY`: `WAIT = 5` (seconds the EXP must read while the level does not, before the panel says
     so), `EXP_GAP = 1` (seconds the EXP may go unread without ending that stretch), `LEVEL_AREA = "level_badge"`,
     `EXP_AREA = "exp_text"`, and the texts `NOT_COUNTED = "EXP not counted: level not read"` and
     `WAITS = "EXP waits: level not read"`.
   - In `Tracker.__init__`, `self._unread: tuple[float, float | None] | None = None` (when the stretch began, and the
     accepted EXP's `read_at` then, None when there is no accepted level), and `self._exp_read: float | None = None` (the
     last drawing's time at which the EXP read).
   - A method `Tracker._level_unread(state) -> str | None` that applies the spec's rule and returns the line's text, or
     None. It notes `state.time` in `self._exp_read` when `EXP_AREA` reads. If the session is not running, or
     `LEVEL_AREA` has no reason, or `LEVEL_AREA` is missing while the EXP reads, or the EXP is not read now and either no
     stretch has begun or the EXP last read more than `EXP_GAP` seconds ago, it sets `self._unread = None` and returns
     None. (Corrected in implement: a picture with neither area, the status bar not found, is within the allowance, as a
     picture with the EXP unread is.) Otherwise `read_at` is
     `state.values["exp"].read_at` when `"level"` (and `"exp"`) is in `state.values`, else None; when `self._unread` is
     None or its `read_at` differs, the stretch begins again at `(state.time, read_at)` if the EXP reads now, and ends
     (None) if not. It returns `WAITS` if a level is accepted, else `NOT_COUNTED`, once
     `state.time - self._unread[0] >= WAIT`.
   - In `rows`, call it once per drawing after the early return for no session (also while the line is not wanted, so the
     stretch resets) and put `Row(text, colour=RED)` directly after the `EXP gained` row when it returns a text.
   - Proof: `.venv/bin/pytest tests/test_progression_tracker.py` passes in full; then `.venv/bin/pytest` passes in full;
     `.venv/bin/leafpeek check-rules leafpeek/` exits 0.

## Documentation Sync

The project declares no documentation entries (`tcw work docs`; CLAUDE.md has no Documentation Sync section). CLAUDE.md
asks that design.md, the taxonomy and the capabilities be kept up to date with each change; those fire here:

3. **Documents** (spec criterion 8), after step 2:
   - `docs/capabilities/plugins/progression-tracker/description.md`: add "While a session runs and EXP is not counted, or
     waits, because the level is not read, the panel says so under EXP gained." Its `tcw-capability.yaml` keeps its
     Status; its Gaps line gains "Levels 1 to 9 and 100 and above are never read, so no EXP is counted at them."
   - A new item, medium priority: "Read one-digit and three-digit levels on the status bar (levels 1-9 and 100+ are never
     read, so their EXP is never counted)"; and a short comment on the server package item (2026-12-05-a-server-package-...)
     that this line would show for the whole session in browser pictures while the level is not read there.
   - `docs/design.md` section 7.2, the paragraph "When only the level cannot be read": the sentence "It needs an accepted
     level, so LeafPeek cannot start at such a level." becomes "It needs an accepted level, so LeafPeek cannot start at such
     a level; the Progression Tracker then says that EXP is not counted, and after a level-up that it waits."
   - `docs/plugins.md`, the Progression Tracker row of the table at line 10: add "; it says when EXP is not counted, or
     waits, because the level is not read".
   - Taxonomy: no change (spec, Capability changes); `capabilities.yaml` already declares the one changed capability.
   - Proof: `tcw validate` reports 0 errors; `git diff` shows the three sentences.

## Verification

- Spec criterion 10 (in play) cannot be checked by the tests: it is the qa stage's scenario 1 in the item's QA plan
  comment, for the owner at the game. Scenarios 2 and 3 there are also by use.
- The panel's width with the new row is not measured by any test; the owner sees it in qa. At 31 characters the row is
  about as long as the panel's other rows; the "EXP waits" row is 25.
- The Windows suite is not needed for this change (no platform code), but the Windows session may run
  `tests/test_progression_tracker.py` there as a cross-check.
