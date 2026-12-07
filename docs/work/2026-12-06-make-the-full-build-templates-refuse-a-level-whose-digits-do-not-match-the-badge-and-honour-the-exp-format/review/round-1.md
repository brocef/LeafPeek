---
verdict: accepted
judges: 1
---

# Review, round 1

Reviewed by a separate read-only agent (tcw:reviewer); findings checked by the author.

## Checks, run by the reviewer

`pytest` 775 passed, 4 skipped; `check-rules` exit 0; `tcw validate` 0 errors.

## Acceptance criteria

1. **Met.** In a copy with only this item's four checks taken out, "4 failed, 18 passed", the four being the new tests, each
   checking its own message; the differing-digit test's three-call assertion pins the refusal to the second frame's "4".
2. **Met.**

The five BUILDING frames (labels read, not changed: all `number_and_percent`, levels 41, 41, 40, 40, 40) build with exit 0
against a scratch copy, so the new checks refuse nothing real; across all recordings, 28 labels say `number_and_percent` and 2
have none.

## Findings

Belonging to this change: none. No conflict with the item at qa that shares the file. Needing a separate change: the full
build drops stored level digits (2, 3 and 5 would be lost), and a null `exp_format` is refused; filed as `leafpeek.work/2026-12-06-keep-the-stored-level-digits-when-the-full-build-templates-runs`.

## Decision

The reviewer ended with DONE. Accepted.
