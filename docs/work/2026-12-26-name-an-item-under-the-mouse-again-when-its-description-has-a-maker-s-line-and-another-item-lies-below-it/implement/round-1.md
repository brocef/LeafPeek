# Implement round 1

Branch `equipment-under-hand`, worktree `.claude/worktrees/equipment-under-hand`. Not merged.

## What was done

**There is a safe way:** the pointer's hand itself. The description reader already says at which of the two places the hand stands (`equipment_numbers`, `mouse`). `Learner` now uses it, only where the hand hides a slot or both slots fit. Everything that was certain without it is decided as before.

The slot there gets the name when the hand and the description rested since the picture before, and what the hand leaves free of the slot still shows the item.

Changed: `leafpeek/engine/learning.py` and the new `tests/test_named_by_the_hand.py`.

## The places of the hand

Names right, of 231 places in each case. The description is a recorded one, pasted where the game puts it, and both readers run on the picture. "Together" and "first" say whether the hand came with the description or before it.

| The mouse is on an item | 0.2.0 together / first | Main | Now |
|---|---|---|---|
| with the line, another item below | 231 / 102 | 99 | 221 |
| with the line, a look-alike below | 84 / 94 | 84 | 216 |
| with the line, nothing below | 231 / 102 | 107 | 224 |
| with the line, came under the hand, look-alike below | 4 / 94 | 4 | 97 |
| without the line, another item above | 231 / 102 | 224 | 226 |
| without the line, a look-alike above | 63 / 63 | 63 | 196 |
| without the line, came under the hand, look-alike above | 63 / 63 | 63 | 97 |

- **Main and the new code give the same both ways,** together and first.
- **Also swept:** an item that took another one's place under the hand, and a tab opened under the hand. Both give 97 now.
- **Wrong names now and on main: none,** in any picture of any case. 0.2.0 gave some in 14 of the 22 rows of the sweep.
- **The 10 places still missing in the first row** all have a closed hand, which can carry an item and leaves nothing of the slot certain.
- **The main numbers differ from the request's 110,** since here the description's box is drawn too and the picture is one that two items share.

## Other checks

- **Random walks with the description one picture late,** 24,000 looks over two slots that look the same, half of the steps about 24 rows: the wrong one was never named, on main or now. The right one was named in 4,951 looks instead of 4,059.
- **7,958 recorded pictures:** in the 1,417 with an open inventory main and the new code read the same, each picture given three times to a `Learner` that knew nothing.
- **Where the hand stands in them,** away from the edges: at the higher place in all 6 with the line, at the lower in 643 without it, never at the wrong one. In 9 more no hand was found.
- **Time of `Learner.complete`** on those pictures: median 0.71 ms with a description (main 0.72), 0.63 without (main 0.63).
- **Seven conditions broken on purpose:** a test failed each time.

## Tests, on the Mac

- The new file, learning, shared pictures, same drawings, inventory, items, equipment numbers, Party Quester and `tests/test_reader_in_browser.py`: 1086 passed, 2 skipped.
- One of the two needed the web library built. After `npm ci` and `npm run build` in the worktree, `tests/test_reader_in_browser.py`: 14 passed, 1 skipped (it can run only on Windows).
- `leafpeek check-rules leafpeek/` exits 0. `tcw validate`: no errors.
- **Not run:** the whole suite, the timing tests, and anything on Windows.

## What the spec or the plan got wrong

- **The first sweep counted wrong names that were none.** The learner had learned the made picture and named every slot with it. The picture is now one that two items share, in the sweep and in the tests.
- Two checks in the first version could never matter, as breaking them showed. They were taken out.

## Records changed

`docs/items.md`, `docs/design.md` (6.5), the capability `reading/learned-items`, and a release note.

## Open

- **The name comes one picture later** than in 0.2.0 where the hand has to decide: with the third picture in which the mouse rests. While the mouse moves, such a slot has no name.
- **A list scrolled under a resting mouse** can give a look-alike the name for one picture, while the description is still the old one. That was so before for each slot that no hidden one puts in doubt; it is now so for these too. It was not seen, and is the last risk in the spec.
