# Implement round 1

Branch `overlay-tables`, worktree `.claude/worktrees/overlay-tables`, commit 4d884da3. No earlier rejection to answer. The item has no spec or
plan; the rule was settled here. The same commit repairs "a button in a table row without an id has its text cut".

## What was wrong

Both reports are true, reproduced on parts read through `read_part`.

- **Too wide.** Columns kept their full width, whatever the card's. A column that started past the card's edge had no room at all, and
  `cut` gives "…" even for no room, so its title and cells were each drawn as "…" outside. Only the width added by a row's mark was
  ever taken back.
- **Button.** A column's width was counted from the button's text without its sides, so a button that set the width was cut.

## The rule

One rule in `_column_widths` replaces the one for marks:

1. A column is as wide as its widest title or cell, a button counted with its sides.
2. If the columns do not fit the card's widest line, no column may pass one common width, so the widest give up room first.
3. A column with a button keeps it whole until the columns without one are down to "…".
4. Every column keeps room for its "…", the first also for the row's mark.

**Twelve columns** of words fit: each shows about one letter and "…", and short numbers stay whole. With twelve columns of buttons no
column can give up room, so every button is cut alike. Such a button may be narrower than the 20 pixels wanted for a click, so that it
does not lie over the next one.

A row with an `id` is still one button, and a button in its cells is plain text, counted without sides.

## How it was shown

- **Failing first.** 37 test cases failed before the change. The test for a row with an `id` passed from the start, as it guards main's
  drawing; it failed once the rule for such rows was taken out on purpose.
- **Compared with main** on 20,000 made-up tables (half with toned rows; 1 to 12 columns; text sizes 0.6 to 2.5; the Mac's text measure and an
  even one):

| Tables | Count | Drawn differently |
|---|---|---|
| Fit, no fault on main | 7,695 | 0 |
| Fit only by cutting for the marks, no fault on main | 30 | 0 |
| A button cut on main | 1,985 | 1,985 |
| Columns wider than the card | 10,290 | 10,290 |

In 1,888 of the 10,290 the comparison found no text outside the card on main (it allows 3 pixels). They change too, because the widest
columns now share the loss instead of the last ones taking it all.

## Tests

- The test files that name `overlay_layout` or `ui_parts`, `-n 2`: 886 passed, 1 skipped, 0 failed.
- Their timing tests in one process: 7 passed, 2 skipped (they need Windows), 0 failed.
- `check-rules leafpeek/`: exit 0. `tcw validate`: 0 errors, 4 warnings (the two items have no spec and no plan).

The full suite was not run. The Windows canvas was tested only on the made-up GDI, as this is a Mac.

## What the request got wrong

Nothing. It names only "…" outside the card; the columns' whole content was lost with it, titles included.

## Records and documents

- No capability or taxonomy record changes.
- `docs/plugins.md`, "Table rows": what a table too wide for its card shows. A release note for each item. No other entry fires.

## Seen, not changed

- **Buttons in neighbouring rows overlap by 4 pixels** at text size 1. A table row without an `id` is 16 pixels high, but its button is
  drawn 20 high (`_table`, `height`); at text size 0.6 the row is 9.6 high. On main too. It needs an item of its own.
- **A `row` part with several pieces wider than the card** also goes through `cut` with no room left (`_draw_pieces`), so it may draw
  "…" outside in the same way. Read in the code, not reproduced.
