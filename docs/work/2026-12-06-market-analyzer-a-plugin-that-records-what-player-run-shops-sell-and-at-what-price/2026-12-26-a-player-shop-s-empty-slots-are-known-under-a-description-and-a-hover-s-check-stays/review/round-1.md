---
verdict: accepted
judges: 1
---

# Review round 1

Two fresh reviewers on aee35bda, one of them by simulation, and a third on the corrections (ec0dd669). None wrote the code. The Mac session wrote the last correction, tried each finding again and checked the end result itself.

**Found and mended:** real rows dropped under the inventory (twice, the second time through the line its slots have too); a waiting hover tied to the piece that moved up; a test that passed without its mend.

| Criterion | Verdict | Evidence |
| --- | --- | --- |
| 1 | met | `tests/test_market_empty_places.py`; hovers kept in the simulation |
| 2 | met | `tests/test_shop_empty_slots.py`, both ways |
| 3 | met | 0 rows dropped in the sweep of the inventory with its real line over a full list (the scroll bar at its end was reached in 3 of 9 ways only, and the bar of a short list in none); no real row taken for empty under any form of the hand |
| 4 | met | the reviewers' two sequences are tests, and fail without the mend |
| 5 | met | the drawing differs by the grey slots and the page alone, and not at all with player shops hidden |
| 6 | met | 5,419 stored pictures on Windows |
| 7 | met | 3,000 made-up shops |

**Capability:** `reading/player-shops` says what the code does.

**Accepted as limits:** the four under the spec's Risks.
