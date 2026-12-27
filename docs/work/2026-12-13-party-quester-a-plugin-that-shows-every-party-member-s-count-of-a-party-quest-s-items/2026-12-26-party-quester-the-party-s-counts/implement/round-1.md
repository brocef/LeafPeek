# Implement, round 1

Branch `party-counts`, worktree `.claude/worktrees/party-counts`. Not merged, and not online.

## What was done

1. **The tables and the store:** migration 0008, `shared/party.ts`, `shared/party-store.ts`. One statement checks and counts a request. A trigger deletes a party with its last member.
2. **The addresses:** `/party`, and `make`, `join`, `leave` and `close` below it, each with 1.5 seconds. Signing out leaves. `/health` deletes parties and pictures, each by itself.
3. **What a page can hand a plugin:** `reader.hand(plugin, data)` in the library, `@plugin.on_handed` in a plugin, at most 4,000 bytes. It names no site and is written nowhere.
4. **Party Quester** draws the members and the total, and is on at first.
5. **The page:** a strip on every page while there is a party, a card on Party Quester's page, and the state behind both (`app/(player)/party.ts`).
6. **The sentences** of the spec's table, with a test that the old ones are gone, and the documents.

The share kit (`web/library/src/share/`) and `leafpeek/host/page_link.py` are unchanged. No dependency is new.

## Tests

- In `official-web-app/`: `npm test`, 1,071 passed, and the type check. `npm run test:full`: 127, 611 and 155 passed, none failed.
- At the root: `npm test`, 1,227 and 14 passed. `npm run build:app` was run and its files are committed.
- Python: 10,339 passed and 85 skipped, in every test file that runs a host or names a plugin. `tests/test_reader_in_browser.py` ran; one of its tests is for Windows alone. The whole suite and the timing tests were not run, nor anything on Windows.
- `leafpeek check-rules leafpeek/` and `tcw validate`: no findings.
- **Seen to fail with the rule broken:** 12 rules of the store, 3 of the handing over, 7 of the plugin's table and 7 of the page's state. Two of these found a missing test, which was added.
- **Every criterion has a test.** The simultaneous requests of criterion 21 ran against a real Postgres.
- `npm run test:container` was not run.

## What the plan or spec got wrong

The spec's section "What building changed" has the list. Besides that:

- **The library's `App` needed no place for a card.** The site puts it above the page.
- **At Supabase the app's user may not lock a row of `players`,** so two tabs of one player are kept apart by a lock on the account's number.
- **The reader's built `worker.js` has to be written anew** (`npm run build:app`) before a new message reaches Python. Until then the party stood on the page and not in the plugin.
- **A number typed just before "Make a party" was sent only with the next question,** since the page took the player's numbers at each look at the game. Found by the browser test on a busy computer, and mended.
- **Several test files assumed that Party Quester is off.** Whoever turns the Progression Tracker and the Market Analyzer off now has to turn it off too, before the inventory is no longer read.

## Not tried

The game itself, a real party, Chrome behind the game, and what Vercel counts. `docs/official-site.md` of the site, "Parties, before they open and afterwards", says how to measure that.

## Records

New: the capability `official-web-app/party` and the term `quest-party`. Changed: `plugins/party-quester`, `apps/reader-in-browser`, `official-web-app/privacy-notice`, `official-web-app/delete-my-data`. No rejection is answered; this is the first round.
