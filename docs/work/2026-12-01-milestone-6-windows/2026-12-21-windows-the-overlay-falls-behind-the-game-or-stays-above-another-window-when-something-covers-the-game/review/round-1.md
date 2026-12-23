---
verdict: accepted
judges: 2
---

# Review round 1

23 December 2026, after the merge. A separate reviewer that did not write the code read 2f2f6939 and d36bf721, and ran the real stacking code against a simulated Windows window order. The orchestrating session wrote this round.

## Acceptance criteria

| Criterion | Result | Evidence |
|---|---|---|
| 1, beneath a visible window with a hidden one between | Met | `test_a_hidden_window_first_above_the_game_is_passed_over`; the simulation |
| 2, nothing moves | Met | `test_in_place_with_a_hidden_window_between_them_and_the_covered_game_nothing_moves` |
| 3, topmost with only hidden windows above | Met | The simulation: topmost again in every state once the cover was gone |
| 4, the real game and Chrome | Not checkable here | The half where Chrome covers the overlay was tried on the owner's PC (round 1). The return is in the QA plan, which the owner does before the item is completed |

- **The simulation:** 36,000 states, with covers that were topmost, ordinary or let clicks through, windows that close, and clicks on the game. The code before the change failed it in the two ways the owner saw.
- **The rules of design section 2 hold:** no input is sent, no process is opened, and the guard refuses the game's own window. `check-rules` finds nothing.
- **Tests:** three fail without the change. `test_win_overlay_logic.py` and `test_win_stacking.py` pass.

## Findings

1. **No release note.** Accepted; it is written with this round.
2. **A refused placement is logged at debug level only** (`leafpeek/platform/win/overlay.py:616`), so a misplaced overlay would leave no trace in the normal log. No window is known that causes it. Left as it is.
3. **Two overlays on one computer** (`run --overlay` beside `leafpeek overlay`) take each other for a cover and change places at every drawing. Older than this change, and found in the simulation alone. For a change of its own, which the owner
   would have to read, since it is in the platform layer.

**Capabilities:** none declared, none changed.
