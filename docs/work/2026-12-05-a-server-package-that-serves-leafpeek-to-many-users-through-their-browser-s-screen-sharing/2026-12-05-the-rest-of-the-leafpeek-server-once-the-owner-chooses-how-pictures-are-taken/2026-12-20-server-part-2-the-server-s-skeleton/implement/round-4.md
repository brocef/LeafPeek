# Implement, round 4: steps 10 and 11 of round A, and its documents

This round covers **steps 10 and 11 of round A, and the documents, terms and capability at its end**. With it round A is built. Round B (steps 12 to 15) is not
begun. It answers no rejection.

Branch `server-part-2`, worktree `.claude/worktrees/server-part-2`.

## What was done

1. **Step 10** (86e3daeb).
   - `app/stay-connected.ts` and `app/Live.tsx`: an open `/` renews its session, opens the WebSocket, tries again after 1, 2, 4 up to 30 seconds, and goes to
     `/sign-in` when the session has ended.
   - `scripts/dev.ts`: `npm run dev -w @leafpeek/server`.
   - The browser tests, in `test/browser/`. `play.example`, a neighbouring host and `discord.com` lead to a stand-in on this computer; no other name leads anywhere.
2. **Step 11**: `app/only-ours.ts`, `attack.test.ts`, and `logs.test.ts` for C28.
3. **The real Discord**: the owner's answers of 2026-12-22 are in the spec (section 5), the plan and the QA plan. Scenario 1 now signs in twice.
4. **Documents and records**: `docs/design.md` (12.5 and the review history), `CONTRIBUTING.md`, the terms `leafpeek-server` and `account`, the capability
   `server/sign-in`.

## The attacker's reading

About 180 kinds of request went to each program: every route with up to nine methods, some 30 headers forged, addresses that are none, broken forms, bodies
of 300 MB, floods on a WebSocket.

**Found, and closed with a test**

- **The log.** Next.js wrote up to 1.9 KB for each request with a `Next-Action` header, partly in the stranger's words. The same came from **any
  `multipart/form-data` form**, which dropping the header at the proxy, as the plan had it, would not have stopped. `TRACE` at a route and an address that is
  none wrote a stack too. All now get 404 and write nothing.
- **Connections kept for ever.** Next.js neither answers nor ends a request for a WebSocket at an address it does not know. It is now cut.

**Held:** two accounts' cookies with each other's signatures; two sign-ins in one browser; an account marked as being deleted during its sign-in; a sign-out during
renewals; the Back button after a sign-out; a neighbouring host's planted cookies, form and WebSocket, in a real browser. Large bodies are not kept in memory, and
floods of pings and of empty pieces of a message did not harm another player's WebSocket.

**Not settled**

- **There is no limit on numbers** before part 5. One signed-in player can open WebSockets without end, a stranger can add attempts without end, and each refused
  request still writes one or two short lines of ours.
- **A connection that dies without a word.** Nothing is sent on an idle WebSocket. If a router in between forgets it, the close at a sign-out never arrives, and that
  page goes on showing the name until it is loaded again. Its session is ended all the same. Part 4 should send something regularly.
- **Two cookies of Next.js's own** (`__prerender_bypass` and `__next_preview_data`): who sends made-up ones gets an answer that removes them, under names that are
  not ours. Harmless as far as seen, since no page here is prepared in advance for players.
- Next.js's redirects that take a slash off an address carry no `Cache-Control`. They hold nothing of a player.
- `only-ours.ts` rests on Node's `diagnostics_channel`, whose HTTP messages Node calls experimental. The tests fail if they go.
- Not tried: Firefox, Safari, Caddy, the real Discord with a code.

## How the tests were seen to fail

- Step 10: without the page's script, all five browser tests that need the WebSocket failed; the plain tests and the test of `npm run dev` had no file to run.
- Step 11: 17 tests failed before `only-ours.ts`. C28's test failed when the log wrote an error's own text: a Discord id, a name and `state` were in it.
- Then 21 rules were broken one at a time, and each made at least one test fail.

## What the plan or the spec got wrong

The plan and the spec were changed with this round.

- **Vitest runs the browser tests**, not Playwright's own runner, so that they share the other tests' helpers. There is no `playwright.config.ts`.
- **Playwright's own Chromium, not the installed Chrome**, as the orchestrator asked. The one that belongs to Playwright 1.66.1 (number 1260) is not on this Mac, and
  nothing was fetched: the tests took the newest one there, 1255. With 1260 installed they take that.
- **`next dev` writes an `AGENTS.md` of its own** into `server/`, with instructions for agents. It is switched off in `next.config.mjs`.
- **The proxy needs no rule for `Next-Action`** (step 13), since the server refuses it itself.
- `next dev` tries to ask an outside address for Next.js's newest version. The tests stop it; for a developer it is left as it is. `next dev` also prints each
  request with its `state` and `code`, only in development.

## Results, 2026-12-22

| Command | Result |
|---|---|
| `npm test` | passed: 414 + 6 + 69 tests, and the type checks |
| `npm run test:server` | passed three times: 269 database tests in 51 seconds, 10 browser tests in 8 seconds |
| `npm run check:next` | passed |
| `pytest tests/test_web_library.py tests/test_built_app.py` | 24 passed |
| `check-rules leafpeek/`, `tcw validate` | no forbidden names; 0 errors |

## Records and documents

- The capability is `Partial`: its gaps are the missing container, the missing limit on requests, and the real Discord.
- `AGENTS.md` was left alone, as asked. Lines for it are proposed in the report to the orchestrator.
- `README.md`, the release notes and `docs/compatibility.md` do not fire, as the plan says.

## What is left

- The owner's review of the packages (C37), before any merge, and the item's review of round A.
- The new QA plan is in the spec; the item's `QA plan` comment is still the older one.
- Round B: steps 12 to 15, C30 to C36.
