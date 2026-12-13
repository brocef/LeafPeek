---
verdict: accepted
judges: 1
---

# Review round 1: plugins on Windows keep the OpenBLAS thread limit, on purpose

**Who reviewed:** read-only reviewers who did not write the code, on the Mac (the Mac session): an adversarial reviewer, and an
independent reviewer standing in for Codex, which had reached its usage limit. The change reviewed: 3cac9af.

## Acceptance criteria

1. **Met.** `browser-app` limits OpenBLAS (test), and the through-main test now includes it.
2. **Met.** The plugin test sees `"1"` and no NumPy, and failed with the variable dropped from the launch.
3. **Met, after this round's wording fixes** (below).
4. **Met.** design.md section 12.
5. **Met.** Windows: 2202 passed, 246 skipped. The Mac at 3cac9af: 2419 passed, 45 skipped, 1 failed, and the failure is not
   this item's (test_capture_names on the Party Quester request's Windows captures, fixed in e456cbd).

## Findings and what was done (4dc05ed and this round's commit)

- The guide's snippet comment said "a value the player chose is kept", wrong when the player chose 1: now "a value the player
  set, other than 1, is kept".
- Which Macs use Accelerate: now "NumPy 2.0 or later on macOS 14 or later"; and that the memory is reserved on import.
- examples/web_page.py does not build `leafpeek.Host` itself; it calls `leafpeek.tools.run.play`. Reworded.
- "About 30 MB per logical processor" is labelled as measured on Windows.
- test_cli_openblas.py's docstring and test name include `browser-app`; the round says why the test plugin reports through a
  file (the kit imports NumPy).
- Other long-running commands (`browser-share` and perhaps `overlay`, `collect`) are not in `LIMITED`: filed as
  leafpeek.work/2026-12-13-every-long-running-leafpeek-command-limits-numpy-s-openblas-threads-not-only-run-record-and-browser-app,
  after measuring that importing NumPy alone commits 500 MB unlimited and 17 MB limited on Windows.

## Autonomous decisions

- The verdict: both reviewers said merge, nothing blocking. Chosen: accepted, with every note applied or filed.
