---
verdict: rejected
judges: 2
---

# Review, round 2

A focused review of the stacking (fixes 1-3) and a check that fixes 4-20 landed, on 5c47839, by an adversarial code reviewer (read
only; worktree unchanged), decided by the orchestrator. The topmost-cover sequence (beneath R, then HWND_NOTOPMOST, then drawing
after controls) is correct by Microsoft's documented rules when the game is not itself topmost; our windows never lie above R in
a reachable path, and in_place covers the branch. Fixes 4-18 and 20 landed. 75b299e since moved the last Windows error behind
System.last_error, so the logic tests pass on the Mac (73 passed). Nothing sends the game anything or moves it.

## Fixes (belong to this change)

1. stacking.py:68-70: GetWindow giving 0 also means the window asked about has gone, so a walk through a window destroyed
   mid-walk is still read as complete. When step gives 0, ask IsWindow of the last handle; if it has gone, complete=False.
   Correct test_win_stacking.py:37.
2. overlay.py:454-455: a walk cut short returns silently; log it, at most once per run.
3. A topmost game: then R is always topmost, and HWND_NOTOPMOST puts ours beneath the game at every drawing. Read the game's
   extended style (a question already allowed); if the game is topmost, use Beneath(R). Test it in the pure tests. When the game
   is next open, record in round-2.md whether its window is ever topmost (a question to Windows only).
4. A live test for the usual real-game case: the cover shown, ours pushed to the bottom with HWND_BOTTOM, a drawing, and ours
   directly above the stand-in. It shows that placing after an ordinary R lifts ours from a program not in front.
5. overlay.py:465-468: remove the unreachable NotTopmost(None) branch, which would put controls above every topmost window.
6. Step 1 (HWND_NOTOPMOST before placing after R): Microsoft's documentation says placing a topmost window after an ordinary one
   already makes it ordinary, so in Beneath it may be redundant, and it briefly lifts controls above the covering window. Measure
   on Windows with our own windows only; drop it if redundant, otherwise correct the comment at overlay.py:470.
7. in_place also checks that controls is not topmost when the placement wants it not topmost.
8. spec.md:598 (acceptance criterion 4) still says HWND_NOTOPMOST alone; make it say NotTopmost(R) as built. Spec decision 3
   adds that a walk cut short keeps the previous placement.

## Noted, not changed

- A window activated between the walk and the placement is covered by ours for one drawing; it corrects itself next drawing.
- Windows' higher z-order bands (On-Screen Keyboard, Magnifier) were not checked; QA can note any odd stacking with them.

## Next

Fixes 1-8, then the orchestrator checks they landed (round 3), with the whole suite on both systems.
