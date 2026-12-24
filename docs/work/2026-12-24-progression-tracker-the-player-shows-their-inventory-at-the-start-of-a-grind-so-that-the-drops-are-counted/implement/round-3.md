# Implement round 3: mended after the code review

Branch `grind-inventory`, worktree `.claude/worktrees/grind-inventory`. Not merged. It answers the first reviewer's findings on round 2, which came as a message and not as a round file. What came after it, from the second
reviewer and on, is at the end; numbers and decision 6 above it are those of the first part.

## Autonomous decisions

Decided while mending, without the owner, and open to a change:

1. **What was thrown down in the use tab:** more left one stack between two pictures than anybody uses in that time (10 a second), the tab has as many fewer, and a message within 30 seconds tells of as many.
   "As many" gives or takes a tenth, since one can be used or gained in the same moment. This also holds for a part of a stack. All else that was told is a gain.
2. **A stack of 5 or fewer that is thrown down and picked up counts as gained** in the use tab, at two pictures a second. It cannot be told from the last arrows being shot and a small bundle found.
3. **One changed picture is enough to note that a stack left,** in every tab, as the tab may close right after. A look must confirm it.
4. **What was picked up again is taken off at once,** no longer at the next look. Before, the count was too high until then.
5. **`Not now` with no tab shown** also holds for another character, but not over a restart of LeafPeek: the choice is not saved.
6. **`browser-app` is told by the name of its data folder.** `State` has no `surface`, and nothing else that a plugin gets says it. A test takes the folder from `browser-app`'s own host.
   Were the folder renamed, the tracker would ask again, and that test would fail.
7. **The scale is 1 until the game is found,** so from a browser the line comes only once the size is known.
8. **The sum says `at least 0`** when nothing was gained and not all tabs were seen whole. "Seen whole" needs the top and the end to be joined.
9. **A half-written line stays in `sessions.jsonl`.** It is only closed off by a line break.

## What was mended

- **An archer's bundles** (`bag.py`): decision 1.
- **Slow drawings:** each name's messages have running sums (`Told`). What was seen to go is forgotten after 30 seconds. What was found before a shop is added up once. Notes of gains whose message never came are dropped too.
  `Session.items` and the saved items go through the counts once.
- **A half-written line** (`main.py`): the next one begins on a line of its own.
- **Asking, the sum, and a name in two tabs:** as the reviewer asked, with decisions 5 to 8.

`leafpeek/platform/`, the dependencies, the readers, the host and `web/` did not change. **Records:** the capability `plugins/progression-tracker`. **Documents:** spec, plan, README, design, compatibility, release notes.

## An archer's evening in a party

40 minutes, 30% of the messages missed, bundles of 15, bag shown at the start, in the middle and at the end. Truth / counted / messages alone:

| | 0 | 1 | 2 | 3 |
|---|---|---|---|---|
| Arrows, gained | 3045 / 2070 / 2070 | 3120 / 2235 / 2235 | 2805 / 2100 / 2100 | 2790 / 2025 / 2025 |
| Arrows, used | 4620 / 3645 / - | 4720 / 3835 / - | 4405 / 3700 / - | 4390 / 3625 / - |
| Horny Mushroom Cap | 515 / 515 / 337 | 481 / 481 / 330 | 464 / 464 / 312 | 489 / 489 / 355 |

- At no picture was a count above the truth, or a count of the use tab below what was told.
- **Who shoots on while showing the bag** has the arrows' used too low (1,590 of 4,645 in one evening), as their count is never read alike twice in a row.

## The rule's numbers

400 made-up grinds a case, before and after. All 67 cases are the same but these:

| Case | Too high, before | Too high | Ever too high, before | Ever too high |
|---|---|---|---|---|
| Thrown down and picked up, etc | 1.9% | 1.9% | 19.1% | 3.5% |
| The same, use | 1.2%, by 107 at most | 1.8%, by 76 at most | 17.2% | 5.2% |
| The same, equipment | 1.1% | 1.1% | 4.7% | 2.4% |

- **The use tab's case got worse, for a reason:** the old rule took any later message of several for the stack, also where no picture had shown it leave. That same guess lost the archers' bundles.
- **Ten new cases with arrows.** In the nine without throwing down, gained was below the messages in up to 25% of all counts, which is every count of arrows, and showed 10 to 62% of the truth. Now it is never below them.
- **Arrows thrown down and picked up:** 2.6% too high (1.0% before), for the same reason.
- In no other case of the use tab is a count below what was told.

## Time

Three hours with the bag open and a shop each half hour, for one drawing with its data for web pages, in the middle, on the Mac under load:

| | First half hour | Last, before | Last |
|---|---|---|---|
| Archer | 0.15 ms | 18.9 ms | 0.13 ms |
| Potions | 0.16 ms | 1.15 ms | 0.16 ms |
| Etc | 0.19 ms | 0.63 ms | 0.22 ms |

A test counts the steps of Python's code for a message and a look after ten minutes and after two hours, so it does not depend on the computer's load.

## Tests

- **Seen failing:** run against the code of round 2, 62 of the new and changed tests failed. The others hold rules that were right but untested, and were checked by breaking them.
- **Broken one by one:** 70 parts of the new rules in a copy. In the first go 20 were not noticed: they got a test, or were needless and went. In the second go six were not noticed: five have a test now, and one part was needless and went.
- **The three rules that broke unnoticed** (`ended` is the click's time, the second line regards `ended`, the file is cut back) have tests, and breaking each is noticed.
- **`gains-bright-2`** still gives 0.
- **Result:** the tracker's files, the two browser tests, and those of the overlay, the inventory, `browser-app` and the host pass, and only one test was skipped (it needs Windows). `check-rules` and `tcw validate` pass. No full run was
  made, and nothing ran on Windows.

## What the plan or spec got wrong

- **"One of several after a stack left its place"** took any fall of more than one for a stack that left. The made-up grinds had no thing that is used several at a time, so none of them showed it.
- **The spec said nothing of time.** It has a criterion now.

## Open

- **A shortened name** in a message is not matched with a stack that was thrown down, so picking that up counts as a gain. It was so before.
- **A stack thrown down in the first two seconds of a look** counts when it is picked up, as before.
- **Windows:** nothing ran there.

## After the second review

The second reviewer found eight ways to count wrong (A to H). `handoff-20261224T133742Z.md` has each with what was done, the numbers before and after, and what was decided on the way. What it left open was done on 24 December 2026 on the Windows computer:

- **Decision 6 is taken back.** The tracker no longer knows `browser-app` by the name of its data folder: only inside a web page does it not ask at the interface's normal size. In `browser-app` the line comes, with `Not now` beside it.
- **The 4 seconds for a message are what lowers "a shop" and "a pause".** The same grinds with 2 seconds: 68.8% and 74.8% right, with 4: 64.9% and 71.5%. The 4 seconds stay.
- **A scene with a forced order:** thrown down in sight, bag closed, picked up, then a shop. Of 1,600 counts each, none is too high in etc, and 0.4% (30 places) and 0.1% (40 places) in the use tab. Without the rule for what lies on the ground,
  41 of 240 in etc were.
- **One more fault, found by the breakages and mended:** a stack that was picked up again before a second picture lacked it counted as a gain, as the moment at which it left was moved to that picture. It is no longer moved when some of it is back.
  In the model that takes the use tab's "thrown down and picked up" from 1.6% too high to 1.4%, and the arrows' from 2.9% to 2.5%; nothing else changes by more than a tenth.
- **Breakages:** each comparison, condition and choice of `bag.py` and `looks.py` was broken in a copy, 544 in all, and the tracker's tests were run. 442 were noticed. Of the 102 others, 13 showed something that no test held and have one now, each seen to fail.
  By reading, most of the rest only move a limit by nothing (`<` for `<=`), save time, or repeat what another part does. A few were not looked into: they concern things without a name beside a resting hand, and a part of a tab that was seen after the whole.

**The model** (`plan/model/model.py 400`, now 123 scenes) gives the numbers in the spec. In etc no scene has more than 3.2% of its counts too high, which is the pause, there by 1 or 2.

## The third review

A fresh reviewer read everything since bd58b83c and found no fault in the newest change. What they found:

- **Mended: one drop counted twice, with the mark, after scrolling back up** in a tab of 40 places. Within 10 seconds of the first showing the other end's reading was the time of both the first and the newest look at the whole tab, so the
  drop's message counted as told before both. In 200 made-up grinds with 8 seconds of hunting there, 20 of 800 counts in etc were too high, all with the mark, and 6 of 1,200 pieces of equipment; now none. The fault was there since bd58b83c, and no
  scene scrolled back. Three do now ("40, back to the first end"). No other scene got worse by it, and some counts that were 1 or 2 too high on the way no longer are.
- **Mended: `items 0` without `at least`** where every message was missed and the tabs were first shown late, or again after a shop. The sum is now without it only if all three tabs were seen whole soon after Start, before any message, and
  without a shop or a pause since.
- **Mended after the full run:** the tracker asked by itself which system it runs on. `leafpeek.platform.in_a_web_page` says it now.
- **Mended after the Mac ran the reviewer's play (`sim2.py`, on the branch `bag-review-script`):** a stack without a name that got one while it was moved about looked like a new item, and once it had the mark with a count 58 too high. There is no
  mark any more once anything in the tab had no name for longer than a moment. In 3,000 grinds of that scene there were 2 wrong marks before, and none now; about one mark in five goes there, all in tabs with nameless things.

Left as they are, all rare:

- In that same scene, a fifth of the places without names and stacks moved all the time, 28 of 12,000 counts are still too high, by up to a whole stack, with `at least` and without a mark.
- A piece of equipment lands at the top while the end of a tab of 40 is first shown, is told, and one of the same name lies only at the end: 2 instead of 1, without a mark.
- If `current.json` cannot be written during the wait at End, the wait is cut from 60 to 10 seconds, and if it never can be, it did not end within 600. That is older than this work.
- A bundle that has just dropped is thrown down, and an equal one drops within the same second: 15 instead of 30. The pictures cannot tell the two apart.
