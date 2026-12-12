# Request

Part of leafpeek.work/2026-12-01-milestone-6-windows, split from it on 2026-12-12 by the Mac session planning the milestone.

## What and why

LeafPeek can only take pictures of the game on a Mac today: `leafpeek.platform.current()` refuses every other system
(leafpeek/platform/__init__.py:36). The project owner wants Windows support now, built by the Claude session on the owner's
Windows PC (`lp-win`) with the game running there. This part is the platform layer itself (docs/design.md section 5): finding
the game's window, taking pictures of it at the game's own drawing size whatever the display scaling, the reasons when there
is no picture, the permission check, and the rules check's list of Windows system functions LeafPeek must never name
(design section 2), which has to be in place before any Windows code is written.

## Product changes

- Changed: on a Windows PC, `leafpeek doctor`, `leafpeek record` and an embedding program's local capture find the game's
  window and take lossless pictures of it, as they do on a Mac.
- Changed: `leafpeek check-rules` also finds the Windows names of forbidden functions, including their `A`/`W` forms.
- Changed: the README explains how to set LeafPeek up on Windows.

## Out of scope

The overlay and `leafpeek run` on Windows, the rest of the test suite on Windows, the Windows font set, and the capture agent:
each is its own part of the milestone. Hotkeys (deferred on Mac too).

## Constraints

- The rules of design section 2: never open the game's process or ask anything about it but its windows; never send it input.
- The Mac's tests must keep passing; Windows modules must import safely on a Mac or not be imported there.
- Steps that need the owner at the Windows PC (minimizing the game, changing display scaling, windowed mode, the launcher) are
  in the QA plan; the build itself needs no owner (plan review 1, 2026-12-12).

## References

- The survey comment of 2026-12-12T15:59 on the parent item: the facts about the owner's Windows PC and the game window.
- docs/design.md sections 2, 5 and 14.4: the rules, the platform interfaces and the contract tests.
- leafpeek/platform/mac/: the Mac implementation this mirrors.
