# Implement round 1

The work is on branch `learn-pictures-scale`, in the worktree `.claude/worktrees/learn-pictures-scale`. It answers no rejection:
this is the first round.

## What was done

1. **The test first** (`tests/test_learn_pictures.py`, `test_a_frame_is_halved_exactly_when_the_engine_halves_it`). It writes
   one made frame (`frame_with` from `tests/test_status_bar.py`) as a PNG into `tmp_path/rec/frames/` and calls the tool's
   `frames()` on that folder; `main()` is never run. Three cases, each first checking that `_scale` gives what the case says:
   `tall-normal` (1280 x 1600, interface at normal size), `exact-double` (1280 x 800 repeated to 2560 x 1600) and `small`
   (1366 x 768).

   Run on the unchanged tool, `pytest -q -p no:cacheprovider tests/test_learn_pictures.py -k halved_exactly`:

   ```
   E        +  where False = ... shape=(800, 640, 3) ... shape=(1600, 1280, 3) ...
   FAILED tests/test_learn_pictures.py::test_a_frame_is_halved_exactly_when_the_engine_halves_it[tall-normal]
   1 failed, 2 passed in 0.80s
   ```

   The tall frame at normal size was halved to 640 x 800. The other two cases pass on the old code too: it already halved the
   exact double and kept the small frame. They guard that the fix keeps both.

2. **The fix** (`tools/learn_pictures.py`). `frames()` now halves when `_scale(pixels) == 2`, imported from
   `leafpeek.engine.analysis`, in place of `pixels.shape[0] >= 1440`. It has a docstring saying so.

3. **Checks.** Run just now:
   - `pytest -q -p no:cacheprovider tests/test_learn_pictures.py tests/test_curly_apostrophe.py tests/test_shop_shortened.py
     tests/test_own_tree.py`: `210 passed in 3.13s`.
   - The new test alone: `3 passed in 0.39s`.
   - `python -m leafpeek check-rules leafpeek/`: `No forbidden names found.`, exit 0.
   - `tcw validate`: `0 errors, 0 warnings, 0 unresolved`.

## Documentation

No entry fires, as the plan's Documentation Sync says: how item pictures are learned and stored is unchanged, and the change
is to a developer tool only.

## What the plan or spec got wrong

Nothing found. One note on criterion 4: only the `tall-normal` case can fail before the fix; the other two cases describe what
the old code already did.

## Records changed

None: `capabilities.yaml` declares no capability or taxonomy change.
