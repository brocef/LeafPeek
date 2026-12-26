# Implement round 3

Branch `minimap-height-2`, worktree `.claude/worktrees/minimap-height-2`: `minimap-height` (e7298492) merged into `minimap-wreath` (6127137f), which is main
of 2026-12-26 and a mend in the same file. It answers no rejection. The branch was never merged, and four days of work lay between.

## What main had already

Nothing that does the same: its cards still started at 142, and `docs/design.md` said that the map picture is not kept clear. The branch's code
joined without a conflict. The conflicts were in documents and tests; main's text was taken, with the branch's sentences put in.

## What was changed in the joining

1. **Announcements.** Main finds the minimap's button while an announcement darkens the first 23 rows. The border begins in those rows, so the edge was not read
   then. Now the border's first rows, and the minimized bar, are also compared at half their brightness (`_bottom` in `leafpeek/builtin/minimap.py`). A changed pixel
   still gives no edge, nor does a whole picture at half its brightness.
2. **The quiet line under the dock** is new on main. It would have kept clear of the minimap's held width for up to a minute, and been left out. It now follows the
   edge of the moment, as the dock and the notices do (`beside_the_minimap` in `leafpeek/host/overlay_layout.py`).
3. **A browser's share with no place on the game:** the bare view (`leafpeek/host/placing.py`) clears `minimap_bottom` with the other places.
4. **Kept answers** (`leafpeek/engine/kept.py`) need no change: the edge is looked for outside the steps that are kept.
5. **Documents:** the table of values in `docs/plugins.md`, `docs/displays.md`, `docs/design.md`, `docs/compatibility.md`, the release note, and a new, shorter QA plan as a comment.
   The gap in `apps/overlay` that spoke of Windows is gone, since the edge was read there on 2026-12-22.

No file under `web/` and nothing in `page_link.py`, `leafpeek/platform/` or the dependencies changed, so the web app was not built again.

## The stored pictures

- **LeafPeek's own capture, all 7,764 pictures:** a minimap was found in 6,656, and its edge read in each. None was left unread. 82 of them are under an announcement.
- **From a browser, 545 pictures:** a minimap was found in 529, and its edge read in each.
- **By eye:** 38 corners, of each map and size and three under an announcement. All were right.
- **Every other value:** in 2,217 pictures (at most 60 a folder), read with both sets of letters, no value, area or unread part differs from `minimap-wreath`.

## Tests

- The near tests (minimap, overlay, host, page link, privacy, reader in the browser, channel, web): 1,708 passed, 35 skipped. 28 of the skipped ask for recordings
  that are not in the data folder, and 5 asked for the web library.
- With the web library built, the browser, engine, web and overlay tests: 600 passed, 2 skipped, both for Windows only. Timing tests: 3 passed, 2 skipped.
- `check-rules` and `tcw validate`: no findings.
- The test of the quiet line, and 7 of the 11 for announcements, were seen failing without their change. The other 4 guard what held before too.
- **Not done:** the full suite, a run on Windows, and the overlay over the running game.

## What the plan or spec got wrong

- The spec's section 1 compares the border at its full brightness only. `docs/design.md` says what holds now.

## What is left

- While the pointer covers the WORLD button, no minimap is found, as before.
- From a browser no edge is read while an announcement runs, since the button is not found there then.
- The Windows pictures were not read again after the joining; they are on the Windows PC.
