# Implement round 1

Branch `state-fixes` from main 7e35ba36: commit 199bca92, and 89ddcb7d (two tests that stand in for `observe`).

## What was done

- `leafpeek/engine/state.py`: `observe(..., again=False)`. In `_judge`, a held change (or a reading waiting against a
  worked-out change, the next item) is left as it was in a picture sent again. In the identity check, a different name read in
  it is not the second reading (D3, D4).
- `leafpeek/engine/inputs.py`: `Observation.again` (default False); `PushInput.submit(picture, again=False)` keeps it with
  the picture (D2). `leafpeek/engine/loop.py` passes it to `observe`.
- `leafpeek/tools/browser_share.py`, `SharedInput`: `again` only when the page marks it and the PNG is the one handed on
  last (D1).
- Tests:
  - `tests/test_state.py`: `Player.again()`, and four tests (criteria 1 to 4).
  - `tests/test_engine.py`: `test_a_picture_marked_as_sent_again_confirms_nothing` (criterion 5).
  - `tests/test_browser_share.py`: `test_a_picture_is_handed_on_as_sent_again_only_when_it_is_the_one_handed_on_last`
    (criterion 6).
  - Seen failing on main's code (criterion 7): the four state tests and the engine test fail, and the share test fails, as
    main's `Observation` has no `again`.
- Existing tests changed only to take the new keyword:
  - the submit wrapper in `test_a_reader_slower_than_the_share_reads_the_newest_picture`;
  - the stand-ins for `observe` in `tests/test_learning.py` and `tests/test_reading_status.py`, which failed in the first
    full run.
- Documents: design 7.2 (a bullet, and the sentence on wrong values), section 19, `docs/displays.md`, the capabilities
  `state/values` and `frames/push`, and a release note.

## Test result

On the Windows PC, the full suite on 89ddcb7d, the piece's last code commit (`.venv\Scripts\pytest -q`): 4845 passed, 321 skipped, 0 failed, in 967 s. `leafpeek check-rules leafpeek/`: exit 0. `tcw validate`: 0 errors, 0 warnings. The first full run, on 96bfcd99, had the two stand-in failures above (`unexpected keyword argument 'again'`); 4843 passed.

## What the plan or spec got wrong

At first the engine knew a repeated picture by its pixels (a checksum of the last picture). `test_the_example_in_the_design` and
`test_helpers_run_in_the_engine` record the same picture twice and expect it to confirm. A still game can draw the same
picture twice, so the page's mark was taken instead (D1). The spec was written after that.

## Records changed

The capabilities `state/values` and `frames/push`.
