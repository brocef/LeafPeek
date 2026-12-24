# Implement round 1: the counting rule, and from pictures to looks

Branch `grind-inventory`, worktree `.claude/worktrees/grind-inventory`. Not merged. Steps 2 and 3 of the plan are built. **The tracker does not use them yet,** so a player sees nothing new.

## Autonomous decisions

Decided by the orchestrator on 2026-12-24, after three reviews of the spec, and not by the owner: the thirteen points of the third review. They are in the spec, the plan and the model now.

Decided while building, open to a change:

1. **What was picked up again is no drop.** Point 3 (an item seen to fall takes the larger of messages and rise) would count the two dropped pieces of `gains-bright-2` as 2, as both were told
   when picked up. Criterion 6 wants 0. So a message within 30 seconds after some were seen to go does not count: one of a single piece after one left (not in the use tab), one of several after a
   stack left its place. The cost: a real drop of the same item just after one was thrown away or handed in is missed when the bag does not show it either.
2. **A fall seen in a part** of a larger tab also holds for the joined whole tab.
3. **No mark when the bag rose by less than was told.** Something went between two looks then.
4. **A thing that lost its name keeps it for 2 seconds only.** Before, it could count twice for good after a move.
5. **A place is compared with the last thing read there,** also if that was read once or is forgotten since. Else a stack moved under the hand counted as a gain.
6. **The mark's first look** may be read in two halves. Else only 48% of the counts of a joined tab had a mark; now 99%.
7. **Joining stays in the plan's folder** (`plan/model/joined.py`, on top of the program's rule) until step 6.
8. **The shop's 5 seconds** begin at the last drawing in which its area was there.

## What was built

1. **`bag.py`:** the rule for one tab. The model runs this very code, so the two cannot differ.
2. **`tests/made_up_grinds.py`:** the made-up grinds, moved out of the plan's folder. New in them: End as the program does it, scroll positions in the middle, equipment put on and taken off,
   things handed in and picked up, stacks that run over, a shop whose coin is covered.
3. **`looks.py`:** gives each new picture to the bag of its tab once, and says what was seen of each tab. Without `inventory_part`, as on today's main, it makes no look and nothing breaks.

`leafpeek/platform/`, the dependencies, the readers and `web/` did not change. No capability record changed: a player can do nothing new before step 4.

## The rule's numbers

400 made-up grinds a case, things only collected. "Before" is the model as the third review read it. Its grinds were easier: joined at a known offset, and no middle scroll positions.

| Case | Right, before | Right | Too high, before | Too high | Too low |
|---|---|---|---|---|---|
| 30 places | 100% | 100% | 0% | 0% | 0% |
| 40 places, joined | 100% | 99.2% | 0% | 0% | 0.8% |
| Hand and descriptions in the way | 51% | 69% | 0% | 0% | 31% |
| 40, hand, covers, moves | 30% | 41% | 0% | 0.1%, by 20 at most | 59% |
| 5 without a name, 3 learned | 48% | 48% | 0% | 0% | 52% |
| One picture a second | 86% | 90% | 0% | 0% | 10% |
| A shop | 83% | 69% | 0.2% | 0% | 31% |
| A shop, its coin covered | not tried | 71% | | 0% | 29% |
| A pause | 77% | 75% | 3.9% | 3.4% | 22% |
| Never shown at Start | 13% | 12% | 0% | 0% | 88% |
| Handed in or thrown away | 30% (44% of the truth) | 30% (81%) | 0% | 0% | 70% |
| Thrown down and picked up | not tried | 98% | | 1.9%, by 93 at most | 0% |
| Equipment put on and taken off | not tried | 65% | | 0.9%, by 1 | 35% |
| Everything | 7.7% | 7.0% | 0.3% | 0.5%, once by 100 | 92% |
| Everything, 40 places | 3.4% | 3.2% | 0.4% | 0.3%, by 2 at most | 97% |

- **A shop got worse** because of its 5 seconds: the model hunts on at once, and drops in that time count only from messages.
- **The one count too high by 100:** a stack moved between two places that were both covered since the tab opened.
- **Used, in the use tab:** 75% of the truth in the plain case, as before. Too high in 0.1% of the counts of four cases, by up to a stack (moves with 40 places, names that come and go, a covered coin, everything with 40 places), and in 0.8% where stacks are thrown down.
- **The mark** was right in 99 to 100% of its counts; 83% when the hunt went on while the bag was first shown, 73 to 74% when things were handed in (79% in the old model; about 40% on a joined tab until decisions 2 and 3).

## Stored recordings

Printed and kept: counts and item names only.

- **`gains-bright-2`:** two pieces told, 0 counted. This is a test, skipped without the recording.
- **`auto-session-20261204-105026`,** by hand, with the reader of the branch `inventory-part` in a copy outside the repository: the etc tab becomes whole with 2 rows between its halves, and no gain is
  counted where none was told. The use tab was seen whole too.

## Time

- **`Looks.see` for one picture:** with the inventory open 6 and 58 microseconds in the middle (the two recordings), 127 at most. Closed: 4 to 5.
- **After three hours** with the tab open and 1,200 messages: 43 microseconds a look, and 135 for all counts and marks at a drawing.
- **The made-up grinds in the suite:** 5 seconds of one processor. The full model: 4.5 minutes on 4 processes.

## Tests

- **New:** `tests/test_progression_bag.py` (99) and `tests/test_progression_looks.py` (26).
- **Not written before the code:** the rule came first, in the model. So each part was taken out by itself in a copy, 81 parts in all, and each time a test failed. 23 of them had no test at first and got one, and
  three more parts proved needless and went. With 15 broader breakages, each of the tests was seen failing.
- **A fault found by a test:** what a part showed after the whole tab replaced that tab's correction and did not add to it.
- **Result:** 277 passed and 2 skipped (the web library is not built in this worktree) in the tracker's near files; 324 passed in these two files and those that package and start the plugins.
  `check-rules` and `tcw validate` pass. No full run was made, and nothing ran on Windows.

## What the plan or spec got wrong

- Three parts of the old rule or plan made no difference and are gone: the time of an item that is missing from the tab, the lower limit of 0 for a whole tab (only an item seen to fall can end below its
  first look), and a note of the last picture seen in a shop.
- The spec's old numbers for a joined tab took the offset as known, and never moved a stack while the player scrolled.

## Open for the next steps

- **Step 4:** a bag needs a way to begin with the counts of a kept session. `Bag.start` is the time of Start; after a restart no mark can stand.
- **Step 5:** `Looks.seen(tab, since)` gives what the line at End needs. A place under a resting hand keeps a tab from being seen once more, so `Finish` and the 60 seconds matter.
- **Step 6:** what a part had more before the first whole look is left out once there is a whole look (too low only). The plan says how it could be kept.
- **After the merge with `inventory-part`:** the recording's test uses the reader's own value then; until that merge it says "whole" for the equip tab itself.
