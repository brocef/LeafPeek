# Implement, round 2

The mends after a code review of `840d1b94`. It answers no rejection: the review came as a message, before the review stage. Branch `share-kit`, in `.claude/worktrees/share-kit`.
What the owner reads is still the first section of `round-1.md`, which is up to date.

## Findings

All six were checked first, and all six were right.

| Finding | What was done |
|---|---|
| 1. `NewestPicture` called `arrived` without its object | It is called on its object, as `ended` was. The new test, with an object of a class, failed before with the error that the review named. |
| 2. `ended` can come while a picture is still being read | `newest.ts`, the spec (section 3) and `docs/displays.md` name the three things to wait for, and say that ending a dead worker (`terminate()`) is the reader's end. |
| 3. A share whose track has already ended | A headless Chromium 159 threw "Input track cannot be ended" for a canvas's track. The stand-in now throws the same, the test and criteria 3 and 4 say that `chooseWindow()` fails, and the line in `share.ts` is gone. |
| 4. The plain page kept a share without a reader, and the last picture | An error from the worker, or `worker.onerror`, stops the share. The worker clears the canvas at the end. After `onerror` the page ends the worker, removes the canvas and asks to be loaded again. |
| 5. `docs/displays.md` | It now speaks of the second press, the view left while the chooser is open, and where to call `missing()`. Its own example called `missing()` while the file loads, which was the same mistake; that is mended. |
| 6. The QA plan | Steps 5 to 8 are new: minimising and locking, another window during a share, "Stop sharing" during the reading, a worker that fails. The old steps 5 to 9 are now 9 to 13. |

## Test results, 2026-12-23

| Command | Result |
|---|---|
| `npm test` at the root | library 629 passed (32 of them the kit's), local app 6 passed, types right |
| `npm run build:app` | only `built-from.json` changed |
| `pytest -n 0 tests/test_web_library.py tests/test_built_app.py tests/test_official_web_app_apart.py` | 28 passed |
| `check-rules leafpeek/`, `tcw validate` | exit 0; 0 errors, 0 warnings |

- **Not run:** `npm run check:next`, since the exports did not change, and the whole Python suite, which the orchestrator runs.
- **The test for finding 3** passed at once, since Chrome's refusal already ended the share. It failed when the clean-up after a failure was taken out.
- **The plain page, by hand,** in the same Chromium with a canvas in the chooser's place: "Stop" clears the canvas; an error during the reading, an uncaught error in the worker, and a worker that fails while the
  chooser is open each stop the share; a worker that does not load lets none begin. All five failed with the page as it was. Round 1's run by hand passed again.
- **The real `getDisplayMedia` was never called.**

## What the plan or spec got wrong

- **Criterion 3** promised an end for a share that had already ended. Chrome gives no such share.
- **Section 3** let Privacy Mode unlock on two ends. It takes three things.
- **Added to the spec, for child 7 to settle:** not every death of a worker is told, so the page also needs a button that ends a silent one. The page never does it by itself.

## Records

No capability and no taxonomy term changed.

## The owner's answers (2026-12-23)

- The kit may be merged, and the page stays in front after the choice.
- The rule for `AGENTS.md` that round 1 proposes is approved, and is in the file now.
