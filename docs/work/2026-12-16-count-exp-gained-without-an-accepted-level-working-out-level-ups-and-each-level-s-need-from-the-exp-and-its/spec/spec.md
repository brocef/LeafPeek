# Count EXP gained without an accepted level

The owner asked for autonomous work. Each open question is settled here and marked **(decided)** with its reason. Points that
could not be checked against the code or a recording are marked **(assumption)**.

A word used throughout: a level's **need** is the EXP that level needs, worked out from one reading as
EXP × 100 ÷ percentage. It is what `LevelAndExp.complete` already compares (`leafpeek/builtin/status_bar.py:281-285`).

## Capability changes

- `plugins/progression-tracker` changes. EXP is counted while the level is never read, level-ups included. The red line
  "EXP not counted: level not read" goes away. "EXP waits: level not read" stays, for the times the EXP really waits. The
  Gaps line loses "a stretch of play that begins at such a level counts no EXP", and gains the percentage-only bar and
  level-ups at levels 1 to 9 (Risks).
- `helpers/exp-progress` changes. EXP progress and level-ups are given when the level is not known. `level_up` can carry
  no level. A new reason, `level_unknown`, marks a change that cannot be counted.
- `state/values` changes. The level-and-EXP group can be accepted without a level. The level is then left out of the
  snapshot.
- `state/sessions` changes. With the level unread, the identity rules use the need. A need that falls is a sign of another
  character, as a lower level is today.

No capability is added or removed. No taxonomy change: the words used (value, group check, identity check, stint, helper)
exist; "need" is defined in this spec and design.md, not as a registered term **(decided: it is one formula, used only by
the status bar's group)**.

## Problem

### The group needs a level that was accepted once

- Readings of one group are judged only when every value of the group was read (`leafpeek/engine/state.py:70-72`).
- Otherwise the group's `complete` rule may fill in what is missing. It is asked only when the group already has
  accepted values (`state.py:73`).
- `LevelAndExp.complete` fills in the level from the accepted level: the same one, or one more
  (`status_bar.py:277-285`).

So a stint whose level is never read never accepts the group. Nothing reaches `ExpProgress` (`leafpeek/helpers/exp.py:10`).
design.md 7.2 says so: "It needs an accepted level, so LeafPeek cannot start at such a level" (line 942).

### When the level is never read

- **Levels 1 to 9 and 100 and up.** `level_tiles` gives digits only for exactly two tiles (`status_bar.py:108-114`).
- **A digit never learned.** Matching is exact (`status_bar.py:176-178`). The owner's report
  `report-level-20261216-130635` shows level 49 unread (the 9), with EXP 511,772 at 78.11% read.
- **The mouse pointer on the badge** when the stint begins.

### Checked today

A replay on 2026-12-16 fed `GameState([status_bar.EXTENSION])` 20 frames with the level unreadable and the EXP rising
(the `Player` of `tests/test_state.py`). The snapshot held only HP, MP, name and job: no level, no EXP, no percentage.

### What the player sees

The Progression Tracker shows "EXP gained 0" and the red line "EXP not counted: level not read"
(`leafpeek/plugins/progression_tracker/main.py:22`, `305-326`) for the whole session.

### The level is not needed to count

- **Within a level**, the gain is how much the EXP rose. The level plays no part (`exp.py:47-48`).
- **Across a level-up**, `ExpProgress` already works the old level's need out from the old EXP and percentage, never from
  the level (`exp.py:51-53`).
- **Telling the two apart** is what `complete` already does from the need (`status_bar.py:281-285`).

### Sweep for the same defect

Repository-wide, for code that needs an accepted level to count or show EXP:

- `ExpProgress` and `LevelUps` (`exp.py:17-21`, `44-53`) compare levels directly. This item.
- The identity rules (`status_bar.py:300-304`) are asked only when every value of the group was read (`state.py:247-251`),
  so with the level unread no character switch is noticed from the level and EXP. This item (Goal 6).
- `examples/exp_tracker.py:46-47` reads `state["level"]` whenever EXP is present. Once EXP can be accepted without a level,
  this raises `KeyError`. This item (Goal 8).
- The Debugger's level label (`leafpeek/plugins/debugger/main.py:27`, `275-280`) shows the reader's reason when no level
  is in the snapshot. No change needed.
- The host's diagnostics (`leafpeek/host/diagnostics.py:36-46`) use only event kinds and reader reasons. No change needed.
- `examples/changes.py:14` reads only `exp` and `exp_percent`. No change needed.

## Goals

1. **Counting from the start.** With the level never read in a stint, EXP is accepted as soon as its percentage is at least
   0.5%, and every later rise is counted exactly.
2. **Level-ups counted.** With the level unread, a level-up is told from the need, and its EXP is counted as an estimate.
   This already happens today when a level was accepted earlier.
3. **The level, when read, as an extra check.** When both readings have a level, the levels decide, as today. When either
   lacks one, the need decides. The first level read in a stint that had none is held until read again.
4. **No double counting, no misread counted.** A fall, a big rise, a level-up and the first level read are held and
   confirmed, as design 7.2 holds them today. A change the need cannot explain is never counted as a gain.
5. **No permanent stall while no level is accepted.** A change the need cannot explain is, once confirmed, accepted with no
   amount. Counting then goes on from it. With a level accepted, such a reading waits, as before this item *(review round 3)*.
6. **Changing characters is still noticed.** With the level unread, a need that falls is an identity signal. The
   `continuity` rule answers from the need.
7. **The tracker's message tells the truth.** "EXP not counted: level not read" is removed. "EXP waits: level not read"
   shows whenever the EXP has waited 5 seconds with the level unread, whether or not a level was ever accepted.
8. **Programs do not break.** The example EXP tracker shows the level as unknown instead of failing.

## Non-goals

- **Reading one-digit and three-digit levels**: item `2026-12-14-read-one-digit-and-three-digit-levels-…`. It still
  matters for showing the level.
- **The badge's digit 9**: item `2026-12-16-add-the-level-badge-s-digit-9-…`. Its folder is not touched.
- **The percentage-only bar.** See Design, "The percentage-only bar".
- **An EXP table.** The need comparison stays the one `complete` uses today. A table would come from section 11's own work.
  Fetching meowdb is not allowed.
- **Changing the existing rules when both levels are read.** The rule for a lower level and the 15-point rise stay as they
  are. So does a jump of two or more read levels.
- **Anything else the Progression Tracker shows**, its saved files and its `data()`.
- **The Windows overlay and the font sets.** Nothing here reads pictures.
- **`docs/compatibility.md`.** No system, window size or reader limit changes, so its "Keeping this current" does not
  apply **(decided)**.

## Design

### The relation between two readings

The accepted values A and a new reading R stand in one of these relations. One rule decides it, written once and used by the
group check and by `ExpProgress`, so that the two never disagree **(decided)**.

| Levels | Relation | When |
|---|---|---|
| both read | same level | equal |
| both read | next level | R's is A's + 1 |
| both read | as today | anything else (lower: thrown away and an identity signal; two or more up: held, then counted as `table_missing`) |
| either unread | **not told yet** | R's or A's percentage is below 0.5%, or A's or R's EXP is 0 |
| either unread | same level | the needs agree within the tolerance `complete` uses today (`status_bar.py:282-283`) |
| either unread | next level | R's need is 1.03 to 1.35 times A's (`status_bar.py:285`), and R's EXP is below A's |
| either unread | **need fell** | R's need is lower than A's beyond that tolerance |
| either unread | **unexplained** | anything else |

The numbers (0.5%, the tolerance, 1.03 to 1.35) are today's, unchanged **(decided: the request asks to count without the
level, not to retune the need; changing them would also change the case of an accepted level)**.

Two conditions were added in review round 1 **(decided there)**:

- **Both percentages at least 0.5%.** At 0.01% the tolerance (0.01 ÷ percentage) is 1.0, so any need would be "same level".
  Where A has a read level and its percentage is below 0.5% (just after a read level-up), `complete` compares the needs as
  it did before this item, with that wide tolerance: same level keeps A's level, next level adds 1, anything else waits.
  The identity rules then get "not told yet", so they give no answer, as before this item.
- **The next level needs R's EXP below A's.** A level-up takes the EXP back towards 0. The same EXP read at 50.00% and then
  twice at 40.00% is a misread, now "unexplained" instead of a level-up of about 100,000 EXP. A level-up across a gap after
  which the EXP is above A's is "unexplained" too (Risks).

### The group's values when the level is not known

- The group can be accepted with `level` set to `None`. The first such acceptance is the stint's first value
  (`first = True`), as today.
- A reading whose level is unread keeps the accepted level when the relation is "same level". It gets A's level + 1 when
  it is "next level" and A had a level, as `complete` does today.
- For any other relation **(decided in review round 3)**: when A has a level, `complete` gives nothing, as before this item, so
  the reading is not judged. When A has none, the reading's level is `None`.
- **The snapshot leaves out a value whose accepted value is `None`.** So while the level is unknown, the snapshot has no
  `level`, as for a value never accepted. **(decided: programs already treat a missing level as unknown, as the Debugger
  does. A `None` in the snapshot would be printed as "None" by its label, `debugger/main.py:27`.)**
- `value_changed` events carry `level: None` in the group's values.

### Accepting changes (design 7.2's table, extended)

| Change | Unusual? | Confirm | Back |
|---|---|---|---|
| not told yet | not judged: the reading waits, as `complete` makes it wait today | — | — |
| same level, EXP falls | yes | a later reading at the same level is still below the old EXP | a later reading at or above the old EXP |
| same level, EXP rises by more than 15 points of percentage | yes | a later reading at the same level is at or above the held EXP | a later reading below the held EXP |
| next level | yes | a later reading at the held level (by level when both are read, else by need), with EXP at or above the held EXP | a later reading at the old level |
| first level read (A has none, R has one) | yes | a later reading of the same level, then the change's own row; when the need fell, a later reading of the same level whose need also agrees with the held one's, with EXP at or above the held EXP | a later reading of another level |
| need fell | identity signal (below); never accepted within a stint, except as a first level read | — | — |
| unexplained, A has a level | not judged: the reading waits, as before this item | — | — |
| unexplained, A has no level | yes | a later reading whose need agrees with the held one's, with EXP at or above the held EXP | a later reading whose need agrees with A's |
| a lower read level | as today | — | — |

The 3 undecided readings before a held change is thrown away (`state.py:20`) are unchanged. While a change between two read
levels is held, a reading whose level is not read, and whose need is neither A's level's nor the next one's, is not among the
3: `complete` gives nothing for it, so a read level-up is not thrown away by such readings. (Review round 1 had added a
`resolve` answer, `ignore`, for them. Review round 3 made it unneeded, and it is gone.)

**A value accepted without a level, replaced (decided in review round 1).** While no level is accepted, two misreads in a row
can agree on a need that is too high, and be confirmed as unexplained. Every true reading is then "need fell" against it.
A first level read whose need fell is therefore confirmed by a later reading of the same level whose need, worked out
with the levels left out, agrees with the held one's, with EXP at or above the held EXP, and with no amount **(decided in
review round 2: the level alone is not enough; a first level read with its EXP misread once has a need that fell too, and
the true reading after it would otherwise confirm the misread and be counted against it)**. So a level read twice replaces the wrong value, and counting goes
on. With the name unread, a need that fell starts an identity check, which ends the stint after 30 seconds; with the name
read and the level never read, the wrong value stays until the level is read (Risks).

A confirmed **unexplained** change, which needs A to have no level, is accepted. Its level is R's if read, else `None`.
`ExpProgress` gives it no amount (below). **(decided: without this, a stint with the level never read would wait forever
after any change the need cannot explain, such as a level-up at levels 1 to 9 if their steps are larger than 35% (Risks).
Holding it until a second reading agrees keeps a one-frame misread out. Giving it no amount keeps it out of the gains.)**

When A has a level, an unexplained reading without one waits until the level is read again, as before this item **(decided in
review round 3; the spec first used one rule for both)**. One rule for both stopped the count in a stint whose level was read:
a misread confirmed once was accepted without a level, and every true reading after it was "need fell".

### Below 0.5%

- **At the start of a stint with the level unread**, nothing is accepted until the percentage reaches 0.5%. The EXP gained
  before that, at most 0.5% of the level, is not counted **(decided: below 0.5% the need is not exact enough to compare
  later readings with)**.
- **After a level-up with the level unread**, the EXP waits until 0.5% and is then counted in one lump. This is today's
  behaviour (design 7.2), now also with no level known.
- **A fall below 0.5%** (a death near the start of a level) waits the same way. Its net change is counted once the
  percentage reaches 0.5%.

### Identity (design 7.4)

- The identity rules (`identity_signal`, `continuity`) are asked whenever the group's EXP and percentage are read, with
  `level: None` when it is not read. Today they are asked only when every value was read (`state.py:247-251`).
- `identity_signal`: true for a lower read level (as today), or for "need fell".
- `continuity`: with both levels read, as today. Otherwise true for "same level" with EXP at or above A's. False for any
  other relation that can be told, and `None` while "not told yet".
- **(decided: a falling need means a lower level, which levels never do. It is the same evidence as a lower level, read
  another way.)**

### Helpers (design 8.1 and 8.2)

- **`ExpProgress`** gives the amount by relation:
  - same level: new EXP − old EXP, exact;
  - next level: old need − old EXP + new EXP, estimated (today's formula, `exp.py:52-53`);
  - two or more read levels up: `None`, reason `table_missing`, as today;
  - unexplained: `None`, with the new reason **`level_unknown`**.
- **`LevelUps`** gives `level_up` when the relation is "next level" (or, with both levels read, any rise, as today).
  `old` and `new` are the levels where known. With one known, the other is one apart. With neither known, both are `None`
  **(decided: a program such as the host's diagnostics records the moment of a level-up; it happened, even if its number
  is not known)**.

### The Progression Tracker

- The `NOT_COUNTED` wording is removed. The line `EXP waits: level not read` shows when today's stretch rule holds
  (`main.py:305-326`): the EXP reads, the level does not, and the accepted EXP is not refreshed for 5 seconds. Whether a
  level was ever accepted no longer matters. The accepted EXP's `read_at` is used whenever `exp` is in the snapshot.
- The cases left are: the start of a stint below 0.5%, a level-up below 0.5%, a held change, a reading the need cannot explain
  while a level is accepted, and an identity check. In each the EXP does wait, and it waits because the level is not read
  **(decided: the request asks that a message that stays says what is missing; the level is what is missing, since with it
  read nothing would wait)**.
- The "EXP gained", rate and "time to level" rows need no change: they use only EXP and percentage
  (`main.py:338-343`).

### The percentage-only bar

- **Not counted, and nothing new is said.** The EXP reader recognises only the number with its percentage
  (`status_bar.py:164-169`). The percentage-only bar (from about level 57, `docs/findings-m0.md` section 6) is never read.
  No EXP and no need are known there, so neither this change nor the level can count it.
- The tracker's line needs the EXP read, so it does not show there, as today.
- **(decided: the bar has never been seen. A line about it could not be told from any other unreadable EXP. The item that
  records it, `2026-12-03-record-the-percentage-only-exp-bar-…`, comes first. The capability's Gaps says so.)**

### The example EXP tracker

`examples/exp_tracker.py` shows `Level ?` when the snapshot has EXP but no level.

### Documents

- **design.md 6.6:** the group can be accepted without a level.
- **design.md 7.2:** the table above, and the paragraph about the `complete` rule, which no longer needs an accepted
  level.
- **design.md 7.4:** the status bar's identity signal and continuity.
- **design.md 8.1 and 8.2:** `level_up` with unknown levels, and `level_unknown`.
- **docs/plugins.md:** the Progression Tracker's row.
- **Capability records** named in Capability changes.

## Acceptance criteria

Unless named otherwise, tests use the `Player` of `tests/test_state.py` (four frames a second, `None` meaning unread)
with `ExpProgress` and `LevelUps` run on its events. Every reading below has the level unread unless a level is named.
Amounts are exact integers.

1. **Counting from the start.** First reading 100,000 at 20.00% (need 500,000). Then 19 readings, each 1,000 more, with the
   percentage EXP ÷ 5,000 to 2 places.
   - The first reading gives one `value_changed` with `first = True` and `level: None`.
   - The snapshot then has `exp` and `exp_percent` and no `level`.
   - `ExpProgress`'s `gained` ends at 19,000, every amount `estimated = False`.
2. **Start below 0.5%.** First reading 1,000 at 0.20% (need 500,000):
   - nothing of the group is in the snapshot;
   - then 2,500 at 0.50%: accepted with `first = True`;
   - then 3,000 at 0.60%: an `exp_progress` of 500.
3. **A level-up with no level known.** Accepted 499,500 at 99.90% (need 500,000). Then, in order:
   - 100 at 0.02%: not accepted, and no event;
   - 2,860 at 0.52% (need 550,000): held, no event;
   - 3,300 at 0.60%: one `level_up` with `old = None` and `new = None`; `exp_progress` events of 3,360 (`estimated = True`)
     then 440. `gained` rises by 3,800.
4. **A death and a misread fall with no level known.** From 100,000 at 20.00%:
   - 50,000 at 10.00% then 50,100 at 10.02%: `exp_progress` events of −50,000 then 100 (the confirming reading, judged
     after the fall is accepted, as `state.py:278-285` does today);
   - in a fresh run, 50,000 at 10.00% once, then 100,500 at 20.10%: no negative `exp_progress`, and an `exp_progress` of
     500.
5. **An unexplained change.** From 100,000 at 20.00%:
   - 300,000 at 20.00% then 301,500 at 20.10% (need 1,500,000 both): one `exp_progress` with `amount = None` and
     `reason = "level_unknown"`, then one of 1,500 (the confirming reading); `gained` rises by 1,500 only;
   - then 303,000 at 20.20%: an `exp_progress` of 1,500;
   - in a fresh run, 300,000 at 20.00% once, then 100,500 at 20.10%: no `exp_progress` with `amount = None`, and an
     `exp_progress` of 500.
6. **A falling need.** From 100,000 at 20.00%, with the name unread from then on, a reading of 50,000 at 20.00% (need
   250,000) starts an identity check (`identity_check_started`), and nothing is accepted from it. (With the name read and
   the same, no identity check starts, as today, `state.py:210-213`.)
7. **Continuity from the need.** With the name unread and the status bar away for more than 10 seconds:
   - it comes back at 100,000 at 20.00%, the same need and EXP as before: the check ends `same_character` after the
     30-second wait;
   - it comes back at 100,000 at 10.00% (need 1,000,000): it ends with a new stint (`character_unknown`).
8. **The first level read.** From 100,000 at 20.00%, every reading keeping the need at 500,000:
   - level 49 with 100,500 at 20.10%, then level 49 with 100,600 at 20.12%: the snapshot's level becomes 49;
     `exp_progress` events of 500 and 100; no `level_up`;
   - in a fresh run, level 48 once, then level 49 in every reading: the snapshot's level is never 48 and ends at 49.
9. **Today's cases unchanged.** Every test in `tests/test_state.py` and `tests/test_helpers.py` that exists before this
   change passes unchanged. Among them are `test_a_level_up_to_a_level_that_cannot_be_read` and
   `test_after_a_gap_the_needed_exp_tells_the_level`.
10. **The tracker's line.** In `tests/test_progression_tracker.py`:
    - the string `EXP not counted: level not read` appears nowhere in `leafpeek/`;
    - the existing tests of the line expect `EXP waits: level not read` where they expected the other wording, and
      otherwise pass unchanged;
    - `test_through_the_real_game_state` with the level never read now shows no line and counts the EXP. With the level read
      in every frame, or in the first only, it is unchanged.
11. **The tracker waits after a level-up.** Through the real game state, as in 10, with no level ever read: from 499,500 at
    99.90%, readings below 0.50% for 6 seconds show `EXP waits: level not read` from 5 seconds on. The level-up is confirmed
    by the second reading at or above 0.50%; from that drawing on the line is gone, and "EXP gained" has risen by the lump.
12. **The example.** A test gives `examples/exp_tracker.py`'s `Tracker.text` a snapshot with `exp` and `exp_percent` and no
    `level`. It returns text starting `Level ?` and raises nothing.
13. **One rule.** The relation of the Design table is one function. `LevelAndExp` and `ExpProgress` both call it, and no
    other code compares two needs (checked by reading every division by `exp_percent` in `leafpeek/`: besides that
    function, only `ExpProgress`'s level-up amount and the tracker's time to level).
14. **Documents.** design.md 6.6, 7.2, 7.4, 8.1 and 8.2, docs/plugins.md and the four capability records say what Design
    says. design.md no longer says "It needs an accepted level".
15. **Checks.** `.venv/bin/pytest` passes. `.venv/bin/leafpeek check-rules leafpeek/` exits 0. `tcw validate` reports 0
    errors.
16. **A misread does not stop the count once the level was read** *(added in review round 3)*. Level 49 read three times from
    100,000 at 20.00%, then unread; a misread of 300,000 at 20.00%; then true readings up to 120,200. The gained EXP ends at
    20,200 and the level at 49, for each of:
    - two agreeing misreads;
    - one misread, its picture sent again;
    - the same, with the level read again from reading 100;
    - the same, with the name never read.
17. **A level-up while the game was hidden** *(added in review round 3)*. Level 49 at 100,000 at 20.00%, the game hidden, then
    120,000 and up at a need of 550,000 with the level unread, then level 50 read twice: one `level_up` from 49 to 50, and an
    `exp_progress` with the amount as an estimate.

## Risks

- **Levels 1 to 9.** Each level there may need more than 1.35 times the one before **(assumption: from the original
  game's table, not checked; no recording shows it, and meowdb may not be fetched)**. A level-up there is then
  "unexplained": not counted, and counting goes on after it. The capability's Gaps says so. The levels-1-to-9 item, once
  it reads the level, makes both levels known, and the levels decide.
- **Another character at the same level.** With neither name nor level read, a switch to a character whose level has the
  same need, with EXP at or above, looks like the same one. This is true today with the level read. Accepted.
- **A level-up taken as "unexplained".** If a level ever needs less than 1.03 times the one before, its level-up is not
  counted. The figures in design 11 (977,471 at level 56, 5,684,790 at 89) average about 1.055 a level. Accepted.
- **Deaths at very low percentages.** A death that takes the EXP below 0.5% is seen only when it is back above. The death
  helper then announces `died` from HP 0 with `exp_lost = None`. The fall is told by `death_updated` only if the net
  change is still a loss (design 8.3). Accepted: rare, and the EXP total stays right.
- **A wrong value with no level, while the level is never read and the name is read** (review rounds 1 and 3). It stops the
  count until the level is read twice.
  - Two agreeing misreads are enough, or one whose picture the browser share sends again.
  - One misread is enough as the stint's first reading; the count then stays at 0.
  - Accepted: only a stint whose level was never accepted is affected, and before this item nothing was counted there.
- **A level-up across a gap with more EXP than before** is "unexplained" when the level is not read on both sides.
  - With no level accepted, it is accepted with no amount, and counting goes on.
  - With the old level accepted, the EXP waits until the new level is read. The level-up is then counted as an estimate.
  - **Worse than before this item:** if the new level is never read, the EXP waits until the next level-up, and the hidden one is
    not counted. Before, the needs alone told it at the second reading. This is the price of not taking a percentage misread
    for a level-up (review round 1, finding 1), which before this item counted EXP that was never gained. Found in implement
    round 4. Accepted in review round 4.
- **A false level-up from two misreads of both numbers** (review round 4). When the EXP and the percentage are both misread so that the
  EXP falls and the need rises by 3% to 35%, twice in agreement, a level-up is counted that never happened, and the count stops.
  With the level read before, main does the same. With the level never read, main counts nothing. Accepted here, and filed as
  `2026-12-18-a-level-worked-out-from-the-exp-is-given-up-when-the-level-read-afterwards-contradicts-it-so-a-false-level`.
- **One EXP misread too low, with the name never read and the level unread** (review round 3). It starts an identity check, and
  the status bar's values stand still for 30 seconds, where before this item it was 0.25 seconds. No EXP is lost. Accepted.
- **A level that reads in exactly every fourth picture, in a stint that starts with it unread** (review round 3). The first
  level read waits for a second one, and the three readings between throw it away each time, so no EXP after the first reading is
  accepted. With the level readable at random, the longest wait measured was 2.5 seconds (9.75 before this item). Accepted.
- **A read level with a percentage below 0.5%** (review round 2). `complete` compares the needs with
  `compare_needs`'s wide allowance there, as on main, not with `relation`'s 0.5% rule. A reading with the level and name
  unread can then be taken as the same level: from level 50 at 50 EXP (0.01%), a reading of 1,000 at 10.00% is accepted
  and 950 EXP counted. Main does the same; not changed by this item, and filed as an item of its own.
- **`level_up` with `None`.** A program that does arithmetic on `old` and `new` now meets `None`. Only built-ins use
  `level_up` today (`diagnostics.py:36`, the Debugger's event list). design.md 8.1 says so.
- **Items open at the same time.**
  - The message item (`2026-12-14-progression-tracker-says-why-…`, at qa) added the wording this item removes. Its QA
    scenario 1 would then show EXP counted instead of the line. Its qa should be finished before this item is
    implemented, or its scenario read against this change.
  - The digit 9 item, at plan, changes `status_bar.py` too (the level reader). The combined change of the two should be
    reviewed together.
  - The overlay and web page redesigns (2026-12-15) show the level in mockups. They must allow for an unknown level.
