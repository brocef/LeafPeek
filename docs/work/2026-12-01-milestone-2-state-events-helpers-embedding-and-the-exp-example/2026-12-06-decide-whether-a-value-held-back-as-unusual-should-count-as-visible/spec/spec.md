# Spec: a value held back as unusual counts as visible

## Capability changes

None. Nothing changes for a player or a plugin author.

## Problem

- `GameState.snapshot` marks a value visible when it was read in the last picture (`leafpeek/engine/state.py:140` and `:162`). A
  reading held back as unusual (`:303`) is therefore visible while the value shown is the old one.
- The request asks whether that is right, and for a test. No test asks `GameState` for it.

## Goals

- The decision is written down with its source, and a test holds it.

## Non-goals

- Any change of behaviour. A program that takes `visible` for "current" is reported, not repaired, here.

## Design

- **Decided in `docs/design.md` 7.3, "Whether a value is current" (2026-12-18).** `visible` says that the value was read in the last
  picture, so a value read but held back is visible. Whether a value is current is told by `read_at` against `state.picture_time`.
- The opposite case, a level worked out from the EXP and accepted without being visible, already has a test:
  `test_a_level_up_to_a_level_that_cannot_be_read` in `tests/test_state.py`.

## Acceptance criteria

1. For a higher level, and for an EXP that falls, a test finds every held value visible with its old value and old `read_at`.
2. The same test finds the new values and the confirming picture's time once a second reading confirms the change.
3. The test fails when held values are made not visible, when a held reading moves `read_at`, and when accepting does not move it.
4. `docs/plugins.md` and the comments in `leafpeek/engine/state.py` and `leafpeek/plugin.py` do not contradict design 7.3.
5. The implement round says, for each program part that reads `.visible`, whether it goes wrong because of this.

## Risks

None for players: only a test is added.
