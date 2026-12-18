# Implement round 2

Branch `reader-fixes`, worktree `.claude/worktrees/reader-fixes`. It answers the review's three findings.

## Finding 1: a shortened name found no candidate

Confirmed and fixed. `descriptions.candidates` compares with both apostrophes taken as one, and always gives the table's spelling.

## Finding 2: the tools that learn letters

Confirmed. Without the fix, the description lines of Zelya's three statues over read shop rows taught a curly apostrophe:

- With the straight one known, both were in the result, with the same ink.
- With a curly letter of the same ink in the set, "Fire Boar's Tooth" has two readings.

What was done:

- `descriptions.shown_forms` gives straight apostrophes. Everything the tool learns names from goes through it.
- `leafpeek minimap-font` learns from the straight form of a typed title. It had the same fault.
- `tools/learn_pictures.py` learns no letters, but took the two spellings for two items and removed the picture's name. Fixed.
- Samples: a line over an unread row of one of these items was refused, and is now kept. A line is kept once, whichever spelling its
  row gave.

## Finding 3: the same comparison elsewhere

- `leafpeek items --find`: fixed, for items, maps and streets.
- `verdict._matches`: left as it is. It matches equipment only, and no equipment has a curly apostrophe. A new test fails if a table
  refresh brings one.
- Found in the search: the Market Analyzer's search, and a learned picture's name in `SeenItems.picture`. Both fixed.

The spec lists every place looked at.

## Test results

- `tests/test_curly_apostrophe.py` has 17 new test cases. Without the fixes 13 of them failed. The other four are the curly spelling
  typed in the two searches, the picture named by hand with the curly one, and the check that no equipment has one. That check was seen
  to fail with such a name put in the table.
- That file, the tests of descriptions, description-font, the samples, the items tool, learning, the Market Analyzer, `leafpeek price`,
  the shops and the minimap, and `test_os_boundary.py`: 1,202 passed, 46 skipped for want of the owner's recordings, none failed.
- `leafpeek check-rules leafpeek/` exits 0, and `tcw validate` has 0 errors.
- The full suite and the replay of recorded frames were not run in this round.

## Left as it is

A picture's name learned before the table had the item keeps the straight apostrophe, so the inventory shows it so. The owner's list of
learned items and `pictures.json` hold none of the five items.
