# Plan: read a normal-size interface from a browser's screen sharing

## Steps

1. **Tests first, at normal size.** `tests/test_status_bar.py`: add a test that passes every `EXPECTED` picture
   (`frame_with(name, 1280, 720)`) through `browser_like` with `down` and `across` each 0 or 1 and seeds 0, 1, 2
   (noise 1.0), and checks level, EXP, percentage and format, HP and MP equal `EXPECTED`, the job reads right or
   `covered`, and the name is not read (criterion 1, as amended). Add a test that keeps the old `number_ink` and `level_tiles` rules inside the test as the
   reference and compares them with the module's on the four `EXPECTED` pictures at 1366 × 768, 1280 × 720,
   1024 × 768 and 800 × 600 (criterion 2, committed part). Mark the first test `xfail(strict=True)` until step 2.
   Done when `.venv/bin/pytest tests/test_status_bar.py` passes.
2. **Change the rules.** `leafpeek/builtin/status_bar.py`: add `brightness(area)` (BT.709 luma); `number_ink` uses
   `INK = 140` and clears columns whose ink reaches the area's top or bottom row; `level_tiles` uses `TILE = 90` for
   tile columns, and for digits `WHITE = 170` (lowest channel) or `DIGIT = 215` (brightness), as amended in the spec;
   remove `GREEN`; update the comment above them with what was
   measured. `_text_ink` is not touched. Remove the `xfail` mark. Done when the whole suite passes (criterion 4).
3. **Recordings check.** `tests/test_status_bar_recordings.py`: add the comparison of old and new ink on the five
   `BUILDING` frames, skipped where the recordings are absent (criterion 2, recorded part). Then run once, locally and
   not committed, a script in the scratchpad that reads every frame of every recording in `~/LeafPeekData/recordings`
   with the old and the new rules, and reports differing values and per-value counts (criterion 3). Done when no value
   differs and the counts are written into the implement round.
4. **Owner's pictures.** Run a local script over `~/LeafPeekData/browser-check/20261205-210557`, `20261205-211038`,
   `20261205-170652` and `native-compare/native.png` (criterion 5). Done when every value listed in criterion 5 reads
   right; results go into the implement round.

## Documentation Sync

CLAUDE.md has no Documentation Sync section; the spec names the documents.

5. `docs/design.md`, paragraph "Near copies from a browser": add that at normal size the status bar's numbers and
   level are told from the bar by brightness, which a browser keeps for every pixel, and that name and job are
   reported covered in such pictures (item "Tell a covered job or name from a browser's colour noise").
6. `docs/capabilities/reading/status-bar/tcw-capability.yaml`: the gap text says browser pictures are read at normal
   size and doubled, except name and job at normal size.
7. Epic `spec/browser-capture-findings.md`: one line under the 21:06 run saying what the change reads.
8. `.venv/bin/leafpeek check-rules leafpeek/` exits 0 and `tcw validate` reports no errors (criterion 6).

## Verification

- With the game open: the QA plan of 20261206T024406Z (browser check at normal and double size, Mac capture).
