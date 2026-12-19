## Steps

1. **Show the gaps.** With a pytest plugin kept outside the repository, which puts in the delays and defects of criteria 1 to 3
   and prints the order of events, run the two tests as they are. No file in the repository changes.
2. **The slow report.** In tests/test_collecting.py, move `HeldMove` up beside `hold_frames` as `Held`, return one from
   `hold_frames` with `reached` set when a frame write begins, and wait for it (10 s, asserted) in
   `test_a_slow_report_does_not_hold_the_lock`. Proof: criteria 1 and 2.
3. **The refused report.** In tests/test_collecting.py, add `WaitedLock` and use it in
   `test_a_report_never_lands_between_a_result_and_its_complete_line` in place of `asking.join(0.3)`. In
   tests/test_no_fixed_sleeps.py, remove that wait's entry from `EXCEPTIONS`. Proof: criterion 3.
4. **Check.** The changed tests 30 times, tests/test_collecting.py and tests/test_no_fixed_sleeps.py once, `check-rules leafpeek/`
   and `tcw validate`.

## Documentation Sync

Every entry was read and none fires: no command, exported name, plugin interface, display, design decision, workflow, recording
practice, game table, item picture or compatibility row changes, and a player or plugin author sees nothing, so no release note.

## Verification

QA plan: no product changes. QA confirms that tests/test_collecting.py passes and that nothing under `leafpeek/` changed. No
game, account or recording is needed. Not tested: Windows, and the live tests.
