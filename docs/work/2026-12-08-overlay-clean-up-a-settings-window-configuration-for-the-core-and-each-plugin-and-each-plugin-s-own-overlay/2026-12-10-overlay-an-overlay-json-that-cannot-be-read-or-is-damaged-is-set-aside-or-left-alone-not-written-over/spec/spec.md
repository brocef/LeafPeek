# Spec: an overlay.json that cannot be opened or is damaged is set aside or left alone, not written over

Part of the epic `2026-12-08-overlay-clean-up-…`. Found while planning the Progression Tracker item "a kept session that
cannot be read is not replaced by the next" (its spec's sweep names this defect and leaves it to this item). Line numbers
are from commit d73b861.

Words used here. **`overlay.json`** is the file in the LeafPeek folder that keeps where the player dragged the overlay's
groups (the toolbar, each plugin's panel and the settings window), for each size of the game's picture. **Opening** it
fails with `FileNotFoundError` only when there is no such file, and with another `OSError` when it is there but cannot be
read (no permission to read it, or it is a folder). It is **damaged** when it opens but `Screen` cannot take every place
from it (see Design, point 1). **Setting aside** means `leafpeek.plugin.set_aside`, which renames a file to
`<name>-damaged<ending>` (or `-damaged-2`, and so on) without ever replacing or deleting a file (`leafpeek/plugin.py:126-166`).

## Capability changes

Changed: `leafpeek.capabilities/tools/overlay`. Its description (`docs/capabilities/tools/overlay/description.md:1`)
does not yet say that dragged places are kept at all. One sentence is added: the places are kept in `overlay.json`; a
damaged one is kept as `overlay-damaged.json` and a new one begun; one that cannot be opened, or is damaged and cannot be
moved aside, is left as it is and the places are not saved until LeafPeek starts again; the overlay and the log say so.
Taxonomy: none.

## Problem

What happens now, from the code:

1. `Screen.__init__` reads the file once (`leafpeek/host/screen.py:95`). `Screen._read` (`:101-109`) reads and parses it
   in one `try`, and catches every `OSError` and every parsing error (`:108`) the same way: it returns no places.
2. Every later save, `Screen._save` (`:111-119`), writes the whole file with `write_text` (`:116-117`), which replaces
   whatever was there. `_save` runs after each finished drag (`:153`) and after each text size or delay change (`_set`,
   `:140-143`).
3. So a file that is there but cannot be read for a moment (no read permission, say), or that is damaged, loses every
   place the player had set, for every size of picture, at the first drag or text size click. Nothing is logged and
   nothing is shown: the player only sees their panels back at their usual places.

A file that cannot be read but can be written (mode 200, write-only) is the case where the loss is certain: `_read`
fails with `PermissionError` and `write_text` succeeds. A file with no permissions at all fails both ways, so it is
lost only if the permission is fixed during the run.

**Sweep.** The Progression Tracker spec (same epic, item `2026-12-10-progression-tracker-a-kept-session-…`, spec
"Sweep") checked every `except OSError` after a read in `leafpeek/` for "treated as missing, then written over" and found
only this one besides the tracker's own. Rechecked at d73b861 for files read with a catch-all and later written:

- `leafpeek/host/screen.py:39-54` (`old_values`): only reads, for the core's first settings file. Not affected.
- `leafpeek/host/settings.py:493-534` (`File._read`, `File._refresh`): only `FileNotFoundError` means none; an unreadable
  or damaged file is renamed to `<name>.broken-<time>.yaml` before a write, and not written when that fails. Not affected.
- `leafpeek/tables/seen.py:69-84`, `leafpeek/plugins/progression_tracker/main.py:171-191`,
  `leafpeek/plugins/market_analyzer/store.py:99-125`: already set damaged files aside and stop writing when they cannot.
- `leafpeek/host/screen.py:101-119`: this item.

## Goals

1. Only `FileNotFoundError` on opening `overlay.json` means there are no places yet; nothing else changes for that case.
2. A file that opens but is damaged is set aside with `set_aside`, so its bytes are kept unchanged as
   `overlay-damaged.json` (or the next free `-damaged-N` name), and a new `overlay.json` is begun at the next save.
3. Any other `OSError` on opening leaves `overlay.json` untouched for the rest of the run: not written, not moved, not
   deleted. Dragging and the text size still work for this run; they are only not saved.
4. A damaged file that `set_aside` cannot move (it raises `OSError`) is treated as in goal 3.
5. In each of goals 2-4 the log gets one warning that names the file, what happened and, for 3 and 4, the system's
   reason; and the same sentence is shown on the overlay as a report (beside the toolbar, or in the settings window while
   it is open) for `REPORT_KEPT` (10) seconds from the first drawing.

## Non-goals

- What counts as a valid place. A place that parses (including `NaN`, infinity, or `true`, which `float` takes) stays
  accepted as today; tightening that is a separate change.
- The text size and Capture delay kept in `overlay.json` for older versions (`old_values`, `:39-54`). They are read by
  the host before the `Screen` is made (`leafpeek/tools/run.py:33` before `:35`), and are unchanged.
- Retrying the read later in the run, or saving the places somewhere else while `overlay.json` is blocked.
- Two programs with a `Screen` on the same `overlay.json` at once (`leafpeek run` and `leafpeek/tools/overlay.py:34`)
  writing over each other's places. Already so today; not touched.
- `settings.py`'s own way of keeping a broken settings file. It stays as it is (see Design, point 4).

## Design

1. **Damaged.** `_read` takes the file's bytes first, in their own `try`, then parses them in a second `try`. The file is
   damaged when parsing raises any of the errors `_read` catches today apart from `OSError`: `ValueError` (not JSON, not
   UTF-8, a place that is not a number, a place without two numbers), `TypeError` and `KeyError` (not an object, no
   `"places"`), `AttributeError` (a size or group that is not an object), `OverflowError` (a number too large for a
   float), `RecursionError` (nesting too deep). A file with no `"places"` counts as damaged: every LeafPeek since the
   first commit (afc6568) has written `"places"`, so such a file was not written by `Screen`, and setting it aside loses
   nothing. A file whose places are all readable is never set aside, whatever its `text_size` or `capture_delay` hold.
2. **Not writing.** `Screen` gets a flag, `self._writes`, `True` unless goal 3 or 4 applies. `_save` returns at once
   while it is `False`. Places dragged this run still hold in memory (`self._saved`).
3. **Saying so.** `_read` logs with `log.warning` and puts the same sentence on `self._reports` (`:86`), which
   `_take_reports` (`:227-235`) shows from the first drawing for 10 seconds. The three sentences:
   - damaged: `overlay.json could not be read; it is kept as overlay-damaged.json and a new one is begun`
     (the name is the one `set_aside` returned);
   - cannot be opened: `overlay.json could not be opened (<reason>); the overlay's places are not saved this run`;
   - cannot be moved aside: `overlay.json could not be read or moved aside (<reason>); the overlay's places are not saved
     this run`.
   `<reason>` is `error.strerror or error`, as the tracker does (`main.py:179`).
4. **Which "set aside".** `leafpeek.plugin.set_aside`, imported into `leafpeek/host/screen.py`. The host already imports
   `leafpeek.plugin` (`leafpeek/host/plugins.py:32`), and `leafpeek/plugin.py` imports only `leafpeek.overlay`
   (`:34`), so there is no import cycle; `leafpeek check-rules` only looks for forbidden system function names
   (`leafpeek/tools/rules.py:1-6`), so it is not affected. `settings.py`'s way (`leafpeek/host/settings.py:519-530`) is not reused: it is tied to
   YAML (`.broken-<time>.yaml`) and to the "refresh before each write" design of settings files, and `Path.rename`
   replaces a file that appears under the new name between its `exists` check and the rename, which `set_aside` never
   does (it links the new name first, which fails when the name is taken).

## Acceptance criteria

Each is checked by a test in `tests/test_host.py` that uses `tmp_path`, and each such test fails at d73b861.

1. For each damaged text among the existing ids "empty", "list", "no places", "a place of text", "huge place" and "too
   deep" (`tests/test_host.py:296-303`), after `Display(...)`: `overlay-damaged.json` holds exactly the bytes written,
   and after one finished drag `overlay.json` is valid JSON with that place under `"places"`; the damaged copy is still
   unchanged. For "not a number" and "size of text" (readable places, odd text size) nothing named `*-damaged*` exists.
2. With `overlay-damaged.json` already there, a damaged `overlay.json` goes to `overlay-damaged-2.json`, and the first
   copy is unchanged.
3. A valid `overlay.json` set to mode 200 (write-only; the test skips when the file can still be read, as for root):
   after a finished drag and a text size click, the file's bytes, restored to mode 600, are exactly those written; no
   `*-damaged*` file exists; the log holds `could not be opened`.
4. A damaged `overlay.json` with `leafpeek.host.screen.set_aside` replaced by one that raises `OSError`: after a finished
   drag the file's bytes are unchanged, and the log holds `could not be read or moved aside`.
5. In criteria 1 (for one case), 3 and 4, a `Text` shape of the first drawing contains the sentence's file part
   (`overlay-damaged.json`, `could not be opened`, `could not be read or moved aside` respectively).
6. With no `overlay.json`, nothing is logged at warning level, no report is shown, and the first drag makes the file
   (already true; kept true by the existing `test_each_group_is_dragged_by_its_handle_and_stays_there`).
7. `.venv/bin/pytest`, `.venv/bin/leafpeek check-rules leafpeek/` and `tcw validate` pass.

## Risks

- A file without `"places"` that someone wrote by hand is now moved aside rather than ignored. It is kept, not lost, and
  the overlay and the log say where.
- `leafpeek run` and a separate overlay on the same folder could both find the same damaged file; the second
  `set_aside` then fails with `FileNotFoundError` and that overlay stops saving places for its run (goal 4). Safe, if
  surprising; no data is lost.
- Only the newest report is shown (`:231-232`), so a Configure or Open logs click in the first 10 seconds replaces it
  early. The log still has it.
