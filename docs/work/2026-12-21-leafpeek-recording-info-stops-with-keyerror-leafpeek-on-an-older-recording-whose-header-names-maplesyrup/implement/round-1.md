# Implement round 1

The work is on branch `recording-info-old`, in the worktree `.claude/worktrees/recording-info-old`. It answers no
rejection: this is the first round.

## What was done

1. **Tests first** (`tests/test_replay.py`). A helper, `rewrite_header`, rewrites the header line of a recording made by
   `RecordingWriter` in the test's own folder. Four new tests:
   - `test_recording_info_reads_a_header_that_names_maplesyrup` (criterion 1);
   - `test_recording_info_reads_a_part_cut_from_a_maplesyrup_recording` (criterion 2), cut with `recording cut`;
   - `test_recording_info_says_unknown_for_a_header_without_program_created_or_platform` (criterion 3);
   - `test_recording_info_names_leafpeek_as_before` (criterion 4).

   Run on the unchanged `info.py` (criterion 5), `pytest -q -p no:cacheprovider -n 0 tests/test_replay.py`:

   ```
   E       KeyError: 'leafpeek'
   E       KeyError: 'leafpeek'
   E       KeyError: 'created'
   FAILED tests/test_replay.py::test_recording_info_reads_a_header_that_names_maplesyrup
   FAILED tests/test_replay.py::test_recording_info_reads_a_part_cut_from_a_maplesyrup_recording
   FAILED tests/test_replay.py::test_recording_info_says_unknown_for_a_header_without_program_created_or_platform
   3 failed, 6 passed
   ```

   The test for criterion 4 passed before the fix, as planned: it guards today's line against change.

2. **The fix** (`leafpeek/tools/info.py`). A new `_made_by(header)` returns `leafpeek <version>`, `maplesyrup <version>
   (LeafPeek's earlier name)`, or `an unknown program`. The `created:` line reads `created` and `platform` with a fallback
   of `unknown`. Nothing else in the summary changed.

3. **Checks**, run just now:
   - `pytest -q -p no:cacheprovider tests/test_replay.py tests/test_cutting.py tests/test_keeping.py`: 64 passed.
   - `leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0.
   - `tcw validate`: 0 errors, 0 warnings, 0 unresolved.

4. **Documentation Sync.** No entry fires, for the reasons the plan gives: the command keeps its options and purpose, no
   exported name, design decision, workflow or recording practice changes, and no player has a recording that names
   `maplesyrup`, so no release note.

## Verification (criterion 6)

Run read only on the owner's recording, from the worktree:
`.venv/bin/python -m leafpeek recording info ~/LeafPeekData/recordings/m0-p2-dell-2-2026-12-03`, exit 0:

```
created: 2026-12-03T12:21:13-05:00 by maplesyrup 0.0.1 (LeafPeek's earlier name) on mac
length: 370.1 s
frames: 741
capture failures: 0
gaps: 0
drawing sizes: 1366 × 768, 1920 × 1080
windows found / lost: 1 / 0
category: status-bar
```

A part cut from a 10-frame copy of that recording, in a scratch data folder, gives the same `created:` line.

## What the plan or spec got wrong

Nothing found. The plan's step 2 guessed the cut tests might live elsewhere; they are in `tests/test_cutting.py`, as
named, and pass unchanged.

## Records changed

None. `capabilities.yaml` declares no capability or taxonomy change, and none was made.
