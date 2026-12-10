# Spec: keep a broken settings file with a move that never replaces a file

Request: `../request/request.md`. Line numbers are from commit 5ef706a.

## Capability changes

None. The player sees the same file names and the same message as today. What changes is that a file another program
puts at the chosen name in between is never replaced. No capability record describes the move, so `capabilities.yaml`
lists nothing, and no taxonomy term changes.

## Problem

Before writing a settings file, `File._refresh` in `leafpeek/host/settings.py` keeps a file it cannot read by moving it
aside (`:520-531`). It picks the name `<stem>.broken-<stamp>.yaml` (or `-2`, `-3` and so on) as the first one for which
`copy.exists()` is false (`:520-525`), and then calls `self.path.rename(copy)` (`:527`). On macOS and Linux a rename
replaces a file already at the new name. If another program, such as a second LeafPeek on the same data folder in the
same second, makes that name between the check and the rename, the file it made is lost.

`leafpeek/plugin.py` already has a move that never replaces a file: `_move` (`:110-123`) makes the new name with
`os.link`, which fails with `FileExistsError` when the name is taken, and then removes the old name with `os.unlink`; if
that removal fails, it removes the new name again, and if even that fails its error text says the file is under both
names. `set_aside` (`:126-147`) uses it and tries the next number on `FileExistsError` (`:143-146`).

Sweep of the rest of `leafpeek/` for a check-then-rename that can replace a file:
- `leafpeek/host/logs.py:185-202` renames log files during rotation; replacing the oldest log there is intended.
- `leafpeek/frames/cutting.py:59` and `leafpeek/frames/keeping.py:96-98` rename a folder after checking the target is free.
  A folder rename fails when the target is a file or a non-empty folder, so the most that can be replaced is an empty
  folder: no data is lost. They are left alone.

So `settings.py:527` is the only place to change.

## Goals

1. `_refresh` moves the broken file with `leafpeek.plugin._move`, never with `Path.rename`.
2. When the move fails with `FileExistsError`, it tries the next number (`-2`, then `-3`, ...) with the same stamp, as
   the name loop does today.
3. Names stay exactly as today: `<stem>.broken-<YYYYmmdd-HHMMSS>.yaml`, then `<stem>.broken-<stamp>-<n>.yaml` from 2.
4. Any other `OSError` gives today's message, unchanged:
   `"{label} cannot be read, and could not be kept as {copy.name} ({error}); it was not written"`, with `copy.name` the
   name last tried; `_broken` stays true, so `_save` writes nothing (`:535-536`).

## Non-goals

- No new public name in `leafpeek.plugin` and no change to `docs/plugins.md`: the host imports `_move` directly.
  Plugins have `set_aside` for their own files; this move is the host's, and making `_move` public would add a promise to
  plugin authors that nobody asked for.
- No fallback on a disk that cannot give a file two names (FAT or exFAT, where `os.link` fails with an `OSError` such as
  `EPERM` or `ENOTSUP`). There the move fails, the message above is shown, and the broken file is left where it is and
  not written over, as `set_aside` does on such a disk. A fallback that renames would bring back the replacing this item
  removes, and one that copies the bytes cannot copy a file it cannot open (the no-read-permission case at `:498-499` and `:507-508`).
  The data folder is normally on the Mac's own disk (APFS), which has hard links.
- `logs.py`, `cutting.py` and `keeping.py` (see the sweep). Nothing in `leafpeek/engine/` or `leafpeek/builtin/`.

## Design

In `_refresh`, keep the stamp and the `exists()` loop as they are, then move with `_move` inside a loop that, on
`FileExistsError`, goes to the next number (skipping names that exist) and tries again; on any other `OSError` returns
today's message. Import: `from leafpeek.plugin import _move`. `leafpeek.plugin` imports only the standard library and
`leafpeek.overlay`, and `leafpeek/host/screen.py:23` already imports from it, so this adds no import cycle.

## Acceptance criteria

1. `grep -n "rename" leafpeek/host/settings.py` shows no call that moves the broken file; `_refresh` calls `_move`.
2. When a file appears at `<stem>.broken-<stamp>.yaml` after `copy.exists()` said it was free and before the move, that
   file keeps its contents, the broken file is kept at `<stem>.broken-<stamp>-2.yaml` with its contents, and the
   settings file is written with the new value. (Test 1 of the plan.)
3. When `os.link` fails with a non-`FileExistsError` `OSError` (a disk without hard links), `set` returns exactly one
   problem, which ends in `; it was not written` and names `<stem>.broken-<stamp>.yaml`; the settings file still holds
   what it held, and no `<stem>.broken-*` file exists. (Test 2 of the plan.)
4. The existing tests that look for `tester.broken-*.yaml` (`tests/test_settings.py:414`, `:448`, `:681`) and
   `tests/test_host_settings.py:319-320` still pass, so the names are unchanged.
5. `.venv/bin/pytest`, `.venv/bin/leafpeek check-rules leafpeek/` and `tcw validate` all pass.

## Risks

- `test_a_file_that_cannot_be_opened_or_kept_is_not_written_over` (`tests/test_settings.py:690-707`) makes the move fail
  by replacing `Path.rename`; once `rename` is no longer used, the move would succeed and the test would fail. It must
  refuse `os.link` in `leafpeek.plugin` instead (plan step 2).
- Importing a name with a leading underscore from another module goes against the usual Python convention. It is kept
  inside LeafPeek's own code, and a comment at the import says why; this is cheaper than a second public promise.
- A loop that retries on `FileExistsError` could spin forever only if `os.link` kept failing that way for ever-new
  names, which a real disk does not do; `set_aside` has the same loop.
