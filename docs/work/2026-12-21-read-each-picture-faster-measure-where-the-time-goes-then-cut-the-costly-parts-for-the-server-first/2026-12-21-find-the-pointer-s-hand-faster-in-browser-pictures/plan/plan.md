# Plan: find the pointer's hand faster in browser pictures

The spec's design C: a quick test (`_may_fit`) that only rules out forms no placement could fit, then today's tests unchanged
(`_fits`). Steps run in this order; the named tests pass after each.

## Step 1: tests that compare with today's search

**Creates** `tests/test_pointer_browser_search.py`.

- `searched_as_before(area)`: today's browser branch of `search`, copied from `leafpeek/builtin/pointer.py` at 60b6d706 (lines
  179-235, the browser parts only), using `pointer`'s own helpers (`_forms`, `_inside`, `_near`, `_padded`). Its docstring names
  the commit.
- Made pictures:
  - the inventory window (`test_inventory.window`, with a few items and counts);
  - a player shop's counts column (`test_player_shop_browser.drawn`, cut with `player_shop.COUNTS`);
  - each form searched in a browser pasted on each, at seeded random places from −31 to the window's far edge (so some are cut
    by each edge), sent through `chrome_like.through_browser` at each of `chrome_like.STARTS`.
- Tests:
  - **criterion 1:** `search` equals `searched_as_before` on every made picture, and on the same windows with no hand, a flat
    pale area and the kept item pictures;
  - **criterion 1, noise:** the same with `cv2.matchTemplate` wrapped to push each result off by up to 1e-4. The push depends only
    on the result's shape and the place in it, so the same call gets the same push in both searches, and a placement gets a
    different push over a different box, as on Windows. `pointer._inside` and `pointer._fewest_inside` are cleared before and
    after, so no pushed value stays cached;
  - **criterion 2:** a sequence with the hand at far corners, outside the window and back; each result equals the copy's, and so
    does each when the sequence is searched in reverse;
  - **criterion 3:** marked `owner_data`; skipped without `browser-check` in the owner's data folder. Reads a sample (every
    picture where a hand was found when the spec was measured, and every 20th of the rest) with `analyse(..., browser=True,
    font_set="windows")`, keeps every area handed to `search`, and compares each with the copy.

**Done when** the file passes on today's code (the copy is today's code, so it must).

## Step 2: the quick test

**Changes** `leafpeek/builtin/pointer.py`:

- the browser branch of `search` calls `_browser_placements` for each form, with a per-search `way` that says whether the quick
  test still runs;
- `_browser_placements` runs the quick test while `way` says so, then today's branch unchanged, except that test 1's correlation
  is handed in when the quick test made it; once a form passes the quick test, the forms left skip it;
- `_may_pass_by_outline`: the outline over the whole area, then test 1 counted (`_counted`, at most FEW_TO_COUNT placements) or
  correlated, then test 2 counted, each with the margin SURE;
- `_may_pass`: the outline and the colours counted at given placements, with the margin;
- `_near_mask`: each colour's padded mask, made once a search;
- `FEW_TO_COUNT = 256`, `SURE = 0.125`, each with a comment giving its reason.

**Changed in the implement round:** the plan first had `_may_fit` and `_fits`, with the quick test for every form. Measured, that
made pictures with the hand over the inventory 28% slower, so the quick test now stops for a search once a form passes it.

**Adds** to `tests/test_pointer_browser_search.py`:

- **criterion 4:** on the made counts column with no hand, at each start, after one search of that size, `search` calls
  `matchTemplate` at most twice per form searched;
- FEW_TO_COUNT at 0, 256 and 1,000,000 for criterion 1's made pictures (parametrized), so each way of `_may_fit` is used;
- `_counted` equals `matchTemplate` at every placement of random masks;
- **criterion 5:** marked `timing`, the best of 5 searches of the made counts column under 20 ms.

**Done when:**

- the file passes;
- criterion 4's test fails with today's `pointer.py` (checked by putting it back for one run);
- the equality tests fail when the quick test is broken on purpose (SURE at −1, which rules out forms that fit).

## Step 3: the existing tests and checks

**Runs** (criterion 7), with `pytest -q -p no:cacheprovider`:

- `tests/test_pointer_hand.py`, `tests/test_one_pointer_finder.py`;
- `tests/test_shop*.py`, `tests/test_player_shop*.py`;
- `tests/test_inventory.py`;
- `tests/test_descriptions*.py`, `tests/test_description_font.py`;
- the new file.

Then `leafpeek check-rules leafpeek/` and `tcw validate` (criterion 8). Counts are recorded before (on 60b6d706, run the same
way) and after.

## Step 4: measurements

Scripts in the scratchpad, not the repository (criterion 6). One run at a time, nothing else heavy.

- **All owner's areas** (criterion 3, in full): run `analyse` on all 546 pictures in `browser-check` with today's code, keep every
  area handed to `search` and its result (697 areas); then compare the branch's `search` with today's on each.
- **Search time per picture:** those areas, today's `search` (loaded from 60b6d706's `pointer.py`) and the branch's alternating
  in one process, at least 5 rounds; each set's median and range.
- **Reading time per picture:** `analyse` on the 80 pictures of the parent's Measurement 1, alternating today's and the branch's
  `search` in one process, at least 5 rounds; median and range.

**Done when** the counts column is at least 1.5 times faster per area, and no set is slower by more than 10%, and only a set
with the hand over the window is slower at all (the spec's criterion 6, as changed in the implement round).

## Documentation Sync

Evaluated each entry:

- `docs/design.md` [Design-Decision]: **fires**. The paragraph at line 740 says the measured ways to make the hand's search
  cheaper would change a find or save nothing. Add a sentence: in a browser's pictures a quick test now rules out forms that no
  placement could fit, with a margin so that every placement it leaves is decided by today's tests (this work item).
- `docs/compatibility.md` [Compatibility]: does not fire; nothing about what works changes.
- `docs/release-notes/upcoming/` [User-Visible]: does not fire; an internal speed change, with the same readings.
- `README.md` (all three), `examples/`, `docs/plugins.md`, `docs/displays.md`, `CONTRIBUTING.md`, `AGENTS.md`,
  `docs/recordings.md`, `docs/game-data.md`, `docs/items.md`: do not fire; no interface, command, workflow, recording, table or
  item-picture change.

## Step 5: the round's record

**Writes** `implement/round-1.md`: what changed with file and line, the test counts before and after, the measurements, any
departure from this plan.

## Verification (what the tests cannot check)

- **Windows and a Linux server.** The noise test simulates `matchTemplate` results off whole numbers; the real OpenCV builds
  there are not run here. The suite on the Windows PC runs the same tests.
- **The time saved on a server** is measured on this Mac only.
- **The owner's real play** through a browser share: the QA plan.
