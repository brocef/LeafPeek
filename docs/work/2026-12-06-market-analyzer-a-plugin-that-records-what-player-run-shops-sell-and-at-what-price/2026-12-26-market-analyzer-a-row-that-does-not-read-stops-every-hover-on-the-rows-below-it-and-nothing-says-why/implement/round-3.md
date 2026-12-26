# Implement round 3: after the two code reviews

Branch `hovers-below-unread`, worktree `.claude/worktrees/hovers-below-unread`, with main merged in twice (the second time for the items dragged over the list, which touches the same reader). It answers two reviews of bf18a6c2, both NOT READY.

## The findings

1. **Ordinary hovers were lost.** The description begins 23 pixels below the mouse, so in a row's top 10 pixels it covers the end of that row's own price, and it was taken for a window. The hovered row is now left out there. At the screen's edge a line naming the maker, which is not read, makes the box begin 24 pixels
   higher than its name says; rows that near are no longer asked. Round 2's "it costs ordinary hovers nothing" was wrong: its simulation drew the box 13 pixels too low.
2. **The advice.** Where the hand is found, every column from 42 to 203 counts. Who is within the last 8 columns already, on a row that does not read, is not sent there.
3. **The flickering reason.** Every reason rests on the last two pictures.
4. **"The list changed"** is said only where a row changed or a page was turned, and goes with the mouse. A scroll bar that comes into view with the page it last had stops nothing, if the box moved with the mouse and the row under it reads. Else the reason is that the page is not known.
   A first try without those two conditions made 17 wrong checks in 1,800 shops that main does not make.
5. **The own inventory.** "This row does not read" needs the row in plain view during the hover too. The changed test in `test_market_under_mouse.py` is as on main again, and so is the line of `main.py` behind it. In doubt nothing is said.
6. **A window's end over the hovered row** counts though the row does not read in one of the two pictures: what each picture showed is kept apart.
7. **Tests.** The four clauses named have one each. 21 clauses were taken out one at a time, and a test failed each time, four of them only after tests were added for them.
8. **`docs/plugins.md`** has `data`'s `report`.

## Results

The same made evenings for each version, with the truth beside them. "Before" is bf18a6c2.

| | main | Before | This branch |
| --- | --- | --- | --- |
| 3,600 random shops of 1 to 24 rows, 88,582 pictures of a hover: with its check | 35,908 | 34,976 | 38,780 |
| of those with a check on main, lost | - | 2,852 | 11 |
| checks of a wrong piece | 641 | 427 | 443 |
| of these, not made on main | - | 1 | 0 |
| Shops of 1 to 24 rows, 33,936 places of the mouse, all rows read: checked | 33,936 | 26,124 | 33,936 |
| The same below a row that does not read, the mouse on the text, 19,200 places | 6,400 | 6,940 | 14,120 |
| The simulation of rounds 1 and 2, its box corrected, 3,000 shops: checks, and of a wrong piece | 5,520, 76 | 5,179, 67 | 5,664, 67 |
| The owner's two recordings that have hovers: times that a hover was tied to a row (11 pieces in each version) | 71 | 64 | 72 |

- **The 11 lost** are in three shops. A row was taken out, and the list's new length is now noticed although its last row does not read. The checks of the page end then, as they do on main where the last row reads. In the last line of the table but one, 7 more pictures in two shops have the same cause.
- **The places** are each height at four columns, and each column at one height, and every third at another. Of the 5,080 not checked below an unread row, the hand or the description covers the row's text.
- **In the recordings** no tie of main is missing. In 52 pictures the reason "page not known" is given where main says nothing: the description covers the whole list and its bar.
- **Silent refusals** in the last simulation: 1,205 of 1,431 are of a row that nothing proves uncovered (`row_never_seen`), 141 have a check, 74 are too early to say, 11 are of no row.

Tests: every file near the change, 8,754 passed, 86 skipped, 0 failed; five more test cases were written after that run, and pass with their file (90 passed). `tcw validate` and `check-rules` are clean.

## Not verified

- The full suite, Windows, and the running game. The whole report picture is on the Windows computer.
- Two tests of `test_reader_in_browser.py` were skipped: the web library is not built here, and one is for Windows only. The others ran.
- The other stored recordings show no hover, or no shop, by the reviewer's run; they were not played again.
- At three or four heights of 36 the hand's outline at the row's end looks like a letter, and the row does not read while it is there. The same is so on main; below an unread row such a hover does not count until the mouse moves.
