# Implement round 2

Branch `state-fixes`, fast-forwarded to the orchestrator's `state-fixes-mac` (f240ab06, with main merged in): commit 021e3054.

## Finding (review round 1, Codex and the orchestrator)

A picture the engine never read could arrive marked `again`:
- with `PushInput(most_waiting=1)`: picture 1, picture 2, then picture 2 with `again=True` before `next()`;
- or when the first copy is unpacked more slowly than its repeat and dropped by `number < self._taken`.

While the game stands still, a true change that was held would then never get its second reading.

## What was done

- `leafpeek/engine/inputs.py`, `PushInput`:
  - Each picture carries what it shows: its own number, or, when sent again, the number of the picture it repeats (`_shown`,
    set when the number is given, so a chain of repeats keeps the first).
  - `next()` marks `again` only when that is what the engine took last (`_read`).
  - A repeat that replaced or overtook an unread picture, or repeats one that was dropped, is new to the engine.
- `leafpeek/tools/browser_share.py`: the comment no longer says the engine has read it; PushInput tells that.
- Tests in `tests/test_engine.py`, both seen failing without the change:
  - `test_a_picture_sent_again_is_new_when_the_engine_never_read_the_one_it_repeats`: the orchestrator's case, a repeat of
    what was read, a repeat of a repeat, and a marked repeat of a picture never read;
  - `test_a_picture_sent_again_that_overtakes_its_first_copy_is_new`.
- Design 7.2's bullet says so.

## Test result

On the Windows PC, the full suite on 021e3054 (`.venv\Scripts\pytest -q`): 5030 passed, 321 skipped, 0 failed, in 1020 s. `leafpeek check-rules leafpeek/`: exit 0. `tcw validate`: 0 errors, 0 warnings.

## Records changed

None.
