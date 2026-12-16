# Implement round 2: a test assertion that can fail

Answers `review/round-1.md` (rejected, judging implement round 1), its one finding. Same branch and worktree as round 1:
`worktree-agent-a73b1051471cf79df` in `.claude/worktrees/agent-a73b1051471cf79df`. Only the test changed; no code did.

## What was done

1. In `tests/test_overlay_layout.py`,
   `test_at_the_bottom_a_card_that_loses_lines_still_shows_a_full_window_to_its_last_line` now counts the rows the window
   shows at the bottom of the 40-row card (`before`) before the plugin drops to 35 rows. It then checks that the window
   after the drop still shows `before` rows ending at "row 34". The old check compared one drawing with itself, so it
   could never fail.
2. It also checks `before < 35`, so the test cannot pass trivially by showing the whole card.
3. Showed that the new check fails when the behaviour breaks:
   - With the layout's clamp in `leafpeek/host/overlay_layout.py` (`first = min(max(at, 0), most)`) changed to
     `first = max(at, 0)`, the test fails with `28 == 33`: the window shows only rows 07 to 34. The old assertion passed
     in that case.
   - With `_scroll_by`'s `min(held, most)` in `leafpeek/host/screen.py` removed, the test fails on its Up check
     (`'row 02' == 'row 01'`).
   - Both changes were put back (`git checkout` of each file); the test passes again.

## Test result, run just now

- `tests/test_overlay_layout.py tests/test_overlay.py`: 133 passed, 3 skipped.
- Full suite in the worktree: 4158 passed, 112 skipped.
- `leafpeek check-rules leafpeek/`: exit 0. `tcw validate`: 0 errors, 0 warnings.

## What the plan or spec got wrong

- The review expected the window to hold 14 rows. That number comes from the layout-level `scrolled` helper. The screen
  in this test (status bar at 737) holds 33 rows. The test therefore measures the count, not a fixed number. Nothing in
  the plan or spec was wrong for this round.

## Records changed

None. No documentation entry fires for a change to a test.
