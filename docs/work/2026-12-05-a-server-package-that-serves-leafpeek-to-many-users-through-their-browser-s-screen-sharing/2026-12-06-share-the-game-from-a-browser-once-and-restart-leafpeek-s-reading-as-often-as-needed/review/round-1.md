---
verdict: accepted
judges: 2
---

# Review, round 1

Round 1 was assessed by a separate read-only agent (tcw:reviewer), which did not write the code, and which ran every check
itself (HEAD unchanged, `git status` the same before and after). Its findings were checked against the code by the author.
The small fixes in implement round 2 were made after that assessment and **were reviewed by the author only**, against the
findings they answer; the checks below were run after them.

## Checks

- Reviewer, on round 1: `pytest` 747 passed, 4 skipped; with an empty data folder 682 passed, 61 skipped; the two new test
  files 25 passed; `check-rules` clean; `tcw validate` clean; a probe of its own against `Share(port=0)`.
- Author, after round 2: `pytest` 747 passed, 4 skipped; `check-rules` "No forbidden names found."; `tcw validate` 0 errors.

## Acceptance criteria

1. **Met.** Tests for the number, `X-Share`, `X-About` (parsed, known fields only, cut to 200; `again` true or false), the
   2-second wait and 204, a newer picture at once, an old one never given. The reviewer's probe: an `X-About` with `\r\n`
   comes back escaped, so no header can be added.
2. **Met.** Another `Host` (also `localhost:<port>`), another or no `Origin`, a non-PNG, `/latest` without `X-LeafPeek`,
   and `OPTIONS` (501) are refused; `after=x` gets 400.
3. **Met.** The app's host marks every area `browser=True`; the reader starts before the share, reports `STREAM_LOST`,
   follows a share restarted from 1; `close()` only sets an event (0.0 s measured by the reviewer).
4. **Met.** A reader stopped, and one killed while waiting, do not trouble the share (daemon threads).
5. **Met.** `--shared` opens no server and prints the summary; with no share it exits 1 naming `leafpeek browser-share`.
6. **Met.** `browser-app` in a subprocess with its own data folder: `/view` answers, SIGTERM exits 0 with the tracker's
   session saved, nothing new outside `browser-app`; the example page test passes unchanged.
7. **Not checkable in review**: QA at the game with the owner (QA plan `20261206T153016Z`).
8. **Met.** All checks pass; `browser_check.html`, `run.py` and `process.py` unchanged; the old check tests pass unedited.

## Capability records

`tools/browser-share` (new) and `tools/browser-check` (changed) are present and match the code. The new record's "tried
with Chrome on Mac" is borne out by QA, which has read the shared game with both readers.

## Findings

Belonging to this change: 2, 4, 5 and 6 fixed in implement round 2 (accepted as stated); 1 answered by QA; 3 (one printed
line) and 7 (tests checking less than they could; the code meets the criteria) accepted as they are. Needing a separate
change: none.

## Decision

Every criterion that review can check is met; criterion 7 is QA's. The reviewer ended with DONE. Accepted.
