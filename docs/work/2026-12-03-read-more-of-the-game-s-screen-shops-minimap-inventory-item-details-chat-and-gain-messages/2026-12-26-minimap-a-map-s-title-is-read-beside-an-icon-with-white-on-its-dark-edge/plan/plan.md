# Plan

1. Tests, failing first: `tests/test_windows_fonts.py` (the cut), `tests/test_minimap.py` (made titles beside the wreath, and boxes over
   the beginning), `tests/test_minimap_browser.py` (the cut through a browser, bare and covered). Criteria 1, 3 and 4.
2. `leafpeek/builtin/minimap.py`: `ICON_EDGE` from 25 to 20, with the reason. Done when the tests of step 1 pass.
3. Read every stored picture with the old number and the new, and list the differences. Criterion 2.

## Documentation Sync

- `docs/design.md`, section 9: where the full title begins.
- `docs/release-notes/upcoming/`: a note for players.
- `docs/capabilities/reading/more-panels/tcw-capability.yaml`: the gap goes.
- `docs/compatibility.md`: no change; its count of titles is by letters.

## Verification

The pictures on the Windows PC are read by the Windows session, before the merge.
