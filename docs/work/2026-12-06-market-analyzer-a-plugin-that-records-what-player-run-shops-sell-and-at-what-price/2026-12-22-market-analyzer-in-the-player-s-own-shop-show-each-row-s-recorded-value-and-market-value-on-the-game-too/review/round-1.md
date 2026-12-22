---
verdict: accepted
judges: 1
---

# Review round 1

The orchestrator read the whole change and ran the Market Analyzer's tests on the Mac (463 passed, with the built page's).

- The labels go through the same rules as in other shops, so place, width and descriptions need no code of their own.
- Leaving out the own last price, and drawing nothing while three rows are covered, were agreed beforehand. The limit that is left is written down.
- The web page, the reader and `leafpeek/platform/` are not touched. The full run on the Mac comes before the merge.
- Two findings are items of their own: the reader seeing the game's windows over a shop, and the last price asked before this opening.
