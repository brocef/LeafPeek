---
verdict: accepted
judges: 1
---

# Review round 1

**Who reviewed:** the orchestrator, who wrote none of the code, read the change to the overlay's layout, the web library's parts and the documents, and looked at the picture of every tone on both displays. No second reviewer read it.

- **Full run at 57fa9abf's code**, main included (`tools/test.py`), its output read first: 9723 passed, 154 skipped, none failed; timing 111 passed, 2 skipped; exit 0.
- **Untouched:** `leafpeek/platform/`, `leafpeek/look/` and the dependencies have no difference to main.
- **One rule on both displays:** the sign once, then the tone; an inner tone wins. The signs and words are held against one shared file.
- **No tone, no change:** guarded by values written down from the code before the change.
- **Accepted departures:** the sign's own line in a table of very many columns; room for the sign beside a very wide value; the gap after a toned progress bar's mark on the web page.
- **Reported by the builder, not run again by the reviewer:** `npm test` (480 and 6 passed) and `npm run check:next`.

**Left:** in pairs with no tone, a value wider than the card is drawn over its label on the overlay. It is older, and is noted on the item for the overlay's two older faults.

**Not checked:** the game, Windows, a real screen reader. The look is for the owner at QA.
