# Implement, round 3: the security review's findings, and steps 8 and 9 of round A

This round covers the findings of the security review of steps 1 to 7 (the comment of 2026-12-22, 15:45), and **steps 8 and 9 of round A only**. Steps 10 and
11 of round A and all of round B are not begun. It answers no rejection.

Branch `server-part-2`, worktree `.claude/worktrees/server-part-2`.

## Part A: the findings (47f013a0)

1. **A planted cookie.** Reproduced: with the byte `A0` before the name, a visitor was signed in to the attacker's account, and the attacker's own attempt could
   be ended in the visitor's browser. One function, `ourCookies` in `shared/sign-in.ts`, now picks this host's cookies out of the header, and every reading
   goes through it, that of the session program too.
   - Tried for the session's cookie at each route that reads it, and for the attempt's cookie at the callback: `A0` in three places, a tab, the byte order mark,
     an equals sign, small letters, capitals, and a name given twice. `A0`, the tab and "twice" worked before.
   - **A name that comes twice now counts as none.** In round 2 the first counted.
   - `Origin` was right already: with an `A0` behind it, or twice, it is refused.
2. **A renewal that loses to a sign-out** answers 401. Reproduced with a deletion that the renewal waits for.
3. **Several first sign-ins at once.** Those that lose now say "Sign-in did not work. Try again." Reproduced with four that wait for one lock. The code
   from Discord is used up by then, so the server cannot try again by itself.
4. **The `Next-Action` header** is in the plan, at steps 11 and 13.
5. **The wrong reason for `rateLimit`** in round 2 is corrected there.

## Part B: steps 8 and 9

- **Step 8** (8f529109): `session/main.ts` and `session/sockets.ts`. The path, the `Origin` and the session are checked before any upgrade; 1008 for a message,
  1001 at the stop.
- **Step 9** (3a76b13b): `session/look.ts`, and the rest of `session/sockets.ts`. The look has a connection of its own, which is given up after a failure.
- The program takes a port and an address to listen on as arguments, as `next start` does. They are no settings.
- **The tests' helper** (c0d91cb7): see below.

## How long a WebSocket outlives its session

The longest times that the tests saw in the last measured run, from just before the session's end to the close:

| What happens | Longest |
|---|---|
| The database answers (4401) | 1.99 s |
| Postgres goes silent, or answers with errors, right after a look (1013) | 4.003 s |
| The same, and the browser never confirms the close: until it is cut | 4.90 s |

## How the tests were seen to fail

- Part A: 12 tests, before the code changed. The rest of the new ones held already.
- Step 8: no program. Then 14 rules were broken one at a time, and each made a test fail.
- Step 9: without the look; then with a look that has no limit on time and no 4-second rule, where 10 tests failed, as the plan foresaw. Then 13 rules were broken one
  at a time. One was not noticed (a good look counted from its end), and has a test now.

The rules of time are tested twice: with both programs and Postgres in real time, and with a clock that the test moves, to the thousandth of a second.

## What the plan or the spec got wrong

The spec was changed in the commit of the step; the plan's step 8 with this round.

- **4 seconds and 1 second are a little more than 5.** With a silent database and a browser that never confirms, the cut came after 5.0005 to 5.0023 seconds,
  since timers are a little late. The browser now has 0.9 seconds to confirm.
- **The `__Host-` names alone did not stop a planted cookie** (finding 1).
- **Step 8 could not have the first good look**, which is made in step 9. The plan says so now.
- **Not said before, and now in the spec**: a message over 1 KB is closed with 1009 and broken bytes with 1002, by `ws` itself; a failed look is logged once, not four
  times a second; after Postgres comes back only on new connections, an opening can be refused with 503, once for each old connection it meets.

## A mistake of this round, put right

A failing test of the session program left that program running: Vitest was busy printing a whole WebSocket, stopped its own worker, and nothing was cleaned up.
13 were left by runs that were meant to fail, and were stopped. The socket is no longer printed, and the program of a test ends when the test's process is gone.

## Results, 2026-12-22

| Command | Result |
|---|---|
| `npm test` | passed: 414 + 6 + 60 tests, and the type checks |
| `npm run test:server` | passed three times: 244 tests in 52 to 56 seconds (22 before; the look's tests need real time) |
| `npm run check:next` | passed |
| `pytest tests/test_web_library.py tests/test_built_app.py` | 24 passed |
| `check-rules leafpeek/`, `tcw validate` | no forbidden names; 0 errors |

## Records and documents

None changed. The capability `server/sign-in`, the two terms and the documents come at the end of round A, as the plan says.

## What is left

- The check with the real Discord, and the owner's review of the packages (C37), both before any merge.
- Steps 10 and 11, then the documents and records; then round B.
- Open: C3, C28 whole, C30 to C36. C17 to C27 now hold for both programs.
- For part 4: a browser that vanishes without a word keeps its WebSocket until its session ends, since nothing is sent to ask whether it is there.
