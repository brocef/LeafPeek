# Plan: the names of a chart's lines

1. **Tests first:** `web/library/test/parts/chart-names.test.ts` (grouping, words, places) and `chart.test.tsx` (the chart itself).
2. **`web/library/src/parts/chart-names.ts`**, new: which lines share a name, what it says, and where each name stands.
3. **`Chart.tsx`, `chart-geometry.ts` and `styles.css`:** the column of names, and sizes in pixels.
4. `npm run build:app`, committed alone.

## Documentation Sync

- `docs/plugins.md`, "Charts": how references' names are shown.
- `docs/release-notes/upcoming/`: a note.

## Verification

Pictures from Playwright's own Chromium at 1200, 700 and 400 pixels, before and after, with an item at one price, one with close
prices and a usual one.
