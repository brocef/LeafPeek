---
verdict: accepted
judges: 2
---

# QA round 1

- **The owner allowed the merge on 2026-12-22,** once the tests pass on the Mac and on Windows. They have not said that they tried it in the game, so the QA plan's steps on the game remain unchecked.
- **The question in the QA plan is answered:** yes, the player's own shop should show the values on the game too. That is an item of its own, after this one.
- The page part of this change is taken over by the new Market Analyzer page.

**Tests at 6bdd6e70, with today's main and the item icons in it**
- **Mac, full run:** 10110 passed, 154 skipped in 269.50s (0:04:29);135 passed, 2 skipped, 10264 deselected in 29.47s
- **Windows, full run:** 9778 passed, 470 skipped; timing 133 passed, 5 skipped.
- **Windows' own text:** 1,890 texts measured, none wider than the plugin counts; nine drawings of a made-up shop without an overlap; 330 labels on 90 of LeafPeek's own Windows pictures, each on its own row.
- **Known:** the percent stays on top of an open description and can cover a part of it. At 200% text a bundle's row can show the player's own price and no market value; the own-shop item settles that.
