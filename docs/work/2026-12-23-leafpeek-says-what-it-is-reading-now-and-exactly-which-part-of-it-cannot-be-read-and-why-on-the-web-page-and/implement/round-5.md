# Implement round 5: the Debugger shows each part that does not read

Branch `debugger-parts`, from 4dbe990b. Not merged. Step 3 of the plan, point 4; the spec's section 4 and criterion 12. The covered rows of a player's shop were built on the same branch: round 3 of the item
`2026-12-23-plugins-keep-showing-what-was-read-before-…`.

## What was built

- **`leafpeek/plugins/debugger/unread.py` (new)** makes the lines from `State.unread`: an outline at the place of each part, a line beside it on the game, and the same line in the panel with all that is known.
- **`leafpeek/plugins/debugger/main.py`** draws them in the group of their reader, and joins the rows of a player's shop to those that are remembered.
- **Plain words first, the code behind,** as in `a. line 3 (Weapon Def.) of 5: label read, value not [stat value_unread]`. The panel names the reader too: `[descriptions stat value_unread]`.
- **A part without a place** is in the panel only. A part or code without words of its own, as from somebody's own reader, is said by its name and its facts.

## What it says in five moments

| Moment | On the game |
|---|---|
| One line of the stats | `a. line 3 (Weapon Def.) of 5: label read, value not [stat value_unread]` |
| The hand on a name | `a. name: the pointer lies on it [name covered]` |
| Two boxes | `a. under the mouse, lines 2 (STR) and 3 (Weapon Def.) of 6: label read, value not [stat value_unread]`, `b. worn, name: not all of its letters read [name letters_unread]`, `c. worn, line 1 (Type) of 4: label read, the word after it not [stat word_unread]` |
| Three covered rows | in violet `2. covered, nothing read; from 2 s ago [row covered]` and the same for row 3; in red `4. covered, nothing read [row covered]` |
| All reads | nothing; green outlines as before |

The pictures were drawn from made-up and committed cut pictures, and looked at. Mended after that: a list that lay over the end of a box, lines far from their rows, the red outline of the whole area across both boxes, and a row's line that was
too long for the left side of the shop's window.

## Autonomous decisions

- **Folded together:** parts of one box and one kind that fail for one reason are one line, which names each. Every part keeps its outline. In the panel rows of a shop with the same reason are one line too.
- **At most 6 lines of a reader on the game.** The last is then `13 more in the Debugger's panel`. The panel has every line, and a card that is too short says itself how many more there are.
- **Letters** join a line to its part where the two are not level, and are the same on the game and in the panel.
- **Where lines stand:** right of the item details, else left, else below or above. A shop's lines stand left of its window where there is room, since the details open on the right.
- **The picture's size is not told to plugins.** It is taken from how far the read areas go, which is never more than the picture.
- **The red outline of the whole area goes** where its parts are outlined. It is far larger than the box and says less.
- **A remembered row has no red outline.** It stays violet, and its line has the reason and the age.
- **Not said:** which row a hover belongs to, and whether its stats are kept. That is the Market Analyzer's rule, and the Debugger says what the reader knows.

## Checked

- **Seen failing:** `tests/test_debugger_unread.py` has 71 tests, written after the first version of the code. Run with the Debugger's `main.py` as it was, 41 fail. The other 30 look only at the new file's words, which had nothing to be run against.
- **38 rules broken one after another** in a copy. Two went unnoticed (lines on the left of the boxes, and lines past the picture's end beside a shop) and got tests. Now a test fails for each.
- **Near tests for both rounds:** 1,891 passed, 1 skipped (it needs Windows), with four workers. No full run.
- **Nothing drawn changes what is read.** The overlay is a window of its own, and pictures are of the game's window alone (design, 12.5).
- `check-rules leafpeek/` and `tcw validate` find nothing.

## Time

One drawing of the Debugger with its message, against 4dbe990b, in milliseconds: 3,000 drawings of each kind, seven times in turns. It has both rounds in it. With the Debugger off nothing changed, since only the plugin did.

| What does not read | Median before | Median now | Median, more | 95th percentile, more |
|---|---|---|---|---|
| Nothing | 0.224 | 0.215 | -0.01 | -0.01 |
| One line of the stats | 0.226 | 0.250 | +0.02 | +0.03 |
| Three covered rows of a shop | 0.222 | 0.249 | +0.03 | +0.03 |
| Six rows and three lines in each of two boxes | 0.140 | 0.406 | **+0.27** | +0.29 |

The limit is 0.3 ms at the median. The last case comes near it, by the number of things drawn (51); on a busier Mac two single runs gave +0.32 and +0.41.

## Open

- The owner has not seen it in the game (spec, "Turn on the Debugger").
- The rest of the plan: step 4, one line of the host for each panel.
