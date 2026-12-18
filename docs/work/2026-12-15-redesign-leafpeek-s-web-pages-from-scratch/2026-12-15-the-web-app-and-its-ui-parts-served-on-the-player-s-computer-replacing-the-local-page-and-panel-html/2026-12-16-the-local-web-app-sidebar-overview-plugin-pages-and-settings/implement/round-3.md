# Implement round 3

The work is on branch `web-app-child3`, in the worktree `.claude/worktrees/web-app-child3`, on top of `3047dea0`. Merging it is
left to whoever moves the item on. It answers findings 1 and 2 of `review/round-2.md` and nothing else. Finding 3 is left for
the parent, as that round says.

The new test was written first and seen to fail on the round-2 numbers.

## What was done, step by step

### Finding 1: a search with `many_rows` on went over 20,000 letters

- `tests/plugins/every_part/main.py`: `ID_LETTERS` is 101, not 102. The 187 ids give up one letter each, which leaves 298
  letters of room in the default state.
- `tests/test_web_page.py`:
  - the count test now requires at most 19,800 letters (200 under the limit);
  - a new test, `test_many_rows_stays_under_every_limit_after_a_search_and_paging`, runs the plugin's own `searched` and `page`,
    then counts with the real `Drawing.of`, `check_panel` and `Count`. It checks that each state shows the page asked for and,
    except for "Item 12", 50 names of 9 letters.
- On the round-2 numbers (`ID_LETTERS = 102`) the new test failed for "Item 11", "Item 1" and "Item 12", with "too much to
  draw: more than 20,000 letters". The last full page with no search passed even then (19,988 letters), so it guards less.

### Finding 2: `Thumbs.db`

- Added to `.gitignore`, under the macOS heading, now "macOS and Windows".

### Documents

- The spec's "The test plugin with every part" and criterion 28: letters 19,600 to 19,800, and the states after a search and
  paging.
- The counts in `main.py`'s comment.
- The web library did not change, so nothing was rebuilt.

## Measured

Letters, counted with `check_panel` and `Count`, `many_rows` on:

| State | Letters |
| --- | --- |
| Default (no search, second page) | 19,702 |
| Search "Item 11", second page (Item 1139 to 1188) | 19,828 |
| Search "Item 1", page at 300 (Item 1189 to 1238) | 19,826 |
| No search, last full page (Item 1151 to 1200) | 19,801 |
| Search "Item 12", first page (the review's case) | 19,816 |
| A 200-letter search that matches nothing | 19,764 |

- A scratch script tried every piece of every item's name as a search, at every page. The most was 19,828 letters ("Item 11",
  second page). The most of the other counts in any state: 1,495 panel entries, 198 ids, 3,990 chart points.
- 200 letters is the most a display passes on from an input (`LONGEST_TYPED`, `leafpeek/host/host.py:36`), so no typed search
  is longer. A search that long matches no name (names are at most 9 letters), so its table is empty; it counts 19,764.
- The rest is as in round 2: 1,494 panel entries, 3,990 chart points, 198 ids, 193,920 bytes of data.
- The line the plugin writes: 945,316 bytes. The view from a fake host, as `/view` builds it: 954,085 bytes (at least 900,000).

## Checked just now

On the commit of this round:

- `.venv/bin/pytest -q` (the main checkout's environment, from the worktree): 4357 passed, 112 skipped (13 min 12 s), exit 0.

- `npm test` at the root: exit 0. The library's tests: 395 passed. The local app's: 6 passed.
- `leafpeek check-rules leafpeek/`: exit 0. `tcw validate`: 0 errors, 0 warnings, 0 unresolved.

## Decisions this round made

- **The spec's letter range** still held (19,702 is between 19,600 and 20,000). It now says 19,600 to 19,800, so that the
  200 letters of room are part of what the spec asks and the test checks.
- **The worst states** are the ones the review named, plus "Item 1" at page 300: each shows a full page of 9-letter names, with
  the longest search texts that do so.

## Records changed

None: no capability or taxonomy record describes what changed.

## Rejections answered

- `review/round-2.md` (rejected): findings 1 and 2. Finding 3 is for the parent item.
