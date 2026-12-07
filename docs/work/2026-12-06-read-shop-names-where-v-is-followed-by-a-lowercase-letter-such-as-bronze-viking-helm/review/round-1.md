---
verdict: accepted
judges: 1
---

# Review, round 1

Reviewed by a separate read-only agent (tcw:reviewer), which did not write the change; its findings were checked by the
author.

## Checks, run by the reviewer

`pytest` 757 passed, 4 skipped; `check-rules` "No forbidden names found."; `tcw validate` 0 errors. `git diff`: only V's
two numbers in `names.json`, one line in `tools/build_letters.py`, the new test.

## Acceptance criteria

1. **Met.** The test's ink equals, exactly, the ink the shop reader sees in one row of picture 030 (so it comes from the
   game, not the font); the test fails with the old font (run against the old tree) and passes with the new one.
2. **Met.** Picture 030 reads all 12 rows, Bronze Viking Helm at 3,600 among them.
3. **Met, more widely than the round:** the reviewer compared old and new V on the 20 other recordings (2,804 frames): 0
   lines differ; and on all 51 browser-check pictures: the only change is the Viking row going from unread to read.
4. **Met.**

## Capability records

None declared; right, since `reading/shops` already claims item names.

## Findings

Belonging to this change: none. The reviewer agreed the one-column shift (same advance) explains both measured gaps,
which kerning (it only pulls letters closer) cannot. Could not be confirmed: that the Mac's own capture fails on this row
too (no Mac picture shows it). Needing a separate change: check V before a capital, a space or punctuation, V on the Mac,
and J, when such text turns up; filed as `leafpeek.work/2026-12-06-check-the-spacing-of-v-and-j-against-more-of-the-game-s-own-text`.

## Decision

The reviewer ended with DONE. Accepted.
