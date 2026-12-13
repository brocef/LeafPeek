# Plan: Test and decide how the deaths helper treats an EXP fall right after an identity check

Revised after review round 1, with the spec: the rule is limited to checks of 2 seconds or less, and more cases are pinned.

The spec decides one change (a check of 2 seconds or less that ends with the same character no longer counts as HP out of
sight) and keeps every other case as it is. The order:

1. First pin the cases that must **not** change, with tests that pass today (step 1). They are the guard rails for step 2.
2. Then make the change, with the tests that fail today (step 2).
3. Then the records (step 3).

The tests pass after every step. Everything runs on any computer: no owner data, no recording, no live game, so no
collection task in this item. (Learning how the game shows a real death is the separate item
`Record a real death to learn how the game shows it`.)

Background for the implementer, beyond the spec:
- `docs/findings-m0-situations.md:143` already names a repeated EXP misread, confirmed by the second-reading rule of design
  7.2, as a source of false deaths. That is the misread that HP above 0 on screen guards against
  (`docs/design.md:1108`), and that a short check's frames currently let through.
- Programs that use `died`: `examples/exp_tracker.py:38` counts it; `leafpeek/plugins/progression_tracker/main.py:94-96`
  does not count it, but moves the fall seen in the same picture into "lost", which raises "EXP gained" (`:44-45`);
  `leafpeek/host/diagnostics.py:36` and `:105` save a recording for each one. None of them needs a change.
- A prototype of step 2's change, run outside the repository against every case in the spec's table, gave exactly the
  spec's "Decision" column, and the 6/7/8-frame boundary of criterion 2.

## Step 1: tests for the cases that stay as they are

**File:** `tests/test_helpers.py` (changed). Add, after `test_a_character_already_dead_at_the_start_is_not_announced`, two
small helpers and the tests below. They use the existing `Played`, `of`, `kinds` and `DEATHS`, and `CaptureReason`
(already imported).

- `def misread_name(p, **values)`: one frame `p.see(character_name="Snov", **values)`, asserting that its events contain
  `identity_check_started` (so each test really crosses a check; if the name rule changes, these tests say so rather than
  pass for the wrong reason). Then set `p.values["character_name"] = "Snow"` without a frame, so the next frame reads the
  stint's name.
- `def deaths_of(p)`: `[(e.kind, e.data.get("exp_lost"), e.data.get("across_gap")) for e in of(p.events, *DEATHS)]`.

Unless said otherwise, each test starts with `p = Played("deaths"); p.see()`, has HP 100 of 200 throughout, ends with
`p.settle(exp=900, exp_percent=45.0)` and `p.settle()` (an EXP fall of 100, confirmed), and asserts on `deaths_of(p)`.

1. `test_hp_out_of_sight_before_an_identity_check_still_counts` (criterion 3), parametrized: `covered` (`p.see(hp=None)`,
   `p.see(hp=100)`) and `no_pictures` (12 × `p.running.run(p.time, p.fail())`, then `p.see()`); then `misread_name(p)`.
   Expect `died` with 100 then `revived` (do not assert `across_gap`: it differs between the two and is not the point).
2. `test_a_death_during_an_identity_check_with_hp_still_0_after_it` (criterion 4): `misread_name(p, hp=0)`, the fall, then
   `p.settle(hp=50)`. Expect `[("died", 100, False), ("revived", None, None)]`.
3. `test_a_character_dead_when_switched_to_is_not_announced` (criterion 5): `p.see(character_name="Frost", level=14, exp=7,
   exp_percent=1.0, hp=0)`, `p.settle()`, `p.settle(hp=30)` (no fall). Expect `deaths_of(p) == []` and one `stint_ended`
   with reason `character_changed`.
4. `test_a_death_right_after_a_switch_is_announced_once_in_the_new_stint` (criterion 6): as 3 but with `exp=700,
   exp_percent=10.0, hp=150`; `p.settle()`; `p.settle(hp=0, exp=650, exp_percent=9.0)`; `p.settle(hp=30)`. Expect `died`
   with 50 then `revived`, both with `stint == 2`.
5. `test_a_level_up_across_an_identity_check_is_no_death` (criterion 7): `Played("deaths", "level_ups")`; `misread_name`;
   `p.settle(level=42, exp=5, exp_percent=0.1)`; `p.settle(exp=3, exp_percent=0.05)` (instead of the usual fall). Expect one
   `level_up` (41 to 42) and `deaths_of(p) == []`.
6. `test_a_death_while_the_name_cannot_be_read_ends_the_stint_without_a_death` (criterion 8): `misread_name`, then
   `p.values["character_name"] = None`; 130 × `p.see(hp=0, exp=900, exp_percent=45.0)`; `p.settle(hp=30)`. Expect a
   `stint_ended` with reason `character_unknown` and `deaths_of(p) == []`. Docstring: a death missed on purpose (spec case 5).
7. `test_a_death_hidden_in_a_long_identity_check_is_announced` (criterion 9), parametrized:
   - `u_pause`: `misread_name`; 48 × `p.running.run(p.time, p.fail())`;
   - `u_hidden`: `misread_name`; 80 × `p.running.run(p.time, p.hide())`;
   - `u_long`: `misread_name`; `p.values["character_name"] = None`; 8 × `p.see(hp=0)`; 8 × `p.see(hp=100)`;
     `p.values["character_name"] = "Snow"`;
   - `u_long_probe`: the same with 20 frames of HP 0 and 8 of HP 100.
   Then the fall. Expect `[("died", 100, True), ("revived", None, None)]`.
8. `test_a_level_up_and_a_death_in_one_identity_check_show_only_the_level_up` (criterion 10): `Played("deaths",
   "level_ups")`; `misread_name`; `p.values["character_name"] = None`; 8 × `p.see(level=42, exp=50, exp_percent=1.0)`;
   8 × `p.see(hp=0, exp=20, exp_percent=0.4)`; 8 × `p.see(hp=100)`; `p.settle(character_name="Snow")`; `p.settle()` (no
   usual fall). Expect one `level_up`, exactly one `exp_progress` with a positive amount, and `deaths_of(p) == []`.
   Docstring: given up on purpose (spec, "What is given up").
9. `test_a_check_cut_short_by_a_lost_window_does_not_last_into_the_next_stint` (criterion 11): `misread_name`;
   `p.running.run(p.time, p.fail(CaptureReason.WINDOW_GONE))`; `p.see()` (a new stint); `p.see(hp=None)`; the fall with
   `hp=100`. Expect `died` with 100 and `revived`, with `stint == 2`.

**Done when:** all of these pass before any change to `leafpeek/`, and `.venv/bin/pytest tests/test_helpers.py` passes.

## Step 2: a short check that finds the same character does not count as HP out of sight

**File:** `leafpeek/helpers/deaths.py` (changed).

1. Beside `PATIENCE`, add `SHORT_CHECK = 2.0` with the comment: seconds; an identity check this short that finds the same
   character hid no death, since a death and revival take longer (HP stays 0 until the death dialog is answered, then the
   move to town). It is twice `GAP` on purpose; see design 8.3.
2. In `__init__`, before `self._start()`, set `self._check_began: tuple[float, bool] | None = None` (when the check began,
   and `_hp_unseen` then). Also set it to None in `_start()` (`:18-25`). Setting it in `__init__` means removing the reset
   from `_start()` cannot make `on_observation` raise.
3. In `on_observation`'s first loop over the events (`:28-32`), add before the `value_changed` branch:
   - `elif e.kind == "identity_check_started": self._check_began = (e.time, self._hp_unseen)`
   - `elif e.kind == "identity_check_ended":` if `e.data["outcome"] == "same_character"`, `self._check_began` is not None
     and `e.time - self._check_began[0] <= SHORT_CHECK`, put `self._hp_unseen = self._check_began[1]`, with a comment: a
     short check's frames held HP back, but a death in them would still show HP 0 now. Then `self._check_began = None`.
   The loop takes the events in order and runs before HP is judged (`:33-35`), so the ending frame's own HP counts normally.
4. Nothing else changes.

**File:** `tests/test_helpers.py` (changed). Add:
- `test_an_exp_fall_after_a_misread_name_with_hp_shown_throughout_is_no_death` (criterion 1), parametrized with
  `frames_before_the_fall` 0 and 480: `misread_name(p)`; `p.see()` (the name read again: `identity_check_ended`); that many
  `p.see()`; the fall. Expect exactly one `exp_progress` with amount −100 and `deaths_of(p) == []`.
- `test_an_identity_check_of_up_to_two_seconds_hides_no_death` (criterion 2), parametrized `(6, False), (7, False),
  (8, True)`: `misread_name(p)`; `p.values["character_name"] = None`; that many `p.see()`;
  `p.values["character_name"] = "Snow"`; the fall. Assert the check's length from the events
  (`identity_check_ended.time - identity_check_started.time` is 1.75, 2.0 or 2.25), then `deaths_of(p)` is `[]` or
  `[("died", 100, True), ("revived", None, None)]`.

**Done when:**
- with the old `deaths.py`, criterion 1's test fails for both parameters and criterion 2's for 6 and 7; with the new one
  all pass;
- step 1's tests and every other test in `tests/test_helpers.py`, `tests/test_progression_tracker.py` and
  `tests/test_state.py` still pass;
- by hand, once, each change undone afterwards, with the results written in the implement round:
  - `SHORT_CHECK = 0`: criteria 1 and 2 (6, 7) fail;
  - `SHORT_CHECK = math.inf`: criterion 2 (8) and every case of step 1's test 7 fail;
  - the reset removed from `_start()`: nothing raises, and step 1's test 9 still passes, because every
    `identity_check_ended` follows its own `identity_check_started` in the same stint. The reset is kept for clarity, and
    test 9 pins the result.

## Step 3: the records

**Files:**
- `docs/design.md`, section 8.3 (changed):
  - the table row "alive → dead" says "and HP was out of sight at some time since the EXP last changed (a check of 2 seconds
    or less that finds the same character does not count, see below)".
  - a new bullet after "An EXP fall while HP was readable and above 0 all the time is **not** a death": "An identity check
    (7.4) holds HP back. When it lasts 2 seconds or less and finds the same character, its frames count neither as HP seen
    nor as out of sight: a death then would still show HP 0 once it ends, since a death and revival take longer. A longer
    check counts as HP out of sight, so a fall after it is a death with `across_gap = True`. The limit is twice `GAP`: a
    fall after a check of 1 to 2 seconds is marked `across_gap` but is still taken as a misread. Given up: a death and
    revival inside 2 seconds, and a level-up and a death in the same check or gap (only the net gain is seen)."
  - the `across_gap` bullet and the "What exists now" paragraph stay as they are.
- `docs/capabilities/helpers/deaths/tcw-capability.yaml` (changed): Gaps becomes "Tested only with made-up values; no
  recording shows a death yet. A death and revival inside an identity check of 2 seconds or less, or a level-up and a death in
  one check or gap, are not announced." Status stays Partial; the description stays.

**Done when:** `tcw validate` reports 0 errors; `.venv/bin/leafpeek check-rules leafpeek/` exits 0; `.venv/bin/pytest`
passes in full.

## Documentation Sync

Neither `CLAUDE.md` nor `AGENTS.md` has a Documentation Sync section, and `tcw work docs` says the project declares no
`work.documentation`. The project's own rules fire these, all in step 3:
- `CLAUDE.md`, "keep [the design] up to date when a decision changes": design 8.3.
- `CLAUDE.md`, "keep the taxonomy and capabilities up to date as part of each change": the deaths capability's gaps. No
  taxonomy term changes.
- README line 112 names the deaths events only: no change. `docs/recordings.md` line 7 (recordings of deaths): no change.

## Verification beyond the tests

- None of the 77 recordings has a death or an EXP fall (spec, "What the recordings show"), so there is no replay that could
  change.
- QA is the owner's, batched at the end, from the QA plan comment. No live game test is needed.

## Criteria to steps

| Criterion | Step |
|---|---|
| 1, 2 | 2 |
| 3 to 11 | 1 |
| 12 | 3 |
| 13 | 3 (and each step's own runs) |
