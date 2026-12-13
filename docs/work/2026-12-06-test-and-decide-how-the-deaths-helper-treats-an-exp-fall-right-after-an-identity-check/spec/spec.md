# Spec: Test and decide how the deaths helper treats an EXP fall right after an identity check

Written by a planning agent on 2026-12-13, at `main` c4a7d07. Sources:
- the code cited below;
- made-up sequences fed through `tests/test_helpers.Played`, run with today's `GameState` and with the one from before
  commit 4fc014c (the change that hid old values during a check). The scripts were scratch files outside the repository;
- a replay of all 77 recordings in `~/LeafPeekData/recordings` through `Engine(helpers=["level_ups", "deaths"])`. It printed
  events only, never a picture or another player's text.

## Capability changes

- **Changed** `leafpeek.capabilities/helpers/deaths`. The description ("died and revived events, with the EXP lost when it
  was seen, never announced twice") stays. Its Gaps gain one limit: a death whose HP of 0 is shown only during an identity
  check that ends with the same character is not announced (Design, "What is given up"). The existing gap ("Tested only with
  made-up values; no recording shows a death yet") stays true: the replay found no death.
- No taxonomy change.

## Problem

### How the helper decides today

`Deaths.on_observation` (`leafpeek/helpers/deaths.py:27-43`) takes HP as seen only when the snapshot marks it visible
(`:34`). Any observation where it is not visible sets `_hp_unseen` (`:35`), which stays set until the next `exp_progress`
event of any sign (`:41`). An accepted EXP fall while the state is "alive" is a death when `_hp_unseen` is set
(`_fall`, `:64-66`), and a misread otherwise (`:67`). That is design 8.3's rule: "An EXP fall while HP was readable and above
0 all the time is **not** a death: the EXP had been misread."

Since commit 4fc014c, `GameState.observe` marks nothing visible in a frame that the identity check holds back
(`leafpeek/engine/state.py:153-154`, design 7.3). So every frame of a check now sets `_hp_unseen`, even when HP was in the
picture the whole time. Before 4fc014c the HP read in a check frame made `visible` true for the old accepted HP, so a check
did not set it.

### What happens today, case by case

Each case was run with today's code and with the `GameState` of 4fc014c's parent. "HP 100" means HP was readable and above
0 in every frame.

| # | Case | Today | Before 4fc014c |
|---|---|---|---|
| 1 | The name is misread for one frame ("Snov"), so a check starts; the next frame reads "Snow" and ends it (`same_character`). EXP then falls by 100 and the fall is confirmed. HP 100. | `died` (exp_lost 100), then `revived` one frame later | no death |
| 1b | As 1, but the fall comes 2 minutes later, with HP 100 and no EXP change in between. | `died`, `revived` | no death |
| 1c | As 1, without the misread name. | no death | no death |
| 1d | The character dies during the check (HP 0 in the check's frame) and HP is still 0 when the check ends; EXP falls. | `died` (exp_lost 100); `revived` when HP returns | the same |
| 2 | The check fails: a different name is read twice. The new character's first HP is 0, later 30. | new stint; no `died`, no `revived` (design 8.3: a character dead at the start) | the same |
| 3 | A real death right after a switch to another character: HP 0, EXP falls 50, HP 30. | `died` (exp_lost 50), `revived`, in the new stint | the same |
| 3b | A switch to a character at the same level with less EXP. | new stint; no EXP fall, no death | the same |
| 4 | A level-up across a check (41 to 42 read when the name is read again), then a small EXP fall. | `level_up`, `exp_progress` +1005 (estimated), then −2: no death, since the level-up's `exp_progress` cleared `_hp_unseen` | the same |
| 5 | One misread name, then the name unreadable; the character dies during the 30-second wait. | the continuity rule sees the EXP fall, so the stint ends (`character_unknown`) and a new one starts: no death | the same |
| 6 | Capture fails for 12 seconds; on return the name is read at once and EXP is 100 lower, HP 100. | no check starts (the name matches, `state.py:209-213`); `died` with `across_gap = True`, then `revived` | the same |

So only cases 1 and 1b changed with 4fc014c. In both, HP was readable and above 0 in every frame. The only reason for
"died" is that a check's frame counted as HP out of sight.

### What the recordings show

None of the 77 recordings has a death, an EXP fall or a character switch. They have 5 level-ups (none near a check) and
one identity check, in `example-20261202-142230`: it starts at 67.5 seconds, after the status bar was away for more than 10
seconds, in a recording where level and EXP were never read, and the recording ends 10 seconds later before the check
decides. So no recording can be replayed for these cases. The evidence is the code and the made-up sequences above, and the
tests below will be made-up too.

## Goals

1. Decide, on purpose, what each case above does, and say why.
2. A frame held back by an identity check is not by itself a reason to call an EXP fall a death (cases 1 and 1b).
3. Keep everything else in the table as it is, and test every case, so the decision cannot change again by accident.
4. Design 8.3 and the capability's gaps say what the helper does across a check, and what it gives up.

## Non-goals

- Changing `GameState`, its visibility rule (design 7.3, 4fc014c), or the identity check itself (design 7.4).
- Changing how the continuity rule decides a check without a name (case 5). A death there ends the stint today; that stays.
- Changing "since the EXP last changed" (`_hp_unseen` lasting until the next `exp_progress`) for HP that was really out of
  sight. Case 1b's length matters only because a check sets it; after this change a check no longer does.
- Whether a value held back as unusual counts as visible: that is
  `2026-12-06-decide-whether-a-value-held-back-as-unusual-should-count-as-visible`. HP's group (`_AtMost`,
  `leafpeek/builtin/status_bar.py:243-250`) has no `is_unusual` rule, so it is never held, and that item cannot change what
  this helper sees for HP.
- The game's death penalty, or reading deaths from chat lines.

## Design

### The decisions

| Case | Decision | Why |
|---|---|---|
| 1, 1b: an EXP fall after a check that ends with the same character, HP readable and above 0 throughout | **Not a death** (as before 4fc014c). | The check's frames held HP back because it might belong to another character. When the check ends with the same name, it did not. HP was in the picture, so a death in those frames would leave HP at 0 until the player answers the death dialog (an assumption about the game: no recording shows a death), which is longer than a check that ends by reading the name normally lasts; HP 0 is then still there when the check ends (case 1d). The rule "HP readable and above 0 all the time means the EXP was misread" should apply. A misread name and a misread EXP can also share a cause (something drawn over the status bar), so counting the check as HP out of sight would turn exactly those frames into deaths. |
| 1d: died during the check, HP still 0 after it | **`died`, with the EXP lost** (unchanged). | HP 0 is accepted once the check ends, so "possibly dead" follows and the fall confirms it. |
| 2, 3, 3b: the check fails (different or unknown character) | **Nothing crosses the stint boundary** (unchanged). A new character dead at its start is not announced; a death after the switch is announced once, in the new stint. | Design 7.4: the game state never compares values across a stint boundary, and the helper starts again on `stint_started` (`deaths.py:29-30`). |
| 4: a level-up across a check | **No death** (unchanged). | `ExpProgress` gives a level-up a positive or unknown amount, never a negative one (`leafpeek/helpers/exp.py:47-53`), and any `exp_progress` clears `_hp_unseen`. |
| 5: a death during a check that the continuity rule decides | **No death; a new stint** (unchanged). A missed death, documented already by design 7.4's rule. | The helper never sees the fall: it is the first value of a new stint. |
| 6: away, then back with the name read and EXP lower | **`died` with `across_gap = True`** (unchanged). | No check starts, and the frames without a picture are HP out of sight. |

### The rule

In `Deaths.on_observation`, an observation **during an identity check** neither sets `_hp_unseen` nor clears it. An
observation is during a check when the last of these that the helper saw was `identity_check_started`:
`identity_check_started`, `identity_check_ended`, `stint_started`. They are taken in the observation's event order, and the
observation's HP is judged after all of them. So:
- the frame that starts a check (it is held back, nothing visible) is during the check;
- the frame that ends one (`identity_check_ended`; its values are judged and visible) is not;
- a frame that both starts and ends a check (possible when the stint's name was never read, `state.py:236-245`) is not;
- a check that never ends because the window was lost (`_start` clears it, `state.py:192`, with no `identity_check_ended`)
  ends for the helper at the next `stint_started`, since `_start()` in `deaths.py` resets the flag.

`_follow_hp` still gets `None` for HP in those frames, as today, which does nothing (`deaths.py:45-53`: `None` matches neither branch). What `_hp_unseen`
held when the check started is kept: HP covered, or a capture gap, before the check still counts (case 6, and a death in an
away period followed by a check).

### What is given up

A death whose HP of 0 appears only in frames held back by a check that then ends with the same name is not announced: the
EXP fall is taken as a misread. That needs the character to die and return to life (the death dialog, the move to town)
while the stint's name is never read, followed by the name being read before 30 seconds of the status bar in view (after
that, case 5's rule ends the stint anyway). It also covers frames of a check with no picture or no status bar, which the
helper cannot tell apart, because every check frame shows nothing visible. Design 8.3 and the capability's gaps say so.

## Acceptance criteria

All in `tests/test_helpers.py`, using `Played` (made-up readings; no owner data, so no marker). "Fails today" means the test
fails at c4a7d07 and passes after the change.

1. **Case 1, 1b.** After one frame with a misread name and the next with the stint's name, an EXP fall of 100 confirmed
   with HP 100 in every frame produces `exp_progress` −100 and no `died`, `death_updated` or `revived`. Parametrized: the
   fall at once, and after 480 frames (2 minutes) with no EXP change. Fails today.
2. **HP out of sight before the check still counts.** HP covered for one frame (or capture failing for 12 frames), then a
   misread-name check, then the stint's name with EXP 100 lower: `died` with `exp_lost` 100, then `revived`. Passes today
   and after.
3. **Case 1d.** HP 0 in the check's frame and still 0 when the name is read again, with EXP 100 lower: `died` with
   `exp_lost` 100; HP 50 later gives `revived`. Passes today and after.
4. **Case 2.** A different name read twice with HP 0, then HP 30: a new stint, and no `died` or `revived` in either stint.
   Passes today and after.
5. **Case 3.** After a switch to another character, HP 0 and EXP 50 lower, then HP 30: exactly `died` (exp_lost 50) then
   `revived`, both with the new stint's number. Passes today and after.
6. **Case 4.** A level-up across a check, then an EXP fall of 2 with HP above 0: `level_up` and no `died`. Passes today and
   after.
7. **Case 5.** One misread name, then the name unreadable, HP 0 and EXP lower for 130 frames, then HP 30: the stint ends
   with `character_unknown` and no `died` or `revived` is produced. Passes today and after (it records a decision).
8. **A check cut short by a lost window.** A misread name starts a check, the window is lost (`WINDOW_GONE`), a window is
   found again, then HP is covered for a frame and EXP falls by 100: `died` in the new stint. Passes today; it fails if the
   rule's flag were not reset on `stint_started`.
9. Design 8.3 says frames of an identity check do not count as HP out of sight, and gives the limit under "What is given
   up". The table row "alive → dead" says the same. `docs/capabilities/helpers/deaths/tcw-capability.yaml`'s Gaps add the
   limit.
10. `.venv/bin/pytest` passes; `leafpeek check-rules leafpeek/` exits 0; `tcw validate` passes.

## Risks

- **A false death against a missed one.** This spec chooses the missed one, on purpose. A false `died` is worse: programs
  count it, show it, and the EXP tracker's "deaths" total would be wrong with nothing on screen to explain it, while the EXP
  loss itself is still reported by `exp_progress` either way. The death given up needs a full death and revival inside a
  check that ends by reading the name, which the recordings never show (one check in 77 recordings, none from a misread
  name). The false death that this removes needs only a one-frame name misread and, at any later time before the EXP next
  changes, a confirmed EXP misread (case 1b).
- **The helper cannot see why HP was not visible in a check frame.** Frames with no picture or no status bar during a check
  are given up together with the frames where HP was in view. Telling them apart would need the core to say "in the picture
  but held back" in the snapshot, a public interface change (design 12) out of proportion here. If a later recording shows a
  death inside a check, that becomes its own item.
- **Event order.** The rule relies on `identity_check_started`, `identity_check_ended` and `stint_started` reaching the
  helper in the observation's events (design 7.5, steps 1 and 2) before its HP is judged. Criteria 1 and 8 fail if the flag
  is read before the events are taken, or not reset with a new stint.
- **No recording.** Every test is made-up. The capability already says so, and this item does not change that.
