# Plan: Test and decide how the deaths helper treats an EXP fall right after an identity check

The spec decides one change (a frame held back by an identity check no longer counts as HP out of sight) and keeps every
other case as it is. The order:

1. First pin the cases that must **not** change, with tests that pass today (step 1). They are the guard rails for step 2.
2. Then make the change, with the test that fails today (step 2).
3. Then the records (step 3).

The tests pass after every step. Everything runs on any computer: no owner data, no recording, no live game, so no
collection task.

Background for the implementer, beyond the spec:
- `docs/findings-m0-situations.md:143` already names a repeated EXP misread, confirmed by the second-reading rule of design
  7.2, as a source of false deaths. That is the misread that HP above 0 on screen guards against, and that a check's frames
  currently let through.
- A `died` event is not only counted. `leafpeek/host/diagnostics.py:36` and `:105` make `leafpeek run` save a recording of
  each one, and `leafpeek/plugins/progression_tracker/main.py:94` counts it. None of them needs a change: they see fewer false
  `died` events, nothing else.
- A prototype of step 2's change, run outside the repository against every case in the spec's table, gave exactly the
  spec's "Decision" column: cases 1 and 1b changed to no death, all others the same.

## Step 1: tests for the cases that stay as they are

**File:** `tests/test_helpers.py` (changed). Add, after `test_a_character_already_dead_at_the_start_is_not_announced`, a
small helper and seven tests. They use the existing `Played`, `of`, `kinds`, `die` and `DEATHS`, and `CaptureReason`
(already imported).

- `def misread_name(p)`: one frame with `character_name="Snov"`, and assert that its events contain
  `identity_check_started` (so each test really crosses a check; if the name rule changes, these tests say so rather than
  pass for the wrong reason). Then set `p.values["character_name"] = "Snow"` without a frame, so the next frame reads the
  stint's name.

Tests (criterion numbers from the spec). Each asserts on `[(e.kind, e.data.get("exp_lost")) for e in of(events, *DEATHS)]`
unless said otherwise:

1. `test_hp_out_of_sight_before_an_identity_check_still_counts` (criterion 2), parametrized over two ways of losing HP:
   `covered` (one frame `see(hp=None)`, then `see(hp=100)`) and `no_pictures` (12 frames of
   `p.running.run(p.time, p.fail())`, then `see()`). Then `misread_name(p)`, then `p.settle(exp=900, exp_percent=45.0)`,
   then `p.settle()`. Expect `[("died", 100), ("revived", None)]`. Do not assert `across_gap`: it is true in the second
   variant only, and is not what this test is about.
2. `test_a_death_during_an_identity_check_with_hp_still_0_after_it` (criterion 3): `misread_name` with `hp=0` in that frame
   (pass `hp=0` to the first frame: give `misread_name` a `**values` argument passed to that `see`), then
   `p.settle(exp=900, exp_percent=45.0)`, then `p.settle(hp=50)`. Expect `[("died", 100), ("revived", None)]`.
3. `test_a_character_dead_when_switched_to_is_not_announced` (criterion 4): `p.see(character_name="Frost", level=14,
   exp=7, exp_percent=1.0, hp=0)`, `p.settle()`, `p.settle(hp=30)`. Assert `of(p.events, *DEATHS) == []`, and that
   `stint_ended` appears once with reason `character_changed`.
4. `test_a_death_right_after_a_switch_is_announced_once_in_the_new_stint` (criterion 5): switch as in 3 but with
   `exp=700, exp_percent=10.0, hp=300`, `p.settle()`, then `p.settle(hp=0, exp=650, exp_percent=9.0)`, then
   `p.settle(hp=30)`. Expect `[("died", 50), ("revived", None)]`, and both events' `stint` equal to the new stint (2).
5. `test_a_level_up_across_an_identity_check_is_no_death` (criterion 6): `Played("deaths", "level_ups")`; `misread_name`;
   `p.settle(level=42, exp=5, exp_percent=0.1)`; `p.settle(exp=3, exp_percent=0.05)`, HP 100 throughout. Expect one
   `level_up` (41 to 42) and `of(events, *DEATHS) == []`.
6. `test_a_death_while_the_name_cannot_be_read_ends_the_stint_without_a_death` (criterion 7): `misread_name`, then set
   `p.values["character_name"] = None`; 130 frames of `p.see(hp=0, exp=900, exp_percent=45.0)`; then `p.settle(hp=30)`.
   Expect a `stint_ended` with reason `character_unknown` and `of(p.events, *DEATHS) == []`. Its docstring says this is a
   death the helper misses on purpose (spec, case 5).
7. `test_a_check_cut_short_by_a_lost_window_does_not_last_into_the_next_stint` (criterion 8): `misread_name`, then
   `p.running.run(p.time, p.fail(CaptureReason.WINDOW_GONE))`, then `p.see()` (a new stint, name "Snow"), `p.see(hp=None)`,
   `p.settle(hp=100, exp=900, exp_percent=45.0)`. Expect `[("died", 100), ("revived", None)]` with stint 2.

**Done when:** all seven pass at this step, before any change to `leafpeek/`, and `.venv/bin/pytest tests/test_helpers.py`
passes. Each of them guards a case the spec keeps. Test 7 does not fail today; it fails if step 2's flag is not reset with
a new stint (check this by hand once in step 2, below).

## Step 2: a check's frames do not count as HP out of sight

**File:** `leafpeek/helpers/deaths.py` (changed).

1. In `_start` (`:18-25`), add `self._checking = False` with the comment "an identity check holds this observation's values
   back (design 7.4)". `_start` runs on `stint_started`, which also ends a check that the lost window cut short (the game
   state clears it in its own `_start`, `leafpeek/engine/state.py:192`, without `identity_check_ended`).
2. In `on_observation`'s first loop over the events (`:28-32`), add a branch before the `value_changed` one:
   `elif e.kind in ("identity_check_started", "identity_check_ended"): self._checking = e.kind == "identity_check_started"`.
   The loop takes the events in order, so a frame that starts and ends a check is not during one, and `stint_started`
   (always first, design 7.5) resets the flag before a `_replace`'s `identity_check_ended`.
3. Line 35 becomes: `if not self._checking: self._hp_unseen = self._hp_unseen or seen is None`, with a comment saying why:
   HP in such a frame may be in the picture but is held back. If the check ends with the same character, a death in it
   still shows HP 0 once it ends; if it ends with another, the stint starts again. So it is neither seen nor out of sight.
4. Nothing else changes: `_follow_hp(None)` already does nothing, and the `exp_progress` loop is unchanged (there is no
   accepted EXP change during a check).

**File:** `tests/test_helpers.py` (changed). Add `test_an_exp_fall_after_a_misread_name_with_hp_shown_throughout_is_no_death`
(criterion 1), parametrized with `frames_before_the_fall` 0 and 480. `misread_name(p)`; `p.see()` (the name read again;
this frame has `identity_check_ended`); then `frames_before_the_fall` frames of `p.see()`; then
`p.settle(exp=900, exp_percent=45.0)`; then `p.settle()`. Expect exactly one `exp_progress` with amount −100 and
`of(p.events, *DEATHS) == []`.

**Done when:**
- the new test fails with the old `deaths.py` (both parameters: today it gives `died` and `revived`) and passes with the new
  one;
- step 1's seven tests and every other test in `tests/test_helpers.py`, `tests/test_progression_tracker.py` and
  `tests/test_state.py` still pass;
- by hand, once: removing the reset from `_start` makes step 1's test 7 fail. Put it back. (Not a committed test; record
  the result in the implement round.)

## Step 3: the records

**Files:**
- `docs/design.md`, section 8.3 (changed):
  - the table row "alive → dead" says "and HP was out of sight at some time since the EXP last changed, not counting frames
    held back by an identity check".
  - a new bullet after "An EXP fall while HP was readable and above 0 all the time is **not** a death": "Frames held back by
    an identity check (7.4) do not count as HP out of sight, nor as HP seen: a death in them still shows HP 0 once a check
    that finds the same character ends, and a check that finds another starts a new stint. So a death whose HP of 0 is shown
    only inside such a check is missed, and so is one hidden in a check's frames without a picture or a status bar, which the
    helper cannot tell apart. A false death is worse than a missed one."
  - the sentence in the section's "What exists now" paragraph about recordings stays true; leave it.
- `docs/capabilities/helpers/deaths/tcw-capability.yaml` (changed): Gaps becomes "Tested only with made-up values; no
  recording shows a death yet. A death whose HP of 0 is shown only during an identity check that ends with the same
  character is not announced." Status stays Partial; the description stays.

**Done when:** `tcw validate` reports 0 errors; `.venv/bin/leafpeek check-rules leafpeek/` exits 0; `.venv/bin/pytest`
passes in full.

## Documentation Sync

Neither `CLAUDE.md` nor `AGENTS.md` has a Documentation Sync section, and `tcw work docs` says the project declares no
`work.documentation`. The project's own rules fire these, all in step 3:
- `CLAUDE.md`, "keep [the design] up to date when a decision changes": design 8.3.
- `CLAUDE.md`, "keep the taxonomy and capabilities up to date as part of each change": the deaths capability's gaps. No
  taxonomy term changes.
- README line 112 describes the deaths events only by name: no change. `docs/recordings.md` line 7 (auto recordings of
  deaths): no change.

## Verification beyond the tests

- None of the 77 recordings has a death or an EXP fall (spec, "What the recordings show"), so there is no replay that could
  change. The implementer does not need to replay them.
- QA is the owner's, batched at the end, from the QA plan comment. No live game test is needed.

## Criteria to steps

| Criterion | Step |
|---|---|
| 1 | 2 |
| 2 to 8 | 1 (8 also checked by hand in 2) |
| 9 | 3 |
| 10 | 3 (and each step's own runs) |
