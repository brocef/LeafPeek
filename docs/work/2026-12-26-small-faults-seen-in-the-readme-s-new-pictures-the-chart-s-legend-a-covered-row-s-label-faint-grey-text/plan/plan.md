# Plan

1. **Test first:** `web/library/test/parts/chart.test.tsx`, for criteria 1 and 2. It must fail.
2. **The legend:** `web/library/src/parts/Chart.tsx` and `web/library/src/styles.css`. The test passes.
3. **The built app:** `npm run build:app`, which writes `leafpeek/host/web/app/`. Proof: `tests/test_built_app.py`.
4. **Checks:** `npm test` at the root, `check-rules leafpeek/`, `tcw validate`.

## Documentation Sync

- `docs/screenshots/item-history.png`, made anew, since it shows the legend.
- `docs/release-notes/upcoming/`: a note for players.
- Nothing else: no interface, setting or plugin changes.

## Verification

Look at the new picture: the dot stands level with "Listed", in the colour of the chart's dots.
