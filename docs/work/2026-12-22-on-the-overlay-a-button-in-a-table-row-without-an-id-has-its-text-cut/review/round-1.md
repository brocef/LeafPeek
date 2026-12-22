---
verdict: accepted
judges: 1
---

# Review round 1

One change repairs two items: a table wider than its card, and a button cut in a table row.

**Who reviewed:** the orchestrator, who wrote none of the code, read the whole change and looked at a picture before and after. No second reviewer read it.

- **Full run at 74ea1534**, main included (`tools/test.py`), its output read first: 9706 passed, 154 skipped, none failed; timing 111 passed, 2 skipped; exit 0.
- `leafpeek/platform/`, `leafpeek/look/`, `web/` and the dependencies: no difference to main.
- **One rule for the widths:** the widest columns give up room first, a button only when the others are down to "…". It replaces the special case for a row's mark.
- **Odd tables:** the orchestrator tried rows with more, fewer or no cells and a table without columns: the host refuses them before the layout. Empty texts and a table without rows are drawn.
- **The worker's comparison** with main's code on 20,000 made-up tables: 7,725 had no fault there, and none of them changed.

**Accepted:** twelve columns of words show about a letter each, and twelve columns of buttons are all cut. `docs/plugins.md` advises few columns.

**Left:** two older faults have an item of their own.

**Capabilities:** none changes.
