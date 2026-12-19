# Plan: no gap wider than a title's two letters leave

1. **Tests**, seen failing: `tests/test_minimap.py` (criteria 1 to 3 and the rule on small fonts), `tests/test_minimap_font.py` (learning,
   criterion 6), `tests/test_windows_fonts.py` (criterion 7). The helper that draws titles uses the measured spacing.
2. **Solver**: move `_solve` to `leafpeek/engine/spacing.py`. Done when `tests/test_description_font.py` passes unchanged.
3. **Reader**: `TitleFont` in `leafpeek/builtin/minimap.py`.
4. **Tool**: `learn` in `leafpeek/tools/minimap_font.py`.
5. **Font files**: the Mac's with `leafpeek minimap-font` over the recordings whose titles are known; Windows' from the committed
   pictures. Done when only the two new keys differ.
6. **Replay** every picture in the data folder and compare (criterion 4).

## Documentation Sync

- `docs/design.md`, section 9: how the title's letters are kept, and the windows overlay.
- `docs/release-notes/upcoming/`, one file.
- `docs/compatibility.md`: not touched; what reads on each system stays the same.

## Verification

The comparison over the data folder, and the tests above. Nothing needs the game.
