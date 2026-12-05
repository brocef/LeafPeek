# Implement round 1: read the status bar at 1×

The first implement round; there is no earlier rejection to answer.

## What was done, by plan step

1. **Extension interface:** `leafpeek/extend.py` and `leafpeek/engine/analysis.py`. A mistake in an extension loses only that
   extension's values.
2. **Templates:** `leafpeek/engine/glyphs.py`, `leafpeek build-templates`, and `tools/build_letters.py`.
3. **Labels:** one frame for each different status bar in the sharp recordings, split into a building and a checking set. Claude
   drafted them; the project owner has not checked them.
4. **Status bar:** `leafpeek/builtin/status_bar.py`, with tests on the recordings and on two committed crops.
5. **`leafpeek read`:** `leafpeek/tools/read.py`.
6. **Documents and records:** README, design sections 12.6, 13 and 15, and the four capabilities.

## Acceptance criteria

1. **Met** on the drafted labels: no wrong value, and at least 95% of each value read (`test_no_value_is_wrong_and_95_percent_are_read`).
2. **Met** on two frames, painted over in three colours, four widths and at every third column. This test needs the recordings.
3. **Met** on four enlarged frames.
4. **Met:** `tests/test_extension.py`.
5. **Met:** `test_one_frame_takes_less_than_50_ms`.
6. **Met:** `leafpeek read m0-smoke-2026-12-01` prints the changing values. On the running game it printed level 41, EXP 244,913
   (75.53%), HP 1381/1381 and MP 1140/1140, with the name and job; the project owner confirmed that all were correct (2026-12-03).
7. **Met:** `tests/test_status_bar.py` uses `tests/fixtures/status_bar/`, where the name is painted over.

## Test results (run just now, 2026-12-03)

`.venv/bin/pytest -q`: 130 passed, 4 skipped (3 live tests, and 1 that needs Pillow). `check-rules`: "No forbidden names found."
`tcw validate`: 0 errors, 0 warnings. A built package contains the template files.

Several tests passed on their first run, so eight behaviours were broken on purpose, one at a time. Three were not noticed (HP above
its maximum, the full-screen search, ambiguous names). Tests for them were added, and all eight are now noticed.

## What the plan or spec got wrong

- **Names need a check of their background.** The spec relied on matching every ink pixel. Names have no closing bracket, so a covered
  end left a shorter, valid name ("S"). The reader now also requires the bar behind the text to be flat.
- **The extension interface is smaller than design section 12.6 describes**; a note there says what exists.

## Known limits

- The list of jobs was written from memory and not checked. A missing or misspelled job reads as unknown.
- Level digits other than 0, 1 and 4 are not known.
- No see-through window over the status bar has been tested.

## Records changed

`tools/read` added (Supported); `reading/status-bar` and `extensions/readers` Partial; `tools/label-and-build` stays Partial. This matches
`capabilities.yaml`. The project declares no documentation entries.
