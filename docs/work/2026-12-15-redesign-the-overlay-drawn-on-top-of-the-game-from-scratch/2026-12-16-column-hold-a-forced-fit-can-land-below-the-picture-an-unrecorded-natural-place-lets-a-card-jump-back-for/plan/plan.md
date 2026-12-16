# Plan: the column hold, four defects

One change to `leafpeek/host/overlay_layout.py`, with tests in `tests/test_overlay_layout.py`. No platform code.

## Step 1: measure first

Run the sweep (`fuzz4.py`, built from the line cap reviews' `lcr/fuzz.py` and `lcr2/oscx.py`, plus a third generator with
more and taller cards, so that cards fold for want of room) on `main`, and write a test on a moving clock for each defect.
Note which tests pass on `main` (defect 2).

## Step 2: the code

- `_fit`: return None once the search's y reaches the picture's bottom (criterion 1).
- `place`: after a card is placed in column k, drop the trailing columns after k that hold no card (criterion 3).
- `place`: decide folding for room from the open search (`natural is not None`); make the folded search when it folds; call
  `_hold` once, on the place of the card as drawn (criterion 4).
- `place`: cut a held height that meets something below back to 8 u above it, not below the height now (criterion 5).

## Step 3: tests

- New: one test for each of criteria 1 to 4.
- Changed: criterion 4 of the line cap item (drawn 180, then 170 at 4 s); the held open height test (272); the built-in
  plugins test at 1366 x 768 and text size 1.5 (the long card opens at 7 s; back to 4 s in implement round 2).
- Each new test is checked to fail with its change taken out, and on `main`.

## Step 4: Documentation Sync

- `docs/design.md` 12.8, "Keep-out areas": the column hold covers a title bar folded for want of room; a held size is cut
  back to 8 u above what lies below, as at the column's end. The decision log's line cap entry gets this item's bullets.
- No capability change (spec).

## Step 5: checks

Sweep again; `leafpeek check-rules leafpeek/`; `tcw validate`; the full suite in the worktree.
