# Implement round 1

Branch `no-niadb`, worktree `.claude/worktrees/no-niadb`, from main b1431e54. Merging is left to whoever moves the item on.

## What was done

1. **Links to OSMS.** `items.osms_url` and `maps.osms_url` replace the two `meowdb_url` functions, and `leafpeek items --find` prints a link for each ID. The
   three tests that say so failed first.
2. **The numbers went.** `leafpeek/tables/meowdb.json` is deleted, with what read it, and the reader's build no longer names it. The guard,
   `test_nothing_that_leafpeek_gives_out_holds_or_names_niadb_s_data`, failed on three files first.
3. **Old session files** are still read and their numbers dropped. Only the comment and the test's name and example number changed.
4. **Documents.** Design sections 6.5, 11, 15, 16.1, open questions 1 and 8 and the review history; `docs/game-data.md` with a table of sources;
   `docs/browser-reader.md`; `README.md`; the release note.
5. **Comments** on four unfinished items: reading more of the screen, the server package and its remaining part, Party Quester. The web pages' redesign and
   the reader's files name the site but do not plan to use its data, so they got none.

## Tests

- Near tests (game tables, items, table update, reader's build, Progression Tracker, curly apostrophes): 405 passed; the timing test: 1 passed.
- Market, scroll, shop and gain-message tests, which use the item index, together with some of those above, after the code change: 1014 passed, 46 skipped.
- `tests/test_reader_in_browser.py` and `tests/test_build_reader.py`: 49 passed, 1 skipped (a test for Windows only).
- `leafpeek check-rules leafpeek/`: no forbidden names. `tcw validate`: 0 errors.
- Not run: the full suite, and anything on Windows. No link was opened in a browser; their form was read in OSMS's own source code.

## What the plan or spec got wrong

- The spec's first criterion did not count the decision's own text in design section 11 or the release note. It is corrected.
- The spec first said that our recordings give the same figures as OSMS's table at levels 41 to 49. They give ranges at eleven levels (22 and 40 to 49), and OSMS's figure
  lies in each. It is corrected.

## Records

No capability or taxonomy record changed.
