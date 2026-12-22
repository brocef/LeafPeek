---
verdict: accepted
judges: 2
---

# Review round 2

**Who reviewed:** the orchestrator, who wrote none of the code, read the corrections. The independent reviewer of round 1 did not look again.

- **Full run at 62d064cd**, main included (`tools/test.py`), its output read first: 9780 passed, 154 skipped, none failed; timing 111 passed, 2 skipped; exit 0.
- `leafpeek/platform/`, `leafpeek/look/`, `web/` and the dependencies: no difference to main. The pictures are those looked at in round 1.
- **Point 1:** with no state, the whole border and one whole corner decide, or the bar's whole right end. By the worker's count, all 1,490 recorded minimaps give the same edge with the state hidden from the reader.
- **Point 2:** a move up or down drops the held edges; a change of map does not. **Points 3 and 4:** the words are corrected.

**Left:** when the pointer also covers the WORLD button, no minimap is found, and a card can lie on a minimap just opened until the pointer moves. LeafPeek's own capture on Windows is not checked (`tasks/minimap-lower-edge-windows.yaml`).

**Capabilities:** `apps/overlay` and `reading/more-panels` say what the code does.
