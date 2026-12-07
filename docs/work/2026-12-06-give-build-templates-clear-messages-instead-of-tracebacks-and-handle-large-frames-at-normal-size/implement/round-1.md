# Implement, round 1

## What was done, by plan step

1. `tests/test_build_templates.py`: the five refusal tests go through `refused()` (exit 1, one line on standard error
   starting `build-templates: `, nothing on standard output, no traceback); new: frame names (4 bad forms), a missing picture,
   an empty level, the full build refusing in one line with no template file changed, a tall frame at normal size, a doubled
   frame with no bar at its own size. With HEAD's `build_templates.py`, 11 of 13 failed (before the two tall-frame tests were
   added), and the tall-frame test fails alone.
2. `leafpeek/tools/build_templates.py` as spec Design 1 to 5. The full build now writes the label pictures at the end.
3. `tests/test_status_bar_recordings.py`: exactly frames 000063 to 000065 without a bar (passes).
4. `docs/recordings.md` (how a refusal looks, a tall frame at its own size), `docs/design.md` (the tool's list).

## Tests, run just now

- `pytest -q`: 766 passed, 4 skipped. `check-rules`: "No forbidden names found." `tcw validate`: 0 errors.
- By hand: `leafpeek build-templates --levels-only nothing-here` printed "build-templates: nothing-here: name each frame as
  RECORDING:FRAME, for example auto-session-20261204-105026:000123; nothing was written", exit 1. On an unlabelled real
  frame (`auto-new-level-digit-20261206-003202:000010`): "...: no label with the level; nothing was written", exit 1, and
  `git status` showed no template of this item changed.

## What the plan or spec got wrong

The spec did not know the full build wrote the label pictures before checking (found while writing Design 1); fixed and
written into the spec.

## Records changed

None, as `capabilities.yaml` declares (docs only).

## Autonomous decisions

Made during an unattended run (the owner away).
- **Tall frames: look at the frame's own size first, or halve first?** Asked Codex (read-only sandbox, confirmed in its
  header) and a read-only Opus subagent, with the same brief. Both chose looking at the frame's own size first ("B"). Both
  corrected the brief: `StatusBar.locate` is a correlation match (0.97), not exact. Codex also suggested refusing whenever
  both sizes show a bar; not taken, because a bar found at the wrong size gives badge tiles of the wrong width, which
  `level_tiles` and the tile-count check already refuse (the Opus advisor made the same point). The Opus advisor asked for a
  one-line message when neither size shows a bar, and for the two tall-frame tests; both done.
- Assumption in the request: only build-templates' output is changed.

Note: the working tree also holds the uncommitted changes of two other items (`slots.py` and its test; `names.json` and its
test); this item touches only `build_templates.py`, its test, the data test, and two documents.
