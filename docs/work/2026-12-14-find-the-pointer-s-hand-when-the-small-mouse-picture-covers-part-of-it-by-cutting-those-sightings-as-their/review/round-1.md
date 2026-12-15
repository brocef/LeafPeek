---
verdict: accepted
judges: 1
---

# Review round 1

**Who reviewed:** the adversarial code reviewer, on origin/b-covhand (c00debd) against its merge base. Codex was past its
usage limit.

**ACCEPT**, nothing blocking. Proven from the code, not sampled: the seven old forms' own-pixel masks are byte-for-byte main's,
so their Mac finds cannot change; browser finds are identical to main (covered forms skipped, the same candidate tests in a
different order, sums equal to within 5e-13). A covered form needs 8 or more hand-coloured pixels and every inside pixel exact,
so the mouse picture alone or grey interface cannot be found, and a wrong find would only leave a count unread. The two new
SHORT places have force (with the seven old pictures the Mac reads 79 as 7 at both). Time limits pass at a load average of 5-6
(Mac largest frame 14.3-14.8 ms against 20; Chrome within all three limits); the builder's 19.4-20.2 ms was at load 8-13, where
main also broke its limits.

## Notes, fixed after the review (45feba4)

1. `--check` now compares the whole picture whenever the named picture is drawn over (has pixels outside the hand's colours,
   black and white), so a different mouse picture no longer passes as known when the plain hand is seen fewer than 3 times;
   tested (fails before the fix).
2. `BROWSER_FORMS_ONLY_UNCOVERED` is now a real constant used by the search.
3. The unused `other_colours` was removed.
4. Implement round 1 records the lower-load times and that every limit passes, and that two tests are Mac-only evidence.

Left as known limits (spec Risks): a count whose next digit only the mouse covers in a browser picture is checked by sampling;
a future covered group cut over the same interface art could take in background pixels (watch for it in the Windows run).

## Autonomous decisions

- Accepted on the adversarial reviewer's review (Mac session); Codex was unavailable, and a second reviewer was skipped to keep
  to two workers at once, as the owner asked.
