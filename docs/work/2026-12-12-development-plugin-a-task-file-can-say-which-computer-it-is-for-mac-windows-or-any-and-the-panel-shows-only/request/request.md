# Development plugin: a task file can say which computer it is for

Add an optional `platform` field to collection task files (`tasks/<id>.yaml`, docs/recordings.md "Collection tasks"):
`mac`, `windows` or `any`, with `any` when it is left out. The Development plugin's panel shows only the tasks that fit
where the game's pictures come from, and says on each task which computer it is for, so a task planned for one computer is
not collected on the other by mistake.

## Why

Windows support (milestone 6) is now being built with a second Claude session on the owner's Windows PC, where the game also
runs. Task files are already tracked by Git and shared between both computers, but each computer's results, and its
`tasks/events.jsonl`, are in its own data folder and are seen only by that computer's session: a task planned by the Mac
session and collected on Windows would never reach the session waiting for it. The game's system-drawn text may also differ
between CrossOver on the Mac and real Windows (Wine against Windows smoothing and hinting; design section 9). Both look like
real Arial so far, but they have not yet been compared picture for picture. Nothing in a task file yet says which computer it
is for.

## Points the spec must settle

- "Fits" must follow where the pictures come from, not only the computer the plugin runs on: with a frame stream (design
  section 5.5) a capture agent on Windows can feed an engine on a Mac. Decide what the plugin can know about the picture
  source and what to do when it cannot tell (for example, show every task with its platform marked).
- What happens to tasks that do not fit: hidden, or listed greyed out with the reason.
- `tests/test_tasks.py` keeps checking every task file loads; a wrong `platform` value makes the file wrong like any other field.
- The two existing tasks (`market-value-item`, `shop-scrolling`) were planned for the Mac and get `platform: mac`.

## Origin

The project owner, 2026-12-12, agreeing to the Mac session's suggestion while setting up the Windows work.

## References

- docs/recordings.md, "Collection tasks"; tests/test_tasks.py; the Development plugin items of 2026-12-10 and 2026-12-11.
- leafpeek.work/2026-12-01-milestone-6-windows.
