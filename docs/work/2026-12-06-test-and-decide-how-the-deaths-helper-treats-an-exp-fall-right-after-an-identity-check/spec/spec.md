# Spec: Test and decide how the deaths helper treats an EXP fall right after an identity check

Written by a planning agent on 2026-12-13, at `main` c4a7d07. Revised the same day after review round 1 (the coordinator's
adversarial spec reviewer and the Windows session's reviewer; see the item's comments): the rule is now limited to checks of
2 seconds or less, and more cases are pinned. Sources:
- the code cited below;
- made-up sequences fed through `tests/test_helpers.Played` (four frames a second), run with today's `GameState`, with the
  one from before commit 4fc014c (the change that hid old values during a check), and with a prototype of the rule below.
  The scripts were scratch files outside the repository;
- a replay of all 77 recordings in `~/LeafPeekData/recordings` through `Engine(helpers=["level_ups", "deaths"])`. It printed
  events only, never a picture or another player's text.

## Capability changes

- **Changed** `leafpeek.capabilities/helpers/deaths`. The description ("died and revived events, with the EXP lost when it
  was seen, never announced twice") stays. Its Gaps gain the limits under Design, "What is given up". The existing gap
  ("Tested only with made-up values; no recording shows a death yet") stays true: the replay found no death.
- No taxonomy change.

## Problem

### How the helper decides today

`Deaths.on_observation` (`leafpeek/helpers/deaths.py:27-43`) takes HP as seen only when the snapshot marks it visible
(`:34`). Any observation where it is not visible sets `_hp_unseen` (`:35`), which stays set until the next `exp_progress`
event of any sign (`:41`). An accepted EXP fall while the state is "alive" is a death when `_hp_unseen` is set
(`_fall`, `:64-66`), and a misread otherwise (`:67`). That is design 8.3's rule (`docs/design.md:1108`): "An EXP fall while
HP was readable and above 0 all the time is **not** a death: the EXP had been misread."

Since commit 4fc014c, `GameState.observe` marks nothing visible in a frame that the identity check holds back
(`leafpeek/engine/state.py:153-154`, design 7.3). So every frame of a check now sets `_hp_unseen`, even when HP was in the
picture the whole time. Before 4fc014c the HP read in a check frame made `visible` true for the old accepted HP, so a check
did not set it.

### What happens today, case by case

"HP 100" means HP was readable and above 0 in every frame. Lengths are in frames at four a second, as the tests use them.

| # | Case | Today | Before 4fc014c |
|---|---|---|---|
| 1 | The name is misread for one frame ("Snov"), so a check starts; the next frame reads "Snow" and ends it (`same_character`). EXP then falls by 100 and the fall is confirmed. HP 100. | `died` (exp_lost 100), then `revived` one frame later | no death |
| 1b | As 1, but the fall comes 480 frames (2 minutes) later, with HP 100 and no EXP change in between. | `died`, `revived` | no death |
| 1d | The character dies during the check (HP 0 in the check's frame) and HP is still 0 when the check ends; EXP falls. | `died` (exp_lost 100); `revived` when HP returns | the same |
| 2 | The check fails: a different name is read twice. The new character's first HP is 0, later 30. | new stint; no `died`, no `revived` (design 8.3: a character dead at the start) | the same |
| 3 | A real death right after a switch to another character: HP 0, EXP falls 50, HP 30. | `died` (exp_lost 50), `revived`, in the new stint | the same |
| 4 | A level-up across a one-frame check, then a small EXP fall. | `level_up`, `exp_progress` +1005 (estimated), then −2: no death, since the level-up's `exp_progress` cleared `_hp_unseen` | the same |
| 5 | One misread name, then the name unreadable; the character dies during the 30-second wait. | the continuity rule sees the EXP fall, so the stint ends (`character_unknown`): no death | the same |
| 6 | Capture fails for 50 frames (12.5 seconds); on return the name is read at once and EXP is 100 lower, HP 100. | no check starts (the name matches, `state.py:209-213`); `died` with `across_gap = True`, then `revived` | the same |
| u_pause | One misread-name frame, then 48 frames (12 seconds) with no picture, then the stint's name with EXP 100 lower, HP 100. | `died` (exp_lost 100, `across_gap = True`), `revived`; the check lasts 12.25 s | not checked |
| u_hidden | The same with 80 frames (20 seconds) without the status bar. | `died` (100, `across_gap = True`), `revived`; check 20.25 s | not checked |
| u_long | One misread name, then the name unreadable for 16 frames (4 s), HP 0 for the first 8 and 100 after (a death and revival inside the check), then the stint's name with EXP 100 lower. Also with 20 frames of HP 0 and 8 more (the Windows session's probe: about 5 s of HP 0 and 2 s of loading). | `died` (100, `across_gap = True`), `revived`; checks of 4.25 and 7.25 s | not checked |
| LD | A level-up and a death inside the same check: level 42 read during it, then HP 0 and EXP lower (still at 42), then HP 100, then the stint's name. | `level_up` and one `exp_progress` of +1020 (the net change across the level-up), no death | not checked |

So only cases 1 and 1b changed with 4fc014c. In both, HP was readable and above 0 in every frame. The only reason for
"died" is that a check's frame counted as HP out of sight.

### What the recordings show

None of the 77 recordings has a death, an EXP fall or a character switch. They have 5 level-ups (none near a check) and
one identity check, in `example-20261202-142230`: it starts at 67.5 seconds, after the status bar was away for more than 10
seconds, in a recording where level and EXP were never read, and the recording ends 10 seconds later before the check
decides. So no recording can be replayed for these cases, and the tests are made-up.

## Goals

1. Decide, on purpose, what each case above does, and say why.
2. A short identity check (a misread name that the next frames correct) is not by itself a reason to call an EXP fall a
   death (cases 1 and 1b).
3. A long check keeps today's behaviour, so a death hidden in it is still announced (u_pause, u_hidden, u_long).
4. Test every case, so the decision cannot change again by accident.
5. Design 8.3 and the capability's gaps say what the helper does across a check, and what it gives up.

## Non-goals

- Changing `GameState`, its visibility rule (design 7.3, 4fc014c), or the identity check itself (design 7.4).
- Changing how the continuity rule decides a check without a name (case 5).
- Changing "since the EXP last changed" (`_hp_unseen` lasting until the next `exp_progress`) for HP that was really out of
  sight, or after a long check.
- Telling a level-up apart from a death in the same unseen stretch (case LD). That is true of any gap today, not only of
  checks.
- Whether a value held back as unusual counts as visible: that is
  `2026-12-06-decide-whether-a-value-held-back-as-unusual-should-count-as-visible`. HP's group (`_AtMost`,
  `leafpeek/builtin/status_bar.py:243-250`) has no `is_unusual` rule, so it is never held, and that item cannot change what
  this helper sees for HP.
- Learning how the game really shows a death. That is a separate item filed with this revision, "Record a real death to
  learn how the game shows it", which needs a collection task.

## Design

### The rule

`Deaths` remembers, at `identity_check_started`, the event's time and the value `_hp_unseen` had then. At
`identity_check_ended` with outcome `same_character`:
- if the check lasted **2 seconds or less** (the ending event's time minus the remembered time), `_hp_unseen` is put back to
  the remembered value. The check's frames then count neither as HP seen nor as HP out of sight;
- otherwise nothing changes: the check's frames have set `_hp_unseen`, as today, so HP counts as out of sight.

Other details:
- An `identity_check_ended` with another outcome changes nothing: it comes with `stint_started`, which starts the helper
  again (`deaths.py:29-30`).
- The remembered value is cleared at `identity_check_ended` and in `_start()`. It is also set in `__init__`, so that the
  attribute exists even if the reset in `_start()` were removed.
- A check that the game state silently starts again after being away (`state.py:215-216`, no new event) keeps the first
  start time, so it counts as long. That errs towards today's behaviour.
- Events are taken in the observation's order, before HP is judged. So the frame that ends the check judges its own HP
  normally (it is visible), and a frame that both starts and ends a check is a check of 0 seconds.

### Why 2 seconds, and how it relates to GAP

- A check that ends with the same name is short when one frame, or a few, misread the name: at four frames a second, the
  next readable frame ends it within 0.25 to 1 second. 2 seconds (8 frames) leaves room for a few misread or unreadable
  frames in a row.
- A death and revival take far longer: HP shows 0 at least until the player answers the death dialog, then the move to town
  shows black pictures. The Windows session's probe gives about 5 seconds of HP 0 and 2 of loading. So the assumption the
  rule needs is only that **a death plus revival does not fit in 2 seconds**. A death whose HP of 0 lasts past the check's end
  is caught anyway (case 1d).
- `GAP` (`state.py:17`) is 1 second: a value not read for longer than that has its next change marked `across_gap`. The
  frames of a check are not judged, so a check of more than about 0.75 second already marks the next EXP change
  `across_gap = True`. So a fall after a check of 1 to 2 seconds is reported by `exp_progress` with `across_gap = True` and
  still taken as a misread. The limit is twice GAP on purpose: GAP is about not claiming that nothing happened between two
  readings; the limit is about whether a whole death could have happened there, which needs much longer.
- Every case where a death is hidden in a check of more than 2 seconds stays as today: `died` with `across_gap = True`. So
  design 8.3's bullet "A death whose EXP fall is seen only `across_gap` is reported as `died` with `across_gap = True`" stays
  true, given the assumption.

### The decisions

| Case | Decision | Why |
|---|---|---|
| 1, 1b | **Not a death** (as before 4fc014c). | The check lasted 0.25 s. HP was in the picture, so a death then would still show HP 0 when the check ends. Design 8.3's rule applies: HP readable and above 0 all the time means the EXP was misread. A misread name and a misread EXP can share a cause (something over the status bar), and `docs/findings-m0-situations.md:143` already names a repeated EXP misread as a source of false deaths. |
| 1d | **`died`** (unchanged). | HP 0 is accepted once the check ends. |
| 2, 3 | **Nothing crosses the stint boundary** (unchanged). | Design 7.4; the helper starts again on `stint_started`. |
| 4 | **No death** (unchanged). | A level-up's `exp_progress` is never negative (`leafpeek/helpers/exp.py:47-53`) and clears `_hp_unseen`. |
| 5 | **No death; a new stint** (unchanged). | The helper never sees the fall. |
| 6 | **`died`, `across_gap = True`** (unchanged). | No check starts. |
| u_pause, u_hidden, u_long, a fall after any check of more than 2 s | **`died`, `across_gap = True`** (unchanged). | The check was long enough to hide a death. A misread EXP after such a check is also announced as a death, as after any time HP was out of sight. |
| LD | **`level_up`, no death** (unchanged). | The net change across the level-up is positive, so there is no fall to see. Given up, below. |

### What is given up

- A death **and** its revival, both inside a check of 2 seconds or less that ends with the same name. Under the assumption
  above, this does not happen.
- A level-up and a death inside the same check (case LD), or inside any gap: only the net change is seen, and it is a gain.
  This is not new, and not limited to checks.
- After a check of more than 2 seconds, a confirmed EXP misread is announced as a death, as after HP was covered. This is
  today's behaviour, kept on purpose.

## Acceptance criteria

All in `tests/test_helpers.py`, using `Played` (made-up readings; no owner data, so no marker). "Fails today" means the test
fails at c4a7d07 and passes after the change. Each asserts the kinds of the death events with their `exp_lost`, and
`across_gap` where named.

1. **Cases 1, 1b.** After one frame with a misread name and the next with the stint's name, an EXP fall of 100 confirmed
   with HP 100 in every frame produces `exp_progress` −100 and no `died`, `death_updated` or `revived`. Parametrized: the
   fall at once, and after 480 frames with no EXP change. Fails today.
2. **The limit.** One misread name, then the name unreadable for 6, 7 or 8 frames (checks of 1.75, 2.0 and 2.25 seconds),
   then the stint's name with EXP 100 lower and HP 100: no death for 6 and 7; for 8, `died` with `exp_lost` 100 and
   `across_gap = True`. 6 and 7 fail today.
3. **HP out of sight before the check still counts.** HP covered for one frame (or 12 frames without a picture), then a
   misread-name check, then the stint's name with EXP 100 lower: `died` with `exp_lost` 100, then `revived`.
4. **Case 1d.** HP 0 in the check's frame and still 0 when the name is read again, with EXP 100 lower: `died` with
   `exp_lost` 100; HP 50 later gives `revived`.
5. **Case 2.** A different name read twice with HP 0, then HP 30: a new stint, and no `died` or `revived`.
6. **Case 3.** After a switch to another character (HP 150 of 200), HP 0 and EXP 50 lower, then HP 30: exactly `died`
   (exp_lost 50) then `revived`, both in the new stint.
7. **Case 4.** A level-up across a one-frame check, then an EXP fall of 2 with HP above 0: `level_up` and no death.
8. **Case 5.** One misread name, then the name unreadable, HP 0 and EXP lower for 130 frames, then HP 30: the stint ends
   with `character_unknown` and no death event.
9. **u_pause, u_hidden, u_long** (both lengths): `died` with `exp_lost` 100 and `across_gap = True`, then `revived`.
10. **Case LD.** `level_up` (41 to 42), one `exp_progress` with a positive amount, and no death event.
11. **A check cut short by a lost window.** A misread name starts a check, the window is lost, a window is found again, HP is
    covered for a frame and EXP falls by 100: `died` in the new stint.
12. Design 8.3: the table row "alive → dead" and a new bullet say a check of 2 seconds or less that ends with the same
    character does not count as HP out of sight, why, and what is given up. The `across_gap` bullet stays as it is.
    `docs/capabilities/helpers/deaths/tcw-capability.yaml`'s Gaps add the limits.
13. `.venv/bin/pytest` passes; `leafpeek check-rules leafpeek/` exits 0; `tcw validate` passes.

Criteria 3 to 11 except 2 pass today and after; they pin cases the change must keep.

## Risks

- **A false death against a missed one.** With the 2-second limit the trade is small either way. The change removes false
  deaths after short checks (a one-frame misread name, then a confirmed EXP misread at any later time before the EXP next
  changes). It gives up only a death and revival inside 2 seconds. Each program that uses deaths:
  - `examples/exp_tracker.py:38` counts `died`. A false death adds one to "deaths"; a missed one leaves it one short.
  - `leafpeek/plugins/progression_tracker/main.py:94-96` does not count deaths. It moves the fall seen in the same picture
    into "lost", and "EXP gained" is net plus lost (`:44-45`). So a false death raises "EXP gained" by the misread amount;
    a missed death leaves the loss in the net and lowers "EXP gained" by it.
  - `leafpeek/host/diagnostics.py:36` and `:105` save a recording for each `died`. An extra recording is cheap. A missed death
    loses what would be the first recording of a death, which the project still lacks.
- **The assumption.** No recording shows a death. If a death plus revival can fit in 2 seconds, deaths inside short checks
  are missed. The new item "Record a real death to learn how the game shows it" is how to find out.
- **Event order and times.** The rule relies on the check events reaching the helper in the observation's events before its
  HP is judged, and on their times being the frames' times (design 7.5). Criteria 1 and 2 fail otherwise.
- **No recording.** Every test is made-up. The capability already says so.
