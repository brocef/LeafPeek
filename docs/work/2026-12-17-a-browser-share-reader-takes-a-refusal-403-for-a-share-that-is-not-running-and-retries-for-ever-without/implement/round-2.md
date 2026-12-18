# Implement round 2

Branch `web-host-fixes`, worktree `.claude/worktrees/web-host-fixes`. Merging is left to whoever moves the item on.

## The finding

`browser-check --shared` took a refusal (403) as the end only when it was the first answer. After an earlier answer it asked again
every second until its time was up, and never said that it was refused.

## What was done

1. `leafpeek/tools/browser_check.py`: `_from_share` raises a refusal whenever it comes. Another error after a first answer is still
   waited out.
2. `_run` prints the reason, then the summary of the pictures read before the refusal. It ends with 0 when any was read, as it does
   without a refusal. With none read, it prints only the reason and ends with 1.
3. The spec (design, criterion 5) and `docs/displays.md` say so. The release note was still true and did not change.

## Test result

- Two new tests in `tests/test_browser_check.py`, both seen failing without the change because the share was asked again. One also
  checks that an answer of 500 after a picture is waited out.
- `test_browser_check.py`, `test_browser_share.py`, `test_built_app.py`, `test_web_page.py`, `test_host_settings.py` and
  `test_os_boundary.py`, run together: 314 passed. `check-rules`: no forbidden names.
- The full Python suite was not run in this round. The orchestrator runs it on the merged result.

## What the plan or spec got wrong

The plan had `_from_share` raise only before any picture, though the spec's goal is that a refusal is not asked again.

## Records changed

None. No rejection to answer: the finding came from the orchestrator, before any review round was written.
