# Implement, round 1

Built on branch `look-checks`, in the worktree `.claude/worktrees/look-checks`, from main at d5660638. The last commit that
changes code is 2dd32104. No earlier round was rejected.

## What was done

1. **Table rows and the mark, by hand** (641f34e2). Seven whole lines of `docs/look.md`'s tables, and the mark's four shapes with
   their colours, are written out in `tests/test_look.py`.
2. **A key written twice** (e5fd3080). `look.parse` refuses it by its path. `look.load` and the build's `main` both read through it.
3. **One list of CSS declarations** (e5fd3080). `look.css_declarations` gives every name, the key it comes from and its value;
   `build.css_text` writes from it.
4. **Types and loops** (3e983375). `check` refuses every broken value in the spec's table by its key, and tones that name each other.
5. **CSS names** (3e983375). `check` refuses a name given twice, naming both keys, and a name that is not a CSS name.
6. **Refusal outside the repository** (2dd32104). The build exits with status 2 and writes nothing. The worktree check runs first,
   then this one, both before the options are read.
7. **Documents and records** (2dd32104). `docs/look.md` ("How to change the look"), CONTRIBUTING.md, and the capability
   `tools/writes-stay-in-own-tree`.

## Tests seen failing first

- Steps 2, 3 and 6: each new test failed before its code, except the order test below.
- Steps 4 and 5: 38 of the 40 broken files failed. The other two, `opacity-above-1` and `overlay-a-list`, were refused already;
  they and the test that unknown keys are allowed guard behaviour that was there before, and were not seen failing.
- Step 1 passes on a right generator, so it was tried in scratch copies, with the command run after each swap. Swapping the
  overlay and web columns failed the three type rows only. Swapping canopy and vellum in the mark failed the mark test only.
  Swapping two values in each of the strengths, tones, corners and sizes tables failed the other four rows.
- The test of the two checks' order failed in a scratch copy with the checks swapped.

## Results

- Full Python suite on 2dd32104: 5125 passed, 117 skipped, none failed (14 minutes 19 seconds).
- `leafpeek check-rules leafpeek/`: no forbidden names, exit 0. `tcw validate`: 0 errors.
- `npm test` was not run: nothing under `web/` changed.
- No built file changed. The command run in a scratch copy wrote all six files byte for byte as committed.
- Run by hand in scratch copies: a bad hex was named by its key and no file changed; a copy holding only the package was refused
  with exit status 2.

## What the plan or spec got wrong

- The plan missed that a test in `tests/test_built_app.py` runs the build in a copy without `pyproject.toml` and `docs/look.md`. The
  test now copies both.
- The spec said no capability changes. One recorded later did need a clause.
- The spec and plan showed a wrong value differently in messages; the spec's form, as in the file, was built.

The plan and spec now say all three.
