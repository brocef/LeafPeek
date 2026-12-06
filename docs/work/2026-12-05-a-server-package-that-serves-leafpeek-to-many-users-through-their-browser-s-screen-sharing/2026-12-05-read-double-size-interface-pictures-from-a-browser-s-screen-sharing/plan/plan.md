# Plan: read double-size interface pictures from a browser's screen sharing

## Steps

1. **Readers' thresholds** (`leafpeek/builtin/status_bar.py`): `level_tiles` white above 200 (was 235);
   `number_ink` green minus blue above 60 (was 90); `_text_ink` rows may differ by 4 (was 2), each as a named
   constant with a comment saying why. Done when `.venv/bin/pytest tests/test_status_bar.py` passes unchanged.
2. **Browser-like test pictures** (`tests/browser_like.py`, new): the BT.709 limited-range, 2 x 2 colour-averaged
   picture of `tools/measure_tolerant_reading.py`'s `browser_like`, kept small, for tests only.
3. **Analysis** (`leafpeek/engine/analysis.py`): split `analyse` so the panels can be located on a candidate
   picture; keep the exact-copy path; when the picture is at least 1440 tall and no panel is found at normal size,
   choose the block start by the least difference inside 2 x 2 blocks of the status bar strip, average, and use
   that picture if any panel is found there. `ReadArea` adds the block start to its x and y.
   Tests in `tests/test_status_bar.py`: acceptance criteria 2 (rows 0 and 1), 3 and 4, written first and seen to
   fail. Done when the whole suite passes.
4. **Records**: `docs/capabilities/reading/status-bar/tcw-capability.yaml` gap narrowed; the design's display mode
   section (`docs/design.md`, after "The filter can be drawn") gains a paragraph on near copies from browsers;
   the epic's `spec/browser-capture-findings.md` gains a pointer to this item's result.

## Documentation Sync

`CLAUDE.md` asks that `docs/design.md` is kept up to date when a decision changes: step 4. No README or
`docs/displays.md` change: no command or option changes.

## Verification

- Acceptance criterion 5: run `browser_check.read` on the owner's five pictures (not committed).
- Criterion 6: read the saved Mac capture before and after.
- QA plan: rerun `leafpeek browser-check` with the owner, inventory and a shop open.
