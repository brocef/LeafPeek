---
verdict: accepted
judges: 3
---

# Review, round 3

The orchestrator's check that round 2's eight fixes landed (f99dd79 against 03ad22b). The diff matches what was agreed: the
walk asks IsWindow when GetWindow gives 0 and a gone window ends it incomplete, logged once; over a topmost game the placement
is Beneath(R, topmost); NotTopmost always names R; the HWND_NOTOPMOST before placing beneath R is dropped after being measured
redundant (3 of 3), which also removes the moment controls lay above the cover; in_place checks topmost; a live test lifts ours
from the bottom above the stand-in with an ordinary cover; the spec's criterion 4 and decision 3 say what was built.
Mac: the stacking, overlay-logic, act-only, drawing and boundary tests 104 passed; the whole Mac suite at 75b299e 2264 passed,
44 skipped. Windows: the whole suite 2051 passed, 247 skipped; live tests 25 passed, nothing received only with the canvas and
nothing of a failing kind; check-rules 0; no CRLF. Accepted: to qa, with the QA plan of 2026-12-12T18:43 and the
win-overlay-keeps-keyboard task. Added to QA: whether the game's window is ever topmost (the Windows session's script asks
Windows only, when the game is open).
