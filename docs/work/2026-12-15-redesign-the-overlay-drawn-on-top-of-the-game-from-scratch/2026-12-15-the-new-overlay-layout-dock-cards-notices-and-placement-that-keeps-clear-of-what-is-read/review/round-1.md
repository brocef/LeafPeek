---
verdict: rejected
judges: 1
---

# Review round 1

Reviewed at f6813b1 by a separate, read-only agent (the `layout-review` reviewer). Its verdict: NOT DONE. The orchestrator
checked each finding and accepted the ones below for this change.

## Checks the reviewer ran

- `leafpeek check-rules leafpeek/`: exit 0.
- `tcw validate`: 0 errors.
- The 17 touched test files, `test_win_act_only.py` included: 963 passed, 3 expected failures.

## Criteria

| Criterion | Result |
|---|---|
| 1. Keep-out | not met: at 150%, 1366 × 768 and 1280 × 720 fail, and the spec's Final check answers say they must pass (finding 2) |
| 2. Steady places | not met: the column-hold test passes without the hold (finding 4) |
| 3. Dimming | not met: a card slid by `inside()` onto a keep-out area is drawn at full strength (finding 1) |
| 4. One surface | met |
| 5. Folding | met |
| 6. Widths | met |
| 7. Notices | met, with a small gap: report expiry uses `time.monotonic`, not the clock passed in (finding 7) |
| 8. Dock | met |
| 9. Parts | not met: an open "N more" covers the status bar and the minimap's title (finding 3) |
| 10. Buttons | met in the layout, not tested through the screen (finding 5) |
| 11. Shapes | met |
| 12. Colours | met |
| 13. Text size | met |
| 14. Share warning | met (part A not merged) |
| 15. The view | met; its "edge missing" test uses a reading the engine never makes (finding 7) |
| 16. The pointer | met |
| 17. Speed | met (1.61 ms) |
| 18. Tests and `tcw validate` | met |

## Findings, all accepted

1. **A card can be pushed onto a keep-out area at full strength.** `_fit` never checks that `column.x + width` lies inside
   the picture, so `inside()` slides a wide card left onto an area. The forced column hold and the no-room fallback have
   the same gap. Reproduced at 1024 × 768 with column widths 360, 300 and 180, then a 360-wide card.
2. **Criterion 1 at 150% was reported against the wrong rule.** The round put all three sizes under `TOO_BIG`; the spec
   requires 1366 × 768 and 1280 × 720 to pass. The leftover dimmed cards sit over the status bar band and over each
   other, and a smaller line cap does not fix it.
   - The orchestrator's decision: a card with no free place folds to its title bar rather than being dimmed in its first
     slot (spec, "Placement").
3. **Opening "N more" covers the minimap's title and the status bar.** The open card has a 10,000-line cap, finds no
   place, and is lifted by `inside()`. The spec says the lines unfold down to the bottom keep-out.
4. **The column-hold test passes without the column hold.** It needs a sequence where the neighbour shrinks for more
   than 3 seconds and then grows.
5. **The 30 buttons are not tested through the screen.** Add two plugins of 25 buttons each, and the folded case.
6. Covered by the decision in finding 2.
7. **Small points.** The report clock; `MARKS` copied from the look; the view test's "edge missing" case.

## What implement must do

Fix findings 1 to 5 and 7 as listed, record the fold decision in the spec, and correct round 1's wording about which
150% cases were allowed.
