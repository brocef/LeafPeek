---
verdict: accepted
judges: 2
---

# Review round 2

Reviewed by the orchestrator at d98680ce, reading the round's code (`table-order.ts`, `tone.ts`, `Table.tsx`, `Stat.tsx`, and the
stat of the rest). Every accepted finding of round 1 is answered, each with a web test the implementer saw fail before its fix:

1. **The kept sort:** `usableSort` uses the player's sort only while its column exists, else the plugin's, as `Chart` does for its
   range.
2. **Tones:** `inPartTone` follows the overlay's stat rule (`overlay_layout.py:633`): a value whose tone is neutral takes its
   part's. Stats draw their tone and mark; a toned row draws its mark once before the first cell and its cells in its colour;
   progress draws its mark; a toned chips group's chips follow its colour.
3. **Later:** sends the offset just after the last row shown, and is disabled when no rows came or the total is reached, so it
   never asks past the end. Earlier still steps back by the largest page seen. The spec's Tables paragraph is changed to match;
   the orchestrator accepts the change.
4. **References beyond `clip`:** drawn at the edge they passed with ▲ or ▼, sharing `beyondClip` with points.

Checks the implementer ran: `npm test` 251 passed (243 and 8 new), `npm run check:next`, `tests/test_web_library.py` and
`tests/test_look.py` (95 passed), check-rules and `tcw validate` clean. Only `web/library` and this item's documents changed, so
the round 1 full Python run stands.

Codex and the local model were not run again: the round is four small, local fixes, each with a failing test.

**Filed separately:** pairs, sections, whole tables, whole charts and inputs accept a part-level tone in the kit that neither the
overlay nor this library draws; that gap is the item `2026-12-16-draw-the-part-level-tone-…`.
