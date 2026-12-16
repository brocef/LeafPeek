# Implement round 1

The code is in `leafpeek/host/overlay_layout.py` (`place`, `_hold`, `_fit`; `_end` removed); the tests in
`tests/test_overlay_layout.py`, on a clock the test moves, with no sleeps. All three defects were real on `main` at
80f07d4e; each new test fails there.

## Each defect

1. **Columns left behind by a card with no place: fixed.** The dimmed card counts in its column's `widest`, and the empty
   columns after it are dropped (`drop_empty`, shared with the placed path; it keeps a column that holds a dimmed card).
   Test: `test_a_column_s_x_does_not_depend_on_a_card_with_no_place_at_all` (drawn at 524 and 424 by turns on `main`, at 424
   now). It fails with either half taken out.
2. **No hold for a title bar behind the card above: fixed.** `_hold` gets `went_back`; the move-at-once rule for a held
   column before the card above applies only when the natural place did not go back. Test:
   `test_a_title_bar_that_went_back_behind_the_card_above_is_held_in_its_column` (266 and 8 by turns on `main`; it now stays
   at 266 and goes to 8 at 4.9 s, 3 s after the first column's room stayed).
3. **Title bars past a chat-box column's end: fixed, with two limits.** `end_of(column, w)` takes the column's top from
   what was placed before the cards, so the cards in a column no longer move its end down. A title bar fits where its top
   lies before the end. A title bar with no place before any column's end is searched for again with no chat box allowance
   (`end_at_band`) and held by that end, before it is drawn dimmed. Test:
   `test_a_title_bar_never_sits_past_a_chat_box_column_s_end_below_the_card_above`.
   - Requiring the whole title bar before the end was tried first: it folded the long plugin's card at 1366 x 768 and 150%
     text size (the Debugger's title bar, at 531.5 reaching 4.5 px past 563, went to the next column and took the long
     card's room), failing three built-in plugin tests. Hence "its top before the end".
   - Without the last resort, the sweep's generator C had 7001 pictures over the band against 4713 on `main`: title bars
     that had stacked over the chat box were drawn dimmed over the band instead. With it, fewer than on `main`.

Each change was taken out one at a time: each new test fails without its own change (the defect 3 test fails without the
column top change, without "its top before the end", and without the last resort).

## Tests changed

- `test_a_title_bar_folded_for_want_of_room_is_held_in_its_column`: its flickering area now reaches past the column's end
  (510 to 570, was 510 to 540), so the title bar cannot start below it before the end; the moves expected are unchanged.
- `test_a_wide_card_never_takes_a_column_too_narrow_for_it_at_the_picture_s_right_edge`: the `_fit` call passes `end_of`
  with its new arguments.

## The sweep

`fuzz4.py` (scratchpad `hold3`) with two counts added: `barpast`, a folded title bar over a chat-box column starting at or
past its end, below something other than an area; `barhang`, one starting before the end and reaching past it. Seeds 0 to
999, 200 pictures each, `main` / this change:

| Generator | moves | overlap | past end | over the band (= dimmed) | A-B-A in 3 s | after 1 s | flips | barpast | barhang |
|---|---|---|---|---|---|---|---|---|---|
| A | 2860 / 2836 | 0 / 0 | 0 / 0 | 161 / 0 | 13 / 13 | 11 / 11 | 0 / 0 | 1074 / 161 | 361 / 664 |
| B | 4209 / 4153 | 0 / 0 | 0 / 0 | 0 / 0 | 33 / 18 | 15 / 10 | 3 / 1 | 2327 / 0 | 2406 / 2833 |
| C | 11625 / 11352 | 0 / 0 | 0 / 0 | 4713 / 1482 | 249 / 194 | 64 / 62 | 31 / 17 | 28000 / 6074 | 22694 / 27802 |

The remaining `barpast` are the last resort (in A, exactly the 161 pictures that were dimmed over the band on `main`).
`barhang` rises because title bars that stacked below the end now take the one place that starts before it.

## Checks

`leafpeek check-rules leafpeek/` exits 0; `tcw validate` passes; the full suite passes in the worktree.
