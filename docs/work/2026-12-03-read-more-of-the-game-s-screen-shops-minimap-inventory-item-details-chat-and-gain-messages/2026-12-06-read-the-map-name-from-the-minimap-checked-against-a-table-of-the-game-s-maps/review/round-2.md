---
verdict: rejected
judges: 2
---

# Review round 2

Reviewed by a separate read-only agent (`adversarial-code-reviewer`).

**No wrong map could be produced today.** The reviewer tried:
- 282,000 covered reads of the 115 full-state titles the font can draw;
- 407,000 covered reads of the 279 bar titles;
- every frame of the 14 tested recordings.

## Acceptance criteria

1. **Met for today's font.**
2. **Met.**
3. **Met for the corrected list.**
4. **Not checkable** until the owner's session.
5. **Met.**
6. **Met** in both states.
7. **Met on the bar.**
8. **Met.**
9. **Met.** The reviewer ran the minimap tests and `check-rules`; the author ran the full suite and `tcw validate`.

## Findings and what was done

1. **Accepted: readings past the limit were dropped without a word.** A made font showed that the true reading can be among those
   dropped while a wrong one survives. Not reachable with today's font.
2. **Accepted: no test checked the rule on where a line begins.** Widening it passed every test, because the other checks
   caught every cover tried. A cover in the panel's own colour is caught only by that rule.
3. **Accepted: off by two.** The plan and a test comment measured from the icon's last dark column, but the numbers were from the
   reader's `left`, 2 columns further right.
4. **Accepted, optional: test that no street ends with another**, which both readers rely on.
5. **Separate change: a gap for each pair of letters**, against a hidden one-column letter. Not reachable with the gaps measured
   so far. Filed as `…/2026-12-06-check-the-gap-for-each-pair-of-letters-in-the-minimap-title-s-font`.
6. **Recorded, not acted on: a cover in exactly the panel's colour over a line's last letters cannot be seen.** In real frames the
   hidden letter's shadow still shows, and the reading is refused.

NOT DONE: findings 1 to 4 belong to this change.
