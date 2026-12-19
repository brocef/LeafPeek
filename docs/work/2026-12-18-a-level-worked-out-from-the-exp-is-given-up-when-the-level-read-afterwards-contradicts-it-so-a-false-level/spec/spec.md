# Spec: a level worked out from the EXP gives way when the level read afterwards contradicts it

## Capability changes

- `state/values`: a change whose values were partly worked out, not read, gives way to two agreeing readings against it.
- `helpers/exp-progress`: the EXP counted for a level-up that gave way is taken back.

## What was checked first

The request's case, run on main (7e35ba36, which has the EXP-without-a-level item) through `GameState` and the `exp_progress`
and `level_ups` helpers:

- With the level read (49, 500,000, 50.00% three times; twice unread, 400,000, 32.00%; then 49, 500,100 and up): a
  `level_up` 49 → 50 and 900,000 EXP counted as an estimate. The level stays 50 and the EXP 400,000 for good: each true
  reading is a lower level, held and thrown back.
- With the level never read: the same, with `level_up` None → None. Each true reading has a need that fell, and is thrown
  back. So that case can be corrected too, by the needs alone (D4).

Who uses the gain:
- `ExpProgress` sends `exp_progress` with the amount and the totals `gained`, `lost`, `net`.
- `LevelUps` sends `level_up`.
- The Progression Tracker adds each `exp_progress` amount to its net, which is what it shows. A negative amount is a corrected
  misread unless a death claims it ("a misread that is corrected later adds nothing").
- The deaths helper takes a negative amount for a death only when HP was not seen above 0 the whole time.

## Decisions

- **D1. The rule is in the state, for any group.** Only the state knows which values of a reading were read and which the
  group's `complete` rule filled in. A held change confirmed while some of its values were filled in (`worked_out`) keeps
  the accepted values before it, in the unit (`before`).
- **D2. The group's own `resolve` rule decides.** Each later reading, from a new picture, is first put to
  `resolve(before, accepted, reading)`, as if the worked-out change were still held:
  - "back": the reading waits as `undoing`. A second reading for which `resolve(before, undoing, second)` is "confirm" (the
    two agree, by the group's own rule for a change from the earlier values) replaces the accepted values with the second,
    in a `value_changed`. Otherwise the second waits in its place.
  - Anything else: the waiting reading is dropped, and the reading is judged as usual. When every value of it was read, the
    doubt ends and the change holds as one that was read.
  - No extension's interface changes, and `LevelAndExp` is unchanged. With the level read twice on both sides, today's rule
    holds: levels never go down.
- **D3. The gain is taken back without a change to what plugins are sent.** `ExpProgress` remembers the values before the
  last level-up it counted and what it has counted since. A change to a lower level, or to a need that fell, that is the same
  level as those values gets the amount `new EXP − EXP before − counted since`, as an estimate. It is negative and counts
  among `lost`, as a corrected misread does. The tracker's total is then the true gain. The deaths helper takes it for a
  misread while HP was seen.
- **D4. Never read in the stint.** The same rule corrects it: `resolve` with no levels says "back" for a reading of the
  earlier need, and two such readings agree. With the name not read either, a need that fell starts an identity check
  (7.4), and that decides instead, as today.
- **D5. Not taken back: the `level_up` event.** Withdrawing one needs a new event or a new field, which changes what
  plugins are sent. That part is not built (the orchestrator's instruction); the choices are in the implement round.
- **D6. Pictures sent again** neither start nor confirm the change back (the repeated-picture item).

## Criteria

1. The request's case, with the level read and with it never read: after the true readings agree twice, the level and EXP
   are the true ones, and the EXP counted in all is only what was truly gained.
2. One true reading is not enough.
3. A worked-out level read afterwards (the new level read) keeps today's rule: a lower level read later never replaces it.
4. The take-back is no death.
5. Through the Progression Tracker, the session's EXP is the true gain and nothing is lost.
6. One misread whose picture is sent again gives no level-up.
7. The tests of criteria 1 and 5 fail on main.

## QA plan

1. (By use.) Play with the Progression Tracker at a level whose digits LeafPeek reads. The EXP and level counts stay right,
   and level-ups are counted as before.
2. (By use.) At a level with a digit not learned yet, or with the mouse pointer on the level, through a level-up. The level-up
   is counted once, with its EXP, and the count goes on after it.
3. If a false level-up is ever seen (a jump of a whole level's EXP), the next true readings take it back within a second or
   two, and the total falls back to the true gain.
