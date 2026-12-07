---
verdict: rejected
judges: 3
---

# Review round 3

A narrow review of the round-2 fixes, by a separate read-only agent (`adversarial-code-reviewer`).

**The acceptance criteria are as in round 2.** Nothing in these fixes changes them.

## Findings

- **Fixed, no defect:**
  - finding 1 for the full title: `readings` cannot return a shortened list without None, including runs served from the
    cache;
  - finding 2: a cover in the panel's colour is caught only by `FIRST`, as shown by widening it;
  - finding 3: the plan's numbers match the code;
  - finding 4: no street ends with another, also with I and l merged and spaces removed.
- **Not fixed, and belongs to this change: finding 1 for the bar.** The count was taken after readings beginning with a space were
  dropped, so 65 readings could fall back under the limit. Shown with a made font; not reachable with today's letters.
- **Wording:** the `FIRST` comment says "right of the icon", but it is measured from `left`.

No new way to give a wrong map was found.

NOT DONE: the bar's count belongs to this change.
