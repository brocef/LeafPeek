# Plan: LeafPeek's version stands under its logo on the web pages

1. **The library.** Tests first, in `web/library/test/pages/version.test.tsx` (criteria 1, 2 and 4). Then `version` in `Brand`, `Sidebar` (`web/library/src/pages/Sidebar.tsx`) and `App` (`web/library/src/pages/App.tsx`), and the rule in `web/library/src/styles.css`. Proof: `npm test` at the root.
2. **The official web app.** Tests first, in `official-web-app/test/plain/version.test.ts` (criterion 5) and `official-web-app/test/browser/pages.test.ts` (criteria 3 and 6). Then `leafpeekVersion` in `shared/version.ts`, and its use in `app/(player)/page.tsx`, `app/(player)/Shell.tsx`, `app/Gate.tsx` and `app/TextPage.tsx`. Proof: `npm run library`, `npm test` and `npm run test:full` there.
3. **The build of the local page.** `npm run build:app`, and commit `leafpeek/host/web/app/`. Proof: `tests/test_built_app.py`, and `npm run check:next`.

## Documentation Sync

- `docs/displays.md` [Public-Display-API]: `version` of `App` and `Brand`, and that the view's `controls` give it.
- `docs/release-notes/upcoming/` [User-Visible]: one line.
- `docs/screenshots/overview.png` and `market-analyzer.png` [Screenshots]: both show the logo, so make them again.
- The two capabilities that `capabilities.yaml` names.

## Verification

- Pictures of the top left, wide and as on a phone, of the local page served by this branch with made-up data, and of the official web app from its tests' server. The places are measured on the local page before and after the version arrives (criterion 3).
- `leafpeek check-rules leafpeek/` and `tcw validate`.
