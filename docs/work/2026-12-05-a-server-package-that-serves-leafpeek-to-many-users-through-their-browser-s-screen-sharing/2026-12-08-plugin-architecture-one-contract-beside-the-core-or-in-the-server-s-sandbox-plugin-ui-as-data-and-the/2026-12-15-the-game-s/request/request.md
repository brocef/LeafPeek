## What and why
Part A of the plugin-architecture item. Chrome's picture of a window includes its title bar, so the overlay draws everything below what it marks (2026-12-08 test on the Mac). The picture's size cannot say where the game is: a full-screen game on a 1920 x 1100 screen would be taken for a 1920 x 1080 game under a title bar (design 5.1; review round of 2026-12-15). So the view says what kind of share the pictures come from (`share`: a window, a whole screen or a tab, from the share page's `displaySurface`), `GameWindow` gains the window's whole `frame` as the system gives it, and the overlay places a window share on that frame. Any other share is said, and nothing is drawn on the game.

## Product changes
- Drawings line up with the game when the pictures come from a browser's share of the game's window, windowed or in full screen.
- A share of the whole screen, of a tab, of a kind the browser did not say, or of a window whose picture does not match the game window's frame (each side within 2 pixels of the frame times the screen's scale) shows a warning notice saying what to share instead, and no drawings.
- The share page sends the kind of share it actually got (`track.getSettings().displaySurface`); a missing or unexpected kind is `unknown`, never taken for a picture from the platform layer.
- Until the overlay redesign's layout child brings the dock, the warning goes on the notice line today's overlay draws beside its toolbar (`leafpeek/host/screen.py:269,312-314`); so this part does not wait for that child.

## Constraints
The design, notices, examples and tests are in the parent's spec, "Where the game sits in the picture" and "Criteria the parts must meet", A. Nothing guesses where the game sits in the picture from the picture's size; the size is only checked against the window's frame. The share page (`browser_share.html:62`) sends the surface it got and asks for a largest size of 8192 x 8192, so Chrome's default cap cannot shrink a Retina full-screen share. No reader changes. The platform layer's change (`GameWindow.frame`) is reviewed by a person, as all platform code is. Design section 2 holds: the overlay reads only the game window's place, as now.

## References
- Parent: `spec/spec.md`.
- `leafpeek/platform/base.py:37-48` (`GameWindow`), `leafpeek/platform/mac/windows.py:47` (`kCGWindowBounds`), `leafpeek/platform/win/windows.py:112-113` (the visible frame), `leafpeek/overlay.py:166-175`, `leafpeek/tools/overlay.py:35`, `leafpeek/host/host.py:197-204`, `leafpeek/tools/browser_share.html:62`.
- Not this item: the Mac window list's title-bar guess for native capture (parent's spec, Risks), a separate item.
