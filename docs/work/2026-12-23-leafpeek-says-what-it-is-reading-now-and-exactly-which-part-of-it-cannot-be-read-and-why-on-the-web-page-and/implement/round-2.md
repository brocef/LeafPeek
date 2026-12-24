# Implement round 2: the findings of the review of step 1

Branch `say-why`, after round 1. Not merged. Which checks are made, and what is stored, is as before.

## What changed

1. **`Kept for this row.` only with the numbers shown.** The row's check must have the stats, the enhancements left and the number behind the name that the section shows. Where it has others, a piece that stood there before was
   hovered; the section then says to hold the mouse still while it moves.
2. **`Kept` goes with its check.** The section keeps for which row it was said, and asks at every picture whether that row still has the check. A sale keeps it.
3. **No advice that does nothing.** No reason where the row did not read in the last two pictures without a description, and no `page_unknown` where the scroll bar did not. While the page is not known, the rows of the page before
   count as known, until a row reads otherwise or the page has another number of rows. The same holds at the edge.
4. **An item without stats that shares a piece's name** (Hero's Gladius, and 5 names that the Cash Shop has too) gives no `Its stats did not read`, unless a number such as (+6) stands behind the name.
5. **The section always has four lines:** name, stats, what is, what to do. A blank line holds a no-break space, since an empty one has no height in the browser.
6. **The empty section says** `Hold the mouse on the right end of a row to read its item.`
7. **The box at the screen's right edge** is not settled: see "Open".

## The 495 pictures

Every tie and every row of the five tables are the same as at the end of round 1, as recorded (1 check) and each picture twice (39 checks). Of the reasons one changed, seen twice: one `page_unknown` less, over rows of other items.

## Tests

- **On the code of round 1** the new tests failed for findings 1 to 4; the tests of finding 5 and 6 ask for lines and words that it did not have.
- **27 parts of the rules were broken one after another** in a copy, and a test fails for 26. The one left is that `Kept` goes while the box is still open: no shop reaches it on this branch, as in round 1. It matters once checks can end
  while the scroll bar is hidden (the item on alike pieces).
- The Market Analyzer, the shops, the built app, privacy, Debugger, rules and sleeps, 6 workers: 4,045 passed, 33 skipped. `npm test`: 978 and 14 passed. `check-rules`: nothing found. `tcw validate`: 0 errors.
- Not run: the full suite, Windows, the game.

## Autonomous decisions

- **Four lines instead of three.** The longest sentences have about 140 letters and would break in a window of ordinary width, which changes the height again. Each has two parts, of at most 72 letters. In a very narrow window a long line of
  stats can still break; to forbid that would take a change of the web library.
- **The rule of the scroll bar is beyond the finding.** It is the same fault: a bar that never reads makes the advice useless.
- **A row that is checked already gives no `page_unknown`,** where its check has the numbers shown. Before, a kept first row asked to be hovered again each time.
- **A row whose check has other numbers and that is covered** gives no reason, as before: the item can be one of the player's own inventory.
- **The page before counts as known although it can have been turned unseen.** Then a hover over a covered page can stay without a reason. To say nothing is never untrue.
- **"The last two pictures without a description"** are counted for each page, and need not follow each other: hovers may lie between.

## Open

- **At the screen's right edge, on the desktop, where the hand is seen:** the box is pushed left over the list, so the right end of the row may not read, and the advice of `page_unknown` may not work there. Of 1,393 stored desktop
  pictures with a player's shop open 10 have a description, none of them at an edge. Nothing was built for it.
- **An Etc item called Hero's Gladius** still makes its row say `could not read` on the game, since the hover counts as tried. That is a check's state, which this item does not change.
