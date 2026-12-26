---
verdict: rejected
judges: 1
---

# Review round 1 (25 December 2026)

A review of the code of implement round 1 (a6cc0ecb). The session that built round 2 wrote this down from what the orchestrator passed on, so it is an account of the findings and no judgement. The orchestrator did not accept the change until these were mended.

The rule for prices is right. The findings:

1. **Labels can be drawn over the open "To sell" dialog.** `_under_dialog` in the Market Analyzer knows the dialog by at least three covered rows, and a row that now reads has nothing in `covered`. In the recording player-shops-20261219-123426 the dialog was known in all 49 of its pictures, and no longer in 391, 392, 395 and 397, nor in 399 ("open your store?"). A row that reads while something lies over the end of its price must count there too.
2. **Two texts are not right:** `docs/design.md` says "below 10,000" of the rows that read under the dialog, and the spec says that nothing changes in the Market Analyzer.
3. **To be written down as a limit:** a cover in the row's exact colours with its own text gave 3 wrong prices in 59,240, the same as before this change. No such window is known.
