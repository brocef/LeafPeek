# Request

Part of leafpeek.work/2026-12-01-milestone-6-windows, split from it on 2026-12-12.

## What and why

The milestone is done when "a capture agent on Windows feeds an engine on another computer" (design section 17). The capture
agent and frame stream (design 5.5) do not exist yet: they are milestone 4
(leafpeek.work/2026-12-01-milestone-4-frames-from-elsewhere), still at request. This part runs that capture agent on the Windows
PC, over the owner's home network, to an engine on the Mac (or in the container), once it exists.

## Product changes

- Changed: a player can run `leafpeek capture-agent` on a Windows PC.

## Out of scope

Building the frame stream and the capture agent themselves (milestone 4).

## Constraints

Design section 2: the agent sends only to an address the user configured, and accepts only instructions about capture.

## References

- docs/design.md 5.5 and 14.4 ("Remote tests").

## Added 2026-12-12

The capture agent must report which computer its pictures come from (`leafpeek.platform.here()` on the agent's computer:
`"windows"` here), and the engine's frame-stream input sets its `FrameInput.pictures_from` from that report. That field and
`here()` come from leafpeek.work/2026-12-12-development-plugin-a-task-file-can-say-which-computer-it-is-for-mac-windows-or-any-and-the-panel-shows-only;
no second way of saying it is added.
