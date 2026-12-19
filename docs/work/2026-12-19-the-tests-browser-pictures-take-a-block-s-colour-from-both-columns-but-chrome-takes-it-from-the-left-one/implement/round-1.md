# Implement, round 1

Branch `chrome-colours`, worktree `.claude/worktrees/chrome-colours`. Code in commit f5d303c1, on top of main at d2ee1825. Merging is left to whoever moves the item on.

## What was done

1. **One helper.** `tests/chrome_like.py` has Chrome's colours, optional noise, the four starts and the one `through_browser`. `tests/browser_like.py` is gone. No test needed its averaging.
2. **Real starts.** The blocks always begin at the corner of the picture sent, and the game's pixels are moved against them. The lined-up picture is the same as the old helper's in every pixel, noise included
   (20 random pictures compared), so only the starts that are off could change a result.
3. **Proof that the starts differ.** `test_the_four_starts_are_four_different_pictures` and `test_a_row_off_the_simulated_items_differ_as_much_as_in_chrome_s_own_picture` both fail when the blocks move with
   the pixels, as before, and pass now. The second compares with the owner's share that was a row off: 15 items, within 2 pixels each.
4. **All four starts** for the inventory, shops, covered rows, cooldowns, the hand, learned items and messages. The status bar's EXP texts now have all four at double size.
5. **Comments only outside the tests:** above `items.OFF, SAME, GAP`, and in `tools/measure_tolerant_reading.py`. The tool keeps the average, because the numbers in `docs/findings-browser-pictures.md` were
   measured with it.

## Wrong readings and expected failures

None. No existing check found a wrong name, count, price or amount at any start, so no test is marked as an expected failure. The known 518 read as 513 comes from made lines that no test here has; it belongs to
the item on an 8 read as a 3.

## Numbers for the starts that are off

The lined-up numbers are unchanged. In each row: a row off, a column off, both off.

| Test | Lined up asks | Now asks | Measured |
|---|---|---|---|
| Kept items named under a band, of 700 | 595 | 515, 511, 464 | 529, 525, 478 |
| Counts under a band from row 1, of 300 | 240 | 219, 212, 190 | 225, 218, 196 |
| from row 12 | 240 | 225, 222, 194 | 231, 228, 200 |
| from row 18 | 240 | 191, 201, 180 | 197, 207, 186 |
| Messages, of 72 | 72 | 57, 50, 49 | 60, 53, 52 |
| Faded numbers on dark ground, of 40 | 20 | 14, 14, 8 | 16, 16, 10 |
| on grey ground | 20 | 20, 18, 17 | 22, 20, 19 |
| on noisy ground | 20 | 20, 20, 12 | 22, 22, 14 |
| Yellow amounts over pale sky, of 9 | 9 | 2, 0, 0 | 3, 0, 0 |
| Lines of another kind told as unread, of 6 | 6 | 6, 6, 2 | 6, 6, 3 |

**Single readings that may now be missing at a start that is off,** never wrong:

- Pumpkin Pie in the whole inventory, both off.
- The player's own selected shop row, at all three.
- A learned item of random colours, with and without a band, at all three. So the test that its count is not read short under the hand shows nothing at those starts; the same check on shipped items does.
- The scroll's name in 10 of 30 places of the hand with the mouse picture.
- Two covered shop rows under a grey box are left open and not called covered.

**The other way round:** a row off, the noise gives one pixel its exact colour, so the chosen tab is read without the reader being told of a browser. It is the right tab, and the test allows it.

## What the plan or spec got wrong

- **The lost job was not a fault of LeafPeek.** I had reported that a column off the job is called covered. The test did not tell the reader that the picture comes from a browser, as the engine does. Told so, the
  reader gives the job in all 20 made pictures, with noise 0, 1 and 2. The test now tells it, and the spec is corrected. No item is needed.
- The comment above `items.SAME` said at most 13 pixels. A thin dagger differs in 20 also when lined up.
- `test_shop_selected_row` uses the helper through another test file and was missing from the spec's list.

## Tests

- The 18 files that use a helper, before: 1,292 passed, 3 skipped, 742 s.
- After, with 5 more files that import from a changed test: 2,073 passed, 3 skipped, 904 s. The 3 need the owner's 240 pictures from Windows.
- Cases at the starts that are off take 161 s of it, some of which existed before. The 5 added files take 30 s. So the same 18 files take about 2 minutes longer. Other work ran on the computer both times.
- The sweeps over every place of the hand use every third place at the starts that are off. Their lined-up places are unchanged.
- `check-rules leafpeek/` and `tcw validate` pass. The full suite was not run.

## Records and documentation

No capability or taxonomy record changes. None of the documentation entries fires; `docs/compatibility.md` is left to the item on lost names, since no limit changed here. No release note: nothing changes for players.

## Autonomous decisions

- **By the orchestrator:** one helper with Chrome's colours; names lost a row or column off, and an 8 read as a 3, as items of their own; no change under `leafpeek/` but the comment.
- **By me:** the tool keeps its averaging; wider steps for the hand's sweeps at the starts that are off; the end-to-end tests of sharing (`test_engine`, `test_host_process`, `test_browser_share`,
  `test_browser_check`, `test_browser_gains`) stay lined up, since they test the way a picture travels.
- **Not done:** the QA plan is in the spec, not yet posted as a comment.
