# Implement round 1

Branch `browser-descriptions`, worktree `.claude/worktrees/browser-descriptions`. The code is in commit `b51ffe1f`. It answers no rejection.

## What was done

1. **Colours** (`leafpeek/engine/colours.py`). `Ink` holds a colour and its limits; `in_inks` gives a copy in exact colours; `light_off` gives the
   distance in brightness by either system's weights.
2. **The reader** (`leafpeek/builtin/descriptions.py`). From a browser at double size, today's rules read a copy of the box in exact colours.
   At normal size both readings are "unreadable".
3. **The two searches over the whole picture**, for the dot and for a box without one. They share one picture of brightness. Cheap tests rule
   out nearly all places first.
4. **The tool for the Windows pairs** (`tools/measure_browser_descriptions.py`), tried on made pairs, one of them wrong on purpose.
5. **Tests** (`tests/test_descriptions_browser.py`, 109, under 8 seconds). Eight of them read pictures in the owner's data folder and are skipped without it.

## Test result

- The related test files and those that read the documents: 1561 passed, 36 skipped. The full suite was not run here.
- `check-rules leafpeek/`: no forbidden names. `tcw validate`: 0 errors.
- Before the code, 55 of the first 64 tests failed. The other 9 expect that nothing is read.
- **Each rule broken once:** 71 changes, and each made a test fail. At first seven did not; tests were added or sharpened for them.

## Measurements with the built reader

- **The 495 real pictures** (criterion 1): 338 descriptions, 237 names, 200 numbers. None differs from the readings checked for the spec.
- **Own capture** (criterion 8): 261 pictures, among them the 233 exact pieces, read the same with the main tree's code and with this one.
- **The 233 pieces as both systems send them, at four starts** (criterion 2): no wrong name, number or word, plain or under a hand.
  Lined up, all 125 numbers read as Windows sends them and 124 as a Mac does. Windows pictures off the blocks give 96 to 98.
- **A hand over the ends of numbers** (criterion 3): 43 pieces, 24 places each, four ways. No wrong number.
- Times were not measured.

## What the plan or spec got wrong

- **White's limit in colour was too tight: 32 is now 60.** In a Mac's picture a column off, the line of a covered box was missed, so the worn
  item beside it would have been read for the hovered one.
- **The search for a box without its dot has limits of its own**, looser than those for reading: white 14 and 60, can 3 and 170, cannot 3 and 85.
- **The dot's tint check uses the range that is 6 wider**, as the edge does. Over pure white a Mac's picture fell just outside the exact range.
- The sweep over the real pictures was repeated after these changes, with the same readings.
- The plan did not foresee a large even area in the dot's colour, which made the search slow. Two places side by side are now ruled out.
- The tool could have passed without comparing anything: with another folder's LeafPeek, or with no description read. Both now give exit code 1.

## Known limits

- **`at_edge` under a hand.** With a hand over the box, a box at the edge was in a few made pictures given as free: 17 of about 2,170 from a browser,
  and 4 of about 540 in own capture, so the rule had this before. In all of them the numbers were unread, so no verdict could follow.
- Names with a "(+N)" are unread with the Windows letters. For 88 real pieces `equipment_numbers` gives the numbers and `descriptions` nothing.
- No real picture from Chrome on a Mac, or off the browser's blocks, has been seen.

## Records changed

- Capabilities: `reading/item-descriptions` and `plugins/market-analyzer`. No taxonomy term changed.
- `docs/design.md`, `docs/compatibility.md`, the release note, and this item's spec and plan where the limits changed.

## Still to do before the merge

- The 272 pairs on the Windows computer, with the command in the spec's QA plan.
