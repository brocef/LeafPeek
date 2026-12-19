# Spec: the EXP need check just after a level-up

## Capability changes

None. The same values and events are given. Fewer readings of another level or character are counted by mistake.

## Problem

A level's **need** is the EXP it needs, worked out as EXP × 100 ÷ percentage.

- `compare_needs` (`leafpeek/builtin/exp_need.py:49-58`) calls two needs the same when their ratio is within
  `0.005 + 0.01 / old percentage + 0.01 / new percentage` of 1. At an old percentage of 0.01% that allows any ratio from 0 to 2.
- `LevelAndExp.complete` (`leafpeek/builtin/status_bar.py:297-304`) uses it when the accepted level was read, its percentage is
  below 0.5%, and the new reading has no level. The reading then gets the accepted level, and its EXP is counted.
- One line earlier (`status_bar.py:296`), an accepted percentage of 0.00% passes **every** reading, with no comparison at all.
  The request does not name this case. It is the same fault: level 46 at 2 EXP / 0.00%, then 1,000 / 10.00%, counts 998 EXP.

## Part 1: does the game round the percentage, or cut it off?

**It rounds to the nearest hundredth, but never shows more than 99.99%.** The recordings decide it.

### Method

- All 7,411 pictures in the data folder were read once (86 recordings and 383 single pictures). 6,556 show the status bar at a
  size LeafPeek reads, and the EXP was read in 6,140 of them.
- They give 562 distinct triples of level, EXP and percentage, for two characters and 11 levels.
- For each level, each triple limits the need to a range. A rule can be right only if the ranges of every level share a whole
  number.

### Result

| Level | Distinct triples | Cut off | Rounded | Rounded, at most 99.99% |
|---|---|---|---|---|
| 22 | 2 | 28,977–28,979 | 28,979–28,981 | 28,979–28,981 |
| 40 | 6 | 294,087–294,136 | 294,193–294,248 | 294,193–294,248 |
| 41 | 377 | **none** | 324,240 | 324,240 |
| 42 | 52 | **none** | 356,916 | 356,912–356,916 |
| 43 | 44 | **none** | **none** | 391,160 |
| 44 | 41 | **none** | 428,281–428,282 | 428,278–428,282 |
| 45 | 23 | **none** | 468,448–468,458 | 468,448–468,458 |
| 46 | 9 | **none** | 510,418–510,451 | 510,418–510,451 |
| 47 | 1 | 555,336–555,631 | 555,484–555,779 | 555,484–555,779 |
| 48 | 4 | 604,361–604,381 | 604,401–604,417 | 604,401–604,417 |
| 49 | 3 | 655,145–655,163 | 655,185–655,205 | 655,185–655,205 |

- **Cut off** fails at levels 41 to 46: by 2 EXP at level 41, and clearly at the others. At level 42, 18 EXP is shown as 0.01%. Cut off, the level would need
  at most 180,000, but the same level also shows 356,898 EXP.
- **Plain rounding** fails only at level 43. 390,945 at 99.95% allows at most 391,160, and 391,159 at 99.99% asks for at least
  391,179. Both texts were checked by eye in the pictures and are read correctly.
- **The limit of 99.99%** explains it: 391,159 of 391,160 is 99.9997%, which would round to 100.00%. The game shows 99.99%.
- **Always rounding up** fails at levels 41 to 46 too.

A second source agrees. The reference project's table, already in the data folder, has one need per level. With this rule it gives
the shown percentage of all 562 triples. Nothing was fetched for this.

### What it rests on

All recordings were made on a Mac; 25 of the triples come from pictures sent by a browser. No recording from Windows is in the
folder. The game draws the percentage itself, so the same rule is assumed there. No collection task is needed.

## Goals

1. A reading without a level is not given the accepted level when no need fits both readings' percentages as shown.
2. The same holds at an accepted percentage of 0.00%, when its EXP is not 0.
3. No true gain or level-up is lost or comes later.

## Non-goals

- **Refusing every wrong level.** At 0.01% the true need can be anything from two thirds of the computed one to twice it, so a
  level close by still passes. Only a table of needs could tell them apart, and design section 11 keeps that for later.
- **An accepted EXP of 0.** It says nothing about the need, so any reading still passes, as today.
- **The table check** of design section 6.6, and the percentage-only bar.
- **The pair check at 0.5% and above** keeps its flat 0.5% margin.

## Design

### Compare ranges

Each reading gives a range of needs instead of one number:

- lowest: EXP × 100 ÷ (percentage + 0.005)
- highest: EXP × 100 ÷ (percentage − 0.005), or no limit at 0.00%

Two readings can be of the same level when their ranges, each widened by the flat 0.5% that is there today, meet:
`new lowest ≤ old highest × 1.005` and `old lowest ≤ new highest × 1.005`.

One function in `exp_need.py`, `may_be_same`, says so. It replaces the line with the allowance in `compare_needs`. The order of the
answers and the rules for the next level, a need that fell and an unexplained one stay.

### Why keep the 0.5%

Ranges alone, without it, were measured too. They refuse hardly more wrong readings (see below), and they cost something: one EXP
misread 0.3% too low, with the name and level not read, becomes a need that fell. That starts an identity check, and 450 true EXP
were not counted in the try. The margin also covers the 99.99% limit, which then needs no rule of its own.

### Callers

- **`complete`**: while the accepted level was read and its percentage is below 0.5%, 0.00% included, the reading keeps the level
  if `may_be_same`, and waits otherwise. An accepted EXP of 0 keeps the level without a comparison, as today.
- **Its "next level" answer there goes.** It can never be given: the new percentage is at least 0.5% and the old one below it, so
  a new EXP below the old one always means a lower need.
- **`compare_needs` becomes part of `relation`**, its only caller left.
- **`relation`, `_needs_agree`, `resolve`, `identity_signal`, `continuity`**, and `helpers/exp.py` and `helpers/deaths.py`: no
  change in their code. They compare needs only at 0.5% and above, where the part for the last digit becomes half of today's. That
  is the true size of the rounding.
- **`_resolve_by_level`** compares levels only. No change.

### Measured before building (the rule put in place in memory only)

**Wrong credit**

| Case | Today | Proposed | Ranges alone |
|---|---|---|---|
| The request's example, with a second reading at 1,010 / 10.10% | 960 EXP | 0 | 0 |
| Level 46 at 2 / 0.00%, then the same two readings | 1,008 EXP | 0 | 0 |
| Level 46 at 0 / 0.00%, then the same two readings (a non-goal) | 1,010 EXP | 1,010 | 1,010 |
| Made-up changes between levels 10 and 56, old percentage below 0.5%: passed, of 283,930 | 9,545 | 3,410 | 3,321 |
| — of them 3 or more levels apart, of 259,538 | 6,108 | 1,743 | 1,733 |
| Through the whole state, old percentage below 0.1%: credited, of 4,000 | 643 | 224 | 218 |
| Recorded readings of two different levels: passed, of 37,288 | 21,112 | 11,197 | 10,376 |

What still passes is nearly all at 0.00% and 0.01%, or one or two levels away.

**Nothing lost**

- All 86 recordings, through the real state and helpers, with the level as read, never read, read only in the first picture or the
  first 3 pictures of each level, and read in 1 picture of 4: every event is the same as today, at the same time.
- Only two of them go from below 0.5% to above it at one level (level 45 from 0.49% to 0.51%, level 46 from 0.02% to 1.50%), so
  there are two more checks:
  - Every pair of recorded readings of one level, the second without its level: all 73,431 keep the level, 1,673 of them from below
    0.5%.
  - 2,000 made-up runs of play over level-ups, with the percentage shown by the rule of part 1: every event is the same as today.

## Acceptance criteria

1. Level 50 accepted at 50 / 0.01%, then 1,000 / 10.00% and 1,010 / 10.10% with the level and name not read: no `exp_progress`,
   and the accepted EXP stays 50. Today: 960 EXP.
2. The same with level 46 at 2 / 0.00%: nothing is counted. Today: 1,008 EXP.
3. Level 42 accepted at 18 / 0.01%, then 1,900 / 0.53% and 2,000 / 0.56% without the level: 1,982 EXP is counted, as today.
4. Level 46 accepted at 0 / 0.00%, then 1,000 / 10.00% without the level: the level is kept, as today.
5. After criterion 1's readings, level 50 read again at 60 / 0.01% counts 10 EXP.
6. 390,945 / 99.95% and 391,159 / 99.99% are the same level for `relation`, with no level read.
7. No existing test is changed, except for names that move inside `exp_need.py`.
8. Replaying all recordings in the five ways above gives the same events before and after the change.
9. Design section 7.2 says how the game rounds, that 99.99% is its highest, and how the ranges are compared. Its text about the "wide
   allowance" is replaced.

## Risks

- **A wrong accepted value just after a level-up.** If the accepted EXP itself was misread there, true readings without a level now
  wait until the level is read again. Today nearly any of them would pass. This is already the rule at 0.5% and above.
- **Another rounding on Windows.** If the percentage were cut off there, the true need at 0.01% could be as low as half the computed
  one, below the range's two thirds. A true reading could then wait until the level is read. No recording shows it.

## QA plan

To be posted as the item's comment by the orchestrator. No product change to try. QA confirms that EXP is still counted right after
a level-up while the mouse pointer covers the level.
