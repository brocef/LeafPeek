# Request: draw on top of the game window

## What and why

The project owner wants to see, on top of the game while playing, what LeafPeek is doing, and later wants plugins to show things there too.

## Product changes

- During tests: boxes around the areas being watched, what was read from each, and running checks: the EXP counted from messages, the EXP gained according to the game, and the share that was missed.
- Programs can draw boxes, lines and text over the game.

## Out of scope

- Warp spots and other things placed in the game's world. They need the map and the player's place on it first (the minimap reader), and a source of map data that may be used.
- Windows, and overlays for programs on another computer.
- Anything that can be clicked.

## Constraints

- The overlay never sends anything to the game, lets every click through, and never takes the keyboard (design section 2).
- It must not change LeafPeek's own pictures of the game.

## References

- The project owner's message of 2026-12-03.
- docs/design.md section 2 (allowed), and open question 10 (a ready-made overlay that apps draw into).
- https://meowdb.com/msclassic/maps/010002000: a picture of a map with its warps, for the later part.
- Tried on 2026-12-03 with a stand-in window: the overlay is visible on screen, missing from a picture of the window alone, lets clicks through and cannot take the keyboard.

## Added 2026-12-03

Asked for by the project owner while trying the overlay:

- time to level, mesos per hour, and a count of every item collected;
- buttons: reset the totals, change the text size, hide and show everything else;
- a debug picture when reading fails for about 5 seconds in a row;
- no flicker when the game is clicked.

The buttons replace two lines above: "anything that can be clicked" is no longer out of scope, and clicks on a button do not reach the game.
