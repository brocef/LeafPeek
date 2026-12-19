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

Passed: the test files of the descriptions, the Windows letters, the samples, the Debugger, the privacy list, the web library, the rules, the plugins, the readings file and the Market Analyzer. `check-rules` exits 0 and `tcw validate` finds nothing. The full suite is under "Review of this part".

## The check on the Windows computer

Run by its session at eca5f268 over 169 of LeafPeek's own captures that show equipment, chosen for their readable descriptions. They hold 51 different descriptions with stats, the same pictures as the request's 48, told apart by their numbers too.

| | |
|---|---|
| Read | 50 of 51; the goal was 45 of 48 |
| Of these, fitting the item tables | 50 |
| A wrong number | none: all 50 were compared with their pictures by eye, 31 with this output and 19 earlier that day with the same numbers |
| Not read | 1, the bow Eagle Crow, whose "Knockback Chance: 30%" has the unlearned "%" |
| Name not read | 18, all with their numbers right |

**For the second part:**

- Without a name, 16 of the 18 fit exactly one item. The two polearms Ascetic Path (+1) and The Nine Dragons (+1) fit 5 and 2.
- Four pieces with a white name and no (+N) have fewer slots than the table gives. So only the slots say whether a piece is clean, as the spec has it.

## Time

Measured on the Mac with only LeafPeek and the usual programs running, main and this branch in turns, twice: the median for a picture with a description was 5.12 and 5.03 ms before, 5.03 and 5.23 after (12 Mac pictures), and 1.89 and 1.87 before, 1.95 and 1.96 after (28 Windows pictures).

## Review of this part

The orchestrator, who did not write it, read all of the code and the tests and found nothing to fix. Full test suite on the Mac at eca5f268, with main merged in: 7188 passed, 150 skipped, exit code 0. Nothing under `leafpeek/platform/` and no dependency changed. The item's own review round comes with the second part.

## What the spec and plan got wrong

- **A bow's numbers do not read on Windows.** Its "Knockback Chance: 20%" is a stat line, and the "%" is not learned there. The request's count, 48 of 48, did not say this. The rule was not loosened, since an unread line can mean a covered one.
- **Each description keeps its place in the value**, also without numbers. The spec did not say so. Otherwise a worn item's numbers could stand first, where the item under the mouse belongs.

## Records

- Capability `reading/item-descriptions`. The other two, and the new term, wait for the second part.
- `README.md`, `docs/plugins.md`, `docs/design.md`, `docs/compatibility.md` and the release note.
- The spec: the accepted choices, and the sign that the game comes from a browser, now part of the second part.
