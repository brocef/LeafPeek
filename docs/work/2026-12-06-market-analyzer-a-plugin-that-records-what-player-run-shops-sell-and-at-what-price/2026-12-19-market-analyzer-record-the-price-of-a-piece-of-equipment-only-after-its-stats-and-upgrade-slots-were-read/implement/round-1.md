# Implement round 1: the first part, the reader

Branch `equipment-hover`, worktree `.claude/worktrees/equipment-hover`. The last code commit is 5f37d11c.

**The item stays open.** The second part (the rule, the words and the page) waits for the owner's answers to choices A, B and C, and for the branch `player-shop-browser`. Nothing of it is built, and no price changes.

## What was built

- **`equipment_numbers`**, a value of its own from the descriptions reader (`leafpeek/builtin/descriptions.py`): for each description the stats and remaining slots, also without its name, Type or Attack Speed.
- **`verdict.misfit`**: why numbers cannot be an item's (spec section 2, rule 5). Only the tool uses it so far.
- **`tools/read_equipment_numbers.py`**: reads a folder of own captures and prints each different description once, with its numbers and whether they fit. It prints no file name, and no line's text that the tables do not have.
- **The Debugger** lists the numbers where `descriptions` gives none, under `show_descriptions`.

## Results

| | |
|---|---|
| `descriptions`, its area, the stat lines kept for learning and the reason for a missing line | the same before and after in all 1,012 readings: 478 recorded pictures and the 28 Windows ones, each with both sets of letters |
| The 12 recorded descriptions with every Type and speed word unread | 12 of 12 give the same numbers and slots |
| The Mac recording, 955 pictures | 31 of 31 different descriptions read, and all fit the tables |
| The Windows descriptions kept in the repository | 26 of 27 different ones read, and all fit; 27 of the 28 pictures give the numbers read by eye |
| The pointer's hand over the stat lines, every third pixel, 3 descriptions | never a wrong number |

The new tests were seen failing on the code before. Each of 19 new rules was broken once. For 18 a test failed; for the last, that a Type line must be there at all, a test was added and then failed too.

Passed: the test files of the descriptions, the Windows letters, the samples, the Debugger, the privacy list, the web library, the rules, the plugins, the readings file and the Market Analyzer. `check-rules` exits 0 and `tcw validate` finds nothing. The full suite was not run.

## Still to do for this part

- **The Windows session's 48 descriptions.** At least 45 must give numbers that fit, and none a wrong one (spec section 10).
- **The time it takes** was not measured. An equipment description whose name does not read now has its stats read too, which it did not before.

## What the spec and plan got wrong

- **A bow's numbers do not read on Windows.** Its "Knockback Chance: 20%" is a stat line, and the "%" is not learned there. The request's count, 48 of 48, did not say this. The rule was not loosened, since an unread line can mean a covered one.
- **Each description keeps its place in the value**, also without numbers. The spec did not say so. Otherwise a worn item's numbers could stand first, where the item under the mouse belongs.

## Records

- Capability `reading/item-descriptions`. The other two, and the new term, wait for the second part.
- `README.md`, `docs/plugins.md`, `docs/design.md`, `docs/compatibility.md` and the release note.
- The spec: the accepted choices, and the sign that the game comes from a browser, now part of the second part.
