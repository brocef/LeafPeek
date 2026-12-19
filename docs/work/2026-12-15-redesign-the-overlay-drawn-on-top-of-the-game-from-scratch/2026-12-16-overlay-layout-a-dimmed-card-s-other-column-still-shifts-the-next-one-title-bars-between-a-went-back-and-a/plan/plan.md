# Plan

The code is `leafpeek/host/overlay_layout.py`, the tests `tests/test_overlay_layout.py`. No platform code. Each of steps 1 to 3
writes its test first, sees it fail on the code as it is, then makes the change; the two test files named in step 4 pass after each.

## Step 1: a dimmed card's height (criterion 3)

- Tests: an unfolded card with no room whose height goes back and forth keeps its height and the y of the title bar below; a
  held height that would newly meet an area ends 8 u above it; a card pushed up from the picture's bottom keeps its height.
- `place`, the dimmed branch: compare what the held rectangle meets with what the rectangle at the height now meets, and cut
  only when there is something new.

## Step 2: a dimmed card in its held column (criterion 1)

- Test: a card whose place in the second column comes and goes, and the card after it, keep their x after the first move.
- `_held_column(...)`, new: the column the record holds, made again by `next_x` if need be, or None where the card does not
  fit inside the picture there. `_hold` uses the same function for an earlier column it makes again.
- `place`, the dimmed branch: use that column, else the column of the card before, recording it; the cards after go on from it.

## Step 3: a title bar past its column's end (criterion 2)

- Tests: the place before the end in an earlier column, and in a later one; and a title bar no longer past the end moves on
  at once.
- `Layout._past_end`: the names of the cards whose title bar was placed past its column's end on the last picture.
- `place`: for such a title bar, pass `end_at_band` to `_hold`, and the ordinary end beside it; note the new state after it.
- `_hold`: for such a title bar, a later column waits like an earlier one, while its place is still past the ordinary end.

## Step 4: checks (criteria 4 to 6)

- Each change taken out alone in a scratch copy: its own tests fail.
- `pytest tests/test_overlay_layout.py tests/test_overlay.py tests/test_mac_overlay.py tests/test_win_overlay_logic.py
  tests/test_market_scroll_overlay.py`; `check-rules`; `tcw validate`.
- The sweep, A to D, seeds 0 to 999, in one process, and the check that only scenes with a fault's condition differ.
- The results go in `implement/round-1.md`. The orchestrator runs the full suite.

## Documentation Sync

- `docs/design.md` [Design-Decision]: 12.8, "Keep-out areas", and the review history's line on the item after the column hold.
- `docs/release-notes/upcoming/<item folder>.md` [User-Visible]: cards that find no room no longer jump.
- No other entry fires: no command, interface, setting, system or table changes. No capability changes.

## Verification

Nothing here needs the game. Where a dimmed card is drawn is for the owner to judge at qa, with the parent layout item.
