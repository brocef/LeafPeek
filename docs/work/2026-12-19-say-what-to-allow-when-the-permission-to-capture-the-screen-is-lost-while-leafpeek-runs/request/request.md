# Say what to allow when the permission to capture the screen is lost while LeafPeek runs

Without the permission at the start, `LocalCapture.open` raises an error that says what to allow. When the permission is lost later, the pictures stop and no notice says why:

- A program gets only `capture_paused` with the reason `permission_missing` (`leafpeek/engine/state.py`).
- `Engine._explain` (`leafpeek/engine/loop.py`) sends its `problem` event only for the reasons in `BRIEF`, `timed_out` and `failed`.
- The host's notice is made from `problem` events only (`leafpeek/host/host.py`).

Design 5.2 asks for a `problem` event that says what to allow, and marks it as not built.

## Wanted

- The player is told once, in plain words, what to allow and where. The notice goes when pictures come again.
- The words fit the system. The Mac has a page in System Settings for it. On Windows `permission_missing` has another cause (`leafpeek/platform/win/permissions.py`).

## To find out

- What the Mac really gives when the permission is turned off in play. The item `2026-12-03-record-what-macos-shows-when-screen-recording-permission-is-turned-off-and-on-again` asks the owner
  for that recording. Until then the reason is taken from the code.
- What the overlay and the web page show today from `state.reading`, which knows the reason.
- The branch `covered-bar` adds an event `problem_ended`, which waits for the owner. If it is accepted, the end of this notice should use it.

## Origin

Found on 2026-12-19 by the work on `2026-12-19-design-document-correct-or-mark-the-parts-that-describe-what-was-never-built` (row 11 of its table).
