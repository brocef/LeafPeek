---
verdict: accepted
judges: 2
---

# Review round 1

Two reviews: an adversarial code review of the item alone (merge, with notes) and of the change combined with UI parts
(merge b4a26b5; merge, with notes).

- Old shapes draw byte-identically on Windows' drawing: 400 random scenes at scales 0.75-2 compared with main's code. On the
  Mac, default text, boxes and lines take the old drawing path.
- The Windows click layer raises only alpha-0 pixels inside button and dialog rectangles; clicks are taken in the same places.
- Windows text: Segoe UI Symbol only where the main font lacks the letter and the symbol font has it; a GDI error on that
  check counts as lacking it (fixed in round 2); caches bounded, corner masks now by pixel count (round 2).
- Size units: widths kept in screen units, divided by the scale once after the lookup.
- Not confirmed here: real GDI on Windows (skipped tests, for the owner's later check), and the 15 ms speed figure on an idle
  Mac (the final code timed no slower than an earlier version that passed). The platform-layer change is for a person to
  review.
- Checks on main after the merge: full suite 3946 passed, 62 skipped; `check-rules` exit 0; `tcw validate` 0 errors.
