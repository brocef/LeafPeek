---
verdict: accepted
judges: 2
---

# Review, round 2

Reviewed by a separate read-only agent (tcw:reviewer, not the one of round 1); findings checked by the author.

## Checks, run by the reviewer

`pytest` 771 passed, 4 skipped; `check-rules` "No forbidden names found."; `tcw validate` 0 errors; HEAD and `git status`
unchanged by it.

## The rejections of round 1

1. **Answered.** `NEEDED` is exactly the values the full build uses (not job or name); the check is `is None`, so 0 and 0.0
   pass (checked on a scratch copy: `hp: 0` and `exp_percent: 0.0` passed it and were refused only because the picture showed
   other text).
2. **Answered** (the same check; the `hp` test passes).
3. **Answered.** With the early write put back in memory, the new test failed; the modification-time comparison is reliable
   because the fixture's copy keeps the repository files' older times, which a rewrite cannot reproduce. 5 of 5 runs passed.

## Findings

Belonging to this change: the design's build-templates line did not say that a frame showing the bar at its own size is used
as it is; added after this review (wording only, `docs/design.md`). Needing a separate change (they predate this item; filed
as `leafpeek.work/2026-12-06-make-the-full-build-templates-refuse-a-level-whose-digits-do-not-match-the-badge-and-honour-the-exp-format`): the full build does not check that the level's digits match the badge's tiles, ignores `exp_format`, and has no
guard for an empty frame list.

## Decision

The reviewer ended with DONE. Accepted.
