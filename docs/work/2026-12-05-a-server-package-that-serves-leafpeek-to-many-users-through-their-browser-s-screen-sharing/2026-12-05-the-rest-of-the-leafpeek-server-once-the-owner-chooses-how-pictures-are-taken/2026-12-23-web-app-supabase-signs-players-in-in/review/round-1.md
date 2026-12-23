---
verdict: accepted
judges: 1
---

# Review round 1

23 December 2026. The orchestrating session wrote this round.

## Who reviewed

| What | By | Result |
|---|---|---|
| 7c9579ce | A code reviewer that did not write it, Codex (read-only), and the local model in small pieces | No way in for a stranger. Two mends asked for |
| 2524e4ef, the two mends | Codex, and the orchestrating session | "DONE for the owner's trial" |

**The two mends**
- A request waits at most 15 seconds for Supabase. It was 51.
- Only a refusal with a code about the player's own session signs somebody out. A wrong key of ours no longer does.

**Not taken from Codex**
- **Signing out could wait 30 seconds.** Only without the limit that `proxy.ts` hands on, and each sign-out goes through it.
- **Two codes in the list could also come from a mistake of ours.** Without them a broken cookie would keep a player out for good.

## Packages

- **New:** `@supabase/ssr` 0.12.7 and `@supabase/supabase-js` 2.121.0, with 13 that they need.
- **Gone:** `better-auth`, with 20 others. No other package changed its version.

## Runs of the tests

| Where | What | Result |
|---|---|---|
| Mac, 2524e4ef | `npm test`, all database tests, and `pages` and `accounts` in the browser | 384, 232 and 33 passed |
| Mac, 978d8bfe | `npm run test:container` | 59 passed |
| Mac, 969fea6d, the joined branch | `npm test` at the root | 712 passed |
| Mac, 969fea6d | All Python tests | 12,496 passed, 157 skipped; 141 timing tests passed |
| Mac, 969fea6d | The web app: plain, build, database, browser | 468, 94, 257 and 60 passed |
| Mac, 969fea6d | The web app's containers | 59 passed, 1 failed: Docker's cache gave the image the made-up reader of an earlier test, as on `main`. Mended by 22e8bc8c: all 39 tests of that file and the 19 of the two others pass |
| Windows, c01fa250 | The web app: plain, build, database, browser | 460, 50, 254 and 59 passed; the command's tests are skipped there |
| Windows, c01fa250 | All Python tests | 12,157 passed, 480 skipped; 139 timing tests passed |

## Still to come

- **The real Discord and Supabase's own cloud:** seen for the first time with the first deployment.
- **Before the site opens to players:** Supabase's library writes error texts with their stacks into the log, which a stranger can fill.
