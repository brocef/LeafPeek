# Implement, round 1: steps 1 to 5 of round A

This round covers **steps 1 to 5 of round A only**. Steps 6 to 11 of round A and all of round B are not begun. Step 6 waits for the owner's check with the
real Discord (the plan's "Before building"). It answers no rejection.

Branch `server-part-2`, worktree `.claude/worktrees/server-part-2`.

## What was done

1. **The packages** (45ce57f7, a commit of its own, for the owner to review). `server/package.json` names the spec's packages at exact versions.
   - The versions were looked up again on 2026-12-22: each is still the newest. The youngest, Better Auth 1.7.31, was 3.8 days old; no package that came along is
     younger.
   - The lock file gained the spec's 41 packages (36 for the server, 5 for tests) and no other. 10 went from 16.5.2 to 16.5.3. The one package with an install
     script is `fsevents`, as before.
   - In the built local app only `built-from.json` changed.
2. **Next.js builds the library** (a766482d). `/sign-in` is drawn with the library's look and parts; it has no button until step 6 gives the button a route.
   `web/next-check` is gone, and `npm run check:next` builds the server. `npm test` passed with a `PATH` of only Node, npm, Git and the system's own
   programs.
3. **Settings and the log** (ef8af478). `readSettings` gives a sentence for each wrong setting. `log` writes a fixed text and named facts, and of an error only
   its name and code. `shared/start.ts` ends a program that cannot start.
4. **A Postgres for the tests, and the migrations** (7a30872f). One transaction for all pending files, behind a lock; the 90 days and the refused columns are in
   the database.
5. **Next.js starts, or says why not** (ecb69d99). `instrumentation.ts` and `/health`.

## How the tests were seen to fail

Each step's tests failed first for the reason the plan gives. These were also seen red by taking away the code they guard:

- the lock; one transaction for all files (with one for each file, both tests of it fail); the refusal of a database that is ahead; the cleaning of old rows;
- every check on a column, the trigger, the cascade, one row for each Discord id;
- each of the two limits on a question's time, and the settings of Postgres's own log;
- the two rules on imports.

Postgres was tried from `initdb` (17.11) and in Docker (18.7), and with neither, which fails with the sentence that says what to install. Runs that were interrupted
(Ctrl+C's signal, a stop, a hard kill) left no program, folder or container behind.

## Results, 2026-12-22

| Command | Result |
|---|---|
| `npm test` | passed: 414 + 6 + 59 tests, and the type checks |
| `npm run test:server` | passed: 47 tests in 12 seconds |
| `npm run check:next` | passed |
| `pytest tests/test_web_library.py tests/test_built_app.py` | 24 passed |
| `check-rules leafpeek/`, `tcw validate` | no forbidden names; 0 errors |

## What the plan or the spec got wrong

The spec was changed in the commit of the step.

- **90 days are not always 90 days.** Postgres counts `interval '90 days'` by the calendar of the connection's time zone, so the limit was an hour off where the
  clocks had changed in between. The trigger counts 2160 hours.
- **The database's address could undo our limits.** In `pg`, what follows a `?` in it wins over the options given in code: the host, the password, the limits on
  time. Such an address is now refused.
- **`created_at` in the future** would have gone round the 90 days. The trigger takes none.
- **`email` had no check**, though it is the column where a real address would land. It must end in `@discord.invalid`.
- **The spec did not say** what the migration step does on a database that is ahead (it changes nothing and ends with code 2), nor what a program does when the
  database cannot be asked at its start (it ends with code 1 and logs the error's code).
- **The plan's step 2** did not say that the type check needs a file that only a build writes. `tsconfig.json` names Next.js's own types instead.
- **npm keeps a removed workspace in the lock file**, marked "extraneous". That entry was taken out by hand; `npm ci` and `npm install` leave it so.

## Records and documents

- No taxonomy or capability record changed: `server/sign-in`, `leafpeek-server` and `account` come with the sign-in itself, at the end of round A.
- `docs/design.md`: the two mentions of `web/next-check`, and `server/` in the layout.
- **Left for the end of round A**, as the plan's "Documentation Sync" says: section 12.5 of `docs/design.md`, `CONTRIBUTING.md` and `AGENTS.md`. Until then no
  document names `npm run test:server`.

## What is left

- Steps 6 to 11, then the documents and records above; then round B.
- C4 to C24 and C29 to C36 are open. C25 and C26 hold for Next.js and the migration step, not yet for the session program. Of C13 the 90 days are tested, of C16
  only `/health` with Postgres stopped, of C27 only the deletion of an account's row, of C28 the log function and Postgres's own log.
- The owner's review of the packages commit (C37), before any merge.
