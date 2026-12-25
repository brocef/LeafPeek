# Implement, round 1

Branch and worktree `two-overlays`. For each visible window above the game one more question is asked, its class (`GetClassNameW`, which sends the window nothing).

Two programs over the stand-in window, B started one second after A, drawings that changed the order of the windows:

| A, B | Before B came | While both ran |
|---|---|---|
| old, old | none | every one |
| new, new | none | one, when B came |
| old, new | none | one, when B came |
| new, old | none | one, when B came |

The live test fails with the old code (`LEAFPEEK_LIVE=1`; it needs no game and nobody at the computer). All 17 live tests of the overlay pass. The game was closed, and nobody had used the computer for hours.
