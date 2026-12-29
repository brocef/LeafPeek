# LeafPeek needs less than half of the computer time for each picture, and its plugins start without a crash

## What and why

Measured on 28 December 2026 with version 0.4.0 on the owner's Mac, with recordings in place of the game (times worked out from processor cycles at 3.0 GHz):

- A picture costs 13.9 ms in ordinary play on a Retina screen and 10.6 ms on another one; in a player's shop 18.4 and 13.2 ms.
- 4.9 ms of that in ordinary play are about ten searches for the windows' titles and other small pictures, each through every pixel.
- 2.8 ms on a Retina screen, about 1.3 ms on another, go into taking the picture over from macOS in five passes. Each kept picture takes 4.2 MB of room for 3.1 MB of pixels.
- Quick trials of both ideas brought ordinary play to 6.2 ms (Retina) and 3.6 ms.

Both are to be built properly, with the very same answers for every picture. The search must also work in a web page (WebAssembly).

In 3 of 49 starts a plugin's program was ended with signal 9 within 0.1 seconds, and LeafPeek started it again a second later. The reason is wanted, and a mend if it is LeafPeek's fault.

## Product changes

- LeafPeek uses less of the processor, and with the setting -1 more pictures a second fit.
- On a Mac no plugin is lost at LeafPeek's start any more.

## Out of scope

The other ideas of the measuring: drawing the overlay only when it changed, looking for the mouse's hand near its last place, making the view only when something changed, several cores.

## Constraints

- What is read stays the same for every picture. The search for near pictures, for a browser's pictures, keeps its way.
- No new packages. `unsafe` only where nothing else does it, each with its reason.
- The Windows part cannot be compiled on the Mac, so a change there stays small.

## References

- The measuring of 28 December 2026 (numbers above): what costs how much, and which ideas were tried.
- `docs/design.md`, sections 5 and 5.3: how programs are started, and how a Mac's pictures are taken.
