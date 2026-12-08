---
verdict: accepted
judges: 2
---

# Review, round 2

Separate read-only reviewer (tcw:reviewer). Player-shop, Debugger and items tests 37 passed; check-rules and tcw validate
clean. Criteria 1 to 4 met; 5 met with the full suite (1,086 passed, 4 skipped); 6 is the owner's in-game check.

Q1: the own shop is now never found: 0 windows in every frame of m0-p2-1366-sharp (480), m0-p2-dell-2 (741), m0-p2-dell,
-settings, -sizes, m1-p1-live, own-shop-open, sweatbottom-shop and sampled long sessions. Q4 (the Debugger's drawer with
None rows, title, seller and ID): no defect.

Belongs to this change, all done after this round's report:
- Q2: requiring every pixel of "BUY ITEM" would lose the window while the pointer rests on it, and after 2 seconds the
  Market Analyzer would split the visit. Now at least half of the button must match exactly, and more of it than of the own
  shop's "OPEN STORE" at the same place; with the pointer from -123018 pasted at nine places across the button the window
  is still found on all four captures (a test covers five), and the own-shop recordings above still give 0. A lit button
  under the pointer is not in any capture; the capability's gaps say so, and QA scenario 2 should try it.
- The wrong comment on -123018's last row (it is a shortened name, not the pointer), "Chaos or Greater" (four scrolls),
  and the module docstring and spec's design now name the button.

Needs a separate change: the font's J after a space; whether the whole list was seen; the Market Analyzer's `compare`
counting sold rows the first half of a split visit never saw as new sales; a Debugger test for the drawer.
