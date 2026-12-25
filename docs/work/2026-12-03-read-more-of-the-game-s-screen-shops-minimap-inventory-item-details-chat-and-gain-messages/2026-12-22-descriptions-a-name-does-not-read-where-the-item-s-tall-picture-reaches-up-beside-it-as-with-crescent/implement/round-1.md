# Implement round 1

Branch `glow-names`, worktree `.claude/worktrees/agent-a9414e591a527b8e5`. Code: commit 1250981c. It answers no rejection.

## What was done

1. **The crop** was looked at: it holds the name, the picture's panel and "REQ", and no player's name.
2. **The tests** failed first: 11 of the first 14, then the one for the "j". The one for an orange name from a browser came after the code, and fails with the old limit for orange.
3. **The second look** in `leafpeek/builtin/descriptions.py`. Each limit was loosened or tightened once, except orange's in a browser, which was only tightened. A test failed each time.
4. **Every stored picture**, 9,131 of them, before and after, each with the letters that apply (10,484 readings): 1,316 had descriptions before and 1,318 now. No other value, reason or unread part changed. The two new ones are the report's picture and the debug picture of the same moment, both Dark Seraphim. The report's was looked at by eye.
5. **Drawn names** of the whole tables under random glows, three rounds with each set of letters: 29,873 read by the second look alone, none wrongly. With the Mac's letters 9 names still read wrongly in exact white, under glows of 16% and more; 20 did before.
6. **Time**, on the owner's Mac: a name that reads costs the same. One that needs the second look costs 0.02 ms before and 0.14 ms now, and 0.4 ms the first time. The report's whole picture took 4.0 ms before and 2.5 ms now, since nothing has to be found out about an unread name.

## Test result

The full suite: 16,293 passed and 225 skipped; then the timing tests, 141 passed and 4 skipped. None failed. `tests/test_reader_in_browser.py`: 14 passed, 1 skipped (for Windows only). `check-rules` finds no forbidden names, and `tcw validate` has no errors.

## What the plan or the spec got wrong

- The first idea was that a browser needs no second look, since its limits for white are wider. It does: the glow takes the letters 9 to 11 off in brightness, and 9 is the limit.
- That a glow can make a wrong name in exact white ("Ninia") was not in the request. It was found by the drawn names, and the spec was written with it.

## Records changed

`leafpeek.capabilities/reading/item-descriptions`: the description and the gaps.

## Not checked

- Crescent Polearm's picture, which is on the Windows PC, and any run of the tests on Windows.
- A real glowing item from a browser.
- Which other items glow (the spec says why).
