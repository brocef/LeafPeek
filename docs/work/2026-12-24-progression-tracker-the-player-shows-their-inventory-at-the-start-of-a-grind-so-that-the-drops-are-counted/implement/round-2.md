# Implement round 2: the tracker counts from the bag and asks for it

Branch `grind-inventory`, worktree `.claude/worktrees/grind-inventory`. Not merged. Steps 4, 5 and 6 of the plan are built, so all of the plan is. It answers no rejection.

## Autonomous decisions

Decided while building, without the owner, and open to a change:

1. **The mark is rare for who starts under attack.** The spec wants the bag shown before any message. So in an evening that starts with monsters attacking no count ever says `checked in your bag`, though the counts are right to 0 to 2.
   Not loosened: in the made-up grinds a mark is wrong in 17% of such starts.
2. **A resting hand after End:** what it covers is taken from the look before when nothing may have been moved, at most 10 places. The things under it are left alone. Beside an empty place under it a look only raises counts, and then
   there is no mark: more may lie there. Before End nothing of this holds.
3. **A tab counts as seen once more** when a look at it was made after the click, also if it remembers a covered place. Before, each place had to be read after the click.
4. **No mark for what a hand has covered for more than 10 seconds.** More may have come whose messages were missed.
5. **A shortened name in a message** (63 beginnings in the use tab fit several items) counts with the one thing in the bag that it fits. Where it fits several, only what the bag does not show stays under it. Nothing is renamed for
   good, so a second such thing that turns up later is not counted twice.
6. **What the top or the end had found** before the tab was first whole is kept with that look and added from then on.
7. **After End only tabs seen since comparing last began are asked for.** A look at another would be a first one and tell nothing. A shop in that minute ends the wait.
8. **After a shop with nothing ever shown** the line is the one of the start, as "again" would not be true.
9. **Another character is asked for too,** and may have a tab of another size.
10. **Several tabs with nameless things** share one line: `Things without a name here: use 1, etc 4. Their drops count only from messages`.
11. **One name in two tabs** (Leaf is an etc thing and a hat) is one entry in the file with both under `tabs`, since the version before would lose one of two entries.
12. **An old item without a tab** is saved as it was until a tab was seen.
13. **`ended` in the file is the time of the click,** no longer that of writing.

## What was built

- **Step 4:** `Session` has a bag for each tab, `Session.items` is worked out from them, and the rows say how sure a count is. Counts are worked out only after something changed.
- **Step 5:** the asking line, `Not now`, the wait at End with `Finish`, and an ended session after a crash in it. If LeafPeek stops between writing the two files, no second line is written.
- **Step 6:** `Bag._join`. `model/joined.py` is gone, and `model.py --apart` still tries the rule without joining.

`leafpeek/platform/`, the dependencies, the readers and `web/` did not change. **Records:** the capability `plugins/progression-tracker`. `reading/inventory` was changed with step 1.

## An evening through the tracker

`tests/test_progression_evening.py`: Start under attack, bag shown, 20 minutes with 30% of the messages missed, etc open for two seconds in the middle, bag shown, all caps and shells sold and 100 potions bought, bag shown, 6 minutes more, a
death, End with the bag shown. The four seeds, as truth / with the bag / messages alone:

| | 0 | 1 | 2 | 3 |
|---|---|---|---|---|
| Horny Mushroom Cap | 309 / 308 / 220 | 290 / 289 / 209 | 313 / 312 / 224 | 337 / 336 / 240 |
| Snail Shell | 266 / 264 / 187 | 245 / 245 / 162 | 257 / 257 / 174 | 239 / 238 / 171 |
| Tree Branch | 43 / 43 / 32 | 59 / 59 / 42 | 48 / 47 / 39 | 68 / 68 / 49 |
| Bronze Aroa Boots | 7 / 7 / 6 | 12 / 12 / 9 | 8 / 7 / 6 | 8 / 8 / 4 |
| Blue Potion, gained | 46 / 31 / 31 | 61 / 38 / 38 | 44 / 29 / 29 | 45 / 27 / 27 |
| Blue Potion, used | 167 / 151 / - | 172 / 146 / - | 143 / 123 / - | 146 / 126 / - |

- At no picture was a count above the truth. What lacks came while the bag was first shown, or between it and the shop.
- **When nothing comes while the bag is shown,** every count of what is only collected is right, and etc has the mark until the first sale.
- **Without ever showing the bag** the rows and counts are those of the messages alone, as before.
- **Made-up grinds through the tracker** come to the very counts of the rule by itself, in ten kinds of grinds and three tabs.

## The rule's numbers

400 made-up grinds a case, things only collected. What differs from round 1; all others are the same.

| Case | Right, round 1 | Right | Too high | Too low |
|---|---|---|---|---|
| Hand and descriptions in the way | 69% | 74% | 0% | 26% |
| 40 places, stacks moved | 89% | 91% | 0% | 9% |
| 40, hand, covers, moves | 41% | 45% | 0.1% | 55% |
| 40, names come and go | 64% | 67% | 0% | 33% |
| Open all the time, moves, hand | 97% | 96% | 0% | 4% |
| Everything, 40 places | 3% | 5% | 0.4% | 95% |

- **Used, in the use tab,** is too high in up to 0.2% of the counts of a case (0.1% before), by at most 31 in the cases with 40 places: a stack carried between the halves before the tab was first whole looks used.

## Time

- **A drawing:** 5 microseconds when no tab was ever seen, 4 with the inventory closed after it was seen, 0.2 ms at a new picture with it open.
- **After three hours,** with 1,200 messages and 12 shops: 0.07 ms closed, 1.1 ms open. Measured on the Mac; in the browser's Python it was not measured.
- **`current.json`:** about 100 bytes an item, no look and no message.

## Stored recordings

Counts and item names only. Through the engine and the whole tracker, by hand:

- **`gains-bright-2`:** the two own pieces that were dropped and picked up count 0. Its 18 other messages count as told.
- **`auto-session-20261204-105026`:** the etc tab becomes whole with 2 rows between its halves. No message was told and nothing is counted.

## Tests

- **New:** `test_progression_counts.py`, `test_progression_asking.py`, `test_progression_evening.py` and their helper `shown_bag.py`; more in `test_progression_bag.py`.
- **Seen failing first:** steps 4 and 5 and joining, before their code. Tests that passed at once were checked the other way round: 126 parts of the rules were each broken by itself in a copy. 33 breakages were not noticed at first.
  31 of these have a test now that notices them, and two parts were needless and went. One of the 31 looked needless too; taken out, it made a count 20 too high in the made-up grinds, so it is back.
- **Changed tests:** tests of the host expect the third button. The overlay's packed layout test has the tracker say `Not now`, and runs a second time with the line there.
- **Result:** 1,938 passed and 1 skipped (it needs Windows) in the tracker's files and those of the host, the overlay, the inventory, the Debugger, the web library and the built app. 15 passed in
  `test_reader_in_browser.py` and `test_kept_in_browser.py`, none skipped; the web library was built for them with a sibling worktree's packages. `check-rules` and `tcw validate` pass.

## What the plan or spec got wrong

- **"A session without a tab seen keeps today's rows"** is true of the rows, but the asking line stands above them until `Not now` or five minutes.
- **The line takes room on the overlay:** 3 lines more. With every plugin open in a small window another card can fold for that time.
- **"Each tab seen before End"** would have asked for tabs that can tell nothing any more (decision 7).
- **`joined.py` lost what a half had found** before the tab was first whole, which made a count fall when the player scrolled.

## Open

- **From a browser at normal size** no inventory is read, and the tracker cannot tell: it asks all the same.
- **A nearly empty larger tab** has fewer than 3 names in both halves and stays in parts, so new things in it count only from messages.
- **Windows:** nothing ran there. No full run was made.
- **For the owner's QA:** whether both ends are read in time when a player is asked for them.
