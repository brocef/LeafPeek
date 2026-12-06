---
verdict: accepted
judges: 1
---

# Review, round 1

Reviewed by a separate read-only agent (tcw:reviewer), which did not write the code; the working tree and the data folder
were unchanged by it. Its findings were checked against the code by the author.

## Checks, run by the reviewer

`pytest` 754 passed, 4 skipped; `check-rules` "No forbidden names found."; `tcw validate` 0 errors.

## Acceptance criteria

1. **Met.** `tests/test_build_templates.py`, 6 passed: a digit added from a 1× and a doubled frame with other files kept
   byte for byte; refusals (a differing digit, an unchecked label, not an exact double, a level that does not fit the
   badge), each writing nothing. The tests use a temporary copy of the templates (`build_templates.TEMPLATES` patched,
   looked up at run time) and a temporary data folder.
2. **Met.** `level.json`: 15 lines added, none removed; "0" to "4" equal to HEAD; no two digits alike. The reviewer
   rebuilt the "5" from frame 000073 into a scratch copy and got a byte-identical file. The label: `level: 45`,
   drafted by claude, checked by brian.
3. **Met.** 14 frames read 44, then 57 read 45; 3 frames (000063 to 000065, during the level-up) have no status bar.
4. **Not checkable in review**: live QA (comment 20261206T163420Z).
5. **Met.**

## Capability records

`reading/status-bar` (gap now digits 6 to 9) and `tools/label-and-build` (`--levels-only`) match the code; the recording
carries the category `new-level-digit`.

## Findings

Belonging to this change: the data test leaves out every `unsupported_display_mode` frame rather than exactly the 3
known ones; accepted as it is (noted in the separate item). Needing a separate change (accepted, checked in the code, filed
as `leafpeek.work/2026-12-06-give-build-templates-clear-messages-instead-of-tracebacks-and-handle-large-frames-at-normal-size`): tracebacks instead of clear messages, a frame name without ":", a label with no level, and large frames at
normal size always treated as doubled.

## Decision

The reviewer ended with DONE. Accepted.
