# Plan: tell a covered job or name from a browser's colour noise

Branch `name-noise`, worktree `.claude/worktrees/name-noise`. Three commits for the code, in this order, so that the last can be left out without the
rest. The tests pass after each.

## Steps

1. **A test helper that sends a picture as Chrome does.** New file `tests/chrome_like.py`: the colour of each 2 x 2 block from its left column, rows
   averaged, blended between blocks. `tests/browser_like.py` is not changed (an item of its own). Proof: step 4's test against the real shares.
2. **Commit 1: the checks that can only refuse (spec, design steps 2 and 3).**
   - `leafpeek/builtin/status_bar.py`: `_bar_shows` says whether each pixel beside a letter has the edge's brightness, every other the bar's, and whether
     the bar's tint shows. `_text_ink` asks it for names when `from_browser()`.
   - `tests/test_browser_names.py` (new): names under covers are never another name, at four starts and both sizes (criterion 5); a greyer cover over the
     last letter; names in plain view on even starts, also in a darker picture; the pointer's hand at every place (criterion 6).
   - Proof: "hana" reads as "nana" before and is refused after.
3. **Commit 2: column 0 by brightness, for the job (step 1).**
   - `status_bar.py`: in `_text_ink`, only for the job and only when `from_browser()`.
   - `tests/test_browser_names.py`: the job is read at all four starts and both sizes; column 0 of another brightness still counts as covered; a job hidden
     from the left is never another job.
4. **Commit 3: the same for names, alone.**
   - `status_bar.py`: the condition on the job goes.
   - `tests/test_browser_names.py`: names are read at all four starts; names hidden from the left are never another name; the two real normal-size shares
     read the same job and name, and the helper is within 2 steps of them (criteria 1 and 4, skipped without the data folder).
5. **Measure** (nothing committed but the numbers): every recorded picture with `browser` false, old code against new (criterion 3); every `browser-check`
   picture with `browser` true (criterion 2); the time of reading one name, old and new, with nothing else running.
6. **Break each of the three steps on purpose once,** and write down which tests fail.

## Documentation Sync

- `docs/design.md` **[Design-Decision]**: "Near copies from a browser", 7.4 "What is not noticed", open question 13, and a dated line in the review history.
- `docs/compatibility.md` **[Compatibility]**: the status bar's row for a browser at 1x.
- `docs/release-notes/upcoming/2026-12-05-tell-a-covered-job-or-name-from-a-browser-s-colour-noise.md` **[User-Visible]**.
- `docs/capabilities/reading/status-bar/tcw-capability.yaml`: the gap text.
- No other entry fires: no command, exported name, plugin interface, display message, recording rule or game table changes.

These say that names are read on every start, so they belong with commit 3; if it is left out, they are corrected.

## Verification

- `test_status_bar`, `test_status_bar_recordings`, the browser tests, `test_pointer`, `test_engine` and `test_state`, then `check-rules leafpeek/` and
  `tcw validate`. Not the full suite, as the orchestrator asked.
- **Not shown by any test:** that the edge beside a name is the same on Windows. The Windows session is asked. No merge before its answer.
