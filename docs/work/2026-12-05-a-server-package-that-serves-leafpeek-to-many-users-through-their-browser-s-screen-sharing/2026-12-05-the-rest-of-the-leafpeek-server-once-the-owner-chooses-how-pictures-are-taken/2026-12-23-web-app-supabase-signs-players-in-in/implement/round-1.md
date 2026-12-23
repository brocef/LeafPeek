# Round 1: Supabase signs players in, in place of Better Auth

Branch `supabase-sign-in`, worktree `.claude/worktrees/supabase-sign-in`. Paths are inside `official-web-app/`. All seven steps of the plan are built.

## What was done

| Step | Commit | What |
|---|---|---|
| 1 | `b8d61db1` | **Packages:** `@supabase/ssr` 0.12.7 and `@supabase/supabase-js` 2.121.0 come, with 13 that they need |
| 2 | `347438d9` | The sign-in program beside Postgres: `compose.dev.yaml`, `compose.app.yaml`, the `Caddyfile`, the tests' own |
| 3 | `50d24566`, `489cc7b8` | `shared/sign-in.ts` anew, `proxy.ts`, routes, settings, `scripts/dev.ts`, all tests |
| 4 | `8d147e9a` | `0002-supabase.sql` drops our four tables |
| 5 | `7c9579ce` | **Packages:** `better-auth` goes, with 20 that only it needed. No other package changed its version |
| 6 | `77a39ce7` | The README's steps. The container's tests pass from here on |
| 7 | `d198115f` | `docs/design.md`, `docs/development.md`, the capability `official-web-app/sign-in` |

Without the lock file 2,011 lines went and 1,716 came. `shared/sign-in.ts` has 171 lines in place of 343.

## Tests, on the last code

- `npm test`: 371 passed, and the type check.
- `npm run test:full`: 1 of the two builds, 216 of the database and 39 of the browser passed, in one run.
- `npm run test:container`: 59 passed, in two runs: 37 of `compose`, 22 of `update`, `other-user` and `full-disk`. Only documents and one comment changed since.
- `tests/test_official_web_app_apart.py`: 5 passed. `check-rules`: nothing found. `tcw validate`: 0 errors.

**Runs that failed on the way:** while the Mac was very busy (a load above 100), the test browser took 30 seconds to close, also with an empty page and nothing of ours. Three runs of the browser tests failed by that
limit of time. The last run was at a lower load.

## Each rule broken once

A test failed for each of these:

- `scope` not set to `identify`; the address of Discord not looked at; "cancelled" not told apart; a failure of Supabase taken for "nobody";
- name accounts counting without the setting; Supabase's name in a file for the browser; `MAILER_AUTOCONFIRM` on, in development and in Docker;
- no new cookie in the answer; the cookie believed without a question to Supabase; an account's id in the log; the player's address not sent along;
- a weak secret; `SUPABASE_URL` elsewhere with names on; the program's other addresses open through the proxy; what Discord sent in the proxy's log.

**One was not seen by its first test:** in Docker and in the tests `proxy.ts` asks Supabase too, which hid that the page did not. On the official site it only looks at the signature. Hence the commit `489cc7b8`.

**The late answer (criterion 7)** is prevented twice, by giving the question up and by leaving the page. Taking the first away alone fails no test. With both away, in a changed test, Bob's cookie was replaced, so the test can tell.

## Where it departs from the plan

- `database/sign-in-program.sql` and not `.sh`: it needs no right to be run and no special line ends. In Docker it is inside a small image of Postgres's, since a clone that only its owner can read could else not start.
- In `compose.dev.yaml` Discord is always on, with empty values when there are none. The app alone decides whether the button is shown.
- `signInByName` makes the account with the same client as all else, and not with a second one.
- `app/answer-who.ts` went, since one route alone was left that used it.
- `test/keep-postgres.ts` makes Postgres in Docker only. So the tests need no Postgres on the computer, as the spec's section 10 says.

## What the spec and plan did not know

- **A page could wait 51 seconds** (mended, see below) when Supabase is away and the pass has run out: the library tries for 25 seconds in `proxy.ts`, and again for the page. With a good pass the answer came after 37 ms. An open page gives up after
  10 seconds by itself.
- **The library writes an error with its stack into the log** when a sign-in has ended or a cookie is none of ours, several times for a request. It holds nothing of a player. So does Next.js, since `proxy.ts` is there, when a form
  is cut off. Neither can be switched off. A stranger can fill the log with them, as with the lines there were before, but faster.
- **An unconfirmed address that another player has stored** gives the stranger an account of their own, with no address, and no refusal. Nobody gets into the other's account, which is what criterion 12 asks.
- **After "Cancel" the sign-in program's own words stay behind `#`** in the address of the sign-in page. No page of ours reads them.
- Players who had cookies of the old sign-in keep them until they run out. Nothing reads them.

## After the two reviews

- **Limits of time:** 10 seconds for a question to Supabase, 15 for all of one request. `proxy.ts` hands on the end of that time in the header `leafpeek-until`; one that a browser sent is taken away.
- **A refusal means "nobody" only with a code about the player.** Any other, such as 401 for a wrong key, 429 or 540, counts as "away", and no cookie changes. A sign-in that ends in an answer without a code
  now says that the sign-in is not answering.
- **"Sign out" removes the cookies of this browser by itself** when the time is over, since the library may not have come to it.
- **Criterion 7 put right:** the test shows it for an open page of ours, which gives its question up. Any other late answer can put back only a session that has ended.
- **Tests:** a Supabase that never answers, and one that answers 401 without a code, each with a good and an expired pass; each was seen failing before. In the tests of the database the limits are a fifth as long
  (`test/less-time.mjs`), and the 15 seconds themselves are checked with a clock that jumps.
- **Run on this code:** `npm test` 384, database 232, `pages` and `accounts` of the browser 33, all passed. The container's tests were not run again.

**For later**

- All worktrees share one Compose project of `npm run dev`.
- The library's stacks in the log, as said above.
- With a wrong key the log says only that the sign-in is not answering, and not that the key was refused.

## Not done

- Not tried: the real Discord, Supabase's cloud and its limits, Windows, a browser other than Chromium.
- The QA plan stands at the end of the spec. No comment was posted and the item was not moved.
