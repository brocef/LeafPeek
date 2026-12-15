# Plan: One pointer finder per frame, shared by the readers

Written on 2026-12-14 by an agent during an autonomous run (the owner away). Follows the spec in this item. Scratch scripts in
`/private/tmp/claude-501/s/756149184907/scratchpad/onefinder/` (may be cleared); `main` for comparison is `b0e1066`, unpacked
there by `git archive` as `main-tree/`.

## Steps

Every run, tests included, puts its own tree first on the path (`PYTHONPATH=<tree>`; the scratch scripts also insert it
first and print `leafpeek.__file__`): the shared virtual environment's editable install points at the main checkout.


1. **The shared picture** (`leafpeek/extend.py`): `Frame` (`pixels`, `notes`, `place(area)`), `_FRAME`, `_frame()` (private).
   **`analyse`** (`leafpeek/engine/analysis.py`, `_analyse`): sets `_FRAME` to `Frame(pixels)` around the readers' loop and
   resets it in `finally`. Done when the existing tests pass unchanged (nothing uses it yet).
2. **The tests** (`tests/test_one_pointer_finder.py`, new): the cases of criterion 2, written against the names of step 3
   (`pointer.search`, the note). Done when they fail for the missing names, then pass after step 3, and fail again with
   `pointer._whole` made to answer False (the note never written; seen red).
3. **The shared search** (`leafpeek/builtin/pointer.py`): the body of `finds` becomes `search`; `finds` decides as the spec's
   design 3 says; `_whole`, `_index`, `_WHOLE`, `SHARE_THE_POINTER`; docstrings. Done when `tests/test_one_pointer_finder.py`,
   `tests/test_pointer_hand.py`, `tests/test_inventory.py`, `tests/test_shop_covers.py`, `tests/test_shop_recording.py`,
   `tests/test_player_shop*.py` and `tests/test_learning.py` pass.
4. **Criterion 1, the recordings** (scratch `readings.py`, `cmp.py`): every Mac frame through `analyse(pixels,
   BUILT_IN_EXTENSIONS)` with `main-tree` and with this branch, recording every reading's `repr`, every `hand_over` answer
   of the three count readers (caller, rectangle, packed mask) and the times; `cmp.py` compares. Done when 0 frames differ;
   any difference is looked at and either fixed or, if the new answer is shown better, explained in the implement round.
   Scratch `paths.py` counts the windows answered from the note by scale, form and edge.
5. **Criterion 3, time**: the same runs twice more, `main` and this branch alternately; `cmp.py` gives the hand search's time a
   frame over all frames, frames with a search and frames with two windows, and the whole analysis's time, with the load.
6. **Documentation Sync** (one block):
   - `docs/design.md` 6.4: a paragraph on the work the built-in readers share within one pass (`leafpeek.extend._frame()`,
     not part of the extension interface), the pointer's use of it, and the accepted limit.
   - `docs/design.md` 6.5, the inventory bullet: "found once per window" becomes once a picture in the game's pictures, shared
     by the windows, per window in a browser's pictures.
   - No capability record changes (no product change; `capabilities.yaml` declares none); no taxonomy change.
7. **Checks**: the full suite, `leafpeek check-rules leafpeek/`, `tcw validate`; the implement round with the numbers and the
   autonomous decisions; advance to review.
8. **After review is reached, criterion 4**: `tests/test_shop_recording.py::test_one_frame_takes_less_than_50_ms`'s median of
   20 runs on `main-tree` and on this branch, alternately three times, alone (scratch script running the test's body), and the
   test itself run alone on each; reported to the orchestrator, not written into the other item.

## Documentation Sync

`CLAUDE.md` asks that `docs/design.md` be kept up to date when a decision changes, and that the taxonomy and capabilities be
kept up to date: step 6. No README, changelog or other guide describes the hand's search. The project declares no
`work.documentation` entries (`tcw work docs`).

## Verification

- Whether readings stay identical in pictures the recordings do not show (another form, another window pair) cannot be
  tested beyond the made-up pictures of step 2; the rule (design 3) is what keeps it, and the review should read it.
- The time figures depend on the machine's load; they are reported, not tested (spec criterion 3).
- Browser pictures are not changed; `tests/test_browser_recordings.py` in the full suite confirms that.
