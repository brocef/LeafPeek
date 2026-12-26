# Implement round 3

Branch `glow-names`, worktree `.claude/worktrees/agent-a9414e591a527b8e5`. Code: commit 60ad4ca4. It answers the findings in review round 2.

## What was done

1. **What may follow a name.** `_goes_on` refuses a further look's white name where a pixel in rows 0 to 9 of the 12 columns after it is not the box's own colour (`_tinted`, `NEAR_TINT` wider), or where the picture ends there. `STILL_INK`, `N_STILL_WHITE` and `N_STILL_ORANGE` are gone.
2. **The box's border** ends that check: a column that is wholly something else, with one of the box's colour after it, at column 228 or later, where a border can stand. The cure that the review tried left the border out anywhere, and still looked at what is beyond it. 314 names of the tables are 200 columns or longer with the Mac's letters, so many end near a border.
3. **Orange names** are not checked: they are only taken with their closing "(+N)".
4. **A box cut by the picture's lower edge** inside its name: the name is unread, and nothing is raised.
5. **Tests.** `tests/test_glowing_name.py` has 79, 37 of them new. Of the new ones, 13 failed on round 2's code before the last three were written. The drawn descriptions there now stand on the box's own colour, as in the game. Each part of the check was taken out once, and a test failed each time.
6. **Words:** design.md, the spec, the new item's request, and the QA comment, which said that Crescent Polearm may not read.

## Drawn names

A new mix: at every word's end of names of the tables, something over the line from there on. That is a glow of any strength, one that grows, the pointer's hand from its real pictures, a window, a tip, loose pixels, the picture's edge, or nothing. The words before it are faintly lit or stand above a tip. "Newly" is against main (174e38bb). Three runs of each kind, 213,182 names.

| Letters | Drawn | Newly wrong, before and after | Lost, before and after | Newly read, before and after |
| --- | --- | --- | --- | --- |
| Mac, exact | 69,855 | 101, 10 | 0, 0 | 9,193, 7,978 |
| Mac, browser | 38,236 | 42, 1 | 0, 0 | 6,123, 5,280 |
| Windows, exact | 66,332 | 124, 6 | 0, 0 | 10,478, 8,642 |
| Windows, browser | 38,759 | 65, 3 | 0, 0 | 7,119, 6,106 |

- **The 20 that are left:** 10 under a window that happens to have the box's own colour, and 10 under a strong glow that leaves only such colours. There is nothing to tell them by.
- **Newly read is 15% less,** since most of this mix puts something right after the name. With nothing there, 52,231 names gave 28,338 newly read before and 28,505 now.
- **Raised:** 13,628 exact ones, cut by the lower edge, raised an error on round 2's code. None does now.

## Every stored picture against main (174e38bb)

9,133 pictures, 546 of them from a browser, with both letter sets, and the 978 with a description also as Chrome sends them from a Mac and from Windows. Only Dark Seraphim's two differ, and they read. Every name line that reads in a stored picture also passes the new check, white and orange, exact and from a browser: none was refused. Crescent Polearm's rows read, exact and from a browser.

## Time for a name, in ms

| | main | round 2 | now |
| --- | --- | --- | --- |
| Reads | 0.03 | 0.05 to 0.06 | 0.05 to 0.06 |
| Reads, from a browser | 0.03 | 0.11 to 0.17 | 0.11 to 0.17 |
| Under a glow | 0.03 (unread) | 0.19 | 0.18 |
| Above a tip | 0.03 (unread) | 0.30 | 0.30 |
| Above a tip, the first time | 0.17 | 0.72 | 0.78 |

## Test result

The 90 test files that touch descriptions or read the documents: 8,394 passed, 91 skipped, none failed. `tests/test_reader_in_browser.py` ran; its one skipped test is for Windows only. `check-rules` finds nothing forbidden. `tcw validate` has no errors, and one warning: review round 2 has no verdict yet, which the orchestrator adds.

## Not checked

- The full suite: the branch is joined with another first, and tested then.
- Any run on Windows, and a real glowing item, or one with such a tip, from a browser.
- A border behind which the game is partly of the box's own colour: a name that ends less than 12 columns before it and needs a further look then stays unread, as on main.
