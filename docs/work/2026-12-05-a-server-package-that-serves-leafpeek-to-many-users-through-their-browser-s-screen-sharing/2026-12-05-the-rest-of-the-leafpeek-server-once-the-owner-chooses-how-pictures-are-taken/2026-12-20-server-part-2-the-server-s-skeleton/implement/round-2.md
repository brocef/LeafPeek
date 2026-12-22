# Implement, round 2: steps 6 and 7 of round A

This round covers **steps 6 and 7 of round A only**: signing in, renewing, signing out, and a database that is away. Steps 8 to 11 of round A and all of
round B are not begun. It answers no rejection.

Branch `server-part-2`, worktree `.claude/worktrees/server-part-2`.

## The check with the real Discord is still open

The owner has not made it. The orchestrator decided to build with the values the spec assumes. **The merge waits for the check.** Each value is one line at the
top of `server/shared/sign-in.ts`:

- `PROMPT = "none"`; its test is "asks Discord for who the player is and nothing more" in `server/test/database/sign-in.test.ts`.
- `CANCELLED = "access_denied"`; its test is "the player pressed Cancel" in the same file.

No request went to the real Discord. The stand-in refuses every other outside address, and the tests fail if one was asked.

## What was done

1. **Signing in** (c701da31). `shared/sign-in.ts` is the only file that names the library. Our routes write each request to it. `shared/problems.ts` holds the
   sentences, and `shared/origin.ts` the check of `Origin`.
2. **Renewing, signing out, a database that is away** (623b577d). Our own question deletes the session before the library removes the cookies. Only
   `/session/renew` renews.
3. **Helpers for tests**: a made-up Discord (`discord.ts`, and `discord.mjs`, which is loaded into Next.js), a browser made of plain requests (`visitor.ts`)
   that checks the cookies and headers of every answer, and a stand-in before Postgres (`silent.ts`).

The 15 seconds are not waited for: the stand-in ends that timer when the test says so. The shipped server has no setting for it.

## How the tests were seen to fail

As the plan says:

- the obvious cookie names gave `__Secure-__Host-leafpeek.state`;
- a limit that only stops waiting left one session row after the late answer;
- the library's own sign-out removed the cookie and led to `/sign-in` while its table was out of reach;
- with every read renewing, drawing a page renewed the row;
- without `statement_timeout`, the blocked questions stayed in Postgres.

Fifteen more lines were taken away or turned round one at a time, and each made at least one test fail: the scope, the emptied tokens, the tokens at a later
sign-in, the emptied address and browser name, the check of the id, both checks of a deleted account, the refresh of the name, our log function, throwing errors
to our route, the `Origin`, the library's check of tables, the stopped timer, telling Discord's failures from the database's, and "everywhere".

Not seen to fail, because no test guards them: `accountLinking`, `rateLimit` (`disableIpTracking` alone already switches the limit off; corrected after the security review), `telemetry`, and
the library's own origin check. They are set by name as the spec says.

## What the plan or the spec got wrong

The spec was changed in the commit of step 7.

- **"Works once" was not true at the same moment.** Eight copies of one callback sent together made three sessions. The real Discord takes a code once, so
  only the stand-in shows it. Our function now ends one attempt only once at a time.
- **The library's check of the tables** runs at the first request and keeps a bad answer until the next start. It is off; our migration number does its work.
- **A silent connection was used again.** The library gives a connection back to the pool after a question without an answer, and later questions wait behind it.
  `shared/database.ts` now gives such a connection up.
- **The library's log text is not fixed**: after a colon it can hold what a client sent. Only the part before it is written.
- **5 minutes** are the life of the cookie. The attempt's row is good for 10, which the library fixes.

Departures from the plan's text:

- The answers of the made-up Discord are given by the test's own process, not by a port that the loaded file opens.
- "Postgres stopped" is the stand-in refusing connections, so that the same data is there afterwards. `/health` is still tested with a real stop (step 5).
- C14 is tested whole in step 7, since it needs "Sign out everywhere".

## The spec's section 4, read line by line against the code

Everything in it holds, with the corrections above. "Only five functions can be reached" holds: start, callback, read, sign out, and end all; the last is our own
question and not a function of the library. Nothing of a browser's request reaches the library but the cookies and `state`, `code` and `error`.

## Attacks tried by hand

- Every route with nine methods; only the named ones do anything. `TRACE` on a route gives 500.
- Forged `Host`, `Forwarded` and `X-Forwarded-*`: no address changed. `//evil.example/` leads to `/evil.example/` on the same site.
- `Origin` in capitals, with a slash, a port, a dot, or twice: 403.
- Cookies cut, doubled, renamed, planted, or with the signature of another account's token: nobody is signed in. Of two whole ones the first counts.
- Next.js's own headers (`RSC`, `Next-Action`, `x-middleware-subrequest` and others): no name without a session.
- Two sign-ins in one browser: the later one works. Eight copies of one callback: see above.

Left for step 11: Next.js prints the stack of its own error for `TRACE` and for a made-up `Next-Action`. None held anything of a player, but a stranger can fill
the log with them. Its redirects that take a slash off an address (308) carry no `Cache-Control`; they hold nothing of a player.

## Results, 2026-12-22

| Command | Result |
|---|---|
| `npm test` | passed: 414 + 6 + 60 tests, and the type checks |
| `npm run test:server` | passed three times: 145 tests in 22 seconds |
| `npm run check:next` | passed |
| `pytest tests/test_web_library.py tests/test_built_app.py` | 24 passed |
| `check-rules leafpeek/`, `tcw validate` | no forbidden names; 0 errors |

## Records and documents

None changed. The capability `server/sign-in`, the two terms and the documents come at the end of round A, as the plan says.

## What is left

- The check with the real Discord, and the owner's review of the packages (C37), both before any merge.
- Steps 8 to 11, then the documents and records; then round B.
- **The small script on `/` that calls `/session/renew` comes with step 10** (`Live.tsx`). Until then no page renews a session.
- Open: C3, C17 to C24, C30 to C36; C25 and C26 for the session program; C27 for WebSockets; C28 whole.
