# Spec

## Capability changes

- **Changed:** `leafpeek.capabilities/tools/overlay`: the Capture button can wait a delay, counted down on the game.

## Design

In `leafpeek/host/screen.py`, after Capture: "▾", "N s" and "▴" (not − and +, which already change the text size).
▾ and ▴ change the delay by a second, from 0 to 30; clicking "N s" sets it back to 0. The delay is saved in
`overlay.json` with the text size (`capture_delay`; an unusable value is read as 0).

Capture with no delay saves at once, as before. With a delay, it notes when the capture is due, and the button reads
"Cancel capture"; clicking it then cancels. While counting, the toolbar's notice place shows "Capture in N" (whole
seconds, rounded up). The overlay draws many times a second, and the first drawing at or after the due time takes the
capture through the same `capture` function, so the picture is the newest one then, and its name is shown as now.

## Acceptance criteria

1. The toolbar shows Capture, ▾, "0 s", ▴, before Shut down, only when pictures are at hand.
2. ▴ three times gives "3 s"; ▾ never goes below 0 and ▴ never above 30; "3 s" clicked gives 0.
3. With 3 s, Capture saves nothing at once, shows "Capture in 3", then "Capture in 2" 1.5 s later, and saves once just
   after 3 s; the countdown then goes.
4. "Cancel capture" stops it: nothing is saved.
5. The delay is remembered in `overlay.json`.
6. With 0 s, Capture saves at once, as before.
7. In the game: with a delay, the mouse put on an item before the countdown ends gives a capture showing its description.
