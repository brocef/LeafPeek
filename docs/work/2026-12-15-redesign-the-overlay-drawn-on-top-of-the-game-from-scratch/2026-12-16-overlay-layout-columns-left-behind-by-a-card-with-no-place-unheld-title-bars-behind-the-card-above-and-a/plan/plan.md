# Plan

One change to `leafpeek/host/overlay_layout.py`, with tests in `tests/test_overlay_layout.py`. No platform code.

## Step 1: measure first

Run the sweep (`fuzz4.py` with two extra counts: title bars starting past a chat-box column's end below something other
than an area, and those only reaching past it) on `main`, and write a test on a moving clock for each defect. Each must fail
on `main`.

## Step 2: the code

- `place`, the dimmed path: set the column's `widest`; drop the empty columns after it (a shared `drop_empty`, which also
  keeps any column holding a dimmed card) (criterion 1).
- `_hold`: takes whether the natural place went back; the move-at-once rule for a held column before the card above applies
  only when it did not (criterion 2).
- `end_of(column, w)`: the column's top from what was placed before the cards; `_end` removed. `_fit`: a title bar fits
  where its top lies before the end. `place`: a title bar with no place is searched for again with `end_at_band` (no chat
  box allowance), and held by that end (criterion 3).

## Step 3: tests

- New: one test for each of criteria 1 to 3.
- Changed: the column-hold item's folded title bar test, whose area must now reach past the column's end so the title bar
  cannot start below it before the end; the `_fit` call in the wide card test, for `end_of`'s new arguments.
- Each new test is checked to fail with its change taken out.

## Step 4: Documentation Sync

- `docs/design.md` 12.8, "Keep-out areas", and the decision log's line cap entry.
- No capability change (spec).

## Step 5: checks

Sweep again; `leafpeek check-rules leafpeek/`; `tcw validate`; the full suite in the worktree.
