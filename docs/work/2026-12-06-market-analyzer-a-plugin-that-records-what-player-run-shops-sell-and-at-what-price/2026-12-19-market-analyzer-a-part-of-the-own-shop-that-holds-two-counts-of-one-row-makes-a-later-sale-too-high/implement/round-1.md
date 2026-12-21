# Implement, round 1

Branch `two-counts`, worktree `.claude/worktrees/two-counts`. Last code commit: 3bdd2bf2. It answers no rejection.

Open: the orchestrator measures times and runs the full suite. The QA plan is in the spec and is not posted yet.

## What was done

1. **Tests first** (`tests/test_market_own_rows.py`, 15 tests). With the old code 13 of them failed, among them those for criteria 1, 2, 3 and 7.
2. **Rows known through their counts** (`visits.py`). `Stack` holds a row's first count and its newest one. `Visit.match` gives a picture's rows to the stacks. `steady` is gone.
3. **An item a part is unsure of** (`Rows.unsure`). This rule is not in the spec as it was accepted; see below.
4. **The last place in view** (`rows_moved_up`). A row of an item that has several may have come up from below the view.
5. **Documentation:** `docs/design.md`, the release note, the capability's gaps and the spec's amendment. `docs/compatibility.md` did not change, since what is read on each system is the same.

`main.py` and the stored records were left alone.

## Tests

Five test files of the Market Analyzer: 296 passed, none failed; 281 of them are the tests there were before, unchanged. The full suite was not run. `check-rules` and `tcw validate` pass.

Each of 17 rules was broken once, in a copy outside the repository. Every break makes at least one test fail. One made none at first, and its test was added.

Criterion 3's 1,460 orders, 4,672 orders of a stack that is also added to, and 40 made-up shops with fixed seeds run without a store. The new file takes part in the 296 tests above, which ran in under two seconds.

## Made-up shops, with the code as built

400 shops of each kind, the same seeds before and after. Each cell is items recorded / too many / shops with too many.

| Kind | Sold | Before | Now |
|---|---|---|---|
| Short, only sales | 5,632 | 4,046 / 4 / 3 | 5,290 / 0 / 0 |
| Short, put in and taken out | 8,429 | 5,452 / 4 / 1 | 7,157 / 0 / 0 |
| The same, equal stacks | 8,614 | 5,017 / 30 / 10 | 5,505 / 2 / 1 |
| Long, only sales | 13,640 | 7,621 / 0 / 0 | 9,994 / 0 / 0 |
| Long, put in and taken out | 9,647 | 5,009 / 3 / 1 | 6,497 / 0 / 0 |
| The same, equal stacks | 9,868 | 4,791 / 46 / 15 | 4,282 / 0 / 0 |
| **All six** | 55,830 | 31,936 / 87 / 30 | 38,725 / 2 / 1 |
| Long lists that are also scrolled (4 kinds) | 47,239 | 19,182 / 88 / 36 | 24,199 / 8 / 3 |
| Harder, each item once (6 kinds) | 54,409 | 22,420 / 138 / 47 | 38,268 / 0 / 0 |
| Harder, equal stacks (6 kinds) | 55,336 | 22,368 / 176 / 70 | 27,820 / 98 / 30 |

"Harder" means a bar read 3 times in 10, a shop that is opened again, or a character's name that is read late.

**The 98 items still too many in the harder kinds with equal stacks were not sorted one by one.** So it is not known how many of them come from a stack that was taken out and how many from something else.

Real rows that two pictures in a row showed but the part does not list: 97 before and 157 now in the six kinds; 1,770 before and 2,912 now in the scrolled ones.

## Real pictures and other records

- Over the 1,890 pictures: 85 visits, 682 listings and 1 sale, before and now, and every stored row is the same.
- With every shop taken as another player's (85, 690, 1), every stored row is the same. So it is for 800 made-up shops shown as another player's.
- With every shop taken as the own one (85, 338, 1), every stored row is the same too, in the same order.
- Started again half way with records of the old code, over the six kinds: 3 items too many in 2 shops, as many as when the new code runs from the start.

## What the plan and the spec got wrong

- **"Stock only falls" could make a sale too many when it is wrong.** One stack at 3, raised to 4, sold down to 1 and raised to 2 gave 4 sales where there were 3. A part now counts no sale of an item of which it
  holds more rows than any one picture showed. It costs 3 recorded items over the six kinds, and 1,704 in the scrolled ones. The spec and the plan say so.
- **The order of stored rows.** The trial gave a picture's rows to the stacks from the highest count down and stored them in that order. The built code keeps the order in which rows were first seen, so nothing changes there.
- **A mistake of mine that the comparison with the trial showed:** a row split off from another was not offered to the same picture, so 5, then 3, then both in one picture made three rows. It has a test now, and the
  built code gives the trial's figures in all 22 kinds.

## Records changed

`plugins/market-analyzer`, as `capabilities.yaml` says: its gaps. Its description and the taxonomy did not change.
