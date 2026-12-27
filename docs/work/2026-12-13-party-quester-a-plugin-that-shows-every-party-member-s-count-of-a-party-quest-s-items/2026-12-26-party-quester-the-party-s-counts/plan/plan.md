# Plan: Party Quester, the party's counts

Each step writes its tests with it, and leaves the near tests passing. Numbers in brackets are the spec's acceptance criteria. Paths without a folder in front are in `official-web-app/`.

## 1. The tables

- `database/migrations/0008-parties.sql`: `parties`, `party_members`, `party_requests_of_accounts`, `party_requests`, each closed to Supabase's web access, and what deletes a party when its last member goes, also with a deleted account.
- `shared/database.ts`: the number 8.
- `test/database/supabase-postgres.test.ts`, `test/database/kept.test.ts` (25).

## 2. What both sides know, and the store

- `shared/party.ts`: the items, the limits, the code, the name, and the reading of what a page sends. Tests: `test/plain/party-rules.test.ts` (9, 10).
- `shared/party-store.ts`: counting a request and refusing it, making, joining, asking, leaving, closing, and the cleaning up. Tests: `test/database/party-store.test.ts` (3 to 8, 12, 13, 21, 22).

## 3. The addresses

- `app/party/answer.ts`, and a route each: `app/party/route.ts` (ask), `make`, `join`, `leave`, `close`. The time limit of 1.5 seconds.
- `app/sign-out/answer.ts`: signing out leaves the party. `app/health/route.ts`: each cleaning by itself.
- Tests: `test/database/party.test.ts` (3, 7, 10, 12 to 15, 19, 22).

## 4. The library: what a page can hand a plugin

- `leafpeek/plugin.py` (`on_handed`), `leafpeek/host/plugins.py`, `leafpeek/host/driven.py`, `leafpeek/host/in_browser.py`.
- `web/library/src/reader/`: `messages.ts`, `worker.ts`, `reading.ts`, `reader.ts` (`hand`). The library's `App` needed no change: the site's card stands above it (`Shell.tsx`, `top`). `npm run build:app` also writes the reader's built `worker.js`.
- Tests: `tests/test_handed.py`, and the library's own for the reader and the app (18, 19).

## 5. The card and the plugin's page

- `leafpeek/plugins/party_quester/party.py` (new), `main.py`, `plugin.yaml` (on at first).
- Tests: `tests/test_party_quester_party.py` (9, 11, 16, 17, 19, 20).

## 6. The page of the site

- `app/(player)/party.ts`: the state without React: when it asks, what it sends, what it hands on. `party-words.ts`, `Party.tsx`, `Shell.tsx`, `sharing.ts` (the parts it needs), `site.css`.
- Tests: `test/plain/party.test.ts` (1, 2, 14, 16, 23, 24), `test/browser/party.test.ts` with the real reader (1, 3, 9, 17, 19).

## 7. The sentences

- Every row of the spec's table "Sentences that become untrue". Tests: those of the notice, and one that looks for the old sentences (25).

## 8. Documentation Sync and records

- `README.md`, `docs/privacy.md`, `docs/design.md` (12.5 and Party Quester), `docs/plugins.md`, `docs/displays.md`, `docs/bundled-plugins.md`, `docs/compatibility.md`, `docs/release-notes/upcoming/`.
- The site's `README.md`, `docs/design.md`, `docs/official-site.md` (what to measure before it opens).
- The capabilities and the term Quest party, as `capabilities.yaml` says.
- Not fired: commands, the engine's exported names, recordings, game tables, item pictures, screenshots (no picture shows Party Quester).

## Verification

- `npm test` at the root, `npm run build:app`, `npm test` and `npm run test:full` in `official-web-app/`, the near Python tests, `leafpeek check-rules leafpeek/`, `tcw validate`.
- **Seen by eye:** the page's cards and the plugin's table, in the headless browser of the tests.
- **Not to be tested here:** the game itself, Chrome's slowing of a tab behind the game, and what Vercel really counts. The spec's "Measured before it opens" stays for whoever brings it online.
