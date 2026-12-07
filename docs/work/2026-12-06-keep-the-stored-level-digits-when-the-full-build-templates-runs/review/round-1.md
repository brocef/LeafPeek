---
verdict: accepted
judges: 1
---

# Review, round 1

Reviewed by a separate read-only agent (tcw:reviewer); findings checked by the author.

## Checks, run by the reviewer

`pytest` 778 passed, 4 skipped; `check-rules` exit 0; `tcw validate` 0 errors.

## Acceptance criteria

1. **Met.** In a scratch copy, starting `levels` empty made the keep and the unlike-stored tests fail; dropping the null
   `exp_format` default made the third fail.
2. **Met.**

The full build on the five BUILDING frames, against a scratch copy of the real templates, exited 0 and wrote digits 0 to 5;
`level.json` and every other template file came out byte-identical to the repository's.

## Findings

Belonging to this change: the unlike-stored test asserted only "differs"; tightened after this review to "differs from the one
stored" (test passes). Needing a separate change: none. Kept stored digits can stay wrong only if no frame shows them, as with
`--levels-only`; the design says to remove such digits by hand.

## Decision

The reviewer ended with DONE. Accepted.
