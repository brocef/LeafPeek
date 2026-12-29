# Implement round 2

The same branch and worktree. Not merged. This round closes what the review found in the rule of round 1: a list that changes under a resting mouse, a picture given again, and one matching pixel being enough.

## What was done

**Each reported case was a failing test first.** On round 1's code, 14 of the new tests failed.

- **A changed list.** `Resting` (`leafpeek/engine/learning.py`) compares each picture that has a description with the picture before it: the slots, the scroll bar and the tab, leaving out the hand and a description that came or moved. After a change, the description that shows gives no name by the hand until it has gone, says another name or hangs elsewhere.
- **An inventory first seen together with its description** counts as changed, since nobody knows what was before.
- **A picture given again.** `Engine` now passes `again` to `Learner.complete`. Such a picture, or one that is the same to the last pixel, keeps the last answer and adds nothing.
- **The hand moved by the 24 rows and the description stayed.** That description gives no name by the hand, however long it stays.
- **Free pixels.** 12 of the item's own pixels must be in sight, not one. In the measured places this cost 2 of 412 names, and so would any number from 3 to 14. 40 (`SOLID`) would have cost 15.

**Main's rule has its own memory again.** Where the new rule does not hold, the answer is exactly main's.

## What the recordings showed

The first version compared whole slots. In the recordings a marker runs round a slot on its outermost pixels, so the list seemed to change in ordinary pointing. Those pixels are left out now, and a test holds it.

## The sweep, 231 places of the hand in each of 22 rows

| | Main | Round 1 | Now |
|---|---|---|---|
| with the line, another item below | 99 | 221 | 221 |
| with the line, a look-alike below | 84 | 216 | 216 |
| with the line, nothing below | 107 | 224 | 224 |
| without the line, another item above | 224 | 226 | 226 |
| without the line, a look-alike above | 63 | 196 | 194 |
| came under the hand, the hand first (4 rows) | 4 or 63 | 97 | 97 |
| came in the same picture as the description (4 rows) | 4 or 63 | 97 | 4 or 75 |
| tab opened under the hand, the hand first / together | 4 or 63 | 97 | 97 / as main |

- **The other slot named:** never. **A name that main gives and now is missing:** none.
- **After the list changed under the resting mouse** (scrolled, another tab, the scroll bar alone) with the old description still there: now a name at exactly the places where main gives one, none beyond. Round 1 gave up to 119 more in a row.

## Random looks

12,000 looks over two slots that look the same, with changed lists and tabs, repeated pictures, and descriptions up to three pictures late:

| | Main | Round 1 | Now |
|---|---|---|---|
| right | 1,003 | 1,302 | 1,158 |
| wrong | 115 | 178 | 117 |

The 2 beyond main are one picture and its repetition. See "Open".

## Other checks

- **The 1,417 recorded pictures with an open inventory,** given in their order: main, round 1 and now read the same in every one.
- **Time of `Learner.complete`:** median 0.95 ms with a description (main 0.71), 95% under 4.3 ms (main 1.9). Without one 0.56 ms (main 0.58).
- **32 conditions broken on purpose:** a test failed each time. One check, on the window's corner, could never matter and was taken out.

## Tests, on the Mac

- Named by the hand, learning, shared pictures, same drawings, equipment numbers, inventory, items, Party Quester (both files), fixed sleeps, the system boundary, remembered on real pictures, the reader in a browser: 1256 passed, 1 skipped (it can run only on Windows).
- `leafpeek check-rules leafpeek/` exits 0. `tcw validate`: no errors.
- **Not run:** the whole suite, the timing tests, and anything on Windows.

## Open

- **Main has the weakness of the changed list too,** where no slot is in doubt: the look-alike gets the name for as long as the old description stays. It is left as it is. The same guard would take names away in ordinary pointing: a count that changes, as when a potion is drunk, counts as a changed list, and the name would stay away until the mouse moves. It needs a rule of its own.
- **A description that first appears when the hand has already moved on by exactly 24 rows,** and stays for three new pictures, still names the wrong one of two look-alikes. Round 1 did too. Nothing in those pictures tells it from a maker's line.
- **After a scroll with the mouse at rest** the hand gives no name until the mouse moves, also when the description was already the new one.
