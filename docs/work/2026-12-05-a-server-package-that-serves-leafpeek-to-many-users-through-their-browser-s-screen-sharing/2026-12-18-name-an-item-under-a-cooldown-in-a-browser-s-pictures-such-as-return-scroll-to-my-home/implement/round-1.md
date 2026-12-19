# Implement round 1

On branch `browser-cooldown`, worktree `.claude/worktrees/browser-cooldown`. Not merged.

## What was done

- **Step 1.** `tests/test_browser_cooldown.py` and ten real slots on cooldown in `tests/fixtures/cooldown/`, with Green Hawkeye, which
  LeafPeek does not ship.
- **Step 2.** `slots.cooldown_top` and `slots.count` for a browser's picture, `items.nearest_cooled`, and `inventory.nearest`, which the reader
  and `name_learned` both use.
- **Step 3.** The rule broken on purpose, in a copy (below).
- **Step 4.** The spec's measurements again, with the repository's code.
- **Step 5.** `tasks/cooldown-browser.yaml`.
- **Step 6.** `docs/design.md`, `docs/items.md`, `docs/compatibility.md`, the release note, and the record `reading/inventory`.

## Results

- **Real slots:** all ten read with their name and own capture's count, from all four starting points.
- **Known items under a band**, shipped and learned pictures together: rows 1 to 18, 12,568 of 13,608 named; rows 19 to 31, 9,561 of 9,828.
  0 wrong.
- **Counts** drawn under the band, in rows 1 to 18: 29,022 right, 319 not read, 0 wrong; with the slot cut off at 30 pixels, 24,728 right,
  4,443 not read (the cut-off 2000 among them), 0 wrong.
- **The hand** at 76,290 places, all nine forms: 0 wrong names, 0 wrong counts.
- **Own capture** on 3,923 slots (every distinct recorded one and every learned picture), whole and cut off: nothing changed.
- **A browser's copies** of 7,604 recorded slots: only the real slots on cooldown changed. Chrome's own 661: nothing changed.
- **Tests:** 724 passed: cooldown, inventory, items, learning, shops, browser, pointer, engine, tasks and web library. `check-rules` and
  `tcw validate` pass. The whole suite was not run; the orchestrator runs it.

### Time

Milliseconds for one inventory, old and new in turn, ten runs of each; the middle of the runs. Nothing else of this work was running.

| Inventory | Reader, old | New | Learned items' step, old | New |
|---|---|---|---|---|
| Full, no band | 34.15 | 34.25 | 4.41 | 4.61 |
| Full, one band | 33.59 | 34.09 | 4.43 | 4.79 |
| 8 unnamed slots, no band | 29.97 | 30.25 | 4.40 | 4.60 |
| 8 unnamed slots, each with a band | 29.96 | 30.92 | 4.41 | 5.77 |

The first version was too slow: the learned items' step took 9.3 ms more in the last case. The learned pictures are now darkened once, when their
list is read, and the band is looked for on bytes. The quicker search gave the same answer on 42,635 slots.

### Seen failing

33 of the first 37 tests failed before the code. For what must stay:

| Broken on purpose | Tests that failed |
|---|---|
| The check of brightness taken out | 12: 11 and 17 read as 1, and the hand's places |
| 30 pixels off allowed | 1: Green Hawkeye named Blue Hawkeye |
| No look for the empty colour below the band | 1: a band-coloured row in an item without a band |
| The band's colour within 16, one pixel | 15, with the one for a false band |
| 32 off allowed in the band | 29 |
| The gap to the next picture not asked for | 2 |
| Learned pictures not compared under the band | 2 |
| The hand's mask not looked at | 0, so a test of the mask alone was added |

## What the plan or spec got wrong

- **A count cut off at the window's edge.** In the last column 2000 was read as 200 under a band. The spec had not looked at cut-off slots. A
  check for a cut-off digit was added, and the spec says so.
- **The table of named items** was 72 and 57 too high. The prototype named Blackbull's Deed to the Land, whose picture is the one all Greater
  scrolls share and so names nothing, and it left out the check for the mouse. The spec has the numbers of the real code.
- **The band's colour** is (99, 122, 132) in the game, but the known rule gives (100, 122, 132), and that is what the limit is measured from.

## Records

- `reading/inventory`: items on cooldown are named from a browser too.

## Autonomous decisions

- **The check for a cut-off digit was added** though the spec did not have it, since goal 2 is that no count is wrong.
- **The fixtures are the owner's own slots**, 32 x 32 pixels each, with an item and a count and no name. So criterion 1 is tested everywhere.
- **The hand's mask is looked at** though the check of brightness found every place in the sweep too. It costs nothing, and does not depend on how
  dark a browser makes the outline.

## Left

- `tasks/cooldown-browser.yaml`: pictures of a band from a real browser.
- Own capture reads 2000 as 200 in the last column under a band too. That is in the item of 2026-12-19 about the short count.
- The QA plan is at the end of the spec, to be posted by the orchestrator.
