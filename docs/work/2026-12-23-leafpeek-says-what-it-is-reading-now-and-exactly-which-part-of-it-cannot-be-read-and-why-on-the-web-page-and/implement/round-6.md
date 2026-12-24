# Implement round 6: the Debugger's lines after the code review

Branch `debugger-mends`, worktree `.claude/worktrees/debugger-mends`, from 2faad14d. Not merged. It answers the code review of round 5, which came as a message and has no review round.

## Words that were untrue

Each word was held against the place in the reader that gives its code.

| Code | Said before | Says now | Why |
|---|---|---|---|
| `stat no_value` | label read, no value found | nothing white in it, so no value; label not tried | The reader looks for white ink first |
| `stat change_unread` | value read, the change in brackets not | label and value read, what stands after them not | Any cream ink after the value gives it |
| `stat word_unread` | label read, the word after it not | label read, no known word after it | A word that reads and is not in the list gives it too |
| `stat`, all | line 3 of 5 | line 3 of 5 found | A line whose mark is hidden is not counted, nor those below it |
| `stats no_type` | 4 lines read, but none of them is the Type | none of the 5 lines found is the Type | "Read" left out a line whose word did not read |
| `stats no_last_line` | some are missing | the last of the 4 lines found is not Remaining Enhancements, so some can be missing | Nothing says that some are |
| `name covered` | the pointer lies on it | the pointer lies on its line | The whole line is asked about where no ink is found |
| `name no_ink` | no letters where it begins | nothing white or orange where it begins | Letters of another colour can be there |
| `name letters_unread` | not all of its letters read | the known letters do not fit all of it | Something else of that colour can be the reason |
| `name no_such_item` | no item is called that | LeafPeek's list has no such item | The list can lack one |
| `name wrong_colour` | its colour does not fit its (+N) | is orange without a (+N), or white with one | It can have no (+N) |
| `box covered` | the pointer hides the dot | the pointer lies where the dot should be | The dot is not seen, and the place is worked out |
| `box`, both | nothing of them reads | no details are read | With the worn item's dot hidden, the hovered item is not read either |
| A row past the list's end | covered, but the list ends before it | its own reason; the list ended before it when last seen | It was said also of a row in plain view |

The other words were true and stay: `label_unread`, `value_unread`, `sum_differs` (now with "all read"), `several_texts`, `gave_up`, `normal_size`, `requirement`, `jobs`, and those of a shop's rows.

## Where lines stand

- **The lines of the item details are placed first.** Those of a shop's rows are given the open boxes with their margins, and every text that is placed already. No line lies over these or goes beyond the picture.
- **A line is shortened before it changes sides:** without the reader's own words, without its age, then only what did not read (`2. covered: count not read`). A line may move within its row's height.
- **The short word alone** (`3. covered`) comes after both sides were tried with the reason, and a place inside the window after that.
- **Without any room** a row has its number, and a part of the item details its letter. The panel has the whole line, now with the age of each remembered row.
- **Letters** stand in the picture and over no line: right of the box, else right of the part, else left of the box, smaller where they must be.
- **A box of which nothing reads** is known by its own part, so that lines keep clear of it too. Another item's box is taken as wide as it is, 282 columns and not 224.

## Other readers

- **`box` says which item it is only in `descriptions`.** Elsewhere it is shown like any other fact, and does not split the lines.
- **No fact breaks the drawing:** a number of some thousand digits, a long text, a word where a number belongs, a row that no shop has.
- **What the host would refuse is left out and counted:** `1 of its 2 places not outlined`, or `820 more parts do not read: too many to show`. LeafPeek's own parts come first.

## Autonomous decisions

- **The seller covered, the title read:** the Debugger goes on showing the old rows, and the Market Analyzer none. For finding faults it is right to see what `RememberedShop` holds. It now says that it is in doubt.
- **`left`** is said as `page perhaps left since`, on the game and in the panel. "Perhaps", since the helper also says it where the page only can have been left. This replaces round 3 of the item `2026-12-23-plugins-keep-showing-…`, which left it out.
- **The short word waits for the other side.** The review asked to shorten before a line changes sides. That holds as long as the reason stays; `2. covered` alone says less than the whole line on the right.
- **Limits:** 60 outlines for a line, 400 for all, and 9,000 letters of the host's 20,000.

## Checked

- **Seen failing:** with the Debugger of 2faad14d, 107 of the 258 tests of `tests/test_debugger_unread.py` and `tests/test_debugger.py` failed. Six tests came after that; each was seen failing with its rule broken.
- **49 rules broken one after another** in a copy. In the first round 12 went unnoticed. Ten got a test, one line of code was not needed and went, and one change to try had been worded wrongly. Now a test fails for each.
- **Every code has a picture** that goes through the real reader, made up or cut and committed. In three the reader is made to say it: `several_texts`, since no two names look alike, and a shop's row whose name no item has or whose count does not read.
- **Made-up windows:** 7 shapes of the window and the shop, 5 text sizes and scales, and 72 cases in each. No row's line lies over the details or their lines, and none is beyond the picture.
- **Near tests:** 1,839 passed, 1 skipped, with four workers. No full run, and nothing was run on Windows.
- `check-rules leafpeek/` and `tcw validate` find nothing.
- **Nine pictures** were drawn and looked at. Mended after that: `0 of the 6 lines found read`, which could be read in two ways, and letters of one line on two sides of a box.

## Time

One drawing with its message, in milliseconds: the median of seven runs in turns, of 1,500 drawings each.

| What does not read | Before this round | Now | Now, against the Debugger before round 5 |
|---|---|---|---|
| Nothing | 0.115 | 0.116 | -0.02 |
| One line of the stats | 0.155 | 0.165 | +0.02 |
| Three covered rows | 0.157 | 0.179 | +0.04 |
| Three covered rows and three lines of a box | 0.226 | 0.273 | +0.11 |
| Six rows and three lines in each of two boxes | 0.339 | 0.427 | **+0.34** |

The last is a little over the 0.3 ms that round 5 set itself, and under the 1 ms of the spec's section 5. The third column comes from runs of its own.

## What the plan or spec got wrong

Section 4 of the spec shows `3 of 5 lines read` as if all lines were known. The reader knows only those whose mark it sees.

## Open

- **The Debugger's card in a small window:** the overlay folds and dims it at 1024 x 768 with a shop and item details open, so that the whole lines are a click away. Where cards stand is the overlay's rule, not the Debugger's.
- The owner has not seen it in the game (spec, "Turn on the Debugger").
- The rest of the plan: step 4, one line of the host for each panel.
