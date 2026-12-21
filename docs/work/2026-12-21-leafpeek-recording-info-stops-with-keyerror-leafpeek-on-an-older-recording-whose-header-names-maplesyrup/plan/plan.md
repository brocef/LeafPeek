# Plan: `leafpeek recording info` reads a header that names `maplesyrup`

## Steps

1. **Tests first.** In `tests/test_replay.py`, beside the existing `recording info` tests, add:
   - a helper that rewrites a recording's header line, made by `RecordingWriter` in `tmp_path`, with given keys removed
     and given keys set;
   - `test_recording_info_reads_a_header_that_names_maplesyrup` (criterion 1): header names `"maplesyrup": "0.0.1"` and no
     `leafpeek`; `cli.main(["recording", "info", path])` returns 0 and prints the `created: ... by maplesyrup 0.0.1
     (LeafPeek's earlier name) on ...` line and `frames: 2`;
   - `test_recording_info_reads_a_part_cut_from_a_maplesyrup_recording` (criterion 2): the same header, cut with
     `cli.main(["recording", "cut", ...])` into `tmp_path`, then `recording info` on the part;
   - `test_recording_info_says_unknown_for_a_header_without_program_created_or_platform` (criterion 3): header without
     `leafpeek`, `created` and `platform`; prints `created: unknown by an unknown program on unknown`;
   - `test_recording_info_names_leafpeek_as_before` (criterion 4): today's writer gives `created: <created> by leafpeek
     <leafpeek.__version__> on <platform>`, read back from the header itself.

   Done when: the three new tests for criteria 1-3 fail on the unchanged code with `KeyError` (criterion 5), and the one
   for criterion 4 passes.

2. **The fix.** In `leafpeek/tools/info.py`, `summarise`: a small function `_made_by(header)` returns `leafpeek <version>`,
   or `maplesyrup <version> (LeafPeek's earlier name)`, or `an unknown program`; `created` and `platform` read with
   `header.get(..., "unknown")`. Nothing else changes.

   Done when: every test in `tests/test_replay.py` passes, with the tests of the other recording tools touched by the
   sweep (`tests/test_cutting.py` or wherever `recording cut` is tested, found with `grep -ln 'cutting\|"cut"' tests/`).

3. **Checks.** `leafpeek check-rules leafpeek/` exits 0; `tcw validate` reports no errors.

4. **Documentation Sync** (one block, evaluated on the finished change):
   - `README.md` [Public-CLI-API]: does not fire. `recording info` keeps its options and what it does; it stops failing
     on some recordings.
   - `README.md` [Public-API], [Public-Engine-API], `examples/`, `docs/plugins.md`, `docs/displays.md`: do not fire; no
     exported name, plugin interface or display changes.
   - `docs/design.md` [Design-Decision]: does not fire; the recording format is unchanged.
   - `CONTRIBUTING.md`, `AGENTS.md`: do not fire; no workflow or agent rule changes.
   - `docs/recordings.md` [Recordings]: does not fire; how recordings are made, cut, sorted or kept is unchanged.
   - `docs/game-data.md`, `docs/items.md`, `docs/compatibility.md`: do not fire.
   - `docs/release-notes/upcoming/` [User-Visible]: does not fire. Recordings that name `maplesyrup` were made only
     before the rename, on the owner's Mac, before any download of LeafPeek was published; no player has one.

## Verification

- Criterion 6, by hand, read only: run `.venv/bin/python -m leafpeek recording info
  ~/LeafPeekData/recordings/m0-p2-dell-2-2026-12-03` from the worktree. It exits 0 and names `maplesyrup 0.0.1`. The
  command only reads, so it writes nothing in the data folder.
- The output is copied into `implement/round-1.md`.
