## Steps

1. **Measure where the frame's time goes.** Scripts in the scratch folder time `analyse` on the test's frame and
   `pointer.search` inside it, then the parts of the search. Done when the numbers in the spec's Problem are reproduced.

2. **Write the comparison test** (spec criterion 1): `searched_in_full` and
   `test_the_first_test_finds_what_a_search_in_full_finds` at the end of tests/test_pointer_hand.py. It passes against the
   code as it is (nothing to compare yet differs), so it is shown red in step 4 by breaking the new code.

3. **Add the first test** in leafpeek/builtin/pointer.py: `_fewest_inside`, `_regions`, `_exact_candidates`; `search` calls
   `_regions` once and `_exact_candidates` per form in the game's pictures; the browser branch keeps its own code. Update
   `search`'s description of its stages. Done when tests/test_pointer_hand.py, tests/test_one_pointer_finder.py and
   tests/test_shop_recording.py pass.

4. **Show the new test can fail.** Raise `_regions`' threshold by one, run the new test (red); restore. Drop the cut to each
   box's own group, run it (red); restore.

5. **Compare on recordings** (criterion 2) and **time** (criterion 3) with the scratch scripts.

6. **Load** (criterion 4): a loop of the 50 ms test, with timings, while the full suite runs. Then the full suite,
   `tcw validate` and `check-rules` (criterion 5).

## Documentation Sync

Every entry in `tcw work docs` was checked. None fires: no command, exported name, plugin interface, display or recording
practice changes; the design's 50 ms reader limit (docs/design.md, "Time limit") is unchanged and still met; what is found
does not change, so no compatibility row moves; and a quicker search with the same results is not something a player or
plugin author would notice, so [User-Visible] does not fire.

## Verification

The browser branch is not changed and not re-measured. Windows is not timed here; the code uses only OpenCV and NumPy calls
that behave the same there.
