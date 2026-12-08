# A delay for the overlay's Capture button, counted down on the game

Requested by the project owner on 2026-12-08.

## What and why

"Since capture is a button, we can't capture the UI when we are hovering over an item since it requires us to move the
mouse. I'm thinking that we might want a delayed capture capability, perhaps just a little number spinner (the ones with
a number and add/subtract or up/down buttons next to it) that is next to capture. It defaults to 0, and the value
represents the number of seconds to wait before taking a new screen cap. When capture is pressed, we should also have a
countdown timer displayed on the overlay so the user knows the timing."

## Product changes

- Beside Capture: a number of seconds, with buttons to lower and raise it; 0 by default.
- Capture with a delay waits that long, with a countdown on the overlay, then saves the picture as now.

## Assumptions (made without asking)

- The delay goes up to 30 seconds and is remembered with the text size.
- A second click on the button while counting down cancels it.
