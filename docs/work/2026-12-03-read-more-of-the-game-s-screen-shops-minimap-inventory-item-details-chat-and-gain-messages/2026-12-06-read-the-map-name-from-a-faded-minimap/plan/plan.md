# Plan

No code changes. Sentences and comments only.

1. **docs/design.md, the Minimap entry of section 6.4's list of values** (line 828): say that the minimap is not found for about a second while the screen is dark
   between two maps, and that the last map is kept. Done when criterion 2 of the spec holds for this file.
2. **docs/design.md, the history at the end**: a dated paragraph with what was measured and decided.
3. **docs/capabilities/reading/more-panels/tcw-capability.yaml**: "a faded minimap is not found" leaves the Gaps. Done when criterion 2 holds for it.
4. **tests/test_minimap.py**, the comments at lines 287 and 342: both recordings are called blurred. Done when criteria 2 and 3 hold.

## Documentation Sync

- `docs/design.md`: steps 1 and 2.
- No other entry fires. A player and a plugin author notice nothing, so there is no release note. No reader's limit changes, so
  docs/compatibility.md stays as it is.

## Verification

- docs/design.md's passage on keep-out areas, and every other line that names the minimap with fading or dimming, is read for the same mistake.
- `git diff` of tests/test_minimap.py shows only comments (criterion 1).
- tests/test_minimap.py gives 85 passed, as before the change; `check-rules leafpeek/` and `tcw validate` pass.
