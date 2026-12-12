# Request

Part of leafpeek.work/2026-12-01-milestone-6-windows, split from it on 2026-12-12.

## What and why

The milestone asks for "the Windows font set" (design sections 9 and 17). Text the operating system draws (names, chat, tooltips,
gain messages) was found to be real Arial under CrossOver on the Mac (milestone 0, question 7), and the Windows survey found
Arial with greyscale smoothing and no colour fringes on Windows. Whether the existing templates read Windows pictures unchanged,
or Windows needs a `windows` font set of its own, is not known until pictures taken on Windows are read and compared. This part
finds out, with collection tasks for Windows, and adds the font set only if the readers' results on Windows pictures show it is
needed.

## Product changes

- Changed: the readers of system-drawn text read pictures taken on Windows (with a `windows` font set if one is needed).

## Out of scope

Font-set detection on the Mac for Whisky or Parallels.

## Constraints

Collection tasks are `tasks/win-....yaml` with `platform: windows` (that field comes from
leafpeek.work/2026-12-12-development-plugin-a-task-file-can-say-which-computer-it-is-for-mac-windows-or-any-and-the-panel-shows-only).
Only cropped, blurred panel areas may be committed (design 14.5).

## References

- Survey comment on the parent item, point 6 (which text is system-drawn and which is the game's bitmap font).
- docs/design.md section 9; leafpeek/builtin/templates/ (names.json, bold12.json, bold14.json, and others).
