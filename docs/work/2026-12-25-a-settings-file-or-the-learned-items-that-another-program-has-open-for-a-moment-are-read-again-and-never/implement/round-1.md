# Implement, round 1

Branch `settings-read-again`, from `settings-test-windows`. Not merged. Built in the plan's order, each part with a failing test first.

## What was done

| Part | Where |
|---|---|
| One reading that tries again: six tries over one second, only for a refusal | `leafpeek/held.py` |
| A held settings file is neither moved nor written; changes wait, and are written once it is free or when LeafPeek stops | `leafpeek/host/settings.py`, `host.py` |
| A plugin stays off while its file was never read | the same |
| The data folder: LeafPeek does not start without the core's file, and says so in one line | `settings.read_values`, `host.py`, `cli.py` |
| The learned items | `leafpeek/tables/seen.py` |

## What the first version got wrong

A fresh reviewer went over it twice, with files that Windows really held. All was mended, with a test for each, except the last line of the first list, which the spec now names.

- **First:** one look at a file that had just come free was believed, also half a save. Another error than a refusal could let the file be written over with defaults. A waiting change was lost at
  the stop, or when the file could be read but not replaced. A file gone for an instant counted as one that may not be read. The host's own reading of the core's file still fell back to the defaults.
  A waiting change could look saved for a moment. On Windows a file that the player may not read counts as held.
- **Second:** a change never got written when a damaged file was deleted meanwhile. A host without threads tried six times in the same moment. The stop waited a second for each file, before the plugins
  had saved. The last write had one try only.

## Delays, measured on Windows with files that Windows held

| | |
|---|---|
| A start with healthy files | 10 to 13 ms |
| A start with all three plugins' files held | 1.01 s |
| The first change on a held file; each further one | 1.00 s; under 0.1 ms |
| The look each second at three held files | 0.2 ms |
| The stop with three held files, after the plugins have saved | 1.00 s |

The changes and looks run on the host's own thread. The overlay's drawing asks for the host's view, which took 0.8 ms at most during a held change (measured on the first version).

## Tests

- `tests/test_held_files.py` (58), most with a made-up refusal, so they run on every system; in two Windows itself holds the file.
- The full suite on Windows, c825df6d: 16,366 passed, 0 failed, 516 skipped; timing tests 144 passed, 5 skipped.
- `test_a_whole_visit_without_threads_programs_or_waits` failed once in a reviewer's run, before the last mends; the output was not kept. It passed in all later runs, 25 of them one after the other. The cause isn't known.
- Not run on a Mac.

## Records

`docs/plugins.md` (Settings), `docs/design.md` (Settings), a release note. No capability changes.
