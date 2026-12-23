# Windows: two LeafPeek overlays on one computer no longer change places at every drawing

With `leafpeek run --overlay` and `leafpeek overlay` on the same Windows computer, over the same game, each takes the other for a window that covers the game. Each then places itself beneath the other at every drawing, without end. An overlay should know another LeafPeek's overlay and pass it over.

The change is in the platform layer, so the owner reviews it before it is merged.

## Origin

A bug, found on 23 December 2026 by the late review of 2026-12-21-windows-the-overlay-falls-behind-the-game-or-stays-above-another-window-when-something-covers-the-game. Seen in a simulation of the window order alone, with that change and without it. Not tried on Windows.

## References

- `leafpeek/platform/win/overlay.py`, `_stack`: it knows only its own two windows.
- That item's `review/round-1.md`, finding 3.
