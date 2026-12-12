# Request

Part of leafpeek.work/2026-12-01-milestone-6-windows, split from it on 2026-12-12.

## What and why

`leafpeek run`, the host that runs plugins and draws on top of the game, needs a drawing window over the game (design section
12.8), and only the Mac has one (leafpeek/platform/mac/overlay.py). The host also stops plugin programs with POSIX-only calls.
Without `leafpeek run` on Windows, the owner cannot use the Development plugin's panel there, so no collection task can be
collected on Windows. The survey found that a layered, click-through, never-activated, topmost window draws over the game
without taking focus.

## Product changes

- Changed: on Windows, `leafpeek run` starts, runs plugins, and draws their shapes, buttons and the settings window over the
  game, as on a Mac.
- Changed: the Development plugin's tasks can be collected on Windows.

## Out of scope

Hotkeys; the font set; the capture agent.

## Constraints

Design section 2 and 12.8: the overlay never takes the keyboard, never sends anything to the game, and is not in LeafPeek's own
pictures (Windows.Graphics.Capture of the game's window alone already leaves it out).

## References

- Survey comment on the parent item, point 7 (overlay test with a plain window).
- leafpeek/platform/base.py `Canvas`, leafpeek/overlay.py, leafpeek/platform/mac/overlay.py.
