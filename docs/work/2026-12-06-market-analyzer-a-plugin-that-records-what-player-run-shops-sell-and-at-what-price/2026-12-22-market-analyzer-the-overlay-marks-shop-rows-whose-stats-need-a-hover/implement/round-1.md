# Implement round 1

Part 2, steps 1 to 4 of the plan, done on the Mac on 2026-12-23 on branch `later-visits` (worktree `.claude/worktrees/later-visits`), from 5d6a301e. Step 5, the web page, is
not built: another round does it, with `README.md`, `docs/plugins.md` and `docs/compatibility.md`. Part 1 was built on `checks-by-slot` before this folder had a round.

## Step by step
1. **Comparing lists** (174493f3): `MA/later.py` with `Shown`, `Earlier`, `changed`, `ways`, `origins` and `taken_over`, and `tests/test_market_later.py` with every row of the plan's tables.
2. **Measured before anything used it:** below.
3. **Storing** (074d8889): `Store.earlier`, the index `checks_by_visit`, `Check.sold_since` and `Checks.before`.
4. **In play** (326c7d94): `later.follow` keeps a visit's checks up to date, `Checks.over` holds those taken over, and `_remember` in `MA/main.py` asks the store.
5. **Documents** (08eaa695): the design, the release note, the capability `plugins/market-analyzer`, the term `equipment-check`, and the spec and plan where the build changed them.

`MA/hovers.py` was not touched.

## Measured
**The same rule:** in the model of review round 6 the code gave the model's own answer in each of 426,218 comparisons (seed 5) and 425,961 (seed 7, after the last change to the rule).
Of 100 rows hovered before, those that ask again; of 100 checks taken over, the wrong ones (seed 5, the round's in brackets):

| Alike rows, all changes | 4 visits | 30 visits |
|---|---|---|
| rare | 3.1; 0.02 (2.8; 0.01) | 4.8; 0.38 (5.1; 0.42) |
| common | 4.7; 0.16 (4.8; 0.19) | 7.9; 1.03 (6.9; 0.95) |
| every row | 13.6; 1.78 (12.9; 1.53) | 16.4; 4.12 (16.9; 4.19) |
| every row, 1 in 5 set up anew | 23.2; 11.68 (23.7; 11.16) | 26.0; 20.03 (24.2; 19.07) |

**Speed,** 150 visits, the worst of four rates of change: 4.2 ms for 20 rows, 164 ms for 96 (the round: 4 and 171). `Store.earlier` in a made-up database of 36,500 other visits: 4.5 ms for 20 rows and
20 ms for 96 (4 and 13), 48 ms for 1,500 visits (42). It is asked once for a visit.

## Tests
- `tools/test.py`: 11,523 passed and 156 skipped, then the timing tests, 141 passed and 2 skipped; exit code 0.
- **Each rule was taken out by itself** in the final code, 61 of them, and a test failed each time. Doing so on the way showed several gaps in the new tests, which were closed, and two conditions in the store that could
  decide nothing, which were removed.
- **An older LeafPeek** (bb8ec8c1) wrote a visit into a copy: `checks` and `slots` stayed as they were, and the piece it saw at another price asks.
- **The owner's records on the Mac,** two copies: both open in 2 ms, with every visit and listing. They are older than the first hover, so they hold no check. 13 of 193 visits have an earlier one of the same title and
  map; `Store.earlier` took 0.08 ms at most. With an invented check for each piece, 17 of 18 rows that were listed before and are the only one alike have theirs, and the 4 alike ones ask.

## What the plan or spec got wrong
- **A stale page gave wrong checks.** After a removal on page 1, a page 2 that nobody looked at again was stored under its old numbers. With an alike piece put up later, two pieces got the stats of others. It is left out of
  `slots` now, and its checks have no number.
- **A sold check without a slot could go to another piece:** cleared from a slot at `7?`, it counted for an alike one that sold later. Left out where the visit has slots. Of two checks without a slot that fit one row neither is taken.
- **In a shop of two pages, page 1 is not certain at once:** the row that moved up to it asks until the last page is seen. The model does the same.
- **Two rows of the plan's table did not test their rule,** "the shop shrank" and "a page not seen": with all pieces different, a shop set up anew gives the same. Each has a second one with two alike rows. "Two that it can be" is new.
- **An earlier visit is not asked for while a finished one waits to be written:** it could be the one that speaks against a check.

## Left open
- **A visit whose title was never read** is passed over, as the plan says, and so cannot speak against a check. Tried: `A C B` hovered, then `A C` with the title not read, then `A C B` with a new B, which gets the old one's check. With the title read it asks. Letting such a visit speak
  against checks, without giving any, would close it.
- Not tried on real hovers, nor on Windows.

## Records changed
The capability `plugins/market-analyzer` (description and Gaps) and the term `equipment-check`. No rejection is answered.
