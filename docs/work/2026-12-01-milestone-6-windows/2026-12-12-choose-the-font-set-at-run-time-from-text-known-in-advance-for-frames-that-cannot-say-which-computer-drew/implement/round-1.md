# Implement, round 1

Branch `told-browser`, worktree `.claude/worktrees/told-browser`. Built as the comment of 2026-12-22T07:12:09Z says: D1 to D3, no detection.
It answers no rejection.

## What was done

1. **`PushInput(pictures_from=...)`** (`leafpeek/engine/inputs.py`): `mac`, `windows` or None, changeable at any time; anything else raises
   `ValueError` and changes nothing. `system_of` moved there from `browser_share.py`, which imports it, so one function holds the rule.
2. **A picture sent again keeps its letters** (`Engine.process`, `leafpeek/engine/loop.py`).
3. **The message `B`** (`Process._browser`, `leafpeek/host/process.py`), with server part 1's `asked`, `_answer` and `_refuse` as they were.
   No answer quotes the browser's text, and nothing logs it.
4. **Documents:** `docs/displays.md`, design 5.5, 7.2, 9, 12.2 and 13, `docs/compatibility.md`, both capabilities, the taxonomy's
   `host-process`, a release note. Not `README.md`, `examples/` or `docs/plugins.md`: nothing they say changed.

## What the tests showed

- Before step 2, one EXP message was told three times when the letters changed there and back over a repeated picture.
- Each new test was seen failing, except these, which passed at once:
  - no held level is confirmed, and an unread picture's repeat gets the new letters. Both guard step 2, and both failed when `again` was
    ignored and the old letters were always kept. The second had to be corrected first, as it proved nothing;
  - the engine reads a pushed picture with the letters of the computer named: `pictures_from` could already be set by hand on any input;
  - the largest `B` does not hold up the views (a timing test, first run after the code; it failed with a handler made slow on purpose).

## Results, run just now

- `test_start_set`, `test_browser_share`, `test_host_process` (unedited), `test_host_process_server`, `test_engine`, `test_state`,
  `test_gains`, `test_no_fixed_sleeps`: 511 passed.
- Timing tests of the two host-process files: 12 passed.
- `check-rules`: exit 0. `tcw validate`: 0 errors, 0 warnings.
- The full suite was not run; that is left to the orchestrator.

## What the plan or spec got wrong

- The spec did not say what a repeated picture does after the letters change. Its D5 and criterion 8 now do.
- `docs/displays.md` said that a `G` nested too deeply gets `E`. It gets a `G` with a `problem`, as the code did before; corrected.
- `capabilities.yaml` named no taxonomy change; the description of `host-process` lists its messages, so it changed.

## Left

- A `B` sent late, while the game's window stands still, takes effect only with the next `P`. `docs/displays.md` says so for server part 4.
