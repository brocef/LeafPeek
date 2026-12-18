# Plan: count EXP gained without an accepted level

The spec's design, in an order where the whole test suite passes after every step. The riskiest change, the status bar's
new rules, comes last among the code steps (step 5), once the shared rule, the engine's support and the helpers that read
its results exist and are tested.

Words used below, as in the spec:

- **need**: EXP × 100 ÷ percentage, worked out from one reading.
- **A**: the accepted values. **R**: a new reading. **held**: a change waiting to be confirmed.
- **relation**: one of `same`, `next`, `lower`, `jump`, `not_told`, `need_fell`, `unexplained` (step 1).

## Decisions made while planning

Each settles something the spec left to the plan. None changes what the spec promises.

1. **Where the one rule lives (acceptance criterion 13).** A new module, `leafpeek/builtin/exp_need.py`, with no imports.
   `status_bar.py` and `leafpeek/helpers/exp.py` both import it.
   - Reason: a helper importing `status_bar.py` would load picture code and templates into every program that only wants
     EXP events. `leafpeek/builtin/__init__.py` is empty, so importing the new module loads nothing else.
2. **How the engine accepts a group with a value missing.** The group's `complete` rule is also asked when nothing of the
   group is accepted yet, with `old` set to `None`. Its answer may hold `None` for a value. The snapshot leaves out a value
   accepted as `None`.
   - Reason: this is the smallest change. No new `GroupCheck` attribute. The default `complete` returns `None`, so the HP
     and MP groups, and the test groups, behave as before.
3. **When the identity rules are asked.** Whenever the group has accepted values and at least one of its values is read in
   the frame. Values not read are given as `None`.
   - The status bar's rules answer "no signal" and "no answer" while the EXP or its percentage is not read. So a frame
     with the level read but the EXP not read behaves as today, when the group was not asked at all.
4. **Today's rule just after a read level-up stays.** When A has a level and A's EXP or percentage is 0, a reading
   without a level keeps A's level (`status_bar.py:279-280` today). `complete` checks this before asking the relation.
   - Reason: the spec's table makes `relation` answer `not_told` here, which is right for the rule itself. But without this
     earlier check the EXP would wait after every read level-up whenever the pointer then covers the badge. That is a
     change to a case with a read level, which the spec's Non-goals and criterion 9 rule out.
5. **R's EXP of 0 with a percentage of 0.5% or more is `not_told`.** Such a reading is a misread and has no need to compare.
6. **Confirming "first level read".** The spec's row says only "a later reading of the same level". The plan makes it:
   back when a later reading has another level; undecided when the later reading has no level; otherwise the held
   change's own row decides (same-level fall, big rise, next level or unexplained), as if the levels were not there.
   - Reason: a first level read can arrive together with a fall or a level-up. Its own row must still guard it.
7. **A held change whose relation is `not_told`.** This happens only when R has a level, A has none, and R's percentage is
   below 0.5%. `resolve` answers `back` at once, so the next reading is judged on its own. The EXP waits until 0.5%, as the
   spec says.
8. **`moments.py` (found while planning; not in the spec's sweep).** `leafpeek/tools/moments.py:41` writes
   "level-up, None to None" when a level is not known. It writes `?` in its place.
9. **The README example.** It prints `event.data['old']` and `['new']`, which can now be `None`. It prints `?` instead,
   with one sentence saying why.
10. **No blockers recorded.**
    - The message item (`2026-12-14-progression-tracker-says-why-…`, at qa) is already in the code this item changes. It
      does not need to finish first for this item to be built. Its QA scenario 1 will show EXP counted once this item lands.
      That is for the orchestrator to settle (see "For the orchestrator").
    - The digit 9 item shares no file with this one (see "Files").

## Files

Changed by this item:

- `leafpeek/builtin/exp_need.py` (new)
- `leafpeek/builtin/status_bar.py`: one import line at the top, and only the `EXACT` constant and the `LevelAndExp` class
  (about lines 259–306). The Level reader (lines 100–180) is not touched.
- `leafpeek/engine/state.py`
- `leafpeek/extend.py` (`GroupCheck` docstrings only)
- `leafpeek/helpers/exp.py`
- `leafpeek/plugins/progression_tracker/main.py`
- `leafpeek/tools/moments.py`
- `examples/exp_tracker.py`
- `tests/test_exp_need.py` (new), `tests/test_state.py`, `tests/test_helpers.py`, `tests/test_progression_tracker.py`,
  `tests/test_cutting.py`
- `docs/design.md`, `docs/plugins.md`, `README.md`
- `docs/capabilities/plugins/progression-tracker/`, `docs/capabilities/helpers/exp-progress/`,
  `docs/capabilities/state/values/`, `docs/capabilities/state/sessions/`
- `docs/release-notes/upcoming/2026-12-16-count-exp-gained-without-an-accepted-level-working-out-level-ups-and-each-level-s-need-from-the-exp-and-its.md` (new)

**Merging with the digit 9 item.** Its plan changes a test picture, `tests/test_status_bar.py`,
`tests/test_status_bar_recordings.py`, the level templates, `docs/compatibility.md`, the status bar's capability record and
its own release note. None of those is in the list above. If it also edits `status_bar.py`, that is the Level reader, far
from `LevelAndExp`, so the two merge without conflict. `README.md`: this item changes only the "Using LeafPeek from Python"
example; the digit 9 item, if it edits README at all, edits "Not read yet".

## Step 1: the shared rule

Create `leafpeek/builtin/exp_need.py`:

- `EXACT = 0.5`, moved from `status_bar.py`.
- `need(values) -> float | None`: EXP × 100 ÷ percentage, or `None` when either is missing or 0.
- `relation(old, new) -> str`:
  - When both have a level (not `None`): `same` (equal), `next` (new is old + 1), `lower`, or `jump` (two or more up).
  - Otherwise `not_told` when any of the four EXP and percentage values is `None`, when new's percentage is below `EXACT`,
    or when old's EXP or percentage, or new's EXP, is 0 (decision 5).
  - Otherwise compare the needs: `more` = new need ÷ old need, `rounded` = 0.01 ÷ old percentage + 0.01 ÷ new percentage.
    `same` when |more − 1| < 0.005 + rounded; `next` when 1.03 < more < 1.35; `need_fell` when more < 1; else
    `unexplained`. These are today's numbers (`status_bar.py:281-285`).
- Constants for the seven names, so callers do not spell strings.
- *(Corrected in implement round 2, after review round 1: `not_told` also when old's percentage is below `EXACT`, and
  `next` also needs new's EXP below old's. The comparison of the two needs is its own function, `compare_needs`, which
  `relation` calls; `complete` calls it directly only where A has a read level and a percentage below `EXACT`, to keep
  today's behaviour there.)*

Change `leafpeek/builtin/status_bar.py`:

- Import `EXACT` and `relation` from `exp_need` (keeps `status_bar.EXACT` working).
- `LevelAndExp.complete`, the part after today's two early returns, asks `relation(old, read)`: `same` gives A's level,
  `next` gives A's level + 1, anything else `None`. Behaviour is unchanged.

Create `tests/test_exp_need.py`, one test per row of the spec's relation table:

- Both levels read: 41→41 `same`, 41→42 `next`, 41→40 `lower`, 41→43 `jump`.
- Not told: R at 0.20%; A with EXP 0; A at 0.00%; R's EXP `None`; R's EXP 0 at 1.00%.
- `same`: 100,000 at 20.00% then 100,500 at 20.10%.
- `next`: 499,500 at 99.90% then 2,860 at 0.52%.
- `need_fell`: 100,000 at 20.00% then 50,000 at 20.00%.
- `unexplained`: 100,000 at 20.00% then 300,000 at 20.00%.
- One level read and one not: decided by the need (100,000 at 20.00% with level 49, then 100,500 at 20.10% with none:
  `same`).

Done when: `.venv/bin/pytest` passes, the new tests included, and no existing test was changed.

## Step 2: the engine accepts a value it does not know

Change `leafpeek/engine/state.py`:

- `_Unit.complete`: when nothing is accepted (`self.accepted is None`) and the unit is a group, ask
  `self.rules.complete(None, found)` instead of returning `None`. The answer is checked the same way as today (every name
  present, exceptions caught).
- `snapshot()`: leave out every value whose accepted value is `None`.
- `_groups(read)`: a group is asked for identity rules when it has accepted values and at least one of its values is read.
  The reading passed is `{n: read.get(n) for n in u.names}`. Update `_signals` and the `continuity` line in
  `_same_character` (`state.py:227`, `251`) to build the reading that way.

Change `leafpeek/extend.py`, `GroupCheck` docstrings only:

- `complete`: "`old` is `None` when nothing of the group is accepted yet. A value in the answer may be `None` when it is
  not known; the snapshot then leaves it out."
- `identity_signal` and `continuity`: "a value not read in this frame is `None`".

Change `leafpeek/builtin/status_bar.py`, so the status bar behaves exactly as today in this step:

- `LevelAndExp.complete`: return `None` when `old` is `None`.
- `identity_signal`: `False`, and `continuity`: `None`, when the level, the EXP or the percentage in `new` is `None`.

Add to `tests/test_state.py`, with a made-up extension (as `test_built_in_values_are_announced_before_those_of_other_extensions`
does at line 378): a group of two values `a` and `b` whose `complete` fills `b` with `None`.

- `test_a_group_can_be_accepted_with_a_value_not_known`: reading only `a` gives one `value_changed` with `first = True`
  and `b: None`; the snapshot has `a` and no `b`.
- `test_identity_rules_get_none_for_a_value_not_read`: the group's `identity_signal` records what it was given; with only
  `a` read, it gets `b: None`.

Done when: `.venv/bin/pytest` passes with every existing test unchanged.

## Step 3: the helpers count by relation

Change `leafpeek/helpers/exp.py`:

- `ExpProgress._amount(old, new)` returns `(amount, estimated, reason)`, from `relation(old, new)`:
  - `same`: new EXP − old EXP, exact.
  - `next`: when old's percentage is 0, `None` with `table_missing` (as today); else old need − old EXP + new EXP,
    estimated, using `need()` from `exp_need`.
  - `jump` or `lower`: `None`, `table_missing` (as today).
  - `unexplained`, `need_fell` or `not_told`: `None`, reason **`level_unknown`**.
- `on_observation` emits the reason `_amount` gives, in place of the fixed `table_missing`.
- `LevelUps`: emits `level_up` when the relation is `next`, or `jump` (any read rise, as today). `old` and `new` are the
  levels where known; with one known the other is one apart; with neither, both `None`.

Change `leafpeek/tools/moments.py`: a small function `level_up_text(old, new)` gives `"level-up, 41 to 42"`, with `?` for
an unknown level. Line 41 uses it.

Tests:

- `tests/test_helpers.py`: feed `ExpProgress` and `LevelUps` hand-made `value_changed` events (`leafpeek.engine.state.Event`)
  directly through `on_observation`, since the game state cannot make level-less values until step 5:
  - same need, both levels `None`: amount 1,000, `estimated = False`;
  - `next` with both `None` (499,500 at 99.90% to 2,860 at 0.52%): amount 3,360, `estimated = True`, and
    `level_up(None, None)`;
  - A level 48, R `None`, `next`: `level_up(48, 49)`; A `None`, R 50, `next`: `level_up(49, 50)`;
  - `unexplained`: amount `None`, reason `level_unknown`, `gained` unchanged.
- `tests/test_cutting.py`: `level_up_text(41, 42)` is `"level-up, 41 to 42"` and `level_up_text(None, None)` is
  `"level-up, ? to ?"`. The existing recording test (line 85) is unchanged.

Done when: `.venv/bin/pytest` passes; `test_a_level_up_uses_the_percentage_for_the_rest_of_the_old_level` and
`test_an_amount_that_cannot_be_worked_out_is_unknown` pass unchanged.

## Step 4: the tracker's message and the example

Change `leafpeek/plugins/progression_tracker/main.py`:

- Remove `NOT_COUNTED` and its comment. `_level_unread` returns `WAITS` whenever today's stretch rule holds.
- `read_at` is `state.values["exp"].read_at` whenever `"exp"` is in `state.values`, whether or not a level is.
- Rewrite the comments at lines 18–23 and the docstring of `_level_unread` to match.

Change `examples/exp_tracker.py`: `text()` shows `Level ?` when the snapshot has `exp` but no `level`.

Change `tests/test_progression_tracker.py`:

- Remove the `NOT_COUNTED` constant; each test that expected it expects `WAITS`. The tests are otherwise unchanged.
  Rename `test_the_level_never_read_says_exp_is_not_counted` to `test_the_level_never_read_says_exp_waits`.
- `test_through_the_real_game_state`, case `never`: expects `WAITS` from 5 seconds on and nothing gained (the engine still
  needs a level until step 5).

Add to `tests/test_helpers.py`: `test_the_exp_tracker_shows_an_unknown_level` (criterion 12): `Tracker().text()` with a
snapshot holding `exp` and `exp_percent` and no `level` returns text starting `Level ?` and raises nothing.

Done when: `.venv/bin/pytest` passes, and `grep -rn "EXP not counted" leafpeek/` finds nothing (criterion 10).

## Step 5: the status bar's rules without a level

The riskiest step. Everything it uses exists and is tested.

Change `LevelAndExp` in `leafpeek/builtin/status_bar.py`. When A and R (or held and later) all have a level, every rule
keeps today's code unchanged. Otherwise:

- **`complete(old, read)`**, when only the level is missing:
  - `old` is `None`: the reading with `level: None` when its percentage is at least `EXACT` and its EXP is not 0 (its need
    can be told), else `None`. *(Corrected in implement round 1: the plan said only the percentage. A first value with an
    EXP of 0 would have no need, so every later reading without a level would wait; decision 5 already treats such a
    reading as a misread.)*
  - A has a level and A's EXP or percentage is 0: A's level (decision 4).
  - Else by `relation(old, read)`: `not_told` gives `None` (the reading waits); `same` gives A's level; `next` gives A's
    level + 1 when A has one, else `None`; `need_fell` and `unexplained` give `level: None`, so the reading is judged and
    held.
- **`is_unusual(old, new)`**: A without a level and R with one is unusual (first level read). Otherwise by relation:
  `same` is unusual when the EXP falls or the percentage rises by more than 15 points; every other relation is unusual.
- **`resolve(old, held, later)`**: *(implement round 1: today's code is kept whenever A and the held change both have a
  level, whatever `later` has. A `later` without a level then answers `undecided`, as today's code already does for a
  level that is not the old or held one.)*
  - `back` at once when `relation(old, held)` is `not_told` (decision 7) or `need_fell`.
  - First level read (A without a level, held with one): `back` when `later` has another level, `undecided` when it has
    none; otherwise go on as below (decision 6).
  - `same`, EXP fell: `relation(old, later)` is `same` and later EXP below A's: `confirm`; `same` and at or above: `back`;
    else `undecided`.
  - `same`, big rise: `relation(old, later)` is `same` and later EXP at or above held's: `confirm`; `same` and below: `back`;
    else `undecided`.
  - `next` or `unexplained`: `relation(held, later)` is `same` and later EXP at or above held's: `confirm`;
    `relation(old, later)` is `same`: `back`; else `undecided`.
- *(Implement round 2, after review round 1: in `resolve`, a first level read whose relation is `need_fell` is not sent
  back at once; it goes on to the `next`/`unexplained` rule, so a level read twice replaces a wrong value with no level.
  When A and the held change both have a level and `later` has none, `resolve` answers the new `ignore`, which
  `state.py` neither judges nor counts as undecided.)*
- *(Implement round 3, after review round 2: in that rule, `relation(held, later)` compares only the levels when both are
  read, so it also needs the two needs to agree, compared with the levels left out (`_needs_agree`). Without it, a first
  level read with its EXP misread once was confirmed by the true reading after it.)*
- *(Implement round 4, after review round 3: in `complete`, `need_fell` and `unexplained` give `level: None` only when A has no
  level. When A has one they give `None`, so the reading waits. `ignore` is then never needed, and is removed.)*
- **`identity_signal(old, new)`**: as step 2 when values are missing; with both levels read, a lower level (today);
  otherwise `relation` is `need_fell`.
- **`continuity(old, new)`**: as step 2 when values are missing; with both levels read, today's rule; otherwise `None` for
  `not_told`, the EXP at or above A's for `same`, `False` for anything else.
- Update the class docstring and the `EXACT` comment: the group no longer needs an accepted level.

Tests, each named for its criterion. They use `Player` (in `tests/test_state.py`) or `Played` (in `tests/test_helpers.py`,
which adds the helpers) with `level=None` and `character_name` as stated:

- `tests/test_helpers.py`:
  - `test_exp_is_counted_from_the_start_without_a_level` (criterion 1).
  - `test_a_stint_that_starts_below_half_a_percent_waits_for_it` (criterion 2).
  - `test_a_level_up_with_no_level_known` (criterion 3).
  - `test_a_death_and_a_misread_fall_with_no_level_known` (criterion 4, both runs).
  - `test_an_unexplained_change_is_accepted_without_an_amount` (criterion 5, both runs).
  - `test_the_first_level_read_is_held_until_read_again` (criterion 8, both runs).
- `tests/test_state.py`:
  - `test_a_falling_need_starts_an_identity_check` (criterion 6, and the case with the name read, where no check starts).
  - `test_without_a_name_or_level_the_need_decides_after_thirty_seconds` (criterion 7, both cases; the status bar goes away
    as in `away_by_panel`, line 205).
- `tests/test_progression_tracker.py`:
  - `test_through_the_real_game_state`, case `never`: no line at any drawing and 12,000 gained (criterion 10).
  - `test_a_level_up_with_no_level_ever_read_waits_then_counts_the_lump` (criterion 11): through `GameState` and
    `exp_progress` as in `test_through_the_real_game_state`, four readings a second.

Done when: `.venv/bin/pytest` passes, the existing tests unchanged apart from the `never` case above (criterion 9). In
particular `test_a_level_up_to_a_level_that_cannot_be_read`, `test_after_a_gap_the_needed_exp_tells_the_level` (all five
cases), `test_a_level_can_need_much_or_little_more_than_the_last` and `test_a_level_that_is_covered_just_after_a_level_up`
pass.

Then check criterion 13 by reading: `grep -rn "exp_percent\"\]" leafpeek/` and every division by a percentage. Only
`exp_need.py`, `ExpProgress`'s level-up amount (through `need()`) and the tracker's time to level may divide by one.

## Step 6: documentation sync (one block)

Through the `documentation-sync` skill. Each entry whose trigger fires:

| Entry | Fires? | What changes |
|---|---|---|
| `README.md` [Public-API] | No | Features and "Not read yet" are unchanged: levels 1 to 9 and 100 up are still not read. |
| `README.md` [Public-CLI-API] | No | No command changes. |
| `README.md` [Public-Engine-API] | Yes | `level_up`'s `old` and `new` can be `None`. "Using LeafPeek from Python": the example prints `?` for an unknown level, and one sentence says the level is `None` when LeafPeek counted the level-up without reading it (decision 9). |
| `examples/` [Public-Engine-API] | Yes | `exp_tracker.py`, done in step 4; its tests in `tests/test_helpers.py` load and run it. No other example reads `level` (`examples/changes.py` reads only `exp` and `exp_percent`). |
| `examples/web_page.py` [Public-Display-API] | No | No display change. |
| `docs/plugins.md` [Public-Plugin-API] | Yes | Line 10, the Progression Tracker's row: "it says when EXP waits because the level is not read". Where events are listed, note that `level_up` may carry `None` and `exp_progress` may have the reason `level_unknown`. |
| `docs/displays.md` [Public-Display-API] | No | No display change. |
| `docs/design.md` [Design-Decision] | Yes | 6.6: `complete` is asked with `old = None`; the level-and-EXP group can be accepted without a level; a value accepted as `None` is not in the snapshot. 7.2: the spec's acceptance table, the relation table, and the paragraph at line 941 rewritten (the sentence "It needs an accepted level" goes). 7.4: the status bar's identity signal and continuity from the need. 8.1: `level_up` with unknown levels. 8.2: the `level_unknown` reason. |
| `CONTRIBUTING.md` [Development-Workflow] | No | No workflow change. |
| `AGENTS.md` [Agent-Rules] | No | No rule change. |
| `docs/recordings.md` [Recordings] | No | Recordings and moments are made the same way; the `?` in a moment's name is too small to need a word. |
| `docs/game-data.md` [Game-Tables] | No | No table change. |
| `docs/items.md` [Item-Pictures] | No | No item pictures. |
| `docs/compatibility.md` [Compatibility] | No | No system, size or reader limit changes (spec, Non-goals). |
| Release note [User-Visible] | Yes | New file named in "Files". `## Fixed`: the Progression Tracker counts EXP, level-ups included, when LeafPeek cannot read the level, so "EXP not counted" no longer shows. `## For plugin authors`: `level_up` can carry no level, and `exp_progress` has the reason `level_unknown`. |

Capability records, following `tcw capabilities procedure create` (the `capabilities-create` skill):

- `plugins/progression-tracker`: the description's sentence becomes "While a session runs and EXP waits because the level
  is not read, the panel says so in red under EXP gained." Its Gaps lose "Levels 1 to 9 and 100 and above are never read,
  so a stretch of play that begins at such a level counts no EXP." and gain: the percentage-only bar (about level 57 and
  up) is not counted; a level-up at levels 1 to 9 may not be counted while the level is not read.
- `helpers/exp-progress`: description adds that progress and level-ups are given when the level is not known.
- `state/values`: description adds that a group can be accepted with a value not known, which is then left out.
- `state/sessions`: description adds that with the level unread, a falling need is a sign of another character.

Done when: each file above says what the spec's Design says (criterion 14); `grep -n "It needs an accepted level"
docs/design.md` finds nothing; `tcw validate` reports 0 errors.

## Step 7: final checks

- `.venv/bin/pytest` passes.
- `.venv/bin/leafpeek check-rules leafpeek/` exits 0.
- `tcw validate` reports 0 errors.

These are criterion 15.

## Traceability

| Criterion | Step |
|---|---|
| 1, 2, 3, 4, 5, 8 | 5 (helpers parts first unit-tested in 3) |
| 6, 7 | 5 (engine support in 2) |
| 9 | every step |
| 10 | 4 and 5 |
| 11 | 5 |
| 12 | 4 |
| 13 | 1, checked in 5 |
| 14 | 6 |
| 15 | 7 |

## Risks

*(Added in implement round 3, after review round 2.)*

- **A read level with a percentage below 0.5%.** `LevelAndExp.complete` compares the needs with `compare_needs`'s wide
  allowance there (step 5's exception, kept so that a level just after a level-up stays covered), not with `relation`'s
  0.5% rule. A value accepted without a level always has at least 0.5%, so it never reaches that rule. From level 50 at 50
  EXP (0.01%), a reading of 1,000 at 10.00% with the level and name unread is taken as the same level and 950 EXP counted.
  Main does the same. This item does not change it; it is filed as
  `2026-12-17-narrow-the-exp-need-check-s-allowance-just-after-a-level-up-so-a-tiny-old-percentage-cannot-pass-any-need`
  (spec, Risks).

## Verification the tests cannot do

- **In the game.** The item's QA plan (comment of 2026-12-16): a session with the level unread counts EXP from the start,
  a level-up is counted, and "EXP not counted" never shows. Only the owner can play it.
- **Levels 1 to 9.** Whether their level-ups fall within 1.03 to 1.35 is not known and cannot be tested here (spec, Risks).
- **The percentage-only bar.** Never seen; nothing to test.
- **Windows.** No picture code changes; the same unit tests run on both systems.

## For the orchestrator

- **The message item at qa.** Once this item lands, its QA scenario 1 ("EXP not counted" for the whole session) can no
  longer be seen. Either finish its qa before this item merges, or read that scenario against this change.
- **The digit 9 item's release note** (its plan, line 140) says levels with a 9 are read "so the Progression Tracker counts
  EXP gained at those levels". After this item, EXP is counted at those levels anyway. Its wording may want to say the
  level is shown instead.
- **Combined review.** The two items touch different files, but both change what happens at level 49. Review the merged
  result together, as the user's review rules ask.
