## What and why

Part A of the plugin-architecture item.

When the game's pictures come from a browser's screen sharing, the overlay draws everything too low. Chrome's picture of a
window includes the window's title bar, and the overlay stretches the whole picture over the game's drawing area (the 2026-12-08
test on the Mac: 2732 x 1592 pictures for a 2732 x 1536 game).

The picture's size cannot say where the game is. A full-screen game on a 1920 x 1100 screen would be taken for a 1920 x 1080 game
under a title bar (design 5.1; the parent's review round of 2026-12-15).

So, as the parent's spec decided:

- The view says what kind of share the pictures come from (`share`: a window, a whole screen or a tab), from what the browser says
  it gave (`displaySurface`).
- `GameWindow` gains the window's whole `frame`, as the system gives it.
- The overlay places a window share on that frame. Any other share is said to the player, and nothing is drawn on the game.

Rewritten on 2026-12-21, unattended, from the request of 2026-12-15 and the item's five comments. The owner said yes to planning
this part and to working autonomously; the owner was not asked anything at this stage. Each point that is inference rather than
something the owner or a reviewer said is marked **(assumption)**.

## Product changes

- **Drawings line up** with the game when the pictures come from a browser's share of the game's window, windowed or in full
  screen, on the Mac and on Windows.
- **A share that cannot be placed shows a warning** saying what to share instead, and no drawings on the game: a whole screen, a
  tab, a kind the browser did not say, or a window whose picture does not match the game window's frame (each side within 2 pixels
  of the frame times the screen's scale).
- **A whole screen, or a kind the browser did not say, shows only the dock** (LeafPeek's mark, Settings and Hide, with no plugin
  chips) and the warning: no cards and no drawings. Otherwise a card moves back and forth over a window it hides, and a window that
  opens under a card is never found (comment of 2026-12-19, from the item "Whole-screen sharing makes a card move back and forth").
  This changes the parent's decision to keep the cards; the owner is to confirm it at spec.
- **A tab, or a window that does not match**, keeps the cards, as the parent decided: the overlay is not in those pictures.
- **The share page sends the kind of share it actually got** (`track.getSettings().displaySurface`), not the kind it asked for.
  A missing or unexpected kind is `unknown`, never taken for a picture from LeafPeek's own capture.
- **`browser-app`'s view says what was shared**, on the route `browser-share` → `SharedInput` → `Host(browser=True)`, so the home
  overlay (`2026-12-21-at-home-the`) can tell a window share from a screen share. This is the home overlay's first need.
- **A program that runs `leafpeek host-process --browser`** (the LeafPeek server) can tell the host what was shared, through one
  message shared with the font-set item (`B`, comment of 2026-12-20).
- **`leafpeek browser-check` records, on Windows**, the picture's size beside the window's frame and where the drawing area sits,
  so the owner's later check shows whether Chrome's picture on Windows is the frame LeafPeek reads.

## Out of scope

- The Mac window list's title-bar guess for LeafPeek's own capture (parent's spec, Risks): a separate item.
- Connecting the overlay to a server (part C) or to `browser-app` (the home overlay item): this part gives them the placement.
- Accepting a whole-screen share of a full-screen game, or a share that Chrome shrinks: the parent leaves both for later.
- Reading anything new from the pictures: no reader changes.
- Building the font-set item's use of the browser's system (`PushInput.pictures_from` and `B`'s `browser` field). Only the
  message's shape is agreed here **(assumption)**.
- Pages of the LeafPeek server: they follow from `share` in their own items.

## Constraints

- The design, notices, examples and tests are in the parent's spec: "Where the game sits in the picture" and "Criteria the parts
  must meet", A.
- Nothing guesses where the game sits in the picture from the picture's size. The size is only checked against the window's frame.
- The share page asks for a largest size of 8192 x 8192, so Chrome's default cap cannot shrink a Retina full-screen share.
- The platform layer's change (`GameWindow.frame`) is reviewed by a person before it is merged, as all platform code is.
- Design section 2 holds: the overlay reads only the game window's place, as now.
- **The overlay layout child has landed** (dock, cards, notices; it is at QA). So the warning is a `warning` notice in the dock's
  notice stack, through `Screen.shapes(view, notices=…)`, and the dock and cards are placed on the drawing area in the warning
  case (comment of 2026-12-15). Today's notice line beside a toolbar no longer exists.
- **What the home overlay needs** (comment of 2026-12-21), before it can finish: `share` on `browser-app`'s route; `GameWindow.frame`
  on Windows as well as on the Mac; the placement inside `Overlay` or `Connected`, which `leafpeek overlay` uses, with its notices
  through `Screen.shapes(view, notices=…)`; and the rule for a whole-screen or unknown share.
- **The `B` message** of `host-process` is decided together with the font-set item (`2026-12-12-choose-the-font-set-at-run-time-…`,
  at spec), so the two do not make two messages. The server's sharing part is blocked by both.
- **Windows is assumed to work** (parent's decision 4). Whether Chrome's picture of a window on Windows is the visible frame
  (`DWMWA_EXTENDED_FRAME_BOUNDS`) is measured on the PC before it is trusted; until then a mismatch draws nothing and says so.
- Taxonomy and capabilities (comment of 2026-12-15): this part declares the new term `frame/shared-surface`, and the changed
  capabilities `apps/overlay` and `apps/displays`.

## References

- Parent's spec (`../spec/spec.md`): "Where the game sits in the picture", "Criteria the parts must meet" A, "If the Windows check
  fails". The design this part builds.
- The home overlay's spec, D6 (branch `home-overlay`, `…/2026-12-21-at-home-the/spec/spec.md`): the four things it needs from
  this part.
- The whole-screen item's spec, "Advice" (`docs/work/2026-12-15-whole-screen-sharing-makes-a-card-move-back-and-forth-over-a-window-it-hides/spec/spec.md`):
  why a whole-screen share draws only the dock.
- The font-set item's spec, D2 (`docs/work/2026-12-01-milestone-6-windows/2026-12-12-choose-the-font-set-at-run-time-…/spec/spec.md`):
  the `B` message as it first proposed it.
- `leafpeek/platform/base.py` (`GameWindow`), `leafpeek/platform/mac/windows.py` (`kCGWindowBounds`),
  `leafpeek/platform/win/windows.py` (`Seen.frame`, the visible frame): where the frame comes from.
- `leafpeek/overlay.py` (`Overlay.step`), `leafpeek/tools/overlay.py` (`Connected`, the only caller that passes `picture`): where the
  picture is placed today.
- `leafpeek/host/host.py` (`Host.view`), `leafpeek/host/process.py` (`host-process`'s messages),
  `leafpeek/tools/browser_share.py` and `browser_share.html` (the share page and `SharedInput`), `leafpeek/tools/browser_check.py`:
  where `share` comes from.
- `leafpeek/host/screen.py` (`Screen.shapes`, the dock and notices): where the warning is drawn.
- Reference material from the owner: not asked, since the owner was not available on 2026-12-21. The item's comments and the
  items above stand in for it.
