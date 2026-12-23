# Implement round 1: read each picture faster, second round

Branch `read-faster-2`, worktree `.claude/worktrees/read-faster-2`. Nothing under `leafpeek/platform/` and no dependency changed. It answers no rejection.

## What was done

| Plan step | What |
|---|---|
| 0 to 8 | As the plan says. The handoff of 2026-12-22 lists the commits. |
| Memory's limit | At most 10 MB for one engine, keys and answers of all steps counted in bytes (`kept.MOST_BYTES`), with tests |
| 9, for the raised goal 2 | One look-up for all finders; colour rules that test the channels first; the dot's corners; counts worked out once for all digits |
| 10 | The proof and the times, below, on the final code (6a13360e) |

## The proof (criteria 1 to 3)

Old is 73bf81fc. The new code ran with a memory that works every kept answer out again and compares.

| Set | Pictures | Values | Differences |
|---|---|---|---|
| The kept pictures, and the recordings among them again by the browser's rules | 2,065 | 41,300 | 0 |
| Whole recordings in order, two of them also by the browser's rules, and the 400 player shop pictures | 3,397 | 67,940 | 0 |
| Each twice, reversed, shuffled | 2,345 | 46,900 | 0 |
| Single pixels changed in windows of shops and the inventory | 5,759 | 115,180 | 0 |
| The 1,305 kept pictures in the browser (Pyodide) | 1,305 | 26,100 | 10 reasons, all excepted by criterion 1 |

- Areas and events are the same in every set.
- The 10 are `failed` before and `not_open` now, in two pictures where 32-bit NumPy refused the old near search.
- 314,782 answers came from the memory and were worked out again: 0 were wrong.
- The proof can fail. With a key that forgot the three lowest bits of each pixel, or the last 8 columns, both the comparison and the checking memory reported differences.

## Times (criterion 5)

Milliseconds for one picture, old and new in turn over the same pictures in their order. Load 5 to 12. P95 is the time that 95 of 100 pictures stay under. The first picture of each sequence is left out.

**Browser** (Pyodide in Chromium without a window, on the Mac)

| Screen | Pictures | Median | P95 | Goal at p95 |
|---|---|---|---|---|
| Player shop, all | 202 | 108 → 45 | 143 → 60 (-58%) | -50%, met over all |
| – with the inventory open too | 107 | 122 → 44 | 146 → 58 (-60%) | met |
| – alone | 95 | 89 → 48 | 106 → 62 (-42%) | **missed** |
| Description | 803 | 146 → 55 | 396 → 81 (-80%) | -40%, met |
| NPC shop | 241 | 318 → 54 | 401 → 79 (-80%) | at most 110 ms, met |
| Inventory | 205 | 111 → 31 | 134 → 50 (-63%) | -25%, met |
| Status bar only | 62 | 76 → 37 | 85 → 44 (-48%) | -25%, met |

**Desktop**

| Screen | Pictures | Median | P95 |
|---|---|---|---|
| Player shop | 202 | 40 → 19 | 59 → 27 |
| Description | 803 | 58 → 24 | 128 → 36 |
| NPC shop | 241 | 112 → 22 | 134 → 33 |
| Inventory | 205 | 40 → 12 | 66 → 24 |
| Status bar only | 62 | 21 → 12 | 25 → 18 |

What to know about these numbers:

- **Real and made pictures.** The player shops, 284 of the descriptions and 14 of the NPC shops are pictures that browsers sent. The rest are the owner's recordings, changed to what Chrome on a Mac sends (`tests/chrome_like.py`).
- **The real descriptions alone** (all over player shops) went from 171 to 80 ms (-53%) and from 126 to 65 ms (-48%) at p95.
- **A player shop alone misses the half** (-42%). None of the 202 pictures has a description open; those count under "Description". What parts them is the inventory: where it is open too, its slots repeat and there is
  more to save. Both sets of pictures say the same: -41% for the 66 of the larger one, -42% for the 29 of the smaller.
- **The gain of each part of step 9** is not listed in this round. Round 2 measured each alone; the table is in the spec.
- **A window just opened** gains least: the one NPC shop picture over 110 ms (131) is such a one.
- **A slowed processor was not tried,** nor Windows.

## The memory, measured

- The most it held at any time was 9.5 MB. In the long session it held 390 answers: 7.34 MB by its own count, 7.03 MB really freed when emptied (Python's `tracemalloc`).
- What 10 MB costs in time against a larger limit was not measured. On these sequences the highest was 9.0 MB, so the limit seldom had to act.

## What the plan and spec got wrong

- **Goal 2 needed more than the memory.** With the plan's steps alone, the player shop's p95 fell by 20% and the description's by 17%. Step 9 was added.
- **Measuring old and new in two pages of one browser is unfair:** the page behind gets less of the processor. Both now run as workers of one page, and the old code against itself differs by 3% or less at the median.
- **The minimap's title** was taken out and put back. The first measurement had no picture with a full title, where it saves 10 ms of 44.
- **Left out because it gained under 2 ms:** ruling letters out by their first column.

## Tests and records

- 3,657 passed and 36 skipped in the files for what changed, 17 timing tests passed, `check-rules` and `tcw validate` pass. The full suite was not run here.
- Each new test was seen failing without its change.
- `docs/design.md` 6.2, 6.4 and the review history, the spec and the plan are updated. No capability or taxonomy record changes.

## Scripts

In `resources/scripts/`. They write checksums, reasons and times only.

- `mksets.py`, `proof.py`, `checking.py`, `compare.py`: the proof. `same.py`: the rewritten rules against the old ones on made-up pixels.
- `made.py` or `folders.py`, then `pairs.mjs` (browser) or `pairs.py` (desktop), then `table.py`: the times. `memory.py`: the memory.
