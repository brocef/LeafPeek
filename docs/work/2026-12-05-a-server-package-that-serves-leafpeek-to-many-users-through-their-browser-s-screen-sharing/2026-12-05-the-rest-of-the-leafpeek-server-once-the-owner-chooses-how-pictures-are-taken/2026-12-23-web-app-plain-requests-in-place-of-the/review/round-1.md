---
verdict: accepted
judges: 1
---

# Review round 1

23 December 2026. The orchestrating session wrote this round.

## Who reviewed

| What | By | Result |
|---|---|---|
| 0463beac | A code reviewer that did not write it, who also ran `follow-news.ts` with a clock of its own | Two mends in `follow-news.ts`, made in 264a5fdb: a hidden page that was well could be covered at the player's return, and a page that slept was shown at the first failed question |
| The whole change | Codex (gpt-6-astra, read-only) | One finding, not taken: after 10 seconds without any answer the page is shown again, though another account could have signed in meanwhile |
| The whole change, in three pieces | The local model (gemma4) | Nothing that holds |
| The packages: `ws` and `@types/ws` go | The owner | Approved |

**Why Codex's finding is not taken:** the spec decides so. Without a network a player who reads the game would else see an empty page for as long as it lasts.
**Not taken from the local model:** the renewal sets no cookie on purpose, and a container that was asked to stop ends with 0, as before, with a line in the log when its program had to be ended by force.

## Runs of the tests

| Where | What | Result |
|---|---|---|
| Windows, e87ecbd5 | `npm test` with the type check | 352 passed |
| Windows, 0463beac | build; database; the Python test | 1; 291 passed, 3 skipped; 5 passed |
| Mac, with main and the link to GitHub | build; database; browser | 1; 294; 39 passed |
| Mac, 0463beac | container | 57 passed |

**On the overloaded Mac** three tests first ran out of their time and passed when repeated alone: one of the database, and the two of `npm run dev`. For these the cause was measured: the app was done after 17 seconds,
and closing the test browser took 30, also with an empty page and without this app.

**Not run on Windows:** the browser and container tests, which need Playwright's Chromium and Docker.
