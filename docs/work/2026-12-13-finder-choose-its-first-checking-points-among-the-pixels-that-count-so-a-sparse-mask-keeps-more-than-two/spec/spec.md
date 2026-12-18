# Spec: the Finder's first checking points, measured and left as they are

Line numbers are of main at 44868084.

## Decision

Not built. The change is correct, but the program has one Finder it would touch, and that one has next to nothing to gain.

## Capability changes

None.

## Problem

`Finder.__init__` (`leafpeek/engine/find.py:34`) picks the pixels it compares first from the whole picture, then drops those its mask
does not count. With few counted pixels, few checking points are left, and more places get a full comparison in a Python loop.

The request came from a search with a 16 x 224 picture that kept two points. That search no longer uses a Finder.

## Every Finder in the program

| Finder | Pixels that count | Points now | Points taken from the counted pixels |
|---|---|---|---|
| A description's dot (`descriptions.py:84`), the only one with a mask | 13 of 25 | 4 | 5 |
| NPC shop's coin | all 272 | 9 | 9 |
| Player shop's coin | all 252 | 9 | 9 |
| Minimap's WORLD button | all 340 | 7 | 7 |

The inventory's title is a fifth Finder, also without a mask, so nothing changes for it either.

## What the change would do

Measured on all 7,028 recorded frames, each searched whole for the dot. These are counts, not times, so other programs running at
the same time do not affect them.

| | Now | From the counted pixels |
|---|---|---|
| Frames with different places found | - | 0 |
| Places left after the first two points, mean (most) | 32.0 (81) | 32.0 (81) |
| Full comparisons, all frames | 1,940 | 824 |
| Full comparisons, mean per frame (most) | 0.28 (10) | 0.12 (2) |

- It saves about one full comparison of a 5 x 5 picture in six frames, and adds a fifth check to every search.
- The work that decides the time is the same: two comparisons over the whole frame, and then about 32 places.

## Timing

Open. Other test runs were going on this Mac each time it was looked at, so no time was measured. The decision rests on the counts.

## When to take it up again

When a Finder with a sparse mask is added, or the dot's search shows up in a measurement of where the time goes. The change is then
two lines: take the rarest colours and the five spread pixels from `np.flatnonzero(only)`.

## Goals

1. Say how many checking points each masked Finder has, before and after.
2. Say whether the change is worth making.

## Non-goals

- A faster full comparison, or a search of another kind.

## Design

None: no code changes.

## Acceptance criteria

1. The table above lists every Finder the program makes.
2. `leafpeek/engine/find.py` is the same as on main.

## Risks

- A later sparse mask could meet the same slowness. The section above says what to do then.

## QA plan (for the orchestrator to post)

No product changes. Nothing to test: no code changed.
