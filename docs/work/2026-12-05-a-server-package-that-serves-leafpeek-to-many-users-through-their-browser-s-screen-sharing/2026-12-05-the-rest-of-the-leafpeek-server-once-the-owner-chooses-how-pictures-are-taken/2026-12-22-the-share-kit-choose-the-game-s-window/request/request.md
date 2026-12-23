# The share kit: choose the game's window in the browser

## What and why
The share kit is the library's code that opens the browser's window chooser and hands the stream of pictures to a worker. It is the only code that touches a shared window.
So it is small, stands alone, and a person reviews it like the platform layer. The site (child 7) and `leafpeek browser-share` (child 20) both use it.

## Product changes
None yet: children 7 and 20 bring it to players.

## In
- The chooser: a window, no sound, at most 8192 × 8192, 10 pictures a second, with the game staying in front.
- The stream, with the browser's name and the kind of share it got (a window, a screen, a tab, or unknown).
- What the browser lacks, asked for each function where it is used, before anything of the reader is loaded.
- The end of a share, however it comes.
- A plain page to try it on.

## Out of scope
The steps and sentences of the site's page (child 7); reading (child 4); pictures sent to a server, halved or in parts: nothing is sent any more.

## What must hold
The kit's half of the parent's criterion 10: in a browser without `getDisplayMedia` or `MediaStreamTrackProcessor` it says so. Child 7 shows the sentence.

## Its own spec settles
- The kit's interface, so that both users can work with it.
- Whether the way for browsers without `MediaStreamTrackProcessor` on the page, which `browser_share.html` has today, stays for the development share alone.
- How it is tested without a real share.

## Constraints
- **The owner reviews this part, and each later change of the kit, before it is merged** (design section 2). `AGENTS.md` and `docs/design.md` say so from this part on.
- **Nothing captures a screen, a window or a tab on the owner's Mac,** also not in a test: macOS asks for a permission each time. Tests put a canvas in the chooser's place.
- It takes only what the player chose, and changes nothing about it. It names nothing of the site.
- No player's name and no picture of the game goes into the repository.

## References
- The parent's spec, `../spec/spec.md`, section 6.
- `leafpeek/tools/browser_share.html`: today's code that takes pictures.
- The findings, `../2026-12-22-could-the-player-s-browser-read-the/spec/findings.md`, section 4: why 10 pictures a second are asked for and two taken.
