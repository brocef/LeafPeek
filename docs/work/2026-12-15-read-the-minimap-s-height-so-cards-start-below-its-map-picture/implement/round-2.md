# Implement round 2

Branch `minimap-height`, worktree `.claude/worktrees/minimap-height`. Answers `review/round-1.md`, its four points and nothing else.

## What was done

1. **The pointer on the buttons.**
   - Seen first: with the hand's `pointing` form at 81 places on "+", the state was hidden at 19 and no edge was given. The WORLD button was
     covered at 14, and the other 48 were right.
   - Now, with no state, the whole border and one whole corner of either drawing decide (`_bottom` in `leafpeek/builtin/minimap.py`). A changed
     pixel in either still gives no edge.
   - With all 9 forms of the hand, on four pieces and both buttons (5,832 places), every place where the WORLD button is found gives the right edge.
2. **Closing by "-" with the pointer on it.**
   - Before, the old edge stayed until the pointer left, so the card stayed low. It covered nothing.
   - The bar can be told as surely: its right border and lower right corner are 10 rows that were exactly the same in all 197 bars of the own
     capture and all 16 from a browser. So the edge of 20 is now given, and the card goes up after 3 seconds.
3. **A minimap moved down and back** (`MinimapPicture`): the held edges are dropped when the top of the minimap's area moves by more than 2
   interface pixels. The left does not count, since it can change with the map where a minimap is wider than 560. Followed from the reader to the
   layout, the card is back at 238 on the first picture.
4. **Text size 250%**: said in the spec's section 6, with the reviewer's counts, which were not measured again.
5. **`README.md`**: the last value accepted stays while the edge is not certain. The capability `reading/more-panels` said the same wrong thing
   and is corrected too.

`docs/design.md` and the spec's sections 1 and 7 say what changed. The release note still holds as it is.

## The run over the recordings

The same sample as round 1: 2,034 pictures, 2,007 read.

- **More edges: 0.** The button was found in 1,490 pictures, and the state was known in every one. The edges by map are the same as in round 1.
- **With the state kept from `_bottom`**, all 1,490 gave the same edge as with it. So every one fits its map.
- The corner of another state than the minimap's own fitted in none.
- No recording in the sample shows the pointer hiding the state, so point 1 rests on the hand pasted over the pieces.

## Time added

18 to 21 microseconds a picture in the own capture and 58 in a browser's, as in round 1.

## Tests

- With `-n 2`, `test_minimap*.py`, `test_overlay_layout.py`, `test_host.py`, `test_reading_privacy.py`, `test_version.py` and
  `test_web_library.py`: 682 passed, 1 skipped, 0 failed.
- Their timing tests in one process: 3 passed, 2 skipped, 0 failed.
- `check-rules` and `tcw validate`: no findings.
- 17 new cases were seen failing before the code. The 3 for a change of map, which is not a move, held before it too. They were seen failing
  with the 2 pixels taken out, and with the left counted.
- Nothing changed under `leafpeek/platform/`, `leafpeek/look/` or `web/`, and no dependency. The full suite was not run.

## What the plan or spec got wrong

- The spec took the state as always known when the button is found. The player's own click on the button hides it.
- The spec said nothing of edges held from another place in the picture.

## What is left

- **The hand over the WORLD button.** No minimap is found then, as before, so a card can lie on a minimap just opened until the pointer moves.
  This was so at 14 of the 81 places on "+" with the `pointing` form, and at 315 of 729 with all 9 forms.
- **A minimap moved sideways** within the reader's area keeps its held width for 60 seconds. This moves at most a second column.
