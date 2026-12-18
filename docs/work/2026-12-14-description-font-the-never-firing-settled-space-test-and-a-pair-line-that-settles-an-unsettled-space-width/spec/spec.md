# Spec: the never-firing settled-space test, and a pair line that settles a guessed space width

Written on Windows, on branch `description-font-spacing` from main (e4681af0). Both faults are still on main.

## Capability changes

None. Nothing that description-font writes or reads changes.

## Decisions

- **D1. The settled-space check in `_changed` stays, with a comment saying it cannot fire.** The pair pass takes every line
  that the single-letter pass took, so it sees every gap that pass saw. More gaps only leave fewer space widths. So a width
  that a word gap settled is either kept, or the pair pass finds no width and stops with a `Clash`, which sets its lines aside.
  The check guards that assumption, at no cost, should `learn` ever call `_changed` otherwise. Deleting it would leave nothing
  in place if that changes.
- **D2. Correct the wording, rather than allow such a line.** When word gaps were seen but did not settle the width, every
  width they allow moves the sides they link. So a pair line that settles another width changes a linked group, and
  `_changed` sets it aside, although it only contradicts the width chosen. The `learn` docstring now says this. Allowing such
  a line would mean telling a group moved by the width apart from one a gap moved, and re-deriving the in-word distances that
  came from the guessed width. That is a new rule in the solver, for a case none of the committed or kept pictures shows: a dry
  run of `--letters bold14` and `--letters bold12` on Windows sets no line aside for it. A line set aside is named in the run's
  output with its reason, so the owner can see one if it happens. The touching-letters spec's goal 2 says the same as the old
  docstring; it is a completed item's record and stays as written. This item's spec is the correction.

## Criteria

1. `_changed`'s settled-space check has a comment saying why it cannot fire and why it stays.
2. `learn`'s docstring says that a space's width is settled by a pair line only when no word gap was seen before.
3. `tests/test_description_font.py` passes unchanged.
